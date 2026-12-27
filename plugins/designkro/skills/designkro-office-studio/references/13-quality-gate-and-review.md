# 13 — The quality gate and review

A proposal is not finished when it looks good. It is finished when it passes a
written gate and a human review. This reference defines both.

---

## 1. The automated gate

Run:

```bash
python3 dk.py qc --project ./project
python3 dk.py qc --project ./project --strict
python3 dk.py qc --project ./project --json
```

Exit codes:

| Code | Meaning |
| --- | --- |
| 0 | Pass (with or without warnings) |
| 1 | One or more errors |
| 2 | Usage or file error |

`--strict` treats warnings as failures. Use it in CI; use the normal mode for a
studio review.

---

## 2. What the gate checks

| Area | Checks | Code prefix |
| --- | --- | --- |
| Brief | Project, client, city, headcount, area, goals, style | `BRIEF_*` |
| Areas | Reconciliation, circulation, density, seats, meeting ratio, washrooms, pantry, widths, heights, travel, daylight, adjacency, acoustics | `AREA_*` |
| BOQ | Ids, descriptions, quantities, rates, zones, scope gaps, cost per m² | `BOQ_*` |
| Concept | Big idea, narrative, principles, palette, area intents, scope alignment | `CONCEPT_*` |
| Render plan | Coverage, prompts, banned tokens, anchors, acceptance, scope refs | `RENDER_*` |
| Images | Existence, resolution, aspect, size, duplicates, priority coverage | `IMAGE_*` |
| Deliverables | PPTX, ZIP, HTML, plan, SketchUp, manifest | `DELIVERY_*` |

---

## 3. Severity

| Severity | Meaning | Action |
| --- | --- | --- |
| `error` | The deliverable is wrong or incomplete | Fix before issue |
| `warning` | A risk, an assumption or a quality gap | Fix or write into the assumptions |
| `info` | An observation worth knowing | Note it |
| `ok` | A check that passed | Nothing |

A gate with 0 errors and 5 warnings can be issued if the warnings are explained.
A gate with 1 error cannot.

### Stage-aware image checks

`stage` in `brief.yaml` decides how a missing hero render is reported:

| Stage | Meaning | Missing hero |
| --- | --- | --- |
| `concept` | Renders still in production; concept review | `IMAGE_PRIORITY_PARTIAL` warning |
| `dd` | Design development | warning |
| `issue` | Client issue | `IMAGE_PRIORITY_MISSING` error |

A concept-stage deck must label every space without a render as visual in
production, in the deck and in the ZIP readme. A concept-stage warning is not a
licence to ship to the client; it is a record that the work is honestly
unfinished.

---

## 4. The human review

The automated gate cannot judge taste, narrative or client fit. Run a 30-minute
review with three people: the designer, a senior architect, and someone who has
not seen the project.

### Review agenda

1. **The story (5 min).** Read the deck without the images. Does it make sense?
   Is the big idea clear? Is the client insight specific?
2. **The plan (5 min).** Does the concept explain the plan? Do the areas add up?
   Are the adjacencies sensible?
3. **The images (10 min).** For each render: geometry, materials, scale, light,
   people, scope. Use the 60-second review from `08-photorealism-guardrails.md`.
4. **The commercial (5 min).** Does the BOQ match the renders? Are the
   exclusions clear? Is the cost per m² credible?
5. **The handover (5 min).** Is the ZIP organised? Does the 3D preview open?
   Does the SketchUp script run? Is the readme honest?

### Review scoring

Score each dimension 1–5. Below 3 on any dimension, do not issue.

| Dimension | 1 | 3 | 5 |
| --- | --- | --- | --- |
| **Idea** | Generic | Clear | Ownable and memorable |
| **Plan** | Illogical | Workable | Elegant and buildable |
| **Visuals** | Fake | Believable | Photographic |
| **Materials** | Vague | Specified | Specified and sourced |
| **Commercial** | Missing | Plausible | Traceable and defensible |
| **Handover** | Incomplete | Complete | Effortless |

---

## 5. Sign-off

A proposal is signed off when:

- [ ] `dk qc` exits 0.
- [ ] Every error is fixed; every warning is explained.
- [ ] The human review scores 3 or above on every dimension.
- [ ] The client-facing exclusions are stated.
- [ ] The renders pass the photoreal score (12/16).
- [ ] The deck passes the eight-minute read test.
- [ ] The ZIP opens and the contact sheet works.
- [ ] The 3D preview opens in a browser.
- [ ] The SketchUp script runs.
- [ ] The revision is recorded.

Record the sign-off in `revisions.md`: date, reviewer, score, decision.

---

## 6. CI integration

Designkro is designed to run in CI:

```yaml
- name: Designkro gate
  run: python3 plugins/designkro/skills/designkro-office-studio/scripts/dk.py qc --project ./project --json > qc.json
```

The JSON report has a stable shape:

```json
{
  "scope": "Designkro delivery gate",
  "passed": false,
  "counts": {"error": 1, "warning": 4, "info": 2, "ok": 12},
  "metrics": {"zones": 27, "shots": 39, "images": 5},
  "findings": [{"severity": "error", "code": "IMAGE_PRIORITY_MISSING", "message": "..."}]
}
```

Use `passed` as the gate, `counts.error` as the build status, and `findings` to
annotate the pull request.

---

## 7. What to do with warnings

Do not delete warnings to make the report green. Handle them:

| Warning | Typical handling |
| --- | --- |
| `AREA_ASSUMED` | Write "areas assumed; verify on site" in the assumptions. |
| `AREA_DAYLIGHT` | Add a borrowed-light strategy or accept with a WELL note. |
| `AREA_ACOUSTIC_CONFLICT` | Add an acoustic note or move the room. |
| `BOQ_SCOPE_GAP` | Add a BOQ line or remove the element from the render. |
| `CONCEPT_VALUE_ADD` | Label it "option" in the deck and the ZIP. |
| `IMAGE_RESOLUTION` | Re-render at 1920 × 1080 or above. |
| `DELIVERY_PPTX_SHORT` | Add the missing slides (concept, plan, materials, next steps). |

A warning that is explained is a professional judgement. A warning that is
hidden is a risk.

---

## 8. Review checklist

- [ ] `dk qc` exits 0.
- [ ] The human review has three people, including one outsider.
- [ ] The deck reads without the images.
- [ ] Every render passes the 60-second review.
- [ ] The BOQ matches the renders.
- [ ] The exclusions are stated.
- [ ] The ZIP and the 3D preview work.
- [ ] The SketchUp script runs.
- [ ] The revision is recorded.
- [ ] The client is told what is design intent and what is verified.
