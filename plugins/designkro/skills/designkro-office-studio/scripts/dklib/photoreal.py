"""Photorealism guardrails.

The single most common failure of AI interior renders is that they look like
*3D renders*: toy proportions, plastic materials, no contact shadows, floating
furniture, perfect symmetry, and a camera that has never met a real lens.

Designkro treats photorealism as a *contract*.  Every shot prompt is built from
five mandatory layers plus a negative list, and the negative list is checked
mechanically (see :func:`audit_prompt`).
"""

from __future__ import annotations

from typing import Any

# --- Layer 1: capture reality --------------------------------------------- #
CAPTURE = (
    "photorealistic architectural interior photograph, shot on a full-frame camera "
    "with a {lens}, f/8, ISO 100, 1/60s, tripod height {height} m, "
    "correct verticals and true perspective, no wide-angle distortion"
)

# --- Layer 2: material truth ---------------------------------------------- #
MATERIAL_TRUTH = (
    "physically accurate PBR materials with correct roughness, reflectance and bump; "
    "visible grain, pores, trowel marks, weave and micro-scratches; "
    "contact shadows and ambient occlusion where objects meet surfaces"
)

# --- Layer 3: light truth -------------------------------------------------- #
LIGHT_TRUTH = (
    "physically plausible lighting: {light}; soft shadow edges; "
    "correct exposure balance between interior and windows; "
    "subtle global illumination bounce; no HDR halos"
)

# --- Layer 4: life and scale ---------------------------------------------- #
LIFE = (
    "real-world scale cues, believable human proportions, a few people mid-task "
    "at natural distance, subtle wear, a half-finished coffee, a chair pulled out, "
    "a bag on the floor — evidence of use, not a showroom"
)

# --- Layer 5: finish ------------------------------------------------------- #
FINISH = (
    "editorial interior photography, Corona Renderer / V-Ray quality, "
    "8k, sharp focus across the frame, natural colour grading, "
    "high dynamic range but flat contrast, magazine-grade composition"
)

# --- The negative list ----------------------------------------------------- #
NEGATIVE_BASE = [
    "cartoon",
    "anime",
    "illustration",
    "drawing",
    "painting",
    "watercolor",
    "sketch",
    "3D render look",
    "CGI look",
    "video game",
    "low-poly",
    "blocky",
    "blocks",
    "balloons",
    "balloon furniture",
    "inflated",
    "toy",
    "plastic",
    "miniature",
    "diorama",
    "dollhouse",
    "isometric",
    "clay render",
    "untextured",
    "wireframe",
    "blueprint",
    "floor plan",
    "text",
    "watermark",
    "logo",
    "caption",
    "UI overlay",
    "fisheye",
    "tilted verticals",
    "Dutch angle",
    "oversaturated",
    "HDR halo",
    "floating furniture",
    "duplicate chairs",
    "melted furniture",
    "warped walls",
    "impossible geometry",
    "extra limbs",
    "distorted faces",
    "blurry",
    "noisy",
    "jpeg artifacts",
    "overexposed windows",
    "flat lighting",
    "generic stock office",
    "empty showroom",
    "perfect symmetry",
    "identical plants",
    "glowing edges",
    "neon",
    "lens flare",
]

NEGATIVE_EXTRA = {
    "warm-minimal": ["high-gloss surfaces", "chrome", "neon", "bright primary colours"],
    "industrial-loft": ["suspended gypsum ceiling", "ornate cornices", "pastel colours"],
    "biophilic-contemporary": ["plastic plants", "artificial turf", "neon green"],
    "heritage-craft": ["machine-made printed patterns", "plastic cane", "orange chrome"],
    "tech-forward": ["exposed wiring", "cluttered desks", "cable spaghetti"],
    "hospitality-lounge": ["cold white lighting", "chrome", "plastic chairs"],
    "boutique-brutalist": ["polished marble", "ornate details", "pastel colours"],
    "scandinavian-light": ["dark walls", "heavy ornament", "glossy surfaces"],
    "mid-century-modern": ["chrome", "glass brick", "neon"],
    "executive-classic": ["open-plan benching", "bright colours", "industrial exposed services"],
    "creative-studio": ["corporate beige", "executive leather", "glossy marble"],
    "wellness-first": ["harsh downlights", "glossy surfaces", "visual clutter"],
}

# Words that betray a non-photoreal brief.
BANNED_IN_POSITIVE = [
    "cartoon",
    "anime",
    "illustration",
    "drawing",
    "painting",
    "low-poly",
    "low poly",
    "blocky",
    "blocks",
    "balloon",
    "inflated",
    "toy",
    "miniature",
    "diorama",
    "dollhouse",
    "isometric",
    "clay render",
    "clay model",
    "sketch",
    "wireframe",
    "blueprint",
    "stylized",
    "stylised",
    "flat vector",
    "pixel art",
    "3d model",
    "cgi",
    "render look",
]


def negative_prompt(style_key: str | None = None, extra: list[str] | None = None) -> str:
    items = list(NEGATIVE_BASE)
    if style_key and style_key in NEGATIVE_EXTRA:
        items += NEGATIVE_EXTRA[style_key]
    if extra:
        items += [str(e) for e in extra]
    seen: set[str] = set()
    ordered: list[str] = []
    for it in items:
        low = it.strip().lower()
        if low and low not in seen:
            seen.add(low)
            ordered.append(it.strip())
    return ", ".join(ordered)


def build_prompt(
    *,
    space: str,
    style_name: str,
    style_anchors: list[str],
    geometry: list[str],
    materials: list[str],
    light: str,
    furniture: list[str],
    people: str,
    camera: dict[str, Any] | None = None,
    props: list[str] | None = None,
    aspect: str = "16:9",
    extra_anchors: list[str] | None = None,
) -> str:
    """Compose the five-layer photoreal prompt for one shot."""
    cam = camera or {}
    lens = cam.get("lens") or "24mm tilt-shift lens"
    height = cam.get("height_m") or 1.35

    parts: list[str] = [
        CAPTURE.format(lens=lens, height=height),
        f"{style_name} interior design.",
        f"Space: {space}.",
    ]
    if geometry:
        parts.append("Architecture exactly as drawn: " + "; ".join(geometry) + ".")
    if style_anchors:
        parts.append("Design language: " + "; ".join(style_anchors) + ".")
    if materials:
        parts.append(MATERIAL_TRUTH)
        parts.append("Materials: " + "; ".join(materials) + ".")
    else:
        parts.append(MATERIAL_TRUTH)
    parts.append(LIGHT_TRUTH.format(light=light))
    if furniture:
        parts.append("Furniture and fittings: " + "; ".join(furniture) + ".")
    if props:
        parts.append("Props: " + "; ".join(props) + ".")
    parts.append(LIFE if people.lower() not in ("none", "empty", "no people") else
                 "No people; the space reads as recently used, with subtle signs of occupation.")
    if people and people.lower() not in ("none", "empty", "no people"):
        parts.append(f"People: {people}.")
    parts.append(FINISH)
    parts.append(f"Aspect ratio {aspect}, horizontal composition, generous negative space for titles.")
    if extra_anchors:
        parts.append("Additional direction: " + "; ".join(extra_anchors) + ".")
    return " ".join(p for p in parts if p)


def audit_prompt(prompt: str) -> list[str]:
    """Return banned phrases found in a *positive* prompt.

    Matching is on word boundaries so that a legitimate material such as
    'clay plaster' does not trip the 'clay render' guard.
    """
    import re

    low = prompt.lower()
    hits = []
    for bad in BANNED_IN_POSITIVE:
        pattern = r"(?<![a-z0-9])" + re.escape(bad.lower()) + r"(?![a-z0-9])"
        if re.search(pattern, low):
            hits.append(bad)
    return sorted(set(hits))


def required_anchors() -> list[str]:
    return [
        "photorealistic",
        "full-frame",
        "physically accurate",
        "contact shadows",
        "physically plausible lighting",
    ]
