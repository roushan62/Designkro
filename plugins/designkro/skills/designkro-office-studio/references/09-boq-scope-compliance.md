# 09 — BOQ and scope compliance

The BOQ is not paperwork. It is the boundary between what the client is buying
and what the designer is imagining. A render that shows a marble reception when
the BOQ says laminate is not a creative choice; it is a commercial error that
will surface at the first invoice.

---

## 1. The scope lock

Every design element must be in one of five states:

| State | Meaning | Can it appear in a render? | Can it be priced? |
| --- | --- | --- | --- |
| `in_scope` | Included in the BOQ and the contract | Yes | Yes |
| `excluded` | Explicitly not included | No, unless labelled "not included" | No |
| `by_client` | The client's contractor or vendor supplies it | Only if labelled "by client" | No |
| `optional` | Priced as an option, not in the base | Only with an "option" label | Yes, separately |
| `provisional` | Allowance pending design or site | Only with a note | Provisional sum |

The rule: **a render may show an element only if it is `in_scope`, or explicitly
labelled as an option/value-add.** No exceptions.

---

## 2. The scope matrix

The scope matrix is a two-way check:

```
For every zone:
  implied scope (from the space type)  vs  supplied scope (from the BOQ)
```

`dk boq` builds it automatically from `TYPE_SCOPE` and writes
`out/scope-matrix.csv`. Read it in both directions:

- **Missing** — the design implies a category the BOQ does not buy. Add a line,
  or mark it excluded and remove it from the render.
- **Unassigned** — the BOQ has an item with no zone. Map it or mark it COMMON.
- **Unknown zone** — the BOQ references a zone that does not exist. Fix the id.
- **Unpriced** — the item is in scope but has no rate. Price it before the deck.

A clean matrix is not a guarantee of a clean project, but a dirty one is a
guarantee of a dispute.

---

## 3. Category map

| Category | What it covers | Typical unit |
| --- | --- | --- |
| `civil` | Demolition, structural openings, waterproofing | m² / lot |
| `partitions` | Gypsum, glass, acoustic, demountable | m² |
| `ceilings` | Gypsum, mineral fibre, rafts, exposed painting | m² |
| `flooring` | Timber, carpet, tile, stone, vinyl | m² |
| `doors` | Flush, fire-rated, glass, ironmongery | nos |
| `furniture` | Fixed joinery, reception desk, credenzas | nos / lot |
| `workstations` | Benching, sit-stand, screens | nos |
| `seating` | Task, meeting, executive, lounge | nos |
| `lighting` | Downlights, linear, decorative, controls | nos / lot |
| `electrical` | Power, data, floor boxes, distribution | nos / lot |
| `hvac` | VRF, AHU, diffusers, controls | lot |
| `fire` | Detection, sprinklers, hydrants, extinguishers | lot |
| `it_av` | Displays, cameras, audio, network, racks | lot |
| `signage` | Brand wall, wayfinding, room signs | nos / lot |
| `soft_furnishings` | Blinds, curtains, rugs, acoustic panels | m² |
| `greenery` | Green walls, planters, maintenance | m² / lot |
| `washroom` | Sanitary, cubicles, vanities, accessories | nos |
| `pantry` | Counter, equipment, servery | lot |
| `misc` | Preliminaries, protection, hoarding, cleaning | lot |

---

## 4. BOQ quality checks

Before you price or present, check:

- [ ] Every line has an id, a description and a category.
- [ ] Every line has a zone, or is marked `COMMON`.
- [ ] Every in-scope line has a quantity and a unit.
- [ ] Every in-scope line has a rate, or is explicitly a provisional sum.
- [ ] No duplicate ids.
- [ ] No zero-quantity in-scope items.
- [ ] No unknown zone ids.
- [ ] Excluded and by-client items are clearly marked.
- [ ] The total reconciles to the client's budget band, or the gap is explained.
- [ ] The scope matrix has no unexplained gaps.

---

## 5. Cost per m² benchmarks

Indicative 2026 Indian fit-out costs, excluding GST, AV, loose furniture and
base-build works. Use as a sanity check, not a quote.

| Level | Cost per sq ft | Cost per m² | What it buys |
| --- | --- | --- | --- |
| Basic | ₹900–1,400 | ₹9,700–15,000 | Laminate, carpet, gypsum, standard lighting, basic furniture. |
| Mid | ₹1,400–2,200 | ₹15,000–23,700 | Engineered timber, acoustic ceilings, glass partitions, ergonomic furniture. |
| Premium | ₹2,200–3,200 | ₹23,700–34,400 | Veneer, stone, custom joinery, feature lighting, high-spec AV. |
| Flagship | ₹3,200+ | ₹34,400+ | Imported finishes, bespoke furniture, complex lighting, museum-grade AV. |

A concept that lands 40% above the client's band is not a concept; it is a
redesign. Value-engineer before the deck.

---

## 6. Presenting scope without killing the dream

Clients do not want a spreadsheet; they want confidence. Present scope in three
layers:

1. **The promise** — what the design delivers, in one sentence.
2. **The packages** — six to nine categories with values, not sixty lines.
3. **The exclusions** — what is not included, stated plainly and early.

Never surprise a client with an exclusion after the render. Put the exclusions
on the same slide as the cost, or in the appendix with a clear heading.

---

## 7. Change control

Every change after sign-off is a variation. Record:

- what changed;
- why;
- the cost impact;
- the programme impact;
- who approved it.

Use the same ids as the BOQ. A variation without an id is a conversation, not a
record.

---

## 8. Common scope disputes

| Dispute | Cause | Prevention |
| --- | --- | --- |
| "The render showed marble" | Render used a material not in the BOQ | Scope lock; label value-adds. |
| "We assumed AV was included" | AV excluded but not stated | Exclusions slide; BOQ line. |
| "The furniture is not what we saw" | Loose furniture excluded or substituted | Specify make/model or "or equivalent"; show the actual range. |
| "The pantry equipment is missing" | Equipment in a separate package | Separate line; clear owner. |
| "The green wall died" | Maintenance excluded | Maintenance line; client sign-off. |
| "The ceiling is lower than the render" | Services not co-ordinated | Section drawing; co-ordination before render. |
| "The boardroom seats 10, not 14" | Render scale wrong | State the seat count; draw the furniture. |

---

## 9. Scope checklist

- [ ] Every render shot has BOQ references.
- [ ] Every reference is `in_scope`, or the shot is labelled.
- [ ] The scope matrix has no unexplained gaps.
- [ ] Exclusions are stated in the deck and the ZIP readme.
- [ ] The cost per m² is within the client's band, or the gap is explained.
- [ ] Every variation has an id, a reason and an approval.
