<div align="center">

<img src="assets/banner.svg" alt="Signal Stack - company intelligence that ends in a Monday Morning Brief" width="100%"/>

<br/>

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-5-646CFF?style=for-the-badge&logo=vite&logoColor=white)](https://vitejs.dev/)
[![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![License](https://img.shields.io/badge/Code-MIT-45d3b8?style=for-the-badge)](#-credits--licences)

[![LLM](https://img.shields.io/badge/LLM-Groq_free_tier-0a0f1a?style=flat-square&labelColor=263049&color=f4694b)](#-ai-analysis--ranking)
[![Cost](https://img.shields.io/badge/Cost-%240-0a0f1a?style=flat-square&labelColor=263049&color=45d3b8)](docs/COST_STATEMENT.md)
[![Docker](https://img.shields.io/badge/Docker-ready-0a0f1a?style=flat-square&labelColor=263049&logo=docker&logoColor=white&color=2496ED)](#-deployment)

**Built by [Shubh Mohan](https://github.com/shubhmohan)** · EDXSO AI Engineer Intern, Assignment 1

</div>

---

## 📚 Table of Contents

- [The Problem](#-the-problem)
- [What It Does](#-what-it-does)
- [Architecture](#-architecture)
- [How It Works](#-how-it-works)
- [Tech Stack](#-tech-stack)
- [Project Structure](#-project-structure)
- [Setup](#-setup)
- [API Reference](#-api-reference)
- [Results & Evidence](#-results--evidence)
- [Deployment](#-deployment)
- [Design Decisions](#-design-decisions)
- [Known Limitations & Roadmap](#-known-limitations--roadmap)
- [Credits & Licences](#-credits--licences)

---

## 🔥 The Problem

Founders track customers, competitors and market changes by hand: newsletters, LinkedIn, competitor sites, Reddit, internal notes. Most "AI news tools" then make it worse with a pile of headlines and no link to business decisions.

- 📰 **Headlines, not decisions.** A summary of articles does not tell a founder what to *do*.
- 🎭 **Fact and opinion get mixed.** AI output often blends what happened with what the model guesses it means.
- 🧩 **One-size-fits-all.** Hard-coded competitor lists and fixed questionnaires do not transfer to a new company.

**Signal Stack takes a company name and URL, interviews the founder, builds a source list *specific to that company*, monitors it, and writes a Monday brief where every claim links to evidence and interpretation is labelled as interpretation.**

---

## ⚡ What It Does

| 1️⃣ | **Researches** the company website and separates *verified facts* (with source URL) from *assumptions* |
| --- | --- |
| 2️⃣ | **Interviews** the founder with 10 adaptive questions, one at a time, generated from the research and earlier answers (skip, edit, follow-ups) |
| 3️⃣ | **Builds a Signal Stack** across **Customers, Competitors, Market, Internal**, each source with a written reason for inclusion |
| 4️⃣ | **Discovers 5-10 competitors/substitutes** and verifies every URL is live and crawl-permitted before proposing it |
| 5️⃣ | **Monitors** approved sources: robots.txt, rate limits, change detection, de-duplication, stored crawl history |
| 6️⃣ | **Analyses** each development: what happened, verified or not, why it matters, opportunity/threat, urgency, suggested action |
| 7️⃣ | **Ranks** signals on relevance, impact, urgency, source credibility, recency and novelty, and explains the ranking |
| 8️⃣ | **Writes the Monday Morning Brief** (10 sections) from stored evidence, with a code-generated source appendix |
| 9️⃣ | **Automates** a weekly brief and a monthly source-health audit, logs every run and shows failures in the dashboard |
| 🔟 | **Re-plans on change**: when the business context changes, it re-scores sources, flags the ones no longer useful and proposes new ones |

<details>
<summary><b>Full feature list 👇</b></summary>

- Company setup, adaptive AI interview and an editable company intelligence profile
- Competitor cards (name, URL, why it matters, threat) generated per company
- Source Manager: add, approve, reject, remove, per-source health and crawl history
- Internal intelligence: upload CSV, Excel, PDF or text; objections, lost-deal reasons and product requests are extracted
- Intelligence Feed: chronological, filter by category, verification, minimum score, competitor, date
- Monday Brief: history, evidence links, action tracking (checkboxes), Markdown export, print/PDF
- Settings: brief day/time, time zone, crawl frequency, scheduled-job log with visible failures
- Background jobs with a live progress banner (crawl, analyse, brief)
- Automatic LLM model fallback when a free-tier limit is reached
- Optional password gate for public deployments

</details>

---

## 🏗️ Architecture

```mermaid
flowchart LR
    U["🧑 Founder<br/>React + Vite"] -->|REST| API["⚡ FastAPI"]
    API --> R["🔎 Research<br/>site crawl → facts vs assumptions"]
    API --> I["🎤 Adaptive interview<br/>10 questions → profile"]
    R --> D["🧭 Source discovery<br/>LLM plan + URL verification"]
    I --> D
    D --> SS["🗂️ Signal Stack<br/>Customers · Competitors · Market · Internal"]
    SS --> C["🕷️ Crawler<br/>robots.txt · rate limit · dedupe"]
    UP["📎 CSV / XLSX / PDF / TXT"] --> A
    C --> DB[("🗄️ SQLite<br/>sources · items · crawls · briefs")]
    DB --> A["🧠 Analysis + ranking<br/>batched LLM, scored in code"]
    A --> B["📰 Monday Brief<br/>evidence-linked"]
    S["⏰ APScheduler<br/>weekly brief · monthly audit"] --> C
    S --> B
    B --> U

    classDef dark fill:#11182a,stroke:#263049,color:#e9edf3;
    classDef accent fill:#0f3d36,stroke:#45d3b8,color:#e9edf3;
    classDef hot fill:#402a24,stroke:#f4694b,color:#e9edf3;
    class U,API,R,I,D,SS,C,UP,S dark;
    class A,B accent;
    class DB hot;
```

<details>
<summary><b>The weekly run, step by step 👇</b></summary>

```mermaid
sequenceDiagram
    autonumber
    participant S as Scheduler / button
    participant C as Crawler
    participant DB as SQLite
    participant L as LLM
    S->>C: crawl approved sources (6 in parallel, 2 s per host)
    C->>DB: new items (de-duplicated) + crawl log
    S->>L: analyse un-analysed items, 6 per call
    L-->>DB: facts, interpretation, scores inputs
    Note over DB: ranking score computed in code
    S->>L: draft summary / opportunities / risks / actions from item ids
    L-->>S: JSON referencing ids only
    S->>DB: save brief (sections + appendix rendered from DB rows)
```

</details>

---

## 🧠 How It Works

<details open>
<summary><b>Interview and profile</b></summary>

Questions are generated one at a time from the research summary, the profile so far and all earlier answers, so no two companies get the same interview and nothing repeats. A vague answer triggers a targeted follow-up. Each answer is merged into a structured profile (business lines, segments, customer problems, differentiators, competitors, market changes, threats, priorities, internal data, decisions to support). Questions can be skipped; answers can be edited later.

</details>

<details>
<summary><b>Source discovery</b></summary>

The LLM proposes competitors, customer-problem queries and market topics from the profile. Each becomes a concrete source: competitor sites, Google News RSS search feeds, Reddit search feeds and credible public pages. Page sources are only proposed if they are reachable **and** allowed by `robots.txt`. Every source stores its reason, category and a domain-based credibility score. Sources start as *proposed*; the founder approves them.

</details>

<details>
<summary><b>Crawling and monitoring</b></summary>

RSS items are de-duplicated across all sources by a hash of the normalised title. Web pages are change-detected by content hash. Requests identify themselves with a bot user-agent, wait at least 2 seconds between hits to the same host, and use a 15 s timeout. Failures are counted per source, so dead sources are visible and feed the monthly audit.

</details>

<details>
<summary><b>AI analysis & ranking</b></summary>

Items are analysed in batches of 6. For each, the model must separate *what happened* (evidence) from *why it matters* (interpretation), label it verified / unverified / rumour, and rate relevance, impact, urgency and evidence strength.

The final rank is computed in code, not by the model:

```
score = 0.25·relevance + 0.20·impact + 0.15·urgency
      + 0.15·source_credibility + 0.10·recency + 0.15·novelty
```

*Recency* decays over about two weeks; *novelty* is one minus the word-overlap with recent items. **Source reliability, evidence strength and strategic relevance are stored as separate fields.** The LLM's ratings are judgements, not proof, and the UI shows the evidence link beside every claim.

</details>

<details>
<summary><b>The Monday Morning Brief</b></summary>

The model only drafts the executive summary, opportunities, risks, actions and watch-list, and may reference item IDs that exist. The category sections and the source appendix (source, link, published date, discovery date, snippet, status) are rendered from database rows, so they cannot contain invented links. If a category has nothing meaningful, the brief says so explicitly.

</details>

---

## 🧰 Tech Stack

| Layer | Tools |
| --- | --- |
| 🐍 **Language** | Python 3.12, JavaScript (ES modules) |
| ⚙️ **Backend** | FastAPI, Uvicorn, APScheduler, SQLite (WAL mode) |
| 🕷️ **Collection** | httpx, BeautifulSoup4, feedparser, `urllib.robotparser` |
| 📎 **Internal data** | pandas, openpyxl, pypdf |
| 🧠 **AI** | Any OpenAI-compatible endpoint: Groq free tier (used), Gemini free tier or local Ollama |
| 🎨 **Frontend** | React 18, Vite 5, lucide-react, react-markdown, hand-written CSS |
| 📦 **Packaging** | Docker (multi-stage: builds the UI, serves it from FastAPI) |

---

## 📁 Project Structure

```
Signal_Stack/
├── app/
│   ├── main.py          # FastAPI routes, error handler, password gate, serves the UI
│   ├── db.py            # SQLite schema + helpers (WAL, demo-data seeding)
│   ├── llm.py           # LLM client: .env loading, retries, model fallback, JSON repair
│   ├── discovery.py     # research, Signal Stack builder, context-change re-assessment
│   ├── interview.py     # adaptive question generation + profile merging
│   ├── crawler.py       # robots.txt, rate limits, RSS/page collection, dedupe, change detection
│   ├── analysis.py      # batched analysis + ranking formula
│   ├── brief.py         # Monday Brief generator
│   └── jobs.py          # APScheduler jobs, background runner, progress, monthly audit
├── frontend/            # React + Vite dashboard (src/pages: Home, Interview, Profile, Stack, Feed, Brief, Settings)
├── static/              # minimal fallback UI used if the React build is absent
├── docs/                # technical documentation, cost statement, submission checklist
├── demo_data/           # optional demo DB snapshot (restored on hosts with ephemeral disks)
├── Dockerfile · render.yaml · requirements.txt · .env.example
└── README.md
```

---

## 🛠️ Setup

<details open>
<summary><b>Run locally (Windows PowerShell shown) 👇</b></summary>

**1. Get a free LLM key** at [console.groq.com](https://console.groq.com), then create `.env` in the project root:

```
LLM_BASE_URL=https://api.groq.com/openai/v1
LLM_API_KEY=gsk_your_key
LLM_MODEL=openai/gpt-oss-120b
LLM_FAST_MODEL=llama-3.1-8b-instant
```

**2. Install and start the backend:**

```powershell
pip install -r requirements.txt
python -m uvicorn app.main:app --port 8000
```

**3. Frontend.** Either build once and use a single URL:

```powershell
cd frontend
npm install
npm run build          # FastAPI then serves the UI at http://localhost:8000
```

or run the dev server (second terminal): `npm run dev` → http://localhost:5173

**4. Reproduce the demo:** *Overview → create company → Run full pipeline* (or the steps one by one), then open *Monday Brief*. For the interview, use the *AI Interview* tab before building the Signal Stack so the sources reflect your answers.

</details>

<details>
<summary><b>Environment variables</b></summary>

| Variable | Default | Purpose |
| --- | --- | --- |
| `LLM_BASE_URL` | `http://localhost:11434/v1` | OpenAI-compatible endpoint (Groq, Gemini, Ollama) |
| `LLM_API_KEY` | `ollama` | Provider key |
| `LLM_MODEL` | `llama3.1:8b` | Main model (interview, discovery, brief) |
| `LLM_FAST_MODEL` | *(none)* | Cheaper model for bulk analysis |
| `LLM_FALLBACK_MODELS` | Groq chain | Comma list tried when a model hits its limit |
| `DB_PATH` | `signalstack.db` | SQLite file |
| `SEED_DB` | *(none)* | Snapshot copied to `DB_PATH` if it does not exist |
| `APP_PASSWORD` | *(none)* | Enables HTTP Basic protection of the whole app |
| `PORT` | `10000` (Docker) | Port inside the container |

</details>

---

## 🔌 API Reference

Interactive docs at `/docs` while the server runs. All paths are under `/api`.

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/health` | LLM provider/model status (open even with a password) |
| `POST` | `/company` · `GET /companies` | Create / list companies |
| `POST` | `/company/{id}/research` | Research website → facts vs assumptions |
| `GET` · `POST` | `/company/{id}/interview` · `/interview/answer` | Next question / save, skip or edit an answer |
| `PUT` | `/company/{id}/profile` | Edit the intelligence profile |
| `POST` | `/company/{id}/stack/build` | Generate competitors and sources |
| `POST` | `/company/{id}/context-change` | Re-assess the stack after a business change |
| `GET` · `POST` | `/company/{id}/sources` | List / add sources (`/sources/approve-all`, `/source/{sid}/{status}`, `DELETE /source/{sid}`, `/source/{sid}/history`) |
| `POST` | `/company/{id}/crawl` · `/analyze` · `/brief?full=1` | Start a background job |
| `GET` | `/company/{id}/progress` | Live progress of the running job |
| `GET` | `/company/{id}/feed` | Filterable intelligence feed |
| `POST` | `/company/{id}/upload` | Analyse an internal CSV / XLSX / PDF / TXT |
| `POST` | `/company/{id}/audit` | Run the source-health audit now |
| `GET` | `/company/{id}/briefs` · `/brief/{bid}` | Brief history / one brief with actions |
| `GET` · `PUT` | `/company/{id}/jobs` · `/settings` | Job log / schedule settings |

---

## 📊 Results & Evidence

> Fill this table from your own runs before submitting. Numbers must match what the app shows (Overview page + Source Manager).

| Requirement | Target | Achieved |
| --- | --- | --- |
| Fully configured company (MeetUniversity) | 1 | _fill_ |
| Additional companies (different industries) | 2 | _fill_ |
| Approved sources for MeetUniversity | ≥ 20 | _fill_ |
| Competitor profiles | 5-10 | _fill_ |
| Collected intelligence records (all demos) | ≥ 30 | _fill_ |
| Briefs generated (one per company) | 3 | _fill_ |
| Context-change test | 1 | _fill_ |

Screenshots and sample briefs live in `docs/evidence/` and `docs/sample_reports/`.

---

## 🚀 Deployment

The app is one container (API + UI) with a SQLite file and an in-process scheduler. That makes **where it runs** matter:

| Option | Cost | Data kept? | Scheduler runs? | Notes |
| --- | --- | --- | --- | --- |
| **Your machine + free tunnel** | free | yes | while the PC is on | Best for the demo recording. Build the UI, run `uvicorn`, then `cloudflared tunnel --url http://localhost:8000` for a public link. |
| **Render free web service** | free | **no** (ephemeral disk) | only while awake | Sleeps after 15 idle minutes and wakes in about a minute. Use `SEED_DB` to restore demo data, and an uptime pinger to keep it awake. |
| **Always-on VM / paid host** | varies | yes | yes | Right choice for real use. Same Dockerfile. |

<details>
<summary><b>Deploy on Render (free) 👇</b></summary>

1. Finish your demos locally, then copy `signalstack.db` to `demo_data/signalstack_demo.db` and commit it. It holds only collected public data, never your API key.
2. Push the repo to GitHub.
3. In Render: **New → Blueprint**, pick the repo (it reads `render.yaml`).
4. In the dashboard set `LLM_API_KEY` (your Groq key) and `APP_PASSWORD` (protects your Groq quota from strangers).
5. Open the URL (username: anything, password: `APP_PASSWORD`).
6. Optional: point a free uptime pinger (UptimeRobot, cron-job.org) at `/api/health` every 10 minutes so the scheduler keeps running.

Free-tier consequences, stated honestly: data created after deploy is lost when the service sleeps or restarts; the restored snapshot is what visitors see. The first request after sleep takes about a minute.

</details>

<details>
<summary><b>Docker 👇</b></summary>

```bash
docker build -t signal-stack .
docker run -p 10000:10000 --env-file .env -v signal-data:/data -e DB_PATH=/data/signalstack.db signal-stack
```

</details>

---

## 🧭 Design Decisions

- **Evidence-first.** The brief's category sections and appendix come from database rows; the LLM can only reference item IDs that exist.
- **Fact and interpretation are separate fields** in storage and in the UI.
- **Scores are computed in code** from stored components; the LLM supplies ratings, not the final rank. Reliability, evidence strength and relevance are never merged into one "confidence".
- **Public feeds over scraping.** Google News and Reddit RSS give real, linkable evidence without bypassing anything; pages are only fetched when `robots.txt` allows.
- **Background jobs with progress** so long runs never freeze the UI.
- **SQLite + in-process scheduler** keep the project free and runnable with two commands; the cost is the hosting caveat above.
- **Provider-agnostic LLM client** so the free tier can change without code changes.

---

## 🔭 Known Limitations & Roadmap

**Limitations**

- Free LLM tiers have per-model daily token caps; heavy re-runs can exhaust them (the app falls back to other models and reports when all are used).
- Evidence strength, relevance and the verified flag are LLM judgements from the stored snippet, not independent fact-checking.
- Reddit and some sites may rate-limit or block; such sources show as *failing* in Source Health.
- The scheduler lives inside the server process; if the host sleeps, scheduled runs are missed.
- The feed does not yet filter by impact or relevance separately, the Source Manager does not list duplicate groups, and the brief has Markdown/print export but no email sending.
- Customer-language clustering and sentiment trends are not implemented yet.

**Roadmap**

- [ ] Persistent hosted database (Postgres) and an external scheduler
- [ ] Customer-theme clustering and sentiment over time
- [ ] Email delivery of the brief
- [ ] Second-source corroboration to raise or lower *verified* status by rule
- [ ] Impact/relevance feed filters and a duplicate-source view

---

## 🙏 Credits & Licences

- Built for the **EDXSO AI Engineer Intern** screening (Assignment 1: Signal Stack).
- [Groq](https://groq.com) free-tier inference; [FastAPI](https://fastapi.tiangolo.com), [APScheduler](https://apscheduler.readthedocs.io), [feedparser](https://github.com/kurtmckee/feedparser), [BeautifulSoup](https://www.crummy.com/software/BeautifulSoup/), [React](https://react.dev), [Vite](https://vitejs.dev).
- Collected content belongs to its publishers. Signal Stack stores short snippets and links for personal, educational analysis and respects `robots.txt` and rate limits.

The code is MIT licensed (see [`LICENSE`](LICENSE)).

---

<div align="center">

**Built by [Shubh Mohan](https://github.com/shubhmohan)**

⭐ **If this project helped you, consider giving it a star!** ⭐

</div>
