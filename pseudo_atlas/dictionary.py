"""Query the same operation dictionary used by every parser."""
import argparse
import json

from .operations import CATALOG, MAPPINGS, resolve_operation


def main():
    p = argparse.ArgumentParser(description="Search Pseudo Atlas operation dictionary locally.")
    p.add_argument("--language", choices=sorted(MAPPINGS))
    p.add_argument("--syntax", help="Exact native parser node type; requires language.")
    p.add_argument("--category", choices=sorted(CATALOG["categories"]))
    p.add_argument("--op", choices=sorted(CATALOG["operations"]))
    p.add_argument("--operator", help="Optional native operator for contextual matching.")
    p.add_argument("--child-type", action="append", default=[])
    a = p.parse_args()
    if a.syntax and not a.language:
        p.error("--syntax requires --language")
    if a.syntax:
        op = resolve_operation(a.language, a.syntax, operator=a.operator,
                               child_types=a.child_type)
        out = {"language": a.language, "syntax": a.syntax, "operation": op,
               "status": "UNMAPPED" if op == "NATIVE_SYNTAX" else "MATCH",
               "definition": CATALOG["operations"][op]}
    else:
        names = CATALOG["categories"][a.category] if a.category else CATALOG["operations"]
        names = [name for name in names if not a.op or name == a.op]
        languages = [a.language] if a.language else list(MAPPINGS)
        out = {"mapping_version": CATALOG["mapping_version"],
               "operations": {name: {**CATALOG["operations"][name],
                 "native_syntax": {lang: [s for s, op in MAPPINGS[lang].items() if op == name]
                                   for lang in languages},
                 "contextual_rules": [r for r in CATALOG["contextual_rules"]
                                      if r["operation"] == name and any(l in r["languages"] for l in languages)]}
                for name in names}}
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
