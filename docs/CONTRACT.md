# Pseudo Atlas — integration contract

**Scope:** deterministic local source parsing with reusable converter registry. Parallel modules, not separate servers. A registered converter maps a supported grammar/version into normalized operations while retaining native syntax and fields. Unsupported language generates explicit status; extension development guided by primary language grammar and regression fixtures; no auto-download or model call.

The first Python adapter preserves the Python AST, with source map stored separately from structure. AST is not the complete lexical source: comments/formatting and exact spelling remain in the original file. Never claim business meaning, exact runtime dispatch or source equivalence solely from parsed structure. Byte hash + revision identify source, logical ID identifies file, version ID includes parser/schema version; node identity in v1 is version-scoped and positional, not a cross-revision symbol identity. Schema will evolve explicitly. Source-map offsets use Python AST UTF-8 byte column offsets.

Planned packages: source inventory + parser registry → normalized IR → symbol resolver and typed dependency graph → pseudocode projection → symbol/file/folder/project summaries and coverage → validated export to Raven Memory Engine. Deterministic field selection/context packet belongs to Memory Engine, not an always-on AI process. Source metadata stays available on request; agent default context should omit unnecessary repeated metadata. Full record and compact view are linked by ID. 

Integration: one canonical source record per authorized project/revision, optional local cache in standalone Atlas, no independently writable duplicate Raven database. PGlite remains the current Raven target, alternative engines under research; this package has no mandatory database dependency. 
No unsupervised execution of input source, external calls, paid API, package installs or project edits. A real conversion runs on user-selected files only. 
