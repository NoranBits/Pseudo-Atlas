# Pseudo Atlas — AI-neutral startup

Use this entrypoint only when the owner explicitly requests work on Pseudo Atlas. Any compatible coding assistant may use it; no vendor or model is required.

Read [AGENTS.md](AGENTS.md), [README.md](README.md), [integration contract](docs/CONTRACT.md), and [development flow](docs/DEVELOPMENT-FLOW.md). Inspect actual repository revision and available parser/tool capabilities. The source language registry must be driven by evidence; an unsupported language is explicit, not silently guessed. Reuse verified parsers and mappings and implement a missing adapter only within authorized scope. Do not install packages, execute host code, dispatch extra agents, send source to a remote service or spend without authorization.

Advance the intended production modules one checkpoint at a time. After each authorized implementation run deterministic fixtures and capture UTC timestamps, monotonic durations, exact revision, coverage, result and errors. Measure format size, conversion throughput, incremental refresh, source-map accuracy and downstream retrieval only when actual Memory Engine integration is available. If a result fails or a design conflict arises, revise the smallest affected component, rerun tests, and ask one focused question only for a real owner decision. Do not claim equivalence from syntax alone.

Output reusable normalized JSON IR and separate source map, precise typed dependencies and coverage, optional generated visual/human views, and a bounded contract to Raven Memory Engine. No duplicate canonical Raven datastore. Report actual measurements and outstanding gaps. This file is a contract, not an auto-running installer.
