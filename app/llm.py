"""OpenAI-compatible client (Groq / Gemini / Ollama). Auto-loads .env."""
import os, json, re, time, httpx
from pathlib import Path
_env = Path(__file__).resolve().parent.parent / ".env"
if _env.exists():
    for _l in _env.read_text(encoding="utf-8-sig").splitlines():
        if "=" in _l and not _l.strip().startswith("#"):
            _k, _v = _l.split("=", 1); os.environ.setdefault(_k.strip(), _v.strip().strip('"').strip("'"))
BASE = os.getenv("LLM_BASE_URL", "http://localhost:11434/v1")
MODEL = os.getenv("LLM_MODEL", "llama3.1:8b")
FAST = os.getenv("LLM_FAST_MODEL", "")          # optional cheaper/faster model for bulk analysis
KEY = os.getenv("LLM_API_KEY", "ollama")
SYS = "You are a rigorous business-intelligence analyst. Never invent facts, URLs or events. If unsure, say so."
_default_chain = "llama-3.1-8b-instant,openai/gpt-oss-20b,llama-3.3-70b-versatile,openai/gpt-oss-120b,qwen/qwen3-32b,meta-llama/llama-4-scout-17b-16e-instruct" if "groq" in BASE else ""
FALLBACK = [m.strip() for m in os.getenv("LLM_FALLBACK_MODELS", _default_chain).split(",") if m.strip()]
_dead = {}                                   # model -> unix time until which it is rate-limited / unavailable
def _cands(fast):
    out = []
    for m in ([FAST] if fast and FAST else []) + [MODEL] + FALLBACK:
        if m and m not in out and _dead.get(m, 0) < time.time(): out.append(m)
    return out
def _discover():
    """Nothing usable left: ask the provider which models exist and add them to the chain."""
    try: ids = [m["id"] for m in httpx.get(BASE + "/models", headers={"Authorization": "Bearer " + KEY}, timeout=20).json()["data"]]
    except Exception: return False
    new = [m for m in ids if m not in FALLBACK and m != MODEL and m != FAST and _dead.get(m, 0) < time.time() and not any(x in m for x in ("whisper", "guard", "tts", "embed", "playai", "orpheus", "allam"))]
    FALLBACK.extend(new); return bool(new)
def chat(prompt, as_json=False, system=SYS, fast=False):
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": prompt}]; effort = True; discovered = False
    for _ in range(14):
        c = _cands(fast)
        if not c:
            if not discovered: discovered = True; _discover(); continue
            mins = int(max(0, min(_dead.values(), default=0) - time.time()) // 60) + 1
            raise RuntimeError(f"All available models hit their rate/daily token limit. Try again in ~{mins} min, or add another provider key. (limit)")
        model = c[0]
        body = {"model": model, "temperature": 0.2, "messages": msgs}
        if effort and "gpt-oss" in model: body["reasoning_effort"] = "low"
        if as_json: body["response_format"] = {"type": "json_object"}
        r = httpx.post(BASE + "/chat/completions", json=body, headers={"Authorization": "Bearer " + KEY}, timeout=120)
        if r.status_code == 400 and "reasoning" in r.text.lower(): effort = False; continue
        if r.status_code in (400, 404) and "model" in r.text.lower(): _dead[model] = time.time() + 86400; print(f"[llm] '{model}' unavailable, trying next model"); continue
        if r.status_code in (401, 403): raise RuntimeError("The LLM provider rejected the API key. Check LLM_API_KEY in .env.")
        if r.status_code == 429:
            wait = float(r.headers.get("retry-after", 5))
            if wait > 30: _dead[model] = time.time() + wait; print(f"[llm] '{model}' limit reached (resets in {int(wait // 60)} min) -> switching model"); continue
            time.sleep(wait + 1); continue
        if r.status_code >= 400: raise RuntimeError(f"LLM error {r.status_code} from {BASE}: {r.text[:300]}")
        t = r.json()["choices"][0]["message"]["content"] or ""
        if not as_json: return t
        try: return json.loads(re.search(r"\{.*\}", t, re.S).group(0))
        except Exception: msgs = msgs + [{"role": "user", "content": "Invalid JSON. Reply with ONLY valid JSON."}]
    raise RuntimeError("LLM failed after retries (rate limit or bad JSON)")
def status(): return {"base": BASE, "model": MODEL, "fast_model": FAST or None, "rate_limited": [m for m, t in _dead.items() if t > time.time()], "key_set": KEY not in ("", "ollama"), "provider": "groq" if "groq" in BASE else ("ollama" if "11434" in BASE else "custom")}
