from __future__ import annotations

import csv
import io
import json
from datetime import date

from .models import Config, Response

TEXT_FIELDS = ("text", "response", "comment", "feedback", "answer")
ID_FIELDS = ("id", "response_id", "respondent_id")
SEGMENT_FIELDS = ("segment", "plan", "group", "cohort")
PERIOD_FIELDS = ("period", "month", "date", "timestamp", "submitted_at")
RATING_FIELDS = ("rating", "score", "nps")


class InputError(ValueError):
    """Raised with every input problem listed at once."""


def _pick(row: dict, fields: tuple[str, ...]) -> object | None:
    lowered = {str(k).strip().lower(): v for k, v in row.items()}
    for name in fields:
        if name in lowered and lowered[name] not in (None, ""):
            return lowered[name]
    return None


def _period_label(raw: object, problems: list[str], where: str) -> str:
    if raw in (None, ""):
        return ""
    value = str(raw).strip()
    # Full dates bucket to their month so trend periods stay readable.
    head = value[:10]
    try:
        parsed = date.fromisoformat(head)
    except ValueError:
        if len(value) <= 24:
            return value
        problems.append(f"{where}: period value too long")
        return ""
    return f"{parsed.year:04d}-{parsed.month:02d}"


def rows_to_responses(rows: list[dict]) -> list[Response]:
    problems: list[str] = []
    if not rows:
        raise InputError("no responses found")
    if not any(_pick(row, TEXT_FIELDS) is not None for row in rows if isinstance(row, dict)):
        raise InputError(
            "no text column found; expected one of " + ", ".join(TEXT_FIELDS)
        )
    responses: list[Response] = []
    seen_ids: set[str] = set()
    for index, row in enumerate(rows, start=1):
        where = f"row {index}"
        if not isinstance(row, dict):
            problems.append(f"{where}: not an object")
            continue
        text = _pick(row, TEXT_FIELDS)
        if text is None or not str(text).strip():
            problems.append(f"{where}: empty text")
            continue
        raw_id = _pick(row, ID_FIELDS)
        response_id = str(raw_id).strip() if raw_id is not None else f"r{index}"
        if response_id in seen_ids:
            problems.append(f"{where}: duplicate id {response_id}")
            continue
        seen_ids.add(response_id)
        rating = None
        raw_rating = _pick(row, RATING_FIELDS)
        if raw_rating is not None:
            try:
                rating = float(raw_rating)  # type: ignore[arg-type]
            except (TypeError, ValueError):
                problems.append(f"{where}: rating is not a number")
                continue
            if not 0 <= rating <= 10:
                problems.append(f"{where}: rating {rating} outside 0 to 10")
                continue
        segment = _pick(row, SEGMENT_FIELDS)
        responses.append(
            Response(
                response_id=response_id,
                text=str(text).strip(),
                segment=str(segment).strip().lower() if segment else "all",
                period=_period_label(_pick(row, PERIOD_FIELDS), problems, where),
                rating=rating,
            )
        )
    if problems:
        raise InputError("; ".join(problems))
    if not responses:
        raise InputError("no usable responses")
    return responses


def load_csv(content: str) -> list[Response]:
    reader = csv.DictReader(io.StringIO(content))
    if not reader.fieldnames:
        raise InputError("csv file has no header row")
    return rows_to_responses(list(reader))


def load_json(content: str) -> list[Response]:
    stripped = content.strip()
    if not stripped:
        raise InputError("empty input")
    try:
        parsed = json.loads(stripped)
    except json.JSONDecodeError:
        rows = []
        for line_no, line in enumerate(stripped.splitlines(), start=1):
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise InputError(f"line {line_no}: invalid json ({exc.msg})") from exc
        return rows_to_responses(rows)
    if isinstance(parsed, dict) and isinstance(parsed.get("responses"), list):
        parsed = parsed["responses"]
    elif isinstance(parsed, dict):
        # A single JSON Lines record is also a valid JSON document.
        parsed = [parsed]
    if not isinstance(parsed, list):
        raise InputError("json input must be a list of responses or json lines")
    return rows_to_responses(parsed)


def load_text(content: str, filename: str = "") -> list[Response]:
    if filename.endswith(".csv"):
        return load_csv(content)
    if filename.endswith((".json", ".jsonl", ".ndjson")):
        return load_json(content)
    return load_json(content) if content.lstrip()[:1] in "[{" else load_csv(content)


def load_config(content: str) -> Config:
    try:
        parsed = json.loads(content)
    except json.JSONDecodeError as exc:
        raise InputError(f"config is not valid json ({exc.msg})") from exc
    if not isinstance(parsed, dict):
        raise InputError("config must be a json object")
    allowed = {"seed_themes", "min_emergent_cluster", "small_sample_threshold",
               "small_theme_threshold", "max_quotes_per_theme"}
    problems = [f"unknown config key {key}" for key in sorted(set(parsed) - allowed)]
    seed: dict[str, tuple[str, ...]] = {}
    raw_seed = parsed.get("seed_themes", {})
    if not isinstance(raw_seed, dict):
        problems.append("seed_themes must map theme names to keyword lists")
    else:
        for name, words in raw_seed.items():
            if not isinstance(words, list) or not words or not all(isinstance(w, str) and w.strip() for w in words):
                problems.append(f"seed theme {name} needs a non empty keyword list")
            else:
                seed[str(name).strip().lower()] = tuple(w.strip().lower() for w in words)
    numbers: dict[str, int] = {}
    for key in allowed - {"seed_themes"}:
        if key in parsed:
            value = parsed[key]
            if not isinstance(value, int) or isinstance(value, bool) or value < 1:
                problems.append(f"{key} must be a positive whole number")
            else:
                numbers[key] = value
    if problems:
        raise InputError("; ".join(problems))
    return Config(seed_themes=seed, **numbers)
