"""Shared paths, UTF-8 I/O helpers, and taxonomy/closure domain helpers."""
from __future__ import annotations

import json
import os
import pathlib
import re
import tempfile
from typing import Any

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
PAPERS_PATH = DATA_DIR / "papers.yaml"
TAXONOMY_PATH = DATA_DIR / "taxonomy.yaml"
EXCLUDED_PATH = DATA_DIR / "excluded.yaml"
AUDIT_PATH = DATA_DIR / "evidence_audit.yaml"
CACHE_PATH = DATA_DIR / "verification.json"
AGREEMENT_DIR = DATA_DIR / "agreement"
TEMPLATES_DIR = ROOT / "templates"
README_PATH = ROOT / "README.md"
BIB_PATH = ROOT / "rsi-ai4ai.bib"

CLOSURE_MEMBERS = frozenset({"P", "V", "U"})
CLOSURE_CLASSES = ("none", "parametric", "procedural", "pipeline", "na")
_CLOSURE_RE = re.compile(r"^([PVU](?:,[PVU])*)\s+(param|proc)$")


def read_text(path: pathlib.Path) -> str:
    """Read a UTF-8 text file cleanly across platforms."""
    return pathlib.Path(path).read_text(encoding="utf-8")


def write_text_atomic(path: pathlib.Path, content: str) -> None:
    """Write UTF-8 text via a temporary file in the target directory."""
    target = pathlib.Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{target.name}.", dir=str(target.parent))
    tmp_path = pathlib.Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
        tmp_path.replace(target)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


def load_yaml(path: pathlib.Path, default: Any = None) -> Any:
    """Load YAML using UTF-8 encoding, returning `default` when empty."""
    data = yaml.safe_load(read_text(path))
    return default if data is None else data


def save_yaml(path: pathlib.Path, data: Any) -> None:
    """Serialize YAML preserving key order and Unicode characters."""
    dumped = yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=120)
    write_text_atomic(path, dumped)


def load_json(path: pathlib.Path, default: Any = None) -> Any:
    """Load JSON if `path` exists, otherwise return `default`."""
    target = pathlib.Path(path)
    if not target.exists():
        return {} if default is None else default
    return json.loads(read_text(target))


def save_json(path: pathlib.Path, data: Any, *, indent: int = 1, sort_keys: bool = True) -> None:
    """Serialize JSON atomically using UTF-8 encoding."""
    write_text_atomic(path, json.dumps(data, indent=indent, ensure_ascii=False, sort_keys=sort_keys))


def parse_closure(value: Any) -> tuple[tuple[str, ...], str] | None:
    """Validate and parse a closure tag into `(members, kind)`.

    Returns `None` when the tag is invalid, otherwise e.g.:
    - `"none"` -> `((), "none")`
    - `"pipeline"` -> `((), "pipeline")`
    - `"na"` -> `((), "na")`
    - `"P,V param"` -> `(("P", "V"), "param")`
    """
    text = str(value).strip()
    if text in ("none", "pipeline", "na"):
        return ((), text)
    match = _CLOSURE_RE.match(text)
    if not match:
        return None
    members = tuple(match.group(1).split(","))
    if len(set(members)) != len(members):
        return None
    return (members, match.group(2))


def closure_class(value: Any) -> str:
    """Map a closure tag to one of the five agreement closure classes."""
    parsed = parse_closure(value)
    if parsed is None:
        raise ValueError(f"unknown closure {value!r}")
    _, kind = parsed
    if kind == "param":
        return "parametric"
    if kind == "proc":
        return "procedural"
    return kind


def expected_recursive(closure_value: Any) -> str | None:
    """Return the `recursive` tag implied by a coded `closure` value."""
    parsed = parse_closure(closure_value)
    if parsed is None:
        return None
    _, kind = parsed
    if kind == "none":
        return "no"
    if kind == "param":
        return "partial"
    if kind in ("proc", "pipeline"):
        return "yes"
    return "na"


def leaf_map(taxonomy: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Build `{section_id: leaf_dict}` from loaded taxonomy data."""
    return {child["id"]: child for top in taxonomy for child in top.get("children", [])}


def section_to_part(taxonomy: list[dict[str, Any]]) -> dict[str, str]:
    """Build `{section_id: top_part_id}` from loaded taxonomy data."""
    return {child["id"]: top["id"] for top in taxonomy for child in top.get("children", [])}
