from __future__ import annotations

import re

# Order matters: structured identifiers first, then long digit runs.
_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"https?://\S+|www\.\S+", re.I), "[link]"),
    (re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b"), "[email]"),
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[id]"),
    (re.compile(r"(?:\+?1[\s.-]?)?(?:\(\d{3}\)[\s.-]?|\d{3}[\s.-])\d{3}[\s.-]\d{4}\b"), "[phone]"),
    (re.compile(r"\b(?:user|customer|account|respondent|order|ticket)(?:\s*#\s*|[\s:_-]+)(?=[A-Za-z0-9]*\d)[A-Za-z0-9]{4,}\b", re.I), "[id]"),
    (re.compile(r"\b[A-Za-z]{1,3}\d{5,}\b"), "[id]"),
    (re.compile(r"\b\d{7,}\b"), "[id]"),
)


def redact(text: str) -> tuple[str, int]:
    """Mask contact details and identifiers. Returns cleaned text and count."""
    count = 0
    cleaned = text
    for pattern, replacement in _PATTERNS:
        cleaned, found = pattern.subn(replacement, cleaned)
        count += found
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned, count
