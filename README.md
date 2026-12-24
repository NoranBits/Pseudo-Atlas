# Pseudo Atlas

Local, language-independent source-code interpretation for developers and AI agents. Convert authorized source files into traceable structural JSON, a compact operation index, or English pseudocode with original comments in source order.

**Read-only conversion:** the parser does not execute, rewrite, compile, or replace its input. Python uses the standard library; C++, TypeScript and TSX use optional pinned Tree-sitter parsers. No service, database, or AI subscription is required.

[![Pseudo Atlas pipeline](docs/Pseudo-Atlas-Map.svg)](docs/CONTRACT.md)

[PNG preview](docs/Pseudo-Atlas-Map.png)

## Quick start

From the repository root with Python 3.10+:

```sh
python -m pseudo_atlas fixtures/base-languages/f.py --project example --revision working-tree --view pseudocode
python -m pseudo_atlas.dictionary --language python --syntax FunctionDef
# Optional C++ and TypeScript/TSX parsers (install only if needed):
python -m pip install -r requirements-parsers.txt
python -m pseudo_atlas fixtures/base-languages --project example --revision working-tree --view operations
python -m unittest discover -s tests -v
```

Use a real immutable source commit for reproducible record identity. Output goes to stdout. Only select source files you are authorized to inspect; outputs can include source literals and comments. The CLI reports unsupported languages and parsing failures explicitly. An excerpt that exceeds its limit is marked `PARTIAL`; increase `--max-snippet` for a targeted inspection rather than treating truncated text as complete. This is a source-checkout workflow, not a published Python package.

## How it works

- [Parser registry](pseudo_atlas/parser_registry.json) selects the language, grammar and exact dependency pins.
- [Shared dictionary](pseudo_atlas/operation_dictionary.json) defines English operations; [language dictionaries](pseudo_atlas/languages/) supply native mappings and provenance.
- [Integration contract](docs/CONTRACT.md) defines native structure, record identity, source spans, pseudocode and comment projection.
- [Validation](docs/VALIDATION.md) documents reproducible tests, what works and current limitations.
- [START.md](START.md) and [development flow](docs/DEVELOPMENT-FLOW.md) define how an authorized AI or developer can inspect, maintain and extend the module itself.
- [Language onboarding](docs/LANGUAGE-ONBOARDING-AND-BLIND-VALIDATION.md) describes the bounded extension workflow and future independent blind validation.

## Current scope

<!-- BEGIN GENERATED SUPPORT MATRIX -->
![Three-stage progression](docs/Support-Progress.svg)

| Language | Paired probes | Distinct | Partial | Information loss | Unavailable | Distinct rate |
|---|---:|---:|---:|---:|---:|---:|
| python | 16 | 9 | 3 | 4 | 0 | 56.2% |
| cpp | 10 | 4 | 4 | 2 | 0 | 40.0% |
| typescript | 13 | 7 | 0 | 6 | 0 | 53.8% |
| tsx | 4 | 2 | 0 | 2 | 0 | 50.0% |
| **All probes** | 43 | 22 | 7 | 14 | 0 | 51.2% |
<!-- END GENERATED SUPPORT MATRIX -->

See [support and known gaps](docs/SUPPORT.md) for the generated evidence and limitations. These are finite structural probes, not complete language coverage.

Python, C++, TypeScript and TSX structural adapters, dictionary queries, source maps, ordered comments and the local onboarding inventory/controller have isolated regression coverage. `RENDERED_STRUCTURAL_PSEUDOCODE` means the currently rendered slots had no reported gaps; it does not prove complete semantic fidelity. Cross-file symbol resolution, incremental rollups, strict blind reconstruction and persistent host-memory integration remain future work. See the [validation contract](docs/VALIDATION.md#design-to-implementation-fidelity-checks).

## License

[Business Source License 1.1](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES).
