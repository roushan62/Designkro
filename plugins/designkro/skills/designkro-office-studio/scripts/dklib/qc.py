"""The quality gate.  Nothing leaves Designkro without passing this.

Checks are grouped by deliverable and carry stable codes.  ``error`` blocks the
build (exit code 1); ``warning`` is surfaced to the designer.  The same report
is written as JSON (for CI) and Markdown (for the client file).
"""

from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path
from typing import Any

from . import areas as areas_mod
from . import boq as boq_mod
from . import concept as concept_mod
from . import io_utils as io
from . import photoreal
from . import render_plan as rp_mod
from .findings import Report, merge

MIN_IMAGE_PX = (1280, 720)
MIN_IMAGE_BYTES = 40_000


def check_project(project, *, require_images: bool = True, require_boq: bool = False) -> Report:
    report = Report(scope="Designkro delivery gate")
    if require_images:
        pass

    # ---- brief ---------------------------------------------------------- #
    brief = project.brief
    if not brief.get("project_name"):
        report.err("BRIEF_PROJECT", "brief.yaml has no project_name.", "Add the project name exactly as the client knows it.")
    if not brief.get("style_key") and not project.concept.get("style_key"):
        report.warn("BRIEF_STYLE", "No style_key in brief.yaml; defaulting to warm-minimal.", "Choose a style from assets/style-library/styles.json.")
    if not project.client_name or project.client_name == "Client":
        report.warn("BRIEF_CLIENT", "Client name is missing.", "Add client.yaml with company, sector and brand personality.")
    if not project.location:
        report.info("BRIEF_CITY", "Project city is missing.", "Add city — it drives code references, rates and material availability.")
    if not project.headcount:
        report.warn("BRIEF_HEADCOUNT", "Headcount is missing; density, washroom and pantry checks are skipped.", "Add headcount to brief.yaml.")
    if not project.gross_area_m2:
        report.err("BRIEF_AREA", "Gross area is missing; the programme cannot be reconciled.", "Add gross_area_m2 (and gross_area_sqft) to brief.yaml.")
    if not io.as_list(brief.get("goals") or brief.get("objectives")):
        report.warn("BRIEF_GOALS", "No project goals recorded.", "Add 3–5 measurable goals so the concept can be judged.")
    stage = str(brief.get("stage") or "issue").strip().lower()
    if stage not in ("concept", "dd", "issue"):
        report.warn("BRIEF_STAGE", f"Unknown stage {stage!r}; treating it as 'issue'.", "Use concept, dd or issue.")
        stage = "issue"
    report.metrics["stage"] = stage

    # ---- areas ---------------------------------------------------------- #
    analysis = areas_mod.analyse(project)
    area_report = Report(scope="Area & layout review")
    # re-run with a fresh report so findings are not duplicated
    area_report = Report(scope="Area & layout review")
    analysis = areas_mod.analyse(project, area_report)
    report.extend(area_report)
    report.metrics["zones"] = len(analysis.get("zones", []))

    # ---- boq ------------------------------------------------------------ #
    boq_report = Report(scope="BOQ & scope compliance")
    boq = boq_mod.parse(project, boq_report)
    if require_boq and not project.has_boq:
        boq_report.err("BOQ_REQUIRED", "A BOQ is required for this delivery gate.", "Supply boq.csv or run with --allow-no-boq.")
    report.extend(boq_report)

    # ---- concept -------------------------------------------------------- #
    c = project.concept
    if not c:
        report.err("CONCEPT_MISSING", "No concept.json — run `dk concept` first.", "Generate the concept, then edit it.")
    else:
        if not c.get("big_idea"):
            report.err("CONCEPT_IDEA", "Concept has no big idea.", "Write a nameable idea the client can repeat.")
        narrative = str(c.get("narrative", ""))
        if len(narrative) < 180:
            report.warn("CONCEPT_NARRATIVE", f"Concept narrative is only {len(narrative)} characters.", "Write at least two sentences a client can repeat.")
        if len(c.get("design_principles", [])) < 3:
            report.warn("CONCEPT_PRINCIPLES", "Fewer than three design principles.", "Add testable principles.")
        if len(c.get("material_palette", [])) < 5:
            report.warn("CONCEPT_PALETTE", "Fewer than five material families in the palette.", "A corporate floor needs floor, wall, ceiling, joinery and fabric at minimum.")
        intents = {a.get("zone_id") for a in c.get("area_intents", [])}
        missing = [z["zone_id"] for z in analysis.get("zones", []) if z["zone_id"] not in intents]
        if missing:
            report.warn(
                "CONCEPT_COVERAGE",
                f"{len(missing)} zones have no design intent: {', '.join(missing[:8])}.",
                "Add an intent for every zone or document the exception.",
            )
        for a in c.get("area_intents", []):
            if not a.get("intent"):
                report.warn("CONCEPT_INTENT_EMPTY", f"{a.get('zone_id')} has an empty intent.", "Write one sentence per space.", zone=a.get("zone_id", ""))
        # scope lock
        for v in c.get("scope_alignment", {}).get("value_add_items", [])[:50]:
            report.info(
                "CONCEPT_VALUE_ADD",
                f"{v['zone_id']} · {v['element']} is shown as a value-add, not in the BOQ.",
                "Confirm the client accepts this as an enhancement, or remove it from the render.",
                zone=v["zone_id"],
            )

    # ---- render plan ---------------------------------------------------- #
    rp = project.render_plan
    if not rp.get("shots"):
        report.err("RENDER_PLAN_MISSING", "No render plan — run `dk renders` first.", "Generate the shot list from the concept.")
    else:
        rp_report = Report(scope="Render plan")
        # coverage
        zones = {z["zone_id"] for z in analysis.get("zones", [])}
        covered = {s.get("zone_id") for s in rp["shots"]}
        missing = sorted(zones - covered)
        if missing:
            rp_report.warn("RENDER_COVERAGE", f"{len(missing)} zones have no shot: {', '.join(missing[:8])}.", "Add shots or document why.")
        else:
            rp_report.ok("RENDER_COVERAGE", f"All {len(zones)} zones have at least one shot.")
        for s in rp["shots"]:
            prompt = s.get("prompt", "")
            banned = photoreal.audit_prompt(prompt)
            if banned:
                rp_report.err(
                    "RENDER_BANNED_TOKEN",
                    f"{s.get('shot_id')} prompt contains non-photoreal language: {', '.join(banned)}.",
                    "Remove the token and rebuild.",
                    zone=s.get("zone_id", ""),
                )
            for anchor in ("photorealistic", "physically accurate", "contact shadows"):
                if anchor not in prompt.lower():
                    rp_report.warn(
                        "RENDER_ANCHOR_MISSING",
                        f"{s.get('shot_id')} prompt is missing the '{anchor}' anchor.",
                        "Rebuild the prompt with the photoreal guardrails.",
                        zone=s.get("zone_id", ""),
                    )
            if not s.get("acceptance"):
                rp_report.warn("RENDER_NO_ACCEPTANCE", f"{s.get('shot_id')} has no acceptance criteria.", "Add what the image must prove.", zone=s.get("zone_id", ""))
            for ref in s.get("boq_refs", []):
                item = next((i for i in boq.get("items", []) if i["item_id"] == ref), None)
                if item and item["scope"] != "in_scope":
                    rp_report.warn(
                        "RENDER_SCOPE_MISMATCH",
                        f"{s.get('shot_id')} references {ref}, which is {item['scope']}.",
                        "Do not render excluded/by-client scope as if it were included.",
                        zone=s.get("zone_id", ""),
                    )
        report.extend(rp_report)
        report.metrics["shots"] = len(rp["shots"])

    # ---- images --------------------------------------------------------- #
    image_report = check_images(project, rp, require_images=require_images, stage=stage)
    report.extend(image_report)

    # ---- deliverables --------------------------------------------------- #
    deliv_report = check_deliverables(project, rp)
    report.extend(deliv_report)

    # ---- summary -------------------------------------------------------- #
    counts = report.counts()
    report.metrics.update({"errors": counts["error"], "warnings": counts["warning"], "ok_checks": counts["ok"]})
    return report


def check_images(
    project, rp: dict[str, Any], *, require_images: bool = True, stage: str = "issue"
) -> Report:
    report = Report(scope="Render images")
    images = sorted(project.images_dir.glob("*")) if project.images_dir.exists() else []
    images = [p for p in images if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")]
    if not images:
        if require_images:
            report.err("IMAGE_NONE", "No render images found in renders/images/.", "Generate the renders, then re-run the gate.")
        else:
            report.warn("IMAGE_NONE", "No render images yet; the deck will be text-led.", "Generate renders before client issue.")
        return report

    seen: dict[str, str] = {}
    for p in images:
        h = io.sha256_file(p)
        if h in seen:
            report.warn("IMAGE_DUPLICATE", f"{p.name} is byte-identical to {seen[h]}.", "Replace with a distinct view.", evidence=h[:16])
        else:
            seen[h] = p.name
        try:
            from .pptx import image_size
            w, hgt = image_size(p)
        except Exception:
            w = hgt = 0
        if w and hgt:
            if w < MIN_IMAGE_PX[0] or hgt < MIN_IMAGE_PX[1]:
                report.warn(
                    "IMAGE_RESOLUTION",
                    f"{p.name} is {w}×{hgt} — below {MIN_IMAGE_PX[0]}×{MIN_IMAGE_PX[1]}.",
                    "Re-render at 16:9 and at least 1920×1080 for print-quality decks.",
                )
            ratio = w / hgt
            if not (1.55 <= ratio <= 1.95):
                report.info("IMAGE_ASPECT", f"{p.name} aspect is {ratio:.2f}, not 16:9.", "Crop to 16:9 for consistent slides.")
        if p.stat().st_size < MIN_IMAGE_BYTES:
            report.warn("IMAGE_SMALL", f"{p.name} is only {io.human_bytes(p.stat().st_size)}.", "Check the image is not blank or a placeholder.")

    # priority-1 coverage
    p1 = [s for s in rp.get("shots", []) if s.get("priority") == 1]
    have = {p.stem for p in images}
    have_zones = {s.split("-")[0] for s in have}
    missing = [s for s in p1 if s.get("shot_id") not in have and s.get("zone_id") not in have_zones]
    if missing and require_images:
        message = (
            f"{len(missing)} priority-1 spaces have no render: "
            f"{', '.join(s.get('zone_id') for s in missing[:8])}."
        )
        if stage in ("concept", "dd"):
            report.warn(
                "IMAGE_PRIORITY_PARTIAL",
                f"{message} The brief is at stage {stage!r}, so the deck is issued as visual-in-production.",
                "Label the missing spaces 'visual in production' in the deck and the ZIP readme, then re-run the gate at stage issue.",
            )
        else:
            report.err(
                "IMAGE_PRIORITY_MISSING",
                message,
                "Render the hero view for every client-facing space before issue.",
            )
    elif not missing:
        report.ok("IMAGE_PRIORITY", f"All {len(p1)} priority-1 spaces have a render.")
    report.metrics["images"] = len(images)
    report.metrics["images_mb"] = round(sum(p.stat().st_size for p in images) / 1e6, 2)
    return report


def check_deliverables(project, rp: dict[str, Any]) -> Report:
    report = Report(scope="Deliverables")
    out = project.out_dir
    if not out.exists():
        report.err("DELIVERY_EMPTY", "No out/ folder — run `dk assemble`.", "Build the deliverables first.")
        return report

    pptx = out / "proposal.pptx"
    if pptx.exists():
        try:
            with zipfile.ZipFile(pptx) as z:
                names = z.namelist()
                slides = [n for n in names if n.startswith("ppt/slides/slide") and n.endswith(".xml")]
                media = [n for n in names if n.startswith("ppt/media/")]
                if not slides:
                    report.err("DELIVERY_PPTX_EMPTY", "proposal.pptx contains no slides.", "Rebuild the deck.")
                else:
                    report.ok("DELIVERY_PPTX", f"proposal.pptx has {len(slides)} slides and {len(media)} embedded images.")
                    if len(slides) < 6:
                        report.warn("DELIVERY_PPTX_SHORT", f"Only {len(slides)} slides.", "A client proposal needs at least concept, plan, areas, materials and next steps.")
                    avail = len([
                        p for p in project.images_dir.glob("*")
                        if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")
                    ]) if project.images_dir.exists() else 0
                    if avail and len(media) < avail:
                        report.warn("DELIVERY_PPTX_IMAGES", f"Deck has {len(media)} images for {avail} available renders.", "Check image discovery and file names.")
                    elif avail:
                        report.ok("DELIVERY_PPTX_IMAGES", f"All {avail} available renders are placed in the deck.")
        except zipfile.BadZipFile:
            report.err("DELIVERY_PPTX_CORRUPT", "proposal.pptx is not a valid zip.", "Rebuild the deck.")
    else:
        report.err("DELIVERY_PPTX_MISSING", "proposal.pptx is missing.", "Run `dk assemble`.")

    zpath = out / "renders.zip"
    if zpath.exists():
        try:
            with zipfile.ZipFile(zpath) as z:
                imgs = [n for n in z.namelist() if n.lower().endswith((".png", ".jpg", ".jpeg"))]
                if imgs:
                    report.ok("DELIVERY_ZIP", f"renders.zip contains {len(imgs)} images.")
                else:
                    report.warn("DELIVERY_ZIP_EMPTY", "renders.zip contains no images yet.", "Generate renders, then rebuild the zip.")
                if not any("manifest" in n for n in z.namelist()):
                    report.warn("DELIVERY_ZIP_MANIFEST", "renders.zip has no manifest.json.", "Add a manifest for traceability.")
        except zipfile.BadZipFile:
            report.err("DELIVERY_ZIP_CORRUPT", "renders.zip is not a valid zip.", "Rebuild the zip.")
    else:
        report.err("DELIVERY_ZIP_MISSING", "renders.zip is missing.", "Run `dk assemble`.")

    for name, label in (("3d-preview.html", "3D preview"), ("plan.svg", "plan sheet"), ("build_model.rb", "SketchUp script")):
        p = out / name
        if p.exists():
            report.ok(f"DELIVERY_{name.split('.')[0].upper().replace('-', '_')}", f"{label} present ({io.human_bytes(p.stat().st_size)}).")
        else:
            report.warn(f"DELIVERY_{name.split('.')[0].upper().replace('-', '_')}_MISSING", f"{label} is missing.", f"Run the relevant command to generate {name}.")

    html = out / "3d-preview.html"
    if html.exists():
        text = html.read_text(encoding="utf-8", errors="ignore")
        if "three" not in text.lower():
            report.warn("DELIVERY_HTML3D", "3D preview does not reference three.js.", "Check the template.")
        if "importmap" not in text:
            report.info("DELIVERY_HTML3D_OFFLINE", "3D preview uses an import map; ensure the CDN is reachable or bundle three.js.")
    return report
