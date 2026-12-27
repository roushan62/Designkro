#!/usr/bin/env python3
"""Build the sample project's plan.json and areas.csv from one source of truth.

Run from this folder:  python3 build_fixture.py
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

# (zone_id, name, type, x, y, w, d, capacity, windows, doors, adjacency, notes)
ROOMS = [
    ("Z01", "Reception", "reception", 0, 0, 12, 12, 0, ["S"], ["N"], ["Z02", "Z03"], "Fluted oak desk, brass brand wall, lounge"),
    ("Z02", "Waiting lounge", "waiting", 12, 0, 8, 12, 4, ["S"], ["N"], ["Z01", "Z03"], "Two sofas, low table, rug"),
    ("Z03", "Workstation A", "workstation", 20, 0, 16, 12, 26, ["S", "E"], ["N"], ["Z01", "Z04", "Z06"], "Benching clusters of 6-8"),
    ("Z04", "Pantry", "pantry", 36, 0, 8, 12, 20, ["S", "E"], ["N"], ["Z03", "Z05"], "Counter, communal table, coffee bar; acoustic lobby to Z03"),
    ("Z05", "Breakout", "breakout", 44, 0, 8, 12, 10, ["S", "E"], ["N"], ["Z04"], "Soft seating and writable wall"),
    ("Z06", "Workstation B", "workstation", 0, 12, 20, 8, 20, ["W"], ["E"], ["Z03", "Z07"], "Benching with sit-stand at 30%"),
    ("Z07", "Meeting 1", "meeting", 20, 12, 6, 8, 8, [], ["S"], ["Z06", "Z08"], "Display wall, acoustic panels"),
    ("Z08", "Meeting 2", "meeting", 26, 12, 6, 8, 6, [], ["S"], ["Z07", "Z09"], "Small meeting room"),
    ("Z09", "Boardroom", "boardroom", 32, 12, 12, 8, 14, [], ["S"], ["Z08", "Z10"], "Walnut table, brand wall, credenza"),
    ("Z10", "MD cabin", "md_cabin", 44, 12, 8, 8, 0, ["E"], ["S"], ["Z09"], "Desk, lounge, 4-seat table"),
    ("Z11", "Washrooms", "washroom", 20, 20, 6, 10, 6, [], ["N"], ["Z25"], "Gents and ladies, stone vanity"),
    ("Z12", "Server room", "server", 26, 20, 4, 10, 0, [], ["N"], ["Z25"], "Racks, UPS, dedicated cooling"),
    ("Z13", "Store", "store", 30, 20, 3, 10, 0, [], ["N"], ["Z25"], "Stationery and AV"),
    ("Z14", "Wellness room", "wellness", 33, 20, 4, 10, 0, [], ["N"], ["Z25"], "Recliner, dimmable light, lockable"),
    ("Z15", "Phone booths", "phone_booth", 37, 20, 3, 10, 3, [], ["N"], ["Z25"], "Three acoustic pods"),
    ("Z16", "Workstation C", "workstation", 0, 30, 16, 9, 20, ["W"], ["S"], ["Z06", "Z20"], "Benching, acoustic screens"),
    ("Z17", "Design studio", "studio", 16, 30, 12, 9, 12, [], ["S"], ["Z16", "Z18"], "Long tables, pin-up wall; borrowed light from Z16"),
    ("Z18", "Training room", "training", 28, 30, 12, 9, 24, [], ["S"], ["Z17", "Z21"], "Modular tables, writing wall"),
    ("Z19", "Manager cabins", "cabin", 40, 30, 12, 9, 0, ["E"], ["S"], ["Z10", "Z22"], "Four cabins of 27 m2"),
    ("Z20", "Workstation D", "workstation", 0, 39, 20, 9, 22, ["W", "N"], ["S"], ["Z16", "Z21"], "Benching and project tables"),
    ("Z21", "Meeting 3", "meeting", 20, 39, 8, 9, 10, [], ["S"], ["Z18", "Z20"], "Display wall and acoustic panels"),
    ("Z22", "Focus room", "focus", 28, 39, 8, 9, 10, [], ["S"], ["Z19", "Z23"], "Library setting, task lights"),
    ("Z23", "Breakout 2", "breakout", 36, 39, 8, 9, 8, [], ["S"], ["Z22", "Z24"], "Soft seating and planters; acoustic canopy to Z22"),
    ("Z24", "Store 2", "store", 44, 39, 8, 9, 0, [], ["S"], ["Z23"], " AV and pantry overflow"),
]

CIRC = [
    ("Z25", "Main spine", "circulation", [[52, 0], [56, 0], [56, 52], [0, 52], [0, 48], [52, 48]],
     "Perimeter spine, lift lobby and north gallery"),
    ("Z26", "Core west lobby", "circulation", [[0, 20], [20, 20], [20, 30], [0, 30]], "Lift lobby and waiting"),
    ("Z27", "Core east lobby", "circulation", [[40, 20], [52, 20], [52, 30], [40, 30]], "Service lobby"),
]

SHELL_W, SHELL_D = 56.0, 52.0


def main() -> None:
    plan_rooms = []
    csv_rows = []
    for zid, name, rtype, x, y, w, d, cap, windows, doors, adj, notes in ROOMS:
        area = round(w * d, 2)
        poly = [[x, y], [x + w, y], [x + w, y + d], [x, y + d]]
        plan_rooms.append({
            "zone_id": zid, "name": name, "type": rtype, "polygon": poly,
            "area_m2": area, "capacity": cap, "height": 3.2,
            "windows": windows, "doors": doors,
            "confidence": "measured", "source_ref": "A-101 rev C",
        })
        csv_rows.append({
            "zone_id": zid, "name": name, "type": rtype, "floor": "L3",
            "area_m2": area, "capacity": cap,
            "adjacency": ";".join(adj), "windows": len(windows),
            "window_wall": ";".join(windows), "door_width_mm": 1200 if rtype in ("boardroom", "reception", "md_cabin") else 1000,
            "clear_width_mm": 1800, "clear_height_m": 3.2, "max_travel_m": 32,
            "acoustic_note": (
                "STC 45+ partition" if rtype in ("meeting", "boardroom", "md_cabin", "cabin", "training")
                else ("Acoustic lobby / canopy" if "acoustic" in notes.lower() else "")
            ),
            "notes": notes, "source_ref": "A-101 rev C", "confidence": "measured",
            "x": x, "y": y, "w": w, "d": d,
        })
    for zid, name, rtype, poly, notes in CIRC:
        area = round(abs(sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly))) / 2), 2)
        plan_rooms.append({
            "zone_id": zid, "name": name, "type": rtype, "polygon": poly,
            "area_m2": area, "capacity": 0, "height": 3.2,
            "windows": [], "doors": [], "confidence": "measured", "source_ref": "A-101 rev C",
        })
        csv_rows.append({
            "zone_id": zid, "name": name, "type": rtype, "floor": "L3",
            "area_m2": area, "capacity": 0, "adjacency": "", "windows": 0,
            "window_wall": "", "door_width_mm": 0, "clear_width_mm": 1800,
            "clear_height_m": 3.2, "max_travel_m": 40, "acoustic_note": "",
            "notes": notes, "source_ref": "A-101 rev C", "confidence": "measured",
            "x": "", "y": "", "w": "", "d": "",
        })

    plan = {
        "units": "m",
        "shell": {"w": SHELL_W, "d": SHELL_D, "polygon": [[0, 0], [SHELL_W, 0], [SHELL_W, SHELL_D], [0, SHELL_D]]},
        "north_angle_deg": 0,
        "note": "Traced from drawing A-101 rev C. Verify on site before construction.",
        "rooms": plan_rooms,
    }
    (HERE / "plan.json").write_text(json.dumps(plan, indent=2), encoding="utf-8")

    fields = ["zone_id", "name", "type", "floor", "area_m2", "capacity", "adjacency", "windows",
              "window_wall", "door_width_mm", "clear_width_mm", "clear_height_m", "max_travel_m",
              "acoustic_note", "notes", "source_ref", "confidence", "x", "y", "w", "d"]
    with (HERE / "areas.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(csv_rows)

    total = sum(r["area_m2"] for r in csv_rows)
    print(f"rooms={len(csv_rows)} total={total:.1f} m2 shell={SHELL_W*SHELL_D:.1f} m2")


if __name__ == "__main__":
    main()
