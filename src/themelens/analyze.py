from __future__ import annotations

import re
from collections import Counter, defaultdict

from .models import Analysis, Config, Response, ScoredResponse, ThemeStats
from .redact import redact
from .sentiment import score_sentiment
from .text import content_tokens, stem
from .themes import DEFAULT_SEED_THEMES, assign_seed_themes, cluster_emergent


def _mean(values: list[float]) -> float:
    return round(sum(values) / len(values), 4) if values else 0.0


def _quote(text: str, limit: int = 220) -> str:
    return text if len(text) <= limit else text[: limit - 3].rstrip() + "..."


def _analysis_text(cleaned: str) -> str:
    # Placeholders such as [email] would themselves score as support terms.
    return re.sub(r"\[(?:email|phone|link|id)\]", " ", cleaned)


def analyze(responses: list[Response], config: Config | None = None) -> Analysis:
    config = config or Config()
    seed_themes = config.seed_themes or DEFAULT_SEED_THEMES
    masked = [redact(r.text) for r in responses]
    docs = [content_tokens(_analysis_text(text)) for text, _ in masked]
    seed_hits = assign_seed_themes(docs, seed_themes)
    unseeded = [i for i, hit in enumerate(seed_hits) if not hit[0]]
    emergent = cluster_emergent(docs, unseeded, config.min_emergent_cluster)

    scored: list[ScoredResponse] = []
    for i, response in enumerate(responses):
        theme, score, matched = seed_hits[i]
        if not theme:
            theme = emergent.get(i, "unclassified")
            score = 0.0
            matched = ()
        cleaned, redactions = masked[i]
        sentiment, label = score_sentiment(_analysis_text(cleaned))
        scored.append(ScoredResponse(response, theme, score, matched, sentiment, label, cleaned, redactions))

    total = len(scored)
    by_theme: dict[str, list[ScoredResponse]] = defaultdict(list)
    for item in scored:
        by_theme[item.theme].append(item)

    themes: list[ThemeStats] = []
    for name, items in by_theme.items():
        kind = "seed" if name in seed_themes else "unclassified" if name == "unclassified" else "emergent"
        term_counts: Counter[str] = Counter()
        surface: dict[str, Counter[str]] = defaultdict(Counter)
        for item in items:
            words = _analysis_text(item.redacted_text)
            stems = set(content_tokens(words))
            term_counts.update(stems)
            for word in re.findall(r"[a-z][a-z'-]*", words.lower()):
                if stem(word) in stems:
                    surface[stem(word)][word.strip("'-")] += 1
        top_terms = tuple(
            sorted(surface[term].items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
            for term, _ in sorted(term_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:6]
        )
        # Representative quotes: strongest theme match first, then the
        # clearest sentiment, then shortest readable text. Deterministic.
        ranked = sorted(
            items,
            key=lambda s: (-s.theme_score, -abs(s.sentiment_score), len(s.redacted_text), s.response.response_id),
        )
        quotes = tuple(_quote(s.redacted_text) for s in ranked[: config.max_quotes_per_theme])
        ratings = [s.response.rating for s in items if s.response.rating is not None]
        warnings = []
        if len(items) < config.small_theme_threshold:
            warnings.append(f"small theme sample ({len(items)} responses); treat shares as directional")
        themes.append(
            ThemeStats(
                name=name,
                kind=kind,
                count=len(items),
                share=round(len(items) / total, 4),
                sentiment_mean=_mean([s.sentiment_score for s in items]),
                positive=sum(1 for s in items if s.sentiment_label == "positive"),
                neutral=sum(1 for s in items if s.sentiment_label == "neutral"),
                negative=sum(1 for s in items if s.sentiment_label == "negative"),
                rating_mean=_mean(ratings) if ratings else None,
                top_terms=top_terms,
                quotes=quotes,
                warnings=tuple(warnings),
            )
        )
    themes.sort(key=lambda t: (-t.count, t.name))

    periods = sorted({s.response.period for s in scored if s.response.period})
    trend: list[dict] = []
    for theme in themes:
        points = []
        for period in periods:
            in_period = [s for s in scored if s.response.period == period]
            in_theme = [s for s in in_period if s.theme == theme.name]
            points.append(
                {
                    "period": period,
                    "period_total": len(in_period),
                    "count": len(in_theme),
                    "share": round(len(in_theme) / len(in_period), 4) if in_period else 0.0,
                    "sentiment_mean": _mean([s.sentiment_score for s in in_theme]),
                }
            )
        delta = round(points[-1]["share"] - points[0]["share"], 4) if len(points) >= 2 else 0.0
        trend.append({"theme": theme.name, "points": points, "share_delta_first_last": delta})

    segments = sorted({s.response.segment for s in scored})
    segment_compare: list[dict] = []
    for theme in themes:
        rows = []
        for segment in segments:
            in_segment = [s for s in scored if s.response.segment == segment]
            in_theme = [s for s in in_segment if s.theme == theme.name]
            rows.append(
                {
                    "segment": segment,
                    "segment_total": len(in_segment),
                    "count": len(in_theme),
                    "share": round(len(in_theme) / len(in_segment), 4) if in_segment else 0.0,
                    "sentiment_mean": _mean([s.sentiment_score for s in in_theme]),
                    "small_sample": len(in_segment) < config.small_sample_threshold,
                }
            )
        shares = [r["share"] for r in rows]
        segment_compare.append(
            {
                "theme": theme.name,
                "segments": rows,
                "share_spread": round(max(shares) - min(shares), 4) if shares else 0.0,
            }
        )

    warnings: list[str] = []
    if total < config.small_sample_threshold:
        warnings.append(f"small overall sample ({total} responses); read every share as directional")
    for segment in segments:
        count = sum(1 for s in scored if s.response.segment == segment)
        if count < config.small_sample_threshold and len(segments) > 1:
            warnings.append(f"segment {segment} has {count} responses, below the {config.small_sample_threshold} threshold")
    for period in periods:
        count = sum(1 for s in scored if s.response.period == period)
        if count < config.small_sample_threshold and len(periods) > 1:
            warnings.append(f"period {period} has {count} responses, below the {config.small_sample_threshold} threshold")
    unclassified = by_theme.get("unclassified", [])
    if total and len(unclassified) / total > 0.25:
        warnings.append("over a quarter of responses matched no theme; consider extending the seed lexicon")

    return Analysis(
        total=total,
        themes=themes,
        scored=scored,
        sentiment_mean=_mean([s.sentiment_score for s in scored]),
        positive=sum(1 for s in scored if s.sentiment_label == "positive"),
        neutral=sum(1 for s in scored if s.sentiment_label == "neutral"),
        negative=sum(1 for s in scored if s.sentiment_label == "negative"),
        redactions=sum(s.redactions for s in scored),
        trend=trend,
        segment_compare=segment_compare,
        warnings=warnings,
        periods=periods,
        segments=segments,
    )
