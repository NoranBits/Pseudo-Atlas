"""Optional C++ and TypeScript parser adapter; no compilation or source execution."""
from __future__ import annotations

from collections import Counter
from hashlib import sha256
from importlib import import_module
from importlib.metadata import version, PackageNotFoundError
from .parser_config import REGISTRY

from .operations import MAPPING_VERSION, operation_index, mapping_fingerprint, resolve_operation
from .python_converter import SCHEMA_VERSION, digest


class ParserVersionMismatch(ValueError):
    """The loaded distribution does not match the approved pin."""


def convert_tree_sitter(source: str, path: str, project: str, revision: str,
                        *, raw: bytes | None = None, language: str) -> dict:
    if not project or not revision:
        raise ValueError("project and revision are required")
    from tree_sitter import Language, Parser
    adapter = REGISTRY["adapters"].get(language)
    if not adapter or adapter["backend"] != "tree_sitter":
        raise ValueError("unsupported grammar")
    package = adapter["package"]
    for dependency in (REGISTRY["core_package"], package):
        expected = REGISTRY["packages"][dependency]["version"]
        try:
            actual = version(dependency)
        except PackageNotFoundError as exc:
            raise ModuleNotFoundError(name=dependency) from exc
        if actual != expected:
            raise ParserVersionMismatch(f"{dependency}: expected {expected}, found {actual}")
    grammar = import_module(adapter["module"])
    spec = getattr(grammar, adapter["factory"])()
    native_language = Language(spec)
    parser = Parser(native_language)
    data = source.encode("utf-8") if raw is None else raw
    # The registry strictly decodes UTF-8. Never normalize or re-encode a supplied snapshot.
    source_hash = sha256(data).hexdigest()
    parser_id = f"tree-sitter-{version('tree-sitter')}:{package}-{version(package)}:{language}:map-{MAPPING_VERSION}:{mapping_fingerprint(language)}"
    logical = digest([project, path, "FILE"])
    record_version = digest([logical, revision, source_hash, parser_id, SCHEMA_VERSION])
    tree = parser.parse(data)
    locations, counts, unmapped, errors = {}, Counter(), Counter(), []
    def encode(node, node_path):
        name = node.type
        nid = digest([record_version, node_path])
        counts[name] += 1
        start, end = node.start_point, node.end_point
        locations[nid] = [start.row + 1, start.column, end.row + 1, end.column]
        if node.is_error or node.is_missing:
            op = "ERROR"
            errors.append({"node_id": nid, "syntax": name, "missing": node.is_missing})
        elif name == "comment":
            op = "COMMENT"
        elif not node.is_named:
            op = "TOKEN"
        else:
            operator = node.child_by_field_name("operator")
            token = data[operator.start_byte:operator.end_byte].decode("utf-8") if operator is not None else None
            op = resolve_operation(language, name, operator=token,
                                   child_types=tuple(child.type for child in node.children))
            if op == "NATIVE_SYNTAX":
                unmapped[name] += 1
        # Preserve native children order, field labels, punctuation, comments, and
        # terminal text once. Whitespace remains in the original hashed snapshot.
        out = {"node_id": nid, "op": op, "syntax": name,
               "named": node.is_named, "missing": node.is_missing}
        if node.child_count:
            out["children"] = [{"field": node.field_name_for_child(i),
                                "node": encode(child, node_path + [i])}
                               for i, child in enumerate(node.children)]
        else:
            out["text"] = data[node.start_byte:node.end_byte].decode("utf-8")
        return out
    structure = encode(tree.root_node, [])
    status = "PARSE_ERROR" if tree.root_node.has_error or errors else "PARSED"
    return {"schema_version": SCHEMA_VERSION, "path": path, "project": project,
            "revision": revision, "source_sha256": source_hash, "parser": parser_id,
            "language": language, "status": status, "logical_id": logical,
            "version_id": record_version, "mapping_version": MAPPING_VERSION,
            "structure": structure, "source_map": locations,
            "operation_index": operation_index(structure),
            "coverage": {"syntax_nodes": sum(counts.values()), "by_syntax": dict(counts),
                         "unmapped_named_syntax": dict(unmapped)},
            "parse_diagnostics": errors, "semantic_status": "STRUCTURAL_ONLY"}


def convert_cpp(source, path, project, revision, *, raw=None):
    return convert_tree_sitter(source, path, project, revision, raw=raw, language="cpp")


def convert_typescript(source, path, project, revision, *, raw=None):
    return convert_tree_sitter(source, path, project, revision, raw=raw, language="typescript")


def convert_tsx(source, path, project, revision, *, raw=None):
    return convert_tree_sitter(source, path, project, revision, raw=raw, language="tsx")
