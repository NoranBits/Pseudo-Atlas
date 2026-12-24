# Validation

The tests in this repository establish **isolated structural behavior**, not universal semantic equivalence or a running host integration. Tested environment for the initial release candidate: Linux x86-64, Python 3.12 and the exact optional parser pins from [requirements-parsers.txt](../requirements-parsers.txt).

## Most recent isolated baseline

The release candidate passed the complete converter, dictionary, parser-registry, comment-layout and onboarding suite, and the separate license-transition suite. All three installed parser distributions matched the registry and original MIT license texts exactly. The Python-only conversion requires no optional parser. Test counts are obtained from the suite output rather than maintained in the documentation.

```sh
python -m pseudo_atlas.parser_notices --check
python -m unittest discover -s tests -v
python -m unittest discover -s LICENSES -v
python -m pseudo_atlas fixtures/base-languages --project fixture --revision fixture-v2 --view full
python -m pseudo_atlas fixtures/base-languages --project fixture --revision fixture-v2 --view operations
python -m pseudo_atlas fixtures/base-languages --project fixture --revision fixture-v2 --view pseudocode
```

Optional parsers must already be installed at the [registered versions](../pseudo_atlas/parser_registry.json). The generated notices check requires no network; conversion never runs the inspected files. Fixture tests cover parse errors, UTF-8 source spans and identity, language-specific grammar mapping, optional dependency errors, branch order, explicit unknowns, comment placement and bounded host-simulated onboarding. Report the actual command, source commit, toolchain, outcome and elapsed time for every release rather than reusing old measurements.

## Design-to-implementation fidelity checks

See the [generated support and known gaps matrix](SUPPORT.md) for additional paired-source probes against the current converter. It records remaining information loss and explicit partials; use `python -m scripts.generate_support_matrix` to refresh it after changes.

| Case | Expected isolated behavior |
|---|---|
| Python stacked decorators | Order of expression evaluation and nested application differ for reversed decorators. Both orders are represented. |
| Python class construction, C++ bases or TypeScript heritage | Preserve the class declaration header or native heritage as applicable; do not claim dynamic dispatch or semantic equivalence. |
| Python `pass`, `nonlocal`, `global` | Distinct namespaced language rules preserve no-op and scope declarations. |
| Python `(a) and (b)` | Parentheses remain intact; only parser-confirmed native wrappers may be normalized. |
| Long expression | Limited excerpt yields `PARTIAL` with exact source span. An explicitly larger excerpt limit has its own projection identity. |
| Comments and string decoys | Real comments are emitted in source order; quoted comment-like strings remain behavior data. REF targets remain unresolved until verified. |
| Unknown syntax or missing dependency | Explicit status and a scoped onboarding question, not invented behavior. |
| Blind reconstruction | A separate allowlisted projection and independent isolated evaluator are required; ordinary inspection includes native fragments and is not blind. |

See the [integration contract](CONTRACT.md#source-comment-and-intent-projection) and [host validation workflow](LANGUAGE-ONBOARDING-AND-BLIND-VALIDATION.md). Further language constructs, cross-file semantics, strict blind export, model-based reconstruction, persistent retrieval and actual host operation remain unverified. A rendered result only means the current projection reported no known slot gaps.

## Isolated comment-layout and self-inspection update

To inspect the module itself without executing the inspected source:

```sh
python -m pseudo_atlas pseudo_atlas --project pseudo-atlas-self --revision <commit> --view pseudocode
python -m pseudo_atlas.onboarding pseudo_atlas --project pseudo-atlas-self --revision <commit>
# Optional, targeted expanded inspection with a separate projection identity:
python -m pseudo_atlas pseudo_atlas --project pseudo-atlas-self --revision <commit> --view pseudocode --max-snippet 4096
python -m pseudo_atlas.onboarding pseudo_atlas --project pseudo-atlas-self --revision <commit> --max-snippet 4096
```

The release-candidate self-inspection parsed all package Python files. The compact view reported truncated expressions as partial; the expanded view returned structural descriptions without reported gaps. Original comment spellings and order matched the independent Python tokenizer, and the JSON configuration files were explicitly unsupported as code-language inputs. This is not a blind reconstruction or proof of program behavior. See [demand-driven development](DEVELOPMENT-FLOW.md#demand-driven-development-in-any-authorized-repository) for handling extension work and retained failures.
