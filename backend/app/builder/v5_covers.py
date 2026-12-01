"""5 Theme-Adaptive Academic PPT Cover, Part-Divider & Closing Builders (v9.0).

Modeled faithfully after the 5 reference academic thesis defense templates while
staying 100% palette-agnostic (driven by active ScientificPalette) and 100% natively
editable in PowerPoint (AutoShapes, Freeforms, XML dual-font TextBoxes >= 14pt).
"""

from __future__ import annotations

import re
from typing import List, Tuple

from lxml import etree
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

from ..disciplines import get_discipline
from ..figure_factory.palettes import ScientificPalette, blend_with_white, darken_hex
from ..schemas.deck_spec import CoverTemplateId, DeckSpec, DesignStyle, SlideSpec, TemplatePackId
from .v5_layouts import (
    _fonts,
    _rgb,
    add_box_text,
    add_line,
    add_rect,
    add_rounded_box,
)

_SCENARIO_LABELS = {
    "defense": "硕士 / 博士研究生开题与学位答辩",
    "midterm": "研究生课题中期进展考核汇报",
    "group_meeting": "课题组前沿文献与实验进展汇报",
    "literature_review": "顶刊文献精读与专题研讨汇报",
}

_PART_WORDS = {
    1: "PART ONE",
    2: "PART TWO",
    3: "PART THREE",
    4: "PART FOUR",
    5: "PART FIVE",
    6: "PART SIX",
}


def _cover_meta_fields(spec: SlideSpec, deck: DeckSpec) -> Tuple[str, str, str, str, str, str]:
    disc = get_discipline(getattr(deck.meta, "discipline", None))
    title = (deck.meta.deck_title or spec.title or "学术研究汇报").strip()
    subtitle = (
        deck.meta.deck_subtitle
        or spec.takeaway
        or "THESIS DEFENSE AND PROPOSAL REPORT PRESENTATION"
    ).strip()
    author = (deck.meta.author or "张明").strip()
    raw_aff = (deck.meta.affiliation or "").strip()
    if not raw_aff or raw_aff in ("School of Pharmaceutical Sciences", "药学院计算与合成实验室"):
        affiliation = disc.default_affiliation
    else:
        affiliation = raw_aff
    advisor = (deck.meta.advisor or "林教授").strip()
    date_str = (deck.meta.date_str or "2026.11").strip()
    return title, subtitle, author, affiliation, advisor, date_str


def _parse_part_number(spec: SlideSpec) -> int:
    m = re.search(r"(\d+)", spec.eyebrow or "")
    if m:
        return max(1, min(6, int(m.group(1))))
    return 1


def _arch_dome_polygon_pts(y_edge: float = 3.62, y_center: float = 4.94, steps: int = 24) -> List[Tuple[float, float]]:
    """Smooth symmetric upper dome dipping smoothly at horizontal center."""
    pts: List[Tuple[float, float]] = [(0.0, 0.0), (13.333, 0.0)]
    for i in range(steps + 1):
        x = 13.333 * (1.0 - i / steps)
        t = (x - 6.6665) / 6.6665
        y = y_edge + (y_center - y_edge) * (1.0 - t * t)
        pts.append((round(x, 4), round(y, 4)))
    return pts


def _arch_dome_rim_pts(y_edge: float = 3.62, y_center: float = 4.94, thickness: float = 0.10, steps: int = 24) -> List[Tuple[float, float]]:
    pts: List[Tuple[float, float]] = []
    for i in range(steps + 1):
        x = 13.333 * (i / steps)
        t = (x - 6.6665) / 6.6665
        y = y_edge + (y_center - y_edge) * (1.0 - t * t)
        pts.append((round(x, 4), round(y, 4)))
    for i in range(steps + 1):
        x = 13.333 * (1.0 - i / steps)
        t = (x - 6.6665) / 6.6665
        y = y_edge + thickness + (y_center - y_edge) * (1.0 - t * t)
        pts.append((round(x, 4), round(y, 4)))
    return pts


def _cusp_footer_top_y(x: float, y_edge: float = 5.06, y_cusp: float = 5.92) -> float:
    """Symmetric double-arch pointed cusp top profile matching PDF #4 divider."""
    t = abs(x - 6.6665) / 6.6665
    # concave upward curves meeting at a sharp center point y_cusp
    ease = 1.0 - (t ** 0.72)
    return y_edge + (y_cusp - y_edge) * ease


def _cusp_footer_polygon_pts(y_edge: float = 5.06, y_cusp: float = 5.92, steps: int = 24) -> List[Tuple[float, float]]:
    pts: List[Tuple[float, float]] = []
    for i in range(steps + 1):
        x = 13.333 * (i / steps)
        pts.append((round(x, 4), round(_cusp_footer_top_y(x, y_edge, y_cusp), 4)))
    pts.append((13.333, 7.50))
    pts.append((0.0, 7.50))
    return pts


def _cusp_footer_rim_pts(y_edge: float = 5.06, y_cusp: float = 5.92, lift: float = 0.08, steps: int = 24) -> List[Tuple[float, float]]:
    pts: List[Tuple[float, float]] = []
    for i in range(steps + 1):
        x = 13.333 * (i / steps)
        pts.append((round(x, 4), round(_cusp_footer_top_y(x, y_edge - lift, y_cusp - lift), 4)))
    for i in range(steps + 1):
        x = 13.333 * (1.0 - i / steps)
        pts.append((round(x, 4), round(_cusp_footer_top_y(x, y_edge, y_cusp), 4)))
    return pts


def _add_vector_crest(
    slide,
    cx_in: float,
    cy_in: float,
    size_in: float,
    stroke_hex: str,
    fill_hex: str | None = None,
    ea_f: str = "微软雅黑",
    lat_f: str = "Arial",
    monogram: str = "Rx",
    name_prefix: str = "L2_cov_crest",
) -> None:
    """Crisp circular + inner double-ring academic crest monogram."""
    r = size_in * 0.5
    outer = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(cx_in - r), Inches(cy_in - r), Inches(size_in), Inches(size_in))
    if fill_hex:
        outer.fill.solid()
        outer.fill.fore_color.rgb = _rgb(fill_hex)
    else:
        outer.fill.background()
    outer.line.color.rgb = _rgb(stroke_hex)
    outer.line.width = Pt(1.8)
    outer.name = f"{name_prefix}_outer"

    inner_s = size_in * 0.72
    ir = inner_s * 0.5
    hx = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(cx_in - ir), Inches(cy_in - ir), Inches(inner_s), Inches(inner_s))
    hx.fill.background()
    hx.line.color.rgb = _rgb(stroke_hex)
    hx.line.width = Pt(1.0)
    hx.name = f"{name_prefix}_inner"

    mono_scale = 17.0 if len(monogram) >= 3 else 20.0
    add_box_text(
        slide,
        cx_in - r,
        cy_in - r,
        size_in,
        size_in,
        monogram,
        size_pt=max(9.2, size_in * mono_scale),
        bold=True,
        color_hex=stroke_hex,
        align=PP_ALIGN.CENTER,
        anchor=MSO_ANCHOR.MIDDLE,
        line_spacing=1.0,
        name="L3_nav_crest",
        ea_font=ea_f,
        latin_font=lat_f,
    )


def _add_freeform_polygon(slide, pts: List[Tuple[float, float]], fill_hex: str, border_hex: str | None, name: str) -> None:
    builder = slide.shapes.build_freeform(Inches(pts[0][0]), Inches(pts[0][1]))
    builder.add_line_segments([(Inches(x), Inches(y)) for x, y in pts[1:]], close=True)
    shp = builder.convert_to_shape()
    shp.fill.solid()
    shp.fill.fore_color.rgb = _rgb(fill_hex)
    if border_hex:
        shp.line.color.rgb = _rgb(border_hex)
        shp.line.width = Pt(1.0)
    else:
        shp.line.fill.background()
    shp.name = name


# ---------------------------------------------------------------------------
# 5 Covers (Matching the 5 Academic Defense Reference Suites)
# ---------------------------------------------------------------------------

def _build_cover_hero_band_bottom_bar(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette) -> None:
    """Suite 1 Cover: pure #FFFFFF stage + top-left 3-bar + top-right crest + soft pills + solid bottom band."""
    ea_f, lat_f = _fonts(deck)
    disc = get_discipline(getattr(deck.meta, "discipline", None))
    title, subtitle, author, affiliation, advisor, date_str = _cover_meta_fields(spec, deck)
    scen_txt = _SCENARIO_LABELS.get(deck.meta.scenario.value, "学术答辩")

    add_rect(slide, 0.0, 0.0, 13.333, 5.92, fill_hex="#FFFFFF", name="L2_cov_white_stage")
    add_rect(slide, 0.0, 5.92, 13.333, 0.12, fill_hex=blend_with_white(pal.s3, 0.48), name="L2_cov_divider_strip")
    add_rect(slide, 0.0, 6.04, 13.333, 1.46, fill_hex=pal.s1, name="L2_cov_bottom_bar")

    for mi in range(3):
        add_rect(slide, 0.38, 0.40 + mi * 0.09, 0.28, 0.035, fill_hex=pal.s1, name=f"L2_cov_menu_rule_{mi}")
    _add_vector_crest(slide, 9.40, 0.56, 0.50, pal.s1, ea_f=ea_f, lat_f=lat_f, monogram=disc.monogram, name_prefix="L2_cov_crest")
    add_box_text(
        slide, 9.74, 0.34, 3.22, 0.44,
        affiliation, size_pt=16.0, bold=True, color_hex=pal.s1,
        align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, name="L3_cov_affil", ea_font=ea_f, latin_font=lat_f,
    )

    add_rounded_box(
        slide, 4.56, 1.24, 4.21, 0.42,
        fill_hex=pal.s6, border_hex=blend_with_white(pal.s3, 0.42), border_pt=0.85, radius=0.45,
        name="L2_cov_scen_pill",
    )
    add_box_text(
        slide, 4.62, 1.24, 4.09, 0.42,
        scen_txt, size_pt=14.0, bold=True, color_hex=pal.s1,
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_cov_scen_lbl", ea_font=ea_f, latin_font=lat_f,
    )
    add_box_text(
        slide, 1.10, 1.84, 11.13, 1.36,
        title, size_pt=36.0, bold=True, color_hex=pal.s1,
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.18,
        name="L3_cov_title", ea_font=ea_f, latin_font=lat_f,
    )
    add_line(slide, 3.60, 3.32, 9.73, 3.32, color_hex=pal.s2, width_pt=1.5)
    add_box_text(
        slide, 1.60, 3.46, 10.13, 0.72,
        subtitle, size_pt=15.0, bold=True, color_hex=pal.s2,
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.TOP, line_spacing=1.24,
        name="L3_cov_sub", ea_font=ea_f, latin_font=lat_f,
    )

    pills = [
        f"汇报人：{author}",
        f"导师：{advisor}" if advisor else f"方向：{scen_txt}",
        f"专业：{disc.panel_labels.get('major_label', '科学研究')}",
        f"时间：{date_str}",
    ]
    pw, gap = 2.48, 0.24
    start_x = 6.667 - (len(pills) * pw + (len(pills) - 1) * gap) * 0.5
    for idx, lbl in enumerate(pills):
        px = start_x + idx * (pw + gap)
        add_rounded_box(
            slide, px, 4.44, pw, 0.48,
            fill_hex="#F3F6FA", border_hex="#DCE4F0", border_pt=0.85, radius=0.45,
            name=f"L2_cov_pill_{idx}",
        )
        add_box_text(
            slide, px + 0.08, 4.44, pw - 0.16, 0.48,
            lbl, size_pt=14.0, bold=True, color_hex=pal.s1,
            align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
            name=f"L3_cov_meta_{idx}", ea_font=ea_f, latin_font=lat_f,
        )


def _build_cover_floating_rounded_hero_card(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette) -> None:
    """Suite 2 Cover (Today's PDF #1 P1): rounded white top stage + solid bottom band with 2x2 white icons."""
    ea_f, lat_f = _fonts(deck)
    disc = get_discipline(getattr(deck.meta, "discipline", None))
    title, subtitle, author, affiliation, advisor, date_str = _cover_meta_fields(spec, deck)
    scen_txt = _SCENARIO_LABELS.get(deck.meta.scenario.value, "硕士研究生开题答辩")
    major_lbl = disc.panel_labels.get("major_label", "课题研究")

    # Bottom solid band + overhanging rounded white upper stage
    add_rect(slide, 0.0, 5.10, 13.333, 2.40, fill_hex=pal.s1, name="L2_cov_bot_band")
    add_rounded_box(slide, 0.0, 0.0, 13.333, 5.42, fill_hex="#FFFFFF", border_hex=None, radius=0.055, name="L2_cov_top_rounded_stage")

    for mi in range(3):
        add_rect(slide, 0.38, 0.40 + mi * 0.09, 0.28, 0.035, fill_hex=pal.s1, name=f"L2_cov_menu_rule_{mi}")
    _add_vector_crest(slide, 9.40, 0.56, 0.50, pal.s1, ea_f=ea_f, lat_f=lat_f, monogram=disc.monogram, name_prefix="L2_cov_crest")
    add_box_text(
        slide, 9.74, 0.34, 3.22, 0.44,
        affiliation, size_pt=16.0, bold=True, color_hex=pal.s1,
        align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, name="L3_cov_affil", ea_font=ea_f, latin_font=lat_f,
    )

    add_box_text(
        slide, 2.00, 1.32, 9.33, 0.44,
        scen_txt, size_pt=18.0, bold=True, color_hex=pal.ink,
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_cov_scen_lbl", ea_font=ea_f, latin_font=lat_f,
    )
    add_box_text(
        slide, 0.85, 1.90, 11.63, 1.24,
        title, size_pt=40.0, bold=True, color_hex=pal.s1,
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.15,
        name="L3_cov_title", ea_font=ea_f, latin_font=lat_f,
    )
    add_box_text(
        slide, 1.20, 3.22, 10.93, 0.44,
        subtitle, size_pt=15.0, bold=False, color_hex=pal.ink,
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_cov_sub", ea_font=ea_f, latin_font=lat_f,
    )
    add_line(slide, 2.75, 3.92, 10.58, 3.92, color_hex=pal.s1, width_pt=1.2)

    # Bottom 2x2 white badge grid inside solid band
    meta_grid = [
        ("人", f"答辩人：{author}", 2.78, 5.76),
        ("师", f"导  师：{advisor}", 7.12, 5.76),
        ("题", f"专  业：{major_lbl}", 2.78, 6.46),
        ("期", f"日  期：{date_str}", 7.12, 6.46),
    ]
    for idx, (ico, lbl, mx, my) in enumerate(meta_grid):
        add_rounded_box(slide, mx, my, 0.38, 0.38, fill_hex="#FFFFFF", border_hex=None, radius=0.18, name=f"L2_cov_ico_{idx}")
        add_box_text(slide, mx, my, 0.38, 0.38, ico, size_pt=14.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, name=f"L3_cov_ico_t_{idx}", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, mx + 0.50, my - 0.02, 3.60, 0.42, lbl, size_pt=15.0, bold=False, color_hex="#FFFFFF", align=PP_ALIGN.LEFT, name=f"L3_cov_meta_{idx}", ea_font=ea_f, latin_font=lat_f)


def _build_cover_top_bottom_bands_framed(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette) -> None:
    """Suite 3 Cover (Today's PDF #2 P1): solid upper 70% banner + crisp white line + lower '| key: val' bar."""
    ea_f, lat_f = _fonts(deck)
    disc = get_discipline(getattr(deck.meta, "discipline", None))
    title, subtitle, author, affiliation, advisor, date_str = _cover_meta_fields(spec, deck)
    scen_txt = _SCENARIO_LABELS.get(deck.meta.scenario.value, "硕士博士研究生论文答辩")
    major_lbl = disc.panel_labels.get("major_label", "科学研究")

    add_rect(slide, 0.0, 0.0, 13.333, 5.18, fill_hex=pal.s1, name="L2_cov_top_hero")
    add_rect(slide, 0.0, 5.18, 13.333, 0.08, fill_hex="#FFFFFF", name="L2_cov_gap_w")
    add_rect(slide, 0.0, 5.26, 13.333, 0.08, fill_hex=pal.s2, name="L2_cov_gap_line")
    add_rect(slide, 0.0, 5.34, 13.333, 2.16, fill_hex="#FFFFFF", name="L2_cov_bot_white")

    _add_vector_crest(slide, 6.667, 0.96, 0.96, "#FFFFFF", ea_f=ea_f, lat_f=lat_f, monogram=disc.monogram, name_prefix="L2_cov_crest")
    add_box_text(
        slide, 2.00, 1.66, 9.33, 0.44,
        scen_txt, size_pt=18.5, bold=False, color_hex="#FFFFFF",
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_cov_scen_lbl", ea_font=ea_f, latin_font=lat_f,
    )
    add_box_text(
        slide, 0.80, 2.24, 11.73, 1.32,
        title, size_pt=40.0, bold=True, color_hex="#FFFFFF",
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.15,
        name="L3_cov_title", ea_font=ea_f, latin_font=lat_f,
    )
    add_box_text(
        slide, 1.40, 3.68, 10.53, 0.44,
        subtitle.upper()[:64], size_pt=14.0, bold=False, color_hex=blend_with_white(pal.s1, 0.80),
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_cov_sub", ea_font=ea_f, latin_font=lat_f,
    )

    cols = [
        f"答辩人：{author}",
        f"导师：{advisor}",
        f"学科：{major_lbl}",
        f"时间：{date_str}",
    ]
    cw = 2.75
    start_x = 1.05
    for idx, txt in enumerate(cols):
        cx = start_x + idx * 2.90
        add_rect(slide, cx, 6.26, 0.04, 0.30, fill_hex=pal.s1, name=f"L2_cov_bar_{idx}")
        add_box_text(
            slide, cx + 0.12, 6.18, cw - 0.14, 0.46,
            txt, size_pt=15.0, bold=False, color_hex=pal.ink,
            align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_cov_meta_{idx}", ea_font=ea_f, latin_font=lat_f,
        )


def _build_cover_left_aligned_rounded_panel(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette) -> None:
    """Suite 4 Cover (Today's PDF #3 P1): white top crest bar + mid dark band with 2026 + left bar abstract + grey pills."""
    ea_f, lat_f = _fonts(deck)
    disc = get_discipline(getattr(deck.meta, "discipline", None))
    title, subtitle, author, affiliation, advisor, date_str = _cover_meta_fields(spec, deck)
    major_lbl = disc.panel_labels.get("major_label", "科学研究")

    add_rect(slide, 0.0, 0.0, 13.333, 0.96, fill_hex="#FFFFFF", name="L2_cov_top_white")
    add_rect(slide, 0.0, 0.96, 13.333, 3.22, fill_hex=pal.s1, name="L2_cov_mid_band")
    add_rect(slide, 0.0, 4.18, 13.333, 3.32, fill_hex="#FFFFFF", name="L2_cov_bot_white")

    _add_vector_crest(slide, 9.40, 0.48, 0.50, pal.s1, ea_f=ea_f, lat_f=lat_f, monogram=disc.monogram, name_prefix="L2_cov_crest")
    add_box_text(
        slide, 9.74, 0.26, 3.22, 0.44,
        affiliation, size_pt=16.0, bold=True, color_hex=pal.s1,
        align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, name="L3_cov_affil", ea_font=ea_f, latin_font=lat_f,
    )

    add_box_text(
        slide, 0.98, 1.34, 7.20, 2.38,
        title, size_pt=38.0, bold=True, color_hex="#FFFFFF",
        align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.18,
        name="L3_cov_title", ea_font=ea_f, latin_font=lat_f,
    )
    add_box_text(
        slide, 8.32, 2.24, 4.58, 1.90,
        "2026", size_pt=84.0, bold=True, color_hex="#FFFFFF",
        align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.BOTTOM, line_spacing=0.95,
        name="L3_cov_year", ea_font=ea_f, latin_font=lat_f,
    )

    add_rect(slide, 1.02, 4.62, 0.06, 0.96, fill_hex=pal.s1, name="L2_cov_abs_rule")
    add_box_text(
        slide, 1.24, 4.60, 11.10, 1.02,
        f"{subtitle}\n聚焦科学问题、关键技术方案与定量实证成果，系统汇报研究进展与学术创新点。",
        size_pt=14.5, bold=False, color_hex=pal.ink,
        align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.35,
        name="L3_cov_sub", ea_font=ea_f, latin_font=lat_f,
    )

    pills = [f"答辩人：{author}", f"导师：{advisor}", f"专业：{major_lbl}", f"时间：{date_str}"]
    pw, gap = 2.48, 0.24
    start_x = 6.667 - (len(pills) * pw + (len(pills) - 1) * gap) * 0.5
    for idx, lbl in enumerate(pills):
        px = start_x + idx * (pw + gap)
        add_rounded_box(slide, px, 6.24, pw, 0.48, fill_hex="#F2F4F7", border_hex=None, radius=0.45, name=f"L2_cov_pill_{idx}")
        add_box_text(slide, px + 0.08, 6.24, pw - 0.16, 0.48, lbl, size_pt=14.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, name=f"L3_cov_meta_{idx}", ea_font=ea_f, latin_font=lat_f)


def _build_cover_chevron_v_cut_banner(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette) -> None:
    """Suite 5 Cover (Today's PDF #4 P1): sweeping symmetric curved arch dome + centered crest + lower grey pills."""
    ea_f, lat_f = _fonts(deck)
    disc = get_discipline(getattr(deck.meta, "discipline", None))
    title, subtitle, author, affiliation, advisor, date_str = _cover_meta_fields(spec, deck)
    scen_txt = _SCENARIO_LABELS.get(deck.meta.scenario.value, "硕士博士研究生论文答辩")
    major_lbl = disc.panel_labels.get("major_label", "科学研究")

    add_rect(slide, 0.0, 0.0, 13.333, 7.50, fill_hex="#FFFFFF", name="L2_cov_canvas_bg")
    _add_freeform_polygon(slide, _arch_dome_rim_pts(3.62, 4.94, thickness=0.12), fill_hex=blend_with_white(pal.s3, 0.56), border_hex=None, name="L2_cov_arch_rim")
    _add_freeform_polygon(slide, _arch_dome_polygon_pts(3.62, 4.94), fill_hex=pal.s1, border_hex=None, name="L2_cov_arch_dome")

    _add_vector_crest(slide, 6.667, 0.92, 0.92, "#FFFFFF", ea_f=ea_f, lat_f=lat_f, monogram=disc.monogram, name_prefix="L2_cov_crest")
    add_box_text(
        slide, 2.00, 1.56, 9.33, 0.42,
        scen_txt, size_pt=18.5, bold=False, color_hex="#FFFFFF",
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_cov_scen_lbl", ea_font=ea_f, latin_font=lat_f,
    )
    add_box_text(
        slide, 0.90, 2.08, 11.53, 1.24,
        title, size_pt=40.0, bold=True, color_hex="#FFFFFF",
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.15,
        name="L3_cov_title", ea_font=ea_f, latin_font=lat_f,
    )
    add_box_text(
        slide, 1.40, 3.44, 10.53, 0.44,
        subtitle.upper()[:64], size_pt=14.0, bold=False, color_hex=blend_with_white(pal.s1, 0.80),
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_cov_sub", ea_font=ea_f, latin_font=lat_f,
    )

    pills = [f"答辩人：{author}", f"导师：{advisor}", f"专业：{major_lbl}", f"时间：{date_str}"]
    pw, gap = 2.48, 0.24
    start_x = 6.667 - (len(pills) * pw + (len(pills) - 1) * gap) * 0.5
    for idx, lbl in enumerate(pills):
        px = start_x + idx * (pw + gap)
        add_rounded_box(slide, px, 5.58, pw, 0.46, fill_hex="#F2F4F7", border_hex=None, radius=0.45, name=f"L2_cov_pill_{idx}")
        add_box_text(slide, px + 0.08, 5.58, pw - 0.16, 0.46, lbl, size_pt=14.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, name=f"L3_cov_meta_{idx}", ea_font=ea_f, latin_font=lat_f)

    add_box_text(
        slide, 1.60, 6.26, 10.13, 0.72,
        f"{affiliation} · 聚焦科学假说验证、核心表征机制与定量成果转化",
        size_pt=14.0, bold=False, color_hex=pal.muted,
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.25,
        name="L3_cov_note", ea_font=ea_f, latin_font=lat_f,
    )


_COVER_DISPATCH = {
    CoverTemplateId.hero_band_bottom_bar: _build_cover_hero_band_bottom_bar,
    CoverTemplateId.floating_rounded_hero_card: _build_cover_floating_rounded_hero_card,
    CoverTemplateId.top_bottom_bands_framed: _build_cover_top_bottom_bands_framed,
    CoverTemplateId.left_aligned_rounded_panel: _build_cover_left_aligned_rounded_panel,
    CoverTemplateId.chevron_v_cut_banner: _build_cover_chevron_v_cut_banner,
}


def build_v5_cover_slide(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette) -> bool:
    """Render any of the 5 theme-adaptive cover templates if selected."""
    tpl = deck.meta.cover_template
    if tpl is None:
        if deck.meta.design_style == DesignStyle.zero_fill_frameless:
            return False
        tpl = CoverTemplateId.hero_band_bottom_bar

    builder = _COVER_DISPATCH.get(tpl, _build_cover_hero_band_bottom_bar)
    builder(slide, spec, deck, pal)
    return True


# ---------------------------------------------------------------------------
# 5 Distinct Part Divider Slides (过渡页)
# ---------------------------------------------------------------------------

def build_v5_part_divider_slide(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette) -> bool:
    """Render 5 pack-differentiated Part Dividers faithful to the 5 reference PDF suites."""
    if deck.meta.cover_template is None and deck.meta.design_style == DesignStyle.zero_fill_frameless:
        return False

    ea_f, lat_f = _fonts(deck)
    roles = pal.slide_roles()
    disc = get_discipline(getattr(deck.meta, "discipline", None))
    aff_div = (deck.meta.affiliation or "").strip()
    if not aff_div or aff_div in ("School of Pharmaceutical Sciences", "药学院计算与合成实验室"):
        aff_div = disc.default_affiliation

    p_num = _parse_part_number(spec)
    num_str = f"{p_num:02d}"
    part_pill_txt = _PART_WORDS.get(p_num, f"PART {num_str}")
    sub_txt = (spec.takeaway or "Research Design, Mechanism & Quantitative Milestones").strip()
    chips = (spec.figure_chips or ["研究背景与问题", "研究方案与方法", "核心进展与结论"])[:3]
    pack = getattr(deck.meta, "template_pack_id", TemplatePackId.editorial_precision)

    # Suite 2 (极简双菱底弧版 · Today's PDF #1 P4): Left segmented vertical bar with white center cutout
    if pack == TemplatePackId.modular_defense:
        add_rect(slide, 0.0, 0.0, 3.45, 2.24, fill_hex=pal.s1, name="L2_div_left_top")
        add_rect(slide, 0.0, 2.24, 3.45, 3.02, fill_hex="#FFFFFF", name="L2_div_left_mid_cutout")
        add_rect(slide, 0.0, 5.26, 3.45, 2.24, fill_hex=pal.s1, name="L2_div_left_bot")
        add_box_text(slide, 0.25, 2.50, 2.95, 2.50, f"PART\n{part_pill_txt.split()[-1]}", size_pt=38.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.22, name="L3_div_part_pill", ea_font=ea_f, latin_font=lat_f)

        _add_vector_crest(slide, 9.40, 0.56, 0.50, pal.s1, ea_f=ea_f, lat_f=lat_f, monogram=disc.monogram, name_prefix="L2_div_crest")
        add_box_text(slide, 9.74, 0.34, 3.22, 0.44, aff_div, size_pt=15.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.LEFT, name="L3_div_affil", ea_font=ea_f, latin_font=lat_f)

        add_box_text(slide, 4.35, 2.36, 1.15, 0.90, num_str, size_pt=40.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.LEFT, name="L3_div_num", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 5.56, 2.36, 7.20, 0.90, spec.title, size_pt=38.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.LEFT, name="L3_div_title", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 5.56, 3.30, 7.20, 0.44, sub_txt, size_pt=15.5, bold=False, color_hex=pal.ink, align=PP_ALIGN.LEFT, name="L3_div_sub", ea_font=ea_f, latin_font=lat_f)
        for idx, ch_txt in enumerate(chips):
            cy = 4.02 + idx * 0.56
            add_box_text(slide, 5.56, cy, 6.80, 0.46, f"•   {ch_txt}", size_pt=17.5, bold=False, color_hex=pal.ink, align=PP_ALIGN.LEFT, name=f"L3_div_chip_{idx}", ea_font=ea_f, latin_font=lat_f)
        return True

    # Suite 3 (梯形悬垂横幅版 · Today's PDF #2 P4): Pure white + double-bordered hero band + lower 3 bullets
    if pack == TemplatePackId.executive_minimal:
        _add_vector_crest(slide, 9.40, 0.56, 0.50, pal.s1, ea_f=ea_f, lat_f=lat_f, monogram=disc.monogram, name_prefix="L2_div_crest")
        add_box_text(slide, 9.74, 0.34, 3.22, 0.44, aff_div, size_pt=15.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.LEFT, name="L3_div_affil", ea_font=ea_f, latin_font=lat_f)

        add_rect(slide, 0.0, 1.32, 13.333, 0.08, fill_hex=pal.s4, name="L2_div_top_rim")
        add_rect(slide, 0.0, 1.44, 13.333, 4.30, fill_hex=pal.s1, name="L2_div_hero_band")
        add_rect(slide, 0.0, 5.78, 13.333, 0.08, fill_hex=pal.s4, name="L2_div_bot_rim")

        add_box_text(slide, 3.50, 1.66, 6.33, 0.90, f"PART {num_str}", size_pt=48.0, bold=False, color_hex=blend_with_white(pal.s3, 0.25), align=PP_ALIGN.CENTER, name="L2_div_watermark_num", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 1.00, 2.60, 11.33, 1.10, spec.title, size_pt=44.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, name="L3_div_title", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 1.60, 3.74, 10.13, 0.42, sub_txt.upper()[:64], size_pt=14.0, bold=False, color_hex=blend_with_white(pal.s5, 0.35), align=PP_ALIGN.CENTER, name="L3_div_sub", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 2.00, 4.34, 9.33, 0.96, f"聚焦{spec.title}关键科学问题，系统提炼核心机制与定量结论，支撑评委专家精准把握汇报脉络。", size_pt=14.0, bold=False, color_hex="#E2E8F0", align=PP_ALIGN.CENTER, line_spacing=1.30, name="L3_div_desc", ea_font=ea_f, latin_font=lat_f)

        for idx, ch_txt in enumerate(chips):
            cx = 2.65 + idx * 2.85
            add_box_text(slide, cx, 6.26, 2.60, 0.46, f"•  {ch_txt}", size_pt=16.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, name=f"L3_div_chip_{idx}", ea_font=ea_f, latin_font=lat_f)
        return True

    # Suite 4 (2026 刊印标签版 · Today's PDF #3 P4): Light white top + PART ONE pill on pale 01 + solid footer band
    if pack == TemplatePackId.journal_2026_tabs:
        for mi in range(3):
            add_rect(slide, 0.38, 0.40 + mi * 0.09, 0.28, 0.035, fill_hex=pal.s1, name=f"L2_div_menu_rule_{mi}")
        _add_vector_crest(slide, 9.40, 0.56, 0.50, pal.s1, ea_f=ea_f, lat_f=lat_f, monogram=disc.monogram, name_prefix="L2_div_crest")
        add_box_text(slide, 9.74, 0.34, 3.22, 0.44, aff_div, size_pt=15.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.LEFT, name="L3_div_affil", ea_font=ea_f, latin_font=lat_f)

        add_box_text(slide, 5.16, 1.54, 3.00, 1.24, num_str, size_pt=72.0, bold=True, color_hex=blend_with_white(pal.s3, 0.52), align=PP_ALIGN.CENTER, name="L2_div_watermark_num", ea_font=ea_f, latin_font=lat_f)
        add_rounded_box(slide, 5.56, 2.36, 2.21, 0.40, fill_hex="#F2F4F7", border_hex=None, radius=0.45, name="L2_div_part_pill")
        add_box_text(slide, 5.56, 2.36, 2.21, 0.40, part_pill_txt, size_pt=15.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, name="L3_div_part_pill", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 1.20, 2.94, 10.93, 1.04, spec.title, size_pt=44.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, name="L3_div_title", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 1.80, 4.06, 9.73, 0.40, sub_txt.upper()[:64], size_pt=14.0, bold=False, color_hex=pal.s2, align=PP_ALIGN.CENTER, name="L3_div_sub", ea_font=ea_f, latin_font=lat_f)
        for idx, ch_txt in enumerate(chips):
            cx = 2.65 + idx * 2.85
            add_box_text(slide, cx, 4.72, 2.60, 0.42, f"•  {ch_txt}", size_pt=15.0, bold=True, color_hex=pal.ink, align=PP_ALIGN.CENTER, name=f"L3_div_chip_{idx}", ea_font=ea_f, latin_font=lat_f)

        add_rect(slide, 0.0, 5.88, 13.333, 0.14, fill_hex=blend_with_white(pal.s3, 0.52), name="L2_div_bot_rim")
        add_rect(slide, 0.0, 6.02, 13.333, 1.48, fill_hex=pal.s1, name="L2_div_bot_band")
        add_box_text(slide, 2.00, 6.26, 9.33, 0.96, f"聚焦{spec.title}核心方法、科学发现与定量对比指标。", size_pt=14.5, bold=False, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, line_spacing=1.28, name="L3_div_desc", ea_font=ea_f, latin_font=lat_f)
        return True

    # Suite 5 (穹顶弧线侧边栏版 · Today's PDF #4 P4): White upper + bottom sweeping pointed cusp footer curve
    if pack == TemplatePackId.sidebar_arch_curve:
        for mi in range(3):
            add_rect(slide, 0.38, 0.40 + mi * 0.09, 0.28, 0.035, fill_hex=pal.s1, name=f"L2_div_menu_rule_{mi}")
        _add_vector_crest(slide, 9.40, 0.56, 0.50, pal.s1, ea_f=ea_f, lat_f=lat_f, monogram=disc.monogram, name_prefix="L2_div_crest")
        add_box_text(slide, 9.74, 0.34, 3.22, 0.44, aff_div, size_pt=15.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.LEFT, name="L3_div_affil", ea_font=ea_f, latin_font=lat_f)

        add_box_text(slide, 5.16, 1.54, 3.00, 1.24, num_str, size_pt=72.0, bold=True, color_hex=blend_with_white(pal.s3, 0.52), align=PP_ALIGN.CENTER, name="L2_div_watermark_num", ea_font=ea_f, latin_font=lat_f)
        add_rounded_box(slide, 5.56, 2.36, 2.21, 0.40, fill_hex="#F2F4F7", border_hex=None, radius=0.45, name="L2_div_part_pill")
        add_box_text(slide, 5.56, 2.36, 2.21, 0.40, part_pill_txt, size_pt=15.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, name="L3_div_part_pill", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 1.20, 2.94, 10.93, 1.04, spec.title, size_pt=44.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, name="L3_div_title", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 1.80, 4.06, 9.73, 0.40, sub_txt.upper()[:64], size_pt=14.0, bold=False, color_hex=pal.s2, align=PP_ALIGN.CENTER, name="L3_div_sub", ea_font=ea_f, latin_font=lat_f)
        for idx, ch_txt in enumerate(chips):
            cx = 2.65 + idx * 2.85
            add_box_text(slide, cx, 4.66, 2.60, 0.42, f"•  {ch_txt}", size_pt=15.0, bold=True, color_hex=pal.ink, align=PP_ALIGN.CENTER, name=f"L3_div_chip_{idx}", ea_font=ea_f, latin_font=lat_f)

        _add_freeform_polygon(slide, _cusp_footer_rim_pts(5.06, 5.92, lift=0.09), fill_hex=blend_with_white(pal.s3, 0.52), border_hex=None, name="L2_div_cusp_rim")
        _add_freeform_polygon(slide, _cusp_footer_polygon_pts(5.06, 5.92), fill_hex=pal.s1, border_hex=None, name="L2_div_cusp_footer")
        add_box_text(slide, 2.20, 6.22, 8.93, 0.98, f"聚焦{spec.title}关键突破点与实证支撑。", size_pt=14.5, bold=False, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, line_spacing=1.28, name="L3_div_desc", ea_font=ea_f, latin_font=lat_f)
        return True

    # Suite 1 (开题答辩 · 典藏蓝): Crisp #FFFFFF + Centered Hero Band + Watermark + Top-Right Crest
    deep_emboss = darken_hex(roles["c1"], 0.34)
    chip_fill = darken_hex(roles["c1"], 0.24)
    chip_border = blend_with_white(roles["c3"], 0.35)

    _add_vector_crest(slide, 9.40, 0.56, 0.50, pal.s1, ea_f=ea_f, lat_f=lat_f, monogram=disc.monogram, name_prefix="L2_div_crest")
    add_box_text(slide, 9.74, 0.34, 3.22, 0.44, aff_div, size_pt=15.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, name="L3_div_affil", ea_font=ea_f, latin_font=lat_f)
    add_rect(slide, 0.0, 1.44, 13.333, 4.31, fill_hex=roles["c1"], name="L2_div_hero_band")
    add_rect(slide, 0.0, 1.40, 13.333, 0.04, fill_hex=pal.s3, name="L2_div_top_rim")
    add_rect(slide, 0.0, 5.75, 13.333, 0.04, fill_hex=pal.s4, name="L2_div_bot_rim")
    add_box_text(slide, 5.36, 1.52, 2.61, 1.44, num_str, size_pt=72.0, bold=True, color_hex=deep_emboss, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.0, name="L2_div_watermark_num", ea_font=ea_f, latin_font=lat_f)
    add_rounded_box(slide, 5.56, 2.42, 2.21, 0.38, fill_hex="#FFFFFF", border_hex=None, radius=0.45, name="L2_div_part_pill")
    add_box_text(slide, 5.56, 2.42, 2.21, 0.38, part_pill_txt, size_pt=14.0, bold=True, color_hex=roles["c1"], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.0, name="L3_div_part_pill", ea_font=ea_f, latin_font=lat_f)
    add_box_text(slide, 1.20, 2.94, 10.93, 1.04, spec.title, size_pt=44.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.10, name="L3_div_title", ea_font=ea_f, latin_font=lat_f)
    add_box_text(slide, 1.80, 4.04, 9.73, 0.36, sub_txt, size_pt=14.0, bold=True, color_hex=blend_with_white(pal.s5, 0.38), align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.05, name="L3_div_sub", ea_font=ea_f, latin_font=lat_f)
    add_line(slide, 4.20, 4.52, 9.13, 4.52, color_hex=chip_border, width_pt=1.0)

    chip_w, gap = 2.24, 0.36
    start_x = 6.667 - (len(chips) * chip_w + max(0, len(chips) - 1) * gap) * 0.5
    for idx, ch_txt in enumerate(chips):
        cx = start_x + idx * (chip_w + gap)
        add_rounded_box(slide, cx, 4.76, chip_w, 0.38, fill_hex=chip_fill, border_hex=chip_border, border_pt=0.9, radius=0.45, name=f"L2_div_chip_{idx}")
        add_box_text(slide, cx + 0.06, 4.76, chip_w - 0.12, 0.38, ch_txt, size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.0, name=f"L3_div_chip_{idx}", ea_font=ea_f, latin_font=lat_f)
    return True


# ---------------------------------------------------------------------------
# 5 Cover-Matched Closing Slides (致谢尾页)
# ---------------------------------------------------------------------------

def _closing_fields(spec: SlideSpec, deck: DeckSpec) -> Tuple[str, str, str, str, str, str]:
    disc = get_discipline(getattr(deck.meta, "discipline", None))
    c_title = (spec.title or "敬请各位老师批评指正！").strip()
    c_sub = "Please feel free to criticize and give your suggestions"
    author = (deck.meta.author or "张明").strip()
    raw_aff = (deck.meta.affiliation or "").strip()
    if not raw_aff or raw_aff in ("School of Pharmaceutical Sciences", "药学院计算与合成实验室"):
        affiliation = disc.default_affiliation
    else:
        affiliation = raw_aff
    advisor = (deck.meta.advisor or "林教授").strip()
    date_str = (deck.meta.date_str or "2026.11").strip()
    return c_title, c_sub, author, affiliation, advisor, date_str


def build_v5_closing_slide(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette) -> bool:
    """Render a Closing slide structurally echoing the active CoverTemplateId & palette."""
    tpl = deck.meta.cover_template
    if tpl is None:
        if deck.meta.design_style == DesignStyle.zero_fill_frameless:
            return False
        tpl = CoverTemplateId.hero_band_bottom_bar

    ea_f, lat_f = _fonts(deck)
    disc = get_discipline(getattr(deck.meta, "discipline", None))
    c_title, c_sub, author, affiliation, advisor, date_str = _closing_fields(spec, deck)
    scen_kicker = _SCENARIO_LABELS.get(deck.meta.scenario.value, "硕士研究生学位论文开题答辩")
    major_lbl = disc.panel_labels.get("major_label", "科学研究")

    if tpl == CoverTemplateId.hero_band_bottom_bar:
        add_rect(slide, 0.0, 0.0, 13.333, 5.92, fill_hex="#FFFFFF", name="L2_cls_white_stage")
        add_rect(slide, 0.0, 5.92, 13.333, 0.12, fill_hex=blend_with_white(pal.s3, 0.48), name="L2_cls_divider")
        add_rect(slide, 0.0, 6.04, 13.333, 1.46, fill_hex=pal.s1, name="L2_cls_bottom_bar")
        for mi in range(3):
            add_rect(slide, 0.38, 0.40 + mi * 0.09, 0.28, 0.035, fill_hex=pal.s1, name=f"L2_cls_menu_{mi}")
        _add_vector_crest(slide, 9.40, 0.56, 0.50, pal.s1, ea_f=ea_f, lat_f=lat_f, monogram=disc.monogram, name_prefix="L2_cls_crest")
        add_box_text(slide, 9.74, 0.34, 3.22, 0.44, affiliation, size_pt=16.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.LEFT, name="L3_cls_affil", ea_font=ea_f, latin_font=lat_f)

        add_box_text(slide, 2.40, 1.54, 8.53, 0.44, scen_kicker, size_pt=17.0, bold=False, color_hex=pal.ink, align=PP_ALIGN.CENTER, name="L3_cls_kicker", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 1.00, 2.08, 11.33, 1.24, c_title, size_pt=42.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, name="L3_cls_title", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 1.60, 3.44, 10.13, 0.48, c_sub, size_pt=15.0, bold=False, color_hex=pal.s2, align=PP_ALIGN.CENTER, name="L3_cls_sub", ea_font=ea_f, latin_font=lat_f)

        pills = [f"汇报人：{author}", f"时间：{date_str}", f"导师：{advisor}"]
        pw, gap = 2.66, 0.32
        sx = 6.667 - (len(pills) * pw + (len(pills) - 1) * gap) * 0.5
        for idx, ptxt in enumerate(pills):
            px = sx + idx * (pw + gap)
            add_rounded_box(slide, px, 4.30, pw, 0.48, fill_hex="#F3F6FA", border_hex="#DCE4F0", border_pt=0.85, radius=0.45, name=f"L2_cls_pill_{idx}")
            add_box_text(slide, px + 0.08, 4.30, pw - 0.16, 0.48, ptxt, size_pt=14.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, name=f"L3_cls_meta_{idx}", ea_font=ea_f, latin_font=lat_f)

        add_box_text(slide, 1.20, 6.26, 10.93, 0.46, f"{affiliation} · {major_lbl} | 指导教师：{advisor}", size_pt=14.0, bold=False, color_hex="#E2E8F0", align=PP_ALIGN.CENTER, name="L3_cls_bot_1", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 2.00, 6.72, 9.33, 0.44, f"感谢各位评委老师审阅与指导！ · {deck.meta.deck_title[:28]}", size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, name="L3_cls_bot_2", ea_font=ea_f, latin_font=lat_f)
        return True

    if tpl == CoverTemplateId.floating_rounded_hero_card:
        add_rect(slide, 0.0, 5.10, 13.333, 2.40, fill_hex=pal.s1, name="L2_cls_bot_band")
        add_rounded_box(slide, 0.0, 0.0, 13.333, 5.42, fill_hex="#FFFFFF", border_hex=None, radius=0.055, name="L2_cls_top_rounded")
        for mi in range(3):
            add_rect(slide, 0.38, 0.40 + mi * 0.09, 0.28, 0.035, fill_hex=pal.s1, name=f"L2_cls_menu_{mi}")
        _add_vector_crest(slide, 9.40, 0.56, 0.50, pal.s1, ea_f=ea_f, lat_f=lat_f, monogram=disc.monogram, name_prefix="L2_cls_crest")
        add_box_text(slide, 9.74, 0.34, 3.22, 0.44, affiliation, size_pt=16.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.LEFT, name="L3_cls_affil", ea_font=ea_f, latin_font=lat_f)

        add_box_text(slide, 2.00, 1.48, 9.33, 0.44, scen_kicker, size_pt=18.0, bold=True, color_hex=pal.ink, align=PP_ALIGN.CENTER, name="L3_cls_kicker", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 0.90, 2.06, 11.53, 1.24, c_title, size_pt=42.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, name="L3_cls_title", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 1.40, 3.40, 10.53, 0.44, c_sub, size_pt=15.0, color_hex=pal.ink, align=PP_ALIGN.CENTER, name="L3_cls_sub", ea_font=ea_f, latin_font=lat_f)
        add_line(slide, 2.75, 4.10, 10.58, 4.10, color_hex=pal.s1, width_pt=1.2)

        for idx, (ico, lbl, mx) in enumerate((("人", f"答辩人：{author}", 2.78), ("期", f"日  期：{date_str}", 7.12))):
            add_rounded_box(slide, mx, 6.08, 0.38, 0.38, fill_hex="#FFFFFF", border_hex=None, radius=0.18, name=f"L2_cls_ico_{idx}")
            add_box_text(slide, mx, 6.08, 0.38, 0.38, ico, size_pt=14.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, name=f"L3_cls_ico_t_{idx}", ea_font=ea_f, latin_font=lat_f)
            add_box_text(slide, mx + 0.50, 6.06, 3.60, 0.42, lbl, size_pt=15.0, color_hex="#FFFFFF", align=PP_ALIGN.LEFT, name=f"L3_cls_meta_{idx}", ea_font=ea_f, latin_font=lat_f)
        return True

    if tpl == CoverTemplateId.top_bottom_bands_framed:
        add_rect(slide, 0.0, 0.0, 13.333, 5.18, fill_hex=pal.s1, name="L2_cls_top_hero")
        add_rect(slide, 0.0, 5.18, 13.333, 0.08, fill_hex="#FFFFFF", name="L2_cls_gap_w")
        add_rect(slide, 0.0, 5.26, 13.333, 0.08, fill_hex=pal.s2, name="L2_cls_gap_line")
        add_rect(slide, 0.0, 5.34, 13.333, 2.16, fill_hex="#FFFFFF", name="L2_cls_bot_white")
        _add_vector_crest(slide, 6.667, 0.96, 0.96, "#FFFFFF", ea_f=ea_f, lat_f=lat_f, monogram=disc.monogram, name_prefix="L2_cls_crest")
        add_box_text(slide, 2.00, 1.68, 9.33, 0.44, scen_kicker, size_pt=18.5, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, name="L3_cls_kicker", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 0.80, 2.26, 11.73, 1.24, c_title, size_pt=42.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, name="L3_cls_title", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 1.40, 3.68, 10.53, 0.44, c_sub, size_pt=15.0, color_hex=blend_with_white(pal.s5, 0.45), align=PP_ALIGN.CENTER, name="L3_cls_sub", ea_font=ea_f, latin_font=lat_f)

        cols = [f"答辩人：{author}", f"导师：{advisor}", f"学科：{major_lbl}", f"时间：{date_str}"]
        for idx, txt in enumerate(cols):
            cx = 1.05 + idx * 2.90
            add_rect(slide, cx, 6.26, 0.04, 0.30, fill_hex=pal.s1, name=f"L2_cls_bar_{idx}")
            add_box_text(slide, cx + 0.12, 6.18, 2.60, 0.46, txt, size_pt=15.0, color_hex=pal.ink, align=PP_ALIGN.LEFT, name=f"L3_cls_meta_{idx}", ea_font=ea_f, latin_font=lat_f)
        return True

    if tpl == CoverTemplateId.left_aligned_rounded_panel:
        add_rect(slide, 0.0, 0.0, 13.333, 0.96, fill_hex="#FFFFFF", name="L2_cls_top_white")
        add_rect(slide, 0.0, 0.96, 13.333, 3.22, fill_hex=pal.s1, name="L2_cls_mid_band")
        add_rect(slide, 0.0, 4.18, 13.333, 3.32, fill_hex="#FFFFFF", name="L2_cls_bot_white")
        _add_vector_crest(slide, 9.40, 0.48, 0.50, pal.s1, ea_f=ea_f, lat_f=lat_f, monogram=disc.monogram, name_prefix="L2_cls_crest")
        add_box_text(slide, 9.74, 0.26, 3.22, 0.44, affiliation, size_pt=16.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.LEFT, name="L3_cls_affil", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 0.98, 1.38, 7.20, 2.30, c_title, size_pt=40.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.LEFT, name="L3_cls_title", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 8.32, 2.24, 4.58, 1.90, "2026", size_pt=84.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.BOTTOM, line_spacing=0.95, name="L3_cls_year", ea_font=ea_f, latin_font=lat_f)

        add_rect(slide, 1.02, 4.62, 0.06, 0.96, fill_hex=pal.s1, name="L2_cls_abs_rule")
        add_box_text(slide, 1.24, 4.60, 11.10, 1.02, f"{c_sub}\n感谢各位评委老师审阅与指导，敬请提问交流。", size_pt=15.0, color_hex=pal.ink, align=PP_ALIGN.LEFT, line_spacing=1.35, name="L3_cls_sub", ea_font=ea_f, latin_font=lat_f)
        pills = [f"答辩人：{author}", f"导师：{advisor}", f"专业：{major_lbl}", f"时间：{date_str}"]
        pw, gap = 2.48, 0.24
        start_x = 6.667 - (len(pills) * pw + (len(pills) - 1) * gap) * 0.5
        for idx, lbl in enumerate(pills):
            px = start_x + idx * (pw + gap)
            add_rounded_box(slide, px, 6.24, pw, 0.48, fill_hex="#F2F4F7", border_hex=None, radius=0.45, name=f"L2_cls_pill_{idx}")
            add_box_text(slide, px + 0.08, 6.24, pw - 0.16, 0.48, lbl, size_pt=14.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, name=f"L3_cls_meta_{idx}", ea_font=ea_f, latin_font=lat_f)
        return True

    # CoverTemplateId.chevron_v_cut_banner (Suite 5 · Sweeping arch dome)
    add_rect(slide, 0.0, 0.0, 13.333, 7.50, fill_hex="#FFFFFF", name="L2_cls_bg")
    _add_freeform_polygon(slide, _arch_dome_rim_pts(3.62, 4.94, thickness=0.12), fill_hex=blend_with_white(pal.s3, 0.56), border_hex=None, name="L2_cls_arch_rim")
    _add_freeform_polygon(slide, _arch_dome_polygon_pts(3.62, 4.94), fill_hex=pal.s1, border_hex=None, name="L2_cls_arch_dome")
    _add_vector_crest(slide, 6.667, 0.92, 0.92, "#FFFFFF", ea_f=ea_f, lat_f=lat_f, monogram=disc.monogram, name_prefix="L2_cls_crest")
    add_box_text(slide, 2.00, 1.56, 9.33, 0.42, scen_kicker, size_pt=18.5, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, name="L3_cls_kicker", ea_font=ea_f, latin_font=lat_f)
    add_box_text(slide, 0.90, 2.10, 11.53, 1.24, c_title, size_pt=42.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, name="L3_cls_title", ea_font=ea_f, latin_font=lat_f)
    add_box_text(slide, 1.40, 3.46, 10.53, 0.44, c_sub, size_pt=15.0, color_hex=blend_with_white(pal.s5, 0.45), align=PP_ALIGN.CENTER, name="L3_cls_sub", ea_font=ea_f, latin_font=lat_f)

    pills = [f"答辩人：{author}", f"导师：{advisor}", f"专业：{major_lbl}", f"时间：{date_str}"]
    pw, gap = 2.48, 0.24
    start_x = 6.667 - (len(pills) * pw + (len(pills) - 1) * gap) * 0.5
    for idx, lbl in enumerate(pills):
        px = start_x + idx * (pw + gap)
        add_rounded_box(slide, px, 5.58, pw, 0.46, fill_hex="#F2F4F7", border_hex=None, radius=0.45, name=f"L2_cls_pill_{idx}")
        add_box_text(slide, px + 0.08, 5.58, pw - 0.16, 0.46, lbl, size_pt=14.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, name=f"L3_cls_meta_{idx}", ea_font=ea_f, latin_font=lat_f)
    return True
