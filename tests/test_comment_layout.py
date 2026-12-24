"""Exact comment preservation and source-order projection without execution."""
import json
from pathlib import Path
import tempfile
import unittest

from pseudo_atlas.registry import convert_file

class CommentLayoutTests(unittest.TestCase):
    def convert(self,name,source):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            file=root/name
            raw=source.encode("utf-8")
            file.write_bytes(raw)
            result=convert_file(root,file,"comment-test","r1",linguistic=True)
            self.assertEqual(file.read_bytes(),raw)
        self.assertEqual(result["status"],"PARSED")
        projection=result["pseudocode"]
        self.assertEqual(projection["comment_status"],"EXTRACTED")
        return result,projection

    def comments(self,projection,source,wanted):
        layout=projection["source_order"]
        notes=[item for item in layout if item["kind"]=="COMMENT"]
        self.assertEqual([x["raw"] for x in notes],wanted)
        self.assertEqual(len({x["comment_id"] for x in notes}),len(notes))
        lines=source.encode("utf-8").split(b"\n")
        for note in notes:
            a,b,c,d=note["source_span"]
            raw=(lines[a-1][b:d] if a==c else b"\n".join([lines[a-1][b:]]+lines[a:c-1]+[lines[c-1][:d]]))
            self.assertEqual(raw.decode(),note["raw"])
            self.assertEqual(note["provenance"],"SOURCE_COMMENT")
        return notes

    def test_python_placement_marker_and_string_decoy(self):
        src='# WHY: outside\ndef f():\n    # body note\n    é = "# WHY: decoy"  # REF: budget-ledger\n    return é\n# last note\n'
        r,p=self.convert("f.py",src)
        notes=self.comments(p,src,["# WHY: outside","# body note","# REF: budget-ledger","# last note"])
        self.assertEqual(notes[0]["text"]," WHY: outside")
        self.assertEqual(notes[0]["marker"],"WHY")
        self.assertEqual(notes[1]["marker"],None)
        self.assertEqual(notes[2]["marker"],"REF")
        self.assertEqual(notes[2]["source_span"][1],len('    é = "# WHY: decoy"  '.encode()))
        self.assertIn("WHY: decoy",str(p["instructions"]))
        ids={n["node_id"] for n in r["structure"]["body"]}
        function=next(iter(ids))
        layout=p["source_order"]
        begin=next(i for i,e in enumerate(layout) if e["kind"]=="BEGIN" and e["node_id"]==function)
        end=next(i for i,e in enumerate(layout) if e["kind"]=="END" and e["node_id"]==function)
        pos=[layout.index(x) for x in notes]
        self.assertLess(pos[0],begin)
        self.assertTrue(begin<pos[1]<pos[2]<end<pos[3])

    def test_cpp_ts_tsx_comment_tokens_and_source_orders(self):
        inputs={
            "f.cpp":'// lead\nint f(){ /* inside é\n    note */ const char* x="// decoy"; // inline\nreturn 3; }\n// after\n',
            "f.ts":'// lead\nfunction f(){ /* inside é\n    note */ const x="// decoy"; // inline\nreturn 3; }\n// after\n',
            "f.tsx":'// lead\nfunction f(){ /* inside é\n    note */ const x="// decoy"; // inline\nreturn 3; }\n// after\n',
        }
        for name,src in inputs.items():
            with self.subTest(name=name):
                _,p=self.convert(name,src)
                notes=self.comments(p,src,['// lead','/* inside é\n    note */','// inline','// after'])
                self.assertEqual(notes[0]["text"]," lead")
                self.assertEqual(notes[1]["text"]," inside é\n    note ")
                self.assertIn("// decoy",str(p["instructions"]))
                self.assertNotIn("inside é",str(p["instructions"]))
                self.assertIsNotNone(notes[1]["containing_node_id"])
                layout=p["source_order"]
                function=p["instructions"][0]["branches"][0]["instructions"][0]["node_id"]
                begin=next(i for i,e in enumerate(layout) if e["kind"]=="BEGIN" and e["node_id"]==function)
                end=next(i for i,e in enumerate(layout) if e["kind"]=="END" and e["node_id"]==function)
                pos=[layout.index(x) for x in notes]
                self.assertTrue(pos[0]<begin<pos[1]<pos[2]<end<pos[3])

    def test_tsx_jsx_comment(self):
        src="const item = <div>{/* JSX intent */}</div>;"
        _,p=self.convert("f.tsx",src)
        self.comments(p,src,["/* JSX intent */"])

    def test_comment_in_expression_is_not_duplicated(self):
        for name,src,note in [
            ("f.py","def f(\n    x,  # signature note\n):\n    return (\n        x  # expression note\n    )\n","# signature note"),
            ("f.cpp","int f(){return (1 /* expression note */ + 2);}", "/* expression note */"),
            ("f.ts","function f(){return (1 /* expression note */ + 2);}", "/* expression note */"),
        ]:
            with self.subTest(name=name):
                _,p=self.convert(name,src)
                raws=[x["raw"] for x in p["source_order"] if x["kind"]=="COMMENT"]
                self.assertIn(note,raws)
                self.assertNotIn("expression note",str(p["instructions"]))
                self.assertNotIn("signature note",str(p["instructions"]))

    def test_comment_only_and_crlf(self):
        for src in ("# only", "# unicode é\r\n# second\r\n"):
            _,p=self.convert("f.py",src)
            self.comments(p,src,["# only"] if "\r" not in src else ["# unicode é","# second"])

    def test_ref_unresolved_without_symbol_resolver(self):
        _, p = self.convert("a.py", "# REF: module.symbol\nx = 1\n")
        comment = next(e for e in p["source_order"] if e["kind"] == "COMMENT")
        self.assertEqual(comment["marker"], "REF")
        self.assertEqual(comment["reference_status"], "UNRESOLVED")

    def test_cli_retains_layout_and_id(self):
        with tempfile.TemporaryDirectory() as folder:
            import subprocess,sys
            p=Path(folder)/"f.py"
            p.write_text("# note\nvalue = 1\n")
            command=[sys.executable,"-m","pseudo_atlas",str(p),"--project","test","--revision","r1"]
            full=json.loads(subprocess.check_output(command))["records"][0]
            presented=json.loads(subprocess.check_output(command+["--view","pseudocode"]))["records"][0]
            self.assertEqual(full["version_id"],presented["version_id"])
            self.assertEqual(presented["pseudocode"]["projection_schema_version"],3)
            self.assertTrue(presented["pseudocode"]["projection_id"])
            self.assertEqual([x["text"] for x in presented["pseudocode"]["source_order"] if x["kind"]=="COMMENT"],[" note"])

if __name__=="__main__":
    unittest.main()
