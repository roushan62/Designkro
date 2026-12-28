# 16 — Ecosystem research: what exists, what we learned

Designkro was built after reviewing the Claude/agent skill ecosystem for
architecture and interior design. This reference records what is out there, what
each approach teaches, and where Designkro deliberately differs.

Research date: December 2026. Repositories and prices change; verify before
quoting.

---

## 1. The landscape

| Skill / repo | What it does | Strength | Gap it leaves |
| --- | --- | --- | --- |
| **Anthropic official skills** (`pptx`, `xlsx`, `pdf`, `canvas`, `brand-guidelines`) | Document and presentation generation | Reliable, well-documented, broad | No spatial or design judgement; no rendering |
| **3Dstudio AI Render** (`sickn33/agentic-awesome-skills`) | Hosted MCP renderer: sketch/plan/photo/model → photoreal render | Keeps the source geometry and camera; edit chain; 4K | Hosted, credit-based; no BOQ, no proposal, no area check |
| **each::labs architecture-rendering** | Prompt-based photoreal renders via each::sense | Simple API; exterior/interior/sketch modes | Prompt-only; no drawing fidelity, no scope lock |
| **Snega90 / Claude-Skill-for-Sketch-to-Photorealistic-Render** | Gemini image model; keeps the drawing frame; comparison sheet; cost gates | Drawing fidelity, cost discipline, 1K draft → 4K finish | Single image at a time; no area/BOQ/deck pipeline |
| **brittiaa / home-3d-planner-skill** | Walkable three.js home model in one HTML; 30+ interior-design rules; headless checks | Rules with sources; furniture from photos; verification | Residential, not corporate; no BOQ; no proposal |
| **Mhrnqaruni / architectural-concept-design** | JSON design model → DXF/PDF drawings, furnished 3D HTML, area schedule; rule checks | One source of truth; buildable drawings; agent-friendly schema | Building-scale concept, not a corporate fit-out; no render prompts or deck |
| **prorenderbureau / scene-agent-skills** | 20 skills: 16 render styles, camera matching, Corona scripts, plan→IFC, delivery checks | Deep rendering craft; camera fit; style recipes; packaging | Tool-specific (3ds Max/Corona, IFC); no client proposal or BOQ |
| **curiositech / interior-design-expert** | Advisory: space planning, Munsell colour, IES lighting, anti-patterns | Strong design knowledge; concise | Advisory only; no deliverables |
| **interior-design plugin** (`schedule-creator`, `moodboard-pdf`) | FF&E schedule as Excel; mood board as PDF | Useful studio deliverables | No renders, no 3D, no BOQ compliance |
| **zyliu0 / interior-vibing** | Reads a room photo, plans a redesign, renders via Gemini | Photo-to-redesign workflow | Residential; no drawing fidelity |
| **MeltFlex AI skill pack** | Room photo → render inside Claude Code | Low friction; credits | Residential; vendor lock-in |

---

## 2. What each approach teaches

### From the renderers (3Dstudio, each::labs, Snega90)
- **Keep the source geometry.** A render that ignores the drawing is
  illustration, not design.
- **One image at a time, with a comparison sheet.** The client can see what
  changed.
- **Cost gates.** Draft at low resolution; finish once; never re-bill a 4K
  image for a revision.
- **A named render id and an edit chain.** Traceability matters.

### From the planners (brittiaa, Mhrnqaruni)
- **One source of truth.** The drawing, the model and the schedule must come
  from the same data.
- **Rules with sources.** A clearance without a source is an opinion.
- **Headless checks.** If a rule can be checked without a browser, check it in
  CI.

### From the render craft (prorenderbureau)
- **Style recipes, not adjectives.** Materials, lighting, camera and finishing,
  specified.
- **Camera matching.** A render from the wrong camera is a different building.
- **Delivery checks.** Decode the image, hash it, package it with relative
  paths.

### From the advisors (curiositech, interior-design plugin)
- **Design knowledge is the product.** Colour notation, lighting targets and
  anti-patterns are what a senior architect carries.
- **Schedules are deliverables.** An FF&E schedule is as valuable as a render.

### From the official skills (Anthropic)
- **Documents are a solved problem.** Use `pptx`, `xlsx`, `pdf` where they fit.
- **Skills should be folders.** A skill is a directory with a `SKILL.md`, not a
  monolith.

---

## 3. The gaps

Across the ecosystem, five gaps repeat:

1. **No scope lock.** Renderers and prompt skills do not know the BOQ. They will
   happily render a marble reception for a laminate budget.
2. **No client narrative.** Most skills produce an image or a schedule, not a
   proposal that a client can approve.
3. **No area discipline.** Few skills reconcile the programme to the floor
   plate, or check density, egress and washrooms.
4. **No handover.** Even fewer produce a ZIP, a plan sheet, a browser 3D and a
   SketchUp model from one dataset.
5. **No photoreal gate.** "Photorealistic" is a word in the prompt; it is not a
   check.

---

## 4. How Designkro differs

| Gap | Designkro's answer |
| --- | --- |
| Scope lock | `boq.csv` + scope matrix; renders reference BOQ items; excluded items are flagged |
| Client narrative | A 17-slide deck with a story arc, built from the same data |
| Area discipline | `dk areas` checks reconciliation, density, seats, washrooms, pantry, widths, heights, daylight, acoustics |
| Handover | PPTX, HTML deck, ZIP, plan SVG, browser 3D, SketchUp builder, manifest, QC report |
| Photoreal gate | Five prompt layers, a negative list, a 16-point score, and a written gate |

The design choice is deliberate: **Designkro is not a renderer.** It is the
studio discipline around the renderer — the part that makes a render defensible.

---

## 5. What we deliberately did not copy

- **Hosted-only rendering.** Designkro writes prompts and accepts any renderer,
  so the studio keeps its own pipeline and cost control.
- **Residential-first rules.** Corporate floors have different densities,
  adjacencies and approval paths.
- **A single style.** Designkro ships twelve style recipes and a photoreal
  guardrail, so the studio can work across clients.
- **A binary model.** Designkro writes a Ruby builder and a JSON model, not a
  fake `.skp`.
- **A black box.** Every artefact is a text file a human can read, diff and
  audit.

---

## 6. Licences and attribution

- Designkro is MIT-licensed.
- Third-party skills and repositories remain under their own licences. If you
  adapt code from them, preserve their copyright notices.
- three.js is MIT-licensed; the browser preview loads it from a CDN unless you
  bundle it.
- Fonts referenced in the deck (Georgia, Arial) are system fonts; no font files
  are distributed.
- The example renders are AI-generated and are used only as sample imagery.

---

## 7. Further reading

- Anthropic Agent Skills documentation and the official skills repository.
- `sickn33/agentic-awesome-skills` — 3Dstudio AI Render.
- `Snega90/Claude-Skill-for-Sketch-to-Photorealistic-Render`.
- `brittiaa/home-3d-planner-skill`.
- `Mhrnqaruni/ai-agent-skill-architectural-concept-design`.
- `prorenderbureau/scene-agent-skills`.
- `curiositech` interior-design-expert and the interior-design plugin.
- Space Matrix, Zyeta, Narsi, Padams, Cherry Hill, ANJ and Hill International
  public materials (see `12-firm-research-profiles.md`).

---

## 8. Research checklist

- [ ] You know which renderer the studio already uses.
- [ ] You know the cost per image and the approval gate.
- [ ] You have read at least two competing skills and can state what they do
      better.
- [ ] You have not copied code without preserving its licence.
- [ ] Your proposal states what is Designkro and what is the renderer's.
