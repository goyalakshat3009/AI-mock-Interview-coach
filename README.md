# AI Interview Coach

A mock technical interviewer and placement resume checker built with Streamlit and Groq.

## Features
- Resume and job description upload (PDF, DOCX, TXT)
- Keyword-based (BM25) retrieval over the resume, job description and a question bank
- Agent that grades answers, asks follow-ups and adapts difficulty
- Feedback report with score, study plan and sample answers
- Voice mode: speech-to-text and text-to-speech
- Company-wise resume score, eligibility and rule-based chance level
- Skill Proof Map and Next Best Skill

## Run on Windows
Needs Python 3.10 or newer and a Groq key from https://console.groq.com/keys

Double-click `run.bat`. The first run installs packages and opens `.env` for your key.

## Files
| File | Purpose |
|---|---|
| app.py | Main screen |
| llm.py, voice.py | Groq calls |
| documents.py | Text extraction |
| rag.py | Retrieval and question choice |
| agent.py, interview.py, prompts.py | Grading, decisions, interview turns |
| report.py, report_view.py | Feedback report |
| rating.py, rating_view.py, usp.py | Resume rating, chance, proof map |
| voice_view.py | Voice controls |

## Limits
- Scores and chance levels are practice estimates, not hiring predictions.
- Skills are matched by keywords.
- Interviews and reports are not saved after the page is refreshed.
- Resume text, answers and recordings are sent to Groq.

## Privacy
Never upload `.env`, `.venv`, `my_companies.json` or your real resume to GitHub.
