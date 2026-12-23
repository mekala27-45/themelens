import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from themelens.analyze import analyze
from themelens.evaluate import run_evaluation
from themelens.export import to_html, to_json, to_markdown
from themelens.ingest import InputError, load_config, load_csv, load_json, load_text
from themelens.models import Config, Response
from themelens.redact import redact
from themelens.sample import sample_labels, sample_responses
from themelens.sentiment import score_sentiment
from themelens.text import content_tokens, stem, tfidf_vectors, cosine


class IngestTests(unittest.TestCase):
    def test_csv_aliases_and_month_bucket(self):
        rows = load_csv("id,comment,plan,submitted_at,score\n1,Great setup,Free,2026-11-04,9\n")
        self.assertEqual(rows[0].segment, "free")
        self.assertEqual(rows[0].period, "2026-11")
        self.assertEqual(rows[0].rating, 9.0)

    def test_json_list_and_lines(self):
        self.assertEqual(len(load_json('[{"text": "one"}, {"text": "two"}]')), 2)
        self.assertEqual(len(load_json('{"text": "one"}\n{"text": "two"}')), 2)
        self.assertEqual(len(load_json('{"responses": [{"text": "one"}]}')), 1)

    def test_sniffing(self):
        self.assertEqual(len(load_text('[{"text": "one"}]')), 1)
        self.assertEqual(len(load_text("text\nhello there\n")), 1)

    def test_refusals_list_problems(self):
        for bad in ("id,segment\n1,free\n", '[{"text": ""}]', "[]", ""):
            with self.assertRaises(InputError):
                load_text(bad, "x.json" if bad.startswith("[") else "x.csv")

    def test_duplicate_ids_refused(self):
        with self.assertRaises(InputError):
            load_json('[{"id": "a", "text": "one"}, {"id": "a", "text": "two"}]')

    def test_rating_range_refused(self):
        with self.assertRaises(InputError):
            load_json('[{"text": "ok", "rating": -1}]')

    def test_config_validation(self):
        config = load_config('{"seed_themes": {"exports": ["export", "csv"]}, "min_emergent_cluster": 2}')
        self.assertEqual(config.seed_themes["exports"], ("export", "csv"))
        for bad in ('{"nope": 1}', '{"seed_themes": {"x": []}}', '{"min_emergent_cluster": 0}'):
            with self.assertRaises(InputError):
                load_config(bad)


class RedactTests(unittest.TestCase):
    def test_contact_details_masked(self):
        cleaned, count = redact("sam@example.com 555-014-2288 account ACC123456")
        self.assertEqual(count, 3)
        self.assertNotIn("@", cleaned)
        self.assertNotIn("555", cleaned)

    def test_plain_words_untouched(self):
        cleaned, count = redact("the ticket quickly resolved my question")
        self.assertEqual(count, 0)
        self.assertIn("ticket quickly", cleaned)

    def test_long_digit_run_masked(self):
        cleaned, _ = redact("reference 123456789 attached")
        self.assertNotIn("123456789", cleaned)


class SentimentTests(unittest.TestCase):
    def test_polarity(self):
        self.assertEqual(score_sentiment("great and helpful")[1], "positive")
        self.assertEqual(score_sentiment("slow and frustrating")[1], "negative")
        self.assertEqual(score_sentiment("the meeting moved")[1], "neutral")

    def test_negation_flips(self):
        self.assertLess(score_sentiment("not good")[0], 0)
        self.assertGreater(score_sentiment("not bad")[0], 0)

    def test_intensifier_strengthens(self):
        self.assertLess(score_sentiment("very slow")[0], score_sentiment("slow")[0])

    def test_score_bounded(self):
        score, _ = score_sentiment("excellent amazing fantastic perfect " * 5)
        self.assertLessEqual(score, 1.0)


class ThemeTests(unittest.TestCase):
    def test_sample_seed_assignment_exact(self):
        analysis = analyze(sample_responses())
        for item, label in zip(analysis.scored, sample_labels()):
            if label != "emergent":
                self.assertEqual(item.theme, label, item.response.text)

    def test_emergent_cluster(self):
        analysis = analyze(sample_responses())
        emergent = [t for t in analysis.themes if t.kind == "emergent"]
        self.assertEqual(len(emergent), 1)
        self.assertEqual(emergent[0].count, 4)

    def test_unclassified_below_cluster_minimum(self):
        rows = [Response("a", "zebra xylophone quokka"), Response("b", "pricing is expensive")]
        analysis = analyze(rows)
        names = {t.name for t in analysis.themes}
        self.assertIn("unclassified", names)

    def test_custom_seed_themes(self):
        rows = [Response("a", "export to csv please"), Response("b", "csv export again")]
        analysis = analyze(rows, Config(seed_themes={"exports": ("export", "csv")}))
        self.assertEqual(analysis.themes[0].name, "exports")

    def test_deterministic(self):
        first = to_json(analyze(sample_responses()))
        second = to_json(analyze(sample_responses()))
        self.assertEqual(first, second)


class AnalysisTests(unittest.TestCase):
    def setUp(self):
        self.analysis = analyze(sample_responses())

    def test_shares_sum_to_one(self):
        self.assertAlmostEqual(sum(t.share for t in self.analysis.themes), 1.0, places=3)

    def test_trend_and_segments(self):
        self.assertEqual(self.analysis.periods, ["2026-10", "2026-11"])
        self.assertEqual(self.analysis.segments, ["free", "pro"])
        pricing = next(r for r in self.analysis.trend if r["theme"] == "pricing")
        self.assertGreater(pricing["share_delta_first_last"], 0)

    def test_small_sample_warnings(self):
        self.assertTrue(any("segment free" in w for w in self.analysis.warnings))
        tiny = analyze([Response("a", "pricing is expensive")])
        self.assertTrue(any("small overall" in w for w in tiny.warnings))

    def test_quotes_redacted(self):
        quotes = " ".join(q for t in self.analysis.themes for q in t.quotes)
        self.assertNotIn("@example.com", quotes)
        self.assertNotIn("555-014", quotes)

    def test_exports(self):
        markdown = to_markdown(self.analysis)
        self.assertIn("## Themes", markdown)
        self.assertIn("Trend", markdown)
        page = to_html(self.analysis)
        self.assertIn("<table>", page)
        self.assertNotIn("<script", page)
        parsed = json.loads(to_json(self.analysis))
        self.assertEqual(parsed["total"], 36)

    def test_html_escaping(self):
        rows = [Response("a", "pricing <b>expensive</b> & rising")]
        page = to_html(analyze(rows))
        self.assertNotIn("<b>expensive</b>", page)
        self.assertIn("&lt;b&gt;", page)

    def test_evaluation_gates(self):
        result = run_evaluation()
        self.assertTrue(result["passed"], result)


class TextTests(unittest.TestCase):
    def test_stem_groups_variants(self):
        self.assertEqual(stem("crashes"), "crash")
        self.assertEqual(stem("loading"), "load")
        self.assertEqual(stem("across"), "across")

    def test_tfidf_cosine(self):
        vectors = tfidf_vectors([content_tokens("export spreadsheet numbers"),
                                 content_tokens("export spreadsheet finance"),
                                 content_tokens("pricing billing invoice")])
        self.assertGreater(cosine(vectors[0], vectors[1]), cosine(vectors[0], vectors[2]))


if __name__ == "__main__":
    unittest.main()
