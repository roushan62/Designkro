#!/usr/bin/env python3
"""Validate the artefacts Designkro writes, without PowerPoint or a browser.

Usage:
    python3 tools/validate_outputs.py <out-dir>

Checks:
  * proposal.pptx  - is a valid ZIP, every XML part parses, every relationship
                     target exists, slide count is plausible, no zero-byte media.
  * renders.zip    - is a valid ZIP, has a manifest and a contact sheet, every
                     entry has a non-zero size and a unique name.
  * plan.svg       - parses as XML and contains the expected elements.
  * 3d-preview.html - contains the viewer marker and the embedded model.
  * qc-report.json - valid JSON with a passed boolean and a findings list.

Exit code 0 if everything passes, 1 otherwise. Stdlib only.
"""

from __future__ import annotations

import json
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path


def _check_pptx(path: Path, errors: list[str], notes: list[str]) -> None:
    if not path.is_file():
        errors.append(f"missing {path.name}")
        return
    if path.stat().st_size < 2000:
        errors.append(f"{path.name} is suspiciously small ({path.stat().st_size} bytes)")
    try:
        with zipfile.ZipFile(path) as z:
            bad = z.testzip()
            if bad:
                errors.append(f"{path.name}: corrupt entry {bad}")
            names = set(z.namelist())
            slides = sorted(n for n in names if re.fullmatch(r"ppt/slides/slide\d+\.xml", n))
            if len(slides) < 4:
                errors.append(f"{path.name}: only {len(slides)} slides")
            for name in sorted(names):
                if not name.endswith(".xml") and not name.endswith(".rels"):
                    continue
                try:
                    ET.fromstring(z.read(name))
                except ET.ParseError as exc:
                    errors.append(f"{path.name}: bad XML in {name}: {exc}")
            # Every relationship target must exist.
            for rels in sorted(n for n in names if n.endswith(".rels")):
                base = rels.rsplit("_rels/", 1)[0]
                try:
                    root = ET.fromstring(z.read(rels))
                except ET.ParseError:
                    continue
                for rel in root:
                    if rel.get("TargetMode") == "External":
                        continue
                    target = rel.get("Target", "")
                    resolved = (Path(base) / target).as_posix()
                    parts = []
                    for part in Path(resolved).parts:
                        if part == "..":
                            if parts:
                                parts.pop()
                        else:
                            parts.append(part)
                    if "/".join(parts) not in names:
                        errors.append(f"{path.name}: missing rel target {target} ({rels})")
            media = [n for n in names if n.startswith("ppt/media/")]
            zero = [n for n in media if z.getinfo(n).file_size == 0]
            if zero:
                errors.append(f"{path.name}: zero-byte media {zero}")
            notes.append(f"{path.name}: {len(slides)} slides, {len(media)} media, {len(names)} parts")
    except zipfile.BadZipFile:
        errors.append(f"{path.name} is not a valid ZIP")


def _check_zip(path: Path, errors: list[str], notes: list[str]) -> None:
    if not path.is_file():
        errors.append(f"missing {path.name}")
        return
    try:
        with zipfile.ZipFile(path) as z:
            bad = z.testzip()
            if bad:
                errors.append(f"{path.name}: corrupt entry {bad}")
            names = z.namelist()
            if len(names) != len(set(names)):
                errors.append(f"{path.name}: duplicate entries")
            if "manifest.json" not in names:
                errors.append(f"{path.name}: no manifest.json")
            if "00-contact-sheet.html" not in names:
                errors.append(f"{path.name}: no contact sheet")
            zero = [n for n in names if z.getinfo(n).file_size == 0]
            if zero:
                errors.append(f"{path.name}: zero-byte entries {zero}")
            if "manifest.json" in names:
                try:
                    data = json.loads(z.read("manifest.json"))
                    notes.append(f"{path.name}: {len(data.get('images', []))} images in manifest")
                except json.JSONDecodeError:
                    errors.append(f"{path.name}: manifest.json is not valid JSON")
            notes.append(f"{path.name}: {len(names)} entries")
    except zipfile.BadZipFile:
        errors.append(f"{path.name} is not a valid ZIP")


def _check_svg(path: Path, errors: list[str], notes: list[str]) -> None:
    if not path.is_file():
        errors.append(f"missing {path.name}")
        return
    text = path.read_text(encoding="utf-8", errors="replace")
    try:
        ET.fromstring(text)
    except ET.ParseError as exc:
        errors.append(f"{path.name}: invalid XML: {exc}")
        return
    for marker in ("<svg", "PROJECT", "SCALE", "LEGEND"):
        if marker not in text:
            errors.append(f"{path.name}: missing marker {marker!r}")
    notes.append(f"{path.name}: {len(text)} chars, parses as XML")


def _check_html(path: Path, errors: list[str], notes: list[str]) -> None:
    if not path.is_file():
        errors.append(f"missing {path.name}")
        return
    text = path.read_text(encoding="utf-8", errors="replace")
    for marker in ("three", "MODEL", "designkro"):
        if marker.lower() not in text.lower():
            errors.append(f"{path.name}: missing marker {marker!r}")
    notes.append(f"{path.name}: {len(text)} chars")


def _check_qc(path: Path, errors: list[str], notes: list[str]) -> None:
    if not path.is_file():
        notes.append(f"{path.name} not present (run `dk report`)")
        return
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"{path.name}: invalid JSON: {exc}")
        return
    if "passed" not in data or "findings" not in data:
        errors.append(f"{path.name}: missing passed/findings")
    notes.append(f"{path.name}: passed={data.get('passed')} findings={len(data.get('findings', []))}")


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    out = Path(argv[1])
    errors: list[str] = []
    notes: list[str] = []
    _check_pptx(out / "proposal.pptx", errors, notes)
    _check_zip(out / "renders.zip", errors, notes)
    _check_svg(out / "plan.svg", errors, notes)
    _check_html(out / "3d-preview.html", errors, notes)
    _check_qc(out / "qc-report.json", errors, notes)
    for note in notes:
        print(f"  ok   {note}")
    for error in errors:
        print(f"  FAIL {error}")
    if errors:
        print(f"\n{len(errors)} problem(s)")
        return 1
    print("\nAll artefacts valid.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
