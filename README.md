# 🎯 FitScout

**Proof-first CV fit scorer and job finder: LLM job parsing, embedding retrieval, exact evidence, and golden-set evals in CI.**

[![CI](https://github.com/SimonChumaceroEspada/fitscout/actions/workflows/ci.yml/badge.svg)](https://github.com/SimonChumaceroEspada/fitscout/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-1.3-1C3C3C)](https://github.com/langchain-ai/langgraph)
[![LLM](https://img.shields.io/badge/LLM-Groq%20gpt--oss--120b-F55036)](https://groq.com/)
[![Embeddings](https://img.shields.io/badge/Embeddings-FastEmbed%20bge--small--en--v1.5-FFD21E)](https://github.com/qdrant/fastembed)
[![Postgres](https://img.shields.io/badge/Postgres-pgvector-4169E1?logo=postgresql&logoColor=white)](https://github.com/pgvector/pgvector)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](https://docs.docker.com/compose/)

🎬 **[Demo video](https://simonchumaceroespada.github.io/fitscout/)** · 🚀 **[Live demo](https://fitscout-simon.duckdns.org/)** · 🏗️ **[Architecture](https://simonchumaceroespada.github.io/fitscout/architecture.html)** · 📄 **[Demo script](DEMO.md)** · 🧪 **[Golden set](evals/golden.json)**

FitScout checks what a CV can prove against a job post. It returns a /10 score, the exact evidence lines, the gaps, a short outreach draft, and the parser and scorer used.

---

## 🎬 Demo video

[![Watch the FitScout demo](docs/demo-video.jpg)](https://simonchumaceroespada.github.io/fitscout/)

▶️ **[Watch the 77 second demo (English)](https://simonchumaceroespada.github.io/fitscout/)** · 🇪🇸 **[Versión en español (1:22)](https://simonchumaceroespada.github.io/fitscout/?lang=es)**

Real screen recordings of the live app: CV and JD input, score and evidence, gaps, outreach draft, and the job finder. The player is hosted on GitHub Pages. Prefer a file? Download the [English MP4](https://simonchumaceroespada.github.io/fitscout/videos/fitscout-demo-v3-en.mp4) or the [Spanish MP4](https://simonchumaceroespada.github.io/fitscout/videos/fitscout-demo-v3-es.mp4). The build pipeline is in [demo-video/README.md](demo-video/README.md).

---

## 🧠 AI engineering highlights

| Area | What FitScout does |
| --- | --- |
| **Structured LLM parsing** | Groq `openai/gpt-oss-120b` reads the JD with a strict schema. If the rate limit hits, it falls back to `openai/gpt-oss-20b`, then to an offline parser. The CV is passed to the LLM so the parser uses real CV terms. |
| **LangGraph orchestration** | Real `StateGraph` (`app/graph.py`) with parallel fan-out (`parse_cv`, `parse_jd`, `web_research` -> `match`), conditional routing (`needs_review` -> `judge`), retry loop bounded by `MAX_ITERATIONS`, and `PostgresSaver` checkpointing (`allowed_msgpack_modules` allowlist). |
| **Retrieval + exact verdict** | FastEmbed `bge-small-en-v1.5` retrieves candidate CV lines. The score comes from whole-word checks in a 5-line window, so embeddings narrow the search but never decide the verdict. |
| **Evaluation-driven** | A 20-pair golden set plus 5 real PDF pairs. CI runs `pytest` and the golden set on every push. Calibration comes from printed numbers, not guesses. |
| **Hallucination guard** | Generated text uses an allowlist of words from the CV or the JD. No invented years, employers or stacks. Partial evidence shows as "needs review" and does not count. |
| **Graceful degradation** | Offline parser fallback, optional judge off by default, and the UI always shows the provider (Groq model or offline) and scorer. |
| **Production concerns** | Per-IP rate limiting with proxy awareness, Caddy HTTPS, Docker Compose, memory-only reports for one hour, and no CV written to disk. |

## 🏗️ Architecture

![FitScout architecture](docs/architecture.gif)

The animated diagram shows the request path, LLM parsing, retrieval, exact matching, the API finder and the EC2 deployment. Open the [interactive diagram](https://simonchumaceroespada.github.io/fitscout/architecture.html), or see [docs/architecture.png](docs/architecture.png) for a still image.

## 📸 Screenshots

![Fit report](docs/screen-report.png)

![Jobs for you](docs/screen-jobs.png)

## 💡 Problem

People apply to jobs blindly. A generic match score does not show if the CV proves the requirements. FitScout shows the proof.

## ✨ What it does

- Upload a PDF or paste the CV.
- Paste the job description (JD) and optional company, role, and company URL (for salary and stack research signals).
- See real progress: upload, parse, match, report, done.
- Read the score, evidence, needs review, gaps, CV snapshot, outreach draft and tailored bullets.
- See the provider: Groq model or offline; embeddings or all-lines; judge off or model; exact scorer.

## 📊 Score method

The matcher splits the CV into lines. It checks every 5-line window with whole-word matches. A requirement is covered only when all its term groups appear in the same window. If the words exist somewhere but not together, it is partial (parcial): it shows as needs review and does not count. Coverage (cobertura) is covered requirements divided by total. The embeddings only retrieve candidate lines; the exact match is the verdict.

The parser is an LLM or the offline fallback. The scorer is exact. The optional judge only checks partial evidence and is off by default.

## 🎯 Calibration

- 5 real pairs: Niuro 8/10 fit, Clearpoint 9/10 fit, DualEntry 8/10 fit, CrostAI 4/10 stretch, accounting 0/10 no-fit.
- 20 golden pairs (conjunto de oro): 8 fit at 10/10, 3 stretch at 4/10, 9 no-fit at 0/10. All pass.
- Run `python evals/judge.py` for the 20 pairs or `python evals/judge.py --real` for the 5 PDF pairs.

## ⚡ Quick start

1. Copy `.env.example` to `.env` and set `GROQ_API_KEY`. Without a key the app uses the offline parser and shows the offline badge.
2. Run `docker compose up` and open http://localhost:8000/.
3. Or run locally: `.venv/Scripts/python -m uvicorn app.main:app --port 8000`.

The first request loads the embedding model (bge-small-en-v1.5). Set `USE_EMBEDDINGS=0` to disable it for fast tests.

## 🔌 API

- `GET /health`
- `POST /analyze` JSON: `cv_text`, `jd_text`, `company`, `role`, optional `company_url`. Returns score, evidence, gaps, draft, and `research`.
- `POST /analyze/jobs` form: CV text or PDF, JD, company, role, optional `company_url`. Returns a job id.
- `GET /analyze/jobs/{id}`: real steps and the report.
- `GET /feed`: hunter links from the daily files.
- `POST /finder/jobs` form: CV text or PDF, country, worldwide, max results. Returns API jobs adapted from the CV.
- `GET /`: the one-page UI.

## 🕵️ Hunter feed

The app reads `D:/Hermes/Job1/career-ops-nuevo/data/xray-auto-*.md` and the real hunter folder `fuentes`. Set `XRAY_DIR` and `XRAY_FUENTES_DIR` to change the paths. If no file or no items, the feed says "hunter had no results today" and never crashes. The feed links are scored with the same job API; the 7+ filter uses the scores saved in the browser.

The API finder is separate. It builds search queries from the CV headline, skills, and frequent terms, then reads free APIs. Current providers are Himalayas, Remotive, RemoteOK, and GetOnBoard. It normalizes and deduplicates results. Snippet-only results are pre-checks; paste the full JD for a real score.

## 🔒 Privacy

The CV is sent to Groq for parsing. Job polling state stays in memory for one hour. When `DATABASE_URL` is configured, LangGraph persists graph checkpoints in Postgres via `PostgresSaver` with an explicit msgpack allowlist (`CVProfile`, `Requirement`, `MatchResult`). The app does not write the CV to disk. Do not send CV text to Google's free tier: it uses inputs to improve products.

## 🧰 Stack

LangGraph, FastAPI, pgvector (`PostgresSaver`), FastEmbed bge-small-en-v1.5, Groq `openai/gpt-oss-120b`, Docker, GitHub Actions. The UI is plain HTML, CSS and JavaScript with no build step.

## 🧪 Tests and evals

- `pytest` covers the API, LangGraph contract (`tests/test_graph.py`), company research (`tests/test_research.py`), jobs, feed, report copy, rate limiting, and the 20-pair gate.
- `python evals/judge.py` runs the 20-pair golden set.
- `python evals/judge.py --real` runs the 5 real PDF pairs.
- CI (`.github/workflows/ci.yml`) runs `pytest -q` and `python evals/judge.py` on every push and pull request.

## 💥 What broke

- Groq free tier 8K TPM: the app tries `openai/gpt-oss-20b`, then the offline parser.
- The first parser was too literal and included soft skills: the parser now sees the CV, uses CV terms, and drops soft skills and perks.
- Pure embeddings scored 5/5 for fit and stretch: embeddings are only candidates; the exact 5-line window scores.
- The static JS was cached and the spinner reset: the page is no-store, the CSS and JS are versioned, and the progress list rebuilds only when the step changes.
- The hunter can fail or return only errors: the feed shows the empty state.
- The CV upload was easy to miss: the drop zone now shows "PDF attached", the file name, size, check and "CV ready to analyze".
- Generated text uses an allowlist (lista permitida) of CV or JD words; partial evidence does not count.

## ⚠️ Limits

- The feed links need the full JD for a real score; the row title is a pre-check.
- The score is exact term proof, not a measure of seniority or domain depth.
- The free Groq tier is rate limited. The offline parser is a fallback, not a replacement.

## ☁️ Deploy on EC2

Use the demo stack with Caddy in front:

```bash
docker compose -f docker-compose.ec2.yml up -d --build
```

Caddy gets and renews the HTTPS certificate for the domain in `Caddyfile` and redirects HTTP to HTTPS. The API and the database publish no host ports. Open ports 80 and 443 in the security group.

## 🚦 Rate limit

`/analyze`, `/analyze/jobs` and `/finder/jobs` allow 15 requests per minute per IP. Set `RATE_LIMIT_PER_MIN` to change it, or `0` to turn it off. Behind Caddy, set `TRUST_PROXY=1` so the limit reads `X-Forwarded-For`. Over the limit returns 429.
