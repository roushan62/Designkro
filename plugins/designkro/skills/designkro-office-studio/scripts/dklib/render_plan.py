"""Render planning: one shot list, one prompt per shot, one acceptance test.

A Designkro render is not "an image of an office".  It is a *specific view of a
specific room*, traceable to the 2D drawing, the BOQ and the concept.  This
module turns the concept into a shot list that a renderer (human or AI) can
execute without guessing.

Shot templates are per space type so that a washroom is not rendered like a
boardroom: each type gets the views that actually sell and explain it.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from . import io_utils as io
from . import photoreal, styles
from .findings import Report

# shot_type, title template, camera direction, priority
SHOT_TEMPLATES: dict[str, list[dict[str, Any]]] = {
    "reception": [
        {"shot": "hero", "title": "Arrival from the lift lobby", "dir": "from the lift lobby, looking across the desk to the brand wall", "priority": 1},
        {"shot": "detail", "title": "Reception desk and brand wall", "dir": "three-quarter close view of the desk front, brand wall and lounge", "priority": 2},
    ],
    "workstation": [
        {"shot": "hero", "title": "Workstation floor from the core", "dir": "from the core, looking out through the benching to the glazing", "priority": 1},
        {"shot": "detail", "title": "Bench cluster and task light", "dir": "eye-level along a bench cluster, screen and task light in the foreground", "priority": 2},
    ],
    "studio": [
        {"shot": "hero", "title": "Studio long view", "dir": "from the entry, down the long table to the pin-up wall", "priority": 1},
        {"shot": "detail", "title": "Material wall and samples", "dir": "close view of the pin-up wall and material samples", "priority": 2},
    ],
    "meeting": [
        {"shot": "hero", "title": "Meeting room from the door", "dir": "from the doorway, looking across the table to the display wall", "priority": 1},
        {"shot": "detail", "title": "Table, display and acoustic wall", "dir": "three-quarter view of the table setting and the acoustic wall", "priority": 2},
    ],
    "boardroom": [
        {"shot": "hero", "title": "Boardroom from the head of the table", "dir": "from the head of the table, looking down its length to the brand wall", "priority": 1},
        {"shot": "detail", "title": "Table detail and chairs", "dir": "low three-quarter view along the table edge, chairs and credenza", "priority": 2},
    ],
    "training": [
        {"shot": "hero", "title": "Training room from the back", "dir": "from the rear corner, looking to the writing wall and screen", "priority": 1},
    ],
    "md_cabin": [
        {"shot": "hero", "title": "Executive suite from the door", "dir": "from the door, looking diagonally across the desk to the lounge and window", "priority": 1},
        {"shot": "detail", "title": "Desk and lounge corner", "dir": "close view of the desk, chair and lounge setting", "priority": 2},
    ],
    "cabin": [
        {"shot": "hero", "title": "Cabin from the door", "dir": "from the door, looking across the desk to the window", "priority": 1},
    ],
    "pantry": [
        {"shot": "hero", "title": "Pantry from the entrance", "dir": "from the entrance, looking across the counter to the seating", "priority": 1},
        {"shot": "detail", "title": "Counter and coffee station", "dir": "close view of the counter, coffee machine and shelving", "priority": 2},
    ],
    "washroom": [
        {"shot": "hero", "title": "Washroom vanity and cubicles", "dir": "from the door, looking to the vanity and full-height cubicles", "priority": 1},
    ],
    "breakout": [
        {"shot": "hero", "title": "Breakout from the circulation", "dir": "from the corridor, looking into the soft seating cluster", "priority": 1},
    ],
    "waiting": [
        {"shot": "hero", "title": "Waiting lounge", "dir": "from the reception desk, looking to the lounge and artwork", "priority": 2},
    ],
    "phone_booth": [
        {"shot": "hero", "title": "Acoustic booth", "dir": "three-quarter view of the booth with the door open", "priority": 2},
    ],
    "focus": [
        {"shot": "hero", "title": "Focus room", "dir": "from the door, looking across the desks to the window", "priority": 2},
    ],
    "wellness": [
        {"shot": "hero", "title": "Wellness room", "dir": "from the door, looking to the recliner and soft light", "priority": 2},
    ],
    "circulation": [
        {"shot": "hero", "title": "Circulation and wayfinding", "dir": "along the corridor toward the department threshold", "priority": 2},
    ],
    "terrace": [
        {"shot": "hero", "title": "Terrace", "dir": "from the threshold, looking across the deck to the planting", "priority": 2},
    ],
}

DEFAULT_TEMPLATE = [{"shot": "hero", "title": "Space from the entry", "dir": "from the entry, looking across the room", "priority": 2}]

PRESENTATION_ORDER = [
    "reception", "waiting", "workstation", "studio", "meeting", "boardroom", "training",
    "md_cabin", "cabin", "pantry", "breakout", "focus", "phone_booth", "wellness",
    "washroom", "circulation", "terrace", "store", "server",
]


def _light_for(ztype: str, style: dict[str, Any]) -> str:
    base = style.get("lighting", {})
    if ztype in ("reception", "boardroom", "md_cabin"):
        return f"late-afternoon daylight from the glazing balanced with {base.get('cct', '2700K')} architectural lighting, warm pools on the table and a soft wall wash"
    if ztype in ("workstation", "studio", "focus"):
        return "mid-morning daylight raking across the desks from the glazing, sheer blinds half open, with 4000K ambient light filling the core"
    if ztype in ("meeting", "training"):
        return "soft daylight from one side plus dimmable 3500K ceiling light, screen at 20% brightness, no glare on the table"
    if ztype == "pantry":
        return "warm 3000K pendants over the counter and table, daylight from the nearest window, under-cabinet strip lit"
    if ztype == "washroom":
        return "bright 3500K high-CRI light at the vanity, soft indirect light in the cubicle zone, no harsh downlight on faces"
    if ztype == "breakout":
        return "warm 3000K with a soft pendant pool over the seating and daylight from the side"
    return f"daylight plus {base.get('cct', '3000-3500K')} architectural lighting, balanced exposure"


def _geometry_for(z: dict[str, Any], plan: dict[str, Any]) -> list[str]:
    out = [
        f"{z['name']} is {z['area_m2']:.1f} m²",
    ]
    if z.get("w") and z.get("d"):
        out.append(f"rectangular room approximately {z['w']:.1f} × {z['d']:.1f} m")
    if z.get("clear_height_m"):
        out.append(f"clear height {z['clear_height_m']:.2f} m")
    if z.get("windows"):
        out.append(f"{z['windows']} external window wall(s)" + (f" on the {z['window_wall']}" if z.get("window_wall") else ""))
    else:
        out.append("internal room with borrowed light or artificial light only")
    if z.get("adjacency"):
        out.append("adjacent to " + ", ".join(z["adjacency"][:4]))
    out.append("walls, doors and openings exactly as drawn — do not add, remove or move any wall")
    return out


def _camera_for(z: dict[str, Any], style: dict[str, Any], template: dict[str, Any]) -> dict[str, Any]:
    cam = dict(style.get("camera", {}))
    ztype = z["type"]
    if ztype in ("workstation", "studio", "circulation"):
        cam["height_m"] = 1.5
        cam["lens"] = cam.get("lens", "20mm")
    elif ztype in ("washroom", "phone_booth"):
        cam["height_m"] = 1.5
        cam["lens"] = "18mm"
    elif ztype in ("boardroom", "md_cabin", "reception"):
        cam["height_m"] = 1.3
    else:
        cam["height_m"] = 1.35
    cam["direction"] = template["dir"]
    cam["aspect"] = "16:9"
    return cam


def build(project, concept: dict[str, Any], analysis: dict[str, Any], *,
          shots_per_zone: int = 2, max_shots: int = 60,
          only_zones: list[str] | None = None, report: Report | None = None) -> dict[str, Any]:
    report = report or Report(scope="Render plan")
    style = styles.get_style(concept.get("style_key") or project.style_key)
    intents = {a["zone_id"]: a for a in concept.get("area_intents", [])}
    zones = analysis.get("zones", [])

    if not zones:
        report.err("RENDER_NO_ZONES", "No zones to render.", "Run `dk areas` first.")
        return {"shots": [], "metrics": {}}

    only = set(only_zones or [])
    selected: list[dict[str, Any]] = []
    for z in zones:
        if only and z["zone_id"] not in only:
            continue
        templates = SHOT_TEMPLATES.get(z["type"], DEFAULT_TEMPLATE)
        for t in templates[:max(1, shots_per_zone)]:
            selected.append({"zone": z, "template": t})

    # Presentation order, then priority, then area (largest first)
    def order(item: dict[str, Any]) -> tuple[int, int, float]:
        z = item["zone"]
        t = item["template"]
        try:
            ti = PRESENTATION_ORDER.index(z["type"])
        except ValueError:
            ti = len(PRESENTATION_ORDER)
        return (ti, t["priority"], -z["area_m2"])

    selected.sort(key=order)
    if max_shots and len(selected) > max_shots:
        report.warn(
            "RENDER_TRUNCATED",
            f"Shot list trimmed from {len(selected)} to {max_shots}.",
            "Raise --max-shots or render priority-1 shots first.",
        )
        selected = selected[:max_shots]

    shots: list[dict[str, Any]] = []
    for item in selected:
        z = item["zone"]
        t = item["template"]
        intent = intents.get(z["zone_id"], {})
        camera = _camera_for(z, style, t)
        geometry = _geometry_for(z, project.plan)
        materials = intent.get("materials") or styles.material_lines(style["key"])
        furniture = intent.get("furniture") or []
        props = intent.get("props") or []
        people = intent.get("people") or "a few people mid-task at natural distance"
        light = _light_for(z["type"], style)
        title = f"{z['name']} — {t['title']}"
        prompt = photoreal.build_prompt(
            space=f"{z['name']} ({z['type'].replace('_', ' ')}) in a {style['name'].lower()} corporate office",
            style_name=style["name"],
            style_anchors=styles.prompt_anchors(style["key"]),
            geometry=geometry,
            materials=materials,
            light=light,
            furniture=furniture,
            people=people,
            camera=camera,
            props=props,
            aspect="16:9",
        )
        negatives = photoreal.negative_prompt(style["key"])
        acceptance = [
            "Geometry matches the 2D drawing: same walls, doors, openings and room proportions.",
            "Materials match the concept palette and the BOQ specification.",
            "Scale is believable: furniture and people at real-world dimensions.",
            "Lighting is physically plausible with contact shadows and balanced window exposure.",
            "No cartoon, block, balloon, toy or low-poly artefacts anywhere in the frame.",
            "Scope matches the BOQ: nothing shown that is excluded or by-client.",
        ]
        shot = {
            "shot_id": f"{z['zone_id']}-{t['shot'].upper()}",
            "zone_id": z["zone_id"],
            "zone_name": z["name"],
            "space_type": z["type"],
            "shot_type": t["shot"],
            "title": title,
            "priority": t["priority"],
            "camera": camera,
            "light": light,
            "people": people,
            "materials": materials,
            "furniture": furniture,
            "props": props,
            "geometry": geometry,
            "prompt": prompt,
            "negative_prompt": negatives,
            "acceptance": acceptance,
            "boq_refs": intent.get("boq_refs", []),
            "evidence": f"areas.csv:{z['zone_id']}" + (f"; plan.json:{z['zone_id']}" if project.plan else ""),
            "status": "planned",
            "image": None,
        }
        banned = photoreal.audit_prompt(prompt)
        if banned:
            report.err(
                "RENDER_BANNED_TOKEN",
                f"{shot['shot_id']} prompt contains non-photoreal language: {', '.join(banned)}.",
                "Remove the token and rebuild the prompt.",
                zone=z["zone_id"],
            )
        shots.append(shot)

    metrics = {
        "shots": len(shots),
        "zones_covered": len({s["zone_id"] for s in shots}),
        "priority_1": sum(1 for s in shots if s["priority"] == 1),
        "priority_2": sum(1 for s in shots if s["priority"] == 2),
        "prompt_chars_avg": round(sum(len(s["prompt"]) for s in shots) / max(1, len(shots))),
    }
    report.metrics.update(metrics)

    covered = {s["zone_id"] for s in shots}
    missing = [z for z in zones if z["zone_id"] not in covered]
    if missing:
        report.warn(
            "RENDER_COVERAGE",
            f"{len(missing)} zones have no shot: {', '.join(z['zone_id'] for z in missing[:8])}.",
            "Add shots, or document why a zone is not presented.",
        )
    else:
        report.ok("RENDER_COVERAGE", f"All {len(zones)} zones have at least one shot.")

    return {
        "version": "1.0",
        "project": project.project_name,
        "client": project.client_name,
        "style_key": style["key"],
        "style_name": style["name"],
        "aspect_ratio": "16:9",
        "shots": shots,
        "metrics": metrics,
    }


def write_prompt_pack(plan: dict[str, Any], project) -> dict[str, Path]:
    """Write per-shot prompt files, a readable pack and a provider job file."""
    paths: dict[str, Path] = {}
    pdir = io.ensure_dir(project.prompts_dir)
    md = ["# Render prompt pack", "", f"**Project:** {project.project_name}", "",
          f"**Style:** {plan.get('style_name', '')}", "",
          "> Copy a prompt into your image renderer. Keep the negative prompt intact: it is what stops the image looking like a 3D render.", ""]
    jobs: list[dict[str, Any]] = []
    for s in plan.get("shots", []):
        fname = f"{s['shot_id']}.txt"
        body = (
            f"TITLE: {s['title']}\n"
            f"ZONE: {s['zone_id']} — {s['zone_name']} ({s['space_type']})\n"
            f"SHOT: {s['shot_type']} · priority {s['priority']}\n"
            f"CAMERA: {s['camera'].get('lens')} at {s['camera'].get('height_m')} m, {s['camera'].get('direction')}\n"
            f"ASPECT: 16:9\n\n"
            f"POSITIVE PROMPT:\n{s['prompt']}\n\n"
            f"NEGATIVE PROMPT:\n{s['negative_prompt']}\n\n"
            f"ACCEPTANCE:\n" + "\n".join(f"- {a}" for a in s["acceptance"]) + "\n"
        )
        p = io.write_text(pdir / fname, body)
        paths[s["shot_id"]] = p
        md += [f"## {s['shot_id']} · {s['title']}", "",
               f"*Zone {s['zone_id']} — {s['zone_name']} · {s['shot_type']} · priority {s['priority']}*", "",
               f"**Camera:** {s['camera'].get('lens')} at {s['camera'].get('height_m')} m — {s['camera'].get('direction')}", "",
               "**Positive**", "", "```text", s["prompt"], "```", "",
               "**Negative**", "", "```text", s["negative_prompt"], "```", ""]
        jobs.append({
            "shot_id": s["shot_id"],
            "zone_id": s["zone_id"],
            "title": s["title"],
            "prompt": s["prompt"],
            "negative_prompt": s["negative_prompt"],
            "aspect_ratio": "16:9",
            "out": f"renders/images/{s['shot_id']}.png",
            "status": "queued",
        })
    paths["pack_md"] = io.write_text(project.renders_dir / "render_prompts.md", "\n".join(md) + "\n")
    paths["jobs"] = io.write_text(project.renders_dir / "render_jobs.jsonl", "\n".join(json.dumps(j) for j in jobs) + "\n")
    return paths
