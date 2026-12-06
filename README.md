# 🎤 AI Mock Interview Coach

A mock technical interviewer and placement resume checker. Upload your resume and a job description, practise an interview that adapts to your answers, then get a scored feedback report and a company-wise placement readiness view.

**🔗 Live app: https://ai-mock-interview-coach-akshat.streamlit.app/**
*(Free apps sleep when idle. If you see a "wake up" button, click it and wait a minute.)*

Built with [Streamlit](https://streamlit.io) and [Groq](https://groq.com). Scores and chance levels are practice estimates, not hiring predictions.

---

## Table of contents
1. [What it does](#what-it-does)
2. [The USP](#the-usp)
3. [How it works (diagrams)](#how-it-works)
4. [Project structure](#project-structure)
5. [Run it locally](#run-it-locally)
6. [Deploy on Streamlit Community Cloud](#deploy-on-streamlit-community-cloud)
7. [Configuration](#configuration)
8. [How the scoring works](#how-the-scoring-works)
9. [Customise it](#customise-it)
10. [Limitations](#limitations)
11. [Privacy and security](#privacy-and-security)
12. [Troubleshooting](#troubleshooting)
13. [Ideas for the future](#ideas-for-the-future)

---

## What it does

| Feature | Description |
|---|---|
| **Document upload** | Resume and job description as PDF, DOCX or TXT (up to 5 MB), or paste the job description |
| **RAG** | Retrieves the most relevant parts of your resume, the job description and a 36-question bank for each question |
| **Adaptive agent** | Grades every answer, asks follow-ups on gaps, and moves difficulty up or down |
| **Feedback report** | Score out of 100, summary, strengths, improvements, study plan, sample answers, Word and Markdown download |
| **Voice mode** | Speak your answers (speech-to-text) and hear the questions (text-to-speech, with a browser-voice backup) |
| **Resume rating** | Rates your resume against each company's skills, plus an eligibility check (CGPA, marks, backlogs, branch, year) |
| **Company-wise chance** | A readiness level (High, Medium, Low, Not eligible) for each company |
| **Skill Proof Map** and **Next Best Skill** | See the [USP](#the-usp) |
| **Sample data** | A toggle loads a fictional resume and job description for demos |

## The USP

> Most mock interviews score your answers. This one also checks whether your answers **back up your resume** for specific companies, and shows **which skill to learn next**.

- **🧪 Skill Proof Map:** for each skill your chosen companies want, it shows whether the skill is *Proven*, *Partly shown*, *Claimed but weak*, *Claimed but not tested*, *Shown but not on resume* or *Missing*.
- **🚀 Next Best Skill:** simulates the effect of learning each missing skill and ranks skills by how many chance levels they would raise.

---

## How it works

### 1. System overview

```mermaid
flowchart LR
    U([User]) --> UI[Streamlit app<br/>app.py]
    UI --> DOC[documents.py<br/>PDF / DOCX / TXT to text]
    UI --> INT[interview.py<br/>one interview turn]
    UI --> RV[report_view.py<br/>feedback report]
    UI --> RT[rating_view.py<br/>resume rating]
    UI --> VV[voice_view.py<br/>voice controls]

    INT --> RAG[rag.py<br/>BM25 retrieval]
    INT --> AG[agent.py<br/>grade and decide]
    INT --> PR[prompts.py]
    RAG --> QB[(question_bank.json)]

    RV --> REP[report.py]
    RT --> RTG[rating.py]
    RT --> USP[usp.py<br/>Proof Map, Next Best Skill]
    RTG --> CO[(sample_companies.json<br/>my_companies.json)]
    VV --> VO[voice.py]

    INT --> LLM[llm.py]
    AG --> LLM
    REP --> LLM
    RTG --> LLM
    LLM --> G{{Groq API}}
    VO --> G
```

### 2. One interview turn

```mermaid
sequenceDiagram
    actor User
    participant App as app.py
    participant Turn as interview.py
    participant Agent as agent.py
    participant RAG as rag.py
    participant Groq

    User->>App: Types or speaks an answer
    App->>Turn: next_turn(session, answer)
    Turn->>Agent: grade(question, answer, level)
    Agent->>Groq: Score the answer (JSON, temperature 0)
    Groq-->>Agent: score, strength, gap
    Agent-->>Turn: validated result
    Turn->>Turn: Python rules choose follow-up or new topic
    Turn->>RAG: Retrieve resume, job description, bank question
    RAG-->>Turn: Relevant passages
    Turn->>Groq: Ask the next question with those passages
    Groq-->>Turn: Next question
    Turn-->>App: Messages, scores and sources saved
    App-->>User: Shows the question and the score
```

If a Groq call fails, nothing is saved and the answer can be sent again.

### 3. How the agent decides

The model **judges** the answer. Plain Python **decides** what happens next, so behaviour is predictable and easy to explain.

```mermaid
flowchart TD
    A[Answer received] --> B[Grade 0 to 10]
    B --> C{Score 3 to 8<br/>and a gap found<br/>and fewer than 2 follow-ups?}
    C -- Yes --> D[Ask a follow-up on the gap]
    C -- No --> E[Topic finished:<br/>average the topic's scores]
    E --> F{Average}
    F -- 7 or more --> G[Difficulty up one level]
    F -- 4 or less --> H[Difficulty down one level]
    F -- Between --> I[Same difficulty]
    G --> J[Pick the best unused bank question<br/>at that difficulty]
    H --> J
    I --> J
    J --> K[Ask the new question]
```

Levels are `easy`, `medium` and `hard`, and the difficulty never goes beyond them.

### 4. Retrieval (RAG)

```mermaid
flowchart LR
    R[Resume text] --> CH1[Split into chunks] --> I1[(BM25 index)]
    J[Job description text] --> CH2[Split into chunks] --> I2[(BM25 index)]
    Q[(Question bank<br/>36 questions)] --> PK[Pick by topic fit<br/>and difficulty]
    ANS[Latest answer<br/>and question] --> I1
    ANS --> I2
    ANS --> PK
    I1 --> P[Top 3 resume chunks]
    I2 --> P2[Top 2 job chunks]
    PK --> P3[One bank question]
    P --> PROMPT[Prompt to Groq]
    P2 --> PROMPT
    P3 --> PROMPT
```

Retrieval uses **BM25 keyword ranking** that runs on your computer, with no extra service or key. It matches words, not meaning. The **"Why this question"** panel under each question shows exactly what was retrieved.

### 5. Resume rating and company chance

```mermaid
flowchart TD
    S[Your details:<br/>CGPA, 10th, 12th, backlogs, branch, year] --> E[Eligibility check<br/>per company]
    RES[Resume text] --> SK[Skill match<br/>required and preferred]
    RES --> QC[Resume quality checks<br/>8 checks]
    SK --> SC[Resume score /100<br/>required 50, preferred 15, quality 35]
    QC --> SC
    IV[Mock interview score<br/>after 3 or more answers] --> RD
    SC --> RD[Readiness<br/>60% resume + 40% interview]
    E --> CH{Eligible?}
    RD --> CH
    CH -- No --> NE[Not eligible]
    CH -- Yes --> L{Readiness}
    L -- 75 or more --> HI[High]
    L -- 55 to 74 --> ME[Medium]
    L -- Below 55 --> LO[Low]
    SC --> PM[Skill Proof Map]
    IV --> PM
    SC --> NB[Next Best Skill simulation]
```

Without an interview score, readiness is the resume score alone. A "High" level is lowered to "Medium" if half or more of the required skills are missing.

### 6. Voice mode

```mermaid
sequenceDiagram
    actor User
    participant App as voice_view.py
    participant V as voice.py
    participant Groq

    App->>V: speak(question)
    V->>Groq: Text to speech, up to 200 characters per piece
    Groq-->>V: WAV audio, joined into one clip
    V-->>User: Question played aloud
    User->>App: Records an answer
    App->>V: transcribe(audio)
    V->>Groq: Whisper large v3 turbo
    Groq-->>App: Transcript, shown for you to edit
    User->>App: Clicks Send answer
```

If Groq voice fails (rate limit, or terms not accepted), the app falls back to the **browser's own voice**.

---

## Project structure

```
AI-mock-Interview-coach/
├── app.py                  Main screen and mode switch
├── llm.py                  Groq chat calls and .env loading
├── documents.py            Text extraction from PDF, DOCX, TXT
├── rag.py                  Chunking, BM25 index, question picking
├── prompts.py              Interviewer prompt
├── agent.py                Grading and follow-up and difficulty rules
├── interview.py            One interview turn
├── report.py               Score maths, advice, Word and Markdown export
├── report_view.py          Report screen
├── rating.py               Skill matching, eligibility, scores, chance
├── rating_view.py          Resume rating screen
├── usp.py                  Skill Proof Map and Next Best Skill
├── voice.py                Speech-to-text and text-to-speech
├── voice_view.py           Voice controls
├── question_bank.json      36 interview questions (topic, difficulty, question)
├── sample_companies.json   Three fictional companies
├── samples/                Fictional resume and job description
├── .streamlit/config.toml  Theme and settings
├── requirements.txt        Python packages
├── .env.example            Template for your key
├── run.bat                 One-click start on Windows
└── DEMO.md                 Demo script and likely questions
```

## Tech stack

| Part | Tool |
|---|---|
| Interface | Streamlit |
| Language model | Groq, `openai/gpt-oss-120b` by default |
| Speech-to-text | Groq, `whisper-large-v3-turbo` |
| Text-to-speech | Groq, `canopylabs/orpheus-v1-english` (preview model) |
| Retrieval | BM25, written in plain Python |
| File reading | pypdf, python-docx |

---

## Run it locally

You need **Python 3.10 or newer** and a free Groq key from [console.groq.com/keys](https://console.groq.com/keys).

**Windows (easiest):** double-click `run.bat`. The first run installs packages and opens `.env` so you can paste your key.

**Manual (PowerShell):**

```powershell
git clone https://github.com/goyalakshat3009/AI-mock-Interview-coach.git
cd AI-mock-Interview-coach
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
.\.venv\Scripts\python.exe -m streamlit run app.py
```

**macOS or Linux:**

```bash
git clone https://github.com/goyalakshat3009/AI-mock-Interview-coach.git
cd AI-mock-Interview-coach
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env      # then put your key in .env
.venv/bin/streamlit run app.py
```

**Voice with Groq's speech model:** accept the model's terms once at the [Groq playground](https://console.groq.com/playground?model=canopylabs%2Forpheus-v1-english), signed in with the account that owns your key. Or use the browser voice option, which needs no setup.

## Deploy on Streamlit Community Cloud

1. Push this repository to GitHub, without `.env`.
2. Go to [share.streamlit.io](https://share.streamlit.io) and choose **Create app**.
3. Select this repository, the `main` branch and `app.py` as the main file.
4. In **Advanced settings**, choose Python 3.11 or newer and add these **Secrets**:
   ```toml
   GROQ_API_KEY = "your_real_key_here"
   GROQ_MODEL = "openai/gpt-oss-120b"
   ```
5. Click **Deploy**.

Anyone with the link uses your Groq quota. Limit viewing in the app's **Share** settings if you don't want that.

## Configuration

| Setting | Where | Default |
|---|---|---|
| `GROQ_API_KEY` | `.env` locally, or Streamlit secrets | none (required) |
| `GROQ_MODEL` | `.env` or secrets | `openai/gpt-oss-120b` |

Groq retires models from time to time. If chat fails with a "model not found" message, check the current list at [console.groq.com/docs/models](https://console.groq.com/docs/models) and change `GROQ_MODEL`.

## How the scoring works

| Score | Calculation |
|---|---|
| **Answer score (0 to 10)** | Given by the model against a fixed rubric, at temperature 0 |
| **Interview score (0 to 100)** | Python average of answer scores, weighted by difficulty: easy 1.0, medium 1.25, hard 1.5 |
| **Resume score (0 to 100)** | Required skills 50, preferred skills 15, resume quality 35 |
| **Readiness** | 60% resume score plus 40% interview score, or the resume score alone |
| **Chance level** | High 75 or more, Medium 55 to 74, Low below 55, Not eligible if a cut-off fails |

The eight **resume quality checks** are: email, GitHub or LinkedIn link, education section, skills section, projects section, experience or certification section, results with numbers, and a length of 150 to 900 words.

The weights and thresholds are chosen for practice and can be changed in `rating.py` and `report.py`.

## Customise it

- **Add questions:** edit `question_bank.json`. Each entry has `topic`, `difficulty` (`easy`, `medium` or `hard`) and `question`.
- **Add companies:** use **Add a company from its placement notice** in the app. Groq fills the form, and you must check every field before saving. Saved companies go to `my_companies.json`, which is not committed.
- **Write skills as alternatives** with a bar, for example `Java|Python` means either one is enough.

## Limitations

- Scores come from a language model and are **not validated** against human interviewers.
- The chance level is a **rule-based readiness level**, not a selection probability. The app knows nothing about applicants, openings or company test rounds.
- Skills are matched by **keywords**. A skill can be counted without proof, or missed if worded differently. Short names such as "Go" or "C" can match by mistake.
- Retrieval matches **words, not meaning**.
- Scanned or image-only PDFs can't be read.
- Interviews and reports are **not saved** after a page refresh. Download the report first.
- The text-to-speech model is a Groq **preview** and may change or be withdrawn.
- On Streamlit Community Cloud, `my_companies.json` is lost when the app restarts.
- Free Groq keys have rate limits. Each answer makes two requests, so a `429` error means waiting a minute.

## Privacy and security

- Relevant parts of your resume, your answers, and any voice recordings are sent to **Groq**. Remove your phone number and address from resumes you upload.
- The grader and interviewer are told to ignore instructions inside uploaded text or answers. This lowers prompt-injection risk but does not remove it.
- **Never commit** `.env`, `.venv`, `my_companies.json` or a real resume. `.gitignore` covers the first three.
- If a key is ever exposed, delete it in the Groq console and create a new one.

## Troubleshooting

| Problem | Fix |
|---|---|
| "No Groq key found" | Check `.env` locally, or the app's Secrets online, then restart or reboot |
| `429` error | Rate limit. Wait a minute, then resend |
| Voice error mentioning terms | Accept the model terms at the Groq playground link above |
| Resume text is empty | The PDF is a scan. Export a text PDF from Word or Google Docs |
| Voice features missing | Run `pip install --upgrade -r requirements.txt` (needs a recent Streamlit) |
| Microphone not working | Allow it in the browser's address bar and in your system privacy settings |

## Ideas for the future

- Save interview history to track progress over time
- Embeddings for meaning-based retrieval
- Compare the grader against human scores
- More question banks for specific companies and roles

---

*Built by [@goyalakshat3009](https://github.com/goyalakshat3009). Add a licence file before sharing the code for reuse.*
