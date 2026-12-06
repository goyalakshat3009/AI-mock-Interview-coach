"""One interview turn: grade, decide, retrieve, ask the next question."""
from uuid import uuid4

from agent import LEVELS, grade, next_level, should_follow_up
from llm import ask
from prompts import recent, system_prompt
from rag import Index, chunk, load_bank, pick_question


def new_session(resume, jd, level="medium"):
    return {
        "id": uuid4().hex,
        "resume": Index(chunk(resume)),
        "jd": Index(chunk(jd)),
        "profile": f"{resume}\n{jd}",
        "bank": load_bank(),
        "used": set(),
        "messages": [],
        "level": level,
        "topic": "resume project",
        "follow_ups": 0,
        "topic_scores": [],
        "evaluations": [],  # the report in the next step is built from this
    }


def next_turn(session, answer=None):
    """Add the next interviewer message. Nothing is saved if Groq fails."""
    messages = list(session["messages"])
    level, topic = session["level"], session["topic"]
    follow_ups, scores = session["follow_ups"], list(session["topic_scores"])
    result = planned = follow_up_on = None

    if answer is None:  # opening question comes from the resume and JD
        query = session["profile"][-2000:]
        messages.append({"role": "user", "content": "Start the technical interview."})
    else:
        asked = messages[-1]["content"]
        result = grade(asked, answer, level)
        result.update(question=asked, answer=answer, level=level, topic=topic,
                      follow_up=follow_ups > 0)
        scores.append(result["score"])
        messages.append({"role": "user", "content": answer})

        if should_follow_up(result, follow_ups):
            follow_up_on = result["gap"]
            follow_ups += 1
            query = f"{asked}\n{answer}"
        else:
            level = next_level(level, scores)
            follow_ups, scores = 0, []
            planned = pick_question(session["bank"], session["profile"], answer,
                                    session["used"], LEVELS.index(level))
            topic = planned["topic"] if planned else "resume and job description"
            query = f"{planned['question']}\n{answer}" if planned else answer

    resume_parts = session["resume"].search(query)
    jd_parts = session["jd"].search(query, k=2)
    prompt = system_prompt(resume_parts, jd_parts, planned, follow_up_on, level)
    plain = [{"role": m["role"], "content": m["content"]} for m in recent(messages)]
    reply = ask([{"role": "system", "content": prompt}] + plain)
    if not reply.strip():
        raise RuntimeError("Groq returned an empty reply. Please try again.")

    if planned:
        session["used"].add(planned["question"])
    if result:
        session["evaluations"].append(result)
    sources = {"resume": resume_parts, "jd": jd_parts, "bank": planned,
               "follow_up_on": follow_up_on}
    messages.append({"role": "assistant", "content": reply, "sources": sources})
    session.update(messages=messages, level=level, topic=topic,
                   follow_ups=follow_ups, topic_scores=scores)
