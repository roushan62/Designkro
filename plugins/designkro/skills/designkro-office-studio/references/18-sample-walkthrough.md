# 18 — Sample walkthrough

A worked example, end to end, using `examples/sample-corporate-office`. Run it
once to see what "good" looks like, then adapt the pattern to a real project.

---

## 1. The project

| | |
| --- | --- |
| Project | Meridian Analytics — Gurugram HQ |
| Client | Meridian Analytics (data & analytics) |
| City | Gurugram |
| Area | 2,912 m² / 31,339 sq ft |
| People | 96 |
| Style | Biophilic Contemporary |
| Spaces | 27 zones, including reception, 4 workstation floors, boardroom, training, MD cabin, pantry, washrooms, server, store, wellness, phone booths |
| BOQ | 71 lines, ₹3.4 Cr concept estimate (indicative) |

The example ships with a traced `plan.json` and a generated `areas.csv` from the
same source (`build_fixture.py`), so the plan, the schedule and the 3D model
cannot disagree.

---

## 2. Run it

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

Expected:

```
Area & layout review: PASS (0 errors, 0 warnings, 5 ok)
BOQ & scope compliance: PASS (0 errors, 0 warnings, 1 ok)
concept: The Breathing Plan — Space, light and air in the right proportions.
shots: 39 across 27 zones
slides: 17
images in zip: 5
Designkro delivery gate: PASS (0 errors, 1 warning, 13 ok)
  IMAGE_PRIORITY_PARTIAL — 12 priority-1 spaces have no render; the brief is at
  stage concept, so the deck says so on its own slide.
```

The single warning is honest, not a defect: the example ships five real renders
and the other priority spaces are labelled visual in production. Set
`stage: issue` in `brief.yaml` and the same missing renders become an error —
which is exactly what you want before a client issue.

---

## 3. What to look at

### `out/areas.md`

- The summary: 2,912 m² programmed, 2,912 m² gross, 100% coverage, 25.3%
  circulation, 88 workstation seats.
- The zone table: 27 rows, each with type, area, seats, windows, adjacency.
- The findings: none. The plan reconciles, the density is 7.7 m²/seat, the
  washrooms meet the 1:25 rule, and no noisy room is adjacent to focus without
  an acoustic note.

### `out/boq.md`

- 71 lines, 69 in scope, ₹3.4 Cr, ₹10,717/m², ₹996/sq ft.
- The category table: joinery, flooring, electrical and HVAC dominate.
- The zone table: reception, workstations and boardroom carry the most value.
- The scope matrix: no gaps. Every implied category has a BOQ line.

### `concept.json` and `out/concept.md`

- Big idea: **The Breathing Plan**.
- Tagline: "Space, light and air in the right proportions."
- Narrative: a daylit focus band and a planted social core.
- 27 area intents, one per zone, each with key moves, materials, lighting,
  furniture, props and people.
- Material palette: 7 families, each with a spec and a BOQ status.
- Assumptions and risks: what is assumed, what is missing.

### `renders/plan.json` and `renders/render_prompts.md`

- 39 shots across 27 zones.
- Each shot has a camera, a light, materials, furniture, props, people, a
  positive prompt, a negative prompt, acceptance criteria and BOQ references.
- The prompts are long (2,000–3,000 characters) because they carry the five
  photoreal layers and the specific geometry.

### `out/proposal.pptx`

17 slides:

1. Cover with the reception render.
2. The brief in one page.
3. The design concept.
4. Spatial strategy.
5. Reception hero.
6. Workstation hero.
7. Boardroom hero.
8. Materiality.
9. Light.
10. Area schedule.
11. Commercial alignment.
12–15. Space studies (MD cabin, pantry, etc.).
16. Visuals in production — the priority spaces still to render.
17. Next steps.

Open it in PowerPoint, Keynote or Google Slides. Check that the images are
sharp, the text is legible and the story reads in eight minutes.

### `out/proposal.html`

The same story in a browser. Use it for a quick review or a screen share.

### `out/renders.zip`

- `00-contact-sheet.html` — open first.
- `manifest.json` — ids, titles, dimensions, SHA-256.
- `README.txt` — what the images are and are not.
- One folder per space, with the hero and detail renders.

### `out/plan.svg`

The area plan: shell, rooms, labels, areas, seats, doors, windows, dimensions,
north arrow, scale bar, title block and legend. Open it in a browser or a vector
editor. Check that the room labels match the schedule.

### `out/3d-preview.html`

Open it in a browser. Orbit, zoom, click a room, toggle the ceiling and the
cutaway, switch to night. This is the client's no-install 3D preview.

### `out/build_model.rb`

Open SketchUp, paste `load '/path/to/out/build_model.rb'` into the Ruby Console,
and the model builds. Save the `.skp`; export `.dae` or `.obj` if needed.

### `out/qc-report.md`

The gate report: 0 errors, 1 warning, 13 ok. The warning is the honest
visual-in-production note for the 12 priority spaces without a render. Read the
findings to see what was checked.

---

## 4. How to adapt it

1. **Replace the inputs.** Copy your `brief.yaml`, `client.yaml`, `areas.csv`,
   `boq.csv` and `plan.json` into a new folder.
2. **Run `ingest`.** Fix every error before you design.
3. **Run `concept`.** Then edit `concept.json` — the generated draft is
   scaffolding.
4. **Run `renders`.** Check the shot list: does every client-facing space have a
   hero? Is the camera eye-level? Is the light specific?
5. **Render.** Use your renderer; drop the files into `renders/images/` with the
   shot ids.
6. **Run `assemble`.** Open the deck, the ZIP, the plan, the 3D preview.
7. **Run `qc`.** Fix errors; explain warnings.
8. **Review.** Three people, 30 minutes, the agenda in
   `13-quality-gate-and-review.md`.

---

## 5. What the example teaches

- **The plan and the schedule agree.** They come from one source; the coverage is
  100%, not 97% or 103%.
- **The BOQ and the design agree.** Every implied category has a line; there are
  no orphan items.
- **The concept is specific.** "The Breathing Plan" could only belong to a
  client who needs calm, daylight and a social core.
- **The renders are planned, not guessed.** Each shot has a camera, a light, a
  material list, people, props and acceptance criteria.
- **The deck is a story.** Brief → insight → idea → plan → experience →
  commitment.
- **The handover is complete.** Deck, ZIP, plan, 3D, SketchUp, manifest, gate.

---

## 6. Common mistakes to avoid

| Mistake | Consequence | Fix |
| --- | --- | --- |
| Editing `concept.json` without re-running `renders` | The prompts still describe the old concept | Re-run `renders` after editing the concept. |
| Renaming renders without updating `plan.json` | The deck cannot find the images | Use the shot ids, or update the plan. |
| Running `assemble` before rendering | A text-only deck | Render first, or label the deck "visuals in production". |
| Ignoring `AREA_*` errors | A proposal for a plan that does not work | Fix the schedule before the concept. |
| Sending a deck with `RENDER_BANNED_TOKEN` | A cartoon in a client proposal | Fix the prompt and re-render. |
| Claiming the 3D preview is a construction model | A disappointed client | Say "design-intent massing". |
| Forgetting the exclusions | A commercial dispute | Put them on the commercial slide and in the ZIP readme. |

---

## 7. Walkthrough checklist

- [ ] The example runs from a clean folder.
- [ ] The area and BOQ checks pass with 0 errors.
- [ ] The concept is edited, not just generated.
- [ ] The shot list covers every client-facing space.
- [ ] The renders pass the photoreal score.
- [ ] The deck reads in eight minutes.
- [ ] The ZIP opens and the contact sheet works.
- [ ] The 3D preview opens in a browser.
- [ ] The SketchUp script runs.
- [ ] The gate passes.
