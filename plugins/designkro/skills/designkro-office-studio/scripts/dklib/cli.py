"""Designkro command line.

    python3 scripts/dk.py init --out ./my-project
    python3 scripts/dk.py ingest --project ./my-project
    python3 scripts/dk.py concept --project ./my-project --style biophilic-contemporary
    python3 scripts/dk.py renders --project ./my-project
    python3 scripts/dk.py render  --project ./my-project --provider manual
    python3 scripts/dk.py assemble --project ./my-project
    python3 scripts/dk.py qc --project ./my-project

Every command is idempotent and writes a machine-readable artefact next to the
human-readable one, so the same pipeline can run in a studio or in CI.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Any

from . import areas as areas_mod
from . import boq as boq_mod
from . import concept as concept_mod
from . import deck as deck_mod
from . import deliver
from . import html3d
from . import io_utils as io
from . import model as model_mod
from . import photoreal
from . import plan_svg
from . import pptx
from . import qc as qc_mod
from . import render_client
from . import render_plan as rp_mod
from . import sketchup
from . import styles
from .findings import Report
from .project import Project

SKILL_ROOT = Path(__file__).resolve().parents[2]  # dklib -> scripts -> skill root
VERSION = "1.0.0"


# --------------------------------------------------------------------------- #
# Pipeline helpers
# --------------------------------------------------------------------------- #


def analyse(project: Project) -> tuple[dict[str, Any], Report]:
    report = Report(scope="Area & layout review")
    analysis = areas_mod.analyse(project, report)
    return analysis, report


def parse_boq(project: Project) -> tuple[dict[str, Any], Report]:
    report = Report(scope="BOQ & scope compliance")
    boq = boq_mod.parse(project, report)
    return boq, report


def ensure_concept(project: Project, analysis: dict[str, Any], boq: dict[str, Any], *,
                   style: str | None = None, overrides: dict[str, Any] | None = None,
                   force: bool = False) -> dict[str, Any]:
    if project.concept and not force:
        return project.concept
    c = concept_mod.build(project, analysis, boq, style_key=style, overrides=overrides)
    project.concept = c
    io.write_json(project.concept_path, c)
    io.write_text(project.out_dir / "concept.md", concept_mod.to_markdown(c, project.project_name, project.client_name))
    return c


def ensure_render_plan(project: Project, concept: dict[str, Any], analysis: dict[str, Any], *,
                       shots_per_zone: int = 2, max_shots: int = 60,
                       only_zones: list[str] | None = None) -> dict[str, Any]:
    rp = rp_mod.build(project, concept, analysis, shots_per_zone=shots_per_zone,
                      max_shots=max_shots, only_zones=only_zones)
    project.render_plan = rp
    io.write_json(project.render_plan_path, rp)
    rp_mod.write_prompt_pack(rp, project)
    return rp


def save_analysis(project: Project, analysis: dict[str, Any]) -> None:
    io.write_json(project.out_dir / "areas.json", {
        "metrics": analysis.get("metrics", {}),
        "zones": analysis.get("zones", []),
        "by_type": analysis.get("by_type", {}),
    })
    io.write_text(project.out_dir / "areas.md", areas_mod.to_markdown(analysis, project.project_name))


def save_boq(project: Project, boq: dict[str, Any]) -> None:
    io.write_json(project.out_dir / "boq.json", boq)
    io.write_text(project.out_dir / "boq.md", boq_mod.to_markdown(boq, project.project_name))
    matrix = boq.get("matrix", [])
    if matrix:
        io.write_csv(
            project.out_dir / "scope-matrix.csv",
            matrix,
            ["zone_id", "zone_name", "space_type", "element", "status", "boq_items", "note"],
        )


# --------------------------------------------------------------------------- #
# Commands
# --------------------------------------------------------------------------- #


def cmd_init(args) -> int:
    # --out is the original flag; --project is accepted as an alias so that
    # every Designkro command reads the same way.
    root = Path(args.out or args.project).expanduser().resolve()
    if root.exists() and any(root.iterdir()) and not args.force:
        print(f"error: {root} is not empty (use --force to overwrite)", file=sys.stderr)
        return 2
    io.ensure_dir(root)
    templates = SKILL_ROOT / "assets" / "templates"
    for name in ("brief.yaml", "client.yaml", "areas.csv", "boq.csv"):
        src = templates / name
        dst = root / name
        if src.exists() and not dst.exists():
            shutil.copyfile(src, dst)
    (root / "renders" / "images").mkdir(parents=True, exist_ok=True)
    (root / "out").mkdir(parents=True, exist_ok=True)

    # Stamp the values passed on the command line into the brief/client.
    brief_path = root / "brief.yaml"
    if brief_path.exists():
        text = brief_path.read_text(encoding="utf-8")
        for key, value in (
            ("project_name", args.project_name),
            ("client_name", args.client),
            ("city", args.city),
            ("gross_area_m2", args.area),
            ("headcount", args.people),
            ("style_key", args.style),
        ):
            text = io.set_yaml_value(text, key, value)
        if args.area:
            text = io.set_yaml_value(text, "gross_area_sqft", round(args.area * 10.7639))
        brief_path.write_text(text, encoding="utf-8")
    client_path = root / "client.yaml"
    if client_path.exists() and args.client:
        text = client_path.read_text(encoding="utf-8")
        text = io.set_yaml_value(text, "company", args.client)
        client_path.write_text(text, encoding="utf-8")
    io.write_text(root / "README.md", f"""# {root.name}

A Designkro project.  Files:

| File | What it is |
| --- | --- |
| `brief.yaml` | Project, client, goals, constraints, style, area |
| `client.yaml` | Client profile: sector, brand, culture, decision makers |
| `areas.csv` | The 2D drawing turned into a checked area schedule |
| `boq.csv` | Optional bill of quantities — the commercial scope lock |
| `plan.json` | Optional dimensioned plan for the 3D viewer and plan sheet |
| `concept.json` | The design concept (generated, then edited) |
| `renders/plan.json` | The shot list and prompts |
| `renders/images/` | The rendered images |
| `out/` | Proposal, ZIP, 3D preview, SketchUp script, plan sheet |

Next: fill in `brief.yaml`, `client.yaml` and `areas.csv`, then

    python3 dk.py concept --project .
    python3 scripts/../../..  # see README for the skill path
""")
    print(f"created {root}")
    print("next: edit brief.yaml, client.yaml, areas.csv, then run `dk concept`")
    return 0


def cmd_ingest(args) -> int:
    project = Project.load(args.project)
    root = project.root
    for flag, name in (("brief", "brief.yaml"), ("client", "client.yaml"), ("areas", "areas.csv"), ("boq", "boq.csv"), ("plan", "plan.json")):
        src = getattr(args, flag, None)
        if src:
            shutil.copyfile(src, root / name)
            print(f"copied {src} -> {root / name}")
    project = Project.load(root)
    analysis, arep = analyse(project)
    boq, brep = parse_boq(project)
    save_analysis(project, analysis)
    save_boq(project, boq)
    project.cache["areas"] = {"metrics": analysis.get("metrics", {})}
    project.cache["boq"] = {"metrics": boq.get("metrics", {})}
    project.save_cache()
    print(json.dumps(project.summary(), indent=2))
    print()
    print(arep.to_console())
    print(brep.to_console())
    return 0 if (arep.passed and brep.passed) else 1


def cmd_areas(args) -> int:
    project = Project.load(args.project)
    analysis, report = analyse(project)
    save_analysis(project, analysis)
    if args.json:
        print(json.dumps({"metrics": analysis.get("metrics", {}), "report": report.to_dict()}, indent=2))
    else:
        print(report.to_console())
        print()
        print(areas_mod.to_markdown(analysis, project.project_name))
    return 0 if report.passed else 1


def cmd_boq(args) -> int:
    project = Project.load(args.project)
    boq, report = parse_boq(project)
    save_boq(project, boq)
    if args.json:
        print(json.dumps({"metrics": boq.get("metrics", {}), "report": report.to_dict()}, indent=2))
    else:
        print(report.to_console())
        print()
        print(boq_mod.to_markdown(boq, project.project_name))
    return 0 if report.passed else 1


def cmd_concept(args) -> int:
    project = Project.load(args.project)
    analysis, arep = analyse(project)
    boq, brep = parse_boq(project)
    overrides = {}
    for k in ("big_idea", "tagline", "narrative"):
        if getattr(args, k, None):
            overrides[k] = getattr(args, k)
    c = ensure_concept(project, analysis, boq, style=args.style, overrides=overrides, force=args.force)
    print(f"concept: {c.get('big_idea')} — {c.get('tagline')}")
    print(f"style: {c.get('style_name')} ({c.get('style_key')})")
    print(f"area intents: {len(c.get('area_intents', []))}")
    print(f"written: {project.concept_path}")
    print(f"markdown: {project.out_dir / 'concept.md'}")
    if arep.errors or brep.errors:
        print()
        print(arep.to_console(quiet=True))
        print(brep.to_console(quiet=True))
        return 1
    return 0


def cmd_renders(args) -> int:
    project = Project.load(args.project)
    analysis, _ = analyse(project)
    concept = ensure_concept(project, analysis, parse_boq(project)[0], style=args.style)
    only = [z.strip() for z in args.only.split(",")] if args.only else None
    rp = ensure_render_plan(project, concept, analysis, shots_per_zone=args.shots_per_zone,
                            max_shots=args.max_shots, only_zones=only)
    print(f"shots: {rp['metrics']['shots']} across {rp['metrics']['zones_covered']} zones")
    print(f"written: {project.render_plan_path}")
    print(f"prompts: {project.renders_dir / 'render_prompts.md'}")
    return 0


def cmd_render(args) -> int:
    project = Project.load(args.project)
    rp = project.render_plan
    if not rp.get("shots"):
        print("error: no render plan; run `dk renders` first", file=sys.stderr)
        return 2
    result = render_client.run_jobs(
        project, rp, provider=args.provider, model=args.model, command=args.command,
        workers=args.workers, limit=args.limit, overwrite=args.overwrite,
        dry_run=args.dry_run,
    )
    print(json.dumps(result["summary"], indent=2))
    if result["summary"]["errors"]:
        for job in result["jobs"]:
            if job["status"] == "error":
                print(f"  {job['shot_id']}: {job['error']}")
        return 1
    return 0


def cmd_assemble(args) -> int:
    project = Project.load(args.project)
    analysis, arep = analyse(project)
    boq, brep = parse_boq(project)
    save_analysis(project, analysis)
    save_boq(project, boq)
    concept = ensure_concept(project, analysis, boq, style=args.style)
    rp = project.render_plan or ensure_render_plan(project, concept, analysis,
                                                   shots_per_zone=args.shots_per_zone,
                                                   max_shots=args.max_shots)
    io.ensure_dir(project.out_dir)

    # plan sheet
    plan, traced = plan_svg.ensure_plan(project, analysis)
    project.plan = plan
    if not traced:
        io.write_json(project.plan_path, plan)
    plan_svg.render_svg(plan, project, analysis, project.out_dir / "plan.svg")

    # 3D + SketchUp
    html3d.write_html3d(project, analysis, concept)
    sketchup.write_sketchup(project, analysis, concept)
    model_mod.write_model(project, analysis, concept)

    # deck
    slides, media = deck_mod.build(project, concept, analysis, boq, rp,
                                   max_area_slides=args.max_area_slides)
    pptx.write_pptx(project.out_dir / "proposal.pptx", slides,
                    title=f"{project.project_name} — Interior design proposal",
                    author="Designkro", subject=f"Proposal for {project.client_name}",
                    slide_media=media)
    deck_mod.build_html_deck(project, concept, analysis, boq, rp, project.out_dir / "proposal.html")

    # zip
    zip_result = deliver.build_zip(project, rp, concept)

    # manifest + QC
    manifest = deliver.write_manifest(project, {
        "proposal_pptx": "out/proposal.pptx",
        "proposal_html": "out/proposal.html",
        "renders_zip": "out/renders.zip",
        "plan_svg": "out/plan.svg",
        "web_3d": "out/3d-preview.html",
        "sketchup": "out/build_model.rb",
        "concept": "concept.json",
        "areas": "out/areas.json",
        "boq": "out/boq.json",
    })
    gate = qc_mod.check_project(project, require_images=not args.allow_no_images, require_boq=args.require_boq)
    io.write_text(project.out_dir / "qc-report.md", gate.to_markdown(f"{project.project_name} — delivery gate"))
    io.write_json(project.out_dir / "qc-report.json", gate.to_dict())
    project.cache["areas"] = {"metrics": analysis.get("metrics", {})}
    project.cache["boq"] = {"metrics": boq.get("metrics", {})}
    project.cache["deliverables"] = manifest
    project.save_cache()

    print(f"slides: {len(slides)}")
    print(f"images in zip: {zip_result.get('images', 0)}")
    print(f"outputs: {project.out_dir}")
    print()
    print(gate.to_console())
    return 0 if gate.passed else 1


def cmd_plan(args) -> int:
    project = Project.load(args.project)
    analysis, _ = analyse(project)
    plan, traced = plan_svg.ensure_plan(project, analysis)
    project.plan = plan
    if not traced and not project.plan_path.exists():
        io.write_json(project.plan_path, plan)
    out = plan_svg.render_svg(plan, project, analysis, args.out or str(project.out_dir / "plan.svg"))
    print(f"written: {out}")
    if not traced:
        print("note: schematic plan generated from the area schedule; supply plan.json for a measured sheet.")
    return 0


def cmd_web3d(args) -> int:
    project = Project.load(args.project)
    analysis, _ = analyse(project)
    concept = ensure_concept(project, analysis, parse_boq(project)[0])
    out = html3d.write_html3d(project, analysis, concept, args.out)
    print(f"written: {out}")
    return 0


def cmd_sketchup(args) -> int:
    project = Project.load(args.project)
    analysis, _ = analyse(project)
    concept = ensure_concept(project, analysis, parse_boq(project)[0])
    paths = sketchup.write_sketchup(project, analysis, concept, args.out)
    for k, v in paths.items():
        print(f"{k}: {v}")
    return 0


def cmd_zip(args) -> int:
    project = Project.load(args.project)
    concept = ensure_concept(project, analyse(project)[0], parse_boq(project)[0])
    result = deliver.build_zip(project, project.render_plan, concept, args.out)
    print(json.dumps({k: v for k, v in result.items() if k != "manifest"}, indent=2))
    return 0 if result.get("images") else 1


def cmd_qc(args) -> int:
    project = Project.load(args.project)
    report = qc_mod.check_project(project, require_images=not args.allow_no_images, require_boq=args.require_boq)
    if args.json:
        print(json.dumps(report.to_dict(), indent=2))
    else:
        print(report.to_console(quiet=args.quiet))
    if args.write:
        io.write_text(project.out_dir / "qc-report.md", report.to_markdown(f"{project.project_name} — delivery gate"))
        io.write_json(project.out_dir / "qc-report.json", report.to_dict())
    if not report.passed:
        return 1
    if args.strict and report.warnings:
        return 1
    return 0


def cmd_report(args) -> int:
    project = Project.load(args.project)
    report = qc_mod.check_project(project, require_images=not args.allow_no_images, require_boq=args.require_boq)
    io.write_text(project.out_dir / "qc-report.md", report.to_markdown(f"{project.project_name} — delivery gate"))
    io.write_json(project.out_dir / "qc-report.json", report.to_dict())
    print(project.out_dir / "qc-report.md")
    return 0 if report.passed else 1


def cmd_all(args) -> int:
    # sub-commands may read flags that `all` does not expose; default them.
    defaults = {
        "force": False,
        "allow_no_images": False,
        "require_boq": False,
        "only": None,
        "style": None,
        "shots_per_zone": 2,
        "max_shots": 60,
        "max_area_slides": 12,
        "overrides": None,
    }
    for attr, default in defaults.items():
        if not hasattr(args, attr):
            setattr(args, attr, default)
    for name in ("ingest", "concept", "renders", "assemble"):
        fn = globals()[f"cmd_{name}"]
        rc = fn(args)
        if rc != 0 and name != "assemble":
            return rc
    return 0


# --------------------------------------------------------------------------- #
# Parser
# --------------------------------------------------------------------------- #


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="dk", description="Designkro — 2D to 3D interior design proposal engine")
    p.add_argument("--version", action="version", version=f"Designkro {VERSION}")
    sub = p.add_subparsers(dest="command", required=True)

    def common(sp):
        sp.add_argument("--project", required=True, help="project folder")

    sp = sub.add_parser("init", help="scaffold a new project folder")
    sp.add_argument("--out", help="project folder to create")
    sp.add_argument("--project", help="alias for --out")
    sp.add_argument("--client", help="client company name")
    sp.add_argument("--project-name", help="project name as the client knows it")
    sp.add_argument("--area", type=float, help="gross area in m²")
    sp.add_argument("--people", type=int, help="headcount")
    sp.add_argument("--city", help="project city")
    sp.add_argument("--style", help="style key from the style library")
    sp.add_argument("--force", action="store_true")
    sp.set_defaults(func=cmd_init)

    sp = sub.add_parser("ingest", help="copy inputs and run the area + BOQ checks")
    common(sp)
    for flag in ("brief", "client", "areas", "boq", "plan"):
        sp.add_argument(f"--{flag}")
    sp.set_defaults(func=cmd_ingest)

    sp = sub.add_parser("areas", help="review the area schedule")
    common(sp)
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_areas)

    sp = sub.add_parser("boq", help="review BOQ scope compliance")
    common(sp)
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_boq)

    sp = sub.add_parser("concept", help="generate the design concept")
    common(sp)
    sp.add_argument("--style", help="style key from assets/style-library/styles.json")
    sp.add_argument("--big-idea")
    sp.add_argument("--tagline")
    sp.add_argument("--narrative")
    sp.add_argument("--force", action="store_true")
    sp.set_defaults(func=cmd_concept)

    sp = sub.add_parser("renders", help="build the shot list and prompts")
    common(sp)
    sp.add_argument("--style")
    sp.add_argument("--shots-per-zone", type=int, default=2)
    sp.add_argument("--max-shots", type=int, default=60)
    sp.add_argument("--only", help="comma-separated zone ids")
    sp.set_defaults(func=cmd_renders)

    sp = sub.add_parser("render", help="execute the shot list through a provider")
    common(sp)
    sp.add_argument("--provider", default="manual", choices=["manual", "gemini", "openai", "command"])
    sp.add_argument("--model")
    sp.add_argument("--command", help="shell template with {prompt} {negative} {out} {shot_id} {zone}")
    sp.add_argument("--workers", type=int, default=3)
    sp.add_argument("--limit", type=int)
    sp.add_argument("--overwrite", action="store_true")
    sp.add_argument("--dry-run", action="store_true",
                    help="write the provider payloads to the run log without calling anything")
    sp.set_defaults(func=cmd_render)

    sp = sub.add_parser("assemble", help="build deck, ZIP, 3D preview, SketchUp script and plan sheet")
    common(sp)
    sp.add_argument("--style")
    sp.add_argument("--shots-per-zone", type=int, default=2)
    sp.add_argument("--max-shots", type=int, default=60)
    sp.add_argument("--max-area-slides", type=int, default=12)
    sp.add_argument("--allow-no-images", action="store_true",
                    help="do not fail (or warn) on missing hero renders")
    sp.add_argument("--require-boq", action="store_true")
    sp.set_defaults(func=cmd_assemble)

    sp = sub.add_parser("plan", help="write the dimensioned plan sheet (SVG)")
    common(sp)
    sp.add_argument("--out")
    sp.set_defaults(func=cmd_plan)

    sp = sub.add_parser("web3d", help="write the browser 3D preview")
    common(sp)
    sp.add_argument("--out")
    sp.set_defaults(func=cmd_web3d)

    sp = sub.add_parser("sketchup", help="write the SketchUp Ruby builder")
    common(sp)
    sp.add_argument("--out")
    sp.set_defaults(func=cmd_sketchup)

    sp = sub.add_parser("zip", help="package renders into a client ZIP")
    common(sp)
    sp.add_argument("--out")
    sp.set_defaults(func=cmd_zip)

    sp = sub.add_parser("qc", help="run the delivery gate")
    common(sp)
    sp.add_argument("--json", action="store_true")
    sp.add_argument("--strict", action="store_true")
    sp.add_argument("--quiet", action="store_true")
    sp.add_argument("--write", action="store_true")
    sp.add_argument("--allow-no-images", action="store_true")
    sp.add_argument("--require-boq", action="store_true")
    sp.set_defaults(func=cmd_qc)

    sp = sub.add_parser("report", help="write qc-report.md and qc-report.json")
    common(sp)
    sp.add_argument("--allow-no-images", action="store_true")
    sp.add_argument("--require-boq", action="store_true")
    sp.set_defaults(func=cmd_report)

    sp = sub.add_parser("all", help="ingest → concept → renders → assemble")
    common(sp)
    sp.add_argument("--style")
    sp.add_argument("--shots-per-zone", type=int, default=2)
    sp.add_argument("--max-shots", type=int, default=60)
    sp.add_argument("--max-area-slides", type=int, default=12)
    sp.add_argument("--allow-no-images", action="store_true")
    sp.add_argument("--require-boq", action="store_true")
    sp.add_argument("--force", action="store_true", help="overwrite concept.json")
    for flag in ("brief", "client", "areas", "boq", "plan"):
        sp.add_argument(f"--{flag}")
    sp.set_defaults(func=cmd_all)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except FileNotFoundError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except KeyError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
