import json
from . import llm
from .db import rows, run, conn
AREAS = "business lines/revenue; highest-value segments; unmet customer needs; why customers choose us; competitors/substitutes; market changes; material threats; 6-12 month growth priorities; internal data that should influence decisions; decisions this system should support"
def next_question(co):
    qa = rows("select idx,question,answer,skipped from qa where company_id=? order by idx", (co["id"],))
    if qa and qa[-1]["answer"] is None and not qa[-1]["skipped"]: return {"idx": qa[-1]["idx"], "question": qa[-1]["question"], "pending": True}
    n = len(qa) + 1
    if n > 10: return {"done": True}
    q = llm.chat(f"""Company {co['name']}. Research: {co['research']}\nProfile so far: {co['profile']}\nPrevious Q&A: {json.dumps(qa)}
Write interview question #{n} of 10 for the founder. Cover areas not yet covered ({AREAS}). If the last answer was vague or surfaced something important, make this a targeted follow-up. Never repeat a question. Tailor to THIS company's industry and terminology.
Return JSON {{"question":"","area":""}}""", as_json=True)
    run("insert into qa(company_id,idx,question,area) values(?,?,?,?)", (co["id"], n, q["question"], q.get("area", "")))
    return {"idx": n, "question": q["question"], "area": q.get("area")}
def answer(co, idx, ans, skip=False):
    run("update qa set answer=?, skipped=? where company_id=? and idx=?", (None if skip else ans, int(skip), co["id"], idx))
    if not skip: merge_profile(co["id"])
def merge_profile(cid):
    co = dict(conn().execute("select * from company where id=?", (cid,)).fetchone())
    qa = rows("select question,answer from qa where company_id=? and skipped=0 and answer is not null", (cid,))
    p = llm.chat(f"""Build a structured company intelligence profile as JSON from research + founder answers. Keys: business_lines, revenue_streams, top_segments, customer_problems, differentiators, competitors_named, market_changes, threats, growth_priorities, internal_data, decisions_to_support. Use only provided info; keep existing 'competitors' key if present.
Research: {co['research']}\nExisting: {co['profile']}\nAnswers: {json.dumps(qa)}""", as_json=True)
    old = json.loads(co["profile"] or "{}")
    if "competitors" in old: p["competitors"] = old["competitors"]
    run("update company set profile=? where id=?", (json.dumps(p), cid))
