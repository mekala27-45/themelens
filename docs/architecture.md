# Architecture

## Pipeline

1. `ingest` normalizes CSV, JSON list, and JSON lines input into `Response`
   records. Column aliases keep real survey exports working without renaming.
   Validation collects every problem before refusing, so one fix pass repairs
   the file instead of five.
2. `redact` masks emails, phone numbers, links, account style identifiers,
   and long digit runs before analysis. Quotes keep the placeholders.
   Theme assignment, clustering, top terms and sentiment ignore them so
   a masked email cannot turn into a support topic. The in-memory response
   retains the source text. Supply non-sensitive segment and period labels
   because the report displays those labels as supplied.
3. `themes.assign_seed_themes` scores responses against seed lexicons. A term
   owned by one theme weighs 1.0; a term shared by k themes weighs 1/k in
   each. Broad vocabulary therefore nudges rather than drags. Ties break on
   theme name for determinism.
4. `themes.cluster_emergent` runs greedy leader clustering over TF-IDF
   vectors for responses no seed theme claimed. A response joins the first
   centroid with cosine similarity at or above 0.18. The centroid direction
   comes from the sum of equally weighted unit vectors. A response that
   matches no centroid seeds a new cluster. Clusters under the configured
   minimum stay unclassified. The three most common terms form the
   emergent label, which keeps the evidence
   visible in the name.
5. `sentiment` scores each response with a weighted lexicon, a three token
   negation window, and intensifier or dampener scaling. The score is the
   mean signed weight, clamped to [-1, 1].
6. `analyze` builds theme statistics, representative quotes ranked by theme
   match then sentiment clarity, period trend shares, segment comparison, and
   small sample warnings for themes, segments, and periods.
7. `export` renders Markdown, escaped HTML with no scripts, and JSON from the
   same analysis object, so the three formats cannot drift apart.

## Decisions and tradeoffs

- Deterministic over clever. No randomness anywhere: clustering order follows
  input order, tie breaks are alphabetical, and repeated runs produce byte
  identical JSON. A survey report that changes between runs cannot be argued
  with in a meeting.
- Single label assignment. A response counts toward one theme, which keeps
  shares summing to 100 percent and trend math honest. Multi label support is
  on the roadmap with fractional accounting.
- Lexicon sentiment over a model. It runs offline, explains itself word by
  word, and handles the negation cases that flip naive keyword counts. The
  cost is sarcasm and slang, which the limits section states plainly.
- Small sample warnings instead of silent precision. A share computed from
  six responses prints with a warning attached, in every format.
- Standard library only. The whole pipeline is text processing and counting;
  dependencies would add install friction without changing results.

## Failure behavior

Invalid input exits with code 2 and the full problem list on stderr. Nothing
is partially analyzed: a file with one bad rating refuses as a whole, because
a report built on silently dropped rows misstates every share.
