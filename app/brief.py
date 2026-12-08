import json, datetime as dt
from . import llm
from .db import conn, rows, run
from .crawler import now
CATS = [("Customers", "2. Customer Signals"), ("Competitors", "3. Competitor Intelligence"), ("Market", "4. Market Intelligence"), ("Internal", "5. Internal Business Intelligence")]
def _top(cid, days):
    since = (dt.datetime.utcnow() - dt.timedelta(days=days)).isoformat()
    out = []
    for r in rows("select i.*, s.name sname, s.credibility from item i join source s on s.id=i.source_id where i.company_id=? and i.analysis is not null and i.discovered>=? order by i.score desc", (cid, since)):
        r["a"] = json.loads(r["analysis"]); out.append(r)
    return out
def fmt(r):
    a = r["a"]
    return (f"- **{r['title']}** [{r['id']}]({r['url']}) — *{r['sname']}*, status: {a['verified']}\n"
            f"  - Evidence (fact): {a['what_happened']}\n  - Interpretation: {a['why_it_matters']} ({a['type']}, area: {a['business_area']}, urgency {float(a['urgency']):.1f})\n"
            f"  - Rank: {r['score']:.2f} — {a['why_ranked']}; source reliability {a['source_reliability']:.2f}, evidence strength {float(a['evidence_strength']):.2f}, relevance {float(a['relevance']):.2f}")
def make_brief(cid, days=7, min_score=.35):
    co = dict(conn().execute("select * from company where id=?", (cid,)).fetchone())
    items = [r for r in _top(cid, days) if r["score"] >= min_score and float(r["a"]["relevance"]) >= .3]
    md = [f"# Monday Morning Brief — {co['name']}", f"_Generated {now()} UTC · window: last {days} days · {len(items)} qualifying signals_\n"]
    acts = {}
    if items:
        brief_in = [{"id": r["id"], "cat": r["category"], "title": r["title"], "fact": r["a"]["what_happened"], "type": r["a"]["type"], "area": r["a"]["business_area"], "action": r["a"]["suggested_action"]} for r in items[:25]]
        acts = llm.chat(f"""Company profile: {co['profile']}\nVerified-evidence signals (ids are authoritative): {json.dumps(brief_in)}
Write decision-focused content. ONLY reference these ids; do not invent events. Return JSON:
{{"exec_summary":[{{"id":0,"line":"why leadership should care"}}] (max 5),"opportunities":[{{"ids":[0],"opportunity":"","impact":"","next_step":"","priority":"High|Med|Low"}}] (only if evidence supports; may be <3, say so),
"risks":[{{"ids":[0],"risk":"","impact":"","urgency":""}}],"actions":[{{"action":"","reason":"","owner":"role","priority":1}}],"watch":[{{"item":"","why":""}}]}}""", as_json=True)
    byid = {r["id"]: r for r in items}
    ref = lambda ids: " ".join(f"[#{i}]({byid[i]['url']})" for i in ids if i in byid)
    md.append("## 1. Executive Summary")
    md += [f"{n}. {x['line']} {ref([x['id']])}" for n, x in enumerate(acts.get("exec_summary", []), 1)] or ["No meaningful developments met the relevance threshold this period."]
    for cat, h in CATS:
        md.append(f"\n## {h}"); sel = [r for r in items if r["category"] == cat][:6]
        md += [fmt(r) for r in sel] or [f"No meaningful {cat.lower()} development this period (sources checked, nothing cleared the relevance bar)."]
    md.append("\n## 6. Opportunities Identified")
    ops = acts.get("opportunities", [])
    md += [f"- **{o['opportunity']}** — impact: {o['impact']}; next step: {o['next_step']}; priority: {o['priority']}. Evidence: {ref(o['ids'])}" for o in ops] or ["None supported by this week's evidence."]
    if len(ops) < 3 and items: md.append("_Note: fewer than three opportunities were supported by evidence; none were manufactured._")
    md.append("\n## 7. Risks & Threats")
    md += [f"- **{x['risk']}** — impact: {x['impact']}; urgency: {x['urgency']}. Evidence: {ref(x['ids'])}" for x in acts.get("risks", [])] or ["No material threats identified."]
    md.append("\n## 8. Recommended Actions for This Week")
    md += [f"{n}. **{a['action']}** — {a['reason']} (owner: {a['owner']})" for n, a in enumerate(sorted(acts.get("actions", []), key=lambda a: a.get("priority", 9)), 1)] or ["No actions recommended."]
    md.append("\n## 9. What We Should Watch")
    md += [f"- {w['item']} — {w['why']}" for w in acts.get("watch", [])] or ["Nothing flagged."]
    md.append("\n## 10. Source Appendix\n| # | Source | Link | Published | Discovered | Evidence snippet | Status / reliability |\n|---|---|---|---|---|---|---|")
    for r in items: md.append(f"| {r['id']} | {r['sname']} | [link]({r['url']}) | {r['published'] or 'n/a'} | {r['discovered']} | {r['snippet'][:140].replace('|', ' ')} | {r['a']['verified']} / {r['credibility']:.2f} |")
    bid = run("insert into brief(company_id,ts,kind,markdown) values(?,?,?,?)", (cid, now(), "weekly", "\n".join(md)))
    for a in acts.get("actions", []): run("insert into action(brief_id,text,owner,priority) values(?,?,?,?)", (bid, a["action"], a.get("owner", ""), a.get("priority", 3)))
    return bid
