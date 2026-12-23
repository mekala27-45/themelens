from __future__ import annotations

import html
import json

from .models import Analysis


def to_dict(analysis: Analysis) -> dict:
    return {
        "total": analysis.total,
        "sentiment_mean": analysis.sentiment_mean,
        "positive": analysis.positive,
        "neutral": analysis.neutral,
        "negative": analysis.negative,
        "redactions": analysis.redactions,
        "periods": analysis.periods,
        "segments": analysis.segments,
        "warnings": analysis.warnings,
        "themes": [
            {
                "name": t.name,
                "kind": t.kind,
                "count": t.count,
                "share": t.share,
                "sentiment_mean": t.sentiment_mean,
                "positive": t.positive,
                "neutral": t.neutral,
                "negative": t.negative,
                "rating_mean": t.rating_mean,
                "top_terms": list(t.top_terms),
                "quotes": list(t.quotes),
                "warnings": list(t.warnings),
            }
            for t in analysis.themes
        ],
        "trend": analysis.trend,
        "segment_compare": analysis.segment_compare,
    }


def to_json(analysis: Analysis) -> str:
    return json.dumps(to_dict(analysis), indent=2, sort_keys=True) + "\n"


def _pct(share: float) -> str:
    return f"{share * 100:.1f}%"


def to_markdown(analysis: Analysis) -> str:
    lines = [
        "# Survey theme report",
        "",
        f"Responses: {analysis.total}. Mean sentiment: {analysis.sentiment_mean:.2f}. "
        f"Positive {analysis.positive}, neutral {analysis.neutral}, negative {analysis.negative}. "
        f"Redactions applied: {analysis.redactions}.",
        "",
        "## Themes",
        "",
        "| Theme | Kind | Count | Share | Sentiment | Pos | Neu | Neg |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for t in analysis.themes:
        lines.append(
            f"| {t.name} | {t.kind} | {t.count} | {_pct(t.share)} | {t.sentiment_mean:.2f} "
            f"| {t.positive} | {t.neutral} | {t.negative} |"
        )
    for t in analysis.themes:
        lines += ["", f"### {t.name}", "", f"Top terms: {', '.join(t.top_terms)}"]
        for quote in t.quotes:
            lines.append(f"> {quote}")
        for warning in t.warnings:
            lines.append(f"Warning: {warning}")
    if len(analysis.periods) >= 2:
        lines += ["", "## Trend, share by period", ""]
        lines.append("| Theme | " + " | ".join(analysis.periods) + " | Change |")
        lines.append("| --- | " + " | ".join("---:" for _ in analysis.periods) + " | ---: |")
        for row in analysis.trend:
            cells = " | ".join(_pct(p["share"]) for p in row["points"])
            lines.append(f"| {row['theme']} | {cells} | {row['share_delta_first_last'] * 100:+.1f} pts |")
    if len(analysis.segments) >= 2:
        lines += ["", "## Segment comparison, share within segment", ""]
        lines.append("| Theme | " + " | ".join(analysis.segments) + " | Spread |")
        lines.append("| --- | " + " | ".join("---:" for _ in analysis.segments) + " | ---: |")
        for row in analysis.segment_compare:
            cells = " | ".join(_pct(s["share"]) for s in row["segments"])
            lines.append(f"| {row['theme']} | {cells} | {row['share_spread'] * 100:.1f} pts |")
    if analysis.warnings:
        lines += ["", "## Warnings", ""] + [f"- {w}" for w in analysis.warnings]
    return "\n".join(lines) + "\n"


def to_html(analysis: Analysis) -> str:
    rows = "\n".join(
        "<tr>"
        f"<td>{html.escape(t.name)}</td><td>{html.escape(t.kind)}</td>"
        f"<td>{t.count}</td><td>{_pct(t.share)}</td><td>{t.sentiment_mean:.2f}</td>"
        f"<td>{t.positive}</td><td>{t.neutral}</td><td>{t.negative}</td></tr>"
        for t in analysis.themes
    )
    cards = "\n".join(
        "<section><h3>{}</h3><p>Top terms: {}</p>{}</section>".format(
            html.escape(t.name),
            html.escape(", ".join(t.top_terms)),
            "".join(f"<blockquote>{html.escape(q)}</blockquote>" for q in t.quotes),
        )
        for t in analysis.themes
    )
    warnings = "".join(f"<li>{html.escape(w)}</li>" for w in analysis.warnings)
    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>Survey theme report</title>
<style>body{{font-family:system-ui,sans-serif;margin:2rem auto;max-width:56rem;padding:0 1rem;color:#1c2430}}
table{{border-collapse:collapse;width:100%}}th,td{{border:1px solid #ccd;padding:.4rem .6rem;text-align:left}}
blockquote{{border-left:3px solid #7c5cff;margin:.5rem 0;padding:.2rem .8rem;color:#334}}</style></head>
<body><h1>Survey theme report</h1>
<p>Responses: {analysis.total}. Mean sentiment: {analysis.sentiment_mean:.2f}.
Positive {analysis.positive}, neutral {analysis.neutral}, negative {analysis.negative}.
Redactions applied: {analysis.redactions}.</p>
<table><thead><tr><th>Theme</th><th>Kind</th><th>Count</th><th>Share</th>
<th>Sentiment</th><th>Pos</th><th>Neu</th><th>Neg</th></tr></thead>
<tbody>{rows}</tbody></table>
{cards}
{"<h2>Warnings</h2><ul>" + warnings + "</ul>" if warnings else ""}
</body></html>
"""
