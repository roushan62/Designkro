"""A dependency-free PPTX writer.

Why not python-pptx?  Because a design studio's laptop should not need a Python
environment, a package install and a network connection to open a proposal.
This module writes the OOXML parts directly with the standard library only, and
produces a deck that opens in PowerPoint, Keynote, Google Slides and WPS.

The deck is intentionally editorial: near-black ground, warm accent, generous
margins, one idea per slide.  Renders are the hero; text is the caption.
"""

from __future__ import annotations

import struct
import zipfile
from pathlib import Path
from typing import Any

EMU = 914400
SLIDE_W = 13.333
SLIDE_H = 7.5

THEME = {
    "bg": "0D0E0F",
    "bg_alt": "16181A",
    "ink": "F4F0E8",
    "muted": "A7A199",
    "line": "3A3B3D",
    "accent": "C8A96A",
    "accent2": "7E8F6E",
    "white": "FFFFFF",
    "dark": "1A1B1D",
}

NS_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
NS_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS_P = "http://schemas.openxmlformats.org/presentationml/2006/main"


# --------------------------------------------------------------------------- #
# Small helpers
# --------------------------------------------------------------------------- #


def emu(inches: float) -> int:
    return int(round(inches * EMU))


def esc(text: Any) -> str:
    s = "" if text is None else str(text)
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def solid(color: str, alpha: int | None = None) -> str:
    a = f' alpha="{alpha}"' if alpha is not None else ""
    return f'<a:solidFill><a:srgbClr val="{color}"{a}/></a:solidFill>'


def image_size(path: str | Path) -> tuple[int, int]:
    """Read PNG/JPEG dimensions without Pillow."""
    p = Path(path)
    with p.open("rb") as fh:
        head = fh.read(32)
    if head.startswith(b"\x89PNG\r\n\x1a\n") and len(head) >= 24:
        w, h = struct.unpack(">II", head[16:24])
        return int(w), int(h)
    if head.startswith(b"\xff\xd8"):
        with p.open("rb") as fh:
            fh.read(2)
            while True:
                b = fh.read(1)
                if not b:
                    break
                if b != b"\xff":
                    continue
                marker = fh.read(1)
                while marker == b"\xff":
                    marker = fh.read(1)
                if not marker:
                    break
                m = marker[0]
                if m in (0xD8, 0xD9) or 0xD0 <= m <= 0xD7:
                    continue
                length = struct.unpack(">H", fh.read(2))[0]
                if m in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                    fh.read(1)
                    h, w = struct.unpack(">HH", fh.read(4))
                    return int(w), int(h)
                fh.seek(length - 2, 1)
    return 1600, 900


def crop_values(img_w: int, img_h: int, frame_w: float, frame_h: float) -> tuple[int, int, int, int]:
    """Return (l, r, t, b) crop percentages in 1/1000 percent for a cover fit."""
    target = frame_w / frame_h
    src = img_w / img_h
    if src > target:
        visible = target / src
        cut = int(round((1 - visible) / 2 * 100000))
        return cut, cut, 0, 0
    visible = src / target
    cut = int(round((1 - visible) / 2 * 100000))
    return 0, 0, cut, cut


# --------------------------------------------------------------------------- #
# Shape builders
# --------------------------------------------------------------------------- #


def _nvpr(shape_id: int, name: str) -> str:
    return f'<p:nvSpPr><p:cNvPr id="{shape_id}" name="{esc(name)}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'


def rect(shape_id: int, name: str, x: float, y: float, w: float, h: float,
         fill: str | None = None, line: str | None = None, line_w: float = 0.75,
         alpha: int | None = None) -> str:
    fill_xml = solid(fill, alpha) if fill else "<a:noFill/>"
    line_xml = f'<a:ln w="{int(line_w * 12700)}">{solid(line)}</a:ln>' if line else "<a:ln><a:noFill/></a:ln>"
    return (
        f"<p:sp>{_nvpr(shape_id, name)}"
        f'<p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'
        f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>{fill_xml}{line_xml}</p:spPr>'
        f'<p:txBody><a:bodyPr/><a:lstStyle/><a:p/></p:txBody></p:sp>'
    )


def _paragraph(
    runs: list[dict[str, Any]],
    *,
    align: str = "l",
    space_after: int = 600,
    space_before: int = 0,
    line: int | None = None,
    bullet: str | None = None,
    level: int = 0,
    indent: float = 0.0,
) -> str:
    mar_l = indent + (0.28 if bullet else 0.0)
    ppr = [f'<a:pPr algn="{align}" marL="{emu(mar_l)}" indent="{-228600 if bullet else 0}">']
    ppr.append('<a:buFont typeface="Arial"/><a:buChar char="%s"/>' % esc(bullet) if bullet else "<a:buNone/>")
    ppr.append(f'<a:spcAft><a:spcPts val="{space_after}"/></a:spcAft>')
    if space_before:
        ppr.append(f'<a:spcBef><a:spcPts val="{space_before}"/></a:spcBef>')
    if line:
        ppr.append(f'<a:lnSpc><a:spcPct val="{line}"/></a:lnSpc>')
    ppr.append("</a:pPr>")
    out = ["<a:p>", "".join(ppr)]
    for r in runs:
        rpr = [f'lang="en-US" sz="{int(r.get("sz", 18) * 100)}"']
        if r.get("b"):
            rpr.append('b="1"')
        if r.get("i"):
            rpr.append('i="1"')
        if r.get("font"):
            rpr.append(f'typeface="{esc(r["font"])}"')
        color = r.get("color", THEME["ink"])
        rpr.append(f' dirty="0">{solid(color)}')
        out.append(f'<a:r><a:rPr {" ".join(rpr)}</a:rPr><a:t>{esc(r.get("text", ""))}</a:t></a:r>')
    out.append("</a:p>")
    return "".join(out)


def textbox(shape_id: int, name: str, x: float, y: float, w: float, h: float,
            paragraphs: list[str], *, anchor: str = "t", wrap: bool = True,
            insets: tuple[float, float, float, float] = (0, 0, 0, 0),
            autofit: bool = False) -> str:
    l, t, r, b = insets
    body = (
        f'<a:bodyPr wrap="{"square" if wrap else "none"}" lIns="{emu(l)}" tIns="{emu(t)}" '
        f'rIns="{emu(r)}" bIns="{emu(b)}" anchor="{anchor}" '
        f'{"<a:spAutoFit/>" if autofit else ""}/>'
    )
    return (
        f"<p:sp>{_nvpr(shape_id, name)}"
        f'<p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'
        f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>'
        f"<p:txBody>{body}<a:lstStyle/>{''.join(paragraphs)}</p:txBody></p:sp>"
    )


def picture(shape_id: int, name: str, path: str | Path, x: float, y: float, w: float, h: float,
            rid: str, *, cover: bool = True) -> str:
    img_w, img_h = image_size(path)
    if cover:
        l, r, t, b = crop_values(img_w, img_h, w, h)
        src = f'<a:srcRect l="{l}" r="{r}" t="{t}" b="{b}"/>' if (l or r or t or b) else ""
    else:
        src = ""
    return (
        "<p:pic>"
        f'<p:nvPicPr><p:cNvPr id="{shape_id}" name="{esc(name)}"/>'
        '<p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr>'
        f'<p:blipFill><a:blip r:embed="{rid}"/>{src}<a:stretch><a:fillRect/></a:stretch></p:blipFill>'
        f'<p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>'
    )


def table(shape_id: int, name: str, x: float, y: float, w: float, h: float,
          headers: list[str], rows: list[list[str]], col_widths: list[float] | None = None,
          header_fill: str = THEME["accent"], header_color: str = THEME["dark"],
          row_fill: str = THEME["bg_alt"], alt_fill: str = THEME["bg"],
          text_color: str = THEME["ink"], font_size: float = 10.5) -> str:
    ncols = len(headers)
    if col_widths is None:
        col_widths = [w / ncols] * ncols
    total = sum(col_widths)
    col_widths = [c * w / total for c in col_widths]
    row_h = h / max(1, len(rows) + 1)
    grid = "".join(f'<a:gridCol w="{emu(c)}"/>' for c in col_widths)

    def cell(text: str, fill: str, color: str, bold: bool = False, align: str = "l") -> str:
        bold_attr = ' b="1"' if bold else ""
        return (
            "<a:tc>"
            f'<a:txBody><a:bodyPr/><a:lstStyle/><a:p><a:pPr algn="{align}"/>'
            f'<a:r><a:rPr lang="en-US" sz="{int(font_size*100)}"{bold_attr} dirty="0">'
            f"{solid(color)}</a:rPr><a:t>{esc(text)}</a:t></a:r></a:p></a:txBody>"
            f'<a:tcPr marL="91440" marR="91440" marT="36576" marB="36576" anchor="ctr">{solid(fill)}</a:tcPr>'
            "</a:tc>"
        )

    trs = []
    trs.append(
        f'<a:tr h="{emu(row_h)}">'
        + "".join(cell(h, header_fill, header_color, bold=True) for h in headers)
        + "</a:tr>"
    )
    for i, row in enumerate(rows):
        fill = row_fill if i % 2 == 0 else alt_fill
        trs.append(
            f'<a:tr h="{emu(row_h)}">'
            + "".join(cell(str(c), fill, text_color) for c in row)
            + "</a:tr>"
        )

    return (
        f"<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id=\"{shape_id}\" name=\"{esc(name)}\"/>"
        "<p:cNvGraphicFramePr/><p:nvPr/></p:nvGraphicFramePr>"
        f'<p:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></p:xfrm>'
        f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/table">'
        f'<a:tbl><a:tblPr/><a:tblGrid>{grid}</a:tblGrid>{"".join(trs)}</a:tbl>'
        "</a:graphicData></a:graphic></p:graphicFrame>"
    )


# --------------------------------------------------------------------------- #
# Slide XML
# --------------------------------------------------------------------------- #


def slide_xml(shapes: list[str], background: str = THEME["bg"]) -> str:
    tree = (
        '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
        '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/>'
        '<a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
        + "".join(shapes)
    )
    return (
        f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<p:sld xmlns:a="{NS_A}" xmlns:r="{NS_R}" xmlns:p="{NS_P}">'
        f"<p:cSld><p:bg><p:bgPr>{solid(background)}<a:effectLst/></p:bgPr></p:bg>"
        f"<p:spTree>{tree}</p:spTree></p:cSld>"
        "<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>"
    )


# --------------------------------------------------------------------------- #
# Package parts
# --------------------------------------------------------------------------- #

CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Default Extension="png" ContentType="image/png"/>
<Default Extension="jpeg" ContentType="image/jpeg"/>
<Default Extension="jpg" ContentType="image/jpeg"/>
<Default Extension="gif" ContentType="image/gif"/>
<Default Extension="webp" ContentType="image/webp"/>
<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>
<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>
<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>
<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>
<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
{slide_overrides}
</Types>"""

RELS_ROOT = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/>
<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>
</Relationships>"""

THEME_XML = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<a:theme xmlns:a="{NS_A}" name="Designkro">
<a:themeElements>
<a:clrScheme name="Designkro">
<a:dk1><a:srgbClr val="{THEME['bg']}"/></a:dk1>
<a:lt1><a:srgbClr val="{THEME['ink']}"/></a:lt1>
<a:dk2><a:srgbClr val="{THEME['dark']}"/></a:dk2>
<a:lt2><a:srgbClr val="{THEME['bg_alt']}"/></a:lt2>
<a:accent1><a:srgbClr val="{THEME['accent']}"/></a:accent1>
<a:accent2><a:srgbClr val="{THEME['accent2']}"/></a:accent2>
<a:accent3><a:srgbClr val="{THEME['muted']}"/></a:accent3>
<a:accent4><a:srgbClr val="{THEME['line']}"/></a:accent4>
<a:accent5><a:srgbClr val="{THEME['white']}"/></a:accent5>
<a:accent6><a:srgbClr val="{THEME['dark']}"/></a:accent6>
<a:hlink><a:srgbClr val="0563C1"/></a:hlink>
<a:folHlink><a:srgbClr val="954F72"/></a:folHlink>
</a:clrScheme>
<a:fontScheme name="Designkro">
<a:majorFont><a:latin typeface="Georgia"/><a:ea typeface=""/><a:cs typeface=""/></a:majorFont>
<a:minorFont><a:latin typeface="Arial"/><a:ea typeface=""/><a:cs typeface=""/></a:minorFont>
</a:fontScheme>
<a:fmtScheme name="Designkro">
<a:fillStyleLst>
<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>
<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>
<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>
</a:fillStyleLst>
<a:lnStyleLst>
<a:ln w="6350"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln>
<a:ln w="12700"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln>
<a:ln w="19050"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln>
</a:lnStyleLst>
<a:effectStyleLst>
<a:effectStyle><a:effectLst/></a:effectStyle>
<a:effectStyle><a:effectLst/></a:effectStyle>
<a:effectStyle><a:effectLst><a:outerShdw blurRad="40000" dist="20000" dir="5400000" rotWithShape="0"><a:srgbClr val="000000"><a:alpha val="30000"/></a:srgbClr></a:outerShdw></a:effectLst></a:effectStyle>
</a:effectStyleLst>
<a:bgFillStyleLst>
<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>
<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>
<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>
</a:bgFillStyleLst>
</a:fmtScheme>
</a:themeElements>
<a:objectDefaults/><a:extraClrSchemeLst/>
</a:theme>"""

MASTER_XML = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldMaster xmlns:a="{NS_A}" xmlns:r="{NS_R}" xmlns:p="{NS_P}">
<p:cSld>
<p:bg><p:bgPr><a:solidFill><a:srgbClr val="{THEME['bg']}"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>
<p:spTree>
<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>
<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>
</p:spTree>
</p:cSld>
<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>
<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>
<p:txStyles>
<p:titleStyle><a:lvl1pPr algn="l"><a:defRPr sz="3200" b="0"><a:solidFill><a:srgbClr val="{THEME['ink']}"/></a:solidFill><a:latin typeface="Georgia"/></a:defRPr></a:lvl1pPr></p:titleStyle>
<p:bodyStyle><a:lvl1pPr marL="0" indent="0"><a:defRPr sz="1800"><a:solidFill><a:srgbClr val="{THEME['ink']}"/></a:solidFill><a:latin typeface="Arial"/></a:defRPr></a:lvl1pPr></p:bodyStyle>
<p:otherStyle><a:lvl1pPr><a:defRPr sz="1400"><a:solidFill><a:srgbClr val="{THEME['ink']}"/></a:solidFill><a:latin typeface="Arial"/></a:defRPr></a:lvl1pPr></p:otherStyle>
</p:txStyles>
</p:sldMaster>"""

MASTER_RELS = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>
<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="../theme/theme1.xml"/>
</Relationships>"""

LAYOUT_XML = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldLayout xmlns:a="{NS_A}" xmlns:r="{NS_R}" xmlns:p="{NS_P}" type="blank" preserve="1">
<p:cSld name="Blank">
<p:spTree>
<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>
<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>
</p:spTree>
</p:cSld>
<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>
</p:sldLayout>"""

LAYOUT_RELS = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="../slideMasters/slideMaster1.xml"/>
</Relationships>"""


# --------------------------------------------------------------------------- #
# Writer
# --------------------------------------------------------------------------- #


def write_pptx(path: str | Path, slides: list[str], *, title: str = "Proposal",
               author: str = "Designkro", subject: str = "Interior design proposal",
               comments: str = "", slide_media: list[list[str | Path]] | None = None) -> Path:
    """Write a deck.  ``slides`` are slide XML strings produced by the builders.

    ``slide_media`` is one list of image paths per slide; the i-th image on a
    slide is referenced as ``rId(i + 2)`` (``rId1`` is the slide layout).
    """
    out = Path(path)
    n = len(slides)
    overrides = "\n".join(
        f'<Override PartName="/ppt/slides/slide{i}.xml" '
        f'ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
        for i in range(1, n + 1)
    )
    content_types = CONTENT_TYPES.replace("{slide_overrides}", overrides)

    sld_ids = "".join(
        f'<p:sldId id="{256 + i}" r:id="rId{i + 2}"/>' for i in range(n)
    )
    presentation = (
        f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<p:presentation xmlns:a="{NS_A}" xmlns:r="{NS_R}" xmlns:p="{NS_P}">'
        '<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>'
        f"<p:sldIdLst>{sld_ids}</p:sldIdLst>"
        f'<p:sldSz cx="{emu(SLIDE_W)}" cy="{emu(SLIDE_H)}" type="screen16x9"/>'
        '<p:notesSz cx="6858000" cy="9144000"/>'
        "</p:presentation>"
    )
    rels = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="slideMasters/slideMaster1.xml"/>',
    ]
    for i in range(n):
        rels.append(
            f'<Relationship Id="rId{i + 2}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide{i + 1}.xml"/>'
        )
    rels.append(
        f'<Relationship Id="rId{n + 2}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="theme/theme1.xml"/>'
    )
    rels.append("</Relationships>")

    core = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
        'xmlns:dcmitype="http://purl.org/dc/dcmitype/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
        f"<dc:title>{esc(title)}</dc:title><dc:creator>{esc(author)}</dc:creator>"
        f"<cp:lastModifiedBy>{esc(author)}</cp:lastModifiedBy><dc:subject>{esc(subject)}</dc:subject>"
        f"<dc:description>{esc(comments)}</dc:description>"
        '<dcterms:created xsi:type="dcterms:W3CDTF">2026-01-01T00:00:00Z</dcterms:created>'
        '<dcterms:modified xsi:type="dcterms:W3CDTF">2026-01-01T00:00:00Z</dcterms:modified>'
        "</cp:coreProperties>"
    )
    app = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" '
        'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">'
        f"<Application>Designkro</Application><PresentationFormat>On-screen Show (16:9)</PresentationFormat>"
        f"<Slides>{n}</Slides><Company>Designkro</Company><AppVersion>16.0000</AppVersion>"
        "</Properties>"
    )

    out.parent.mkdir(parents=True, exist_ok=True)
    media = slide_media or [[] for _ in slides]
    media_parts: list[tuple[str, str, bytes]] = []
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", content_types)
        z.writestr("_rels/.rels", RELS_ROOT)
        z.writestr("docProps/core.xml", core)
        z.writestr("docProps/app.xml", app)
        z.writestr("ppt/presentation.xml", presentation)
        z.writestr("ppt/_rels/presentation.xml.rels", "".join(rels))
        z.writestr("ppt/theme/theme1.xml", THEME_XML)
        z.writestr("ppt/slideMasters/slideMaster1.xml", MASTER_XML)
        z.writestr("ppt/slideMasters/_rels/slideMaster1.xml.rels", MASTER_RELS)
        z.writestr("ppt/slideLayouts/slideLayout1.xml", LAYOUT_XML)
        z.writestr("ppt/slideLayouts/_rels/slideLayout1.xml.rels", LAYOUT_RELS)
        for i, xml in enumerate(slides, start=1):
            z.writestr(f"ppt/slides/slide{i}.xml", xml)
            rel_parts = [
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>',
            ]
            for j, img in enumerate(media[i - 1] if i - 1 < len(media) else []):
                p = Path(img)
                ext = p.suffix.lower().lstrip(".")
                if ext == "jpg":
                    ext = "jpeg"
                part = f"ppt/media/image{len(media_parts) + 1}.{ext}"
                rel_parts.append(
                    f'<Relationship Id="rId{j + 2}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="../media/{part.split("/")[-1]}"/>'
                )
                media_parts.append((part, ext, p.read_bytes()))
            rel_parts.append("</Relationships>")
            z.writestr(f"ppt/slides/_rels/slide{i}.xml.rels", "".join(rel_parts))
        for part, _ext, data in media_parts:
            z.writestr(part, data)
    return out
