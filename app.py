from pathlib import Path

import streamlit as st

from documents import extract_text
from interview import new_session, next_turn
from agent import LEVELS
from llm import load_settings
from rating_view import show_rating
from report import statistics
from report_view import show_report
from voice import VOICES
from voice_view import read_aloud, spoken_answer

st.set_page_config(page_title="AI Interview Coach", page_icon="🎤")
st.title("🎤 AI Interview Coach")
st.caption("Practise interviews and check your resume for placements")

key, model = load_settings()

def read_upload(upload):
    """Text of an uploaded file, or an empty string with an error shown."""
    if upload is None:
        return ""
    try:
        return extract_text(upload.name, upload.getvalue())
    except ValueError as error:
        st.error(f"{upload.name}: {error}")
        return ""


with st.sidebar:
    st.header("Setup")
    if key:
        st.success("Groq key loaded")
    else:
        st.error("No Groq key found")
    st.write(f"Model: `{model}`")

    mode = st.radio("Mode", ["Mock interview", "Resume rating"])

    st.header("Your documents")
    sample = st.toggle("Use sample data (fictional)")
    if sample:
        folder = Path(__file__).with_name("samples")
        resume = (folder / "resume.txt").read_text(encoding="utf-8")
        jd = (folder / "job_description.txt").read_text(encoding="utf-8")
        st.info("Using a made-up resume and job description.")
    else:
        resume = read_upload(st.file_uploader("Resume", type=["pdf", "docx", "txt"]))
        jd_file = st.file_uploader("Job description file", type=["pdf", "docx", "txt"])
        jd_pasted = st.text_area("...or paste the job description")
        jd = read_upload(jd_file) if jd_file else jd_pasted.strip()
    st.caption("Relevant parts of this text are sent to Groq.")
    st.header("Interview")
    start_level = st.selectbox("Starting difficulty", LEVELS, index=1)
    live = st.toggle("Show live scoring", value=True)
    voice_on = st.toggle("Voice mode", value=False)
    engine, voice = "Groq voice", VOICES[0]
    if voice_on:
        engine = st.radio("Interviewer voice", ["Groq voice", "Browser voice"])
        if engine == "Groq voice":
            voice = st.selectbox("Voice", VOICES)
    start = st.button("Start / restart interview", disabled=not (key and resume and jd and mode == "Mock interview"))

if not key:
    st.info("Open the .env file, paste your GROQ_API_KEY, save, then refresh this page.")
    st.stop()

if resume or jd:
    with st.expander("Check the extracted text"):
        st.text_area("Resume text", resume, height=200, disabled=True)
        st.text_area("Job description text", jd, height=200, disabled=True)


if mode == "Resume rating":
    answers = st.session_state.get("session", {}).get("evaluations", [])
    score = statistics(answers)["overall"] if len(answers) >= 3 else None
    show_rating(resume, score, answers, sample)
    st.stop()


def run_turn(session, answer=None):
    """Return True on success, or show a readable error."""
    try:
        with st.spinner("Interviewer is thinking..."):
            next_turn(session, answer)
        return True
    except Exception as error:
        st.error(f"Could not get the next question: {error}")
        return False


def show_progress(session):
    scores = [e["score"] for e in session["evaluations"]]
    left, middle, right = st.columns(3)
    left.metric("Current difficulty", session["level"].title())
    middle.metric("Answers graded", len(scores))
    right.metric("Average score", f"{sum(scores) / len(scores):.1f}/10" if scores else "-")


def show_grade(grade):
    st.caption(f"Score {grade['score']}/10 on a {grade['level']} question")
    if grade["strength"]:
        st.text(f"Good: {grade['strength']}")
    if grade["gap"]:
        st.text(f"Improve: {grade['gap']}")


def show_sources(sources):
    with st.expander("Why this question"):
        if sources["follow_up_on"]:
            st.markdown("**Follow-up on this gap**" if live else "**Follow-up question**")
            if live:
                st.text(sources["follow_up_on"])
        if sources["bank"]:
            bank = sources["bank"]
            st.markdown(f"**Question bank** ({bank['topic']}, {bank['difficulty']})")
            st.text(bank["question"])
        for title, key_name in (("Resume", "resume"), ("Job description", "jd")):
            st.markdown(f"**{title}**")
            for part in sources[key_name]:
                st.text(part)


if start:
    session = new_session(resume, jd, start_level)
    if run_turn(session):
        st.session_state.session = session

if "session" not in st.session_state:
    st.write("Add your resume and job description, then click **Start / restart interview**.")
    st.stop()

session = st.session_state.session
if session.get("finished"):
    show_report(session)
    st.stop()

if live:
    show_progress(session)

graded = iter(session["evaluations"])
# Skip the hidden "start" message
for message in session["messages"][1:]:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if "sources" in message:
            show_sources(message["sources"])
        else:
            grade = next(graded)
            if live:
                show_grade(grade)

if voice_on:
    read_aloud(session, engine, voice)

if st.button("End interview and get report", disabled=not session["evaluations"]):
    session["finished"] = True
    st.rerun()

spoken = spoken_answer(session) if voice_on else None
answer = st.chat_input("Type your answer") or spoken
if answer:
    with st.chat_message("user"):
        st.markdown(answer)
    if run_turn(session, answer):
        st.rerun()
