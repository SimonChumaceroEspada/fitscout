# 90 second demo

## 0:00 Problem

"Applying is blind. A score that says 82% does not show what the CV actually proves."

## 0:10 The app

"FitScout. Paste a job, add a CV, get proof."

## 0:20 Input

- Show the one-page UI.
- Upload a PDF. Point at the cobalt "PDF attached" state, the file name, the check and "CV ready to analyze".
- Paste the job description and company and role.
- Click "Analyze fit".

## 0:35 Progress

"Upload, parse, match, report, done. These are real backend steps, not a timer."

## 0:50 Report

- Show 8/10 and "Strong fit".
- Show 4 of 5 covered and 1 needs review.
- Point at the evidence lines, the missing terms, the CV snapshot and the provider badges.
- Show the outreach draft and the tailored bullets.
- Click "Copy draft".

## 1:10 Sample

- Click "Try a sample".
- Show the sample CV and JD, then the report.
- Point at the provider: Groq model, embeddings, judge off, exact.

## 1:20 What broke

"The first parser scored 1 out of 10 because it was too literal. Now it sees the CV and uses CV terms. Embeddings only retrieve candidates; exact 5-line checks score."

## 1:30 Close

"The golden set has 20 pairs: 8 fit, 3 stretch, 9 no fit. All pass. The live link is on screen."

## Before recording

- Start the app with `docker compose up` and open http://localhost:8000/.
- Use a real CV PDF and a real JD, or the sample.
- Have a second tab on the report ready for the hard case.
- Keep the browser at 100% and hide bookmarks.
