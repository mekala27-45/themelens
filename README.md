# themelens

Customer survey theme analyser in Python, standard library only. Point it at a
survey export and it groups free text responses into themes, scores sentiment
per theme, surfaces redacted representative quotes, and compares theme share
across periods and segments, with small sample warnings wherever a number is
too thin to trust.

Live demo: https://mekala27-45.github.io/themelens/

## Why this exists

Product teams read survey comments by hand or skim word clouds. Both miss the
two things that matter: which themes are moving, and whether the people
mentioning a theme are happy or angry about it. themelens answers both from a
plain CSV or JSON export, offline, with no keys and no data leaving the
machine. Contact details that respondents paste into comments are masked
before anything is quoted.

## What it does

- Ingests CSV, JSON lists, and JSON lines with flexible column names
  (`text`/`comment`/`feedback`, `segment`/`plan`, `date`/`period`, `rating`).
  Invalid input is refused with every problem listed at once: missing text
  column, empty responses, duplicate ids, ratings outside 0 to 10.
- Redacts emails, phone numbers, links, account style identifiers, and long
  digit runs before quotes reach any report.
- Assigns seed themes from a lexicon (pricing, onboarding, performance,
  support, reliability, usability by default, replaceable through config).
  A term shared by several themes counts less than a term owned by one theme.
- Clusters whatever the seed lexicon misses with deterministic TF-IDF leader
  clustering, so a repeated request nobody seeded still shows up as an
  emergent theme. Clusters below the minimum size stay unclassified instead
  of inventing a theme from noise.
- Scores sentiment with a lexicon that handles negation and intensifiers, so
  "not good" reads negative and "not bad at all" reads mildly positive.
- Reports per theme count, share, mean sentiment, positive neutral negative
  split, mean rating, top terms, and representative quotes ranked by theme
  match strength.
- Compares theme share by period (dates bucket to months) and by segment,
  and flags every segment, period, and theme below its sample threshold.

## Quick start

```bash
PYTHONPATH=src python3 -m themelens demo
PYTHONPATH=src python3 -m themelens evaluate
PYTHONPATH=src python3 -m themelens analyze examples/survey.csv --config examples/config.json
PYTHONPATH=src python3 -m themelens analyze examples/survey.json --out report
```

`--out` writes `report.md`, `report.html`, and `report.json`. Exit codes:
0 on success, 1 when evaluation gates fail, 2 when input is refused.

## Sample result

The bundled sample plants 36 responses across six seed themes plus one
emergent export theme, two periods, and two segments, with two contact
details that must be masked:

```text
Responses 36 | sentiment 0.02 (+16 / 6 / -14) | redactions 2
pricing                      seed         n=8   share= 22.2% sentiment=-0.25
onboarding                   seed         n=6   share= 16.7% sentiment=+0.42
performance                  seed         n=5   share= 13.9% sentiment=+0.10
support                      seed         n=5   share= 13.9% sentiment=+0.15
emergent: export finance number emergent     n=4   share= 11.1% sentiment=-0.12
reliability                  seed         n=4   share= 11.1% sentiment=-0.38
usability                    seed         n=4   share= 11.1% sentiment=+0.25
```

Pricing share rises between periods and lands much harder on the free segment
(30.0% of free responses against 12.5% of pro), which is the kind of signal
the trend and segment tables exist to surface. Both segments sit below the
30 response threshold in the sample, so the report says so instead of
pretending precision.

## Config

```json
{
  "seed_themes": {"exports": ["export", "csv", "spreadsheet"]},
  "min_emergent_cluster": 3,
  "small_sample_threshold": 30,
  "small_theme_threshold": 10,
  "max_quotes_per_theme": 3
}
```

Unknown keys and invalid values are refused with the full problem list.

## Evaluation

`python3 -m themelens evaluate` runs labeled gates over the planted sample:
seed theme assignment accuracy 1.000 across 32 labeled responses, emergent
recall 1.000, sentiment cases 1.000 including negation, redaction complete in
quotes, pricing trend direction and segment gap recovered, small sample
warnings present, and 5 of 5 invalid inputs refused. The unit suite holds
Tests cover ingest, redaction, sentiment, themes, analysis, and exports.

## Architecture

```text
ingest -> redact -> seed assignment -> emergent TF-IDF clustering
       -> sentiment -> theme stats -> trend and segment comparison
       -> markdown, html, json export
```

Modules under `src/themelens/`: `ingest`, `redact`, `text`, `themes`,
`sentiment`, `analyze`, `export`, `sample`, `evaluate`, `cli`. Design notes
and tradeoffs live in `docs/architecture.md`. Everything is deterministic:
same input, same report, byte for byte.

## Limits

- Lexicon sentiment misses sarcasm and domain slang. Scores are directional,
  and the report shows counts so a reader can judge weight.
- Seed themes are only as good as their keywords. The unclassified share
  warning tells you when the lexicon is missing the conversation.
- Emergent labels come from top terms, so they read like keywords, not
  polished theme names. That is deliberate: the label shows its evidence.
- English text only. Matched contact details are masked before free-text
  analysis. Names can still appear. Check quotes and use non-sensitive
  segment, period and theme labels before sharing a report. The Python
  analysis object retains the original responses in memory.

## Roadmap

- Multi label assignment for responses that span two themes, with fractional
  share accounting.
- Period over period significance testing for share changes.
- Per segment sentiment trend lines in the HTML report.
- Language packs for sentiment and stopwords.

## License

MIT. See `LICENSE`.
