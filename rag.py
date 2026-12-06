"""Retrieval with BM25 keyword ranking. Runs locally: no extra key or download."""
import json
import math
import re
from collections import Counter
from pathlib import Path

BANK_FILE = Path(__file__).with_name("question_bank.json")
STOPWORDS = set(
    "a an and are as at be between by can do does for from have how i in is it its "
    "me my of on or our that the their this to use used was we what when where which "
    "why will with would you your".split()
)


def tokenize(text):
    # keeps terms such as c++, c# and node.js together
    words = re.findall(r"[a-z0-9]+(?:\.[a-z0-9]+)*[+#]*", text.lower())
    return [w for w in words if w not in STOPWORDS]


def chunk(text, size=600):
    """Group whole lines into chunks of about `size` characters, with one line overlap."""
    lines = []
    for line in text.splitlines():
        lines.extend(line[i:i + size] for i in range(0, len(line), size))
    chunks, current = [], []
    for line in lines:
        if current and sum(map(len, current)) + len(line) > size:
            chunks.append("\n".join(current))
            current = current[-1:] if len(current[-1]) < size // 3 else []
        current.append(line)
    if current:
        chunks.append("\n".join(current))
    return chunks


class Index:
    def __init__(self, texts):
        self.texts = list(texts)
        self.counts = [Counter(tokenize(t)) for t in self.texts]
        self.lengths = [sum(c.values()) for c in self.counts]
        self.average = (sum(self.lengths) / len(self.lengths) if self.lengths else 0) or 1
        self.found_in = Counter(word for c in self.counts for word in c)

    def scores(self, query):
        words, total = set(tokenize(query)), len(self.texts)
        result = []
        for counts, length in zip(self.counts, self.lengths):
            score = 0.0
            for word in words:
                tf = counts[word]
                if tf:
                    df = self.found_in[word]
                    idf = math.log(1 + (total - df + 0.5) / (df + 0.5))
                    score += idf * tf * 2.5 / (tf + 1.5 * (0.25 + 0.75 * length / self.average))
            result.append(score)
        return result

    def search(self, query, k=3):
        """Best k texts in their original order. Falls back to the opening ones."""
        scores = self.scores(query)
        best = sorted(range(len(scores)), key=lambda i: -scores[i])[:k]
        return [self.texts[i] for i in sorted(best)]


def load_bank():
    return json.loads(BANK_FILE.read_text(encoding="utf-8-sig"))


def pick_question(bank, profile, latest, used, level=1):
    """The unused bank question that best fits the candidate, the job and the last answer."""
    left = [q for q in bank if q["question"] not in used]
    if not left:
        return None
    # keep only the difficulty closest to the wanted level (0 easy, 1 medium, 2 hard)
    order = {"easy": 0, "medium": 1, "hard": 2}
    distance = [abs(order.get(q["difficulty"], 1) - level) for q in left]
    left = [q for q, d in zip(left, distance) if d == min(distance)]
    index = Index(f"{q['topic']} {q['topic']} {q['question']}" for q in left)
    # topic words matter most; the latest answer nudges the choice
    topics = {w for q in left for w in tokenize(q["topic"])}
    mentioned = " ".join(w for w in tokenize(profile) if w in topics)
    base, nudge = index.scores(mentioned), index.scores(latest)
    best = max(range(len(left)), key=lambda i: base[i] + 0.3 * nudge[i])
    return left[best]
