"""2D plan output: a clean, dimensioned SVG sheet from plan.json.

This is the drawing that closes the loop with the client's 2D input.  It shows
what Designkro understood: every zone, its area, its seats, its doors and
windows, and the overall dimensions.  If the agent mis-read the drawing, this
sheet is where the client will catch it — which is exactly the point.
"""

from __future__ import annotations

import html
import math
from typing import Any

from . import io_utils as io

TYPE_COLORS = {
    "reception": "#C8A96A",
    "waiting": "#D8C9A8",
    "workstation": "#8FA3AD",
    "studio": "#7E8F6E",
    "meeting": "#A9683F",
    "boardroom": "#5A3A28",
    "training": "#B8892F",
    "md_cabin": "#3E6B6B",
    "cabin": "#6B8A8A",
    "pantry": "#C2703D",
    "washroom": "#9AA7B0",
    "breakout": "#7E8F6E",
    "focus": "#8FA3AD",
    "phone_booth": "#A7A199",
    "wellness": "#A8BFA9",
    "circulation": "#D9D4CB",
    "server": "#6E6E6E",
    "store": "#B0A99F",
    "terrace": "#9DB08A",
}

DEFAULT_COLOR = "#C9C3B8"


def auto_plan(project, analysis: dict[str, Any]) -> dict[str, Any]:
    """Build a plausible plan when no plan.json exists.  Clearly labelled."""
    zones = analysis.get("zones", [])
    total = sum(z["area_m2"] for z in zones) or project.gross_area_m2 or 1000.0
    shell_w = math.sqrt(total * 1.55)
    shell_d = total / shell_w
    if shell_w < 12:
        shell_w, shell_d = 30, total / 30
    corridor_h = 1.8
    north_d = (shell_d - corridor_h) / 2
    rooms: list[dict[str, Any]] = []

    def pack(items: list[dict[str, Any]], x0: float, y0: float, width: float, depth: float) -> None:
        row_y = y0
        row_h = 0.0
        x = x0
        for z in items:
            a = max(z["area_m2"], 4.0)
            w = max(2.6, min(width, math.sqrt(a * 1.5)))
            if x + w > x0 + width + 1e-6:
                row_y += row_h + 0.0
                row_h = 0.0
                x = x0
            d = max(2.4, a / w)
            if row_y + d > y0 + depth + 1e-6:
                d = max(1.5, y0 + depth - row_y)
            rooms.append(
                {
                    "zone_id": z["zone_id"],
                    "name": z["name"],
                    "type": z["type"],
                    "area_m2": z["area_m2"],
                    "capacity": z["capacity"],
                    "polygon": [[round(x, 2), round(row_y, 2)], [round(x + w, 2), round(row_y, 2)],
                                [round(x + w, 2), round(row_y + d, 2)], [round(x, 2), round(row_y + d, 2)]],
                    "doors": ["S" if row_y > y0 + depth / 2 else "N"],
                    "windows": [],
                    "confidence": "schematic",
                    "source_ref": "auto",
                }
            )
            row_h = max(row_h, d)
            x += w

    order = {t: i for i, t in enumerate(["reception", "waiting", "workstation", "studio", "meeting", "boardroom", "training", "md_cabin", "cabin", "pantry", "breakout", "focus", "washroom", "server", "store", "circulation", "wellness", "phone_booth", "terrace"])}
    north = sorted([z for z in zones if order.get(z["type"], 99) < 8], key=lambda z: -z["area_m2"])
    south = sorted([z for z in zones if order.get(z["type"], 99) >= 8], key=lambda z: -z["area_m2"])
    pack(north, 0.0, corridor_h + 1.8, shell_w, north_d - 1.8)
    pack(south, 0.0, 0.0, shell_w, north_d)

    return {
        "units": "m",
        "shell": {"w": round(shell_w, 2), "d": round(shell_d, 2), "polygon": [[0, 0], [shell_w, 0], [shell_w, shell_d], [0, shell_d]]},
        "corridor": {"y": round(corridor_h, 2), "h": round(1.8, 2)},
        "north_angle_deg": 0,
        "note": "Schematic massing generated from the area schedule — not a measured drawing. Replace with plan.json traced from the 2D drawing.",
        "rooms": rooms,
    }


def ensure_plan(project, analysis: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    if project.plan and project.plan.get("rooms"):
        return project.plan, True
    return auto_plan(project, analysis), False


def _fmt(v: float) -> str:
    return f"{v:.1f}".rstrip("0").rstrip(".")


def render_svg(plan: dict[str, Any], project, analysis: dict[str, Any], out_path: str) -> str:
    shell = plan.get("shell", {})
    W = float(shell.get("w") or 40)
    D = float(shell.get("d") or 25)
    pad_l, pad_r, pad_t, pad_b = 90, 240, 70, 120
    view_w = 1400
    scale = min((view_w - pad_l - pad_r) / max(W, 1), (900 - pad_t - pad_b) / max(D, 1))
    draw_w, draw_h = W * scale, D * scale
    H = int(max(900, draw_h + pad_t + pad_b + 60))

    def X(x: float) -> float:
        return pad_l + x * scale

    def Y(y: float) -> float:
        return pad_t + (D - y) * scale

    parts: list[str] = []
    parts.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{view_w}" height="{H}" viewBox="0 0 {view_w} {H}" font-family="Arial, Helvetica, sans-serif">')
    parts.append(f'<rect width="{view_w}" height="{H}" fill="#FBFAF7"/>')
    parts.append(f'<rect x="0.5" y="0.5" width="{view_w-1}" height="{H-1}" fill="none" stroke="#222" stroke-width="1.5"/>')

    # grid
    for gx in range(0, int(W) + 1, 3):
        parts.append(f'<line x1="{X(gx):.1f}" y1="{pad_t}" x2="{X(gx):.1f}" y2="{pad_t+draw_h:.1f}" stroke="#E4E0D8" stroke-width="0.6"/>')
    for gy in range(0, int(D) + 1, 3):
        parts.append(f'<line x1="{pad_l}" y1="{Y(gy):.1f}" x2="{pad_l+draw_w:.1f}" y2="{Y(gy):.1f}" stroke="#E4E0D8" stroke-width="0.6"/>')

    # shell
    shell_poly = shell.get("polygon") or [[0, 0], [W, 0], [W, D], [0, D]]
    pts = " ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in shell_poly)
    parts.append(f'<polygon points="{pts}" fill="#FFFFFF" stroke="#111" stroke-width="{max(2.0, 0.28*scale):.1f}" stroke-linejoin="miter"/>')

    # corridor
    corr = plan.get("corridor")
    if corr:
        parts.append(f'<rect x="{X(0):.1f}" y="{Y(corr["y"]+corr["h"]):.1f}" width="{draw_w:.1f}" height="{corr["h"]*scale:.1f}" fill="#F1EDE5" stroke="#B9B2A6" stroke-width="0.8" stroke-dasharray="4 3"/>')

    # rooms
    for r in plan.get("rooms", []):
        poly = r.get("polygon") or []
        if len(poly) < 3:
            continue
        pts = " ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in poly)
        color = TYPE_COLORS.get(r.get("type", ""), DEFAULT_COLOR)
        parts.append(f'<polygon points="{pts}" fill="{color}" fill-opacity="0.20" stroke="#2A2A2A" stroke-width="1.6"/>')
        xs = [p[0] for p in poly]
        ys = [p[1] for p in poly]
        cx = X(sum(xs) / len(xs))
        cy = Y(sum(ys) / len(ys))
        name = html.escape(str(r.get("name") or r.get("zone_id") or ""))
        area = r.get("area_m2")
        cap = r.get("capacity")
        label = f"{r.get('zone_id','')} · {name}"
        parts.append(f'<text x="{cx:.1f}" y="{cy-4:.1f}" text-anchor="middle" font-size="{max(7.5, min(12, 0.28*scale)):.1f}" font-weight="700" fill="#1B1B1B">{html.escape(label)}</text>')
        sub = []
        if area:
            sub.append(f"{float(area):,.1f} m²")
        if cap:
            sub.append(f"{int(cap)} seats")
        if r.get("confidence") == "schematic":
            sub.append("schematic")
        if sub:
            parts.append(f'<text x="{cx:.1f}" y="{cy+10:.1f}" text-anchor="middle" font-size="{max(6.5, min(9.5, 0.2*scale)):.1f}" fill="#4A4A4A">{html.escape(" · ".join(sub))}</text>')
        # doors
        for d in r.get("doors", []):
            dx, dy = _door_point(poly, str(d))
            parts.append(f'<circle cx="{X(dx):.1f}" cy="{Y(dy):.1f}" r="{max(2.0, 0.12*scale):.1f}" fill="#C8A96A" stroke="#1B1B1B" stroke-width="0.8"/>')
        # windows
        for w in r.get("windows", []):
            wx1, wy1, wx2, wy2 = _window_segment(poly, str(w))
            parts.append(f'<line x1="{X(wx1):.1f}" y1="{Y(wy1):.1f}" x2="{X(wx2):.1f}" y2="{Y(wy2):.1f}" stroke="#2F6F8F" stroke-width="{max(2.0, 0.16*scale):.1f}"/>')

    # dimensions
    dim_y = pad_t + draw_h + 34
    parts.append(f'<line x1="{X(0):.1f}" y1="{dim_y:.1f}" x2="{X(W):.1f}" y2="{dim_y:.1f}" stroke="#333" stroke-width="0.8" marker-start="url(#arrow)" marker-end="url(#arrow)"/>')
    parts.append(f'<text x="{X(W/2):.1f}" y="{dim_y-6:.1f}" text-anchor="middle" font-size="10" fill="#333">{_fmt(W)} m</text>')
    dim_x = pad_l - 34
    parts.append(f'<line x1="{dim_x:.1f}" y1="{Y(0):.1f}" x2="{dim_x:.1f}" y2="{Y(D):.1f}" stroke="#333" stroke-width="0.8" marker-start="url(#arrow)" marker-end="url(#arrow)"/>')
    parts.append(f'<text x="{dim_x-6:.1f}" y="{Y(D/2):.1f}" text-anchor="middle" font-size="10" fill="#333" transform="rotate(-90 {dim_x-6:.1f} {Y(D/2):.1f})">{_fmt(D)} m</text>')

    # north arrow
    nx, ny = view_w - 120, 60
    parts.append(f'<g transform="translate({nx},{ny})"><polygon points="0,-28 8,10 0,4 -8,10" fill="#1B1B1B"/><text x="0" y="26" text-anchor="middle" font-size="11" font-weight="700" fill="#1B1B1B">N</text></g>')

    # scale bar
    sx, sy = pad_l, H - 58
    bar = 5 * scale
    parts.append(f'<rect x="{sx:.1f}" y="{sy:.1f}" width="{bar:.1f}" height="6" fill="#1B1B1B"/>')
    parts.append(f'<rect x="{sx+bar/2:.1f}" y="{sy:.1f}" width="{bar/2:.1f}" height="6" fill="#FFFFFF" stroke="#1B1B1B" stroke-width="0.6"/>')
    parts.append(f'<text x="{sx:.1f}" y="{sy-6:.1f}" font-size="9" fill="#333">0</text><text x="{sx+bar:.1f}" y="{sy-6:.1f}" font-size="9" fill="#333" text-anchor="end">5 m</text>')

    # title block
    tb_w, tb_h = 420, 150
    tx, ty = view_w - tb_w - 20, H - tb_h - 20
    parts.append(f'<rect x="{tx}" y="{ty}" width="{tb_w}" height="{tb_h}" fill="#FFFFFF" stroke="#222" stroke-width="1"/>')
    lines = [
        ("PROJECT", project.project_name),
        ("CLIENT", project.client_name),
        ("DRAWING", "Area plan — design intent"),
        ("SCALE", f"1:{max(1, round(1000/scale))} @ A3"),
        ("STATUS", plan.get("note", "Traced from 2D drawing")[:70]),
    ]
    for i, (k, v) in enumerate(lines):
        yy = ty + 22 + i * 25
        parts.append(f'<text x="{tx+14}" y="{yy}" font-size="8.5" letter-spacing="1.2" fill="#8A857C">{html.escape(k)}</text>')
        parts.append(f'<text x="{tx+110}" y="{yy}" font-size="10.5" fill="#1B1B1B">{html.escape(str(v))}</text>')

    # legend
    lx, ly = pad_l, pad_t + draw_h + 60
    parts.append(f'<text x="{lx}" y="{ly}" font-size="8.5" letter-spacing="1.2" fill="#8A857C">LEGEND</text>')
    used: dict[str, str] = {}
    for r in plan.get("rooms", []):
        t = r.get("type", "")
        if t and t not in used:
            used[t] = TYPE_COLORS.get(t, DEFAULT_COLOR)
    xx = lx + 60
    for t, c in list(used.items())[:12]:
        parts.append(f'<rect x="{xx}" y="{ly-8}" width="10" height="10" fill="{c}" fill-opacity="0.55" stroke="#333" stroke-width="0.5"/>')
        parts.append(f'<text x="{xx+14}" y="{ly+1}" font-size="9" fill="#333">{html.escape(t.replace("_"," "))}</text>')
        xx += 14 + 6 * len(t) + 16
    parts.append(f'<text x="{lx}" y="{ly+22}" font-size="8.5" fill="#8A857C">Blue line = external window wall · Gold dot = door · Dashed = circulation</text>')

    parts.append(f'<defs><marker id="arrow" markerWidth="6" markerHeight="6" refX="3" refY="3" orient="auto"><path d="M0,0 L6,3 L0,6 z" fill="#333"/></marker></defs>')
    parts.append("</svg>")
    io.write_text(out_path, "\n".join(parts))
    return str(out_path)


def _door_point(poly: list[list[float]], side: str) -> tuple[float, float]:
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    side = side.upper()
    if side.startswith("N"):
        return ((x0 + x1) / 2, y1)
    if side.startswith("S"):
        return ((x0 + x1) / 2, y0)
    if side.startswith("E"):
        return (x1, (y0 + y1) / 2)
    if side.startswith("W"):
        return (x0, (y0 + y1) / 2)
    return ((x0 + x1) / 2, (y0 + y1) / 2)


def _window_segment(poly: list[list[float]], side: str) -> tuple[float, float, float, float]:
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    side = side.upper()
    if side.startswith("N"):
        return x0, y1, x1, y1
    if side.startswith("S"):
        return x0, y0, x1, y0
    if side.startswith("E"):
        return x1, y0, x1, y1
    if side.startswith("W"):
        return x0, y0, x0, y1
    return x0, y0, x1, y0
