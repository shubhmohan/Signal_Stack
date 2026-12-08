import json, io, hashlib
from fastapi import FastAPI, UploadFile, File, Body, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from . import db, discovery, interview, crawler, analysis, brief, jobs, llm
import os
from fastapi.middleware.cors import CORSMiddleware
import httpx
from fastapi.responses import JSONResponse
app = FastAPI(title="Signal Stack")
@app.exception_handler(Exception)
async def on_err(req, exc):
    m = str(exc)[:400]
    if isinstance(exc, httpx.ConnectError) and "11434" in llm.BASE:
        m = "No LLM configured: the app tried local Ollama (localhost:11434). Create a .env file with your Groq key (see .env.example) and restart the server."
    elif isinstance(exc, httpx.ConnectError): m = "Cannot reach " + llm.BASE
    return JSONResponse({"detail": m}, status_code=500)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"], allow_methods=["*"], allow_headers=["*"])
DEF = {"brief_day": "mon", "brief_time": "08:00", "tz": "Asia/Kolkata", "crawl_hours": 24}
import base64, secrets
from fastapi import Request, Response
@app.middleware("http")
async def gate(request: Request, call_next):
    pw = os.getenv("APP_PASSWORD")                 # set APP_PASSWORD to protect a public deployment (HTTP Basic, any username)
    if pw and request.url.path != "/api/health":
        ok = False
        h = request.headers.get("authorization", "")
        if h.startswith("Basic "):
            try: ok = secrets.compare_digest(base64.b64decode(h[6:]).decode().split(":", 1)[1], pw)
            except Exception: pass
        if not ok: return Response(status_code=401, headers={"WWW-Authenticate": 'Basic realm="Signal Stack"'})
    return await call_next(request)
@app.on_event("startup")
def up():
    db.init(); jobs.sched.start()
    for c in db.rows("select id,settings from company"): jobs.schedule(c["id"], {**DEF, **json.loads(c["settings"] or "{}")})
def co(cid):
    r = db.rows("select * from company where id=?", (cid,))
    if not r: raise HTTPException(404)
    return r[0]
@app.post("/api/company")
def new(d: dict = Body(...)):
    cid = db.run("insert into company(name,url,settings) values(?,?,?)", (d["name"], d["url"], json.dumps(DEF))); jobs.schedule(cid, DEF); return {"id": cid}
@app.get("/api/health")
def health(): return llm.status()
@app.get("/api/company/{cid}/stats")
def stats(cid: int):
    q = lambda w: db.rows(f"select count(*) n from {w}", (cid,))[0]["n"]
    return {"sources": q("source where status='approved' and company_id=?"), "proposed": q("source where status='proposed' and company_id=?"), "records": q("item where company_id=?"),
            "analysed": q("item where analysis is not null and company_id=?"), "briefs": q("brief where kind='weekly' and company_id=?"), "qa": q("qa where company_id=? and (answer is not null or skipped=1)")}
@app.get("/api/companies")
def companies(): return db.rows("select id,name,url from company")
@app.post("/api/company/{cid}/research")
def research(cid: int): co(cid); return discovery.research(cid)
@app.get("/api/company/{cid}")
def get_co(cid: int): return co(cid)
@app.put("/api/company/{cid}/profile")
def put_profile(cid: int, p: dict = Body(...)): db.run("update company set profile=? where id=?", (json.dumps(p), cid)); return {"ok": 1}
@app.get("/api/company/{cid}/interview")
def iq(cid: int): return {"next": interview.next_question(co(cid)), "qa": db.rows("select * from qa where company_id=? order by idx", (cid,))}
@app.post("/api/company/{cid}/interview/answer")
def ia(cid: int, d: dict = Body(...)): interview.answer(co(cid), d["idx"], d.get("answer", ""), d.get("skip", False)); return {"ok": 1}   # also used to edit later
@app.post("/api/company/{cid}/stack/build")
def build(cid: int): co(cid); return {"added": discovery.build_stack(cid)}
@app.post("/api/company/{cid}/context-change")
def ctx(cid: int, d: dict = Body(...)): return discovery.reassess(cid, d["change"])
@app.get("/api/company/{cid}/sources")
def sources(cid: int): return db.rows("select * from source where company_id=? order by category,status", (cid,))
@app.post("/api/company/{cid}/sources")
def add_src(cid: int, d: dict = Body(...)):
    db.run("insert or ignore into source(company_id,category,kind,name,url,reason,status,credibility) values(?,?,?,?,?,?,?,?)", (cid, d["category"], d.get("kind", "page"), d["name"], d["url"], d.get("reason", "Added manually"), "approved", discovery.cred(d["url"]))); return {"ok": 1}
@app.post("/api/source/{sid}/{status}")
def set_status(sid: int, status: str): db.run("update source set status=? where id=?", (status, sid)); return {"ok": 1}   # approved|rejected|flagged
@app.delete("/api/source/{sid}")
def del_src(sid: int): db.run("delete from source where id=?", (sid,)); return {"ok": 1}
@app.post("/api/company/{cid}/sources/approve-all")
def approve_all(cid: int): db.run("update source set status='approved' where company_id=? and status='proposed'", (cid,)); return {"ok": 1}
@app.get("/api/source/{sid}/history")
def hist(sid: int): return db.rows("select * from crawl where source_id=? order by id desc limit 30", (sid,))
@app.post("/api/company/{cid}/crawl")
def crawl(cid: int):
    def f(say): r = crawler.crawl_company(cid, say); return {"sources_crawled": len(r), "new_records": sum(r.values())}
    return {"started": jobs.start(cid, "Crawling sources", f)}
@app.post("/api/company/{cid}/analyze")
def an(cid: int): return {"started": jobs.start(cid, "Analysing signals", lambda say: {"signals_analysed": analysis.analyze_company(cid, say=say)})}
@app.get("/api/company/{cid}/feed")
def feed(cid: int, category: str = "", min_score: float = 0, verified: str = "", entity: str = "", since: str = ""):
    out = []
    for r in db.rows("select i.*, s.name sname from item i join source s on s.id=i.source_id where i.company_id=? and i.discovered>=? and i.score>=? and (?='' or i.category=?) order by i.discovered desc limit 300", (cid, since, min_score, category, category)):
        r["a"] = json.loads(r["analysis"]) if r["analysis"] else {}; 
        if verified and r["a"].get("verified") != verified: continue
        if entity and entity.lower() not in (r["a"].get("entity") or "").lower(): continue
        out.append(r)
    return out
@app.post("/api/company/{cid}/upload")
async def upload(cid: int, f: UploadFile = File(...)):
    import pandas as pd; raw = await f.read(); n = f.filename.lower()
    if n.endswith(".csv"): t = pd.read_csv(io.BytesIO(raw)).head(200).to_csv()
    elif n.endswith((".xlsx", ".xls")): t = pd.read_excel(io.BytesIO(raw)).head(200).to_csv()
    elif n.endswith(".pdf"):
        from pypdf import PdfReader; t = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(raw)).pages)
    else: t = raw.decode("utf8", "ignore")
    sid = db.rows("select id from source where company_id=? and kind='upload'", (cid,))[0]["id"]
    r = llm.chat(f"Internal business data from '{f.filename}'. Extract recurring customer objections, lost-deal reasons, product requests, sales patterns, emerging risks — ONLY what the data shows. JSON {{\"findings\":[{{\"title\":\"\",\"evidence\":\"quote/stat from data\"}}]}}\n{t[:9000]}", as_json=True)
    n_ = 0
    for x in r.get("findings", []):
        n_ += crawler._ins(db.conn(), {"company_id": cid, "id": sid, "category": "Internal"}, x["title"], "upload://" + f.filename, x["evidence"], "")
    c = db.conn(); c.commit(); return {"findings": n_}
@app.post("/api/company/{cid}/brief")
def manual_brief(cid: int, full: int = 0):
    def f(say):
        if full: crawler.crawl_company(cid, say); analysis.analyze_company(cid, say=say)
        say("Writing the brief"); return {"brief_id": brief.make_brief(cid)}
    return {"started": jobs.start(cid, "Generating brief", f)}
@app.get("/api/company/{cid}/progress")
def progress(cid: int): return jobs.PROGRESS.get(cid, {"running": False, "msg": "", "error": None, "result": None})
@app.post("/api/company/{cid}/audit")
def manual_audit(cid: int): jobs.audit(cid); return {"ok": 1}
@app.get("/api/company/{cid}/briefs")
def briefs(cid: int): return db.rows("select id,ts,kind from brief where company_id=? order by id desc", (cid,))
@app.get("/api/brief/{bid}")
def one(bid: int): return {"brief": db.rows("select * from brief where id=?", (bid,))[0], "actions": db.rows("select * from action where brief_id=?", (bid,))}
@app.post("/api/action/{aid}/toggle")
def tog(aid: int): db.run("update action set done=1-done where id=?", (aid,)); return {"ok": 1}
@app.get("/api/company/{cid}/jobs")
def jr(cid: int): return db.rows("select * from job_run where company_id=? order by id desc limit 50", (cid,))
@app.put("/api/company/{cid}/settings")
def st(cid: int, d: dict = Body(...)): db.run("update company set settings=? where id=?", (json.dumps(d), cid)); jobs.schedule(cid, {**DEF, **d}); return {"ok": 1}
if os.path.isdir("frontend/dist"):      # production: serve the React build
    app.mount("/assets", StaticFiles(directory="frontend/dist/assets"))
    @app.get("/")
    def home(): return FileResponse("frontend/dist/index.html")
else:
    @app.get("/")
    def home(): return FileResponse("static/index.html")
    app.mount("/static", StaticFiles(directory="static"))
