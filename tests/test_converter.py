import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pseudo_atlas.python_converter import convert_python
from pseudo_atlas.registry import convert_file


class ConverterTests(unittest.TestCase):
    def test_function_and_return_order(self):
        code = 'def f(x: str) -> str:\n    """description"""\n    if x == "fact":\n        return "semantic"\n    return "working"\n'
        r = convert_python(code, "sample.py", "sample", "a")
        f = r["structure"]["body"][0]
        self.assertEqual(f["op"], "FUNCTION")
        self.assertEqual(f["body"][0]["value"]["value"], "description")
        self.assertEqual(f["body"][1]["op"], "IF")
        self.assertEqual(f["body"][1]["body"][0]["value"]["value"], "semantic")
        self.assertEqual(f["body"][2]["value"]["value"], "working")
        self.assertIn(f["node_id"], r["source_map"])
        reference = f["body"][1]["test"]["left"]
        self.assertEqual(reference["id"], "x")
        self.assertIn(reference["node_id"], r["source_map"])

    def test_source_identity(self):
        a = convert_python("x=1", "f.py", "sample", "a")
        b = convert_python("x=2", "f.py", "sample", "a")
        self.assertEqual(a["logical_id"], b["logical_id"])
        self.assertNotEqual(a["version_id"], b["version_id"])
        self.assertEqual(a, convert_python("x=1", "f.py", "sample", "a"))

    def test_exception_and_loop(self):
        r = convert_python("try:\n    for i in range(3):\n        if i: break\nexcept Exception:\n    raise\n", "a.py", "p", "v")
        node = r["structure"]["body"][0]
        self.assertEqual(node["op"], "TRY")
        self.assertEqual(node["body"][0]["op"], "FOR")
        self.assertEqual(node["handlers"][0]["op"], "EXCEPTION_HANDLER")

    def test_literals_serializable(self):
        r = convert_python("x = b'byte'\ny = 2j\nz = ...\nw=1e999", "a.py", "p", "v")
        json.dumps(r, allow_nan=False)

    def test_unsupported_and_invalid(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            p = root / "file.rs"
            p.write_text("let x = 1;")
            self.assertEqual(convert_file(root, p, "p", "v")["status"], "UNSUPPORTED")
            p = root / "broken.py"
            p.write_text("def ???")
            self.assertEqual(convert_file(root, p, "p", "v")["status"], "PARSE_ERROR")

    def test_not_executed(self):
        r = convert_python('raise RuntimeError("never execute")', "a.py", "p", "v")
        self.assertEqual(r["status"], "PARSED")


if __name__ == "__main__":
    unittest.main()
