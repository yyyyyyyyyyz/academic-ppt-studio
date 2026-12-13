"""v5.0 Native python-pptx Academic Defense & Consulting Layout Engine.

Implements:
- Dedicated split-panel 目录 (TOC) slide (deep-navy left block with subtle geometric rings + elevated white chapter cards)
- Deep-navy bilingual cutout-trapezoid header bar with hairline divider & double-chevron Row 2 heading
- Elevated pure-white (#FFFFFF) cards/containers with soft OOXML drop shadows, thin #D6E0EC borders & chamfered header tabs
- Strictly Noto Sans SC / Noto Serif SC + Inter XML dual-font binding (>= 14pt body/charts/tables, refined 9.5–12pt micro-chrome)
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, Optional, Sequence, Tuple

from lxml import etree
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

from ..disciplines import get_discipline
from ..figure_factory.palettes import ScientificPalette, blend_with_white, hex_to_rgb
from ..schemas.deck_spec import DeckSpec, FigureBoxIn, InsightItem, KpiItem, LayoutId, SlideSpec, TemplatePackId


def _pack_canvas_hex(deck: DeckSpec) -> str:
    return "#FFFFFF"


def _apply_slide_canvas_bg(slide, hex_color: str) -> None:
    if not hex_color or hex_color.upper() == "#FFFFFF":
        return
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = _rgb(hex_color)
from .xml_utils import (
    apply_soft_card_shadow,
    apply_zebra_table_borders,
    configure_zero_fill_textbox,
    populate_paragraph,
    populate_structured_card_textbox,
)


_DEFAULT_EN_SUBS = ["", "", "", "", "", ""]


def _normalize_toc_key(raw: str) -> str:
    txt = (raw or "").split("|", 1)[0].strip()
    txt = re.sub(r"^\d{1,2}\s*[.、．:：)）-]?\s*", "", txt).strip()
    txt = re.sub(r"\s+", "", txt).lower()
    return txt


def _resolve_toc_page_numbers(deck: DeckSpec, items: Sequence[str]) -> list[int]:
    """Map each TOC item to its actual 1-based content/divider slide number (never P.02 TOC itself)."""
    slides = list(getattr(deck, "slides", None) or [])
    toc_pg = 2
    content_slides: list[Tuple[int, str, str, bool]] = []
    for pos, sp in enumerate(slides, start=1):
        pg = int(getattr(sp, "slide_no", 0) or pos)
        role_val = getattr(getattr(sp, "slide_type", None), "value", str(getattr(sp, "slide_type", "")))
        lid_val = getattr(getattr(sp, "layout_id", None), "value", str(getattr(sp, "layout_id", "")))
        if role_val == "toc" or lid_val in ("toc", "toc_roadmap"):
            toc_pg = pg
            continue
        if role_val in ("cover", "closing") or lid_val in ("cover", "hero_cover", "closing", "closing_ack"):
            continue
        is_div = role_val in ("part_divider", "section_divider") or lid_val in ("part_divider", "section_divider")
        sec_key = _normalize_toc_key(getattr(sp, "section_name", "") or "")
        ttl_key = _normalize_toc_key(getattr(sp, "title", "") or "")
        content_slides.append((pg, sec_key, ttl_key, is_div))

    min_pg = max(3, toc_pg + 1)
    first_pg = content_slides[0][0] if content_slides else min_pg
    last_pg = content_slides[-1][0] if content_slides else max(min_pg, min_pg + len(items) - 1)
    result: list[int] = []
    prev_pg = min_pg - 1

    for idx, raw in enumerate(items):
        key = _normalize_toc_key(raw)
        matched_pg: Optional[int] = None
        if key and content_slides:
            # Prefer matching section divider first, then first content slide in that section/title
            for prefer_div in (True, False):
                for pg, sec_key, ttl_key, is_div in content_slides:
                    if prefer_div and not is_div:
                        continue
                    if pg <= prev_pg:
                        continue
                    if (sec_key and (key == sec_key or key in sec_key or sec_key in key)) or (
                        ttl_key and (key == ttl_key or (len(key) >= 3 and (key in ttl_key or ttl_key in key)))
                    ):
                        matched_pg = pg
                        break
                if matched_pg is not None:
                    break
        if matched_pg is None:
            if content_slides and idx < len(content_slides):
                cand = content_slides[idx][0]
                matched_pg = cand if cand > prev_pg else min(last_pg, prev_pg + 1)
            else:
                matched_pg = max(first_pg, prev_pg + 1, idx + min_pg)
        matched_pg = max(min_pg, matched_pg)
        result.append(matched_pg)
        prev_pg = matched_pg
    return result


def _rgb(hex_str: str) -> RGBColor:
    r, g, b = hex_to_rgb(hex_str)
    return RGBColor(r, g, b)


def _fonts(deck: DeckSpec) -> Tuple[str, str]:
    fonts = deck.locked_standards.fonts or {}
    return fonts.get("ea", "Noto Sans SC"), fonts.get("latin", "Inter")


def _heading_fonts(deck: DeckSpec) -> Tuple[str, str]:
    fonts = deck.locked_standards.fonts or {}
    ea_f = fonts.get("ea", "Noto Sans SC")
    lat_f = fonts.get("latin", "Inter")
    return fonts.get("heading_ea") or ea_f, fonts.get("heading_latin") or lat_f


def _split_bilingual(raw: str, idx: int, en_subs: Optional[Sequence[str]] = None) -> Tuple[str, str]:
    if "|" in raw:
        cn, en = raw.split("|", 1)
        return cn.strip(), en.strip()
    subs = list(en_subs) if en_subs else _DEFAULT_EN_SUBS
    return raw.strip(), subs[idx % len(subs)]


def _clean_section_heading(spec: SlideSpec) -> str:
    sec = (spec.section_name or "").strip()
    if sec:
        stripped = sec.lstrip("0123456789.- ")
        return stripped or sec
    return spec.title[:10]


@dataclass(frozen=True)
class ContentRegion:
    """Affine layout region so all 11 pdf_* layouts scale seamlessly around top or sidebar nav."""

    left: float
    top: float
    width: float
    height: float
    base_left: float = 0.46
    base_top: float = 1.18
    base_width: float = 12.41
    base_height: float = 5.94

    @property
    def right(self) -> float:
        return self.left + self.width

    @property
    def bottom(self) -> float:
        return self.top + self.height

    def x(self, bx: float) -> float:
        return self.left + ((bx - self.base_left) / self.base_width) * self.width

    def w(self, bw: float) -> float:
        return (bw / self.base_width) * self.width

    def y(self, by: float) -> float:
        return self.top + ((by - self.base_top) / self.base_height) * self.height

    def h(self, bh: float) -> float:
        return (bh / self.base_height) * self.height


def get_content_region(header_variant: str = "nav_tabs") -> ContentRegion:
    """Return usable content canvas box matching the 5 refined v6.2.1 navigation bar geometries + Flagship 09."""
    if header_variant == "left_sidebar":
        return ContentRegion(left=1.62, top=0.92, width=11.32, height=6.20)
    if header_variant == "journal_spine":
        return ContentRegion(left=1.30, top=1.18, width=11.60, height=5.80)
    return ContentRegion(left=0.46, top=1.18, width=12.41, height=5.94)


def _sidebar_arch_top_pts(width_in: float = 1.35, crown_h: float = 0.22, total_h: float = 7.50, steps: int = 18) -> list[Tuple[float, float]]:
    """Gentle architectural arch-dome silhouette for Suite 05 (1.35 in narrow left sidebar)."""
    import math as _m

    pts: list[Tuple[float, float]] = [(0.0, total_h), (0.0, crown_h)]
    for k in range(steps + 1):
        t = k / float(steps)
        x = width_in * t
        y = crown_h * (1.0 - _m.sin(_m.pi * t))
        pts.append((round(x, 4), round(y, 4)))
    pts.append((width_in, total_h))
    return pts


def _rounded_trapezoid_pts(x0: float, y0: float, w: float, h: float, inset: float = 0.16, r: float = 0.14) -> list[Tuple[float, float]]:
    """Bottom-rounded inverted trapezoid matching PDF #2 hanging navigation tab."""
    import math as _m
    pts: list[Tuple[float, float]] = [(x0, y0), (x0 + w, y0)]
    # Right downward slope to bottom-right curve center
    rx = x0 + w - inset - r
    ry = y0 + h - r
    for k in range(7):
        ang = _m.radians(15.0 + 75.0 * k / 6.0)
        pts.append((round(rx + r * _m.cos(ang), 4), round(ry + r * _m.sin(ang), 4)))
    # Bottom-left curve
    lx = x0 + inset + r
    for k in range(7):
        ang = _m.radians(90.0 + 75.0 * k / 6.0)
        pts.append((round(lx + r * _m.cos(ang), 4), round(ry + r * _m.sin(ang), 4)))
    return pts


def get_v5_figure_box(layout_id: LayoutId, header_variant: str = "nav_tabs") -> FigureBoxIn:
    """Return canonical Layer 1 figure slot coordinates (in) for each v5.0, pdf_*, & Flagship 09/10 layout."""
    from .flagship_geom import get_flagship_figure_box
    fg_box = get_flagship_figure_box(layout_id)
    if fg_box is not None:
        return fg_box

    pdf_base_mapping = {
        LayoutId.pdf_summary_left2_rightfig: FigureBoxIn(left=6.50, top=2.34, width=6.23, height=4.38),
        LayoutId.pdf_butterfly_vs: FigureBoxIn(left=4.60, top=2.20, width=4.13, height=3.80),
        LayoutId.pdf_dual_header_fig_cards: FigureBoxIn(left=0.62, top=4.28, width=5.72, height=2.64),
        LayoutId.pdf_donut_3sector_right: FigureBoxIn(left=0.60, top=2.00, width=4.20, height=4.00),
        LayoutId.pdf_banner_dualfig_bottom: FigureBoxIn(left=0.62, top=2.04, width=12.09, height=3.00),
        LayoutId.pdf_center_fig_dual_wings: FigureBoxIn(left=4.64, top=1.88, width=4.05, height=4.96),
        LayoutId.pdf_radial_4corner_ring: FigureBoxIn(left=4.80, top=2.40, width=3.73, height=3.60),
        LayoutId.pdf_tri_column_fig_cards: FigureBoxIn(left=0.58, top=4.04, width=3.67, height=2.86),
        LayoutId.pdf_gantt_5yr_matrix: FigureBoxIn(left=2.36, top=1.86, width=10.45, height=5.16),
        LayoutId.pdf_ascending_4step_timeline: FigureBoxIn(left=0.46, top=5.80, width=12.41, height=0.80),
        LayoutId.pdf_left_hero_fig_right_3stack: FigureBoxIn(left=0.58, top=1.38, width=6.02, height=5.18),
    }
    if layout_id in pdf_base_mapping:
        base = pdf_base_mapping[layout_id]
        reg = get_content_region(header_variant)
        return FigureBoxIn(
            left=round(reg.x(base.left), 3),
            top=round(reg.y(base.top), 3),
            width=round(reg.w(base.width), 3),
            height=round(reg.h(base.height), 3),
        )

    mapping = {
        LayoutId.lit_overview_dual_card: FigureBoxIn(left=0.52, top=1.86, width=8.18, height=2.92),
        LayoutId.mechanism_3col_flow: FigureBoxIn(left=4.05, top=1.98, width=5.24, height=3.84),
        LayoutId.data_dashboard_table: FigureBoxIn(left=0.54, top=2.86, width=7.30, height=3.18),
        LayoutId.bg_top_summary_3box: FigureBoxIn(left=4.58, top=3.04, width=4.14, height=2.52),
        LayoutId.pain_points_left_arrows: FigureBoxIn(left=5.82, top=2.26, width=6.94, height=2.82),
        LayoutId.fig_left_3step_chain: FigureBoxIn(left=0.56, top=2.00, width=7.44, height=3.92),
        LayoutId.vs_center_wing: FigureBoxIn(left=3.90, top=1.94, width=5.52, height=3.60),
        LayoutId.roadmap_layered_matrix: FigureBoxIn(left=1.42, top=3.00, width=3.66, height=1.70),
        LayoutId.timeline_chevron_flow: FigureBoxIn(left=0.54, top=2.56, width=6.54, height=3.42),
        LayoutId.quadrant_2x2_matrix: FigureBoxIn(left=8.48, top=1.86, width=4.31, height=2.92),
        LayoutId.hub_spoke_radial: FigureBoxIn(left=1.50, top=2.48, width=2.68, height=2.64),
        LayoutId.dual_compare_cards: FigureBoxIn(left=7.35, top=2.12, width=5.34, height=2.78),
        LayoutId.tri_column_showcase: FigureBoxIn(left=0.56, top=3.62, width=7.90, height=2.36),
        LayoutId.bento_mosaic_grid: FigureBoxIn(left=0.52, top=1.80, width=5.96, height=2.76),
        LayoutId.funnel_screening_flow: FigureBoxIn(left=7.02, top=1.86, width=5.77, height=2.70),
        LayoutId.step_ladder_evolution: FigureBoxIn(left=7.58, top=1.86, width=5.19, height=2.72),
        LayoutId.swimlane_roadmap_grid: FigureBoxIn(left=8.88, top=1.86, width=3.91, height=2.74),
        LayoutId.fishbone_cause_matrix: FigureBoxIn(left=8.86, top=1.86, width=3.93, height=2.74),
        LayoutId.concentric_target_layers: FigureBoxIn(left=9.18, top=1.86, width=3.61, height=2.78),
    }
    return mapping.get(layout_id, FigureBoxIn(left=0.46, top=1.68, width=7.75, height=4.42))


def _extract_metric_unit(val_str: str, num_end: int) -> str:
    tail = (val_str[num_end:] or "").strip().lower()
    tail = re.sub(r"^[\s/·]+", "", tail)
    if tail.startswith("%") or "百分点" in tail:
        return "%"
    for tok in ("ms", "s", "min", "h", "元/次", "万元", "亿元", "元", "倍", "x", "nm", "μm", "um", "mm", "pm", "gb", "mb", "tb", "fps", "ev", "kcal", "ppm", "mol%"):
        if tail.startswith(tok):
            return tok
    m = re.match(r"([a-z\u4e00-\u9fff%]+)", tail)
    return m.group(1)[:6] if m else ""


def extract_visual_metric_bars(spec: SlideSpec, max_bars: int = 4) -> list[Tuple[str, str, float]]:
    """Extract numeric bar rows (label, display_val, fraction_0_to_1) with unit-aware scaling."""
    import math

    items: list[Tuple[str, str, float]] = []
    num_pat = re.compile(r"(-?\d+(?:\.\d+)?)")
    raw_pairs: list[Tuple[str, str, float, str]] = []
    if spec.table_data and spec.table_data.rows:
        for row in spec.table_data.rows[:max_bars]:
            if len(row) >= 2:
                lbl = str(row[0]).strip()[:12]
                val_str = str(row[1]).strip()[:12]
                m = num_pat.search(val_str)
                if m:
                    raw_pairs.append((lbl, val_str, abs(float(m.group(1))), _extract_metric_unit(val_str, m.end())))
    if len(raw_pairs) < 2 and spec.kpis:
        raw_pairs = []
        for kp in spec.kpis[:max_bars]:
            lbl = (kp.label if hasattr(kp, "label") else kp["label"])[:12]
            val_str = (kp.value if hasattr(kp, "value") else kp["value"])[:12]
            m = num_pat.search(val_str)
            if m:
                raw_pairs.append((lbl, val_str, abs(float(m.group(1))), _extract_metric_unit(val_str, m.end())))
    if len(raw_pairs) < 2:
        return []

    units = {u for _, _, _, u in raw_pairs}
    # Homogeneous percentages: plot truthful proportion against 100%
    if units == {"%"}:
        mx = max((v for _, _, v, _ in raw_pairs), default=100.0)
        denom = 100.0 if mx <= 100.0 else mx
        for lbl, val_str, num_v, _ in raw_pairs[:max_bars]:
            items.append((lbl, val_str, max(0.14, min(0.96, num_v / denom))))
        return items

    # Homogeneous same-unit measurements: direct proportional ratio
    if len(units) == 1:
        mx = max((v for _, _, v, _ in raw_pairs), default=1.0) or 1.0
        for lbl, val_str, num_v, _ in raw_pairs[:max_bars]:
            items.append((lbl, val_str, max(0.16, min(0.96, num_v / mx))))
        return items

    # Heterogeneous mixed units (e.g. 42%, 800ms, 0.08元): never let a large raw unit crush smaller ones to 100%
    for lbl, val_str, num_v, unit_key in raw_pairs[:max_bars]:
        if unit_key == "%" and num_v <= 100.0:
            frac = max(0.18, min(0.92, num_v / 100.0))
        else:
            frac = max(0.32, min(0.72, 0.45 + 0.06 * math.log10(max(num_v, 1e-3))))
        items.append((lbl, val_str, round(frac, 3)))
    return items


def split_card_head_body(raw: str, fallback_head: str) -> Tuple[str, str]:
    txt = (raw or "").strip()
    for sep in ("：", ":"):
        if sep in txt:
            h, b = txt.split(sep, 1)
            if 2 <= len(h.strip()) <= 16 and b.strip():
                return h.strip()[:14], b.strip()
    return fallback_head, txt


def add_rounded_box(
    slide,
    left_in: float,
    top_in: float,
    width_in: float,
    height_in: float,
    fill_hex: Optional[str] = "#FFFFFF",
    border_hex: Optional[str] = "#D6E0EC",
    border_pt: float = 0.75,
    dashed: bool = False,
    radius: float = 0.08,
    shadow: bool = False,
    name: Optional[str] = None,
):
    shp = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        Inches(left_in), Inches(top_in), Inches(width_in), Inches(height_in),
    )
    if name:
        shp.name = name
    try:
        shp.adjustments[0] = radius
    except Exception:
        pass
    if fill_hex:
        shp.fill.solid()
        shp.fill.fore_color.rgb = _rgb(fill_hex)
    else:
        shp.fill.background()

    if border_hex and border_pt > 0:
        shp.line.color.rgb = _rgb(border_hex)
        shp.line.width = Pt(border_pt)
        if dashed:
            ln = shp.line._get_or_add_ln()
            etree.SubElement(ln, qn("a:prstDash")).set("val", "dash")
    else:
        shp.line.fill.background()

    if shadow and fill_hex:
        apply_soft_card_shadow(shp)
    return shp


def add_rect(
    slide,
    left_in: float,
    top_in: float,
    width_in: float,
    height_in: float,
    fill_hex: Optional[str] = "#FFFFFF",
    border_hex: Optional[str] = None,
    border_pt: float = 0.75,
    name: Optional[str] = None,
):
    shp = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE,
        Inches(left_in), Inches(top_in), Inches(width_in), Inches(height_in),
    )
    if name:
        shp.name = name
    if fill_hex:
        shp.fill.solid()
        shp.fill.fore_color.rgb = _rgb(fill_hex)
    else:
        shp.fill.background()
    if border_hex and border_pt > 0:
        shp.line.color.rgb = _rgb(border_hex)
        shp.line.width = Pt(border_pt)
    else:
        shp.line.fill.background()
    return shp


def add_box_text(
    slide,
    left_in: float,
    top_in: float,
    width_in: float,
    height_in: float,
    text: str,
    size_pt: float = 14.0,
    bold: bool = False,
    color_hex: str = "#162032",
    highlight_phrase: Optional[str] = None,
    highlight_color_hex: Optional[str] = None,
    align: PP_ALIGN = PP_ALIGN.LEFT,
    anchor: MSO_ANCHOR = MSO_ANCHOR.MIDDLE,
    line_spacing: float = 1.15,
    name: Optional[str] = None,
    ea_font: str = "Noto Sans SC",
    latin_font: str = "Inter",
):
    tb = slide.shapes.add_textbox(Inches(left_in), Inches(top_in), Inches(width_in), Inches(height_in))
    if name:
        tb.name = name
    configure_zero_fill_textbox(tb, word_wrap=True, anchor=anchor)
    p = tb.text_frame.paragraphs[0]
    populate_paragraph(
        p,
        text=text,
        size_pt=size_pt,
        bold=bold,
        color_hex=color_hex,
        highlight_phrase=highlight_phrase,
        highlight_color_hex=highlight_color_hex,
        align=align,
        line_spacing=line_spacing,
        ea_font=ea_font,
        latin_font=latin_font,
    )
    return tb


def add_structured_card_body(
    slide,
    left_in: float,
    top_in: float,
    width_in: float,
    height_in: float,
    text: str,
    *,
    size_pt: float = 14.0,
    color_hex: str = "#242E3C",
    accent_hex: str = "#2E475D",
    on_dark: bool = False,
    align: PP_ALIGN = PP_ALIGN.LEFT,
    anchor: MSO_ANCHOR = MSO_ANCHOR.MIDDLE,
    line_spacing: float = 1.36,
    para_space_pt: float = 5.5,
    max_points: int = 2,
    max_chars: int = 76,
    name: Optional[str] = None,
    ea_font: str = "Noto Sans SC",
    latin_font: str = "Inter",
):
    """Add an airy, scannable multi-paragraph editorial card body (bold lead-ins + metric highlights)."""
    tb = slide.shapes.add_textbox(Inches(left_in), Inches(top_in), Inches(width_in), Inches(height_in))
    if name:
        tb.name = name
    configure_zero_fill_textbox(tb, word_wrap=True, anchor=anchor)
    populate_structured_card_textbox(
        tb,
        text,
        size_pt=size_pt,
        color_hex=color_hex,
        accent_hex=accent_hex,
        on_dark=on_dark,
        align=align,
        line_spacing=line_spacing,
        para_space_pt=para_space_pt,
        max_points=max_points,
        max_chars=max_chars,
        ea_font=ea_font,
        latin_font=latin_font,
    )
    return tb


def add_chamfered_header_tab(
    slide,
    left_in: float,
    top_in: float,
    width_in: float,
    height_in: float,
    text: str,
    fill_hex: str,
    text_color: str = "#FFFFFF",
    radius: float = 0.18,
    size_pt: float = 14.0,
    ea_font: str = "Noto Sans SC",
    latin_font: str = "Inter",
    name: Optional[str] = None,
) -> None:
    """Render a sleek compact chamfered-feel capsule tab with crisp top hairline highlight."""
    tab = add_rounded_box(
        slide, left_in, top_in, width_in, height_in,
        fill_hex=fill_hex, border_hex=None, radius=radius, name=name,
    )
    apply_soft_card_shadow(tab, blur_pt=3.0, dist_pt=1.0, alpha_pct=10)
    hi_hex = blend_with_white(fill_hex, 0.55)
    add_line(slide, left_in + 0.16, top_in + 0.03, left_in + width_in - 0.16, top_in + 0.03, color_hex=hi_hex, width_pt=0.65)
    add_box_text(
        slide, left_in + 0.06, top_in, width_in - 0.12, height_in,
        text=text, size_pt=size_pt, bold=True, color_hex=text_color,
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.0,
        ea_font=ea_font, latin_font=latin_font,
    )


def add_line(
    slide,
    x1_in: float,
    y1_in: float,
    x2_in: float,
    y2_in: float,
    color_hex: str,
    width_pt: float = 1.0,
    dashed: bool = False,
    arrow_end: bool = False,
):
    conn = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT,
        Inches(x1_in), Inches(y1_in),
        Inches(x2_in), Inches(y2_in),
    )
    conn.line.color.rgb = _rgb(color_hex)
    conn.line.width = Pt(width_pt)
    ln = conn.line._get_or_add_ln()
    if dashed:
        etree.SubElement(ln, qn("a:prstDash")).set("val", "dash")
    if arrow_end:
        tail = etree.SubElement(ln, qn("a:tailEnd"))
        tail.set("type", "triangle")
        tail.set("w", "med")
        tail.set("len", "med")
    return conn


def _add_faint_hex(slide, l_in: float, t_in: float, w_in: float, h_in: float, name: str) -> None:
    hx = slide.shapes.add_shape(MSO_SHAPE.HEXAGON, Inches(l_in), Inches(t_in), Inches(w_in), Inches(h_in))
    hx.fill.background()
    hx.line.color.rgb = _rgb("#FFFFFF")
    hx.line.width = Pt(1.2)
    ln = hx.line._get_or_add_ln()
    sf = ln.find(qn("a:solidFill"))
    if sf is not None:
        srgb = sf.find(qn("a:srgbClr"))
        if srgb is not None:
            etree.SubElement(srgb, qn("a:alpha")).set("val", "14000")
    hx.name = name


def add_polygon(
    slide,
    pts_in: Sequence[Tuple[float, float]],
    fill_hex: Optional[str],
    border_hex: Optional[str] = None,
    border_pt: float = 0.75,
    name: str = "L2_polygon",
):
    """Build a crisp native PowerPoint polygon freeform shape from inch vertices."""
    if not pts_in:
        return None
    builder = slide.shapes.build_freeform(Inches(pts_in[0][0]), Inches(pts_in[0][1]))
    builder.add_line_segments([(Inches(x), Inches(y)) for x, y in pts_in[1:]], close=True)
    shp = builder.convert_to_shape()
    shp.name = name
    if fill_hex:
        shp.fill.solid()
        shp.fill.fore_color.rgb = _rgb(fill_hex)
    else:
        shp.fill.background()
    if border_hex and border_pt > 0:
        shp.line.color.rgb = _rgb(border_hex)
        shp.line.width = Pt(border_pt)
    else:
        shp.line.fill.background()
    return shp


# ---------------------------------------------------------------------------
# Dedicated Split-Panel 目录 (TOC) Slide
# ---------------------------------------------------------------------------

def build_v5_toc_slide(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette) -> None:
    """Build differentiated TOC suites matching academic defense PDFs, V8.1 Suites 06/07/08/10, Flagship 09, + Atelier."""
    from .v8_suites_builder import build_v8_toc_slide
    if build_v8_toc_slide(slide, spec, deck, pal):
        return
    from .flagship_layouts import build_flagship_toc_slide
    if build_flagship_toc_slide(slide, spec, deck, pal):
        return
    from .theme_atelier import build_atelier_toc_slide
    if build_atelier_toc_slide(slide, spec, deck, pal):
        return
    _apply_slide_canvas_bg(slide, _pack_canvas_hex(deck))
    ea_f, lat_f = _fonts(deck)
    roles = pal.slide_roles()
    accents = roles["accents"]
    tints = roles["tints"]
    borders = roles["borders"]
    pack = getattr(deck.meta, "template_pack_id", TemplatePackId.editorial_precision)
    disc_toc = get_discipline(getattr(deck.meta, "discipline", None))
    from .v5_covers import _deck_monogram, _resolve_affiliation

    mono_toc = _deck_monogram(deck, disc_toc)
    aff_toc = _resolve_affiliation(deck)

    items = spec.toc_items or [f"{s.section_name}|Section {i+1:02d}" for i, s in enumerate(deck.slides) if s.section_name] or [
        "研究背景与科学问题|Background & Rationale",
        "总体方案与多维筛选|Methodology & Screening",
        "核心实验与机理深化|Mechanism & Evidence",
        "综合讨论与未来展望|Summary & Perspectives",
    ]
    items = items[:6]

    if pack == TemplatePackId.modular_defense:
        head_ea, head_lat = _heading_fonts(deck)
        # Suite 2 (PDF #1 P3): Left solid deep panel + centered 目录 / CONTENTS + Right soft-gray rounded capsule pills
        add_rect(slide, 0.0, 0.0, 3.50, 7.50, fill_hex=pal.s1, name="L2_toc_left_bg")
        add_box_text(slide, 0.40, 2.50, 2.70, 1.05, "目录", size_pt=54.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, name="L3_toc_hero", ea_font=head_ea, latin_font=head_lat)
        add_line(slide, 0.90, 4.02, 2.60, 4.02, color_hex=blend_with_white(pal.s1, 0.55), width_pt=0.9)
        add_box_text(slide, 0.40, 4.34, 2.70, 0.44, "C O N T E N T S", size_pt=16.0, bold=False, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, name="L3_toc_en_hero", ea_font=ea_f, latin_font=lat_f)
        if aff_toc:
            _add_vector_crest_mini(slide, 9.64, 0.54, 0.46, pal.s1, mono_toc, ea_f, lat_f)
            add_box_text(slide, 9.98, 0.32, 3.00, 0.44, aff_toc, size_pt=14.0, bold=True, color_hex=pal.s1, name="L3_footer_right", ea_font=ea_f, latin_font=lat_f)

        n = len(items)
        pill_h = 0.80 if n <= 4 else 0.70
        step_y = 1.18 if n <= 4 else (1.02 if n == 5 else 0.90)
        start_y = max(1.06, 3.92 - ((n - 1) * step_y + pill_h) * 0.5)
        for idx, raw in enumerate(items):
            ry = start_y + idx * step_y
            cn, _ = _split_bilingual(raw, idx)
            cn_clean = re.sub(r"^\d{1,2}\s*[.、．:：)）-]?\s*", "", cn).strip() or cn
            add_rounded_box(slide, 5.00, ry, 5.18, pill_h, fill_hex="#F2F3F5", border_hex=None, radius=0.50, name=f"L2_toc_pill_{idx}")
            add_box_text(slide, 5.36, ry, 0.88, pill_h, f"{idx + 1:02d}", size_pt=24.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, name=f"L3_toc_num_{idx}", ea_font=ea_f, latin_font=lat_f)
            add_box_text(slide, 6.32, ry, 3.68, pill_h, cn_clean, size_pt=21.0, bold=True, color_hex=pal.ink, name=f"L3_toc_cn_{idx}", ea_font=ea_f, latin_font=lat_f)
        return

    if pack == TemplatePackId.executive_minimal:
        head_ea, head_lat = _heading_fonts(deck)
        # Suite 3 (PDF #2 P3): Left solid deep panel w/ 3-bar icon + double white edge + Right offset-shadow squares & dotted lines
        add_rect(slide, 0.0, 0.0, 4.22, 7.50, fill_hex=pal.s1, name="L2_toc_left_bg")
        add_line(slide, 4.10, 0.0, 4.10, 7.50, color_hex="#FFFFFF", width_pt=1.5)
        for mi in range(3):
            add_rect(slide, 0.36, 0.36 + mi * 0.09, 0.28, 0.03, fill_hex="#FFFFFF", name=f"L2_toc_menu_{mi}")
        add_box_text(slide, 0.50, 2.58, 3.10, 1.15, "目录", size_pt=58.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, name="L3_toc_hero", ea_font=head_ea, latin_font=head_lat)
        add_box_text(slide, 0.50, 4.24, 3.10, 0.44, "C O N T E N T S", size_pt=17.0, bold=False, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, name="L3_toc_en_hero", ea_font=ea_f, latin_font=lat_f)
        if aff_toc:
            _add_vector_crest_mini(slide, 9.64, 0.54, 0.46, pal.s1, mono_toc, ea_f, lat_f)
            add_box_text(slide, 9.98, 0.32, 3.00, 0.44, aff_toc, size_pt=14.0, bold=True, color_hex=pal.s1, name="L3_footer_right", ea_font=ea_f, latin_font=lat_f)

        n = len(items)
        sq = 0.74 if n <= 4 else 0.66
        step_y = 1.24 if n <= 4 else (1.06 if n == 5 else 0.94)
        start_y = max(1.06, 3.96 - ((n - 1) * step_y + sq) * 0.5)
        sh_hex = blend_with_white(pal.s1, 0.78)
        for idx, raw in enumerate(items):
            ry = start_y + idx * step_y
            cn, _ = _split_bilingual(raw, idx)
            cn_clean = re.sub(r"^\d{1,2}\s*[.、．:：)）-]?\s*", "", cn).strip() or cn
            add_rounded_box(slide, 5.40, ry, sq, sq, fill_hex=pal.s1, border_hex=None, radius=0.14, name=f"L2_toc_sq_{idx}")
            add_box_text(slide, 5.40, ry, sq, sq, f"{idx + 1:02d}", size_pt=24.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, name=f"L3_toc_num_{idx}", ea_font=ea_f, latin_font=lat_f)
            add_box_text(slide, 6.56, ry + 0.04, 5.88, sq - 0.10, cn_clean, size_pt=21.0, bold=True, color_hex=pal.ink, name=f"L3_toc_cn_{idx}", ea_font=ea_f, latin_font=lat_f)
            add_line(slide, 6.56, ry + sq - 0.02, 12.44, ry + sq - 0.02, color_hex="#CBD5E1", width_pt=0.9, dashed=True)
        return

    if pack == TemplatePackId.journal_2026_tabs:
        head_ea, head_lat = _heading_fonts(deck)
        # Suite 4 (PDF #3 P3): Left solid panel + pale vertical trim + Vertical 目录/CONTENTS + Right crisp white outlined pill bars
        add_rect(slide, 0.0, 0.0, 3.34, 7.50, fill_hex=pal.s1, name="L2_toc_left_bg")
        add_rect(slide, 3.34, 0.0, 0.14, 7.50, fill_hex=blend_with_white(pal.s1, 0.62), name="L2_toc_trim")
        add_box_text(slide, 0.68, 2.24, 1.30, 3.00, "目\n录", size_pt=64.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, line_spacing=1.05, name="L3_toc_hero", ea_font=head_ea, latin_font=head_lat)
        add_box_text(slide, 2.02, 2.38, 0.56, 2.75, "C\nO\nN\nT\nE\nN\nT\nS", size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, line_spacing=1.18, name="L3_toc_en_hero", ea_font=ea_f, latin_font=lat_f)
        if aff_toc:
            _add_vector_crest_mini(slide, 9.64, 0.54, 0.46, pal.s1, mono_toc, ea_f, lat_f)
            add_box_text(slide, 9.98, 0.32, 3.00, 0.44, aff_toc, size_pt=14.0, bold=True, color_hex=pal.s1, name="L3_footer_right", ea_font=ea_f, latin_font=lat_f)

        n = len(items)
        pill_h = 0.80 if n <= 4 else 0.70
        step_y = 1.18 if n <= 4 else (1.02 if n == 5 else 0.90)
        start_y = max(1.06, 3.92 - ((n - 1) * step_y + pill_h) * 0.5)
        for idx, raw in enumerate(items):
            ry = start_y + idx * step_y
            cn, _ = _split_bilingual(raw, idx)
            cn_clean = re.sub(r"^\d{1,2}\s*[.、．:：)）-]?\s*", "", cn).strip() or cn
            add_rounded_box(slide, 5.04, ry, 5.14, pill_h, fill_hex="#FFFFFF", border_hex="#CBD5E1", border_pt=0.9, radius=0.50, name=f"L2_toc_pill_{idx}")
            add_box_text(slide, 5.42, ry, 0.86, pill_h, f"{idx + 1:02d}", size_pt=24.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, name=f"L3_toc_num_{idx}", ea_font=ea_f, latin_font=lat_f)
            add_box_text(slide, 6.36, ry, 3.64, pill_h, cn_clean, size_pt=21.0, bold=True, color_hex=pal.ink, name=f"L3_toc_cn_{idx}", ea_font=ea_f, latin_font=lat_f)
        return

    if pack == TemplatePackId.sidebar_arch_curve:
        head_ea, head_lat = _heading_fonts(deck)
        # Suite 5 (PDF #4 P3): Left solid deep panel + subtle right accent strip + Right home-plate chevron bars
        add_rect(slide, 0.0, 0.0, 3.48, 7.50, fill_hex=pal.s1, name="L2_toc_left_bg")
        add_rect(slide, 3.54, 0.0, 0.10, 7.50, fill_hex=blend_with_white(pal.s1, 0.72), name="L2_toc_trim")
        add_box_text(slide, 0.76, 2.24, 1.30, 3.00, "目\n录", size_pt=64.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, line_spacing=1.05, name="L3_toc_hero", ea_font=head_ea, latin_font=head_lat)
        add_box_text(slide, 2.12, 2.38, 0.56, 2.75, "C\nO\nN\nT\nE\nN\nT\nS", size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, line_spacing=1.18, name="L3_toc_en_hero", ea_font=ea_f, latin_font=lat_f)
        if aff_toc:
            _add_vector_crest_mini(slide, 9.64, 0.54, 0.46, pal.s1, mono_toc, ea_f, lat_f)
            add_box_text(slide, 9.98, 0.32, 3.00, 0.44, aff_toc, size_pt=14.0, bold=True, color_hex=pal.s1, name="L3_footer_right", ea_font=ea_f, latin_font=lat_f)

        n = len(items)
        bar_h = 0.76 if n <= 4 else 0.68
        step_y = 1.22 if n <= 4 else (1.04 if n == 5 else 0.92)
        start_y = max(1.06, 3.92 - ((n - 1) * step_y + bar_h) * 0.5)
        for idx, raw in enumerate(items):
            ry = start_y + idx * step_y
            cn, _ = _split_bilingual(raw, idx)
            cn_clean = re.sub(r"^\d{1,2}\s*[.、．:：)）-]?\s*", "", cn).strip() or cn
            add_rect(slide, 5.10, ry, 5.92, bar_h, fill_hex="#F6F7F9", border_hex="#E5E7EB", border_pt=0.6, name=f"L2_toc_bar_{idx}")
            add_polygon(
                slide,
                [(5.10, ry), (5.92, ry), (6.12, ry + bar_h * 0.5), (5.92, ry + bar_h), (5.10, ry + bar_h)],
                fill_hex=pal.s1,
                border_hex=None,
                name=f"L2_toc_chev_{idx}",
            )
            add_box_text(slide, 5.14, ry, 0.80, bar_h, f"{idx + 1:02d}", size_pt=22.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, name=f"L3_toc_num_{idx}", ea_font=ea_f, latin_font=lat_f)
            add_box_text(slide, 6.46, ry, 4.40, bar_h, cn_clean, size_pt=21.0, bold=True, color_hex=pal.s1, name=f"L3_toc_cn_{idx}", ea_font=ea_f, latin_font=lat_f)
        return

    # Suite 1 (开题答辩 · 典藏蓝): Reference PDF Page 2 Split-Panel TOC
    head_ea, head_lat = _heading_fonts(deck)
    sub_tint = blend_with_white(pal.s4, 0.56)
    rule_tint = blend_with_white(pal.s3, 0.42)
    add_rect(slide, 0.0, 0.0, 3.45, 7.50, fill_hex=roles["c1"], name="L2_toc_left_bg")
    _is_defense_toc = any(k in (deck.meta.deck_title or "") for k in ("答辩", "开题", "学位", "博士", "硕士"))
    toc_kicker = "ACADEMIC RESEARCH · THESIS DEFENSE" if _is_defense_toc else (disc_toc.en_kicker or "PRESENTATION · OVERVIEW")
    add_box_text(slide, 0.34, 0.36, 2.82, 0.30, toc_kicker, size_pt=10.5, bold=True, color_hex=sub_tint, align=PP_ALIGN.LEFT, name="L3_toc_tag", ea_font=ea_f, latin_font=lat_f)
    add_box_text(slide, 0.56, 1.88, 1.10, 2.95, "目\n录", size_pt=72.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.02, name="L3_toc_hero", ea_font=head_ea, latin_font=head_lat)
    tb_en = add_box_text(slide, 1.76, 3.12, 1.60, 0.44, "CONTENTS", size_pt=16.5, bold=True, color_hex=sub_tint, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.0, name="L3_toc_en_hero", ea_font=ea_f, latin_font=lat_f)
    tb_en.rotation = 90.0
    add_box_text(slide, 0.34, 6.02, 2.82, 0.68, deck.meta.deck_title, size_pt=11.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.BOTTOM, line_spacing=1.15, name="L3_footer_left", ea_font=ea_f, latin_font=lat_f)
    if deck.meta.deck_subtitle:
        add_box_text(slide, 0.34, 6.76, 2.82, 0.38, deck.meta.deck_subtitle, size_pt=9.5, bold=False, color_hex=sub_tint, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, line_spacing=1.1, name="L3_footer_sub", ea_font=ea_f, latin_font=lat_f)
    if aff_toc:
        _add_vector_crest_mini(slide, 9.40, 0.54, 0.44, roles["c1"], mono_toc, ea_f, lat_f)
        add_box_text(slide, 9.74, 0.32, 3.22, 0.42, aff_toc, size_pt=14.0, bold=True, color_hex=roles["c1"], align=PP_ALIGN.LEFT, name="L3_footer_right", ea_font=ea_f, latin_font=lat_f)

    n = len(items)
    tile_s = 0.78 if n <= 4 else 0.72
    step_y = 1.32 if n <= 3 else (1.16 if n == 4 else (1.04 if n == 5 else 0.94))
    total_h = (n - 1) * step_y + tile_s
    start_y = max(0.96, 3.86 - total_h * 0.5)

    toc_pages = _resolve_toc_page_numbers(deck, items)
    for idx, raw in enumerate(items):
        ry = start_y + idx * step_y
        cn, en = _split_bilingual(raw, idx)
        cn_clean = re.sub(r"^\d{1,2}\s*[.、．:：)）-]?\s*", "", cn).strip() or cn
        tile_c = roles["c1"]
        add_rounded_box(slide, 4.66, ry, tile_s, tile_s, fill_hex=tile_c, border_hex=None, radius=0.14, name=f"L2_toc_num_{idx}")
        add_box_text(slide, 4.66, ry, tile_s, tile_s, f"{idx+1:02d}", size_pt=24.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_toc_num_{idx}", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 5.74, ry + (0.04 if en else 0.16), 5.80, 0.42, cn_clean, size_pt=22.0, bold=True, color_hex=pal.ink, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_toc_cn_{idx}", ea_font=ea_f, latin_font=lat_f)
        if en:
            add_box_text(slide, 5.74, ry + 0.46, 5.60, 0.24, en, size_pt=11.5, bold=False, color_hex="#64748B", name=f"L3_toc_sub_{idx}", ea_font=ea_f, latin_font=lat_f)
        pg_no = toc_pages[idx] if idx < len(toc_pages) else (idx + 3)
        add_box_text(slide, 11.62, ry + 0.16, 0.82, 0.32, f"P.{pg_no:02d}", size_pt=11.5, bold=True, color_hex=roles["c2"], align=PP_ALIGN.RIGHT, name=f"L3_toc_page_{idx}", ea_font=ea_f, latin_font=lat_f)
        add_line(slide, 5.74, ry + tile_s - 0.02, 12.44, ry + tile_s - 0.02, color_hex=rule_tint, width_pt=1.25, dashed=True)


# ---------------------------------------------------------------------------
# Deep-Navy Cutout-Trapezoid Bilingual Header + Pure-White Inline Takeaway
# ---------------------------------------------------------------------------

def _add_vector_crest_mini(slide, cx_in: float, cy_in: float, diam_in: float, color_hex: str, monogram: str, ea_f: str, lat_f: str) -> None:
    r = diam_in * 0.5
    o = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(cx_in - r), Inches(cy_in - r), Inches(diam_in), Inches(diam_in))
    o.fill.background()
    o.line.color.rgb = _rgb(color_hex)
    o.line.width = Pt(1.2)
    o.name = "L2_toc_crest_o"
    add_box_text(slide, cx_in - r, cy_in - r, diam_in, diam_in, monogram, size_pt=9.5, bold=True, color_hex=color_hex, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_toc_tag", ea_font=ea_f, latin_font=lat_f)


def add_v5_header(
    slide,
    spec: SlideSpec,
    deck: DeckSpec,
    pal: ScientificPalette,
    total_slides: int,
) -> float:
    """Render flush-white top navigation header bar, Flagship 09/10, or Atelier 06/07/08 header."""
    variant = spec.header_variant or "nav_tabs"
    if variant in ("journal_spine", "consulting_watermark"):
        from .flagship_layouts import add_flagship_header
        fg_y = add_flagship_header(slide, spec, deck, pal, total_slides)
        if fg_y is not None:
            return fg_y
    from .theme_atelier import add_atelier_header
    atelier_y = add_atelier_header(slide, spec, deck, pal, total_slides)
    if atelier_y is not None:
        return atelier_y
    ea_f, lat_f = _fonts(deck)
    disc = get_discipline(getattr(deck.meta, "discipline", None))
    from .v5_covers import _deck_monogram

    disc_mono = _deck_monogram(deck, disc)
    variant = spec.header_variant or "nav_tabs"

    roles = pal.slide_roles()
    accents = roles["accents"]

    if variant == "editorial":
        for si in range(5):
            add_rect(slide, 0.42 + si * 0.28, 0.16, 0.24, 0.06, fill_hex=accents[si], name=f"L2_editorial_rule_{si}")
        add_box_text(slide, 0.42, 0.26, 9.72, 0.46, spec.title, size_pt=20.5, bold=True, color_hex=pal.ink, line_spacing=1.08, name="L3_title", ea_font=ea_f, latin_font=lat_f)
        add_rounded_box(slide, 11.68, 0.30, 1.25, 0.34, fill_hex=roles["tints"][0], border_hex=roles["borders"][0], border_pt=0.75, radius=0.40, name="L2_page_badge")
        add_box_text(slide, 11.68, 0.30, 1.25, 0.34, f"{spec.slide_no:02d} / {total_slides:02d}", size_pt=11.5, bold=True, color_hex=roles["c1"], align=PP_ALIGN.CENTER, name="L3_page_num", ea_font=ea_f, latin_font=lat_f)
        add_rect(slide, 0.42, 0.84, 0.07, 0.30, fill_hex=roles["c1"], name="L2_editorial_tick")
        add_box_text(
            slide, 0.58, 0.78, 12.32, 0.42,
            spec.takeaway, size_pt=14.0, bold=False, color_hex=pal.muted,
            highlight_phrase=spec.takeaway_highlight, highlight_color_hex=roles["c2"],
            line_spacing=1.12, name="L3_takeaway", ea_font=ea_f, latin_font=lat_f,
        )
        add_line(slide, 0.42, 1.26, 12.91, 1.26, color_hex="#CBD5E1", width_pt=0.85)
        return 1.38

    if variant == "solid_bar":
        add_rect(slide, 0.0, 0.0, 13.333, 0.58, fill_hex=roles["c1"], name="L2_solid_hdr_bg")
        add_rect(slide, 0.0, 0.58, 13.333, 0.04, fill_hex=pal.s3, name="L2_solid_hdr_rule")
        add_rounded_box(slide, 0.40, 0.11, 0.86, 0.36, fill_hex="#FFFFFF", border_hex=None, radius=0.35, name="L2_solid_crest")
        add_box_text(slide, 0.40, 0.11, 0.86, 0.36, disc_mono, size_pt=11.5, bold=True, color_hex=roles["c1"], align=PP_ALIGN.CENTER, name="L3_nav_crest", ea_font=ea_f, latin_font=lat_f)
        sec_heading = _clean_section_heading(spec)
        add_box_text(slide, 1.40, 0.08, 9.80, 0.42, sec_heading, size_pt=18.5, bold=True, color_hex="#FFFFFF", name="L3_title", ea_font=ea_f, latin_font=lat_f)
        add_rounded_box(slide, 11.68, 0.12, 1.25, 0.34, fill_hex=roles["c2"], border_hex=None, radius=0.35, name="L2_solid_pg_pill")
        add_box_text(slide, 11.68, 0.12, 1.25, 0.34, f"P.{spec.slide_no:02d}/{total_slides:02d}", size_pt=11.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, name="L3_page_num", ea_font=ea_f, latin_font=lat_f)

        add_rounded_box(slide, 0.40, 0.80, 1.24, 0.32, fill_hex=roles["c1"], border_hex=None, radius=0.14, name="L2_takeaway_badge")
        add_box_text(slide, 0.40, 0.80, 1.24, 0.32, spec.takeaway_badge or "核心要点", size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, name="L3_takeaway_badge", ea_font=ea_f, latin_font=lat_f)
        add_box_text(
            slide, 1.76, 0.76, 11.17, 0.40,
            spec.takeaway, size_pt=14.5, bold=True, color_hex=pal.ink,
            highlight_phrase=spec.takeaway_highlight, highlight_color_hex=roles["c2"],
            align=PP_ALIGN.LEFT, line_spacing=1.08, name="L3_takeaway", ea_font=ea_f, latin_font=lat_f,
        )
        add_line(slide, 0.40, 1.24, 12.93, 1.24, color_hex="#CBD5E1", width_pt=0.85)
        return 1.38

    is_pdf = spec.layout_id.value.startswith("pdf_")
    _skip_secs = {"封面", "目录", "致谢", "致谢与交流", "参考文献"}
    _deck_secs: List[str] = []
    for _s in deck.slides:
        _sn = (_s.section_name or "").strip()
        if _sn and _sn not in _skip_secs and _s.slide_type.value not in ("cover", "toc", "closing") and _sn not in _deck_secs:
            _deck_secs.append(_sn)
    tabs_raw = (spec.nav_sections or _deck_secs or ["背景与目标", "核心方法", "关键结果", "总结展望"])[:6]
    active_idx = max(0, min(spec.active_nav_idx, len(tabs_raw) - 1))
    sec_raw = (spec.section_name or spec.title or "研究内容").strip()
    sec_heading = _clean_section_heading(spec)
    sec_short = sec_heading.split("：")[0].split("·")[0][:10]
    aff_hdr = (deck.meta.affiliation or "").strip()
    if aff_hdr in ("School of Pharmaceutical Sciences", "药学院计算与合成实验室"):
        aff_hdr = ""

    if variant == "diamond_minimal":
        # Suite 02 (菱徽极简白 · 节点导轨): 0.75 pt horizontal progress rail + solid 6x6pt diamond active node + hollow circles
        n_tabs = max(len(tabs_raw), 1)
        x_first = 1.05
        x_last = 12.28
        rail_y = 0.23
        step_x = (x_last - x_first) / max(n_tabs - 1, 1) if n_tabs > 1 else 0.0
        if n_tabs > 1:
            add_line(slide, x_first, rail_y, x_last, rail_y, color_hex="#CBD5E1", width_pt=0.75)
            if active_idx > 0:
                add_line(slide, x_first, rail_y, x_first + active_idx * step_x, rail_y, color_hex=pal.s1, width_pt=0.9)
        lbl_w = min(1.92, (12.40 / n_tabs) - 0.06)
        for t_i, raw_tab in enumerate(tabs_raw):
            nx = (x_first + t_i * step_x) if n_tabs > 1 else 6.666
            cn_lbl, _ = _split_bilingual(raw_tab, t_i, en_subs=disc.panel_labels.get("en_subs"))
            if t_i == active_idx:
                r_dia = 0.065  # ~9.4 pt tip-to-tip (~6.6 pt side rotated square diamond)
                add_polygon(
                    slide,
                    [(nx, rail_y - r_dia), (nx + r_dia, rail_y), (nx, rail_y + r_dia), (nx - r_dia, rail_y)],
                    fill_hex=pal.s1,
                    border_hex=None,
                    name=f"L2_rail_dia_{t_i}",
                )
                add_box_text(slide, nx - lbl_w * 0.5, 0.32, lbl_w, 0.26, cn_lbl, size_pt=12.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, name=f"L3_nav_tab_{t_i}", ea_font=ea_f, latin_font=lat_f)
            else:
                r_dot = 0.048
                dot = slide.shapes.add_shape(
                    MSO_SHAPE.OVAL,
                    Inches(nx - r_dot), Inches(rail_y - r_dot), Inches(r_dot * 2), Inches(r_dot * 2),
                )
                dot.fill.solid()
                dot.fill.fore_color.rgb = _rgb("#FFFFFF")
                dot.line.color.rgb = _rgb("#94A3B8")
                dot.line.width = Pt(0.85)
                dot.name = f"L2_rail_dot_{t_i}"
                add_box_text(slide, nx - lbl_w * 0.5, 0.32, lbl_w, 0.26, cn_lbl, size_pt=11.0, bold=False, color_hex="#94A3B8", align=PP_ALIGN.CENTER, name=f"L3_nav_tab_{t_i}", ea_font=ea_f, latin_font=lat_f)
        add_line(slide, 0.46, 0.61, 12.87, 0.61, color_hex="#E2E8F0", width_pt=0.5)
        head_ea, head_lat = _heading_fonts(deck)
        add_box_text(slide, 0.46, 0.70, 10.76, 0.40, sec_raw if is_pdf else sec_heading, size_pt=20.5, bold=True, color_hex=pal.s1, line_spacing=1.02, name="L3_title", ea_font=head_ea, latin_font=head_lat)
        if not is_pdf:
            add_box_text(
                slide, 0.46, 1.08, 12.41, 0.34,
                spec.takeaway, size_pt=14.0, bold=False, color_hex=pal.ink,
                highlight_phrase=spec.takeaway_highlight, highlight_color_hex=roles["c2"],
                align=PP_ALIGN.LEFT, line_spacing=1.06, name="L3_takeaway", ea_font=ea_f, latin_font=lat_f,
            )
            return 1.42
        return 1.16

    if variant == "trapezoid_hang":
        # Suite 03 (暖灰极简商务): Top-left chamfered dark badge (`01` + active chapter) + pure-white right progress bars
        n_tabs = max(len(tabs_raw), 1)
        active_cn, _ = _split_bilingual(tabs_raw[active_idx], active_idx, en_subs=disc.panel_labels.get("en_subs"))
        badge_h = 0.56
        # Right edge angled at exact 15 deg: tan(15 deg) * 0.56 = 0.150 in
        add_polygon(
            slide,
            [(0.0, 0.0), (3.78, 0.0), (3.63, badge_h), (0.0, badge_h)],
            fill_hex=pal.s1,
            border_hex=None,
            name="L2_chamfer_badge",
        )
        add_box_text(slide, 0.28, 0.04, 0.56, 0.48, f"{active_idx + 1:02d}", size_pt=16.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, name="L3_chamfer_num", ea_font=ea_f, latin_font=lat_f)
        add_line(slide, 0.90, 0.14, 0.90, 0.42, color_hex=blend_with_white(pal.s1, 0.45), width_pt=0.85)
        add_box_text(slide, 1.04, 0.04, 2.48, 0.48, active_cn[:10], size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.LEFT, name="L3_chamfer_lbl", ea_font=ea_f, latin_font=lat_f)

        # Right pure-white minimalist chapter progress short bars
        bar_area_x = 4.24
        bar_area_w = 8.62
        gap_b = 0.18
        seg_w = (bar_area_w - gap_b * (n_tabs - 1)) / n_tabs
        for t_i, raw_tab in enumerate(tabs_raw):
            sx = bar_area_x + t_i * (seg_w + gap_b)
            cn_lbl, _ = _split_bilingual(raw_tab, t_i, en_subs=disc.panel_labels.get("en_subs"))
            is_act = t_i == active_idx
            add_box_text(slide, sx, 0.10, seg_w, 0.22, f"{t_i + 1:02d} {cn_lbl[:5]}", size_pt=10.5, bold=is_act, color_hex=pal.s1 if is_act else "#94A3B8", align=PP_ALIGN.LEFT, name=f"L3_nav_tab_{t_i}", ea_font=ea_f, latin_font=lat_f)
            add_rounded_box(
                slide,
                sx,
                0.38,
                seg_w,
                0.055,
                fill_hex=pal.s1 if is_act else (blend_with_white(pal.s1, 0.65) if t_i < active_idx else "#E2E8F0"),
                border_hex=None,
                radius=0.50,
                name=f"L2_prog_bar_{t_i}",
            )
        add_line(slide, 0.0, 0.58, 13.333, 0.58, color_hex="#E2E8F0", width_pt=0.5)
        head_ea, head_lat = _heading_fonts(deck)
        add_box_text(slide, 0.46, 0.70, 10.76, 0.40, sec_raw if is_pdf else sec_heading, size_pt=20.5, bold=True, color_hex=pal.s1, line_spacing=1.02, name="L3_title", ea_font=head_ea, latin_font=head_lat)
        if not is_pdf:
            add_box_text(
                slide, 0.46, 1.08, 12.41, 0.34,
                spec.takeaway, size_pt=14.0, bold=False, color_hex=pal.ink,
                highlight_phrase=spec.takeaway_highlight, highlight_color_hex=roles["c2"],
                align=PP_ALIGN.LEFT, line_spacing=1.06, name="L3_takeaway", ea_font=ea_f, latin_font=lat_f,
            )
            return 1.42
        return 1.16

    if variant == "top_tab_cards":
        # Suite 04 (胶囊页签): Adaptive left title (no brutal truncation) + deduplicated right pills
        raw_deck_t = (deck.meta.deck_title or "汇报演示").strip()
        short_deck_t = raw_deck_t if len(raw_deck_t) <= 18 else (raw_deck_t[:17].rstrip() + "…")
        hdr_pt = 12.2 if len(short_deck_t) <= 11 else (11.0 if len(short_deck_t) <= 15 else 10.0)
        add_rect(slide, 0.46, 0.19, 0.045, 0.24, fill_hex=pal.s1, name="L2_pill_hdr_tick")
        add_box_text(slide, 0.60, 0.12, 3.24, 0.38, short_deck_t, size_pt=hdr_pt, bold=True, color_hex=pal.ink, align=PP_ALIGN.LEFT, name="L3_pill_hdr_title", ea_font=ea_f, latin_font=lat_f)

        dedup_tabs: List[str] = []
        active_mapped = 0
        for t_i, raw_tab in enumerate(tabs_raw):
            cn_lbl, _ = _split_bilingual(raw_tab, t_i, en_subs=disc.panel_labels.get("en_subs"))
            cn_clean = re.sub(r"\s*[（(]续(?:\s*\d+)?[)）]\s*$", "", cn_lbl).strip() or cn_lbl
            if cn_clean in dedup_tabs:
                if t_i == active_idx:
                    active_mapped = dedup_tabs.index(cn_clean)
            else:
                if t_i == active_idx:
                    active_mapped = len(dedup_tabs)
                dedup_tabs.append(cn_clean)
        dedup_tabs = dedup_tabs[:6] or ["核心内容"]
        n_tabs = len(dedup_tabs)
        pill_area_x = 3.96
        pill_area_w = 8.91
        gap = 0.09
        pill_w = min(2.05, (pill_area_w - gap * (n_tabs - 1)) / n_tabs)
        start_px = pill_area_x + (pill_area_w - (pill_w * n_tabs + gap * (n_tabs - 1)))
        for t_i, cn_lbl in enumerate(dedup_tabs):
            tx = start_px + t_i * (pill_w + gap)
            lbl_show = cn_lbl if len(cn_lbl) <= 7 else cn_lbl[:7]
            p_pt = 11.4 if len(lbl_show) <= 5 else 10.6
            if t_i == active_mapped:
                add_rounded_box(slide, tx, 0.15, pill_w, 0.33, fill_hex=pal.s1, border_hex=None, radius=0.50, name=f"L2_tab_pill_{t_i}")
                add_box_text(slide, tx + 0.04, 0.15, pill_w - 0.08, 0.33, lbl_show, size_pt=p_pt, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, name=f"L3_nav_tab_{t_i}", ea_font=ea_f, latin_font=lat_f)
            else:
                add_rounded_box(slide, tx, 0.15, pill_w, 0.33, fill_hex=None, border_hex="#CBD5E1", border_pt=0.75, radius=0.50, name=f"L2_tab_pill_{t_i}")
                add_box_text(slide, tx + 0.04, 0.15, pill_w - 0.08, 0.33, lbl_show, size_pt=p_pt, bold=False, color_hex="#64748B", align=PP_ALIGN.CENTER, name=f"L3_nav_tab_{t_i}", ea_font=ea_f, latin_font=lat_f)
        add_line(slide, 0.46, 0.60, 12.87, 0.60, color_hex="#E2E8F0", width_pt=0.5)
        head_ea, head_lat = _heading_fonts(deck)
        add_box_text(slide, 0.46, 0.70, 10.76, 0.40, sec_raw if is_pdf else sec_heading, size_pt=20.5, bold=True, color_hex=pal.s1, line_spacing=1.02, name="L3_title", ea_font=head_ea, latin_font=head_lat)
        if not is_pdf:
            add_box_text(
                slide, 0.46, 1.08, 12.41, 0.34,
                spec.takeaway, size_pt=14.0, bold=False, color_hex=pal.ink,
                highlight_phrase=spec.takeaway_highlight, highlight_color_hex=roles["c2"],
                align=PP_ALIGN.LEFT, line_spacing=1.06, name="L3_takeaway", ea_font=ea_f, latin_font=lat_f,
            )
            return 1.42
        return 1.16

    if variant == "left_sidebar":
        # Suite 05 (拱顶侧栏 · 左侧竖向目录): Ultra-narrow 1.35 in arch-dome dark left sidebar + 3pt light accent bar + pure-white canvas
        sb_w = 1.35
        add_polygon(slide, _sidebar_arch_top_pts(sb_w, crown_h=0.22, total_h=7.50), fill_hex=pal.s1, border_hex=None, name="L2_sidebar_bg")
        # Subtle inner arch emblem circle
        ring_o = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(0.32), Inches(0.28), Inches(0.71), Inches(0.71))
        ring_o.fill.background()
        ring_o.line.color.rgb = _rgb(blend_with_white(pal.s1, 0.60))
        ring_o.line.width = Pt(1.0)
        ring_o.name = "L2_sb_crest_out"
        add_box_text(slide, 0.24, 0.34, 0.87, 0.58, disc_mono, size_pt=15.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, name="L3_nav_crest", ea_font=ea_f, latin_font=lat_f)
        add_line(slide, 0.24, 1.14, 1.11, 1.14, color_hex=blend_with_white(pal.s1, 0.38), width_pt=0.6)

        step_y = 0.88
        start_y = 1.34
        for t_i, raw_tab in enumerate(tabs_raw):
            ty = start_y + t_i * step_y
            cn_lbl, _ = _split_bilingual(raw_tab, t_i, en_subs=disc.panel_labels.get("en_subs"))
            if t_i == active_idx:
                add_rounded_box(slide, 0.12, ty, sb_w - 0.20, 0.72, fill_hex=blend_with_white(pal.s1, 0.14), border_hex=None, radius=0.10, name=f"L2_sb_active_bg_{t_i}")
                add_rect(slide, 0.04, ty + 0.08, 0.042, 0.56, fill_hex=blend_with_white(pal.s1, 0.76), name=f"L2_sb_active_bar_{t_i}")
                add_box_text(slide, 0.18, ty + 0.06, sb_w - 0.26, 0.24, f"{t_i + 1:02d}", size_pt=10.5, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.LEFT, name=f"L3_nav_num_{t_i}", ea_font=ea_f, latin_font=lat_f)
                add_box_text(slide, 0.18, ty + 0.30, sb_w - 0.26, 0.36, cn_lbl[:5], size_pt=11.5, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.LEFT, name=f"L3_nav_tab_{t_i}", ea_font=ea_f, latin_font=lat_f)
            else:
                add_box_text(slide, 0.18, ty + 0.06, sb_w - 0.26, 0.24, f"{t_i + 1:02d}", size_pt=10.5, bold=False, color_hex="#CBD5E1", align=PP_ALIGN.LEFT, name=f"L3_nav_num_{t_i}", ea_font=ea_f, latin_font=lat_f)
                add_box_text(slide, 0.18, ty + 0.30, sb_w - 0.26, 0.36, cn_lbl[:5], size_pt=11.0, bold=False, color_hex="#E2E8F0", align=PP_ALIGN.LEFT, name=f"L3_nav_tab_{t_i}", ea_font=ea_f, latin_font=lat_f)

        head_ea, head_lat = _heading_fonts(deck)
        add_box_text(slide, 1.62, 0.26, 11.20, 0.46, sec_raw if is_pdf else sec_heading, size_pt=21.0, bold=True, color_hex=pal.s1, line_spacing=1.02, name="L3_title", ea_font=head_ea, latin_font=head_lat)
        add_line(slide, 1.62, 0.78, 12.87, 0.78, color_hex="#E2E8F0", width_pt=0.5)
        return 0.90

    # Default & Suite 01 (典藏蓝 · 经典标尺线): Ultra-minimal horizontal text TOC + 2.5pt active short underline + 0.5pt full hairline (zero blocks/pills)
    nav_start_x = 0.46
    nav_total_w = 11.70
    tab_w = nav_total_w / max(len(tabs_raw), 1)
    for t_i, raw_tab in enumerate(tabs_raw):
        tx = nav_start_x + t_i * tab_w
        cn_lbl, _ = _split_bilingual(raw_tab, t_i, en_subs=disc.panel_labels.get("en_subs"))
        if t_i == active_idx:
            add_box_text(slide, tx + 0.04, 0.11, tab_w - 0.08, 0.38, cn_lbl, size_pt=13.5, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, name=f"L3_nav_tab_{t_i}", ea_font=ea_f, latin_font=lat_f)
            ul_w = min(1.06, tab_w * 0.56)
            ul_x = tx + (tab_w - ul_w) * 0.5
            add_rect(slide, ul_x, 0.545, ul_w, 0.035, fill_hex=pal.s1, name=f"L2_nav_active_line_{t_i}")
        else:
            add_box_text(slide, tx + 0.04, 0.11, tab_w - 0.08, 0.38, cn_lbl, size_pt=13.5, bold=False, color_hex="#64748B", align=PP_ALIGN.CENTER, name=f"L3_nav_tab_{t_i}", ea_font=ea_f, latin_font=lat_f)
    add_box_text(slide, 12.28, 0.14, 0.58, 0.32, disc_mono, size_pt=10.5, bold=True, color_hex="#94A3B8", align=PP_ALIGN.RIGHT, name="L3_nav_crest", ea_font=ea_f, latin_font=lat_f)
    add_line(slide, 0.46, 0.58, 12.87, 0.58, color_hex="#CBD5E1", width_pt=0.5)

    head_ea, head_lat = _heading_fonts(deck)
    if is_pdf:
        add_box_text(slide, 0.46, 0.70, 10.76, 0.40, sec_raw, size_pt=20.5, bold=True, color_hex=pal.s1, line_spacing=1.02, name="L3_title", ea_font=head_ea, latin_font=head_lat)
        return 1.16

    # Legacy v5_* Row 2 & Row 3 takeaway
    add_rect(slide, 0.40, 0.70, 0.06, 0.24, fill_hex=roles["c1"], name="L2_sec_bar")
    add_box_text(slide, 0.54, 0.65, 9.20, 0.34, sec_heading, size_pt=18.5, bold=True, color_hex=roles["c1"], line_spacing=1.05, name="L3_title", ea_font=head_ea, latin_font=head_lat)
    add_box_text(slide, 9.90, 0.69, 3.03, 0.26, f"{sec_short} · {spec.slide_no:02d} / {total_slides:02d}", size_pt=11.0, bold=False, color_hex="#64748B", align=PP_ALIGN.RIGHT, name="L3_page_num", ea_font=ea_f, latin_font=lat_f)
    add_line(slide, 0.40, 1.01, 12.93, 1.01, color_hex="#CBD5E1", width_pt=0.85)

    if spec.takeaway_badge:
        add_rounded_box(slide, 0.40, 1.07, 1.24, 0.30, fill_hex=roles["c1"], border_hex=None, radius=0.08, name="L2_takeaway_badge")
        add_box_text(slide, 0.40, 1.07, 1.24, 0.30, spec.takeaway_badge, size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, name="L3_takeaway_badge", ea_font=ea_f, latin_font=lat_f)
        add_box_text(
            slide, 1.76, 1.04, 11.17, 0.36,
            spec.takeaway, size_pt=14.5, bold=True, color_hex=pal.ink,
            highlight_phrase=spec.takeaway_highlight, highlight_color_hex=roles["c2"],
            align=PP_ALIGN.LEFT, line_spacing=1.08, name="L3_takeaway", ea_font=ea_f, latin_font=lat_f,
        )
    else:
        add_box_text(
            slide, 0.40, 1.04, 12.53, 0.36,
            spec.takeaway, size_pt=14.5, bold=True, color_hex=pal.ink,
            highlight_phrase=spec.takeaway_highlight, highlight_color_hex=roles["c2"],
            align=PP_ALIGN.LEFT, line_spacing=1.08, name="L3_takeaway", ea_font=ea_f, latin_font=lat_f,
        )
    return 1.42


def add_v5_bottom_banner(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette) -> None:
    """Render elevated pure-white bottom synthesis bar & footer (cleanly omitted on pdf_* layouts)."""
    is_pdf = spec.layout_id.value.startswith("pdf_")
    if is_pdf:
        return
    ea_f, lat_f = _fonts(deck)
    total = len(deck.slides)
    is_sb = (spec.header_variant or "") == "left_sidebar"

    if not is_pdf:
        banner = spec.bottom_banner or {}
        mode = banner.get("mode", "bar")
        y, h = 6.26, 0.48
        if mode == "triple_pill":
            t_left = banner.get("left", "高选择性构象预组织")
            t_mid = banner.get("center", spec.takeaway[:26] or "核心机理突破")
            t_right = banner.get("right", "可逆共价低脱靶风险")
            add_rounded_box(slide, 0.40, y, 3.65, h, fill_hex="#FFFFFF", border_hex=pal.s4, border_pt=0.85, radius=0.45, shadow=True)
            add_box_text(slide, 0.50, y, 3.45, h, t_left, size_pt=14.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)

            add_rounded_box(slide, 4.46, y - 0.02, 4.41, h + 0.04, fill_hex="#FFFFFF", border_hex=pal.s1, border_pt=1.0, radius=0.45, shadow=True)
            add_box_text(slide, 4.58, y - 0.02, 4.17, h + 0.04, t_mid, size_pt=14.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)

            add_rounded_box(slide, 9.28, y, 3.65, h, fill_hex="#FFFFFF", border_hex=pal.s4, border_pt=0.85, radius=0.45, shadow=True)
            add_box_text(slide, 9.38, y, 3.45, h, t_right, size_pt=14.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)

            add_line(slide, 4.09, y + h / 2, 4.42, y + h / 2, color_hex=pal.s2, width_pt=1.5, arrow_end=True)
            add_line(slide, 8.91, y + h / 2, 9.24, y + h / 2, color_hex=pal.s2, width_pt=1.5, arrow_end=True)
        elif mode == "solid_bar":
            add_rounded_box(slide, 0.40, y, 12.53, h, fill_hex=pal.s1, border_hex=None, radius=0.18, shadow=True, name="L2_bottom_bar")
            badge = banner.get("badge", "突破")
            add_rounded_box(slide, 0.48, y + 0.07, 1.38, h - 0.14, fill_hex="#FFFFFF", border_hex=None, radius=0.22)
            add_box_text(slide, 0.48, y + 0.07, 1.38, h - 0.14, badge, size_pt=14.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
            add_box_text(slide, 2.02, y, 10.76, h, banner.get("text", spec.takeaway), size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.LEFT, ea_font=ea_f, latin_font=lat_f)
        else:
            badge_c = "#B91C1C" if mode == "rose_quote" else pal.s1
            add_line(slide, 0.40, y - 0.06, 12.93, y - 0.06, color_hex="#CBD5E1", width_pt=0.85)
            badge = banner.get("badge", "核心总结")
            add_rounded_box(slide, 0.40, y + 0.04, 1.44, h - 0.08, fill_hex=badge_c, border_hex=None, radius=0.08, name="L2_bottom_bar")
            add_box_text(slide, 0.40, y + 0.04, 1.44, h - 0.08, badge, size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
            b_text = (banner.get("text") or "").strip()
            if not b_text or b_text == (spec.takeaway or "").strip():
                alt = next((ins.body for ins in reversed(spec.insights) if ins.body and ins.body.strip() != (spec.takeaway or "").strip()), "")
                b_text = alt or (f"核心结论：{spec.title}" if (spec.takeaway or "").strip() else spec.title)
            add_box_text(slide, 2.00, y, 10.93, h, b_text, size_pt=14.5, bold=True, color_hex=pal.ink, align=PP_ALIGN.LEFT, ea_font=ea_f, latin_font=lat_f)

    # Subtle bottom rule + citation + page counter footer (11.0 pt)
    disc_f = get_discipline(getattr(deck.meta, "discipline", None))
    aff_foot = deck.meta.affiliation
    if not aff_foot or aff_foot in ("School of Pharmaceutical Sciences", "药学院计算与合成实验室"):
        aff_foot = disc_f.default_affiliation
    fx0 = 2.62 if is_sb else 0.40
    fw_left = 7.00 if is_sb else 9.20
    add_box_text(slide, fx0, 6.90, fw_left, 0.32, spec.footer_left, size_pt=11.0, bold=False, color_hex="#64748B", name="L3_footer_left", ea_font=ea_f, latin_font=lat_f)
    add_box_text(slide, 9.80, 6.90, 3.13, 0.32, f"{aff_foot} · {spec.slide_no:02d}/{total:02d}", size_pt=11.0, bold=False, color_hex="#64748B", align=PP_ALIGN.RIGHT, name="L3_footer_right", ea_font=ea_f, latin_font=lat_f)


# ---------------------------------------------------------------------------
# 8 v5.0 Pure-White Elevated Modular Layouts
# ---------------------------------------------------------------------------

def _build_lit_overview_dual_card(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    ea_f, lat_f = _fonts(deck)
    disc = get_discipline(getattr(deck.meta, "discipline", None))
    pl = disc.panel_labels
    roles = pal.slide_roles()
    accents, tints = roles["accents"], roles["tints"]
    add_rounded_box(slide, 0.40, 1.48, 8.44, 4.64, fill_hex="#FFFFFF", border_hex=pal.s3, border_pt=1.0, dashed=True, radius=0.05, name="L2_left_dashed_box")

    panel_title = (spec.figure_bottom_note or pl["lit_overview"]).split("|")[0]
    add_chamfered_header_tab(slide, 1.72, 1.35, 5.80, 0.30, panel_title, fill_hex=roles["c1"], ea_font=ea_f, latin_font=lat_f, name="L2_fig_pill")

    assets_n = len(spec.figure_spec.assets) if spec.figure_spec else 0
    if assets_n <= 1:
        add_rounded_box(slide, 0.52, 1.84, 8.20, 2.96, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.75, radius=0.06, shadow=True, name="L2_subframe_main")
    else:
        add_rounded_box(slide, 0.52, 1.84, 3.42, 2.96, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.75, radius=0.06, shadow=True, name="L2_subframe_left")
        add_rounded_box(slide, 5.28, 1.84, 3.42, 2.96, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.75, radius=0.06, shadow=True, name="L2_subframe_right")

    if spec.figure_spec:
        figure_renderer(slide, spec.figure_spec, pal, override_box=get_v5_figure_box(LayoutId.lit_overview_dual_card), ea_font=ea_f, latin_font=lat_f)
        tag_xs = (0.62, 5.38)
        for idx, asset in enumerate(spec.figure_spec.assets[:2]):
            if asset.sublabel:
                tx = tag_xs[idx]
                add_rounded_box(slide, tx, 1.92, 1.54, 0.24, fill_hex="#FFFFFF", border_hex=pal.s4, border_pt=0.7, radius=0.45, name=f"L2_mol_tag_{idx}")
                add_box_text(slide, tx + 0.04, 1.92, 1.46, 0.24, asset.sublabel, size_pt=14.0, bold=True, color_hex=accents[idx % 4], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.0, name=f"L3_mol_tag_{idx}", ea_font=ea_f, latin_font=lat_f)

    for idx, ins in enumerate(spec.insights[:2]):
        cx = 0.52 + idx * 4.16
        ac_c = accents[idx % 4]
        add_rounded_box(slide, cx, 4.92, 4.02, 1.08, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.75, radius=0.08, shadow=True, name=f"L2_left_ins_{idx}")
        add_rect(slide, cx + 0.02, 4.94, 3.98, 0.34, fill_hex=tints[idx % 4])
        add_rounded_box(slide, cx + 0.10, 4.97, 0.40, 0.28, fill_hex=ac_c, border_hex=None, radius=0.22)
        add_box_text(slide, cx + 0.10, 4.97, 0.40, 0.28, ins.index, size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, cx + 0.56, 4.95, 3.38, 0.32, ins.heading, size_pt=14.5, bold=True, color_hex=ac_c, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, cx + 0.14, 5.31, 3.74, 0.65, ins.body, size_pt=14.0, bold=False, color_hex=pal.ink, highlight_phrase=ins.highlight, highlight_color_hex=roles["alert"], line_spacing=1.10, anchor=MSO_ANCHOR.TOP, ea_font=ea_f, latin_font=lat_f)

    # Right Pure-White Elevated Dossier Card
    prof = spec.profile_card or {}
    add_rounded_box(slide, 8.98, 1.48, 3.95, 3.26, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.75, radius=0.06, shadow=True, name="L2_profile_card")
    badge_j = prof.get("journal_badge", "SCIENCE 2021 · 文献档案")
    add_chamfered_header_tab(slide, 9.38, 1.35, 3.15, 0.30, badge_j, fill_hex=roles["c1"], ea_font=ea_f, latin_font=lat_f)

    p_title = prof.get("paper_title", deck.meta.deck_title[:48])
    add_box_text(slide, 9.12, 1.80, 3.67, 0.70, p_title, size_pt=14.0, bold=True, color_hex=roles["c1"], line_spacing=1.12, anchor=MSO_ANCHOR.TOP, ea_font=ea_f, latin_font=lat_f)
    p_auth = prof.get("authors", spec.footer_left)
    add_box_text(slide, 9.12, 2.52, 3.67, 0.30, p_auth, size_pt=11.5, bold=False, color_hex="#64748B", line_spacing=1.05, anchor=MSO_ANCHOR.TOP, name="L3_dossier_auth", ea_font=ea_f, latin_font=lat_f)

    add_line(slide, 9.12, 2.88, 12.79, 2.88, color_hex="#D6E0EC", width_pt=0.8)

    metrics = prof.get("metrics") or [(k.label, k.value) for k in spec.kpis[:3]] or [("Ki", "3.11 nM"), ("EC50", "74.5 nM")]
    my = 2.96
    for m_i, (m_lbl, m_val) in enumerate(metrics[:4]):
        add_box_text(slide, 9.12, my, 1.42, 0.38, m_lbl, size_pt=14.0, bold=False, color_hex=pal.ink, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 10.56, my, 2.23, 0.38, m_val, size_pt=14.0, bold=True, color_hex=accents[m_i % 4], align=PP_ALIGN.RIGHT, ea_font=ea_f, latin_font=lat_f)
        add_line(slide, 9.12, my + 0.40, 12.79, my + 0.40, color_hex="#E2E8F0", width_pt=0.6)
        my += 0.43

    # Bottom right pure-white elevated focus card
    add_rounded_box(slide, 8.98, 4.88, 3.95, 1.24, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.75, radius=0.06, shadow=True, name="L2_focus_box")
    add_chamfered_header_tab(slide, 9.95, 4.74, 2.01, 0.30, "设计核心", fill_hex=roles["c2"], ea_font=ea_f, latin_font=lat_f)
    focus_txt = prof.get("focus_text", spec.takeaway)
    add_box_text(slide, 9.12, 5.14, 3.67, 0.90, focus_txt, size_pt=14.0, bold=False, color_hex=pal.ink, line_spacing=1.12, anchor=MSO_ANCHOR.TOP, ea_font=ea_f, latin_font=lat_f)


def _build_mechanism_3col_flow(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    """3 clean elevated pure-white columns connected by multi-color semantic accents & leader callouts."""
    ea_f, lat_f = _fonts(deck)
    disc = get_discipline(getattr(deck.meta, "discipline", None))
    roles = pal.slide_roles()
    accents, tints = roles["accents"], roles["tints"]

    # Left Column
    add_rounded_box(slide, 0.40, 1.54, 3.25, 4.58, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.75, radius=0.06, shadow=True)
    add_chamfered_header_tab(slide, 0.88, 1.39, 2.30, 0.30, disc.panel_labels["mech_left"], fill_hex=roles["c1"], ea_font=ea_f, latin_font=lat_f)

    l_cards = spec.left_cards or [{"heading": i.heading, "body": i.body} for i in spec.insights[:3]]
    for idx, lc in enumerate(l_cards[:3]):
        cy = 1.84 + idx * 1.42
        ac_c = accents[idx % 4]
        add_rounded_box(slide, 0.54, cy, 2.97, 1.16, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.75, radius=0.06, shadow=True)
        add_rect(slide, 0.56, cy + 0.02, 2.93, 0.34, fill_hex=tints[idx % 4])
        add_rect(slide, 0.54, cy + 0.06, 0.06, 1.04, fill_hex=ac_c)
        add_box_text(slide, 0.68, cy + 0.03, 2.78, 0.32, lc.get("heading", ""), size_pt=14.5, bold=True, color_hex=ac_c, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 0.68, cy + 0.38, 2.78, 0.74, lc.get("body", ""), size_pt=14.0, bold=False, color_hex=pal.ink, line_spacing=1.08, anchor=MSO_ANCHOR.TOP, ea_font=ea_f, latin_font=lat_f)
        if idx < min(len(l_cards), 3) - 1:
            plus_ov = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(1.90), Inches(cy + 1.18), Inches(0.24), Inches(0.22))
            plus_ov.fill.solid()
            plus_ov.fill.fore_color.rgb = _rgb(accents[(idx + 1) % 4])
            plus_ov.line.fill.background()
            add_box_text(slide, 1.90, cy + 1.17, 0.24, 0.24, "+", size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, ea_font=ea_f, latin_font=lat_f)

    # Refined Connector Arrow Left -> Center
    arr_l = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(3.71), Inches(3.70), Inches(0.18), Inches(0.24))
    arr_l.fill.solid()
    arr_l.fill.fore_color.rgb = _rgb(roles["c1"])
    arr_l.line.fill.background()

    # Center Column (pure-white dashed frame + 3D figure + anchor-dotted callout pills)
    add_rounded_box(slide, 3.95, 1.50, 5.44, 4.64, fill_hex="#FFFFFF", border_hex=roles["c2"], border_pt=1.05, dashed=True, radius=0.06, shadow=True)
    add_chamfered_header_tab(slide, 5.02, 1.36, 3.30, 0.30, "三维构象与口袋结合模式", fill_hex=roles["c2"], ea_font=ea_f, latin_font=lat_f)

    if spec.figure_spec:
        figure_renderer(slide, spec.figure_spec, pal, override_box=get_v5_figure_box(LayoutId.mechanism_3col_flow), ea_font=ea_f, latin_font=lat_f)

    for idx, cb in enumerate(spec.callout_badges[:4]):
        bx = float(cb.get("x_in", 4.05))
        by = float(cb.get("y_in", 1.78))
        bw = max(1.68, float(cb.get("w_in", 1.82)))
        bh = 0.34
        c_hex = pal.token(cb.get("color_token", "s1"))
        if "target_x_in" in cb and "target_y_in" in cb:
            tx_t = float(cb["target_x_in"])
            ty_t = float(cb["target_y_in"])
            start_y = (by + bh) if ty_t > (by + bh * 0.5) else by
            add_line(slide, bx + bw * 0.5, start_y, tx_t, ty_t, color_hex=c_hex, width_pt=1.15, dashed=True)
            dot = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(tx_t - 0.045), Inches(ty_t - 0.045), Inches(0.09), Inches(0.09))
            dot.fill.solid()
            dot.fill.fore_color.rgb = _rgb(c_hex)
            dot.line.color.rgb = _rgb("#FFFFFF")
            dot.line.width = Pt(1.0)
            dot.name = f"L2_callout_dot_{idx}"
        add_rounded_box(slide, bx, by, bw, bh, fill_hex="#FFFFFF", border_hex=c_hex, border_pt=1.0, radius=0.45, shadow=True, name=f"L2_callout_{idx}")
        add_box_text(slide, bx + 0.04, by, bw - 0.08, bh, str(cb.get("text", "")), size_pt=14.0, bold=True, color_hex=c_hex, align=PP_ALIGN.CENTER, name=f"L3_callout_{idx}", ea_font=ea_f, latin_font=lat_f)

    # Refined Connector Arrow Center -> Right
    arr_r = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(9.45), Inches(3.70), Inches(0.18), Inches(0.24))
    arr_r.fill.solid()
    arr_r.fill.fore_color.rgb = _rgb(roles["c3"])
    arr_r.line.fill.background()

    # Right Column
    add_rounded_box(slide, 9.69, 1.54, 3.25, 4.58, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.75, radius=0.06, shadow=True)
    add_chamfered_header_tab(slide, 10.17, 1.39, 2.30, 0.30, "关键结构优势", fill_hex=roles["c3"], ea_font=ea_f, latin_font=lat_f)

    r_chain = spec.right_chain or [{"title": k.value, "body": k.label} for k in spec.kpis[:2]] + [{"title": "高选择性", "body": "低脱靶与口服稳定"}]
    for idx, rc in enumerate(r_chain[:3]):
        ry = 1.90 + idx * 1.40
        rc_col = accents[idx % 4]
        add_rounded_box(slide, 9.83, ry, 2.97, 1.06, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.75, radius=0.08, shadow=True)
        add_rect(slide, 9.85, ry + 0.02, 2.93, 0.06, fill_hex=rc_col)
        add_box_text(slide, 9.93, ry + 0.12, 2.77, 0.34, rc.get("title", ""), size_pt=14.5, bold=True, color_hex=rc_col, align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 9.93, ry + 0.46, 2.77, 0.54, rc.get("body", ""), size_pt=14.0, bold=False, color_hex=pal.ink, align=PP_ALIGN.CENTER, line_spacing=1.08, ea_font=ea_f, latin_font=lat_f)
        if idx < 2:
            d_arr = slide.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, Inches(11.19), Inches(ry + 1.10), Inches(0.24), Inches(0.24))
            d_arr.fill.solid()
            d_arr.fill.fore_color.rgb = _rgb(accents[(idx + 1) % 4])
            d_arr.line.fill.background()


def _build_data_dashboard_table(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    ea_f, lat_f = _fonts(deck)
    roles = pal.slide_roles()
    accents, tints = roles["accents"], roles["tints"]
    add_rounded_box(slide, 0.40, 1.50, 7.58, 4.64, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.75, radius=0.06, shadow=True, name="L2_left_dashboard")
    add_chamfered_header_tab(slide, 2.10, 1.36, 4.18, 0.30, "定量指标可视化看板与结构对照", fill_hex=roles["c1"], ea_font=ea_f, latin_font=lat_f)

    kpis = spec.kpis[:3] or [
        {"value": "34–50%", "label": "大鼠口服生物利用度", "color_token": "s1"},
        {"value": "35×", "label": "较先导暴露提升", "color_token": "s2"},
        {"value": "5.1 h", "label": "大鼠半衰期 t1/2", "color_token": "s3"},
    ]
    kpi_cycle = [roles["c1"], roles["c2"], roles["alert"]]
    tile_w = 2.34
    for idx, kp in enumerate(kpis[:3]):
        val = kp.value if hasattr(kp, "value") else kp["value"]
        lbl = kp.label if hasattr(kp, "label") else kp["label"]
        ctok = kp.color_token if hasattr(kp, "color_token") else kp.get("color_token", "s1")
        k_col = roles["alert"] if ctok == "alert" else (accents[idx % 4] if ctok in ("s1", "s2", "s3") else pal.token(ctok))
        if idx == 2 and ctok == "s1":
            k_col = kpi_cycle[2]
        tx = 0.54 + idx * 2.48
        add_rounded_box(slide, tx, 1.84, tile_w, 0.88, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.75, radius=0.08, shadow=True)
        add_rect(slide, tx + 0.02, 1.84, tile_w - 0.04, 0.07, fill_hex=k_col, name=f"L2_kpi_bar_{idx}")
        add_box_text(slide, tx + 0.12, 1.93, tile_w - 0.24, 0.40, val, size_pt=21.0, bold=True, color_hex=k_col, align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, tx + 0.12, 2.34, tile_w - 0.24, 0.34, lbl, size_pt=14.0, bold=False, color_hex=pal.muted, align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)

    bars = extract_visual_metric_bars(spec, max_bars=4)
    if bars:
        fig_box = FigureBoxIn(left=0.54, top=2.86, width=4.02, height=3.16)
        add_rounded_box(slide, 0.54, 2.86, 4.02, 3.16, fill_hex="#FFFFFF", border_hex="#E2E8F0", border_pt=0.75, radius=0.06)
        add_rounded_box(slide, 4.68, 2.86, 3.16, 3.16, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.75, radius=0.06, shadow=True, name="L2_metric_bars_panel")
        add_rect(slide, 4.70, 2.88, 3.12, 0.34, fill_hex=tints[1])
        add_box_text(slide, 4.78, 2.88, 2.96, 0.34, "关键指标柱状对比", size_pt=14.0, bold=True, color_hex=roles["c2"], ea_font=ea_f, latin_font=lat_f)
        for b_i, (b_lbl, b_val, b_frac) in enumerate(bars):
            by = 3.30 + b_i * 0.66
            col_b = accents[b_i % 4]
            add_box_text(slide, 4.78, by, 1.78, 0.28, b_lbl, size_pt=14.0, bold=False, color_hex=pal.ink, ea_font=ea_f, latin_font=lat_f)
            add_box_text(slide, 6.58, by, 1.16, 0.28, b_val, size_pt=14.0, bold=True, color_hex=col_b, align=PP_ALIGN.RIGHT, ea_font=ea_f, latin_font=lat_f)
            add_rounded_box(slide, 4.78, by + 0.32, 2.96, 0.16, fill_hex="#EDF2F7", border_hex=None, radius=0.45)
            add_rounded_box(slide, 4.78, by + 0.32, max(0.32, 2.96 * b_frac), 0.16, fill_hex=col_b, border_hex=None, radius=0.45)
    else:
        fig_box = get_v5_figure_box(LayoutId.data_dashboard_table)

    if spec.figure_spec:
        figure_renderer(slide, spec.figure_spec, pal, override_box=fig_box, ea_font=ea_f, latin_font=lat_f)

    td = spec.table_data
    table_bottom = 3.92
    if td and td.headers:
        rows_count = len(td.rows) + 1
        cols_count = len(td.headers)
        row_h = min(0.46, 2.38 / max(rows_count, 2))
        t_shape = slide.shapes.add_table(rows_count, cols_count, Inches(8.12), Inches(1.50), Inches(4.81), Inches(row_h * rows_count))
        tbl = t_shape.table
        apply_zebra_table_borders(tbl, header_bg_hex=roles["c1"], stripe_bg_hex="#FFFFFF", border_hex="#E2E8F0")
        for c_i, hdr in enumerate(td.headers):
            cell = tbl.cell(0, c_i)
            cell.text_frame.word_wrap = True
            p = cell.text_frame.paragraphs[0]
            populate_paragraph(p, hdr, size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER if c_i > 0 else PP_ALIGN.LEFT, line_spacing=1.05, ea_font=ea_f, latin_font=lat_f)
        for r_i, row in enumerate(td.rows):
            for c_i, val in enumerate(row[:cols_count]):
                cell = tbl.cell(r_i + 1, c_i)
                cell.text_frame.word_wrap = True
                p = cell.text_frame.paragraphs[0]
                populate_paragraph(p, val, size_pt=14.0, bold=(c_i == cols_count - 1), color_hex=roles["c2"] if c_i == cols_count - 1 else pal.ink, align=PP_ALIGN.CENTER if c_i > 0 else PP_ALIGN.LEFT, line_spacing=1.05, ea_font=ea_f, latin_font=lat_f)
        table_bottom = 1.50 + row_h * rows_count

    scards = spec.strategy_cards or [
        {"badge": "代谢瓶颈", "badge_color": "s2" if idx == 0 else "s3", "title": ins.heading, "body": ins.body}
        for idx, ins in enumerate(spec.insights[:2])
    ]
    cur_y = table_bottom + 0.14
    avail_h = max(0.88, (6.14 - cur_y - 0.10 * max(len(scards) - 1, 0)) / max(len(scards), 1))
    for idx, sc in enumerate(scards[:2]):
        sy = cur_y + idx * (avail_h + 0.10)
        raw_bcol = str(sc.get("badge_color") or "").strip()
        if not raw_bcol or raw_bcol in ("s1", "#00468B", "#D97706"):
            bcol = accents[idx % 4]
        elif raw_bcol == "s2":
            bcol = roles["c2"]
        elif raw_bcol == "s3":
            bcol = roles["c3"]
        elif raw_bcol == "alert":
            bcol = roles["alert"]
        elif raw_bcol in ("s4", "s5", "s6", "ink", "muted"):
            bcol = pal.token(raw_bcol)
        else:
            bcol = raw_bcol
        add_rounded_box(slide, 8.12, sy, 4.81, avail_h, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.75, radius=0.06, shadow=True)
        add_rect(slide, 8.20, sy + 0.12, 0.06, avail_h - 0.24, fill_hex=bcol)
        add_rounded_box(slide, 8.34, sy + 0.10, 1.14, 0.28, fill_hex=bcol, border_hex=None, radius=0.14)
        add_box_text(slide, 8.34, sy + 0.10, 1.14, 0.28, sc.get("badge", "策略"), size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 9.56, sy + 0.08, 3.26, 0.32, sc.get("title", ""), size_pt=14.5, bold=True, color_hex=pal.ink, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 8.34, sy + 0.44, 4.46, avail_h - 0.50, sc.get("body", ""), size_pt=14.0, bold=False, color_hex=pal.muted, line_spacing=1.08, anchor=MSO_ANCHOR.TOP, ea_font=ea_f, latin_font=lat_f)


def _build_bg_top_summary_3box(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    ea_f, lat_f = _fonts(deck)
    roles = pal.slide_roles()
    c1, c2, c3, alert_c = roles["c1"], roles["c2"], roles["c3"], roles["alert"]
    tints = roles["tints"]
    top_tint = tints[0]
    add_rounded_box(slide, 0.40, 1.48, 12.53, 0.96, fill_hex=top_tint, border_hex="#D6E0EC", border_pt=0.75, radius=0.06, shadow=True)
    add_rounded_box(slide, 0.48, 1.56, 1.28, 0.80, fill_hex=c1, border_hex=None, radius=0.10)
    add_box_text(slide, 0.48, 1.56, 1.28, 0.80, "核心目标", size_pt=14.5, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)

    lines = spec.pain_points[:3] or [f"{ins.heading}：{ins.body}" for ins in spec.insights[:3]]
    cols_n = max(1, min(3, len(lines)))
    col_w = 10.90 / cols_n
    for idx, ln in enumerate(lines[:cols_n]):
        lx = 1.88 + idx * col_w
        add_box_text(slide, lx + 0.06, 1.54, col_w - 0.12, 0.84, ln, size_pt=14.0, bold=False, color_hex=pal.ink, line_spacing=1.08, anchor=MSO_ANCHOR.MIDDLE, ea_font=ea_f, latin_font=lat_f)
        if idx < cols_n - 1:
            add_line(slide, lx + col_w, 1.62, lx + col_w, 2.30, color_hex="#CBD5E1", width_pt=0.8)

    disc = get_discipline(getattr(deck.meta, "discipline", None))
    pl = disc.panel_labels
    boxes = [
        (0.40, 3.82, spec.left_cards[0].get("heading", "01 核心痛点") if spec.left_cards else "01 核心痛点", alert_c),
        (4.50, 4.30, pl["bg_mid"], c1),
        (9.08, 3.85, spec.right_chain[0].get("title", "03 预期突破") if spec.right_chain else "03 预期突破", c2),
    ]
    for bx, bw, btitle, tab_c in boxes:
        add_rounded_box(slide, bx, 2.64, bw, 3.46, fill_hex="#FFFFFF", border_hex=blend_with_white(tab_c, 0.52), border_pt=1.0, dashed=True, radius=0.05, shadow=True)
        add_chamfered_header_tab(slide, bx + 0.45, 2.52, bw - 0.90, 0.30, btitle, fill_hex=tab_c, ea_font=ea_f, latin_font=lat_f)

    for ax, ac in ((4.24, alert_c), (8.82, c2)):
        arr = slide.shapes.add_shape(MSO_SHAPE.CHEVRON, Inches(ax), Inches(4.24), Inches(0.22), Inches(0.28))
        arr.fill.solid()
        arr.fill.fore_color.rgb = _rgb(ac)
        arr.line.fill.background()

    for idx, ins in enumerate(spec.insights[:2]):
        cy = 3.04 + idx * 1.48
        lc_col = alert_c if idx == 0 else c2
        add_rounded_box(slide, 0.56, cy, 3.50, 1.32, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.75, radius=0.06, shadow=True)
        num_c = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(0.68), Inches(cy + 0.12), Inches(0.30), Inches(0.30))
        num_c.fill.solid()
        num_c.fill.fore_color.rgb = _rgb(lc_col)
        num_c.line.fill.background()
        add_box_text(slide, 0.68, cy + 0.12, 0.30, 0.30, f"0{idx + 1}", size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 1.06, cy + 0.10, 2.88, 0.34, ins.heading, size_pt=14.5, bold=True, color_hex=lc_col, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 0.68, cy + 0.48, 3.26, 0.76, ins.body, size_pt=14.0, color_hex=pal.ink, line_spacing=1.08, anchor=MSO_ANCHOR.TOP, ea_font=ea_f, latin_font=lat_f)

    r_items = spec.right_chain or [{"title": k.value, "body": k.label} for k in spec.kpis[:2]] or [{"title": spec.takeaway[:14], "body": spec.section_name}]
    for idx, rc in enumerate(r_items[:2]):
        cy = 3.04 + idx * 1.48
        rc_col = c1 if idx == 0 else c3
        add_rounded_box(slide, 9.24, cy, 3.53, 1.32, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.75, radius=0.06, shadow=True)
        add_rect(slide, 9.26, cy + 0.02, 3.49, 0.08, fill_hex=rc_col)
        add_box_text(slide, 9.38, cy + 0.16, 3.25, 0.36, rc.get("title", ""), size_pt=15.0, bold=True, color_hex=rc_col, align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 9.38, cy + 0.54, 3.25, 0.70, rc.get("body", ""), size_pt=14.0, color_hex=pal.ink, align=PP_ALIGN.CENTER, line_spacing=1.08, anchor=MSO_ANCHOR.TOP, ea_font=ea_f, latin_font=lat_f)

    if spec.figure_spec:
        figure_renderer(slide, spec.figure_spec, pal, override_box=get_v5_figure_box(LayoutId.bg_top_summary_3box), ea_font=ea_f, latin_font=lat_f)
        eng = spec.figure_spec.assets[0].engine.value if spec.figure_spec.assets else ""
        tag_map = {
            "cylview_3d": "3D 空间构象",
            "chemdraw_rdkit": "2D 化学结构",
            "origin_plot": "期刊定量图表",
            "vector_mech": "架构与机理图",
            "uploaded_image": "实测研究插图",
        }
        tag_l = tag_map.get(eng, "核心研究图谱")
        tag_r = f"{spec.kpis[0].label}: {spec.kpis[0].value}"[:18] if spec.kpis else pl["bg_tag_r"]
        add_rounded_box(slide, 4.64, 5.64, 1.88, 0.34, fill_hex=tints[0], border_hex=pal.s4, border_pt=0.75, radius=0.28)
        add_box_text(slide, 4.66, 5.64, 1.84, 0.34, tag_l, size_pt=14.0, bold=True, color_hex=c1, align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
        add_rounded_box(slide, 6.62, 5.64, 2.04, 0.34, fill_hex=tints[1], border_hex=pal.s4, border_pt=0.75, radius=0.28)
        add_box_text(slide, 6.64, 5.64, 2.00, 0.34, tag_r, size_pt=14.0, bold=True, color_hex=c2, align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)


def _build_pain_points_left_arrows(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    ea_f, lat_f = _fonts(deck)
    roles = pal.slide_roles()
    accents = roles["accents"]
    c1, c2, c3, alert_c = roles["c1"], roles["c2"], roles["c3"], roles["alert"]
    pts = spec.pain_points or [f"{ins.heading}：{ins.body}" for ins in spec.insights[:3]]
    n = min(3, max(2, len(pts)))
    row_h = min(1.42, (4.58 - 0.14 * (n - 1)) / n)
    pt_cols = [alert_c, c2, c3]
    for idx, pt in enumerate(pts[:n]):
        ry = 1.54 + idx * (row_h + 0.14)
        c_head, c_body = split_card_head_body(pt, f"关键痛点 0{idx + 1}")
        p_col = pt_cols[idx % len(pt_cols)]
        add_rounded_box(slide, 0.40, ry, 5.06, row_h, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.75, radius=0.06, shadow=True)
        add_rounded_box(slide, 0.40, ry, 5.06, 0.34, fill_hex=p_col, border_hex=None, radius=0.06)
        add_box_text(slide, 0.54, ry, 4.78, 0.34, c_head, size_pt=14.0, bold=True, color_hex="#FFFFFF", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 0.54, ry + 0.38, 4.34, row_h - 0.44, c_body, size_pt=14.0, color_hex=pal.ink, line_spacing=1.08, anchor=MSO_ANCHOR.TOP, ea_font=ea_f, latin_font=lat_f)
        cy_arr = ry + 0.34 + (row_h - 0.34) * 0.5 - 0.16
        circ = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(4.98), Inches(cy_arr), Inches(0.34), Inches(0.34))
        circ.fill.solid()
        circ.fill.fore_color.rgb = _rgb(p_col)
        circ.line.fill.background()
        add_box_text(slide, 4.98, cy_arr, 0.34, 0.34, "→", size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)

    add_rounded_box(slide, 5.66, 1.54, 7.27, 4.58, fill_hex="#FFFFFF", border_hex=pal.s3, border_pt=1.0, dashed=True, radius=0.05, shadow=True)
    add_chamfered_header_tab(slide, 7.46, 1.42, 3.68, 0.30, "关键科学问题与微界面机制", fill_hex=c1, ea_font=ea_f, latin_font=lat_f)

    add_rounded_box(slide, 5.82, 1.78, 6.94, 0.42, fill_hex=roles["tints"][0], border_hex=pal.s3, border_pt=0.75, dashed=True, radius=0.10)
    add_box_text(slide, 5.92, 1.78, 6.74, 0.42, f"核心瓶颈：{spec.takeaway[:36]}", size_pt=14.0, bold=True, color_hex=c1, align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)

    if spec.figure_spec:
        figure_renderer(slide, spec.figure_spec, pal, override_box=get_v5_figure_box(LayoutId.pain_points_left_arrows), ea_font=ea_f, latin_font=lat_f)

    chips = spec.figure_chips or ["限域调控", "低能垒", "高选择性", "定量互证"]
    cw = 6.94 / max(len(chips[:4]), 1)
    for idx, ch in enumerate(chips[:4]):
        cx = 5.82 + idx * cw
        add_rounded_box(slide, cx + 0.04, 5.18, cw - 0.08, 0.38, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.75, radius=0.14, shadow=True)
        add_rect(slide, cx + 0.12, 5.26, 0.06, 0.22, fill_hex=accents[idx % 4])
        add_box_text(slide, cx + 0.18, 5.18, cw - 0.24, 0.38, ch, size_pt=14.0, bold=True, color_hex=pal.ink, align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)

    note = spec.figure_bottom_note or spec.takeaway
    add_box_text(slide, 5.82, 5.64, 6.94, 0.40, note, size_pt=14.0, bold=True, color_hex=alert_c, align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)


def _build_fig_left_3step_chain(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    ea_f, lat_f = _fonts(deck)
    roles = pal.slide_roles()
    accents, tints = roles["accents"], roles["tints"]
    add_rounded_box(slide, 0.40, 1.54, 7.76, 4.58, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.75, radius=0.05, shadow=True)
    add_chamfered_header_tab(slide, 1.68, 1.41, 5.20, 0.30, spec.section_name[:22] or "多尺度表征与实验验证", fill_hex=roles["c1"], size_pt=14.0, ea_font=ea_f, latin_font=lat_f)

    if spec.figure_spec:
        figure_renderer(slide, spec.figure_spec, pal, override_box=get_v5_figure_box(LayoutId.fig_left_3step_chain), ea_font=ea_f, latin_font=lat_f)

    chain = spec.right_chain or [{"title": ins.heading, "body": ins.body} for ins in spec.insights[:3]]
    for idx, item in enumerate(chain[:3]):
        ry = 1.56 + idx * 1.56
        ac_c = accents[idx % 4]
        add_rounded_box(slide, 8.34, ry, 1.24, 1.24, fill_hex=ac_c, border_hex=None, radius=0.08)
        badge = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(8.78), Inches(ry + 0.12), Inches(0.36), Inches(0.34))
        badge.fill.solid()
        badge.fill.fore_color.rgb = _rgb("#FFFFFF")
        badge.line.fill.background()
        add_box_text(slide, 8.78, ry + 0.12, 0.36, 0.34, f"0{idx + 1}", size_pt=14.0, bold=True, color_hex=ac_c, align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 8.38, ry + 0.50, 1.16, 0.68, item.get("title", f"阶段 {idx+1}"), size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)

        add_rounded_box(slide, 9.66, ry, 3.27, 1.24, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.75, radius=0.08, shadow=True)
        add_rect(slide, 9.66, ry + 0.10, 0.06, 1.04, fill_hex=tints[idx % 4])
        add_box_text(slide, 9.78, ry + 0.08, 3.04, 1.08, item.get("body", ""), size_pt=14.0, color_hex=pal.ink, line_spacing=1.08, ea_font=ea_f, latin_font=lat_f)
        if idx < 2:
            arr = slide.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, Inches(10.50), Inches(ry + 1.27), Inches(0.32), Inches(0.26))
            arr.fill.solid()
            arr.fill.fore_color.rgb = _rgb(accents[(idx + 1) % 4])
            arr.line.fill.background()


def _build_vs_center_wing(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    ea_f, lat_f = _fonts(deck)
    roles = pal.slide_roles()
    c1, c2, c3, alert_c = roles["c1"], roles["c2"], roles["c3"], roles["alert"]
    l_cards = spec.left_cards or [{"heading": ins.heading or "传统路径", "body": ins.body} for ins in spec.insights[:2]]
    r_cards = spec.right_chain or [{"title": k.label, "body": k.value} for k in spec.kpis[:2]] or [{"title": "核心优势", "body": spec.takeaway}]

    for idx, lc in enumerate(l_cards[:2]):
        cy = 1.58 + idx * 2.26
        lc_col = alert_c if idx == 0 else c2
        add_rounded_box(slide, 0.40, cy, 3.12, 2.08, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.75, radius=0.06, shadow=True)
        add_rounded_box(slide, 0.40, cy, 3.12, 0.36, fill_hex=lc_col, border_hex=None, radius=0.06)
        add_box_text(slide, 0.48, cy, 2.96, 0.36, lc.get("heading", ""), size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 0.54, cy + 0.44, 2.84, 1.54, lc.get("body", ""), size_pt=14.0, color_hex=pal.ink, line_spacing=1.10, anchor=MSO_ANCHOR.TOP, ea_font=ea_f, latin_font=lat_f)
        arr_l = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(3.55), Inches(cy + 0.90), Inches(0.18), Inches(0.26))
        arr_l.fill.solid()
        arr_l.fill.fore_color.rgb = _rgb(lc_col)
        arr_l.line.fill.background()

    add_rounded_box(slide, 3.76, 1.54, 5.80, 4.58, fill_hex="#FFFFFF", border_hex=pal.s3, border_pt=1.0, dashed=True, radius=0.06, shadow=True)
    add_chamfered_header_tab(slide, 4.96, 1.40, 3.40, 0.30, "核心结构与机制对比", fill_hex=c1, ea_font=ea_f, latin_font=lat_f)
    if spec.figure_spec:
        figure_renderer(slide, spec.figure_spec, pal, override_box=get_v5_figure_box(LayoutId.vs_center_wing), ea_font=ea_f, latin_font=lat_f)
    add_rounded_box(slide, 4.06, 5.62, 5.20, 0.38, fill_hex=roles["tints"][0], border_hex=pal.s4, border_pt=0.75, radius=0.24)
    add_box_text(slide, 4.16, 5.62, 5.00, 0.38, "⇄  结构演进与定量性能双向印证", size_pt=14.0, bold=True, color_hex=c1, align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)

    for idx, rc in enumerate(r_cards[:2]):
        cy = 1.58 + idx * 2.26
        rc_col = c1 if idx == 0 else c3
        add_rounded_box(slide, 9.81, cy, 3.12, 2.08, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.75, radius=0.06, shadow=True)
        add_rounded_box(slide, 9.81, cy, 3.12, 0.36, fill_hex=rc_col, border_hex=None, radius=0.06)
        add_box_text(slide, 9.89, cy, 2.96, 0.36, rc.get("title", ""), size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 9.95, cy + 0.44, 2.84, 1.54, rc.get("body", ""), size_pt=14.0, color_hex=pal.ink, line_spacing=1.10, anchor=MSO_ANCHOR.TOP, ea_font=ea_f, latin_font=lat_f)
        arr_r = slide.shapes.add_shape(MSO_SHAPE.LEFT_ARROW, Inches(9.59), Inches(cy + 0.90), Inches(0.18), Inches(0.26))
        arr_r.fill.solid()
        arr_r.fill.fore_color.rgb = _rgb(rc_col)
        arr_r.line.fill.background()


def _build_roadmap_layered_matrix(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    ea_f, lat_f = _fonts(deck)
    roles = pal.slide_roles()
    accents, tints = roles["accents"], roles["tints"]
    rows_geom = [
        (1.52, 1.30, "研究目标", accents[0]),
        (2.94, 1.82, "技术路线", accents[1]),
        (4.88, 1.24, "核心指标", accents[2]),
    ]
    for ry, rh, tag, r_col in rows_geom:
        add_rounded_box(slide, 0.40, ry, 0.82, rh, fill_hex=r_col, border_hex=None, radius=0.08)
        add_box_text(slide, 0.42, ry, 0.78, rh, tag, size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
        add_rounded_box(slide, 1.30, ry, 7.58, rh, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.75, radius=0.06, shadow=True)

    # Row 1: 3 Horizontal Process Cards
    row1_items = spec.insights[:3] or [InsightItem(index="01", heading="目标聚焦", body=spec.takeaway[:24])]
    for idx, ins in enumerate(row1_items):
        cx = 1.42 + idx * 2.48
        ac_c = accents[idx % 4]
        add_rounded_box(slide, cx, 1.62, 2.26, 1.10, fill_hex=tints[idx % 4], border_hex="#D6E0EC", border_pt=0.75, radius=0.06)
        add_rounded_box(slide, cx + 0.08, 1.68, 2.10, 0.30, fill_hex=ac_c, border_hex=None, radius=0.10)
        add_box_text(slide, cx + 0.12, 1.68, 2.02, 0.30, f"{ins.index} {ins.heading[:8]}", size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, cx + 0.08, 2.02, 2.10, 0.64, ins.body[:26], size_pt=14.0, color_hex=pal.ink, line_spacing=1.05, anchor=MSO_ANCHOR.TOP, ea_font=ea_f, latin_font=lat_f)
        if idx < len(row1_items) - 1:
            arr = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(cx + 2.29), Inches(2.06), Inches(0.16), Inches(0.22))
            arr.fill.solid()
            arr.fill.fore_color.rgb = _rgb(ac_c)
            arr.line.fill.background()

    # Row 2: Left structure box + Right 2-step experimental flow blocks
    if spec.figure_spec:
        figure_renderer(slide, spec.figure_spec, pal, override_box=get_v5_figure_box(LayoutId.roadmap_layered_matrix), ea_font=ea_f, latin_font=lat_f)
    wf_steps = [
        ("设计合成与骨架修饰", spec.insights[0].body[:22] if spec.insights else "构建代表分子与路线"),
        ("表征验证与性能评估", spec.insights[-1].body[:22] if spec.insights else "活性、选择性与构象"),
    ]
    for idx, (wt, wb) in enumerate(wf_steps):
        wy = 3.04 + idx * 0.94
        wf_c = accents[idx % 4]
        add_rounded_box(slide, 5.22, wy, 3.52, 0.68, fill_hex="#FFFFFF", border_hex=pal.s3, border_pt=0.85, radius=0.08)
        add_rect(slide, 5.28, wy + 0.08, 0.06, 0.52, fill_hex=wf_c)
        add_box_text(slide, 5.42, wy + 0.04, 3.24, 0.30, wt, size_pt=14.0, bold=True, color_hex=wf_c, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 5.42, wy + 0.34, 3.24, 0.30, wb, size_pt=14.0, color_hex=pal.muted, ea_font=ea_f, latin_font=lat_f)
        if idx == 0:
            da = slide.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, Inches(6.88), Inches(wy + 0.71), Inches(0.22), Inches(0.20))
            da.fill.solid()
            da.fill.fore_color.rgb = _rgb(accents[1])
            da.line.fill.background()

    # Row 3: 3 Metric / Deliverable Badges
    row3_kpis = (
        [(k.value, k.label, roles["alert"] if k.color_token == "alert" else accents[i % 4]) for i, k in enumerate(spec.kpis[:3])]
        if spec.kpis
        else [(ins.highlight or ins.heading[:8], ins.heading[:12], accents[i % 4]) for i, ins in enumerate(spec.insights[:3])]
    )
    if not row3_kpis:
        row3_kpis = [("目标达成", "阶段验证", accents[0])]
    r3_w = 7.34 / max(len(row3_kpis), 1) - 0.10
    for idx, (mv, ml, mc) in enumerate(row3_kpis[:3]):
        mx = 1.42 + idx * (r3_w + 0.14)
        add_rounded_box(slide, mx, 4.98, r3_w, 1.04, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.75, radius=0.06)
        add_rect(slide, mx + 0.02, 5.00, r3_w - 0.04, 0.06, fill_hex=mc)
        add_box_text(slide, mx + 0.08, 5.10, r3_w - 0.16, 0.44, str(mv)[:12], size_pt=18.0, bold=True, color_hex=mc, align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, mx + 0.08, 5.56, r3_w - 0.16, 0.36, str(ml)[:14], size_pt=14.0, color_hex=pal.ink, align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)

    # Right vertical milestone flow
    add_rounded_box(slide, 9.06, 1.54, 3.87, 4.58, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.75, radius=0.06, shadow=True)
    add_chamfered_header_tab(slide, 9.72, 1.39, 2.55, 0.30, "闭环实施与转化路径", fill_hex=roles["c2"], ea_font=ea_f, latin_font=lat_f)

    nodes = spec.right_chain or [{"title": ins.heading, "body": ""} for ins in spec.insights[:3]] + [{"title": "定量成果产出", "body": ""}]
    for idx, nd in enumerate(nodes[:4]):
        ny = 1.94 + idx * 1.04
        is_last = idx == min(len(nodes[:4]), 4) - 1
        nd_c = accents[idx % 4]
        add_rounded_box(slide, 9.26, ny, 3.47, 0.72, fill_hex=roles["c1"] if is_last else "#FFFFFF", border_hex=roles["c1"] if is_last else "#D6E0EC", border_pt=0.85, radius=0.45, shadow=True)
        num_bg = "#FFFFFF" if is_last else nd_c
        num_fg = roles["c1"] if is_last else "#FFFFFF"
        nc = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(9.38), Inches(ny + 0.17), Inches(0.38), Inches(0.38))
        nc.fill.solid()
        nc.fill.fore_color.rgb = _rgb(num_bg)
        nc.line.fill.background()
        add_box_text(slide, 9.38, ny + 0.17, 0.38, 0.38, f"0{idx + 1}", size_pt=14.0, bold=True, color_hex=num_fg, align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 9.84, ny, 2.76, 0.72, nd.get("title", ""), size_pt=14.0, bold=True, color_hex="#FFFFFF" if is_last else pal.ink, align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
        if not is_last:
            da_r = slide.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, Inches(10.88), Inches(ny + 0.75), Inches(0.24), Inches(0.24))
            da_r.fill.solid()
            da_r.fill.fore_color.rgb = _rgb(nd_c)
            da_r.line.fill.background()


def _build_timeline_chevron_flow(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    ea_f, lat_f = _fonts(deck)
    roles = pal.slide_roles()
    accents = roles["accents"]
    steps = (spec.chevron_steps[:4] if spec.chevron_steps else [
        f"{ins.index} {ins.heading[:10]}" for ins in spec.insights[:4]
    ]) or ["01 问题提出", "02 分子设计", "03 机理验证", "04 定量突破"]
    while len(steps) < 4:
        steps.append(f"0{len(steps) + 1} 阶段推进")

    for idx, st in enumerate(steps[:4]):
        sx = 0.40 + idx * 3.17
        ch = slide.shapes.add_shape(MSO_SHAPE.CHEVRON, Inches(sx), Inches(1.46), Inches(3.02), Inches(0.56))
        ch.fill.solid()
        ch.fill.fore_color.rgb = _rgb(accents[idx % 4])
        ch.line.fill.background()
        ch.name = f"L2_timeline_stage_{idx}"
        add_box_text(
            slide, sx + 0.22, 1.48, 2.58, 0.52, st[:14],
            size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER,
            ea_font=ea_f, latin_font=lat_f, name=f"L3_timeline_stage_{idx}",
        )

    add_rounded_box(slide, 0.40, 2.24, 6.82, 3.88, fill_hex="#FFFFFF", border_hex=pal.s3, border_pt=1.0, dashed=True, radius=0.05, shadow=True)
    add_chamfered_header_tab(slide, 1.91, 2.12, 3.80, 0.30, "核心结构与阶段流程", fill_hex=roles["c1"], ea_font=ea_f, latin_font=lat_f)
    if spec.figure_spec:
        figure_renderer(slide, spec.figure_spec, pal, override_box=get_v5_figure_box(LayoutId.timeline_chevron_flow), ea_font=ea_f, latin_font=lat_f)

    right_items = spec.insights[:3] or [InsightItem(index="01", heading="阶段目标", body=spec.takeaway)]
    for idx, ins in enumerate(right_items[:3]):
        cy = 2.24 + idx * 1.34
        badge_c = accents[idx % 4]
        add_rounded_box(slide, 7.42, cy, 5.51, 1.20, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.75, radius=0.06, shadow=True)
        add_rect(slide, 7.48, cy + 0.12, 0.06, 0.96, fill_hex=badge_c)
        nc = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(7.66), Inches(cy + 0.12), Inches(0.34), Inches(0.34))
        nc.fill.solid()
        nc.fill.fore_color.rgb = _rgb(badge_c)
        nc.line.fill.background()
        add_box_text(slide, 7.66, cy + 0.12, 0.34, 0.34, ins.index, size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 8.10, cy + 0.10, 4.68, 0.36, ins.heading, size_pt=14.5, bold=True, color_hex=badge_c, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 7.66, cy + 0.50, 5.12, 0.62, ins.body, size_pt=14.0, color_hex=pal.ink, line_spacing=1.08, anchor=MSO_ANCHOR.TOP, ea_font=ea_f, latin_font=lat_f)


def _build_quadrant_2x2_matrix(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    ea_f, lat_f = _fonts(deck)
    disc = get_discipline(getattr(deck.meta, "discipline", None))
    pl = disc.panel_labels
    roles = pal.slide_roles()
    accents, borders, tints = roles["accents"], roles["borders"], roles["tints"]
    cards = (spec.left_cards[:4] if len(spec.left_cards) >= 4 else [
        {"heading": ins.heading, "body": ins.body} for ins in spec.insights[:4]
    ])
    defaults = [
        {"heading": "科学假说与立题", "body": spec.takeaway[:36] or "聚焦关键科学痛点与研究切入点。"},
        pl["quad_fallback_2"],
        {"heading": "作用机制与互证", "body": "结合实证分析与多维表征验证核心假设。"},
        {"heading": "定量性能评估", "body": "系统评测核心性能、显著性与稳健边界。"},
    ]
    while len(cards) < 4:
        cards.append(defaults[len(cards)])

    for idx, cd in enumerate(cards[:4]):
        col = idx % 2
        row = idx // 2
        cx = 0.40 + col * 3.96
        cy = 1.48 + row * 2.42
        hdr_c = accents[idx % 4]
        add_rounded_box(slide, cx, cy, 3.78, 2.22, fill_hex="#FFFFFF", border_hex=borders[idx % 4], border_pt=0.85, radius=0.06, shadow=True)
        add_rounded_box(slide, cx, cy, 3.78, 0.40, fill_hex=hdr_c, border_hex=None, radius=0.06)
        add_rounded_box(slide, cx + 0.10, cy + 0.06, 0.42, 0.28, fill_hex="#FFFFFF", border_hex=None, radius=0.22)
        add_box_text(slide, cx + 0.10, cy + 0.06, 0.42, 0.28, f"0{idx + 1}", size_pt=14.0, bold=True, color_hex=hdr_c, align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, cx + 0.60, cy + 0.02, 3.08, 0.36, cd.get("heading", ""), size_pt=14.5, bold=True, color_hex="#FFFFFF", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, cx + 0.14, cy + 0.48, 3.50, 1.64, cd.get("body", ""), size_pt=14.0, color_hex=pal.ink, line_spacing=1.12, anchor=MSO_ANCHOR.TOP, ea_font=ea_f, latin_font=lat_f)

    add_rounded_box(slide, 8.34, 1.48, 4.59, 4.64, fill_hex="#FFFFFF", border_hex=pal.s3, border_pt=1.0, dashed=True, radius=0.05, shadow=True)
    add_chamfered_header_tab(slide, 9.14, 1.35, 3.00, 0.30, pl["quad_right"], fill_hex=roles["c1"], ea_font=ea_f, latin_font=lat_f)
    if spec.figure_spec:
        figure_renderer(slide, spec.figure_spec, pal, override_box=get_v5_figure_box(LayoutId.quadrant_2x2_matrix), ea_font=ea_f, latin_font=lat_f)

    raw_kpis = list(spec.kpis[:2]) or [
        {"value": spec.insights[0].highlight or "关键聚焦", "label": spec.insights[0].heading[:10] if spec.insights else "核心指标", "color_token": "s1"},
        {"value": spec.insights[-1].highlight or "定量验证", "label": spec.insights[-1].heading[:10] if spec.insights else "研究优势", "color_token": "s2"},
    ]
    kpis: list = []
    seen_k: set[Tuple[str, str]] = set()
    for kp in raw_kpis:
        val = str(kp.value if hasattr(kp, "value") else kp["value"])
        lbl = str(kp.label if hasattr(kp, "label") else kp["label"])
        if (val, lbl) not in seen_k:
            seen_k.add((val, lbl))
            kpis.append(kp)

    for idx, kp in enumerate(kpis[:2]):
        val = kp.value if hasattr(kp, "value") else kp["value"]
        lbl = kp.label if hasattr(kp, "label") else kp["label"]
        ctok = kp.color_token if hasattr(kp, "color_token") else kp.get("color_token", "s1")
        k_col = roles["alert"] if ctok == "alert" else accents[idx % 4]
        kw = 4.31 if len(kpis) == 1 else 2.08
        kx = 8.48 + idx * 2.23
        add_rounded_box(slide, kx, 4.92, kw, 1.08, fill_hex=tints[idx % 4], border_hex="#D6E0EC", border_pt=0.75, radius=0.08)
        add_rect(slide, kx + 0.04, 4.94, kw - 0.08, 0.05, fill_hex=k_col)
        add_box_text(slide, kx + 0.08, 5.02, kw - 0.16, 0.44, str(val)[:16], size_pt=17.0, bold=True, color_hex=k_col, align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, kx + 0.08, 5.48, kw - 0.16, 0.44, str(lbl)[:16], size_pt=14.0, color_hex=pal.ink, align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)


def _build_hub_spoke_radial(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    ea_f, lat_f = _fonts(deck)
    roles = pal.slide_roles()
    accents = roles["accents"]
    add_rounded_box(slide, 0.40, 1.48, 4.88, 4.64, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.75, radius=0.06, shadow=True)
    add_chamfered_header_tab(slide, 1.54, 1.35, 2.60, 0.30, "核心体系构筑", fill_hex=roles["c1"], ea_font=ea_f, latin_font=lat_f)

    outer = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(0.76), Inches(1.72), Inches(4.16), Inches(4.16))
    outer.fill.solid()
    outer.fill.fore_color.rgb = _rgb(roles["tints"][0])
    outer.line.color.rgb = _rgb(pal.s4)
    outer.line.width = Pt(1.0)

    mid = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(1.06), Inches(2.02), Inches(3.56), Inches(3.56))
    mid.fill.solid()
    mid.fill.fore_color.rgb = _rgb("#FFFFFF")
    mid.line.color.rgb = _rgb(roles["c2"])
    mid.line.width = Pt(1.5)

    inner = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(1.35), Inches(2.31), Inches(2.98), Inches(2.98))
    inner.fill.solid()
    inner.fill.fore_color.rgb = _rgb("#FFFFFF")
    inner.line.color.rgb = _rgb(roles["c1"])
    inner.line.width = Pt(1.0)
    etree.SubElement(inner.line._get_or_add_ln(), qn("a:prstDash")).set("val", "dash")

    if spec.figure_spec:
        figure_renderer(slide, spec.figure_spec, pal, override_box=get_v5_figure_box(LayoutId.hub_spoke_radial), ea_font=ea_f, latin_font=lat_f)

    spoke_items = spec.insights[:3] or [InsightItem(index="01", heading="体系协同", body=spec.takeaway)]
    for idx, ins in enumerate(spoke_items[:3]):
        cy = 1.54 + idx * 1.56
        mid_y = cy + 0.69
        hdr_c = accents[idx % 4]
        add_line(slide, 4.92, mid_y, 5.52, mid_y, color_hex=hdr_c, width_pt=1.4, dashed=True, arrow_end=True)
        dot = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(4.84), Inches(mid_y - 0.08), Inches(0.16), Inches(0.16))
        dot.fill.solid()
        dot.fill.fore_color.rgb = _rgb(hdr_c)
        dot.line.color.rgb = _rgb("#FFFFFF")
        dot.line.width = Pt(1.2)

        add_rounded_box(slide, 5.52, cy, 7.41, 1.38, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.75, radius=0.06, shadow=True)
        add_rounded_box(slide, 5.52, cy, 7.41, 0.38, fill_hex=hdr_c, border_hex=None, radius=0.06)
        add_rounded_box(slide, 5.62, cy + 0.05, 0.42, 0.28, fill_hex="#FFFFFF", border_hex=None, radius=0.22)
        add_box_text(slide, 5.62, cy + 0.05, 0.42, 0.28, ins.index, size_pt=14.0, bold=True, color_hex=hdr_c, align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 6.14, cy + 0.02, 6.66, 0.34, ins.heading, size_pt=14.5, bold=True, color_hex="#FFFFFF", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 5.66, cy + 0.44, 7.12, 0.86, ins.body, size_pt=14.0, color_hex=pal.ink, line_spacing=1.10, anchor=MSO_ANCHOR.TOP, ea_font=ea_f, latin_font=lat_f)


def _build_dual_compare_cards(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    ea_f, lat_f = _fonts(deck)
    roles = pal.slide_roles()
    c1, c2, c3, alert_c = roles["c1"], roles["c2"], roles["c3"], roles["alert"]

    # Left Column: Conventional / Bottlenecks (alert accent)
    add_rounded_box(slide, 0.40, 1.50, 5.82, 4.62, fill_hex="#FFFFFF", border_hex=roles["alert_border"], border_pt=0.85, radius=0.06, shadow=True)
    add_rounded_box(slide, 0.40, 1.50, 5.82, 0.42, fill_hex=alert_c, border_hex=None, radius=0.06)
    add_box_text(slide, 0.52, 1.52, 5.58, 0.38, "现有方案与研究瓶颈", size_pt=14.5, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)

    l_cards = spec.left_cards or [{"heading": i.heading, "body": i.body} for i in spec.insights[:3]]
    for idx, lc in enumerate(l_cards[:3]):
        sy = 2.04 + idx * 1.32
        add_rounded_box(slide, 0.56, sy, 5.50, 1.20, fill_hex=roles["alert_tint"], border_hex="#E2E8F0", border_pt=0.75, radius=0.06)
        nc = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(0.68), Inches(sy + 0.12), Inches(0.30), Inches(0.30))
        nc.fill.solid()
        nc.fill.fore_color.rgb = _rgb(alert_c)
        nc.line.fill.background()
        add_box_text(slide, 0.68, sy + 0.12, 0.30, 0.30, f"0{idx + 1}", size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 1.06, sy + 0.10, 4.86, 0.34, lc.get("heading", ""), size_pt=14.5, bold=True, color_hex=alert_c, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 0.68, sy + 0.48, 5.24, 0.64, lc.get("body", ""), size_pt=14.0, color_hex=pal.ink, line_spacing=1.08, anchor=MSO_ANCHOR.TOP, ea_font=ea_f, latin_font=lat_f)

    # Center VS Badge + Connectors
    add_line(slide, 6.22, 3.82, 6.35, 3.82, color_hex=alert_c, width_pt=2.0)
    add_line(slide, 6.98, 3.82, 7.11, 3.82, color_hex=c1, width_pt=2.0)
    vs_circle = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(6.345), Inches(3.50), Inches(0.64), Inches(0.64))
    vs_circle.fill.solid()
    vs_circle.fill.fore_color.rgb = _rgb(c2)
    vs_circle.line.color.rgb = _rgb("#FFFFFF")
    vs_circle.line.width = Pt(2.0)
    apply_soft_card_shadow(vs_circle)
    add_box_text(slide, 6.345, 3.50, 0.64, 0.64, "VS", size_pt=16.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)

    # Right Column: Our Innovation + Figure + Quantitative Strips
    add_rounded_box(slide, 7.11, 1.50, 5.82, 4.62, fill_hex="#FFFFFF", border_hex=roles["borders"][0], border_pt=0.95, radius=0.06, shadow=True)
    add_rounded_box(slide, 7.11, 1.50, 5.82, 0.42, fill_hex=c1, border_hex=None, radius=0.06)
    add_box_text(slide, 7.23, 1.52, 5.58, 0.38, "本研究突破与实证验证", size_pt=14.5, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
    add_rounded_box(slide, 7.27, 2.04, 5.50, 2.94, fill_hex="#FFFFFF", border_hex="#E2E8F0", border_pt=0.75, radius=0.05)

    if spec.figure_spec:
        figure_renderer(slide, spec.figure_spec, pal, override_box=get_v5_figure_box(LayoutId.dual_compare_cards), ea_font=ea_f, latin_font=lat_f)

    raw_r_cards = spec.right_chain or [{"title": k.value, "body": k.label} for k in spec.kpis[:2]] or [
        {"title": "方法突破", "body": spec.title[:16] or "关键性能显著跃升"}
    ]
    r_cards: list = []
    seen_rc: set[Tuple[str, str]] = set()
    for rc in raw_r_cards:
        sig = (str(rc.get("title", "")), str(rc.get("body", "")))
        if sig not in seen_rc:
            seen_rc.add(sig)
            r_cards.append(rc)

    for idx, rc in enumerate(r_cards[:2]):
        rw = 5.50 if len(r_cards) == 1 else 2.66
        rx = 7.27 + idx * 2.84
        rc_col = c2 if idx == 0 else c3
        add_rounded_box(slide, rx, 5.10, rw, 0.88, fill_hex=roles["tints"][idx + 1], border_hex="#D6E0EC", border_pt=0.75, radius=0.06)
        add_rect(slide, rx + 0.06, 5.18, 0.06, 0.72, fill_hex=rc_col)
        add_box_text(slide, rx + 0.18, 5.14, rw - 0.28, 0.38, str(rc.get("title", ""))[:18], size_pt=15.5, bold=True, color_hex=rc_col, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, rx + 0.18, 5.52, rw - 0.28, 0.38, str(rc.get("body", ""))[:24], size_pt=14.0, color_hex=pal.ink, ea_font=ea_f, latin_font=lat_f)


def _build_tri_column_showcase(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    ea_f, lat_f = _fonts(deck)
    disc = get_discipline(getattr(deck.meta, "discipline", None))
    pl = disc.panel_labels
    roles = pal.slide_roles()
    accents, tints = roles["accents"], roles["tints"]
    top_cards = spec.insights[:3] or [InsightItem(index="01", heading="核心创新", body=spec.takeaway)]
    tri_h1, tri_b1 = pl["tri_fallback_1"]
    defaults = [
        InsightItem(index="01", heading=tri_h1, body=tri_b1),
        InsightItem(index="02", heading="表征与机制阐明", body="多维定量分析与可视化图谱互证核心机制。"),
        InsightItem(index="03", heading="定量性能突破", body="显著提升核心性能、鲁棒性与实际转化价值。"),
    ]
    while len(top_cards) < 3:
        top_cards.append(defaults[len(top_cards)])

    for idx, ins in enumerate(top_cards[:3]):
        cx = 0.40 + idx * 4.285
        accent = accents[idx % 4]
        add_rounded_box(slide, cx, 1.48, 3.96, 1.62, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.75, radius=0.06, shadow=True)
        add_rect(slide, cx + 0.02, 1.50, 3.92, 0.07, fill_hex=accent)
        nc = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(cx + 0.14), Inches(1.64), Inches(0.32), Inches(0.32))
        nc.fill.solid()
        nc.fill.fore_color.rgb = _rgb(accent)
        nc.line.fill.background()
        add_box_text(slide, cx + 0.14, 1.64, 0.32, 0.32, ins.index, size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, cx + 0.54, 1.62, 3.28, 0.36, ins.heading, size_pt=14.5, bold=True, color_hex=accent, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, cx + 0.14, 2.04, 3.68, 0.98, ins.body, size_pt=14.0, color_hex=pal.ink, line_spacing=1.10, anchor=MSO_ANCHOR.TOP, ea_font=ea_f, latin_font=lat_f)
        if idx < 2:
            ch = slide.shapes.add_shape(MSO_SHAPE.CHEVRON, Inches(cx + 4.02), Inches(2.15), Inches(0.21), Inches(0.28))
            ch.fill.solid()
            ch.fill.fore_color.rgb = _rgb(accents[(idx + 1) % 4])
            ch.line.fill.background()

    add_rounded_box(slide, 0.40, 3.34, 8.22, 2.78, fill_hex="#FFFFFF", border_hex=pal.s3, border_pt=1.0, dashed=True, radius=0.05, shadow=True)
    add_chamfered_header_tab(slide, 2.71, 3.21, 3.60, 0.30, "核心图谱与机理示意", fill_hex=roles["c1"], ea_font=ea_f, latin_font=lat_f)
    if spec.figure_spec:
        figure_renderer(slide, spec.figure_spec, pal, override_box=get_v5_figure_box(LayoutId.tri_column_showcase), ea_font=ea_f, latin_font=lat_f)

    add_rounded_box(slide, 8.82, 3.34, 4.11, 2.78, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.75, radius=0.06, shadow=True)
    add_chamfered_header_tab(slide, 9.58, 3.21, 2.60, 0.30, "核心结论与指标", fill_hex=roles["c2"], ea_font=ea_f, latin_font=lat_f)

    right_rows = (
        [{"title": k.value, "body": k.label} for k in spec.kpis[:2]]
        if spec.kpis
        else [{"title": ins.highlight or ins.heading[:10], "body": ins.heading[:14]} for ins in spec.insights[:2]]
    )
    for idx, rr in enumerate(right_rows[:2]):
        ky = 3.64 + idx * 1.24
        col = accents[idx % 4]
        add_rounded_box(slide, 8.98, ky, 3.79, 1.10, fill_hex=tints[idx % 4], border_hex="#D6E0EC", border_pt=0.75, radius=0.06)
        add_rect(slide, 9.04, ky + 0.12, 0.06, 0.86, fill_hex=col)
        add_box_text(slide, 9.18, ky + 0.10, 3.48, 0.42, str(rr.get("title", ""))[:16], size_pt=16.5, bold=True, color_hex=col, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 9.18, ky + 0.54, 3.48, 0.48, str(rr.get("body", ""))[:20], size_pt=14.0, color_hex=pal.ink, ea_font=ea_f, latin_font=lat_f)


def _build_bento_mosaic_grid(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    """6-zone Bento panorama: Hero Fig (L) + 3-KPI Strip & 2x2 Micro-Cards (R) + 4-Stage Ribbon (B)."""
    ea_f, lat_f = _fonts(deck)
    roles = pal.slide_roles()
    c1, c2, c3, c4, c5, alert_c = roles["c1"], roles["c2"], roles["c3"], roles["c4"], roles["c5"], roles["alert"]
    accents, tints, borders = roles["accents"], roles["tints"], roles["borders"]

    # Zone 1 (Top-Left): Hero Bento Figure Card
    add_rounded_box(slide, 0.40, 1.50, 6.20, 3.16, fill_hex="#FFFFFF", border_hex=c1, border_pt=1.0, dashed=True, radius=0.06, shadow=True)
    add_chamfered_header_tab(slide, 1.70, 1.35, 3.60, 0.30, "核心实验与图谱总览", fill_hex=c1, ea_font=ea_f, latin_font=lat_f)
    if spec.figure_spec:
        figure_renderer(slide, spec.figure_spec, pal, override_box=get_v5_figure_box(LayoutId.bento_mosaic_grid), ea_font=ea_f, latin_font=lat_f)

    # Zone 2 (Top-Right): 3-KPI Horizontal Metric Strip with progress tracks (c1, c2, alert)
    kpis = list(spec.kpis[:3])
    kpi_fallbacks = [
        KpiItem(value="94.2%", label="选择性增益", color_token="s1"),
        KpiItem(value="+28.4%", label="催化转化率", color_token="s2"),
        KpiItem(value="p<0.01", label="统计显著性", color_token="alert"),
    ]
    while len(kpis) < 3:
        kpis.append(kpi_fallbacks[len(kpis)])
    kpi_cols = [c1, c2, c4]
    kpi_tints = [tints[0], tints[1], tints[3]]
    kpi_fills = [0.88, 0.74, 0.94]
    for idx, kp in enumerate(kpis[:3]):
        kx = 6.78 + idx * 2.10
        kc = kpi_cols[idx]
        add_rounded_box(slide, kx, 1.50, 1.95, 1.08, fill_hex="#FFFFFF", border_hex=borders[[0, 1, 3][idx]], border_pt=0.8, radius=0.07, shadow=True)
        add_rect(slide, kx + 0.04, 1.52, 1.87, 0.06, fill_hex=kc)
        add_box_text(slide, kx + 0.10, 1.60, 1.75, 0.42, str(kp.value)[:10], size_pt=18.0, bold=True, color_hex=kc, align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, kx + 0.10, 2.02, 1.75, 0.30, str(kp.label)[:10], size_pt=14.0, color_hex=pal.ink, align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
        add_rounded_box(slide, kx + 0.18, 2.38, 1.59, 0.08, fill_hex=kpi_tints[idx], border_hex=None, radius=0.4)
        add_rounded_box(slide, kx + 0.18, 2.38, 1.59 * kpi_fills[idx], 0.08, fill_hex=kc, border_hex=None, radius=0.4)

    # Zone 3 (Mid-Right): 2x2 Nested Color-Coded Micro-Cards (c1, c2, c3, c4)
    ins_list = list(spec.insights[:4])
    ins_defaults = [
        InsightItem(index="01", heading="科学痛点", body="突破单维瓶颈约束"),
        InsightItem(index="02", heading="结构设计", body="模块化官能团协同"),
        InsightItem(index="03", heading="定量表征", body="高分辨数据互证机理"),
        InsightItem(index="04", heading="工程转化", body="具备放大量产可行性"),
    ]
    while len(ins_list) < 4:
        ins_list.append(ins_defaults[len(ins_list)])
    for idx, ins in enumerate(ins_list[:4]):
        cx = 6.78 + (idx % 2) * 3.15
        cy = 2.72 + (idx // 2) * 1.04
        mc = accents[idx % 4]
        add_rounded_box(slide, cx, cy, 3.00, 0.92, fill_hex="#FFFFFF", border_hex=borders[idx % 4], border_pt=0.8, radius=0.07, shadow=True)
        dot = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(cx + 0.12), Inches(cy + 0.12), Inches(0.32), Inches(0.32))
        dot.fill.solid()
        dot.fill.fore_color.rgb = _rgb(mc)
        dot.line.fill.background()
        add_box_text(slide, cx + 0.12, cy + 0.12, 0.32, 0.32, f"0{idx + 1}", size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, cx + 0.50, cy + 0.10, 2.38, 0.34, ins.heading[:11], size_pt=14.5, bold=True, color_hex=mc, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, cx + 0.12, cy + 0.50, 2.76, 0.34, ins.body[:14], size_pt=14.0, color_hex=pal.ink, ea_font=ea_f, latin_font=lat_f)

    # Zone 4 (Bottom Full-Width): 4-Stage Horizontal Process Ribbon (c1, c2, c3, c5)
    add_rounded_box(slide, 0.40, 4.80, 12.53, 1.30, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.8, radius=0.06, shadow=True)
    stage_cols = [c1, c2, c3, c5]
    stage_tints = [tints[0], tints[1], tints[2], tints[4]]
    stage_tags = ["阶段 01", "阶段 02", "阶段 03", "阶段 04"]
    for idx in range(4):
        sx = 0.56 + idx * 3.10
        sc = stage_cols[idx]
        item = ins_list[idx]
        add_rounded_box(slide, sx, 4.92, 2.90, 1.06, fill_hex=stage_tints[idx], border_hex=borders[idx if idx < 3 else 4], border_pt=0.8, radius=0.07)
        add_rounded_box(slide, sx + 0.10, 5.00, 0.96, 0.30, fill_hex=sc, border_hex=None, radius=0.28)
        add_box_text(slide, sx + 0.10, 5.00, 0.96, 0.30, stage_tags[idx], size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, sx + 1.12, 4.98, 1.70, 0.34, item.heading[:8], size_pt=14.5, bold=True, color_hex=sc, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, sx + 0.10, 5.42, 2.70, 0.44, (item.highlight or item.body)[:13], size_pt=14.0, color_hex=pal.ink, ea_font=ea_f, latin_font=lat_f)
        if idx < 3:
            ch = slide.shapes.add_shape(MSO_SHAPE.CHEVRON, Inches(sx + 2.93), Inches(5.32), Inches(0.14), Inches(0.24))
            ch.fill.solid()
            ch.fill.fore_color.rgb = _rgb(stage_cols[idx + 1])
            ch.line.fill.background()


def _build_funnel_screening_flow(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    """4-Tier Funnel + Left Stage Badges + Right Retention Matrix + 3-Col Metric Bench."""
    ea_f, lat_f = _fonts(deck)
    roles = pal.slide_roles()
    c1, c2, c3, c4, c5, alert_c = roles["c1"], roles["c2"], roles["c3"], roles["c4"], roles["c5"], roles["alert"]
    tints, borders = roles["tints"], roles["borders"]

    add_rounded_box(slide, 0.40, 1.50, 6.32, 4.62, fill_hex="#FFFFFF", border_hex=borders[0], border_pt=0.85, radius=0.06, shadow=True)
    add_rounded_box(slide, 0.40, 1.50, 6.32, 0.42, fill_hex=c1, border_hex=None, radius=0.06)
    add_box_text(slide, 0.54, 1.52, 6.04, 0.38, "四级递进筛选漏斗与留存转化矩阵", size_pt=14.5, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)

    funnel_items = [{"heading": i.heading, "body": i.body} for i in spec.insights[:4]]
    defaults = [
        {"heading": "全域初筛", "body": "高通量库初评"},
        {"heading": "成药过滤", "body": "ADME 阈值约束"},
        {"heading": "机制聚焦", "body": "靶点结合与构效"},
        {"heading": "先导锁定", "body": "最优活性体确证"},
    ]
    while len(funnel_items) < 4:
        funnel_items.append(defaults[len(funnel_items)])

    tier_cols = [c1, c2, c3, c4]
    tier_tints = [tints[0], tints[1], tints[2], tints[3]]
    widths = [3.62, 3.24, 2.86, 2.48]
    retentions = ["100%", "38.0%", "9.2%", "1.5%"]
    x_mid = 3.44
    for idx in range(4):
        fy = 2.08 + idx * 0.98
        fcol = tier_cols[idx]
        fw = widths[idx]
        fx = x_mid - fw * 0.5
        item = funnel_items[idx]

        # Left Stage Badge
        add_rounded_box(slide, 0.52, fy + 0.14, 0.84, 0.54, fill_hex=fcol, border_hex=None, radius=0.24)
        add_box_text(slide, 0.52, fy + 0.14, 0.84, 0.54, f"S{idx + 1}", size_pt=15.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
        add_line(slide, 1.38, fy + 0.41, fx, fy + 0.41, color_hex=fcol, width_pt=1.0, dashed=True)

        # Center Tapering Funnel Bar
        add_rounded_box(slide, fx, fy, fw, 0.80, fill_hex=fcol, border_hex=None, radius=0.14, shadow=True)
        add_box_text(slide, fx + 0.10, fy + 0.06, fw - 0.20, 0.34, str(item["heading"])[:10], size_pt=14.5, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, fx + 0.10, fy + 0.40, fw - 0.20, 0.34, str(item["body"])[:12], size_pt=14.0, color_hex="#F8FAFC", align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)

        # Right Retention Pill
        add_line(slide, fx + fw, fy + 0.41, 5.46, fy + 0.41, color_hex=fcol, width_pt=1.0, dashed=True)
        add_rounded_box(slide, 5.48, fy + 0.14, 1.12, 0.54, fill_hex=tier_tints[idx], border_hex=fcol, border_pt=0.9, radius=0.22)
        add_box_text(slide, 5.48, fy + 0.14, 1.12, 0.54, retentions[idx], size_pt=14.0, bold=True, color_hex=fcol, align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)

        if idx < 3:
            dn = slide.shapes.add_shape(MSO_SHAPE.ISOSCELES_TRIANGLE, Inches(x_mid - 0.12), Inches(fy + 0.83), Inches(0.24), Inches(0.11))
            dn.rotation = 180
            dn.fill.solid()
            dn.fill.fore_color.rgb = _rgb(tier_cols[idx + 1])
            dn.line.fill.background()

    # Right Verification Figure + 3-Col Criterion Metric Bench (c2, c4, c5)
    add_rounded_box(slide, 6.88, 1.50, 6.05, 4.62, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.85, radius=0.06, shadow=True)
    add_rounded_box(slide, 6.98, 1.78, 5.85, 2.88, fill_hex="#FFFFFF", border_hex=c2, border_pt=1.0, dashed=True, radius=0.05)
    add_chamfered_header_tab(slide, 8.50, 1.35, 2.80, 0.30, "筛选验证图谱", fill_hex=c2, ea_font=ea_f, latin_font=lat_f)
    if spec.figure_spec:
        figure_renderer(slide, spec.figure_spec, pal, override_box=get_v5_figure_box(LayoutId.funnel_screening_flow), ea_font=ea_f, latin_font=lat_f)

    r_cols = [c2, c4, c5]
    r_tints = [tints[1], tints[3], tints[4]]
    r_metrics = list(spec.kpis[:3])
    while len(r_metrics) < 3:
        r_metrics.append(KpiItem(value=["1000+", "94.2%", "+26.4%"][len(r_metrics)], label=["初筛通量", "富集纯度", "活性提升"][len(r_metrics)], color_token="s2"))
    for idx, km in enumerate(r_metrics[:3]):
        px = 7.00 + idx * 1.98
        pc = r_cols[idx]
        add_rounded_box(slide, px, 4.84, 1.86, 1.14, fill_hex=r_tints[idx], border_hex=borders[[1, 3, 4][idx]], border_pt=0.8, radius=0.06)
        add_rect(slide, px + 0.04, 4.86, 1.78, 0.06, fill_hex=pc)
        add_box_text(slide, px + 0.08, 4.98, 1.70, 0.44, str(km.value)[:10], size_pt=17.0, bold=True, color_hex=pc, align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, px + 0.08, 5.46, 1.70, 0.42, str(km.label)[:10], size_pt=14.0, color_hex=pal.ink, align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)


def _build_step_ladder_evolution(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    """4 Ascending Podium Columns + Floating Milestone Cards + Trend Vector + Dual Baseline Compare."""
    ea_f, lat_f = _fonts(deck)
    roles = pal.slide_roles()
    c1, c2, c3, c4, c5, alert_c = roles["c1"], roles["c2"], roles["c3"], roles["c4"], roles["c5"], roles["alert"]
    tints, borders = roles["tints"], roles["borders"]

    add_rounded_box(slide, 0.40, 1.50, 6.86, 4.62, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.85, radius=0.06, shadow=True)
    # Subtle horizontal grid rules & base line
    for gy in (2.56, 3.64, 4.72):
        add_line(slide, 0.60, gy, 7.06, gy, color_hex="#E2E8F0", width_pt=0.65, dashed=True)
    add_line(slide, 0.58, 5.82, 7.08, 5.82, color_hex=c1, width_pt=1.5)

    # Top-left delta highlight pill
    add_rounded_box(slide, 0.60, 1.66, 2.52, 0.44, fill_hex=roles["alert_tint"], border_hex=roles["alert_border"], border_pt=0.85, radius=0.20)
    add_rect(slide, 0.68, 1.74, 0.06, 0.28, fill_hex=alert_c)
    add_box_text(slide, 0.80, 1.66, 2.26, 0.44, "+240% 关键性能跃迁", size_pt=14.0, bold=True, color_hex=alert_c, ea_font=ea_f, latin_font=lat_f)

    step_items = [{"heading": i.heading, "body": i.body} for i in spec.insights[:4]]
    defaults = [
        {"heading": "基线确立", "body": "构建基础对比参照"},
        {"heading": "机制改进", "body": "引入核心调控组分"},
        {"heading": "协同跃升", "body": "关键参数大幅突破"},
        {"heading": "终极验证", "body": "稳态高效输出闭环"},
    ]
    while len(step_items) < 4:
        step_items.append(defaults[len(step_items)])

    pillar_cols = [c1, c2, c3, c4]
    pillar_hs = [1.14, 1.76, 2.40, 3.04]
    pillar_tags = ["1.0x", "1.6x", "2.5x", "3.4x"]
    for idx in range(4):
        cx = 0.62 + idx * 1.66
        ph = pillar_hs[idx]
        pt = 5.82 - ph
        pcol = pillar_cols[idx]

        # Solid podium bar rising from y=5.82
        add_rounded_box(slide, cx, pt, 1.42, ph, fill_hex=pcol, border_hex=None, radius=0.08, shadow=True)
        add_box_text(slide, cx + 0.08, 5.82 - 0.96, 1.26, 0.42, f"0{idx + 1}", size_pt=18.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, cx + 0.08, 5.82 - 0.50, 1.26, 0.36, pillar_tags[idx], size_pt=14.0, bold=True, color_hex="#F8FAFC", align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)

        # Floating white callout card anchored cleanly above pillar
        card_t = pt - 0.92
        add_rounded_box(slide, cx - 0.06, card_t, 1.54, 0.80, fill_hex="#FFFFFF", border_hex=pcol, border_pt=1.0, radius=0.08, shadow=True)
        add_box_text(slide, cx - 0.02, card_t + 0.06, 1.46, 0.32, str(step_items[idx]["heading"])[:7], size_pt=14.0, bold=True, color_hex=pcol, align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, cx - 0.02, card_t + 0.40, 1.46, 0.34, str(step_items[idx]["body"])[:6], size_pt=14.0, color_hex=pal.ink, align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)

    # Right Verification Figure + Dual Comparative Strip
    add_rounded_box(slide, 7.42, 1.50, 5.51, 4.62, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.85, radius=0.06, shadow=True)
    add_rounded_box(slide, 7.52, 1.78, 5.31, 2.88, fill_hex="#FFFFFF", border_hex=c1, border_pt=1.0, dashed=True, radius=0.05)
    add_chamfered_header_tab(slide, 8.78, 1.35, 2.80, 0.30, "演进对比实证", fill_hex=c1, ea_font=ea_f, latin_font=lat_f)
    if spec.figure_spec:
        figure_renderer(slide, spec.figure_spec, pal, override_box=get_v5_figure_box(LayoutId.step_ladder_evolution), ea_font=ea_f, latin_font=lat_f)

    comp_specs = [
        (7.52, 2.58, c4, tints[3], spec.kpis[1].value if len(spec.kpis) > 1 else "基线对照", spec.kpis[1].label if len(spec.kpis) > 1 else "传统单步路线"),
        (10.25, 2.58, alert_c, roles["alert_tint"], spec.kpis[0].value if spec.kpis else "阶梯突破", spec.kpis[0].label if spec.kpis else "最优稳态指标"),
    ]
    for cx, cw, cc, ct, cval, clbl in comp_specs:
        add_rounded_box(slide, cx, 4.84, cw, 1.12, fill_hex=ct, border_hex=cc, border_pt=0.85, radius=0.06)
        add_rect(slide, cx + 0.06, 4.94, 0.07, 0.92, fill_hex=cc)
        add_box_text(slide, cx + 0.18, 4.92, cw - 0.26, 0.42, str(cval)[:12], size_pt=17.0, bold=True, color_hex=cc, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, cx + 0.18, 5.40, cw - 0.26, 0.44, str(clbl)[:14], size_pt=14.0, color_hex=pal.ink, ea_font=ea_f, latin_font=lat_f)


def _build_swimlane_roadmap_grid(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    """4-Phase Header Axis × 3 Staggered Swimlane Gantt Bars + Right Figure & Dual Delivery KPIs."""
    ea_f, lat_f = _fonts(deck)
    roles = pal.slide_roles()
    c1, c2, c3, c4, c5, alert_c = roles["c1"], roles["c2"], roles["c3"], roles["c4"], roles["c5"], roles["alert"]
    tints, borders = roles["tints"], roles["borders"]

    add_rounded_box(slide, 0.40, 1.50, 8.18, 4.62, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.85, radius=0.06, shadow=True)
    # 4-Phase Top Header Axis
    add_rounded_box(slide, 0.52, 1.62, 1.24, 0.40, fill_hex="#334155", border_hex=None, radius=0.14)
    add_box_text(slide, 0.52, 1.62, 1.24, 0.40, "层级/阶段", size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
    phase_cols = [c1, c2, c3, c5]
    phase_names = ["P1 机制设计", "P2 构筑优化", "P3 定量验证", "P4 应用转化"]
    for pi in range(4):
        px = 1.84 + pi * 1.66
        add_rounded_box(slide, px, 1.62, 1.58, 0.40, fill_hex=phase_cols[pi], border_hex=None, radius=0.14)
        add_box_text(slide, px + 0.04, 1.62, 1.50, 0.40, phase_names[pi], size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
        if pi < 3:
            add_line(slide, px + 1.62, 2.08, px + 1.62, 5.96, color_hex="#E2E8F0", width_pt=0.75, dashed=True)

    lane_titles = ["基础层", "核心层", "验证层"]
    lane_cols = [c1, c2, c4]
    lane_tints = [tints[0], tints[1], tints[3]]
    lane_borders = [borders[0], borders[1], borders[3]]
    raw_ins = list(spec.insights[:3])
    defaults = [
        ("立题边界", "明确核心调控变量", "先导筛选", "完成对照参数设定"),
        ("机理阐明", "定位反应/结合中心", "多维表征", "谱学定量交叉验证"),
        ("基线评测", "验证关键指标跃升", "工程转化", "形成标准评估闭环"),
    ]
    gantt_bars = [
        [(1.92, 3.06, c1), (5.20, 3.16, c2)],
        [(2.38, 3.12, c2), (5.72, 2.64, c3)],
        [(1.92, 2.86, c4), (5.00, 3.36, alert_c)],
    ]
    for row in range(3):
        ly = 2.12 + row * 1.32
        lcol = lane_cols[row]
        add_rounded_box(slide, 0.52, ly, 1.24, 1.18, fill_hex=lcol, border_hex=None, radius=0.06, shadow=True)
        add_box_text(slide, 0.54, ly, 1.20, 1.18, lane_titles[row], size_pt=15.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
        add_rounded_box(slide, 1.84, ly, 6.62, 1.18, fill_hex=lane_tints[row], border_hex=lane_borders[row], border_pt=0.8, radius=0.06)

        h1, b1, h2, b2 = defaults[row]
        if row < len(raw_ins):
            h1 = raw_ins[row].heading[:10] or h1
            b1 = raw_ins[row].body[:14] or b1
        if row == 0 and spec.right_chain:
            h2 = str(spec.right_chain[0].get("title", h2))[:10]
            b2 = str(spec.right_chain[0].get("body", b2))[:14]
        elif row == 1 and len(spec.right_chain) > 1:
            h2 = str(spec.right_chain[1].get("title", h2))[:10]
            b2 = str(spec.right_chain[1].get("body", b2))[:14]

        for b_idx, ((bx, bw, bcol), (bh, bb)) in enumerate(zip(gantt_bars[row], [(h1, b1), (h2, b2)])):
            add_rounded_box(slide, bx, ly + 0.14, bw, 0.90, fill_hex="#FFFFFF", border_hex=bcol, border_pt=1.0, radius=0.08, shadow=True)
            add_rect(slide, bx + 0.06, ly + 0.22, 0.07, 0.74, fill_hex=bcol)
            add_box_text(slide, bx + 0.18, ly + 0.18, bw - 0.28, 0.34, bh, size_pt=14.0, bold=True, color_hex=bcol, ea_font=ea_f, latin_font=lat_f)
            add_box_text(slide, bx + 0.18, ly + 0.54, bw - 0.28, 0.36, bb, size_pt=14.0, color_hex=pal.ink, ea_font=ea_f, latin_font=lat_f)

    # Right Figure + Dual Delivery KPIs
    add_rounded_box(slide, 8.74, 1.50, 4.19, 4.62, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.85, radius=0.06, shadow=True)
    add_rounded_box(slide, 8.84, 1.78, 3.99, 2.90, fill_hex="#FFFFFF", border_hex=c4, border_pt=1.0, dashed=True, radius=0.05)
    add_chamfered_header_tab(slide, 9.44, 1.35, 2.80, 0.30, "架构与路线示意", fill_hex=c4, ea_font=ea_f, latin_font=lat_f)
    if spec.figure_spec:
        figure_renderer(slide, spec.figure_spec, pal, override_box=get_v5_figure_box(LayoutId.swimlane_roadmap_grid), ea_font=ea_f, latin_font=lat_f)

    d_kpis = [
        (8.84, 1.94, c3, tints[2], spec.kpis[0].value if spec.kpis else "三轨协同", spec.kpis[0].label if spec.kpis else "闭环推进"),
        (10.89, 1.94, alert_c, roles["alert_tint"], spec.kpis[1].value if len(spec.kpis) > 1 else "100%", spec.kpis[1].label if len(spec.kpis) > 1 else "里程碑达成"),
    ]
    for dx, dw, dc, dt, dv, dl in d_kpis:
        add_rounded_box(slide, dx, 4.84, dw, 1.12, fill_hex=dt, border_hex=dc, border_pt=0.85, radius=0.06)
        add_rect(slide, dx + 0.04, 4.86, dw - 0.08, 0.06, fill_hex=dc)
        add_box_text(slide, dx + 0.08, 4.98, dw - 0.16, 0.42, str(dv)[:10], size_pt=16.5, bold=True, color_hex=dc, align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, dx + 0.08, 5.46, dw - 0.16, 0.40, str(dl)[:10], size_pt=14.0, color_hex=pal.ink, align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)


def _build_fishbone_cause_matrix(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    """Multi-dimensional Cause Fishbone Diagram: horizontal spine -> Target Hub + 4 angled factor branches + right figure."""
    ea_f, lat_f = _fonts(deck)
    roles = pal.slide_roles()
    c1, c2, c3, c4, c5, alert_c = roles["c1"], roles["c2"], roles["c3"], roles["c4"], roles["c5"], roles["alert"]
    tints, borders = roles["tints"], roles["borders"]

    add_rounded_box(slide, 0.40, 1.50, 8.16, 4.62, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.85, radius=0.06, shadow=True)
    # Central horizontal Fishbone Spine + Right Target Hub Capsule
    add_line(slide, 0.64, 3.81, 6.86, 3.81, color_hex=c1, width_pt=2.5, arrow_end=True)
    add_rounded_box(slide, 6.90, 3.16, 1.50, 1.30, fill_hex=alert_c, border_hex=None, radius=0.14, shadow=True)
    add_box_text(slide, 6.96, 3.24, 1.38, 1.14, "核心归因\n目标靶心", size_pt=15.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, line_spacing=1.18, ea_font=ea_f, latin_font=lat_f)

    factors = list(spec.insights[:4])
    defaults = [
        InsightItem(index="01", heading="核心因素 01", body="围绕主要影响因素展开说明。"),
        InsightItem(index="02", heading="核心因素 02", body="补充关键前提与约束条件。"),
        InsightItem(index="03", heading="核心因素 03", body="对比执行路径与效率差异。"),
        InsightItem(index="04", heading="核心因素 04", body="结合结果数据验证改进效果。"),
    ]
    while len(factors) < 4:
        factors.append(defaults[len(factors)])

    branch_specs = [
        (0.58, 1.62, 2.04, 3.32, 2.48, 3.81, c1, tints[0], borders[0]),
        (3.74, 1.62, 5.20, 3.32, 5.64, 3.81, c2, tints[1], borders[1]),
        (0.58, 4.26, 2.04, 4.26, 2.48, 3.81, c3, tints[2], borders[2]),
        (3.74, 4.26, 5.20, 4.26, 5.64, 3.81, c4, tints[3], borders[3]),
    ]
    for idx, (fx, fy, lx1, ly1, lx2, ly2, fc, ft, fb) in enumerate(branch_specs):
        ins = factors[idx]
        add_line(slide, lx1, ly1, lx2, ly2, color_hex=fc, width_pt=2.0)
        joint = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(lx2 - 0.10), Inches(ly2 - 0.10), Inches(0.20), Inches(0.20))
        joint.fill.solid()
        joint.fill.fore_color.rgb = _rgb(fc)
        joint.line.color.rgb = _rgb("#FFFFFF")
        joint.line.width = Pt(1.2)

        add_rounded_box(slide, fx, fy, 2.94, 1.72, fill_hex=ft, border_hex=fb, border_pt=0.9, radius=0.07, shadow=True)
        add_rect(slide, fx + 0.04, fy + 0.02, 2.86, 0.07, fill_hex=fc)
        add_rounded_box(slide, fx + 0.12, fy + 0.16, 0.48, 0.30, fill_hex=fc, border_hex=None, radius=0.24)
        add_box_text(slide, fx + 0.12, fy + 0.16, 0.48, 0.30, f"F{idx + 1}", size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
        hd_txt = (ins.heading or f"因素 {idx + 1}").strip()[:10]
        hd_pt = 14.0
        add_box_text(slide, fx + 0.66, fy + 0.14, 2.18, 0.36, hd_txt, size_pt=hd_pt, bold=True, color_hex=fc, line_spacing=1.0, anchor=MSO_ANCHOR.MIDDLE, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, fx + 0.12, fy + 0.62, 2.70, 0.98, (ins.body or "")[:40], size_pt=14.0, color_hex=pal.ink, anchor=MSO_ANCHOR.TOP, line_spacing=1.15, ea_font=ea_f, latin_font=lat_f)

    # Right Verification Figure + Optional Real KPIs (expand figure when no KPIs so it is never squashed!)
    has_real_kpis = bool(spec.kpis and len(spec.kpis) >= 1)
    fig_h_box = 2.96 if has_real_kpis else 4.16
    add_rounded_box(slide, 8.72, 1.50, 4.21, 4.62, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.85, radius=0.06, shadow=True)
    add_rounded_box(slide, 8.82, 1.76, 4.01, fig_h_box, fill_hex="#FFFFFF", border_hex=c5, border_pt=1.0, dashed=True, radius=0.05)
    add_chamfered_header_tab(slide, 9.42, 1.35, 2.80, 0.30, "关联图谱" if spec.figure_spec else "核心摘要", fill_hex=c5, ea_font=ea_f, latin_font=lat_f)
    if spec.figure_spec:
        figure_renderer(slide, spec.figure_spec, pal, override_box=FigureBoxIn(left=8.88, top=1.82, width=3.89, height=fig_h_box - 0.12), ea_font=ea_f, latin_font=lat_f)
    elif spec.takeaway:
        add_box_text(slide, 9.04, 2.18, 3.56, fig_h_box - 0.80, spec.takeaway, size_pt=15.0, color_hex=pal.ink, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.35, ea_font=ea_f, latin_font=lat_f)

    if has_real_kpis:
        akpis = [
            (8.82, 1.94 if len(spec.kpis) > 1 else 4.01, c5, tints[4], spec.kpis[0].value, spec.kpis[0].label),
        ]
        if len(spec.kpis) > 1:
            akpis.append((10.88, 1.95, alert_c, roles["alert_tint"], spec.kpis[1].value, spec.kpis[1].label))
        for ax, aw, ac, at, av, al in akpis:
            add_rounded_box(slide, ax, 4.86, aw, 1.10, fill_hex=at, border_hex=ac, border_pt=0.85, radius=0.06)
            add_rect(slide, ax + 0.04, 4.88, aw - 0.08, 0.06, fill_hex=ac)
            add_box_text(slide, ax + 0.08, 5.00, aw - 0.16, 0.42, str(av)[:14], size_pt=16.0, bold=True, color_hex=ac, align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
            add_box_text(slide, ax + 0.08, 5.46, aw - 0.16, 0.40, str(al)[:14], size_pt=14.0, color_hex=pal.ink, align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)


def _build_concentric_target_layers(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    """Concentric Target Onion Rings (L) + 4 Linked Breakdown Cards (M) + Verification Fig & Alert Card (R)."""
    ea_f, lat_f = _fonts(deck)
    roles = pal.slide_roles()
    c1, c2, c3, c4, c5, alert_c = roles["c1"], roles["c2"], roles["c3"], roles["c4"], roles["c5"], roles["alert"]
    accents, tints, borders = roles["accents"], roles["tints"], roles["borders"]

    # Left Concentric Ring Arena
    add_rounded_box(slide, 0.40, 1.50, 4.60, 4.62, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.85, radius=0.06, shadow=True)
    ring_specs = [
        (0.74, 1.96, 3.92, tints[2], c3, 1.8),
        (1.36, 2.58, 2.68, tints[1], c2, 1.8),
        (1.96, 3.18, 1.48, c1, c1, 0.0),
    ]
    for rx, ry, rd, rfill, rbor, rpt in ring_specs:
        ov = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(rx), Inches(ry), Inches(rd), Inches(rd))
        ov.fill.solid()
        ov.fill.fore_color.rgb = _rgb(rfill)
        if rpt > 0:
            ov.line.color.rgb = _rgb(rbor)
            ov.line.width = Pt(rpt)
        else:
            ov.line.fill.background()

    add_rounded_box(slide, 1.56, 1.62, 2.28, 0.34, fill_hex=c3, border_hex=None, radius=0.30)
    add_box_text(slide, 1.56, 1.62, 2.28, 0.34, "外环 · 应用场景层", size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
    add_box_text(slide, 1.60, 2.76, 2.20, 0.34, "中环 · 方法平台层", size_pt=14.0, bold=True, color_hex=c2, align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
    add_box_text(slide, 2.02, 3.44, 1.36, 0.96, "科学内核\n核心假说", size_pt=15.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, line_spacing=1.12, ea_font=ea_f, latin_font=lat_f)

    # Middle 4 Stacked Horizontal Breakdown Cards (c1, c2, c4, c5)
    ins_list = list(spec.insights[:4])
    defaults = [
        InsightItem(index="01", heading="核心假说定义", body="锚定微观机制与关键科学假设"),
        InsightItem(index="02", heading="技术平台支撑", body="集成多模态筛选与精准定量工具"),
        InsightItem(index="03", heading="多维交叉验证", body="结合对照实验完成证据链闭环"),
        InsightItem(index="04", heading="场景拓展落地", body="辐射实际应用与工业放大潜力"),
    ]
    while len(ins_list) < 4:
        ins_list.append(defaults[len(ins_list)])
    card_cols = [c1, c2, c4, c5]
    card_borders = [borders[0], borders[1], borders[3], borders[4]]
    for idx, ins in enumerate(ins_list[:4]):
        cy = 1.50 + idx * 1.18
        cc = card_cols[idx]
        add_line(slide, 4.66, cy + 0.53, 5.14, cy + 0.53, color_hex=cc, width_pt=1.5)
        add_rounded_box(slide, 5.16, cy, 3.70, 1.06, fill_hex="#FFFFFF", border_hex=card_borders[idx], border_pt=0.9, radius=0.07, shadow=True)
        nc = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(5.28), Inches(cy + 0.14), Inches(0.36), Inches(0.36))
        nc.fill.solid()
        nc.fill.fore_color.rgb = _rgb(cc)
        nc.line.fill.background()
        add_box_text(slide, 5.28, cy + 0.14, 0.36, 0.36, f"0{idx + 1}", size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 5.72, cy + 0.12, 3.00, 0.36, ins.heading[:12], size_pt=14.5, bold=True, color_hex=cc, ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 5.28, cy + 0.54, 3.44, 0.42, ins.body[:18], size_pt=14.0, color_hex=pal.ink, ea_font=ea_f, latin_font=lat_f)

    # Right Verification Figure + Alert Highlight Card
    add_rounded_box(slide, 9.04, 1.50, 3.89, 4.62, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_pt=0.85, radius=0.06, shadow=True)
    add_rounded_box(slide, 9.14, 1.78, 3.69, 2.94, fill_hex="#FFFFFF", border_hex=c1, border_pt=1.0, dashed=True, radius=0.05)
    add_chamfered_header_tab(slide, 9.68, 1.35, 2.60, 0.30, "结构验证图谱", fill_hex=c1, ea_font=ea_f, latin_font=lat_f)
    if spec.figure_spec:
        figure_renderer(slide, spec.figure_spec, pal, override_box=get_v5_figure_box(LayoutId.concentric_target_layers), ea_font=ea_f, latin_font=lat_f)

    hl_val = spec.kpis[0].value if spec.kpis else "三环一体"
    hl_lbl = spec.kpis[0].label if spec.kpis else "从科学假说到场景落地"
    add_rounded_box(slide, 9.14, 4.86, 3.69, 1.10, fill_hex=roles["alert_tint"], border_hex=roles["alert_border"], border_pt=0.85, radius=0.06)
    add_rect(slide, 9.22, 4.96, 0.08, 0.90, fill_hex=alert_c)
    add_box_text(slide, 9.38, 4.94, 3.34, 0.42, str(hl_val)[:14], size_pt=16.5, bold=True, color_hex=alert_c, ea_font=ea_f, latin_font=lat_f)
    add_box_text(slide, 9.38, 5.42, 3.34, 0.44, str(hl_lbl)[:18], size_pt=14.0, color_hex=pal.ink, ea_font=ea_f, latin_font=lat_f)


_V5_DISPATCH = {
    LayoutId.lit_overview_dual_card: _build_lit_overview_dual_card,
    LayoutId.mechanism_3col_flow: _build_mechanism_3col_flow,
    LayoutId.data_dashboard_table: _build_data_dashboard_table,
    LayoutId.bg_top_summary_3box: _build_bg_top_summary_3box,
    LayoutId.pain_points_left_arrows: _build_pain_points_left_arrows,
    LayoutId.fig_left_3step_chain: _build_fig_left_3step_chain,
    LayoutId.vs_center_wing: _build_vs_center_wing,
    LayoutId.roadmap_layered_matrix: _build_roadmap_layered_matrix,
    LayoutId.timeline_chevron_flow: _build_timeline_chevron_flow,
    LayoutId.quadrant_2x2_matrix: _build_quadrant_2x2_matrix,
    LayoutId.hub_spoke_radial: _build_hub_spoke_radial,
    LayoutId.dual_compare_cards: _build_dual_compare_cards,
    LayoutId.tri_column_showcase: _build_tri_column_showcase,
    LayoutId.bento_mosaic_grid: _build_bento_mosaic_grid,
    LayoutId.funnel_screening_flow: _build_funnel_screening_flow,
    LayoutId.step_ladder_evolution: _build_step_ladder_evolution,
    LayoutId.swimlane_roadmap_grid: _build_swimlane_roadmap_grid,
    LayoutId.fishbone_cause_matrix: _build_fishbone_cause_matrix,
    LayoutId.concentric_target_layers: _build_concentric_target_layers,
}


def build_v5_content_slide(
    slide,
    spec: SlideSpec,
    deck: DeckSpec,
    pal: ScientificPalette,
    total_slides: int,
    figure_renderer: Callable,
) -> bool:
    """Build any of the v5.0+, pdf_*, V8.1 Suites 06/07/08/10, and Flagship 09 elevated layouts cleanly. Returns True if handled."""
    from .v8_suites_builder import build_v8_content_slide
    if build_v8_content_slide(slide, spec, deck, pal, total_slides, figure_renderer):
        return True
    from ..schemas.deck_spec import FLAGSHIP_LAYOUT_IDS
    if spec.layout_id in FLAGSHIP_LAYOUT_IDS:
        from .flagship_layouts import build_flagship_content_slide
        return build_flagship_content_slide(slide, spec, deck, pal, total_slides, figure_renderer)
    builder = _V5_DISPATCH.get(spec.layout_id)
    if builder is None:
        from .pdf_layouts import PDF_LAYOUT_DISPATCH
        builder = PDF_LAYOUT_DISPATCH.get(spec.layout_id)
    if builder is None:
        return False
    _apply_slide_canvas_bg(slide, _pack_canvas_hex(deck))
    add_v5_header(slide, spec, deck, pal, total_slides)
    builder(slide, spec, deck, pal, figure_renderer)
    if spec.layout_id not in (
        LayoutId.pdf_butterfly_vs,
        LayoutId.pdf_donut_3sector_right,
        LayoutId.pdf_radial_4corner_ring,
        LayoutId.pdf_gantt_5yr_matrix,
        LayoutId.pdf_ascending_4step_timeline,
        LayoutId.fishbone_cause_matrix,
        LayoutId.three_line_table,
    ):
        has_l1 = any((getattr(shp, "name", "") or "").startswith("L1_") for shp in slide.shapes)
        if not has_l1:
            from .pdf_layouts import _build_pdf_figure_fallback_pptx
            ea_f, lat_f = _fonts(deck)
            fb_box = get_v5_figure_box(spec.layout_id, spec.header_variant or "nav_tabs")
            _build_pdf_figure_fallback_pptx(slide, spec, pal, fb_box, ea_f, lat_f)
    add_v5_bottom_banner(slide, spec, deck, pal)
    from .theme_atelier import apply_atelier_slide_theme_pptx
    apply_atelier_slide_theme_pptx(slide, spec, deck, pal)
    return True
