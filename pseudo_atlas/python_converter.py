"""Deterministic Python AST to JSON structure; not a runtime evaluator."""
from __future__ import annotations

import ast
import hashlib
import json
import sys

SCHEMA_VERSION = 2
from .operations import PYTHON_OPS as OPS, MAPPING_VERSION, operation_index, mapping_fingerprint



def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=True,
                                     separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def convert_python(source: str, path: str, project: str, revision: str,
                   *, raw: bytes | None = None) -> dict:
    if not project or not revision:
        raise ValueError("project and revision are required")
    tree = ast.parse(source, filename=path, type_comments=True)
    source_hash = hashlib.sha256(raw if raw is not None else source.encode()).hexdigest()
    parser = f"python-ast-{sys.version_info.major}.{sys.version_info.minor}:map-{MAPPING_VERSION}:{mapping_fingerprint('python')}"
    logical = digest([project, path, "FILE"])
    version = digest([logical, revision, source_hash, parser, SCHEMA_VERSION])
    source_map = {}
    counts = {}

    def encode(value, node_path):
        if isinstance(value, ast.AST):
            name = type(value).__name__
            node_id = digest([version, node_path])
            counts[name] = counts.get(name, 0) + 1
            if hasattr(value, "lineno"):
                source_map[node_id] = [value.lineno, value.col_offset,
                                       value.end_lineno, value.end_col_offset]
            # all AST fields, including docstrings, context, operators,
            # annotations, decorators, branches and statement order.
            out = {"node_id": node_id, "op": OPS.get(name, name), "syntax": name}
            out.update({field: encode(item, node_path + [field])
                        for field, item in ast.iter_fields(value)})
            return out
        if isinstance(value, (list, tuple)):
            return [encode(item, node_path + [i]) for i, item in enumerate(value)]
        if isinstance(value, bytes):
            return {"literal_type": "BYTES", "hex": value.hex()}
        if isinstance(value, complex):
            return {"literal_type": "COMPLEX", "repr": repr(value)}
        if isinstance(value, float) and not (-float("inf") < value < float("inf")):
            return {"literal_type": "NONFINITE_FLOAT", "repr": repr(value)}
        if value is Ellipsis:
            return {"literal_type": "ELLIPSIS"}
        return value

    structure = encode(tree, [])
    # Python Module nodes lack AST positions; represent the whole decoded source.
    lines = source.split("\n")
    source_map[structure["node_id"]] = [1, 0, len(lines), len(lines[-1].encode("utf-8"))]
    return {"schema_version": SCHEMA_VERSION, "path": path, "project": project,
            "revision": revision, "source_sha256": source_hash,
            "parser": parser, "language": "python", "status": "PARSED",
            "logical_id": logical, "version_id": version,
            "structure": structure, "source_map": source_map,
            "mapping_version": MAPPING_VERSION, "operation_index": operation_index(structure, python=True),
            "coverage": {"ast_nodes": sum(counts.values()), "by_syntax": counts},
            "semantic_status": "STRUCTURAL_ONLY"}
