"""Voice controls on the interview screen."""
import json

import streamlit as st

from voice import speakable, speak, transcribe


def browser_voice(text):
    """Backup that uses the browser's own voice: no Groq request."""
    safe = json.dumps(speakable(text)).replace("<", "\\u003c")
    # st.iframe needs a recent Streamlit; requirements.txt asks for it
    st.iframe(f"""
<button onclick="speechSynthesis.cancel();
  speechSynthesis.speak(new SpeechSynthesisUtterance(question))">▶ Play question</button>
<button onclick="speechSynthesis.cancel()">■ Stop</button>
<script>const question = {safe};</script>""", height=45)


def read_aloud(session, engine, voice):
    """Player for the latest question."""
    text = session["messages"][-1]["content"]
    if engine == "Browser voice":
        browser_voice(text)
        return
    # cached, so a screen refresh does not use another Groq request
    cache = session.setdefault("audio", {})
    key = (len(session["messages"]), voice)
    if key not in cache:
        try:
            with st.spinner("Preparing the voice..."):
                cache[key] = speak(text, voice)
        except Exception as error:
            cache[key] = str(error)
    if isinstance(cache[key], bytes):
        st.audio(cache[key], format="audio/wav", autoplay=True)
    else:
        st.warning(f"Groq voice failed, so use the browser voice below. {cache[key]}")
        browser_voice(text)
        if st.button("Retry Groq voice"):
            del cache[key]
            st.rerun()


def spoken_answer(session):
    """Record, check the transcript, then send. Returns the answer or None."""
    turn = f"{session['id']}_{len(session['messages'])}"  # new widgets for each question
    recording = st.audio_input("Record your answer", key=f"mic_{turn}")
    if recording is None:
        return None
    audio = recording.getvalue()
    text_key, done_key = f"text_{turn}", f"heard_{turn}"
    if st.session_state.get(done_key) != hash(audio):
        try:
            with st.spinner("Writing down your answer..."):
                st.session_state[text_key] = transcribe(audio)
            st.session_state[done_key] = hash(audio)
        except Exception as error:
            st.error(f"Could not transcribe: {error}")
            st.button("Try transcribing again")
            return None
    text = st.text_area("Check what was heard, and fix any mistakes", key=text_key)
    if st.button("Send answer", type="primary", disabled=not text.strip()):
        return text.strip()
    return None
