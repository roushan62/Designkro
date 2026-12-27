"""Design concept generation: the senior-architect narrative layer.

This module does not replace design judgement.  It produces a *structured,
defensible first draft* of the concept from four inputs — the brief, the client,
the checked area schedule and the BOQ — and leaves every field editable.  The
agent's job (see ``references/03-design-concept-system.md``) is to sharpen the
idea, resolve the risks and remove anything generic.
"""

from __future__ import annotations

import hashlib
from typing import Any

from . import io_utils as io
from . import styles
from .findings import Report

# --------------------------------------------------------------------------- #
# Idea bank: one set per style, chosen deterministically so re-runs are stable
# --------------------------------------------------------------------------- #

IDEAS: dict[str, list[dict[str, str]]] = {
    "warm-minimal": [
        {"big_idea": "The Quiet Room", "tagline": "A workplace that lowers its voice so the work can be heard.", "narrative": "The floor is organised as a gradient from public to private: a crafted arrival, a warm collaborative spine, and deep-focus benches at the glazing. Material restraint — oak, lime plaster, wool, brass — lets daylight and people carry the colour."},
        {"big_idea": "Crafted Calm", "tagline": "Precision in the joinery, generosity in the space.", "narrative": "Every junction is detailed: shadow gaps, fluted reveals, flush baseboards. The palette is deliberately narrow so that the building's structure and the client's work become the visual event."},
        {"big_idea": "The Warm Edge", "tagline": "Focus at the perimeter, community at the core.", "narrative": "Desks are pulled to the glass and the core becomes a warm, upholstered social heart. The plan reads as one continuous room with acoustic edges, not a corridor of closed boxes."},
        {"big_idea": "Quiet Authority", "tagline": "An office that persuades by craft, not by scale.", "narrative": "Client-facing rooms are treated as furniture: a boardroom table that seats twelve, a reception desk in fluted oak, a lounge that feels borrowed from a good hotel. Everything else is calm, oak-lined focus space."},
    ],
    "industrial-loft": [
        {"big_idea": "The Working Floor", "tagline": "Structure on show, services honest, work visible.", "narrative": "The ceiling is left exposed and painted in a single colour; the floor is polished concrete; the walls are steel and glass. Warmth comes from reclaimed timber, task lighting and the people at the benches."},
        {"big_idea": "Built to Move", "tagline": "A floor plate that can be re-planned in a weekend.", "narrative": "Everything is on a 1.5 m grid: benching, lighting, power. Partitions are demountable, furniture is on castors, and the plan anticipates the next team, not just this one."},
        {"big_idea": "The Factory of Ideas", "tagline": "Rugged surfaces, precise light, no preciousness.", "narrative": "Board-formed concrete, black steel and perforated screens set a working rhythm. Colour is used only where it helps orientation: safety orange on the circulation band, brand blue on the collaboration wall."},
        {"big_idea": "Open Structure", "tagline": "Nothing hidden, everything aligned.", "narrative": "Cable trays, ducts and pipework are treated as a datum. The result is a ceiling that reads as a designed object and a floor that can be re-configured without demolition."},
    ],
    "biophilic-contemporary": [
        {"big_idea": "The Living Floor", "tagline": "Daylight, planting and air as the primary finishes.", "narrative": "The plan protects a continuous perimeter band of daylight for desks, then fills the core with planting, collaboration and social space. Green walls, timber and natural linoleum do the work that pattern usually does."},
        {"big_idea": "Garden Office", "tagline": "A workplace that behaves like a well-tended garden.", "narrative": "Planting is structural, not decorative: it divides, it screens, it marks thresholds. The material palette is natural and low-VOC, and the lighting follows the sun."},
        {"big_idea": "The Breathing Plan", "tagline": "Space, light and air in the right proportions.", "narrative": "Deep-plan zones are opened with a planted lightwell; focus benches sit at the glazing; meeting rooms become acoustic 'islands' in a green field. Wellbeing is designed, not appended."},
        {"big_idea": "Outside In", "tagline": "Bring the campus into the floor plate.", "narrative": "Terrace, planters and green walls create a sequence of outdoor rooms. Inside, clay plaster, ash and wool keep the palette quiet so the planting reads as the colour."},
    ],
    "heritage-craft": [
        {"big_idea": "The Crafted Threshold", "tagline": "A modern office with the memory of Indian craft.", "narrative": "Arrival is a crafted moment: Kota stone, brass inlay, a jaali screen throwing patterned shadow. Beyond it, the plan is efficient and contemporary, with craft concentrated where clients and teams actually pause."},
        {"big_idea": "Stone, Timber, Light", "tagline": "Three materials, used with discipline.", "narrative": "Honed stone underfoot, timber at the hand, lime plaster on the walls. The palette is local, repairable and ageing well; the lighting is warm and low so texture reads."},
        {"big_idea": "The Modern Haveli", "tagline": "Courtyard logic for a contemporary workplace.", "narrative": "A central social court replaces the traditional courtyard, with rooms opening off it in a hierarchy of public to private. Jaali, cane and brass provide privacy without closing the plan."},
        {"big_idea": "Made Here", "tagline": "Local craft, detailed for a global client.", "narrative": "Every crafted element is drawn as a detail, not bought as a prop: cane panels with a brass frame, a stone plinth with a shadow gap, a handloom rug with a defined border. Craft becomes specification."},
    ],
    "tech-forward": [
        {"big_idea": "The Precision Floor", "tagline": "Acoustics, ergonomics and technology, resolved.", "narrative": "The floor is set out on a strict 1.5 m grid. Acoustic partitions, height-adjustable desks and sensor-integrated lighting are co-ordinated so that nothing is retro-fitted and nothing is visible."},
        {"big_idea": "Invisible Infrastructure", "tagline": "Technology you feel, not technology you see.", "narrative": "Power, data and air are integrated into the furniture and ceiling. The result is a clean, calm floor that can support 8 a.m. stand-ups and 9 p.m. war rooms without re-cabling."},
        {"big_idea": "Neighbourhoods", "tagline": "Team neighbourhoods inside one continuous floor.", "narrative": "The plate is divided into neighbourhoods with their own focus, collaboration and storage, tied together by a central street. Wayfinding is environmental, not signage-heavy."},
        {"big_idea": "Calm at Scale", "tagline": "A 1,000-seat floor that still feels quiet.", "narrative": "Acoustic zoning does the heavy lifting: high-performance ceilings over focus, soft surfaces in collaboration, enclosed rooms on the noisy edges. Lighting is tuned to screens, not to a showroom."},
    ],
    "hospitality-lounge": [
        {"big_idea": "The Lobby Office", "tagline": "Arrival, lounge, cafe, meeting — a hotel sequence.", "narrative": "The floor is planned as a sequence of hospitality moments. Clients are received in a lounge, not a waiting area; teams meet over a proper coffee; the boardroom is the best room in the building."},
        {"big_idea": "Third Place at Work", "tagline": "A workplace people choose, not a workplace they attend.", "narrative": "Soft seating, rugs, warm light and a real cafe counter turn the floor into a place to be. Focus rooms are tucked behind, acoustically protected, so the social energy never becomes noise."},
        {"big_idea": "The Good Hotel", "tagline": "Craft, comfort and a reason to come in.", "narrative": "Herringbone oak, fluted glass, antique brass and olive velvet. The palette is warm and tactile, the lighting is dimmable, and every seat has a place for a cup."},
        {"big_idea": "Host, Don't House", "tagline": "Design the welcome before the desk.", "narrative": "Reception becomes a hosted arrival with a concierge desk and a lounge. The rest of the floor borrows hospitality planning: clear thresholds, generous circulation, rooms that can host a client dinner."},
    ],
    "boutique-brutalist": [
        {"big_idea": "Mass and Light", "tagline": "Concrete, shadow and one long table.", "narrative": "Board-formed concrete gives the floor its weight; a single 8-metre oak table gives it its heart. Everything else is reduced to frame, light and shadow."},
        {"big_idea": "The Monumental Room", "tagline": "One room that represents the whole company.", "narrative": "The boardroom is treated as a piece of architecture: a monolithic table, a concrete wall, a single pendant. The rest of the floor is deliberately quieter so this room can speak."},
        {"big_idea": "Honest Weight", "tagline": "Materials that show how they are made.", "narrative": "Formwork grain, tie holes, bush-hammered edges and smoked oak. Nothing is painted to look like something else; the palette is grey, black and rust."},
        {"big_idea": "The Gallery Floor", "tagline": "White walls for the work, concrete for the building.", "narrative": "A restrained gallery-like backdrop lets the client's products and people become the colour. Track lighting is museum-grade; furniture is sculptural and few."},
    ],
    "scandinavian-light": [
        {"big_idea": "Daylight First", "tagline": "Pale timber, white walls, and the sun as the main event.", "narrative": "The plan pushes storage and services to the core and keeps the perimeter glassy. Pale ash, wool and off-white walls bounce light deep into the plate."},
        {"big_idea": "The Friendly Floor", "tagline": "A workplace that feels like a well-made home.", "narrative": "Plywood furniture, soft rugs, plants and warm lamps. The palette is light and forgiving, and the plan is broken into small, human-scaled rooms."},
        {"big_idea": "Less, But Better", "tagline": "Fewer materials, more daylight, better light.", "narrative": "Three materials — ash, wool, white paint — and one accent. Every room gets a window or a borrowed-light panel. The result is calm, bright and inexpensive to maintain."},
        {"big_idea": "The Common Table", "tagline": "One long table, many ways to work.", "narrative": "A communal table anchors the social heart; focus benches line the glass; small rooms handle calls and meetings. Furniture is mobile so the floor can change with the week."},
    ],
    "mid-century-modern": [
        {"big_idea": "The Long Table", "tagline": "Walnut, brass and a table that brings people together.", "narrative": "A 6-metre walnut table with tapered legs anchors the floor. Terrazzo, cane and mustard upholstery give the space a warm, graphic character without nostalgia."},
        {"big_idea": "Graphic Warmth", "tagline": "Colour and pattern used with a modern hand.", "narrative": "Two accent colours, one geometric rug, one terrazzo floor. The plan is open and flexible; the character comes from furniture and light, not from partitions."},
        {"big_idea": "The Studio Office", "tagline": "A workplace that looks like it was designed by people who make things.", "narrative": "Plywood, brass, cork and pin-up walls. The floor is set up for making: long benches, mobile storage, and a lounge that doubles as a crit space."},
        {"big_idea": "Modern, Not Retro", "tagline": "Mid-century proportion with contemporary performance.", "narrative": "The silhouette is period; the acoustics, ergonomics and AV are current. Walnut and terrazzo are specified for durability, not for a photoshoot."},
    ],
    "executive-classic": [
        {"big_idea": "The Boardroom Standard", "tagline": "A floor designed around the twelve people who decide.", "narrative": "The boardroom is the anchor: a single walnut table, acoustic walls, concealed AV. The MD suite, reception and client lounge are planned as a sequence of increasing privacy."},
        {"big_idea": "Quiet Power", "tagline": "Authority expressed through material, not ornament.", "narrative": "Walnut panelling, wool carpet, brass reveals and warm light. The plan is formal but efficient, with a clear hierarchy of public, client and private zones."},
        {"big_idea": "The Private Floor", "tagline": "Privacy, acoustics and craft in equal measure.", "narrative": "Rooms are sized for real meetings, not for drawings. Doors seal, walls are full-height, and the finishes are chosen to age rather than date."},
        {"big_idea": "Institutional Warmth", "tagline": "The credibility of stone and timber, the comfort of a club.", "narrative": "Marble at the threshold, walnut at the desk, wool underfoot. The palette signals permanence; the planning keeps the floor flexible for the next leadership team."},
    ],
    "creative-studio": [
        {"big_idea": "The Making Floor", "tagline": "Space to pin up, argue, prototype and ship.", "narrative": "The floor is a kit of parts: mobile tables, write-up walls, project rooms and a lounge that converts to a screening room. Colour marks the neighbourhoods."},
        {"big_idea": "Pin-Up Culture", "tagline": "The work is the finish.", "narrative": "Magnetic and chalkboard walls replace decoration. The palette is concrete, ply and paint, with one bright colour per neighbourhood for orientation."},
        {"big_idea": "Flexible by Default", "tagline": "A floor that can be re-planned every quarter.", "narrative": "Furniture is on castors, power is in the floor grid, and storage is mobile. Nothing is built in that cannot be moved by two people in an afternoon."},
        {"big_idea": "The Loud Room", "tagline": "A workplace that is allowed to be noisy.", "narrative": "Collaboration is concentrated in one loud, bright, upholstered room; focus is protected behind acoustic walls. The contrast is the design idea."},
    ],
    "wellness-first": [
        {"big_idea": "The Healthy Floor", "tagline": "Air, light, sound and ergonomics, designed first.", "narrative": "The plan maximises daylight and operable windows, separates noisy from quiet, and specifies low-VOC, repairable materials. Comfort is measured, not assumed."},
        {"big_idea": "Breathe Easy", "tagline": "A workplace that protects attention.", "narrative": "Acoustic zoning, glare-controlled lighting and a planted perimeter reduce cognitive load. Focus rooms are as generous as meeting rooms."},
        {"big_idea": "The Restorative Office", "tagline": "Space to focus, space to recover, space to connect.", "narrative": "Wellness rooms, a hydration bar and a quiet library are planned as equal citizens with workstations. Natural materials and circadian light support the working day."},
        {"big_idea": "Evidence-Led Design", "tagline": "Every move traceable to a wellbeing outcome.", "narrative": "Daylight autonomy, acoustic criteria and VOC limits are written into the specification. The palette is natural and calm; the metrics are in the appendix."},
    ],
}

# --------------------------------------------------------------------------- #
# Per-space-type design moves
# --------------------------------------------------------------------------- #

TYPE_MOVES: dict[str, list[str]] = {
    "reception": [
        "A single crafted desk with a fluted or stone front, set at 1.1 m so the host can stand and greet.",
        "Backlit brand wall with the logo in relief, not vinyl; a 3000K wash grazing the texture.",
        "Waiting as a lounge, not a row of chairs: two sofas, a low table, a rug and a planter.",
        "A threshold line in the floor (brass strip or stone border) marking public to private.",
    ],
    "workstation": [
        "Benching in clusters of 6–8 with a shared spine for power and data; 1.4 × 0.7 m per seat minimum.",
        "Desks pulled to the glazing; storage and collaboration pushed to the core.",
        "Acoustic screen at 1.2–1.35 m on the bench, in PET felt or fabric, to cut cross-talk.",
        "A mix of sitting and sit-stand desks (at least 30%) with monitor arms and cable trays.",
        "Task lighting at each cluster, not just ceiling grid, so the desk is lit without glare.",
    ],
    "studio": [
        "Long shared tables (2.4–3.0 m) for team working, with pin-up or magnetic walls behind.",
        "Mobile storage pedestals and a material library within reach.",
        "A large format printer and sample shelf integrated into the joinery.",
        "Track lighting so the wall can be re-lit when the display changes.",
    ],
    "cabin": [
        "Desk facing the door with a侧 guest chair pair; a round table for 4 for quick reviews.",
        "Full-height acoustic partition to the slab, with a sealed door and drop seal.",
        "A credenza behind the desk for files and a coffee machine; concealed cable management.",
        "One wall as a write-up or pin-up surface so the room can work as a project room.",
    ],
    "md_cabin": [
        "A 2.4–3.0 m desk with a leather or stone inlay, positioned for a diagonal view of the door.",
        "A separate lounge corner with two chairs and a low table for informal conversations.",
        "A 6–8 seat meeting table if the cabin exceeds 30 m²; otherwise a round table for 4.",
        "Acoustic privacy at STC 50+, blackout blinds, and a concealed AV point for board calls.",
        "A private washroom or wardrobe if the brief allows; otherwise a strong storage wall.",
    ],
    "meeting": [
        "A table sized to the room: 1.8 × 0.9 m for 6, 2.4 × 1.2 m for 8, 3.0 × 1.4 m for 10.",
        "A display wall at eye level with a concealed camera bar and a soundbar; no visible cables.",
        "Acoustic wall panels on at least two surfaces and a carpet or rug to control reverberation.",
        "Glare-free lighting at 400 lux on the table, with a dimmable scene for presentations.",
        "Glass door with manifestation at 1.0–1.4 m so the room is visible but not exposed.",
    ],
    "boardroom": [
        "A single table with no visible seams, in timber or stone, with integrated cable boxes.",
        "Executive chairs with a high back and a quiet castor; 12–18 seats around one table.",
        "A back-lit brand wall or artwork at the head of the table, with a concealed screen.",
        "Acoustic treatment to NRC 0.8, a raised floor or carpet, and a separate control point.",
        "A president's chair and a credenza with a water/tea point; no clutter on the table.",
    ],
    "training": [
        "Tiered or flat floor with a 2.4 m writing wall and a retractable screen.",
        "Tables in 1.8 × 0.45 m modules that can be re-configured in 10 minutes.",
        "Acoustic separation from focus zones; a double-door for equipment access.",
        "Dimming and blackout so projected content is legible; induction loops for accessibility.",
    ],
    "pantry": [
        "A 3–5 m counter with a sink, dishwasher, under-counter fridge and a coffee machine.",
        "A mix of counter seating, a communal table and two soft chairs; standing leaners at 1.05 m.",
        "Durable, cleanable surfaces: quartz or sintered stone, stainless splashback, quarry tile or vinyl floor.",
        "A servery hatch if the pantry serves a large floor; waste segregation built in.",
    ],
    "washroom": [
        "A vanity counter in stone or solid surface with a trough basin and sensor taps.",
        "Full-height WC cubicles with a privacy latch and a coat hook; 900 mm clear door.",
        "Non-slip floor tile, coved skirting, and a linear drain in the wet zone.",
        "Exhaust and fresh air to ASHRAE 62.1; a baby-changing bench in at least one cubicle.",
    ],
    "breakout": [
        "A soft seating cluster with a rug, a low table and a planter to define the room without walls.",
        "A standing leaner and a high table for quick stand-ups.",
        "A writable wall or a screen for impromptu reviews.",
        "Acoustic canopy or baffles above so the space does not spill into focus areas.",
    ],
    "phone_booth": [
        "A 1.2 × 1.2 m acoustic pod with a stool, a small shelf and a USB-C outlet.",
        "Ventilation at 4–6 air changes per hour; a occupancy indicator light.",
        "A glazed door with manifestation for safety and a view out.",
    ],
    "focus": [
        "A library-like room with individual desks, task lights and acoustic panels.",
        "No phone calls; a 'quiet' sign and a booking panel outside.",
        "A long table for shared focus work and two soft chairs for reading.",
    ],
    "wellness": [
        "A reclining chair or day bed, dimmable warm light and a lockable door.",
        "A small fridge, a sink and a changing area if the brief allows.",
        "Acoustic isolation and a privacy blind; a fridge for medication if needed.",
    ],
    "server": [
        "A raised floor or anti-static vinyl, with a dedicated cooling unit and a humidifier.",
        "Cable management in trays, with a separate earth and a UPS bypass.",
        "Access control, a fire suppression system and a water leak detector.",
    ],
    "store": [
        "Heavy-duty shelving at 2.0 m with a clear aisle of 1.0 m.",
        "A laminated or vinyl floor, LED strip lighting and a door viewer.",
    ],
    "circulation": [
        "A 1.5–1.8 m clear route with a continuous floor finish and a shadow-gap skirting.",
        "Wayfinding at decision points, not every 5 m; a 3000K wall wash to reveal texture.",
        "A structural or acoustic break at each department threshold.",
    ],
    "terrace": [
        "Planters with native species, a pergola for shade, and outdoor-rated furniture.",
        "A deck in composite or stone, with a drainage gradient of 1:100.",
        "Festoon or bollard lighting at 2700K, on a separate circuit.",
    ],
}

TYPE_PROPS: dict[str, list[str]] = {
    "reception": ["a low arrangement of seasonal branches in a ceramic vessel", "two architecture monographs on the low table", "a brass bell on the desk"],
    "workstation": ["a ceramic mug, a notebook and a laptop at each third desk", "a fabric pinboard above the bench", "a few trailing plants on the storage spine"],
    "meeting": ["a carafe and four glasses on a tray", "a bowl of fruit", "a whiteboard with a half-finished diagram", "a remote and a conference phone"],
    "boardroom": ["a single long floral arrangement", "leather writing pads and pens at each seat", "a credenza with a tea set"],
    "md_cabin": ["a leather desk pad and a brass lamp", "two framed photographs", "a bookcase with a mix of books and objects"],
    "pantry": ["a La Marzocco-style espresso machine on the counter", "open shelving with stacked bowls", "a fruit bowl", "a chalkboard menu"],
    "washroom": ["a stone trough basin", "a wall-mounted soap dispenser", "a small plant on the vanity"],
    "breakout": ["a bowl of oranges", "a stack of cushions", "a record player or a bookshelf"],
    "studio": ["material samples pinned to the wall", "a long ruler and a cutting mat", "a scale model on a shelf"],
    "focus": ["a green banker lamp", "a stack of books", "a 'quiet' sign"],
    "phone_booth": ["a small shelf with a notebook", "an occupancy indicator"],
    "wellness": ["a dimmable floor lamp", "a water carafe", "a folded blanket"],
    "circulation": ["a bench at a landing", "a framed print at a decision point"],
    "terrace": ["a pergola with climbing plants", "an outdoor sofa", "a fire pit or a water feature"],
}

TYPE_PEOPLE: dict[str, str] = {
    "reception": "two visitors and a host, mid-conversation",
    "workstation": "three or four people working at different desks, one standing on a call",
    "meeting": "five people around the table, one presenting",
    "boardroom": "eight people in a formal meeting, one speaking",
    "md_cabin": "one person at the desk, one guest in the lounge chair",
    "pantry": "two people making coffee, one person eating at the counter",
    "washroom": "no people",
    "breakout": "two people on a sofa, one person standing with a coffee",
    "studio": "three designers at a long table with samples",
    "focus": "two people reading quietly",
    "phone_booth": "one person on a call",
    "wellness": "no people",
    "circulation": "one person walking through, mid-stride",
    "terrace": "two people at an outdoor table",
}

DEFAULT_MOVES = [
    "Keep the room's geometry exactly as drawn; do not add or remove walls.",
    "Use the project palette and repeat a material from the adjacent space so the floor reads as one.",
    "Design the lighting in three layers: ambient, task and accent.",
    "Leave clear circulation of at least 900 mm around furniture.",
]

DEFAULT_PROPS = ["a single well-chosen object, not a styled set"]
DEFAULT_PEOPLE = "a few people mid-task at natural distance"


def _pick(options: list[dict[str, str]], seed: str) -> dict[str, str]:
    if not options:
        return {}
    h = int(hashlib.sha256(seed.encode("utf-8")).hexdigest(), 16)
    return options[h % len(options)]


def _sector_phrase(client: dict[str, Any], brief: dict[str, Any]) -> str:
    sector = str(client.get("sector") or brief.get("sector") or "").strip()
    if sector:
        return f"a {sector.lower()} organisation"
    return "the organisation"


def _brief_goal_text(brief: dict[str, Any]) -> str:
    goals = io.as_list(brief.get("goals") or brief.get("objectives"))
    if not goals:
        return "a workplace that supports focus, collaboration and a clear client experience"
    if len(goals) == 1:
        return str(goals[0])
    return "; ".join(str(g) for g in goals[:-1]) + f"; and {goals[-1]}"


def build(project, analysis: dict[str, Any], boq: dict[str, Any], *, style_key: str | None = None,
          overrides: dict[str, Any] | None = None, report: Report | None = None) -> dict[str, Any]:
    report = report or Report(scope="Design concept")
    style = styles.get_style(style_key or project.style_key)
    seed = f"{project.project_name}|{project.client_name}|{style['key']}"
    idea = _pick(IDEAS.get(style["key"], []), seed)

    existing = project.concept if isinstance(project.concept, dict) else {}
    overrides = overrides or {}

    zones = analysis.get("zones", [])
    intents: list[dict[str, Any]] = []
    for z in zones:
        ztype = z["type"]
        moves = list(TYPE_MOVES.get(ztype, DEFAULT_MOVES))
        props = list(TYPE_PROPS.get(ztype, DEFAULT_PROPS))
        people = TYPE_PEOPLE.get(ztype, DEFAULT_PEOPLE)
        boq_refs = [i["item_id"] for i in boq.get("items", []) if i.get("zone_id") == z["zone_id"] and i.get("scope") == "in_scope"]
        intents.append(
            {
                "zone_id": z["zone_id"],
                "name": z["name"],
                "type": ztype,
                "area_m2": z["area_m2"],
                "capacity": z["capacity"],
                "intent": _intent_sentence(z, style, project),
                "key_moves": moves,
                "materials": _zone_materials(ztype, style),
                "lighting": _zone_lighting(ztype, style),
                "furniture": _zone_furniture(ztype),
                "props": props,
                "people": people,
                "boq_refs": boq_refs,
                "render_notes": "",
            }
        )

    concept: dict[str, Any] = {
        "version": "1.0",
        "style_key": style["key"],
        "style_name": style["name"],
        "big_idea": idea.get("big_idea", "The Designed Workplace"),
        "tagline": idea.get("tagline", style["tagline"]),
        "narrative": idea.get("narrative", ""),
        "client_insight": _client_insight(project),
        "design_principles": _principles(style, project),
        "spatial_strategy": {
            "arrival": _arrival_text(zones, style),
            "collaboration": _collab_text(zones, style),
            "focus": _focus_text(zones, style),
            "support": _support_text(zones, style),
            "perimeter_rule": "Keep the glazing band for focus and daylight; push storage, meeting and services to the core.",
        },
        "material_palette": _palette(style, boq),
        "lighting_strategy": {
            "layers": [
                "Ambient: linear or recessed LED, 300–500 lux, UGR<19, 3500–4000K in focus zones.",
                "Task: desk lamps or linear task lights at each bench; 500 lux on the work plane.",
                "Accent: wall wash on the brand wall, pendants over meeting and pantry tables, 2700–3000K.",
                "Controls: DALI-2 or BLE mesh, daylight dimming, occupancy sensing, scene presets.",
            ],
            "cct": style.get("lighting", {}).get("cct", "3000-4000K"),
            "lux": style.get("lighting", {}).get("lux", "300-500 lux"),
            "fixtures": style.get("lighting", {}).get("fixtures", ""),
            "mood": style.get("lighting", {}).get("mood", ""),
        },
        "furniture_strategy": _furniture_strategy(zones, style),
        "brand_layer": [
            "One brand wall in reception, executed in the project's material palette, not vinyl.",
            "Wayfinding at decision points only: lift lobby, corridor junctions, each department threshold.",
            "Environmental graphics that tell the client's story with real project imagery, not stock.",
            "A culture wall in the pantry or breakout with rotating team content.",
        ],
        "wellbeing": [
            "Daylight autonomy for at least 50% of workstations; glare control on east and west façades.",
            "Acoustic zoning: STC 45+ for meeting and cabins, NRC 0.7+ ceilings over focus.",
            "Low-VOC paints, adhesives and sealants; FSC or equivalent timber; no added urea-formaldehyde.",
            "At least 30% sit-stand desks, ergonomic task chairs, and monitor arms at every screen.",
            "IAQ sensors for CO2, PM2.5 and TVOC in dense zones; plants and green walls where maintenance allows.",
        ],
        "area_intents": intents,
        "scope_alignment": _scope_alignment(boq),
        "assumptions": _assumptions(project, analysis, boq),
        "risks": _risks(project, analysis, boq),
        "deliverables": {
            "proposal_pptx": "out/proposal.pptx",
            "render_zip": "out/renders.zip",
            "sketchup": "out/build_model.rb",
            "web_3d": "out/3d-preview.html",
            "plan_svg": "out/plan.svg",
        },
    }

    # Preserve human edits, then apply explicit overrides.
    for key, value in existing.items():
        if key in ("area_intents", "version"):
            continue
        if value and key not in concept:
            concept[key] = value
        elif key in ("big_idea", "tagline", "narrative", "client_insight") and value:
            concept[key] = value
    for k, v in overrides.items():
        if v not in (None, "", []):
            concept[k] = v
    concept["version"] = "1.0"

    if not concept["narrative"]:
        report.warn("CONCEPT_EMPTY", "Concept narrative is empty.", "Write the idea in one paragraph a client can repeat.")
    if len(concept["design_principles"]) < 3:
        report.warn("CONCEPT_PRINCIPLES", "Fewer than three design principles.", "Give the team at least three testable principles.")
    return concept


def _client_insight(project) -> str:
    c = project.client
    b = project.brief
    bits: list[str] = []
    sector = c.get("sector") or b.get("sector")
    culture = c.get("culture") or c.get("brand_personality")
    if sector:
        bits.append(f"{project.client_name} operates in {sector}")
    if culture:
        bits.append(f"and describes its culture as {culture}")
    if not bits:
        bits.append(f"{project.client_name} needs a workplace that performs commercially and feels like the brand")
    headcount = project.headcount
    if headcount:
        bits.append(f"with {headcount} people and {project.gross_area_sqft:,.0f} sq ft to plan")
    if project.location:
        bits.append(f"in {project.location}")
    return ", ".join(bits) + ". The design must be defensible to a CFO and desirable to a new joiner."


def _principles(style: dict[str, Any], project) -> list[dict[str, str]]:
    base = [
        {"title": "Plan before finish", "detail": "Every material decision follows the checked area schedule and the BOQ. Nothing is drawn that cannot be built or bought."},
        {"title": "Daylight and focus first", "detail": "The glazing band is protected for desks; the core carries collaboration, storage and services."},
        {"title": "One palette, many rooms", "detail": "Three to five materials repeated across the floor so 40 rooms read as one workplace."},
        {"title": "Acoustic by plan", "detail": "Noisy rooms are buffered, not just specified; meeting rooms are full-height and sealed."},
        {"title": "Client-ready, build-ready", "detail": "Every render is traceable to a zone, a BOQ line and a detail that a contractor can price."},
    ]
    if style["key"] in ("industrial-loft", "boutique-brutalist"):
        base[2] = {"title": "Honest materials", "detail": "Concrete, steel and timber are left to read as themselves; nothing is faux-finished."}
    if style["key"] in ("heritage-craft", "executive-classic"):
        base[2] = {"title": "Craft at the touch points", "detail": "Hand-finished materials are concentrated where people arrive, sit and meet, not spread thin."}
    if style["key"] in ("wellness-first", "biophilic-contemporary"):
        base[1] = {"title": "Wellbeing is a plan, not a product", "detail": "Daylight, air, acoustics and ergonomics are resolved in the layout before any finish is chosen."}
    return base


def _intent_sentence(z: dict[str, Any], style: dict[str, Any], project) -> str:
    name = z["name"]
    t = z["type"]
    area = z["area_m2"]
    cap = z["capacity"]
    size = f"{area:,.1f} m²" + (f" for {cap}" if cap else "")
    if t == "workstation":
        return f"A {size} focus band at the glazing: benching in clusters, acoustic screens, task light, and a clear 1.2 m route to the core."
    if t == "md_cabin":
        return f"A {size} executive suite that balances authority with hospitality: desk, lounge and a small meeting table, all acoustically private."
    if t == "meeting":
        return f"A {size} meeting room designed for a specific meeting size, with a display wall, acoustic panels and glare-free light."
    if t == "boardroom":
        return f"A {size} boardroom as the company's best room: one table, one brand wall, one lighting scene, no clutter."
    if t == "reception":
        return f"A {size} arrival sequence that introduces the brand in one crafted gesture and gives visitors somewhere to wait properly."
    if t == "pantry":
        return f"A {size} social heart with a real counter, mixed seating and durable finishes; the room the floor is planned around."
    if t == "washroom":
        return f"A {size} washroom with a stone vanity, full-height cubicles and non-slip finishes; clean, bright and easy to maintain."
    if t == "breakout":
        return f"A {size} collaboration room without walls: soft seating, a writable surface and an acoustic canopy."
    if t == "studio":
        return f"A {size} making space with long tables, pin-up walls and material storage within reach."
    if t == "training":
        return f"A {size} training room that re-configures in minutes: modular tables, a writing wall and a retractable screen."
    if t == "circulation":
        return f"A {size} circulation spine that orients, lights the walls and marks each department threshold."
    return f"A {size} {t.replace('_', ' ')} designed with the same palette and detail discipline as the rest of the floor."


def _zone_materials(ztype: str, style: dict[str, Any]) -> list[str]:
    m = style.get("materials", {})
    if ztype in ("washroom",):
        return ["non-slip porcelain floor tile", "solid-surface or stone vanity", "large-format wall tile", "stainless or brass hardware"]
    if ztype in ("pantry",):
        return [m.get("floor", ""), "quartz or sintered stone counter", "stainless splashback", m.get("joinery", "")]
    if ztype in ("reception", "boardroom", "md_cabin"):
        return [m.get("floor", ""), m.get("wall", ""), m.get("joinery", ""), m.get("metal", "")]
    if ztype in ("workstation", "studio", "cabin", "meeting", "focus", "training"):
        return [m.get("floor", ""), m.get("wall", ""), m.get("ceiling", ""), "acoustic PET felt or fabric panels"]
    return [m.get("floor", ""), m.get("wall", ""), m.get("ceiling", "")]


def _zone_lighting(ztype: str, style: dict[str, Any]) -> str:
    base = style.get("lighting", {})
    if ztype in ("reception", "boardroom", "md_cabin", "breakout"):
        return f"{base.get('cct', '2700-3000K')} layered lighting: cove, pendant and accent; dimmable scenes for day and evening."
    if ztype in ("washroom", "pantry"):
        return "3000K, high CRI, IP-rated downlights over wet zones; under-cabinet task strip in the pantry."
    if ztype in ("meeting", "training"):
        return "400 lux on the table, UGR<19, dimmable to 10% for projection; separate accent on the display wall."
    return f"{base.get('cct', '3500-4000K')} ambient at {base.get('lux', '300-500 lux')} plus task light at each workstation."


def _zone_furniture(ztype: str) -> list[str]:
    return {
        "workstation": ["1.4 × 0.7 m sit-stand desks", "ergonomic task chairs", "1.2 m acoustic screens", "mobile pedestals", "monitor arms"],
        "studio": ["3.0 m shared tables", "stools and task chairs", "mobile storage", "pin-up wall"],
        "cabin": ["1.8 m desk", "high-back task chair", "two guest chairs", "credenza"],
        "md_cabin": ["2.4–3.0 m executive desk", "leather high-back chair", "two lounge chairs", "low table", "6–8 seat meeting table"],
        "meeting": ["2.4 × 1.2 m table", "8 ergonomic chairs", "display wall", "credenza"],
        "boardroom": ["4.0–6.0 m boardroom table", "12–18 executive chairs", "credenza", "ceiling microphone"],
        "training": ["modular 1.8 m tables", "stackable chairs", "writing wall", " retractable screen"],
        "reception": ["crafted reception desk", "two lounge sofas", "low table", "rug", "planters"],
        "waiting": ["two lounge chairs", "sofa", "low table", "magazine rack"],
        "pantry": ["3–5 m counter", "counter stools", "communal table", "two soft chairs", "under-counter fridge"],
        "washroom": ["stone vanity", "trough basin", "full-height cubicles", "mirror shelf"],
        "breakout": ["soft seating cluster", "coffee table", "rug", "high leaner", "planters"],
        "phone_booth": ["acoustic pod", "stool", "shelf", "USB-C outlet"],
        "focus": ["individual desks", "task chairs", "task lights", "acoustic panels"],
        "wellness": ["reclining chair", "side table", "floor lamp", "locker"],
        "server": ["server racks", "UPS", "cooling unit", "cable trays"],
        "store": ["shelving", "trolley", "step stool"],
        "circulation": ["bench", "wayfinding", "planters"],
        "terrace": ["outdoor sofa", "pergola", "planters", "side tables"],
    }.get(ztype, ["furniture to be confirmed with the BOQ"])


def _arrival_text(zones: list[dict[str, Any]], style: dict[str, Any]) -> str:
    rec = next((z for z in zones if z["type"] == "reception"), None)
    if rec:
        return f"Arrival is concentrated in {rec['name']} ({rec['area_m2']:.0f} m²): a crafted desk, a brand wall and a lounge, with a clear threshold into the work floor."
    return "Arrival is treated as a sequence of thresholds — lift lobby, reception, work floor — each marked by a change in floor, light or ceiling."


def _collab_text(zones: list[dict[str, Any]], style: dict[str, Any]) -> str:
    collab = [z for z in zones if z["type"] in ("breakout", "pantry", "meeting", "boardroom")]
    if not collab:
        return "Collaboration is distributed in small rooms along the circulation spine so it never spills into focus."
    names = ", ".join(z["name"] for z in collab[:4])
    return f"Collaboration is grouped in {names} at the core, buffered from focus by storage, meeting rooms and acoustic ceilings."


def _focus_text(zones: list[dict[str, Any]], style: dict[str, Any]) -> str:
    ws = [z for z in zones if z["type"] in ("workstation", "studio")]
    if not ws:
        return "Focus space is protected behind full-height acoustic walls and placed away from the arrival and pantry."
    total = sum(z["area_m2"] for z in ws)
    return f"Focus occupies {total:,.0f} m² across {len(ws)} zone(s) on the glazing band, with benching, acoustic screens and task light."


def _support_text(zones: list[dict[str, Any]], style: dict[str, Any]) -> str:
    sup = [z for z in zones if z["type"] in ("store", "server", "wellness", "phone_booth")]
    if not sup:
        return "Support space is stacked at the core so the perimeter stays legible and the floor can expand."
    return "Support space (" + ", ".join(z["name"] for z in sup[:5]) + ") is stacked at the core, close to the riser and the goods route."


def _palette(style: dict[str, Any], boq: dict[str, Any]) -> list[dict[str, str]]:
    mats = style.get("materials", {})
    labels = [("floor", "Floor"), ("wall", "Walls"), ("ceiling", "Ceiling"), ("joinery", "Joinery"), ("fabric", "Fabrics"), ("metal", "Metals"), ("accent", "Accent")]
    cats = [i["category"] for i in boq.get("items", [])]
    out = []
    for key, label in labels:
        if not mats.get(key):
            continue
        hook = {
            "floor": "flooring",
            "wall": "partitions",
            "ceiling": "ceilings",
            "joinery": "furniture",
            "fabric": "soft_furnishings",
            "metal": "misc",
            "accent": "misc",
        }[key]
        status = "in BOQ" if hook in cats else "confirm in BOQ"
        out.append({"surface": label, "spec": mats[key], "rationale": _material_rationale(key, style), "boq_status": status})
    return out


def _material_rationale(key: str, style: dict[str, Any]) -> str:
    return {
        "floor": "Sets the acoustic and maintenance baseline; must survive 10 years of rolling chairs and trolleys.",
        "wall": "Carries the brand and the light; a matte, repairable finish ages better than gloss.",
        "ceiling": "The largest acoustic surface in the room; treat it as a design element, not a default.",
        "joinery": "The most touched surface in the office; specify for repair and re-finish.",
        "fabric": "Controls acoustics and comfort; specify for abrasion, cleanability and fire.",
        "metal": "Used sparingly at touch points to signal quality without visual noise.",
        "accent": "One accent, repeated, is stronger than many colours applied once.",
    }.get(key, "")


def _furniture_strategy(zones: list[dict[str, Any]], style: dict[str, Any]) -> list[str]:
    types = {z["type"] for z in zones}
    lines = [style.get("furniture_language", "")]
    if "workstation" in types:
        lines.append("Benching with a shared spine, 30% sit-stand, monitor arms and cable trays; 1.4 × 0.7 m per seat minimum.")
    if types & {"meeting", "boardroom", "training"}:
        lines.append("Meeting tables sized to the room (not the other way round), with integrated cable boxes and concealed AV.")
    if "pantry" in types:
        lines.append("Pantry as a social hub: counter seating, a communal table and durable, cleanable surfaces.")
    if "breakout" in types or "waiting" in types:
        lines.append("Soft seating on a rug to define the room without walls; specify for heavy commercial use.")
    lines.append("Every loose furniture item is specified with a make, model or performance equivalent, and a BOQ line.")
    return [l for l in lines if l]


def _scope_alignment(boq: dict[str, Any]) -> dict[str, Any]:
    items = boq.get("items", [])
    in_scope = [i for i in items if i["scope"] == "in_scope"]
    excluded = [i for i in items if i["scope"] == "excluded"]
    by_client = [i for i in items if i["scope"] == "by_client"]
    gaps = [m for m in boq.get("matrix", []) if m["status"] == "missing"]
    return {
        "in_scope_items": len(in_scope),
        "in_scope_value": round(sum(i["amount"] for i in in_scope), 2),
        "excluded_items": [{"item_id": i["item_id"], "description": i["description"]} for i in excluded],
        "by_client_items": [{"item_id": i["item_id"], "description": i["description"]} for i in by_client],
        "value_add_items": [
            {"zone_id": g["zone_id"], "zone_name": g["zone_name"], "element": g["element"]}
            for g in gaps[:30]
        ],
        "rule": "A render may show an element only if it is in scope in the BOQ or explicitly listed as a value-add in this concept.",
    }


def _assumptions(project, analysis: dict[str, Any], boq: dict[str, Any]) -> list[str]:
    out = [
        "Areas are net internal, measured from the 2D drawing; wall thicknesses and columns are excluded unless noted.",
        "Ceiling heights are clear structural heights; services zones are assumed to be 600–900 mm deep.",
        "The building provides base-build power, HVAC and fire hydrant to the floor plate unless the brief says otherwise.",
        "Finishes are priced at mid-market Indian rates; imported finishes are flagged where specified.",
    ]
    if not project.has_boq:
        out.append("No BOQ was supplied: the concept is unpriced and the proposal is concept-only.")
    if not project.plan:
        out.append("No dimensioned plan.json was supplied: the 3D viewer is an illustrative massing, not a measured model.")
    return out


def _risks(project, analysis: dict[str, Any], boq: dict[str, Any]) -> list[str]:
    out: list[str] = []
    metrics = analysis.get("metrics", {})
    if metrics.get("coverage_pct") is not None and metrics["coverage_pct"] > 96:
        out.append("Programme coverage is very high; there is little slack for structure, shafts or future change.")
    if not project.headcount:
        out.append("Headcount is missing; seat, washroom and pantry counts cannot be validated.")
    if boq.get("metrics", {}).get("scope_gaps"):
        out.append(f"{boq['metrics']['scope_gaps']} implied scope items are missing from the BOQ; resolve before pricing.")
    out.append("Render images are design intent, not construction documents; dimensions must be verified on site.")
    return out


def to_markdown(concept: dict[str, Any], project_name: str = "", client_name: str = "") -> str:
    lines = ["# Design concept", ""]
    if project_name:
        lines += [f"**Project:** {project_name}" + (f" · **Client:** {client_name}" if client_name else ""), ""]
    lines += [
        f"## {concept.get('big_idea', 'Concept')}",
        "",
        f"*{concept.get('tagline', '')}*",
        "",
        concept.get("narrative", ""),
        "",
        "## Client insight",
        "",
        concept.get("client_insight", ""),
        "",
        "## Design principles",
        "",
    ]
    for p in concept.get("design_principles", []):
        lines.append(f"- **{p['title']}** — {p['detail']}")
    lines += ["", "## Spatial strategy", ""]
    ss = concept.get("spatial_strategy", {})
    for key in ("arrival", "collaboration", "focus", "support", "perimeter_rule"):
        if ss.get(key):
            lines.append(f"- **{key.title()}** — {ss[key]}")
    lines += ["", "## Material palette", "", "| Surface | Specification | BOQ |", "| --- | --- | --- |"]
    for m in concept.get("material_palette", []):
        lines.append(f"| {m['surface']} | {m['spec']} | {m['boq_status']} |")
    lines += ["", "## Lighting strategy", ""]
    ls = concept.get("lighting_strategy", {})
    lines.append(f"- **CCT:** {ls.get('cct', '')}")
    lines.append(f"- **Lux:** {ls.get('lux', '')}")
    for layer in ls.get("layers", []):
        lines.append(f"- {layer}")
    lines += ["", "## Area-by-area intent", ""]
    for a in concept.get("area_intents", []):
        lines += [
            f"### {a['zone_id']} · {a['name']} ({a['area_m2']:.1f} m²)",
            "",
            a["intent"],
            "",
            "**Key moves**",
            "",
        ]
        for m in a["key_moves"]:
            lines.append(f"- {m}")
        lines.append("")
    lines += ["## Assumptions", ""]
    for a in concept.get("assumptions", []):
        lines.append(f"- {a}")
    lines += ["", "## Risks & open items", ""]
    for r in concept.get("risks", []):
        lines.append(f"- {r}")
    lines.append("")
    return "\n".join(lines)
