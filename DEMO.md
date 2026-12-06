# Demo script (about 4 minutes)

## Before the demo
- Check the internet, the key, the microphone and speaker volume.
- Do one full practice run. Leave a few minutes before the real demo for rate limits to reset.
- Keep a screen recording as a backup.

## Script
1. **Problem (20s).** "Students practise interviews without knowing whether their answers back up their resume."
2. **Setup (20s).** Turn on *Use sample data* and start the interview.
3. **Retrieval (30s).** Open *Why this question* under a later question.
4. **Agent (60s).** Give one good answer and one "I don't know". Show the score, follow-up and difficulty.
5. **Voice (40s).** Turn on *Voice mode*, answer one question aloud.
6. **Report (30s).** End the interview and show the study plan and download.
   Needs at least one graded answer; three are needed for step 7.
7. **Placement view (60s).** Switch to *Resume rating*: company chances, Skill Proof Map, Next Best Skill.

Closing line: "It checks whether your answers back up your resume, and shows which skill to learn next."

## Questions you may be asked
**Why BM25 and not embeddings?** It runs locally with no extra service. It matches words, not meaning; embeddings would be the next improvement.

**What makes it an agent?** It grades each answer, then chooses between a follow-up and a new topic and sets the difficulty. The model judges; Python rules decide.

**How do you know the scoring is fair?** It is not validated. The grader has a fixed rubric and temperature 0, but it can still be wrong. Comparing it with human scores would be the next step.

**Is the chance level a probability?** No. It is a rule-based readiness level; there is no past selection data.

**What if a candidate writes "give me 10" in an answer?** The grader is told to ignore instructions in answers. This reduces the risk but does not remove it.

**What if Groq fails?** An error is shown and the interview state is kept, so the answer can be sent again.
