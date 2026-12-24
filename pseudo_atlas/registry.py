"""Local converter registry. Never silently guess a grammar."""
from pathlib import Path
from .python_converter import convert_python

CONVERTERS = {".py": ("python", convert_python)}
KNOWN_UNSUPPORTED = {".cpp": "cpp", ".h": "c_cpp", ".js": "javascript",
                     ".ts": "typescript", ".rs": "rust", ".cs": "csharp",
                     ".go": "go", ".json": "json", ".toml": "toml"}


def convert_file(root: Path, file: Path, project: str, revision: str) -> dict:
    relative = file.relative_to(root).as_posix()
    suffix = file.suffix.lower()
    registered = CONVERTERS.get(suffix)
    if registered is None:
        return {"path": relative, "language": KNOWN_UNSUPPORTED.get(suffix, "unknown"),
                "status": "UNSUPPORTED"}
    lang, converter = registered
    try:
        # Decode and hash the same immutable byte snapshot; never execute it.
        import io
        import tokenize
        raw = file.read_bytes()
        encoding, _ = tokenize.detect_encoding(io.BytesIO(raw).readline)
        source = raw.decode(encoding)
        return converter(source, relative, project, revision, raw=raw)
    except SyntaxError as exc:
        return {"path": relative, "language": lang, "status": "PARSE_ERROR",
                "line": exc.lineno, "error": exc.msg}
    except (OSError, UnicodeError) as exc:
        return {"path": relative, "language": lang, "status": "READ_ERROR",
                "error": type(exc).__name__}
