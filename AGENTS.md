# AGENTS.md — CV Fit Research Agent

## Language rule
Simple English in code, commits and docs. Short sentences. If a word is hard, add a Spanish note in brackets once, then keep using the English word.

## Project rules (from measured pitfalls)
1. Declare every LangGraph node output in the State schema FIRST, then return it.
2. Calibrate scoring from the golden set, never from guesses. Print numbers.
3. Every tech term in generated text must come from the CV or the JD (allowlist), else retry once, else use the template.
4. Show the scoring provider on screen (model name or "offline" badge).
5. No em-dash anywhere. No invented years, employers or stacks.
6. Word-boundary matching only ("skilled" is not the skill `skill`).
7. Keep perks/benefits text out of requirements (section flags).
8. Discovery is DONE and lives elsewhere: read `D:/Hermes/Job1/career-ops-nuevo/data/xray-auto-*.md`, never write a new scraper. If the file is missing or empty, show "hunter had no results today", never crash.

## How to run
- `docker compose up` → API at http://localhost:8000, health at `/health`.
- Open http://localhost:8000/ for the one-page UI. Upload a PDF or paste CV text.
- `pytest` → unit tests. `python evals/judge.py` → golden-set score.
- Every push runs evals in GitHub Actions. Red CI = stop and fix.

## Key words (English → simple meaning)
- coverage: how many requirements found proof in the CV.
- threshold (tau): the minimum score line. Above = match.
- golden set: 20 CV+JD pairs with known answers, the exam for the matcher.
- allowlist: only words from CV or JD may appear in output.
- scaffold: the empty but running project skeleton.
