"""Natural-language matching and projection must preserve branch structure."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from pseudo_atlas.registry import convert_file
from pseudo_atlas.operations import CATALOG


class LinguisticTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)

    def convert(self, name, source):
        p=self.root/name
        p.write_text(source,encoding="utf-8")
        return convert_file(self.root,p,"fixture","r1",linguistic=True)

    def test_dictionary_templates_present(self):
        for op, definition in CATALOG["operations"].items():
            self.assertIn("linguistic_template",definition,op)
            self.assertTrue(definition["linguistic_template"]["text"])

    def test_equivalent_linguistic_branch_and_return(self):
        cases={"f.py":"def f(x):\n    if x > 0:\n        return x\n    else:\n        return -x\n",
               "f.cpp":"int f(int x){ if(x > 0) return x; else return -x; }",
               "f.ts":"function f(x:number){ if(x > 0) return x; else return -x; }"}
        for filename,source in cases.items():
            with self.subTest(filename=filename):
                r=self.convert(filename,source)
                projection=r["pseudocode"]
                self.assertEqual(projection["status"],"RENDERED_STRUCTURAL_PSEUDOCODE")
                fn=projection["instructions"][0]["branches"][0]["instructions"][0]
                self.assertTrue(fn["text"].startswith("Define the function "))
                branch=fn["branches"][0]["instructions"][0]
                self.assertEqual(branch["text"],"If x > 0 is true, perform the then branch.")
                self.assertEqual(branch["branches"][0]["branch"],"then")
                self.assertEqual(branch["branches"][0]["instructions"][0]["text"],"Return x.")
                self.assertEqual(branch["branches"][1]["branch"],"else")
                self.assertEqual(branch["branches"][1]["instructions"][0]["text"],"Return -x.")
                self.assertIn(branch["node_id"],r["source_map"])

    def test_signature_preserves_defaults_and_keyword_only(self):
        r=self.convert("a.py",'def f(x: int=3, *, flag: bool=True) -> str:\n    return "ok"\n')
        fn=r["pseudocode"]["instructions"][0]["branches"][0]["instructions"][0]
        self.assertIn("x: int=3, *, flag: bool=True",fn["text"])
        self.assertIn("-> str",fn["text"])

    def test_unknown_native_and_parse_error_explicit(self):
        r=self.convert("a.cpp","static_assert(true);")
        self.assertEqual(r["pseudocode"]["status"],"PARTIAL")
        self.assertTrue(r["pseudocode"]["unknowns"])
        bad=self.convert("bad.ts","function f( {")
        self.assertEqual(bad["pseudocode"]["status"],"UNAVAILABLE")

    def test_cli_pseudocode_view(self):
        p=self.root/"a.py";p.write_text("def f():\n    return 1\n")
        cmd=[sys.executable,"-m","pseudo_atlas",str(p),"--project","fixture","--revision","r1"]
        full=json.loads(subprocess.check_output(cmd))["records"][0]
        linguistic=json.loads(subprocess.check_output(cmd+["--view","pseudocode"]))["records"][0]
        self.assertEqual(full["version_id"],linguistic["version_id"])
        self.assertNotIn("structure",linguistic)
        self.assertEqual(linguistic["pseudocode"]["status"],"RENDERED_STRUCTURAL_PSEUDOCODE")


if __name__=="__main__": unittest.main()
