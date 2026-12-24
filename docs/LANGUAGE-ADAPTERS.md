# Base language adapters and operation vocabulary

Python AST is the existing standard-library path. C++ and TypeScript/TSX use version-pinned Tree-sitter grammars. All parse locally and never execute, compile or transpile input code.

```
source -> language detection -> grammar parser -> native syntax + shared operation_index
                                     |               -> source_map + versioned record ID
                                     |               -> coverage + parse diagnostics
```

`pseudo_atlas/operation_dictionary.json` is the single versioned source of truth (shared operations, categories, display patterns and registered language dictionaries). `operations.py` loads it; no duplicated vocabulary. The dictionary has examples for common constructs. Exact node lookup and category search are provided by the CLI. For example, the following illustrative operations normalize to the same compact sequence:

| Python | C++ | TypeScript | Normalized operation |
|---|---|---|---|
| `def f(x)` | `int f(int x)` | `function f(x: number)` | FUNCTION |
| `if x > 0:` | `if (x > 0)` | `if (x > 0)` | IF, COMPARE |
| `return x` | `return x;` | `return x;` | RETURN |

The native tree retains exact node type, nesting, ordered children and field roles; Tree-sitter also preserves punctuation and leaf token text once, with byte-column source maps. Python retains its AST fields and literal values. Both expose the same compact `operation_index` of mapped operation IDs, nearest mapped parent and native role. They do **not** produce identical full trees, guaranteed equivalent runtime semantics, or executable Python translations. Type names, macros, C++ pointer and template semantics, TS type and async behavior remain native syntax. Unknown named grammar nodes are marked NATIVE_SYNTAX and counted in coverage; do not silently invent operations. Tree-sitter `ERROR` and missing nodes produce PARSE_ERROR and diagnostics, never a successful import.

Parser identity includes core, grammar, mapping version and source hash on C++/TS. The native Python AST layout is preserved where possible; the native record schema is v2 and parser/mapping fingerprints change version IDs intentionally. Rebuild affected derived records; do not merge schema revisions. Node IDs are version-scoped; source map uses one-based rows and zero-based UTF-8 byte columns. C++ and TS require UTF-8 source. C++ header .h is ambiguous by default; use --cpp-headers only when project context justifies it. .hpp/.hh/.hxx etc. and .ts/.tsx/.mts/.cts supported directly.

## Extending the parser registry

The trusted repository registry `pseudo_atlas/parser_registry.json` declares each language, suffix, exact package version, import module/factory and license provenance. Its matching language dictionary remains separate. Add a new grammar only after verifying the exact package license and original notice, recording its SHA-256, official source and language dictionary mapping, and adding fixtures. MIT is the current approved license scope, not an assumption about every Tree-sitter grammar. Other licenses need review. Never install, import or activate a discovered package automatically; no target project controls this manifest.

Run `python -m pseudo_atlas.parser_notices` to regenerate the optional pinned requirements and plaintext notices, and `python -m pseudo_atlas.parser_notices --check` to catch stale outputs. The notices identify package, upstream and original license text without repeating package pins or versioned file names; if the same license text and source remain unchanged, a version-only update does not alter the notice. A registry entry is not a claim of full language coverage. Unknown signature styles and incomplete rules remain explicit; validate language-specific semantics separately.

## Invocation

```sh
# Python only works with standard library; install these optional deps for C++/TS.
python -m pip install -r requirements-parsers.txt
python -m pseudo_atlas ./source --project example --revision commit-id --cpp-headers
python -m unittest discover -s tests -v
```

An AI with approved local CLI access can call this command. Use the compact operation_index to locate relevant records; read source_map/native structure only when needed. The full JSON is intentionally loss-aware, not necessarily smaller than source; context projection/RAG is a separate concern. Missing parser packages return MISSING_DEPENDENCY rather than auto-installing; genuine errors cause nonzero CLI exit.

## Current validation

See [current isolated validation](VALIDATION.md#most-recent-isolated-baseline) for actual test cases and boundaries. This is structural parsing, not compilation, type checking, whole-project symbol resolution or proven behavioral pseudocode. No paid AI calls are required.

Dictionary search: `python -m pseudo_atlas.dictionary --category control_flow`, `--op IF`, or `--language cpp --syntax binary_expression --operator ">"`. Converter supports `--view operations` to return compact operation records + necessary source-map spans without sending the complete native tree to an AI. Full and compact share version IDs. Example patterns are documentation, not a promise of runtime-equivalent translation.

## Natural-language pseudocode projection

The same dictionary contains a categorized `linguistic_template` for every registered operation kind, with exact native node mappings, slot bindings and examples. The `--view pseudocode` CLI creates English descriptions by filling slots from verified syntax fields and exact original snippets, preserves branch hierarchy and references original version/node IDs. It is deterministic, not an LLM translation or a Python transpiler. For the same basic function fixture across Python, C++ and TypeScript the projection is:

- Define the function f with its native parameter signature.
- If x > 0 is true, perform the then branch.
  - Return x.
- Outside that branch, return -x.

The generated result uses actual native signature and condition formatting. It preserves explicit else branches, defaults/keyword-only Python parameters and unknown native syntax. A partial/unavailable result is explicit, not silently accepted as behavioral truth. Advanced semantics and some native constructs still require validated bindings. The Python language dictionary links the versioned official reference for scope and declaration semantics; Tree-sitter upstream grammar and exact pins are recorded in the [parser registry](../pseudo_atlas/parser_registry.json). The dictionary search returns the natural-language template and source-language patterns to the AI. Keep the parser and linguistic projection separate, so known language mappings run deterministically on later files. Add new syntax only with evidence and fixtures; never guess the runtime purpose.

Use `python -m pseudo_atlas example.cpp --project fixture --revision rev --view pseudocode`. The full record remains available for exact source verification.

## Cross-language correspondence

Related concepts are not interchangeable. For every new shared operation, record the language/version, native constructs and fields, the common purpose, and language-specific differences (ordering, mutability, identity, lifetime, iteration and error behavior as applicable). Preserve the native tree and exact source reference. Only classify a correspondence as verified after positive and distinguishing negative fixtures; similarity alone is not equivalence. For example, similar collection constructs may differ in order, uniqueness, allocation, or mutability. Add precise language-scoped mappings and evidence during authorized onboarding; the example does not select a new development priority.
