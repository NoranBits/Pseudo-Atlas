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
 K -->|Changed evidence and budget remain| C
 K -->|Blocked or no progress| F
 J -->|Pass| N[Blind reconstruction gate for language validation]
 N -->|Fail| K
 N -->|Accepted for tested scope| L[Export versioned canonical packet]
 L --> M[Measure coverage, elapsed time, size, evidence]
```

## Implementation and measurement gates

1. Validate the existing adapters and deterministic linguistic projection against [fidelity examples](VALIDATION.md#design-to-implementation-fidelity-checks), source preservation, errors and reproducible identity. Reuse and regression-test the separate [source-comment projection](CONTRACT.md#source-comment-and-intent-projection) without changing canonical operation meanings.
2. Select one additional language required by an authorized real project. Verify parser and grammar licenses and pins, map syntax constructs to shared IR while preserving native fields and source spans, compare with known fixtures.
3. Add cross-file symbol/dependency resolution, hierarchy and coverage. Distinguish proven static edges from uncertain dynamic dispatch. Rebuild affected records only on revision/hash changes.
4. Produce versioned export packets. Pseudo Atlas owns source interpretation; the consuming host owns canonical storage, scoped retrieval and context budget. A standalone cache is only a derivation or isolated workspace.
5. Log begin/end with UTC timestamp and monotonic duration, revision, converter version, files/nodes parsed, unsupported/errors, output bytes, and evidence. Test speed and memory based on actual environment, no invented benchmarks. Compare same fixtures before/after; never sacrifice correctness for compression or speed. No LLM tokens for deterministic parsing; separately record actual provider usage if optional semantic explanation is used.

Python, C++ and TypeScript/TSX structural converters, dictionary and registry are implemented and verified on local fixtures; see [isolated evidence](VALIDATION.md#most-recent-isolated-baseline). Cross-file resolution, incremental rollups and memory integration remain unimplemented.

For language onboarding and held-out fidelity testing, use the [blind reconstruction workflow](LANGUAGE-ONBOARDING-AND-BLIND-VALIDATION.md). This gate is specified, not yet benchmarked.

The local onboarding inventory and bounded round-robin controller are implemented. Host learning and isolated evaluator callbacks remain required; controller fixtures simulate them without paid model calls.


## Demand-driven development in any authorized repository

Separate **build-time** from **use-time**. An authorized host may develop missing language mappings with AI-assisted research and independent validation. Once accepted, the pinned parser, dictionary and converter run deterministically without any AI or ongoing host intervention; consumers reuse the generated output. Re-enter development only for an actual unsupported construct, language or regression, not every conversion.

The Agent Host starts with the owner's goal, approved roots, exact source revision and resource limits. A repository does not need to use a particular language, framework, engine or vendor. Attaching Pseudo Atlas alone neither starts work nor authorizes upgrades.

1. Inventory source languages, parser versions, scope and actual goal-relevant files; skip generated/vendor/sensitive or excluded paths. Reuse the pinned registry and compatible mappings. A recognized but unavailable language or construct is an explicit capability gap, not an instruction to install tools.
2. First run the deterministic existing adapter for the requested subset. Capture exact source-backed unknowns, incomplete projection slots, unresolved references and measurable coverage. Deduplicate gaps by language, parser/mapping version, native construct and context. Only select issues that block or materially improve the current goal.
3. For an authorized development task, the Agent Host creates a bounded candidate: choose the existing parser or approved new dependency, reuse shared dictionary concepts, add only language-specific mapping/metadata where needed, and retain the prior accepted version. Use version-matched official evidence; never infer missing semantics from guesswork.
4. Verify the smallest positive/negative fixture, existing affected regressions, exact span and identity preservation, licensing, and the [fidelity preflight](VALIDATION.md#design-to-implementation-fidelity-checks). For claimed semantic reconstruction, also use the separate authorized blind evaluator. Do not equate an illustrative test or mock host with actual runtime proof.
5. On accepted scope, save the candidate's source, dictionary, parser registry and test evidence in the versioned Pseudo Atlas repository; update downstream pins only when authorized. Preserve the host repository's source and instructions. On failure keep the accepted implementation, record the gap and stop/defer within the existing bounded onboarding loop.
6. Reprocess only affected source records, summaries, indexes and references for the exact accepted revision, then compare coverage and actual cost to the previous run. Use deterministic work first; do not generate a new agent, model call, dependency or repeated check when an existing verified path suffices.

For self-inspection, run `python -m pseudo_atlas pseudo_atlas --project pseudo-atlas-self --revision <exact-commit> --view pseudocode` and `python -m pseudo_atlas.onboarding pseudo_atlas --project pseudo-atlas-self --revision <exact-commit>`. Keep the actual output local; the inventory links stable logical issue IDs, versioned evidence, targeted questions and the procedure/validation references. The parser does not execute the inspected files. To investigate a truncated excerpt, repeat the same inspection and inventory with a larger explicit `--max-snippet` limit and keep separate projection IDs. Resolve new language requests through the same registry and isolated language dictionary, not a second converter framework.

The reusable adapter and dictionary improve through accepted evidence from different projects; the host-specific source, secrets, prompts and run records remain scoped to their authorized workspace. Continuous development means change- or task-driven iteration, not an unattended infinite learning loop. Agent Host capability/permission, budget, cancellation, real execution, evaluator isolation and durable memory integration are part of the consuming host’s contracts, not assumed present now.

## Change-driven maintenance

After an authorized code or dictionary change, regenerate the [support matrix](SUPPORT.md) with `python -m scripts.generate_support_matrix` and verify `--check`. Use `--json` for machine-readable probe results. It reports gaps without repairing them or launching agents.

On an authorized source, dictionary, parser, dependency, license or interface change, compare the pinned baseline and candidate; invalidate only affected records and tests. Preserve unaffected evidence. No periodic AI polling or automatic upgrades.

- Record every new or changed third-party item (including bundled files, tools and non-parser packages) with exact upstream source, version/commit, use mode, actual license/notice and modification/distribution scope in its authoritative dependency or provenance entry. Unknown or incompatible terms block adoption. Reference-only, independently installed and redistributed material are distinct.
- For parser changes, update the approved registry, matching dictionary and original notice together; regenerate and check requirements and `THIRD_PARTY_NOTICES`. The latter contains no duplicate version pins. MIT does not require this specific filename, but redistributed copies must retain the applicable original copyright and permission notice. For non-parser dependencies extend the inventory and notice generation as appropriate before acceptance; do not silently omit them. Verify the actual packaged artifacts before any release.
- Run the existing deterministic regressions and targeted independent fixtures. A new registry entry does not prove a new grammar works; validate the real pinned grammar before accepting that scope. If tests fail, retain the previous accepted pin and evidence; fix and retry within the authorized limits.
- On acceptance, update applicable downstream pins and derived views only when authorized; retain actual test results and changed/unchanged scopes. This procedure is a contract, not an unattended package installer or live updater.

The [SVG architecture map](Pseudo-Atlas-Map.svg) is the editable visual source. Regenerate its [PNG preview](Pseudo-Atlas-Map.png) after a visual change with `inkscape docs/Pseudo-Atlas-Map.svg --export-filename=docs/Pseudo-Atlas-Map.png --export-width=1000` from the repository root. Consult the textual interface contract for precise semantics.
