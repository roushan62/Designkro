"""Project container: where a Designkro job lives on disk and how it is read."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import io_utils as io


@dataclass
class Project:
    root: Path

    # ---- paths ---------------------------------------------------------- #
    @property
    def brief_path(self) -> Path:
        return self.root / "brief.yaml"

    @property
    def client_path(self) -> Path:
        return self.root / "client.yaml"

    @property
    def areas_path(self) -> Path:
        return self.root / "areas.csv"

    @property
    def boq_path(self) -> Path:
        return self.root / "boq.csv"

    @property
    def plan_path(self) -> Path:
        return self.root / "plan.json"

    @property
    def concept_path(self) -> Path:
        return self.root / "concept.json"

    @property
    def render_plan_path(self) -> Path:
        return self.root / "renders" / "plan.json"

    @property
    def renders_dir(self) -> Path:
        return self.root / "renders"

    @property
    def images_dir(self) -> Path:
        return self.root / "renders" / "images"

    @property
    def prompts_dir(self) -> Path:
        return self.root / "renders" / "prompts"

    @property
    def out_dir(self) -> Path:
        return self.root / "out"

    @property
    def cache_path(self) -> Path:
        return self.root / ".designkro" / "cache.json"

    # ---- data ----------------------------------------------------------- #
    brief: dict[str, Any] = field(default_factory=dict)
    client: dict[str, Any] = field(default_factory=dict)
    areas: list[dict[str, Any]] = field(default_factory=list)
    boq: list[dict[str, Any]] = field(default_factory=list)
    plan: dict[str, Any] = field(default_factory=dict)
    concept: dict[str, Any] = field(default_factory=dict)
    render_plan: dict[str, Any] = field(default_factory=dict)
    cache: dict[str, Any] = field(default_factory=dict)

    # ---- lifecycle ------------------------------------------------------ #
    @classmethod
    def load(cls, root: str | Path) -> "Project":
        p = cls(root=Path(root).expanduser().resolve())
        p.brief = io.load_structured(p.brief_path, {}) or {}
        p.client = io.load_structured(p.client_path, {}) or {}
        p.areas = io.read_csv(p.areas_path)
        p.boq = io.read_csv(p.boq_path)
        p.plan = io.read_json(p.plan_path, {}) or {}
        p.concept = io.read_json(p.concept_path, {}) or {}
        p.render_plan = io.read_json(p.render_plan_path, {}) or {}
        p.cache = io.read_json(p.cache_path, {}) or {}
        return p

    def save_cache(self) -> None:
        self.cache["updated_at"] = io.now_iso()
        io.write_json(self.cache_path, self.cache)

    def touch(self, *paths: Path) -> None:
        for p in paths:
            io.ensure_dir(p if p.suffix == "" else p.parent)

    # ---- convenience ---------------------------------------------------- #
    @property
    def project_name(self) -> str:
        return str(self.brief.get("project_name") or self.brief.get("name") or "Untitled project")

    @property
    def client_name(self) -> str:
        return str(
            self.client.get("company")
            or self.client.get("name")
            or self.brief.get("client_name")
            or "Client"
        )

    @property
    def headcount(self) -> int:
        for src in (self.brief, self.client):
            for key in ("headcount", "staff_count", "employees", "seats_required"):
                if src.get(key):
                    try:
                        return int(float(src[key]))
                    except (TypeError, ValueError):
                        continue
        return 0

    @property
    def gross_area_m2(self) -> float:
        for src in (self.brief, self.plan):
            for key in ("gross_area_m2", "built_up_area_m2", "area_m2", "carpet_area_m2"):
                if src.get(key):
                    try:
                        return float(src[key])
                    except (TypeError, ValueError):
                        continue
        return 0.0

    @property
    def gross_area_sqft(self) -> float:
        return self.gross_area_m2 * 10.7639

    @property
    def style_key(self) -> str:
        return str(self.brief.get("style_key") or self.concept.get("style_key") or "warm-minimal")

    @property
    def currency(self) -> str:
        return str(self.brief.get("currency") or "INR")

    @property
    def location(self) -> str:
        return str(self.brief.get("city") or self.brief.get("location") or self.client.get("city") or "")

    @property
    def has_boq(self) -> bool:
        return bool(self.boq)

    @property
    def has_concept(self) -> bool:
        return bool(self.concept.get("big_idea") or self.concept.get("narrative"))

    @property
    def has_render_plan(self) -> bool:
        return bool(self.render_plan.get("shots"))

    def area_by_id(self) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        for row in self.areas:
            zid = str(row.get("zone_id") or "").strip()
            if zid:
                out[zid] = row
        return out

    def summary(self) -> dict[str, Any]:
        return {
            "project": self.project_name,
            "client": self.client_name,
            "city": self.location,
            "headcount": self.headcount,
            "gross_area_m2": round(self.gross_area_m2, 2),
            "gross_area_sqft": round(self.gross_area_sqft, 0),
            "zones": len(self.areas),
            "boq_items": len(self.boq),
            "style_key": self.style_key,
            "shots": len(self.render_plan.get("shots", [])),
        }
