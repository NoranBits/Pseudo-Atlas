"""Shared, versioned operation vocabulary. Mapping is structure, not execution."""
import hashlib
import json
from pathlib import Path

def load_catalog(directory=None):
    """Compose one shared vocabulary with isolated, versioned language dictionaries."""
    directory = Path(directory) if directory else Path(__file__).parent
    common = json.loads((directory / "operation_dictionary.json").read_text(encoding="utf-8"))
    language_data = {}
    shared_ids = set(common["operations"])
    for language, relative in common["language_registry"].items():
        path = directory / relative
        if not path.resolve().is_relative_to(directory.resolve()):
            raise ValueError("Language dictionary path escapes registry")
        data = json.loads(path.read_text(encoding="utf-8"))
        if data["language"] != language or data["schema_version"] != 1:
            raise ValueError("Language dictionary identity mismatch")
        specific = data["language_specific_operations"]
        for name, definition in specific.items():
            if not name.startswith(language.upper() + "_") or name in common["operations"]:
                raise ValueError(f"Language-specific operation must have unique language prefix: {name}")
            if definition["category"] not in common["categories"]:
                raise ValueError("Unknown category")
            common["operations"][name] = definition
            common["categories"][definition["category"]].append(name)
        for operation in data["grammar_mapping"].values():
            if operation not in shared_ids and operation not in specific:
                raise ValueError(f"Unknown shared operation: {operation}")
        language_data[language] = data
    common["language_mappings"] = {k: v["grammar_mapping"] for k, v in language_data.items()}
    common["contextual_rules"] = [r for d in language_data.values() for r in d["contextual_rules"]]
    common["linguistic_projection"]["field_bindings"] = {k: v["field_bindings"] for k, v in language_data.items()}
    common["shared_operation_ids"] = sorted(shared_ids)
    common["language_dictionaries"] = language_data
    return common


CATALOG = load_catalog()
MAPPING_VERSION = CATALOG["mapping_version"]
MAPPINGS = CATALOG["language_mappings"]
PYTHON_OPS = dict(MAPPINGS["python"])
CPP_OPS = MAPPINGS["cpp"]
TS_OPS = MAPPINGS["typescript"]


def mapping_fingerprint(language):
    # Include templates, language bindings and provenance/version so any
    # relevant semantic change invalidates the corresponding derived record.
    payload = [MAPPING_VERSION, {k: CATALOG["operations"][k] for k in CATALOG["shared_operation_ids"]},
               CATALOG["linguistic_projection"]["version"],
               CATALOG["language_dictionaries"][language]]
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def resolve_operation(language, syntax, *, operator=None, child_types=()):
    """Match exact native grammar names and documented contextual rules."""
    op = MAPPINGS[language].get(syntax, "NATIVE_SYNTAX")
    for rule in CATALOG["contextual_rules"]:
        if language not in rule["languages"]:
            continue
        if "syntax" in rule and rule["syntax"] != syntax:
            continue
        if "base_operation" in rule and rule["base_operation"] != op:
            continue
        prop, values = rule["property"], rule["values"]
        match = ((prop == "operator" and operator in values)
                 or (prop == "operator_not" and operator is not None and operator not in values)
                 or (prop == "direct_child_type" and any(v in child_types for v in values)))
        if match:
            op = rule["operation"]
    return op


def operation_index(tree: dict, python: bool = False) -> list[dict]:
    """Common compact index. Retain native shape separately; link by stable node_id."""
    result = []
    def walk(value, parent=None, role=None):
        if isinstance(value, list):
            for item in value:
                walk(item, parent, role)
        elif isinstance(value, dict):
            if "node_id" not in value:
                return
            syntax = value["syntax"]
            op = ("MODULE" if syntax == "Module" else PYTHON_OPS.get(syntax)) if python else value.get("op")
            if op and op not in ("NATIVE_SYNTAX", "TOKEN", "COMMENT", "ERROR"):
                result.append({"op": op, "node_id": value["node_id"],
                               "parent_op_id": parent, "role": role})
                parent = value["node_id"]
            if python:
                for field, child in value.items():
                    if field not in ("node_id", "op", "syntax"):
                        walk(child, parent, field)
            else:
                for item in value.get("children", []):
                    walk(item["node"], parent, item["field"])
    walk(tree)
    return result
