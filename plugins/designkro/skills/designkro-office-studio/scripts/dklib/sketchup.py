"""SketchUp output: a Ruby builder script + a plain-language hand-off.

Designkro cannot write a binary ``.skp`` without SketchUp installed — no
open-source writer exists and inventing one would be a liability.  What it *can*
do is emit a Ruby script that builds the exact same massing, furniture and
scenes inside SketchUp in one click, and exports ``.skp`` / ``.dae`` / ``.obj``
/ ``.fbx`` from there.  That is the honest, professional hand-off.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from . import io_utils as io
from .model import build_model

RUBY_HEADER = '''# ---------------------------------------------------------------------------
# Designkro — generated SketchUp builder
# Project : {project}
# Client  : {client}
# Style   : {style}
# Units   : metres (converted to inches for SketchUp)
# Run     : open SketchUp > Window > Ruby Console > load this file
# ---------------------------------------------------------------------------
require 'sketchup.rb'

module Designkro
  MODEL = Sketchup.active_model
  ENTS  = MODEL.active_entities
  IN    = 39.3700787401575   # metres -> inches

  def self.m(v); v.to_f * IN; end

  def self.layer(name)
    l = MODEL.layers[name] || MODEL.layers.add(name)
    l
  end

  def self.mat(name, hex)
    m = MODEL.materials[name]
    return m if m
    m = MODEL.materials.add(name)
    c = hex.to_s.sub('#','')
    m.color = Sketchup::Color.new(c[0,2].hex, c[2,2].hex, c[4,2].hex)
    m.alpha = 1.0
    m
  end

  def self.face(pts, z = 0.0)
    p = pts.map {{ |x, y| [m(x), m(y), m(z)] }}
    ENTS.add_face(p)
  end

  def self.box(cx, cy, z0, w, h, d, rot, material)
    ca = Math.cos(rot); sa = Math.sin(rot)
    pts = [[-w/2, -d/2], [w/2, -d/2], [w/2, d/2], [-w/2, d/2]].map do |x, y|
      [cx + x*ca - y*sa, cy + x*sa + y*ca]
    end
    f = face(pts, z0)
    f.pushpull(m(h))
    f.material = material
    f.back_material = material
    f
  end

  def self.wall(x1, y1, x2, y2, h, t, material)
    dx = x2 - x1; dy = y2 - y1
    len = Math.hypot(dx, dy)
    return if len < 0.05
    nx = -dy / len * t / 2.0
    ny =  dx / len * t / 2.0
    poly = [[x1+nx, y1+ny], [x2+nx, y2+ny], [x2-nx, y2-ny], [x1-nx, y1-ny]]
    f = face(poly, 0.0)
    f.pushpull(m(h))
    f.material = material
    f.back_material = material
    f
  end

  def self.text(str, x, y, z, size, material)
    t = ENTS.add_3d_text(str, false, m(size), 0.5, [m(x), m(y), m(z)], [m(1),0,0], [0,m(1),0])
    t.material = material if t
    t
  rescue StandardError => e
    nil
  end

  def self.scene(name, eye, target)
    cam = Sketchup::Camera.new([m(eye[0]), m(eye[1]), m(eye[2])], [m(target[0]), m(target[1]), m(target[2])], [0,0,1])
    page = MODEL.pages.add(name)
    page.camera = cam
    page
  end
end

MODEL.start_operation("Designkro build", true)
'''

RUBY_FOOTER = '''
MODEL.commit_operation
puts "Designkro: model built. #{MODEL.entities.length} entities."
puts "To export: File > Export > 3D Model (.skp / .dae / .obj / .fbx) or 2D Graphic (.png / .pdf)."
'''


def _ruby_str(s: str) -> str:
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'


def build_script(model: dict[str, Any], project, concept: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append(RUBY_HEADER.format(
        project=project.project_name, client=project.client_name,
        style=concept.get("style_name", ""),
    ))

    # layers
    for lname in ("DK-SLAB", "DK-WALLS", "DK-GLAZING", "DK-FURNITURE", "DK-LABELS", "DK-SITE"):
        lines.append(f"Designkro.layer({_ruby_str(lname)})")

    # materials
    mats = {
        "DK-SLAB": "#B9B3A8", "DK-WALL": "#F2EEE6", "DK-GLAZING": "#BFD4DE",
        "DK-WOOD": "#A97C4E", "DK-WOOD-DARK": "#6B4A32", "DK-FABRIC": "#6E6A5E",
        "DK-FABRIC-GREEN": "#6E7F5E", "DK-METAL": "#3A3D40", "DK-STONE": "#CFC9BE",
        "DK-GREEN": "#4F6B45", "DK-BLACK": "#1B1C1E", "DK-CARPET": "#8F8A80",
        "DK-LEATHER": "#3A2C22", "DK-WHITE": "#E8E4DC",
    }
    for name, hexv in mats.items():
        lines.append(f"Designkro.mat({_ruby_str(name)}, {_ruby_str(hexv)})")

    lines.append("")
    lines.append("# ---- site & slab ----")
    shell = model.get("shell", {})
    poly = shell.get("polygon") or []
    if len(poly) >= 3:
        pts = ", ".join(f"[{x}, {y}]" for x, y in poly)
        lines.append(f"f = Designkro.face([{pts}], 0.0)")
        lines.append('f.material = Designkro.mat("DK-SLAB", "#B9B3A8")')
        lines.append('f.back_material = f.material')
        lines.append("Designkro.layer('DK-SLAB')")

    lines.append("")
    lines.append("# ---- rooms, walls, glazing ----")
    for r in model.get("rooms", []):
        rp = r.get("polygon") or []
        if len(rp) < 3:
            continue
        lines.append(f"# {r.get('zone_id')} {r.get('name')} — {r.get('area_m2', 0):.1f} m²")
        pts = ", ".join(f"[{x}, {y}]" for x, y in rp)
        lines.append(f"floor = Designkro.face([{pts}], 0.02)")
        floor_mat = "DK-CARPET" if r.get("type") in ("workstation", "focus") else ("DK-STONE" if r.get("type") in ("washroom", "pantry") else "DK-WOOD")
        lines.append(f"floor.material = Designkro.mat({_ruby_str(floor_mat)}, '#000000')")
        h = float(r.get("height") or 3.2)
        for i in range(len(rp)):
            a = rp[i]
            b = rp[(i + 1) % len(rp)]
            lines.append(
                f"Designkro.wall({a[0]}, {a[1]}, {b[0]}, {b[1]}, {h}, 0.12, Designkro.mat('DK-WALL', '#F2EEE6'))"
            )
        for side in r.get("windows", []):
            xs = [p[0] for p in rp]
            ys = [p[1] for p in rp]
            x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
            s = str(side).upper()
            if s.startswith("N"):
                wx1, wy1, wx2, wy2 = x0, y1, x1, y1
            elif s.startswith("S"):
                wx1, wy1, wx2, wy2 = x0, y0, x1, y0
            elif s.startswith("E"):
                wx1, wy1, wx2, wy2 = x1, y0, x1, y1
            else:
                wx1, wy1, wx2, wy2 = x0, y0, x0, y1
            length = ((wx2 - wx1) ** 2 + (wy2 - wy1) ** 2) ** 0.5
            ang = math.atan2(wy2 - wy1, wx2 - wx1)
            cx = (wx1 + wx2) / 2
            cy = (wy1 + wy2) / 2
            lines.append(
                f"Designkro.box({cx}, {cy}, 0.15, {length}, {h*0.62:.2f}, 0.04, {-ang}, Designkro.mat('DK-GLAZING', '#BFD4DE'))"
            )
        cx = sum(p[0] for p in rp) / len(rp)
        cy = sum(p[1] for p in rp) / len(rp)
        label = f"{r.get('zone_id')} {r.get('name')} {r.get('area_m2', 0):.0f}m2"
        lines.append(f"Designkro.text({_ruby_str(label)}, {cx}, {cy}, 0.05, 0.18, Designkro.mat('DK-BLACK', '#1B1C1E'))")

    lines.append("")
    lines.append("# ---- furniture ----")
    mat_for = {
        "desk": "DK-WOOD", "sitstand_desk": "DK-WOOD", "chair": "DK-FABRIC", "exec_chair": "DK-LEATHER",
        "meeting_table": "DK-WOOD", "boardroom_table": "DK-WOOD-DARK", "round_table": "DK-WOOD",
        "sofa": "DK-FABRIC", "lounge_chair": "DK-FABRIC", "counter": "DK-STONE", "stool": "DK-WOOD",
        "planter": "DK-GREEN", "screen": "DK-FABRIC-GREEN", "locker": "DK-METAL", "booth": "DK-FABRIC-GREEN",
        "bed": "DK-FABRIC", "credenza": "DK-WOOD-DARK", "whiteboard": "DK-WHITE",
        "reception_desk": "DK-WOOD-DARK", "table": "DK-WOOD", "rack": "DK-METAL", "shelf": "DK-WOOD-DARK",
        "vanity": "DK-STONE", "wc": "DK-WHITE", "sun_seat": "DK-FABRIC",
    }
    for f in model.get("furniture", []):
        kind = f.get("kind", "")
        mname = mat_for.get(kind, "DK-FABRIC")
        lines.append(
            f"Designkro.box({f.get('x', 0)}, {f.get('y', 0)}, 0.0, {f.get('w', 1)}, {f.get('h', 1)}, {f.get('d', 1)}, {f.get('rot', 0)}, Designkro.mat({_ruby_str(mname)}, '#000000'))"
        )

    lines.append("")
    lines.append("# ---- scenes ----")
    W = float(shell.get("w") or 40)
    D = float(shell.get("d") or 25)
    scenes = [
        ("Hero", [W * 0.5, D * 1.45, D * 1.7], [W * 0.5, 0, D * 0.5]),
        ("Plan", [W * 0.5, D * 1.8, 0.01], [W * 0.5, D * 0.5, 0]),
        ("Entry", [W * 0.5, -D * 0.35, 1.6], [W * 0.5, D * 0.5, 1.4]),
    ]
    for name, eye, target in scenes:
        lines.append(f"Designkro.scene({_ruby_str(name)}, [{eye[0]:.2f}, {eye[1]:.2f}, {eye[2]:.2f}], [{target[0]:.2f}, {target[1]:.2f}, {target[2]:.2f}])")

    lines.append(RUBY_FOOTER)
    return "\n".join(lines)


def write_sketchup(project, analysis: dict[str, Any], concept: dict[str, Any], out_dir: str | None = None) -> dict[str, str]:
    model = build_model(project, analysis, concept)
    out = Path(out_dir or project.out_dir)
    io.ensure_dir(out)
    script = build_script(model, project, concept)
    rb = io.write_text(out / "build_model.rb", script)
    mj = io.write_text(out / "model.json", json.dumps(model, indent=2, ensure_ascii=False))

    readme = f"""DESIGNKRO — SKETCHUP HAND-OFF
{project.project_name} · {project.client_name}

WHAT IS IN THIS FOLDER
  build_model.rb   Ruby script that builds the model in SketchUp
  model.json       the same model as data (for Revit/ Rhino/ Blender/ Archicad pipelines)

HOW TO BUILD THE .SKP
  1. Open SketchUp (Pro or Studio; Make works but cannot export .skp on newer versions).
  2. Window > Ruby Console.
  3. Paste:  load '{rb.as_posix()}'
     (or drag the file into the console)
  4. The model builds in a few seconds. Scenes 'Hero', 'Plan' and 'Entry' are added.
  5. File > Save As -> your project .skp
  6. File > Export > 3D Model -> .dae / .obj / .fbx  (for other tools)
     File > Export > 2D Graphic -> .png / .pdf       (for presentations)

WHAT THIS MODEL IS
  A design-intent massing: walls, glazing, floors, furniture and room labels,
  at real-world scale. It is NOT a construction model. Do not use it for
  setting out, services coordination or quantity take-off.

IF THE MODEL LOOKS WRONG
  The geometry comes from plan.json (or an auto-generated schematic if no
  plan.json was supplied). Check the plan in out/plan.svg first, correct
  plan.json, then re-run:  python3 dk.py sketchup --project <folder>
"""
    io.write_text(out / "README-sketchup.txt", readme)
    return {"rb": str(rb), "model_json": str(mj), "readme": str(out / "README-sketchup.txt")}
