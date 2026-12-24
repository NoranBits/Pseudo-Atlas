"""CLI: local read-only conversion of an explicitly selected source."""
import argparse
import json
from pathlib import Path

from .registry import convert_file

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
    args = parser.parse_args()
    if args.source.is_symlink():
        parser.error("symlink input is not supported")
    source = args.source.resolve()
    if not source.exists():
        parser.error("source does not exist")
    root = source if source.is_dir() else source.parent
    files = candidates(root) if source.is_dir() else [source]
    records = [convert_file(root, p, args.project, args.revision) for p in files]
    print(json.dumps({"schema_version": 1, "records": records}, ensure_ascii=True,
                     allow_nan=False, separators=(",", ":")))
    return 1 if any(r["status"] in {"PARSE_ERROR", "READ_ERROR"}
                    for r in records) else 0


if __name__ == "__main__":
    raise SystemExit(main())
