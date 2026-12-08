import sqlite3, os, json
DB = os.getenv("DB_PATH", "signalstack.db")
def conn():
    c = sqlite3.connect(DB, timeout=30, check_same_thread=False); c.row_factory = sqlite3.Row; c.execute("pragma journal_mode=wal"); return c
SCHEMA = """
create table if not exists company(id integer primary key, name, url, research text, profile text default '{}', settings text default '{}');
create table if not exists qa(id integer primary key, company_id int, idx int, question text, area text, answer text, skipped int default 0);
create table if not exists source(id integer primary key, company_id int, category, kind, name, url, reason, status default 'proposed',
  credibility real default .5, relevance real default .5, health default 'new', last_checked, fail_count int default 0, UNIQUE(company_id,url));
create table if not exists item(id integer primary key, company_id int, source_id int, title, url, snippet, published, discovered, hash, category,
  analysis text, score real default 0, UNIQUE(company_id,hash));
create table if not exists crawl(id integer primary key, source_id int, ts, ok int, n_new int, note);
create table if not exists brief(id integer primary key, company_id int, ts, kind default 'weekly', markdown);
create table if not exists action(id integer primary key, brief_id int, text, owner, priority, done int default 0);
create table if not exists job_run(id integer primary key, company_id int, job, ts, ok int, note);
"""
def init():
    seed = os.getenv("SEED_DB")                    # ephemeral hosts (Render free): restore the saved demo data after every wake-up
    if seed and os.path.exists(seed) and not os.path.exists(DB):
        import shutil; shutil.copy(seed, DB)
    c = conn(); c.executescript(SCHEMA); c.commit()
def rows(sql, a=()):
    return [dict(r) for r in conn().execute(sql, a).fetchall()]
def run(sql, a=()):
    c = conn(); cur = c.execute(sql, a); c.commit(); return cur.lastrowid
