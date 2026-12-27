"""Generate exact pins and plaintext notices from the same approved registry."""
import argparse
from pathlib import Path
from .parser_config import ROOT, load_registry


def render(root=ROOT):
    root = Path(root)
    cfg = load_registry(root)
    packages = cfg["packages"]
    order = [cfg["core_package"]] + sorted(set(packages) - {cfg["core_package"]})
    requirements = "# Generated from pseudo_atlas/parser_registry.json. Optional local parsers.\n# Direct pins only; transitive dependency closure is not locked.\n"
    notices = "THIRD-PARTY NOTICES\n\nOptional parser dependencies; their original licenses remain unchanged.\n"
    for name in order:
        p = packages[name]
        requirements += f"{name}=={p['version']}\n"
        notices += f"\n{name} ({p['license']})\n{p['upstream']}\n"
        notices += "\n" + (root / p["notice"]).read_text(encoding="utf-8").rstrip("\n") + "\n"
    return {"requirements.txt": requirements, "THIRD_PARTY_NOTICES": notices}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail if generated files differ")
    args = parser.parse_args()
    outputs = render()
    if args.check:
        stale = [p for p, content in outputs.items()
                 if not (ROOT / p).is_file() or (ROOT / p).read_text(encoding="utf-8") != content]
        if stale:
            print("Stale generated files: " + ", ".join(stale))
            return 1
        return 0
    for p, content in outputs.items():
        (ROOT / p).write_text(content, encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
