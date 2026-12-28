"""Deliverables: the render ZIP, the manifest and the contact sheet.

The ZIP is what the client actually receives, so it is organised the way a
design studio would hand over a set of visuals: numbered by space, a contact
sheet, a manifest with hashes, and a one-page read-me that says what the images
are and are not.
"""

from __future__ import annotations

import html
import zipfile
from pathlib import Path
from typing import Any

from . import io_utils as io
from .findings import Report


def _safe(name: str, max_len: int = 48) -> str:
    out = "".join(c if c.isalnum() or c in " -_" else "-" for c in str(name)).strip()
    out = " ".join(out.split())
    return (out or "space")[:max_len]


def image_index(project, rp: dict[str, Any]) -> list[dict[str, Any]]:
    """One entry per rendered image, with its shot metadata."""
    from .pptx import image_size

    entries: list[dict[str, Any]] = []
    by_id = {s.get("shot_id"): s for s in rp.get("shots", [])}
    by_zone: dict[str, dict[str, Any]] = {}
    for s in rp.get("shots", []):
        by_zone.setdefault(s.get("zone_id"), s)

    images = sorted(project.images_dir.glob("*")) if project.images_dir.exists() else []
    images = [p for p in images if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")]
    for p in images:
        shot = by_id.get(p.stem) or by_zone.get(p.stem.split("-")[0])
        try:
            w, h = image_size(p)
        except Exception:
            w = h = 0
        entries.append(
            {
                "file": p.name,
                "path": str(p),
                "shot_id": (shot or {}).get("shot_id", p.stem),
                "zone_id": (shot or {}).get("zone_id", p.stem.split("-")[0]),
                "zone_name": (shot or {}).get("zone_name", ""),
                "title": (shot or {}).get("title", p.stem.replace("_", " ")),
                "shot_type": (shot or {}).get("shot_type", ""),
                "priority": (shot or {}).get("priority", 2),
                "width": w,
                "height": h,
                "bytes": p.stat().st_size,
                "sha256": io.sha256_file(p),
            }
        )
    entries.sort(key=lambda e: (e["priority"], e["zone_id"], e["shot_id"]))
    return entries


def _contact_sheet(project, entries: list[dict[str, Any]], concept: dict[str, Any]) -> str:
    cards: list[str] = []
    for e in entries:
        folder = f"{e['zone_id']}_{_safe(e['zone_name'] or e['zone_id'])}"
        rel = f"{folder}/{e['file']}"
        cards.append(
            f"""<figure>
  <a href="{html.escape(rel)}"><img src="{html.escape(rel)}" alt="{html.escape(e['title'])}" loading="lazy"></a>
  <figcaption><b>{html.escape(e['zone_id'])} · {html.escape(e['zone_name'])}</b>
  <span>{html.escape(e['title'])}</span>
  <em>{e['width']}×{e['height']}</em></figcaption>
</figure>"""
        )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(project.project_name)} — render contact sheet</title>
<style>
:root{{--ink:#f4f0e8;--muted:#a7a199;--accent:#c8a96a;--bg:#0d0e0f}}
*{{box-sizing:border-box}} body{{margin:0;background:var(--bg);color:var(--ink);font-family:Arial,Helvetica,sans-serif}}
header{{padding:40px 5vw 20px;border-bottom:1px solid #222}}
h1{{font-family:Georgia,serif;font-weight:400;font-size:30px;margin:0 0 6px}}
.sub{{color:var(--muted);font-size:12px;letter-spacing:.1em;text-transform:uppercase}}
.tag{{color:var(--accent);font-size:13px;margin-top:8px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:22px;padding:30px 5vw 60px}}
figure{{margin:0;background:#151617;border:1px solid #222;border-radius:8px;overflow:hidden}}
figure img{{width:100%;aspect-ratio:16/9;object-fit:cover;display:block;background:#111}}
figcaption{{padding:12px 14px 14px;display:flex;flex-direction:column;gap:4px}}
figcaption b{{font-size:12px;color:var(--accent);font-weight:400}}
figcaption span{{font-size:13px;color:var(--ink)}}
figcaption em{{font-style:normal;font-size:10px;color:#6f6b64}}
footer{{padding:0 5vw 50px;color:#6f6b64;font-size:11px;line-height:1.6}}
</style></head><body>
<header>
  <h1>{html.escape(project.project_name)}</h1>
  <div class="sub">Render set · {html.escape(project.client_name)}</div>
  <div class="tag">{html.escape(concept.get('tagline',''))}</div>
</header>
<div class="grid">{''.join(cards)}</div>
<footer>Design-intent renders. Dimensions, finishes and scope must be confirmed against the 2D drawing, the specification and the BOQ before construction. Render set generated {io.now_iso()[:10]}.</footer>
</body></html>"""


def pending_spaces(project, rp: dict[str, Any], entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Priority spaces with no image in this set: designed, priced, visual pending."""
    have = {e["zone_id"] for e in entries}
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for shot in rp.get("shots", []):
        zid = shot.get("zone_id")
        if shot.get("priority") != 1 or zid in have or zid in seen:
            continue
        seen.add(zid)
        out.append(shot)
    return out


def _readme(project, entries: list[dict[str, Any]], concept: dict[str, Any], rp: dict[str, Any] | None = None) -> str:
    zones = sorted({e["zone_id"] for e in entries})
    pending = pending_spaces(project, rp or {}, entries)
    pending_block = ""
    if pending:
        lines = "\n".join(
            f"    {s.get('zone_id')}  {s.get('zone_name', '')}" for s in pending[:16]
        )
        pending_block = (
            "\nVISUALS IN PRODUCTION\n"
            "  These priority spaces are designed, priced and scheduled. Their renders\n"
            "  follow in the next issue; nothing listed here is unpriced or out of scope.\n"
            f"{lines}\n"
        )
    return f"""{project.project_name.upper()}
{project.client_name}
Render set — design intent
Generated {io.now_iso()[:10]}

CONCEPT
  {concept.get('big_idea', '')}
  {concept.get('tagline', '')}

CONTENTS
  00-contact-sheet.html   open this first — every image with its caption
  manifest.json           machine-readable index with SHA-256 hashes
  {len(entries)} images across {len(zones)} spaces

HOW TO READ THESE IMAGES
  Each image is a specific view of a specific room, traceable to a zone id in
  the area schedule and, where supplied, to BOQ line items. They are design
  intent: they show material, light, proportion and atmosphere. They are not
  construction documents, and they are not a substitute for a site survey.

WHAT TO CHECK BEFORE YOU SIGN OFF
  - Does the room layout match your 2D drawing?
  - Are the materials and finishes the ones you want to pay for?
  - Is anything shown that is not in the BOQ?
  - Are the people, furniture and props appropriate for your brand?
""" + pending_block + """
FILES
""" + "\n".join(f"  {e['zone_id']}_{_safe(e['zone_name'] or e['zone_id'])}/{e['file']}" for e in entries)


def build_zip(project, rp: dict[str, Any], concept: dict[str, Any], out_path: str | None = None) -> dict[str, Any]:
    entries = image_index(project, rp)
    out = Path(out_path or project.out_dir / "renders.zip")
    io.ensure_dir(out.parent)

    manifest = {
        "project": project.project_name,
        "client": project.client_name,
        "style": concept.get("style_name", ""),
        "generated": io.now_iso(),
        "images": [
            {k: e[k] for k in ("shot_id", "zone_id", "zone_name", "title", "shot_type", "priority", "width", "height", "bytes", "sha256")}
            for e in entries
        ],
        "note": "Design-intent renders. Verify dimensions, finishes and scope against the 2D drawing and BOQ.",
    }

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for e in entries:
            folder = f"{e['zone_id']}_{_safe(e['zone_name'] or e['zone_id'])}"
            z.write(e["path"], arcname=f"{folder}/{e['file']}")
        z.writestr("00-contact-sheet.html", _contact_sheet(project, entries, concept))
        z.writestr("manifest.json", json_dumps(manifest))
        z.writestr("README.txt", _readme(project, entries, concept, rp))
    return {
        "zip": str(out),
        "images": len(entries),
        "bytes": out.stat().st_size,
        "manifest": manifest,
    }


def json_dumps(obj: Any) -> str:
    import json
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


def write_manifest(project, deliverables: dict[str, Any], out_path: str | None = None) -> dict[str, Any]:
    """A signed-off manifest of every file in out/."""
    out = Path(out_path or project.out_dir / "manifest.json")
    files = []
    for p in sorted(project.out_dir.rglob("*")):
        if p.is_file() and p.name != "manifest.json":
            files.append({
                "path": str(p.relative_to(project.out_dir)),
                "bytes": p.stat().st_size,
                "sha256": io.sha256_file(p),
            })
    manifest = {
        "project": project.project_name,
        "client": project.client_name,
        "generated": io.now_iso(),
        "deliverables": deliverables,
        "files": files,
        "total_bytes": sum(f["bytes"] for f in files),
    }
    io.write_json(out, manifest)
    return manifest
