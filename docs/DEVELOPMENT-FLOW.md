# Development flow — Pseudo Atlas

```mermaid
flowchart TD
 A[Authorized source snapshot] --> B[Inventory, detect languages and versions]
 B --> C{Verified converter?}
 C -->|Yes| D[Parse faithfully]
 C -->|No| E[Find grammar, map operations, verify adapter]
 E -->|Unsupported / blocked| F[Report gap with source pointer]
 E -->|Verified| D
 D --> G[Native syntax and normalized IR + source map]
 G --> H[Stable record/version IDs]
 H --> I[Typed dependencies, coverage and incremental rollup]
 I --> J[Validate against source and fixtures]
 J -->|Failure| K[Record failure and correct affected adapter]
 K --> C
 J -->|Pass| N[Blind reconstruction gate for language validation]
 N -->|Fail| K
 N -->|Accepted for tested scope| L[Export versioned canonical packet to Raven Memory Engine]
 L --> M[Measure coverage, elapsed time, size, evidence]
```

## Implementation and measurement gates

1. Validate existing Python converter against regression fixtures, source preservation, docs, errors and reproducible identity.
2. Select one additional language required by an authorized real project. Verify parser and grammar licenses and pins, map syntax constructs to shared IR while preserving native fields and source spans, compare with known fixtures.
3. Add cross-file symbol/dependency resolution, hierarchy and coverage. Distinguish proven static edges from uncertain dynamic dispatch. Rebuild affected records only on revision/hash changes.
4. Produce versioned export packets for Raven. Pseudo Atlas owns source interpretation; Raven Memory Engine owns canonical storage, scoped retrieval and context budget. A standalone cache is only a derivation or isolated workspace.
5. Log begin/end with UTC timestamp and monotonic duration, revision, converter version, files/nodes parsed, unsupported/errors, output bytes, and evidence. Test speed and memory based on actual environment, no invented benchmarks. Compare same fixtures before/after; never sacrifice correctness for compression or speed. No LLM tokens for deterministic parsing; separately record actual provider usage if optional semantic explanation is used.

Python, C++ and TypeScript/TSX structural converters and the shared categorized operation dictionary are implemented and verified on local fixtures (28 tests). Cross-file resolution, incremental rollups and memory integration remain unimplemented. See [Raven universal contract](https://github.com/NoranBits/Raven-AI-Company/blob/main/Architecture/Implementation-Runbook.md).

For language onboarding and held-out fidelity testing, use the [blind reconstruction workflow](LANGUAGE-ONBOARDING-AND-BLIND-VALIDATION.md). This gate is specified, not yet benchmarked.

The local onboarding inventory and bounded round-robin controller are implemented. Host learning and isolated evaluator callbacks remain required; controller fixtures simulate them without paid model calls.
