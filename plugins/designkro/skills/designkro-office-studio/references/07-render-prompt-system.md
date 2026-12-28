# 07 — Render prompt system

A render is a **specific view of a specific room**, not "an office". The prompt
must carry the geometry, the material, the light, the life and the camera. If
any of those is missing, the model will invent it — and it will invent something
generic.

---

## 1. The shot taxonomy

One hero shot per space, plus a detail shot where the detail sells the idea.

| Space | Hero shot | Detail shot | What the hero must prove |
| --- | --- | --- | --- |
| Reception | Arrival from the lift lobby | Desk and brand wall | The first 30 seconds: brand, craft, welcome. |
| Waiting | From the reception desk | Lounge setting | Comfort, not a queue. |
| Workstation | From the core to the glazing | Bench cluster and task light | Density, daylight, acoustic control. |
| Studio | Long view down the table | Pin-up wall and samples | Making, not meeting. |
| Meeting | From the door to the display wall | Table setting and acoustic wall | The room works for its size. |
| Boardroom | From the head of the table | Table edge, chairs, credenza | Authority, craft, AV. |
| Training | From the back corner | Writing wall and modular tables | Re-configurability. |
| MD cabin | From the door, diagonal | Desk and lounge corner | Privacy, hospitality, status. |
| Cabin | From the door | Desk and guest chairs | A room that works, not a box. |
| Pantry | From the entrance | Counter and coffee station | The social heart. |
| Breakout | From the circulation | Soft seating cluster | A room without walls. |
| Washroom | From the door | Vanity and cubicles | Hygiene, quality, dignity. |
| Phone booth | Three-quarter, door open | Interior and ventilation | A real room, not a cupboard. |
| Focus | From the door | Desk and task light | Quiet, not empty. |
| Wellness | From the door | Recliner and soft light | Restorative, not clinical. |
| Circulation | Along the corridor | Threshold and wayfinding | Orientation and sequence. |
| Terrace | From the threshold | Planting and furniture | Outdoor room. |

---

## 2. Prompt anatomy: five layers

Every positive prompt is built from five layers. The generator in
`dklib/photoreal.py` assembles them; you can write them by hand.

### Layer 1 — Capture
> photorealistic architectural interior photograph, shot on a full-frame camera
> with a 24mm tilt-shift lens, f/8, ISO 100, 1/60s, tripod height 1.35 m,
> correct verticals and true perspective, no wide-angle distortion

### Layer 2 — Material truth
> physically accurate PBR materials with correct roughness, reflectance and
> bump; visible grain, pores, trowel marks, weave and micro-scratches; contact
> shadows and ambient occlusion where objects meet surfaces

### Layer 3 — Light truth
> physically plausible lighting: [time, direction, source]; soft shadow edges;
> correct exposure balance between interior and windows; subtle global
> illumination bounce; no HDR halos

### Layer 4 — Life and scale
> real-world scale cues, believable human proportions, a few people mid-task at
> natural distance, subtle wear, a half-finished coffee, a chair pulled out, a
> bag on the floor — evidence of use, not a showroom

### Layer 5 — Finish
> editorial interior photography, Corona Renderer / V-Ray quality, 8k, sharp
> focus across the frame, natural colour grading, high dynamic range but flat
> contrast, magazine-grade composition

Then the **content**: space name and type, architecture exactly as drawn,
design language anchors, materials, furniture, props, people, camera direction,
aspect ratio.

---

## 3. Camera

| Shot | Lens | Height | Notes |
| --- | --- | --- | --- |
| Room hero | 24mm tilt-shift | 1.25–1.4 m | Correct verticals; no keystoning. |
| Large floor | 20mm | 1.5 m | Shows the plan without distortion. |
| Detail | 35–50mm | 1.0–1.3 m | Compresses; shows material and junction. |
| Boardroom | 24mm | 1.3 m | From the head or the foot, never the corner. |
| Washroom | 18mm | 1.5 m | Wide but not fisheye. |
| Reception | 24–28mm | 1.35 m | From the entry, looking at the brand wall. |
| Terrace | 24mm | 1.5 m | Include the threshold. |

Rules:

- **Eye level, not drone.** A 3 m camera makes an office look like a model.
- **One point of interest.** The eye should land on the table, the desk or the
  brand wall, not on a random chair.
- **Foreground, middle, background.** A plant or a chair in the foreground gives
  depth.
- **Leave negative space** for the slide title (usually top-left or bottom).
- **Never a fisheye, a Dutch angle or a tilted vertical.**

---

## 4. Composition

- **Rule of thirds:** put the anchor (table, desk, brand wall) on a third, not
  dead centre, unless symmetry is the idea.
- **Leading lines:** the table edge, the ceiling grid, the floor planks should
  lead to the anchor.
- **Frame within a frame:** a doorway or a partition can frame the hero.
- **Human scale:** include at least one person or a piece of furniture at a
  known dimension.
- **Negative space:** 20–30% of the frame should be calm (wall, ceiling, floor)
  for the deck title.

---

## 5. The negative prompt

The negative list is not optional. It is what stops the image looking like a 3D
render. `dklib/photoreal.py` builds it; the core list is:

```
cartoon, anime, illustration, drawing, painting, watercolor, sketch, 3D render
look, CGI look, video game, low-poly, blocky, blocks, balloons, balloon
furniture, inflated, toy, plastic, miniature, diorama, dollhouse, isometric,
clay render, untextured, wireframe, blueprint, floor plan, text, watermark,
logo, caption, UI overlay, fisheye, tilted verticals, Dutch angle,
oversaturated, HDR halo, floating furniture, duplicate chairs, melted
furniture, warped walls, impossible geometry, extra limbs, distorted faces,
blurry, noisy, jpeg artifacts, overexposed windows, flat lighting, generic
stock office, empty showroom, perfect symmetry, identical plants, glowing
edges, neon, lens flare
```

Plus style-specific negatives (e.g. "glossy surfaces" for warm-minimal,
"plastic plants" for biophilic).

---

## 6. Provider routing

| Provider | When | Cost | Notes |
| --- | --- | --- | --- |
| Manual | No API, or a render farm / Midjourney / Photoshop | €0–€1 per image | Best control; the studio's existing pipeline. |
| Gemini image | Fast iteration, good at following long prompts | ~$0.13 per image | Needs `GOOGLE_API_KEY`; check the model name. |
| OpenAI image | Strong photorealism, good text handling | ~$0.04–0.17 per image | Needs `OPENAI_API_KEY`. |
| Local command | ComfyUI / SD WebUI / a farm CLI | Hardware | Use `--provider command` with a template. |
| MCP renderer | 3Dstudio, each::sense, etc. | Per credit | The agent calls the MCP tool directly; drop the output into `renders/images/`. |

Always run a **one-image test** before a 40-shot batch. Check the geometry, the
materials and the scale on the first image; fix the prompt, then batch.

---

## 7. Iteration

Do not regenerate blindly. Diagnose first.

| Problem | Likely cause | Fix |
| --- | --- | --- |
| Looks like a cartoon | Missing capture/material anchors | Add layer 1 and 2; strengthen the negative. |
| Furniture is blocky | No furniture specification | Name the furniture, its dimensions and its material. |
| Room is too big | No scale cues | Add people, a door, a known object; specify the area. |
| Walls are wrong | Geometry not described | State the walls, doors and openings explicitly. |
| Materials look plastic | No roughness/bump language | Add "matte, micro-scratches, visible grain, contact shadows". |
| Lighting is flat | No direction or time | Add a time of day, a direction and a source. |
| Windows are blown | No exposure balance | Add "balanced exposure, sheer blinds, visible exterior". |
| People look wrong | Too many, too close, posing | Reduce to 2–4, at natural distance, mid-task. |
| Text/watermark | Model hallucination | Add "no text, no watermark, no logo" to the negative. |

Keep a `render_log.json` with the prompt, the seed, the provider and the result.
It is the audit trail for the client.

---

## 8. Acceptance criteria

Every shot carries six checks. A render is accepted only if all six pass:

1. **Geometry** — same walls, doors, openings and proportions as the 2D drawing.
2. **Materials** — match the concept palette and the BOQ specification.
3. **Scale** — furniture and people at real-world dimensions.
4. **Light** — physically plausible, contact shadows, balanced windows.
5. **Photoreal** — no cartoon, block, balloon, toy or low-poly artefacts.
6. **Scope** — nothing shown that is excluded or by-client.

If a render fails one check, fix the prompt and re-render. Do not "fix it in
Photoshop" unless the fix is a colour grade or a cleanup of an obvious artefact.

---

## 9. Prompt checklist

- [ ] Space name, type and area are stated.
- [ ] Architecture is described exactly as drawn.
- [ ] Three to five style anchors are included.
- [ ] Materials are named with finish and texture.
- [ ] Light has a time, a direction and a source.
- [ ] Furniture is named with dimensions.
- [ ] Props are specific, not "plants and books".
- [ ] People are 2–4, mid-task, at natural distance.
- [ ] Camera has a lens, a height and a direction.
- [ ] The negative list is attached.
- [ ] The acceptance criteria are written.
- [ ] The BOQ references are in scope.
