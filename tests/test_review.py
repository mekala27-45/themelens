import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from themelens.analyze import analyze
from themelens.export import to_html, to_json, to_markdown
from themelens.ingest import load_text
from themelens.models import Response
from themelens.redact import redact
from themelens.themes import cluster_emergent


class ReviewTests(unittest.TestCase):
    def test_one_json_lines_record(self):
        for filename in ("one.jsonl", "one.ndjson"):
            rows = load_text('{"comment":"Setup was easy"}\n', filename)
            self.assertEqual([r.text for r in rows], ["Setup was easy"])

    def test_contact_only_text_does_not_create_a_support_theme(self):
        report = analyze([Response("a", "support@privateword.example")])
        self.assertEqual(report.themes[0].name, "unclassified")
        self.assertEqual(report.themes[0].top_terms, ())
        self.assertEqual(report.themes[0].quotes, ("[email]",))
        self.assertEqual(report.redactions, 1)

    def test_contact_words_cannot_change_sentiment_or_reappear_in_exports(self):
        contact = "terrible@privateword.example HTTPS://privateword.example/help (555)123-4567"
        text = "The price is great"
        clean = analyze([Response("a", text)])
        report = analyze([Response("a", f"{text} {contact}")])
        self.assertEqual(report.sentiment_mean, clean.sentiment_mean)
        self.assertEqual(report.themes[0].top_terms, clean.themes[0].top_terms)
        self.assertEqual(report.redactions, 3)
        for render in (to_json, to_markdown, to_html):
            output = render(report).lower()
            for fragment in ("privateword", "terrible", "123-4567"):
                self.assertNotIn(fragment, output)
            self.assertIn("[email]", output)

    def test_common_contact_tokens_cannot_name_an_emergent_cluster(self):
        rows = [Response(str(i), f"alias{i}@privateword.example") for i in range(3)]
        report = analyze(rows)
        self.assertEqual([t.name for t in report.themes], ["unclassified"])
        self.assertNotIn("privateword", to_json(report))
        self.assertEqual(redact("WWW.example.org/x"), ("[link]", 1))

    def test_new_members_have_equal_weight_in_the_centroid(self):
        docs = [["amber", "birch"], ["birch", "cedar"], ["cedar", "denim"]]
        # The last vector scores about 0.253 against the normalized sum.
        joined = cluster_emergent(docs, [0, 1, 2], 3, threshold=0.23)
        self.assertEqual(set(joined), {0, 1, 2})
        self.assertEqual(len(set(joined.values())), 1)
        self.assertEqual(cluster_emergent(docs, [0, 1, 2], 3, threshold=0.27), {})
