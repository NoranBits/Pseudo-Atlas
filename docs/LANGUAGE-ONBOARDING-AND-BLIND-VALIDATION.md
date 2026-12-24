# Language onboarding and blind reconstruction validation

**Workflow contract, not a completed reconstruction benchmark.** The owner can ask any compatible agent to onboard a language (for example C#), extend its dictionary, or validate an existing adapter. No particular model or vendor is required.

## Pipeline

```mermaid
flowchart TD
 A[Owner goal: onboard or validate language] --> B[Detect language version and approved parser]
 B --> C[Inventory grammar and versioned fixture coverage]
 C --> D[Reuse dictionary or implement missing bindings]
 D --> E[Generate linguistic pseudocode, no LLM needed]
 E --> F[Blind AI reconstruction from pseudocode only]
 F --> G[Independent compile and behavior comparison]
 G -->|Missing information| H[Diagnose mapping, revise minimal rule]
 H --> D
 G -->|Pass within tested scope| I[Register evidence and pin validated adapter]
 G -->|Budget or capability blocker| J[Checkpoint explicit unsupported cases]
```

1. Discover existing parser, language version, official grammar, license, compiler/interpreter and test harness; choose approved local tooling. Inventory grammar node types, contextual operators and language-specific semantics, not keyword substitutions. Pin versions and preserve provenance.
2. Build a coverage matrix with examples and adversarial cases: control flow, evaluation order, types, overloads, lifetime, side effects, exceptions, nullability, async, generics and language-specific constructs as relevant. Separate supported, partial, unknown and parse-error cases. Use training fixtures for rule development and held-out fixtures for independent evaluation. Do not claim an entire language is supported from a handful of examples.
3. Search the shared dictionary, then the isolated versioned language dictionary. Consult authoritative version-matched language documentation first for missing constructs; choose a concise precise English pseudocode term and template, not an invented behavior. Capture source URL/version and evidence; language-only concepts belong to that language namespace. Map syntax to canonical dictionary entries and fill natural-language templates from evidence; add a versioned rule only when an existing one cannot express the meaning. Preserve signature, conditions, order, effects, types and dependencies where known. Keep original code and source maps separate. Test rule changes and regression cases deterministically.
4. **Blind reconstruction:** give a clean, authorized AI context only the linguistic pseudocode projection, target language/version, and explicitly permitted interface/dependency contract. Do not provide the original source, native syntax tree, source map, raw code excerpts, author-comment answer hints, original tests or access to the source checkout. Use a distinct allowlisted blind projection; the ordinary inspection export is not a blind packet. First pass the [deterministic fidelity preflight](VALIDATION.md#design-to-implementation-fidelity-checks). If isolation cannot be established, label NOT_BLIND and do not count as blind evidence. If unknown excerpts occur, mark the case incomplete rather than hiding code in the projection. Request fresh reconstructed code with no external retrieval; do not let the reconstruction agent inspect evaluator output before submission.
5. An independent evaluator retains the original separately. Compile/type-check on both versions with the same pinned toolchain and dependencies. Within an explicitly authorized isolated runner, run identical held-out unit, boundary and property tests on original and reconstruction; compare observable outputs, exceptions, side effects and relevant state transitions. Compare normalized structure where meaningful, not formatting. Record exact textual match separately. Do not run untrusted source or install missing tools without authorization. If compiler or tests unavailable, mark BLOCKED. Passing finite tests is evidence of behavior on tested cases, **not proof of universal semantic equivalence**.
6. If reconstruction fails, classify information loss versus reconstruction-model error, parser defect, ambiguous template, missing dependency or evaluator failure. Revise only the affected mapping/template, rerun deterministic regression and held-out blind checks; do not leak held-out solutions into the reconstruction prompt. Never automatically accept model-generated rules. A failed reconstruction is a signal for diagnosis, not by itself proof of a deficient dictionary.
7. The owner’s explicit onboarding launch authorizes routine development and isolated test iterations within its declared scope, existing tool access and budget; do not request repeated confirmations. Work round-robin across independent issues. Default limits: three attempts per issue and thirty overall in the controller, configurable by the host; repeated candidate fingerprints defer the issue immediately. Revisit deferred issues only after new evidence or dependencies change. Repeat within owner-approved time, model calls/tokens, retry and scope limits. Stop on acceptance criteria, no progress, unresolved authorization or exhausted budget. Record coverage, pass/fail/blocked counts, fixture hash, exact dictionary/parser/model/toolchain versions, UTC timestamps, monotonic durations, actual provider tokens when available (otherwise unknown), and evidence refs. Local generation and test instrumentation use no model calls; the blind AI reconstruction does consume model budget.
8. Register only validated constructs and scope; keep unknown/partial cases explicit. Update Pseudo Atlas docs, tests and authorized downstream pins; reconcile linked contracts and visual status. Store local run data outside Git; commit approved source/fixtures and compact evidence only. Do not duplicate a consuming host’s canonical memory.

## Acceptance and activation

An owner-approved language suite must pass deterministic source mapping and regression checks, then independent blind reconstruction checks for the stated supported subset. Report behavioral agreement rates, unsupported forms and unresolved failures, not a blanket claim of language equivalence. No automatic paid model dispatch; a compatible agent may perform the work sequentially, using a genuinely isolated authorized reconstruction context when available.

Example owner goal: “Onboard C# in Pseudo Atlas. Reuse the dictionary; implement and test missing bindings. Run blind reconstruction on authorized held-out fixtures and improve only the failed rules within my budget. Update authorized downstream pins when the tested scope is accepted.”

Existing evidence: see [revision-specific validation](VALIDATION.md#most-recent-isolated-baseline) for the local structural/dictionary/controller tests on Python/C++/TypeScript/TSX. No blind reconstruction benchmark has yet been executed; C# adapter is not implemented. See [development flow](DEVELOPMENT-FLOW.md).

## Local entry point and host interface

`python -m pseudo_atlas.onboarding <source> --project <id> --revision <revision>` returns the work inventory. Call `run_cycle(issues, learn, validate, Limits(...))` from the authorized host: `learn(issue, previous_result)` proposes a documented candidate with a fingerprint; `validate(issue, candidate)` independently checks it and returns actual evidence. No live AI is called by the controller. ACCEPTED means the host supplied the required isolated validation evidence; deterministic controller tests use simulated callbacks only. The authorized Agent Host must arrange true isolation, approved execution, scope/grant and budget enforcement, actual evidence and publication only with separate permission. Unknown languages (including Rust/C#) are reported as onboarding issues, not silently treated as supported.

## Reporting accepted blind evidence

The support-matrix generator reads optional `fixtures/blind_evidence.json` only after authorized, independent evaluation. Until that file exists, blind reconstruction and verified behavior show zero completed pairs and NOT_RUN, not an estimate of correctness.

Use the report's `source_fingerprint` and exact case `projection_ids` from `python -m scripts.generate_support_matrix --json`. The evidence file has `schema_version: 1`, `source_fingerprint` and a `results` array. Each accepted pair contains `case_id`, both `projection_ids`, `isolation_verified: true`, two immutable reconstructed `artifact_refs`, and `evidence_ref`. For the final stage add `independent_evaluator_verified: true`, `behavior_comparison_passed: true`, and `behavior_evidence_ref` for independent matching held-out outcomes on both variants. An authorized host must verify and accept the evidence before registration; the report only reconciles these records, it cannot certify that isolation or evaluation actually occurred. Stale, duplicate, incomplete or mismatched records do not count. Keep failed attempts in scoped maintenance evidence, not in accepted records. No paid calls, model dispatch, or source execution are performed by the report.
