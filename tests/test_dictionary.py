import json
import subprocess
import sys
import tempfile
from pathlib import Path
import unittest
from pseudo_atlas.operations import CATALOG, MAPPINGS, resolve_operation


class DictionaryTests(unittest.TestCase):
    def test_all_mappings_have_category_and_pattern(self):
        for language, mapping in MAPPINGS.items():
            for syntax, op in mapping.items():
                self.assertIn(op, CATALOG["operations"], (language,syntax))
                info=CATALOG["operations"][op]
                self.assertIn(op, CATALOG["categories"][info["category"]])
                self.assertTrue(info["display_pattern"])

    def test_exact_lookup_unknown_and_context(self):
        self.assertEqual(resolve_operation("python","If"),"IF")
        self.assertEqual(resolve_operation("cpp","if_statement"),"IF")
        self.assertEqual(resolve_operation("typescript","if_statement"),"IF")
        self.assertEqual(resolve_operation("cpp","binary_expression",operator=">"),"COMPARE")
        self.assertEqual(resolve_operation("cpp","binary_expression",operator="+"),"BINARY")
        self.assertEqual(resolve_operation("cpp","new_future_node"),"NATIVE_SYNTAX")
        self.assertEqual(resolve_operation("typescript","function_declaration",child_types=["async"]),"ASYNC_FUNCTION")

    def test_tree_sitter_mappings_exist_in_pinned_grammars(self):
        from tree_sitter import Language
        import tree_sitter_cpp as cpp
        import tree_sitter_typescript as ts
        for name, grammar in [("cpp", cpp.language()), ("typescript", ts.language_typescript()),
                              ("tsx", ts.language_tsx())]:
            lang = Language(grammar)
            native = {lang.node_kind_for_id(i) for i in range(lang.node_kind_count)
                      if lang.node_kind_is_named(i)}
            self.assertFalse(set(MAPPINGS[name]) - native, name)

    def test_dictionary_cli_and_compact_source_map(self):
        result=json.loads(subprocess.check_output([sys.executable,"-m","pseudo_atlas.dictionary","--op","IF"]))
        self.assertEqual(result["operations"]["IF"]["native_syntax"]["cpp"],["if_statement"])
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"f.py";p.write_text("def f(x):\n    if x: return x\n    return 0\n")
            cmd=[sys.executable,"-m","pseudo_atlas",str(p),"--project","fixture","--revision","1"]
            full=json.loads(subprocess.check_output(cmd))
            compact=json.loads(subprocess.check_output(cmd+["--view","operations"]))
            self.assertEqual(full["schema_version"],2)
            self.assertEqual(compact["records"][0]["operation_index"],full["records"][0]["operation_index"])
            self.assertEqual(compact["records"][0]["version_id"],full["records"][0]["version_id"])
            self.assertNotIn("structure",compact["records"][0])
            for item in compact["records"][0]["operation_index"]:
                self.assertIn(item["node_id"],compact["records"][0]["source_map"])


if __name__=="__main__": unittest.main()
