# 01 — Intake and brief

The quality of the proposal is decided before the first line is drawn. This
reference is the intake discipline: what to ask, what to write down, and what to
do when the answer is "we don't know yet".

---

## 1. The one-page brief

A usable brief answers ten questions. If any is missing, it becomes an
assumption in `concept.json` — not a silent guess.

| # | Question | Where it goes | Why it matters |
| --- | --- | --- | --- |
| 1 | What does the client sell, and to whom? | `client.yaml → sector` | Sets the workplace's job: production, persuasion, care, or control. |
| 2 | How many people, and how do they work? | `brief.yaml → headcount`, `client.yaml → work_patterns` | Sets seats, meeting ratio, washrooms, pantry. |
| 3 | What is the floor plate, and what is fixed? | `brief.yaml → gross_area_m2`, `constraints` | Sets what can move. |
| 4 | What is the budget band, and what does it exclude? | `brief.yaml → budget_note` | Sets material level and phasing. |
| 5 | What is the timeline, and what is the decision date? | `brief.yaml → timeline_note` | Sets what can be drawn, priced and built. |
| 6 | What does the brand promise? | `client.yaml → brand_personality` | Sets the palette, graphics and level of formality. |
| 7 | What does the culture reward? | `client.yaml → culture` | Sets the ratio of focus to collaboration. |
| 8 | Who decides, and who signs? | `client.yaml → decision_makers` | Sets what the deck must prove. |
| 9 | What must the client see when they walk in? | `client.yaml → references` | Sets the hero shots. |
| 10 | What is explicitly out of scope? | `boq.csv → scope` | Sets the render boundary. |

---

## 2. The five questions that change the design

Ask these in the first conversation. Everything else can be filled later.

1. **"What does a great day in this office look like for your best person?"**
   This reveals whether the client wants focus, collaboration, status or
   flexibility — and it is more useful than "what style do you like?".
2. **"What will a client notice in the first 30 seconds?"**
   This sets the arrival sequence and the hero render.
3. **"What is the one thing the previous office got wrong?"**
   This is the design brief in disguise. Write it down verbatim.
4. **"What can we not touch?"**
   Core walls, landlord approvals, raised floor, sprinkler grid, heritage
   fabric. These are the real constraints.
5. **"If the budget were 20% lower, what would you cut first?"**
   This reveals what the client actually values, and it is the best
   value-engineering brief you will get.

---

## 3. Reading the drawing

A corporate floor plan usually carries more information than the room labels.
Read it in this order:

1. **Shell and core.** Outside walls, columns, shear walls, shafts, lift lobby,
   fire stairs. These are fixed.
2. **Glazing.** Which elevations are glass? How deep is the perimeter zone
   before daylight drops below useful levels? (Typically 4.5–6 m.)
3. **Entry sequence.** Lift lobby → reception → security → work floor. Where is
   the threshold? Where does a visitor wait?
4. **Services.** Riser locations, AHU rooms, electrical rooms, server room,
   pantry wet points, washroom stacks. Moving these is expensive.
5. **Structure.** Column grid. Benching and meeting rooms should align to it.
6. **Room labels and dimensions.** Extract every space into `areas.csv`.
7. **Door swings and openings.** These determine furniture placement and
   egress.
8. **North arrow and scale.** Needed for daylight, orientation and the plan
   sheet.

If the drawing has no scale, do not invent one. Ask for a dimensioned drawing or
a PDF with a scale bar. If the user insists, measure from a known object (a
standard door is 900 mm; a workstation is 1.4 × 0.7 m) and mark every area
`confidence: assumed`.

---

## 4. Indian context: what to write down

Corporate fit-outs in India have a specific set of realities. Record them in the
brief so the concept does not assume a European or American baseline.

| Topic | What to record | Why |
| --- | --- | --- |
| Units | Both sq ft and m² | Clients quote sq ft; drawings and BOQs often use m². |
| Lease | Warm shell / bare shell / fitted | Determines what the landlord provides (AHU, sprinklers, raised floor). |
| Approvals | Landlord NOC, fire NOC, local municipal | Determines the critical path. |
| Power | sanctioned kVA, DG backup, earthing | Sets IT/AV and HVAC capacity. |
| Water | Pantry and washroom supply, STP connection | Sets where wet areas can go. |
| Fire | Sprinkler grid, hydrant, detection, occupancy | Sets ceiling design and egress. |
| HVAC | Central AHU, VRF, fresh-air capacity | Sets ceiling depth and zoning. |
| Labour | Contractor base, skill availability, shift pattern | Sets phasing and quality risk. |
| Material | Local vs imported, lead time, GST | Sets cost and programme. |
| Culture | Hierarchy, privacy expectations, festival use | Sets cabin ratios and social space. |

---

## 5. Common gaps and how to handle them

| Gap | What to do | What to write |
| --- | --- | --- |
| No headcount | Derive from seats in the drawing; state the method. | "Headcount derived from 88 drawn workstations; confirm." |
| No budget | Give a range by style and scope; do not price a concept. | "Budget not supplied; cost band indicated per m²." |
| No BOQ | Proceed concept-only; mark every slide "unpriced". | "No BOQ supplied; scope to be confirmed." |
| No reference | Derive from sector + brand + style library; state the assumption. | "Direction assumed from brand personality; confirm." |
| No dimensions | Ask for a dimensioned drawing; if refused, mark assumed. | "Areas scaled from A-101; verify on site." |
| No timeline | Propose a default 14–18 week programme. | "Programme indicative; subject to approvals." |
| Conflicting stakeholders | Design for the most conservative decision-maker; note the conflict. | "Brand lead prefers X; workplace prefers Y." |
| Vague goals ("modern, collaborative") | Convert to behaviour: "teams of 6 need a room they can book in 30 seconds." | Rewrite the goal in measurable terms. |

---

## 6. The brief quality test

Before you design, score the brief out of 10:

| Check | Points |
| --- | --- |
| Headcount and work pattern are specific | 2 |
| Gross area and fixed elements are known | 2 |
| Budget band and exclusions are known | 2 |
| Brand and culture are described in behaviour, not adjectives | 2 |
| Decision-makers and decision date are known | 1 |
| The "one thing the last office got wrong" is recorded | 1 |

- **8–10:** design with confidence; assumptions are minor.
- **5–7:** design, but write every assumption into the concept and the deck.
- **0–4:** stop and ask. A beautiful proposal built on a vague brief is a
  liability, not a deliverable.

---

## 7. Intake checklist

- [ ] `brief.yaml` has project, client, city, sector, area, headcount, style.
- [ ] `client.yaml` has brand personality, culture, decision-makers, references.
- [ ] `areas.csv` has one row per space, with area, capacity, windows, adjacency.
- [ ] Every area is marked `measured`, `scaled` or `assumed`.
- [ ] `constraints` lists what cannot move.
- [ ] `budget_note` states the band and what it excludes.
- [ ] `drawing_ref` names the drawing and revision.
- [ ] The five questions above are answered in the client notes.
- [ ] The brief quality score is 5 or above.

If any box is unchecked, say so in the handover. Do not let an unchecked box
become a surprise at site.
