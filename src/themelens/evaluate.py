from __future__ import annotations

from .analyze import analyze
from .ingest import InputError, load_csv, load_json
from .models import Response
from .redact import redact
from .sample import sample_labels, sample_responses
from .sentiment import score_sentiment


def run_evaluation() -> dict:
    checks: dict[str, bool] = {}
    details: dict[str, object] = {}

    responses = sample_responses()
    labels = sample_labels()
    analysis = analyze(responses)
    seed_total = seed_correct = 0
    emergent_total = emergent_correct = 0
    for item, label in zip(analysis.scored, labels):
        if label == "emergent":
            emergent_total += 1
            emergent_correct += item.theme.startswith("emergent:")
        else:
            seed_total += 1
            seed_correct += item.theme == label
    details["seed_accuracy"] = round(seed_correct / seed_total, 4)
    details["emergent_recall"] = round(emergent_correct / emergent_total, 4)
    checks["seed_themes_exact"] = seed_correct == seed_total
    checks["emergent_cluster_found"] = emergent_correct == emergent_total

    sentiment_cases = [
        ("The setup was great and support was helpful.", "positive"),
        ("Slow, confusing and frustrating, the worst update yet.", "negative"),
        ("It is not good and not fast either.", "negative"),
        ("Not bad at all, actually quite smooth.", "positive"),
        ("The meeting is on Tuesday at noon.", "neutral"),
        ("Very slow and really frustrating.", "negative"),
    ]
    sentiment_hits = sum(score_sentiment(text)[1] == want for text, want in sentiment_cases)
    details["sentiment_accuracy"] = round(sentiment_hits / len(sentiment_cases), 4)
    checks["sentiment_cases"] = sentiment_hits == len(sentiment_cases)

    cleaned, count = redact(
        "Mail sam@example.com or call 555-014-2288, account ACC123456, ref 123-45-6789."
    )
    checks["redaction_complete"] = (
        count >= 4
        and "sam@example.com" not in cleaned
        and "555" not in cleaned
        and "ACC123456" not in cleaned
        and "123-45-6789" not in cleaned
    )
    quote_text = " ".join(q for theme in analysis.themes for q in theme.quotes)
    checks["quotes_redacted"] = "@" not in quote_text and "555-014" not in quote_text
    details["redactions_in_sample"] = analysis.redactions

    pricing_trend = next(row for row in analysis.trend if row["theme"] == "pricing")
    details["pricing_share_delta"] = pricing_trend["share_delta_first_last"]
    checks["pricing_trend_up"] = pricing_trend["share_delta_first_last"] > 0

    pricing_segments = next(
        row for row in analysis.segment_compare if row["theme"] == "pricing"
    )
    free_share = next(s["share"] for s in pricing_segments["segments"] if s["segment"] == "free")
    pro_share = next(s["share"] for s in pricing_segments["segments"] if s["segment"] == "pro")
    details["pricing_free_share"] = free_share
    details["pricing_pro_share"] = pro_share
    checks["pricing_segment_gap"] = free_share > pro_share

    checks["small_sample_warnings"] = any("below" in w for w in analysis.warnings)

    refusal_cases = [
        lambda: load_csv("id,segment\n1,free\n"),
        lambda: load_json('[{"text": ""}]'),
        lambda: load_json('[{"text": "ok", "rating": 42}]'),
        lambda: load_json('[{"id": "a", "text": "one"}, {"id": "a", "text": "two"}]'),
        lambda: load_json("not json at all"),
    ]
    refused = 0
    for case in refusal_cases:
        try:
            case()
        except InputError:
            refused += 1
    details["refusals"] = f"{refused}/{len(refusal_cases)}"
    checks["invalid_input_refused"] = refused == len(refusal_cases)

    tiny = analyze([Response("t1", "Pricing is expensive."), Response("t2", "Support was great.")])
    checks["tiny_sample_flagged"] = any("small overall" in w for w in tiny.warnings)

    passed = all(checks.values())
    return {"passed": passed, "checks": checks, "details": details}
