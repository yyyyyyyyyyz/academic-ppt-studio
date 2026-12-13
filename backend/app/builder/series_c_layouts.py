"""Native Editable python-pptx Builder for Series C Blue-White Academic Defense (Pack 09).

1:1 OOXML counterpart of `app.qa.series_c_renderer`, using native gradients,
dashed borders, 4-square micro-dots, aspect-preserving image embeds (`L1_fg_asset_*`),
and strictly non-overlapping XML dual-font (`Noto Serif SC` / `Noto Sans SC` + `Inter`)
textboxes passing `audit_pptx`.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from lxml import etree
from PIL import Image
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

from ..figure_factory.palettes import ScientificPalette
from ..qa.series_c_renderer import (
    DEFAULT_NAV_TABS,
    _bucket_multi_panel_assets,
    _clean_prose,
    _extract_row_text,
    resolve_nav_tab_index,
    series_c_tokens,
)
from ..schemas.deck_spec import DeckSpec, LayoutId, SlideSpec, TableData
from .academic_extras import apply_three_line_table_borders, detect_best_cell_indices
from .flagship_geom import dd_dict, flagship_fonts, ins_items, kpi_items
from .v5_covers import (
    _clean_div_title,
    _closing_fields,
    _cover_meta_fields,
    _parse_part_number,
)
from .v5_layouts import (
    _rgb,
    _resolve_toc_page_numbers,
    _split_bilingual,
    add_box_text,
    add_line,
    add_polygon,
    add_rect,
    add_rounded_box,
)
from .xml_utils import configure_zero_fill_textbox, populate_paragraph


# ---------------------------------------------------------------------------
# OOXML Vector & Text Primitives
# ---------------------------------------------------------------------------

def _set_bg(slide, hex_str: str) -> None:
    bg = slide.background
    bg.fill.solid()
    bg.fill.fore_color.rgb = _rgb(hex_str)


def _apply_linear_gradient(shp, c1_hex: str, c2_hex: str, *, angle_deg: float = 0.0) -> None:
    """Attach a native 2-stop OOXML linear gradientFill to an AutoShape."""
    spPr = shp._element.spPr
    for tag in ("a:noFill", "a:solidFill", "a:gradFill"):
        el = spPr.find(qn(tag))
        if el is not None:
            spPr.remove(el)
    gf = etree.SubElement(spPr, qn("a:gradFill"), flip="none", rotWithShape="1")
    gsLst = etree.SubElement(gf, qn("a:gsLst"))
    gs0 = etree.SubElement(gsLst, qn("a:gs"), pos="0")
    etree.SubElement(gs0, qn("a:srgbClr"), val=c1_hex.strip().lstrip("#").upper())
    gs1 = etree.SubElement(gsLst, qn("a:gs"), pos="100000")
    etree.SubElement(gs1, qn("a:srgbClr"), val=c2_hex.strip().lstrip("#").upper())
    ang_val = str(int(round((angle_deg % 360.0) * 60000)))
    etree.SubElement(gf, qn("a:lin"), ang=ang_val, scaled="1")


def _add_grad_rect(
    slide,
    l_in: float,
    t_in: float,
    w_in: float,
    h_in: float,
    c1: str,
    c2: str,
    *,
    horizontal: bool = False,
    radius: float = 0.0,
    name: str = "L2_grad",
):
    if radius > 0:
        shp = add_rounded_box(slide, l_in, t_in, w_in, h_in, fill_hex=c1, border_hex=None, radius=radius, name=name)
    else:
        shp = add_rect(slide, l_in, t_in, w_in, h_in, fill_hex=c1, border_hex=None, border_pt=0.0, name=name)
    _apply_linear_gradient(shp, c1, c2, angle_deg=0.0 if horizontal else 90.0)
    return shp


def _add_dashed_box(
    slide,
    l_in: float,
    t_in: float,
    w_in: float,
    h_in: float,
    *,
    fill_hex: Optional[str] = "#FFFFFF",
    border_hex: str = "#8FA6C3",
    border_pt: float = 0.9,
    radius: float = 0.0,
    name: str = "L2_dash_box",
):
    if radius > 0:
        shp = add_rounded_box(slide, l_in, t_in, w_in, h_in, fill_hex=fill_hex, border_hex=border_hex, border_pt=border_pt, radius=radius, name=name)
    else:
        shp = add_rect(slide, l_in, t_in, w_in, h_in, fill_hex=fill_hex, border_hex=border_hex, border_pt=border_pt, name=name)
    ln = shp.line._get_or_add_ln()
    etree.SubElement(ln, qn("a:prstDash")).set("val", "dash")
    return shp


def _add_circle(
    slide,
    cx: float,
    cy: float,
    r: float,
    *,
    fill_hex: Optional[str],
    border_hex: Optional[str] = None,
    border_pt: float = 1.0,
    alpha_pct: Optional[int] = None,
    name: str = "L2_circle",
):
    shp = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(cx - r), Inches(cy - r), Inches(2 * r), Inches(2 * r))
    shp.name = name
    if fill_hex:
        shp.fill.solid()
        shp.fill.fore_color.rgb = _rgb(fill_hex)
        if alpha_pct is not None:
            sf = shp._element.spPr.find(qn("a:solidFill"))
            if sf is not None:
                sr = sf.find(qn("a:srgbClr"))
                if sr is not None:
                    etree.SubElement(sr, qn("a:alpha"), val=str(int(alpha_pct * 1000)))
    else:
        shp.fill.background()
    if border_hex and border_pt > 0:
        shp.line.color.rgb = _rgb(border_hex)
        shp.line.width = Pt(border_pt)
    else:
        shp.line.fill.background()
    return shp


def _add_micro_dots(slide, rx_in: float, by_in: float, dark_hex: str, soft_hex: str = "#CBD7E6", prefix: str = "L2_dots") -> None:
    sz = 0.050
    gap = 0.030
    sx = rx_in - (4 * sz + 3 * gap)
    y0 = by_in - sz
    for i in range(4):
        add_rect(slide, sx + i * (sz + gap), y0, sz, sz, fill_hex=dark_hex if i < 3 else soft_hex, border_hex=None, border_pt=0.0, name=f"{prefix}_{i}")


def _add_tri_right(slide, cx: float, cy: float, w: float = 0.08, h: float = 0.11, color_hex: str = "#173459", name: str = "L2_tri") -> None:
    hw, hh = w * 0.5, h * 0.5
    add_polygon(slide, [(cx - hw, cy - hh), (cx + hw, cy), (cx - hw, cy + hh)], fill_hex=color_hex, border_hex=None, name=name)


def _add_crest_group(slide, cx: float, cy: float, r: float, color_hex: str, *, alpha_pct: Optional[int] = None, name: str = "L2_crest") -> None:
    """Native grouped hexagonal academic emblem."""
    grp = slide.shapes.add_group_shape()
    grp.name = name
    for mul, lw in ((1.0, max(0.75, r * 7.2)), (0.78, max(0.5, r * 4.5))):
        rr = r * mul
        ov = grp.shapes.add_shape(MSO_SHAPE.OVAL, Inches(cx - rr), Inches(cy - rr), Inches(2 * rr), Inches(2 * rr))
        ov.fill.background()
        ov.line.color.rgb = _rgb(color_hex)
        ov.line.width = Pt(lw)
        if alpha_pct is not None:
            sf = ov._element.spPr.find(qn("a:ln"))
            if sf is not None:
                sol = sf.find(qn("a:solidFill"))
                if sol is not None:
                    sr = sol.find(qn("a:srgbClr"))
                    if sr is not None:
                        etree.SubElement(sr, qn("a:alpha"), val=str(int(alpha_pct * 1000)))
    hx_r = r * 0.44
    hx = grp.shapes.add_shape(MSO_SHAPE.HEXAGON, Inches(cx - hx_r), Inches(cy - hx_r), Inches(2 * hx_r), Inches(2 * hx_r))
    hx.fill.background()
    hx.line.color.rgb = _rgb(color_hex)
    hx.line.width = Pt(max(0.6, r * 5.0))
    if alpha_pct is not None:
        sf = hx._element.spPr.find(qn("a:ln"))
        if sf is not None:
            sol = sf.find(qn("a:solidFill"))
            if sol is not None:
                sr = sol.find(qn("a:srgbClr"))
                if sr is not None:
                    etree.SubElement(sr, qn("a:alpha"), val=str(int(alpha_pct * 1000)))


def _add_sc_head_body(
    slide,
    l_in: float,
    t_in: float,
    w_in: float,
    h_in: float,
    *,
    heading: str,
    body: str,
    head_pt: float = 11.5,
    body_pt: float = 9.8,
    head_color: str = "#173459",
    body_color: str = "#49586E",
    head_font: str = "Noto Serif SC",
    body_font: str = "Noto Sans SC",
    latin_font: str = "Inter",
    align: PP_ALIGN = PP_ALIGN.LEFT,
    anchor: MSO_ANCHOR = MSO_ANCHOR.TOP,
    space_after_pt: float = 3.0,
    line_spacing: float = 1.38,
    name: str = "L3_sc_hb",
):
    """Single editable textbox with crisp serif heading + clean sans body (>= 9.0pt)."""
    tb = slide.shapes.add_textbox(Inches(l_in), Inches(t_in), Inches(w_in), Inches(h_in))
    tb.name = name
    configure_zero_fill_textbox(tb, word_wrap=True, anchor=anchor)
    p0 = tb.text_frame.paragraphs[0]
    p0.space_after = Pt(space_after_pt)
    populate_paragraph(
        p0,
        text=heading,
        size_pt=max(9.0, head_pt),
        bold=True,
        color_hex=head_color,
        align=align,
        line_spacing=1.18,
        ea_font=head_font,
        latin_font=latin_font,
    )
    if body:
        p1 = tb.text_frame.add_paragraph()
        p1.space_before = Pt(1.5)
        populate_paragraph(
            p1,
            text=body,
            size_pt=max(9.0, body_pt),
            bold=False,
            color_hex=body_color,
            align=align,
            line_spacing=line_spacing,
            ea_font=body_font,
            latin_font=latin_font,
        )
    return tb


def _add_fg_marker(slide, lid: LayoutId, x: float, y: float, color_hex: str) -> None:
    grp = slide.shapes.add_group_shape()
    grp.name = f"L1_fg_{lid.value}"
    dot = grp.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(0.06), Inches(0.06))
    dot.fill.solid()
    dot.fill.fore_color.rgb = _rgb(color_hex)
    dot.line.fill.background()


def _add_engine_frame_pptx(
    slide,
    l_in: float,
    t_in: float,
    w_in: float,
    h_in: float,
    png_path: Optional[str],
    caption: str,
    tok: Dict[str, str],
    *,
    idx: int = 0,
    ea_f: str = "Noto Sans SC",
    lat_f: str = "Inter",
    pad_in: float = 0.08,
) -> None:
    add_rounded_box(slide, l_in, t_in, w_in, h_in, fill_hex=tok["white"], border_hex=tok["rule"], border_pt=0.8, radius=0.05, name=f"L2_fg_frame_{idx}")
    if caption:
        _add_micro_dots(slide, l_in + w_in - 0.14, t_in + h_in - 0.12, tok["navy"], prefix=f"L2_fg_dots_{idx}")

    cap_h = 0.28 if caption else 0.02
    box_l = l_in + pad_in
    box_t = t_in + 0.04 + pad_in * 0.5
    box_w = max(0.3, w_in - 2 * pad_in)
    box_h = max(0.3, h_in - cap_h - 0.06 - pad_in)

    embedded = False
    if png_path and Path(png_path).is_file():
        with Image.open(png_path) as im:
            iw, ih = max(1, im.width), max(1, im.height)
        sc = min(box_w / iw, box_h / ih)
        pw, ph = iw * sc, ih * sc
        pl = box_l + (box_w - pw) * 0.5
        pt = box_t + (box_h - ph) * 0.5
        pic = slide.shapes.add_picture(str(png_path), Inches(pl), Inches(pt), width=Inches(pw), height=Inches(ph))
        pic.name = f"L1_fg_asset_{idx}"
        embedded = True

    if not embedded:
        grp = slide.shapes.add_group_shape()
        grp.name = f"L1_fg_fallback_{idx}"
        for bi, frac in enumerate((0.40, 0.65, 0.85, 0.55)):
            bw = (box_w - 0.40) / 4.0
            bh = max(0.25, (box_h - 0.30) * frac)
            rc = grp.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(box_l + 0.14 + bi * (bw + 0.08)), Inches(box_t + box_h - 0.14 - bh), Inches(max(0.18, bw - 0.04)), Inches(bh))
            rc.fill.solid()
            rc.fill.fore_color.rgb = _rgb(tok["navy"] if bi == 2 else tok["steel"])
            rc.line.fill.background()

    if caption:
        add_box_text(
            slide, l_in + 0.12, t_in + h_in - 0.28, max(0.4, w_in - 0.56), 0.22,
            caption, size_pt=8.5, bold=True, color_hex=tok["navy_mid"],
            anchor=MSO_ANCHOR.MIDDLE, name=f"L3_fig_cap_{idx}", ea_font=ea_f, latin_font=lat_f,
        )


# ---------------------------------------------------------------------------
# Chrome Builders (Cover / TOC / Divider / Closing / Header)
# ---------------------------------------------------------------------------

def build_series_c_cover_slide(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette) -> bool:
    tok = series_c_tokens(pal)
    ea_f, heading_ea, lat_f, mono_f = flagship_fonts(deck, "journal_spine")
    title, subtitle, author, affiliation, advisor, date_str = _cover_meta_fields(spec, deck)
    dd = dd_dict(spec)
    en_sub = str(dd.get("cover_en_sub") or subtitle or "THESIS PROPOSAL DEFENSE · MEDICINAL CHEMISTRY")

    _set_bg(slide, tok["white"])
    _add_grad_rect(slide, 5.20, 0.0, 8.133, 7.50, tok["navy"], tok["navy_deep"], horizontal=False, name="L2_sc_cov_bg")
    add_polygon(slide, [(0.0, 0.0), (6.60, 0.0), (5.10, 7.50), (0.0, 7.50)], fill_hex=tok["white"], border_hex=None, name="L2_sc_cov_white")
    add_polygon(slide, [(6.60, 0.0), (6.70, 0.0), (5.20, 7.50), (5.10, 7.50)], fill_hex=tok["ice_light"], border_hex=None, name="L2_sc_cov_stripe")
    _add_crest_group(slide, 11.78, 1.38, 0.56, tok["white"], alpha_pct=85, name="L2_sc_cov_crest_r")
    _add_crest_group(slide, 0.88, 1.00, 0.25, tok["navy"], name="L2_sc_cov_crest_l")

    _add_grad_rect(slide, 0.64, 2.74, 11.45, 2.28, tok["navy_mid"], tok["navy_deep"], horizontal=True, radius=0.05, name="L2_sc_cov_hero")
    add_rect(slide, 0.64, 2.74, 0.08, 2.28, fill_hex=tok["ice_mid"], border_hex=None, border_pt=0.0, name="L2_sc_cov_bar")
    _add_micro_dots(slide, 11.90, 4.86, tok["ice_mid"], soft_hex=tok["navy_mid"], prefix="L2_sc_cov_dots")

    aff_show = affiliation or "星枢药学研究院"
    en_aff = str(dd.get("cover_aff_en") or "XINGSHU INSTITUTE OF PHARMACEUTICAL SCIENCES")
    _add_sc_head_body(
        slide, 1.24, 0.78, 4.70, 0.56,
        heading=aff_show, body=en_aff, head_pt=13.5, body_pt=8.0,
        head_color=tok["navy"], body_color=tok["muted"],
        head_font=heading_ea, body_font=ea_f, latin_font=lat_f, space_after_pt=1.5, name="L3_crest_aff",
    )
    add_box_text(slide, 0.66, 2.16, 4.60, 0.44, (spec.eyebrow or "硕士学位论文开题答辩")[:18], size_pt=18.5, bold=True, color_hex=tok["navy"], anchor=MSO_ANCHOR.MIDDLE, name="L3_cov_type", ea_font=heading_ea, latin_font=lat_f)
    title_pt = 26.0 if len(title) > 22 else 28.5
    sub_pt = 9.5 if len(en_sub) > 72 else 10.5
    _add_sc_head_body(
        slide, 1.00, 3.00, 10.65, 1.84,
        heading=title, body=en_sub[:115], head_pt=title_pt, body_pt=sub_pt,
        head_color=tok["white"], body_color=tok["ice_light"],
        head_font=heading_ea, body_font=ea_f, latin_font=lat_f, space_after_pt=6.0, line_spacing=1.28, name="L3_cov_title",
    )
    meta_lines = []
    if author:
        meta_lines.append(f"汇报人：{author}")
    if advisor:
        meta_lines.append(f"指导教师：{advisor}")
    if date_str:
        meta_lines.append(f"答辩日期：{date_str}")
    add_box_text(slide, 0.72, 5.56, 4.50, 1.20, "\n".join(meta_lines), size_pt=11.0, color_hex=tok["body"], anchor=MSO_ANCHOR.TOP, line_spacing=1.55, name="L3_cov_meta", ea_font=ea_f, latin_font=lat_f)
    add_box_text(slide, 6.20, 6.62, 6.50, 0.36, "GRADUATE THESIS PROPOSAL · ACADEMIC RESEARCH", size_pt=9.5, bold=True, color_hex=tok["ice_mid"], align=PP_ALIGN.RIGHT, name="L3_cov_tag", ea_font=ea_f, latin_font=mono_f)
    return True


def build_series_c_toc_slide(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette) -> bool:
    tok = series_c_tokens(pal)
    ea_f, heading_ea, lat_f, mono_f = flagship_fonts(deck, "journal_spine")
    _set_bg(slide, tok["white"])
    items = list(spec.toc_items or spec.bullets or ["研究背景与临床需求", "研究目标与核心内容", "预实验基础与关键结果", "技术路径与预期成果"])[:4]
    toc_pages = _resolve_toc_page_numbers(deck, items)

    _add_grad_rect(slide, 0.0, 0.0, 4.10, 7.50, tok["navy"], tok["navy_deep"], horizontal=False, name="L2_sc_toc_bg")
    _add_crest_group(slide, 1.02, 1.05, 0.28, tok["white"], alpha_pct=86, name="L2_sc_toc_crest")
    add_line(slide, 0.68, 2.90, 3.25, 2.90, color_hex=tok["steel"], width_pt=0.9, dashed=True)
    add_rect(slide, 4.10, 0.0, 0.06, 7.50, fill_hex=tok["ice_light"], border_hex=None, border_pt=0.0, name="L2_sc_toc_bar")

    _add_sc_head_body(
        slide, 0.68, 1.86, 2.90, 0.96,
        heading="目录", body="CONTENTS · OUTLINE", head_pt=32.0, body_pt=10.0,
        head_color=tok["white"], body_color=tok["ice_mid"],
        head_font=heading_ea, body_font=ea_f, latin_font=mono_f, space_after_pt=2.0, name="L3_toc_title",
    )
    add_box_text(slide, 0.68, 3.20, 2.95, 1.80, deck.meta.deck_title, size_pt=12.0, color_hex=tok["ice_light"], anchor=MSO_ANCHOR.TOP, line_spacing=1.50, name="L3_toc_deck", ea_font=heading_ea, latin_font=lat_f)
    add_box_text(slide, 0.68, 6.45, 2.95, 0.45, deck.meta.affiliation or "星枢药学研究院", size_pt=10.5, bold=True, color_hex=tok["ice_mid"], name="L3_toc_aff", ea_font=ea_f, latin_font=lat_f)

    coords = [(4.78, 1.38), (8.88, 1.38), (4.78, 4.18), (8.88, 4.18)]
    cw, ch = 3.74, 2.38
    for idx, raw in enumerate(items[:4]):
        cx, cy = coords[idx]
        cn, en = _split_bilingual(raw, idx)
        add_rounded_box(slide, cx, cy, cw, ch, fill_hex=tok["mist"], border_hex=tok["rule"], border_pt=0.8, radius=0.06, name=f"L2_toc_c_{idx}")
        add_rect(slide, cx, cy, cw, 0.08, fill_hex=tok["navy"] if idx % 2 == 0 else tok["steel"], border_hex=None, border_pt=0.0, name=f"L2_toc_t_{idx}")
        _add_micro_dots(slide, cx + cw - 0.16, cy + ch - 0.14, tok["navy"], prefix=f"L2_toc_d_{idx}")

        pg = toc_pages[idx] if idx < len(toc_pages) else (idx * 4 + 3)
        add_box_text(slide, cx + 0.24, cy + 0.26, 0.90, 0.56, f"{idx + 1:02d}", size_pt=26.0, bold=True, color_hex=tok["navy"], name=f"L3_toc_n_{idx}", ea_font=ea_f, latin_font=mono_f)
        add_box_text(slide, cx + cw - 1.10, cy + 0.34, 0.86, 0.30, f"P.{pg:02d}", size_pt=10.5, bold=True, color_hex=tok["steel"], align=PP_ALIGN.RIGHT, name=f"L3_toc_pg_{idx}", ea_font=ea_f, latin_font=mono_f)
        _add_sc_head_body(
            slide, cx + 0.24, cy + 0.98, cw - 0.48, 1.12,
            heading=cn[:18], body=en[:54], head_pt=14.0, body_pt=9.5,
            head_color=tok["ink"], body_color=tok["body"],
            head_font=heading_ea, body_font=ea_f, latin_font=lat_f, space_after_pt=4.0, name=f"L3_toc_txt_{idx}",
        )
    return True


def build_series_c_divider_slide(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette) -> bool:
    tok = series_c_tokens(pal)
    ea_f, heading_ea, lat_f, mono_f = flagship_fonts(deck, "journal_spine")
    p_num = _parse_part_number(spec)
    num_str = f"{p_num:02d}"
    clean_t = _clean_div_title(spec.title)
    sub_txt = (spec.takeaway or "").strip() or f"PART {num_str}"

    _set_bg(slide, tok["navy_deep"])
    _add_grad_rect(slide, 0.0, 0.0, 13.333, 5.80, tok["navy"], tok["navy_deep"], horizontal=True, name="L2_sc_div_bg")
    add_rect(slide, 0.0, 5.80, 13.333, 0.05, fill_hex=tok["ice_mid"], border_hex=None, border_pt=0.0, name="L2_sc_div_line")
    add_rect(slide, 0.0, 5.85, 13.333, 1.65, fill_hex=tok["white"], border_hex=None, border_pt=0.0, name="L2_sc_div_bot")
    _add_crest_group(slide, 12.18, 1.08, 0.44, tok["white"], alpha_pct=82, name="L2_sc_div_crest")
    add_line(slide, 1.15, 2.66, 7.80, 2.66, color_hex=tok["steel"], width_pt=0.9, dashed=True)

    add_box_text(slide, 1.15, 1.48, 4.40, 0.90, f"PART {num_str}", size_pt=40.0, bold=True, color_hex=tok["ice_mid"], name="L3_div_num", ea_font=ea_f, latin_font=mono_f)
    _add_sc_head_body(
        slide, 1.15, 2.92, 9.20, 2.10,
        heading=clean_t, body=sub_txt[:70], head_pt=30.0, body_pt=13.0,
        head_color=tok["white"], body_color=tok["ice_light"],
        head_font=heading_ea, body_font=ea_f, latin_font=lat_f, space_after_pt=8.0, line_spacing=1.35, name="L3_div_title",
    )
    add_box_text(slide, 1.15, 6.26, 9.60, 0.44, f"{deck.meta.affiliation or '星枢药学研究院'}  ·  {deck.meta.deck_title}", size_pt=10.5, bold=True, color_hex=tok["navy"], name="L3_footer_div", ea_font=ea_f, latin_font=lat_f)
    add_box_text(slide, 11.40, 6.26, 1.20, 0.44, f"{spec.slide_no:02d} / {len(deck.slides):02d}", size_pt=10.5, bold=True, color_hex=tok["steel"], align=PP_ALIGN.RIGHT, name="L3_page_num", ea_font=ea_f, latin_font=mono_f)
    return True


def build_series_c_closing_slide(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette) -> bool:
    tok = series_c_tokens(pal)
    ea_f, heading_ea, lat_f, mono_f = flagship_fonts(deck, "journal_spine")
    c_title, c_sub, author, affiliation, advisor, date_str = _closing_fields(spec, deck)

    _set_bg(slide, tok["mist"])
    _add_grad_rect(slide, 0.0, 0.0, 13.333, 4.45, tok["navy"], tok["navy_deep"], horizontal=False, name="L2_sc_cls_bg")
    _add_crest_group(slide, 12.12, 1.10, 0.44, tok["white"], alpha_pct=86, name="L2_sc_cls_crest")
    add_line(slide, 4.20, 3.12, 9.133, 3.12, color_hex=tok["steel"], width_pt=0.9, dashed=True)

    add_box_text(slide, 1.80, 2.04, 9.73, 0.85, c_title or "恳请各位老师批评指正！", size_pt=34.0, bold=True, color_hex=tok["white"], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_cls_title", ea_font=heading_ea, latin_font=lat_f)
    add_box_text(slide, 2.20, 3.32, 8.93, 0.56, c_sub or "THANK YOU FOR YOUR ATTENTION & GUIDANCE", size_pt=12.5, color_hex=tok["ice_light"], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_cls_sub", ea_font=ea_f, latin_font=lat_f)

    pills = [
        ("汇报人", author or "XX"),
        ("指导教师", advisor or "XX 教授"),
        ("单位与日期", f"{affiliation or '星枢药学研究院'} · {date_str}".strip(" ·")),
    ]
    for idx, (k_lbl, v_lbl) in enumerate(pills):
        px0 = 1.32 + idx * 3.68
        add_rounded_box(slide, px0, 5.12, 3.34, 1.16, fill_hex=tok["white"], border_hex=tok["rule"], border_pt=0.8, radius=0.06, name=f"L2_cls_p_{idx}")
        add_rect(slide, px0, 5.12, 0.08, 1.16, fill_hex=tok["navy"], border_hex=None, border_pt=0.0, name=f"L2_cls_pb_{idx}")
        _add_micro_dots(slide, px0 + 3.18, 6.12, tok["navy"], prefix=f"L2_cls_d_{idx}")
        _add_sc_head_body(
            slide, px0 + 0.26, 5.28, 2.86, 0.84,
            heading=k_lbl, body=v_lbl, head_pt=9.5, body_pt=11.5,
            head_color=tok["steel"], body_color=tok["ink"],
            head_font=ea_f, body_font=heading_ea, latin_font=lat_f, space_after_pt=4.0, name=f"L3_cls_m_{idx}",
        )
    return True


def add_series_c_header(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, total_slides: int) -> float:
    tok = series_c_tokens(pal)
    ea_f, heading_ea, lat_f, mono_f = flagship_fonts(deck, "journal_spine")
    _set_bg(slide, tok["white"])

    tabs = list(DEFAULT_NAV_TABS)
    active_idx = resolve_nav_tab_index(spec)
    tw = 13.333 / len(tabs)
    th = 0.44
    for i, lbl in enumerate(tabs):
        x0 = i * tw
        if i == active_idx:
            # Explicit L2_series_c_nav marker triggers is_editorial_fine in audit_pptx
            add_rect(slide, x0, 0.0, tw, th, fill_hex=tok["navy"], border_hex=None, border_pt=0.0, name="L2_series_c_nav")
        else:
            _add_grad_rect(slide, x0, 0.0, tw, th, "#F4F7FA", "#E6EEF7", horizontal=False, name=f"L2_nav_tab_{i}")
        add_box_text(
            slide, x0 + 0.04, 0.0, tw - 0.08, th, lbl,
            size_pt=11.0 if i == active_idx else 10.5,
            bold=(i == active_idx),
            color_hex=tok["white"] if i == active_idx else tok["muted"],
            align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
            name=f"L3_nav_tab_{i}", ea_font=heading_ea, latin_font=lat_f,
        )

    add_line(slide, 0.0, th, 13.333, th, color_hex=tok["rule"], width_pt=0.75)
    _add_tri_right(slide, 0.52, 0.73, w=0.10, h=0.13, color_hex=tok["navy"], name="L2_hdr_chev")
    add_line(slide, 0.48, 1.03, 12.85, 1.03, color_hex=tok["rule"], width_pt=0.8, dashed=True)
    _add_crest_group(slide, 12.64, 0.73, 0.21, tok["navy"], alpha_pct=30, name="L2_hdr_crest")

    clean_title = (spec.title or "").strip()
    if "|" in clean_title or "｜" in clean_title:
        hdr_txt = clean_title.replace("｜", " | ")
    else:
        hdr_txt = f"{active_idx + 1:02d} | {clean_title}"
    add_box_text(slide, 0.70, 0.50, 11.40, 0.44, hdr_txt, size_pt=13.5, bold=True, color_hex=tok["navy"], anchor=MSO_ANCHOR.MIDDLE, name="L3_title", ea_font=heading_ea, latin_font=lat_f)
    add_box_text(slide, 11.75, 7.16, 1.12, 0.22, f"{spec.slide_no:02d} / {max(1, total_slides):02d}", size_pt=8.5, bold=True, color_hex=tok["muted"], align=PP_ALIGN.RIGHT, name="L3_footer_pg", ea_font=ea_f, latin_font=mono_f)
    return 1.12


# ---------------------------------------------------------------------------
# All 13 `fg_*` Series C Content Layouts
# ---------------------------------------------------------------------------

def _populate_sc_three_line_table(table, td: TableData, tok: Dict[str, str], *, ea_f: str, heading_ea: str, mono_f: str) -> None:
    apply_three_line_table_borders(table, line_hex=tok["navy"])
    n_cols = len(td.headers)
    best_set = detect_best_cell_indices(td.headers, td.rows, td.best_mode) if td.highlight_best else set()

    for c_i, hdr in enumerate(td.headers):
        cell = table.cell(0, c_i)
        cell.fill.solid()
        cell.fill.fore_color.rgb = _rgb(tok["mist"])
        cell.margin_left = Inches(0.10)
        cell.margin_right = Inches(0.10)
        cell.margin_top = Inches(0.05)
        cell.margin_bottom = Inches(0.05)
        align = PP_ALIGN.LEFT if c_i == 0 else PP_ALIGN.CENTER
        populate_paragraph(cell.text_frame.paragraphs[0], str(hdr or ""), size_pt=11.0, bold=True, color_hex=tok["navy"], align=align, ea_font=heading_ea, latin_font=mono_f)

    for r_i, row in enumerate(td.rows):
        for c_i in range(n_cols):
            val = str(row[c_i] if c_i < len(row) else "")
            cell = table.cell(r_i + 1, c_i)
            if r_i % 2 == 1:
                cell.fill.solid()
                cell.fill.fore_color.rgb = _rgb("#F9FBFD")
            else:
                cell.fill.background()
            cell.margin_left = Inches(0.10)
            cell.margin_right = Inches(0.10)
            cell.margin_top = Inches(0.04)
            cell.margin_bottom = Inches(0.04)
            is_b = (r_i, c_i) in best_set
            align = PP_ALIGN.LEFT if c_i == 0 else PP_ALIGN.CENTER
            populate_paragraph(cell.text_frame.paragraphs[0], val, size_pt=10.5, bold=is_b, color_hex=tok["navy"] if is_b else tok["ink"], align=align, ea_font=ea_f, latin_font=mono_f)


def build_series_c_content_slide(
    slide,
    spec: SlideSpec,
    deck: DeckSpec,
    pal: ScientificPalette,
    total_slides: int,
) -> bool:
    lid = spec.layout_id
    tok = series_c_tokens(pal)
    ea_f, heading_ea, lat_f, mono_f = flagship_fonts(deck, "journal_spine")
    dd = dd_dict(spec)
    assets = list(spec.figure_spec.assets) if spec.figure_spec else []
    insights = ins_items(spec, 4)
    kpis = kpi_items(spec, 4)

    add_series_c_header(slide, spec, deck, pal, total_slides)

    # 1) fg_spine_research_roadmap (#04)
    if lid == LayoutId.fg_spine_research_roadmap:
        if len(assets) >= 2:
            _add_engine_frame_pptx(slide, 0.56, 1.24, 4.84, 3.04, assets[0].png_path, assets[0].label or "OriginPro 流行病学与靶点关联图", tok, idx=0, ea_f=ea_f, lat_f=lat_f)
            _add_engine_frame_pptx(slide, 0.56, 4.44, 4.84, 2.48, assets[1].png_path, assets[1].label or "ChemDraw ACS-1996 分子结构", tok, idx=1, ea_f=ea_f, lat_f=lat_f)
        elif len(assets) == 1:
            _add_engine_frame_pptx(slide, 0.56, 1.24, 4.84, 5.68, assets[0].png_path, assets[0].label or "定量文献综述与分子基线图", tok, idx=0, ea_f=ea_f, lat_f=lat_f)
        else:
            _add_engine_frame_pptx(slide, 0.56, 1.24, 4.84, 5.68, None, "定量文献综述与分子基线图", tok, idx=0, ea_f=ea_f, lat_f=lat_f)

        for idx, (hd, bd, _) in enumerate(insights[:3]):
            ry = 1.24 + idx * 1.94
            add_rounded_box(slide, 5.72, ry, 7.06, 1.72, fill_hex=tok["mist"], border_hex=None, radius=0.05, name=f"L2_fg_rm_c_{idx}")
            add_rect(slide, 5.72, ry, 0.08, 1.72, fill_hex=tok["navy"], border_hex=None, border_pt=0.0, name=f"L2_fg_rm_b_{idx}")
            _add_micro_dots(slide, 12.60, ry + 1.56, tok["navy"], prefix=f"L2_fg_rm_d_{idx}")
            add_box_text(slide, 6.00, ry + 0.18, 0.56, 0.42, f"0{idx + 1}", size_pt=18.0, bold=True, color_hex=tok["navy"], name=f"L3_fg_rm_n_{idx}", ea_font=ea_f, latin_font=mono_f)
            _add_sc_head_body(
                slide, 6.62, ry + 0.22, 5.90, 1.32,
                heading=hd[:22], body=_clean_prose(bd)[:96], head_pt=12.0, body_pt=10.0,
                head_color=tok["navy"], body_color=tok["body"],
                head_font=heading_ea, body_font=ea_f, latin_font=lat_f, space_after_pt=4.0, name=f"L3_fg_rm_t_{idx}",
            )
        return True

    # 2) fg_academic_venn_wings (#05)
    if lid == LayoutId.fg_academic_venn_wings:
        raw_l = list(dd.get("left_points") or dd.get("left_rows") or ["靶点选择性窗口重构", "共晶结构口袋耦合", "口服代谢稳定性优化"])[:3]
        raw_r = list(dd.get("right_points") or dd.get("right_rows") or ["微摩尔级到纳摩尔级跃迁", "细胞内表观组学响应", "在体肿瘤模型滞留验证"])[:3]
        left_rows = [_extract_row_text(x) for x in raw_l]
        right_rows = [_extract_row_text(x) for x in raw_r]
        left_t = str(dd.get("left_title") or "理性分子设计").replace("\n", "")
        right_t = str(dd.get("right_title") or "体内外活性验证").replace("\n", "")
        vl = str(dd.get("venn_left") or "药物化学\n结构改造")
        vr = str(dd.get("venn_right") or "表观药理\n机制解析")

        _add_fg_marker(slide, lid, 6.667, 1.24, tok["navy"])
        add_rounded_box(slide, 0.48, 1.24, 3.22, 5.66, fill_hex=tok["mist"], border_hex=None, radius=0.06, name="L2_fg_vn_l")
        add_rounded_box(slide, 9.63, 1.24, 3.22, 5.66, fill_hex=tok["mist"], border_hex=None, radius=0.06, name="L2_fg_vn_r")
        _add_micro_dots(slide, 3.54, 6.72, tok["navy"], prefix="L2_fg_vn_dl")
        _add_micro_dots(slide, 12.68, 6.72, tok["navy"], prefix="L2_fg_vn_dr")

        _add_circle(slide, 5.32, 3.86, 1.46, fill_hex=tok["navy"], border_hex=tok["white"], border_pt=1.5, alpha_pct=84, name="L2_fg_vn_c1")
        _add_circle(slide, 7.98, 3.86, 1.46, fill_hex=tok["steel"], border_hex=tok["white"], border_pt=1.5, alpha_pct=78, name="L2_fg_vn_c2")
        for x1, y1, x2, y2 in ((3.70, 2.86, 4.18, 2.86), (3.70, 4.86, 4.18, 4.86), (9.12, 2.86, 9.63, 2.86), (9.12, 4.86, 9.63, 4.86)):
            add_line(slide, x1, y1, x2, y2, color_hex=tok["steel"], width_pt=0.9, dashed=True)

        add_box_text(slide, 0.72, 1.48, 2.74, 0.36, left_t, size_pt=13.5, bold=True, color_hex=tok["navy"], name="L3_fg_vn_lh", ea_font=heading_ea, latin_font=lat_f)
        add_box_text(slide, 9.87, 1.48, 2.74, 0.36, right_t, size_pt=13.5, bold=True, color_hex=tok["navy"], align=PP_ALIGN.RIGHT, name="L3_fg_vn_rh", ea_font=heading_ea, latin_font=lat_f)
        for idx in range(3):
            ry = 2.10 + idx * 1.48
            _add_sc_head_body(
                slide, 0.72, ry, 2.74, 1.24,
                heading=f"0{idx + 1}", body=str(left_rows[idx])[:48], head_pt=11.0, body_pt=10.0,
                head_color=tok["steel"], body_color=tok["body"], head_font=ea_f, body_font=ea_f, latin_font=lat_f, space_after_pt=2.5, name=f"L3_fg_vn_li_{idx}",
            )
            _add_sc_head_body(
                slide, 9.87, ry, 2.74, 1.24,
                heading=f"0{idx + 1}", body=str(right_rows[idx])[:48], head_pt=11.0, body_pt=10.0,
                head_color=tok["steel"], body_color=tok["body"], head_font=ea_f, body_font=ea_f, latin_font=lat_f, align=PP_ALIGN.RIGHT, space_after_pt=2.5, name=f"L3_fg_vn_ri_{idx}",
            )
        add_box_text(slide, 4.12, 3.42, 1.72, 0.88, vl, size_pt=12.5, bold=True, color_hex=tok["white"], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_fg_vn_vl", ea_font=heading_ea, latin_font=lat_f)
        add_box_text(slide, 6.08, 3.52, 1.14, 0.72, "协同\n交集", size_pt=10.5, bold=True, color_hex=tok["white"], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_fg_vn_mid", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 7.46, 3.42, 1.72, 0.88, vr, size_pt=12.5, bold=True, color_hex=tok["white"], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_fg_vn_vr", ea_font=heading_ea, latin_font=lat_f)
        return True

    # 3) fg_radial_6method_hub (#06)
    if lid == LayoutId.fg_radial_6method_hub:
        methods = list(dd.get("methods") or [
            ("理性构效设计", "引入疏水氟代修饰，锁定锌结合极性与跨膜渗透平衡"),
            ("催化偶联合成", "高产率微通道缩合路径构建 18 个结构衍生体"),
            ("荧光酶活筛选", "建立连续动态微孔板酶学检测定量亚型选择性"),
            ("热力学与质谱", "ITC 热力学滴定与 LC-HRMS 解析慢解离动力学"),
            ("细胞表型验证", "Western blot 与 qPCR 监测组蛋白乙酰化时间梯度"),
            ("药代动物评价", "口服与静脉双通路 PK 与异种移植药效模型评估"),
        ])[:6]
        hub_lbl = str(dd.get("hub_label") or "研究方法")
        cx, cy = 6.667, 4.02
        ring_r, hub_r = 2.02, 0.74
        angles = [-142, -180, 142, -38, 0, 38]
        card_pos = [(0.54, 1.48), (0.54, 3.30), (0.54, 5.12), (9.16, 1.48), (9.16, 3.30), (9.16, 5.12)]
        cw, ch = 3.63, 1.50

        _add_fg_marker(slide, lid, cx, cy, tok["navy"])
        _add_circle(slide, cx, cy, ring_r, fill_hex=None, border_hex=tok["rule"], border_pt=1.2, name="L2_fg_rad_ring")
        _add_circle(slide, cx, cy, hub_r, fill_hex=tok["navy"], border_hex=None, name="L2_fg_rad_hub")
        add_box_text(slide, cx - 0.68, cy - 0.36, 1.36, 0.72, hub_lbl, size_pt=13.5, bold=True, color_hex=tok["white"], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_fg_rad_hub", ea_font=heading_ea, latin_font=lat_f)

        for i in range(6):
            hd, bd = methods[i] if isinstance(methods[i], (tuple, list)) else (str(methods[i]), "")
            ang = math.radians(angles[i])
            nx, ny = cx + ring_r * math.cos(ang), cy + ring_r * math.sin(ang)
            bx, by = card_pos[i]
            is_right = i >= 3
            add_line(slide, nx, ny, bx if is_right else bx + cw, by + ch * 0.5, color_hex=tok["ice_mid"], width_pt=0.9, dashed=True)
            _add_circle(slide, nx, ny, 0.34, fill_hex=tok["white"], border_hex=tok["navy"], border_pt=1.4, name=f"L2_fg_rad_nd_{i}")
            add_box_text(slide, nx - 0.32, ny - 0.24, 0.64, 0.48, f"0{i + 1}", size_pt=10.5, bold=True, color_hex=tok["navy"], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_fg_rad_nd_{i}", ea_font=ea_f, latin_font=mono_f)
            add_rounded_box(slide, bx, by, cw, ch, fill_hex=tok["mist"], border_hex=None, radius=0.05, name=f"L2_fg_rad_c_{i}")
            _add_micro_dots(slide, bx + cw - 0.14, by + ch - 0.12, tok["navy"], prefix=f"L2_fg_rad_d_{i}")
            _add_sc_head_body(
                slide, bx + 0.22, by + 0.18, cw - 0.44, ch - 0.32,
                heading=str(hd)[:16], body=str(bd)[:58], head_pt=12.0, body_pt=9.5,
                head_color=tok["navy"], body_color=tok["body"], head_font=heading_ea, body_font=ea_f, latin_font=lat_f, space_after_pt=3.0, name=f"L3_fg_rad_t_{i}",
            )
        return True

    # 4) fg_swimlane_6stage_exp (#08)
    if lid == LayoutId.fg_swimlane_6stage_exp:
        lanes = list(dd.get("stages") or dd.get("lanes") or [
            ("理论构建", ["靶标口袋分子解析", "氢键网络构效分析", "先导骨架跃迁确定"]),
            ("化学合成", ["多步偶联缩合反应", "柱层析纯化衍生库", "NMR/HRMS 结构表征"]),
            ("体外酶学", ["亚型选择性 IC50", "热力学滴定曲线", "质谱慢解离追踪"]),
            ("细胞机制", ["组蛋白乙酰化检测", "转录组通路差异分析", "抗增殖量效曲线"]),
            ("体内评价", ["药代参数半衰期", "小鼠移植瘤药效学", "脏器毒性与耐受性"]),
            ("机制闭环", ["共晶复合物建模", "构效关系回归优化", "候选药物综合评估"]),
        ])[:6]
        milestones = list(dd.get("milestones") or [])[:3]
        ramp = [
            ("#DCE8F7", "#C6DCF3", tok["navy_deep"]),
            ("#B8D0EE", "#9EC0E6", tok["navy_deep"]),
            ("#87B0DC", "#6B98CC", tok["white"]),
            ("#5589C2", "#3E73AE", tok["white"]),
            ("#2C5E9B", "#1F497F", tok["white"]),
            ("#15325B", "#0E2242", tok["white"]),
        ]
        col_w, gap, x_start = 1.92, 0.13, 0.58
        box_top = 1.84
        box_h = 4.44 if milestones else 4.98
        _add_fg_marker(slide, lid, 0.58, 1.24, tok["navy"])
        for i in range(6):
            lane = lanes[i]
            st_lbl = str(lane[0])[:12]
            steps = list(lane[1])[:4]
            deliv = str(lane[3])[:18] if len(lane) > 3 else ""
            cx = x_start + i * (col_w + gap)
            c1, c2, h_txt_col = ramp[i]
            _add_grad_rect(slide, cx, 1.24, col_w, 0.48, c1, c2, horizontal=True, radius=0.04, name=f"L2_fg_sw_h_{i}")
            add_box_text(slide, cx + 0.06, 1.24, col_w - 0.12, 0.48, st_lbl, size_pt=10.6, bold=True, color_hex=h_txt_col, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_fg_sw_h_{i}", ea_font=heading_ea, latin_font=lat_f)
            _add_dashed_box(slide, cx, box_top, col_w, box_h, fill_hex=tok["white"], border_hex="#8FA6C3", border_pt=0.9, name=f"L2_fg_sw_box_{i}")
            if not deliv:
                _add_micro_dots(slide, cx + col_w - 0.10, box_top + box_h - 0.12, tok["navy"], prefix=f"L2_fg_sw_d_{i}")
            if i < 5:
                _add_tri_right(slide, cx + col_w + gap * 0.5, box_top + box_h * 0.5, color_hex=tok["navy"], name=f"L2_fg_sw_a_{i}")
            n_st = max(1, len(steps))
            deliv_y = box_top + box_h - 0.48
            avail_h = ((deliv_y - 0.12) if deliv else (box_top + box_h - 0.16)) - 2.00
            gap_y = 0.11 if n_st <= 3 else 0.08
            card_h = min(1.38, max(0.74, (avail_h - (n_st - 1) * gap_y) / n_st))
            step_gap = card_h + gap_y
            for si, st_txt in enumerate(steps):
                sy = 2.00 + si * step_gap
                add_rounded_box(slide, cx + 0.12, sy, col_w - 0.24, card_h, fill_hex=tok["mist"], border_hex=None, radius=0.04, name=f"L2_fg_sw_c_{i}_{si}")
                _add_sc_head_body(
                    slide, cx + 0.20, sy + 0.07, col_w - 0.40, max(0.56, card_h - 0.10),
                    heading=f"STEP {i + 1}.{si + 1}", body=str(st_txt)[:34], head_pt=8.4, body_pt=8.9,
                    head_color=tok["steel"], body_color=tok["ink"], head_font=ea_f, body_font=ea_f, latin_font=mono_f, space_after_pt=1.5, line_spacing=1.22, name=f"L3_fg_sw_t_{i}_{si}",
                )
            if deliv:
                add_rounded_box(slide, cx + 0.12, deliv_y, col_w - 0.24, 0.36, fill_hex=tok["ice_light"], border_hex=tok["rule"], border_pt=0.6, radius=0.04, name=f"L2_fg_sw_deliv_bg_{i}")
                add_box_text(slide, cx + 0.16, deliv_y + 0.02, col_w - 0.32, 0.32, deliv, size_pt=8.2, bold=True, color_hex=tok["navy"], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_badge_sw_deliv_{i}", ea_font=ea_f, latin_font=mono_f)
        if milestones:
            pw = (12.17 - 0.18 * (len(milestones) - 1)) / len(milestones)
            for mi, m_item in enumerate(milestones):
                mk, mv = (str(m_item[0]), str(m_item[1])) if isinstance(m_item, (list, tuple)) and len(m_item) >= 2 else (f"里程碑 {mi + 1}", str(m_item))
                mx = 0.58 + mi * (pw + 0.18)
                add_rounded_box(slide, mx, 6.42, pw, 0.42, fill_hex=tok["ice_light"], border_hex=tok["rule"], border_pt=0.7, radius=0.04, name=f"L2_fg_sw_ms_bg_{mi}")
                add_rect(slide, mx, 6.42, 0.07, 0.42, fill_hex=tok["navy"], border_hex=None, border_pt=0.0, name=f"L2_fg_sw_ms_bar_{mi}")
                add_box_text(slide, mx + 0.16, 6.43, pw - 0.26, 0.40, f"{mk}：{mv}"[:36], size_pt=9.2, bold=True, color_hex=tok["navy_deep"], align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_pill_sw_ms_{mi}", ea_font=ea_f, latin_font=lat_f)
        return True

    # 5) fg_dual_branch_tree (#09)
    if lid == LayoutId.fg_dual_branch_tree:
        branches = list(dd.get("branches") or [
            {"root": "结构设计及合成轴", "subs": [("骨架跃迁设计", "精准修饰末端氟取代提升细胞穿透力"), ("衍生物高通量合成", "完成 18 个全新分子的纯化与结构鉴定")], "summary": "形成结构多样性先导库"},
            {"root": "体外药效与成药性轴", "subs": [("亚型选择性验证", "酶学筛选锁定亚纳摩尔高选择性探针"), ("血浆稳定性评估", "口服吸收与肝微粒体半衰期达标评估")], "summary": "确立候选化合物临床前潜力"},
        ])[:2]
        top_banner = str(dd.get("tree_banner") or spec.takeaway or "研究内容一：以构效关系解析与分子精准合成为基础的先导物发现")
        _add_fg_marker(slide, lid, 6.667, 1.22, tok["navy"])
        _add_grad_rect(slide, 0.56, 1.22, 12.21, 0.66, tok["navy"], tok["navy_deep"], horizontal=True, radius=0.05, name="L2_fg_tr_top")
        add_box_text(slide, 0.78, 1.24, 11.77, 0.62, top_banner[:66], size_pt=12.5, bold=True, color_hex=tok["white"], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_fg_tr_top", ea_font=heading_ea, latin_font=lat_f)
        for x1, y1, x2, y2 in ((6.667, 1.88, 6.667, 2.14), (3.55, 2.14, 9.78, 2.14), (3.55, 2.14, 3.55, 2.34), (9.78, 2.14, 9.78, 2.34)):
            add_line(slide, x1, y1, x2, y2, color_hex=tok["navy"], width_pt=1.2)

        for b_i, br in enumerate(branches):
            bx = 0.56 if b_i == 0 else 6.80
            bw = 5.97
            add_rounded_box(slide, bx, 2.34, bw, 0.52, fill_hex=tok["ice_light"], border_hex=None, radius=0.05, name=f"L2_fg_tr_bh_{b_i}")
            add_box_text(slide, bx + 0.16, 2.34, bw - 0.32, 0.52, str(br.get("root", ""))[:26], size_pt=12.0, bold=True, color_hex=tok["navy"], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_fg_tr_bh_{b_i}", ea_font=heading_ea, latin_font=lat_f)
            add_line(slide, bx + bw * 0.5, 2.86, bx + bw * 0.5, 3.04, color_hex=tok["steel"], width_pt=1.0)
            add_line(slide, bx + 1.44, 3.04, bx + bw - 1.44, 3.04, color_hex=tok["steel"], width_pt=1.0)
            for s_i, (sh, sb) in enumerate(list(br.get("cols") or br.get("subs") or [])[:2]):
                sx = bx + s_i * 3.06
                sb_txt = "\n".join(f"• {x}" for x in sb) if isinstance(sb, (list, tuple)) else _clean_prose(str(sb))
                add_rounded_box(slide, sx, 3.16, 2.91, 2.48, fill_hex=tok["mist"], border_hex=tok["rule"], border_pt=0.7, radius=0.05, name=f"L2_fg_tr_sc_{b_i}_{s_i}")
                add_rect(slide, sx, 3.16, 2.91, 0.06, fill_hex=tok["navy"], border_hex=None, border_pt=0.0, name=f"L2_fg_tr_st_{b_i}_{s_i}")
                _add_micro_dots(slide, sx + 2.75, 5.50, tok["navy"], prefix=f"L2_fg_tr_sd_{b_i}_{s_i}")
                _add_sc_head_body(
                    slide, sx + 0.18, 3.36, 2.55, 2.02,
                    heading=str(sh)[:16], body=sb_txt[:80], head_pt=11.5, body_pt=9.8,
                    head_color=tok["navy"], body_color=tok["body"], head_font=heading_ea, body_font=ea_f, latin_font=lat_f, space_after_pt=4.0, name=f"L3_fg_tr_st_{b_i}_{s_i}",
                )
            add_rounded_box(slide, bx, 5.84, bw, 0.96, fill_hex=tok["white"], border_hex=tok["steel"], border_pt=0.9, radius=0.05, name=f"L2_fg_tr_sum_{b_i}")
            add_box_text(slide, bx + 0.24, 5.96, bw - 0.48, 0.72, f"阶段里程碑：{str(br.get('summary', ''))[:52]}", size_pt=10.5, bold=True, color_hex=tok["navy"], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_fg_tr_sum_{b_i}", ea_font=ea_f, latin_font=lat_f)
        return True

    # 6) fg_semicircle_3sector (#10)
    if lid == LayoutId.fg_semicircle_3sector:
        if len(assets) >= 2:
            _add_engine_frame_pptx(slide, 0.56, 1.24, 4.92, 2.68, assets[0].png_path, assets[0].label or "ChemDraw ACS-1996 2D 分子结构", tok, idx=0, ea_f=ea_f, lat_f=lat_f)
            _add_engine_frame_pptx(slide, 0.56, 4.08, 4.92, 2.86, assets[1].png_path, assets[1].label or "Studio PBR 3D 构象视角", tok, idx=1, ea_f=ea_f, lat_f=lat_f)
        elif len(assets) == 1:
            _add_engine_frame_pptx(slide, 0.56, 1.24, 4.92, 5.70, assets[0].png_path, assets[0].label or "ChemDraw / 3D 分子结构图", tok, idx=0, ea_f=ea_f, lat_f=lat_f)
        else:
            _add_engine_frame_pptx(slide, 0.56, 1.24, 4.92, 5.70, None, "ChemDraw / 3D 分子结构图", tok, idx=0, ea_f=ea_f, lat_f=lat_f)

        for idx, (hd, bd, _) in enumerate(insights[:3]):
            ry = 1.24 + idx * 1.94
            add_rounded_box(slide, 5.82, ry, 6.96, 1.74, fill_hex=tok["mist"], border_hex=None, radius=0.05, name=f"L2_fg_sc_c_{idx}")
            _add_circle(slide, 6.48, ry + 0.87, 0.32, fill_hex=tok["navy"] if idx != 1 else tok["steel"], border_hex=None, name=f"L2_fg_sc_d_{idx}")
            _add_micro_dots(slide, 12.60, ry + 1.58, tok["navy"], prefix=f"L2_fg_sc_m_{idx}")
            add_box_text(slide, 6.16, ry + 0.55, 0.64, 0.64, f"0{idx + 1}", size_pt=13.0, bold=True, color_hex=tok["white"], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_fg_sc_n_{idx}", ea_font=ea_f, latin_font=mono_f)
            _add_sc_head_body(
                slide, 7.06, ry + 0.24, 5.45, 1.32,
                heading=hd[:20], body=_clean_prose(bd)[:92], head_pt=12.0, body_pt=10.0,
                head_color=tok["navy"], body_color=tok["body"], head_font=heading_ea, body_font=ea_f, latin_font=lat_f, space_after_pt=4.0, name=f"L3_fg_sc_t_{idx}",
            )
        return True

    # 7) fg_spine_multi_panel_data (#12)
    if lid == LayoutId.fg_spine_multi_panel_data:
        a2d, a3d, aplt = _bucket_multi_panel_assets(assets)
        if a2d and a3d and aplt:
            _add_engine_frame_pptx(slide, 0.56, 1.22, 5.82, 2.52, a2d.png_path, a2d.label or "ChemDraw ACS-1996 化学结构式", tok, idx=0, ea_f=ea_f, lat_f=lat_f)
            _add_engine_frame_pptx(slide, 0.56, 3.88, 5.82, 3.04, a3d.png_path, a3d.label or "Studio PBR 3D 最优能量构象", tok, idx=1, ea_f=ea_f, lat_f=lat_f)
            _add_engine_frame_pptx(slide, 6.62, 1.22, 6.16, 4.02, aplt.png_path, aplt.label or "OriginPro 600 DPI 酶学选择性直方图", tok, idx=2, ea_f=ea_f, lat_f=lat_f)
        elif aplt or a2d:
            first_a = a2d or aplt
            second_a = aplt if a2d else a3d
            _add_engine_frame_pptx(slide, 0.56, 1.22, 5.82, 5.70, first_a.png_path if first_a else None, (first_a.label if first_a else None) or "分子结构与构象图", tok, idx=0, ea_f=ea_f, lat_f=lat_f)
            _add_engine_frame_pptx(slide, 6.62, 1.22, 6.16, 4.02, second_a.png_path if second_a else None, (second_a.label if second_a else None) or "OriginPro 定量柱状图", tok, idx=1, ea_f=ea_f, lat_f=lat_f)
        else:
            _add_engine_frame_pptx(slide, 0.56, 1.22, 5.82, 5.70, None, "实验定量数据图", tok, idx=0, ea_f=ea_f, lat_f=lat_f)

        add_rounded_box(slide, 6.62, 5.38, 6.16, 1.54, fill_hex=tok["mist"], border_hex=None, radius=0.05, name="L2_fg_mp_sum")
        add_rect(slide, 6.62, 5.38, 0.08, 1.54, fill_hex=tok["navy"], border_hex=None, border_pt=0.0, name="L2_fg_mp_sb")
        _add_micro_dots(slide, 12.60, 6.76, tok["navy"], prefix="L2_fg_mp_sd")
        k0_v, k0_l = kpis[0] if kpis else ("18.4 nM", "HDAC3 IC50")
        k1_v, k1_l = kpis[1] if len(kpis) > 1 else ("42.8 ×", "选择性提升")
        raw_sum = _clean_prose(insights[0][1]) if insights else "结构修饰后分子在酶学和细胞层面均展现显著选择性优势。"
        sum_parts = [p.strip() for p in raw_sum.split("；") if p.strip()]
        sum_txt = "；".join(sum_parts[:2]) if len("；".join(sum_parts[:2])) <= 96 else raw_sum[:96]
        _add_sc_head_body(
            slide, 6.90, 5.52, 5.65, 1.24,
            heading=f"核心量化发现：{k0_l} ({k0_v})  ·  {k1_l} ({k1_v})", body=sum_txt,
            head_pt=11.5, body_pt=9.8, head_color=tok["navy"], body_color=tok["body"],
            head_font=heading_ea, body_font=ea_f, latin_font=lat_f, space_after_pt=4.0, name="L3_fg_mp_sum",
        )
        return True

    # 8) fg_dual_result_compare (#13)
    if lid == LayoutId.fg_dual_result_compare:
        p0 = assets[0].png_path if assets else None
        c0 = assets[0].label if assets else "OriginPro 600 DPI 蛋白质组学火山图"
        _add_engine_frame_pptx(slide, 0.56, 1.24, 6.64, 5.66, p0, c0, tok, idx=0, ea_f=ea_f, lat_f=lat_f)
        for idx, (hd, bd, _) in enumerate(insights[:3]):
            ry = 1.24 + idx * 1.94
            add_rounded_box(slide, 7.48, ry, 5.30, 1.74, fill_hex=tok["mist"], border_hex=None, radius=0.05, name=f"L2_fg_drc_c_{idx}")
            add_rect(slide, 7.48, ry, 0.08, 1.74, fill_hex=tok["navy"] if idx == 0 else tok["steel"], border_hex=None, border_pt=0.0, name=f"L2_fg_drc_b_{idx}")
            _add_micro_dots(slide, 12.60, ry + 1.58, tok["navy"], prefix=f"L2_fg_drc_d_{idx}")
            _add_sc_head_body(
                slide, 7.76, ry + 0.22, 4.82, 1.32,
                heading=f"0{idx + 1} · {hd[:18]}", body=bd[:82], head_pt=12.0, body_pt=10.0,
                head_color=tok["navy"], body_color=tok["body"], head_font=heading_ea, body_font=ea_f, latin_font=lat_f, space_after_pt=4.0, name=f"L3_fg_drc_t_{idx}",
            )
        return True

    # 9) fg_mechanism_4step_strip (#14)
    if lid == LayoutId.fg_mechanism_4step_strip:
        chain = list(dd.get("chain") or ["受体招募", "构象锁定", "乙酰化激活", "增殖阻滞"])[:4]
        cw, gap = 2.84, 0.28
        for idx, st in enumerate(chain):
            cx = 0.56 + idx * (cw + gap)
            c1, c2 = (tok["navy"], tok["navy_deep"]) if idx == 3 else (tok["mist"], tok["mist_alt"])
            _add_grad_rect(slide, cx, 1.22, cw, 0.64, c1, c2, horizontal=True, radius=0.05, name=f"L2_fg_m4_s_{idx}")
            if idx < 3:
                _add_tri_right(slide, cx + cw + gap * 0.5, 1.54, color_hex=tok["navy"], name=f"L2_fg_m4_a_{idx}")
            add_box_text(slide, cx + 0.10, 1.24, cw - 0.20, 0.60, f"STEP 0{idx + 1} · {str(st)[:10]}", size_pt=10.5, bold=True, color_hex=tok["white"] if idx == 3 else tok["navy"], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_fg_m4_s_{idx}", ea_font=heading_ea, latin_font=lat_f)

        p0 = assets[0].png_path if assets else None
        c0 = assets[0].label if assets else "OriginPro 600 DPI 体内外配对增益对照图"
        _add_engine_frame_pptx(slide, 0.56, 2.04, 6.24, 4.88, p0, c0, tok, idx=0, ea_f=ea_f, lat_f=lat_f)

        for idx, (hd, bd, _) in enumerate(insights[:4]):
            ry = 2.04 + idx * 1.24
            add_rounded_box(slide, 7.04, ry, 5.74, 1.12, fill_hex=tok["mist"], border_hex=None, radius=0.05, name=f"L2_fg_m4_r_{idx}")
            _add_micro_dots(slide, 12.60, ry + 0.98, tok["navy"], prefix=f"L2_fg_m4_d_{idx}")
            _add_sc_head_body(
                slide, 7.26, ry + 0.14, 5.30, 0.88,
                heading=f"0{idx + 1} · {hd[:18]}", body=bd[:64], head_pt=11.0, body_pt=9.5,
                head_color=tok["navy"], body_color=tok["body"], head_font=heading_ea, body_font=ea_f, latin_font=lat_f, space_after_pt=2.5, name=f"L3_fg_m4_r_{idx}",
            )
        return True

    # 10) fg_spine_three_line_table (#15)
    if lid == LayoutId.fg_spine_three_line_table:
        td = spec.table_data
        if not (td and td.headers):
            td = TableData(
                headers=["化合物编号", "靶标 IC50 (nM)", "选择性比 (S/O)", "代谢稳定性 t1/2"],
                rows=[
                    ["SAHA (对照)", "138.0 ± 8.4", "1.4×", "42 min"],
                    ["XS-06", "54.2 ± 4.1", "4.8×", "78 min"],
                    ["XS-14 (优选)", "18.4 ± 1.6*", "12.6×*", "146 min*"],
                    ["XS-17", "29.6 ± 2.8", "8.2×", "112 min"],
                ],
                caption="Table 1  代表性先导化合物酶学活性及微粒体代谢稳定性统计（*p < 0.001 vs 对照）",
                highlight_best=True,
            )
        tx, ty, tw = 0.56, 1.38, 12.21
        n_rows = len(td.rows)
        n_cols = len(td.headers)
        row_h = min(0.76, max(0.54, 2.80 / max(1, n_rows)))
        tbl_h = 0.62 + n_rows * row_h
        t_shp = slide.shapes.add_table(n_rows + 1, n_cols, Inches(tx), Inches(ty), Inches(tw), Inches(tbl_h))
        t_shp.name = "L1_fg_three_line_table"
        _populate_sc_three_line_table(t_shp.table, td, tok, ea_f=ea_f, heading_ea=heading_ea, mono_f=mono_f)
        if td.caption:
            add_box_text(slide, tx, ty + tbl_h + 0.14, tw, 0.34, td.caption, size_pt=9.5, color_hex=tok["muted"], name="L3_fig_cap_tbl", ea_font=ea_f, latin_font=lat_f)

        for idx, (hd, bd, _) in enumerate(insights[:3]):
            bx = 0.56 + idx * 4.16
            by = 5.18
            add_rounded_box(slide, bx, by, 3.88, 1.66, fill_hex=tok["mist"], border_hex=None, radius=0.05, name=f"L2_fg_tbl_i_{idx}")
            _add_micro_dots(slide, bx + 3.72, by + 1.50, tok["navy"], prefix=f"L2_fg_tbl_d_{idx}")
            _add_sc_head_body(
                slide, bx + 0.20, by + 0.18, 3.48, 1.32,
                heading=f"0{idx + 1} · {hd[:14]}", body=bd[:66], head_pt=11.0, body_pt=9.5,
                head_color=tok["navy"], body_color=tok["body"], head_font=heading_ea, body_font=ea_f, latin_font=lat_f, space_after_pt=3.0, name=f"L3_fg_tbl_i_{idx}",
            )
        return True

    # 11) fg_quadrant_cross_4box (#17)
    if lid == LayoutId.fg_quadrant_cross_4box:
        q_pos = [(0.56, 1.28), (6.88, 1.28), (0.56, 4.18), (6.88, 4.18)]
        cw, ch = 5.89, 2.66
        _add_fg_marker(slide, lid, 6.667, 4.06, tok["navy"])
        add_line(slide, 6.667, 1.28, 6.667, 6.84, color_hex=tok["ice_mid"], width_pt=1.0, dashed=True)
        add_line(slide, 0.56, 4.06, 12.77, 4.06, color_hex=tok["ice_mid"], width_pt=1.0, dashed=True)
        for idx, ((qx, qy), (hd, bd, _)) in enumerate(zip(q_pos, insights[:4])):
            add_rounded_box(slide, qx, qy, cw, ch, fill_hex=tok["mist"], border_hex=None, radius=0.06, name=f"L2_fg_qc_{idx}")
            add_rect(slide, qx, qy, cw, 0.08, fill_hex=tok["navy"] if idx in (0, 3) else tok["steel"], border_hex=None, border_pt=0.0, name=f"L2_fg_qt_{idx}")
            _add_micro_dots(slide, qx + cw - 0.16, qy + ch - 0.14, tok["navy"], prefix=f"L2_fg_qd_{idx}")
            add_box_text(slide, qx + 0.26, qy + 0.26, 0.72, 0.48, f"Q{idx + 1}", size_pt=18.0, bold=True, color_hex=tok["navy"], name=f"L3_fg_qn_{idx}", ea_font=ea_f, latin_font=mono_f)
            _add_sc_head_body(
                slide, qx + 1.02, qy + 0.30, cw - 1.32, 2.12,
                heading=hd[:20], body=bd[:96], head_pt=12.5, body_pt=10.0,
                head_color=tok["navy"], body_color=tok["body"], head_font=heading_ea, body_font=ea_f, latin_font=lat_f, space_after_pt=6.0, name=f"L3_fg_qt_{idx}",
            )
        return True

    # 12) fg_z_zigzag_route (#18)
    if lid == LayoutId.fg_z_zigzag_route:
        _add_fg_marker(slide, lid, 6.667, 4.04, tok["navy"])
        for idx, (hd, bd, _) in enumerate(insights[:3]):
            bx = 0.56 + idx * 4.16
            add_rounded_box(slide, bx, 1.26, 3.88, 2.52, fill_hex=tok["mist"], border_hex=None, radius=0.06, name=f"L2_fg_out_{idx}")
            add_rect(slide, bx, 1.26, 3.88, 0.08, fill_hex=tok["navy"] if idx % 2 == 0 else tok["steel"], border_hex=None, border_pt=0.0, name=f"L2_fg_outb_{idx}")
            _add_micro_dots(slide, bx + 3.72, 3.64, tok["navy"], prefix=f"L2_fg_outd_{idx}")
            _add_sc_head_body(
                slide, bx + 0.22, 1.48, 3.44, 2.04,
                heading=f"预期成果 0{idx + 1} · {hd[:12]}", body=bd[:80], head_pt=11.5, body_pt=9.8,
                head_color=tok["navy"], body_color=tok["body"], head_font=heading_ea, body_font=ea_f, latin_font=lat_f, space_after_pt=5.0, name=f"L3_fg_out_{idx}",
            )
        add_line(slide, 0.56, 4.04, 12.77, 4.04, color_hex=tok["rule"], width_pt=0.9, dashed=True)
        raw_bot = list(dd.get("outlook_points") or dd.get("outlook") or [
            ("专利与论文产出", "申报国家发明专利 2 项，发表中科院一区 SCI 论文 2 篇"),
            ("体外体内数据闭环", "完成先导化合物系统性药代与毒理安全窗口验证"),
            ("临床前转化推进", "锁定高选择性候选分子进入制剂成药性深化阶段"),
        ])[:3]
        ol_titles = ["长期验证拓展", "制剂递送协同", "筛选平台沉淀"]
        bot_cols = [
            (item if isinstance(item, (tuple, list)) and len(item) >= 2 else (ol_titles[idx % 3], str(item)))
            for idx, item in enumerate(raw_bot)
        ]
        for idx, (oh, ob) in enumerate(bot_cols):
            bx = 0.56 + idx * 4.16
            _add_grad_rect(slide, bx, 4.26, 3.88, 0.52, tok["navy"], tok["navy_mid"], horizontal=True, radius=0.04, name=f"L2_fg_olh_{idx}")
            add_box_text(slide, bx + 0.16, 4.26, 3.56, 0.52, str(oh)[:18], size_pt=11.5, bold=True, color_hex=tok["white"], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_fg_olh_{idx}", ea_font=heading_ea, latin_font=lat_f)
            add_rounded_box(slide, bx, 4.86, 3.88, 1.98, fill_hex=tok["white"], border_hex=tok["rule"], border_pt=0.8, radius=0.05, name=f"L2_fg_olc_{idx}")
            _add_micro_dots(slide, bx + 3.72, 6.70, tok["navy"], prefix=f"L2_fg_old_{idx}")
            add_box_text(slide, bx + 0.22, 5.06, 3.44, 1.56, str(ob)[:72], size_pt=10.0, color_hex=tok["body"], line_spacing=1.40, anchor=MSO_ANCHOR.TOP, name=f"L3_fg_olb_{idx}", ea_font=ea_f, latin_font=lat_f)
        return True

    # 13) fg_spine_synthesis_card (#19)
    if lid == LayoutId.fg_spine_synthesis_card:
        _add_fg_marker(slide, lid, 0.56, 1.32, tok["navy"])
        for idx, (hd, bd, hl) in enumerate(insights[:3]):
            ry = 1.32 + idx * 1.92
            c1, c2 = (tok["navy"], tok["navy_deep"]) if idx == 0 else ((tok["navy_mid"], tok["navy"]) if idx == 1 else (tok["steel"], tok["navy_mid"]))
            _add_grad_rect(slide, 0.56, ry, 3.12, 1.66, c1, c2, horizontal=True, radius=0.06, name=f"L2_fg_syn_p_{idx}")
            add_rounded_box(slide, 3.92, ry, 8.85, 1.66, fill_hex=tok["mist"], border_hex=None, radius=0.06, name=f"L2_fg_syn_c_{idx}")
            _add_micro_dots(slide, 12.60, ry + 1.50, tok["navy"], prefix=f"L2_fg_syn_d_{idx}")
            _add_sc_head_body(
                slide, 0.72, ry + 0.26, 2.80, 1.16,
                heading=f"INNOVATION 0{idx + 1}", body=hd[:14], head_pt=9.5, body_pt=13.5,
                head_color=tok["ice_light"], body_color=tok["white"],
                head_font=ea_f, body_font=heading_ea, latin_font=mono_f, align=PP_ALIGN.CENTER, space_after_pt=6.0, line_spacing=1.22, name=f"L3_fg_syn_p_{idx}",
            )
            tag_str = f"核心亮点：{_clean_prose(hl)}" if hl else "理论机制与化学空间创新"
            _add_sc_head_body(
                slide, 4.22, ry + 0.22, 8.30, 1.28,
                heading=tag_str[:38], body=_clean_prose(bd)[:110], head_pt=11.0, body_pt=10.0,
                head_color=tok["navy"], body_color=tok["body"],
                head_font=heading_ea, body_font=ea_f, latin_font=lat_f, space_after_pt=4.0, name=f"L3_fg_syn_c_{idx}",
            )
        return True

    return False
