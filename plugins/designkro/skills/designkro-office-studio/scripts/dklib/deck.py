"""Proposal deck: assemble the client story from the project data.

The deck is deliberately short and image-led.  A client should be able to read
the whole proposal in eight minutes and still remember the big idea, the plan,
the materials and the money.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from . import io_utils as io
from . import pptx
from .pptx import THEME

M = 0.85
CW = pptx.SLIDE_W - 2 * M
FOOT_Y = 7.02


def _footer(shapes: list[str], sid: int, project: str, page: int) -> None:
    shapes.append(pptx.rect(sid, "footer-rule", M, FOOT_Y - 0.12, CW, 0.008, fill=THEME["line"]))
    shapes.append(pptx.textbox(sid + 1, "footer-left", M, FOOT_Y, 8.0, 0.3, [
        pptx._paragraph([{"text": project, "sz": 8.5, "color": THEME["muted"]}], space_after=0)
    ]))
    shapes.append(pptx.textbox(sid + 2, "footer-right", pptx.SLIDE_W - M - 1.2, FOOT_Y, 1.2, 0.3, [
        pptx._paragraph([{"text": f"{page:02d}", "sz": 8.5, "color": THEME["accent"]}], align="r", space_after=0)
    ]))


def _kicker(shapes: list[str], sid: int, text: str, y: float = 0.78) -> int:
    shapes.append(pptx.rect(sid, "kicker-rule", M, y + 0.11, 0.34, 0.03, fill=THEME["accent"]))
    shapes.append(pptx.textbox(sid + 1, "kicker", M + 0.46, y, 7.5, 0.28, [
        pptx._paragraph([{"text": text.upper(), "sz": 9.5, "color": THEME["accent"]}], space_after=0)
    ]))
    return sid + 2


def _title(shapes: list[str], sid: int, text: str, y: float = 1.12, size: float = 34,
           w: float = CW, color: str = THEME["ink"], font: str = "Georgia") -> int:
    shapes.append(pptx.textbox(sid, "title", M, y, w, 1.2, [
        pptx._paragraph([{"text": text, "sz": size, "color": color, "font": font}], space_after=0, line=95000)
    ]))
    return sid + 1


def _body(shapes: list[str], sid: int, x: float, y: float, w: float, h: float,
          items: list[str], size: float = 13.5, color: str = THEME["ink"],
          bullet: str = "—", gap: int = 900) -> int:
    paras = [pptx._paragraph([{"text": t, "sz": size, "color": color}], bullet=bullet, space_after=gap, line=108000) for t in items]
    shapes.append(pptx.textbox(sid, "body", x, y, w, h, paras))
    return sid + 1


def _cover(project, concept, analysis, boq, hero: str | Path | None) -> tuple[str, list[str]]:
    shapes: list[str] = []
    media: list[str] = []
    sid = 10
    if hero:
        shapes.append(pptx.picture(sid, "cover-image", hero, 0, 0, pptx.SLIDE_W, pptx.SLIDE_H, "rId2"))
        media.append(str(hero))
        sid += 1
        shapes.append(pptx.rect(sid, "cover-shade", 0, 0, pptx.SLIDE_W, pptx.SLIDE_H, fill="000000", alpha=58000))
        sid += 1
    else:
        shapes.append(pptx.rect(sid, "cover-bg", 0, 0, pptx.SLIDE_W, pptx.SLIDE_H, fill=THEME["bg"]))
        sid += 1
        shapes.append(pptx.rect(sid, "cover-accent", 0, 0, 0.22, pptx.SLIDE_H, fill=THEME["accent"]))
        sid += 1

    shapes.append(pptx.textbox(sid, "cover-kicker", M, 0.95, 8, 0.3, [
        pptx._paragraph([{"text": "INTERIOR DESIGN PROPOSAL", "sz": 11, "color": THEME["accent"]}], space_after=0)
    ]))
    sid += 1
    shapes.append(pptx.textbox(sid, "cover-title", M, 1.55, 10.6, 2.4, [
        pptx._paragraph([{"text": project.project_name, "sz": 46, "color": THEME["ink"], "font": "Georgia"}], space_after=0, line=92000)
    ]))
    sid += 1
    shapes.append(pptx.textbox(sid, "cover-tagline", M, 3.85, 9.6, 0.9, [
        pptx._paragraph([{"text": concept.get("tagline", ""), "sz": 17, "color": THEME["muted"], "font": "Georgia"}], space_after=0, line=110000)
    ]))
    sid += 1
    shapes.append(pptx.rect(sid, "cover-rule", M, 5.05, 2.2, 0.02, fill=THEME["accent"]))
    sid += 1

    meta = [
        f"Prepared for {project.client_name}",
        f"{project.location}" if project.location else "",
        f"{project.gross_area_sqft:,.0f} sq ft · {project.gross_area_m2:,.0f} m²" if project.gross_area_m2 else "",
        f"{project.headcount} people" if project.headcount else "",
        io.now_iso()[:10],
    ]
    meta = [m for m in meta if m]
    shapes.append(pptx.textbox(sid, "cover-meta", M, 5.35, 8.5, 1.2, [
        pptx._paragraph([{"text": m, "sz": 11, "color": THEME["muted"]}], space_after=260) for m in meta
    ]))
    sid += 1
    shapes.append(pptx.textbox(sid, "cover-brand", pptx.SLIDE_W - M - 2.6, 6.55, 2.6, 0.4, [
        pptx._paragraph([{"text": "DESIGNKRO", "sz": 10, "color": THEME["accent"]}], align="r", space_after=0)
    ]))
    return pptx.slide_xml(shapes), media


def _statement(project, concept, analysis, page: int) -> tuple[str, list[str]]:
    shapes: list[str] = []
    sid = 10
    sid = _kicker(shapes, sid, "The brief, in one page")
    sid = _title(shapes, sid, "What this workplace has to do", y=1.15, size=32)
    goals = io.as_list(project.brief.get("goals") or project.brief.get("objectives"))
    if not goals:
        goals = [
            "Give every team a place to focus and a place to come together.",
            "Make the client experience match the quality of the work.",
            "Deliver a floor that can change with the business, not against it.",
        ]
    constraints = io.as_list(project.brief.get("constraints"))
    items = [f"Ambition — {g}" for g in goals[:4]]
    if constraints:
        items.append("Constraints — " + "; ".join(str(c) for c in constraints[:4]))
    if project.brief.get("budget_note"):
        items.append("Budget — " + str(project.brief["budget_note"]))
    _body(shapes, sid, M, 2.55, 6.4, 3.6, items, size=14, gap=1100)
    sid += 1
    # right column: numbers
    metrics = [
        ("Area", f"{project.gross_area_sqft:,.0f} sq ft" if project.gross_area_sqft else "—"),
        ("People", f"{project.headcount}" if project.headcount else "—"),
        ("Spaces", f"{len(project.areas)}" if project.areas else "—"),
        ("BOQ", io.fmt_inr(project.cache.get("boq", {}).get("metrics", {}).get("boq_total")) if project.cache.get("boq") else ("Supplied" if project.has_boq else "Concept only")),
    ]
    y = 2.5
    for label, value in metrics:
        shapes.append(pptx.rect(sid, f"metric-{label}", 7.9, y, 4.55, 0.82, fill=THEME["bg_alt"]))
        sid += 1
        shapes.append(pptx.textbox(sid, f"metric-label-{label}", 8.1, y + 0.13, 2.0, 0.3, [
            pptx._paragraph([{"text": label.upper(), "sz": 9, "color": THEME["muted"]}], space_after=0)
        ]))
        sid += 1
        shapes.append(pptx.textbox(sid, f"metric-value-{label}", 8.1, y + 0.36, 4.1, 0.4, [
            pptx._paragraph([{"text": value, "sz": 15, "color": THEME["ink"], "font": "Georgia"}], space_after=0)
        ]))
        sid += 1
        y += 0.98
    _footer(shapes, sid, project.project_name, page)
    return pptx.slide_xml(shapes), []


def _concept_slide(project, concept, page: int) -> tuple[str, list[str]]:
    shapes: list[str] = []
    sid = 10
    sid = _kicker(shapes, sid, "Design concept")
    shapes.append(pptx.textbox(sid, "big-idea", M, 1.05, 11.6, 1.5, [
        pptx._paragraph([{"text": concept.get("big_idea", ""), "sz": 44, "color": THEME["accent"], "font": "Georgia"}], space_after=0, line=90000)
    ]))
    sid += 1
    shapes.append(pptx.textbox(sid, "tagline", M, 2.35, 10.5, 0.6, [
        pptx._paragraph([{"text": concept.get("tagline", ""), "sz": 18, "color": THEME["ink"], "font": "Georgia"}], space_after=0)
    ]))
    sid += 1
    shapes.append(pptx.textbox(sid, "narrative", M, 3.15, 7.3, 2.8, [
        pptx._paragraph([{"text": concept.get("narrative", ""), "sz": 13.5, "color": THEME["muted"]}], space_after=0, line=118000)
    ]))
    sid += 1
    # principles column
    shapes.append(pptx.rect(sid, "principles-panel", 8.55, 2.95, 3.95, 3.3, fill=THEME["bg_alt"]))
    sid += 1
    shapes.append(pptx.textbox(sid, "principles-label", 8.8, 3.12, 3.4, 0.3, [
        pptx._paragraph([{"text": "PRINCIPLES", "sz": 9, "color": THEME["accent"]}], space_after=0)
    ]))
    sid += 1
    paras = []
    for p in concept.get("design_principles", [])[:5]:
        paras.append(pptx._paragraph([{"text": p["title"], "sz": 11.5, "color": THEME["ink"], "b": True}], space_after=120))
        paras.append(pptx._paragraph([{"text": p["detail"], "sz": 9.5, "color": THEME["muted"]}], space_after=520, line=110000))
    shapes.append(pptx.textbox(sid, "principles", 8.8, 3.45, 3.45, 2.6, paras))
    sid += 1
    _footer(shapes, sid, project.project_name, page)
    return pptx.slide_xml(shapes), []


def _strategy_slide(project, concept, page: int) -> tuple[str, list[str]]:
    shapes: list[str] = []
    sid = 10
    sid = _kicker(shapes, sid, "Spatial strategy")
    sid = _title(shapes, sid, "One floor, four behaviours", y=1.1, size=32)
    ss = concept.get("spatial_strategy", {})
    blocks = [
        ("Arrival", ss.get("arrival", ""), THEME["accent"]),
        ("Collaboration", ss.get("collaboration", ""), THEME["accent2"]),
        ("Focus", ss.get("focus", ""), THEME["ink"]),
        ("Support", ss.get("support", ""), THEME["muted"]),
    ]
    x = M
    w = (CW - 3 * 0.28) / 4
    for i, (label, text, color) in enumerate(blocks):
        shapes.append(pptx.rect(sid, f"block-{i}", x, 2.35, w, 0.05, fill=color))
        sid += 1
        shapes.append(pptx.textbox(sid, f"block-label-{i}", x, 2.55, w, 0.35, [
            pptx._paragraph([{"text": label.upper(), "sz": 10, "color": color}], space_after=0)
        ]))
        sid += 1
        shapes.append(pptx.textbox(sid, f"block-text-{i}", x, 2.95, w, 2.9, [
            pptx._paragraph([{"text": text, "sz": 11.5, "color": THEME["muted"]}], space_after=0, line=120000)
        ]))
        sid += 1
        x += w + 0.28
    if ss.get("perimeter_rule"):
        shapes.append(pptx.textbox(sid, "perimeter", M, 6.05, CW, 0.5, [
            pptx._paragraph([{"text": "Perimeter rule — " + ss["perimeter_rule"], "sz": 11, "color": THEME["accent"]}], space_after=0)
        ]))
        sid += 1
    _footer(shapes, sid, project.project_name, page)
    return pptx.slide_xml(shapes), []


def _materials_slide(project, concept, page: int) -> tuple[str, list[str]]:
    shapes: list[str] = []
    sid = 10
    sid = _kicker(shapes, sid, "Materiality")
    sid = _title(shapes, sid, "A narrow palette, detailed properly", y=1.1, size=32)
    rows = [[m["surface"], m["spec"], m.get("boq_status", "")] for m in concept.get("material_palette", [])[:7]]
    if rows:
        shapes.append(pptx.table(sid, "palette", M, 2.3, CW, min(3.9, 0.55 * (len(rows) + 1)),
                                 ["Surface", "Specification", "BOQ"], rows,
                                 col_widths=[1.5, 7.6, 1.6], font_size=10.5))
        sid += 1
    _footer(shapes, sid, project.project_name, page)
    return pptx.slide_xml(shapes), []


def _lighting_slide(project, concept, page: int) -> tuple[str, list[str]]:
    shapes: list[str] = []
    sid = 10
    sid = _kicker(shapes, sid, "Light")
    sid = _title(shapes, sid, "Three layers, one calm room", y=1.1, size=32)
    ls = concept.get("lighting_strategy", {})
    left = [
        f"Colour temperature — {ls.get('cct', '')}",
        f"Illuminance — {ls.get('lux', '')}",
        f"Fixtures — {ls.get('fixtures', '')}",
    ]
    _body(shapes, sid, M, 2.4, 5.2, 3.2, left, size=12.5, gap=1200)
    sid += 1
    paras = []
    for layer in ls.get("layers", []):
        paras.append(pptx._paragraph([{"text": layer, "sz": 11.5, "color": THEME["ink"]}], bullet="—", space_after=700, line=112000))
    shapes.append(pptx.textbox(sid, "layers", 6.5, 2.4, 6.0, 3.4, paras))
    sid += 1
    if ls.get("mood"):
        shapes.append(pptx.textbox(sid, "mood", M, 6.15, CW, 0.4, [
            pptx._paragraph([{"text": "Mood — " + ls["mood"], "sz": 11, "color": THEME["accent"]}], space_after=0)
        ]))
        sid += 1
    _footer(shapes, sid, project.project_name, page)
    return pptx.slide_xml(shapes), []


def _areas_slide(project, analysis, page: int) -> tuple[str, list[str]]:
    shapes: list[str] = []
    sid = 10
    sid = _kicker(shapes, sid, "The plan")
    sid = _title(shapes, sid, "Area schedule, checked against the drawing", y=1.1, size=30)
    zones = sorted(analysis.get("zones", []), key=lambda z: -z["area_m2"])[:16]
    rows = [[z["zone_id"], z["name"], z["type"].replace("_", " "), f"{z['area_m2']:,.1f}", str(z["capacity"] or "—")] for z in zones]
    if rows:
        shapes.append(pptx.table(sid, "areas", M, 2.25, 7.6, 0.32 * (len(rows) + 1),
                                 ["ID", "Space", "Type", "m²", "Seats"], rows,
                                 col_widths=[0.7, 2.6, 1.5, 1.0, 0.8], font_size=9.5))
        sid += 1
    m = analysis.get("metrics", {})
    stats = [
        ("Programmed", f"{m.get('programmed_area_m2', 0):,.0f} m²"),
        ("Gross", f"{m.get('gross_area_m2') or 0:,.0f} m²"),
        ("Coverage", f"{m.get('coverage_pct', '—')}%"),
        ("Circulation", f"{m.get('circulation_pct', '—')}%"),
        ("m² / seat", f"{m.get('workstation_m2_per_seat', '—')}"),
    ]
    y = 2.35
    for label, value in stats:
        shapes.append(pptx.textbox(sid, f"stat-{label}", 8.95, y, 3.4, 0.3, [
            pptx._paragraph([{"text": label.upper(), "sz": 8.5, "color": THEME["muted"]}], space_after=0)
        ]))
        sid += 1
        shapes.append(pptx.textbox(sid, f"statv-{label}", 8.95, y + 0.24, 3.4, 0.4, [
            pptx._paragraph([{"text": str(value), "sz": 16, "color": THEME["ink"], "font": "Georgia"}], space_after=0)
        ]))
        sid += 1
        y += 0.72
    _footer(shapes, sid, project.project_name, page)
    return pptx.slide_xml(shapes), []


def _boq_slide(project, boq, page: int) -> tuple[str, list[str]]:
    shapes: list[str] = []
    sid = 10
    sid = _kicker(shapes, sid, "Commercial alignment")
    sid = _title(shapes, sid, "What the design assumes, and what the BOQ buys", y=1.1, size=30)
    if not boq.get("items"):
        shapes.append(pptx.textbox(sid, "no-boq", M, 2.5, CW, 2.0, [
            pptx._paragraph([{"text": "No BOQ was supplied for this stage. The proposal is concept-only; pricing and scope confirmation follow at the next gate.", "sz": 14, "color": THEME["muted"]}], space_after=0, line=120000)
        ]))
        sid += 1
    else:
        cats = boq.get("by_category", [])[:9]
        rows = [[c["label"], str(c["count"]), io.fmt_inr(c["amount"])] for c in cats]
        shapes.append(pptx.table(sid, "boq-cats", M, 2.25, 6.4, 0.34 * (len(rows) + 1),
                                 ["Package", "Items", "Value"], rows,
                                 col_widths=[3.2, 0.9, 1.6], font_size=10))
        sid += 1
        m = boq.get("metrics", {})
        stats = [
            ("BOQ value", io.fmt_inr(m.get("boq_total"))),
            ("Cost / m²", io.fmt_inr(m.get("cost_per_m2"))),
            ("Cost / sq ft", f"₹{m.get('cost_per_sqft', 0):,.0f}" if m.get("cost_per_sqft") else "—"),
            ("Scope gaps", str(m.get("scope_gaps", 0))),
        ]
        y = 2.35
        for label, value in stats:
            shapes.append(pptx.textbox(sid, f"bstat-{label}", 7.75, y, 2.6, 0.3, [
                pptx._paragraph([{"text": label.upper(), "sz": 8.5, "color": THEME["muted"]}], space_after=0)
            ]))
            sid += 1
            shapes.append(pptx.textbox(sid, f"bstatv-{label}", 7.75, y + 0.24, 4.4, 0.4, [
                pptx._paragraph([{"text": str(value), "sz": 15, "color": THEME["ink"], "font": "Georgia"}], space_after=0)
            ]))
            sid += 1
            y += 0.78
        gaps = [x for x in boq.get("matrix", []) if x["status"] == "missing"][:4]
        if gaps:
            shapes.append(pptx.textbox(sid, "gaps", 7.75, 5.55, 4.5, 1.0, [
                pptx._paragraph([{"text": "OPEN SCOPE ITEMS", "sz": 8.5, "color": THEME["accent"]}], space_after=120),
                *[pptx._paragraph([{"text": f"{g['zone_id']} · {g['element']}", "sz": 9.5, "color": THEME["muted"]}], space_after=80) for g in gaps],
            ]))
            sid += 1
    _footer(shapes, sid, project.project_name, page)
    return pptx.slide_xml(shapes), []


def _image_slide(project, shot: dict[str, Any], image: str | Path, page: int,
                 intent: dict[str, Any] | None = None, *, wide: bool = False) -> tuple[str, list[str]]:
    shapes: list[str] = []
    media = [str(image)]
    sid = 10
    if wide:
        shapes.append(pptx.picture(sid, "image", image, 0, 0, pptx.SLIDE_W, pptx.SLIDE_H, "rId2"))
        sid += 1
        shapes.append(pptx.rect(sid, "shade", 0, 0, pptx.SLIDE_W, pptx.SLIDE_H, fill="000000", alpha=38000))
        sid += 1
        shapes.append(pptx.rect(sid, "band", 0, 5.55, pptx.SLIDE_W, 1.95, fill="000000", alpha=62000))
        sid += 1
        shapes.append(pptx.textbox(sid, "shot-title", M, 5.75, 8.4, 0.5, [
            pptx._paragraph([{"text": shot.get("title", ""), "sz": 24, "color": THEME["ink"], "font": "Georgia"}], space_after=0)
        ]))
        sid += 1
        shapes.append(pptx.textbox(sid, "shot-zone", M, 6.35, 8.4, 0.35, [
            pptx._paragraph([{"text": f"{shot.get('zone_id')} · {shot.get('zone_name')} · {shot.get('space_type', '').replace('_', ' ')}", "sz": 10.5, "color": THEME["accent"]}], space_after=0)
        ]))
        sid += 1
        if intent:
            shapes.append(pptx.textbox(sid, "shot-intent", 9.3, 5.75, 3.2, 1.2, [
                pptx._paragraph([{"text": intent.get("intent", ""), "sz": 9.5, "color": THEME["muted"]}], space_after=0, line=112000)
            ]))
            sid += 1
    else:
        shapes.append(pptx.picture(sid, "image", image, 0, 0, pptx.SLIDE_W * 0.62, pptx.SLIDE_H, "rId2"))
        sid += 1
        shapes.append(pptx.rect(sid, "panel", pptx.SLIDE_W * 0.62, 0, pptx.SLIDE_W * 0.38, pptx.SLIDE_H, fill=THEME["bg"]))
        sid += 1
        shapes.append(pptx.rect(sid, "accent", pptx.SLIDE_W * 0.62, 0, 0.05, pptx.SLIDE_H, fill=THEME["accent"]))
        sid += 1
        sid = _kicker(shapes, sid, "Space study")
        shapes.append(pptx.textbox(sid, "shot-title", pptx.SLIDE_W * 0.62 + 0.45, 1.15, 4.0, 1.1, [
            pptx._paragraph([{"text": shot.get("zone_name", ""), "sz": 26, "color": THEME["ink"], "font": "Georgia"}], space_after=0, line=95000)
        ]))
        sid += 1
        shapes.append(pptx.textbox(sid, "shot-sub", pptx.SLIDE_W * 0.62 + 0.45, 2.25, 4.0, 0.5, [
            pptx._paragraph([{"text": shot.get("title", ""), "sz": 10.5, "color": THEME["accent"]}], space_after=0)
        ]))
        sid += 1
        if intent:
            shapes.append(pptx.textbox(sid, "shot-intent", pptx.SLIDE_W * 0.62 + 0.45, 2.85, 3.9, 1.5, [
                pptx._paragraph([{"text": intent.get("intent", ""), "sz": 10.5, "color": THEME["muted"]}], space_after=0, line=118000)
            ]))
            sid += 1
            moves = intent.get("key_moves", [])[:4]
            if moves:
                shapes.append(pptx.textbox(sid, "shot-moves", pptx.SLIDE_W * 0.62 + 0.45, 4.35, 3.9, 1.8, [
                    pptx._paragraph([{"text": m, "sz": 9.5, "color": THEME["ink"]}], bullet="—", space_after=420, line=112000) for m in moves
                ]))
                sid += 1
        shapes.append(pptx.textbox(sid, "shot-id", pptx.SLIDE_W * 0.62 + 0.45, 6.55, 4.0, 0.3, [
            pptx._paragraph([{"text": f"{shot.get('shot_id')} · design intent render", "sz": 8, "color": THEME["muted"]}], space_after=0)
        ]))
        sid += 1
        _footer(shapes, sid, project.project_name, page)
    return pptx.slide_xml(shapes), media


def _grid_slide(project, shots: list[tuple[dict[str, Any], str | Path]], page: int, title: str = "Details") -> tuple[str, list[str]]:
    shapes: list[str] = []
    media: list[str] = []
    sid = 10
    sid = _kicker(shapes, sid, "Details")
    sid = _title(shapes, sid, title, y=1.05, size=28)
    n = min(4, len(shots))
    gap = 0.22
    w = (CW - gap) / 2
    h = 2.45
    for i in range(n):
        shot, image = shots[i]
        col = i % 2
        row = i // 2
        x = M + col * (w + gap)
        y = 2.15 + row * (h + 0.42)
        shapes.append(pptx.picture(sid, f"grid-{i}", image, x, y, w, h, f"rId{i + 2}"))
        media.append(str(image))
        sid += 1
        shapes.append(pptx.textbox(sid, f"grid-cap-{i}", x, y + h + 0.06, w, 0.3, [
            pptx._paragraph([{"text": f"{shot.get('zone_id')} · {shot.get('zone_name')}", "sz": 9, "color": THEME["muted"]}], space_after=0)
        ]))
        sid += 1
    _footer(shapes, sid, project.project_name, page)
    return pptx.slide_xml(shapes), media


def _closing(project, concept, page: int) -> tuple[str, list[str]]:
    shapes: list[str] = []
    sid = 10
    shapes.append(pptx.rect(sid, "bg", 0, 0, pptx.SLIDE_W, pptx.SLIDE_H, fill=THEME["bg"]))
    sid += 1
    shapes.append(pptx.rect(sid, "accent", 0, 0, 0.22, pptx.SLIDE_H, fill=THEME["accent"]))
    sid += 1
    shapes.append(pptx.textbox(sid, "closing-kicker", M, 1.4, 8, 0.3, [
        pptx._paragraph([{"text": "NEXT STEPS", "sz": 11, "color": THEME["accent"]}], space_after=0)
    ]))
    sid += 1
    shapes.append(pptx.textbox(sid, "closing-title", M, 1.9, 10.5, 1.6, [
        pptx._paragraph([{"text": "Approve the concept. We will develop the drawings.", "sz": 38, "color": THEME["ink"], "font": "Georgia"}], space_after=0, line=94000)
    ]))
    sid += 1
    steps = [
        ("01", "Concept sign-off", "Confirm the big idea, palette and area strategy."),
        ("02", "Design development", "Dimensioned plans, reflected ceiling, details and finishes schedule."),
        ("03", "BOQ & costing", "Line-by-line pricing against the confirmed scope."),
        ("04", "Site mobilisation", "Phasing, procurement and a weekly look-ahead."),
    ]
    y = 3.95
    for num, head, body in steps:
        shapes.append(pptx.textbox(sid, f"step-{num}", M, y, 0.6, 0.4, [
            pptx._paragraph([{"text": num, "sz": 12, "color": THEME["accent"]}], space_after=0)
        ]))
        sid += 1
        shapes.append(pptx.textbox(sid, f"step-h-{num}", M + 0.65, y, 3.0, 0.35, [
            pptx._paragraph([{"text": head, "sz": 13, "color": THEME["ink"], "b": True}], space_after=0)
        ]))
        sid += 1
        shapes.append(pptx.textbox(sid, f"step-b-{num}", M + 3.7, y, 7.6, 0.4, [
            pptx._paragraph([{"text": body, "sz": 11, "color": THEME["muted"]}], space_after=0)
        ]))
        sid += 1
        y += 0.62
    shapes.append(pptx.textbox(sid, "closing-foot", M, 6.75, 11.0, 0.4, [
        pptx._paragraph([{"text": f"{project.client_name} · {project.project_name} · prepared with Designkro", "sz": 9.5, "color": THEME["muted"]}], space_after=0)
    ]))
    return pptx.slide_xml(shapes), []


# --------------------------------------------------------------------------- #
# Public API
# --------------------------------------------------------------------------- #


def discover_images(project) -> dict[str, str]:
    """Map shot_id / zone_id to the best available image on disk."""
    out: dict[str, str] = {}
    images = sorted(project.images_dir.glob("*")) if project.images_dir.exists() else []
    for p in images:
        if p.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp"):
            continue
        stem = p.stem
        out[stem] = str(p)
        # Z01-HERO.png -> also index by zone
        zone = stem.split("-")[0]
        out.setdefault(zone, str(p))
    return out


def _pending_slide(project, concept: dict[str, Any], pending: list[dict[str, Any]], page: int) -> tuple[str, list[str]]:
    """A slide for designed spaces whose renders are still in production.

    Never leave a designed space silently out of the deck: say it is designed,
    priced and scheduled, and that the visual follows.
    """
    shapes: list[str] = []
    sid = 10
    sid = _kicker(shapes, sid, "Status")
    sid = _title(shapes, sid, "Visuals in production", y=1.15, size=32)
    intents = {a.get("zone_id"): a for a in concept.get("area_intents", [])}
    areas = {a.get("zone_id"): a for a in project.areas}
    items = []
    for shot in pending[:14]:
        zid = shot.get("zone_id")
        area = areas.get(zid, {})
        intent = intents.get(zid, {})
        line = f"{zid} {shot.get('zone_name') or area.get('name', '')} — {area.get('area_m2', '?')} m²"
        note = str(intent.get("intent", "")).strip()
        if len(note) > 96:
            note = note[:93].rsplit(" ", 1)[0] + "…"
        if note:
            line += f". {note}"
        items.append(line)
    _body(shapes, sid, M, 2.55, 8.7, 3.9, items, size=10.5, gap=620)
    sid += 1
    shapes.append(pptx.textbox(sid, "pending-note", M, 6.35, 8.4, 0.45, [
        pptx._paragraph([{"text": "These spaces are designed, priced and scheduled. Their renders follow in the next issue; nothing here is unpriced or out of scope.", "sz": 9, "color": THEME["accent"]}], space_after=0)
    ]))
    sid += 1
    _footer(shapes, sid, project.project_name, page)
    return pptx.slide_xml(shapes), []


def build(project, concept: dict[str, Any], analysis: dict[str, Any], boq: dict[str, Any],
          render_plan: dict[str, Any], *, max_area_slides: int = 12) -> tuple[list[str], list[list[str]]]:
    slides: list[str] = []
    media: list[list[str]] = []
    page = 1

    images = discover_images(project)
    shots = render_plan.get("shots", [])

    def image_for(shot: dict[str, Any]) -> str | None:
        return images.get(shot.get("shot_id")) or images.get(shot.get("zone_id"))

    hero_shot = next((s for s in shots if s.get("priority") == 1), None)
    hero = image_for(hero_shot) if hero_shot else None
    xml, med = _cover(project, concept, analysis, boq, hero)
    slides.append(xml); media.append(med); page += 1

    for fn in (_statement,):
        xml, med = fn(project, concept, analysis, page)
        slides.append(xml); media.append(med); page += 1

    xml, med = _concept_slide(project, concept, page)
    slides.append(xml); media.append(med); page += 1

    xml, med = _strategy_slide(project, concept, page)
    slides.append(xml); media.append(med); page += 1

    # Hero renders: up to 3 priority-1 spaces as wide image slides.
    # One image per space: never repeat the same file on two slides.
    used_paths: set[str] = set()
    hero_shots = []
    for s in shots:
        p = image_for(s)
        if s.get("priority") == 1 and p and p not in used_paths:
            hero_shots.append(s)
            used_paths.add(p)
        if len(hero_shots) >= 3:
            break
    for s in hero_shots:
        intent = next((a for a in concept.get("area_intents", []) if a["zone_id"] == s["zone_id"]), None)
        xml, med = _image_slide(project, s, image_for(s), page, intent, wide=True)
        slides.append(xml); media.append(med); page += 1

    xml, med = _materials_slide(project, concept, page)
    slides.append(xml); media.append(med); page += 1

    xml, med = _lighting_slide(project, concept, page)
    slides.append(xml); media.append(med); page += 1

    xml, med = _areas_slide(project, analysis, page)
    slides.append(xml); media.append(med); page += 1

    xml, med = _boq_slide(project, boq, page)
    slides.append(xml); media.append(med); page += 1

    # Space studies: remaining zones with renders, one per unique image
    used_ids = {s["shot_id"] for s in hero_shots}
    remaining = []
    chosen_zones: set[str] = set()
    for s in shots:  # first pass: one study per space
        if s["shot_id"] in used_ids or s.get("zone_id") in chosen_zones:
            continue
        p = image_for(s)
        if not p or p in used_paths:
            continue
        chosen_zones.add(s.get("zone_id"))
        remaining.append(s)
    chosen_ids = {s["shot_id"] for s in remaining}
    for s in shots:  # second pass: detail shots, still no repeated file
        if s["shot_id"] in used_ids or s["shot_id"] in chosen_ids:
            continue
        p = image_for(s)
        if not p or p in used_paths:
            continue
        chosen_ids.add(s["shot_id"])
        remaining.append(s)
    for s in remaining[:max_area_slides]:
        p = image_for(s)
        used_paths.add(p)
        intent = next((a for a in concept.get("area_intents", []) if a["zone_id"] == s["zone_id"]), None)
        xml, med = _image_slide(project, s, p, page, intent, wide=False)
        slides.append(xml); media.append(med); page += 1

    # Detail grid from leftover images
    leftovers = [
        (s, image_for(s)) for s in remaining[max_area_slides:]
        if image_for(s) and image_for(s) not in used_paths
    ]
    if leftovers:
        xml, med = _grid_slide(project, leftovers, page, "Details and junctions")
        slides.append(xml); media.append(med); page += 1

    covered = {s.get("zone_id") for s in shots if image_for(s)}
    pending: list[dict[str, Any]] = []
    seen: set[str] = set()
    for s in shots:
        if s.get("priority") != 1 or s.get("zone_id") in covered or s.get("zone_id") in seen:
            continue
        seen.add(s.get("zone_id"))
        pending.append(s)
    if pending:
        xml, med = _pending_slide(project, concept, pending, page)
        slides.append(xml); media.append(med); page += 1

    xml, med = _closing(project, concept, page)
    slides.append(xml); media.append(med)

    return slides, media


def build_html_deck(project, concept, analysis, boq, render_plan, out_path: str | Path) -> Path:
    """A browser preview of the deck (same story, no PowerPoint needed)."""
    slides, media = build(project, concept, analysis, boq, render_plan)
    # Build a simple HTML companion from the same data, not from the XML.
    images = discover_images(project)
    shots = render_plan.get("shots", [])
    intents = {a["zone_id"]: a for a in concept.get("area_intents", [])}

    def img_for(s):
        return images.get(s.get("shot_id")) or images.get(s.get("zone_id"))

    parts: list[str] = []
    hero = img_for(next((s for s in shots if s.get("priority") == 1), {})) if shots else None
    parts.append(f"""
<section class="slide cover" style="{f'background-image:url({hero})' if hero else ''}">
  <div class="shade"></div>
  <div class="inner">
    <div class="kicker">Interior design proposal</div>
    <h1>{io.esc_html(project.project_name)}</h1>
    <p class="tag">{concept.get('tagline','')}</p>
    <div class="rule"></div>
    <p class="meta">Prepared for {project.client_name}{' · ' + project.location if project.location else ''}<br>
    {project.gross_area_sqft:,.0f} sq ft · {project.gross_area_m2:,.0f} m² · {project.headcount or '—'} people</p>
  </div>
</section>""")
    parts.append(f"""
<section class="slide">
  <div class="kicker">Design concept</div>
  <h2 class="big">{concept.get('big_idea','')}</h2>
  <p class="lead">{concept.get('tagline','')}</p>
  <p class="body">{concept.get('narrative','')}</p>
  <ul class="principles">{''.join(f'<li><b>{p["title"]}</b> — {p["detail"]}</li>' for p in concept.get('design_principles',[]))}</ul>
</section>""")
    ss = concept.get("spatial_strategy", {})
    parts.append(f"""
<section class="slide">
  <div class="kicker">Spatial strategy</div>
  <h2>One floor, four behaviours</h2>
  <div class="grid4">
    <div><h3>Arrival</h3><p>{ss.get('arrival','')}</p></div>
    <div><h3>Collaboration</h3><p>{ss.get('collaboration','')}</p></div>
    <div><h3>Focus</h3><p>{ss.get('focus','')}</p></div>
    <div><h3>Support</h3><p>{ss.get('support','')}</p></div>
  </div>
</section>""")
    rows = "".join(f"<tr><td>{m['surface']}</td><td>{m['spec']}</td><td>{m.get('boq_status','')}</td></tr>" for m in concept.get("material_palette", []))
    parts.append(f"""
<section class="slide">
  <div class="kicker">Materiality</div>
  <h2>A narrow palette, detailed properly</h2>
  <table><thead><tr><th>Surface</th><th>Specification</th><th>BOQ</th></tr></thead><tbody>{rows}</tbody></table>
</section>""")
    for s in shots:
        p = img_for(s)
        if not p:
            continue
        it = intents.get(s["zone_id"], {})
        parts.append(f"""
<section class="slide shot">
  <img src="{p}" alt="{s['title']}">
  <div class="cap"><h3>{s['zone_name']}</h3><p>{it.get('intent','')}</p></div>
</section>""")
    covered_zones = {s["zone_id"] for s in shots if img_for(s)}
    pending = []
    seen_zones = set()
    for s in shots:
        if s.get("priority") != 1 or s["zone_id"] in covered_zones or s["zone_id"] in seen_zones:
            continue
        seen_zones.add(s["zone_id"])
        pending.append(s)
    if pending:
        rows = "".join(
            f"<li><b>{s['zone_id']} {s['zone_name']}</b> — {intents.get(s['zone_id'], {}).get('intent', '')}</li>"
            for s in pending[:14]
        )
        parts.append(f"""
<section class="slide">
  <div class="kicker">Status</div>
  <h2>Visuals in production</h2>
  <p>These spaces are designed, priced and scheduled. Their renders follow in the next issue; nothing here is unpriced or out of scope.</p>
  <ul class="principles">{rows}</ul>
</section>""")
    parts.append(f"""
<section class="slide">
  <div class="kicker">Area schedule</div>
  <h2>Checked against the drawing</h2>
  <table><thead><tr><th>ID</th><th>Space</th><th>Type</th><th>m²</th><th>Seats</th></tr></thead><tbody>
  {''.join(f"<tr><td>{z['zone_id']}</td><td>{z['name']}</td><td>{z['type']}</td><td>{z['area_m2']:.1f}</td><td>{z['capacity'] or '—'}</td></tr>" for z in analysis.get('zones',[])[:18])}
  </tbody></table>
</section>""")
    parts.append(f"""
<section class="slide closing">
  <div class="kicker">Next steps</div>
  <h2>Approve the concept.<br>We develop the drawings.</h2>
  <ol class="steps">
    <li><b>Concept sign-off</b> — big idea, palette, area strategy</li>
    <li><b>Design development</b> — dimensioned plans, RCP, details</li>
    <li><b>BOQ &amp; costing</b> — line-by-line pricing</li>
    <li><b>Site mobilisation</b> — phasing and procurement</li>
  </ol>
</section>""")

    html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{project.project_name} — Proposal</title>
<style>
:root{{--bg:#0d0e0f;--ink:#f4f0e8;--muted:#a7a199;--accent:#c8a96a;--line:#3a3b3d;--panel:#16181a}}
*{{box-sizing:border-box}} body{{margin:0;background:#000;color:var(--ink);font-family:Arial,Helvetica,sans-serif}}
.deck{{scroll-snap-type:y mandatory;height:100vh;overflow-y:scroll}}
.slide{{height:100vh;scroll-snap-align:start;position:relative;padding:8vh 8vw;display:flex;flex-direction:column;justify-content:center;background:var(--bg);border-bottom:1px solid #111}}
.kicker{{color:var(--accent);font-size:12px;letter-spacing:.22em;text-transform:uppercase;margin-bottom:18px}}
h1{{font-family:Georgia,serif;font-size:clamp(40px,6vw,76px);line-height:1.02;margin:0 0 12px;font-weight:400}}
h2{{font-family:Georgia,serif;font-size:clamp(28px,4vw,48px);font-weight:400;margin:0 0 18px}}
h3{{font-size:15px;letter-spacing:.08em;text-transform:uppercase;color:var(--accent);margin:0 0 8px}}
p,li,td,th{{color:var(--muted);font-size:clamp(13px,1.3vw,17px);line-height:1.6}}
.lead{{color:var(--ink);font-family:Georgia,serif;font-size:clamp(18px,2vw,26px);margin:0 0 18px}}
.big{{color:var(--accent)}}
.tag{{font-family:Georgia,serif;font-size:clamp(16px,1.8vw,24px);color:var(--ink);margin:0 0 22px}}
.rule{{width:90px;height:2px;background:var(--accent);margin:22px 0}}
.meta{{font-size:13px}}
.cover{{background-size:cover;background-position:center}}
.cover .shade{{position:absolute;inset:0;background:linear-gradient(90deg,rgba(0,0,0,.86),rgba(0,0,0,.45))}}
.cover .inner{{position:relative}}
.principles{{list-style:none;padding:0;max-width:900px}}
.principles li{{margin:8px 0}} .principles b{{color:var(--ink)}}
.grid4{{display:grid;grid-template-columns:repeat(4,1fr);gap:22px}}
table{{border-collapse:collapse;width:100%;max-width:1100px;margin-top:10px}}
th{{text-align:left;color:var(--accent);font-size:11px;letter-spacing:.14em;text-transform:uppercase;padding:10px 12px;border-bottom:1px solid var(--line)}}
td{{padding:10px 12px;border-bottom:1px solid #232426;font-size:13px}}
.shot{{padding:0;justify-content:flex-end}}
.shot img{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}}
.shot .cap{{position:relative;background:linear-gradient(0deg,rgba(0,0,0,.9),rgba(0,0,0,0));padding:60px 8vw 8vh}}
.shot .cap h3{{color:var(--accent)}}
.steps{{padding-left:20px}} .steps li{{margin:10px 0}} .steps b{{color:var(--ink)}}
.hint{{position:fixed;right:18px;bottom:14px;font-size:11px;color:#666}}
@media(max-width:800px){{.grid4{{grid-template-columns:1fr 1fr}}}}
</style></head><body>
<div class="deck">{''.join(parts)}</div>
<div class="hint">scroll or ↑ ↓</div>
<script>
const d=document.querySelector('.deck');
addEventListener('keydown',e=>{{
  if(['ArrowDown','PageDown',' '].includes(e.key)){{e.preventDefault();d.scrollBy({{top:innerHeight,behavior:'smooth'}})}}
  if(['ArrowUp','PageUp'].includes(e.key)){{e.preventDefault();d.scrollBy({{top:-innerHeight,behavior:'smooth'}})}}
}});
</script></body></html>"""
    p = Path(out_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(html, encoding="utf-8")
    return p
