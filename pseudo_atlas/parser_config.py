"""Approved, repository-owned parser configuration; no discovery or installation."""
from pathlib import Path
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parents[1]
NAME = re.compile(r"[a-z][a-z0-9_-]*")
VERSION = re.compile(r"[0-9]+(?:\.[0-9]+)+(?:[a-zA-Z0-9.+-]*)?")
IDENTIFIER = re.compile(r"[a-zA-Z_][a-zA-Z0-9_]*")
EXT = re.compile(r"\.[a-z0-9+]+")


def load_registry(root=ROOT):
    root = Path(root)
    config = json.loads((root / "pseudo_atlas/parser_registry.json").read_text(encoding="utf-8"))
    if config["schema_version"] != 1:
        raise ValueError("Unsupported parser registry")
    packages, adapters = config["packages"], config["adapters"]
    if config["core_package"] not in packages:
        raise ValueError("Missing core parser pin")
    dictionaries = json.loads((root / "pseudo_atlas/operation_dictionary.json").read_text(encoding="utf-8"))["language_registry"]
    if set(adapters) != set(dictionaries):
        raise ValueError("Adapter and dictionary registrations disagree")
    for language, relative in dictionaries.items():
        path = (root / "pseudo_atlas" / relative).resolve()
        if not path.is_relative_to((root / "pseudo_atlas/languages").resolve()) or not path.is_file():
            raise ValueError("Missing or invalid dictionary")
    for name, metadata in packages.items():
        if not NAME.fullmatch(name) or not VERSION.fullmatch(metadata["version"]):
            raise ValueError("Invalid exact package pin")
        # Only currently reviewed MIT packages can enter this registry.
        # Other licenses require an explicit compatibility review and policy change.
        if metadata["license"] != "MIT" or not metadata["upstream"].startswith("https://github.com/"):
            raise ValueError("Unsupported license or provenance")
        notice = (root / metadata["notice"]).resolve()
        if not notice.is_relative_to((root / "LICENSES").resolve()) or not notice.is_file():
            raise ValueError("Missing or escaping license notice")
        if hashlib.sha256(notice.read_text(encoding="utf-8").encode("utf-8")).hexdigest() != metadata["notice_sha256"]:
            raise ValueError("License notice fingerprint mismatch")
    used = {config["core_package"]}
    suffixes = set()
    for lang, adapter in adapters.items():
        if not NAME.fullmatch(lang) or adapter["signature_style"] not in {"python", "cpp", "name_parameters", "unknown"}:
            raise ValueError("Invalid adapter")
        if adapter["backend"] == "tree_sitter":
            package = adapter["package"]
            if package not in packages or package == config["core_package"]:
                raise ValueError("Unregistered grammar package")
            if not IDENTIFIER.fullmatch(adapter["module"]) or not IDENTIFIER.fullmatch(adapter["factory"]):
                raise ValueError("Invalid grammar import")
            if adapter["module"] != package.replace("-", "_"):
                raise ValueError("Grammar module does not match registered package")
            used.add(package)
        elif adapter["backend"] != "python_ast" or lang != "python":
            raise ValueError("Unknown backend")
        for suffix in adapter["extensions"]:
            if not EXT.fullmatch(suffix) or suffix in suffixes or suffix == ".h":
                raise ValueError("Invalid or ambiguous suffix")
            suffixes.add(suffix)
    if used != set(packages):
        raise ValueError("Unused package pin")
    return config


REGISTRY = load_registry()
