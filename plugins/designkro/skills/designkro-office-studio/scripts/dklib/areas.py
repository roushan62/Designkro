"""2D layout intelligence: turn a drawn plan into a checked area schedule.

The 2D drawing is the *contract* of the project.  This module reads the area
schedule (which the agent extracts from the drawing) and asks the questions a
senior architect asks before drawing a single line:

* Does the programme actually add up to the floor plate?
* Is circulation plausible, or is every square foot a room?
* Are seats, meeting seats, washrooms and pantry seats sized to the headcount?
* Are clear widths, ceiling heights and travel distances buildable?
* Is daylight reaching the desks, or is the plan a rabbit warren?
* Do noisy rooms sit next to focus rooms without an acoustic note?

Every finding carries a fix.  Nothing here is decorative.
"""

from __future__ import annotations

import math
from typing import Any

from . import io_utils as io
from .findings import Report

# --------------------------------------------------------------------------- #
# Type normalisation
# --------------------------------------------------------------------------- #

TYPE_ALIASES: dict[str, str] = {
    "workstation": "workstation",
    "workstations": "workstation",
    "ws": "workstation",
    "desk": "workstation",
    "desks": "workstation",
    "open_office": "workstation",
    "open office": "workstation",
    "cabin": "cabin",
    "manager cabin": "cabin",
    "executive cabin": "cabin",
    "md cabin": "md_cabin",
    "md_cabin": "md_cabin",
    "director cabin": "md_cabin",
    "ceo cabin": "md_cabin",
    "meeting": "meeting",
    "meeting room": "meeting",
    "conference": "meeting",
    "boardroom": "boardroom",
    "board room": "boardroom",
    "training": "training",
    "training room": "training",
    "studio": "studio",
    "design studio": "studio",
    "reception": "reception",
    "lobby": "reception",
    "waiting": "waiting",
    "lounge": "waiting",
    "pantry": "pantry",
    "cafeteria": "pantry",
    "cafe": "pantry",
    "washroom": "washroom",
    "toilet": "washroom",
    "restroom": "washroom",
    "breakout": "breakout",
    "collaboration": "breakout",
    "collab": "breakout",
    "phone booth": "phone_booth",
    "phone_booth": "phone_booth",
    "focus room": "focus",
    "focus": "focus",
    "quiet room": "focus",
    "wellness": "wellness",
    "wellness room": "wellness",
    "prayer": "wellness",
    "crèche": "wellness",
    "creche": "wellness",
    "first aid": "wellness",
    "server": "server",
    "server room": "server",
    "it room": "server",
    "electrical": "server",
    "electrical room": "server",
    "hvac": "server",
    "store": "store",
    "storage": "store",
    "print": "store",
    "housekeeping": "store",
    "library": "focus",
    "amphitheatre": "breakout",
    "amphitheater": "breakout",
    "town hall": "breakout",
    "terrace": "terrace",
    "gym": "breakout",
    "circulation": "circulation",
    "corridor": "circulation",
    "passage": "circulation",
    "lift lobby": "circulation",
    "staircase": "circulation",
    "stairs": "circulation",
    "lift": "circulation",
    "shaft": "circulation",
    "core": "circulation",
}

NOISY = {"pantry", "breakout", "meeting", "boardroom", "training", "terrace"}
FOCUS = {"workstation", "md_cabin", "cabin", "focus", "studio"}

ESSENTIAL = ["reception", "washroom", "pantry", "meeting", "workstation", "circulation"]

# Benchmarks: (low, high, unit, note)
BENCH = {
    "workstation": (7.0, 12.0, "m²/seat", "workstation area ÷ seats (includes local circulation)"),
    "meeting": (2.0, 3.2, "m²/seat", "meeting room area ÷ seats"),
    "boardroom": (2.4, 3.8, "m²/seat", "boardroom area ÷ seats"),
    "training": (1.8, 2.8, "m²/seat", "training room area ÷ seats"),
    "cabin": (10.0, 25.0, "m²/room", "manager cabin"),
    "md_cabin": (18.0, 45.0, "m²/room", "MD / director cabin"),
    "pantry": (1.0, 2.0, "m²/seat", "pantry seats ÷ headcount"),
    "studio": (4.0, 7.0, "m²/seat", "studio desks"),
}

REQUIRED_COLUMNS = ["zone_id", "name", "type", "area_m2"]


def normalise_type(raw: str) -> str:
    key = str(raw or "").strip().lower().replace("-", " ")
    key = " ".join(key.split())
    return TYPE_ALIASES.get(key, key or "other")


def _num(row: dict[str, Any], *keys: str, default: float = 0.0) -> float:
    for k in keys:
        if k in row and str(row[k]).strip() != "":
            v = io.as_number(row[k], default=default)
            if v:
                return v
    return default


def _str(row: dict[str, Any], *keys: str) -> str:
    for k in keys:
        if k in row and str(row[k]).strip() != "":
            return str(row[k]).strip()
    return ""


def normalise_areas(rows: list[dict[str, Any]], report: Report) -> list[dict[str, Any]]:
    """Clean, type and validate raw CSV rows.  Returns normalised dicts."""
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for idx, raw in enumerate(rows, start=2):
        zid = _str(raw, "zone_id", "id", "code")
        name = _str(raw, "name", "room", "space") or zid
        rtype = normalise_type(_str(raw, "type", "category", "space_type"))
        area = _num(raw, "area_m2", "area", "sqm")
        if not zid:
            report.err("AREA_ID_MISSING", f"Row {idx} has no zone_id.", "Add a stable id such as Z01.", zone=f"row {idx}")
            zid = f"Z{idx:03d}"
        if zid in seen:
            report.err("AREA_ID_DUPLICATE", f"Duplicate zone_id {zid!r}.", "Make every zone id unique.", zone=zid)
        seen.add(zid)
        if area <= 0:
            report.err(
                "AREA_VALUE_MISSING",
                f"{zid} ({name}) has no usable area in m².",
                "Enter the net internal area measured from the 2D drawing.",
                zone=zid,
            )
        out.append(
            {
                "zone_id": zid,
                "name": name,
                "type": rtype,
                "type_raw": _str(raw, "type"),
                "floor": _str(raw, "floor", "level") or "GF",
                "area_m2": round(area, 2),
                "capacity": int(_num(raw, "capacity", "seats", "occupancy")),
                "adjacency": [a.strip() for a in _str(raw, "adjacency").replace(";", ",").split(",") if a.strip()],
                "windows": int(_num(raw, "windows", "window_walls")),
                "window_wall": _str(raw, "window_wall", "orientation"),
                "door_width_mm": int(_num(raw, "door_width_mm", "door_width")),
                "clear_width_mm": int(_num(raw, "clear_width_mm", "corridor_width")),
                "clear_height_m": _num(raw, "clear_height_m", "height_m"),
                "max_travel_m": _num(raw, "max_travel_m", "travel_distance"),
                "acoustic_note": _str(raw, "acoustic_note", "acoustics"),
                "notes": _str(raw, "notes", "remarks"),
                "source_ref": _str(raw, "source_ref", "drawing_ref", "ref"),
                "confidence": (_str(raw, "confidence") or "measured").lower(),
                "x": _num(raw, "x", default=-1),
                "y": _num(raw, "y", default=-1),
                "w": _num(raw, "w", "width", default=0),
                "d": _num(raw, "d", "depth", default=0),
            }
        )
    return out


def analyse(project, report: Report | None = None) -> dict[str, Any]:
    """Run the full area review.  Returns the analysis payload."""
    report = report or Report(scope="Area & layout review")
    zones = normalise_areas(project.areas, report)
    gross = project.gross_area_m2
    headcount = project.headcount

    if not zones:
        report.err("AREA_EMPTY", "No zones found in areas.csv.", "Extract every room from the 2D drawing into areas.csv.")
        return {"zones": [], "metrics": {}, "findings": report.to_dict()["findings"]}

    # ---- schema ---------------------------------------------------------- #
    by_type: dict[str, list[dict[str, Any]]] = {}
    for z in zones:
        by_type.setdefault(z["type"], []).append(z)
        if z["type"] not in TYPE_ALIASES.values() and z["type"] not in BENCH:
            report.warn(
                "AREA_TYPE_UNKNOWN",
                f"{z['zone_id']} uses unrecognised type {z['type']!r}; benchmarks skipped.",
                "Map it to a known type (workstation, meeting, pantry, washroom…).",
                zone=z["zone_id"],
            )
        if z["confidence"] in ("assumed", "guess", "estimated"):
            report.info(
                "AREA_ASSUMED",
                f"{z['zone_id']} area is {z['confidence']}, not scaled from the drawing.",
                "Confirm on site or from a dimensioned drawing before pricing.",
                zone=z["zone_id"],
            )

    # ---- gross reconciliation ------------------------------------------- #
    programmed = round(sum(z["area_m2"] for z in zones), 2)
    if gross <= 0:
        report.err(
            "AREA_GROSS_MISSING",
            "Gross / built-up area is missing from brief.yaml.",
            "Add gross_area_m2 (and gross_area_sqft if you work in sq ft).",
        )
        coverage = None
    else:
        coverage = programmed / gross
        delta = abs(programmed - gross) / gross
        if delta > 0.10:
            report.err(
                "AREA_RECONCILIATION",
                f"Programme sums to {programmed:,.1f} m² but gross area is {gross:,.1f} m² ({delta*100:.1f}% gap).",
                "Re-check walls, core, shafts and service areas; the drawing and the schedule must agree.",
                evidence=f"programme={programmed:.2f} m², gross={gross:.2f} m²",
            )
        elif delta > 0.03:
            report.warn(
                "AREA_RECONCILIATION",
                f"Programme sums to {programmed:,.1f} m² vs gross {gross:,.1f} m² ({delta*100:.1f}% gap).",
                "Confirm whether the difference is structure, façade or unlisted service area.",
                evidence=f"programme={programmed:.2f} m², gross={gross:.2f} m²",
            )
        else:
            report.ok("AREA_RECONCILIATION", f"Programme reconciles to gross area within {delta*100:.1f}%.")

    circ = sum(z["area_m2"] for z in by_type.get("circulation", []))
    if gross > 0 and circ > 0:
        circ_pct = circ / gross
        if circ_pct < 0.18:
            report.warn(
                "AREA_CIRCULATION_LOW",
                f"Circulation is only {circ_pct*100:.1f}% of gross area — too tight to build or egress.",
                "Add corridors, lift lobby, fire stair and door swings; typical is 22–32%.",
            )
        elif circ_pct > 0.45:
            report.warn(
                "AREA_CIRCULATION_HIGH",
                f"Circulation is {circ_pct*100:.1f}% of gross area — the plan is leaking area.",
                "Re-examine corridor widths and dead corners.",
            )
        else:
            report.ok("AREA_CIRCULATION", f"Circulation {circ_pct*100:.1f}% of gross — within the normal 18–45% band.")

    # ---- essential programme -------------------------------------------- #
    present = set(by_type)
    for need in ESSENTIAL:
        if need not in present:
            report.warn(
                "AREA_PROGRAM_MISSING",
                f"No {need} zone in the schedule.",
                "Add it, or record in the brief why it is out of scope (e.g. shared building washrooms).",
            )

    # ---- density checks -------------------------------------------------- #
    ws = by_type.get("workstation", [])
    ws_area = sum(z["area_m2"] for z in ws)
    ws_seats = sum(z["capacity"] for z in ws)
    if ws and ws_seats:
        m2ps = ws_area / ws_seats
        low, high, unit, note = BENCH["workstation"]
        report.metrics["workstation_m2_per_seat"] = round(m2ps, 2)
        if m2ps < low:
            report.err(
                "AREA_WS_DENSITY",
                f"Workstations at {m2ps:.1f} m²/seat — below the {low} m² minimum for ergonomic benching.",
                "Reduce seats or increase workstation area; 8–10 m²/seat is the practical Indian office norm.",
                evidence=f"{ws_area:.1f} m² ÷ {ws_seats} seats",
            )
        elif m2ps > high:
            report.warn(
                "AREA_WS_DENSITY",
                f"Workstations at {m2ps:.1f} m²/seat — generous; check the seat count is right.",
                "Confirm capacity against the client's growth plan.",
                evidence=f"{ws_area:.1f} m² ÷ {ws_seats} seats",
            )
        else:
            report.ok("AREA_WS_DENSITY", f"Workstations at {m2ps:.1f} m²/seat — comfortable and buildable.")
        report.metrics["workstation_seats"] = ws_seats
        report.metrics["workstation_area_m2"] = round(ws_area, 2)
    elif ws:
        report.warn("AREA_WS_NO_SEATS", "Workstation zones have no capacity/seats entered.", "Enter seats per zone.")

    if headcount:
        report.metrics["headcount"] = headcount
        target = io.as_number(project.brief.get("desk_ratio_target"), default=0.0)
        if ws_seats and target:
            actual = ws_seats / headcount
            report.metrics["desk_ratio"] = round(actual, 2)
            if abs(actual - target) > 0.1:
                report.warn(
                    "AREA_SEATS_SHORT" if actual < target else "AREA_SEATS_SPARE",
                    f"{ws_seats} workstations for {headcount} people ({actual*100:.0f}%) vs the {target*100:.0f}% desk ratio in the brief.",
                    "Reconcile the seat count with the agreed hybrid-working ratio.",
                    evidence=f"seats={ws_seats}, headcount={headcount}, target={target:.2f}",
                )
            else:
                report.ok("AREA_SEATS", f"{ws_seats} workstations for {headcount} people ({actual*100:.0f}%) matches the agreed desk ratio.")
        elif ws_seats and ws_seats < headcount * 0.8:
            report.warn(
                "AREA_SEATS_SHORT",
                f"Only {ws_seats} workstations for {headcount} people ({ws_seats/headcount*100:.0f}%).",
                "Add seats, add a hot-desking policy, or confirm the headcount is a peak not an average.",
                evidence=f"seats={ws_seats}, headcount={headcount}",
            )
        elif ws_seats and ws_seats > headcount * 1.5:
            report.info(
                "AREA_SEATS_SPARE",
                f"{ws_seats} workstations for {headcount} people ({ws_seats/headcount*100:.0f}%) — a large growth buffer.",
                "Confirm the buffer is intentional and priced.",
            )

    # ---- meeting / boardroom / training --------------------------------- #
    meeting_seats = sum(z["capacity"] for z in by_type.get("meeting", []) + by_type.get("boardroom", []))
    training_seats = sum(z["capacity"] for z in by_type.get("training", []))
    if headcount and meeting_seats:
        ratio = meeting_seats / headcount
        report.metrics["meeting_seats"] = meeting_seats
        report.metrics["meeting_ratio_pct"] = round(ratio * 100, 1)
        if ratio < 0.05:
            report.warn(
                "AREA_MEETING_LOW",
                f"Only {meeting_seats} meeting seats for {headcount} people ({ratio*100:.1f}%).",
                "Typical is 8–12% of headcount; add small rooms or phone booths.",
            )
        elif ratio > 0.22:
            report.info(
                "AREA_MEETING_HIGH",
                f"{meeting_seats} meeting seats for {headcount} people ({ratio*100:.1f}%) — meeting-heavy.",
                "Check that focus space has not been squeezed.",
            )
    for t in ("meeting", "boardroom", "training"):
        for z in by_type.get(t, []):
            if not z["capacity"]:
                continue
            m2ps = z["area_m2"] / z["capacity"]
            low, high, _unit, note = BENCH[t]
            if m2ps < low * 0.8:
                report.warn(
                    "AREA_ROOM_DENSITY",
                    f"{z['zone_id']} {z['name']}: {m2ps:.1f} m²/seat for {z['capacity']} seats — cramped for {t}.",
                    f"Target {low}–{high} m²/seat. {note}.",
                    zone=z["zone_id"],
                )
            elif m2ps > high * 1.6:
                report.info(
                    "AREA_ROOM_DENSITY",
                    f"{z['zone_id']} {z['name']}: {m2ps:.1f} m²/seat — larger than typical.",
                    "Confirm the room is not over-sized relative to its use.",
                    zone=z["zone_id"],
                )

    # ---- washrooms ------------------------------------------------------- #
    wash = by_type.get("washroom", [])
    report.metrics["washroom_zones"] = len(wash)
    if headcount:
        required = max(1, math.ceil(headcount / 25))
        report.metrics["washroom_wc_required_min"] = required
        fixtures = sum(z["capacity"] for z in wash)
        if not wash:
            report.err(
                "AREA_WASHROOM_MISSING",
                f"No washroom zone for {headcount} people.",
                "Confirm whether washrooms are provided by the building; if not, add them.",
            )
        elif fixtures and fixtures < required:
            report.warn(
                "AREA_WASHROOM_SHORT",
                f"{fixtures} washroom fixtures for {headcount} people; ~{required} W/C needed at 1:25.",
                "Add fixtures or confirm building-provided facilities in the brief.",
                evidence=f"fixtures={fixtures}, required≈{required}",
            )
        else:
            report.ok("AREA_WASHROOM", f"{fixtures or len(wash)} washroom provision for {headcount} people.")

    # ---- pantry ---------------------------------------------------------- #
    pantry = by_type.get("pantry", [])
    if headcount:
        p_seats = sum(z["capacity"] for z in pantry)
        if pantry and p_seats:
            report.metrics["pantry_seats"] = p_seats
            if p_seats < headcount * 0.05:
                report.warn(
                    "AREA_PANTRY_SMALL",
                    f"Pantry has {p_seats} seats for {headcount} people ({p_seats/headcount*100:.1f}%).",
                    "Aim for 8–15% seating plus standing leaners; food courts change this.",
                )
        elif pantry:
            report.info("AREA_PANTRY_NO_SEATS", "Pantry zone has no seat count.", "Add seats if the pantry is a social hub.")

    # ---- clear widths / heights / travel -------------------------------- #
    for z in zones:
        dw = z["door_width_mm"]
        if dw and dw < 900:
            report.err(
                "AREA_DOOR_WIDTH",
                f"{z['zone_id']} door width {dw} mm — below the 900 mm accessible minimum.",
                "Widen to 900 mm clear (1000 mm preferred for accessible routes).",
                zone=z["zone_id"],
            )
        cw = z["clear_width_mm"]
        if cw and cw < 1200:
            report.warn(
                "AREA_CORRIDOR_WIDTH",
                f"{z['zone_id']} clear width {cw} mm — below 1200 mm for a two-way office route.",
                "Target 1500–1800 mm; 1200 mm is the absolute minimum.",
                zone=z["zone_id"],
            )
        h = z["clear_height_m"]
        if h:
            if z["type"] in ("meeting", "boardroom", "training") and h < 2.6:
                report.warn(
                    "AREA_CEILING_HEIGHT",
                    f"{z['zone_id']} clear height {h:.2f} m — tight for a meeting room with AV.",
                    "Target 2.7–3.0 m; check beam and duct zones.",
                    zone=z["zone_id"],
                )
            elif z["type"] in ("workstation", "studio") and h < 2.6:
                report.warn(
                    "AREA_CEILING_HEIGHT",
                    f"{z['zone_id']} clear height {h:.2f} m — low for open office.",
                    "Target 2.8–3.2 m; confirm false-ceiling zone depth.",
                    zone=z["zone_id"],
                )
        travel = z["max_travel_m"]
        if travel and travel > 45:
            report.warn(
                "AREA_TRAVEL_DISTANCE",
                f"{z['zone_id']} travel distance {travel:.0f} m — check against NBC egress limits.",
                "45 m is the common sprinklered limit; 30 m unsprinklered. Confirm with the fire consultant.",
                zone=z["zone_id"],
            )

    # ---- daylight -------------------------------------------------------- #
    for z in ws + by_type.get("studio", []):
        if z["windows"] <= 0:
            if "borrowed" in (z["notes"] + " " + z["acoustic_note"]).lower():
                report.info(
                    "AREA_DAYLIGHT_BORROWED",
                    f"{z['zone_id']} {z['name']} relies on borrowed light.",
                    "Confirm the borrowed-light detail (glazed panel or clerestory) is drawn and specified.",
                    zone=z["zone_id"],
                )
            else:
                report.warn(
                    "AREA_DAYLIGHT",
                    f"{z['zone_id']} {z['name']} has no external window wall.",
                    "Rotate the bench, add borrowed light, or accept artificial-light-only with a WELL/LEED note.",
                    zone=z["zone_id"],
                )
    windowed = [z for z in ws if z["windows"] > 0]
    if ws and not windowed:
        report.warn("AREA_DAYLIGHT_NONE", "No workstation zone touches a window.", "Re-plan the perimeter band.")

    # ---- adjacency ------------------------------------------------------- #
    ids = {z["zone_id"] for z in zones}
    for z in zones:
        for adj in z["adjacency"]:
            if adj not in ids:
                report.warn(
                    "AREA_ADJACENCY_UNKNOWN",
                    f"{z['zone_id']} lists adjacency to {adj!r}, which is not in the schedule.",
                    "Fix the zone id or add the missing room.",
                    zone=z["zone_id"],
                )
        if z["type"] in NOISY:
            for adj in z["adjacency"]:
                target = next((t for t in zones if t["zone_id"] == adj), None)
                if target and target["type"] in FOCUS and not z["acoustic_note"]:
                    report.warn(
                        "AREA_ACOUSTIC_CONFLICT",
                        f"{z['zone_id']} ({z['type']}) is adjacent to focus zone {target['zone_id']} with no acoustic note.",
                        "Add an acoustic separation strategy (STC 45+ partition, buffer, door seals).",
                        zone=z["zone_id"],
                    )

    # ---- geometry for the 3D viewer ------------------------------------- #
    for z in zones:
        if z["w"] and z["d"] and abs(z["w"] * z["d"] - z["area_m2"]) > max(0.5, z["area_m2"] * 0.08):
            report.info(
                "AREA_GEOMETRY_MISMATCH",
                f"{z['zone_id']} rectangle {z['w']:.1f}×{z['d']:.1f} m = {z['w']*z['d']:.1f} m² but area is {z['area_m2']:.1f} m².",
                "Use an L-shaped polygon in plan.json if the room is not rectangular.",
                zone=z["zone_id"],
            )

    metrics: dict[str, Any] = {
        "zones": len(zones),
        "programmed_area_m2": programmed,
        "gross_area_m2": round(gross, 2) if gross else None,
        "coverage_pct": round(coverage * 100, 1) if coverage is not None else None,
        "circulation_pct": round(circ / gross * 100, 1) if gross else None,
        "workstation_seats": ws_seats,
        "meeting_seats": meeting_seats,
        "training_seats": training_seats,
        "headcount": headcount,
        "washroom_zones": len(wash),
    }
    report.metrics.update({k: v for k, v in metrics.items() if v is not None})
    return {"zones": zones, "metrics": metrics, "by_type": {k: [z["zone_id"] for z in v] for k, v in by_type.items()}}


def to_markdown(analysis: dict[str, Any], project_name: str = "") -> str:
    zones = analysis.get("zones", [])
    metrics = analysis.get("metrics", {})
    lines = ["# Area & layout schedule", ""]
    if project_name:
        lines += [f"**Project:** {project_name}", ""]
    if metrics:
        lines += ["## Summary", "", "| Metric | Value |", "| --- | --- |"]
        for k, v in metrics.items():
            if v is None:
                continue
            lines.append(f"| {k.replace('_', ' ')} | {v} |")
        lines.append("")
    lines += ["## Zones", "", "| ID | Space | Type | Area m² | Seats | Windows | Adjacency | Confidence |", "| --- | --- | --- | ---: | ---: | ---: | --- | --- |"]
    for z in zones:
        lines.append(
            f"| {z['zone_id']} | {z['name']} | {z['type']} | {z['area_m2']:,.1f} | {z['capacity'] or '—'} | "
            f"{z['windows'] or '—'} | {', '.join(z['adjacency']) or '—'} | {z['confidence']} |"
        )
    lines.append("")
    return "\n".join(lines)
