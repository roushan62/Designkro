"""Filesystem, JSON, CSV, hashing and a deliberately small YAML reader.

Designkro ships with **zero required third-party packages**.  This module is
the reason: project files are authored in YAML by humans, but a YAML parser is
not something we want to force on a design studio's laptop.  The reader below
covers the exact subset used by every template in ``assets/templates``:

* ``key: value`` scalars (strings, ints, floats, booleans, null)
* nested mappings by indentation (2 spaces)
* block sequences (``- item`` and ``- key: value`` with continuation lines)
* inline flow lists ``[a, b]`` and flow maps ``{a: 1, b: two}``
* ``#`` comments, quoted strings, multi-line ``|`` blocks

Anything outside that subset raises a clear error telling the author to use
JSON instead (``.json`` files are always supported and are the safe fallback).
"""

from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Iterator

# --------------------------------------------------------------------------- #
# Paths and basic IO
# --------------------------------------------------------------------------- #


def ensure_dir(path: str | os.PathLike[str]) -> Path:
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def read_text(path: str | os.PathLike[str]) -> str:
    return Path(path).read_text(encoding="utf-8")


def write_text(path: str | os.PathLike[str], text: str) -> Path:
    p = Path(path)
    ensure_dir(p.parent)
    p.write_text(text, encoding="utf-8")
    return p


def set_yaml_value(text: str, key: str, value: Any) -> str:
    """Replace the value of a top-level ``key:`` line, quoting strings.

    Used by ``dk init`` to stamp the values the user passed on the command line
    into the template, without needing a YAML writer.
    """
    if value is None:
        return text
    if isinstance(value, str):
        rendered = '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'
    elif isinstance(value, bool):
        rendered = "true" if value else "false"
    else:
        rendered = str(value)
    pattern = re.compile(rf"^({re.escape(key)}:[ \t]*).*$", re.MULTILINE)
    if pattern.search(text):
        return pattern.sub(lambda m: m.group(1) + rendered, text, count=1)
    return text.rstrip("\n") + f"\n{key}: {rendered}\n"


def _atomic_write(path: Path, data: bytes) -> None:
    ensure_dir(path.parent)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def read_json(path: str | os.PathLike[str], default: Any = None) -> Any:
    p = Path(path)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def write_json(path: str | os.PathLike[str], data: Any, indent: int = 2) -> Path:
    p = Path(path)
    text = json.dumps(data, indent=indent, ensure_ascii=False, sort_keys=False) + "\n"
    _atomic_write(p, text.encode("utf-8"))
    return p


def read_csv(path: str | os.PathLike[str]) -> list[dict[str, str]]:
    p = Path(path)
    if not p.exists():
        return []
    with p.open("r", encoding="utf-8-sig", newline="") as fh:
        return [dict(row) for row in csv.DictReader(fh)]


def write_csv(path: str | os.PathLike[str], rows: Iterable[dict[str, Any]], fields: list[str]) -> Path:
    p = Path(path)
    ensure_dir(p.parent)
    with p.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    return p


def sha256_file(path: str | os.PathLike[str], chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        while True:
            block = fh.read(chunk)
            if not block:
                break
            h.update(block)
    return h.hexdigest()


def human_bytes(n: int | float) -> str:
    n = float(n)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(n) < 1024.0:
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024.0
    return f"{n:.1f} PB"


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def esc_html(value: Any) -> str:
    return (
        str(value if value is not None else "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def slugify(value: str, max_len: int = 64) -> str:
    value = re.sub(r"[^a-zA-Z0-9]+", "-", (value or "").strip().lower()).strip("-")
    return (value or "untitled")[:max_len].strip("-")


def copy_tree(src: str | os.PathLike[str], dst: str | os.PathLike[str]) -> None:
    shutil.copytree(Path(src), Path(dst), dirs_exist_ok=True)


def walk_files(root: str | os.PathLike[str]) -> Iterator[Path]:
    base = Path(root)
    if not base.exists():
        return
    for p in sorted(base.rglob("*")):
        if p.is_file():
            yield p


# --------------------------------------------------------------------------- #
# Minimal YAML reader (subset, see module docstring)
# --------------------------------------------------------------------------- #


class YamlSubsetError(ValueError):
    pass


def _strip_comment(line: str) -> str:
    """Remove a trailing comment, respecting single/double quotes."""
    out: list[str] = []
    quote: str | None = None
    i = 0
    while i < len(line):
        ch = line[i]
        if quote:
            out.append(ch)
            if ch == quote:
                quote = None
        elif ch in ("'", '"'):
            quote = ch
            out.append(ch)
        elif ch == "#" and (i == 0 or line[i - 1] in " \t"):
            break
        else:
            out.append(ch)
        i += 1
    return "".join(out).rstrip()


def _coerce_scalar(raw: str) -> Any:
    s = raw.strip()
    if s == "" or s in ("~", "null", "Null", "NULL"):
        return None
    if s[0] in "\"'" and s[-1] == s[0] and len(s) >= 2:
        inner = s[1:-1]
        if s[0] == '"':
            inner = inner.replace('\\"', '"').replace("\\\\", "\\").replace("\\n", "\n").replace("\\t", "\t")
        else:
            inner = inner.replace("''", "'")
        return inner
    low = s.lower()
    if low in ("true", "yes", "on"):
        return True
    if low in ("false", "no", "off"):
        return False
    if re.fullmatch(r"[-+]?\d+", s):
        try:
            return int(s)
        except ValueError:
            pass
    if re.fullmatch(r"[-+]?(\d+\.\d*|\.\d+)([eE][-+]?\d+)?", s):
        try:
            return float(s)
        except ValueError:
            pass
    if s.startswith("[") and s.endswith("]"):
        return _parse_flow(s[1:-1], flow_kind="list")
    if s.startswith("{") and s.endswith("}"):
        return _parse_flow(s[1:-1], flow_kind="map")
    return s


def _split_flow(body: str) -> list[str]:
    parts: list[str] = []
    depth = 0
    quote: str | None = None
    current: list[str] = []
    for ch in body:
        if quote:
            current.append(ch)
            if ch == quote:
                quote = None
            continue
        if ch in "\"'":
            quote = ch
            current.append(ch)
        elif ch in "[{":
            depth += 1
            current.append(ch)
        elif ch in "]}":
            depth -= 1
            current.append(ch)
        elif ch == "," and depth == 0:
            parts.append("".join(current))
            current = []
        else:
            current.append(ch)
    if "".join(current).strip():
        parts.append("".join(current))
    return parts


def _parse_flow(body: str, flow_kind: str) -> Any:
    body = body.strip()
    if not body:
        return [] if flow_kind == "list" else {}
    if flow_kind == "list":
        return [_coerce_scalar(p) for p in _split_flow(body)]
    out: dict[str, Any] = {}
    for part in _split_flow(body):
        if ":" not in part:
            out[str(len(out))] = _coerce_scalar(part)
            continue
        key, _, val = part.partition(":")
        out[key.strip().strip("\"'")] = _coerce_scalar(val)
    return out


def _tokenize(text: str) -> list[tuple[int, int, str]]:
    """Return (indent, line_no, content) for meaningful lines."""
    tokens: list[tuple[int, int, str]] = []
    for idx, raw in enumerate(text.splitlines(), start=1):
        if raw.strip().startswith("---"):
            continue
        line = _strip_comment(raw)
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip(" "))
        if line.lstrip(" ").startswith("\t"):
            raise YamlSubsetError(f"line {idx}: tabs are not allowed, use two spaces")
        tokens.append((indent, idx, line.strip()))
    return tokens


def _mapping_pair(rest: str) -> tuple[str, str] | None:
    """Return (key, value) when *rest* is ``key: value``, else None.

    A quoted scalar that merely contains ``: `` is not a mapping.  Without this
    check a goal such as ``- "feel like the brand: calm"`` would be parsed as a
    two-key map and leak a Python dict into the deck.
    """
    quote: str | None = None
    for i, ch in enumerate(rest):
        if quote:
            if ch == quote:
                quote = None
            continue
        if ch in "\"'":
            quote = ch
            continue
        if ch == ":" and (i + 1 == len(rest) or rest[i + 1] in " \t"):
            key = rest[:i].strip()
            if not key or any(c in key for c in "\"'"):
                return None
            return key, rest[i + 1:].strip()
    return None


def _parse_block(tokens: list[tuple[int, int, str]], pos: int, indent: int) -> tuple[Any, int]:
    if pos >= len(tokens):
        return None, pos
    first_indent, line_no, content = tokens[pos]
    is_list = content.startswith("- ") or content == "-"

    if is_list:
        items: list[Any] = []
        while pos < len(tokens):
            ind, _ln, txt = tokens[pos]
            if ind != indent or not (txt.startswith("- ") or txt == "-"):
                break
            rest = txt[1:].strip()
            pos += 1
            if not rest:
                # Nested value on following, more-indented lines.
                if pos < len(tokens) and tokens[pos][0] > indent:
                    value, pos = _parse_block(tokens, pos, tokens[pos][0])
                    items.append(value)
                else:
                    items.append(None)
                continue
            pair = _mapping_pair(rest) if not rest.startswith("[") else None
            if pair is not None:
                # Mapping item: first pair inline, remaining pairs indented.
                key, val = pair
                obj: dict[str, Any] = {}
                if val.strip():
                    obj[key] = _coerce_scalar(val)
                elif pos < len(tokens) and tokens[pos][0] > indent:
                    sub, pos = _parse_block(tokens, pos, tokens[pos][0])
                    obj[key] = sub
                else:
                    obj[key] = None
                # Collect sibling keys at deeper indentation.
                while pos < len(tokens):
                    ind, _ln2, txt2 = tokens[pos]
                    if ind <= indent:
                        break
                    if txt2.startswith("- ") or txt2 == "-":
                        break
                    k2, sep2, v2 = txt2.partition(":")
                    if not sep2:
                        break
                    pos += 1
                    k2 = k2.strip()
                    if v2.strip():
                        obj[k2] = _coerce_scalar(v2)
                    elif pos < len(tokens) and tokens[pos][0] > ind:
                        sub2, pos = _parse_block(tokens, pos, tokens[pos][0])
                        obj[k2] = sub2
                    else:
                        obj[k2] = None
                items.append(obj)
            else:
                items.append(_coerce_scalar(rest))
        return items, pos

    mapping: dict[str, Any] = {}
    while pos < len(tokens):
        ind, _ln3, txt = tokens[pos]
        if ind != indent:
            if ind < indent:
                break
            raise YamlSubsetError(f"unexpected indentation at token {pos}")
        if txt.startswith("- ") or txt == "-":
            break
        key, sep, val = txt.partition(":")
        if not sep:
            raise YamlSubsetError(f"line {_ln3}: expected 'key: value' but found {txt!r}")
        key = key.strip()
        val = val.strip()
        pos += 1
        if val == "|":
            # Literal block: gather more-indented lines verbatim.
            block: list[str] = []
            base = indent + 2
            while pos < len(tokens) and tokens[pos][0] >= base:
                block.append(" " * (tokens[pos][0] - base) + tokens[pos][2])
                pos += 1
            mapping[key] = "\n".join(block)
            continue
        if val:
            mapping[key] = _coerce_scalar(val)
        elif pos < len(tokens) and tokens[pos][0] > indent:
            sub, pos = _parse_block(tokens, pos, tokens[pos][0])
            mapping[key] = sub
        else:
            mapping[key] = None
    return mapping, pos


def parse_yaml(text: str) -> Any:
    """Parse the supported YAML subset.  Raises ``YamlSubsetError``."""
    tokens = _tokenize(text)
    if not tokens:
        return {}
    base_indent = tokens[0][0]
    value, pos = _parse_block(tokens, 0, base_indent)
    if pos != len(tokens):
        raise YamlSubsetError(f"could not parse line {tokens[pos][1]}: {tokens[pos][2]!r}")
    return value


def load_structured(path: str | os.PathLike[str], default: Any = None) -> Any:
    """Load ``.json`` as JSON, ``.yaml``/``.yml`` with the subset reader."""
    p = Path(path)
    if not p.exists():
        return default
    text = p.read_text(encoding="utf-8")
    if p.suffix.lower() == ".json":
        return json.loads(text)
    return parse_yaml(text)


# --------------------------------------------------------------------------- #
# Misc helpers used across commands
# --------------------------------------------------------------------------- #


def fmt_number(value: Any, digits: int = 1) -> str:
    if value is None or value == "":
        return "—"
    try:
        f = float(value)
    except (TypeError, ValueError):
        return str(value)
    if abs(f - round(f)) < 1e-9:
        return f"{int(round(f)):,}"
    return f"{f:,.{digits}f}"


def fmt_inr(value: Any) -> str:
    try:
        f = float(value)
    except (TypeError, ValueError):
        return "—"
    if f >= 1e7:
        return f"₹{f / 1e7:,.2f} Cr"
    if f >= 1e5:
        return f"₹{f / 1e5:,.2f} L"
    return f"₹{f:,.0f}"


def truthy(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    return str(value).strip().lower() in {"1", "true", "yes", "y", "on"}


def as_list(value: Any) -> list[Any]:
    if value is None or value == "":
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, str):
        return [v.strip() for v in value.split(",") if v.strip()]
    return [value]


def as_number(value: Any, default: float = 0.0) -> float:
    try:
        if value is None or value == "":
            return default
        return float(str(value).replace(",", "").strip())
    except (TypeError, ValueError):
        return default
