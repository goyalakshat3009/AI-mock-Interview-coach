"""Shows the report in the app."""
import streamlit as st

from report import sections, statistics, to_docx, to_markdown, write_advice


def show_report(session):
    evaluations = session["evaluations"]
    if not session.get("advice"):
        try:
            if not session.get("advice_error"):
                with st.spinner("Writing your feedback..."):
                    session["advice"] = write_advice(evaluations)
        except Exception as error:
            session["advice_error"] = str(error)
    advice = session.get("advice")
    stats = statistics(evaluations)

    st.header("Your feedback report")
    left, right = st.columns(2)
    left.metric("Overall score", f"{stats['overall']}/100")
    right.metric("Result", stats["verdict"])
    st.progress(stats["overall"] / 100)
    st.caption("Harder questions carry more weight. AI practice feedback, not a hiring decision.")

    if advice:
        st.subheader("Summary")
        st.write(advice["summary"])
        for title, key in (("Strengths", "strengths"), ("To improve", "improvements"),
                           ("Study plan", "study_plan")):
            st.subheader(title)
            for point in advice[key]:
                st.markdown(f"- {point}")
    else:
        st.warning(f"Written advice failed: {session.get('advice_error')}. "
                   "Scores are still shown. Wait a minute, then retry.")
        if st.button("Retry written advice"):
            session.pop("advice_error", None)
            st.rerun()

    st.subheader("Scores by topic")
    st.table(stats["topics"])

    st.subheader("Question by question")
    for number, e in enumerate(evaluations, 1):
        with st.expander(f"Q{number}: {e['topic']} ({e['level']}) - {e['score']}/10"):
            st.markdown(e["question"])
            st.markdown("**Your answer**")
            st.text(e["answer"])
            if e["strength"]:
                st.markdown(f"**Good:** {e['strength']}")
            if e["gap"]:
                st.markdown(f"**Missing:** {e['gap']}")
            if advice and number in advice["model_answers"]:
                st.markdown(f"**Stronger answer:** {advice['model_answers'][number]}")

    parts = sections(evaluations, advice)
    first, second = st.columns(2)
    first.download_button(
        "Download as Word", to_docx(parts), "interview_report.docx",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    second.download_button("Download as Markdown", to_markdown(parts),
                           "interview_report.md", "text/markdown")
