# 04 — Space planning and areas

The plan is the design. Everything else — render, palette, deck — is a
consequence. This reference gives you the benchmarks, the adjacency logic and the
checks that separate a buildable office from a drawing.

---

## 1. The planning sequence

1. **Fix the shell.** Outside walls, columns, core, shafts, glazing. Do not move
   what you cannot move.
2. **Place the fixed services.** Washrooms, pantry wet points, server, AHU.
   These follow risers and drainage.
3. **Set the perimeter rule.** Focus and daylight on the glazing; storage,
   meeting and services at the core.
4. **Place the big rooms.** Boardroom, training, MD suite, reception. These have
   the least flexibility.
5. **Place the neighbourhoods.** Workstation clusters of 6–12 seats, each with a
   team identity and a nearby collaboration point.
6. **Place the social heart.** Pantry and breakout at the centre, visible from
   the arrival, buffered from focus.
7. **Draw the circulation.** Primary 1.5–1.8 m, secondary 1.2 m, door swings
   clear. Check egress before you fall in love with the plan.
8. **Check the numbers.** Run `dk areas`. Fix errors before concept.

---

## 2. Area benchmarks

Use these as a first check, not a substitute for the brief. All figures are net
internal unless stated.

| Space | Benchmark | Unit | Notes |
| --- | --- | --- | --- |
| Workstation (open) | 8–12 | m²/seat | Includes local circulation; 10 is a good Indian norm. |
| Workstation (gross) | 12–16 | m²/seat | Includes share of core and primary circulation. |
| Studio / project table | 5–8 | m²/seat | Shared tables are denser than individual desks. |
| Manager cabin | 10–25 | m²/room | 14–18 m² is typical. |
| MD / director cabin | 18–45 | m²/room | 25–35 m² with lounge and 4-seat table. |
| Meeting room | 2.0–3.2 | m²/seat | 2.5 is comfortable; 1.8 is cramped. |
| Boardroom | 2.4–3.8 | m²/seat | 3.0 plus credenza and circulation. |
| Training room | 1.8–2.8 | m²/seat | Flat floor; tiered needs more. |
| Phone booth | 1.2 × 1.2 | m | Minimum 1.0 × 1.2 with ventilation. |
| Focus / library | 3.5–5.0 | m²/seat | Individual desks, acoustic isolation. |
| Pantry seats | 8–15% of headcount | seats | Plus standing leaners at 1.05 m. |
| Pantry area | 1.0–2.0 | m²/seat | Plus counter and servery. |
| Breakout | 0.5–1.0 | m²/person | Soft seating and writable walls. |
| Washroom | 1 W/C per 25 people | fixtures | Plus 1 urinal per 30 men; 1 accessible cubicle. |
| Accessible cubicle | 1.5 × 2.0 | m | Clear turning circle 1.5 m. |
| Storage | 0.4–0.8 | m/person | Personal lockers plus team storage. |
| Server room | 6–12 | m² | Plus cooling and access. |
| Circulation | 22–32% of gross | % | Below 18% is not buildable; above 40% leaks area. |
| Primary corridor | 1.5–1.8 | m clear | 1.2 m absolute minimum. |
| Secondary corridor | 1.2–1.5 | m clear | Between benches and walls. |
| Door clear width | 0.9–1.0 | m | 0.9 m accessible minimum; 1.0 m preferred. |
| Ceiling height | 2.7–3.2 | m clear | 3.0 m is a good target for open office. |
| Meeting ceiling | 2.7–3.0 | m clear | Needed for AV, lighting and acoustic rafts. |

---

## 3. Adjacency logic

Draw an adjacency matrix before you place rooms. The question is not "what is
next to what" but "what must not be next to what".

### Must be adjacent (A)
- Reception ↔ waiting lounge.
- Reception ↔ main circulation.
- Pantry ↔ breakout.
- Meeting rooms ↔ team neighbourhoods (but buffered).
- Washrooms ↔ core / riser.
- Server ↔ electrical / riser.
- MD cabin ↔ boardroom (if the brief wants a suite).

### Should be adjacent (B)
- Focus ↔ focus.
- Studio ↔ breakout.
- Training ↔ breakout / pre-function.
- Store ↔ pantry (for supplies).

### Must be separated (X)
- Pantry / breakout / training ↔ focus or MD cabin, unless acoustically buffered.
- Server / electrical ↔ focus or meeting (noise and heat).
- Washrooms ↔ pantry (hygiene and perception).
- Meeting rooms ↔ meeting rooms (acoustic transfer).
- Arrival ↔ open-plan focus (privacy).

If an X adjacency is unavoidable, add a buffer: storage, a meeting room, a
double-height acoustic wall, or a change in level. Record the strategy in the
`acoustic_note` column.

---

## 4. Daylight and orientation

- **Perimeter zone:** useful daylight reaches 4.5–6 m from the glass. Beyond
  that, assume artificial light.
- **Glazing orientation:** north and south are easiest; east and west need
  glare control (sheer blinds, fins, or a planted buffer).
- **Desk orientation:** perpendicular to the glazing avoids direct glare on
  screens; parallel gives a view but needs blinds.
- **Borrowed light:** a glazed partition or clerestory can bring daylight into
  an internal room, but it is not a substitute for a window.
- **Daylight autonomy:** target 50–60% of workstations achieving 300 lux from
  daylight for 50% of the occupied hours. Say "target", not "guaranteed".
- **Deep plates:** if the floor is deeper than 18 m, plan a lightwell, an
  atrium, or accept a two-zone strategy (daylight focus + artificial focus).

---

## 5. Acoustics

Acoustics is a planning decision before it is a product decision.

| Space | Target | Strategy |
| --- | --- | --- |
| Open office | NR 35–40 | Acoustic ceiling or rafts, screens, soft flooring, zoning. |
| Meeting room | STC 45–50 | Full-height partition, sealed door, acoustic absorption on two surfaces. |
| Boardroom | STC 50+ | Double glazing, acoustic wall, carpet, ceiling absorption. |
| Phone booth | STC 35–40 | Sealed pod, ventilation, absorbent lining. |
| Pantry / breakout | NR 40–45 | Hard surfaces are fine; keep it away from focus. |
| MD cabin | STC 50+ | Full-height wall, drop seal, no shared duct. |

Rules:

- A partition that stops at the ceiling is not acoustic. Full height to slab.
- A door without a seal leaks more than a thin wall.
- A shared return-air duct carries sound between rooms. Use a transfer duct or
  a lined plenum.
- Soft surfaces absorb; hard surfaces reflect. Balance them.

---

## 6. Circulation and egress

- **Primary route:** 1.5–1.8 m clear, continuous, lit, signed.
- **Secondary route:** 1.2 m clear between benches; 0.9 m at a pinch point.
- **Door swings:** do not block a primary route; use sliding doors in tight
  spots.
- **Travel distance:** typically 30 m unsprinklered, 45 m sprinklered. Verify
  with the fire consultant and the local code.
- **Exit width:** size to the occupant load; a common rule is 5 mm per person,
  with a minimum clear width of 1,000 mm. Confirm with the fire consultant.
- **Dead ends:** avoid; if unavoidable, keep them short and lit.
- **Refuge:** provide an accessible refuge area near the fire stair if the
  building requires it.

---

## 7. Accessibility

- **Door clear width:** 900 mm minimum; 1,000 mm preferred.
- **Turning circle:** 1,500 mm diameter in washrooms, cabins and at decision
  points.
- **Corridor:** 1,200 mm minimum; 1,800 mm for two-way traffic.
- **Workstation:** at least one accessible desk per 50 seats, with a 1,500 mm
  clear approach and a height-adjustable surface.
- **Washroom:** one accessible cubicle per washroom block, with grab rails and
  an outward-opening door.
- **Signage:** tactile and high-contrast at key decision points.
- **Pantry:** one section of counter at 800 mm with knee clearance.

Say "designed to" and cite the standard the client's consultant will use
(Harmonized Guidelines / NBC 2016 / local bye-law). Do not certify compliance.

---

## 8. Extracting areas from a drawing

1. **Calibrate.** Find a dimension on the drawing (a grid line, a door, a room).
   Set the scale. If there is a scale bar, use it.
2. **Trace.** One polygon per room, following the inside face of walls.
3. **Name and type.** Use the `TYPE_ALIASES` list so the benchmarks apply.
4. **Measure.** Area from the polygon; seats from the furniture layout or the
   brief.
5. **Mark confidence.** `measured` (dimensioned), `scaled` (from a scale bar),
   `assumed` (no reliable source).
6. **Reconcile.** Sum the rooms; compare to gross. Investigate any gap above 3%.
7. **Record the source.** `source_ref` should name the drawing and revision.

A schedule with 40 rooms and no confidence column is not a schedule; it is a
guess.

---

## 9. Reconciliation

The programme should add up to the floor plate, with a small allowance for
structure and unlisted service areas.

```
Programmed area = sum of all room areas
Gross area      = shell area (inside face of external walls)
Coverage        = programmed / gross

Coverage 90–97%   normal (structure, shafts, wall thickness)
Coverage > 97%    suspicious: where are the walls and columns?
Coverage < 85%    missing programme: find the unlisted rooms
```

If the gap is large, look for:
- wall thickness and columns not deducted;
- shafts, risers and service ducts;
- landlord areas (AHU, electrical, refuse);
- a mezzanine or terrace excluded from the gross;
- rooms drawn but not labelled.

Do not "balance" the schedule by inventing a room. Find the missing area.

---

## 10. The neighbourhood model

For floors above ~1,500 m², plan in **neighbourhoods** rather than one open
field.

A neighbourhood is 6–12 seats with:
- a home base (lockers, team storage);
- a focus zone (benching or cabins);
- a collaboration point (a table, a screen, a writable wall);
- a boundary (a change in floor, ceiling, planting or light).

Neighbourhoods give identity without walls, and they let the floor absorb
growth by adding a neighbourhood rather than re-planning the whole plate.

---

## 11. Common planning errors

| Error | Symptom | Fix |
| --- | --- | --- |
| **Corridor of boxes** | Every room opens onto a 1.2 m corridor | Group rooms; use a social core; widen the primary route. |
| **Dark middle** | Internal rooms with no borrowed light | Glazed partitions, clerestory, lightwell, or accept and specify high CRI. |
| **Pantry next to focus** | Noise complaints in week one | Buffer with storage or a meeting room; add an acoustic lobby. |
| **Boardroom on the noisy edge** | Calls leak; clients distracted | Move to the quietest corner; full-height acoustic wall. |
| **Too many small rooms** | 4-seat rooms everywhere; no focus | Consolidate into fewer, better rooms; add phone booths. |
| **No growth** | Every seat allocated; no swing space | Plan 10–15% unassigned seats or a convertible room. |
| **Furniture fights the plan** | Desks block doors; chairs hit walls | Draw furniture at real dimensions before you freeze the plan. |
| **Ignoring the riser** | Pantry 20 m from the wet point | Move the pantry or accept a longer drainage run and a cost. |

---

## 12. Area review checklist

- [ ] Every room has an id, a name, a type, an area and a confidence.
- [ ] The programme reconciles to gross within 3%.
- [ ] Circulation is 22–32% of gross.
- [ ] Workstations are 8–12 m²/seat.
- [ ] Meeting seats are 8–12% of headcount.
- [ ] Washrooms meet the 1:25 rule or are confirmed as building-provided.
- [ ] Pantry seats are 8–15% of headcount.
- [ ] Every focus zone has a window or a documented borrowed-light strategy.
- [ ] Noisy rooms are not adjacent to focus without an acoustic note.
- [ ] Doors, corridors and ceiling heights meet the minimums.
- [ ] Travel distances and exit widths are checked with the fire consultant.
- [ ] The plan has 10–15% swing space or a documented growth strategy.
