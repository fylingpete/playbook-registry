"""Shared utilities for the playbook-registry scripts."""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parent.parent
INDEX_PATH = REPO_ROOT / "playbooks-index.json"
PROFILES_DIR = REPO_ROOT / "profiles"


def now_iso() -> str:
    return datetime.utcnow().isoformat(timespec="seconds") + "Z"


def read_json(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text())


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # default=str handles datetime/date objects that PyYAML auto-converts.
    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False, default=str) + "\n"
    )


def parse_frontmatter(profile_path: Path) -> dict | None:
    """Extract YAML frontmatter from a Markdown file. Uses PyYAML if available,
    otherwise a shallow regex parser that handles the schema's known shapes.
    """
    body = profile_path.read_text()
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n", body, re.DOTALL)
    if not m:
        return None
    fm_text = m.group(1)

    try:
        import yaml
        return yaml.safe_load(fm_text)
    except ImportError:
        return _shallow_yaml(fm_text)
    except Exception:
        return None


def _shallow_yaml(text: str) -> dict:
    """Minimal YAML parser that handles strings, ints, and one level of
    list / dict nesting. Sufficient for our profile schema.
    """
    result: dict = {}
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        m = re.match(r"^([a-zA-Z_][a-zA-Z0-9_]*)\s*:(.*)$", line)
        if not m:
            i += 1
            continue
        key = m.group(1)
        tail = m.group(2).strip()
        if tail:
            result[key] = _coerce_scalar(tail)
            i += 1
            continue
        # Nested: peek ahead
        i += 1
        nested_lines = []
        while i < len(lines) and (
            lines[i].startswith("  ") or lines[i].startswith("\t") or not lines[i].strip()
        ):
            nested_lines.append(lines[i])
            i += 1
        result[key] = _parse_nested(nested_lines)
    return result


def _parse_nested(lines: list[str]) -> Any:
    """Parse a block of indented lines. Returns list, dict, or None."""
    # Check if all non-blank lines start with `- ` → it's a list
    items = []
    nested_dict: dict = {}
    is_list = None
    for line in lines:
        if not line.strip():
            continue
        stripped = line.lstrip()
        if stripped.startswith("- "):
            if is_list is False:
                continue  # mixed; skip
            is_list = True
            items.append(_coerce_scalar(stripped[2:].strip()))
        else:
            if is_list is True:
                continue
            is_list = False
            m = re.match(r"^([a-zA-Z_][a-zA-Z0-9_]*)\s*:(.*)$", stripped)
            if m:
                nested_dict[m.group(1)] = _coerce_scalar(m.group(2).strip())
    if is_list:
        return items
    return nested_dict or None


def _coerce_scalar(text: str) -> Any:
    """Convert a string to int/bool/null where appropriate, else strip quotes."""
    if text == "" or text == "null":
        return None
    if text.lower() == "true":
        return True
    if text.lower() == "false":
        return False
    if text.isdigit() or (text.startswith("-") and text[1:].isdigit()):
        return int(text)
    # Strip surrounding quotes
    if (text.startswith('"') and text.endswith('"')) or \
       (text.startswith("'") and text.endswith("'")):
        return text[1:-1]
    return text
