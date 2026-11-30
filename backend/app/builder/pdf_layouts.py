"""PDF-Authentic Academic Defense Content Layouts (v9.0 — 11 Distinct Structural Templates).

Strictly follows the 5 uploaded thesis/grant defense PDFs and editorial poster showcase:
- Pure white (#FFFFFF) canvas + soft slate (#F4F5F7) content panels + crisp 1pt dashed (#CBD5E1) figure stages
- Palette discipline: dominant pal.s1, secondary pal.s2, tertiary pal.s3 (zero cluttered rainbow clutter)
- Full ContentRegion affine transform so all 11 layouts render cleanly under both top-tab and left-sidebar chrome
- Strictly >= 14pt微软雅黑 (EA) + Arial (Latin) typography with zero text-on-text overlaps
"""

from __future__ import annotations

import math
from typing import Callable, Dict, List, Tuple

from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

from ..figure_factory.palettes import ScientificPalette, blend_with_white
from ..schemas.deck_spec import DeckSpec, InsightItem, KpiItem, LayoutId, SlideSpec
from .v5_layouts import (
    ContentRegion,
    _fonts,
    _rgb,
    add_box_text,
    add_line,
    add_polygon,
    add_rect,
    add_rounded_box,
    get_content_region,
    get_v5_figure_box,
)


def _pad_insights(spec: SlideSpec, n: int) -> List[InsightItem]:
    defaults = [
        InsightItem(index="01", heading="科学依据", body="明确核心痛点与结构约束边界"),
        InsightItem(index="02", heading="设计策略", body="构建多维度靶点协同优化路线"),
        InsightItem(index="03", heading="实验验证", body="定量表征关键动力学与选择性指标"),
        InsightItem(index="04", heading="机制结论", body="凝练可推广的构效关系与创新价值"),
    ]
    out = list(spec.insights[:n])
    while len(out) < n:
        out.append(defaults[len(out) % len(defaults)])
    return out


def _pad_kpis(spec: SlideSpec, n: int) -> List[KpiItem]:
    defaults = [
        KpiItem(label="核心提升幅度", value="3.8x", color_token="s1"),
        KpiItem(label="选择性倍数", value="> 92%", color_token="s2"),
        KpiItem(label="验证置信度", value="p < 0.001", color_token="s3"),
    ]
    out = list(spec.kpis[:n])
    while len(out) < n:
        out.append(defaults[len(out) % len(defaults)])
    return out


def _draw_stage_frame(
    slide,
    reg: ContentRegion,
    bx: float,
    by: float,
    bw: float,
    bh: float,
    header_title: str,
    bar_hex: str,
    ea_f: str,
    lat_f: str,
    header_h: float = 0.42,
    idx_tag: str = "stage",
) -> None:
    """Draw a pure-white 1pt dashed figure stage with top flush solid palette header bar."""
    lx, ty, ww, hh = reg.x(bx), reg.y(by), reg.w(bw), reg.h(bh)
    add_rounded_box(
        slide, lx, ty, ww, hh,
        fill_hex="#FFFFFF", border_hex="#CBD5E1", border_pt=1.0, dashed=True, radius=0.04,
        name=f"L2_pdf_stage_{idx_tag}",
    )
    add_rounded_box(
        slide, lx, ty, ww, header_h,
        fill_hex=bar_hex, border_hex=None, radius=0.04,
        name=f"L2_pdf_stage_hdr_{idx_tag}",
    )
    add_box_text(
        slide, lx + 0.14, ty, ww - 0.28, header_h,
        header_title, size_pt=14.5, bold=True, color_hex="#FFFFFF",
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_stage_hdr_{idx_tag}",
        ea_font=ea_f, latin_font=lat_f,
    )


def _draw_soft_panel(
    slide,
    reg: ContentRegion,
    bx: float,
    by: float,
    bw: float,
    bh: float,
    heading: str,
    body: str,
    accent_hex: str,
    badge_text: str,
    ea_f: str,
    lat_f: str,
    ink_hex: str,
    idx_tag: str,
) -> None:
    """Draw a clean #F4F5F7 panel with left vertical accent bar and >=14pt heading/body."""
    lx, ty, ww, hh = reg.x(bx), reg.y(by), reg.w(bw), reg.h(bh)
    add_rounded_box(
        slide, lx, ty, ww, hh,
        fill_hex="#F4F5F7", border_hex="#E2E8F0", border_pt=0.75, radius=0.04,
        name=f"L2_pdf_card_{idx_tag}",
    )
    add_rect(slide, lx, ty + 0.08, 0.07, max(0.32, hh - 0.16), fill_hex=accent_hex, name=f"L2_pdf_bar_{idx_tag}")
    add_rounded_box(
        slide, lx + 0.16, ty + 0.16, 0.56, 0.34,
        fill_hex=accent_hex, border_hex=None, radius=0.22, name=f"L2_pdf_num_{idx_tag}",
    )
    add_box_text(
        slide, lx + 0.16, ty + 0.16, 0.56, 0.34, badge_text,
        size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER,
        name=f"L3_card_num_{idx_tag}", ea_font=ea_f, latin_font=lat_f,
    )
    add_box_text(
        slide, lx + 0.80, ty + 0.14, max(1.2, ww - 0.90), 0.38, heading[:8],
        size_pt=15.0, bold=True, color_hex=accent_hex, anchor=MSO_ANCHOR.MIDDLE,
        name=f"L3_card_hd_{idx_tag}", ea_font=ea_f, latin_font=lat_f,
    )
    add_box_text(
        slide, lx + 0.16, ty + 0.58, max(1.4, ww - 0.28), max(0.45, hh - 0.68), body[:36],
        size_pt=14.0, bold=False, color_hex=ink_hex, anchor=MSO_ANCHOR.TOP, line_spacing=1.20,
        name=f"L3_card_bd_{idx_tag}", ea_font=ea_f, latin_font=lat_f,
    )


def _draw_circle_badge(slide, cx_in: float, cy_in: float, diam_in: float, fill_hex: str, text: str, ea_f: str, lat_f: str, tag: str) -> None:
    r = diam_in * 0.5
    o = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(cx_in - r), Inches(cy_in - r), Inches(diam_in), Inches(diam_in))
    o.fill.solid()
    o.fill.fore_color.rgb = _rgb(fill_hex)
    o.line.fill.background()
    o.name = f"L2_pdf_oval_{tag}"
    add_box_text(
        slide, cx_in - r, cy_in - r, diam_in, diam_in, text,
        size_pt=14.5, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER,
        anchor=MSO_ANCHOR.MIDDLE, name=f"L3_oval_txt_{tag}", ea_font=ea_f, latin_font=lat_f,
    )


# ---------------------------------------------------------------------------
# 11 PDF-Authentic Layouts
# ---------------------------------------------------------------------------

def _build_pdf_summary_left2_rightfig(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    ea_f, lat_f = _fonts(deck)
    reg = get_content_region(spec.header_variant or "nav_tabs")
    ins = _pad_insights(spec, 3)

    _draw_soft_panel(
        slide, reg, 0.40, 1.48, 5.30, 2.52,
        ins[0].heading, ins[0].body, pal.s1, "01", ea_f, lat_f, pal.ink, "l2r_0",
    )
    _draw_soft_panel(
        slide, reg, 0.40, 4.22, 5.30, 2.52,
        ins[1].heading, ins[1].body, pal.s2, "02", ea_f, lat_f, pal.ink, "l2r_1",
    )

    stage_title = (spec.figure_spec.caption if spec.figure_spec and spec.figure_spec.caption else None) or ins[2].heading or "核心研究图谱与定量验证"
    _draw_stage_frame(slide, reg, 5.92, 1.48, 7.01, 5.26, stage_title[:24], pal.s1, ea_f, lat_f, idx_tag="l2r")
    if spec.figure_spec:
        fig_box = get_v5_figure_box(LayoutId.pdf_summary_left2_rightfig, spec.header_variant or "nav_tabs")
        figure_renderer(slide, spec.figure_spec, pal, override_box=fig_box, ea_font=ea_f, latin_font=lat_f)


def _build_pdf_butterfly_vs(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    ea_f, lat_f = _fonts(deck)
    reg = get_content_region(spec.header_variant or "nav_tabs")
    ins = _pad_insights(spec, 4)
    kpis = _pad_kpis(spec, 2)

    # Left & Right butterfly wing cards
    for idx in range(2):
        by = 1.48 + idx * 2.74
        # Left wing (pal.s1)
        _draw_soft_panel(slide, reg, 0.40, by, 3.88, 2.52, ins[idx].heading, ins[idx].body, pal.s1, f"A{idx + 1}", ea_f, lat_f, pal.ink, f"bf_l{idx}")
        # Right wing (pal.s2)
        _draw_soft_panel(slide, reg, 9.05, by, 3.88, 2.52, ins[idx + 2].heading, ins[idx + 2].body, pal.s2, f"B{idx + 1}", ea_f, lat_f, pal.ink, f"bf_r{idx}")

        # Inward pointers
        cy = reg.y(by + 1.26)
        add_polygon(
            slide,
            [(reg.x(4.32), cy - 0.14), (reg.x(4.50), cy), (reg.x(4.32), cy + 0.14)],
            fill_hex=pal.s1, border_hex=None, name=f"L2_bf_ptr_l{idx}",
        )
        add_polygon(
            slide,
            [(reg.x(9.01), cy - 0.14), (reg.x(8.83), cy), (reg.x(9.01), cy + 0.14)],
            fill_hex=pal.s2, border_hex=None, name=f"L2_bf_ptr_r{idx}",
        )

    # Center dashed comparison stage + bottom metric pill
    _draw_stage_frame(slide, reg, 4.55, 1.48, 4.23, 4.58, "对比核心机制 · VS", pal.s1, ea_f, lat_f, idx_tag="bf_mid")
    if spec.figure_spec:
        fig_box = get_v5_figure_box(LayoutId.pdf_butterfly_vs, spec.header_variant or "nav_tabs")
        figure_renderer(slide, spec.figure_spec, pal, override_box=fig_box, ea_font=ea_f, latin_font=lat_f)

    kx, ky, kw, kh = reg.x(4.55), reg.y(6.14), reg.w(4.23), reg.h(0.60)
    add_rounded_box(slide, kx, ky, kw, kh, fill_hex=pal.s1, border_hex=None, radius=0.22, name="L2_bf_kpi_pill")
    add_box_text(
        slide, kx + 0.12, ky, kw - 0.24, kh,
        f"{kpis[0].label}: {kpis[0].value}", size_pt=14.5, bold=True, color_hex="#FFFFFF",
        align=PP_ALIGN.CENTER, name="L3_bf_kpi", ea_font=ea_f, latin_font=lat_f,
    )


def _build_pdf_dual_header_fig_cards(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    ea_f, lat_f = _fonts(deck)
    reg = get_content_region(spec.header_variant or "nav_tabs")
    ins = _pad_insights(spec, 4)
    kpis = _pad_kpis(spec, 2)

    # Top horizontal objective strip
    tx, ty, tw, th = reg.x(0.40), reg.y(1.48), reg.w(12.53), reg.h(0.50)
    add_rounded_box(slide, tx, ty, tw, th, fill_hex="#F4F5F7", border_hex="#CBD5E1", border_pt=0.8, radius=0.06, name="L2_dh_top_bar")
    add_rounded_box(slide, tx + 0.08, ty + 0.07, 1.32, th - 0.14, fill_hex=pal.s1, border_hex=None, radius=0.14, name="L2_dh_top_badge")
    add_box_text(slide, tx + 0.08, ty + 0.07, 1.32, th - 0.14, "研究目标", size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, name="L3_dh_badge", ea_font=ea_f, latin_font=lat_f)
    add_box_text(slide, tx + 1.54, ty + 0.04, tw - 1.68, th - 0.08, f"{ins[0].heading}：{ins[0].body}", size_pt=14.0, bold=True, color_hex=pal.ink, name="L3_dh_goal", ea_font=ea_f, latin_font=lat_f)

    # Left stage with embedded figure + bottom note
    _draw_stage_frame(slide, reg, 0.40, 2.14, 6.14, 4.60, ins[0].heading[:18], pal.s1, ea_f, lat_f, idx_tag="dh_l")
    if spec.figure_spec:
        fig_box = get_v5_figure_box(LayoutId.pdf_dual_header_fig_cards, spec.header_variant or "nav_tabs")
        figure_renderer(slide, spec.figure_spec, pal, override_box=fig_box, ea_font=ea_f, latin_font=lat_f)
    add_rounded_box(slide, reg.x(0.56), reg.y(5.42), reg.w(5.82), reg.h(1.16), fill_hex="#F4F5F7", border_hex="#E2E8F0", border_pt=0.75, radius=0.04, name="L2_dh_l_note")
    add_box_text(slide, reg.x(0.70), reg.y(5.50), reg.w(5.54), reg.h(1.00), ins[0].body[:54], size_pt=14.0, color_hex=pal.ink, anchor=MSO_ANCHOR.MIDDLE, name="L3_dh_l_txt", ea_font=ea_f, latin_font=lat_f)

    # Right stage with 3 stacked quantitative highlight rows + bottom KPI conclusion
    _draw_stage_frame(slide, reg, 6.79, 2.14, 6.14, 4.60, ins[1].heading[:18], pal.s2, ea_f, lat_f, idx_tag="dh_r")
    for r_i, item in enumerate(ins[1:4]):
        ry = reg.y(2.68 + r_i * 0.90)
        rh = reg.h(0.76)
        rx, rw = reg.x(6.95), reg.w(5.82)
        add_rounded_box(slide, rx, ry, rw, rh, fill_hex="#F4F5F7", border_hex="#E2E8F0", border_pt=0.75, radius=0.05, name=f"L2_dh_r_row_{r_i}")
        add_rect(slide, rx, ry + 0.08, 0.06, rh - 0.16, fill_hex=pal.s1 if r_i != 1 else pal.s2, name=f"L2_dh_r_bar_{r_i}")
        add_box_text(slide, rx + 0.16, ry + 0.06, rw - 0.24, 0.30, item.heading[:16], size_pt=14.0, bold=True, color_hex=pal.s1, name=f"L3_dh_rh_{r_i}", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, rx + 0.16, ry + 0.36, rw - 0.24, rh - 0.40, item.body[:34], size_pt=14.0, color_hex=pal.ink, name=f"L3_dh_rb_{r_i}", ea_font=ea_f, latin_font=lat_f)

    add_rounded_box(slide, reg.x(6.95), reg.y(5.46), reg.w(5.82), reg.h(1.12), fill_hex=blend_with_white(pal.s4, 0.80), border_hex=pal.s2, border_pt=0.85, radius=0.05, name="L2_dh_r_kpi")
    add_box_text(slide, reg.x(7.10), reg.y(5.52), reg.w(5.52), reg.h(0.42), f"{kpis[0].label}：{kpis[0].value}", size_pt=15.5, bold=True, color_hex=pal.s1, name="L3_dh_kpi_v", ea_font=ea_f, latin_font=lat_f)
    add_box_text(slide, reg.x(7.10), reg.y(5.98), reg.w(5.52), reg.h(0.50), f"对比指标 {kpis[1].label} 达 {kpis[1].value}", size_pt=14.0, color_hex=pal.ink, name="L3_dh_kpi_s", ea_font=ea_f, latin_font=lat_f)


def _build_pdf_donut_3sector_right(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    ea_f, lat_f = _fonts(deck)
    reg = get_content_region(spec.header_variant or "nav_tabs")
    ins = _pad_insights(spec, 3)
    kpis = _pad_kpis(spec, 1)

    # Left 3-sector ring panel
    lx, ly, lw, lh = reg.x(0.40), reg.y(1.48), reg.w(4.10), reg.h(5.26)
    add_rounded_box(slide, lx, ly, lw, lh, fill_hex="#F4F5F7", border_hex="#E2E8F0", border_pt=0.8, radius=0.05, name="L2_dn_bg")
    cx, cy = lx + lw * 0.5, ly + lh * 0.48
    outer_r = min(lw, lh) * 0.39
    inner_r = outer_r * 0.56
    sec_colors = [pal.s1, pal.s2, pal.s3]
    for s_i in range(3):
        a0 = -90 + s_i * 120
        a1 = a0 + 114
        pts: List[Tuple[float, float]] = []
        for k in range(13):
            ang = math.radians(a0 + (a1 - a0) * k / 12)
            pts.append((cx + outer_r * math.cos(ang), cy + outer_r * math.sin(ang)))
        for k in range(12, -1, -1):
            ang = math.radians(a0 + (a1 - a0) * k / 12)
            pts.append((cx + inner_r * math.cos(ang), cy + inner_r * math.sin(ang)))
        add_polygon(slide, pts, fill_hex=sec_colors[s_i], border_hex="#FFFFFF", border_pt=1.5, name=f"L2_dn_sec_{s_i}")
        mid_ang = math.radians((a0 + a1) * 0.5)
        mr = (outer_r + inner_r) * 0.5
        _draw_circle_badge(slide, cx + mr * math.cos(mid_ang), cy + mr * math.sin(mid_ang), 0.42, sec_colors[s_i], f"0{s_i + 1}", ea_f, lat_f, f"dn_{s_i}")

    hub = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(cx - inner_r + 0.06), Inches(cy - inner_r + 0.06), Inches((inner_r - 0.06) * 2), Inches((inner_r - 0.06) * 2))
    hub.fill.solid()
    hub.fill.fore_color.rgb = _rgb("#FFFFFF")
    hub.line.color.rgb = _rgb(pal.s1)
    hub.name = "L2_dn_hub"
    add_box_text(slide, cx - (inner_r - 0.14), cy - 0.35, (inner_r - 0.14) * 2, 0.70, "三大维度\n协同支撑", size_pt=14.0, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, name="L3_dn_hub", ea_font=ea_f, latin_font=lat_f)

    # Middle 3 stacked detail cards
    for idx in range(3):
        _draw_soft_panel(
            slide, reg, 4.72, 1.48 + idx * 1.82, 3.80, 1.62,
            ins[idx].heading, ins[idx].body, sec_colors[idx], f"0{idx + 1}", ea_f, lat_f, pal.ink, f"dn_m{idx}",
        )

    # Right dashed figure stage + KPI badge
    _draw_stage_frame(slide, reg, 8.74, 1.48, 4.19, 5.26, "结构与数据实证", pal.s1, ea_f, lat_f, idx_tag="dn_r")
    if spec.figure_spec:
        fig_box = get_v5_figure_box(LayoutId.pdf_donut_3sector_right, spec.header_variant or "nav_tabs")
        figure_renderer(slide, spec.figure_spec, pal, override_box=fig_box, ea_font=ea_f, latin_font=lat_f)
    add_rounded_box(slide, reg.x(8.86), reg.y(5.72), reg.w(3.95), reg.h(0.90), fill_hex="#F4F5F7", border_hex=pal.s2, border_pt=0.85, radius=0.06, name="L2_dn_kpi")
    add_box_text(slide, reg.x(8.98), reg.y(5.78), reg.w(3.71), reg.h(0.78), f"{kpis[0].label}：{kpis[0].value}", size_pt=14.5, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, name="L3_dn_kpi", ea_font=ea_f, latin_font=lat_f)


def _build_pdf_banner_dualfig_bottom(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    ea_f, lat_f = _fonts(deck)
    reg = get_content_region(spec.header_variant or "nav_tabs")
    ins = _pad_insights(spec, 4)
    kpis = _pad_kpis(spec, 3)

    # Top horizontal accent banner
    bx, by, bw, bh = reg.x(0.40), reg.y(1.48), reg.w(12.53), reg.h(0.64)
    add_rounded_box(slide, bx, by, bw, bh, fill_hex="#F4F5F7", border_hex="#CBD5E1", border_pt=0.8, radius=0.05, name="L2_bn_top")
    add_rect(slide, bx, by, 0.10, bh, fill_hex=pal.s1, name="L2_bn_bar")
    add_box_text(slide, bx + 0.22, by + 0.04, bw - 0.34, bh - 0.08, f"{ins[0].heading}：{ins[0].body}", size_pt=14.5, bold=True, color_hex=pal.ink, name="L3_bn_top", ea_font=ea_f, latin_font=lat_f)

    # Middle row: left dashed figure stage + right metric bar matrix
    _draw_stage_frame(slide, reg, 0.40, 2.26, 6.14, 2.82, "核心图谱实证", pal.s1, ea_f, lat_f, header_h=0.38, idx_tag="bn_fig")
    if spec.figure_spec:
        fig_box = get_v5_figure_box(LayoutId.pdf_banner_dualfig_bottom, spec.header_variant or "nav_tabs")
        figure_renderer(slide, spec.figure_spec, pal, override_box=fig_box, ea_font=ea_f, latin_font=lat_f)

    rx, ry, rw, rh = reg.x(6.78), reg.y(2.26), reg.w(6.15), reg.h(2.82)
    add_rounded_box(slide, rx, ry, rw, rh, fill_hex="#FFFFFF", border_hex="#CBD5E1", border_pt=1.0, dashed=True, radius=0.04, name="L2_bn_mat")
    add_rounded_box(slide, rx, ry, rw, 0.38, fill_hex=pal.s2, border_hex=None, radius=0.04, name="L2_bn_mat_hdr")
    add_box_text(slide, rx + 0.14, ry, rw - 0.28, 0.38, "关键指标定量对照", size_pt=14.5, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, name="L3_bn_mat_hdr", ea_font=ea_f, latin_font=lat_f)
    for k_i, kpi in enumerate(kpis[:3]):
        ky = ry + 0.50 + k_i * 0.74
        add_rounded_box(slide, rx + 0.14, ky, rw - 0.28, 0.62, fill_hex="#F4F5F7", border_hex=None, radius=0.05, name=f"L2_bn_kpi_{k_i}")
        add_box_text(slide, rx + 0.26, ky + 0.06, (rw - 0.40) * 0.62, 0.50, kpi.label[:14], size_pt=14.0, bold=True, color_hex=pal.ink, name=f"L3_bn_kl_{k_i}", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, rx + 0.26 + (rw - 0.40) * 0.62, ky + 0.06, (rw - 0.40) * 0.36, 0.50, str(kpi.value)[:12], size_pt=16.0, bold=True, color_hex=pal.s1 if k_i == 0 else pal.s2, align=PP_ALIGN.RIGHT, name=f"L3_bn_kv_{k_i}", ea_font=ea_f, latin_font=lat_f)

    # Bottom 3 equal summary cards
    col_w = 4.02
    for b_i in range(3):
        bx0 = 0.40 + b_i * (col_w + 0.235)
        col_c = pal.s1 if b_i != 1 else pal.s2
        _draw_soft_panel(slide, reg, bx0, 5.24, col_w, 1.50, ins[b_i + 1].heading, ins[b_i + 1].body, col_c, f"0{b_i + 1}", ea_f, lat_f, pal.ink, f"bn_b{b_i}")


def _build_pdf_center_fig_dual_wings(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    ea_f, lat_f = _fonts(deck)
    reg = get_content_region(spec.header_variant or "nav_tabs")
    ins = _pad_insights(spec, 4)
    kpis = _pad_kpis(spec, 3)

    # Left 3 milestone cards
    for i in range(3):
        _draw_soft_panel(
            slide, reg, 0.40, 1.48 + i * 1.82, 3.45, 1.62,
            ins[i].heading, ins[i].body, pal.s1, f"0{i + 1}", ea_f, lat_f, pal.ink, f"cf_l{i}",
        )

    # Center dashed hero figure frame
    _draw_stage_frame(slide, reg, 4.05, 1.48, 5.23, 5.26, "中心机制 / 实验全景图", pal.s1, ea_f, lat_f, idx_tag="cf_mid")
    if spec.figure_spec:
        fig_box = get_v5_figure_box(LayoutId.pdf_center_fig_dual_wings, spec.header_variant or "nav_tabs")
        figure_renderer(slide, spec.figure_spec, pal, override_box=fig_box, ea_font=ea_f, latin_font=lat_f)

    # Right 3 KPI / validation dashed cards
    for i in range(3):
        ry = reg.y(1.48 + i * 1.82)
        rx, rw, rh = reg.x(9.48), reg.w(3.45), reg.h(1.62)
        add_rounded_box(slide, rx, ry, rw, rh, fill_hex="#FFFFFF", border_hex="#CBD5E1", border_pt=1.0, dashed=True, radius=0.05, name=f"L2_cf_r{i}")
        add_rect(slide, rx, ry, rw, 0.08, fill_hex=pal.s2 if i == 1 else pal.s1, name=f"L2_cf_rbar_{i}")
        add_box_text(slide, rx + 0.14, ry + 0.18, rw - 0.28, 0.56, str(kpis[i].value)[:12], size_pt=20.0, bold=True, color_hex=pal.s1 if i != 1 else pal.s2, align=PP_ALIGN.CENTER, name=f"L3_cf_kv_{i}", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, rx + 0.14, ry + 0.80, rw - 0.28, rh - 0.88, kpis[i].label[:24], size_pt=14.0, color_hex=pal.ink, align=PP_ALIGN.CENTER, name=f"L3_cf_kl_{i}", ea_font=ea_f, latin_font=lat_f)


def _build_pdf_radial_4corner_ring(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    ea_f, lat_f = _fonts(deck)
    reg = get_content_region(spec.header_variant or "nav_tabs")
    ins = _pad_insights(spec, 4)
    kpis = _pad_kpis(spec, 1)

    # Left radial stage
    lx, ly, lw, lh = reg.x(0.40), reg.y(1.48), reg.w(8.25), reg.h(5.26)
    add_rounded_box(slide, lx, ly, lw, lh, fill_hex="#FFFFFF", border_hex="#E2E8F0", border_pt=0.8, radius=0.05, name="L2_rad_bg")
    cx, cy = reg.x(4.525), reg.y(4.11)

    # Connector lines from corner cards to central hub
    corners = [(0.48, 1.58, pal.s1), (5.42, 1.58, pal.s2), (0.48, 4.82, pal.s2), (5.42, 4.82, pal.s1)]
    for i, (bx0, by0, cc) in enumerate(corners):
        px0 = reg.x(bx0 + (3.15 if bx0 < 3.0 else 0.0))
        py0 = reg.y(by0 + (1.76 if by0 < 3.0 else 0.06))
        add_line(slide, px0, py0, cx, cy, color_hex=cc, width_pt=1.25, dashed=True)
        _draw_soft_panel(slide, reg, bx0, by0, 3.15, 1.82, ins[i].heading, ins[i].body, cc, f"0{i + 1}", ea_f, lat_f, pal.ink, f"rad_c{i}")

    r_out = min(0.92, reg.w(1.00))
    ring = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(cx - r_out), Inches(cy - r_out), Inches(r_out * 2), Inches(r_out * 2))
    ring.fill.solid()
    ring.fill.fore_color.rgb = _rgb(pal.s1)
    ring.line.color.rgb = _rgb("#FFFFFF")
    ring.line.width = Pt(2.5) if hasattr(ring.line, "width") else Inches(0.03)
    ring.name = "L2_rad_hub"
    add_box_text(slide, cx - r_out * 0.86, cy - 0.39, r_out * 1.72, 0.78, "四维协同\n闭环验证", size_pt=14.5, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, name="L3_rad_hub", ea_font=ea_f, latin_font=lat_f)

    # Right figure stage
    _draw_stage_frame(slide, reg, 8.88, 1.48, 4.05, 5.26, "机制验证图谱", pal.s1, ea_f, lat_f, idx_tag="rad_r")
    if spec.figure_spec:
        fig_box = get_v5_figure_box(LayoutId.pdf_radial_4corner_ring, spec.header_variant or "nav_tabs")
        figure_renderer(slide, spec.figure_spec, pal, override_box=fig_box, ea_font=ea_f, latin_font=lat_f)
    add_rounded_box(slide, reg.x(9.00), reg.y(5.70), reg.w(3.81), reg.h(0.92), fill_hex="#F4F5F7", border_hex=pal.s1, border_pt=0.85, radius=0.05, name="L2_rad_kpi")
    add_box_text(slide, reg.x(9.10), reg.y(5.76), reg.w(3.61), reg.h(0.80), f"{kpis[0].label}：{kpis[0].value}", size_pt=14.5, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, name="L3_rad_kpi", ea_font=ea_f, latin_font=lat_f)


def _build_pdf_tri_column_fig_cards(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    ea_f, lat_f = _fonts(deck)
    reg = get_content_region(spec.header_variant or "nav_tabs")
    ins = _pad_insights(spec, 4)
    kpis = _pad_kpis(spec, 2)

    col_w = 4.02
    for c_i in range(2):
        bx0 = 0.40 + c_i * (col_w + 0.235)
        col_c = pal.s1 if c_i == 0 else pal.s2
        _draw_stage_frame(slide, reg, bx0, 1.48, col_w, 5.26, ins[c_i].heading[:16], col_c, ea_f, lat_f, header_h=0.44, idx_tag=f"tc_{c_i}")
        _draw_soft_panel(slide, reg, bx0 + 0.14, 2.06, col_w - 0.28, 1.56, ins[c_i].heading, ins[c_i].body, col_c, f"0{c_i + 1}", ea_f, lat_f, pal.ink, f"tc_p{c_i}_a")
        _draw_soft_panel(slide, reg, bx0 + 0.14, 3.76, col_w - 0.28, 1.56, ins[c_i + 2].heading, ins[c_i + 2].body, pal.s3, f"0{c_i + 3}", ea_f, lat_f, pal.ink, f"tc_p{c_i}_b")
        add_rounded_box(slide, reg.x(bx0 + 0.14), reg.y(5.48), reg.w(col_w - 0.28), reg.h(1.12), fill_hex=blend_with_white(pal.s4, 0.80), border_hex=col_c, border_pt=0.85, radius=0.05, name=f"L2_tc_k_{c_i}")
        add_box_text(slide, reg.x(bx0 + 0.24), reg.y(5.54), reg.w(col_w - 0.48), reg.h(1.00), f"{kpis[c_i].label}：{kpis[c_i].value}", size_pt=15.0, bold=True, color_hex=col_c, align=PP_ALIGN.CENTER, name=f"L3_tc_k_{c_i}", ea_font=ea_f, latin_font=lat_f)

    # Col 3: Right figure showcase
    bx2 = 8.91
    _draw_stage_frame(slide, reg, bx2, 1.48, col_w, 5.26, "实证图谱输出", pal.s1, ea_f, lat_f, header_h=0.44, idx_tag="tc_fig")
    if spec.figure_spec:
        fig_box = get_v5_figure_box(LayoutId.pdf_tri_column_fig_cards, spec.header_variant or "nav_tabs")
        figure_renderer(slide, spec.figure_spec, pal, override_box=fig_box, ea_font=ea_f, latin_font=lat_f)
    add_rounded_box(slide, reg.x(bx2 + 0.14), reg.y(5.48), reg.w(col_w - 0.28), reg.h(1.12), fill_hex="#F4F5F7", border_hex=None, radius=0.05, name="L2_tc_fig_note")
    add_box_text(slide, reg.x(bx2 + 0.22), reg.y(5.54), reg.w(col_w - 0.44), reg.h(1.00), (spec.figure_bottom_note or ins[3].body)[:44], size_pt=14.0, color_hex=pal.ink, align=PP_ALIGN.CENTER, name="L3_tc_fig_note", ea_font=ea_f, latin_font=lat_f)


def _build_pdf_gantt_5yr_matrix(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    ea_f, lat_f = _fonts(deck)
    reg = get_content_region(spec.header_variant or "nav_tabs")
    ins = _pad_insights(spec, 4)

    gx, gy, gw, gh = reg.x(0.40), reg.y(1.48), reg.w(12.53), reg.h(2.58)
    add_rounded_box(slide, gx, gy, gw, gh, fill_hex="#FFFFFF", border_hex="#CBD5E1", border_pt=0.9, radius=0.04, name="L2_gt_box")
    add_rect(slide, gx, gy, gw, 0.44, fill_hex=pal.s1, name="L2_gt_hdr")
    cols = ["研究任务与推进节点", "Stage 1", "Stage 2", "Stage 3", "Stage 4", "Stage 5"]
    label_w = gw * 0.28
    stage_w = (gw - label_w) / 5.0
    add_box_text(slide, gx + 0.14, gy, label_w - 0.20, 0.44, cols[0], size_pt=14.0, bold=True, color_hex="#FFFFFF", name="L3_gt_h0", ea_font=ea_f, latin_font=lat_f)
    for si, lbl in enumerate(cols[1:]):
        sx = gx + label_w + si * stage_w
        add_box_text(slide, sx, gy, stage_w, 0.44, lbl, size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, name=f"L3_gt_hs_{si}", ea_font=ea_f, latin_font=lat_f)

    spans = [(0, 2, pal.s1), (1, 3, pal.s2), (2, 4, pal.s1), (3, 5, pal.s3)]
    row_h = (gh - 0.48) / 4.0
    for r_i, item in enumerate(ins[:4]):
        ry = gy + 0.46 + r_i * row_h
        if r_i % 2 == 0:
            add_rect(slide, gx + 0.02, ry, gw - 0.04, row_h, fill_hex="#F4F5F7", name=f"L2_gt_row_{r_i}")
        add_box_text(slide, gx + 0.14, ry, label_w - 0.20, row_h, f"0{r_i + 1} · {item.heading[:12]}", size_pt=14.0, bold=True, color_hex=pal.ink, name=f"L3_gt_rl_{r_i}", ea_font=ea_f, latin_font=lat_f)
        s0, s1, bcol = spans[r_i]
        bx0 = gx + label_w + s0 * stage_w + 0.08
        bw0 = (s1 - s0) * stage_w - 0.16
        add_rounded_box(slide, bx0, ry + 0.09, bw0, row_h - 0.18, fill_hex=bcol, border_hex=None, radius=0.30, name=f"L2_gt_bar_{r_i}")

    # Bottom row: left figure + right milestone summary
    _draw_stage_frame(slide, reg, 0.40, 4.22, 7.15, 2.52, "技术路线与阶段成果验证", pal.s1, ea_f, lat_f, header_h=0.38, idx_tag="gt_fig")
    if spec.figure_spec:
        fig_box = get_v5_figure_box(LayoutId.pdf_gantt_5yr_matrix, spec.header_variant or "nav_tabs")
        figure_renderer(slide, spec.figure_spec, pal, override_box=fig_box, ea_font=ea_f, latin_font=lat_f)

    _draw_soft_panel(
        slide, reg, 7.78, 4.22, 5.15, 2.52,
        "阶段交付与风控",
        f"{ins[2].body}；{ins[3].body}",
        pal.s2, "OK", ea_f, lat_f, pal.ink, "gt_deliv",
    )


def _build_pdf_ascending_4step_timeline(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    ea_f, lat_f = _fonts(deck)
    reg = get_content_region(spec.header_variant or "nav_tabs")
    ins = _pad_insights(spec, 4)
    kpis = _pad_kpis(spec, 1)

    # Top takeaway mini card above left steps
    add_rounded_box(slide, reg.x(0.40), reg.y(1.48), reg.w(5.80), reg.h(0.56), fill_hex="#F4F5F7", border_hex=pal.s2, border_pt=0.85, radius=0.05, name="L2_asc_top")
    add_box_text(slide, reg.x(0.52), reg.y(1.52), reg.w(5.56), reg.h(0.48), "研究递进路径 · 四阶段跃迁策略", size_pt=14.5, bold=True, color_hex=pal.s1, name="L3_asc_top", ea_font=ea_f, latin_font=lat_f)

    col_w = 1.92
    heights = [2.70, 3.35, 4.00, 4.65]
    cols = [pal.s1, pal.s2, pal.s1, pal.s3]
    for idx in range(4):
        bx0 = 0.40 + idx * (col_w + 0.19)
        by0 = 6.74 - heights[idx]
        lx, ty, ww, hh = reg.x(bx0), reg.y(by0), reg.w(col_w), reg.h(heights[idx])
        cc = cols[idx]
        add_rounded_box(slide, lx, ty, ww, hh, fill_hex="#F4F5F7", border_hex="#CBD5E1", border_pt=0.85, radius=0.05, name=f"L2_asc_step_{idx}")
        add_rect(slide, lx, ty, ww, 0.42, fill_hex=cc, name=f"L2_asc_cap_{idx}")
        add_box_text(slide, lx + 0.06, ty, ww - 0.12, 0.42, f"STEP 0{idx + 1}", size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, name=f"L3_asc_sn_{idx}", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, lx + 0.08, ty + 0.52, ww - 0.16, 0.44, ins[idx].heading[:6], size_pt=14.5, bold=True, color_hex=cc, align=PP_ALIGN.CENTER, name=f"L3_asc_hd_{idx}", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, lx + 0.08, ty + 1.02, ww - 0.16, hh - 1.12, ins[idx].body[:22], size_pt=14.0, color_hex=pal.ink, anchor=MSO_ANCHOR.TOP, name=f"L3_asc_bd_{idx}", ea_font=ea_f, latin_font=lat_f)

    # Diagonal progression arrow
    add_line(slide, reg.x(0.90), reg.y(3.78), reg.x(7.60), reg.y(1.88), color_hex=pal.s2, width_pt=2.0, arrow_end=True)

    # Right dashed figure card
    _draw_stage_frame(slide, reg, 8.90, 1.48, 4.03, 5.26, "性能跃迁实证图", pal.s1, ea_f, lat_f, idx_tag="asc_r")
    if spec.figure_spec:
        fig_box = get_v5_figure_box(LayoutId.pdf_ascending_4step_timeline, spec.header_variant or "nav_tabs")
        figure_renderer(slide, spec.figure_spec, pal, override_box=fig_box, ea_font=ea_f, latin_font=lat_f)
    add_rounded_box(slide, reg.x(9.02), reg.y(5.68), reg.w(3.79), reg.h(0.94), fill_hex="#F4F5F7", border_hex=pal.s1, border_pt=0.85, radius=0.05, name="L2_asc_kpi")
    add_box_text(slide, reg.x(9.12), reg.y(5.74), reg.w(3.59), reg.h(0.82), f"{kpis[0].label}：{kpis[0].value}", size_pt=14.5, bold=True, color_hex=pal.s1, align=PP_ALIGN.CENTER, name="L3_asc_kpi", ea_font=ea_f, latin_font=lat_f)


def _build_pdf_left_hero_fig_right_3stack(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, figure_renderer: Callable) -> None:
    ea_f, lat_f = _fonts(deck)
    reg = get_content_region(spec.header_variant or "nav_tabs")
    ins = _pad_insights(spec, 3)

    # Left hero dashed figure stage + bottom note strip
    _draw_stage_frame(slide, reg, 0.40, 1.48, 6.55, 5.26, "实验装置 / 反应机理总览", pal.s1, ea_f, lat_f, idx_tag="lh_fig")
    if spec.figure_spec:
        fig_box = get_v5_figure_box(LayoutId.pdf_left_hero_fig_right_3stack, spec.header_variant or "nav_tabs")
        figure_renderer(slide, spec.figure_spec, pal, override_box=fig_box, ea_font=ea_f, latin_font=lat_f)
    add_rounded_box(slide, reg.x(0.54), reg.y(6.20), reg.w(6.27), reg.h(0.46), fill_hex="#F4F5F7", border_hex=None, radius=0.05, name="L2_lh_note")
    add_box_text(slide, reg.x(0.66), reg.y(6.22), reg.w(6.03), reg.h(0.42), (spec.figure_bottom_note or spec.takeaway)[:36], size_pt=14.0, bold=True, color_hex=pal.s1, name="L3_lh_note", ea_font=ea_f, latin_font=lat_f)

    # Right 3 stacked [Solid Left Tag] + [Gray Content Box] modules (poster hero #3 pattern)
    tag_cols = [pal.s1, pal.s2, pal.s3]
    for r_i in range(3):
        ry = reg.y(1.48 + r_i * 1.82)
        rh = reg.h(1.62)
        lx, lw = reg.x(7.18), reg.w(5.75)
        tag_w = max(1.08, lw * 0.21)
        tc = tag_cols[r_i]
        add_rounded_box(slide, lx, ry, tag_w, rh, fill_hex=tc, border_hex=None, radius=0.08, name=f"L2_lh_tag_{r_i}")
        add_box_text(slide, lx + 0.06, ry + 0.12, tag_w - 0.12, rh - 0.24, ins[r_i].heading[:8], size_pt=15.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, name=f"L3_lh_tag_{r_i}", ea_font=ea_f, latin_font=lat_f)
        card_x = lx + tag_w + 0.14
        card_w = lw - tag_w - 0.14
        add_rounded_box(slide, card_x, ry, card_w, rh, fill_hex="#F4F5F7", border_hex="#CBD5E1", border_pt=0.8, radius=0.05, name=f"L2_lh_box_{r_i}")
        add_box_text(slide, card_x + 0.16, ry + 0.16, card_w - 0.30, rh - 0.32, ins[r_i].body[:52], size_pt=14.0, color_hex=pal.ink, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.22, name=f"L3_lh_bd_{r_i}", ea_font=ea_f, latin_font=lat_f)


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
