"""Local converter registry. Never silently guess an ambiguous grammar."""
from pathlib import Path
from .python_converter import convert_python
from .tree_sitter_converter import convert_cpp, convert_typescript, convert_tsx

CONVERTERS = {".py": ("python", convert_python),
              **{suffix: ("cpp", convert_cpp) for suffix in
                 (".cpp", ".cc", ".cxx", ".c++", ".hpp", ".hh", ".hxx", ".inl", ".ipp")},
              **{suffix: ("typescript", convert_typescript) for suffix in
                 (".ts", ".mts", ".cts")},
              ".tsx": ("tsx", convert_tsx)}
KNOWN_UNSUPPORTED = {".h": "c_cpp", ".c": "c", ".js": "javascript",
                     ".rs": "rust", ".cs": "csharp", ".go": "go",
                     ".json": "json", ".toml": "toml"}


def convert_file(root: Path, file: Path, project: str, revision: str,
                 *, cpp_headers: bool = False, linguistic: bool = False) -> dict:
    relative = file.relative_to(root).as_posix()
    suffix = file.suffix.lower()
    registered = ("cpp", convert_cpp) if cpp_headers and suffix == ".h" else CONVERTERS.get(suffix)
    if registered is None:
        return {"path": relative, "language": KNOWN_UNSUPPORTED.get(suffix, "unknown"),
                "status": "UNSUPPORTED"}
    lang, converter = registered
    try:
        import io
        import tokenize
        raw = file.read_bytes()
        if lang == "python":
            encoding, _ = tokenize.detect_encoding(io.BytesIO(raw).readline)
            source = raw.decode(encoding)
        else:
            source = raw.decode("utf-8")
        record = converter(source, relative, project, revision, raw=raw)
        if linguistic:
            from .linguistic import project_pseudocode
            record["pseudocode"] = project_pseudocode(record, source)
        return record
    except ModuleNotFoundError as exc:
        return {"path": relative, "language": lang, "status": "MISSING_DEPENDENCY",
                "dependency": exc.name,
                "detail": "Install the explicitly pinned parser dependencies to enable this grammar."}
    except SyntaxError as exc:
        return {"path": relative, "language": lang, "status": "PARSE_ERROR",
                "line": exc.lineno, "error": exc.msg}
    except (OSError, UnicodeError) as exc:
        return {"path": relative, "language": lang, "status": "READ_ERROR",
                "error": type(exc).__name__}
    except RecursionError:
        return {"path": relative, "language": lang, "status": "LIMIT_ERROR",
                "detail": "Tree exceeded supported recursion depth."}
