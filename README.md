# Pseudo Atlas

A local, language-independent source-code interpretation module for [Raven AI Company](https://github.com/NoranBits/Raven-AI-Company).

**Pseudo Atlas never executes, rewrites or replaces the original source.** It builds an AI-readable, traceable structural representation. The Python converter uses only the standard library. The C++ and TypeScript/TSX adapters use optional, pinned Tree-sitter parsers. No server or paid model call.

[![Pseudo Atlas pipeline](docs/Pseudo-Atlas-Map.svg)](docs/CONTRACT.md)

## Start here

- [START.md](START.md) — platform-neutral AI entrypoint, implementation and measurement workflow.
- [Measured validation](docs/VALIDATION.md) — tested fixture and limitations.
- [Integration contract](docs/CONTRACT.md) — canonical IR, source locations, coverage and Raven handoff.
- [Language onboarding and blind reconstruction](docs/LANGUAGE-ONBOARDING-AND-BLIND-VALIDATION.md) — AI-neutral fidelity validation workflow (not yet benchmarked).
- [Development flow](docs/DEVELOPMENT-FLOW.md) — demand-driven adapter development, validation gates and self-tests.

## Working base language adapters

Python 3.10+ standard library parser and C++ / TypeScript Tree-sitter parsers → structured JSON, common operation index, optional natural-language pseudocode and separate source map. All AST fields and evaluation order are preserved as represented by the parser; shared operation types coexist with native AST types. Exact source locations and docstrings remain traceable. Structural output does not prove complete business meaning or runtime behavior.

```sh
python -m pip install -r requirements-parsers.txt # optional for C++ / TypeScript
python -m pseudo_atlas example.py --project example --revision working-tree
python -m pseudo_atlas example.cpp --project example --revision working-tree
python -m pseudo_atlas example.ts --project example --revision working-tree
python -m pseudo_atlas.dictionary --op IF
python -m pseudo_atlas example.cpp --project example --revision working-tree --view pseudocode
python -m pseudo_atlas example.cpp --project example --revision working-tree --view operations
python -m unittest discover -s tests -v
```

JSON is written to stdout; original files are not overwritten. Only explicitly selected files or folders are processed. Directory traversal does not follow symbolic links and skips known generated/hidden folders. Recognized but unimplemented languages return UNSUPPORTED; parsing errors return PARSE_ERROR. Do not process secrets or unauthorized sources. Generated data may retain source literals.

## Repository structure

- `pseudo_atlas/parser_registry.json` — approved parser pins and language adapters.
- `pseudo_atlas/registry.py` — converter selection and language detection.
- `pseudo_atlas/python_converter.py` — AST-based normalization.
- `pseudo_atlas/__main__.py` — local CLI.
- `docs/CONTRACT.md` — integration boundary and planned components.
- `tests/` — deterministic regression tests.

## Status and roadmap

Python, C++ and TypeScript/TSX structural adapters have [revision-specific isolated evidence](docs/VALIDATION.md#most-recent-isolated-baseline); common operations, separate language dictionaries, native tree, exact spans and explicit error states are verified on synthetic fixtures. Full cross-file symbol/dependency resolution, incremental hash checkpoints, file/folder/project rollups and Raven Memory Engine import are not yet implemented. A language registration is not proof its converter works.

The shared dictionary contains English concepts; `pseudo_atlas/languages/` stores individual language grammar/context/field mappings and language-specific concepts. Start an inventory with `python -m pseudo_atlas.onboarding <source> --project <id> --revision <rev>`. The host can call `onboarding.run_cycle` with its authorized learning and independent validation functions; bounded round-robin retry control is tested with simulated callbacks, not a live model. No automatic AI dispatch or blind benchmark is implemented by the CLI itself.

Isolated source-comment extraction and ordered projection are implemented for the supported adapters. Author-comment search and reference resolution remain integration work. See the [comment and intent projection](docs/CONTRACT.md#planned-source-comment-and-intent-projection). Next: [linguistic fidelity preflight](docs/VALIDATION.md#design-to-implementation-fidelity-checks), expand version-matched parser rules and resolve symbols/graph evidence, incremental refresh, generated views and verified import adapter. See [operation dictionary](pseudo_atlas/operation_dictionary.json), [language adapters](docs/LANGUAGE-ADAPTERS.md) and [third-party notices](THIRD_PARTY_NOTICES). No automatic converter installation, paid model or remote call. Raven's selected design backend is SurrealDB; Pseudo Atlas does not require its own second canonical database.

[Parent architecture](https://github.com/NoranBits/Raven-AI-Company) · [Converter design](https://github.com/NoranBits/Raven-AI-Company/blob/main/Knowledge-Builder/Deterministic-Linguistic-Converter.md)

## License

[Business Source License 1.1](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES).
