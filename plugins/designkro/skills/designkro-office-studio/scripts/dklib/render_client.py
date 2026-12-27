"""Render execution adapters.

Designkro does not own an image model.  It produces a *shot list with prompts*
and then hands it to whatever renderer the studio already pays for:

* ``manual``   — write the prompt pack; a human renders in Midjourney / PS / a
                 render farm.  This is the default and needs no key.
* ``gemini``   — Google Gemini image models via the Generative Language API.
* ``openai``   — OpenAI image models via the Images API.
* ``command``  — run any local command per shot (ComfyUI, SD WebUI, a render
                 farm CLI) with ``{prompt}``, ``{negative}`` and ``{out}``.

MCP renderers (3Dstudio, each::sense, etc.) are called directly by the agent —
see references/07-render-prompt-system.md — and their outputs dropped into
``renders/images``.
"""

from __future__ import annotations

import base64
import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Callable

from . import io_utils as io

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
OPENAI_URL = "https://api.openai.com/v1/images/generations"


def _post_json(url: str, payload: dict[str, Any], headers: dict[str, str], timeout: int = 180) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", **headers}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def render_gemini(shot: dict[str, Any], out: Path, *, model: str = "gemini-2.5-flash-image-preview") -> bytes:
    key = os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("GOOGLE_API_KEY is not set")
    prompt = shot["prompt"] + "\n\nAvoid: " + shot.get("negative_prompt", "")
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseModalities": ["IMAGE"], "temperature": 0.4},
    }
    url = GEMINI_URL.format(model=model) + f"?key={key}"
    body = _post_json(url, payload, {})
    for cand in body.get("candidates", []):
        for part in cand.get("content", {}).get("parts", []):
            inline = part.get("inlineData") or part.get("inline_data")
            if inline and inline.get("data"):
                return base64.b64decode(inline["data"])
    raise RuntimeError("Gemini returned no image")


def render_openai(shot: dict[str, Any], out: Path, *, model: str = "gpt-image-1", size: str = "1536x1024") -> bytes:
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        raise RuntimeError("OPENAI_API_KEY is not set")
    payload = {
        "model": model,
        "prompt": shot["prompt"] + "\n\nAvoid: " + shot.get("negative_prompt", ""),
        "size": size,
        "n": 1,
    }
    body = _post_json(OPENAI_URL, payload, {"Authorization": f"Bearer {key}"})
    item = (body.get("data") or [{}])[0]
    if item.get("b64_json"):
        return base64.b64decode(item["b64_json"])
    if item.get("url"):
        with urllib.request.urlopen(item["url"], timeout=180) as r:
            return r.read()
    raise RuntimeError("OpenAI returned no image")


def render_command(shot: dict[str, Any], out: Path, *, template: str) -> bytes:
    cmd = template.format(
        prompt=shot["prompt"].replace('"', '\\"'),
        negative=shot.get("negative_prompt", "").replace('"', '\\"'),
        out=str(out),
        shot_id=shot.get("shot_id", ""),
        zone=shot.get("zone_id", ""),
    )
    subprocess.run(cmd, shell=True, check=True, timeout=900)
    if not out.exists():
        raise RuntimeError(f"command did not create {out}")
    return out.read_bytes()


def run_jobs(project, rp: dict[str, Any], *, provider: str = "manual", model: str | None = None,
             command: str | None = None, workers: int = 3, limit: int | None = None,
             overwrite: bool = False, report_path: str | None = None,
             dry_run: bool = False) -> dict[str, Any]:
    """Execute the shot list.  Returns a run log."""
    shots = rp.get("shots", [])
    if limit:
        shots = shots[:limit]
    images = io.ensure_dir(project.images_dir)
    log: list[dict[str, Any]] = []
    started = time.time()

    def one(shot: dict[str, Any]) -> dict[str, Any]:
        out = images / f"{shot['shot_id']}.png"
        rec = {"shot_id": shot.get("shot_id"), "zone_id": shot.get("zone_id"), "provider": provider, "out": str(out)}
        if out.exists() and not overwrite:
            rec.update(status="skipped", reason="exists")
            return rec
        try:
            t0 = time.time()
            if dry_run:
                rec.update(
                    status="dry-run",
                    prompt=shot.get("positive_prompt") or shot.get("prompt") or "",
                    negative=shot.get("negative_prompt", ""),
                    model=model,
                )
                return rec
            if provider == "manual":
                rec.update(status="queued", seconds=0)
                return rec
            if provider == "gemini":
                data = render_gemini(shot, out, model=model or "gemini-2.5-flash-image-preview")
            elif provider == "openai":
                data = render_openai(shot, out, model=model or "gpt-image-1")
            elif provider == "command":
                if not command:
                    raise RuntimeError("--command is required for provider=command")
                data = render_command(shot, out, template=command)
            else:
                raise RuntimeError(f"unknown provider {provider!r}")
            out.write_bytes(data)
            rec.update(status="ok", seconds=round(time.time() - t0, 1), bytes=len(data))
        except Exception as exc:  # noqa: BLE001 - surfaced in the log
            rec.update(status="error", error=str(exc))
        return rec

    if provider == "manual":
        for s in shots:
            log.append(one(s))
    else:
        with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
            futures = {pool.submit(one, s): s for s in shots}
            for fut in as_completed(futures):
                log.append(fut.result())

    log.sort(key=lambda r: r.get("shot_id") or "")
    summary = {
        "provider": provider,
        "model": model,
        "shots": len(shots),
        "ok": sum(1 for r in log if r["status"] == "ok"),
        "skipped": sum(1 for r in log if r["status"] == "skipped"),
        "queued": sum(1 for r in log if r["status"] == "queued"),
        "dry_run": sum(1 for r in log if r["status"] == "dry-run"),
        "errors": sum(1 for r in log if r["status"] == "error"),
        "seconds": round(time.time() - started, 1),
    }
    result = {"summary": summary, "jobs": log}
    io.write_json(report_path or (project.renders_dir / "render_log.json"), result)
    return result
