import json
import subprocess
import sys
import tempfile
import shutil
import unittest
from pathlib import Path
from pseudo_atlas.operations import CATALOG, load_catalog, resolve_operation
from pseudo_atlas.onboarding import inventory, Limits, run_cycle


class OnboardingTests(unittest.TestCase):
    def test_actual_separate_language_files(self):
        for language, path in CATALOG["language_registry"].items():
            data = CATALOG["language_dictionaries"][language]
            self.assertEqual(data["language"], language)
            self.assertTrue(path.startswith("languages/"))
        self.assertEqual(resolve_operation("cpp", "if_statement"), "IF")
        self.assertEqual(resolve_operation("python", "If"), "IF")

    def test_language_specific_definition_is_isolated(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            src = Path(__file__).resolve().parents[1] / "pseudo_atlas"
            shutil.copy(src / "operation_dictionary.json", root)
            shutil.copytree(src / "languages", root / "languages")
            cpp = root / "languages/cpp.json"
            data = json.loads(cpp.read_text())
            data["language_specific_operations"]["CPP_SCOPE_GUARD"] = {
                "category": "resource_and_async", "description": "fixture",
                "display_pattern": "SCOPE_GUARD", "linguistic_template": {"text": "Guard scope.", "slots": []}}
            data["grammar_mapping"]["fixture_native"] = "CPP_SCOPE_GUARD"
            cpp.write_text(json.dumps(data))
            catalog = load_catalog(root)
            self.assertIn("CPP_SCOPE_GUARD", catalog["operations"])
            self.assertNotIn("CPP_SCOPE_GUARD", catalog["language_mappings"]["python"].values())
            python = root / "languages/python.json"
            other = json.loads(python.read_text())
            other["grammar_mapping"]["fixture_native"] = "CPP_SCOPE_GUARD"
            python.write_text(json.dumps(other))
            with self.assertRaises(ValueError):
                load_catalog(root)

    def test_cli_unknown_rust_detected_without_execution(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)
            (path / "a.rs").write_text("fn main() {}")
            (path / "b.rs").write_text("fn f() {}")
            (path / "c.py").write_text("def f(x):\n    return x\n")
            out = json.loads(subprocess.check_output([sys.executable, "-m",
                "pseudo_atlas.onboarding", d, "--project", "fixture", "--revision", "1"]))
            self.assertEqual(out["blind_reconstruction"], "NOT_RUN")
            rust = [x for x in out["issues"] if x["language"] == "rust"]
            self.assertEqual(len(rust), 1)
            self.assertEqual(len(rust[0]["examples"]), 2)

    def test_stable_issue_identity_and_versioned_evidence(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"a.py").write_text("def f():\n    assert True\n")
            first=inventory(root,"fixture","r1")
            (root/"0.rs").write_text("fn main() {}")
            second=inventory(root,"fixture","r2")
            a=next(x for x in first["issues"] if x["kind"]=="MISSING_LINGUISTIC_RULE")
            b=next(x for x in second["issues"] if x["kind"]=="MISSING_LINGUISTIC_RULE")
            self.assertEqual(a["issue_id"],b["issue_id"])
            self.assertNotEqual(a["issue_version_id"],b["issue_version_id"])
            self.assertEqual(a["syntax"],"Assert")
            self.assertIn("Assert",a["question"])
            self.assertEqual(a["examples"][0]["source_span"],[2,4,2,15])
            self.assertTrue(a["examples"][0]["version_id"])
            self.assertTrue(a["procedure_ref"])
            self.assertTrue(a["validation_ref"])

    def test_truncation_is_distinct_from_missing_mapping(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "a.py").write_text("def f():\n    return " + repr("x" * 400))
            issues = inventory(root, "fixture", "r1")["issues"]
            issue = next(x for x in issues if x["kind"] == "EXCERPT_TRUNCATED")
            self.assertIn("bounded, faithful projection", issue["question"])
            self.assertFalse(any(x["kind"] == "MISSING_LINGUISTIC_RULE" for x in issues))

    def test_retry_fairness_and_evidence_gate(self):
        order = []
        def learn(i, prior):
            order.append(i["issue_id"])
            return {"fingerprint": len(order), "documentation_refs": ["fixture"]}
        def validate(i, c):
            if order.count(i["issue_id"]) == 1:
                return {"status": "FAIL"}
            return {"status": "PASS", "blind_isolation_verified": True,
                    "behavior_comparison_passed": True, "deterministic_regression_passed": True,
                    "candidate_fingerprint": c["fingerprint"], "evidence_ref": "simulated-fixture"}
        r = run_cycle([{"issue_id": x} for x in ["a", "b"]], learn, validate)
        self.assertEqual(order, ["a", "b", "a", "b"])
        self.assertEqual(r["status"], "PASS_TESTED_SCOPE")
        self.assertEqual(len(r["accepted"]), 2)

    def test_no_progress_and_unverified_pass(self):
        r = run_cycle([{"issue_id": "a"}],
                      lambda i,p: {"fingerprint": "same", "documentation_refs":["fixture"]},
                      lambda i,c: {"status": "PASS"})
        self.assertEqual(r["status"], "PARTIAL")
        self.assertEqual(len(r["events"]), 2)
        self.assertEqual(r["deferred"][0]["last_result"]["status"], "NO_PROGRESS")
        self.assertFalse(r["accepted"])

    def test_global_limit(self):
        r = run_cycle([{"issue_id":x} for x in ["a","b","c"]],
                      lambda i,p: {"fingerprint": i["issue_id"], "documentation_refs":["fixture"]},
                      lambda i,c: {"status":"FAIL"}, Limits(3, 1))
        self.assertEqual(len(r["events"]),1)
        self.assertEqual(len(r["deferred"]),3)
        self.assertFalse(r["accepted"])


if __name__ == "__main__":
    unittest.main()
