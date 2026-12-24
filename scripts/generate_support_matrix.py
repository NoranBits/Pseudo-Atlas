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

from pseudo_atlas.parser_config import REGISTRY
from pseudo_atlas.registry import convert_file

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "fixtures/fidelity_pairs.json"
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


def fingerprint():
    files = sorted([*ROOT.glob("pseudo_atlas/**/*.py"), *ROOT.glob("pseudo_atlas/**/*.json"), CATALOG, Path(__file__)])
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
                records.append(convert_file(root, path, "support-matrix", data_id, linguistic=True, max_snippet=4096))
                if path.read_text(encoding="utf-8") != source:
                    raise RuntimeError("Unexpected source mutation")
            status, details = classify(records)
            results.append({"id": name, "language": language, "status": status, "details": details})
    report = {"schema_version": 2, "fingerprint": data_id, "python": f"{sys.version_info.major}.{sys.version_info.minor}",
              "languages": list(REGISTRY["adapters"]), "results": results, "blind_reconstruction": "NOT_RUN"}
    report["metrics"] = metrics(report)
    return report


def rate(counts):
    total = sum(counts.values())
    return round(100 * counts["DISTINCT_RENDERED"] / total, 1) if total else None


def metrics(report):
    def one(rows):
        counts = Counter(r["status"] for r in rows)
        return {"probe_count": sum(counts.values()), "distinct_rendered_count": counts["DISTINCT_RENDERED"],
                "distinct_rate_percent": rate(counts)}
    return {"basis": "DISTINCT_RENDERED / all paired probes", "target_completion_percent": None,
            "target_completion_status": "TARGET_CORPUS_AND_ACCEPTANCE_NOT_FINALIZED",
            "by_language": {lang: one(r for r in report["results"] if r["language"] == lang) for lang in report["languages"]},
            "overall": one(report["results"])}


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
             f"Python {report['python']} · evidence fingerprint `{report['fingerprint']}` · blind reconstruction: NOT_RUN", "", summary(report), "",
             "Distinct means two rendered instruction trees differ after identity and source-location metadata are removed. Partial means an explicit projection gap. Information loss means different inputs rendered identically without a partial flag. Unavailable means a parser, input or projection error. A registered language with no probes is untested.", "",
             "## Progress definition", "", "Distinct rate = distinct rendered pairs divided by all probes in the fixed fixture catalog. Partial, information-loss and unavailable cases count as incomplete; untested languages have no measured rate. Overall is weighted by probe count, not the mean of language percentages. 100% in this column means all current pairs are distinguished, not complete language semantics.", "",
             "Overall product completion: **not measured**. A 100% product target requires an explicit finite versioned language-and-construct corpus, documented native distinctions, all required positive/negative checks and independent blind behavior validation. Expand the corpus as new requirements arise; record the denominator and compare only identical corpus revisions.", "",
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
    outputs = {readme: update_readme(readme.read_text(encoding="utf-8"), summary(report)), support: detail(report)}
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
