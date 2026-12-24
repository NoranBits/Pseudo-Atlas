"""Support report status classification is independent of model calls."""
import unittest
from scripts.generate_support_matrix import classify, metrics, summary, update_readme, START, END


def record(text, status="RENDERED_STRUCTURAL_PSEUDOCODE", node="a"):
    return {"status": "PARSED", "pseudocode": {"status": status, "instructions": [{"node_id": node, "text": text}]}}


class SupportMatrixTests(unittest.TestCase):
    def test_classifies_content_not_identity(self):
        self.assertEqual(classify([record("same"), record("same", node="b")])[0], "INFORMATION_LOSS")
        self.assertEqual(classify([record("one"), record("two")])[0], "DISTINCT_RENDERED")
        self.assertEqual(classify([record("same"), record("same", "PARTIAL")])[0], "PARTIAL")
        self.assertEqual(classify([record("one"), {"status": "MISSING_DEPENDENCY"}])[0], "UNAVAILABLE")

    def test_summary_is_reusable_and_scoped(self):
        report = {"languages": ["other", "untested"], "results": [{"language": "other", "status": "PARTIAL"}]}
        rendered = summary(report)
        self.assertIn("| other | 1 | 0 | 1 | 0 | 0 | 0.0% |", rendered)
        self.assertIn("| untested | 0 | 0 | 0 | 0 | 0 | Not measured |", rendered)
        self.assertIsNone(metrics(report)["by_language"]["untested"]["distinct_rate_percent"])
        self.assertIsNone(metrics(report)["target_completion_percent"])
        weighted = {"languages": ["a", "b"], "results": [{"language": "a", "status": "DISTINCT_RENDERED"}, {"language": "b", "status": "PARTIAL"}, {"language": "b", "status": "UNAVAILABLE"}]}
        self.assertEqual(metrics(weighted)["overall"]["distinct_rate_percent"], 33.3)
        source = "before\n" + START + "\nold\n" + END + "\nafter"
        new = update_readme(source, rendered)
        self.assertTrue(new.startswith("before\n"))
        self.assertTrue(new.endswith("\nafter"))
        self.assertEqual(update_readme(new, rendered), new)
