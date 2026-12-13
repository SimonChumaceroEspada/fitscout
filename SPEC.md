# CV Fit Research Agent - Build Spec

## One-liner
Upload CV + paste JD (+ optional company URL) → cited fit report with score, gaps and outreach draft in ~20 seconds.

## Why this one
- Eats the daily workflow: every job card in the hunt runs through it.
- Demos live on the real hunt (dogfooding reviewers love).
- Closes 3 measured gaps in one repo: LangGraph agents (#1, 102 JD mentions), AWS/cloud (#2, 86 mentions), Docker + CI (#4).

## Pipeline
1. **Inputs:** `CV.pdf` upload, JD text paste, optional company URL (firm/careers site, scraped for stack, clients, salary signals).
2. **LangGraph research nodes (parallel):** parse CV (skills/years/stack) → parse JD with Groq strict JSON (requirements/band/location, perks excluded; offline fallback) → web research (salary, hiring posts) → hybrid match (exact word-boundary checks in a 5-line window; embeddings retrieve candidate lines; optional Groq judge for partial evidence).
- State schema: `app/state.py` declares every node output before use: `cv_profile`, `requirements`, `provider`, `results`, `score`, `coverage`, `judge`, `retrieval`, `note`.
3. **Eval gate:** 20 golden CV+JD pairs with expected verdicts; LLM judge scores citation accuracy; CI blocks merge on score drop.
4. **Outputs:** fit /10 dashboard with a live progress map, provider badge (model name or "offline"), judge badge ("off" or model name), evidence lines, missing-keyword list, 2-sentence outreach draft (no em-dash), tailored bullets.

## Scoring method (calibrated 2026-11-19)
- Coverage = covered checks / total checks. Score = round(10 * coverage).
- A check passes only when its terms appear in the CV inside a 5-line context window.
- Embedding cosine is a retrieval signal, not a verdict.
- Partial matches show as "needs review" and do not count.
- First real test: fit 0.80, stretch 0.40, unfit 0.00. Pure embedding: 1.00, 1.00, 0.80.
- 5-pair golden set: Niuro 0.80 fit, Clearpoint 0.90 fit, DualEntry 0.80 fit, CrostAI 0.40 stretch, accounting 0.00 no-fit. All bands pass.

## LLM provider (free tier, decided 2026-11-19)
- JD parser and partial judge: Groq `openai/gpt-oss-120b`, strict `json_schema`, temperature 0.
- The parser sees the JD and the CV. Requirement quotes must come from the JD; check terms may come from the JD or CV.
- Groq free tier: 30 RPM, 1K requests/day, 8K tokens/minute, 200K tokens/day. No training on inputs by default. Zero Data Retention available. The 8K TPM limit is tight, so the app tries a fallback model and then the offline parser.
- Google `gemini-3.5-flash-lite` is a JD-only fallback. Never send CV text to Google's free tier: it uses inputs to improve products and says do not submit personal data.
- Env: `GROQ_API_KEY`, `GROQ_MODEL`, `GROQ_FALLBACK_MODEL`, `JUDGE_PARTIALS` (0 or 1). Without a key the app uses the offline parser and shows the offline badge.
- Fallback model: `openai/gpt-oss-20b` for parser and judge. Both support strict JSON mode. `qwen/qwen3.8-27b` is a preview model, so it is not the fallback.

## Stack
LangGraph · FastAPI · pgvector · Docker + Docker Compose · GitHub Actions (evals on every push) · AWS EC2 free tier · simple dashboard UI.

## Ship checklist
- [x] Repo scaffold + docker-compose (API + pgvector) running locally
- [x] JD parser (Groq + offline fallback) + exact match node
- [x] CV section parser + embedding retrieval
- [ ] Web research node (company URL + salary signals)
- [x] 20-pair golden set + LLM judge + CI gate
- [x] Dashboard UI (live progress map + score bar + evidence + draft)
- [ ] AWS EC2 deploy + live link
- [ ] 90s demo video (problem → happy path → hard case → numbers → lesson)

## Rules carried over
- No em-dash anywhere in outputs or drafts.
- Honesty gates: never invent years, employers or stacks.
- Allowlist: tech terms in generated text must come from the CV or JD.
- Word-boundary matching only.
- English UI; Spanish mirror only if needed.
