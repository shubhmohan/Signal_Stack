# Cost Statement

**Total cost of building and running the demonstration: $0.** No paid API, paid scraping service or paid AI service is used.

| Component | What is used | Cost | Limits to know |
| --- | --- | --- | --- |
| LLM inference | Groq free tier through an OpenAI-compatible endpoint (`openai/gpt-oss-120b`, `llama-3.1-8b-instant` and fallbacks) | Free | Per-model requests/minute and tokens/day caps (see your Groq console → Limits). The app batches calls, retries short waits, falls back to other models and reports when all are exhausted. Alternatives with no code change: Gemini free tier, local Ollama. |
| News / market signals | Google News RSS search feeds | Free, no key | Public feeds; headline + snippet + link only. |
| Customer-language signals | Reddit search RSS | Free, no key | May rate-limit or block; failures show as source health "failing". |
| Web pages | Direct fetch of public pages | Free | Only if `robots.txt` allows; ≥ 2 s between requests per host. |
| Backend / DB | FastAPI, SQLite, APScheduler (open source) | Free | SQLite is a single file; scheduler runs inside the server process. |
| Frontend | React, Vite, lucide-react, react-markdown (open source) | Free | None. |
| Hosting (demo) | Local machine + free tunnel, or Render free web service | Free | Render free sleeps after 15 idle minutes, has an ephemeral disk and shares 750 instance-hours per month; scheduled jobs and new data do not survive sleep. |

## Why these choices
Open-source libraries and free public feeds keep the system reproducible by anyone with a free Groq key. The LLM client is provider-agnostic so a change in free-tier terms does not require code changes.

## Responsible use
No authentication or technical protection is bypassed. Pages are fetched only when permitted by `robots.txt`; requests identify themselves with a bot user-agent and are rate-limited.
