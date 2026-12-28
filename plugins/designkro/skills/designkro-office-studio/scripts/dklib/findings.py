"""Findings: the shared vocabulary for every check in Designkro.

Every command emits findings with a stable code so that enterprise teams can
wire Designkro into CI and fail a build on ``error`` while letting ``warning``
through.  Codes are ``AREA_*``, ``BOQ_*``, ``RENDER_*``, ``DELIVERY_*``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable

SEVERITY_ORDER = {"error": 0, "warning": 1, "info": 2, "ok": 3}


@dataclass
class Finding:
    severity: str  # error | warning | info | ok
    code: str
    message: str
    fix: str = ""
    zone: str = ""
    evidence: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "severity": self.severity,
            "code": self.code,
            "message": self.message,
            "fix": self.fix,
            "zone": self.zone,
            "evidence": self.evidence,
        }

    def render(self) -> str:
        icon = {"error": "✖", "warning": "▲", "info": "•", "ok": "✔"}.get(self.severity, "•")
        head = f"{icon} [{self.code}] {self.message}"
        if self.zone:
            head += f"  (zone: {self.zone})"
        lines = [head]
        if self.evidence:
            lines.append(f"    evidence: {self.evidence}")
        if self.fix:
            lines.append(f"    fix: {self.fix}")
        return "\n".join(lines)


@dataclass
class Report:
    scope: str
    findings: list[Finding] = field(default_factory=list)
    metrics: dict[str, Any] = field(default_factory=dict)

    def add(
        self,
        severity: str,
        code: str,
        message: str,
        fix: str = "",
        zone: str = "",
        evidence: str = "",
    ) -> None:
        if severity not in SEVERITY_ORDER:
            raise ValueError(f"unknown severity {severity!r}")
        self.findings.append(Finding(severity, code, message, fix, zone, evidence))

    def ok(self, code: str, message: str, zone: str = "") -> None:
        self.add("ok", code, message, zone=zone)

    def warn(self, code: str, message: str, fix: str = "", zone: str = "", evidence: str = "") -> None:
        self.add("warning", code, message, fix, zone, evidence)

    def err(self, code: str, message: str, fix: str = "", zone: str = "", evidence: str = "") -> None:
        self.add("error", code, message, fix, zone, evidence)

    def info(self, code: str, message: str, fix: str = "", zone: str = "", evidence: str = "") -> None:
        self.add("info", code, message, fix, zone, evidence)

    def extend(self, other: "Report") -> None:
        self.findings.extend(other.findings)
        self.metrics.update(other.metrics)

    @property
    def errors(self) -> list[Finding]:
        return [f for f in self.findings if f.severity == "error"]

    @property
    def warnings(self) -> list[Finding]:
        return [f for f in self.findings if f.severity == "warning"]

    @property
    def passed(self) -> bool:
        return not self.errors

    def counts(self) -> dict[str, int]:
        out = {"error": 0, "warning": 0, "info": 0, "ok": 0}
        for f in self.findings:
            out[f.severity] = out.get(f.severity, 0) + 1
        return out

    def sorted(self) -> list[Finding]:
        return sorted(self.findings, key=lambda f: (SEVERITY_ORDER.get(f.severity, 9), f.code, f.zone))

    def to_dict(self) -> dict[str, Any]:
        return {
            "scope": self.scope,
            "passed": self.passed,
            "counts": self.counts(),
            "metrics": self.metrics,
            "findings": [f.to_dict() for f in self.sorted()],
        }

    def to_markdown(self, title: str | None = None) -> str:
        c = self.counts()
        lines: list[str] = []
        lines.append(f"# {title or (self.scope + ' — quality report')}")
        lines.append("")
        lines.append(
            f"**Status:** {'PASS' if self.passed else 'FAIL'} · "
            f"{c['error']} error · {c['warning']} warning · {c['info']} info · {c['ok']} ok"
        )
        lines.append("")
        if self.metrics:
            lines.append("## Metrics")
            lines.append("")
            lines.append("| Metric | Value |")
            lines.append("| --- | --- |")
            for k, v in self.metrics.items():
                lines.append(f"| `{k}` | {v} |")
            lines.append("")
        if self.errors or self.warnings:
            lines.append("## Findings")
            lines.append("")
            for f in self.sorted():
                if f.severity in ("error", "warning"):
                    lines.append(f.render())
                    lines.append("")
        if self.findings:
            lines.append("## All checks")
            lines.append("")
            for f in self.sorted():
                lines.append(f"- {f.severity.upper():7s} `{f.code}` {f.message}")
            lines.append("")
        return "\n".join(lines).rstrip() + "\n"

    def to_console(self, quiet: bool = False) -> str:
        c = self.counts()
        out = [f"{self.scope}: {'PASS' if self.passed else 'FAIL'} "
               f"({c['error']} errors, {c['warning']} warnings, {c['ok']} ok)"]
        if not quiet:
            for f in self.sorted():
                if f.severity in ("error", "warning"):
                    out.append(f.render())
        return "\n".join(out)


def merge(reports: Iterable[Report], scope: str = "Designkro") -> Report:
    out = Report(scope=scope)
    for r in reports:
        out.extend(r)
    return out
