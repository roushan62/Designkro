# Architecture

How Designkro works, module by module. The engine is deliberately small, plain
and readable: 19 Python modules, standard library only, no framework, no
database, no cloud.

---

## 1. The shape

```
scripts/
  dk.py                  CLI shim: puts scripts/ on sys.path, calls dklib.cli.main
  dklib/
    __init__.py          version
    io_utils.py          JSON/YAML/CSV I/O, schema validation, HTML escaping
    project.py           project layout, discovery, template copy
    findings.py          severity plus stable finding codes
    styles.py            style-library loader
    concept.py           concept, area intents, palette
    areas.py             area-schedule review
    boq.py               BOQ and scope review
    photoreal.py         prompt layers, banned tokens, audit
    render_plan.py       shot list generation
    render_client.py     provider execution (optional)
    pptx.py              OOXML writer (deck, HTML deck)
    deck.py              slide selection and composition
    deliver.py           client ZIP, contact sheet, manifest
    plan_svg.py          dimensioned plan sheet
    model.py             plan.json to model.json
    html3d.py            browser 3D viewer
    sketchup.py          Ruby builder
    qc.py                the delivery gate
    cli.py               argparse wiring
assets/
  style-library/styles.json
  templates/brief.yaml, client.yaml, areas.csv, boq.csv
references/01..18
```

---

## 2. The data flow

```
brief.yaml, client.yaml, areas.csv, boq.csv, plan.json
     |
     +--> Project --> areas.review -----+
     |                                  |
     +--> concept ---> render_plan -----+--> findings --> QC report
                 |
                 +--> concept.json
                 +--> renders/plan.json
                 |
                 +--> deck + deliver + plan_svg + model
                          |
                          +--> proposal.pptx
                          +--> renders.zip
                          +--> plan.svg
                          +--> 3d-preview.html
```

Every artefact is derived from text inputs. There is no hidden state: delete
`out/` and `renders/plan.json`, re-run, and you get the same files back.

---

## 3. The modules

### `io_utils` — I/O and validation

- `load_json`, `save_json`, `load_yaml`, `load_csv`, `write_csv`.
- A YAML subset parser: maps, lists, scalars, quoted strings, block scalars,
  comments. It covers every template in the repo and fails with a line number.
- `schema_errors(data, required)` for a minimal contract check.
- `esc_html` for safe HTML in decks and contact sheets.

### `project` — layout and discovery

- `Project` resolves the standard paths: `brief.yaml`, `client.yaml`,
  `areas.csv`, `boq.csv`, `plan.json`, `concept.json`, `renders/`, `out/`.
- `copy_templates` scaffolds a new project from `assets/templates`.
- `discover_images` finds renders by shot id or zone id.
- `area_m2` and `capacity` helpers keep units consistent.

### `findings` — the contract

A finding is a severity, a stable code, a message and optional context.

Codes are stable and prefixed by domain: `BRIEF_*`, `AREA_*`, `BOQ_*`,
`CONCEPT_*`, `RENDER_*`, `IMAGE_*`, `DELIVERY_*`. A code is a promise: if it
appears in a report, it means the same thing in every project.

### `areas` — the plan review

Loads the schedule and checks:

| Family | What it catches |
| --- | --- |
| Reconciliation | Programme vs gross area; coverage outside 90–110% |
| Circulation | Share outside 15–35%; circulation without a zone |
| Density | m2 per seat outside 4–20 |
| Seats | Workstation seats below the headcount; spare seats |
| Meeting ratio | Meeting seats outside 8–30% of headcount |
| Washrooms | Fixtures below 1 per 25 people |
| Pantry | Missing or oversized |
| Widths | Corridor or door below 900 mm |
| Heights | Ceiling outside 2.4–6.0 m |
| Travel | A path over 45 m |
| Daylight | Focus rooms without windows or borrowed light |
| Adjacency | Noisy next to quiet without an acoustic note |
| Geometry | Overlaps, rooms outside the shell, duplicate ids |

Every finding carries the zone id so the fix is obvious.

### `boq` — the scope review

- Validates ids, descriptions, quantities, rates, zones.
- Builds the scope matrix: for every zone, the implied categories (from the
  space type) against the supplied categories (from the BOQ).
- Reports missing categories, unassigned items, unknown zones, unpriced lines.
- Computes cost per m2 and per sq ft against the Indian bands.

### `concept` — the idea

- Selects a style recipe (12 available) and composes a concept:
  big idea, tagline, narrative, principles, palette, lighting, FF&E, zoning
  moves, perimeter rule.
- Generates an area intent per zone: intent, key moves, materials, lighting,
  furniture, props, people, BOQ refs.
- Records assumptions and risks.
- Aligns with the BOQ: a category with no BOQ line becomes an assumption or a
  risk, never a silent value-add.

### `photoreal` — the prompt system

Five layers, one negative list:

| Layer | What it carries |
| --- | --- |
| Capture | Camera, lens, f-stop, height, verticals |
| Material truth | PBR, roughness, bump, grain, contact shadows |
| Light truth | Time, direction, source, falloff, exposure balance |
| Life and scale | People, props, wear, evidence of use |
| Finish | Editorial photography, render quality, colour grade |

`audit_prompt` checks for banned tokens with word boundaries, so clay plaster
does not trigger clay render. The banned list is the guardrail against cartoon,
block, balloon, toy, low-poly, CGI and the other tells.

### `render_plan` — the shot list

One hero shot per space, plus a detail shot where it sells the idea. Each shot
carries:

- zone id, space name and type, area;
- camera (lens, height, direction, framing);
- light (time, direction, source, quality);
- materials, furniture, props, people;
- positive prompt, negative prompt;
- acceptance criteria (geometry, materials, scale, light, photoreal, scope);
- BOQ references.

### `render_client` — execution (optional)

`manual`, `gemini`, `openai`, `command` providers. `--dry-run` prints the
payloads. Designkro does not require a provider: the studio can render anywhere
and drop the files into `renders/images/`.

### `pptx` — the deck writer

Raw OOXML: content types, package relationships, document properties,
presentation, slide masters, layouts, slides, media. No python-pptx, no
PowerPoint, no cloud. The same module writes `proposal.html`, so the story is
reviewable in a browser even if the PPTX cannot be opened.

### `deck` — composition

Selects slides from the data: cover, brief, insight, concept, strategy, heroes,
materials, light, area schedule, commercial, space studies, details, next steps.
Tracks used images so no render repeats. Falls back to a text study when an image
is missing.

### `deliver` — the ZIP

One folder per space, named files, a contact sheet, a manifest with SHA-256
hashes, and a readme that states the limitations. The archive is always written,
even with zero images (the gate warns instead of failing).

### `plan_svg` — the plan sheet

Shell, rooms, labels, areas, seats, doors, windows, dimensions, north arrow,
scale bar, title block, legend. Valid XML, opens in any browser or vector
editor.

### `model` and `html3d` — the browser 3D

`model.py` converts `plan.json` to `model.json` (or builds a schematic massing
from the area schedule). `html3d.py` writes a single HTML file with an embedded
three.js viewer: orbit, zoom, room labels, click-to-fly, night lighting, cutaway,
screenshot.

### `sketchup` — the Ruby builder

Writes `build_model.rb` and `model.json`. The Ruby builds the shell, walls,
glazing, floors, furniture massing, 3D labels and three camera scenes. It is a
massing model, and it says so.

### `qc` — the gate

Runs every review, counts severities, prints a report, writes `qc-report.md` and
`qc-report.json`, and exits 0 or 1. `--strict` treats warnings as failures.

---

## 4. Design decisions

### Why no dependencies?

Because a skill that needs `pip install` on a client laptop is a skill that does
not get used. The engine writes PPTX, ZIP, SVG and HTML directly, and the 3D
viewer is a single file with a CDN import.

### Why raw OOXML?

`python-pptx` is convenient but not always installed, and the sandbox that built
Designkro had neither it nor `openpyxl`. Writing the XML directly made the skill
self-contained and auditable: every slide is a few hundred lines of readable XML.

### Why a scope matrix instead of a checklist?

Because a checklist asks whether lighting was included, and a scope matrix says
that Zone Z07 implies seven categories, the BOQ supplies six, and greenery is
missing. The second question is the one that prevents a dispute.

### Why a shot list instead of a prompt generator?

Because a prompt is a means, not a deliverable. The shot list records what the
image must prove: geometry, materials, scale, light, photoreal, scope. That is
what a senior architect reviews.

### Why both a browser 3D and a SketchUp builder?

Because they answer different questions. The browser preview answers what it
feels like for a client with no software. The SketchUp builder answers whether
the design team can work with it. Both come from one `model.json`, so they
cannot disagree.

---

## 5. Extending the engine

| To add | Where |
| --- | --- |
| A style recipe | `assets/style-library/styles.json` |
| A finding code | the relevant module, `qc.py`, and a reference |
| A space type | `areas.TYPE_RULES` and `boq.TYPE_SCOPE` |
| A prompt layer | `photoreal.py` |
| A slide | `deck.py` and `pptx.py` |
| A provider | `render_client.py` |
| A validator check | `tools/validate_outputs.py` |

Keep the engine standard-library-only. Keep every new artefact a text file.
Keep every finding code stable.

---

## 6. Performance

The sample project (27 zones, 39 shots, 71 BOQ lines) runs the full pipeline in
under a second on a laptop, excluding image generation. The heaviest steps are
PPTX assembly (a few hundred KB of XML) and the 3D preview (about 60 KB of HTML
plus the model).

There is no cache and no database. Re-running is always safe.
