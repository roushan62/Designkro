"""BOQ / scope compliance.

The BOQ is the commercial truth of the project.  A render that shows a marble
reception when the BOQ says laminate is a *commercial error*, not an aesthetic
one.  This module:

1. normalises and totals the BOQ,
2. maps every line item to a zone,
3. derives the scope that the design *implies* for each space type,
4. reports gaps in both directions (BOQ without design, design without BOQ),
5. produces the scope matrix that the proposal deck and the renders must obey.
"""

from __future__ import annotations

from typing import Any

from . import io_utils as io
from .findings import Report

CATEGORY_ALIASES: dict[str, str] = {
    "civil": "civil",
    "civil works": "civil",
    "partition": "partitions",
    "partitions": "partitions",
    "drywall": "partitions",
    "gypsum": "partitions",
    "ceiling": "ceilings",
    "ceilings": "ceilings",
    "false ceiling": "ceilings",
    "flooring": "flooring",
    "floor": "flooring",
    "carpet": "flooring",
    "tile": "flooring",
    "door": "doors",
    "doors": "doors",
    "furniture": "furniture",
    "ff&e": "furniture",
    "ffe": "furniture",
    "workstation": "workstations",
    "workstations": "workstations",
    "seating": "seating",
    "chair": "seating",
    "chairs": "seating",
    "lighting": "lighting",
    "lights": "lighting",
    "electrical": "electrical",
    "power": "electrical",
    "hvac": "hvac",
    "ac": "hvac",
    "fire": "fire",
    "firefighting": "fire",
    "it": "it_av",
    "av": "it_av",
    "it_av": "it_av",
    "networking": "it_av",
    "signage": "signage",
    "graphics": "signage",
    "soft furnishings": "soft_furnishings",
    "soft_furnishings": "soft_furnishings",
    "curtains": "soft_furnishings",
    "blinds": "soft_furnishings",
    "greenery": "greenery",
    "landscaping": "greenery",
    "plants": "greenery",
    "washroom": "washroom",
    "sanitary": "washroom",
    "pantry": "pantry",
    "kitchen": "pantry",
    "misc": "misc",
    "miscellaneous": "misc",
    "preliminaries": "misc",
    "hs": "misc",
}

CATEGORY_LABELS = {
    "civil": "Civil & structure",
    "partitions": "Partitions & drywall",
    "ceilings": "Ceilings",
    "flooring": "Flooring",
    "doors": "Doors & ironmongery",
    "furniture": "Furniture (fixed)",
    "workstations": "Workstations",
    "seating": "Seating",
    "lighting": "Lighting",
    "electrical": "Electrical",
    "hvac": "HVAC",
    "fire": "Fire & life safety",
    "it_av": "IT / AV",
    "signage": "Signage & graphics",
    "soft_furnishings": "Soft furnishings",
    "greenery": "Greenery",
    "washroom": "Washroom & sanitary",
    "pantry": "Pantry equipment",
    "misc": "Preliminaries & misc",
}

SCOPE_VALUES = {"in_scope", "excluded", "by_client", "optional", "provisional"}

# What each space type *implies* commercially.  Used for the two-way gap check.
TYPE_SCOPE: dict[str, list[str]] = {
    "workstation": ["workstations", "electrical", "lighting", "hvac", "flooring", "ceilings"],
    "studio": ["workstations", "electrical", "lighting", "hvac", "flooring"],
    "cabin": ["furniture", "partitions", "doors", "lighting", "electrical", "hvac"],
    "md_cabin": ["furniture", "partitions", "doors", "lighting", "electrical", "hvac", "soft_furnishings"],
    "meeting": ["furniture", "seating", "it_av", "lighting", "partitions", "doors", "hvac"],
    "boardroom": ["furniture", "seating", "it_av", "lighting", "partitions", "doors", "soft_furnishings"],
    "training": ["furniture", "seating", "it_av", "lighting", "partitions", "hvac"],
    "reception": ["furniture", "signage", "lighting", "flooring", "partitions", "electrical"],
    "waiting": ["furniture", "seating", "lighting", "soft_furnishings"],
    "pantry": ["pantry", "plumbing", "flooring", "lighting", "electrical", "hvac"],
    "washroom": ["washroom", "plumbing", "flooring", "partitions", "lighting", "hvac"],
    "breakout": ["furniture", "seating", "lighting", "greenery", "electrical"],
    "phone_booth": ["furniture", "lighting", "electrical", "partitions"],
    "focus": ["furniture", "seating", "lighting", "acoustics", "partitions"],
    "wellness": ["furniture", "plumbing", "lighting", "hvac", "flooring"],
    "server": ["electrical", "hvac", "fire", "it_av"],
    "store": ["partitions", "doors", "lighting", "electrical"],
    "circulation": ["flooring", "ceilings", "lighting", "signage", "fire"],
    "terrace": ["greenery", "lighting", "flooring", "furniture"],
}

# Extra categories that appear in the implied list but are not BOQ categories.
EXTRA_CATEGORIES = {"plumbing", "acoustics"}

REQUIRED_COLUMNS = ["item_id", "category", "description"]


def normalise_category(raw: str) -> str:
    key = str(raw or "").strip().lower().replace("-", " ")
    key = " ".join(key.split())
    return CATEGORY_ALIASES.get(key, key or "misc")


def parse(project, report: Report | None = None) -> dict[str, Any]:
    report = report or Report(scope="BOQ & scope compliance")
    rows = project.boq
    if not rows:
        report.info("BOQ_EMPTY", "No BOQ supplied — the proposal will be concept-only and unpriced.")
        return {"items": [], "totals": {}, "by_category": [], "by_zone": [], "matrix": [], "metrics": {}}

    items: list[dict[str, Any]] = []
    seen: set[str] = set()
    for idx, raw in enumerate(rows, start=2):
        iid = str(raw.get("item_id") or raw.get("id") or "").strip()
        if not iid:
            iid = f"BOQ-{idx:03d}"
            report.warn("BOQ_ID_MISSING", f"Row {idx} has no item_id; generated {iid}.", "Give every line a stable id.")
        if iid in seen:
            report.err("BOQ_ID_DUPLICATE", f"Duplicate item_id {iid}.", "Make ids unique.", zone=iid)
        seen.add(iid)

        cat = normalise_category(str(raw.get("category") or ""))
        scope = str(raw.get("scope") or "in_scope").strip().lower().replace("-", "_").replace(" ", "_")
        if scope not in SCOPE_VALUES:
            report.warn(
                "BOQ_SCOPE_UNKNOWN",
                f"{iid} has scope {scope!r}; treated as in_scope.",
                "Use in_scope | excluded | by_client | optional | provisional.",
                zone=iid,
            )
            scope = "in_scope"
        qty = io.as_number(raw.get("quantity") or raw.get("qty"), default=0.0)
        rate = io.as_number(raw.get("rate") or raw.get("rate_inr"), default=0.0)
        amount = qty * rate if rate else io.as_number(raw.get("amount") or raw.get("amount_inr"), default=0.0)
        zone = str(raw.get("zone_id") or raw.get("location") or "").strip()
        desc = str(raw.get("description") or "").strip()
        if not desc:
            report.err("BOQ_DESC_MISSING", f"{iid} has no description.", "Describe the item and its specification.", zone=iid)
        if qty <= 0 and scope == "in_scope":
            report.warn(
                "BOQ_QTY_ZERO",
                f"{iid} ({desc[:40]}) has zero quantity.",
                "Confirm quantity; a zero-qty in-scope item cannot be priced or rendered.",
                zone=iid,
            )
        if scope == "in_scope" and rate <= 0:
            report.info(
                "BOQ_RATE_MISSING",
                f"{iid} has no rate — the item is in scope but unpriced.",
                "Add a rate to produce a cost-per-m² comparison.",
                zone=iid,
            )
        items.append(
            {
                "item_id": iid,
                "category": cat,
                "category_label": CATEGORY_LABELS.get(cat, cat.replace("_", " ").title()),
                "description": desc,
                "zone_id": zone,
                "quantity": qty,
                "unit": str(raw.get("unit") or "").strip(),
                "rate": rate,
                "amount": round(amount, 2),
                "scope": scope,
                "notes": str(raw.get("notes") or "").strip(),
                "spec": str(raw.get("spec") or raw.get("specification") or "").strip(),
            }
        )

    in_scope = [i for i in items if i["scope"] == "in_scope"]
    total = sum(i["amount"] for i in in_scope)

    by_cat: dict[str, dict[str, Any]] = {}
    for i in items:
        c = by_cat.setdefault(i["category"], {"category": i["category"], "label": i["category_label"], "amount": 0.0, "count": 0, "in_scope": 0})
        c["amount"] += i["amount"]
        c["count"] += 1
        if i["scope"] == "in_scope":
            c["in_scope"] += 1
    by_category = sorted(by_cat.values(), key=lambda x: -x["amount"])

    by_zone: dict[str, dict[str, Any]] = {}
    for i in items:
        z = i["zone_id"] or "UNASSIGNED"
        e = by_zone.setdefault(z, {"zone_id": z, "amount": 0.0, "count": 0, "categories": set()})
        e["amount"] += i["amount"]
        e["count"] += 1
        e["categories"].add(i["category"])
    by_zone_list = [
        {"zone_id": k, "amount": round(v["amount"], 2), "count": v["count"], "categories": sorted(v["categories"])}
        for k, v in sorted(by_zone.items(), key=lambda kv: -kv[1]["amount"])
    ]

    zone_ids = {str(z.get("zone_id")) for z in project.areas if z.get("zone_id")}
    unassigned = [i for i in items if not i["zone_id"]]
    if unassigned:
        report.warn(
            "BOQ_ZONE_MISSING",
            f"{len(unassigned)} BOQ items have no zone_id; they cannot be tied to a rendered space.",
            "Map each item to a zone, or use 'COMMON' for shared scope.",
            evidence=", ".join(i["item_id"] for i in unassigned[:8]),
        )
    unknown = sorted({i["zone_id"] for i in items if i["zone_id"] and i["zone_id"] not in zone_ids and i["zone_id"] != "COMMON"})
    if unknown:
        report.warn(
            "BOQ_ZONE_UNKNOWN",
            f"{len(unknown)} BOQ zone ids do not exist in areas.csv.",
            "Fix the zone mapping so scope and design reconcile.",
            evidence=", ".join(unknown[:12]),
        )
    no_boq_zones = sorted(zone_ids - {i["zone_id"] for i in items})
    if no_boq_zones and len(no_boq_zones) <= 20:
        report.info(
            "BOQ_ZONE_UNPRICED",
            f"{len(no_boq_zones)} zones have no BOQ line (may be by-client or excluded).",
            "Confirm each is intentional and note it in the scope matrix.",
            evidence=", ".join(no_boq_zones),
        )

    matrix = build_scope_matrix(project, items, report)

    gross = project.gross_area_m2
    metrics = {
        "boq_items": len(items),
        "in_scope_items": len(in_scope),
        "boq_total": round(total, 2),
        "boq_total_inr": round(total, 2),
        "cost_per_m2": round(total / gross, 2) if gross else None,
        "cost_per_sqft": round(total / (gross * 10.7639), 2) if gross else None,
        "categories": len(by_category),
        "zones_with_boq": len([z for z in by_zone_list if z["zone_id"] not in ("UNASSIGNED",)]),
        "unassigned_items": len(unassigned),
        "scope_gaps": sum(1 for m in matrix if m["status"] == "missing"),
    }
    report.metrics.update({k: v for k, v in metrics.items() if v is not None})
    if gross and total:
        report.ok("BOQ_COST_PER_M2", f"BOQ value is ₹{total/gross:,.0f}/m² (₹{total/(gross*10.7639):,.0f}/sq ft).")
    return {
        "items": items,
        "totals": {"amount": round(total, 2), "in_scope": len(in_scope), "all": len(items)},
        "by_category": by_category,
        "by_zone": by_zone_list,
        "matrix": matrix,
        "metrics": metrics,
    }


def build_scope_matrix(project, items: list[dict[str, Any]], report: Report) -> list[dict[str, Any]]:
    """Two-way check: implied scope vs supplied scope, per zone."""
    present: dict[str, set[str]] = {}
    for i in items:
        if i["scope"] in ("excluded",):
            continue
        z = i["zone_id"] or "COMMON"
        present.setdefault(z, set()).add(i["category"])

    common = present.get("COMMON", set())
    rows: list[dict[str, Any]] = []
    for z in project.areas:
        zid = str(z.get("zone_id") or "").strip()
        ztype = str(z.get("type") or "").strip().lower()
        implied = set(TYPE_SCOPE.get(ztype, []))
        if not implied:
            continue
        have = present.get(zid, set()) | common
        for cat in sorted(implied):
            if cat in EXTRA_CATEGORIES:
                # Plumbing/acoustics are usually inside another package.
                status = "covered" if ("plumbing" in cat and ({"washroom", "pantry"} & have)) or "partitions" in have else "implied"
                rows.append(
                    {
                        "zone_id": zid,
                        "zone_name": z.get("name", ""),
                        "space_type": ztype,
                        "element": cat,
                        "status": status,
                        "boq_items": [],
                        "note": "Usually inside the washroom/pantry or partition package — confirm.",
                    }
                )
                continue
            if cat in have:
                status = "covered"
                matched = [i["item_id"] for i in items if i["zone_id"] == zid and i["category"] == cat]
            elif cat in common:
                status = "covered"
                matched = [i["item_id"] for i in items if i["zone_id"] == "COMMON" and i["category"] == cat]
            else:
                status = "missing"
                matched = []
                report.warn(
                    "BOQ_SCOPE_GAP",
                    f"{zid} ({z.get('name','')}) implies {cat} scope but no BOQ line covers it.",
                    f"Add a {cat} line to the BOQ, or mark it excluded/by-client in the scope matrix.",
                    zone=zid,
                )
            rows.append(
                {
                    "zone_id": zid,
                    "zone_name": z.get("name", ""),
                    "space_type": ztype,
                    "element": cat,
                    "status": status,
                    "boq_items": matched,
                    "note": "",
                }
            )
    return rows


def to_markdown(boq: dict[str, Any], project_name: str = "") -> str:
    lines = ["# BOQ & scope compliance", ""]
    if project_name:
        lines += [f"**Project:** {project_name}", ""]
    totals = boq.get("totals", {})
    metrics = boq.get("metrics", {})
    lines += [
        "## Summary",
        "",
        f"- Line items: **{totals.get('all', 0)}** ({totals.get('in_scope', 0)} in scope)",
        f"- BOQ value: **{io.fmt_inr(totals.get('amount', 0))}**",
        f"- Cost per m²: **{io.fmt_inr(metrics.get('cost_per_m2'))}**",
        f"- Cost per sq ft: **₹{metrics.get('cost_per_sqft', 0):,.0f}**" if metrics.get("cost_per_sqft") else "",
        f"- Scope gaps: **{metrics.get('scope_gaps', 0)}**",
        "",
    ]
    lines = [l for l in lines if l is not None]
    cats = boq.get("by_category", [])
    if cats:
        lines += ["## By category", "", "| Category | Items | In scope | Value |", "| --- | ---: | ---: | ---: |"]
        for c in cats:
            lines.append(f"| {c['label']} | {c['count']} | {c['in_scope']} | {io.fmt_inr(c['amount'])} |")
        lines.append("")
    zones = boq.get("by_zone", [])
    if zones:
        lines += ["## By zone", "", "| Zone | Items | Value | Categories |", "| --- | ---: | ---: | --- |"]
        for z in zones[:40]:
            lines.append(f"| {z['zone_id']} | {z['count']} | {io.fmt_inr(z['amount'])} | {', '.join(z['categories'][:6])} |")
        lines.append("")
    matrix = boq.get("matrix", [])
    gaps = [m for m in matrix if m["status"] == "missing"]
    if gaps:
        lines += ["## Scope gaps", "", "| Zone | Space | Element | Action |", "| --- | --- | --- | --- |"]
        for m in gaps[:60]:
            lines.append(f"| {m['zone_id']} | {m['zone_name']} | {m['element']} | Add to BOQ or mark excluded |")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
