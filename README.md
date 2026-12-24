# Pseudo Atlas

A local, language-independent source-code interpretation module for [Raven AI Company](https://github.com/NoranBits/Raven-AI-Company).

**Pseudo Atlas never executes, rewrites or replaces the original source.** It builds an AI-readable, traceable structural representation. The initial Python converter uses only the standard library; no server, paid model call or external dependency.

[![Pseudo Atlas pipeline](docs/Pseudo-Atlas-Map.svg)](docs/CONTRACT.md)

## Start here

- [START.md](START.md) — platform-neutral AI entrypoint, implementation and measurement workflow.
- [Integration contract](docs/CONTRACT.md) — canonical IR, source locations, coverage and Raven handoff.
- [Development flow](docs/DEVELOPMENT-FLOW.md) — planned language adapters, validation gates and self-tests.

## Working first component

Python 3.10+ standard library parser → structured JSON and separate source map. All AST fields and evaluation order are preserved as represented by the parser; shared operation types coexist with native AST types. Exact source locations and docstrings remain traceable. Structural output does not prove complete business meaning or runtime behavior.

```sh
python -m pseudo_atlas example.py --project example --revision working-tree
python -m unittest discover -s tests -v
```

JSON is written to stdout; original files are not overwritten. Only explicitly selected files or folders are processed. Directory traversal does not follow symbolic links and skips known generated/hidden folders. Recognized but unimplemented languages return UNSUPPORTED; parsing errors return PARSE_ERROR. Do not process secrets or unauthorized sources. Generated data may retain source literals.

## Repository structure

- `pseudo_atlas/registry.py` — versioned converter registry and language detection.
- `pseudo_atlas/python_converter.py` — AST-based normalization.
- `pseudo_atlas/__main__.py` — local CLI.
- `docs/CONTRACT.md` — integration boundary and planned components.
- `tests/` — deterministic regression tests.

## Status and roadmap

The existing Python converter passed all six isolated tests and the CLI produced readable JSON. It does **not** yet implement the full multi-language package, Tree-sitter integration, cross-file symbol/dependency resolution, source coverage, incremental hash checkpoints, file/folder/project rollups or Raven Memory Engine import. A language registration is not proof its converter works.

Next: version-matched per-language parser adapters (Tree-sitter is a candidate), unified operations with native syntax preservation, exact source identity, graph evidence, incremental refresh, generated Markdown/JSON views and a verified import adapter. No automatic converter installation, paid model or remote call. Raven's selected design backend is SurrealDB; Pseudo Atlas does not require its own second canonical database.

[Parent architecture](https://github.com/NoranBits/Raven-AI-Company) · [Converter design](https://github.com/NoranBits/Raven-AI-Company/blob/main/Knowledge-Builder/Deterministic-Linguistic-Converter.md)
