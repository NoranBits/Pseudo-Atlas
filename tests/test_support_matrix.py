"""Support report status classification is independent of model calls."""
import unittest
from scripts.generate_support_matrix import accepted_evidence, classify, metrics, progress_svg, summary, update_readme, START, END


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

    def test_stages_do_not_infer_completion_without_evidence(self):
        report = {"source_fingerprint": "base", "languages": ["test"], "results": [
            {"id": "case", "language": "test", "status": "DISTINCT_RENDERED", "projection_ids": ["pa", "pb"]}]}
        report["blind_evidence"] = accepted_evidence(report, None)
        stages = metrics(report)["overall"]["stages"]
        self.assertEqual(stages["structural"]["percent"], 100)
        self.assertEqual(stages["blind"]["status"], "NOT_RUN")
        self.assertEqual(stages["behavior"]["completed"], 0)
        self.assertIn("NOT RUN", progress_svg(report))

    def test_stage_acceptance_requires_matching_isolated_artifacts_and_behavior_evidence(self):
        report = {"source_fingerprint": "base", "languages": ["test"], "results": [
            {"id": "case", "language": "test", "status": "DISTINCT_RENDERED", "projection_ids": ["pa", "pb"]}]}
        entry = {"case_id": "case", "projection_ids": ["pa", "pb"], "isolation_verified": True,
                 "artifact_refs": ["synthetic-a", "synthetic-b"], "evidence_ref": "synthetic-proof"}
        evidence = {"schema_version": 1, "source_fingerprint": "base", "results": [entry]}
        report["blind_evidence"] = accepted_evidence(report, evidence)
        stages = metrics(report)["overall"]["stages"]
        self.assertEqual(stages["blind"]["completed"], 1)
        self.assertEqual(stages["behavior"]["completed"], 0)
        entry.update(independent_evaluator_verified=True, behavior_comparison_passed=True,
                     behavior_evidence_ref="synthetic-evaluator")
        report["blind_evidence"] = accepted_evidence(report, evidence)
        self.assertEqual(metrics(report)["overall"]["stages"]["behavior"]["completed"], 1)
        entry["projection_ids"] = ["stale", "pb"]
        self.assertFalse(accepted_evidence(report, evidence)["accepted"])
        evidence["source_fingerprint"] = "old"
        self.assertEqual(accepted_evidence(report, evidence)["status"], "STALE_OR_INCOMPATIBLE")
        evidence["source_fingerprint"] = "base"
        entry["projection_ids"] = ["pa", "pb"]
        evidence["results"] = [entry, entry]
        self.assertFalse(accepted_evidence(report, evidence)["accepted"])
