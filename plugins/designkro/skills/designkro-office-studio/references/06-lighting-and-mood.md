# 06 — Lighting and mood

Lighting is the cheapest way to make an office feel expensive and the fastest way
to make a render look fake. Design it in layers, specify it in numbers, and
describe it in the prompt with a direction and a time of day.

---

## 1. The four layers

| Layer | Purpose | Typical fixture | Target |
| --- | --- | --- | --- |
| **Ambient** | General illumination, safe movement | Recessed LED, linear, mineral fibre integration | 300–500 lux, UGR < 19 |
| **Task** | Work plane, screens, reading | Desk lamp, linear task, under-shelf | 500 lux on the desk |
| **Accent** | Brand wall, art, texture, depth | Wall wash, track spot, picture light | 3:1 to 5:1 contrast |
| **Decorative** | Identity, warmth, social space | Pendant, chandelier, lantern | 2700–3000K, dimmable |

A room with only ambient light is flat. A room with only decorative light is
dark. The render must show all four, even if subtly.

---

## 2. Numbers by space

| Space | Ambient | Task | CCT | CRI | Glare | Controls |
| --- | --- | --- | --- | --- | --- | --- |
| Open office | 400–500 lux | 500 lux | 3500–4000K | ≥ 90 | UGR < 19 | Daylight dimming, occupancy |
| Focus room | 300–400 lux | 500 lux | 3000–3500K | ≥ 90 | UGR < 16 | Dimming |
| Meeting room | 300–500 lux | 500 lux | 3500–4000K | ≥ 90 | UGR < 19 | Scene presets, 10% dim |
| Boardroom | 300–400 lux | 500 lux | 2700–3000K | ≥ 95 | UGR < 16 | Dimmable, presentation scene |
| MD cabin | 250–350 lux | 500 lux | 2700–3000K | ≥ 95 | UGR < 16 | Dimmable |
| Reception | 200–300 lux | — | 2700–3000K | ≥ 95 | UGR < 19 | Accent on brand wall |
| Pantry | 300–400 lux | 500 lux at counter | 3000K | ≥ 90 | UGR < 19 | Dimming, evening scene |
| Breakout | 150–250 lux | — | 2700K | ≥ 90 | UGR < 19 | Dimming |
| Washroom | 200–300 lux | 500 lux at mirror | 3500–4000K | ≥ 90 | UGR < 19 | Occupancy |
| Circulation | 150–200 lux | — | 3000–3500K | ≥ 80 | UGR < 22 | Daylight/occupancy |
| Server | 300–500 lux | — | 4000K | ≥ 80 | — | — |

---

## 3. Colour temperature and colour rendering

- **2700K** — warm, residential, hospitality, boardroom, breakout. Use for
  evening and social scenes.
- **3000K** — warm-neutral, reception, cabins, meeting. The safest default for
  a crafted office.
- **3500K** — neutral, open office, circulation. Good with daylight.
- **4000K** — cool-neutral, technical, server, healthcare. Avoid in client
  areas.
- **Tunable white (2700–6500K)** — circadian, wellness, focus. Specify the
  control sequence, not just the fixture.

**CRI ≥ 90** everywhere; **≥ 95** where colour matters (reception, boardroom,
material samples). A low-CRI light makes oak look grey and skin look sick — and
it makes renders look cheap.

---

## 4. Glare and comfort

- **UGR < 19** for screen work; **< 16** for boardrooms and focus.
- **Luminance ratio:** no more than 10:1 between the task and the surround; no
  more than 40:1 between the task and the brightest source.
- **Avoid:** exposed LED strips at eye level, downlights directly above screens,
  glass partitions that reflect luminaires.
- **Diffuse:** opal, micro-prismatic, or indirect. A visible point source in a
  render is a red flag.
- **Daylight:** sheer blinds on east/west; light shelves or fins on south;
  avoid direct sun on screens.

---

## 5. Controls

- **DALI-2** or **BLE mesh**; one scene per space type.
- **Daylight dimming** within 4.5 m of the glazing.
- **Occupancy sensing** in focus, meeting and washrooms.
- **Scene presets:** "Work", "Meet", "Present", "Clean", "Evening".
- **Manual override** at the door; a client should never need an app to turn on
  a light.
- **Metering:** sub-meter lighting separately; it is the easiest ESG win.

---

## 6. Describing light in a render prompt

Never write "good lighting". Write a direction, a time of day and a fixture
type.

| Weak | Strong |
| --- | --- |
| "bright and airy" | "mid-morning daylight raking across the desks from floor-to-ceiling glazing on the left, sheer blinds half open" |
| "warm lighting" | "2700K concealed cove washing a lime-plaster wall, a brass pendant over the table, no visible downlight" |
| "modern lighting" | "linear 4000K luminaires in an exposed ceiling grid, UGR<19, daylight dimming" |
| "cosy" | "late-afternoon sun at 15 degrees through a west window, long shadows, 2700K table lamp" |
| "dramatic" | "single pendant pool over the boardroom table, surrounding walls in shadow, screen at 20% brightness" |

Include:

- **Time of day:** morning, midday, late afternoon, dusk, evening.
- **Direction:** from the left, from behind, raking across.
- **Source:** window, cove, pendant, task lamp, wall wash.
- **Quality:** soft, diffuse, directional, low contrast, high contrast.
- **Balance:** interior vs window exposure; no blown highlights.

---

## 7. Lighting for the render, not the building

A render is a photograph, and a photograph needs a believable exposure. The
lighting must read as:

- **Physically plausible:** light comes from a source you can see or infer.
- **Balanced:** the window is not pure white; the interior is not black.
- **Layered:** at least three layers visible, even if one is subtle.
- **Directional:** shadows have a direction and a softness.
- **Grounded:** contact shadows under furniture; no floating objects.
- **Clean:** no HDR halos, no lens flare, no glowing edges.

If the render looks like a showroom at noon, add a time of day and a shadow.

---

## 8. Common lighting errors

| Error | Why it looks wrong | Fix |
| --- | --- | --- |
| Flat ceiling grid | No hierarchy; every surface equally lit | Add a pendant or wall wash; dim the ambient. |
| Blown windows | The exterior is white; no view | Reduce exposure; add sheer blinds; specify a view. |
| Visible LED dots | Cheap, clinical, "render look" | Use opal or indirect; hide the source. |
| Mixed CCT | Blue ceiling + orange lamp | Pick one CCT per zone; 3000K for crafted, 4000K for technical. |
| No shadows | Everything floats | Add a directional source; enable contact shadows. |
| Over-saturated | Looks like a video game | Lower saturation; neutral grade; no neon. |
| Downlight on faces | Raccoon eyes in washroom mirrors | Use vertical illumination; wall wash. |
| Dark corners | The room feels smaller | Add a cove or a floor lamp; bounce light. |

---

## 9. Lighting checklist

- [ ] Four layers are designed, not just specified.
- [ ] Lux, CCT, CRI and UGR are written per space.
- [ ] Daylight control is designed for the orientation.
- [ ] Controls have scenes and manual override.
- [ ] The render prompt names a time of day, a direction and a source.
- [ ] The render shows contact shadows and balanced window exposure.
- [ ] No visible point source at eye level.
- [ ] The lighting is co-ordinated with the ceiling and the AV.
