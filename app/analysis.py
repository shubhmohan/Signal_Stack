import json, math, datetime as dt, re
from . import llm
from .db import conn, rows, run
W = dict(relevance=.25, impact=.20, urgency=.15, credibility=.15, recency=.10, novelty=.15)
def num(x):
    try: return min(1.0, max(0.0, float(x)))
    except Exception: return 0.0
def novelty(title, recent):
    a = set(re.findall(r"\w{4,}", title.lower()))
    if not a: return .5
    return 1 - max([len(a & set(re.findall(r"\w{4,}", t.lower()))) / len(a) for t in recent] or [0])
def recency(pub, disc):
    try: d = dt.datetime.strptime(pub[:25], "%a, %d %b %Y %H:%M:%S")
    except Exception:
        try: d = dt.datetime.fromisoformat(disc)
        except Exception: return .5
    return math.exp(-max((dt.datetime.utcnow() - d).days, 0) / 14)
def analyze_company(cid, limit=30, say=lambda m: None, batch=6):
    """Batched: ~5 LLM calls for 30 items instead of 30, profile sent once per batch."""
    co = dict(conn().execute("select * from company where id=?", (cid,)).fetchone())
    try: r = json.loads(co["research"] or "{}")
    except Exception: r = {}
    ctx = json.dumps({"industry": r.get("industry"), "positioning": r.get("positioning"), "profile": (co["profile"] or "")[:1500]})
    items = rows("select i.*, s.credibility, s.name sname from item i join source s on s.id=i.source_id where i.company_id=? and i.analysis is null order by i.id desc limit ?", (cid, limit))
    recent = [x["title"] for x in rows("select title from item where company_id=? and analysis is not null order by id desc limit 60", (cid,))]
    n = 0
    for b in range(0, len(items), batch):
        chunk = items[b:b + batch]; say(f"Analysing signals {b + 1}-{b + len(chunk)} of {len(items)}")
        payload = [{"id": it["id"], "source": it["sname"], "category": it["category"], "published": it["published"], "title": it["title"], "text": (it["snippet"] or "")[:350]} for it in chunk]
        try:
            res = llm.chat(f"""Company: {co['name']}. Context: {ctx}
Evaluate each collected item for the founder. Use ONLY the evidence given; separate fact from interpretation. One short sentence per text field.
Items: {json.dumps(payload)}
Return JSON {{"results":[{{"id":0,"what_happened":"fact stated in the evidence","verified":"verified|unverified|rumour","evidence_strength":0.0,"relevance":0.0,"impact":0.0,"urgency":0.0,"business_area":"","type":"opportunity|threat|neutral","why_it_matters":"strategic interpretation","suggested_action":"","entity":"competitor name or empty"}}]}}
Give relevance<0.3 to generic news that does not materially affect this company. One result per item, same id.""", as_json=True, fast=True)
        except RuntimeError as e:
            if "limit" in str(e).lower() or "key" in str(e).lower(): raise      # stop and report; earlier batches are already saved
            continue
        byid = {}
        for x in res.get("results", []):
            try: byid[int(x["id"])] = x
            except Exception: pass
        for it in chunk:
            a = byid.get(it["id"])
            if not a: continue
            for k in ("relevance", "impact", "urgency", "evidence_strength"): a[k] = num(a.get(k))
            for k, d in (("what_happened", it["title"]), ("verified", "unverified"), ("business_area", ""), ("type", "neutral"), ("why_it_matters", ""), ("suggested_action", ""), ("entity", "")): a[k] = a.get(k) or d
            parts = dict(relevance=a["relevance"], impact=a["impact"], urgency=a["urgency"], credibility=it["credibility"], recency=recency(it["published"], it["discovered"]), novelty=novelty(it["title"], recent))
            a["score_parts"] = parts; a["source_reliability"] = it["credibility"]
            a["why_ranked"] = ", ".join(f"{k} {parts[k]:.2f}" for k in sorted(W, key=lambda k: -W[k] * parts[k])[:3]) + " drove the score"
            run("update item set analysis=?, score=? where id=?", (json.dumps(a), sum(W[k] * parts[k] for k in W), it["id"])); recent.append(it["title"]); n += 1
    return n
