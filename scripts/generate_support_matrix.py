"""Generate bounded support evidence from registered languages and synthetic probes.

No source execution, model calls, parser installation, or converter modification.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from xml.sax.saxutils import escape

from pseudo_atlas.parser_config import REGISTRY
from pseudo_atlas.registry import convert_file

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "fixtures/fidelity_pairs.json"
BLIND_EVIDENCE = ROOT / "fixtures/blind_evidence.json"
START = "<!-- BEGIN GENERATED SUPPORT MATRIX -->"
END = "<!-- END GENERATED SUPPORT MATRIX -->"
IDENTITY = {"node_id", "projection_id", "record_version_id", "comment_id", "source_span", "source_order"}
STATUSES = ("DISTINCT_RENDERED", "PARTIAL", "INFORMATION_LOSS", "UNAVAILABLE")


def content_only(value):
    if isinstance(value, dict):
        return {k: content_only(v) for k, v in value.items() if k not in IDENTITY}
    if isinstance(value, list):
        return [content_only(v) for v in value]
    return value


def classify(records):
    states = [r.get("status", "UNKNOWN") for r in records]
    if states != ["PARSED", "PARSED"]:
        return "UNAVAILABLE", states
    projections = [r.get("pseudocode", {}) for r in records]
    states = [p.get("status", "UNKNOWN") for p in projections]
    if "UNAVAILABLE" in states or "UNKNOWN" in states:
        return "UNAVAILABLE", states
    if "PARTIAL" in states:
        return "PARTIAL", states
    if states != ["RENDERED_STRUCTURAL_PSEUDOCODE"] * 2:
        return "UNAVAILABLE", states
    if content_only(projections[0].get("instructions")) == content_only(projections[1].get("instructions")):
        return "INFORMATION_LOSS", states
    return "DISTINCT_RENDERED", states


def fingerprint(include_report=True):
    files = [*ROOT.glob("pseudo_atlas/**/*.py"), *ROOT.glob("pseudo_atlas/**/*.json"), CATALOG]
    if include_report:
        files.append(Path(__file__))
        if BLIND_EVIDENCE.exists():
            files.append(BLIND_EVIDENCE)
    files = sorted(files)
    h = hashlib.sha256()
    for path in files:
        h.update(path.relative_to(ROOT).as_posix().encode() + b"\0" + hashlib.sha256(path.read_bytes()).digest())
    return h.hexdigest()


def run_probes():
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    if catalog["schema_version"] != 1:
        raise ValueError("Unsupported probe schema")
    seen = set()
    results = []
    data_id = fingerprint()
    source_id = fingerprint(False)
    with TemporaryDirectory() as folder:
        root = Path(folder)
        for case in catalog["cases"]:
            name, language = case["id"], case["language"]
            if name in seen or language not in REGISTRY["adapters"]:
                raise ValueError("Duplicate probe ID or unregistered language")
            seen.add(name)
            if case["a"] == case["b"]:
                raise ValueError("Probe pair must contain different source")
            suffix = REGISTRY["adapters"][language]["extensions"][0]
            path = root / ("fixture" + suffix)
            records = []
            for source in (case["a"], case["b"]):
                path.write_text(source, encoding="utf-8")
                records.append(convert_file(root, path, "support-matrix", source_id, linguistic=True, max_snippet=4096))
                if path.read_text(encoding="utf-8") != source:
                    raise RuntimeError("Unexpected source mutation")
            status, details = classify(records)
            results.append({"id": name, "language": language, "status": status, "details": details,
                            "projection_ids": [r.get("pseudocode", {}).get("projection_id") for r in records]})
    report = {"schema_version": 3, "fingerprint": data_id, "source_fingerprint": source_id, "python": f"{sys.version_info.major}.{sys.version_info.minor}",
              "languages": list(REGISTRY["adapters"]), "results": results}
    evidence = json.loads(BLIND_EVIDENCE.read_text(encoding="utf-8")) if BLIND_EVIDENCE.exists() else None
    report["blind_evidence"] = accepted_evidence(report, evidence)
    report["metrics"] = metrics(report)
    return report


def accepted_evidence(report, evidence):
    """Reconcile authorized evidence records, not an actual blind evaluator."""
    if evidence is None:
        return {"status": "NOT_RUN", "accepted": [], "rejected": []}
    if evidence.get("schema_version") != 1 or evidence.get("source_fingerprint") != report["source_fingerprint"]:
        return {"status": "STALE_OR_INCOMPATIBLE", "accepted": [], "rejected": []}
    by_id = {r["id"]: r for r in report["results"]}
    rows = evidence.get("results", [])
    counts = Counter(row.get("case_id") for row in rows)
    accepted, rejected = [], []
    for row in rows:
        cid = row.get("case_id")
        probe = by_id.get(cid)
        refs = row.get("artifact_refs", [])
        if (counts[cid] != 1 or not probe or probe["status"] != "DISTINCT_RENDERED"
                or row.get("projection_ids") != probe["projection_ids"]
                or not all(probe["projection_ids"])
                or row.get("isolation_verified") is not True
                or not isinstance(refs, list) or len(refs) != 2
                or not all(isinstance(v, str) and v.strip() for v in refs)
                or not isinstance(row.get("evidence_ref"), str) or not row["evidence_ref"].strip()):
            rejected.append(cid)
            continue
        passed = (row.get("independent_evaluator_verified") is True
                  and row.get("behavior_comparison_passed") is True
                  and isinstance(row.get("behavior_evidence_ref"), str)
                  and bool(row["behavior_evidence_ref"].strip()))
        accepted.append({"case_id": cid, "behavior_verified": passed})
    return {"status": "ACCEPTED_RECORDS" if accepted else "NO_ACCEPTED_EVIDENCE",
            "accepted": accepted, "rejected": rejected}


def rate(counts):
    total = sum(counts.values())
    return round(100 * counts["DISTINCT_RENDERED"] / total, 1) if total else None


def metrics(report):
    evidence = report.get("blind_evidence", {"status": "NOT_RUN", "accepted": []})
    accepted = {x["case_id"]: x for x in evidence["accepted"]}
    def one(rows):
        rows = list(rows)
        counts = Counter(r["status"] for r in rows)
        total = sum(counts.values())
        completed = [accepted[r["id"]] for r in rows if r.get("id") in accepted]
        passed = sum(x["behavior_verified"] for x in completed)
        def stage(n, status):
            return {"completed": n, "total": total,
                    "percent": round(100*n/total,1) if total else None, "status": status if total else "UNTESTED"}
        blind_state = "EVIDENCE_RECORDED" if completed else evidence["status"] if evidence["status"] != "ACCEPTED_RECORDS" else "NOT_RUN"
        runtime_state = "VERIFIED" if passed else "NO_VERIFIED_RESULT" if completed else blind_state
        return {"probe_count": total, "distinct_rendered_count": counts["DISTINCT_RENDERED"],
                "distinct_rate_percent": rate(counts), "stages": {
                    "structural": stage(counts["DISTINCT_RENDERED"], "MEASURED"),
                    "blind": stage(len(completed), blind_state), "behavior": stage(passed, runtime_state)}}
    return {"basis": "completed pairs / current paired probe corpus, per stage", "target_completion_percent": None,
            "target_completion_status": "TARGET_CORPUS_AND_ACCEPTANCE_NOT_FINALIZED",
            "by_language": {lang: one(r for r in report["results"] if r["language"] == lang) for lang in report["languages"]},
            "overall": one(report["results"])}


def progress_svg(report):
    m = metrics(report)
    rows = list(m["by_language"].items()) + [("All probes", m["overall"])]
    width, height = 1000, 110 + 86*len(rows)
    def text(x,y,value,size=14,color="#d9e5f4",weight=400):
        return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}">{escape(value)}</text>'
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-labelledby="t d"><title id="t">Paired probe progression</title><desc id="d">Three cumulative evidence gates. Percentages count completed pairs, not full language support or model accuracy.</desc><rect width="{width}" height="{height}" rx="12" fill="#101a2d"/><g font-family="DejaVu Sans, Arial, sans-serif">',text(24,33,"PAIRED PROBE PROGRESSION",23,"#f2f6ff",750)]
    for j,title in enumerate(("01 Structural distinction","02 Blind reconstruction","03 Verified behavior")):
        out.append(text(152+j*278,61,title,15,"#c4d5ef",700))
    out.append(text(24,83,"Completion of current fixture pairs; 0% NOT RUN is not measured accuracy.",13,"#a8bcd5"))
    for i,(lang,row) in enumerate(rows):
        y = 95 + i*86
        out.append(text(24,y+31,lang,17,"#f2f6ff",700))
        for j,key in enumerate(("structural","blind","behavior")):
            stat = row["stages"][key]; x=152+j*278; w=250; value=stat["percent"]
            out.append(f'<rect x="{x}" y="{y+8}" width="{w}" height="20" rx="6" fill="#2a3a50"/>')
            if value:
                out.append(f'<rect x="{x}" y="{y+8}" width="{w*value/100:.2f}" height="20" rx="6" fill="#78d9c6"/>')
            label=(f'{value:.1f}% · {stat["completed"]}/{stat["total"]}' if value is not None else "Not measured")
            out.append(text(x,y+47,label,15,"#f2f6ff",700))
            out.append(text(x,y+64,stat["status"].replace("_"," "),11,"#a8bcd5"))
    out.append('</g></svg>')
    return '\n'.join(out)+'\n'


def summary(report):
    rows = ["| Language | Paired probes | Distinct | Partial | Information loss | Unavailable | Distinct rate |",
            "|---|---:|---:|---:|---:|---:|---:|"]
    def row(label, records):
        counts = Counter(r["status"] for r in records)
        percent = rate(counts)
        values = [label, sum(counts.values()), *(counts[s] for s in STATUSES),
                  f"{percent:.1f}%" if percent is not None else "Not measured"]
        return "| " + " | ".join(map(str, values)) + " |"
    for lang in report["languages"]:
        rows.append(row(lang, (r for r in report["results"] if r["language"] == lang)))
    rows.append(row("**All probes**", report["results"]))
    return "\n".join(rows)


def detail(report):
    lines = ["# Language support and known gaps", "", "Generated by `python -m scripts.generate_support_matrix`; do not edit by hand.", "",
             "This is a finite paired-source structural experiment, not full language coverage, runtime equivalence or blind reconstruction.", "",
             f"Python {report['python']} · evidence fingerprint `{report['fingerprint']}` · blind evidence: {report['blind_evidence']['status']}", "", "![Three-stage progression](Support-Progress.svg)", "", summary(report), "",
             "Distinct means two rendered instruction trees differ after identity and source-location metadata are removed. Partial means an explicit projection gap. Information loss means different inputs rendered identically without a partial flag. Unavailable means a parser, input or projection error. A registered language with no probes is untested.", "",
             "## Progress definition", "", "Distinct rate = distinct rendered pairs divided by all probes in the fixed fixture catalog. Partial, information-loss and unavailable cases count as incomplete; untested languages have no measured rate. Overall is weighted by probe count, not the mean of language percentages. 100% in this column means all current pairs are distinguished, not complete language semantics.", "",
             "The timeline uses the same paired probe denominator for structural distinction, accepted blind reconstruction, and independently accepted behavior. It never credits a later gate without evidence for the preceding one. Zero completed pairs before testing is not an accuracy score. The optional evidence input is documented in [blind validation](LANGUAGE-ONBOARDING-AND-BLIND-VALIDATION.md#reporting-accepted-blind-evidence).", "", "Overall product completion: **not measured**. A 100% product target requires an explicit finite versioned language-and-construct corpus, documented native distinctions, all required positive/negative checks and independent blind behavior validation. Expand the corpus as new requirements arise; record the denominator and compare only identical corpus revisions.", "",
             "## Known gaps", "", "| Language | Probe | Status |", "|---|---|---|"]
    for row in report["results"]:
        if row["status"] != "DISTINCT_RENDERED":
            lines.append(f"| {row['language']} | `{row['id']}` | {row['status']} |")
    lines += ["", "Reproduce with the [synthetic paired fixtures](../fixtures/fidelity_pairs.json). For full output use `python -m scripts.generate_support_matrix --json`. For extension workflow and acceptance, see [validation](VALIDATION.md) and [development flow](DEVELOPMENT-FLOW.md).", ""]
    return "\n".join(lines)


def update_readme(text, rendered):
    block = START + "\n" + rendered + "\n" + END
    if START in text and END in text:
        a, rest = text.split(START, 1)
        _, b = rest.split(END, 1)
        return a + block + b
    raise ValueError("Missing support matrix markers in README")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    modes = p.add_mutually_exclusive_group()
    modes.add_argument("--json", action="store_true", help="Print reusable evidence records, without changing files.")
    modes.add_argument("--check", action="store_true", help="Check generated Markdown, without changing files.")
    args = p.parse_args()
    report = run_probes()
    if args.json:
        print(json.dumps(report, indent=2))
        return 0
    readme = ROOT / "README.md"
    support = ROOT / "docs/SUPPORT.md"
    outputs = {readme: update_readme(readme.read_text(encoding="utf-8"), "![Three-stage progression](docs/Support-Progress.svg)\n\n" + summary(report)),
               support: detail(report), ROOT / "docs/Support-Progress.svg": progress_svg(report)}
    if args.check:
        stale = [p.relative_to(ROOT).as_posix() for p, content in outputs.items() if not p.exists() or p.read_text(encoding="utf-8") != content]
        if stale:
            print("Stale generated support views: " + ", ".join(stale))
            return 1
    else:
        for path, content in outputs.items():
            path.write_text(content, encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
