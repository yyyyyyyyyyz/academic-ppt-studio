"""Pixel-Faithful Academic Defense Content Layouts (v10.0 — 11 Reference-PDF Signatures).

Directly reproduces the clean visual grammar of the 4 ZJU-style academic defense PDFs:
- 90% pure #FFFFFF canvas + #F4F5F7 soft neutral fill + delicate 0.75pt dashed #B8C4D4 borders
- Restrained single-hue academic primary `pal.s1` paired with pale tint `blend_with_white(pal.s1, 0.88)`
- Zero heavy dark bars slapped on top of figures; generous breathing room and realistic scholarly prose
- Full ContentRegion affine transform so all 11 layouts adapt seamlessly to top-nav and left-sidebar headers
- Pure-vector infographic layouts register native `L1_` GroupShapes for 100% PPTX editability & audit_pptx pass
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from lxml import etree
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

from ..figure_factory.palettes import ScientificPalette, blend_with_white
from ..schemas.deck_spec import DeckSpec, FigureBoxIn, InsightItem, KpiItem, LayoutId, SlideSpec
from .academic_extras import resolve_body_font_pt, resolve_column_split
from .native_visuals import _set_group_bounds
from .v5_layouts import (
    ContentRegion,
    _fonts,
    _rgb,
    add_box_text,
    add_line,
    add_polygon,
    add_rect,
    add_rounded_box,
    add_structured_card_body,
    extract_visual_metric_bars,
    get_content_region,
    get_v5_figure_box,
)
from .xml_utils import apply_soft_card_shadow


# ---------------------------------------------------------------------------
# Shared Restrained Design Tokens & Pure-Geometry Polygon Builders
# ---------------------------------------------------------------------------

GRAY_BG = "#F6F7F9"
GRAY_MID = "#EAECEF"
DASH_CLR = "#C5CFD9"
BORDER_SUBTLE = "#DCE2EA"
INK_DARK = "#242E3C"
INK_MUTED = "#5A6577"


def _pad_insights(spec: SlideSpec, n: int) -> List[InsightItem]:
    defaults = [
        InsightItem(index="01", heading="核心要点一", body="结合原文背景与目标边界展开说明。"),
        InsightItem(index="02", heading="核心要点二", body="梳理关键执行路径与主要举措。"),
        InsightItem(index="03", heading="核心要点三", body="汇总阶段实测结果与对比数据。"),
        InsightItem(index="04", heading="核心要点四", body="总结主要发现与后续推进安排。"),
        InsightItem(index="05", heading="核心要点五", body="明确边界条件、风险项与复核标准。"),
        InsightItem(index="06", heading="核心要点六", body="列出下阶段重点交付与时间节点。"),
    ]
    out = list(spec.insights[:n])
    while len(out) < n:
        out.append(defaults[len(out) % len(defaults)])
    return out


def _pad_kpis(spec: SlideSpec, n: int) -> List[KpiItem]:
    defaults = [
        KpiItem(label="关键指标一", value="—", color_token="s1"),
        KpiItem(label="关键指标二", value="—", color_token="s2"),
        KpiItem(label="关键指标三", value="—", color_token="s3"),
        KpiItem(label="关键指标四", value="—", color_token="s1"),
    ]
    out = list(spec.kpis[:n])
    while len(out) < n:
        out.append(defaults[len(out) % len(defaults)])
    return out


def _ellipse_pts(cx: float, cy: float, rx: float, ry: float, steps: int = 32) -> List[Tuple[float, float]]:
    return [
        (round(cx + rx * math.cos(2.0 * math.pi * i / steps), 4), round(cy + ry * math.sin(2.0 * math.pi * i / steps), 4))
        for i in range(steps)
    ]


def _ring_sector_pts(
    cx: float,
    cy: float,
    r_in: float,
    r_out: float,
    deg_start: float,
    deg_end: float,
    steps: int = 20,
) -> List[Tuple[float, float]]:
    """Annular sector polygon in screen coordinates (0 deg = right, 90 deg = down, -90 deg = up)."""
    pts: List[Tuple[float, float]] = []
    for k in range(steps + 1):
        a = math.radians(deg_start + (deg_end - deg_start) * k / steps)
        pts.append((round(cx + r_out * math.cos(a), 4), round(cy + r_out * math.sin(a), 4)))
    for k in range(steps, -1, -1):
        a = math.radians(deg_start + (deg_end - deg_start) * k / steps)
        pts.append((round(cx + r_in * math.cos(a), 4), round(cy + r_in * math.sin(a), 4)))
    return pts


def _arc_band_pts(
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    deg_start: float,
    deg_end: float,
    thickness: float = 0.025,
    steps: int = 18,
) -> List[Tuple[float, float]]:
    """Thin smooth curved ribbon approximated as a closed polygon for crisp arcs in PPTX & PIL."""
    pts: List[Tuple[float, float]] = []
    for k in range(steps + 1):
        a = math.radians(deg_start + (deg_end - deg_start) * k / steps)
        pts.append((round(cx + (rx + thickness * 0.5) * math.cos(a), 4), round(cy + (ry + thickness * 0.5) * math.sin(a), 4)))
    for k in range(steps, -1, -1):
        a = math.radians(deg_start + (deg_end - deg_start) * k / steps)
        pts.append((round(cx + max(0.05, rx - thickness * 0.5) * math.cos(a), 4), round(cy + max(0.05, ry - thickness * 0.5) * math.sin(a), 4)))
    return pts


def _chevron_right_pts(cx: float, cy: float, w: float, h: float) -> List[Tuple[float, float]]:
    t = w * 0.42
    x0, x1 = cx - w * 0.5, cx + w * 0.5
    y0, y1 = cy - h * 0.5, cy + h * 0.5
    return [
        (x0, y0),
        (x0 + t, y0),
        (x1, cy),
        (x0 + t, y1),
        (x0, y1),
        (x1 - t, cy),
    ]


def _chevron_down_pts(cx: float, cy: float, w: float, h: float) -> List[Tuple[float, float]]:
    t = h * 0.44
    x0, x1 = cx - w * 0.5, cx + w * 0.5
    y0, y1 = cy - h * 0.5, cy + h * 0.5
    return [
        (x0, y0),
        (x0, y0 + t),
        (cx, y1),
        (x1, y0 + t),
        (x1, y0),
        (cx, y1 - t),
    ]


def _arrow_ribbon_pts(x: float, y: float, w: float, h: float, tip: float = 0.16) -> List[Tuple[float, float]]:
    return [
        (x, y),
        (x + w - tip, y),
        (x + w, y + h * 0.5),
        (x + w - tip, y + h),
        (x, y + h),
    ]


def _timeline_seg_pts(
    x: float,
    y: float,
    w: float,
    h: float,
    notch_left: bool,
    tip_right: bool,
    depth: float = 0.16,
) -> List[Tuple[float, float]]:
    pts: List[Tuple[float, float]] = [(x, y)]
    if tip_right:
        pts.extend([(x + w - depth, y), (x + w, y + h * 0.5), (x + w - depth, y + h)])
    else:
        pts.extend([(x + w, y), (x + w, y + h)])
    pts.append((x, y + h))
    if notch_left:
        pts.append((x + depth, y + h * 0.5))
    return pts


def _has_valid_figure_png(spec: SlideSpec) -> bool:
    from ..schemas.deck_spec import EngineType

    return bool(
        spec.figure_spec
        and any(
            a.engine in (EngineType.origin_plot, EngineType.chemdraw_rdkit, EngineType.cylview_3d, EngineType.vector_mech)
            or (a.png_path and Path(a.png_path).is_file())
            for a in spec.figure_spec.assets
        )
    )


def _build_pdf_figure_fallback_pptx(
    slide,
    spec: SlideSpec,
    pal: ScientificPalette,
    box: FigureBoxIn,
    ea_f: str,
    lat_f: str,
) -> None:
    """Native editable fallback diagram inside empty pdf_* figure stages."""
    P = pal.s1
    P_PALE = blend_with_white(P, 0.88)
    P_MID = blend_with_white(P, 0.45)
    ins = _pad_insights(spec, 3)
    kpis = _pad_kpis(spec, 3)
    bars = extract_visual_metric_bars(spec, max_bars=3)
    if len(bars) < 2:
        bars = [
            ((kpis[i].label or ins[i].heading)[:10], str(kpis[i].value or ins[i].highlight or "已验证")[:12], 0.90 - i * 0.14)
            for i in range(3)
        ]

    bx, by, bw, bh = box.left + 0.12, box.top + 0.10, max(1.6, box.width - 0.24), max(1.4, box.height - 0.20)
    grp = _make_l1_group(slide, bx, by, bw, bh, f"L1_pdf_fallback_{spec.slide_no:02d}")
    bar_colors = (P, P_MID, blend_with_white(P, 0.65))
    if bw >= bh * 1.9:
        n_c = min(3, max(2, len(bars)))
        cw = (bw - 0.18 * (n_c - 1)) / n_c
        for ci, (blbl, bval, bfrac) in enumerate(bars[:n_c]):
            cx = bx + ci * (cw + 0.18)
            _grp_rect(grp, cx, by + 0.06, cw, bh - 0.12, GRAY_BG, border_hex=BORDER_SUBTLE, border_pt=0.75, rounded=True, radius=0.05)
            _grp_rect(grp, cx + 0.16, by + 0.18, 0.28, 0.05, bar_colors[ci % 3])
            bar_y = by + bh - 0.44
            _grp_rect(grp, cx + 0.16, bar_y, cw - 0.32, 0.16, GRAY_MID, rounded=True, radius=0.35)
            _grp_rect(grp, cx + 0.16, bar_y, max(0.28, (cw - 0.32) * bfrac), 0.16, bar_colors[ci % 3], rounded=True, radius=0.35)
            add_box_text(slide, cx + 0.16, by + 0.30, cw - 0.32, 0.34, blbl, size_pt=14.0, bold=True, color_hex=INK_DARK, ea_font=ea_f, latin_font=lat_f, name=f"L3_fb_h_{ci}")
            add_box_text(slide, cx + 0.16, by + 0.66, cw - 0.32, 0.44, bval, size_pt=18.0, bold=True, color_hex=P, ea_font=ea_f, latin_font=lat_f, name=f"L3_fb_v_{ci}")
            add_box_text(slide, cx + 0.16, by + 1.14, cw - 0.32, max(0.42, bh - 1.72), ins[ci % len(ins)].body[:38], size_pt=14.0, color_hex=INK_MUTED, line_spacing=1.2, ea_font=ea_f, latin_font=lat_f, name=f"L3_fb_b_{ci}")
        return

    n_b = min(3, len(bars))
    step = bh / max(n_b, 1)
    for bi, (blbl, bval, bfrac) in enumerate(bars[:n_b]):
        ry = by + bi * step + 0.06
        rh = max(0.68, step - 0.12)
        _grp_rect(grp, bx, ry, bw, rh, GRAY_BG if bi % 2 == 0 else P_PALE, border_hex=BORDER_SUBTLE, border_pt=0.75, rounded=True, radius=0.05)
        _grp_rect(grp, bx + 0.16, ry + rh - 0.32, bw - 0.32, 0.16, GRAY_MID, rounded=True, radius=0.35)
        _grp_rect(grp, bx + 0.16, ry + rh - 0.32, max(0.28, (bw - 0.32) * bfrac), 0.16, bar_colors[bi % 3], rounded=True, radius=0.35)
        add_box_text(slide, bx + 0.16, ry + 0.08, bw * 0.60, 0.36, f"0{bi + 1} · {blbl}", size_pt=14.0, bold=True, color_hex=INK_DARK, ea_font=ea_f, latin_font=lat_f, name=f"L3_fb_h_{bi}")
        add_box_text(slide, bx + bw * 0.62, ry + 0.08, bw * 0.38 - 0.16, 0.36, bval, size_pt=14.5, bold=True, color_hex=P, align=PP_ALIGN.RIGHT, ea_font=ea_f, latin_font=lat_f, name=f"L3_fb_v_{bi}")


def _make_l1_group(slide, lx: float, ty: float, ww: float, hh: float, name: str):
    """Create a slide-aligned L1_ GroupShape so native vector diagrams register as Layer 1 visuals."""
    grp = slide.shapes.add_group_shape()
    grp.name = name
    _set_group_bounds(grp, lx, ty, max(0.2, ww), max(0.2, hh))
    return grp


def _grp_oval(grp, cx: float, cy: float, diam_x: float, diam_y: float, fill_hex: Optional[str], border_hex: Optional[str] = None, border_pt: float = 1.0, dashed: bool = False):
    shp = grp.shapes.add_shape(MSO_SHAPE.OVAL, Inches(cx - diam_x * 0.5), Inches(cy - diam_y * 0.5), Inches(diam_x), Inches(diam_y))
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
    return shp


def _grp_rect(grp, x: float, y: float, w: float, h: float, fill_hex: Optional[str], border_hex: Optional[str] = None, border_pt: float = 0.75, dashed: bool = False, rounded: bool = False, radius: float = 0.08):
    kind = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = grp.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    if rounded:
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
    return shp


def _grp_line(grp, x1: float, y1: float, x2: float, y2: float, color_hex: str, width_pt: float = 0.9, dashed: bool = False):
    conn = grp.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    conn.line.color.rgb = _rgb(color_hex)
    conn.line.width = Pt(width_pt)
    if dashed:
        ln = conn.line._get_or_add_ln()
        etree.SubElement(ln, qn("a:prstDash")).set("val", "dash")
    return conn


def _add_lead_summary_box(
    slide,
    reg: ContentRegion,
    bx: float,
    by: float,
    bw: float,
    bh: float,
    text: str,
    ea_f: str,
    lat_f: str,
    accent_hex: str,
) -> None:
    lx, ty, ww, hh = reg.x(bx), reg.y(by), reg.w(bw), reg.h(bh)
    add_rounded_box(
        slide, lx, ty, ww, hh,
        fill_hex=GRAY_BG, border_hex=BORDER_SUBTLE, border_pt=0.75, dashed=False, radius=0.04,
        name="L2_pdf_lead_box",
    )
    add_rect(slide, lx + 0.02, ty + 0.12, 0.06, max(0.24, hh - 0.24), fill_hex=accent_hex, name="L2_pdf_lead_bar")
    add_box_text(
        slide, lx + 0.24, ty + 0.05, ww - 0.40, hh - 0.10,
        text, size_pt=14.5, bold=False, color_hex=INK_DARK,
        align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.24,
        name="L3_pdf_lead_txt", ea_font=ea_f, latin_font=lat_f,
    )


# ---------------------------------------------------------------------------
# 1. pdf_summary_left2_rightfig (PDF P5: Top Lead + Left 2 Flush-Tab Cards + Right Clean Figure)
# ---------------------------------------------------------------------------

def _build_pdf_summary_left2_rightfig(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    ea_f, lat_f = _fonts(deck)
    reg = get_content_region(spec.header_variant or "nav_tabs")
    P = pal.s1
    ins = _pad_insights(spec, 3)

    lead_txt = (spec.takeaway or "").strip() or ins[2].body
    _add_lead_summary_box(slide, reg, 0.46, 1.24, 12.41, 0.76, lead_txt[:96], ea_f, lat_f, P)

    # Left 2 dashed white cards with flush top-left half-width solid P tabs + bottom editorial anchor strip
    kpis = _pad_kpis(spec, 2)
    P_PALE = blend_with_white(P, 0.90)
    b_left, b_lw, b_rx, b_rw = resolve_column_split(0.46, 12.41, spec.column_ratio, default_left_frac=0.466, gap_in=0.22)
    body_pt = resolve_body_font_pt(spec, 14.0)
    for idx, by in enumerate((2.22, 4.74)):
        lx, ty, ww, hh = reg.x(b_left), reg.y(by), reg.w(b_lw), reg.h(2.34)
        add_rounded_box(
            slide, lx, ty, ww, hh,
            fill_hex="#FFFFFF", border_hex=BORDER_SUBTLE, border_pt=0.85, radius=0.03,
            shadow=True, name=f"L2_p5_card_{idx}",
        )
        tab_w = min(2.70, ww * 0.50)
        tab_h = 0.40
        add_rect(slide, lx, ty, tab_w, tab_h, fill_hex=P, name=f"L2_p5_tab_{idx}")
        add_box_text(
            slide, lx + 0.10, ty, tab_w - 0.20, tab_h,
            ins[idx].heading[:12], size_pt=14.5, bold=True, color_hex="#FFFFFF",
            align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
            name=f"L3_p5_tab_{idx}", ea_font=ea_f, latin_font=lat_f,
        )
        strip_h = 0.42
        add_structured_card_body(
            slide, lx + 0.15, ty + tab_h + 0.10, ww - 0.30, hh - tab_h - strip_h - 0.20,
            ins[idx].body, size_pt=body_pt, color_hex=INK_DARK, accent_hex=P,
            anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.34, para_space_pt=5.0, max_points=2, max_chars=74,
            name=f"L3_p5_body_{idx}", ea_font=ea_f, latin_font=lat_f,
        )
        # Sleek bottom quantitative anchor strip eliminating dead empty bottom space
        sy = ty + hh - strip_h - 0.02
        add_rect(slide, lx + 0.02, sy, ww - 0.04, strip_h, fill_hex=GRAY_BG, name=f"L2_p5_foot_{idx}")
        add_line(slide, lx + 0.02, sy, lx + ww - 0.02, sy, color_hex=BORDER_SUBTLE, width_pt=0.6)
        hl_tag = (ins[idx].highlight or kpis[idx].label or "关键指标")[:10]
        val_w = min(1.38, ww * 0.28)
        add_box_text(
            slide, lx + 0.18, sy, ww - val_w - 0.36, strip_h,
            f"▪ 核心锚点 · {hl_tag}", size_pt=14.0, bold=False, color_hex=INK_MUTED,
            align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE,
            name=f"L3_p5_hl_{idx}", ea_font=ea_f, latin_font=lat_f,
        )
        add_rounded_box(slide, lx + ww - val_w - 0.12, sy + 0.06, val_w, strip_h - 0.12, fill_hex=P_PALE, border_hex=None, radius=0.18, name=f"L2_p5_kv_{idx}")
        add_box_text(
            slide, lx + ww - val_w - 0.12, sy + 0.04, val_w, strip_h - 0.08,
            str(kpis[idx].value)[:10], size_pt=14.0, bold=True, color_hex=P,
            align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
            name=f"L3_p5_kv_{idx}", ea_font=ea_f, latin_font=lat_f,
        )

    # Right pure-white clean architectural figure stage (solid hairline frame!)
    fx, fy, fw, fh = reg.x(b_rx), reg.y(2.22), reg.w(b_rw), reg.h(4.86)
    add_rounded_box(
        slide, fx, fy, fw, fh,
        fill_hex="#FFFFFF", border_hex=BORDER_SUBTLE, border_pt=0.85, dashed=False, radius=0.03,
        shadow=True, name="L2_p5_fig_frame",
    )
    ov_box = (
        FigureBoxIn(left=fx + 0.14, top=fy + 0.12, width=max(1.0, fw - 0.28), height=max(1.0, fh - 0.48))
        if spec.column_ratio
        else get_v5_figure_box(LayoutId.pdf_summary_left2_rightfig, spec.header_variant or "nav_tabs")
    )
    if _has_valid_figure_png(spec) and spec.figure_spec:
        figure_renderer(
            slide, spec.figure_spec, pal,
            override_box=ov_box,
            ea_font=ea_f, latin_font=lat_f,
        )
    else:
        _build_pdf_figure_fallback_pptx(slide, spec, pal, ov_box, ea_f, lat_f)
    fig_cap = (spec.figure_spec.caption if spec.figure_spec and spec.figure_spec.caption else None) or spec.figure_bottom_note or "图 1  核心机理与定量数据表征"
    add_box_text(
        slide, fx + 0.16, fy + fh - 0.32, fw - 0.32, 0.26,
        fig_cap[:42], size_pt=11.5, color_hex=INK_MUTED,
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
        name="L3_footer_p5_cap", ea_font=ea_f, latin_font=lat_f,
    )


# ---------------------------------------------------------------------------
# 2. pdf_butterfly_vs (PDF P6: Curved Overlapping Butterfly VS Wings + 6 Pale-Tab Dashed Cards)
# ---------------------------------------------------------------------------

def _build_pdf_butterfly_vs(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    ea_f, lat_f = _fonts(deck)
    reg = get_content_region(spec.header_variant or "nav_tabs")
    P = pal.s1
    P_PALE = blend_with_white(P, 0.88)
    P_RING = blend_with_white(P, 0.62)
    ins = _pad_insights(spec, 6)

    # Left 3 & Right 3 dashed white cards with pale-tint flush top tabs
    ys = (1.28, 3.24, 5.20)
    card_h = 1.78
    for col_i, bx in enumerate((0.46, 9.01)):
        for row_i, by in enumerate(ys):
            item = ins[col_i * 3 + row_i]
            lx, ty, ww, hh = reg.x(bx), reg.y(by), reg.w(3.86), reg.h(card_h)
            add_rounded_box(
                slide, lx, ty, ww, hh,
                fill_hex="#FFFFFF", border_hex=BORDER_SUBTLE, border_pt=0.85, dashed=False, radius=0.03,
                shadow=True, name=f"L2_p6_card_{col_i}_{row_i}",
            )
            tab_h = 0.38
            add_rect(slide, lx + 0.01, ty + 0.01, ww - 0.02, tab_h, fill_hex=P_PALE, name=f"L2_p6_tab_{col_i}_{row_i}")
            add_box_text(
                slide, lx + 0.14, ty + 0.01, ww - 0.28, tab_h,
                item.heading[:12], size_pt=14.5, bold=True, color_hex=P,
                align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
                name=f"L3_p6_tab_{col_i}_{row_i}", ea_font=ea_f, latin_font=lat_f,
            )
            add_structured_card_body(
                slide, lx + 0.14, ty + tab_h + 0.08, ww - 0.28, hh - tab_h - 0.16,
                item.body, size_pt=14.0, color_hex=INK_DARK, accent_hex=P,
                anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.30, para_space_pt=4.5, max_points=2, max_chars=56,
                name=f"L3_p6_body_{col_i}_{row_i}", ea_font=ea_f, latin_font=lat_f,
            )

    # Center Butterfly VS Artwork (Curved translucent overlapping lobes + sweeping arcs + L1_ core)
    cx, cy = reg.x(6.665), reg.y(4.13)
    rx_lobe = reg.w(1.18)
    ry_lobe = reg.h(1.42)
    off_x = reg.w(0.64)

    # Sweeping top & bottom arcs with endpoint dots
    add_polygon(
        slide,
        _arc_band_pts(cx, cy, reg.w(1.68), reg.h(1.88), -136.0, -44.0, thickness=0.022),
        fill_hex=P_RING, border_hex=None, name="L2_p6_arc_top",
    )
    add_polygon(
        slide,
        _arc_band_pts(cx, cy, reg.w(1.68), reg.h(1.88), 44.0, 136.0, thickness=0.022),
        fill_hex=P_RING, border_hex=None, name="L2_p6_arc_bot",
    )

    # Left & Right smooth overlapping curved butterfly wings
    add_polygon(
        slide, _ellipse_pts(cx - off_x, cy, rx_lobe, ry_lobe, steps=36),
        fill_hex="#EFF2F6", border_hex=BORDER_SUBTLE, border_pt=0.85, name="L2_p6_wing_l",
    )
    add_polygon(
        slide, _ellipse_pts(cx + off_x, cy, rx_lobe, ry_lobe, steps=36),
        fill_hex=P_PALE, border_hex=P_RING, border_pt=0.85, name="L2_p6_wing_r",
    )

    # Register native L1_ vector group for central VS emblem, horizontal ticks & arc dots
    grp = _make_l1_group(slide, reg.x(4.42), reg.y(1.80), reg.w(4.49), reg.h(4.66), "L1_pdf_butterfly_core")
    for deg in (-136.0, -44.0, 44.0, 136.0):
        a = math.radians(deg)
        dx = cx + reg.w(1.68) * math.cos(a)
        dy = cy + reg.h(1.88) * math.sin(a)
        _grp_oval(grp, dx, dy, 0.11, 0.11, P)
    # Subtle horizontal dashed ticks connecting side columns to butterfly wings
    for by in ys:
        my = reg.y(by + card_h * 0.5)
        _grp_line(grp, reg.x(4.34), my, reg.x(4.78), my, DASH_CLR, width_pt=0.9, dashed=True)
        _grp_line(grp, reg.x(8.55), my, reg.x(8.99), my, DASH_CLR, width_pt=0.9, dashed=True)
    # Crisp central white medallion with primary ring
    _grp_oval(grp, cx, cy, 0.78, 0.78, "#FFFFFF", border_hex=P, border_pt=1.8)
    _grp_oval(grp, cx, cy, 0.94, 0.94, None, border_hex=P_RING, border_pt=0.85, dashed=True)

    # Wing titles & VS text (strictly non-overlapping even at left_sidebar 83% width)
    left_side = (spec.kpis[0].label if len(spec.kpis) >= 1 and spec.kpis[0].label else "传统\n现状")[:6]
    right_side = (spec.kpis[1].label if len(spec.kpis) >= 2 and spec.kpis[1].label else "前沿\n范式")[:6]
    if "\n" not in left_side and len(left_side) >= 4:
        left_side = left_side[:2] + "\n" + left_side[2:4]
    if "\n" not in right_side and len(right_side) >= 4:
        right_side = right_side[:2] + "\n" + right_side[2:4]

    w_lbl = reg.w(1.04)
    add_box_text(
        slide, cx - reg.w(1.56), cy - 0.44, w_lbl, 0.88,
        left_side, size_pt=15.0, bold=True, color_hex=INK_DARK,
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.14,
        name="L3_p6_wing_lbl_l", ea_font=ea_f, latin_font=lat_f,
    )
    add_box_text(
        slide, cx - 0.36, cy - 0.32, 0.72, 0.64,
        "VS", size_pt=20.0, bold=True, color_hex=P,
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
        name="L3_p6_vs_badge", ea_font=ea_f, latin_font=lat_f,
    )
    add_box_text(
        slide, cx + reg.w(0.52), cy - 0.44, w_lbl, 0.88,
        right_side, size_pt=15.0, bold=True, color_hex=P,
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.14,
        name="L3_p6_wing_lbl_r", ea_font=ea_f, latin_font=lat_f,
    )


# ---------------------------------------------------------------------------
# 3. pdf_dual_header_fig_cards (PDF P7: Top Lead + Floating Dual Titles + Framed Figure/Diagram Cards)
# ---------------------------------------------------------------------------

def _build_pdf_dual_header_fig_cards(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    ea_f, lat_f = _fonts(deck)
    reg = get_content_region(spec.header_variant or "nav_tabs")
    P = pal.s1
    P_PALE = blend_with_white(P, 0.88)
    ins = _pad_insights(spec, 4)
    kpis = _pad_kpis(spec, 3)

    lead_txt = (spec.takeaway or "").strip() or "围绕核心科学假设，从基础理论机制突破与工程转化应用两个维度系统阐明本课题的学术价值。"
    _add_lead_summary_box(slide, reg, 0.46, 1.24, 12.41, 0.66, lead_txt[:94], ea_f, lat_f, P)

    col_xs = (0.46, 6.83)
    col_w = 6.04
    float_titles = (ins[0].heading[:10] or "理论意义", ins[1].heading[:10] or "实践意义")
    bar_titles = (
        f"01 · {ins[0].heading[:14]}与学术贡献",
        f"02 · {ins[1].heading[:14]}与转化路径",
    )

    for ci in range(2):
        lx, ww = reg.x(col_xs[ci]), reg.w(col_w)
        # Floating column heading (exact PDF P7 signature)
        add_box_text(
            slide, lx, reg.y(2.00), ww, reg.h(0.36),
            float_titles[ci], size_pt=16.5, bold=True, color_hex=P,
            align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
            name=f"L3_p7_ftitle_{ci}", ea_font=ea_f, latin_font=lat_f,
        )
        # Main crisp architectural white card
        cy, ch = reg.y(2.44), reg.h(4.62)
        add_rounded_box(
            slide, lx, cy, ww, ch,
            fill_hex="#FFFFFF", border_hex=BORDER_SUBTLE, border_pt=0.85, dashed=False, radius=0.03,
            shadow=True, name=f"L2_p7_card_{ci}",
        )
        bar_h = 0.44
        add_rect(slide, lx, cy, ww, bar_h, fill_hex=P, name=f"L2_p7_bar_{ci}")
        add_box_text(
            slide, lx + 0.16, cy, ww - 0.32, bar_h,
            bar_titles[ci][:22], size_pt=14.5, bold=True, color_hex="#FFFFFF",
            align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
            name=f"L3_p7_bar_{ci}", ea_font=ea_f, latin_font=lat_f,
        )
        add_structured_card_body(
            slide, lx + 0.16, cy + bar_h + 0.10, ww - 0.32, reg.h(1.16),
            ins[ci].body, size_pt=14.0, color_hex=INK_DARK, accent_hex=P,
            anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.32, para_space_pt=4.5, max_points=2, max_chars=66,
            name=f"L3_p7_prose_{ci}", ea_font=ea_f, latin_font=lat_f,
        )
        add_line(slide, lx + 0.22, reg.y(4.18), lx + ww - 0.22, reg.y(4.18), color_hex=BORDER_SUBTLE, width_pt=0.75, dashed=False)

    # Left Card Lower Visual: Embedded Scientific Figure
    fb_p7 = get_v5_figure_box(LayoutId.pdf_dual_header_fig_cards, spec.header_variant or "nav_tabs")
    if _has_valid_figure_png(spec) and spec.figure_spec:
        figure_renderer(
            slide, spec.figure_spec, pal,
            override_box=fb_p7,
            ea_font=ea_f, latin_font=lat_f,
        )
    else:
        _build_pdf_figure_fallback_pptx(slide, spec, pal, fb_p7, ea_f, lat_f)

    # Right Card Lower Visual: Native 3-Stage Translational Pathway & Quantitative Value Diagram
    rx, ry, rw, rh = reg.x(7.01), reg.y(4.32), reg.w(5.68), reg.h(2.58)
    grp = _make_l1_group(slide, rx, ry, rw, rh, "L1_pdf_dual_pathway")
    row_h = (rh - 0.28) / 3.0
    stages = [
        (ins[2].heading[:8] if len(ins) > 2 else "机理阐明", kpis[0].value, ins[2].body[:28] if len(ins) > 2 else kpis[0].label),
        (ins[3].heading[:8] if len(ins) > 3 else "体系构建", kpis[1].value, ins[3].body[:28] if len(ins) > 3 else kpis[1].label),
        ("转化示范", kpis[2].value, "形成可复制推广的标准化工艺方案"),
    ]
    for si, (st_head, st_val, st_desc) in enumerate(stages):
        sy = ry + si * (row_h + 0.14)
        _grp_rect(grp, rx, sy, rw, row_h, GRAY_BG, border_hex=BORDER_SUBTLE, border_pt=0.75, rounded=True, radius=0.08)
        _grp_rect(grp, rx, sy + 0.08, 0.07, max(0.24, row_h - 0.16), P)
        badge_w = min(1.32, rw * 0.25)
        _grp_rect(grp, rx + rw - badge_w - 0.10, sy + 0.12, badge_w, max(0.36, row_h - 0.24), P_PALE, border_hex=None, rounded=True, radius=0.20)
        add_box_text(
            slide, rx + 0.16, sy + 0.04, rw - badge_w - 0.34, row_h - 0.08,
            f"{st_head}：{st_desc[:26]}", size_pt=14.0, bold=False, color_hex=INK_DARK,
            align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.10,
            name=f"L3_p7_st_txt_{si}", ea_font=ea_f, latin_font=lat_f,
        )
        add_box_text(
            slide, rx + rw - badge_w - 0.10, sy + 0.10, badge_w, max(0.36, row_h - 0.20),
            str(st_val)[:10], size_pt=14.0, bold=True, color_hex=P,
            align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
            name=f"L3_p7_st_val_{si}", ea_font=ea_f, latin_font=lat_f,
        )


# ---------------------------------------------------------------------------
# 4. pdf_donut_3sector_right (PDF P9: Centered Headline + Left 3/4 C-Ring & 3 Wedges + Right 3 Arrow-Ribbon Cards + Bottom Bar)
# ---------------------------------------------------------------------------

def _build_pdf_donut_3sector_right(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    ea_f, lat_f = _fonts(deck)
    reg = get_content_region(spec.header_variant or "nav_tabs")
    P = pal.s1
    P_SOFT = blend_with_white(P, 0.72)
    P_MID = blend_with_white(P, 0.42)
    ins = _pad_insights(spec, 4)

    # Top centered synthesis headline (zero box around it, exact PDF P9!)
    top_hl = (spec.takeaway or "").strip() or "围绕核心科学问题，构建目标明确、层层递进的三维研究目标体系"
    add_box_text(
        slide, reg.x(0.46), reg.y(1.20), reg.w(12.41), reg.h(0.44),
        top_hl[:56], size_pt=16.5, bold=True, color_hex=P,
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
        name="L3_p9_top_hl", ea_font=ea_f, latin_font=lat_f,
    )

    # Left 3/4 pale concentric C-ring + 3 right-facing beveled wedges
    cx, cy = reg.x(2.42), reg.y(3.92)
    r_scale = min(reg.w(1.0), reg.h(1.0))
    # Outer 3/4 pale C-ring opening cleanly toward the right wedges (68 deg -> 292 deg)
    add_polygon(
        slide, _ring_sector_pts(cx, cy, 1.50 * r_scale, 1.78 * r_scale, 68.0, 292.0, steps=32),
        fill_hex="#ECEFF4", border_hex=None, name="L2_p9_cring_out",
    )
    add_polygon(
        slide, _ring_sector_pts(cx, cy, 1.04 * r_scale, 1.38 * r_scale, 76.0, 284.0, steps=28),
        fill_hex="#F5F7FA", border_hex=None, name="L2_p9_cring_in",
    )

    # 3 Right-facing beveled wedges (-56..-20, -17..+17, +20..+56)
    wedge_specs = [
        (-56.0, -20.0, P_SOFT),
        (-17.0, 17.0, P),
        (20.0, 56.0, P_MID),
    ]
    for wi, (a0, a1, w_col) in enumerate(wedge_specs):
        add_polygon(
            slide, _ring_sector_pts(cx, cy, 0.90 * r_scale, 1.72 * r_scale, a0, a1, steps=16),
            fill_hex=w_col, border_hex="#FFFFFF", border_pt=1.5, name=f"L2_p9_wedge_{wi}",
        )

    # Native L1_ Group: center white ring + dotted leaders to the 3 right cards + endpoint dots
    grp = _make_l1_group(slide, reg.x(0.54), reg.y(1.94), reg.w(4.64), reg.h(3.96), "L1_pdf_donut_core")
    _grp_oval(grp, cx, cy, 1.66 * r_scale, 1.66 * r_scale, "#FFFFFF", border_hex=P, border_pt=2.2)
    _grp_oval(grp, cx, cy, 1.44 * r_scale, 1.44 * r_scale, None, border_hex=blend_with_white(P, 0.72), border_pt=0.8, dashed=True)

    card_ys = (1.84, 3.28, 4.72)
    card_h = 1.28
    wedge_mids = (-38.0, 0.0, 38.0)
    for wi in range(3):
        ang = math.radians(wedge_mids[wi])
        wx = cx + 1.74 * r_scale * math.cos(ang)
        wy = cy + 1.74 * r_scale * math.sin(ang)
        tx = reg.x(5.10)
        ty = reg.y(card_ys[wi] + card_h * 0.5)
        mx = reg.x(4.56)
        _grp_line(grp, wx, wy, mx, ty, "#94A3B8", width_pt=0.9, dashed=True)
        _grp_line(grp, mx, ty, tx, ty, "#94A3B8", width_pt=0.9, dashed=True)
        _grp_oval(grp, tx, ty, 0.11, 0.11, P)

    add_box_text(
        slide, cx - 0.66 * r_scale, cy - 0.44 * r_scale, 1.32 * r_scale, 0.88 * r_scale,
        "总研究\n目标", size_pt=16.5, bold=True, color_hex=P,
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.12,
        name="L3_p9_donut_center", ea_font=ea_f, latin_font=lat_f,
    )

    # Right 3 stacked clean architectural cards with right-pointed arrow-ribbon headers
    for ci, by in enumerate(card_ys):
        lx, ty, ww, hh = reg.x(5.12), reg.y(by), reg.w(7.75), reg.h(card_h)
        add_rounded_box(
            slide, lx, ty, ww, hh,
            fill_hex="#FFFFFF", border_hex=BORDER_SUBTLE, border_pt=0.85, dashed=False, radius=0.03,
            shadow=True, name=f"L2_p9_rcard_{ci}",
        )
        rib_w = min(2.65, ww * 0.38)
        rib_h = 0.38
        add_polygon(slide, _arrow_ribbon_pts(lx, ty, rib_w, rib_h, tip=0.16), fill_hex=P, name=f"L2_p9_rib_{ci}")
        add_box_text(
            slide, lx + 0.12, ty, rib_w - 0.26, rib_h,
            f"目标 {ci + 1} · {ins[ci].heading[:8]}", size_pt=14.0, bold=True, color_hex="#FFFFFF",
            align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE,
            name=f"L3_p9_rib_{ci}", ea_font=ea_f, latin_font=lat_f,
        )
        add_structured_card_body(
            slide, lx + 0.22, ty + rib_h + 0.08, ww - 0.44, hh - rib_h - 0.16,
            ins[ci].body, size_pt=14.0, color_hex=INK_DARK, accent_hex=P,
            anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.30, para_space_pt=4.0, max_points=2, max_chars=66,
            name=f"L3_p9_body_{ci}", ea_font=ea_f, latin_font=lat_f,
        )

    # Bottom full-width soft gray synthesis band
    bx, by, bw, bh = reg.x(0.46), reg.y(6.20), reg.w(12.41), reg.h(0.84)
    add_rounded_box(slide, bx, by, bw, bh, fill_hex=GRAY_BG, border_hex=BORDER_SUBTLE, border_pt=0.75, radius=0.03, name="L2_p9_bot_bar")
    add_rect(slide, bx + 0.02, by + 0.10, 0.07, bh - 0.20, fill_hex=P, name="L2_p9_bot_accent")
    bot_txt = (spec.bottom_banner or {}).get("text") or ins[3].body
    add_box_text(
        slide, bx + 0.22, by + 0.06, bw - 0.38, bh - 0.12,
        f"综合目标：{bot_txt[:78]}", size_pt=14.0, bold=False, color_hex=INK_DARK,
        align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.16,
        name="L3_p9_bot_txt", ea_font=ea_f, latin_font=lat_f,
    )


# ---------------------------------------------------------------------------
# 5. pdf_banner_dualfig_bottom (PDF P10: Solid Banner + Wide Clean Figure + Bottom Gray Box w/ 2 White Cards & Chevron)
# ---------------------------------------------------------------------------

def _build_pdf_banner_dualfig_bottom(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    ea_f, lat_f = _fonts(deck)
    reg = get_content_region(spec.header_variant or "nav_tabs")
    P = pal.s1
    ins = _pad_insights(spec, 3)

    # Top full-width solid primary banner
    bx, by, bw, bh = reg.x(0.46), reg.y(1.24), reg.w(12.41), reg.h(0.56)
    add_rounded_box(slide, bx, by, bw, bh, fill_hex=P, border_hex=None, radius=0.04, name="L2_p10_banner")
    banner_txt = (spec.takeaway or "").strip() or ins[0].heading
    add_box_text(
        slide, bx + 0.20, by, bw - 0.40, bh,
        banner_txt[:54], size_pt=15.5, bold=True, color_hex="#FFFFFF",
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
        name="L3_p10_banner", ea_font=ea_f, latin_font=lat_f,
    )

    # Middle wide pure-white crisp figure stage
    fx, fy, fw, fh = reg.x(0.46), reg.y(1.94), reg.w(12.41), reg.h(3.20)
    add_rounded_box(
        slide, fx, fy, fw, fh,
        fill_hex="#FFFFFF", border_hex=BORDER_SUBTLE, border_pt=0.85, dashed=False, radius=0.03,
        shadow=True, name="L2_p10_fig_stage",
    )
    fb_p10 = get_v5_figure_box(LayoutId.pdf_banner_dualfig_bottom, spec.header_variant or "nav_tabs")
    if _has_valid_figure_png(spec) and spec.figure_spec:
        figure_renderer(
            slide, spec.figure_spec, pal,
            override_box=fb_p10,
            ea_font=ea_f, latin_font=lat_f,
        )
    else:
        _build_pdf_figure_fallback_pptx(slide, spec, pal, fb_p10, ea_f, lat_f)

    # Bottom neutral architectural box containing 2 white cards linked by a central solid P chevron
    gx, gy, gw, gh = reg.x(0.46), reg.y(5.28), reg.w(12.41), reg.h(1.78)
    add_rounded_box(
        slide, gx, gy, gw, gh,
        fill_hex=GRAY_BG, border_hex=BORDER_SUBTLE, border_pt=0.75, dashed=False, radius=0.03,
        name="L2_p10_bot_frame",
    )
    for ci, cx_b in enumerate((0.64, 7.05)):
        cx, cy, cw, ch = reg.x(cx_b), reg.y(5.44), reg.w(5.64), reg.h(1.46)
        add_rounded_box(
            slide, cx, cy, cw, ch,
            fill_hex="#FFFFFF", border_hex=BORDER_SUBTLE, border_pt=0.75, radius=0.04,
            name=f"L2_p10_card_{ci}",
        )
        add_rect(slide, cx + 0.02, cy + 0.12, 0.06, ch - 0.24, fill_hex=P, name=f"L2_p10_bar_{ci}")
        add_box_text(
            slide, cx + 0.22, cy + 0.08, cw - 0.36, 0.34,
            f"0{ci + 1} · {ins[ci].heading[:14]}", size_pt=14.5, bold=True, color_hex=P,
            align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE,
            name=f"L3_p10_ch_{ci}", ea_font=ea_f, latin_font=lat_f,
        )
        add_structured_card_body(
            slide, cx + 0.22, cy + 0.44, cw - 0.40, ch - 0.52,
            ins[ci].body, size_pt=14.0, color_hex=INK_DARK, accent_hex=P,
            anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.28, para_space_pt=4.0, max_points=2, max_chars=58,
            name=f"L3_p10_cb_{ci}", ea_font=ea_f, latin_font=lat_f,
        )

    add_line(
        slide, reg.x(6.665), reg.y(5.68), reg.x(6.665), reg.y(6.66),
        color_hex=BORDER_SUBTLE, width_pt=0.75, dashed=False,
    )


# ---------------------------------------------------------------------------
# 6. pdf_center_fig_dual_wings (PDF P13: Symmetrical Dashed Wings w/ Dual Soft Blocks + Tall Center Figure Frame)
# ---------------------------------------------------------------------------

def _build_pdf_center_fig_dual_wings(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    ea_f, lat_f = _fonts(deck)
    reg = get_content_region(spec.header_variant or "nav_tabs")
    P = pal.s1
    ins = _pad_insights(spec, 4)

    wing_titles = ("理论基础与机制推演", "实验验证与量化支撑")
    for wi, bx in enumerate((0.46, 9.05)):
        lx, ty, ww, hh = reg.x(bx), reg.y(1.28), reg.w(3.82), reg.h(5.76)
        add_rounded_box(
            slide, lx, ty, ww, hh,
            fill_hex="#FFFFFF", border_hex=BORDER_SUBTLE, border_pt=0.85, dashed=False, radius=0.03,
            shadow=True, name=f"L2_p13_wing_{wi}",
        )
        # Centered top solid capsule pill
        pill_w = min(2.75, ww - 0.36)
        pill_x = lx + (ww - pill_w) * 0.5
        pill_y = ty + 0.14
        pill_h = 0.42
        add_rounded_box(slide, pill_x, pill_y, pill_w, pill_h, fill_hex=P, border_hex=None, radius=0.22, name=f"L2_p13_pill_{wi}")
        add_box_text(
            slide, pill_x + 0.08, pill_y, pill_w - 0.16, pill_h,
            wing_titles[wi], size_pt=14.5, bold=True, color_hex="#FFFFFF",
            align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
            name=f"L3_p13_pill_{wi}", ea_font=ea_f, latin_font=lat_f,
        )
        # 2 stacked soft-gray content blocks inside each wing
        for bi, sub_by in enumerate((2.00, 4.52)):
            item = ins[wi * 2 + bi]
            sx, sy, sw, sh = lx + 0.16, reg.y(sub_by), ww - 0.32, reg.h(2.34)
            add_rounded_box(
                slide, sx, sy, sw, sh,
                fill_hex=GRAY_BG, border_hex=BORDER_SUBTLE, border_pt=0.6, radius=0.04,
                name=f"L2_p13_blk_{wi}_{bi}",
            )
            add_line(slide, sx + 0.18, sy + 0.48, sx + sw - 0.18, sy + 0.48, color_hex=BORDER_SUBTLE, width_pt=0.6)
            add_box_text(
                slide, sx + 0.18, sy + 0.10, sw - 0.36, 0.36,
                item.heading[:14], size_pt=14.5, bold=True, color_hex=P,
                align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE,
                name=f"L3_p13_bh_{wi}_{bi}", ea_font=ea_f, latin_font=lat_f,
            )
            add_structured_card_body(
                slide, sx + 0.14, sy + 0.56, sw - 0.28, sh - 0.66,
                item.body, size_pt=14.0, color_hex=INK_DARK, accent_hex=P,
                anchor=MSO_ANCHOR.TOP, line_spacing=1.38, para_space_pt=5.0, max_points=2, max_chars=58,
                name=f"L3_p13_bb_{wi}_{bi}", ea_font=ea_f, latin_font=lat_f,
            )

    # Center tall neutral frame + clean white figure card
    cx, cy, cw, ch = reg.x(4.48), reg.y(1.28), reg.w(4.37), reg.h(5.76)
    add_rounded_box(slide, cx, cy, cw, ch, fill_hex=GRAY_BG, border_hex=BORDER_SUBTLE, border_pt=0.75, radius=0.04, name="L2_p13_center_bg")
    fig_title = "理论与实验验证图谱"
    add_box_text(
        slide, cx + 0.14, cy + 0.10, cw - 0.28, 0.38,
        fig_title, size_pt=15.0, bold=True, color_hex=P,
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
        name="L3_p13_ctitle", ea_font=ea_f, latin_font=lat_f,
    )
    add_rounded_box(
        slide, reg.x(4.60), reg.y(1.84), reg.w(4.13), reg.h(5.06),
        fill_hex="#FFFFFF", border_hex=BORDER_SUBTLE, border_pt=0.75, dashed=False, radius=0.03,
        name="L2_p13_fig_inner",
    )
    fb_p13 = get_v5_figure_box(LayoutId.pdf_center_fig_dual_wings, spec.header_variant or "nav_tabs")
    if _has_valid_figure_png(spec) and spec.figure_spec:
        figure_renderer(
            slide, spec.figure_spec, pal,
            override_box=fb_p13,
            ea_font=ea_f, latin_font=lat_f,
        )
    else:
        _build_pdf_figure_fallback_pptx(slide, spec, pal, fb_p13, ea_f, lat_f)


# ---------------------------------------------------------------------------
# 7. pdf_radial_4corner_ring (PDF P14: Thick Hollow Center Ring + 4 Circular Diagonal Nodes + Bent Dotted Leaders + 4 Borderless Gray Cards)
# ---------------------------------------------------------------------------

def _build_pdf_radial_4corner_ring(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    ea_f, lat_f = _fonts(deck)
    reg = get_content_region(spec.header_variant or "nav_tabs")
    P = pal.s1
    P_RING = blend_with_white(P, 0.65)
    ins = _pad_insights(spec, 4)

    cx, cy = reg.x(6.665), reg.y(4.16)
    r_sc = min(reg.w(1.0), reg.h(1.0))

    # 4 corner layouts: draw cards FIRST so leader endpoint dots sit crisply ON TOP of card edge!
    corners = [
        (0.46, 1.32, -1.42, -1.22, True),
        (8.81, 1.32, 1.42, -1.22, False),
        (0.46, 4.40, -1.42, 1.22, True),
        (8.81, 4.40, 1.42, 1.22, False),
    ]
    for ci, (cbx, cby, _ndx, _ndy, is_left) in enumerate(corners):
        lx, ty, ww = reg.x(cbx), reg.y(cby), reg.w(4.06)
        align_t = PP_ALIGN.LEFT if is_left else PP_ALIGN.RIGHT
        add_box_text(
            slide, lx, ty, ww, reg.h(0.38),
            ins[ci].heading[:14], size_pt=15.5, bold=True, color_hex=P,
            align=align_t, anchor=MSO_ANCHOR.MIDDLE,
            name=f"L3_p14_ch_{ci}", ea_font=ea_f, latin_font=lat_f,
        )
        bar_x = lx if is_left else (lx + ww - 0.84)
        add_rect(slide, bar_x, ty + reg.h(0.39), 0.84, 0.04, fill_hex=P_RING, name=f"L2_p14_rule_{ci}")

        card_y = reg.y(cby + 0.46)
        card_h = reg.h(2.10)
        add_rounded_box(
            slide, lx, card_y, ww, card_h,
            fill_hex=GRAY_BG, border_hex=BORDER_SUBTLE, border_pt=0.6, radius=0.03,
            name=f"L2_p14_card_{ci}",
        )
        foot_h = 0.40
        add_structured_card_body(
            slide, lx + 0.14, card_y + 0.10, ww - 0.28, card_h - foot_h - 0.20,
            ins[ci].body, size_pt=14.0, color_hex=INK_DARK, accent_hex=P,
            anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.30, para_space_pt=4.5, max_points=2, max_chars=58,
            name=f"L3_p14_cb_{ci}", ea_font=ea_f, latin_font=lat_f,
        )
        fy_line = card_y + card_h - foot_h - 0.04
        add_line(slide, lx + 0.16, fy_line, lx + ww - 0.16, fy_line, color_hex=BORDER_SUBTLE, width_pt=0.6)
        hl_c = (ins[ci].highlight or f"关键阶段 0{ci + 1}")[:10]
        add_box_text(
            slide, lx + 0.16, fy_line + 0.02, ww - 0.32, foot_h - 0.02,
            f"▪ 核心锚点 · {hl_c}", size_pt=14.0, bold=True, color_hex=P,
            align=PP_ALIGN.LEFT if is_left else PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE,
            name=f"L3_p14_hl_{ci}", ea_font=ea_f, latin_font=lat_f,
        )

    # Native L1_ Group: thick hollow ring + dashed orbit + 4 diagonal circular nodes + bent dotted leader lines
    grp = _make_l1_group(slide, reg.x(4.42), reg.y(1.80), reg.w(4.49), reg.h(4.72), "L1_pdf_radial_ring")
    _grp_oval(grp, cx, cy, 2.96 * r_sc, 2.96 * r_sc, None, border_hex=DASH_CLR, border_pt=0.9, dashed=True)
    _grp_oval(grp, cx, cy, 2.26 * r_sc, 2.26 * r_sc, P)
    _grp_oval(grp, cx, cy, 1.54 * r_sc, 1.54 * r_sc, "#FFFFFF")

    node_d = 0.62 * r_sc
    for ci, (cbx, cby, ndx, ndy, is_left) in enumerate(corners):
        nx = cx + reg.w(ndx)
        ny = cy + reg.h(ndy)
        edge_x = reg.x(cbx + 4.06) if is_left else reg.x(cbx)
        spoke_ang = math.atan2(ny - cy, nx - cx)
        sx0 = cx + 1.14 * r_sc * math.cos(spoke_ang)
        sy0 = cy + 1.14 * r_sc * math.sin(spoke_ang)
        _grp_line(grp, sx0, sy0, nx, ny, "#94A3B8", width_pt=0.95, dashed=True)
        _grp_line(grp, nx, ny, edge_x, ny, "#94A3B8", width_pt=0.95, dashed=True)
        _grp_oval(grp, edge_x, ny, 0.11, 0.11, P)
        _grp_oval(grp, nx, ny, node_d, node_d, "#ECEFF4", border_hex=P, border_pt=1.5)
        add_box_text(
            slide, nx - node_d * 0.5, ny - node_d * 0.5, node_d, node_d,
            f"0{ci + 1}", size_pt=15.0, bold=True, color_hex=P,
            align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
            name=f"L3_p14_node_{ci}", ea_font=ea_f, latin_font=lat_f,
        )

    add_box_text(
        slide, cx - 0.68 * r_sc, cy - 0.46 * r_sc, 1.36 * r_sc, 0.92 * r_sc,
        "研究\n思路", size_pt=19.0, bold=True, color_hex=P,
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.10,
        name="L3_p14_center", ea_font=ea_f, latin_font=lat_f,
    )


# ---------------------------------------------------------------------------
# 8. pdf_tri_column_fig_cards (PDF P19: 3 Equal Dashed Columns w/ Flush Solid Headers + Tiny Chevrons + Rich Lower Visuals)
# ---------------------------------------------------------------------------

def _build_pdf_tri_column_fig_cards(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    ea_f, lat_f = _fonts(deck)
    reg = get_content_region(spec.header_variant or "nav_tabs")
    P = pal.s1
    P_PALE = blend_with_white(P, 0.88)
    P_MID = blend_with_white(P, 0.45)
    ins = _pad_insights(spec, 4)
    kpis = _pad_kpis(spec, 3)

    col_xs = (0.46, 4.71, 8.96)
    col_w = 3.91
    bar_h = 0.48
    default_cols = ("技术创新", "理论创新", "应用示范")

    for ci, bx in enumerate(col_xs):
        lx, ty, ww, hh = reg.x(bx), reg.y(1.28), reg.w(col_w), reg.h(5.78)
        add_rounded_box(
            slide, lx, ty, ww, hh,
            fill_hex="#FFFFFF", border_hex=BORDER_SUBTLE, border_pt=0.85, dashed=False, radius=0.03,
            shadow=True, name=f"L2_p19_col_{ci}",
        )
        add_rect(slide, lx, ty, ww, bar_h, fill_hex=P, name=f"L2_p19_bar_{ci}")
        col_title = ins[ci].heading[:10] or default_cols[ci]
        add_box_text(
            slide, lx + 0.12, ty, ww - 0.24, bar_h,
            col_title, size_pt=15.0, bold=True, color_hex="#FFFFFF",
            align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
            name=f"L3_p19_bar_{ci}", ea_font=ea_f, latin_font=lat_f,
        )
        # Upper structured editorial points
        add_structured_card_body(
            slide, lx + 0.14, ty + bar_h + 0.12, ww - 0.28, reg.h(1.90),
            ins[ci].body, size_pt=14.0, color_hex=INK_DARK, accent_hex=P,
            anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.34, para_space_pt=5.0, max_points=2, max_chars=58,
            name=f"L3_p19_prose_{ci}", ea_font=ea_f, latin_font=lat_f,
        )
        add_line(slide, lx + 0.20, reg.y(3.94), lx + ww - 0.20, reg.y(3.94), color_hex=BORDER_SUBTLE, width_pt=0.75, dashed=False)

    # Col 1 Lower Visual: Embedded FigureSpec
    fb_p19 = get_v5_figure_box(LayoutId.pdf_tri_column_fig_cards, spec.header_variant or "nav_tabs")
    if _has_valid_figure_png(spec) and spec.figure_spec:
        figure_renderer(
            slide, spec.figure_spec, pal,
            override_box=fb_p19,
            ea_font=ea_f, latin_font=lat_f,
        )
    else:
        _build_pdf_figure_fallback_pptx(slide, spec, pal, fb_p19, ea_f, lat_f)

    # Col 2 Lower Visual: Crisp Native Horizontal Metric Comparison Bars
    c2x, c2y, c2w, c2h = reg.x(4.85), reg.y(4.10), reg.w(3.63), reg.h(2.78)
    grp2 = _make_l1_group(slide, c2x, c2y, c2w, c2h, "L1_pdf_tri_metrics")
    bars = extract_visual_metric_bars(spec, max_bars=3)
    if len(bars) < 3:
        bars = [
            (kpis[0].label[:8], str(kpis[0].value)[:9], 0.92),
            (kpis[1].label[:8], str(kpis[1].value)[:9], 0.78),
            (kpis[2].label[:8], str(kpis[2].value)[:9], 0.64),
        ]
    bar_colors = (P, P_MID, blend_with_white(P, 0.65))
    step_b = c2h / 3.0
    for bi, (blbl, bval, bfrac) in enumerate(bars[:3]):
        by_row = c2y + bi * step_b + 0.06
        add_box_text(
            slide, c2x, by_row, c2w * 0.62, 0.34,
            blbl, size_pt=14.0, bold=False, color_hex=INK_DARK,
            align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE,
            name=f"L3_p19_blbl_{bi}", ea_font=ea_f, latin_font=lat_f,
        )
        add_box_text(
            slide, c2x + c2w * 0.62, by_row, c2w * 0.38, 0.34,
            bval, size_pt=14.0, bold=True, color_hex=P,
            align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE,
            name=f"L3_p19_bval_{bi}", ea_font=ea_f, latin_font=lat_f,
        )
        _grp_rect(grp2, c2x, by_row + 0.40, c2w, 0.22, GRAY_MID, rounded=True, radius=0.40)
        _grp_rect(grp2, c2x, by_row + 0.40, max(0.32, c2w * bfrac), 0.22, bar_colors[bi], rounded=True, radius=0.40)

    # Col 3 Lower Visual: 3-Step Translational Cascade Mini-Diagram
    c3x, c3y, c3w, c3h = reg.x(9.10), reg.y(4.10), reg.w(3.63), reg.h(2.78)
    _fallback_steps = ("需求与目标确认", "方案实施与验证", "复盘与持续优化")
    step_labels = tuple(
        (f"{si + 1:02d}", (spec.insights[si].heading[:12] if si < len(spec.insights) and spec.insights[si].heading else _fallback_steps[si]))
        for si in range(3)
    )
    box_h = 0.68
    gap_v = (c3h - 3 * box_h) / 2.0
    for si, (snum, stxt) in enumerate(step_labels):
        sy = c3y + si * (box_h + gap_v)
        add_rounded_box(
            slide, c3x, sy, c3w, box_h,
            fill_hex=GRAY_BG if si < 2 else P_PALE,
            border_hex=BORDER_SUBTLE if si < 2 else blend_with_white(P, 0.55),
            border_pt=0.75, radius=0.08, name=f"L2_p19_sbox_{si}",
        )
        add_box_text(
            slide, c3x + 0.12, sy, c3w - 0.24, box_h,
            f"{snum} · {stxt}", size_pt=14.0, bold=(si == 2), color_hex=P if si == 2 else INK_DARK,
            align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE,
            name=f"L3_p19_stxt_{si}", ea_font=ea_f, latin_font=lat_f,
        )
        if si < 2:
            add_line(
                slide, c3x + c3w * 0.5, sy + box_h + 0.04, c3x + c3w * 0.5, sy + box_h + gap_v - 0.04,
                color_hex=P, width_pt=0.9, dashed=False,
            )


# ---------------------------------------------------------------------------
# 9. pdf_gantt_5yr_matrix (PDF P21: Left Row Labels + 5 Rounded-Top Solid Year Headers + Crisp Dotted 4x5 Matrix)
# ---------------------------------------------------------------------------

def _build_pdf_gantt_5yr_matrix(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    ea_f, lat_f = _fonts(deck)
    reg = get_content_region(spec.header_variant or "nav_tabs")
    P = pal.s1
    P_PALE = blend_with_white(P, 0.88)
    P_BDR = blend_with_white(P, 0.58)
    ins = _pad_insights(spec, 4)

    years = ["2026年", "2027年", "2028年", "2029年", "2030年"]
    row_labels = ["实验模块一", "实验模块二", "实验模块三", "实验模块四"]
    tasks = [
        f"{ins[0].heading[:10]}：{ins[0].body[:22]}",
        f"{ins[1].heading[:10]}：{ins[1].body[:22]}",
        f"{ins[2].heading[:10]}：{ins[2].body[:22]}",
        f"{ins[3].heading[:10]}：{ins[3].body[:22]}",
    ]
    if spec.table_data and spec.table_data.headers and len(spec.table_data.headers) >= 6:
        years = [str(h)[:8] for h in spec.table_data.headers[1:6]]
    if spec.table_data and spec.table_data.rows and len(spec.table_data.rows) >= 4:
        for ri in range(4):
            r = spec.table_data.rows[ri]
            if len(r) >= 1 and str(r[0]).strip():
                row_labels[ri] = str(r[0]).strip()[:8]
            non_empty = [str(c).strip() for c in r[1:] if str(c).strip() and str(c).strip() not in ("-", "—", "·")]
            if non_empty:
                tasks[ri] = non_empty[0][:34]

    # Top-left corner label
    add_rounded_box(
        slide, reg.x(0.46), reg.y(1.28), reg.w(1.74), reg.h(0.52),
        fill_hex=GRAY_BG, border_hex=BORDER_SUBTLE, border_pt=0.75, radius=0.06,
        name="L2_p21_corner",
    )
    add_box_text(
        slide, reg.x(0.46), reg.y(1.28), reg.w(1.74), reg.h(0.52),
        "研究模块", size_pt=14.5, bold=True, color_hex=P,
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
        name="L3_p21_corner", ea_font=ea_f, latin_font=lat_f,
    )

    # Native L1_ Group holding the 5 rounded-top year headers + crisp 4x5 dotted matrix grid
    grp = _make_l1_group(slide, reg.x(2.28), reg.y(1.26), reg.w(10.60), reg.h(5.78), "L1_pdf_gantt_grid")
    col_step = 2.12
    col_w = 2.04
    row_step = 1.28
    row_h = 1.16

    for ci in range(5):
        cx = reg.x(2.30 + ci * col_step)
        cy = reg.y(1.28)
        cw = reg.w(col_w)
        ch = reg.h(0.52)
        _grp_rect(grp, cx, cy, cw, ch, P, rounded=True, radius=0.14)
        _grp_rect(grp, cx, cy + ch * 0.55, cw, ch * 0.45, P, rounded=False)
        add_box_text(
            slide, cx, cy, cw, ch,
            years[ci], size_pt=15.0, bold=True, color_hex="#FFFFFF",
            align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
            name=f"L3_p21_yr_{ci}", ea_font=ea_f, latin_font=lat_f,
        )

    for ri in range(4):
        ry = reg.y(1.94 + ri * row_step)
        rh = reg.h(row_h)
        # Left row header cell
        lx, lw = reg.x(0.46), reg.w(1.74)
        add_rounded_box(
            slide, lx, ry, lw, rh,
            fill_hex=GRAY_BG, border_hex=BORDER_SUBTLE, border_pt=0.75, radius=0.04,
            name=f"L2_p21_rlbl_{ri}",
        )
        add_rect(slide, lx, ry + 0.14, 0.06, rh - 0.28, fill_hex=P, name=f"L2_p21_rbar_{ri}")
        add_box_text(
            slide, lx + 0.10, ry, lw - 0.16, rh,
            row_labels[ri], size_pt=14.5, bold=True, color_hex=P,
            align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
            name=f"L3_p21_rlbl_{ri}", ea_font=ea_f, latin_font=lat_f,
        )

        # Dotted grid cells across the 5 year columns
        for ci in range(5):
            cx = reg.x(2.30 + ci * col_step)
            cw = reg.w(col_w)
            _grp_rect(grp, cx, ry, cw, rh, "#FFFFFF", border_hex=DASH_CLR, border_pt=0.75, dashed=True, rounded=False)

        # Staggered diagonal 2-column milestone block (exact PDF P21 visual rhythm!)
        span_x = reg.x(2.34 + ri * col_step)
        span_w = reg.w(col_step + col_w - 0.08)
        is_last = (ri == 3)
        _grp_rect(
            grp, span_x, ry + 0.10, span_w, rh - 0.20,
            fill_hex=P if is_last else P_PALE,
            border_hex=None if is_last else P_BDR,
            border_pt=0.85, rounded=True, radius=0.06,
        )
        if not is_last:
            _grp_rect(grp, span_x, ry + 0.10, 0.08, rh - 0.20, P)
        add_box_text(
            slide, span_x + 0.18, ry + 0.14, span_w - 0.30, rh - 0.28,
            tasks[ri], size_pt=14.0, bold=is_last, color_hex="#FFFFFF" if is_last else INK_DARK,
            align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.18,
            name=f"L3_p21_task_{ri}", ea_font=ea_f, latin_font=lat_f,
        )


# ---------------------------------------------------------------------------
# 10. pdf_ascending_4step_timeline (PDF P22: 4 Staggered Ascending Cards + Solid 4th Card + Bottom Gradient Arrow Timeline)
# ---------------------------------------------------------------------------

def _build_pdf_ascending_4step_timeline(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    ea_f, lat_f = _fonts(deck)
    reg = get_content_region(spec.header_variant or "nav_tabs")
    P = pal.s1
    ins = _pad_insights(spec, 4)
    kpis = _pad_kpis(spec, 4)

    seg_colors = (
        blend_with_white(P, 0.72),
        blend_with_white(P, 0.48),
        blend_with_white(P, 0.24),
        P,
    )
    dates = [
        (kpis[i].value if i < len(kpis) and len(str(kpis[i].value)) <= 10 else f"阶段 0{i + 1}")
        for i in range(4)
    ]
    # Use clean academic stage / year markers if KPIs look like percentages/ratios
    if any(ch in str(dates[0]) for ch in ("%", "x", "<", ">")):
        dates = [
            (spec.kpis[i].value if i < len(spec.kpis or []) and spec.kpis[i].value else f"阶段 0{i + 1}")
            for i in range(4)
        ]

    # Bottom 4-segment gradient chevron/arrow ribbon bar
    bar_y = reg.y(5.92)
    bar_h = reg.h(0.48)
    seg_w = reg.w(12.41) / 4.0
    for si in range(4):
        sx = reg.x(0.46) + si * seg_w
        pts = _timeline_seg_pts(
            sx - (0.04 if si > 0 else 0.0),
            bar_y,
            seg_w + (0.04 if si > 0 else 0.0),
            bar_h,
            notch_left=(si > 0),
            tip_right=True,
            depth=0.18,
        )
        add_polygon(slide, pts, fill_hex=seg_colors[si], border_hex="#FFFFFF", border_pt=1.2, name=f"L2_p22_seg_{si}")

    # Native L1_ Group holding milestone dots + vertical dashed connector stems
    grp = _make_l1_group(slide, reg.x(0.46), reg.y(4.00), reg.w(12.41), reg.h(2.50), "L1_pdf_timeline_axis")
    card_tops = (2.76, 2.28, 1.80, 1.32)
    card_hs = (2.36, 2.52, 2.68, 2.84)
    card_w_b = 2.88
    step_x_b = 3.176

    for ci in range(4):
        lx = reg.x(0.46 + ci * step_x_b)
        ww = reg.w(card_w_b)
        ty = reg.y(card_tops[ci])
        hh = reg.h(card_hs[ci])
        cx_c = lx + ww * 0.5
        is_final = (ci == 3)

        # Vertical dashed stem from card bottom down to timeline axis node
        _grp_line(grp, cx_c, ty + hh + 0.04, cx_c, bar_y + bar_h * 0.5, P if is_final else "#94A3B8", width_pt=1.0, dashed=True)
        _grp_oval(grp, cx_c, bar_y + bar_h * 0.5, 0.26, 0.26, "#FFFFFF", border_hex=P, border_pt=2.0)
        _grp_oval(grp, cx_c, bar_y + bar_h * 0.5, 0.12, 0.12, P)

        # Ascending card (Cards 1-3 crisp elevated stone; Card 4 bold solid P capstone!)
        shp = add_rounded_box(
            slide, lx, ty, ww, hh,
            fill_hex=P if is_final else GRAY_BG,
            border_hex=None if is_final else BORDER_SUBTLE,
            border_pt=0.0 if is_final else 0.85,
            dashed=False,
            radius=0.04,
            shadow=is_final,
            name=f"L2_p22_card_{ci}",
        )
        if is_final:
            apply_soft_card_shadow(shp, blur_pt=6.0, dist_pt=2.5, alpha_pct=18)

        add_box_text(
            slide, lx + 0.18, ty + 0.14, ww - 0.36, 0.40,
            f"0{ci + 1} · {ins[ci].heading[:6]}", size_pt=14.5, bold=True,
            color_hex="#FFFFFF" if is_final else P,
            align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE,
            name=f"L3_p22_ch_{ci}", ea_font=ea_f, latin_font=lat_f,
        )
        add_line(
            slide, lx + 0.18, ty + 0.62, lx + ww - 0.18, ty + 0.62,
            color_hex=blend_with_white(P, 0.50) if is_final else BORDER_SUBTLE,
            width_pt=0.8,
        )
        add_structured_card_body(
            slide, lx + 0.13, ty + 0.72, ww - 0.26, hh - 0.86,
            ins[ci].body, size_pt=14.0, color_hex=INK_DARK, accent_hex=P, on_dark=is_final,
            anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.32, para_space_pt=5.0, max_points=2, max_chars=52,
            name=f"L3_p22_cb_{ci}", ea_font=ea_f, latin_font=lat_f,
        )
        add_box_text(
            slide, lx, reg.y(6.54), ww, reg.h(0.44),
            dates[ci], size_pt=15.0, bold=True, color_hex=P,
            align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
            name=f"L3_p22_dt_{ci}", ea_font=ea_f, latin_font=lat_f,
        )


# ---------------------------------------------------------------------------
# 11. pdf_left_hero_fig_right_3stack (PDF P27: Left Clean Framed Hero Figure + Right 3 Dashed Cards w/ Downward Chevrons)
# ---------------------------------------------------------------------------

def _build_pdf_left_hero_fig_right_3stack(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    ea_f, lat_f = _fonts(deck)
    reg = get_content_region(spec.header_variant or "nav_tabs")
    P = pal.s1
    P_PALE = blend_with_white(P, 0.88)
    ins = _pad_insights(spec, 3)

    # Left large pure-white crisp architectural hero figure frame
    b_left, b_lw, b_rx, b_rw = resolve_column_split(0.46, 12.41, spec.column_ratio, default_left_frac=0.517, gap_in=0.30)
    body_pt = resolve_body_font_pt(spec, 14.0)
    fx, fy, fw, fh = reg.x(b_left), reg.y(1.26), reg.w(b_lw), reg.h(5.78)
    add_rounded_box(
        slide, fx, fy, fw, fh,
        fill_hex="#FFFFFF", border_hex=BORDER_SUBTLE, border_pt=0.85, dashed=False, radius=0.03,
        shadow=True, name="L2_p27_fig_frame",
    )
    ov_box = (
        FigureBoxIn(left=fx + 0.14, top=fy + 0.14, width=max(1.0, fw - 0.28), height=max(1.0, fh - 0.54))
        if spec.column_ratio
        else get_v5_figure_box(LayoutId.pdf_left_hero_fig_right_3stack, spec.header_variant or "nav_tabs")
    )
    if _has_valid_figure_png(spec) and spec.figure_spec:
        figure_renderer(
            slide, spec.figure_spec, pal,
            override_box=ov_box,
            ea_font=ea_f, latin_font=lat_f,
        )
    else:
        _build_pdf_figure_fallback_pptx(slide, spec, pal, ov_box, ea_f, lat_f)
    fig_cap = (spec.figure_spec.caption if spec.figure_spec and spec.figure_spec.caption else None) or spec.figure_bottom_note or "图  核心实验表征与统计显著性对比"
    add_box_text(
        slide, fx + 0.16, fy + fh - 0.34, fw - 0.32, 0.28,
        fig_cap[:40], size_pt=11.5, color_hex=INK_MUTED,
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
        name="L3_footer_p27_cap", ea_font=ea_f, latin_font=lat_f,
    )

    # Right 3 stacked clean architectural cards separated by crisp downward P chevrons
    ys = (1.26, 3.30, 5.34)
    ch_b = 1.70
    for ci, by in enumerate(ys):
        lx, ty, ww, hh = reg.x(b_rx), reg.y(by), reg.w(b_rw), reg.h(ch_b)
        add_rounded_box(
            slide, lx, ty, ww, hh,
            fill_hex="#FFFFFF" if ci % 2 == 0 else "#FAFBFD",
            border_hex=BORDER_SUBTLE, border_pt=0.85, radius=0.03,
            shadow=True, name=f"L2_p27_card_{ci}",
        )
        add_rect(slide, lx + 0.02, ty + 0.12, 0.06, hh - 0.24, fill_hex=P, name=f"L2_p27_bar_{ci}")
        add_rounded_box(slide, lx + 0.18, ty + 0.14, 0.48, 0.34, fill_hex=P_PALE, border_hex=None, radius=0.20, name=f"L2_p27_num_{ci}")
        add_box_text(
            slide, lx + 0.18, ty + 0.14, 0.48, 0.34,
            f"0{ci + 1}", size_pt=14.0, bold=True, color_hex=P,
            align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
            name=f"L3_p27_num_{ci}", ea_font=ea_f, latin_font=lat_f,
        )
        add_box_text(
            slide, lx + 0.76, ty + 0.12, ww - 0.92, 0.38,
            ins[ci].heading[:16], size_pt=15.0, bold=True, color_hex=P,
            align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE,
            name=f"L3_p27_ch_{ci}", ea_font=ea_f, latin_font=lat_f,
        )
        add_structured_card_body(
            slide, lx + 0.16, ty + 0.58, ww - 0.30, hh - 0.70,
            ins[ci].body, size_pt=body_pt, color_hex=INK_DARK, accent_hex=P,
            anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.32, para_space_pt=4.5, max_points=2, max_chars=62,
            name=f"L3_p27_cb_{ci}", ea_font=ea_f, latin_font=lat_f,
        )
        if ci < 2:
            gap_top = reg.y(by + ch_b + 0.06)
            gap_bot = reg.y(by + ch_b + 0.28)
            add_line(slide, lx + ww * 0.5, gap_top, lx + ww * 0.5, gap_bot, color_hex=P, width_pt=0.9, dashed=False)


PDF_LAYOUT_DISPATCH: Dict[LayoutId, Callable] = {
    LayoutId.pdf_summary_left2_rightfig: _build_pdf_summary_left2_rightfig,
    LayoutId.pdf_butterfly_vs: _build_pdf_butterfly_vs,
    LayoutId.pdf_dual_header_fig_cards: _build_pdf_dual_header_fig_cards,
    LayoutId.pdf_donut_3sector_right: _build_pdf_donut_3sector_right,
    LayoutId.pdf_banner_dualfig_bottom: _build_pdf_banner_dualfig_bottom,
    LayoutId.pdf_center_fig_dual_wings: _build_pdf_center_fig_dual_wings,
    LayoutId.pdf_radial_4corner_ring: _build_pdf_radial_4corner_ring,
    LayoutId.pdf_tri_column_fig_cards: _build_pdf_tri_column_fig_cards,
    LayoutId.pdf_gantt_5yr_matrix: _build_pdf_gantt_5yr_matrix,
    LayoutId.pdf_ascending_4step_timeline: _build_pdf_ascending_4step_timeline,
    LayoutId.pdf_left_hero_fig_right_3stack: _build_pdf_left_hero_fig_right_3stack,
}
