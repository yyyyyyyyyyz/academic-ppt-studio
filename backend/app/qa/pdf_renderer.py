"""1920x1080 High-DPI Pillow Renderer for all 11 PDF-Authentic Layouts (pdf_*).

Mirrors app.builder.pdf_layouts 1-to-1 with ContentRegion affine coordinates.
"""

from __future__ import annotations

import math
from typing import List, Tuple

from PIL import Image, ImageDraw

from ..builder.pdf_layouts import _pad_insights, _pad_kpis
from ..builder.v5_layouts import ContentRegion, get_content_region
from ..figure_factory.palettes import ScientificPalette, blend_with_white, hex_to_rgb
from ..schemas.deck_spec import DeckSpec, FigureBoxIn, LayoutId, SlideSpec
from .v5_renderer import (
    _composite_figure_assets,
    _draw_polygon,
    _draw_rounded_box,
    _draw_text_box,
    _px,
)


def _p_stage_frame(
    draw: ImageDraw.ImageDraw,
    reg: ContentRegion,
    bx: float,
    by: float,
    bw: float,
    bh: float,
    header_title: str,
    bar_hex: str,
    ea_f: str,
    lat_f: str,
    show_l2: bool,
    show_l3: bool,
    header_h: float = 0.42,
) -> None:
    lx, ty, ww, hh = reg.x(bx), reg.y(by), reg.w(bw), reg.h(bh)
    if show_l2:
        _draw_rounded_box(draw, lx, ty, ww, hh, fill_hex="#FFFFFF", border_hex="#CBD5E1", border_px=2, dashed=True, radius=0.04)
        _draw_rounded_box(draw, lx, ty, ww, header_h, fill_hex=bar_hex, border_hex=None, radius=0.04)
    if show_l3:
        _draw_text_box(draw, lx + 0.14, ty, ww - 0.28, header_h, header_title, size_pt=14.5, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)


def _p_soft_panel(
    draw: ImageDraw.ImageDraw,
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
    show_l2: bool,
    show_l3: bool,
) -> None:
    lx, ty, ww, hh = reg.x(bx), reg.y(by), reg.w(bw), reg.h(bh)
    if show_l2:
        _draw_rounded_box(draw, lx, ty, ww, hh, fill_hex="#F4F5F7", border_hex="#E2E8F0", border_px=1, radius=0.04)
        draw.rectangle([_px(lx), _px(ty + 0.08), _px(lx + 0.07), _px(ty + max(0.40, hh - 0.08))], fill=hex_to_rgb(accent_hex))
        _draw_rounded_box(draw, lx + 0.16, ty + 0.16, 0.56, 0.34, fill_hex=accent_hex, border_hex=None, radius=0.22)
    if show_l3:
        _draw_text_box(draw, lx + 0.16, ty + 0.16, 0.56, 0.34, badge_text, size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
        _draw_text_box(draw, lx + 0.80, ty + 0.14, max(1.2, ww - 0.90), 0.38, heading[:8], size_pt=15.0, bold=True, color_hex=accent_hex, ea_font=ea_f, latin_font=lat_f)
        _draw_text_box(draw, lx + 0.16, ty + 0.58, max(1.4, ww - 0.28), max(0.45, hh - 0.68), body[:36], size_pt=14.0, color_hex=ink_hex, valign="top", line_spacing=1.20, ea_font=ea_f, latin_font=lat_f)


def _p_circle_badge(draw: ImageDraw.ImageDraw, cx_in: float, cy_in: float, diam_in: float, fill_hex: str, text: str, ea_f: str, lat_f: str, show_l2: bool, show_l3: bool) -> None:
    r = diam_in * 0.5
    if show_l2:
        draw.ellipse([_px(cx_in - r), _px(cy_in - r), _px(cx_in + r), _px(cy_in + r)], fill=hex_to_rgb(fill_hex))
    if show_l3:
        _draw_text_box(draw, cx_in - r, cy_in - r, diam_in, diam_in, text, size_pt=14.5, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)


def render_pdf_layout_preview(
    canvas: Image.Image,
    draw: ImageDraw.ImageDraw,
    spec: SlideSpec,
    deck: DeckSpec,
    pal: ScientificPalette,
    fig_box: FigureBoxIn,
    show_l1: bool,
    show_l2: bool,
    show_l3: bool,
    *,
    ea_font: str = "微软雅黑",
    latin_font: str = "Arial",
) -> None:
    """Render any of the 11 pdf_* layouts onto the PIL canvas."""
    reg = get_content_region(spec.header_variant or "nav_tabs")
    lid = spec.layout_id

    if lid == LayoutId.pdf_summary_left2_rightfig:
        ins = _pad_insights(spec, 3)
        _p_soft_panel(draw, reg, 0.40, 1.48, 5.30, 2.52, ins[0].heading, ins[0].body, pal.s1, "01", ea_font, latin_font, pal.ink, show_l2, show_l3)
        _p_soft_panel(draw, reg, 0.40, 4.22, 5.30, 2.52, ins[1].heading, ins[1].body, pal.s2, "02", ea_font, latin_font, pal.ink, show_l2, show_l3)
        stage_title = (spec.figure_spec.caption if spec.figure_spec and spec.figure_spec.caption else None) or ins[2].heading or "核心研究图谱与定量验证"
        _p_stage_frame(draw, reg, 5.92, 1.48, 7.01, 5.26, stage_title[:24], pal.s1, ea_font, latin_font, show_l2, show_l3)
        _composite_figure_assets(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_font, latin_font=latin_font)

    elif lid == LayoutId.pdf_butterfly_vs:
        ins = _pad_insights(spec, 4)
        kpis = _pad_kpis(spec, 2)
        for idx in range(2):
            by = 1.48 + idx * 2.74
            _p_soft_panel(draw, reg, 0.40, by, 3.88, 2.52, ins[idx].heading, ins[idx].body, pal.s1, f"A{idx + 1}", ea_font, latin_font, pal.ink, show_l2, show_l3)
            _p_soft_panel(draw, reg, 9.05, by, 3.88, 2.52, ins[idx + 2].heading, ins[idx + 2].body, pal.s2, f"B{idx + 1}", ea_font, latin_font, pal.ink, show_l2, show_l3)
            cy = reg.y(by + 1.26)
            if show_l2:
                _draw_polygon(draw, [(reg.x(4.32), cy - 0.14), (reg.x(4.50), cy), (reg.x(4.32), cy + 0.14)], pal.s1)
                _draw_polygon(draw, [(reg.x(9.01), cy - 0.14), (reg.x(8.83), cy), (reg.x(9.01), cy + 0.14)], pal.s2)
        _p_stage_frame(draw, reg, 4.55, 1.48, 4.23, 4.58, "对比核心机制 · VS", pal.s1, ea_font, latin_font, show_l2, show_l3)
        _composite_figure_assets(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_font, latin_font=latin_font)
        draw = ImageDraw.Draw(canvas)
        kx, ky, kw, kh = reg.x(4.55), reg.y(6.14), reg.w(4.23), reg.h(0.60)
        if show_l2:
            _draw_rounded_box(draw, kx, ky, kw, kh, fill_hex=pal.s1, border_hex=None, radius=0.22)
        if show_l3:
            _draw_text_box(draw, kx + 0.12, ky, kw - 0.24, kh, f"{kpis[0].label}: {kpis[0].value}", size_pt=14.5, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_font, latin_font=latin_font)

    elif lid == LayoutId.pdf_dual_header_fig_cards:
        ins = _pad_insights(spec, 4)
        kpis = _pad_kpis(spec, 2)
        tx, ty, tw, th = reg.x(0.40), reg.y(1.48), reg.w(12.53), reg.h(0.50)
        if show_l2:
            _draw_rounded_box(draw, tx, ty, tw, th, fill_hex="#F4F5F7", border_hex="#CBD5E1", border_px=1, radius=0.06)
            _draw_rounded_box(draw, tx + 0.08, ty + 0.07, 1.32, th - 0.14, fill_hex=pal.s1, border_hex=None, radius=0.14)
        if show_l3:
            _draw_text_box(draw, tx + 0.08, ty + 0.07, 1.32, th - 0.14, "研究目标", size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_font, latin_font=latin_font)
            _draw_text_box(draw, tx + 1.54, ty + 0.04, tw - 1.68, th - 0.08, f"{ins[0].heading}：{ins[0].body}", size_pt=14.0, bold=True, color_hex=pal.ink, ea_font=ea_font, latin_font=latin_font)

        _p_stage_frame(draw, reg, 0.40, 2.14, 6.14, 4.60, ins[0].heading[:18], pal.s1, ea_font, latin_font, show_l2, show_l3)
        _composite_figure_assets(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_font, latin_font=latin_font)
        draw = ImageDraw.Draw(canvas)
        if show_l2:
            _draw_rounded_box(draw, reg.x(0.56), reg.y(5.42), reg.w(5.82), reg.h(1.16), fill_hex="#F4F5F7", border_hex="#E2E8F0", border_px=1, radius=0.04)
        if show_l3:
            _draw_text_box(draw, reg.x(0.70), reg.y(5.50), reg.w(5.54), reg.h(1.00), ins[0].body[:54], size_pt=14.0, color_hex=pal.ink, ea_font=ea_font, latin_font=latin_font)

        _p_stage_frame(draw, reg, 6.79, 2.14, 6.14, 4.60, ins[1].heading[:18], pal.s2, ea_font, latin_font, show_l2, show_l3)
        for r_i, item in enumerate(ins[1:4]):
            ry = reg.y(2.68 + r_i * 0.90)
            rh = reg.h(0.76)
            rx, rw = reg.x(6.95), reg.w(5.82)
            if show_l2:
                _draw_rounded_box(draw, rx, ry, rw, rh, fill_hex="#F4F5F7", border_hex="#E2E8F0", border_px=1, radius=0.05)
                draw.rectangle([_px(rx), _px(ry + 0.08), _px(rx + 0.06), _px(ry + rh - 0.08)], fill=hex_to_rgb(pal.s1 if r_i != 1 else pal.s2))
            if show_l3:
                _draw_text_box(draw, rx + 0.16, ry + 0.06, rw - 0.24, 0.30, item.heading[:16], size_pt=14.0, bold=True, color_hex=pal.s1, ea_font=ea_font, latin_font=latin_font)
                _draw_text_box(draw, rx + 0.16, ry + 0.36, rw - 0.24, rh - 0.40, item.body[:34], size_pt=14.0, color_hex=pal.ink, ea_font=ea_font, latin_font=latin_font)
        if show_l2:
            _draw_rounded_box(draw, reg.x(6.95), reg.y(5.46), reg.w(5.82), reg.h(1.12), fill_hex=blend_with_white(pal.s4, 0.80), border_hex=pal.s2, border_px=2, radius=0.05)
        if show_l3:
            _draw_text_box(draw, reg.x(7.10), reg.y(5.52), reg.w(5.52), reg.h(0.42), f"{kpis[0].label}：{kpis[0].value}", size_pt=15.5, bold=True, color_hex=pal.s1, ea_font=ea_font, latin_font=latin_font)
            _draw_text_box(draw, reg.x(7.10), reg.y(5.98), reg.w(5.52), reg.h(0.50), f"对比指标 {kpis[1].label} 达 {kpis[1].value}", size_pt=14.0, color_hex=pal.ink, ea_font=ea_font, latin_font=latin_font)

    elif lid == LayoutId.pdf_donut_3sector_right:
        ins = _pad_insights(spec, 3)
        kpis = _pad_kpis(spec, 1)
        lx, ly, lw, lh = reg.x(0.40), reg.y(1.48), reg.w(4.10), reg.h(5.26)
        if show_l2:
            _draw_rounded_box(draw, lx, ly, lw, lh, fill_hex="#F4F5F7", border_hex="#E2E8F0", border_px=1, radius=0.05)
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
            if show_l2:
                _draw_polygon(draw, pts, sec_colors[s_i], "#FFFFFF", 2)
            mid_ang = math.radians((a0 + a1) * 0.5)
            mr = (outer_r + inner_r) * 0.5
            _p_circle_badge(draw, cx + mr * math.cos(mid_ang), cy + mr * math.sin(mid_ang), 0.42, sec_colors[s_i], f"0{s_i + 1}", ea_font, latin_font, show_l2, show_l3)
        if show_l2:
            hr = inner_r - 0.06
            draw.ellipse([_px(cx - hr), _px(cy - hr), _px(cx + hr), _px(cy + hr)], fill=(255, 255, 255), outline=hex_to_rgb(pal.s1), width=2)
        if show_l3:
            _draw_text_box(draw, cx - (inner_r - 0.14), cy - 0.35, (inner_r - 0.14) * 2, 0.70, "三大维度\n协同支撑", size_pt=14.0, bold=True, color_hex=pal.s1, align="center", ea_font=ea_font, latin_font=latin_font)

        for idx in range(3):
            _p_soft_panel(draw, reg, 4.72, 1.48 + idx * 1.82, 3.80, 1.62, ins[idx].heading, ins[idx].body, sec_colors[idx], f"0{idx + 1}", ea_font, latin_font, pal.ink, show_l2, show_l3)
        _p_stage_frame(draw, reg, 8.74, 1.48, 4.19, 5.26, "结构与数据实证", pal.s1, ea_font, latin_font, show_l2, show_l3)
        _composite_figure_assets(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_font, latin_font=latin_font)
        draw = ImageDraw.Draw(canvas)
        if show_l2:
            _draw_rounded_box(draw, reg.x(8.86), reg.y(5.72), reg.w(3.95), reg.h(0.90), fill_hex="#F4F5F7", border_hex=pal.s2, border_px=2, radius=0.06)
        if show_l3:
            _draw_text_box(draw, reg.x(8.98), reg.y(5.78), reg.w(3.71), reg.h(0.78), f"{kpis[0].label}：{kpis[0].value}", size_pt=14.5, bold=True, color_hex=pal.s1, align="center", ea_font=ea_font, latin_font=latin_font)

    elif lid == LayoutId.pdf_banner_dualfig_bottom:
        ins = _pad_insights(spec, 4)
        kpis = _pad_kpis(spec, 3)
        bx, by, bw, bh = reg.x(0.40), reg.y(1.48), reg.w(12.53), reg.h(0.64)
        if show_l2:
            _draw_rounded_box(draw, bx, by, bw, bh, fill_hex="#F4F5F7", border_hex="#CBD5E1", border_px=1, radius=0.05)
            draw.rectangle([_px(bx), _px(by), _px(bx + 0.10), _px(by + bh)], fill=hex_to_rgb(pal.s1))
        if show_l3:
            _draw_text_box(draw, bx + 0.22, by + 0.04, bw - 0.34, bh - 0.08, f"{ins[0].heading}：{ins[0].body}", size_pt=14.5, bold=True, color_hex=pal.ink, ea_font=ea_font, latin_font=latin_font)

        _p_stage_frame(draw, reg, 0.40, 2.26, 6.14, 2.82, "核心图谱实证", pal.s1, ea_font, latin_font, show_l2, show_l3, header_h=0.38)
        _composite_figure_assets(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_font, latin_font=latin_font)
        draw = ImageDraw.Draw(canvas)

        rx, ry, rw, rh = reg.x(6.78), reg.y(2.26), reg.w(6.15), reg.h(2.82)
        if show_l2:
            _draw_rounded_box(draw, rx, ry, rw, rh, fill_hex="#FFFFFF", border_hex="#CBD5E1", border_px=2, dashed=True, radius=0.04)
            _draw_rounded_box(draw, rx, ry, rw, 0.38, fill_hex=pal.s2, border_hex=None, radius=0.04)
        if show_l3:
            _draw_text_box(draw, rx + 0.14, ry, rw - 0.28, 0.38, "关键指标定量对照", size_pt=14.5, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_font, latin_font=latin_font)
        for k_i, kpi in enumerate(kpis[:3]):
            ky = ry + 0.50 + k_i * 0.74
            if show_l2:
                _draw_rounded_box(draw, rx + 0.14, ky, rw - 0.28, 0.62, fill_hex="#F4F5F7", border_hex=None, radius=0.05)
            if show_l3:
                _draw_text_box(draw, rx + 0.26, ky + 0.06, (rw - 0.40) * 0.62, 0.50, kpi.label[:14], size_pt=14.0, bold=True, color_hex=pal.ink, ea_font=ea_font, latin_font=latin_font)
                _draw_text_box(draw, rx + 0.26 + (rw - 0.40) * 0.62, ky + 0.06, (rw - 0.40) * 0.36, 0.50, str(kpi.value)[:12], size_pt=16.0, bold=True, color_hex=pal.s1 if k_i == 0 else pal.s2, align="right", ea_font=ea_font, latin_font=latin_font)

        col_w = 4.02
        for b_i in range(3):
            bx0 = 0.40 + b_i * (col_w + 0.235)
            col_c = pal.s1 if b_i != 1 else pal.s2
            _p_soft_panel(draw, reg, bx0, 5.24, col_w, 1.50, ins[b_i + 1].heading, ins[b_i + 1].body, col_c, f"0{b_i + 1}", ea_font, latin_font, pal.ink, show_l2, show_l3)

    elif lid == LayoutId.pdf_center_fig_dual_wings:
        ins = _pad_insights(spec, 4)
        kpis = _pad_kpis(spec, 3)
        for i in range(3):
            _p_soft_panel(draw, reg, 0.40, 1.48 + i * 1.82, 3.45, 1.62, ins[i].heading, ins[i].body, pal.s1, f"0{i + 1}", ea_font, latin_font, pal.ink, show_l2, show_l3)
        _p_stage_frame(draw, reg, 4.05, 1.48, 5.23, 5.26, "中心机制 / 实验全景图", pal.s1, ea_font, latin_font, show_l2, show_l3)
        _composite_figure_assets(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_font, latin_font=latin_font)
        draw = ImageDraw.Draw(canvas)
        for i in range(3):
            ry = reg.y(1.48 + i * 1.82)
            rx, rw, rh = reg.x(9.48), reg.w(3.45), reg.h(1.62)
            if show_l2:
                _draw_rounded_box(draw, rx, ry, rw, rh, fill_hex="#FFFFFF", border_hex="#CBD5E1", border_px=2, dashed=True, radius=0.05)
                draw.rectangle([_px(rx), _px(ry), _px(rx + rw), _px(ry + 0.08)], fill=hex_to_rgb(pal.s2 if i == 1 else pal.s1))
            if show_l3:
                _draw_text_box(draw, rx + 0.14, ry + 0.18, rw - 0.28, 0.56, str(kpis[i].value)[:12], size_pt=20.0, bold=True, color_hex=pal.s1 if i != 1 else pal.s2, align="center", ea_font=ea_font, latin_font=latin_font)
                _draw_text_box(draw, rx + 0.14, ry + 0.80, rw - 0.28, rh - 0.88, kpis[i].label[:24], size_pt=14.0, color_hex=pal.ink, align="center", ea_font=ea_font, latin_font=latin_font)

    elif lid == LayoutId.pdf_radial_4corner_ring:
        ins = _pad_insights(spec, 4)
        kpis = _pad_kpis(spec, 1)
        lx, ly, lw, lh = reg.x(0.40), reg.y(1.48), reg.w(8.25), reg.h(5.26)
        if show_l2:
            _draw_rounded_box(draw, lx, ly, lw, lh, fill_hex="#FFFFFF", border_hex="#E2E8F0", border_px=1, radius=0.05)
        cx, cy = reg.x(4.525), reg.y(4.11)
        corners = [(0.48, 1.58, pal.s1), (5.42, 1.58, pal.s2), (0.48, 4.82, pal.s2), (5.42, 4.82, pal.s1)]
        for i, (bx0, by0, cc) in enumerate(corners):
            if show_l2:
                px0 = reg.x(bx0 + (3.15 if bx0 < 3.0 else 0.0))
                py0 = reg.y(by0 + (1.76 if by0 < 3.0 else 0.06))
                draw.line([_px(px0), _px(py0), _px(cx), _px(cy)], fill=hex_to_rgb(cc), width=2)
            _p_soft_panel(draw, reg, bx0, by0, 3.15, 1.82, ins[i].heading, ins[i].body, cc, f"0{i + 1}", ea_font, latin_font, pal.ink, show_l2, show_l3)
        r_out = min(0.92, reg.w(1.00))
        if show_l2:
            draw.ellipse([_px(cx - r_out), _px(cy - r_out), _px(cx + r_out), _px(cy + r_out)], fill=hex_to_rgb(pal.s1), outline=(255, 255, 255), width=4)
        if show_l3:
            _draw_text_box(draw, cx - r_out * 0.86, cy - 0.39, r_out * 1.72, 0.78, "四维协同\n闭环验证", size_pt=14.5, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_font, latin_font=latin_font)

        _p_stage_frame(draw, reg, 8.88, 1.48, 4.05, 5.26, "机制验证图谱", pal.s1, ea_font, latin_font, show_l2, show_l3)
        _composite_figure_assets(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_font, latin_font=latin_font)
        draw = ImageDraw.Draw(canvas)
        if show_l2:
            _draw_rounded_box(draw, reg.x(9.00), reg.y(5.70), reg.w(3.81), reg.h(0.92), fill_hex="#F4F5F7", border_hex=pal.s1, border_px=2, radius=0.05)
        if show_l3:
            _draw_text_box(draw, reg.x(9.10), reg.y(5.76), reg.w(3.61), reg.h(0.80), f"{kpis[0].label}：{kpis[0].value}", size_pt=14.5, bold=True, color_hex=pal.s1, align="center", ea_font=ea_font, latin_font=latin_font)

    elif lid == LayoutId.pdf_tri_column_fig_cards:
        ins = _pad_insights(spec, 4)
        kpis = _pad_kpis(spec, 2)
        col_w = 4.02
        for c_i in range(2):
            bx0 = 0.40 + c_i * (col_w + 0.235)
            col_c = pal.s1 if c_i == 0 else pal.s2
            _p_stage_frame(draw, reg, bx0, 1.48, col_w, 5.26, ins[c_i].heading[:16], col_c, ea_font, latin_font, show_l2, show_l3, header_h=0.44)
            _p_soft_panel(draw, reg, bx0 + 0.14, 2.06, col_w - 0.28, 1.56, ins[c_i].heading, ins[c_i].body, col_c, f"0{c_i + 1}", ea_font, latin_font, pal.ink, show_l2, show_l3)
            _p_soft_panel(draw, reg, bx0 + 0.14, 3.76, col_w - 0.28, 1.56, ins[c_i + 2].heading, ins[c_i + 2].body, pal.s3, f"0{c_i + 3}", ea_font, latin_font, pal.ink, show_l2, show_l3)
            if show_l2:
                _draw_rounded_box(draw, reg.x(bx0 + 0.14), reg.y(5.48), reg.w(col_w - 0.28), reg.h(1.12), fill_hex=blend_with_white(pal.s4, 0.80), border_hex=col_c, border_px=2, radius=0.05)
            if show_l3:
                _draw_text_box(draw, reg.x(bx0 + 0.24), reg.y(5.54), reg.w(col_w - 0.48), reg.h(1.00), f"{kpis[c_i].label}：{kpis[c_i].value}", size_pt=15.0, bold=True, color_hex=col_c, align="center", ea_font=ea_font, latin_font=latin_font)

        bx2 = 8.91
        _p_stage_frame(draw, reg, bx2, 1.48, col_w, 5.26, "实证图谱输出", pal.s1, ea_font, latin_font, show_l2, show_l3, header_h=0.44)
        _composite_figure_assets(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_font, latin_font=latin_font)
        draw = ImageDraw.Draw(canvas)
        if show_l2:
            _draw_rounded_box(draw, reg.x(bx2 + 0.14), reg.y(5.48), reg.w(col_w - 0.28), reg.h(1.12), fill_hex="#F4F5F7", border_hex=None, radius=0.05)
        if show_l3:
            _draw_text_box(draw, reg.x(bx2 + 0.22), reg.y(5.54), reg.w(col_w - 0.44), reg.h(1.00), (spec.figure_bottom_note or ins[3].body)[:44], size_pt=14.0, color_hex=pal.ink, align="center", ea_font=ea_font, latin_font=latin_font)

    elif lid == LayoutId.pdf_gantt_5yr_matrix:
        ins = _pad_insights(spec, 4)
        gx, gy, gw, gh = reg.x(0.40), reg.y(1.48), reg.w(12.53), reg.h(2.58)
        if show_l2:
            _draw_rounded_box(draw, gx, gy, gw, gh, fill_hex="#FFFFFF", border_hex="#CBD5E1", border_px=2, radius=0.04)
            draw.rectangle([_px(gx), _px(gy), _px(gx + gw), _px(gy + 0.44)], fill=hex_to_rgb(pal.s1))
        cols = ["研究任务与推进节点", "Stage 1", "Stage 2", "Stage 3", "Stage 4", "Stage 5"]
        label_w = gw * 0.28
        stage_w = (gw - label_w) / 5.0
        if show_l3:
            _draw_text_box(draw, gx + 0.14, gy, label_w - 0.20, 0.44, cols[0], size_pt=14.0, bold=True, color_hex="#FFFFFF", ea_font=ea_font, latin_font=latin_font)
            for si, lbl in enumerate(cols[1:]):
                _draw_text_box(draw, gx + label_w + si * stage_w, gy, stage_w, 0.44, lbl, size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_font, latin_font=latin_font)
        spans = [(0, 2, pal.s1), (1, 3, pal.s2), (2, 4, pal.s1), (3, 5, pal.s3)]
        row_h = (gh - 0.48) / 4.0
        for r_i, item in enumerate(ins[:4]):
            ry = gy + 0.46 + r_i * row_h
            if show_l2 and r_i % 2 == 0:
                draw.rectangle([_px(gx + 0.02), _px(ry), _px(gx + gw - 0.02), _px(ry + row_h)], fill=hex_to_rgb("#F4F5F7"))
            if show_l3:
                _draw_text_box(draw, gx + 0.14, ry, label_w - 0.20, row_h, f"0{r_i + 1} · {item.heading[:12]}", size_pt=14.0, bold=True, color_hex=pal.ink, ea_font=ea_font, latin_font=latin_font)
            if show_l2:
                s0, s1, bcol = spans[r_i]
                _draw_rounded_box(draw, gx + label_w + s0 * stage_w + 0.08, ry + 0.09, (s1 - s0) * stage_w - 0.16, row_h - 0.18, fill_hex=bcol, border_hex=None, radius=0.30)

        _p_stage_frame(draw, reg, 0.40, 4.22, 7.15, 2.52, "技术路线与阶段成果验证", pal.s1, ea_font, latin_font, show_l2, show_l3, header_h=0.38)
        _composite_figure_assets(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_font, latin_font=latin_font)
        draw = ImageDraw.Draw(canvas)
        _p_soft_panel(draw, reg, 7.78, 4.22, 5.15, 2.52, "阶段交付与风控", f"{ins[2].body}；{ins[3].body}", pal.s2, "OK", ea_font, latin_font, pal.ink, show_l2, show_l3)

    elif lid == LayoutId.pdf_ascending_4step_timeline:
        ins = _pad_insights(spec, 4)
        kpis = _pad_kpis(spec, 1)
        if show_l2:
            _draw_rounded_box(draw, reg.x(0.40), reg.y(1.48), reg.w(5.80), reg.h(0.56), fill_hex="#F4F5F7", border_hex=pal.s2, border_px=2, radius=0.05)
        if show_l3:
            _draw_text_box(draw, reg.x(0.52), reg.y(1.52), reg.w(5.56), reg.h(0.48), "研究递进路径 · 四阶段跃迁策略", size_pt=14.5, bold=True, color_hex=pal.s1, ea_font=ea_font, latin_font=latin_font)
        col_w = 1.92
        heights = [2.70, 3.35, 4.00, 4.65]
        cols = [pal.s1, pal.s2, pal.s1, pal.s3]
        for idx in range(4):
            bx0 = 0.40 + idx * (col_w + 0.19)
            by0 = 6.74 - heights[idx]
            lx, ty, ww, hh = reg.x(bx0), reg.y(by0), reg.w(col_w), reg.h(heights[idx])
            cc = cols[idx]
            if show_l2:
                _draw_rounded_box(draw, lx, ty, ww, hh, fill_hex="#F4F5F7", border_hex="#CBD5E1", border_px=2, radius=0.05)
                draw.rectangle([_px(lx), _px(ty), _px(lx + ww), _px(ty + 0.42)], fill=hex_to_rgb(cc))
            if show_l3:
                _draw_text_box(draw, lx + 0.06, ty, ww - 0.12, 0.42, f"STEP 0{idx + 1}", size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_font, latin_font=latin_font)
                _draw_text_box(draw, lx + 0.08, ty + 0.52, ww - 0.16, 0.44, ins[idx].heading[:6], size_pt=14.5, bold=True, color_hex=cc, align="center", ea_font=ea_font, latin_font=latin_font)
                _draw_text_box(draw, lx + 0.08, ty + 1.02, ww - 0.16, hh - 1.12, ins[idx].body[:22], size_pt=14.0, color_hex=pal.ink, valign="top", ea_font=ea_font, latin_font=latin_font)
        if show_l2:
            draw.line([_px(reg.x(0.90)), _px(reg.y(3.78)), _px(reg.x(7.60)), _px(reg.y(1.88))], fill=hex_to_rgb(pal.s2), width=4)

        _p_stage_frame(draw, reg, 8.90, 1.48, 4.03, 5.26, "性能跃迁实证图", pal.s1, ea_font, latin_font, show_l2, show_l3)
        _composite_figure_assets(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_font, latin_font=latin_font)
        draw = ImageDraw.Draw(canvas)
        if show_l2:
            _draw_rounded_box(draw, reg.x(9.02), reg.y(5.68), reg.w(3.79), reg.h(0.94), fill_hex="#F4F5F7", border_hex=pal.s1, border_px=2, radius=0.05)
        if show_l3:
            _draw_text_box(draw, reg.x(9.12), reg.y(5.74), reg.w(3.59), reg.h(0.82), f"{kpis[0].label}：{kpis[0].value}", size_pt=14.5, bold=True, color_hex=pal.s1, align="center", ea_font=ea_font, latin_font=latin_font)

    elif lid == LayoutId.pdf_left_hero_fig_right_3stack:
        ins = _pad_insights(spec, 3)
        _p_stage_frame(draw, reg, 0.40, 1.48, 6.55, 5.26, "实验装置 / 反应机理总览", pal.s1, ea_font, latin_font, show_l2, show_l3)
        _composite_figure_assets(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_font, latin_font=latin_font)
        draw = ImageDraw.Draw(canvas)
        if show_l2:
            _draw_rounded_box(draw, reg.x(0.54), reg.y(6.20), reg.w(6.27), reg.h(0.46), fill_hex="#F4F5F7", border_hex=None, radius=0.05)
        if show_l3:
            _draw_text_box(draw, reg.x(0.66), reg.y(6.22), reg.w(6.03), reg.h(0.42), (spec.figure_bottom_note or spec.takeaway)[:36], size_pt=14.0, bold=True, color_hex=pal.s1, ea_font=ea_font, latin_font=latin_font)
        tag_cols = [pal.s1, pal.s2, pal.s3]
        for r_i in range(3):
            ry = reg.y(1.48 + r_i * 1.82)
            rh = reg.h(1.62)
            lx, lw = reg.x(7.18), reg.w(5.75)
            tag_w = max(1.08, lw * 0.21)
            tc = tag_cols[r_i]
            card_x = lx + tag_w + 0.14
            card_w = lw - tag_w - 0.14
            if show_l2:
                _draw_rounded_box(draw, lx, ry, tag_w, rh, fill_hex=tc, border_hex=None, radius=0.08)
                _draw_rounded_box(draw, card_x, ry, card_w, rh, fill_hex="#F4F5F7", border_hex="#CBD5E1", border_px=1, radius=0.05)
            if show_l3:
                _draw_text_box(draw, lx + 0.06, ry + 0.12, tag_w - 0.12, rh - 0.24, ins[r_i].heading[:8], size_pt=15.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_font, latin_font=latin_font)
                _draw_text_box(draw, card_x + 0.16, ry + 0.16, card_w - 0.30, rh - 0.32, ins[r_i].body[:52], size_pt=14.0, color_hex=pal.ink, line_spacing=1.22, ea_font=ea_font, latin_font=latin_font)
