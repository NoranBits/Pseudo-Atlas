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

    def test_python_decorator_evaluation_and_application_order(self):
        def item(source):
            return self.convert("a.py", source)["pseudocode"]["instructions"][0]["branches"][0]["instructions"][0]
        a = item("@add_one\n@double\ndef f():\n    return 3\n")
        b = item("@double\n@add_one\ndef f():\n    return 3\n")
        self.assertEqual(a["decorators"]["evaluation_order"], ["add_one", "double"])
        self.assertEqual(a["decorators"]["application_order"], ["double", "add_one"])
        self.assertNotEqual(a["decorators"], b["decorators"])

    def test_class_construction_and_heritage(self):
        for name, a, b in (("a.py", "class Derived(A, B, metaclass=M): pass", "class Derived(B, A, metaclass=M): pass"),
                           ("a.cpp", "class Derived : public A {};", "class Derived : public B {};"),
                           ("a.ts", "class Derived extends A {}", "class Derived extends B {}")):
            with self.subTest(language=name):
                def item(source):
                    return self.convert(name, source)["pseudocode"]["instructions"][0]["branches"][0]["instructions"][0]
                one, two = item(a), item(b)
                self.assertNotEqual(one.get("native_heritage", one["text"]), two.get("native_heritage", two["text"]))
                if name.endswith(".py"):
                    self.assertIn("A, B, metaclass=M", one["text"])

    def test_long_excerpt_reports_partial(self):
        result = self.convert("a.py", "def f():\n    return " + repr("x" * 400))
        projection = result["pseudocode"]
        self.assertEqual(projection["status"], "PARTIAL")
        self.assertTrue(any("source_excerpt_truncated" in u["missing_slots"] for u in projection["unknowns"]))
        self.assertTrue(all(u["source_span"] == result["source_map"][u["node_id"]] for u in projection["unknowns"]))

    def test_expanded_snippet_has_distinct_projection_identity(self):
        path = self.root / "a.py"
        path.write_text("def f():\n    return " + repr("x" * 400))
        command = [sys.executable, "-m", "pseudo_atlas", str(path), "--project", "fixture",
                   "--revision", "r1", "--view", "pseudocode"]
        short = json.loads(subprocess.check_output(command))["records"][0]
        long = json.loads(subprocess.check_output(command + ["--max-snippet", "1024"]))["records"][0]
        self.assertEqual(short["version_id"], long["version_id"])
        self.assertNotEqual(short["pseudocode"]["projection_id"], long["pseudocode"]["projection_id"])
        self.assertEqual(long["pseudocode"]["status"], "RENDERED_STRUCTURAL_PSEUDOCODE")
        self.assertIn("x" * 400, json.dumps(long["pseudocode"]["instructions"]))

    def test_scope_and_no_op(self):
        source = "def outer():\n    x = 1\n    def inner():\n        nonlocal x\n        global y\n        pass\n"
        proj = self.convert("a.py", source)["pseudocode"]
        self.assertEqual(proj["status"], "RENDERED_STRUCTURAL_PSEUDOCODE")
        inner = proj["instructions"][0]["branches"][0]["instructions"][0]["branches"][0]["instructions"][1]
        self.assertEqual([x["op"] for x in inner["branches"][0]["instructions"]],
                         ["PYTHON_NONLOCAL", "PYTHON_GLOBAL", "PYTHON_PASS"])
        self.assertIn("bindings for x", inner["branches"][0]["instructions"][0]["text"])

    def test_python_parentheses_not_stripped_across_expression(self):
        proj = self.convert("a.py", "if (a) and (b):\n    pass\n")["pseudocode"]
        branch = proj["instructions"][0]["branches"][0]["instructions"][0]
        self.assertEqual(branch["text"], "If (a) and (b) is true, perform the then branch.")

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
