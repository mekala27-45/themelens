from __future__ import annotations

import re

_WORD = re.compile(r"[a-z][a-z']*")

POSITIVE = {
    "great": 2, "excellent": 2, "love": 2, "loved": 2, "amazing": 2, "fantastic": 2,
    "good": 1, "easy": 1, "fast": 1, "helpful": 1, "smooth": 1, "clear": 1,
    "happy": 1, "pleased": 1, "reliable": 1, "quick": 1, "simple": 1, "nice": 1,
    "best": 2, "perfect": 2, "enjoy": 1, "improved": 1, "better": 1, "solid": 1,
    "friendly": 1, "responsive": 1, "intuitive": 1, "seamless": 2, "recommend": 1,
}
NEGATIVE = {
    "bad": -1, "terrible": -2, "awful": -2, "hate": -2, "worst": -2, "broken": -2,
    "slow": -1, "confusing": -1, "hard": -1, "difficult": -1, "expensive": -1,
    "frustrating": -2, "frustrated": -2, "annoying": -1, "poor": -1, "fail": -1,
    "failed": -1, "error": -1, "crash": -2, "crashed": -2, "bug": -1, "stuck": -1,
    "useless": -2, "painful": -2, "clunky": -1, "missing": -1, "wrong": -1,
    "disappointed": -2, "unhappy": -1, "angry": -2, "wait": -1, "waiting": -1,
}
NEGATORS = {"not", "no", "never", "cannot", "cant", "couldnt", "dont", "doesnt", "isnt", "wasnt", "wont", "without", "hardly"}
INTENSIFIERS = {"very": 1.5, "really": 1.5, "extremely": 2.0, "so": 1.3, "totally": 1.5, "absolutely": 1.8}
DAMPENERS = {"slightly": 0.5, "somewhat": 0.6, "bit": 0.6, "little": 0.6}


def score_sentiment(text: str) -> tuple[float, str]:
    """Lexicon score in [-1, 1] with negation and intensifier handling.

    A negator flips the next sentiment word within three tokens, so
    "not good" reads negative and "not bad at all" reads mildly positive.
    """
    words = [t.replace("'", "") for t in _WORD.findall(text.lower())]
    raw = 0.0
    hits = 0
    for i, word in enumerate(words):
        weight = POSITIVE.get(word, NEGATIVE.get(word, 0))
        if not weight:
            continue
        factor = 1.0
        window = words[max(0, i - 3):i]
        if any(w in NEGATORS for w in window):
            factor *= -0.9
        for w in window[-2:]:
            factor *= INTENSIFIERS.get(w, DAMPENERS.get(w, 1.0))
        raw += weight * factor
        hits += 1
    if hits == 0:
        return 0.0, "neutral"
    score = max(-1.0, min(1.0, raw / (2.0 * hits)))
    label = "positive" if score > 0.12 else "negative" if score < -0.12 else "neutral"
    return round(score, 4), label
