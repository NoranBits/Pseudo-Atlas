"""Cross-language parser contracts; only fixed synthetic fixtures."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from pseudo_atlas.registry import convert_file


def ops(record):
    return [op["op"] for op in record["operation_index"]]


def walk(node):
    yield node
    for c in node.get("children", []):
        yield from walk(c["node"])


class MultilanguageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def convert(self, name, content, **kwargs):
        p = self.root / name
        p.write_bytes(content.encode("utf-8"))
        return convert_file(self.root, p, "fixture", "test-v1", **kwargs)

    def test_common_operations_and_order(self):
        cases = {
            "f.py": 'def f(x):\n    if x > 0:\n        return x\n    return -x\n',
            "f.cpp": 'int f(int x) { if(x > 0) return x; return -x; }',
            "f.ts": 'function f(x: number): number { if(x > 0) return x; return -x; }',
        }
        for name, content in cases.items():
            with self.subTest(name=name):
                r = self.convert(name, content)
                self.assertEqual(r["status"], "PARSED")
                filtered = [x for x in ops(r) if x in {"MODULE","FUNCTION","IF","COMPARE","RETURN"}]
                self.assertEqual(filtered, ["MODULE","FUNCTION","IF","COMPARE","RETURN","RETURN"])
                self.assertEqual(r["source_sha256"], hashlib.sha256(content.encode()).hexdigest())
                self.assertEqual(r["semantic_status"], "STRUCTURAL_ONLY")
                json.dumps(r, allow_nan=False)

    def test_cpp_operators_literals_macro_and_headers(self):
        src = '#include <vector>\n#define SIZE 3\nint f(int x) { for(int i=0;i<SIZE;i++) { x+=i; } return x; }'
        r = self.convert("f.hpp", src)
        self.assertEqual(r["status"], "PARSED")
        for op in ("IMPORT","MACRO","FOR","UPDATE","RETURN"):
            self.assertIn(op, ops(r))
        token_text = [n.get("text") for n in walk(r["structure"])]
        self.assertIn("+=", token_text)
        self.assertEqual(self.convert("f.h", src)["status"], "UNSUPPORTED")
        self.assertEqual(self.convert("f.h", src, cpp_headers=True)["status"], "PARSED")

    def test_ts_async_types_and_tsx(self):
        r = self.convert("a.ts", 'interface User { name: string }\nasync function f(u: User) { return await g(u); }')
        self.assertEqual(r["status"], "PARSED")
        for op in ("INTERFACE", "ASYNC_FUNCTION", "AWAIT", "CALL"):
            self.assertIn(op, ops(r))
        x = self.convert("a.tsx", 'const View = () => <div>Hello</div>;')
        self.assertEqual(x["status"], "PARSED")
        self.assertIn("LAMBDA", ops(x))
        self.assertTrue(any(n["syntax"]=="jsx_element" for n in walk(x["structure"])))

    def test_invalid_never_silent_success(self):
        for f, src in [("a.cpp","int f( {"),("a.ts","function f( {")]:
            with self.subTest(f=f):
                r = self.convert(f, src)
                self.assertEqual(r["status"], "PARSE_ERROR")
                self.assertTrue(r["parse_diagnostics"])

    def test_exact_utf8_source_spans_and_identity(self):
        src='// é\nconst greeting: string = "árvíz";\n'
        r = self.convert("a.ts", src)
        nodes = list(walk(r["structure"]))
        literal = next(n for n in nodes if n.get("text") == "árvíz")
        row, col, end_row, end_col = r["source_map"][literal["node_id"]]
        self.assertEqual(row, end_row)
        self.assertEqual(src.encode().splitlines()[row-1][col:end_col].decode(), "árvíz")
        self.assertEqual(r,self.convert("a.ts",src))
        changed=self.convert("a.ts",src.replace("árvíz","other"))
        self.assertEqual(r["logical_id"],changed["logical_id"])
        self.assertNotEqual(r["version_id"],changed["version_id"])
        self.assertEqual(len({n["node_id"] for n in nodes}),len(nodes))

    def test_missing_optional_parser(self):
        with patch("pseudo_atlas.registry.CONVERTERS", {".cpp": ("cpp", lambda *a, **k: (_ for _ in ()).throw(ModuleNotFoundError(name="tree_sitter_cpp")))}):
            r=self.convert("missing.cpp","int x;")
            self.assertEqual(r["status"],"MISSING_DEPENDENCY")
        self.assertEqual(self.convert("ok.py","x=1")["status"],"PARSED")

    def test_no_source_execution(self):
        r=self.convert("no.ts",'throw new Error("must never run");')
        self.assertEqual(r["status"],"PARSED")
        self.assertIn("RAISE",ops(r))


if __name__ == "__main__":
    unittest.main()
