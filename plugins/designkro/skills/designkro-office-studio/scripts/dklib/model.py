"""Build the machine-readable 3D model used by the web viewer and SketchUp.

One model, two outputs: a browser preview the client can open with no software,
and a Ruby script that builds the same massing inside SketchUp.  The model is
deliberately a *massing + furniture* model, not a construction model: it exists
to communicate space, light and intent.
"""

from __future__ import annotations

import math
from typing import Any

from . import io_utils as io
from .plan_svg import ensure_plan

# kind: (w, d, h, colour, roughness, metalness)
FURNITURE: dict[str, tuple[float, float, float, str, float, float]] = {
    "desk": (1.40, 0.70, 0.74, "#B08A5E", 0.55, 0.0),
    "sitstand_desk": (1.40, 0.70, 1.05, "#C9B79C", 0.5, 0.1),
    "chair": (0.55, 0.55, 0.90, "#3A3D40", 0.8, 0.0),
    "exec_chair": (0.68, 0.68, 1.15, "#2A211B", 0.55, 0.0),
    "meeting_table": (2.40, 1.20, 0.75, "#8A5A34", 0.45, 0.0),
    "boardroom_table": (4.80, 1.60, 0.76, "#5A3A28", 0.4, 0.0),
    "round_table": (1.10, 1.10, 0.74, "#8A5A34", 0.5, 0.0),
    "sofa": (1.90, 0.85, 0.80, "#6E6A5E", 0.9, 0.0),
    "lounge_chair": (0.80, 0.80, 0.80, "#7A6A55", 0.9, 0.0),
    "counter": (3.00, 0.65, 0.95, "#D8D2C6", 0.35, 0.05),
    "stool": (0.40, 0.40, 0.65, "#2E2E2E", 0.7, 0.1),
    "planter": (0.55, 0.55, 0.65, "#6E7F5E", 0.95, 0.0),
    "screen": (1.40, 0.06, 1.30, "#8E9A86", 0.9, 0.0),
    "locker": (0.40, 0.50, 1.80, "#8C9296", 0.5, 0.3),
    "booth": (1.20, 1.20, 2.20, "#3E4A44", 0.8, 0.0),
    "bed": (0.90, 2.00, 0.60, "#B9B2A4", 0.95, 0.0),
    "credenza": (1.60, 0.45, 0.70, "#6B4A32", 0.5, 0.0),
    "whiteboard": (1.80, 0.05, 1.00, "#EDEDE8", 0.3, 0.0),
    "reception_desk": (3.00, 0.80, 1.10, "#7A5230", 0.45, 0.0),
    "table": (1.80, 0.90, 0.74, "#A98457", 0.55, 0.0),
    "rack": (0.60, 1.20, 2.00, "#4A4E52", 0.5, 0.4),
    "shelf": (1.00, 0.40, 2.00, "#8C7A66", 0.7, 0.0),
    "vanity": (1.80, 0.55, 0.85, "#CFC9BE", 0.3, 0.0),
    "wc": (0.40, 0.70, 0.45, "#E8E6E0", 0.25, 0.0),
    "sun_seat": (1.20, 0.60, 0.45, "#9A8F7E", 0.9, 0.0),
}

TYPE_FURNITURE: dict[str, list[str]] = {
    "reception": ["reception_desk", "sofa", "lounge_chair", "planter", "table"],
    "waiting": ["sofa", "lounge_chair", "table", "planter"],
    "workstation": ["desk", "chair", "screen", "planter"],
    "studio": ["table", "chair", "shelf", "whiteboard", "planter"],
    "meeting": ["meeting_table", "chair", "credenza", "whiteboard"],
    "boardroom": ["boardroom_table", "exec_chair", "credenza"],
    "training": ["table", "chair", "whiteboard"],
    "md_cabin": ["desk", "exec_chair", "lounge_chair", "table", "credenza", "shelf"],
    "cabin": ["desk", "chair", "chair", "credenza"],
    "pantry": ["counter", "table", "stool", "planter"],
    "washroom": ["vanity", "wc", "wc", "wc"],
    "breakout": ["sofa", "lounge_chair", "table", "planter"],
    "focus": ["desk", "chair", "shelf", "planter"],
    "phone_booth": ["booth"],
    "wellness": ["bed", "planter"],
    "server": ["rack", "rack", "rack"],
    "store": ["shelf", "shelf"],
    "circulation": ["planter", "sun_seat"],
    "terrace": ["sun_seat", "planter", "planter"],
}


def _bbox(poly: list[list[float]]) -> tuple[float, float, float, float]:
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    return min(xs), min(ys), max(xs), max(ys)


def _place(room: dict[str, Any], kinds: list[str]) -> list[dict[str, Any]]:
    poly = room.get("polygon") or []
    if len(poly) < 3:
        return []
    x0, y0, x1, y1 = _bbox(poly)
    w, d = x1 - x0, y1 - y0
    if w <= 0 or d <= 0:
        return []
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    out: list[dict[str, Any]] = []
    rtype = room.get("type")

    def add(kind: str, x: float, y: float, rot: float = 0.0, scale: float = 1.0) -> None:
        if kind not in FURNITURE:
            return
        out.append({
            "zone_id": room["zone_id"], "kind": kind,
            "x": round(x, 2), "y": round(y, 2), "rot": round(rot, 3),
            "scale": scale,
            "w": FURNITURE[kind][0], "d": FURNITURE[kind][1], "h": FURNITURE[kind][2],
        })

    if rtype in ("workstation", "studio", "focus"):
        cols = max(2, int(w // 1.8))
        rows = max(1, int(d // 1.9))
        cols = min(cols, 8)
        rows = min(rows, 6)
        for i in range(cols):
            for j in range(rows):
                x = x0 + (i + 0.5) * (w / cols)
                y = y0 + (j + 0.5) * (d / rows)
                if rtype == "studio":
                    add("table", x, y, 0)
                else:
                    add("desk", x, y, 0)
                    add("chair", x, y - 0.75, 0)
                if (i + j) % 5 == 0:
                    add("screen", x, y + 0.38, 0)
        if w > 4 and d > 4:
            add("planter", x0 + 0.6, y0 + 0.6)
    elif rtype in ("meeting", "training", "boardroom"):
        kind = "boardroom_table" if rtype == "boardroom" else "meeting_table"
        tw, td = FURNITURE[kind][0], FURNITURE[kind][1]
        if tw > w - 1.2:
            tw = max(1.6, w - 1.2)
        if td > d - 1.2:
            td = max(0.9, d - 1.2)
        add(kind, cx, cy, 0, scale=1.0)
        # scale table to fit
        out[-1]["w"] = round(tw, 2)
        out[-1]["d"] = round(td, 2)
        n_side = max(2, min(6, int(tw // 0.75)))
        for k in range(n_side):
            x = cx - tw / 2 + (k + 0.5) * (tw / n_side)
            add("chair", x, cy - td / 2 - 0.45, 0)
            add("chair", x, cy + td / 2 + 0.45, math.pi)
        if rtype == "boardroom":
            add("credenza", cx, y1 - 0.45, 0)
        else:
            add("whiteboard", x0 + 0.15, cy, math.pi / 2)
    elif rtype in ("pantry",):
        add("counter", cx, y0 + 0.55, 0)
        add("counter", x1 - 0.55, cy, math.pi / 2)
        cols = max(1, int((w - 1.5) // 1.6))
        for i in range(cols):
            add("table", x0 + 1.0 + i * 1.6, cy + 0.6, 0)
            add("stool", x0 + 1.0 + i * 1.6 - 0.55, cy + 0.6, 0)
        add("planter", x1 - 0.6, y1 - 0.6)
    elif rtype in ("reception", "waiting"):
        add("reception_desk" if rtype == "reception" else "table", cx, y0 + 1.0, 0)
        add("sofa", cx - 0.8, cy + 1.0, 0)
        add("lounge_chair", cx + 1.3, cy + 1.0, -0.4)
        add("table", cx + 0.2, cy + 1.0, 0)
        add("planter", x1 - 0.6, y1 - 0.6)
    elif rtype in ("md_cabin", "cabin"):
        add("desk", cx - 0.4, cy - 0.4, 0)
        add("exec_chair" if rtype == "md_cabin" else "chair", cx - 0.4, cy - 1.15, 0)
        add("chair", cx - 1.3, cy + 0.35, math.pi / 2)
        add("chair", cx + 0.5, cy + 0.35, -math.pi / 2)
        add("credenza", cx, y1 - 0.4, 0)
        if rtype == "md_cabin":
            add("lounge_chair", cx + 1.6, cy + 1.0, -0.5)
            add("lounge_chair", cx + 2.3, cy + 0.4, -0.2)
            add("round_table", cx + 1.9, cy + 0.6, 0)
            add("shelf", x0 + 0.3, cy, math.pi / 2)
        add("planter", x1 - 0.6, y1 - 0.6)
    elif rtype == "washroom":
        add("vanity", cx, y0 + 0.4, 0)
        n = max(1, int((w - 1) // 1.0))
        for i in range(n):
            add("wc", x0 + 0.7 + i * 1.0, y1 - 0.5, math.pi)
    elif rtype in ("breakout", "terrace"):
        add("sofa", cx, cy - 0.6, 0)
        add("lounge_chair", cx - 1.4, cy + 0.5, 0.5)
        add("lounge_chair", cx + 1.4, cy + 0.5, -0.5)
        add("table", cx, cy + 0.4, 0)
        add("planter", x0 + 0.5, y1 - 0.5)
    elif rtype == "phone_booth":
        add("booth", cx, cy, 0)
    elif rtype == "wellness":
        add("bed", cx, cy, 0)
        add("planter", x1 - 0.5, y1 - 0.5)
    elif rtype in ("server",):
        n = max(1, int(w // 1.0))
        for i in range(n):
            add("rack", x0 + 0.6 + i * 1.0, cy, 0)
    elif rtype == "store":
        add("shelf", cx, y0 + 0.35, 0)
        add("shelf", cx, y1 - 0.35, 0)
    elif rtype == "circulation":
        if w > 6:
            add("planter", cx, cy, 0)
    return out


def build_model(project, analysis: dict[str, Any], concept: dict[str, Any]) -> dict[str, Any]:
    plan, traced = ensure_plan(project, analysis)
    shell = plan.get("shell", {})
    rooms: list[dict[str, Any]] = []
    furniture: list[dict[str, Any]] = []
    intents = {a["zone_id"]: a for a in concept.get("area_intents", [])}
    for r in plan.get("rooms", []):
        zid = r.get("zone_id")
        it = intents.get(zid, {})
        room = {
            "zone_id": zid,
            "name": r.get("name", ""),
            "type": r.get("type", ""),
            "polygon": [[float(x), float(y)] for x, y in (r.get("polygon") or [])],
            "area_m2": float(r.get("area_m2") or 0),
            "capacity": int(r.get("capacity") or 0),
            "height": float(r.get("height") or 3.2),
            "windows": r.get("windows", []),
            "doors": r.get("doors", []),
            "boq_refs": it.get("boq_refs", []),
            "intent": it.get("intent", ""),
        }
        if len(room["polygon"]) < 3:
            continue
        rooms.append(room)
        kinds = TYPE_FURNITURE.get(room["type"], [])
        furniture.extend(_place(room, kinds))

    W = float(shell.get("w") or 40)
    D = float(shell.get("d") or 25)
    return {
        "version": "1.0",
        "units": "m",
        "project": project.project_name,
        "client": project.client_name,
        "traced": traced,
        "note": plan.get("note", "Traced from the 2D drawing."),
        "shell": {"w": W, "d": D, "height": 3.2, "polygon": shell.get("polygon") or [[0, 0], [W, 0], [W, D], [0, D]]},
        "rooms": rooms,
        "furniture": furniture,
        "camera": {"start": [W * 0.5, D * 1.6, D * 1.9], "target": [W * 0.5, 0, D * 0.5]},
    }


def write_model(project, analysis: dict[str, Any], concept: dict[str, Any], path: str | None = None) -> str:
    model = build_model(project, analysis, concept)
    p = path or str(project.root / "plan" / "model.json")
    io.write_json(p, model)
    return p
