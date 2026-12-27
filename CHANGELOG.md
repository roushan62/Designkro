# Changelog

All notable changes to Designkro are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/).

## [1.0.0] — 2026-12-27

First public release.

### Added

- **Claude Code skill** `designkro-office-studio` with a 10-point non-negotiable
  code, intake rules, a 14-command CLI and a quality gate.
- **Engine** (`scripts/dklib`) — 19 modules, standard library only:
  - `project` / `io_utils` — project layout, YAML/JSON/CSV I/O, schema validation.
  - `areas` — area-schedule review: reconciliation, circulation, density, seats,
    meeting ratio, washrooms, pantry, widths, heights, travel, daylight,
    adjacency, acoustics, overlaps, out-of-shell rooms.
  - `boq` — BOQ and scope review: ids, quantities, rates, zones, scope matrix,
    cost per m².
  - `styles` / `concept` — 12 style recipes, a concept system, 27 area intents,
    material palette, assumptions and risks.
  - `photoreal` / `render_plan` — the five-layer photoreal prompt system, the
    banned-token audit, a shot list per zone with camera, light, materials,
    furniture, props, people, acceptance criteria and BOQ references.
  - `render_client` — optional provider execution (manual, Gemini, OpenAI,
    local command) with a dry-run mode.
  - `pptx` / `deck` — a 17-slide client proposal written as raw OOXML (no
    python-pptx dependency), with a matching HTML deck.
  - `deliver` — the client render ZIP with a contact sheet, manifest and
    SHA-256 hashes.
  - `plan_svg` — a dimensioned plan sheet (SVG) with a title block and legend.
  - `model` / `html3d` — a single-file three.js browser preview with room
    labels, click-to-fly, night lighting, cutaway and a screenshot button.
  - `sketchup` — a SketchUp Ruby builder and `model.json`.
  - `qc` — the delivery gate with stable finding codes and exit status.
- **Knowledge base** — 18 references (3,500+ lines): intake, client research,
  concept, space planning, materiality, lighting, render prompts, photorealism
  guardrails, BOQ compliance, deliverables, SketchUp/3D, firm research,
  quality gate, installation, cost and programme, ecosystem research, Indian
  code quick reference, sample walkthrough.
- **Example project** — Meridian Analytics, Gurugram HQ: 2,912 m², 96 people,
  27 zones, 71-line BOQ, 5 real renders, a 17-slide deck, a 3D preview and a
  SketchUp builder.
- **Plugin manifests** for the Claude Code marketplace (`.claude-plugin/`).
- **CI workflow** (`docs/ci.yml.example`) that compiles every module, runs the
  sample pipeline on Python 3.9/3.11/3.12 and validates the generated
  artefacts. Copy it to `.github/workflows/ci.yml` to enable Actions.
- **Validator** (`tools/validate_outputs.py`) for PPTX, ZIP, SVG, HTML and the
  QC report.

### Notes

- The pipeline is deterministic where it should be (areas, BOQ, deck, ZIP, 3D)
  and judgement-based where it must be (concept, space planning, materiality).
- Renders are produced by the studio's own renderer; Designkro writes the shot
  list and prompts and accepts any provider or manual workflow.
