# 11 — SketchUp and the browser 3D preview

Clients increasingly expect to "walk" a space before it is built. Designkro gives
two routes: a real SketchUp model (via a Ruby builder) and a no-install browser
preview (via a single HTML file). Neither replaces a rendered image; both answer
the question "what does it feel like to stand in it?"

---

## 1. What each route is for

| Route | Best for | Limitations |
| --- | --- | --- |
| **SketchUp (`build_model.rb`)** | A real model the client's team can open, edit, section and export; coordination with other consultants. | Requires SketchUp. Cannot generate a binary `.skp` without it. Furniture is massing, not detailed. |
| **Browser preview (`3d-preview.html`)** | A client with no software; a quick review; a link you can send. | First load needs the three.js CDN (or a bundled copy). Massing + furniture, not a construction model. |
| **Rendered images** | The emotional sell; material, light and atmosphere. | Static; not interactive. |

Use all three. The render sells, the browser explains, the SketchUp model
coordinates.

---

## 2. The SketchUp hand-off

`dk sketchup` writes:

```
out/build_model.rb      Ruby script that builds the model
out/model.json          the same model as data
out/README-sketchup.txt plain-language instructions
```

To build the `.skp`:

1. Open SketchUp (Pro or Studio).
2. Window → Ruby Console.
3. `load '/path/to/out/build_model.rb'`
4. The model builds; three scenes are added: Hero, Plan, Entry.
5. File → Save As → `.skp`.
6. File → Export → 3D Model → `.dae` / `.obj` / `.fbx` (for other tools) or 2D
   Graphic → `.png` / `.pdf`.

The script builds:

- the shell and floor slab;
- walls at 120 mm thickness, full height;
- glazing on the window walls;
- room floors by type (carpet, timber, stone);
- furniture massing (desks, chairs, tables, sofas, counters, planters);
- 3D text labels with zone id, name and area;
- three camera scenes.

It does **not** build:

- detailed joinery, services, structure or sections;
- textures (SketchUp materials are colour only);
- a construction model.

Say this in the hand-off. A client who expects a detailed model will be
disappointed; a client who expects a massing will be delighted.

---

## 3. The browser preview

`dk web3d` writes a single `3d-preview.html` that embeds the model and a
three.js viewer. Features:

- orbit, pan, zoom (mouse and touch);
- room labels with id, name and area;
- click a room to fly to it and read its area, seats, height and BOQ refs;
- hero, plan and entry camera presets;
- toggle labels, ceiling, cutaway walls and night lighting;
- save a screenshot.

It is deliberately a **massing + furniture** model: enough to understand space,
light and sequence, not enough to set out a wall. The materials are procedural
canvas textures (wood grain, concrete, carpet, fabric), so it reads as a real
space rather than a grey box.

### The CDN dependency

The file loads three.js from jsDelivr the first time it is opened. If the client
is offline:

1. Download `three.module.js` and `OrbitControls.js` from the CDN.
2. Put them next to the HTML.
3. Change the import map to local paths.

Document this in the hand-off. Do not promise offline if you have not bundled
the library.

---

## 4. Which model does each use?

Both use `model.json`, generated from `plan.json`:

```json
{
  "units": "m",
  "shell": {"w": 56, "d": 52, "height": 3.2, "polygon": [[0,0],[56,0],[56,52],[0,52]]},
  "rooms": [
    {"zone_id": "Z01", "name": "Reception", "type": "reception",
     "polygon": [[0,0],[12,0],[12,12],[0,12]], "area_m2": 144, "capacity": 0,
     "height": 3.2, "windows": ["S"], "doors": ["N"], "boq_refs": ["B019"]}
  ],
  "furniture": [
    {"zone_id": "Z01", "kind": "reception_desk", "x": 6, "y": 1, "rot": 0,
     "w": 3, "d": 0.8, "h": 1.1}
  ]
}
```

If `plan.json` is missing, Designkro generates a **schematic** massing from the
area schedule and labels it as such. Never present a schematic as a measured
plan.

---

## 5. Improving the model

The default furniture placement is a starting point. To improve it:

- edit `model.json` directly (it is plain JSON);
- add `windows` and `doors` to each room so glazing and openings appear;
- adjust `height` per room (boardroom 3.2 m, washroom 3.0 m);
- add furniture instances with `kind` from the `FURNITURE` catalogue;
- re-run `dk web3d` and `dk sketchup`.

For a client-critical model, trace the real plan into `plan.json` first. A
beautiful viewer on a wrong plan is worse than no viewer.

---

## 6. Hand-off checklist

- [ ] `plan.json` is traced from the drawing, or clearly labelled schematic.
- [ ] Room heights, windows and doors are set.
- [ ] Furniture is placed at real dimensions.
- [ ] The browser preview opens and the room list works.
- [ ] The night and cutaway toggles work.
- [ ] The SketchUp script runs without errors.
- [ ] The README explains how to generate the `.skp` and export.
- [ ] The client is told what the model is and is not.
