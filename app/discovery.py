import json, urllib.parse as up
from urllib.parse import urlparse
from . import llm, crawler
from .db import conn, rows, run
gnews = lambda q: "https://news.google.com/rss/search?q=" + up.quote(q) + "&hl=en&gl=US&ceid=US:en"
reddit = lambda q: "https://www.reddit.com/search.rss?q=" + up.quote(q) + "&sort=new"
def cred(url):
    h = urlparse(url).netloc
    if h.endswith((".gov", ".gov.in", ".edu", ".ac.uk")) or ".gov." in h: return .85
    if "reddit" in h or "quora" in h: return .4
    if "news.google" in h: return .6
    return .65
def company(cid): return dict(conn().execute("select * from company where id=?", (cid,)).fetchone())
def research(cid):
    co = company(cid); pages = crawler.site_pages(co["url"])
    ctx = "\n\n".join(f"[{u}]\n{t[:2500]}" for u, t in pages)
    out = llm.chat(f"""Company: {co['name']} ({co['url']}). Website text:\n{ctx}\n
Return JSON {{"facts":[{{"claim":"","source_url":""}}],"assumptions":[""],"industry":"","products":[""],"segments":[""],"positioning":"","keywords":[""]}}.
'facts' ONLY if explicitly stated in the text above; anything inferred goes in 'assumptions'.""", as_json=True)
    run("update company set research=? where id=?", (json.dumps(out), cid)); return out
def build_stack(cid):
    co = company(cid); qa = rows("select question,answer from qa where company_id=? and skipped=0 and answer is not null", (cid,))
    have = {r["url"] for r in rows("select url from source where company_id=?", (cid,))}
    plan = llm.chat(f"""Company {co['name']} {co['url']}. Research: {co['research']}\nProfile: {co['profile']}\nInterview: {json.dumps(qa)}
Design this company's signal stack. Return JSON:
{{"competitors":[{{"name":"","url":"homepage","why":"","threat":""}}],  (5-10 real competitors/substitutes)
"customer":[{{"query":"phrase customers use when complaining/asking about the problem this company solves","why":""}}], (6-8)
"market":[{{"query":"regulatory/industry/economic/technology topic that could materially affect this business","why":""}}], (6-8)
"owned":[{{"name":"","url":"","category":"Market|Competitors|Customers","why":""}}]}} (credible public pages you are confident exist)
Do not include sources already tracked: {list(have)[:30]}""", as_json=True)
    added = []
    def add(cat, kind, name, url, why):
        if url in have: return
        if kind == "page" and not crawler.check(url): return          # drop dead / robots-blocked
        c = conn(); c.execute("insert or ignore into source(company_id,category,kind,name,url,reason,credibility) values(?,?,?,?,?,?,?)",
                              (cid, cat, kind, name, url, why, cred(url))); c.commit(); have.add(url); added.append(name)
    comps = plan.get("competitors", [])
    p = json.loads(co["profile"] or "{}"); p["competitors"] = comps
    run("update company set profile=? where id=?", (json.dumps(p), cid))
    for k in comps:
        add("Competitors", "page", k["name"] + " website", k.get("url", ""), k.get("why", ""))
        add("Competitors", "rss", k["name"] + " news", gnews(f'"{k["name"]}" (launch OR pricing OR partnership OR funding OR acquisition)'), "Tracks launches/pricing/partnerships. " + k.get("threat", ""))
    for q in plan.get("customer", []):
        add("Customers", "rss", "Reddit: " + q["query"][:50], reddit(q["query"]), q.get("why", "")); add("Customers", "rss", "News: " + q["query"][:50], gnews(q["query"]), q.get("why", ""))
    for q in plan.get("market", []): add("Market", "rss", "Market: " + q["query"][:50], gnews(q["query"]), q.get("why", ""))
    for o in plan.get("owned", []): add(o.get("category", "Market"), "page", o["name"], o["url"], o.get("why", ""))
    if not rows("select 1 from source where company_id=? and category='Internal'", (cid,)):
        run("insert into source(company_id,category,kind,name,url,reason,status) values(?,?,?,?,?,?,?)",
            (cid, "Internal", "upload", "Internal uploads (CRM/transcripts/feedback)", "upload://" + str(cid), "Founder-supplied CSV/Excel/PDF/text; mined for objections, lost-deal reasons, requests.", "approved"))
    return added
def reassess(cid, change):
    """Business context changed -> update profile, re-score existing sources, flag stale ones, add new ones, explain."""
    co = company(cid)
    p = llm.chat(f"Profile: {co['profile']}\nBusiness change: {change}\nReturn the updated profile as JSON (same keys, plus 'recent_change').", as_json=True)
    run("update company set profile=? where id=?", (json.dumps(p), cid))
    srcs = rows("select id,name,category,reason from source where company_id=? and kind!='upload' and status in ('approved','proposed')", (cid,))
    r = llm.chat(f"New context: {change}\nProfile: {json.dumps(p)}\nRate each source's relevance 0-1 now. Sources: {json.dumps(srcs)}\nReturn JSON {{\"ratings\":[{{\"id\":0,\"relevance\":0.0,\"why\":\"\"}}]}}", as_json=True)
    flagged = []
    for x in r.get("ratings", []):
        st = "flagged" if x["relevance"] < .35 else None
        run("update source set relevance=?, status=coalesce(?,status) where id=?", (x["relevance"], st, x["id"]))
        if st: flagged.append({"id": x["id"], "why": x.get("why", "")})
    return {"flagged_as_no_longer_useful": flagged, "newly_proposed": build_stack(cid)}
