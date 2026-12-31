# CV Fit Research Agent - Build Plan

## Goal (1 sentence)
A web app where Simon pastes a job post + uploads his CV and gets a fit score with proof lines.

## Phase 1 - Walking skeleton (day 1)
- [x] Repo + `docker-compose.yml` (api + pgvector), `GET /health` returns ok.
- [x] `POST /analyze` accepts CV text + JD text, returns fake score (hardcoded 0). Proves plumbing.

## Phase 2 - Real matching (days 2-3)
- [x] JD parse node: requirements, perks excluded, Groq strict JSON + offline fallback.
- [x] CV parse node: skills and years sections.
- [x] Atomic requirement checks + exact word-boundary match in a 5-line context window.
- [x] Embeddings only retrieve candidate CV lines. Cosine alone is not a verdict.
- [x] First calibration on 3 real pairs: fit 0.80, stretch 0.40, unfit 0.00.
- [x] Calibrate on 5 golden pairs (fit and unfit), print numbers.
- [x] LLM judge for partial evidence when a provider key is present (optional `JUDGE_PARTIALS` flag).

Calibration finding (2026-11-19): bge-small-en-v1.5 + cosine at tau 0.60 gave 5/5 for both a fit role and a DevOps stretch role. Exact window matching on the 5 golden pairs: Niuro 0.80 fit, Clearpoint 0.90 fit, DualEntry 0.80 fit, CrostAI 0.40 stretch, accounting 0.00 no-fit. All bands pass. Use exact checks for the score. Embeddings are candidate retrieval only. Partial evidence shows as "needs review" and does not count.

CV parser + retrieval (2026-11-19): `parse_cv` extracts skills from a fixed lexicon and only years found in the CV. `CVRetriever` uses bge-small-en-v1.5 to propose candidate lines. Exact term hits are always added, so retrieval cannot hide proof. `USE_EMBEDDINGS=0` disables it for fast tests. Golden set with embeddings on and off: 8, 9, 8, 4, 0 (all bands pass).

Provider decision (2026-11-19): Groq `openai/gpt-oss-120b` for the JD parser and the partial judge. Free tier: 30 RPM, 1K RPD, 8K TPM, 200K TPD, strict JSON schema, no training by default, ZDR available. Fallback model: `openai/gpt-oss-20b` for parser and judge. `qwen/qwen3.8-27b` is a preview model, so it is not used. Google `gemini-3.5-flash-lite` is a JD-only fallback; never send CV text to Google's free tier because it uses inputs to improve products and says do not submit personal data. Set `GROQ_API_KEY` in `.env`; without it the app uses the offline parser and shows the offline badge.

## Phase 3 - Eval gate + UI (days 4-5)
- [x] 20 golden pairs JSON + judge script; GitHub Action blocks merge on score drop.
- [x] Simple page: paste boxes, score bar, evidence lines, outreach draft.
- [x] Live progress map on the main page: real API events for parse, match and report. No fake timers.
- [x] Deploy to AWS EC2 free tier, post live link. (`https://fitscout-simon.duckdns.org/`)

## Phase 4 - Hybrid wiring (day 6, reuses existing hunter)
- [x] Read items from `D:/Hermes/Job1/career-ops-nuevo/data/xray-auto-*.md` (already generated daily by `xray_hunter.py`, do NOT rewrite discovery).
- [x] Score each item through `/analyze`, keep fit 7+ only.
- [x] Handle hunter failures gracefully (Yahoo backend times out often): empty input = show message, never crash.

## Done means
Live link + README (problem, link, score method, what broke) + CI green + 90s demo video.
