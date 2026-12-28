# 08 — Photorealism guardrails

The difference between a render a client believes and a render they dismiss is
not resolution. It is **physical truth**: materials that behave like materials,
light that behaves like light, furniture that behaves like furniture, and people
who behave like people.

This reference is the checklist. Use it on every image before it goes into a
proposal.

---

## 1. The fifteen tells of a fake render

| # | Tell | Why it happens | The fix |
| --- | --- | --- | --- |
| 1 | **Plastic materials** | No roughness/bump language | "matte, micro-scratches, visible grain, correct roughness and reflectance" |
| 2 | **Perfect symmetry** | The model defaults to a showroom | Break the symmetry: a chair pulled out, a bag on the floor, a book left open. |
| 3 | **Floating furniture** | No contact shadows | "contact shadows and ambient occlusion where objects meet surfaces" |
| 4 | **Toy proportions** | No scale reference | State the area, the ceiling height, the furniture dimensions; include people. |
| 5 | **Blocky furniture** | Generic "modern furniture" | Name the piece, its dimensions, its material and its construction. |
| 6 | **Balloon shapes** | Over-smoothed geometry | "crisp edges, tight radii, real upholstery seams and piping" |
| 7 | **Flat lighting** | Single ambient source | Add a time of day, a direction and three layers. |
| 8 | **Blown windows** | No exposure balance | "balanced exposure, sheer blinds, visible exterior, no clipped highlights" |
| 9 | **HDR halo** | Over-processed tone mapping | "flat contrast, natural colour grading, no halos" |
| 10 | **Impossible geometry** | The model invents walls | Describe the walls, doors and openings; add "exactly as drawn". |
| 11 | **Warped furniture** | Too many objects, too little detail | Reduce the object count; specify the key pieces. |
| 12 | **Uncanny people** | Too many, too close, posing | 2–4 people, mid-task, at natural distance, no eye contact with camera. |
| 13 | **Text and logos** | Hallucination | "no text, no watermark, no logo" in the negative. |
| 14 | **Identical plants** | Procedural repetition | "varied planting, different leaf sizes, a few imperfect leaves". |
| 15 | **Showroom emptiness** | No evidence of use | "a half-finished coffee, a notebook, a chair pulled out, a cable". |

---

## 2. Material truth

A real material has:

- **Roughness variation:** a polished stone is not uniformly glossy; a wooden
  table has worn edges.
- **Bump and grain:** oak has pores; concrete has pores and formwork marks;
  fabric has a weave.
- **Contact:** a shadow where the object meets the floor; a slight darkening at
  the base of a wall.
- **Imperfection:** a scratch, a fingerprint, a slight misalignment.
- **Scale:** the grain size is consistent with the object; a 2 m table does not
  have 10 mm grain.

In the prompt, name the material and its finish:

- "honed Kota stone with a 10 mm brass inlay, sealed, slight sheen"
- "matte lime plaster with trowel marks, warm off-white"
- "oak veneer with horizontal grain, 5-coat PU, push-to-open"
- "wool boucle in oatmeal, visible loop texture"
- "brushed aged brass, lacquered, slight patina at the edges"

Avoid: "premium material", "luxury finish", "high-end look".

---

## 3. Light truth

A real photograph has:

- **A single dominant direction** (the sun or a key light), even if there are
  fill lights.
- **Soft shadow edges** that match the source size.
- **A falloff:** light drops with distance; corners are darker.
- **Bounce:** warm light on a ceiling from a wooden floor; cool light on a wall
  from a window.
- **Exposure balance:** the window is bright but not clipped; the interior is
  readable.
- **No halos:** no glowing edges around furniture or plants.

In the prompt:

- "late-afternoon daylight from the left, 15 degrees above the horizon, long
  soft shadows"
- "2700K cove washing the wall, a pendant pool over the table, ambient fill at
  30%"
- "balanced exposure between the interior and the window; sheer blinds half
  open; visible trees outside"

Avoid: "good lighting", "bright", "dramatic".

---

## 4. Scale truth

A real office has:

- **A 2.7–3.2 m ceiling**, not 5 m.
- **A 1.4 × 0.7 m desk**, not 2 × 1 m.
- **A 1.5 m corridor**, not 4 m.
- **A 450 mm chair seat height**, not 600 mm.
- **A 1,800 mm door**, not 2,400 mm.
- **People at 1.6–1.8 m**, not 2.2 m.

In the prompt, state the area and the height:

- "a 48 m² meeting room with a 3.0 m clear ceiling"
- "a 2.4 × 1.2 m table with eight chairs, 900 mm behind each chair"
- "a 1.5 m clear corridor between the bench and the glazing"

If the model makes the room too big, add people and a known object (a door, a
standard chair) to anchor the scale.

---

## 5. Life truth

A real office is used:

- 2–4 people, not 12.
- Mid-task, not posing.
- At natural distance, not staring at the camera.
- With evidence: a mug, a notebook, a bag, a chair pulled out, a cable.
- With variation: different chairs, different bags, different posture.
- With imperfection: a cushion out of place, a leaf turning brown.

In the prompt:

- "three people working at different desks, one standing on a call, a ceramic
  mug and a notebook on the desk"
- "two colleagues making coffee, one person eating at the counter"
- "no people; the room reads as recently used, with a chair pulled out and a
  folder left on the table"

Avoid: "people in a modern office", "business professionals smiling".

---

## 6. The 60-second review

Look at the image at 100% and at 25%. Ask, in order:

1. **Where is the light coming from?** Can you point to it? If not, it is flat.
2. **Are there contact shadows?** Under the table, the chairs, the planters? If
   not, it is floating.
3. **Are the materials believable?** Zoom into the floor, the wall, the fabric.
   If it looks like plastic, it is.
4. **Is the scale right?** Compare a chair to a door, a desk to a person. If it
   is off, it is a model, not a room.
5. **Are the people real?** Faces, hands, posture. If uncanny, remove them or
   reduce them.
6. **Is the geometry right?** Count the walls, doors and windows. Compare to the
   plan.
7. **Is there text or a logo?** Remove it.
8. **Would a client believe this was built?** If not, do not send it.

---

## 7. Post-production

Allowed:

- Colour grade to neutral, slightly warm.
- Crop to 16:9.
- Remove a stray artefact (a cable, a reflection, a watermark) if it is
  obviously not part of the design.
- Add a subtle vignette or grain to unify the image.

Not allowed:

- Adding furniture or materials that are not in the design.
- Changing the geometry.
- Removing a wall to "open up" the view.
- Adding people who are not in the prompt.
- Making the image look like a different style.

If a render needs more than a grade and a cleanup, re-render it.

---

## 8. The photoreal score

Score each image 0–2 on eight criteria. Below 12/16, do not send it.

| Criterion | 0 | 1 | 2 |
| --- | --- | --- | --- |
| Materials | Plastic/flat | Believable at a glance | Believable at 100% |
| Light | Flat/blown | Directional | Directional + balanced |
| Shadows | None | Some | Contact + soft edges |
| Scale | Wrong | Mostly right | Right, with cues |
| Furniture | Blocky | Generic | Specific and real |
| People | Uncanny | Acceptable | Natural |
| Geometry | Wrong | Close | Matches the drawing |
| Scope | Wrong items | Minor extras | Exactly the BOQ |

---

## 9. The one-line test

Show the image to someone who has never seen the project and ask:

> "Is this a photograph of a real office?"

If they hesitate, it is not ready. If they ask "where is this?", it is.

---

## 10. Photoreal checklist

- [ ] Capture, material, light, life and finish layers are all in the prompt.
- [ ] The negative list is attached.
- [ ] Materials are named with finish and texture.
- [ ] Light has a time, a direction and a source.
- [ ] Furniture has dimensions and construction.
- [ ] People are 2–4, mid-task, natural distance.
- [ ] Geometry matches the drawing.
- [ ] No text, watermark or logo.
- [ ] Contact shadows and balanced exposure.
- [ ] The image passes the 60-second review.
- [ ] The image passes the 12/16 score.
- [ ] The one-line test passes.
