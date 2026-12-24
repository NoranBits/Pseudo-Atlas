"""CLI: local read-only conversion of an explicitly selected source."""
import argparse
import json
from pathlib import Path

from .registry import convert_file
from .python_converter import SCHEMA_VERSION

EXCLUDED = {".git", ".venv", "venv", "__pycache__", "node_modules",
            "build", "dist", "output", "Intermediate", "Saved", "Binaries"}


def candidates(root: Path):
    # walk without following symlinks, never recurse into excluded dirs.
    import os
    for base, directories, filenames in os.walk(root, followlinks=False):
        directories[:] = sorted(d for d in directories
                                if d not in EXCLUDED and not d.startswith(".")
                                and not (Path(base) / d).is_symlink())
        for name in sorted(filenames):
            path = Path(base) / name
            if path.is_file() and not path.is_symlink() and not name.startswith("."):
                yield path


def main():
    parser = argparse.ArgumentParser(description="Convert source structure to JSON locally.")
    parser.add_argument("source", type=Path)
    parser.add_argument("--project", required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--cpp-headers", action="store_true", help="Explicitly treat ambiguous .h headers as C++")
    parser.add_argument("--view", choices=("full", "operations", "pseudocode"), default="full",
                        help="Full native structure, compact operation index, or English pseudocode")
    parser.add_argument("--max-snippet", type=int, help="Pseudocode excerpt limit (default 240; 1–100000).")
    args = parser.parse_args()
    if args.max_snippet is not None and (args.view != "pseudocode" or not 1 <= args.max_snippet <= 100_000):
        parser.error("--max-snippet requires --view pseudocode and a limit between 1 and 100000")
    if args.source.is_symlink():
        parser.error("symlink input is not supported")
    source = args.source.resolve()
    if not source.exists():
        parser.error("source does not exist")
    root = source if source.is_dir() else source.parent
    files = candidates(root) if source.is_dir() else [source]
    records = [convert_file(root, p, args.project, args.revision, cpp_headers=args.cpp_headers, linguistic=args.view == "pseudocode", max_snippet=args.max_snippet) for p in files]
    if args.view == "operations":
        def compact(record):
            r = {k: v for k, v in record.items() if k not in {"structure", "source_map", "coverage"}}
            spans = record.get("source_map", {})
            r["source_map"] = {o["node_id"]: spans[o["node_id"]]
                               for o in r.get("operation_index", []) if o["node_id"] in spans}
            return r
        records = [compact(r) for r in records]
    if args.view == "pseudocode":
        records = [{k:v for k,v in r.items() if k in
                    {"schema_version","path","language","project","revision","source_sha256",
                     "parser","status","logical_id","version_id","pseudocode","parse_diagnostics","error","detail","dependency"}}
                   for r in records]
    print(json.dumps({"schema_version": SCHEMA_VERSION, "records": records}, ensure_ascii=True,
                     allow_nan=False, separators=(",", ":")))
    return 1 if any(r["status"] in {"PARSE_ERROR", "READ_ERROR", "MISSING_DEPENDENCY", "PARSER_VERSION_MISMATCH", "LIMIT_ERROR"}
                    for r in records) else 0


if __name__ == "__main__":
    raise SystemExit(main())
