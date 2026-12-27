# Designkro

**The 2D-to-3D office studio for Claude Code.**

Give Designkro a 2D office layout, a client brief and — optionally — a BOQ. It
returns a senior-architect design concept, a checked area schedule, a
BOQ-aligned scope matrix, a photorealistic render shot list, a client proposal
deck, a render ZIP, and a browser 3D preview the client can open without
installing anything.

It is a Claude Code **skill**, not a service. It runs locally, on your machine,
with no API key and no cloud. The renders are yours to produce with whatever
renderer your studio already uses.

```
2D drawing  ─┐
Client brief ─┼──►  Concept ──► Area review ──► BOQ scope ──► Renders ──► Deck + ZIP + 3D
BOQ (opt.)  ─┘        │              │               │            │
                      └──────────────┴───────────────┴────────────┴──►  QC gate
```

---

## Why

Most "AI interior design" tools generate a picture. A studio needs something
harder: a design that survives the drawing, the brief, the BOQ, the fire
consultant and the client's first question — *"why does it cost that much?"*

Designkro is built around the things that make a proposal defensible:

- **The drawing is the contract.** Rooms, walls, doors and dimensions come from
  the layout. If a number is assumed, it is labelled.
- **The BOQ is the commercial truth.** A render may show an element only if it is
  in scope, or explicitly labelled as an option.
- **Photoreal or nothing.** Every prompt carries the same five layers — capture,
  material, light, life, finish — and the same negative list. No cartoon, no
  blocky furniture, no balloon shapes, no toy scale.
- **One idea, repeated.** A concept is a sentence a client can repeat, and three
  to five materials used consistently beat twenty materials used once.
- **Nothing leaves without the gate.** A written quality check with stable
  finding codes and an exit status.

The result is a proposal that reads like a senior architect wrote it, because
the judgement is yours and the discipline is built in.

---

## At a glance

| | |
| --- | --- |
| **Input** | 2D layout (PDF, DWG, image or CSV), client brief, project details, optional BOQ, optional reference images |
| **Output** | Client proposal PPTX + HTML, render ZIP, render shot list and prompts, area plan (SVG), browser 3D preview, SketchUp builder, QC report |
| **Spaces** | Reception, workstations, studios, cabins, MD cabin, meeting and boardrooms, training, pantry, breakouts, washrooms, phone booths, focus rooms, wellness, server, store, circulation — and any area in your layout |
| **Styles** | 12 recipes: warm-minimal, industrial-loft, biophilic-contemporary, heritage-craft, tech-forward, hospitality-lounge, boutique-brutalist, scandinavian-light, mid-century-modern, executive-classic, creative-studio, wellness-first |
| **Runtime** | Python 3.9+, standard library only |
| **Licence** | MIT |

---

## Install

### Claude Code plugin marketplace (recommended)

```bash
/plugin marketplace add roushan62/Designkro
/plugin install designkro@designkro
```

### Manual (personal skill)

```bash
git clone https://github.com/roushan62/Designkro.git
cp -r Designkro/plugins/designkro/skills/designkro-office-studio ~/.claude/skills/
```

### Project skill

```bash
cp -r Designkro/plugins/designkro/skills/designkro-office-studio \
      /path/to/your-project/.claude/skills/designkro-office-studio
```

### Verify

```bash
python3 ~/.claude/skills/designkro-office-studio/scripts/dk.py --version
# Designkro 1.0.0
```

Full instructions, Windows notes and troubleshooting:
[docs/INSTALL.md](docs/INSTALL.md).

---

## Quickstart

```bash
DK=~/.claude/skills/designkro-office-studio/scripts/dk.py

# 1. Scaffold a project
python3 $DK init --project ./my-office --client "Acme" --project-name "HQ" \
      --area 2800 --people 90 --city "Bengaluru"

# 2. Fill in brief.yaml, client.yaml, areas.csv, boq.csv, plan.json
#    (or point --areas at your drawing-derived schedule)

# 3. Check the plan and the commercial scope
python3 $DK areas --project ./my-office
python3 $DK boq   --project ./my-office

# 4. Generate the concept and the render shot list
python3 $DK concept --project ./my-office --style warm-minimal
python3 $DK renders --project ./my-office

# 5. Render the shots (your renderer), drop the files in renders/images/

# 6. Build everything and run the gate
python3 $DK assemble --project ./my-office
python3 $DK qc       --project ./my-office
```

Or the whole chain in one command:

```bash
python3 $DK all --project ./my-office --areas ./plan-areas.csv --boq ./boq.csv
```

---

## Commands

| Command | What it does |
| --- | --- |
| `dk init` | Scaffold a project folder from the templates |
| `dk ingest` | Copy inputs and run the area + BOQ checks |
| `dk areas` | Review the area schedule: reconciliation, density, seats, washrooms, pantry, widths, heights, daylight, adjacency, acoustics |
| `dk boq` | Review BOQ scope compliance and build the scope matrix |
| `dk concept` | Generate the design concept, area intents, palette and assumptions |
| `dk renders` | Build the shot list and the photoreal prompts |
| `dk render` | Execute the shot list through a provider (manual, Gemini, OpenAI, local command) |
| `dk assemble` | Build the deck, ZIP, 3D preview, SketchUp builder and plan sheet |
| `dk plan` | Write the dimensioned plan sheet (SVG) |
| `dk web3d` | Write the browser 3D preview |
| `dk sketchup` | Write the SketchUp Ruby builder |
| `dk zip` | Package renders into the client ZIP |
| `dk qc` | Run the delivery gate (exit 0 pass, 1 fail) |
| `dk report` | Write `qc-report.md` and `qc-report.json` |
| `dk all` | `ingest → concept → renders → assemble` |

`dk qc --strict` treats warnings as failures. `dk qc --json` emits a stable
report for CI.

---

## What you get

```
my-office/
  brief.yaml            client and project inputs
  client.yaml           brand, people, tone
  areas.csv             area schedule (one row per zone)
  boq.csv               bill of quantities (optional)
  plan.json             traced geometry for the plan sheet and 3D
  concept.json          the design concept
  renders/
    plan.json           the shot list
    render_prompts.md   the prompts, human-readable
    images/             your rendered images
  out/
    concept.md          the concept as a document
    areas.md            the area review
    boq.md              the BOQ and scope review
    proposal.pptx       the client proposal
    proposal.html       the same deck in a browser
    renders.zip         the client render set + contact sheet + manifest
    plan.svg            the dimensioned plan sheet
    3d-preview.html     the no-install browser 3D
    build_model.rb      the SketchUp builder
    model.json          the 3D model as data
    qc-report.md/.json  the delivery gate
```

---

## The proposal deck

Designkro writes OOXML directly — no PowerPoint, no python-pptx, no cloud. The
deck follows a six-beat narrative:

1. **Context** — cover and brief
2. **Insight** — what we heard
3. **Idea** — the concept
4. **Plan** — strategy, area schedule, plan
5. **Experience** — hero renders, space studies, materiality, light
6. **Commitment** — BOQ, phasing, next steps

Each space gets one image and one idea. If a space has no render yet, it gets a
text study — never a blank frame or a repeated image.

---

## The 3D

Two routes, one dataset:

- **`3d-preview.html`** — a single self-contained file with a three.js viewer.
  Orbit, zoom, click a room, read its area and seats, toggle the ceiling and the
  cutaway, switch to night lighting, save a screenshot. The client opens it in a
  browser; nothing to install.
- **`build_model.rb`** — a SketchUp Ruby builder that creates the shell, walls,
  glazing, room floors, furniture massing, 3D labels and three camera scenes.
  Paste it into SketchUp's Ruby Console and save the `.skp`.

Neither is a construction model. Both are honest about what they are, which is
the point.

---

## Example

`examples/sample-corporate-office` is a complete, runnable project:

| | |
| --- | --- |
| Project | Meridian Analytics — Gurugram HQ |
| Area | 2,912 m² / 31,339 sq ft |
| People | 96 |
| Spaces | 27 zones |
| BOQ | 71 lines, ₹3.4 Cr concept estimate |
| Concept | *The Breathing Plan* — biophilic contemporary |
| Renders | 39 shots planned, 5 produced |
| Deck | 17 slides (includes a visual-in-production slide) |
| Gate | PASS — 0 errors, 1 warning, 13 ok (visual-in-production) |

```bash
cd examples/sample-corporate-office
python3 ../../plugins/designkro/skills/designkro-office-studio/scripts/dk.py assemble --project .
```

See [examples/README.md](examples/README.md) and
[references/18-sample-walkthrough.md](plugins/designkro/skills/designkro-office-studio/references/18-sample-walkthrough.md).

---

## Documentation

| Doc | What is in it |
| --- | --- |
| [docs/INSTALL.md](docs/INSTALL.md) | Install, requirements, Windows, troubleshooting |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | How the pipeline works, module by module |
| [SKILL.md](plugins/designkro/skills/designkro-office-studio/SKILL.md) | The skill itself: non-negotiables, intake, decision rules |
| [references/](plugins/designkro/skills/designkro-office-studio/references) | 18-part knowledge base (3,500+ lines) |
| [references/07](plugins/designkro/skills/designkro-office-studio/references/07-render-prompt-system.md) | The render prompt system |
| [references/08](plugins/designkro/skills/designkro-office-studio/references/08-photorealism-guardrails.md) | The 15 tells of a fake render |
| [references/12](plugins/designkro/skills/designkro-office-studio/references/12-firm-research-profiles.md) | Space Matrix, Zyeta, Narsi, Padams, Cherry Hill, ANJ, Hill International |
| [references/17](plugins/designkro/skills/designkro-office-studio/references/17-indian-code-quick-reference.md) | Indian code and standards quick reference |

---

## Design principles

1. **Discipline over magic.** The pipeline is deterministic where it should be
   and judgement-based where it must be. No black box.
2. **Text is the source.** Every artefact is a readable file you can diff,
   audit and hand to a consultant.
3. **The renderer is replaceable.** Designkro writes the shot list; it does not
   care whether you use Midjourney, Gemini, OpenAI, ComfyUI, a render farm or a
   Photoshop compositing pass.
4. **Scope before beauty.** A render of something the client is not buying is a
   liability, not a sales tool.
5. **Honest deliverables.** Design intent is labelled as design intent. A massing
   model is labelled as a massing model. Assumptions are listed, not buried.
6. **Open by default.** MIT licence, no telemetry, no account, no cloud.

---

## Continuous integration

`docs/ci.yml.example` is a GitHub Actions workflow that compiles every module,
runs the sample pipeline on Python 3.9, 3.11 and 3.12, validates the generated
artefacts and uploads them. Copy it to `.github/workflows/ci.yml` to enable it
(your GitHub App needs the `workflows` permission).

## Contributing

Issues and pull requests are welcome. Before opening one:

- Run `python3 tools/validate_outputs.py <out-dir>` on a built project.
- Run the sample pipeline on your change.
- Keep the engine standard-library-only unless there is a strong reason.
- Add a reference or a test for any new finding code.

Please read the non-negotiables in `SKILL.md` first; they are the design
contract.

---

## Licence

MIT. See [LICENSE](LICENSE).

The example renders are AI-generated sample imagery. Third-party tools and
repositories referenced in the documentation remain under their own licences.
