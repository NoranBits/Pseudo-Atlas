"""Local, provider-neutral language validation controller.

An authorized host supplies the learning and independent validation functions.
This module never dispatches a model or executes target source on its own.
"""
from __future__ import annotations
from collections import deque
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter_ns
from typing import Callable
import argparse
import json
from .__main__ import candidates
from .registry import convert_file
from .operations import CATALOG
from .python_converter import digest


@dataclass(frozen=True)
class Limits:
    max_attempts_per_issue: int = 3
    max_total_attempts: int = 30

    def __post_init__(self):
        if self.max_attempts_per_issue < 1 or self.max_total_attempts < 1:
            raise ValueError("Attempt limits must be positive")


def inventory(source: Path, project: str, revision: str, *, max_snippet: int | None = None) -> dict:
    """Read only requested source; produce deduplicated, traceable work items."""
    if source.is_symlink() or not source.exists():
        raise ValueError("Source must exist and must not be a symlink")
    source = source.resolve()
    root = source if source.is_dir() else source.parent
    files = candidates(root) if source.is_dir() else [source]
    issues = {}
    counts = {}
    all_count = 0
    for f in files:
        record = convert_file(root, f, project, revision, linguistic=True, max_snippet=max_snippet)
        language = record["language"]
        if language == "unknown" or language in {"json", "toml"}:
            continue
        all_count += 1
        status = record["status"]
        counts[status] = counts.get(status, 0) + 1
        key = None
        if status != "PARSED":
            key = (language, status, record.get("dependency", ""))
            entry = issues.setdefault(key, {"language": language, "kind": status,
                                            "syntax": None, "examples": []})
            entry["examples"].append({"path": record["path"], "status":status,
                                      "version_id":record.get("version_id")})
        else:
            pseudo = record["pseudocode"]
            key = (language, "VERIFY_LINGUISTIC_FIDELITY")
            check = issues.setdefault(key, {"language": language,
                "kind": "VERIFY_LINGUISTIC_FIDELITY", "syntax": None, "examples": []})
            check["examples"].append({"path": record["path"], "version_id": record["version_id"],
                                      "projection_status": pseudo["status"],"parser":record["parser"]})
            if pseudo.get("comment_status") == "PARTIAL":
                key=(language,"COMMENT_EXTRACTION_PARTIAL")
                entry=issues.setdefault(key,{"language":language,"kind":"COMMENT_EXTRACTION_PARTIAL","syntax":None,"examples":[]})
                entry["examples"].append({"path":record["path"],"version_id":record["version_id"],"parser":record["parser"]})
            for unknown in pseudo.get("unknowns", []):
                kind = ("EXCERPT_TRUNCATED" if "source_excerpt_truncated" in unknown["missing_slots"]
                        else "MISSING_LINGUISTIC_RULE")
                key = (language, kind, unknown["syntax"], tuple(unknown["missing_slots"]))
                entry = issues.setdefault(key, {"language": language,
                    "kind": kind, "syntax": unknown["syntax"],
                    "missing_slots": unknown["missing_slots"], "examples": []})
                entry["examples"].append({"path":record["path"],"version_id":record["version_id"],
                    "parser":record["parser"],"node_id":unknown["node_id"],
                    "source_span":record["source_map"].get(unknown["node_id"])})
    # Stable within the same authorized project identity; exact revision and
    # evidence are separately versioned, never interpreted as an authorization.
    output=[]
    for key,v in issues.items():
        issue_id=digest(["pseudo_atlas_maintenance_issue",project,key])
        kind=v["kind"]
        question=("What documented rule is missing for "+v["syntax"]+"?"
                  if kind=="MISSING_LINGUISTIC_RULE" else
                  "What bounded, faithful projection can replace the truncated excerpt for "+v["syntax"]+"?"
                  if kind=="EXCERPT_TRUNCATED" else
                  "What independent evidence confirms linguistic fidelity?"
                  if kind=="VERIFY_LINGUISTIC_FIDELITY" else
                  "What prevents verified comment extraction?"
                  if kind=="COMMENT_EXTRACTION_PARTIAL" else
                  "What approved capability or correction resolves "+kind+"?")
        output.append({"issue_id":issue_id,"issue_version_id":digest([issue_id,revision,v["examples"]]),
                       "question":question,"procedure_ref":"docs/DEVELOPMENT-FLOW.md#demand-driven-development-in-any-authorized-repository",
                       "validation_ref":"docs/VALIDATION.md#design-to-implementation-fidelity-checks",**v})
    return {"project": project, "revision": revision, "files": all_count,
            "parser_status_counts": counts, "dictionary_version": CATALOG["mapping_version"],
            "issues":output,
            "status": "INVENTORY_ONLY",
            "blind_reconstruction": "NOT_RUN"}


def run_cycle(issues: list[dict], learn: Callable, validate: Callable,
              limits: Limits = Limits()) -> dict:
    """Round-robin learning, validated revisions, bounded failures.

    learn(issue, previous_result) returns a *candidate* with fingerprint and
    documentation references. validate(issue, candidate) returns independent
    evidence; the host is responsible for genuinely isolated reconstruction,
    tool permissions and publishing only accepted candidates. The controller
    does not conflate a callback claim with independently proven equivalence.
    """
    ids = [i["issue_id"] for i in issues]
    if len(ids) != len(set(ids)):
        raise ValueError("Issue IDs must be unique")
    queue = deque((issue, 0, None, set()) for issue in issues)
    events, accepted, deferred = [], [], []
    while queue and len(events) < limits.max_total_attempts:
        issue, attempt, prior, seen = queue.popleft()
        attempt += 1
        start = perf_counter_ns()
        e = {"issue_id": issue["issue_id"], "attempt": attempt,
             "start_utc": datetime.now(timezone.utc).isoformat()}
        try:
            proposed = learn(issue, prior)
            if not proposed or not proposed.get("fingerprint") or not proposed.get("documentation_refs"):
                result = {"status": "BLOCKED", "reason": "Missing candidate or documented evidence"}
            elif proposed["fingerprint"] in seen:
                result = {"status": "NO_PROGRESS", "reason": "Repeated candidate fingerprint"}
            else:
                seen.add(proposed["fingerprint"])
                result = validate(issue, proposed)
                if result.get("status") == "PASS" and not (
                    result.get("blind_isolation_verified") is True and
                    result.get("deterministic_regression_passed") is True and
                    result.get("behavior_comparison_passed") is True and
                    result.get("evidence_ref") and
                    result.get("candidate_fingerprint") == proposed["fingerprint"]):
                    result = {"status": "FAIL", "reason": "Incomplete independent validation evidence"}
        except Exception as exc:
            result = {"status": "BLOCKED", "reason": type(exc).__name__}
        e.update(result=result, duration_ns=perf_counter_ns() - start,
                 end_utc=datetime.now(timezone.utc).isoformat())
        events.append(e)
        if result.get("status") == "PASS":
            accepted.append({"issue_id": issue["issue_id"], "candidate": proposed,
                             "evidence": result})
        elif result.get("status") in {"BLOCKED", "NO_PROGRESS"} or attempt >= limits.max_attempts_per_issue:
            deferred.append({"issue": issue, "attempts": attempt, "last_result": result})
        else:
            queue.append((issue, attempt, result, seen))
    deferred.extend({"issue": i, "attempts": n, "last_result": {"status": "BUDGET_LIMIT", "previous": p}}
                    for i, n, p, _ in queue)
    return {"status": ("NO_CASES" if not issues else "PASS_TESTED_SCOPE") if not deferred else "PARTIAL",
            "accepted": accepted, "deferred": deferred, "events": events,
            "limits": asdict(limits), "evidence_scope": "host_supplied_validation"}


def main():
    p = argparse.ArgumentParser(description="Create a language onboarding inventory for an AI host.")
    p.add_argument("source", type=Path)
    p.add_argument("--project", required=True)
    p.add_argument("--revision", required=True)
    p.add_argument("--max-snippet", type=int, help="Match the pseudocode excerpt limit used for inspection.")
    a = p.parse_args()
    if a.max_snippet is not None and not 1 <= a.max_snippet <= 100_000:
        p.error("--max-snippet must be between 1 and 100000")
    print(json.dumps(inventory(a.source, a.project, a.revision, max_snippet=a.max_snippet), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
