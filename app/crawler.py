import httpx, hashlib, time, re, threading, datetime as dt, feedparser, urllib.robotparser as rp
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse, urljoin
from bs4 import BeautifulSoup
from .db import conn
UA = "SignalStackBot/1.0 (business research; honours robots.txt)"
_rob, _last, _locks, _glock = {}, {}, {}, threading.Lock()
now = lambda: dt.datetime.utcnow().isoformat(timespec="seconds")
def allowed(url):
    u = urlparse(url); base = f"{u.scheme}://{u.netloc}"
    if base not in _rob:
        p = rp.RobotFileParser()
        try:
            r = httpx.get(base + "/robots.txt", headers={"User-Agent": UA}, timeout=10)
            p.parse(r.text.splitlines() if r.status_code == 200 else [])
        except Exception: p.parse([])
        _rob[base] = p
    return _rob[base].can_fetch(UA, url)
def get(url):
    host = urlparse(url).netloc
    with _glock: lk = _locks.setdefault(host, threading.Lock())
    with lk:                                                    # >=2s between requests to the SAME host; different hosts run in parallel
        w = 2 - (time.time() - _last.get(host, 0))
        if w > 0: time.sleep(w)
        _last[host] = time.time()
    return httpx.get(url, headers={"User-Agent": UA}, timeout=15, follow_redirects=True)
def text_of(html):
    s = BeautifulSoup(html, "html.parser")
    for t in s(["script", "style", "nav", "footer", "noscript"]): t.decompose()
    return re.sub(r"\s+", " ", s.get_text(" ")).strip()
def check(url):
    """Is URL reachable AND crawl-permitted? Used before a source is proposed."""
    try: return allowed(url) and get(url).status_code < 400
    except Exception: return False
def site_pages(url, n=4):
    out = []; r = get(url); out.append((url, text_of(r.text)))
    s = BeautifulSoup(r.text, "html.parser"); seen = {url}
    for a in s.find_all("a", href=True):
        h = urljoin(url, a["href"])
        if urlparse(h).netloc == urlparse(url).netloc and h not in seen and re.search(r"about|pricing|product|service|blog|students|universit|how", h, re.I) and allowed(h):
            seen.add(h)
            try: out.append((h, text_of(get(h).text)))
            except Exception: pass
        if len(out) > n: break
    return out
def _hash(s): return hashlib.sha1(re.sub(r"\W+", "", s.lower()).encode()).hexdigest()
def _ins(c, src, title, url, snippet, pub):
    try:
        c.execute("insert into item(company_id,source_id,title,url,snippet,published,discovered,hash,category) values(?,?,?,?,?,?,?,?,?)",
                  (src["company_id"], src["id"], title[:300], url, snippet[:600], pub, now(), _hash(title or snippet), src["category"]))
        return 1
    except Exception: return 0   # UNIQUE(company_id,hash) = dedupe across all sources
def crawl_source(src):
    c = conn(); n, ok, note = 0, 1, ""
    try:
        if src["kind"] == "rss":
            f = feedparser.parse(get(src["url"]).text)
            if not f.entries: raise Exception("empty feed")
            for e in f.entries[:25]:
                n += _ins(c, src, e.get("title", ""), e.get("link", src["url"]), text_of(e.get("summary", "")) or e.get("title", ""), e.get("published", ""))
        else:
            if not allowed(src["url"]): raise Exception("blocked by robots.txt")
            r = get(src["url"]); r.raise_for_status(); t = text_of(r.text)
            prev = c.execute("select hash from item where source_id=? and title like 'Page change:%' order by id desc limit 1", (src["id"],)).fetchone()
            h = _hash(t)
            first = c.execute("select 1 from item where source_id=? limit 1", (src["id"],)).fetchone() is None
            if first or not prev or prev["hash"] != h:   # change detection
                s = BeautifulSoup(r.text, "html.parser"); title = (s.title.string if s.title else src["name"]) or src["name"]
                c.execute("insert or ignore into item(company_id,source_id,title,url,snippet,published,discovered,hash,category) values(?,?,?,?,?,?,?,?,?)",
                          (src["company_id"], src["id"], "Page change: " + title.strip()[:200], src["url"], t[:600], "", now(), h, src["category"])); n = 1
    except Exception as ex: ok, note = 0, str(ex)[:200]
    c.execute("insert into crawl(source_id,ts,ok,n_new,note) values(?,?,?,?,?)", (src["id"], now(), ok, n, note))
    c.execute("update source set last_checked=?, health=?, fail_count=case when ? then 0 else fail_count+1 end where id=?",
              (now(), "ok" if ok else "failing", ok, src["id"]))
    c.commit(); return n
def crawl_company(cid, say=lambda m: None):
    srcs = [dict(r) for r in conn().execute("select * from source where company_id=? and status='approved' and kind!='upload'", (cid,))]
    done = [0]
    def one(s):
        n = crawl_source(s); done[0] += 1; say(f"Crawled {done[0]}/{len(srcs)} sources"); return s["name"], n
    with ThreadPoolExecutor(6) as ex: return dict(ex.map(one, srcs))
