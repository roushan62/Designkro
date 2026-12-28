# Examples

Two ways to see Designkro work: a complete, runnable project, and a template you
can copy.

---

## `sample-corporate-office` — a full run

A fictional but realistic project, built to exercise every part of the pipeline.

| | |
| --- | --- |
| Project | Meridian Analytics — Gurugram HQ |
| Client | Meridian Analytics (data & analytics) |
| City | Gurugram, Haryana |
| Gross area | 2,912 m² / 31,339 sq ft (56 × 52 m shell) |
| People | 96 |
| Spaces | 27 zones across reception, four workstation floors, boardroom, training, MD cabin, cabins, pantry, breakouts, washrooms, server, store, wellness, phone booths, focus rooms and circulation |
| BOQ | 71 lines, ₹3.4 Cr concept estimate |
| Style | Biophilic contemporary |
| Concept | **The Breathing Plan** — space, light and air in the right proportions |
| Renders | 39 shots planned, 5 produced (reception, workstation A, boardroom, MD cabin, pantry) |
| Deck | 17 slides (includes a visual-in-production slide) |
| Gate | PASS — 0 errors, 1 warning, 13 ok (visual-in-production) |

### Run it

```bash
cd examples/sample-corporate-office

DK=../../plugins/designkro/skills/designkro-office-studio/scripts/dk.py

python3 $DK areas    --project .
python3 $DK boq      --project .
python3 $DK concept  --project . --style biophilic-contemporary
python3 $DK renders  --project .
python3 $DK assemble --project .
python3 $DK qc       --project .
```

Or, if you have not generated the concept and shot list yet:

```bash
python3 $DK all --project .
```

### What is in the folder

| File | What it is |
| --- | --- |
| `build_fixture.py` | Builds `plan.json` and `areas.csv` from one source of truth, so the plan and the schedule cannot disagree |
| `plan.json` | Traced geometry: shell, rooms, doors, windows, dimensions |
| `areas.csv` | Area schedule with type, capacity, adjacency, windows, widths, heights, travel, acoustic notes, confidence |
| `brief.yaml` | Project, client, area, people, style, goals, constraints, BOQ status |
| `client.yaml` | Brand, brand attributes, tone, people, decision-makers |
| `boq.csv` | 71 lines across 15 categories with zones, quantities, rates and scope |
| `concept.json` | The design concept: big idea, narrative, principles, palette, lighting, FF&E, zoning moves, 27 area intents, assumptions |
| `renders/images/` | Five real renders (1920 × 1080 JPEG) |
| `out/` | Generated: `proposal.pptx`, `proposal.html`, `renders.zip`, `plan.svg`, `3d-preview.html`, `build_model.rb`, `model.json`, `qc-report.*` |

`out/` and the render working files are generated and not tracked; re-running the
commands above recreates them in a few seconds.

### What to look at

1. **`out/areas.md`** — the plan reconciles at 100% coverage, 25.3% circulation,
   7.7 m² per seat, and no adjacency or acoustic conflicts.
2. **`out/boq.md`** — 71 lines, ₹3.4 Cr, ₹10,717/m², with a scope matrix that has
   no gaps.
3. **`out/concept.md`** — the big idea, the narrative, the palette and 27 area
   intents.
4. **`renders/render_prompts.md`** — 39 prompts, each with a camera, a light, a
   material list, people, props and acceptance criteria.
5. **`out/proposal.pptx`** — 17 slides: cover, brief, concept, strategy, three
   heroes, materiality, light, area schedule, commercial, four space studies,
   next steps.
6. **`out/renders.zip`** — the client set with a contact sheet and a manifest.
7. **`out/plan.svg`** — the dimensioned plan sheet.
8. **`out/3d-preview.html`** — the no-install browser 3D.
9. **`out/build_model.rb`** — the SketchUp builder.
10. **`out/qc-report.md`** — the delivery gate.

### Regenerating the fixture

`build_fixture.py` is the source of `plan.json` and `areas.csv`. If you change
the room data in it and re-run it, the plan, the schedule, the 3D model and the
deck all stay consistent:

```bash
python3 build_fixture.py
```

---

## Starting your own project

There is no second example folder because a Designkro project is just text
files. Scaffold one and fill it in:

```bash
DK=../../plugins/designkro/skills/designkro-office-studio/scripts/dk.py
python3 $DK init --project ../../my-project --client Acme \
      --project-name "Bengaluru HQ" --area 2800 --people 90
```

Then copy the structure of the sample:

- `plan.json` — trace your drawing (or use the schematic fallback).
- `areas.csv` — one row per zone, with the optional columns filled in.
- `boq.csv` — your BOQ, or leave it out for a concept-only proposal.
- `brief.yaml` / `client.yaml` — the client's words, not your assumptions.

For the full walkthrough, see
[references/18-sample-walkthrough.md](../plugins/designkro/skills/designkro-office-studio/references/18-sample-walkthrough.md).
