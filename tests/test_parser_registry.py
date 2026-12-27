"""Registry extension and generated legal notices without installation or model calls."""
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from pseudo_atlas.parser_config import ROOT, REGISTRY, load_registry
from pseudo_atlas.parser_notices import render
from pseudo_atlas.registry import build_converters, convert_file


class ParserRegistryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        shutil.copytree(ROOT / "pseudo_atlas", self.root / "pseudo_atlas")
        shutil.copytree(ROOT / "LICENSES", self.root / "LICENSES")

    def extend(self):
        # Synthetic, non-activating extension: no download/import of any grammar.
        p = self.root / "pseudo_atlas/parser_registry.json"
        config = json.loads(p.read_text())
        notice = self.root / "LICENSES/fixture-MIT.txt"
        notice.write_text("Synthetic notice fixture; no real package.\n")
        config["packages"]["tree-sitter-fixture"] = {
            "version": "1.2.3", "license": "MIT", "upstream": "https://github.com/example/fixture",
            "notice": "LICENSES/fixture-MIT.txt",
            "notice_sha256": hashlib.sha256(notice.read_text(encoding="utf-8").encode("utf-8")).hexdigest()}
        config["adapters"]["fixture"] = {"backend": "tree_sitter", "extensions": [".fixture"],
            "package": "tree-sitter-fixture", "module": "tree_sitter_fixture", "factory": "language",
            "signature_style": "unknown"}
        p.write_text(json.dumps(config))
        d = self.root / "pseudo_atlas/operation_dictionary.json"
        dictionary = json.loads(d.read_text())
        dictionary["language_registry"]["fixture"] = "languages/fixture.json"
        d.write_text(json.dumps(dictionary))
        (self.root / "pseudo_atlas/languages/fixture.json").write_text(json.dumps({
            "schema_version": 1, "language": "fixture",
            "dictionary_version": 1, "grammar_mapping": {},
            "contextual_rules": [], "field_bindings": {},
            "language_specific_operations": {}, "provenance": {}}))
        return config

    def test_requirements_manifest_uses_registry_pins(self):
        cfg = load_registry(ROOT)
        order = [cfg["core_package"]] + sorted(set(cfg["packages"]) - {cfg["core_package"]})
        expected = [f"{name}=={cfg['packages'][name]['version']}" for name in order]
        actual = [line for line in render()["requirements.txt"].splitlines() if line and not line.startswith("#")]
        self.assertEqual(actual, expected)
        self.assertIn("transitive dependency closure is not locked", render()["requirements.txt"])
        self.assertFalse((ROOT / "requirements-parsers.txt").exists())

    def test_existing_generated_outputs(self):
        for path, content in render().items():
            self.assertEqual((ROOT / path).read_text(encoding="utf-8"), content)
        self.assertIn(".tsx", build_converters())

    def test_new_registry_entry_updates_all_outputs(self):
        self.extend()
        cfg = load_registry(self.root)
        self.assertEqual(build_converters(cfg)[".fixture"][0], "fixture")
        outputs = render(self.root)
        self.assertIn("tree-sitter-fixture==1.2.3", outputs["requirements.txt"])
        self.assertIn("Synthetic notice fixture", outputs["THIRD_PARTY_NOTICES"])

    def test_notice_unchanged_when_version_only_changes(self):
        cfg = self.extend()
        before = render(self.root)
        cfg["packages"]["tree-sitter-fixture"]["version"] = "1.2.4"
        (self.root / "pseudo_atlas/parser_registry.json").write_text(json.dumps(cfg))
        after = render(self.root)
        self.assertNotEqual(before["requirements.txt"], after["requirements.txt"])
        self.assertEqual(before["THIRD_PARTY_NOTICES"], after["THIRD_PARTY_NOTICES"])

    def test_modified_notice_fails(self):
        self.extend()
        (self.root / "LICENSES/fixture-MIT.txt").write_text("changed")
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            load_registry(self.root)

    def test_ambiguous_suffix_fails(self):
        config = self.extend()
        config["adapters"]["fixture"]["extensions"] = [".cpp"]
        (self.root / "pseudo_atlas/parser_registry.json").write_text(json.dumps(config))
        with self.assertRaisesRegex(ValueError, "suffix"):
            load_registry(self.root)

    def test_unreviewed_license_fails(self):
        config = self.extend()
        config["packages"]["tree-sitter-fixture"]["license"] = "UNKNOWN"
        (self.root / "pseudo_atlas/parser_registry.json").write_text(json.dumps(config))
        with self.assertRaisesRegex(ValueError, "license"):
            load_registry(self.root)

    def test_version_drift_is_explicit(self):
        p = self.root / "test.cpp"
        p.write_text("int f() { return 1; }")
        with patch("pseudo_atlas.tree_sitter_converter.version", return_value="99.0.0"):
            result = convert_file(self.root, p, "test", "rev")
        self.assertEqual(result["status"], "PARSER_VERSION_MISMATCH")
        self.assertIn("expected", result["detail"])
