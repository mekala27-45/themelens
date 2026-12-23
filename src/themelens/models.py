from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Response:
    response_id: str
    text: str
    segment: str = "all"
    period: str = ""
    rating: float | None = None


@dataclass(frozen=True)
class Config:
    seed_themes: dict[str, tuple[str, ...]] = field(default_factory=dict)
    min_emergent_cluster: int = 3
    small_sample_threshold: int = 30
    small_theme_threshold: int = 10
    max_quotes_per_theme: int = 3


@dataclass
class ScoredResponse:
    response: Response
    theme: str
    theme_score: float
    matched_terms: tuple[str, ...]
    sentiment_score: float
    sentiment_label: str
    redacted_text: str
    redactions: int


@dataclass
class ThemeStats:
    name: str
    kind: str  # seed, emergent, or unclassified
    count: int
    share: float
    sentiment_mean: float
    positive: int
    neutral: int
    negative: int
    rating_mean: float | None
    top_terms: tuple[str, ...]
    quotes: tuple[str, ...]
    warnings: tuple[str, ...]


@dataclass
class Analysis:
    total: int
    themes: list[ThemeStats]
    scored: list[ScoredResponse]
    sentiment_mean: float
    positive: int
    neutral: int
    negative: int
    redactions: int
    trend: list[dict]
    segment_compare: list[dict]
    warnings: list[str]
    periods: list[str]
    segments: list[str]
