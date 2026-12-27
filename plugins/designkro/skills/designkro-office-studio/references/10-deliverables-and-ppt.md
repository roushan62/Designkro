# 10 — Deliverables and the proposal deck

The proposal is the product the client actually receives. It must be beautiful,
short, and impossible to misunderstand. This reference defines the deck, the ZIP
and the handover.

---

## 1. The narrative arc

A client proposal is a story in six beats. Do not skip a beat.

| Beat | Slide(s) | Question it answers |
| --- | --- | --- |
| 1. **Context** | Cover, brief | "Do you understand our business?" |
| 2. **Insight** | What we heard | "Did you listen?" |
| 3. **Idea** | Concept | "What is the big idea?" |
| 4. **Plan** | Strategy, area schedule, plan | "How does it work?" |
| 5. **Experience** | Hero renders, space studies, materials, light | "What will it feel like?" |
| 6. **Commitment** | BOQ, phasing, next steps | "What does it cost and what happens next?" |

The renders are the proof of beats 4 and 5. They are not the whole deck.

---

## 2. Slide-by-slide structure

| # | Slide | Content | Image? |
| --- | --- | --- | --- |
| 1 | Cover | Project, client, tagline, area, people, date | Hero render (full bleed) |
| 2 | The brief | Goals, constraints, area, people, BOQ status | No |
| 3 | What we heard | Client insight, three quotes, the tension | Optional |
| 4 | Design concept | Big idea, tagline, narrative, principles | No |
| 5 | Spatial strategy | Arrival, collaboration, focus, support, perimeter rule | Diagram |
| 6–8 | Hero renders | 2–3 priority spaces, full bleed with caption | Yes |
| 9 | Materiality | 5–7 families, specs, BOQ status | Swatches |
| 10 | Light | Four layers, lux, CCT, controls | Optional |
| 11 | Area schedule | Zones, areas, seats, coverage, circulation | Table |
| 12 | Commercial alignment | BOQ by package, cost per m², scope gaps | Table |
| 13–18 | Space studies | One per space: intent, key moves, image | Yes |
| 19 | Details | 4-up grid of junctions, furniture, planting | Yes |
| 20 | Visuals in production | Designed, priced spaces whose renders follow | No |
| 21 | Next steps | Sign-off, design development, costing, mobilisation | No |

The visuals-in-production slide is not optional when renders are missing. It is
the difference between an unfinished deck and a dishonest one.

Twelve to twenty-five slides is the right range. More than thirty and the client
stops reading.

---

## 3. Slide design rules

- **One idea per slide.** If a slide has two headlines, it is two slides.
- **The image is the hero.** Full bleed for hero shots; 60/40 split for studies.
- **Text is a caption, not an essay.** 20–40 words per slide, maximum.
- **Dark ground, warm accent.** Near-black `#0D0E0F`, ink `#F4F0E8`, accent
  `#C8A96A`. Renders look better on dark.
- **Consistent margins.** 0.85 in left/right, 0.7 in top, footer at 7.0 in.
- **Page numbers and project name** in the footer.
- **No clip art, no stock icons, no gradients.**
- **One accent colour per deck.** Do not use the brand palette as a rainbow.
- **Legible type.** Georgia for headlines, Arial for body; minimum 9 pt.

---

## 4. The cover

The cover is a promise. It needs:

- the project name, exactly as the client knows it;
- the client name;
- the tagline, in one line;
- area and headcount;
- the date;
- one hero image, full bleed, with a dark overlay so the text reads.

If there is no render yet, use a typographic cover with a strong accent rule.
Do not use a stock image.

---

## 5. The "what we heard" slide

This is the slide that wins the room. It proves you listened.

- Three short quotes from the client, verbatim, with attribution.
- One sentence that names the tension.
- One sentence that names what the design will do about it.

Example:

> "We need six quiet hours, not six meeting rooms." — Head of Analytics
> "A client should feel the quality in the first thirty seconds." — Brand lead
> "The last office was loud and beige." — Workplace manager
>
> The tension: a data floor that must be calm and a brand that must be felt.
> The response: a planted, daylit focus band and a crafted social core.

---

## 6. The concept slide

- Big idea, large, in the accent colour.
- Tagline, one line.
- Narrative, 60–120 words, in the body.
- Three to five principles in a side panel.
- No image, or a single abstract material swatch. Let the words land.

---

## 7. The area slide

- A table of the largest 12–16 zones: id, name, type, area, seats.
- Five metrics: programmed area, gross area, coverage, circulation, m²/seat.
- One line on what the numbers mean: "The plan is 100% reconciled; circulation
  is 25%, within the normal band."

Do not show all 40 rooms on one slide. Put the full schedule in the appendix or
the ZIP.

---

## 8. The commercial slide

- BOQ by package (6–9 categories), with values.
- Cost per m² and per sq ft.
- Scope gaps, stated plainly.
- Exclusions, stated plainly.
- One line: "This is a concept estimate; the BOQ will be firmed at design
  development."

Never present a cost without its exclusions.

---

## 9. The space study slide

- Image on the left 62%, dark panel on the right 38%.
- Zone name, shot title, area.
- One-paragraph intent.
- Three to five key moves.
- A small line: "Design intent render — verify dimensions and scope."

If a space has no render, use a text-only study with a diagram or a material
swatch. Do not leave a blank frame.

---

## 10. The ZIP

The client render set is a folder, not a pile of files.

```
renders.zip
  00-contact-sheet.html     open this first
  manifest.json             ids, titles, dimensions, SHA-256
  README.txt                what the images are and are not
  Z01_Reception/
    Z01-HERO.png
    Z01-DETAIL.png
  Z03_Workstation_A/
    Z03-HERO.png
  ...
```

Rules:

- Name files by zone id and shot type: `Z01-HERO.png`.
- Name folders by zone id and space name: `Z01_Reception`.
- Include a contact sheet that works offline.
- Include a manifest with hashes.
- Include a readme that states the limitations.
- Do not include working files, PSDs or prompt logs unless the client asks.

---

## 11. The handover message

Write it like a senior architect, not a file dump:

```
Subject: Meridian Analytics — concept proposal and render set

Hi [name],

Attached is the concept proposal and the render set for the Gurugram HQ.

The idea: The Breathing Plan — a daylit focus band at the glazing and a
planted social core. It resolves the tension you described between six quiet
hours and a client experience that feels like Meridian.

What is in the pack:
- proposal.pptx — 17 slides, the story and the renders
- renders.zip — 5 hero renders, contact sheet and manifest
- plan.svg — the area plan we have worked from
- 3d-preview.html — open in any browser to walk the floor
- build_model.rb — run in SketchUp to generate the .skp

Three decisions we need from you:
1. Confirm the focus/collaboration ratio (currently 70/30).
2. Approve the material palette, or tell us which family to change.
3. Confirm the boardroom seat count (currently 14).

Assumptions and exclusions are on slide 12 and in the ZIP readme. The renders
are design intent; dimensions and finishes must be verified on site.

Next step: a 60-minute review on [date], then we move to design development.

Best,
[name]
```

---

## 12. Version control

- Name files with the project and revision: `Meridian_Concept_R03.pptx`.
- Keep a `revisions.md` in the project folder: date, change, reason, approved by.
- Never overwrite a client-issued file. Issue a new revision.
- Keep the source `concept.json`, `areas.csv` and `boq.csv` with each revision.

---

## 13. Deck checklist

- [ ] Cover has project, client, tagline, area, people, date, hero image.
- [ ] The brief slide states goals, constraints and BOQ status.
- [ ] The "what we heard" slide has three real quotes and the tension.
- [ ] The concept slide has the big idea, tagline, narrative and principles.
- [ ] The strategy slide has four moves and one perimeter rule.
- [ ] Two to three hero renders are full bleed with captions.
- [ ] Materials and light each have a slide with numbers, not adjectives.
- [ ] The area slide shows the largest zones and five metrics.
- [ ] The commercial slide shows packages, cost per m² and exclusions.
- [ ] Every space study has an image, an intent and three to five moves.
- [ ] The next-steps slide has four actions and a date.
- [ ] No slide has more than 40 words of body text.
- [ ] The deck passes the "read in eight minutes" test.
