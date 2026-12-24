# Base language validation — schema v2

Local Linux x86-64, Python 3.12, pinned optional parsers from requirements-parsers.txt. Synthetic fixtures only, no source execution, no host project and no model calls.

## Historical structural checks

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

## Historical linguistic projection validation

Five additional natural-language projection tests passed after the structural benchmark (22 total): exact same conditional sentence and branch/return descriptions for Python, C++ and TypeScript; original signatures including Python defaults/keyword-only parameters; stable full/pseudocode version identity; unknown and invalid syntax flagged; all categorized operations expose linguistic templates. This is a template-driven structural description, not a proven semantic reconstruction or whole-project RAG benchmark.

## Historical onboarding controller update

28 local tests passed: original 22 plus dictionary separation/isolation, Rust inventory without source execution, round-robin retry with simulated validation, incomplete evidence/repeated candidate deferral, global attempt bounds. CLI inventory on the three base fixtures parsed all three and identified fidelity validation work. No live blind AI reconstruction or compiler comparison executed. The controller requires host callbacks.


## Most recent isolated baseline

At revision `89f446ff1a345a2b5380ae9855874186a86597c3`, all 35 existing local converter, dictionary, registry and simulated-onboarding tests passed with the pinned optional parser packages. Parser requirements/notices check also passed. This is a dated revision-specific observation, not a live count or proof of end-to-end Raven operation.

## Design-to-implementation fidelity checks

The following supplemental deterministic probes exposed limits in the above baseline. They are handoff acceptance examples. The comment-layout case has since been implemented and isolated-tested; the other fidelity gaps remain open.

| Case | Observed baseline | Required positive feedback |
|---|---|---|
| Python `@add_one` above `@double` versus reversed order, both wrap a function returning 3 | Native AST retains order, linguistic instructions identical and not PARTIAL; synthetic evaluator oracles 7 and 8 | Preserve order of decorator evaluation and application or explicitly report incomplete projection; no identical complete behavior claim. |
| Python class `Derived(A)` versus `Derived(B)`, same method body | Native bases distinct; linguistic instructions identical with no unknowns | Preserve base order and other supported class construction semantics, or mark unknown/partial. |
| String expression longer than display snippet limit | Contains `[see source]`, RENDERED status and no unknowns | Retain complete meaning in the evaluation projection, or flag that slot truncated and incomplete. |
| Real comment and an identical comment marker inside a string | Python AST omits ordinary comment; C++/TS/TSX native trees retain actual comment nodes; all linguistic views omit ordinary comment text | Extract true comment with original span and provenance; ignore decoy, preserve unmarked notes; separate comment from behavior, mark unsupported forms and unresolved references. |
| Strict blind handoff | Ordinary linguistic inspection strings may include native source fragments | Build an allowlisted semantic projection; do not give raw code, source map, original tests or comment hints to the reconstruction context. Incomplete cases must be blocked before a paid blind call. |

Use the [integration contract](CONTRACT.md#planned-source-comment-and-intent-projection) and [host validation workflow](LANGUAGE-ONBOARDING-AND-BLIND-VALIDATION.md) to implement these checks when authorized. Model-based blind reconstruction, canonical persistence/retrieval, full cross-file resolution and real host runtime are not verified. Do not silently drop information to optimize token count.


## Isolated comment-layout and self-inspection update

The updated linguistic projection adds lossless comment events in source order without putting comments into behavioral instructions. Local tests cover Python, C++, TypeScript, TSX (including JSX comments), inline/block/header/trailing placement, exact UTF-8 byte spans, CRLF, strings containing comment delimiters, and the CLI output's preserved structural record identity. The source inventory now emits stable logical issue IDs and version-specific evidence with links to the maintenance procedure and fidelity criteria. See [development flow](DEVELOPMENT-FLOW.md#demand-driven-development-in-any-authorized-repository) for the read-only self-inspection commands. The isolated suite passed 42 tests on the comment-layout implementation snapshot. In a read-only self-inspection of the package, 12 Python files parsed, 10 produced rendered structural projections and 2 were explicitly PARTIAL (Nonlocal and Pass); all 22 ordinary source comments matched the tokenizer oracle in source order. The six JSON configuration files were explicitly unsupported as code-language input. No source was rewritten. New comment layout and issue inventory are isolated implementation evidence only, not a model benchmark, vector index, canonical database or Agent Host run. Do not equate complete comment extraction with complete behavior projection.
