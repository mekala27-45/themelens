from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .analyze import analyze
from .evaluate import run_evaluation
from .export import to_html, to_json, to_markdown
from .ingest import InputError, load_config, load_text
from .models import Config
from .sample import sample_responses


def _print_summary(analysis) -> None:
    print(
        f"Responses {analysis.total} | sentiment {analysis.sentiment_mean:.2f} "
        f"(+{analysis.positive} / {analysis.neutral} / -{analysis.negative}) "
        f"| redactions {analysis.redactions}"
    )
    for theme in analysis.themes:
        print(
            f"{theme.name:<28} {theme.kind:<12} n={theme.count:<3} "
            f"share={theme.share * 100:5.1f}% sentiment={theme.sentiment_mean:+.2f}"
        )
    for warning in analysis.warnings:
        print(f"warning: {warning}")


def _write_reports(analysis, out_dir: str) -> None:
    target = Path(out_dir)
    target.mkdir(parents=True, exist_ok=True)
    (target / "report.md").write_text(to_markdown(analysis), encoding="utf-8")
    (target / "report.html").write_text(to_html(analysis), encoding="utf-8")
    (target / "report.json").write_text(to_json(analysis), encoding="utf-8")
    print(f"Reports written to {target}/report.md, report.html, report.json")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="themelens", description="Survey theme analyser")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("demo", help="run the planted sample survey")
    sub.add_parser("evaluate", help="run labeled evaluation gates")
    run = sub.add_parser("analyze", help="analyze a survey csv or json file")
    run.add_argument("input")
    run.add_argument("--config", help="json config with seed themes and thresholds")
    run.add_argument("--out", help="directory for report.md, report.html, report.json")
    run.add_argument("--format", choices=("summary", "markdown", "json"), default="summary")
    args = parser.parse_args(argv)

    if args.command == "evaluate":
        result = run_evaluation()
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0 if result["passed"] else 1
    if args.command == "demo":
        analysis = analyze(sample_responses())
        _print_summary(analysis)
        print()
        print(to_markdown(analysis))
        return 0
    try:
        content = Path(args.input).read_text(encoding="utf-8")
        responses = load_text(content, args.input.lower())
        config = Config()
        if args.config:
            config = load_config(Path(args.config).read_text(encoding="utf-8"))
    except (OSError, InputError) as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2
    analysis = analyze(responses, config)
    if args.format == "markdown":
        print(to_markdown(analysis))
    elif args.format == "json":
        print(to_json(analysis))
    else:
        _print_summary(analysis)
    if args.out:
        _write_reports(analysis, args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
