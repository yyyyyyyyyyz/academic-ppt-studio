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
    _heading_fonts,
    _rgb,
    add_box_text,
    add_line,
    add_polygon,
    add_rect,
    add_rounded_box,
)

_SCENARIO_LABELS = {
    "defense": "专题汇报",
    "midterm": "中期进展汇报",
    "group_meeting": "阶段进展汇报",
    "literature_review": "文献精读与研讨",
}


def _resolve_scenario_label(deck: DeckSpec, title: str) -> str:
    sc = deck.meta.scenario.value
    if sc == "defense":
        t = f"{title} {deck.meta.deck_subtitle or ''}"
        if any(k in t for k in ("开题", "proposal", "PROPOSAL")):
            return "开题报告"
        if any(k in t for k in ("答辩", "学位论文", "硕士", "博士", "毕业")):
            return "学位论文答辩"
        return "专题汇报"
    return _SCENARIO_LABELS.get(sc, "专题汇报")


def _hex_luma(hx: str) -> float:
    h = (hx or "").strip().lstrip("#")
    if len(h) != 6:
        return 128.0
    try:
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        return 0.299 * r + 0.587 * g + 0.114 * b
    except ValueError:
        return 128.0


def _should_use_swiss_pure_white_cover(deck: DeckSpec, pal: ScientificPalette) -> bool:
    return deck.meta.design_style == DesignStyle.zero_fill_frameless or _hex_luma(pal.s1) < 42.0

_PART_WORDS = {
    1: "PART ONE",
    2: "PART TWO",
    3: "PART THREE",
    4: "PART FOUR",
    5: "PART FIVE",
    6: "PART SIX",
}


_GENERIC_DISC_MONOGRAMS = {"CS", "AI", "RX", "BIO", "MD", "MAT", "ECO", "SS", "AC", "SCI"}

_KNOWN_UNIVERSITY_MONOGRAMS: Dict[str, str] = {
    "清华大学": "THU",
    "北京大学": "PKU",
    "浙江大学": "ZJU",
    "复旦大学": "FDU",
    "上海交通大学": "SJTU",
    "中国科学技术大学": "USTC",
    "南京大学": "NJU",
    "哈尔滨工业大学": "HIT",
    "西安交通大学": "XJTU",
    "武汉大学": "WHU",
    "华中科技大学": "HUST",
    "中山大学": "SYSU",
    "北京师范大学": "BNU",
    "中国人民大学": "RUC",
    "北京航空航天大学": "BUAA",
    "北京理工大学": "BIT",
    "同济大学": "TJU",
    "南开大学": "NKU",
    "天津大学": "TJU",
    "四川大学": "SCU",
    "东南大学": "SEU",
    "厦门大学": "XMU",
    "山东大学": "SDU",
    "吉林大学": "JLU",
    "中南大学": "CSU",
    "华南理工大学": "SCUT",
    "大连理工大学": "DUT",
    "西北工业大学": "NPU",
    "电子科技大学": "UESTC",
    "重庆大学": "CQU",
    "兰州大学": "LZU",
    "中国科学院": "CAS",
    "中国科学院大学": "UCAS",
    "西湖大学": "WLU",
    "南方科技大学": "SUST",
    "中国药科大学": "CPU",
    "沈阳药科大学": "SPU",
    "北京协和医学院": "PUMC",
    "首都医科大学": "CCMU",
    "香港大学": "HKU",
    "香港中文大学": "CUHK",
    "香港科技大学": "HKUST",
}

_EN_MONO_MAP: Dict[str, str] = {
    "tsinghua": "THU",
    "peking": "PKU",
    "fudan": "FDU",
    "zhejiang university": "ZJU",
    "shanghai jiao tong": "SJTU",
    "nanjing university": "NJU",
    "wuhan university": "WHU",
    "sun yat-sen": "SYSU",
    "harbin institute of technology": "HIT",
    "xi'an jiaotong": "XJTU",
    "huazhong university": "HUST",
    "beijing normal": "BNU",
    "renmin university": "RUC",
    "tongji university": "TJU",
    "nankai university": "NKU",
    "sichuan university": "SCU",
    "chinese academy of sciences": "CAS",
    "westlake university": "WLU",
}

_EN_STOP_WORDS = {"of", "the", "and", "for", "in", "at", "on", "to", "a", "an"}


def _derive_university_monogram(deck: DeckSpec) -> str:
    zh = (getattr(deck.meta, "university_zh", "") or "").strip()
    aff = (getattr(deck.meta, "affiliation", "") or "").strip()
    en = (getattr(deck.meta, "university_en", "") or "").strip()
    hay_zh = f"{zh} {aff}".strip()
    for name_zh, abbr in _KNOWN_UNIVERSITY_MONOGRAMS.items():
        if name_zh and name_zh in hay_zh:
            return abbr
    hay_en = f"{en} {aff}".lower()
    for key_en, abbr in _EN_MONO_MAP.items():
        if key_en in hay_en:
            return abbr
    if en:
        words = [w for w in re.findall(r"[A-Za-z]+", en) if w.lower() not in _EN_STOP_WORDS]
        if len(words) >= 2:
            code = "".join(w[0].upper() for w in words[:4])
            if 2 <= len(code) <= 4:
                return code
        elif len(words) == 1 and len(words[0]) >= 2:
            return words[0][:3].upper()
    return ""


def _deck_monogram(deck: DeckSpec, disc) -> str:
    m = (getattr(deck.meta, "monogram", None) or "").strip()
    if m and m.upper() not in _GENERIC_DISC_MONOGRAMS:
        return m[:4]
    univ_mono = _derive_university_monogram(deck)
    if univ_mono:
        return univ_mono
    return m or disc.monogram


def _adaptive_cover_title_pt(title: str, base_pt: float = 38.0) -> float:
    n = len((title or "").strip())
    if n <= 12:
        return base_pt
    if n <= 18:
        return max(26.0, base_pt - 5.0)
    if n <= 26:
        return max(24.0, base_pt - 9.0)
    return max(22.0, base_pt - 12.0)


def _clean_div_title(title: str) -> str:
    cleaned = re.sub(r"^(?:第[一二三四五六七八九十\d]+[章节部分]\s*|\d{1,2}\s*[.、．:：)）]\s*|[一二三四五六七八九十]+[、.．]\s*)", "", (title or "").strip()).strip()
    return cleaned or (title or "").strip()


def _resolve_affiliation(deck: DeckSpec) -> str:
    univ_zh = (getattr(deck.meta, "university_zh", "") or "").strip()
    dept = (getattr(deck.meta, "department", "") or "").strip()
    raw_aff = (deck.meta.affiliation or "").strip()
    if univ_zh or dept:
        if univ_zh and dept:
            return dept if dept.startswith(univ_zh) else f"{univ_zh} · {dept}"
        return univ_zh or dept
    if raw_aff in (
        "",
        "School of Pharmaceutical Sciences",
        "Department of Medicinal Chemistry",
        "药学院计算与合成实验室",
        "科研实验课题组",
    ):
        return ""
    return raw_aff


def _build_meta_items(author: str, advisor: str, major_lbl: str, date_str: str) -> List[Tuple[str, str]]:
    """Unified cover & closing metadata tuples: (icon_char, '标签：值'), omitting empty fields."""
    out: List[Tuple[str, str]] = []
    if author:
        out.append(("人", f"汇报人：{author}"))
    if advisor:
        out.append(("师", f"导师：{advisor}"))
    if major_lbl:
        out.append(("题", f"方向：{major_lbl}"))
    if date_str:
        out.append(("期", f"日期：{date_str}"))
    return out


def _deck_major(deck: DeckSpec, disc) -> str:
    mj = (getattr(deck.meta, "major_label", None) or "").strip()
    return mj


def _cover_meta_fields(spec: SlideSpec, deck: DeckSpec) -> Tuple[str, str, str, str, str, str]:
    title = (deck.meta.deck_title or spec.title or "汇报演示").strip()
    raw_sub = (deck.meta.deck_subtitle or spec.takeaway or "").strip()
    if raw_sub in ("Scientific Mechanisms, Characterization & Quantitative Insights", "THESIS DEFENSE AND PROPOSAL REPORT PRESENTATION"):
        raw_sub = ""
    raw_author = (deck.meta.author or "").strip()
    author = "" if raw_author in ("Researcher", "汇报人") else raw_author
    affiliation = _resolve_affiliation(deck)
    advisor = (deck.meta.advisor or "").strip()
    date_str = (deck.meta.date_str or "").strip()
    return title, raw_sub, author, affiliation, advisor, date_str


def _univ_en_line(deck: DeckSpec) -> str:
    return (getattr(deck.meta, "university_en", "") or "").strip()[:72]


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
    ea_f: str = "Noto Sans SC",
    lat_f: str = "Inter",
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

    mono_scale = 13.8 if len(monogram) >= 4 else (16.2 if len(monogram) == 3 else 20.0)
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
    """Suite 1 Cover: Editorial alabaster museum stage + architectural inset frame + refined metadata bar."""
    ea_f, lat_f = _fonts(deck)
    head_ea, head_lat = _heading_fonts(deck)
    disc = get_discipline(getattr(deck.meta, "discipline", None))
    mono = _deck_monogram(deck, disc)
    major_lbl = _deck_major(deck, disc)
    title, subtitle, author, affiliation, advisor, date_str = _cover_meta_fields(spec, deck)
    scen_txt = _resolve_scenario_label(deck, title)

    add_rect(slide, 0.0, 0.0, 13.333, 5.96, fill_hex="#FFFFFF", name="L2_cov_white_stage")
    add_rounded_box(slide, 0.36, 0.24, 12.61, 5.44, fill_hex="#FFFFFF", border_hex="#DCE2EA", border_pt=0.75, radius=0.02, name="L2_cov_arch_frame")
    add_rect(slide, 0.0, 5.96, 13.333, 0.08, fill_hex=pal.s2, name="L2_cov_divider_strip")
    add_rect(slide, 0.0, 6.04, 13.333, 1.46, fill_hex=pal.s1, name="L2_cov_bottom_bar")

    for mi in range(3):
        add_rect(slide, 0.62, 0.48 + mi * 0.08, 0.26, 0.028, fill_hex=pal.s1, name=f"L2_cov_menu_rule_{mi}")
    if affiliation:
        _add_vector_crest(slide, 9.26, 0.60, 0.46, pal.s1, ea_f=ea_f, lat_f=lat_f, monogram=mono, name_prefix="L2_cov_crest")
        add_box_text(
            slide, 9.58, 0.34, 3.16, 0.36,
            affiliation, size_pt=14.5, bold=True, color_hex=pal.s1,
            align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, name="L3_cov_affil", ea_font=ea_f, latin_font=lat_f,
        )
    univ_en = _univ_en_line(deck)
    if univ_en:
        add_box_text(
            slide, 9.58, 0.70, 3.16, 0.24,
            univ_en, size_pt=9.5, bold=False, color_hex="#64748B",
            align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, line_spacing=1.0,
            name="L3_footer_univ_en", ea_font=ea_f, latin_font=lat_f,
        )

    add_box_text(
        slide, 2.40, 1.24, 8.53, 0.38,
        scen_txt, size_pt=14.5, bold=True, color_hex=pal.s2,
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_cov_scen_lbl", ea_font=ea_f, latin_font=lat_f,
    )
    add_box_text(
        slide, 0.90, 1.82, 11.53, 1.32,
        title, size_pt=_adaptive_cover_title_pt(title, 38.0), bold=True, color_hex=pal.s1,
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.18,
        name="L3_cov_title", ea_font=head_ea, latin_font=head_lat,
    )
    add_line(slide, 4.40, 3.30, 8.93, 3.30, color_hex=pal.s2, width_pt=1.0)
    if subtitle:
        add_box_text(
            slide, 1.60, 3.48, 10.13, 0.68,
            subtitle, size_pt=14.0, bold=False, color_hex="#5A6577",
            align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.TOP, line_spacing=1.24,
            name="L3_cov_sub", ea_font=ea_f, latin_font=lat_f,
        )

    # Understated architectural hairline-divided metadata strip inside lower band
    cols = [lbl for _, lbl in _build_meta_items(author, advisor, major_lbl, date_str)]
    if cols:
        cw = min(3.20, 11.40 / len(cols))
        start_x = 6.667 - (len(cols) * cw) * 0.5
        for idx, lbl in enumerate(cols):
            px = start_x + idx * cw
            if idx > 0:
                add_line(slide, px - 0.06, 6.50, px - 0.06, 7.02, color_hex=blend_with_white(pal.s1, 0.45), width_pt=0.75)
            add_box_text(
                slide, px + 0.04, 6.46, cw - 0.14, 0.60,
                lbl, size_pt=14.0, bold=False, color_hex="#FFFFFF",
                align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
                name=f"L3_cov_meta_{idx}", ea_font=ea_f, latin_font=lat_f,
            )


def _build_cover_floating_rounded_hero_card(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette) -> None:
    """Suite 2 Cover: Matte desaturated base + elevated architectural white card + structured 2x2 metadata."""
    ea_f, lat_f = _fonts(deck)
    head_ea, head_lat = _heading_fonts(deck)
    disc = get_discipline(getattr(deck.meta, "discipline", None))
    mono = _deck_monogram(deck, disc)
    major_lbl = _deck_major(deck, disc)
    title, subtitle, author, affiliation, advisor, date_str = _cover_meta_fields(spec, deck)
    scen_txt = _resolve_scenario_label(deck, title)

    add_rect(slide, 0.0, 5.10, 13.333, 2.40, fill_hex=pal.s1, name="L2_cov_bot_band")
    add_rect(slide, 0.0, 5.10, 13.333, 0.05, fill_hex=pal.s2, name="L2_cov_bot_trim")
    add_rounded_box(slide, 0.0, 0.0, 13.333, 5.36, fill_hex="#FFFFFF", border_hex=None, radius=0.075, name="L2_cov_top_rounded_stage")

    # Signature 02 dual-diamond emblem at top-left (solid primary + hollow accent diamond)
    add_polygon(
        slide,
        [(0.62, 0.42), (0.76, 0.56), (0.62, 0.70), (0.48, 0.56)],
        fill_hex=pal.s1, border_hex=None, name="L2_cov_dia_solid",
    )
    add_polygon(
        slide,
        [(0.84, 0.45), (0.95, 0.56), (0.84, 0.67), (0.73, 0.56)],
        fill_hex="#FFFFFF", border_hex=pal.s2, border_pt=1.5, name="L2_cov_dia_ring",
    )
    if affiliation:
        _add_vector_crest(slide, 9.26, 0.56, 0.46, pal.s1, ea_f=ea_f, lat_f=lat_f, monogram=mono, name_prefix="L2_cov_crest")
        add_box_text(
            slide, 9.58, 0.30, 3.24, 0.36,
            affiliation, size_pt=14.5, bold=True, color_hex=pal.s1,
            align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, name="L3_cov_affil", ea_font=ea_f, latin_font=lat_f,
        )
    univ_en = _univ_en_line(deck)
    if univ_en:
        add_box_text(
            slide, 9.58, 0.66, 3.24, 0.24,
            univ_en, size_pt=9.5, bold=False, color_hex="#64748B",
            align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, line_spacing=1.0,
            name="L3_footer_univ_en", ea_font=ea_f, latin_font=lat_f,
        )

    add_box_text(
        slide, 2.00, 1.32, 9.33, 0.42,
        scen_txt, size_pt=16.5, bold=True, color_hex=pal.s2,
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_cov_scen_lbl", ea_font=ea_f, latin_font=lat_f,
    )
    add_box_text(
        slide, 0.85, 1.88, 11.63, 1.24,
        title, size_pt=_adaptive_cover_title_pt(title, 38.0), bold=True, color_hex=pal.s1,
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.15,
        name="L3_cov_title", ea_font=head_ea, latin_font=head_lat,
    )
    if subtitle:
        add_box_text(
            slide, 1.20, 3.24, 10.93, 0.42,
            subtitle, size_pt=14.0, bold=False, color_hex="#5A6577",
            align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_cov_sub", ea_font=ea_f, latin_font=lat_f,
        )
    add_line(slide, 3.60, 3.92, 6.46, 3.92, color_hex=blend_with_white(pal.s1, 0.62), width_pt=0.9)
    add_polygon(
        slide,
        [(6.6665, 3.83), (6.7565, 3.92), (6.6665, 4.01), (6.5765, 3.92)],
        fill_hex=pal.s1, border_hex=None, name="L2_cov_dia_center",
    )
    add_line(slide, 6.87, 3.92, 9.73, 3.92, color_hex=blend_with_white(pal.s1, 0.62), width_pt=0.9)

    items_s2 = _build_meta_items(author, advisor, major_lbl, date_str)
    coords_s2 = [(2.78, 5.74), (7.12, 5.74), (2.78, 6.44), (7.12, 6.44)]
    for idx, (_ico, lbl) in enumerate(items_s2):
        mx, my = coords_s2[idx]
        add_rect(slide, mx + 0.06, my + 0.04, 0.045, 0.28, fill_hex=blend_with_white(pal.s1, 0.72), name=f"L2_cov_bar_{idx}")
        add_box_text(slide, mx + 0.22, my - 0.02, 3.92, 0.40, lbl, size_pt=14.5, bold=False, color_hex="#FFFFFF", align=PP_ALIGN.LEFT, name=f"L3_cov_meta_{idx}", ea_font=ea_f, latin_font=lat_f)


def _build_cover_top_bottom_bands_framed(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette) -> None:
    """Suite 3 Cover: Matte dusty-rosewood top hero w/ architectural inset ivory hairline frame + clean lower metadata."""
    ea_f, lat_f = _fonts(deck)
    head_ea, head_lat = _heading_fonts(deck)
    disc = get_discipline(getattr(deck.meta, "discipline", None))
    mono = _deck_monogram(deck, disc)
    major_lbl = _deck_major(deck, disc)
    title, subtitle, author, affiliation, advisor, date_str = _cover_meta_fields(spec, deck)
    scen_txt = _resolve_scenario_label(deck, title)

    add_rect(slide, 0.0, 0.0, 13.333, 5.20, fill_hex=pal.s1, name="L2_cov_top_hero")
    # Signature inset pale-ivory monograph hairline frame
    add_rounded_box(slide, 0.44, 0.34, 12.45, 4.52, fill_hex=None, border_hex=blend_with_white(pal.s1, 0.60), border_pt=0.75, radius=0.015, name="L2_cov_inset_frame")
    add_rect(slide, 0.0, 5.20, 13.333, 0.06, fill_hex="#FFFFFF", name="L2_cov_gap_w")
    add_rect(slide, 0.0, 5.26, 13.333, 0.06, fill_hex=pal.s2, name="L2_cov_gap_line")
    add_rect(slide, 0.0, 5.32, 13.333, 2.18, fill_hex="#FFFFFF", name="L2_cov_bot_white")

    if affiliation:
        _add_vector_crest(slide, 6.667, 1.06, 0.88, "#FFFFFF", ea_f=ea_f, lat_f=lat_f, monogram=mono, name_prefix="L2_cov_crest")
    add_box_text(
        slide, 2.00, 1.72, 9.33, 0.42,
        scen_txt, size_pt=17.0, bold=False, color_hex=blend_with_white(pal.s1, 0.85),
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_cov_scen_lbl", ea_font=ea_f, latin_font=lat_f,
    )
    add_box_text(
        slide, 0.90, 2.26, 11.53, 1.24,
        title, size_pt=_adaptive_cover_title_pt(title, 38.0), bold=True, color_hex="#FFFFFF",
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.15,
        name="L3_cov_title", ea_font=head_ea, latin_font=head_lat,
    )
    if subtitle:
        add_box_text(
            slide, 1.40, 3.68, 10.53, 0.42,
            subtitle[:64], size_pt=14.0, bold=False, color_hex=blend_with_white(pal.s1, 0.78),
            align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_cov_sub", ea_font=ea_f, latin_font=lat_f,
        )
    univ_en = _univ_en_line(deck)
    aff_line_s3 = f"{affiliation}  |  {univ_en}" if (affiliation and univ_en) else (affiliation or univ_en)
    if aff_line_s3:
        add_box_text(
            slide, 1.80, 4.24, 9.73, 0.32,
            aff_line_s3, size_pt=11.0, bold=False, color_hex=blend_with_white(pal.s1, 0.86),
            align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_footer_univ_en", ea_font=ea_f, latin_font=lat_f,
        )

    cols = [lbl for _, lbl in _build_meta_items(author, advisor, major_lbl, date_str)]
    if cols:
        cw = min(2.90, 11.40 / len(cols))
        start_x = 6.667 - (len(cols) * cw) * 0.5
        for idx, txt in enumerate(cols):
            cx = start_x + idx * cw
            add_rect(slide, cx, 6.26, 0.04, 0.30, fill_hex=pal.s1, name=f"L2_cov_bar_{idx}")
            add_box_text(
                slide, cx + 0.14, 6.18, cw - 0.18, 0.46,
                txt, size_pt=14.5, bold=False, color_hex="#242E3C",
                align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_cov_meta_{idx}", ea_font=ea_f, latin_font=lat_f,
            )


def _build_cover_left_aligned_rounded_panel(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette) -> None:
    """Suite 4 Cover: Magazine editorial cover — crisp white header + matte eucalyptus band w/ soft 2026 watermark."""
    ea_f, lat_f = _fonts(deck)
    head_ea, head_lat = _heading_fonts(deck)
    disc = get_discipline(getattr(deck.meta, "discipline", None))
    mono = _deck_monogram(deck, disc)
    major_lbl = _deck_major(deck, disc)
    title, subtitle, author, affiliation, advisor, date_str = _cover_meta_fields(spec, deck)

    add_rect(slide, 0.0, 0.0, 13.333, 0.96, fill_hex="#FFFFFF", name="L2_cov_top_white")
    add_rect(slide, 0.0, 0.96, 13.333, 3.24, fill_hex=pal.s1, name="L2_cov_mid_band")
    add_rect(slide, 0.0, 4.20, 13.333, 0.06, fill_hex=pal.s2, name="L2_cov_mid_trim")
    add_rect(slide, 0.0, 4.26, 13.333, 3.24, fill_hex="#FFFFFF", name="L2_cov_bot_white")
    add_rect(slide, 0.98, 0.45, 0.44, 0.045, fill_hex=pal.s1, name="L2_cov_top_rule")

    if affiliation:
        _add_vector_crest(slide, 9.26, 0.48, 0.46, pal.s1, ea_f=ea_f, lat_f=lat_f, monogram=mono, name_prefix="L2_cov_crest")
        add_box_text(
            slide, 9.58, 0.22, 3.24, 0.36,
            affiliation, size_pt=14.5, bold=True, color_hex=pal.s1,
            align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, name="L3_cov_affil", ea_font=ea_f, latin_font=lat_f,
        )
    univ_en = _univ_en_line(deck)
    if univ_en:
        add_box_text(
            slide, 9.58, 0.58, 3.24, 0.24,
            univ_en, size_pt=9.5, bold=False, color_hex="#64748B",
            align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, line_spacing=1.0,
            name="L3_footer_univ_en", ea_font=ea_f, latin_font=lat_f,
        )

    add_box_text(
        slide, 0.98, 1.32, 8.20, 2.38,
        title, size_pt=_adaptive_cover_title_pt(title, 36.0), bold=True, color_hex="#FFFFFF",
        align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.18,
        name="L3_cov_title", ea_font=head_ea, latin_font=head_lat,
    )
    add_box_text(
        slide, 9.30, 2.66, 3.16, 1.08,
        "2026", size_pt=56.0, bold=True, color_hex=blend_with_white(pal.s1, 0.30),
        align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.BOTTOM, line_spacing=0.95,
        name="L3_cov_year", ea_font=head_ea, latin_font=head_lat,
    )

    if subtitle:
        add_rect(slide, 1.02, 4.68, 0.05, 0.88, fill_hex=pal.s1, name="L2_cov_abs_rule")
        add_box_text(
            slide, 1.24, 4.64, 11.10, 0.96,
            subtitle,
            size_pt=14.5, bold=False, color_hex="#334155",
            align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.35,
            name="L3_cov_sub", ea_font=ea_f, latin_font=lat_f,
        )

    add_line(slide, 1.02, 6.02, 12.31, 6.02, color_hex="#DCE2EA", width_pt=0.75)
    cols = [lbl for _, lbl in _build_meta_items(author, advisor, major_lbl, date_str)]
    if cols:
        cw = min(2.90, 11.29 / len(cols))
        start_x = 1.02
        for idx, lbl in enumerate(cols):
            px = start_x + idx * cw
            add_box_text(slide, px, 6.24, cw - 0.12, 0.44, lbl, size_pt=14.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.LEFT, name=f"L3_cov_meta_{idx}", ea_font=ea_f, latin_font=lat_f)


def _build_cover_chevron_v_cut_banner(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette) -> None:
    """Suite 5 Cover: Obsidian-slate curved arch dome w/ warm champagne-bronze rim + clean typographic footer."""
    ea_f, lat_f = _fonts(deck)
    head_ea, head_lat = _heading_fonts(deck)
    disc = get_discipline(getattr(deck.meta, "discipline", None))
    mono = _deck_monogram(deck, disc)
    major_lbl = _deck_major(deck, disc)
    title, subtitle, author, affiliation, advisor, date_str = _cover_meta_fields(spec, deck)
    scen_txt = _resolve_scenario_label(deck, title)

    add_rect(slide, 0.0, 0.0, 13.333, 7.50, fill_hex="#FFFFFF", name="L2_cov_canvas_bg")
    _add_freeform_polygon(slide, _arch_dome_rim_pts(3.62, 4.92, thickness=0.10), fill_hex=pal.s2, border_hex=None, name="L2_cov_arch_rim")
    _add_freeform_polygon(slide, _arch_dome_polygon_pts(3.62, 4.92), fill_hex=pal.s1, border_hex=None, name="L2_cov_arch_dome")

    if affiliation:
        _add_vector_crest(slide, 6.667, 0.94, 0.88, "#FFFFFF", ea_f=ea_f, lat_f=lat_f, monogram=mono, name_prefix="L2_cov_crest")
    add_box_text(
        slide, 2.00, 1.58, 9.33, 0.42,
        scen_txt, size_pt=17.0, bold=False, color_hex=blend_with_white(pal.s1, 0.82),
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_cov_scen_lbl", ea_font=ea_f, latin_font=lat_f,
    )
    add_box_text(
        slide, 0.90, 2.08, 11.53, 1.24,
        title, size_pt=_adaptive_cover_title_pt(title, 38.0), bold=True, color_hex="#FFFFFF",
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.15,
        name="L3_cov_title", ea_font=head_ea, latin_font=head_lat,
    )
    if subtitle:
        add_box_text(
            slide, 1.40, 3.44, 10.53, 0.42,
            subtitle[:64], size_pt=14.0, bold=False, color_hex=blend_with_white(pal.s1, 0.78),
            align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_cov_sub", ea_font=ea_f, latin_font=lat_f,
        )

    cols = [lbl for _, lbl in _build_meta_items(author, advisor, major_lbl, date_str)]
    if cols:
        cw = min(3.10, 11.44 / len(cols))
        start_x = 6.667 - (len(cols) * cw) * 0.5
        for idx, lbl in enumerate(cols):
            px = start_x + idx * cw
            if idx > 0:
                add_line(slide, px - 0.06, 5.64, px - 0.06, 6.02, color_hex="#CBD5E1", width_pt=0.75)
            add_box_text(slide, px + 0.04, 5.58, cw - 0.14, 0.48, lbl, size_pt=14.5, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, name=f"L3_cov_meta_{idx}", ea_font=ea_f, latin_font=lat_f)

    univ_en = _univ_en_line(deck)
    note_s5 = f"{affiliation} · {univ_en}" if (affiliation and univ_en) else (affiliation or univ_en)
    if note_s5:
        add_box_text(
            slide, 1.60, 6.32, 10.13, 0.58,
            note_s5,
            size_pt=14.0, bold=False, color_hex="#5A6577",
            align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.22,
            name="L3_cov_note", ea_font=ea_f, latin_font=lat_f,
        )


_COVER_DISPATCH = {
    CoverTemplateId.hero_band_bottom_bar: _build_cover_hero_band_bottom_bar,
    CoverTemplateId.floating_rounded_hero_card: _build_cover_floating_rounded_hero_card,
    CoverTemplateId.top_bottom_bands_framed: _build_cover_top_bottom_bands_framed,
    CoverTemplateId.left_aligned_rounded_panel: _build_cover_left_aligned_rounded_panel,
    CoverTemplateId.chevron_v_cut_banner: _build_cover_chevron_v_cut_banner,
}


def _build_cover_swiss_pure_white(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette) -> None:
    """Swiss/Nature pure-white frameless cover — zero solid black banner occlusion, crisp double rules."""
    ea_f, lat_f = _fonts(deck)
    head_ea, head_lat = _heading_fonts(deck)
    disc = get_discipline(getattr(deck.meta, "discipline", None))
    major_lbl = _deck_major(deck, disc)
    title, subtitle, author, affiliation, advisor, date_str = _cover_meta_fields(spec, deck)
    scen_txt = _resolve_scenario_label(deck, title)
    accent = pal.alert if _hex_luma(pal.s1) < 42.0 and pal.alert else pal.s1
    sec_col = pal.s2 if pal.s2 and pal.s2.upper() != "#FFFFFF" else "#3C5488"

    add_rect(slide, 0.0, 0.0, 13.333, 7.50, fill_hex="#FFFFFF", name="L2_cov_white_stage")
    add_rect(slide, 0.78, 0.62, 0.92, 0.055, fill_hex=accent, name="L2_cov_top_accent")
    add_line(slide, 1.70, 0.65, 12.55, 0.65, color_hex="#E5E7EB", width_pt=0.75)

    add_box_text(
        slide, 0.78, 0.92, 5.20, 0.38,
        scen_txt, size_pt=14.0, bold=True, color_hex=accent,
        align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, name="L3_cov_scen_lbl", ea_font=ea_f, latin_font=lat_f,
    )
    if affiliation:
        add_box_text(
            slide, 6.40, 0.92, 6.15, 0.38,
            affiliation, size_pt=14.0, bold=False, color_hex="#4A4A46",
            align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE, name="L3_cov_affil", ea_font=ea_f, latin_font=lat_f,
        )

    add_box_text(
        slide, 0.78, 1.96, 9.60, 1.92,
        title, size_pt=_adaptive_cover_title_pt(title, 38.0), bold=True, color_hex="#0F0F0F",
        align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.22,
        name="L3_cov_title", ea_font=head_ea, latin_font=head_lat,
    )
    add_line(slide, 0.78, 4.08, 3.40, 4.08, color_hex=accent, width_pt=1.5)
    if subtitle:
        add_box_text(
            slide, 0.78, 4.30, 9.20, 0.86,
            subtitle, size_pt=15.0, bold=False, color_hex="#4A4A46",
            align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, line_spacing=1.35,
            name="L3_cov_sub", ea_font=ea_f, latin_font=lat_f,
        )

    # Minimal right-side stepped NPG bar motif (zero interference with title safe zone)
    bar_cols = ["#E5E7EB", "#CBD5E1", sec_col, accent]
    bar_hs = [0.62, 1.04, 1.52, 2.08]
    for bi, (bc, bh) in enumerate(zip(bar_cols, bar_hs)):
        bx = 10.92 + bi * 0.40
        add_rect(slide, bx, 5.18 - bh, 0.24, bh, fill_hex=bc, name=f"L2_cov_motif_{bi}")
    add_line(slide, 10.82, 5.18, 12.55, 5.18, color_hex="#0F0F0F", width_pt=0.75)

    # Classic double-rule footer divider
    add_line(slide, 0.78, 5.88, 12.55, 5.88, color_hex="#0F0F0F", width_pt=1.5)
    add_line(slide, 0.78, 5.95, 12.55, 5.95, color_hex="#D1D5DB", width_pt=0.75)

    cols = [lbl for _, lbl in _build_meta_items(author, advisor, major_lbl, date_str)]
    if cols:
        cw = min(3.20, 11.77 / len(cols))
        for idx, lbl in enumerate(cols):
            px = 0.78 + idx * cw
            add_box_text(
                slide, px, 6.18, cw - 0.16, 0.44,
                lbl, size_pt=14.0, bold=False, color_hex="#4A4A46",
                align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE,
                name=f"L3_cov_meta_{idx}", ea_font=ea_f, latin_font=lat_f,
            )


def build_v5_cover_slide(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette) -> bool:
    """Render any of the 5 theme-adaptive cover templates, V8.1 Suites 06/07/08/10, Flagship 09, Atelier, or Swiss pure-white cover."""
    from .v8_suites_builder import build_v8_cover_slide
    if build_v8_cover_slide(slide, spec, deck, pal):
        return True
    from .flagship_layouts import build_flagship_cover_slide
    if build_flagship_cover_slide(slide, spec, deck, pal):
        return True
    from .theme_atelier import build_atelier_cover_slide
    if build_atelier_cover_slide(slide, spec, deck, pal):
        return True
    if _should_use_swiss_pure_white_cover(deck, pal):
        _build_cover_swiss_pure_white(slide, spec, deck, pal)
        return True
    tpl = deck.meta.cover_template or CoverTemplateId.hero_band_bottom_bar
    builder = _COVER_DISPATCH.get(tpl, _build_cover_hero_band_bottom_bar)
    builder(slide, spec, deck, pal)
    return True


# ---------------------------------------------------------------------------
# 5 Distinct Part Divider Slides (过渡页)
# ---------------------------------------------------------------------------

def build_v5_part_divider_slide(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette) -> bool:
    """Render 5 pack-differentiated Part Dividers faithful to the 5 reference PDF suites, V8.1 Suites 06/07/08/10, Flagship 09, plus Atelier."""
    from .v8_suites_builder import build_v8_divider_slide
    if build_v8_divider_slide(slide, spec, deck, pal):
        return True
    from .flagship_layouts import build_flagship_divider_slide
    if build_flagship_divider_slide(slide, spec, deck, pal):
        return True
    from .theme_atelier import build_atelier_divider_slide
    if build_atelier_divider_slide(slide, spec, deck, pal):
        return True
    if deck.meta.cover_template is None and deck.meta.design_style == DesignStyle.zero_fill_frameless:
        return False

    ea_f, lat_f = _fonts(deck)
    head_ea, head_lat = _heading_fonts(deck)
    roles = pal.slide_roles()
    disc = get_discipline(getattr(deck.meta, "discipline", None))
    aff_div = _resolve_affiliation(deck)
    clean_div_t = _clean_div_title(spec.title)

    p_num = _parse_part_number(spec)
    num_str = f"{p_num:02d}"
    part_pill_txt = _PART_WORDS.get(p_num, f"PART {num_str}")
    sub_txt = (spec.takeaway or "").strip()
    div_desc_txt = sub_txt if sub_txt else f"{clean_div_t} · 核心要点与数据"
    chips = (spec.figure_chips or [])[:3]
    pack = getattr(deck.meta, "template_pack_id", TemplatePackId.editorial_precision)

    # Suite 2 (极简双菱底弧版 · Today's PDF #1 P4): Left segmented vertical bar with white center cutout
    if pack == TemplatePackId.modular_defense:
        add_rect(slide, 0.0, 0.0, 3.45, 2.24, fill_hex=pal.s1, name="L2_div_left_top")
        add_rect(slide, 0.0, 2.24, 3.45, 3.02, fill_hex="#FFFFFF", name="L2_div_left_mid_cutout")
        add_rect(slide, 0.0, 5.26, 3.45, 2.24, fill_hex=pal.s1, name="L2_div_left_bot")
        add_box_text(slide, 0.25, 2.50, 2.95, 2.50, f"PART\n{part_pill_txt.split()[-1]}", size_pt=38.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.22, name="L3_div_part_pill", ea_font=ea_f, latin_font=lat_f)

        if aff_div:
            _add_vector_crest(slide, 9.40, 0.56, 0.50, pal.s1, ea_f=ea_f, lat_f=lat_f, monogram=_deck_monogram(deck, disc), name_prefix="L2_div_crest")
            add_box_text(slide, 9.74, 0.34, 3.22, 0.44, aff_div, size_pt=15.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.LEFT, name="L3_div_affil", ea_font=ea_f, latin_font=lat_f)

        add_box_text(slide, 4.35, 2.36, 1.15, 0.90, num_str, size_pt=40.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.LEFT, name="L3_div_num", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 5.56, 2.36, 7.20, 0.90, clean_div_t, size_pt=_adaptive_cover_title_pt(clean_div_t, 36.0), bold=True, color_hex=pal.s1, align=PP_ALIGN.LEFT, name="L3_div_title", ea_font=head_ea, latin_font=head_lat)
        if sub_txt:
            add_box_text(slide, 5.56, 3.30, 7.20, 0.44, sub_txt, size_pt=15.5, bold=False, color_hex=pal.ink, align=PP_ALIGN.LEFT, name="L3_div_sub", ea_font=ea_f, latin_font=lat_f)
        for idx, ch_txt in enumerate(chips):
            cy = 4.02 + idx * 0.56
            add_box_text(slide, 5.56, cy, 6.80, 0.46, f"•   {ch_txt}", size_pt=17.5, bold=False, color_hex=pal.ink, align=PP_ALIGN.LEFT, name=f"L3_div_chip_{idx}", ea_font=ea_f, latin_font=lat_f)
        return True

    # Suite 3 (梯形悬垂横幅版 · Today's PDF #2 P4): Pure white + double-bordered hero band + lower 3 bullets
    if pack == TemplatePackId.executive_minimal:
        if aff_div:
            _add_vector_crest(slide, 9.40, 0.56, 0.50, pal.s1, ea_f=ea_f, lat_f=lat_f, monogram=_deck_monogram(deck, disc), name_prefix="L2_div_crest")
            add_box_text(slide, 9.74, 0.34, 3.22, 0.44, aff_div, size_pt=15.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.LEFT, name="L3_div_affil", ea_font=ea_f, latin_font=lat_f)

        add_rect(slide, 0.0, 1.32, 13.333, 0.08, fill_hex=pal.s4, name="L2_div_top_rim")
        add_rect(slide, 0.0, 1.44, 13.333, 4.30, fill_hex=pal.s1, name="L2_div_hero_band")
        add_rect(slide, 0.0, 5.78, 13.333, 0.08, fill_hex=pal.s4, name="L2_div_bot_rim")

        add_box_text(slide, 3.50, 1.66, 6.33, 0.90, f"PART {num_str}", size_pt=48.0, bold=False, color_hex=blend_with_white(pal.s3, 0.25), align=PP_ALIGN.CENTER, name="L2_div_watermark_num", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 1.00, 2.66, 11.33, 1.10, clean_div_t, size_pt=_adaptive_cover_title_pt(clean_div_t, 40.0), bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, name="L3_div_title", ea_font=head_ea, latin_font=head_lat)
        add_box_text(slide, 2.00, 4.02, 9.33, 0.96, div_desc_txt, size_pt=14.5, bold=False, color_hex="#E2E8F0", align=PP_ALIGN.CENTER, line_spacing=1.30, name="L3_div_desc", ea_font=ea_f, latin_font=lat_f)

        for idx, ch_txt in enumerate(chips):
            cx = 2.65 + idx * 2.85
            add_box_text(slide, cx, 6.26, 2.60, 0.46, f"•  {ch_txt}", size_pt=16.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, name=f"L3_div_chip_{idx}", ea_font=ea_f, latin_font=lat_f)
        return True

    # Suite 4 (2026 刊印标签版 · Today's PDF #3 P4): Non-overlapping 01 above PART ONE pill
    if pack == TemplatePackId.journal_2026_tabs:
        for mi in range(3):
            add_rect(slide, 0.38, 0.40 + mi * 0.09, 0.28, 0.035, fill_hex=pal.s1, name=f"L2_div_menu_rule_{mi}")
        if aff_div:
            _add_vector_crest(slide, 9.40, 0.56, 0.50, pal.s1, ea_f=ea_f, lat_f=lat_f, monogram=_deck_monogram(deck, disc), name_prefix="L2_div_crest")
            add_box_text(slide, 9.74, 0.34, 3.22, 0.44, aff_div, size_pt=15.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.LEFT, name="L3_div_affil", ea_font=ea_f, latin_font=lat_f)

        add_box_text(slide, 5.16, 1.12, 3.00, 0.92, num_str, size_pt=54.0, bold=True, color_hex=blend_with_white(pal.s3, 0.46), align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.0, name="L2_div_watermark_num", ea_font=ea_f, latin_font=lat_f)
        add_rounded_box(slide, 5.56, 2.20, 2.21, 0.40, fill_hex="#F2F4F7", border_hex=None, radius=0.45, name="L2_div_part_pill")
        add_box_text(slide, 5.56, 2.20, 2.21, 0.40, part_pill_txt, size_pt=14.5, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_div_part_pill", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 1.20, 2.86, 10.93, 1.04, clean_div_t, size_pt=_adaptive_cover_title_pt(clean_div_t, 40.0), bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, name="L3_div_title", ea_font=head_ea, latin_font=head_lat)
        if sub_txt and sub_txt.strip() not in (div_desc_txt or ""):
            add_box_text(slide, 1.80, 4.02, 9.73, 0.42, sub_txt[:68], size_pt=14.0, bold=False, color_hex=pal.s2, align=PP_ALIGN.CENTER, name="L3_div_sub", ea_font=ea_f, latin_font=lat_f)
        for idx, ch_txt in enumerate(chips):
            cx = 2.65 + idx * 2.85
            add_box_text(slide, cx, 4.72, 2.60, 0.42, f"•  {ch_txt}", size_pt=15.0, bold=True, color_hex=pal.ink, align=PP_ALIGN.CENTER, name=f"L3_div_chip_{idx}", ea_font=ea_f, latin_font=lat_f)

        add_rect(slide, 0.0, 5.88, 13.333, 0.14, fill_hex=blend_with_white(pal.s3, 0.52), name="L2_div_bot_rim")
        add_rect(slide, 0.0, 6.02, 13.333, 1.48, fill_hex=pal.s1, name="L2_div_bot_band")
        add_box_text(slide, 2.00, 6.26, 9.33, 0.96, div_desc_txt, size_pt=14.5, bold=False, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, line_spacing=1.28, name="L3_div_desc", ea_font=ea_f, latin_font=lat_f)
        return True

    # Suite 5 (穹顶弧线侧边栏版 · Today's PDF #4 P4): Non-overlapping 01 above PART ONE pill
    if pack == TemplatePackId.sidebar_arch_curve:
        for mi in range(3):
            add_rect(slide, 0.38, 0.40 + mi * 0.09, 0.28, 0.035, fill_hex=pal.s1, name=f"L2_div_menu_rule_{mi}")
        if aff_div:
            _add_vector_crest(slide, 9.40, 0.56, 0.50, pal.s1, ea_f=ea_f, lat_f=lat_f, monogram=_deck_monogram(deck, disc), name_prefix="L2_div_crest")
            add_box_text(slide, 9.74, 0.34, 3.22, 0.44, aff_div, size_pt=15.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.LEFT, name="L3_div_affil", ea_font=ea_f, latin_font=lat_f)

        add_box_text(slide, 5.16, 1.12, 3.00, 0.92, num_str, size_pt=54.0, bold=True, color_hex=blend_with_white(pal.s3, 0.46), align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.0, name="L2_div_watermark_num", ea_font=ea_f, latin_font=lat_f)
        add_rounded_box(slide, 5.56, 2.20, 2.21, 0.40, fill_hex="#F2F4F7", border_hex=None, radius=0.45, name="L2_div_part_pill")
        add_box_text(slide, 5.56, 2.20, 2.21, 0.40, part_pill_txt, size_pt=14.5, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_div_part_pill", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 1.20, 2.86, 10.93, 1.04, clean_div_t, size_pt=_adaptive_cover_title_pt(clean_div_t, 40.0), bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, name="L3_div_title", ea_font=head_ea, latin_font=head_lat)
        if sub_txt and sub_txt.strip() not in (div_desc_txt or ""):
            add_box_text(slide, 1.80, 4.02, 9.73, 0.42, sub_txt[:68], size_pt=14.0, bold=False, color_hex=pal.s2, align=PP_ALIGN.CENTER, name="L3_div_sub", ea_font=ea_f, latin_font=lat_f)
        for idx, ch_txt in enumerate(chips):
            cx = 2.65 + idx * 2.85
            add_box_text(slide, cx, 4.66, 2.60, 0.42, f"•  {ch_txt}", size_pt=15.0, bold=True, color_hex=pal.ink, align=PP_ALIGN.CENTER, name=f"L3_div_chip_{idx}", ea_font=ea_f, latin_font=lat_f)

        _add_freeform_polygon(slide, _cusp_footer_rim_pts(5.06, 5.92, lift=0.09), fill_hex=blend_with_white(pal.s3, 0.52), border_hex=None, name="L2_div_cusp_rim")
        _add_freeform_polygon(slide, _cusp_footer_polygon_pts(5.06, 5.92), fill_hex=pal.s1, border_hex=None, name="L2_div_cusp_footer")
        add_box_text(slide, 2.20, 6.22, 8.93, 0.98, div_desc_txt, size_pt=14.5, bold=False, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, line_spacing=1.28, name="L3_div_desc", ea_font=ea_f, latin_font=lat_f)
        return True

    # Suite 1 (开题答辩 · 典藏蓝): Crisp #FFFFFF + Centered Hero Band + separated 01 & PART ONE pill
    deep_emboss = blend_with_white(roles["c3"], 0.30)
    chip_fill = darken_hex(roles["c1"], 0.24)
    chip_border = blend_with_white(roles["c3"], 0.35)

    if aff_div:
        _add_vector_crest(slide, 9.40, 0.56, 0.50, pal.s1, ea_f=ea_f, lat_f=lat_f, monogram=_deck_monogram(deck, disc), name_prefix="L2_div_crest")
        add_box_text(slide, 9.74, 0.34, 3.22, 0.44, aff_div, size_pt=15.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, name="L3_div_affil", ea_font=ea_f, latin_font=lat_f)
    add_rect(slide, 0.0, 1.44, 13.333, 4.31, fill_hex=roles["c1"], name="L2_div_hero_band")
    add_rect(slide, 0.0, 1.40, 13.333, 0.04, fill_hex=pal.s3, name="L2_div_top_rim")
    add_rect(slide, 0.0, 5.75, 13.333, 0.04, fill_hex=pal.s4, name="L2_div_bot_rim")
    add_box_text(slide, 5.36, 1.54, 2.61, 0.74, num_str, size_pt=48.0, bold=True, color_hex=deep_emboss, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.0, name="L2_div_watermark_num", ea_font=ea_f, latin_font=lat_f)
    add_rounded_box(slide, 5.56, 2.38, 2.21, 0.38, fill_hex="#FFFFFF", border_hex=None, radius=0.45, name="L2_div_part_pill")
    add_box_text(slide, 5.56, 2.38, 2.21, 0.38, part_pill_txt, size_pt=14.0, bold=True, color_hex=roles["c1"], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.0, name="L3_div_part_pill", ea_font=ea_f, latin_font=lat_f)
    add_box_text(slide, 1.20, 2.94, 10.93, 1.04, clean_div_t, size_pt=_adaptive_cover_title_pt(clean_div_t, 40.0), bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.10, name="L3_div_title", ea_font=head_ea, latin_font=head_lat)
    if sub_txt:
        add_box_text(slide, 1.80, 4.04, 9.73, 0.36, sub_txt[:72], size_pt=14.0, bold=False, color_hex=blend_with_white(pal.s5, 0.38), align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.05, name="L3_div_sub", ea_font=ea_f, latin_font=lat_f)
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
    raw_t = (spec.title or "").strip()
    if not raw_t or raw_t in ("敬请各位老师批评指正！", "感谢聆听 · 敬请指正"):
        c_title = "感谢聆听"
    else:
        c_title = raw_t
    c_sub = "Q & A"
    raw_author = (deck.meta.author or "").strip()
    author = "" if raw_author in ("Researcher", "汇报人") else raw_author
    affiliation = _resolve_affiliation(deck)
    advisor = (deck.meta.advisor or "").strip()
    date_str = (deck.meta.date_str or "").strip()
    return c_title, c_sub, author, affiliation, advisor, date_str


def build_v5_closing_slide(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette) -> bool:
    """Render a Closing slide structurally echoing the active CoverTemplateId & palette."""
    from .v8_suites_builder import build_v8_closing_slide
    if build_v8_closing_slide(slide, spec, deck, pal):
        return True
    from .flagship_layouts import build_flagship_closing_slide
    if build_flagship_closing_slide(slide, spec, deck, pal):
        return True
    from .theme_atelier import build_atelier_closing_slide
    if build_atelier_closing_slide(slide, spec, deck, pal):
        return True
    tpl = deck.meta.cover_template
    if tpl is None:
        if deck.meta.design_style == DesignStyle.zero_fill_frameless:
            return False
        tpl = CoverTemplateId.hero_band_bottom_bar

    ea_f, lat_f = _fonts(deck)
    head_ea, head_lat = _heading_fonts(deck)
    disc = get_discipline(getattr(deck.meta, "discipline", None))
    c_title, c_sub, author, affiliation, advisor, date_str = _closing_fields(spec, deck)
    scen_kicker = _SCENARIO_LABELS.get(deck.meta.scenario.value, "汇报演示")
    major_lbl = _deck_major(deck, disc)
    meta_items = _build_meta_items(author, advisor, major_lbl, date_str)
    meta_labels = [lbl for _, lbl in meta_items]

    if tpl == CoverTemplateId.hero_band_bottom_bar:
        add_rect(slide, 0.0, 0.0, 13.333, 5.92, fill_hex="#FFFFFF", name="L2_cls_white_stage")
        add_rect(slide, 0.0, 5.92, 13.333, 0.12, fill_hex=blend_with_white(pal.s3, 0.48), name="L2_cls_divider")
        add_rect(slide, 0.0, 6.04, 13.333, 1.46, fill_hex=pal.s1, name="L2_cls_bottom_bar")
        for mi in range(3):
            add_rect(slide, 0.38, 0.40 + mi * 0.09, 0.28, 0.035, fill_hex=pal.s1, name=f"L2_cls_menu_{mi}")
        if affiliation:
            _add_vector_crest(slide, 9.40, 0.56, 0.50, pal.s1, ea_f=ea_f, lat_f=lat_f, monogram=_deck_monogram(deck, disc), name_prefix="L2_cls_crest")
            add_box_text(slide, 9.74, 0.34, 3.22, 0.44, affiliation, size_pt=16.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.LEFT, name="L3_cls_affil", ea_font=ea_f, latin_font=lat_f)

        add_box_text(slide, 2.40, 1.54, 8.53, 0.44, scen_kicker, size_pt=17.0, bold=False, color_hex=pal.ink, align=PP_ALIGN.CENTER, name="L3_cls_kicker", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 1.00, 2.08, 11.33, 1.24, c_title, size_pt=42.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, name="L3_cls_title", ea_font=head_ea, latin_font=head_lat)
        add_box_text(slide, 1.60, 3.44, 10.13, 0.48, c_sub, size_pt=18.0, bold=True, color_hex=pal.s2, align=PP_ALIGN.CENTER, name="L3_cls_sub", ea_font=ea_f, latin_font=lat_f)

        if meta_labels:
            pw = min(2.66, (11.2 - max(0, len(meta_labels) - 1) * 0.28) / len(meta_labels))
            gap = 0.28
            sx = 6.667 - (len(meta_labels) * pw + (len(meta_labels) - 1) * gap) * 0.5
            for idx, ptxt in enumerate(meta_labels):
                px = sx + idx * (pw + gap)
                add_rounded_box(slide, px, 4.30, pw, 0.48, fill_hex="#F3F6FA", border_hex="#DCE4F0", border_pt=0.85, radius=0.45, name=f"L2_cls_pill_{idx}")
                add_box_text(slide, px + 0.08, 4.30, pw - 0.16, 0.48, ptxt, size_pt=14.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, name=f"L3_cls_meta_{idx}", ea_font=ea_f, latin_font=lat_f)

        bot_parts = [p for p in (affiliation, major_lbl, f"导师：{advisor}" if advisor else "") if p]
        if bot_parts:
            add_box_text(slide, 1.20, 6.26, 10.93, 0.44, " · ".join(bot_parts), size_pt=14.0, bold=False, color_hex="#E2E8F0", align=PP_ALIGN.CENTER, name="L3_cls_bot_1", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 2.00, 6.72 if bot_parts else 6.52, 9.33, 0.44, (deck.meta.deck_title or "感谢聆听")[:36], size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, name="L3_cls_bot_2", ea_font=ea_f, latin_font=lat_f)
        return True

    if tpl == CoverTemplateId.floating_rounded_hero_card:
        add_rect(slide, 0.0, 5.10, 13.333, 2.40, fill_hex=pal.s1, name="L2_cls_bot_band")
        add_rounded_box(slide, 0.0, 0.0, 13.333, 5.42, fill_hex="#FFFFFF", border_hex=None, radius=0.055, name="L2_cls_top_rounded")
        for mi in range(3):
            add_rect(slide, 0.38, 0.40 + mi * 0.09, 0.28, 0.035, fill_hex=pal.s1, name=f"L2_cls_menu_{mi}")
        if affiliation:
            _add_vector_crest(slide, 9.40, 0.56, 0.50, pal.s1, ea_f=ea_f, lat_f=lat_f, monogram=_deck_monogram(deck, disc), name_prefix="L2_cls_crest")
            add_box_text(slide, 9.74, 0.34, 3.22, 0.44, affiliation, size_pt=16.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.LEFT, name="L3_cls_affil", ea_font=ea_f, latin_font=lat_f)

        add_box_text(slide, 2.00, 1.48, 9.33, 0.44, scen_kicker, size_pt=18.0, bold=True, color_hex=pal.ink, align=PP_ALIGN.CENTER, name="L3_cls_kicker", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 0.90, 2.06, 11.53, 1.24, c_title, size_pt=42.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, name="L3_cls_title", ea_font=head_ea, latin_font=head_lat)
        add_box_text(slide, 1.40, 3.40, 10.53, 0.44, c_sub, size_pt=18.0, bold=True, color_hex=pal.s2, align=PP_ALIGN.CENTER, name="L3_cls_sub", ea_font=ea_f, latin_font=lat_f)
        add_line(slide, 2.75, 4.10, 10.58, 4.10, color_hex=pal.s1, width_pt=1.2)

        coords_c2 = [(2.78, 5.82), (7.12, 5.82), (2.78, 6.46), (7.12, 6.46)]
        for idx, (ico, lbl) in enumerate(meta_items):
            mx, my = coords_c2[idx]
            add_rounded_box(slide, mx, my, 0.38, 0.38, fill_hex="#FFFFFF", border_hex=None, radius=0.18, name=f"L2_cls_ico_{idx}")
            add_box_text(slide, mx, my, 0.38, 0.38, ico, size_pt=14.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, name=f"L3_cls_ico_t_{idx}", ea_font=ea_f, latin_font=lat_f)
            add_box_text(slide, mx + 0.50, my - 0.02, 3.60, 0.42, lbl, size_pt=15.0, color_hex="#FFFFFF", align=PP_ALIGN.LEFT, name=f"L3_cls_meta_{idx}", ea_font=ea_f, latin_font=lat_f)
        return True

    if tpl == CoverTemplateId.top_bottom_bands_framed:
        add_rect(slide, 0.0, 0.0, 13.333, 5.18, fill_hex=pal.s1, name="L2_cls_top_hero")
        add_rect(slide, 0.0, 5.18, 13.333, 0.08, fill_hex="#FFFFFF", name="L2_cls_gap_w")
        add_rect(slide, 0.0, 5.26, 13.333, 0.08, fill_hex=pal.s2, name="L2_cls_gap_line")
        add_rect(slide, 0.0, 5.34, 13.333, 2.16, fill_hex="#FFFFFF", name="L2_cls_bot_white")
        if affiliation:
            _add_vector_crest(slide, 6.667, 0.96, 0.96, "#FFFFFF", ea_f=ea_f, lat_f=lat_f, monogram=_deck_monogram(deck, disc), name_prefix="L2_cls_crest")
        add_box_text(slide, 2.00, 1.68, 9.33, 0.44, scen_kicker, size_pt=18.5, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, name="L3_cls_kicker", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 0.80, 2.26, 11.73, 1.24, c_title, size_pt=42.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, name="L3_cls_title", ea_font=head_ea, latin_font=head_lat)
        add_box_text(slide, 1.40, 3.68, 10.53, 0.44, c_sub, size_pt=18.0, bold=True, color_hex=blend_with_white(pal.s5, 0.45), align=PP_ALIGN.CENTER, name="L3_cls_sub", ea_font=ea_f, latin_font=lat_f)

        if meta_labels:
            cw = min(2.90, 11.40 / len(meta_labels))
            sx = 6.667 - (len(meta_labels) * cw) * 0.5
            for idx, txt in enumerate(meta_labels):
                cx = sx + idx * cw
                add_rect(slide, cx, 6.26, 0.04, 0.30, fill_hex=pal.s1, name=f"L2_cls_bar_{idx}")
                add_box_text(slide, cx + 0.12, 6.18, cw - 0.16, 0.46, txt, size_pt=15.0, color_hex=pal.ink, align=PP_ALIGN.LEFT, name=f"L3_cls_meta_{idx}", ea_font=ea_f, latin_font=lat_f)
        return True

    if tpl == CoverTemplateId.left_aligned_rounded_panel:
        add_rect(slide, 0.0, 0.0, 13.333, 0.96, fill_hex="#FFFFFF", name="L2_cls_top_white")
        add_rect(slide, 0.0, 0.96, 13.333, 3.22, fill_hex=pal.s1, name="L2_cls_mid_band")
        add_rect(slide, 0.0, 4.18, 13.333, 3.32, fill_hex="#FFFFFF", name="L2_cls_bot_white")
        if affiliation:
            _add_vector_crest(slide, 9.40, 0.48, 0.50, pal.s1, ea_f=ea_f, lat_f=lat_f, monogram=_deck_monogram(deck, disc), name_prefix="L2_cls_crest")
            add_box_text(slide, 9.74, 0.26, 3.22, 0.44, affiliation, size_pt=16.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.LEFT, name="L3_cls_affil", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 0.98, 1.38, 7.20, 2.30, c_title, size_pt=40.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.LEFT, name="L3_cls_title", ea_font=head_ea, latin_font=head_lat)
        add_box_text(slide, 8.32, 2.24, 4.58, 1.90, "2026", size_pt=84.0, bold=True, color_hex=blend_with_white(pal.s1, 0.28), align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.BOTTOM, line_spacing=0.95, name="L3_cls_year", ea_font=head_ea, latin_font=head_lat)

        add_rect(slide, 1.02, 4.62, 0.06, 0.84, fill_hex=pal.s1, name="L2_cls_abs_rule")
        add_box_text(slide, 1.24, 4.60, 11.10, 0.90, f"{c_sub}\n欢迎交流与提问。", size_pt=15.0, color_hex=pal.ink, align=PP_ALIGN.LEFT, line_spacing=1.35, name="L3_cls_sub", ea_font=ea_f, latin_font=lat_f)
        if meta_labels:
            pw = min(2.48, (11.2 - max(0, len(meta_labels) - 1) * 0.24) / len(meta_labels))
            gap = 0.24
            start_x = 6.667 - (len(meta_labels) * pw + (len(meta_labels) - 1) * gap) * 0.5
            for idx, lbl in enumerate(meta_labels):
                px = start_x + idx * (pw + gap)
                add_rounded_box(slide, px, 6.24, pw, 0.48, fill_hex="#F2F4F7", border_hex=None, radius=0.45, name=f"L2_cls_pill_{idx}")
                add_box_text(slide, px + 0.08, 6.24, pw - 0.16, 0.48, lbl, size_pt=14.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, name=f"L3_cls_meta_{idx}", ea_font=ea_f, latin_font=lat_f)
        return True

    # CoverTemplateId.chevron_v_cut_banner (Suite 5 · Sweeping arch dome)
    add_rect(slide, 0.0, 0.0, 13.333, 7.50, fill_hex="#FFFFFF", name="L2_cls_bg")
    _add_freeform_polygon(slide, _arch_dome_rim_pts(3.62, 4.94, thickness=0.12), fill_hex=blend_with_white(pal.s3, 0.56), border_hex=None, name="L2_cls_arch_rim")
    _add_freeform_polygon(slide, _arch_dome_polygon_pts(3.62, 4.94), fill_hex=pal.s1, border_hex=None, name="L2_cls_arch_dome")
    if affiliation:
        _add_vector_crest(slide, 6.667, 0.92, 0.92, "#FFFFFF", ea_f=ea_f, lat_f=lat_f, monogram=_deck_monogram(deck, disc), name_prefix="L2_cls_crest")
    add_box_text(slide, 2.00, 1.56, 9.33, 0.42, scen_kicker, size_pt=18.5, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, name="L3_cls_kicker", ea_font=ea_f, latin_font=lat_f)
    add_box_text(slide, 0.90, 2.10, 11.53, 1.24, c_title, size_pt=42.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, name="L3_cls_title", ea_font=head_ea, latin_font=head_lat)
    add_box_text(slide, 1.40, 3.46, 10.53, 0.44, c_sub, size_pt=18.0, bold=True, color_hex=blend_with_white(pal.s5, 0.45), align=PP_ALIGN.CENTER, name="L3_cls_sub", ea_font=ea_f, latin_font=lat_f)

    if meta_labels:
        pw = min(2.48, (11.2 - max(0, len(meta_labels) - 1) * 0.24) / len(meta_labels))
        gap = 0.24
        start_x = 6.667 - (len(meta_labels) * pw + (len(meta_labels) - 1) * gap) * 0.5
        for idx, lbl in enumerate(meta_labels):
            px = start_x + idx * (pw + gap)
            add_rounded_box(slide, px, 5.58, pw, 0.46, fill_hex="#F2F4F7", border_hex=None, radius=0.45, name=f"L2_cls_pill_{idx}")
            add_box_text(slide, px + 0.08, 5.58, pw - 0.16, 0.46, lbl, size_pt=14.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, name=f"L3_cls_meta_{idx}", ea_font=ea_f, latin_font=lat_f)
    return True
