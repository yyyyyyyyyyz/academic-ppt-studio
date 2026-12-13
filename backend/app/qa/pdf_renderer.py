"""1920x1080 High-DPI Pillow Renderer for all 11 Pixel-Faithful PDF Layouts (v10.0).

Mirrors app.builder.pdf_layouts 1-to-1 using the exact same ContentRegion coordinates
and shared polygon vertex generators.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

from PIL import Image, ImageDraw

from ..builder.pdf_layouts import (
    BORDER_SUBTLE,
    DASH_CLR,
    GRAY_BG,
    GRAY_MID,
    INK_DARK,
    INK_MUTED,
    _arc_band_pts,
    _arrow_ribbon_pts,
    _chevron_down_pts,
    _chevron_right_pts,
    _ellipse_pts,
    _pad_insights,
    _pad_kpis,
    _ring_sector_pts,
    _timeline_seg_pts,
)
from ..builder.academic_extras import resolve_body_font_pt, resolve_column_split
from ..builder.v5_layouts import ContentRegion, extract_visual_metric_bars, get_content_region
from ..figure_factory.palettes import ScientificPalette, blend_with_white, hex_to_rgb
from ..schemas.deck_spec import DeckSpec, FigureBoxIn, LayoutId, SlideSpec
from .v5_renderer import (
    _composite_figure_assets,
    _draw_dashed_line,
    _draw_elevated_box,
    _draw_polygon,
    _draw_rounded_box,
    _draw_structured_card_body,
    _draw_text_box,
    _px,
)


def _draw_oval(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    dx: float,
    dy: float,
    fill_hex: Optional[str],
    border_hex: Optional[str] = None,
    border_px: int = 2,
    dashed: bool = False,
) -> None:
    x0, y0 = _px(cx - dx * 0.5), _px(cy - dy * 0.5)
    x1, y1 = _px(cx + dx * 0.5), _px(cy + dy * 0.5)
    fill_rgb = (*hex_to_rgb(fill_hex), 255) if fill_hex else None
    if fill_rgb:
        draw.ellipse([x0, y0, x1, y1], fill=fill_rgb)
    if border_hex and border_px > 0:
        b_rgb = hex_to_rgb(border_hex)
        if dashed:
            for deg in range(0, 360, 12):
                draw.arc([x0, y0, x1, y1], deg, deg + 6, fill=b_rgb, width=border_px)
        else:
            draw.ellipse([x0, y0, x1, y1], outline=b_rgb, width=border_px)


    return f_ok if False else None


def _has_valid_figure_png(spec: SlideSpec) -> bool:
    return bool(
        spec.figure_spec
        and any(a.png_path and Path(a.png_path).is_file() for a in spec.figure_spec.assets)
    )


def _draw_pdf_figure_fallback_pil(
    canvas: Image.Image,
    draw: ImageDraw.ImageDraw,
    spec: SlideSpec,
    pal: ScientificPalette,
    box: FigureBoxIn,
    show_l1: bool,
    show_l2: bool,
    show_l3: bool,
    ea_font: str = "Noto Sans SC",
    latin_font: str = "Inter",
) -> None:
    """Structured native vector visual when a figure-bearing pdf_* slide has no raster PNG asset."""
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
    bar_colors = (P, P_MID, blend_with_white(P, 0.65))
    is_wide = bw >= bh * 1.9
    if is_wide:
        n_c = min(3, max(2, len(bars)))
        cw = (bw - 0.18 * (n_c - 1)) / n_c
        for ci, (blbl, bval, bfrac) in enumerate(bars[:n_c]):
            cx = bx + ci * (cw + 0.18)
            if show_l1 or show_l2:
                _draw_rounded_box(draw, cx, by + 0.06, cw, bh - 0.12, fill_hex=GRAY_BG, border_hex=BORDER_SUBTLE, border_px=1, radius=0.05)
                draw.rectangle([_px(cx + 0.16), _px(by + 0.18), _px(cx + 0.44), _px(by + 0.23)], fill=hex_to_rgb(bar_colors[ci % 3]))
                bar_y = by + bh - 0.44
                _draw_rounded_box(draw, cx + 0.16, bar_y, cw - 0.32, 0.16, fill_hex=GRAY_MID, border_hex=None, radius=0.35)
                _draw_rounded_box(draw, cx + 0.16, bar_y, max(0.28, (cw - 0.32) * bfrac), 0.16, fill_hex=bar_colors[ci % 3], border_hex=None, radius=0.35)
            if show_l3:
                _draw_text_box(draw, cx + 0.16, by + 0.30, cw - 0.32, 0.34, blbl, size_pt=14.0, bold=True, color_hex=INK_DARK, ea_font=ea_font, latin_font=latin_font)
                _draw_text_box(draw, cx + 0.16, by + 0.66, cw - 0.32, 0.44, bval, size_pt=18.0, bold=True, color_hex=P, ea_font=ea_font, latin_font=latin_font)
                _draw_text_box(draw, cx + 0.16, by + 1.14, cw - 0.32, max(0.42, bh - 1.72), ins[ci % len(ins)].body[:38], size_pt=14.0, color_hex=INK_MUTED, line_spacing=1.2, ea_font=ea_font, latin_font=latin_font)
        return

    n_b = min(3, len(bars))
    step = bh / max(n_b, 1)
    for bi, (blbl, bval, bfrac) in enumerate(bars[:n_b]):
        ry = by + bi * step + 0.06
        rh = max(0.68, step - 0.12)
        if show_l1 or show_l2:
            _draw_rounded_box(draw, bx, ry, bw, rh, fill_hex=GRAY_BG if bi % 2 == 0 else P_PALE, border_hex=BORDER_SUBTLE, border_px=1, radius=0.05)
            _draw_rounded_box(draw, bx + 0.16, ry + rh - 0.32, bw - 0.32, 0.16, fill_hex=GRAY_MID, border_hex=None, radius=0.35)
            _draw_rounded_box(draw, bx + 0.16, ry + rh - 0.32, max(0.28, (bw - 0.32) * bfrac), 0.16, fill_hex=bar_colors[bi % 3], border_hex=None, radius=0.35)
        if show_l3:
            _draw_text_box(draw, bx + 0.16, ry + 0.08, bw * 0.60, 0.36, f"0{bi + 1} · {blbl}", size_pt=14.0, bold=True, color_hex=INK_DARK, ea_font=ea_font, latin_font=latin_font)
            _draw_text_box(draw, bx + bw * 0.62, ry + 0.08, bw * 0.38 - 0.16, 0.36, bval, size_pt=14.5, bold=True, color_hex=P, align="right", ea_font=ea_font, latin_font=latin_font)


def _draw_lead_box(
    draw: ImageDraw.ImageDraw,
    reg: ContentRegion,
    bx: float,
    by: float,
    bw: float,
    bh: float,
    text: str,
    ea_f: str,
    lat_f: str,
    accent_hex: str,
    show_l2: bool,
    show_l3: bool,
) -> None:
    lx, ty, ww, hh = reg.x(bx), reg.y(by), reg.w(bw), reg.h(bh)
    if show_l2:
        _draw_rounded_box(draw, lx, ty, ww, hh, fill_hex=GRAY_BG, border_hex=BORDER_SUBTLE, border_px=2, dashed=False, radius=0.04)
        draw.rectangle([_px(lx + 0.02), _px(ty + 0.12), _px(lx + 0.08), _px(ty + max(0.36, hh - 0.12))], fill=hex_to_rgb(accent_hex))
    if show_l3:
        _draw_text_box(
            draw, lx + 0.24, ty + 0.05, ww - 0.40, hh - 0.10,
            text, size_pt=14.5, bold=False, color_hex=INK_DARK,
            align="left", valign="middle", line_spacing=1.24,
            ea_font=ea_f, latin_font=lat_f,
        )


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
    ea_font: str = "Noto Sans SC",
    latin_font: str = "Inter",
) -> None:
    """Render any of the 11 pixel-faithful pdf_* layouts onto the 1920x1080 PIL canvas."""
    reg = get_content_region(spec.header_variant or "nav_tabs")
    lid = spec.layout_id
    P = pal.s1
    P_PALE = blend_with_white(P, 0.88)
    P_MID = blend_with_white(P, 0.42)
    P_SOFT = blend_with_white(P, 0.72)
    P_RING = blend_with_white(P, 0.62)

    # 1. pdf_summary_left2_rightfig (PDF P5)
    if lid == LayoutId.pdf_summary_left2_rightfig:
        ins = _pad_insights(spec, 3)
        kpis = _pad_kpis(spec, 2)
        lead_txt = (spec.takeaway or "").strip() or ins[2].body
        _draw_lead_box(draw, reg, 0.46, 1.24, 12.41, 0.76, lead_txt[:96], ea_font, latin_font, P, show_l2, show_l3)

        p_pale_soft = blend_with_white(P, 0.90)
        b_left, b_lw, b_rx, b_rw = resolve_column_split(0.46, 12.41, spec.column_ratio, default_left_frac=0.466, gap_in=0.22)
        body_pt = resolve_body_font_pt(spec, 14.0)
        for idx, by in enumerate((2.22, 4.74)):
            lx, ty, ww, hh = reg.x(b_left), reg.y(by), reg.w(b_lw), reg.h(2.34)
            tab_w = min(2.70, ww * 0.50)
            tab_h = 0.40
            strip_h = 0.42
            sy = ty + hh - strip_h - 0.02
            val_w = min(1.38, ww * 0.28)
            hl_tag = (ins[idx].highlight or kpis[idx].label or "关键指标")[:10]
            if show_l2:
                _draw_elevated_box(canvas, lx, ty, ww, hh, fill_hex="#FFFFFF", border_hex=BORDER_SUBTLE, border_px=2, radius=0.03)
                draw = ImageDraw.Draw(canvas)
                draw.rectangle([_px(lx), _px(ty), _px(lx + tab_w), _px(ty + tab_h)], fill=hex_to_rgb(P))
                draw.rectangle([_px(lx + 0.02), _px(sy), _px(lx + ww - 0.02), _px(sy + strip_h)], fill=hex_to_rgb(GRAY_BG))
                draw.line([_px(lx + 0.02), _px(sy), _px(lx + ww - 0.02), _px(sy)], fill=hex_to_rgb(BORDER_SUBTLE), width=1)
                _draw_rounded_box(draw, lx + ww - val_w - 0.12, sy + 0.06, val_w, strip_h - 0.12, fill_hex=p_pale_soft, border_hex=None, radius=0.18)
            if show_l3:
                _draw_text_box(draw, lx + 0.10, ty, tab_w - 0.20, tab_h, ins[idx].heading[:12], size_pt=14.5, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_font, latin_font=latin_font)
                _draw_structured_card_body(draw, lx + 0.15, ty + tab_h + 0.10, ww - 0.30, hh - tab_h - strip_h - 0.20, ins[idx].body, size_pt=body_pt, color_hex=INK_DARK, accent_hex=P, valign="middle", line_spacing=1.34, para_space_pt=5.0, max_points=2, max_chars=74, ea_font=ea_font, latin_font=latin_font)
                _draw_text_box(draw, lx + 0.18, sy, ww - val_w - 0.36, strip_h, f"▪ 核心锚点 · {hl_tag}", size_pt=14.0, color_hex=INK_MUTED, ea_font=ea_font, latin_font=latin_font)
                _draw_text_box(draw, lx + ww - val_w - 0.12, sy + 0.04, val_w, strip_h - 0.08, str(kpis[idx].value)[:10], size_pt=14.0, bold=True, color_hex=P, align="center", ea_font=ea_font, latin_font=latin_font)

        fx, fy, fw, fh = reg.x(b_rx), reg.y(2.22), reg.w(b_rw), reg.h(4.86)
        if show_l2:
            _draw_elevated_box(canvas, fx, fy, fw, fh, fill_hex="#FFFFFF", border_hex=BORDER_SUBTLE, border_px=2, radius=0.03)
            draw = ImageDraw.Draw(canvas)
        eff_fb = FigureBoxIn(left=fx + 0.14, top=fy + 0.12, width=max(1.0, fw - 0.28), height=max(1.0, fh - 0.48)) if spec.column_ratio else fig_box
        if _has_valid_figure_png(spec):
            _composite_figure_assets(canvas, draw, spec, pal, eff_fb, show_l1, show_l2, show_l3, ea_font=ea_font, latin_font=latin_font)
        else:
            _draw_pdf_figure_fallback_pil(canvas, draw, spec, pal, eff_fb, show_l1, show_l2, show_l3, ea_font=ea_font, latin_font=latin_font)
        fig_cap = (spec.figure_spec.caption if spec.figure_spec and spec.figure_spec.caption else None) or spec.figure_bottom_note or "图 1  核心机理与定量数据表征"
        if show_l3:
            _draw_text_box(draw, fx + 0.16, fy + fh - 0.32, fw - 0.32, 0.26, fig_cap[:42], size_pt=11.5, color_hex=INK_MUTED, align="center", ea_font=ea_font, latin_font=latin_font)

    # 2. pdf_butterfly_vs (PDF P6)
    elif lid == LayoutId.pdf_butterfly_vs:
        ins = _pad_insights(spec, 6)
        ys = (1.28, 3.24, 5.20)
        card_h = 1.78
        for col_i, bx in enumerate((0.46, 9.01)):
            for row_i, by in enumerate(ys):
                item = ins[col_i * 3 + row_i]
                lx, ty, ww, hh = reg.x(bx), reg.y(by), reg.w(3.86), reg.h(card_h)
                tab_h = 0.38
                if show_l2:
                    _draw_elevated_box(canvas, lx, ty, ww, hh, fill_hex="#FFFFFF", border_hex=BORDER_SUBTLE, border_px=2, radius=0.03)
                    draw = ImageDraw.Draw(canvas)
                    draw.rectangle([_px(lx + 0.01), _px(ty + 0.01), _px(lx + ww - 0.01), _px(ty + tab_h)], fill=hex_to_rgb(P_PALE))
                if show_l3:
                    _draw_text_box(draw, lx + 0.14, ty + 0.01, ww - 0.28, tab_h, item.heading[:12], size_pt=14.5, bold=True, color_hex=P, align="center", ea_font=ea_font, latin_font=latin_font)
                    _draw_structured_card_body(draw, lx + 0.14, ty + tab_h + 0.08, ww - 0.28, hh - tab_h - 0.16, item.body, size_pt=14.0, color_hex=INK_DARK, accent_hex=P, valign="middle", line_spacing=1.30, para_space_pt=4.5, max_points=2, max_chars=56, ea_font=ea_font, latin_font=latin_font)

        cx, cy = reg.x(6.665), reg.y(4.13)
        rx_lobe, ry_lobe, off_x = reg.w(1.18), reg.h(1.42), reg.w(0.64)
        if show_l1 or show_l2:
            _draw_polygon(draw, _arc_band_pts(cx, cy, reg.w(1.68), reg.h(1.88), -136.0, -44.0, thickness=0.024), P_RING)
            _draw_polygon(draw, _arc_band_pts(cx, cy, reg.w(1.68), reg.h(1.88), 44.0, 136.0, thickness=0.024), P_RING)
            for deg in (-136.0, -44.0, 44.0, 136.0):
                a = math.radians(deg)
                _draw_oval(draw, cx + reg.w(1.68) * math.cos(a), cy + reg.h(1.88) * math.sin(a), 0.11, 0.11, P)
            for by in ys:
                my = reg.y(by + card_h * 0.5)
                _draw_dashed_line(draw, _px(reg.x(4.34)), _px(my), _px(reg.x(4.78)), _px(my), hex_to_rgb(DASH_CLR), width=2, dash=6, gap=4)
                _draw_dashed_line(draw, _px(reg.x(8.55)), _px(my), _px(reg.x(8.99)), _px(my), hex_to_rgb(DASH_CLR), width=2, dash=6, gap=4)
            # Soft overlapping translucent lobes
            overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
            od = ImageDraw.Draw(overlay)
            l_poly = [(_px(x), _px(y)) for x, y in _ellipse_pts(cx - off_x, cy, rx_lobe, ry_lobe, steps=36)]
            r_poly = [(_px(x), _px(y)) for x, y in _ellipse_pts(cx + off_x, cy, rx_lobe, ry_lobe, steps=36)]
            od.polygon(l_poly, fill=(*hex_to_rgb("#EFF2F6"), 215), outline=(*hex_to_rgb(BORDER_SUBTLE), 255))
            od.polygon(r_poly, fill=(*hex_to_rgb(P_PALE), 215), outline=(*hex_to_rgb(P_RING), 255))
            canvas.alpha_composite(overlay)
            draw = ImageDraw.Draw(canvas)
            _draw_oval(draw, cx, cy, 0.78, 0.78, "#FFFFFF", border_hex=P, border_px=3)
            _draw_oval(draw, cx, cy, 0.94, 0.94, None, border_hex=P_RING, border_px=2, dashed=True)

        left_side = (spec.kpis[0].label if len(spec.kpis) >= 1 and spec.kpis[0].label else "传统\n现状")[:6]
        right_side = (spec.kpis[1].label if len(spec.kpis) >= 2 and spec.kpis[1].label else "前沿\n范式")[:6]
        if "\n" not in left_side and len(left_side) >= 4:
            left_side = left_side[:2] + "\n" + left_side[2:4]
        if "\n" not in right_side and len(right_side) >= 4:
            right_side = right_side[:2] + "\n" + right_side[2:4]

        if show_l3:
            w_lbl = reg.w(1.04)
            _draw_text_box(draw, cx - reg.w(1.56), cy - 0.44, w_lbl, 0.88, left_side, size_pt=15.0, bold=True, color_hex=INK_DARK, align="center", line_spacing=1.14, ea_font=ea_font, latin_font=latin_font)
            _draw_text_box(draw, cx - 0.36, cy - 0.32, 0.72, 0.64, "VS", size_pt=20.0, bold=True, color_hex=P, align="center", ea_font=ea_font, latin_font=latin_font)
            _draw_text_box(draw, cx + reg.w(0.52), cy - 0.44, w_lbl, 0.88, right_side, size_pt=15.0, bold=True, color_hex=P, align="center", line_spacing=1.14, ea_font=ea_font, latin_font=latin_font)

    # 3. pdf_dual_header_fig_cards (PDF P7)
    elif lid == LayoutId.pdf_dual_header_fig_cards:
        ins = _pad_insights(spec, 4)
        kpis = _pad_kpis(spec, 3)
        lead_txt = (spec.takeaway or "").strip() or "围绕核心科学假设，从基础理论机制突破与工程转化应用两个维度系统阐明本课题的学术价值。"
        _draw_lead_box(draw, reg, 0.46, 1.24, 12.41, 0.66, lead_txt[:94], ea_font, latin_font, P, show_l2, show_l3)

        col_xs = (0.46, 6.83)
        col_w = 6.04
        float_titles = (ins[0].heading[:10] or "理论意义", ins[1].heading[:10] or "实践意义")
        bar_titles = (f"01 · {ins[0].heading[:14]}与学术贡献", f"02 · {ins[1].heading[:14]}与转化路径")

        for ci in range(2):
            lx, ww = reg.x(col_xs[ci]), reg.w(col_w)
            cy, ch = reg.y(2.44), reg.h(4.62)
            bar_h = 0.44
            if show_l2:
                _draw_elevated_box(canvas, lx, cy, ww, ch, fill_hex="#FFFFFF", border_hex=BORDER_SUBTLE, border_px=2, radius=0.03)
                draw = ImageDraw.Draw(canvas)
                draw.rectangle([_px(lx), _px(cy), _px(lx + ww), _px(cy + bar_h)], fill=hex_to_rgb(P))
                draw.line([_px(lx + 0.22), _px(reg.y(4.18)), _px(lx + ww - 0.22), _px(reg.y(4.18))], fill=hex_to_rgb(BORDER_SUBTLE), width=2)
            if show_l3:
                _draw_text_box(draw, lx, reg.y(2.00), ww, reg.h(0.36), float_titles[ci], size_pt=16.5, bold=True, color_hex=P, align="center", ea_font=ea_font, latin_font=latin_font)
                _draw_text_box(draw, lx + 0.16, cy, ww - 0.32, bar_h, bar_titles[ci][:22], size_pt=14.5, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_font, latin_font=latin_font)
                _draw_structured_card_body(draw, lx + 0.16, cy + bar_h + 0.10, ww - 0.32, reg.h(1.16), ins[ci].body, size_pt=14.0, color_hex=INK_DARK, accent_hex=P, valign="middle", line_spacing=1.32, para_space_pt=4.5, max_points=2, max_chars=66, ea_font=ea_font, latin_font=latin_font)

        if _has_valid_figure_png(spec):
            _composite_figure_assets(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_font, latin_font=latin_font)
        else:
            _draw_pdf_figure_fallback_pil(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_font, latin_font=latin_font)

        # Right card lower 3-stage translational diagram
        rx, ry, rw, rh = reg.x(7.01), reg.y(4.32), reg.w(5.68), reg.h(2.58)
        row_h = (rh - 0.28) / 3.0
        stages = [
            (ins[2].heading[:8] if len(ins) > 2 else "机理阐明", kpis[0].value, ins[2].body[:28] if len(ins) > 2 else kpis[0].label),
            (ins[3].heading[:8] if len(ins) > 3 else "体系构建", kpis[1].value, ins[3].body[:28] if len(ins) > 3 else kpis[1].label),
            ("转化示范", kpis[2].value, "形成可复制推广的标准化工艺方案"),
        ]
        for si, (st_head, st_val, st_desc) in enumerate(stages):
            sy = ry + si * (row_h + 0.14)
            badge_w = min(1.32, rw * 0.25)
            if show_l1 or show_l2:
                _draw_rounded_box(draw, rx, sy, rw, row_h, fill_hex=GRAY_BG, border_hex=BORDER_SUBTLE, border_px=1, radius=0.08)
                draw.rectangle([_px(rx), _px(sy + 0.08), _px(rx + 0.07), _px(sy + max(0.32, row_h - 0.08))], fill=hex_to_rgb(P))
                _draw_rounded_box(draw, rx + rw - badge_w - 0.10, sy + 0.12, badge_w, max(0.36, row_h - 0.24), fill_hex=P_PALE, border_hex=None, radius=0.20)
            if show_l3:
                _draw_text_box(draw, rx + 0.16, sy + 0.04, rw - badge_w - 0.34, row_h - 0.08, f"{st_head}：{st_desc[:26]}", size_pt=14.0, color_hex=INK_DARK, line_spacing=1.10, ea_font=ea_font, latin_font=latin_font)
                _draw_text_box(draw, rx + rw - badge_w - 0.10, sy + 0.10, badge_w, max(0.36, row_h - 0.20), str(st_val)[:10], size_pt=14.0, bold=True, color_hex=P, align="center", ea_font=ea_font, latin_font=latin_font)

    # 4. pdf_donut_3sector_right (PDF P9)
    elif lid == LayoutId.pdf_donut_3sector_right:
        ins = _pad_insights(spec, 4)
        top_hl = (spec.takeaway or "").strip() or "围绕核心科学问题，构建目标明确、层层递进的三维研究目标体系"
        if show_l3:
            _draw_text_box(draw, reg.x(0.46), reg.y(1.20), reg.w(12.41), reg.h(0.44), top_hl[:56], size_pt=16.5, bold=True, color_hex=P, align="center", ea_font=ea_font, latin_font=latin_font)

        cx, cy = reg.x(2.42), reg.y(3.92)
        r_scale = min(reg.w(1.0), reg.h(1.0))
        card_ys = (1.84, 3.28, 4.72)
        card_h = 1.28
        wedge_mids = (-38.0, 0.0, 38.0)

        if show_l1 or show_l2:
            _draw_polygon(draw, _ring_sector_pts(cx, cy, 1.50 * r_scale, 1.78 * r_scale, 68.0, 292.0, steps=32), "#ECEFF4")
            _draw_polygon(draw, _ring_sector_pts(cx, cy, 1.04 * r_scale, 1.38 * r_scale, 76.0, 284.0, steps=28), "#F5F7FA")
            for a0, a1, w_col in ((-56.0, -20.0, P_SOFT), (-17.0, 17.0, P), (20.0, 56.0, P_MID)):
                _draw_polygon(draw, _ring_sector_pts(cx, cy, 0.90 * r_scale, 1.72 * r_scale, a0, a1, steps=16), w_col, border_hex="#FFFFFF", border_px=3)
            _draw_oval(draw, cx, cy, 1.66 * r_scale, 1.66 * r_scale, "#FFFFFF", border_hex=P, border_px=4)
            _draw_oval(draw, cx, cy, 1.44 * r_scale, 1.44 * r_scale, None, border_hex=P_SOFT, border_px=2, dashed=True)
            for wi in range(3):
                ang = math.radians(wedge_mids[wi])
                wx, wy = cx + 1.74 * r_scale * math.cos(ang), cy + 1.74 * r_scale * math.sin(ang)
                tx, ty, mx = reg.x(5.10), reg.y(card_ys[wi] + card_h * 0.5), reg.x(4.56)
                _draw_dashed_line(draw, _px(wx), _px(wy), _px(mx), _px(ty), hex_to_rgb("#94A3B8"), width=2, dash=5, gap=4)
                _draw_dashed_line(draw, _px(mx), _px(ty), _px(tx), _px(ty), hex_to_rgb("#94A3B8"), width=2, dash=5, gap=4)
                _draw_oval(draw, tx, ty, 0.11, 0.11, P)

        if show_l3:
            _draw_text_box(draw, cx - 0.66 * r_scale, cy - 0.44 * r_scale, 1.32 * r_scale, 0.88 * r_scale, "总研究\n目标", size_pt=16.5, bold=True, color_hex=P, align="center", line_spacing=1.12, ea_font=ea_font, latin_font=latin_font)

        for ci, by in enumerate(card_ys):
            lx, ty, ww, hh = reg.x(5.12), reg.y(by), reg.w(7.75), reg.h(card_h)
            rib_w, rib_h = min(2.65, ww * 0.38), 0.38
            if show_l2:
                _draw_elevated_box(canvas, lx, ty, ww, hh, fill_hex="#FFFFFF", border_hex=BORDER_SUBTLE, border_px=2, radius=0.03)
                draw = ImageDraw.Draw(canvas)
                _draw_polygon(draw, _arrow_ribbon_pts(lx, ty, rib_w, rib_h, tip=0.16), P)
            if show_l3:
                _draw_text_box(draw, lx + 0.12, ty, rib_w - 0.26, rib_h, f"目标 {ci + 1} · {ins[ci].heading[:8]}", size_pt=14.0, bold=True, color_hex="#FFFFFF", ea_font=ea_font, latin_font=latin_font)
                _draw_structured_card_body(draw, lx + 0.22, ty + rib_h + 0.08, ww - 0.44, hh - rib_h - 0.16, ins[ci].body, size_pt=14.0, color_hex=INK_DARK, accent_hex=P, valign="middle", line_spacing=1.30, para_space_pt=4.0, max_points=2, max_chars=66, ea_font=ea_font, latin_font=latin_font)

        bx, by, bw, bh = reg.x(0.46), reg.y(6.20), reg.w(12.41), reg.h(0.84)
        if show_l2:
            _draw_rounded_box(draw, bx, by, bw, bh, fill_hex=GRAY_BG, border_hex=BORDER_SUBTLE, border_px=1, radius=0.03)
            draw.rectangle([_px(bx + 0.02), _px(by + 0.10), _px(bx + 0.09), _px(by + bh - 0.10)], fill=hex_to_rgb(P))
        if show_l3:
            bot_txt = (spec.bottom_banner or {}).get("text") or ins[3].body
            _draw_text_box(draw, bx + 0.22, by + 0.06, bw - 0.38, bh - 0.12, f"综合目标：{bot_txt[:78]}", size_pt=14.0, color_hex=INK_DARK, line_spacing=1.16, ea_font=ea_font, latin_font=latin_font)

    # 5. pdf_banner_dualfig_bottom (PDF P10)
    elif lid == LayoutId.pdf_banner_dualfig_bottom:
        ins = _pad_insights(spec, 3)
        bx, by, bw, bh = reg.x(0.46), reg.y(1.24), reg.w(12.41), reg.h(0.56)
        if show_l2:
            _draw_rounded_box(draw, bx, by, bw, bh, fill_hex=P, border_hex=None, radius=0.04)
            _draw_elevated_box(canvas, reg.x(0.46), reg.y(1.94), reg.w(12.41), reg.h(3.20), fill_hex="#FFFFFF", border_hex=BORDER_SUBTLE, border_px=2, radius=0.03)
            draw = ImageDraw.Draw(canvas)
            _draw_rounded_box(draw, reg.x(0.46), reg.y(5.28), reg.w(12.41), reg.h(1.78), fill_hex=GRAY_BG, border_hex=BORDER_SUBTLE, border_px=1, dashed=False, radius=0.03)
        if show_l3:
            banner_txt = (spec.takeaway or "").strip() or ins[0].heading
            _draw_text_box(draw, bx + 0.20, by, bw - 0.40, bh, banner_txt[:54], size_pt=15.5, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_font, latin_font=latin_font)

        if _has_valid_figure_png(spec):
            _composite_figure_assets(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_font, latin_font=latin_font)
        else:
            _draw_pdf_figure_fallback_pil(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_font, latin_font=latin_font)

        for ci, cx_b in enumerate((0.64, 7.05)):
            cx, cy, cw, ch = reg.x(cx_b), reg.y(5.44), reg.w(5.64), reg.h(1.46)
            if show_l2:
                _draw_rounded_box(draw, cx, cy, cw, ch, fill_hex="#FFFFFF", border_hex=BORDER_SUBTLE, border_px=1, radius=0.04)
                draw.rectangle([_px(cx + 0.02), _px(cy + 0.12), _px(cx + 0.08), _px(cy + ch - 0.12)], fill=hex_to_rgb(P))
            if show_l3:
                _draw_text_box(draw, cx + 0.22, cy + 0.08, cw - 0.36, 0.34, f"0{ci + 1} · {ins[ci].heading[:14]}", size_pt=14.5, bold=True, color_hex=P, ea_font=ea_font, latin_font=latin_font)
                _draw_structured_card_body(draw, cx + 0.22, cy + 0.44, cw - 0.40, ch - 0.52, ins[ci].body, size_pt=14.0, color_hex=INK_DARK, accent_hex=P, valign="middle", line_spacing=1.28, para_space_pt=4.0, max_points=2, max_chars=58, ea_font=ea_font, latin_font=latin_font)
        if show_l2:
            draw.line([_px(reg.x(6.665)), _px(reg.y(5.68)), _px(reg.x(6.665)), _px(reg.y(6.66))], fill=hex_to_rgb(BORDER_SUBTLE), width=2)

    # 6. pdf_center_fig_dual_wings (PDF P13)
    elif lid == LayoutId.pdf_center_fig_dual_wings:
        ins = _pad_insights(spec, 4)
        wing_titles = ("理论基础与机制推演", "实验验证与量化支撑")
        for wi, bx in enumerate((0.46, 9.05)):
            lx, ty, ww, hh = reg.x(bx), reg.y(1.28), reg.w(3.82), reg.h(5.76)
            pill_w = min(2.75, ww - 0.36)
            pill_x, pill_y, pill_h = lx + (ww - pill_w) * 0.5, ty + 0.14, 0.42
            if show_l2:
                _draw_elevated_box(canvas, lx, ty, ww, hh, fill_hex="#FFFFFF", border_hex=BORDER_SUBTLE, border_px=2, radius=0.03)
                draw = ImageDraw.Draw(canvas)
                _draw_rounded_box(draw, pill_x, pill_y, pill_w, pill_h, fill_hex=P, border_hex=None, radius=0.22)
            if show_l3:
                _draw_text_box(draw, pill_x + 0.08, pill_y, pill_w - 0.16, pill_h, wing_titles[wi], size_pt=14.5, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_font, latin_font=latin_font)
            for bi, sub_by in enumerate((2.00, 4.52)):
                item = ins[wi * 2 + bi]
                sx, sy, sw, sh = lx + 0.16, reg.y(sub_by), ww - 0.32, reg.h(2.34)
                if show_l2:
                    _draw_rounded_box(draw, sx, sy, sw, sh, fill_hex=GRAY_BG, border_hex=BORDER_SUBTLE, border_px=1, radius=0.04)
                    draw.line([_px(sx + 0.18), _px(sy + 0.48), _px(sx + sw - 0.18), _px(sy + 0.48)], fill=hex_to_rgb(BORDER_SUBTLE), width=1)
                if show_l3:
                    _draw_text_box(draw, sx + 0.18, sy + 0.10, sw - 0.36, 0.36, item.heading[:14], size_pt=14.5, bold=True, color_hex=P, ea_font=ea_font, latin_font=latin_font)
                    _draw_structured_card_body(draw, sx + 0.14, sy + 0.56, sw - 0.28, sh - 0.66, item.body, size_pt=14.0, color_hex=INK_DARK, accent_hex=P, valign="top", line_spacing=1.38, para_space_pt=5.0, max_points=2, max_chars=58, ea_font=ea_font, latin_font=latin_font)

        cx, cy, cw, ch = reg.x(4.48), reg.y(1.28), reg.w(4.37), reg.h(5.76)
        if show_l2:
            _draw_rounded_box(draw, cx, cy, cw, ch, fill_hex=GRAY_BG, border_hex=BORDER_SUBTLE, border_px=1, radius=0.04)
            _draw_rounded_box(draw, reg.x(4.60), reg.y(1.84), reg.w(4.13), reg.h(5.06), fill_hex="#FFFFFF", border_hex=BORDER_SUBTLE, border_px=1, dashed=False, radius=0.03)
        if show_l3:
            _draw_text_box(draw, cx + 0.14, cy + 0.10, cw - 0.28, 0.38, "理论与实验验证图谱", size_pt=15.0, bold=True, color_hex=P, align="center", ea_font=ea_font, latin_font=latin_font)
        if _has_valid_figure_png(spec):
            _composite_figure_assets(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_font, latin_font=latin_font)
        else:
            _draw_pdf_figure_fallback_pil(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_font, latin_font=latin_font)

    # 7. pdf_radial_4corner_ring (PDF P14)
    elif lid == LayoutId.pdf_radial_4corner_ring:
        ins = _pad_insights(spec, 4)
        cx, cy = reg.x(6.665), reg.y(4.16)
        r_sc = min(reg.w(1.0), reg.h(1.0))
        corners = [
            (0.46, 1.32, -1.42, -1.22, True),
            (8.81, 1.32, 1.42, -1.22, False),
            (0.46, 4.40, -1.42, 1.22, True),
            (8.81, 4.40, 1.42, 1.22, False),
        ]
        node_d = 0.62 * r_sc

        if show_l1 or show_l2:
            _draw_oval(draw, cx, cy, 2.96 * r_sc, 2.96 * r_sc, None, border_hex=DASH_CLR, border_px=2, dashed=True)
            _draw_oval(draw, cx, cy, 2.26 * r_sc, 2.26 * r_sc, P)
            _draw_oval(draw, cx, cy, 1.54 * r_sc, 1.54 * r_sc, "#FFFFFF")

        for ci, (cbx, cby, ndx, ndy, is_left) in enumerate(corners):
            nx, ny = cx + reg.w(ndx), cy + reg.h(ndy)
            edge_x = reg.x(cbx + 4.06) if is_left else reg.x(cbx)
            spoke_ang = math.atan2(ny - cy, nx - cx)
            sx0, sy0 = cx + 1.14 * r_sc * math.cos(spoke_ang), cy + 1.14 * r_sc * math.sin(spoke_ang)

            lx, ty, ww = reg.x(cbx), reg.y(cby), reg.w(4.06)
            card_y, card_h = reg.y(cby + 0.46), reg.h(2.10)
            bar_x = lx if is_left else (lx + ww - 0.84)

            foot_h = 0.40
            fy_line = card_y + card_h - foot_h - 0.04
            hl_c = (ins[ci].highlight or f"关键阶段 0{ci + 1}")[:10]
            if show_l2:
                draw.rectangle([_px(bar_x), _px(ty + reg.h(0.39)), _px(bar_x + 0.84), _px(ty + reg.h(0.39) + 0.04)], fill=hex_to_rgb(P_RING))
                _draw_rounded_box(draw, lx, card_y, ww, card_h, fill_hex=GRAY_BG, border_hex=BORDER_SUBTLE, border_px=1, radius=0.03)
                draw.line([_px(lx + 0.16), _px(fy_line), _px(lx + ww - 0.16), _px(fy_line)], fill=hex_to_rgb(BORDER_SUBTLE), width=1)
            if show_l1 or show_l2:
                _draw_dashed_line(draw, _px(sx0), _px(sy0), _px(nx), _px(ny), hex_to_rgb("#94A3B8"), width=2, dash=5, gap=4)
                _draw_dashed_line(draw, _px(nx), _px(ny), _px(edge_x), _px(ny), hex_to_rgb("#94A3B8"), width=2, dash=5, gap=4)
                _draw_oval(draw, edge_x, ny, 0.11, 0.11, P)
                _draw_oval(draw, nx, ny, node_d, node_d, "#ECEFF4", border_hex=P, border_px=3)
            if show_l3:
                _draw_text_box(draw, nx - node_d * 0.5, ny - node_d * 0.5, node_d, node_d, f"0{ci + 1}", size_pt=15.0, bold=True, color_hex=P, align="center", ea_font=ea_font, latin_font=latin_font)
                _draw_text_box(draw, lx, ty, ww, reg.h(0.38), ins[ci].heading[:14], size_pt=15.5, bold=True, color_hex=P, align="left" if is_left else "right", ea_font=ea_font, latin_font=latin_font)
                _draw_structured_card_body(draw, lx + 0.14, card_y + 0.10, ww - 0.28, card_h - foot_h - 0.20, ins[ci].body, size_pt=14.0, color_hex=INK_DARK, accent_hex=P, valign="middle", line_spacing=1.30, para_space_pt=4.5, max_points=2, max_chars=58, ea_font=ea_font, latin_font=latin_font)
                _draw_text_box(draw, lx + 0.16, fy_line + 0.02, ww - 0.32, foot_h - 0.02, f"▪ 核心锚点 · {hl_c}", size_pt=14.0, bold=True, color_hex=P, align="left" if is_left else "right", ea_font=ea_font, latin_font=latin_font)

        if show_l3:
            _draw_text_box(draw, cx - 0.68 * r_sc, cy - 0.46 * r_sc, 1.36 * r_sc, 0.92 * r_sc, "研究\n思路", size_pt=19.0, bold=True, color_hex=P, align="center", line_spacing=1.10, ea_font=ea_font, latin_font=latin_font)

    # 8. pdf_tri_column_fig_cards (PDF P19)
    elif lid == LayoutId.pdf_tri_column_fig_cards:
        ins = _pad_insights(spec, 4)
        kpis = _pad_kpis(spec, 3)
        col_xs = (0.46, 4.71, 8.96)
        col_w, bar_h = 3.91, 0.48
        default_cols = ("技术创新", "理论创新", "应用示范")

        for ci, bx in enumerate(col_xs):
            lx, ty, ww, hh = reg.x(bx), reg.y(1.28), reg.w(col_w), reg.h(5.78)
            if show_l2:
                _draw_elevated_box(canvas, lx, ty, ww, hh, fill_hex="#FFFFFF", border_hex=BORDER_SUBTLE, border_px=2, radius=0.03)
                draw = ImageDraw.Draw(canvas)
                draw.rectangle([_px(lx), _px(ty), _px(lx + ww), _px(ty + bar_h)], fill=hex_to_rgb(P))
                draw.line([_px(lx + 0.20), _px(reg.y(3.94)), _px(lx + ww - 0.20), _px(reg.y(3.94))], fill=hex_to_rgb(BORDER_SUBTLE), width=2)
            if show_l3:
                _draw_text_box(draw, lx + 0.12, ty, ww - 0.24, bar_h, ins[ci].heading[:10] or default_cols[ci], size_pt=15.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_font, latin_font=latin_font)
                _draw_structured_card_body(draw, lx + 0.14, ty + bar_h + 0.12, ww - 0.28, reg.h(1.90), ins[ci].body, size_pt=14.0, color_hex=INK_DARK, accent_hex=P, valign="middle", line_spacing=1.34, para_space_pt=5.0, max_points=2, max_chars=58, ea_font=ea_font, latin_font=latin_font)

        if _has_valid_figure_png(spec):
            _composite_figure_assets(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_font, latin_font=latin_font)
        else:
            _draw_pdf_figure_fallback_pil(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_font, latin_font=latin_font)

        # Col 2 Lower Visual: Horizontal Metric Bars
        c2x, c2y, c2w, c2h = reg.x(4.85), reg.y(4.10), reg.w(3.63), reg.h(2.78)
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
            if show_l1 or show_l2:
                _draw_rounded_box(draw, c2x, by_row + 0.40, c2w, 0.22, fill_hex=GRAY_MID, border_hex=None, radius=0.40)
                _draw_rounded_box(draw, c2x, by_row + 0.40, max(0.32, c2w * bfrac), 0.22, fill_hex=bar_colors[bi], border_hex=None, radius=0.40)
            if show_l3:
                _draw_text_box(draw, c2x, by_row, c2w * 0.62, 0.34, blbl, size_pt=14.0, color_hex=INK_DARK, ea_font=ea_font, latin_font=latin_font)
                _draw_text_box(draw, c2x + c2w * 0.62, by_row, c2w * 0.38, 0.34, bval, size_pt=14.0, bold=True, color_hex=P, align="right", ea_font=ea_font, latin_font=latin_font)

        # Col 3 Lower Visual: 3-Step Summary (derived from slide insights, zero fake chemistry text or thick arrows)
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
            if show_l2:
                _draw_rounded_box(draw, c3x, sy, c3w, box_h, fill_hex="#FFFFFF" if si < 2 else P_PALE, border_hex=BORDER_SUBTLE if si < 2 else blend_with_white(P, 0.55), border_px=1, radius=0.04)
                if si < 2:
                    draw.line([_px(c3x + c3w * 0.5), _px(sy + box_h + 0.04), _px(c3x + c3w * 0.5), _px(sy + box_h + gap_v - 0.04)], fill=hex_to_rgb(P), width=2)
            if show_l3:
                _draw_text_box(draw, c3x + 0.12, sy, c3w - 0.24, box_h, f"{snum} · {stxt}", size_pt=14.0, bold=(si == 2), color_hex=P if si == 2 else INK_DARK, ea_font=ea_font, latin_font=latin_font)

    # 9. pdf_gantt_5yr_matrix (PDF P21)
    elif lid == LayoutId.pdf_gantt_5yr_matrix:
        ins = _pad_insights(spec, 4)
        P_BDR = blend_with_white(P, 0.58)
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

        if show_l2:
            _draw_rounded_box(draw, reg.x(0.46), reg.y(1.28), reg.w(1.74), reg.h(0.52), fill_hex=GRAY_BG, border_hex=BORDER_SUBTLE, border_px=1, radius=0.06)
        if show_l3:
            _draw_text_box(draw, reg.x(0.46), reg.y(1.28), reg.w(1.74), reg.h(0.52), "研究模块", size_pt=14.5, bold=True, color_hex=P, align="center", ea_font=ea_font, latin_font=latin_font)

        col_step, col_w, row_step, row_h = 2.12, 2.04, 1.28, 1.16
        for ci in range(5):
            cx, cy, cw, ch = reg.x(2.30 + ci * col_step), reg.y(1.28), reg.w(col_w), reg.h(0.52)
            if show_l1 or show_l2:
                _draw_rounded_box(draw, cx, cy, cw, ch, fill_hex=P, border_hex=None, radius=0.14)
                draw.rectangle([_px(cx), _px(cy + ch * 0.55), _px(cx + cw), _px(cy + ch)], fill=hex_to_rgb(P))
            if show_l3:
                _draw_text_box(draw, cx, cy, cw, ch, years[ci], size_pt=15.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_font, latin_font=latin_font)

        for ri in range(4):
            ry, rh = reg.y(1.94 + ri * row_step), reg.h(row_h)
            lx, lw = reg.x(0.46), reg.w(1.74)
            if show_l2:
                _draw_rounded_box(draw, lx, ry, lw, rh, fill_hex=GRAY_BG, border_hex=BORDER_SUBTLE, border_px=1, radius=0.04)
                draw.rectangle([_px(lx), _px(ry + 0.14), _px(lx + 0.06), _px(ry + rh - 0.14)], fill=hex_to_rgb(P))
            if show_l3:
                _draw_text_box(draw, lx + 0.10, ry, lw - 0.16, rh, row_labels[ri], size_pt=14.5, bold=True, color_hex=P, align="center", ea_font=ea_font, latin_font=latin_font)

            if show_l1 or show_l2:
                for ci in range(5):
                    cx, cw = reg.x(2.30 + ci * col_step), reg.w(col_w)
                    _draw_rounded_box(draw, cx, ry, cw, rh, fill_hex="#FFFFFF", border_hex=DASH_CLR, border_px=2, dashed=True, radius=0.0)

            span_x = reg.x(2.34 + ri * col_step)
            span_w = reg.w(col_step + col_w - 0.08)
            is_last = (ri == 3)
            if show_l1 or show_l2:
                _draw_rounded_box(draw, span_x, ry + 0.10, span_w, rh - 0.20, fill_hex=P if is_last else P_PALE, border_hex=None if is_last else P_BDR, border_px=0 if is_last else 2, radius=0.06)
                if not is_last:
                    draw.rectangle([_px(span_x), _px(ry + 0.10), _px(span_x + 0.08), _px(ry + rh - 0.10)], fill=hex_to_rgb(P))
            if show_l3:
                _draw_text_box(draw, span_x + 0.18, ry + 0.14, span_w - 0.30, rh - 0.28, tasks[ri], size_pt=14.0, bold=is_last, color_hex="#FFFFFF" if is_last else INK_DARK, line_spacing=1.18, ea_font=ea_font, latin_font=latin_font)

    # 10. pdf_ascending_4step_timeline (PDF P22)
    elif lid == LayoutId.pdf_ascending_4step_timeline:
        ins = _pad_insights(spec, 4)
        kpis = _pad_kpis(spec, 4)
        seg_colors = (blend_with_white(P, 0.72), blend_with_white(P, 0.48), blend_with_white(P, 0.24), P)
        dates = [(kpis[i].value if i < len(kpis) and len(str(kpis[i].value)) <= 10 else f"阶段 0{i + 1}") for i in range(4)]
        if any(ch in str(dates[0]) for ch in ("%", "x", "<", ">")):
            dates = [
                (spec.kpis[i].value if i < len(spec.kpis or []) and spec.kpis[i].value else f"阶段 0{i + 1}")
                for i in range(4)
            ]

        bar_y, bar_h = reg.y(5.92), reg.h(0.48)
        seg_w = reg.w(12.41) / 4.0
        if show_l1 or show_l2:
            for si in range(4):
                sx = reg.x(0.46) + si * seg_w
                pts = _timeline_seg_pts(sx - (0.04 if si > 0 else 0.0), bar_y, seg_w + (0.04 if si > 0 else 0.0), bar_h, notch_left=(si > 0), tip_right=True, depth=0.18)
                _draw_polygon(draw, pts, seg_colors[si], border_hex="#FFFFFF", border_px=2)

        card_tops = (2.76, 2.28, 1.80, 1.32)
        card_hs = (2.36, 2.52, 2.68, 2.84)
        card_w_b, step_x_b = 2.88, 3.176

        for ci in range(4):
            lx, ww = reg.x(0.46 + ci * step_x_b), reg.w(card_w_b)
            ty, hh = reg.y(card_tops[ci]), reg.h(card_hs[ci])
            cx_c = lx + ww * 0.5
            is_final = (ci == 3)

            if show_l1 or show_l2:
                _draw_dashed_line(draw, _px(cx_c), _px(ty + hh + 0.04), _px(cx_c), _px(bar_y + bar_h * 0.5), hex_to_rgb(P if is_final else "#94A3B8"), width=2, dash=6, gap=4)
                _draw_oval(draw, cx_c, bar_y + bar_h * 0.5, 0.26, 0.26, "#FFFFFF", border_hex=P, border_px=3)
                _draw_oval(draw, cx_c, bar_y + bar_h * 0.5, 0.12, 0.12, P)
            if show_l2:
                if is_final:
                    _draw_elevated_box(canvas, lx, ty, ww, hh, fill_hex=P, border_hex=None, border_px=0, radius=0.04)
                    draw = ImageDraw.Draw(canvas)
                else:
                    _draw_rounded_box(draw, lx, ty, ww, hh, fill_hex=GRAY_BG, border_hex=BORDER_SUBTLE, border_px=2, dashed=False, radius=0.04)
                draw.line([_px(lx + 0.18), _px(ty + 0.62), _px(lx + ww - 0.18), _px(ty + 0.62)], fill=hex_to_rgb(blend_with_white(P, 0.50) if is_final else BORDER_SUBTLE), width=2)
            if show_l3:
                _draw_text_box(draw, lx + 0.18, ty + 0.14, ww - 0.36, 0.40, f"0{ci + 1} · {ins[ci].heading[:6]}", size_pt=14.5, bold=True, color_hex="#FFFFFF" if is_final else P, ea_font=ea_font, latin_font=latin_font)
                _draw_structured_card_body(draw, lx + 0.13, ty + 0.72, ww - 0.26, hh - 0.86, ins[ci].body, size_pt=14.0, color_hex=INK_DARK, accent_hex=P, on_dark=is_final, valign="middle", line_spacing=1.32, para_space_pt=5.0, max_points=2, max_chars=52, ea_font=ea_font, latin_font=latin_font)
                _draw_text_box(draw, lx, reg.y(6.54), ww, reg.h(0.44), dates[ci], size_pt=15.0, bold=True, color_hex=P, align="center", ea_font=ea_font, latin_font=latin_font)

    # 11. pdf_left_hero_fig_right_3stack (PDF P27)
    elif lid == LayoutId.pdf_left_hero_fig_right_3stack:
        ins = _pad_insights(spec, 3)
        b_left, b_lw, b_rx, b_rw = resolve_column_split(0.46, 12.41, spec.column_ratio, default_left_frac=0.517, gap_in=0.30)
        body_pt = resolve_body_font_pt(spec, 14.0)
        fx, fy, fw, fh = reg.x(b_left), reg.y(1.26), reg.w(b_lw), reg.h(5.78)
        if show_l2:
            _draw_elevated_box(canvas, fx, fy, fw, fh, fill_hex="#FFFFFF", border_hex=BORDER_SUBTLE, border_px=2, radius=0.03)
            draw = ImageDraw.Draw(canvas)
        eff_fb = FigureBoxIn(left=fx + 0.14, top=fy + 0.14, width=max(1.0, fw - 0.28), height=max(1.0, fh - 0.54)) if spec.column_ratio else fig_box
        if _has_valid_figure_png(spec):
            _composite_figure_assets(canvas, draw, spec, pal, eff_fb, show_l1, show_l2, show_l3, ea_font=ea_font, latin_font=latin_font)
        else:
            _draw_pdf_figure_fallback_pil(canvas, draw, spec, pal, eff_fb, show_l1, show_l2, show_l3, ea_font=ea_font, latin_font=latin_font)
        if show_l3:
            fig_cap = (spec.figure_spec.caption if spec.figure_spec and spec.figure_spec.caption else None) or spec.figure_bottom_note or "图  核心实验表征与统计显著性对比"
            _draw_text_box(draw, fx + 0.16, fy + fh - 0.34, fw - 0.32, 0.28, fig_cap[:40], size_pt=11.5, color_hex=INK_MUTED, align="center", ea_font=ea_font, latin_font=latin_font)

        ys = (1.26, 3.30, 5.34)
        ch_b = 1.70
        for ci, by in enumerate(ys):
            lx, ty, ww, hh = reg.x(b_rx), reg.y(by), reg.w(b_rw), reg.h(ch_b)
            if show_l2:
                _draw_elevated_box(canvas, lx, ty, ww, hh, fill_hex="#FFFFFF" if ci % 2 == 0 else "#FAFBFD", border_hex=BORDER_SUBTLE, border_px=2, radius=0.03)
                draw = ImageDraw.Draw(canvas)
                draw.rectangle([_px(lx + 0.02), _px(ty + 0.12), _px(lx + 0.08), _px(ty + hh - 0.12)], fill=hex_to_rgb(P))
                _draw_rounded_box(draw, lx + 0.18, ty + 0.14, 0.48, 0.34, fill_hex=P_PALE, border_hex=None, radius=0.20)
                if ci < 2:
                    draw.line([_px(lx + ww * 0.5), _px(reg.y(by + ch_b + 0.06)), _px(lx + ww * 0.5), _px(reg.y(by + ch_b + 0.28))], fill=hex_to_rgb(P), width=2)
            if show_l3:
                _draw_text_box(draw, lx + 0.18, ty + 0.14, 0.48, 0.34, f"0{ci + 1}", size_pt=14.0, bold=True, color_hex=P, align="center", ea_font=ea_font, latin_font=latin_font)
                _draw_text_box(draw, lx + 0.76, ty + 0.12, ww - 0.92, 0.38, ins[ci].heading[:16], size_pt=15.0, bold=True, color_hex=P, ea_font=ea_font, latin_font=latin_font)
                _draw_structured_card_body(draw, lx + 0.16, ty + 0.58, ww - 0.30, hh - 0.70, ins[ci].body, size_pt=body_pt, color_hex=INK_DARK, accent_hex=P, valign="middle", line_spacing=1.32, para_space_pt=4.5, max_points=2, max_chars=62, ea_font=ea_font, latin_font=latin_font)
