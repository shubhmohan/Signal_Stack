# Signal Stack — Technical Documentation
**EDXSO AI Engineer Intern · Assignment 1** · Author: Shubh Mohan

## 1. Goal and approach
Signal Stack turns a company name and URL into a continuously monitored intelligence system that ends in a Monday Morning Brief. The design rule behind every component: **the AI may interpret evidence, but evidence itself is always collected by code, stored with a link, and shown separately from interpretation.** Nothing in the brief can reference a source that is not in the database.

## 2. Architecture
| Layer | Implementation | Justification |
| --- | --- | --- |
| UI | React 18 + Vite dashboard | Dynamic, one page per workflow stage; built once and served by FastAPI |
| API | FastAPI (Python 3.12) | Typed routes, background threads, easy to run with two commands |
| Storage | SQLite (WAL mode) | Free, zero-config, safe for parallel crawler threads |
| Collection | httpx, BeautifulSoup, feedparser, `robotparser` | Open-source; polite, auditable crawling |
| AI | OpenAI-compatible client (Groq free tier) | Provider-agnostic; free; model fallback |
| Scheduling | APScheduler (in-process) | Free, no external infrastructure |

Flow: *research → interview → Signal Stack → approve → crawl → analyse/rank → brief*, plus a monthly audit. Long steps run as background jobs; the UI polls `/progress`.

**Data model (SQLite):** `company` (research, profile, settings JSON) · `qa` (interview) · `source` (category, kind, url, reason, status, credibility, health, fail_count) · `item` (title, url, snippet, published, discovered, hash, category, analysis JSON, score) · `crawl` (per-run result per source) · `brief` (weekly or audit markdown) · `action` (trackable actions) · `job_run` (scheduler/manual job log with failures).

## 3. Company understanding and the adaptive interview
*Research.* The homepage plus up to four internal pages (about, pricing, product, blog, etc., if robots-permitted) are fetched. The LLM returns `facts` (each with the source URL, allowed only if stated in the page text) and `assumptions` (everything inferred). The UI shows them separately.

*Interview.* Question *n* of 10 is generated from the research, the profile so far and all earlier Q&A, with a list of areas to cover (revenue, segments, unmet needs, differentiation, competitors, market change, threats, 6–12-month priorities, internal data, decisions to support). Prompts forbid repeats and request a targeted follow-up when the previous answer was vague. One question is shown at a time; any can be skipped as confidential; answers can be edited later. After each answer the profile is re-merged into structured fields, which later steps use as context.

## 4. Source discovery
`build_stack` gives the LLM the research, profile and interview answers and asks for: 5–10 competitors/substitutes (name, URL, why, threat); 6–8 *customer-problem queries* (phrases real customers use); 6–8 *market topics* (regulatory, industry, economic, technology); and a few credible public pages. These are turned into sources:

| Category | Source kinds created | Reason stored |
| --- | --- | --- |
| Competitors | competitor site (page) + Google News RSS query on launches/pricing/partnerships/funding | LLM's "why" + threat |
| Customers | Reddit search RSS + Google News RSS for each problem phrase | which customer problem it observes |
| Market | Google News RSS per topic + credible public pages | why the topic can affect the business |
| Internal | upload source (CSV/XLSX/PDF/TXT) | founder-supplied data |

*Quality gates.* A page source is proposed only if the URL responds with status < 400 **and** `robots.txt` allows the bot. Unknown URLs are dropped, not guessed. Each source gets a domain-based credibility prior (gov/edu 0.85, own/company sites 0.65, news aggregators 0.6, forums 0.4). Sources start as *proposed* and become active when the founder approves them. Because nothing is hard-coded, a different company produces a different interview, competitor list, queries and Signal Stack.

*Context change.* `reassess` updates the profile with the described change, asks the LLM to re-rate every existing source (0–1) against the new context, marks those below 0.35 as *flagged*, then runs discovery again (excluding existing URLs) to propose new sources. The UI shows what was flagged and what was added.

## 5. Crawling and monitoring
- **Politeness:** bot user-agent; `robots.txt` checked and cached per host for page sources; at least 2 s between requests to the same host (enforced with a per-host lock, so parallel threads cannot violate it); 15 s timeout. No authentication or technical protection is bypassed.
- **Parallelism:** 6 worker threads across different hosts; each thread uses its own SQLite connection (WAL, 30 s busy timeout).
- **Collection:** RSS entries are parsed with feedparser (title, link, summary, published date). Pages are reduced to text and change-detected by content hash; a new/changed page creates one "Page change" item.
- **De-duplication:** items are unique on `(company_id, hash(normalised title))`, so the same story from several feeds is stored once.
- **History and health:** every crawl writes a `crawl` row (ok, new items, note). Consecutive failures increment `fail_count`, and sources show *ok* or *failing* in the Source Manager.
- **Internal intelligence:** uploads are parsed (pandas/openpyxl/pypdf), capped, and sent to the LLM with the instruction to report only recurring objections, lost-deal reasons, product requests and risks that the data shows, each with an evidence quote; these become `Internal` items.

## 6. Analysis and ranking
Unanalysed items (up to 30 per run, newest first) are analysed **6 per LLM call** with a shared compact company context. For each item the model must return: *what_happened* (a fact stated in the evidence), *verified* (verified / unverified / rumour), *evidence_strength*, *relevance*, *impact*, *urgency* (all 0–1), *business_area*, *type* (opportunity / threat / neutral), *why_it_matters* (explicitly interpretation), *suggested_action* and *entity* (competitor name). Generic news is instructed to receive relevance < 0.3. Missing or malformed fields are normalised in code.

The rank is computed **in code** from separate components:

```
score = 0.25·relevance + 0.20·impact + 0.15·urgency
      + 0.15·source_credibility + 0.10·recency + 0.15·novelty
recency = exp(−age_days / 14)          novelty = 1 − max word-overlap with recent titles
```

Three measures are kept apart and shown in the brief: **source reliability** (domain prior), **evidence strength** (how well the snippet supports the claim) and **strategic relevance** (fit to this company). The model's numbers are judgements, not proof that an event is true; each item shows its evidence link and a short "why ranked" explanation naming the top-contributing factors.

## 7. The Monday Morning Brief
Qualifying items are those discovered in the window (default 7 days) with score ≥ 0.35 and relevance ≥ 0.3. One LLM call receives a compact list of these items (id, category, fact, type, area, suggested action) and returns JSON: executive summary (max 5), opportunities, risks, actions (with owner role and priority) and a watch-list — **each referencing item ids**. The program then renders the 10 required sections:

1. Executive Summary 2–5. Customer / Competitor / Market / Internal sections (each item shows evidence, interpretation, rank rationale and the three separate measures) 6. Opportunities 7. Risks 8. Actions (saved to a trackable checklist) 9. Watch list 10. Source Appendix (source, link, published date, discovery date, snippet, status/reliability).

Sections 2–5 and 10 are produced from database rows, not by the model. A category with no qualifying items prints an explicit "no meaningful development" statement; the opportunities section notes when fewer than three are supported by evidence instead of inventing any.

## 8. Scheduling and automation
| Process | Trigger | Steps |
| --- | --- | --- |
| **Weekly brief** | cron: day, time, time zone (Settings) | crawl approved sources → analyse new items → generate and save brief |
| **Crawl** | interval (hours, Settings) | collect new items between briefs |
| **Monthly audit** | cron: 1st of month 03:00 (company time zone) | dead URLs (≥ 3 consecutive failures), duplicates (same host + path), inactive sources (no new items in 60 days), declining relevance (average score < 0.3 over ≥ 5 analysed items), newly discovered sources (proposed), recommendations → saved as an audit report |

Jobs are re-registered when settings change. Every run (scheduled or manual) is written to `job_run`; failures are shown in red in Settings. Manual triggers exist for crawl, analysis, brief ("fast" or "refresh data + generate") and audit. Manual runs execute in a background thread with a live progress message.

## 9. Reliability
- **Free-tier LLM limits:** calls are batched (≈ 5 instead of 30); short rate-limit waits are retried; if a model's limit needs a long wait it is marked exhausted and the client switches to the next model in a fallback chain (and discovers available models if needed); a clear error appears only if all are exhausted.
- **Reasoning cost:** `reasoning_effort=low` for gpt-oss models; a cheaper fast model for bulk analysis.
- **Invalid output:** JSON mode, one "reply with valid JSON" retry, and code-side normalisation of missing fields.
- **Partial progress:** each analysed item is committed immediately, so an interrupted run loses nothing.
- **Visibility:** friendly API errors, source health, crawl history, job log, and an LLM status chip in the sidebar.
- **Public deployment:** optional HTTP Basic password (`APP_PASSWORD`) so strangers cannot consume the LLM quota; optional `SEED_DB` snapshot restored after an ephemeral disk is wiped.

## 10. Requirement coverage and honest gaps
| Area | Status |
| --- | --- |
| Company setup, research with facts vs assumptions | Implemented |
| 10-question adaptive interview, skip, edit, editable profile | Implemented |
| Four-category Signal Stack with reasons, competitor discovery | Implemented |
| Crawler: robots.txt, rate limits, change detection, dedupe, history | Implemented |
| Analysis, ranking with separate reliability/evidence/relevance | Implemented |
| 10-section brief, history, evidence, action tracking, Markdown/print export | Implemented |
| Weekly + monthly automation, failure log, manual trigger | Implemented |
| Context-change reassessment | Implemented |
| Internal CSV/XLSX/PDF/TXT intake | Implemented |
| Feed filters (category, verification, score, competitor, date) | Implemented; separate impact/relevance filters not yet |
| Source Manager duplicate list | Detected in audit; no dedicated screen yet |
| Customer-language clustering / sentiment trend | Not yet (items are listed individually) |
| Email delivery | Not yet (Markdown/print export only) |
| Persistent hosted scheduler | Runs while the server runs; free hosts that sleep miss runs |

## 11. Ethics and compliance
Respects `robots.txt` and rate limits, identifies itself, uses public feeds, stores only short snippets and links, never bypasses logins or protections, and discloses limits in the README and cost statement.
