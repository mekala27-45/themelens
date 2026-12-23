from __future__ import annotations

import math
import re
from collections import Counter

STOPWORDS = frozenset(
    """
    a an and are as at be been but by for from had has have i in is it its me my
    of on or our so that the their them they this to us very was we were with you
    your just really quite more most much many also when what which who will would
    can could should there here than then into over under again once all any each
    other some such only own same too don should now
    """.split()
)

_TOKEN = re.compile(r"[a-z][a-z'-]*")


def stem(word: str) -> str:
    """Light suffix trimming so price and prices land together."""
    w = word.strip("'-")
    if w.endswith("ss"):
        return w
    for suffix, cut in (("ing", 3), ("edly", 4), ("ed", 2), ("ies", 3), ("es", 2), ("s", 1)):
        if len(w) > cut + 3 and w.endswith(suffix):
            w = w[:-cut] + ("y" if suffix == "ies" else "")
            break
    return w


def tokens(text: str) -> list[str]:
    return [stem(t) for t in _TOKEN.findall(text.lower())]


def content_tokens(text: str) -> list[str]:
    return [t for t in tokens(text) if t not in STOPWORDS and len(t) > 2]


def tfidf_vectors(docs: list[list[str]]) -> list[dict[str, float]]:
    """Deterministic TF-IDF with smoothed inverse document frequency."""
    n = len(docs)
    df: Counter[str] = Counter()
    for doc in docs:
        df.update(set(doc))
    vectors: list[dict[str, float]] = []
    for doc in docs:
        counts = Counter(doc)
        vec = {
            term: (1.0 + math.log(count)) * (math.log((1 + n) / (1 + df[term])) + 1.0)
            for term, count in counts.items()
        }
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        vectors.append({term: v / norm for term, v in sorted(vec.items())})
    return vectors


def cosine(a: dict[str, float], b: dict[str, float]) -> float:
    if len(a) > len(b):
        a, b = b, a
    return sum(value * b.get(term, 0.0) for term, value in a.items())
