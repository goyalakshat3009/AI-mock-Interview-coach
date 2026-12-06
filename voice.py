"""Speech-to-text and text-to-speech through Groq."""
import io
import re
import wave

import llm

STT_MODEL = "whisper-large-v3-turbo"
TTS_MODEL = "canopylabs/orpheus-v1-english"  # a Groq preview model
VOICES = ["hannah", "diana", "autumn", "austin", "daniel", "troy"]
TTS_LIMIT = 200  # characters per request


def _client():
    key, _ = llm.load_settings()
    if not key:
        raise RuntimeError("GROQ_API_KEY is missing. Add it to the .env file.")
    return llm.Groq(api_key=key)


def transcribe(audio):
    """WAV bytes from the microphone to text."""
    result = _client().audio.transcriptions.create(
        file=("answer.wav", audio), model=STT_MODEL, language="en", temperature=0)
    text = (result.text or "").strip()
    if not text:
        raise RuntimeError("No speech was heard. Check the microphone and record again.")
    return text


def speakable(text):
    """Remove Markdown symbols that should not be read aloud."""
    text = re.sub(r"```.*?```", " See the code on screen. ", text, flags=re.S)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    # square brackets are voice directions for this model, so drop the brackets
    text = re.sub(r"[*`#>\[\]|]", "", text)
    return " ".join(text.split())


def split_text(text, limit=TTS_LIMIT):
    """Pieces no longer than limit, broken between sentences or words."""
    pieces, current = [], ""
    for sentence in re.split(r"(?<=[.!?;:])\s+", text):
        for word in sentence.split():
            for part in (word[i:i + limit] for i in range(0, len(word), limit)):
                if current and len(current) + 1 + len(part) > limit:
                    pieces.append(current)
                    current = part
                else:
                    current = f"{current} {part}".strip()
        if len(current) > limit // 2:  # prefer to end a piece at a sentence end
            pieces.append(current)
            current = ""
    if current:
        pieces.append(current)
    return pieces


def join_wavs(clips):
    """Join WAV clips of the same format. Frames are read until the data ends."""
    out, frames, params = io.BytesIO(), [], None
    for clip in clips:
        with wave.open(io.BytesIO(clip)) as reader:
            params = params or reader.getparams()
            # streamed WAV headers can overstate the length, so read in blocks
            while block := reader.readframes(4096):
                frames.append(block)
    with wave.open(out, "wb") as writer:
        writer.setnchannels(params.nchannels)
        writer.setsampwidth(params.sampwidth)
        writer.setframerate(params.framerate)
        writer.writeframes(b"".join(frames))
    return out.getvalue()


def speak(text, voice):
    """Text to one WAV file."""
    client = _client()
    clips = [
        client.audio.speech.create(
            model=TTS_MODEL, voice=voice, input=piece, response_format="wav").read()
        for piece in split_text(speakable(text))
    ]
    if not clips:
        raise RuntimeError("There is nothing to read aloud.")
    return join_wavs(clips)
