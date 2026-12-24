# Base language validation — schema v2

Local Linux x86-64, Python 3.12, pinned optional parsers from requirements-parsers.txt. Synthetic fixtures only, no source execution, no host project and no model calls.

## Verified checks

- 22 unittest cases passed, including six original Python regression cases. Native C++/TS/TSX grammars loaded; all explicit mapped Tree-sitter named nodes exist in their pinned grammar.
- Equivalent basic function fixtures produce the same shared operation sequence: MODULE, FUNCTION, IF, COMPARE, RETURN, RETURN. Native trees, original operators and exact spans remain distinct.
- Exact dictionary query, unmapped-node behavior, category and display-pattern coverage, missing dependency, invalid syntax, UTF-8 byte positions, stable/different source identities, C++ headers/compound assignments/macros, TS async/interfaces, TSX and compact/full source IDs tested.
- Python-only regression suite also passed without the optional packages; C++ returned MISSING_DEPENDENCY instead of silently installing a package.
- CLI parsed all three fixture files in one run in both full and operations views.

## Observed timings and serialized size

Five separate local CLI subprocess runs for each view using the same three tiny function fixtures. Monotonic time includes Python startup, native parser import, parsing, serialization and subprocess overhead. Descriptive sample only, not a production benchmark.

| View | JSON bytes | p50 elapsed (ms) | Samples (ms) |
|---|---:|---:|---|
| Full | 30,753 | 48.47 | 80.88, 48.47, 48.08, 50.31, 46.53 |
| Operations | 11,282 | 54.00 | 46.26, 65.92, 54.00, 43.25, 70.07 |

Compact output was approximately 63.3% smaller by serialized bytes on this fixture. It retains the same version and operation IDs plus relevant source spans, removes full native structure, and is not proven faster at this sample size. Actual LLM token count not measured. No claims about whole-project C++ or TypeScript semantics, runtime execution, long-file throughput, retrieval on SurrealDB or real Unreal integration.

```sh
python -m pip install -r requirements-parsers.txt
python -m unittest discover -s tests -v
python -m pseudo_atlas ./fixtures/base-languages --project fixture --revision fixture-v2 --view full
python -m pseudo_atlas ./fixtures/base-languages --project fixture --revision fixture-v2 --view operations
python -m pseudo_atlas.dictionary --op IF
```

## Linguistic projection validation

Five additional natural-language projection tests passed after the structural benchmark (22 total): exact same conditional sentence and branch/return descriptions for Python, C++ and TypeScript; original signatures including Python defaults/keyword-only parameters; stable full/pseudocode version identity; unknown and invalid syntax flagged; all categorized operations expose linguistic templates. This is a template-driven structural description, not a proven semantic reconstruction or whole-project RAG benchmark.

## Onboarding controller update

28 local tests passed: original 22 plus dictionary separation/isolation, Rust inventory without source execution, round-robin retry with simulated validation, incomplete evidence/repeated candidate deferral, global attempt bounds. CLI inventory on the three base fixtures parsed all three and identified fidelity validation work. No live blind AI reconstruction or compiler comparison executed. The controller requires host callbacks.
