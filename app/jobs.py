import json, datetime as dt, traceback, threading
from urllib.parse import urlparse
from apscheduler.schedulers.background import BackgroundScheduler
from . import crawler, analysis, brief, discovery
from .db import rows, run
sched = BackgroundScheduler()
PROGRESS = {}
def start(cid, name, fn):
    """Run fn(say) in a background thread; UI polls /progress. Returns False if a job is already running."""
    p = PROGRESS.get(cid)
    if p and p.get("running"): return False
    PROGRESS[cid] = {"running": True, "msg": name + "…", "error": None, "result": None, "name": name}
    def w():
        try: PROGRESS[cid]["result"] = fn(lambda m: PROGRESS[cid].update(msg=m)); ok, note = 1, str(PROGRESS[cid]["result"])
        except Exception as e: PROGRESS[cid]["error"] = str(e)[:400]; ok, note = 0, str(e)[:300]
        PROGRESS[cid]["running"] = False; run("insert into job_run(company_id,job,ts,ok,note) values(?,?,?,?,?)", (cid, "manual:" + name, crawler.now(), ok, note[:300]))
    threading.Thread(target=w, daemon=True).start(); return True
def logged(job, cid, fn):
    try: note = fn(); run("insert into job_run(company_id,job,ts,ok,note) values(?,?,?,?,?)", (cid, job, crawler.now(), 1, str(note)[:300]))
    except Exception: run("insert into job_run(company_id,job,ts,ok,note) values(?,?,?,?,?)", (cid, job, crawler.now(), 0, traceback.format_exc()[-300:]))
def weekly(cid):
    def f():
        crawler.crawl_company(cid); n = analysis.analyze_company(cid); return f"analysed {n}, brief #{brief.make_brief(cid)}"
    logged("weekly_brief", cid, f)
def crawl_only(cid): logged("crawl", cid, lambda: crawler.crawl_company(cid))
def audit(cid):
    def f():
        issues = {"dead": [], "duplicates": [], "inactive": [], "declining_relevance": []}; seen = {}
        for s in rows("select * from source where company_id=? and kind!='upload'", (cid,)):
            if s["fail_count"] >= 3: issues["dead"].append(s["name"])
            k = urlparse(s["url"]).netloc + urlparse(s["url"]).path
            if k in seen and s["kind"] == "page": issues["duplicates"].append(s["name"])
            seen[k] = 1
            last = rows("select max(ts) t from crawl where source_id=? and n_new>0", (s["id"],))[0]["t"]
            if s["last_checked"] and (not last or last < (dt.datetime.utcnow() - dt.timedelta(days=60)).isoformat()): issues["inactive"].append(s["name"])
            avg = rows("select avg(score) a, count(*) n from item where source_id=? and analysis is not null", (s["id"],))[0]
            if avg["n"] >= 5 and (avg["a"] or 0) < .3: issues["declining_relevance"].append(s["name"])
        added = discovery.build_stack(cid)
        md = "# Monthly Source-Health Audit\n" + "\n".join(f"## {k}\n" + ("\n".join("- " + x for x in v) or "- none") for k, v in issues.items()) + "\n## Newly discovered (proposed)\n" + ("\n".join("- " + a for a in added) or "- none") + "\n## Recommendation\nRemove dead/duplicate sources; review inactive and low-relevance ones; approve proposed additions."
        run("insert into brief(company_id,ts,kind,markdown) values(?,?,?,?)", (cid, crawler.now(), "audit", md)); return {k: len(v) for k, v in issues.items()}
    logged("monthly_audit", cid, f)
def schedule(cid, st):
    for j in ("weekly", "crawl", "audit"):
        if sched.get_job(f"{j}{cid}"): sched.remove_job(f"{j}{cid}")
    tz = st.get("tz", "UTC"); h, m = st.get("brief_time", "08:00").split(":")
    sched.add_job(weekly, "cron", [cid], id=f"weekly{cid}", day_of_week=st.get("brief_day", "mon"), hour=int(h), minute=int(m), timezone=tz)
    sched.add_job(crawl_only, "interval", [cid], id=f"crawl{cid}", hours=int(st.get("crawl_hours", 24)))
    sched.add_job(audit, "cron", [cid], id=f"audit{cid}", day=1, hour=3, timezone=tz)
