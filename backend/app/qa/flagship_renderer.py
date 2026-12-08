"""1920x1080 High-DPI Pillow Renderer for Flagship Suites 09 & 10 (26 Bespoke Diagram Layouts).

Mirrors `app.builder.flagship_layouts` 1-to-1 using `app.builder.flagship_geom` coordinates,
with 2x supersampled anti-aliasing on circles, Venn overlaps, annular sectors, isometric cubes,
and 3D pyramids for publication-grade web & export thumbnail sharpness.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from PIL import Image, ImageDraw

from ..builder.academic_extras import detect_best_cell_indices
from ..builder.flagship_geom import (
    FLAGSHIP_THEMES,
    SPINE_W,
    annular_sector_pts,
    chevron_pts,
    consult_tokens,
    dd_dict,
    flagship_fonts,
    get_flagship_figure_box,
    ins_items,
    iso_cube_faces,
    kpi_items,
    parse_pct,
    pyramid_tier_faces,
    regular_poly_pts,
    resolve_flagship_theme,
    spine_tokens,
    stack_cjk_vertical,
    trapezoid_pts,
    u_track_pts,
    windmill_arm_pts,
)
from ..builder.v5_covers import (
    _clean_div_title,
    _closing_fields,
    _cover_meta_fields,
    _parse_part_number,
)
from ..figure_factory.palettes import ScientificPalette, blend_with_white, get_palette, hex_to_rgb
from ..schemas.deck_spec import DeckSpec, FigureBoxIn, LayoutId, SlideSpec, TableData
from .v5_renderer import (
    _composite_figure_assets,
    _draw_dashed_line,
    _draw_elevated_box,
    _draw_rounded_box,
    _draw_text_box,
    _px,
    _split_bilingual,
)


# ---------------------------------------------------------------------------
# 2x Supersampled Anti-Aliased Geometry Primitives
# ---------------------------------------------------------------------------

def _draw_aa_polygon(
    canvas: Image.Image,
    pts_in: Sequence[Tuple[float, float]],
    fill_hex: Optional[str],
    border_hex: Optional[str] = None,
    border_px: float = 1.5,
    alpha: int = 255,
) -> None:
    if not pts_in:
        return
    px_pts = [(_px(x), _px(y)) for x, y in pts_in]
    xs = [p[0] for p in px_pts]
    ys = [p[1] for p in px_pts]
    pad = max(6, int(math.ceil(border_px * 2)) + 4)
    x0 = max(0, min(xs) - pad)
    y0 = max(0, min(ys) - pad)
    x1 = min(1920, max(xs) + pad)
    y1 = min(1080, max(ys) + pad)
    bw, bh = x1 - x0, y1 - y0
    if bw <= 2 or bh <= 2:
        return
    ss = Image.new("RGBA", (bw * 2, bh * 2), (0, 0, 0, 0))
    sd = ImageDraw.Draw(ss)
    local_pts = [((px - x0) * 2, (py - y0) * 2) for px, py in px_pts]
    fill_c = (*hex_to_rgb(fill_hex), alpha) if fill_hex else None
    out_c = (*hex_to_rgb(border_hex), 255) if border_hex and border_px > 0 else None
    if fill_c:
        sd.polygon(local_pts, fill=fill_c)
    if out_c:
        sd.line(local_pts + [local_pts[0]], fill=out_c, width=max(2, int(round(border_px * 2))), joint="curve")
    ds = ss.resize((bw, bh), Image.Resampling.LANCZOS)
    canvas.alpha_composite(ds, dest=(x0, y0))


def _draw_aa_circle(
    canvas: Image.Image,
    cx_in: float,
    cy_in: float,
    r_in: float,
    *,
    fill_hex: Optional[str],
    border_hex: Optional[str] = None,
    border_px: float = 1.5,
    alpha: int = 255,
) -> None:
    cx, cy, r = _px(cx_in), _px(cy_in), max(4, _px(r_in))
    pad = max(6, int(math.ceil(border_px * 2)) + 4)
    x0, y0 = max(0, cx - r - pad), max(0, cy - r - pad)
    x1, y1 = min(1920, cx + r + pad), min(1080, cy + r + pad)
    bw, bh = x1 - x0, y1 - y0
    if bw <= 2 or bh <= 2:
        return
    ss = Image.new("RGBA", (bw * 2, bh * 2), (0, 0, 0, 0))
    sd = ImageDraw.Draw(ss)
    bx0, by0 = (cx - r - x0) * 2, (cy - r - y0) * 2
    bx1, by1 = (cx + r - x0) * 2, (cy + r - y0) * 2
    fill_c = (*hex_to_rgb(fill_hex), alpha) if fill_hex else None
    out_c = (*hex_to_rgb(border_hex), 255) if border_hex and border_px > 0 else None
    sd.ellipse([bx0, by0, bx1, by1], fill=fill_c, outline=out_c, width=max(2, int(round(border_px * 2))) if out_c else 0)
    ds = ss.resize((bw, bh), Image.Resampling.LANCZOS)
    canvas.alpha_composite(ds, dest=(x0, y0))


def _draw_arrow_line(
    draw: ImageDraw.ImageDraw,
    x1_in: float,
    y1_in: float,
    x2_in: float,
    y2_in: float,
    color_hex: str,
    *,
    width: int = 2,
    dashed: bool = False,
    arrow_end: bool = False,
) -> None:
    x1, y1, x2, y2 = _px(x1_in), _px(y1_in), _px(x2_in), _px(y2_in)
    col = hex_to_rgb(color_hex)
    if dashed:
        _draw_dashed_line(draw, x1, y1, x2, y2, col, width=width, dash=10, gap=7)
    else:
        draw.line([x1, y1, x2, y2], fill=col, width=width)
    if arrow_end:
        ang = math.atan2(y2 - y1, x2 - x1)
        ah = 11 + width
        draw.polygon(
            [(x2, y2), (x2 - ah * math.cos(ang - 0.44), y2 - ah * math.sin(ang - 0.44)), (x2 - ah * math.cos(ang + 0.44), y2 - ah * math.sin(ang + 0.44))],
            fill=(*col, 255),
        )


def _draw_head_body(
    draw: ImageDraw.ImageDraw,
    l_in: float,
    t_in: float,
    w_in: float,
    h_in: float,
    *,
    heading: str,
    body: str,
    head_pt: float = 15.0,
    body_pt: float = 14.0,
    head_color: str = "#102A43",
    body_color: str = "#486581",
    align: str = "left",
    ea_font: str = "Noto Sans SC",
    latin_font: str = "Inter",
) -> None:
    hh = min(h_in * 0.48, max(0.32, (head_pt / 72.0) * 1.65))
    _draw_text_box(
        draw, l_in, t_in, w_in, hh, heading,
        size_pt=max(14.0, head_pt), bold=True, color_hex=head_color,
        align=align, valign="top", line_spacing=1.12,
        ea_font=ea_font, latin_font=latin_font,
    )
    if body and h_in - hh > 0.20:
        _draw_text_box(
            draw, l_in, t_in + hh + 0.04, w_in, h_in - hh - 0.04, body,
            size_pt=max(14.0, body_pt), bold=False, color_hex=body_color,
            align=align, valign="top", line_spacing=1.22,
            ea_font=ea_font, latin_font=latin_font,
        )


def _render_fig_or_placeholder_pil(
    canvas: Image.Image,
    draw: ImageDraw.ImageDraw,
    spec: SlideSpec,
    pal: ScientificPalette,
    box: FigureBoxIn,
    show_l1: bool,
    show_l2: bool,
    show_l3: bool,
    *,
    ea_f: str,
    lat_f: str,
) -> ImageDraw.ImageDraw:
    has_png = bool(
        spec.figure_spec
        and any(a.png_path and Path(a.png_path).is_file() for a in spec.figure_spec.assets)
    )
    if has_png:
        _composite_figure_assets(canvas, draw, spec, pal, box, show_l1, show_l2, show_l3, ea_font=ea_f, latin_font=lat_f)
        return ImageDraw.Draw(canvas)
    if show_l1 or show_l2:
        bars = [0.42, 0.64, 0.81, 0.94]
        bw = (box.width - 0.8) / len(bars)
        for bi, frac in enumerate(bars):
            bh = max(0.35, (box.height - 0.9) * frac)
            bx = box.left + 0.35 + bi * (bw + 0.14)
            by = box.top + box.height - 0.35 - bh
            col = pal.s1 if bi == len(bars) - 1 else blend_with_white(pal.s1, 0.55 - bi * 0.12)
            draw.rectangle([_px(bx), _px(by), _px(bx + max(0.25, bw - 0.08)), _px(by + bh)], fill=hex_to_rgb(col))
    return draw


def _draw_spine_rail_pil(
    canvas: Image.Image,
    draw: ImageDraw.ImageDraw,
    pal: ScientificPalette,
    *,
    num_str: str,
    vert_label: str,
    ea_f: str,
    heading_ea: str,
    mono_f: str,
    lat_f: str,
    show_l2: bool = True,
    show_l3: bool = True,
) -> Dict[str, str]:
    tok = spine_tokens(pal)
    if show_l2:
        draw.rectangle([0, 0, _px(SPINE_W), 1080], fill=hex_to_rgb(tok["navy"]))
        draw.rectangle([_px(SPINE_W - 0.05), 0, _px(SPINE_W), 1080], fill=hex_to_rgb(tok["coral"]))
        draw.line([_px(0.24), _px(0.96), _px(SPINE_W - 0.24), _px(0.96)], fill=hex_to_rgb(tok["coral"]), width=2)
    if show_l3:
        _draw_text_box(draw, 0.04, 0.24, SPINE_W - 0.08, 0.62, num_str, size_pt=26.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=mono_f)
        _draw_text_box(draw, 0.08, 1.16, SPINE_W - 0.16, 2.50, stack_cjk_vertical(vert_label, 4), size_pt=16.5, bold=True, color_hex="#FFFFFF", align="center", valign="top", line_spacing=1.22, ea_font=heading_ea, latin_font=lat_f)
        _draw_text_box(draw, 0.04, 6.72, SPINE_W - 0.08, 0.52, f"S.{num_str}", size_pt=11.0, bold=True, color_hex="#CBD5E1", align="center", ea_font=ea_f, latin_font=mono_f)
    return tok


# ---------------------------------------------------------------------------
# Chrome Previews: Cover / TOC / Divider / Closing / Header / Footer
# ---------------------------------------------------------------------------

def render_flagship_cover_preview(
    spec: SlideSpec,
    deck: DeckSpec,
    output_png: Path | str,
    layers: Sequence[str] = ("L1", "L2", "L3"),
) -> Optional[Path]:
    theme = resolve_flagship_theme(deck, spec)
    if theme not in FLAGSHIP_THEMES:
        return None
    pal = get_palette(deck.meta.palette_id)
    ea_f, heading_ea, lat_f, mono_f = flagship_fonts(deck, theme)
    title, subtitle, author, affiliation, advisor, date_str = _cover_meta_fields(spec, deck)
    show_l2, show_l3 = "L2" in layers, "L3" in layers

    if theme == "journal_spine":
        canvas = Image.new("RGBA", (1920, 1080), (*hex_to_rgb("#F7F8FA"), 255))
        draw = ImageDraw.Draw(canvas)
        tok = _draw_spine_rail_pil(canvas, draw, pal, num_str="01", vert_label="论文精读", ea_f=ea_f, heading_ea=heading_ea, mono_f=mono_f, lat_f=lat_f, show_l2=show_l2, show_l3=show_l3)
        if show_l2:
            _draw_text_box(draw, 6.40, 0.28, 6.50, 0.90, "EPIGENETICS", size_pt=48.0, bold=True, color_hex=tok["wm"], align="right", valign="top", ea_font=ea_f, latin_font=lat_f)
            _draw_rounded_box(draw, 1.38, 0.64, 2.75, 0.40, fill_hex=tok["navy"], border_hex=None, radius=0.45)
        if show_l3:
            _draw_text_box(draw, 1.42, 0.64, 2.67, 0.40, (spec.eyebrow or "JOURNAL INSIGHT")[:20], size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=mono_f)
            _draw_text_box(draw, 1.38, 1.24, 7.10, 2.35, title, size_pt=32.0 if len(title) > 20 else 36.0, bold=True, color_hex=tok["navy"], valign="top", line_spacing=1.18, ea_font=heading_ea, latin_font=lat_f)
            if subtitle:
                _draw_text_box(draw, 1.38, 3.68, 6.90, 0.72, subtitle, size_pt=15.5, color_hex=tok["coral"], line_spacing=1.25, ea_font=ea_f, latin_font=lat_f)
        dd = dd_dict(spec)
        tags = list(dd.get("cover_tags") or ["肠脑代谢轴", "短链脂肪酸", "星形胶质细胞", "单细胞多组学"])[:4]
        for idx, tag in enumerate(tags):
            tx = 1.38 + idx * 1.72
            if show_l2:
                _draw_rounded_box(draw, tx, 4.66, 1.60, 0.46, fill_hex="#FFFFFF", border_hex=tok["steel"], border_px=2, radius=0.45)
            if show_l3:
                _draw_text_box(draw, tx + 0.06, 4.66, 1.48, 0.46, str(tag)[:8], size_pt=14.0, bold=True, color_hex=tok["navy"], align="center", ea_font=ea_f, latin_font=lat_f)
        if show_l2:
            draw.line([_px(1.38), _px(5.42), _px(8.20), _px(5.42)], fill=hex_to_rgb(tok["rule"]), width=2)
        focus_q = str(dd.get("cover_question") or "核心机制：代谢底物信号如何经表观重塑跨细胞调控稳态网络？")
        meta_txt = "  ·  ".join([x for x in (f"汇报人：{author}" if author else "", f"导师：{advisor}" if advisor else "", affiliation, date_str) if x])
        if show_l3:
            _draw_text_box(draw, 1.38, 5.56, 6.95, 0.46, focus_q, size_pt=14.5, bold=True, color_hex=tok["ink"], ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 1.38, 6.32, 7.20, 0.46, meta_txt, size_pt=14.0, bold=True, color_hex=tok["navy"], ea_font=ea_f, latin_font=lat_f)
        if show_l2:
            _draw_aa_circle(canvas, 10.68, 3.04, 1.88, fill_hex="#FFFFFF", border_hex=tok["steel"], border_px=2.0)
            _draw_aa_circle(canvas, 10.68, 3.04, 1.40, fill_hex=tok["tint"], border_hex=tok["coral"], border_px=1.6)
            _draw_aa_circle(canvas, 10.68, 3.04, 0.78, fill_hex=tok["navy"], border_hex=None)
            for r_i, (nx, ny) in enumerate([(10.68, 1.18), (12.42, 3.04), (10.68, 4.92), (8.94, 3.04)]):
                _draw_aa_circle(canvas, nx, ny, 0.22, fill_hex=tok["coral"] if r_i == 0 else tok["navy"], border_hex="#FFFFFF", border_px=2.0)
            _draw_elevated_box(canvas, 8.86, 5.42, 3.68, 1.24, fill_hex="#FFFFFF", border_hex=tok["rule"], border_px=1, radius=0.08)
            draw = ImageDraw.Draw(canvas)
        ring_nodes = list(dd.get("cover_nodes") or ["乙酰化修饰", "星形胶质激活", "能量代谢重塑", "突触可塑性"])[:4]
        if show_l3:
            _draw_text_box(draw, 9.94, 2.66, 1.48, 0.76, str(dd.get("cover_hub") or "SCFA\nAXIS"), size_pt=16.5, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=mono_f)
            _draw_text_box(draw, 9.02, 5.56, 3.36, 0.38, "METABOLIC SIGNATURE", size_pt=14.0, bold=True, color_hex=tok["coral"], align="center", ea_font=ea_f, latin_font=mono_f)
            _draw_text_box(draw, 9.02, 6.00, 3.36, 0.50, " · ".join(ring_nodes[:2]), size_pt=14.0, bold=True, color_hex=tok["navy"], align="center", ea_font=ea_f, latin_font=lat_f)
    else:
        tok = consult_tokens(pal)
        canvas = Image.new("RGBA", (1920, 1080), (*hex_to_rgb(tok["bg"]), 255))
        draw = ImageDraw.Draw(canvas)
        if show_l2:
            draw.rectangle([0, 0, 1920, _px(0.14)], fill=hex_to_rgb(tok["cobalt"]))
            _draw_text_box(draw, 4.40, 0.38, 8.48, 1.40, "STRATEGY", size_pt=72.0, bold=True, color_hex=tok["wm"], align="right", ea_font=ea_f, latin_font=lat_f)
            _draw_rounded_box(draw, 0.62, 0.86, 3.42, 0.42, fill_hex=tok["cobalt"], border_hex=None, radius=0.45)
            draw.line([_px(0.62), _px(4.86), _px(8.05), _px(4.86)], fill=hex_to_rgb(tok["cobalt"]), width=3)
        if show_l3:
            _draw_text_box(draw, 0.68, 0.86, 3.30, 0.42, (spec.eyebrow or "STRATEGIC BLUEPRINT")[:26], size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=mono_f)
            _draw_text_box(draw, 0.62, 1.56, 7.45, 2.20, title, size_pt=34.0 if len(title) > 18 else 38.0, bold=True, color_hex=tok["cobalt"], valign="top", line_spacing=1.18, ea_font=ea_f, latin_font=lat_f)
            if subtitle:
                _draw_text_box(draw, 0.62, 3.84, 7.20, 0.80, subtitle, size_pt=16.0, color_hex=tok["muted"], line_spacing=1.28, ea_font=ea_f, latin_font=lat_f)
        kpis = kpi_items(spec, 3) if spec.kpis else [("15.8%", "五年营收 CAGR 目标"), ("+6.4pp", "核心毛利率抬升"), ("3 支柱", "产品·出海·数智协同")]
        for idx, (kv, kl) in enumerate(kpis[:3]):
            kx = 0.62 + idx * 2.52
            if show_l2:
                _draw_elevated_box(canvas, kx, 5.14, 2.34, 1.38, fill_hex=tok["panel"], border_hex=tok["border"], border_px=1, radius=0.06)
                draw = ImageDraw.Draw(canvas)
                draw.rectangle([_px(kx), _px(5.14), _px(kx + 2.34), _px(5.20)], fill=hex_to_rgb(tok["red"] if idx == 2 else tok["cobalt"]))
            if show_l3:
                _draw_head_body(draw, kx + 0.14, 5.30, 2.06, 1.10, heading=kv[:12], body=kl[:16], head_pt=24.0, body_pt=14.0, head_color=tok["red"] if idx == 2 else tok["cobalt"], body_color=tok["muted"], ea_font=ea_f, latin_font=mono_f)
        tower_labels = [("01 · 洞察破局", "行业格局与第一性拆解"), ("02 · 模型诊断", "五力 / SWOT / 增长杠杆"), ("03 · 闭环落地", "KPI 拆解与风险熔断")]
        for ti, (th, tb) in enumerate(tower_labels):
            tx, ty, tw = 8.48 + ti * 0.30, 1.68 + ti * 1.48, 4.22 - ti * 0.30
            if show_l2:
                _draw_elevated_box(canvas, tx, ty, tw, 1.24, fill_hex="#FFFFFF", border_hex=tok["cobalt"] if ti != 1 else tok["red"], border_px=2, radius=0.06)
                draw = ImageDraw.Draw(canvas)
                draw.rectangle([_px(tx), _px(ty), _px(tx + 0.10), _px(ty + 1.24)], fill=hex_to_rgb(tok["cobalt"] if ti != 1 else tok["red"]))
            if show_l3:
                _draw_head_body(draw, tx + 0.24, ty + 0.18, tw - 0.36, 0.90, heading=th, body=tb, head_pt=16.5, body_pt=14.0, head_color=tok["cobalt"] if ti != 1 else tok["red"], body_color=tok["muted"], ea_font=ea_f, latin_font=lat_f)
        meta_c = "  ·  ".join([x for x in (author, affiliation, date_str) if x])
        if show_l3:
            _draw_text_box(draw, 0.62, 6.76, 12.10, 0.42, meta_c, size_pt=14.0, bold=True, color_hex=tok["muted"], ea_font=ea_f, latin_font=lat_f)

    out_p = Path(output_png)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(str(out_p), format="PNG")
    return out_p


def render_flagship_toc_preview(
    spec: SlideSpec,
    deck: DeckSpec,
    output_png: Path | str,
    layers: Sequence[str] = ("L1", "L2", "L3"),
) -> Optional[Path]:
    theme = resolve_flagship_theme(deck, spec)
    if theme not in FLAGSHIP_THEMES:
        return None
    pal = get_palette(deck.meta.palette_id)
    ea_f, heading_ea, lat_f, mono_f = flagship_fonts(deck, theme)
    items = (spec.toc_items or ["研究背景与科学假说|Background", "多组学与实验设计|Design", "核心机制与定量实证|Evidence", "机制闭环与未来展望|Outlook"])[:4]
    pg_nos = [3, 7, 11, 16]
    show_l2, show_l3 = "L2" in layers, "L3" in layers

    if theme == "journal_spine":
        canvas = Image.new("RGBA", (1920, 1080), (*hex_to_rgb("#F7F8FA"), 255))
        draw = ImageDraw.Draw(canvas)
        tok = _draw_spine_rail_pil(canvas, draw, pal, num_str="02", vert_label="内容纲要", ea_f=ea_f, heading_ea=heading_ea, mono_f=mono_f, lat_f=lat_f, show_l2=show_l2, show_l3=show_l3)
        if show_l2:
            _draw_text_box(draw, 7.40, 0.30, 5.45, 0.90, "CONTENTS", size_pt=48.0, bold=True, color_hex=tok["wm"], align="right", ea_font=ea_f, latin_font=lat_f)
            draw.line([_px(1.42), _px(1.62), _px(12.82), _px(1.62)], fill=hex_to_rgb(tok["rule"]), width=2)
        if show_l3:
            _draw_text_box(draw, 1.42, 0.54, 6.50, 0.62, "论文精读与报告脉络", size_pt=28.0, bold=True, color_hex=tok["navy"], ea_font=heading_ea, latin_font=lat_f)
            _draw_text_box(draw, 1.42, 1.18, 8.20, 0.36, spec.takeaway or "由表观现象切入分子通路、定量验证与转化前景", size_pt=14.5, color_hex=tok["muted"], ea_font=ea_f, latin_font=lat_f)
        for idx, raw in enumerate(items):
            cn, en = _split_bilingual(raw, idx)
            ry = 1.88 + idx * 1.24
            if show_l2:
                _draw_elevated_box(canvas, 1.42, ry, 11.40, 1.02, fill_hex="#FFFFFF", border_hex=tok["rule"], border_px=1, radius=0.06)
                draw = ImageDraw.Draw(canvas)
                draw.rectangle([_px(1.42), _px(ry), _px(1.52), _px(ry + 1.02)], fill=hex_to_rgb(tok["coral"] if idx == 2 else tok["navy"]))
                draw.line([_px(2.84), _px(ry + 0.20), _px(2.84), _px(ry + 0.82)], fill=hex_to_rgb(tok["rule"]), width=2)
                _draw_rounded_box(draw, 11.24, ry + 0.28, 1.28, 0.44, fill_hex=tok["tint"], border_hex=None, radius=0.45)
            if show_l3:
                _draw_text_box(draw, 1.68, ry + 0.14, 1.08, 0.72, f"{idx + 1:02d}", size_pt=30.0, bold=True, color_hex=tok["coral"] if idx == 2 else tok["navy"], align="center", ea_font=ea_f, latin_font=mono_f)
                _draw_head_body(draw, 3.06, ry + 0.12, 7.60, 0.78, heading=cn, body=en, head_pt=19.0, body_pt=14.0, head_color=tok["ink"], body_color=tok["muted"], ea_font=heading_ea, latin_font=lat_f)
                _draw_text_box(draw, 11.24, ry + 0.28, 1.28, 0.44, f"P.{pg_nos[idx]:02d}", size_pt=14.0, bold=True, color_hex=tok["navy"], align="center", ea_font=ea_f, latin_font=mono_f)
    else:
        tok = consult_tokens(pal)
        canvas = Image.new("RGBA", (1920, 1080), (*hex_to_rgb(tok["bg"]), 255))
        draw = ImageDraw.Draw(canvas)
        if show_l2:
            draw.rectangle([0, 0, 1920, _px(0.12)], fill=hex_to_rgb(tok["cobalt"]))
            _draw_text_box(draw, 6.20, 0.24, 6.65, 0.92, "AGENDA", size_pt=56.0, bold=True, color_hex=tok["wm"], align="right", ea_font=ea_f, latin_font=lat_f)
            draw.line([_px(0.56), _px(1.48), _px(12.77), _px(1.48)], fill=hex_to_rgb(tok["border"]), width=2)
        if show_l3:
            _draw_text_box(draw, 0.56, 0.42, 7.40, 0.58, "核心议程与框架导航", size_pt=28.0, bold=True, color_hex=tok["cobalt"], ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 0.56, 1.04, 8.40, 0.36, spec.takeaway or "围绕价值创造主线拆解竞争诊断、增长杠杆与落地路线", size_pt=14.5, color_hex=tok["muted"], ea_font=ea_f, latin_font=lat_f)
        for idx, (raw, (bx, by)) in enumerate(zip(items, [(0.56, 1.78), (6.80, 1.78), (0.56, 4.38), (6.80, 4.38)])):
            cn, en = _split_bilingual(raw, idx)
            col = tok["red"] if idx == 2 else tok["cobalt"]
            if show_l2:
                _draw_elevated_box(canvas, bx, by, 5.96, 2.34, fill_hex=tok["panel"] if idx % 2 else "#FFFFFF", border_hex=tok["border"], border_px=1, radius=0.06)
                draw = ImageDraw.Draw(canvas)
                draw.rectangle([_px(bx), _px(by), _px(bx + 5.96), _px(by + 0.08)], fill=hex_to_rgb(col))
                _draw_text_box(draw, bx + 4.10, by + 0.14, 1.66, 0.90, f"0{idx + 1}", size_pt=48.0, bold=True, color_hex=tok["wm"], align="right", ea_font=ea_f, latin_font=mono_f)
                _draw_rounded_box(draw, bx + 0.28, by + 0.28, 1.44, 0.38, fill_hex=col, border_hex=None, radius=0.45)
            if show_l3:
                _draw_text_box(draw, bx + 0.28, by + 0.28, 1.44, 0.38, f"PART 0{idx + 1}", size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=mono_f)
                _draw_head_body(draw, bx + 0.28, by + 0.84, 5.36, 1.24, heading=cn, body=f"{en}  ·  P.{pg_nos[idx]:02d}", head_pt=21.0, body_pt=14.5, head_color=tok["ink"], body_color=tok["muted"], ea_font=ea_f, latin_font=lat_f)

    out_p = Path(output_png)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(str(out_p), format="PNG")
    return out_p


def render_flagship_divider_preview(
    spec: SlideSpec,
    deck: DeckSpec,
    output_png: Path | str,
    layers: Sequence[str] = ("L1", "L2", "L3"),
) -> Optional[Path]:
    theme = resolve_flagship_theme(deck, spec)
    if theme not in FLAGSHIP_THEMES:
        return None
    pal = get_palette(deck.meta.palette_id)
    ea_f, heading_ea, lat_f, mono_f = flagship_fonts(deck, theme)
    p_num = _parse_part_number(spec)
    num_str = f"{p_num:02d}"
    clean_t = _clean_div_title(spec.title)
    sub_txt = (spec.takeaway or "").strip() or f"PART {num_str}"
    show_l2, show_l3 = "L2" in layers, "L3" in layers

    if theme == "journal_spine":
        canvas = Image.new("RGBA", (1920, 1080), (*hex_to_rgb("#F7F8FA"), 255))
        draw = ImageDraw.Draw(canvas)
        tok = _draw_spine_rail_pil(canvas, draw, pal, num_str=f"{spec.slide_no:02d}", vert_label=f"第{p_num}部分", ea_f=ea_f, heading_ea=heading_ea, mono_f=mono_f, lat_f=lat_f, show_l2=show_l2, show_l3=show_l3)
        if show_l2:
            _draw_text_box(draw, 1.56, 1.18, 4.80, 2.20, num_str, size_pt=96.0, bold=True, color_hex=tok["wm"], ea_font=ea_f, latin_font=mono_f)
            _draw_elevated_box(canvas, 1.56, 2.02, 11.00, 3.12, fill_hex="#FFFFFF", border_hex=tok["rule"], border_px=1, radius=0.06)
            draw = ImageDraw.Draw(canvas)
            draw.rectangle([_px(1.56), _px(2.02), _px(1.70), _px(5.14)], fill=hex_to_rgb(tok["coral"] if p_num % 2 == 0 else tok["navy"]))
            _draw_rounded_box(draw, 2.04, 2.34, 2.16, 0.42, fill_hex=tok["navy"], border_hex=None, radius=0.45)
        if show_l3:
            _draw_text_box(draw, 2.04, 2.34, 2.16, 0.42, f"PART · {num_str}", size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=mono_f)
            _draw_head_body(draw, 2.04, 2.94, 9.90, 1.90, heading=clean_t, body=sub_txt, head_pt=34.0, body_pt=16.5, head_color=tok["navy"], body_color=tok["muted"], ea_font=heading_ea, latin_font=lat_f)
    else:
        tok = consult_tokens(pal)
        canvas = Image.new("RGBA", (1920, 1080), (*hex_to_rgb(tok["bg"]), 255))
        draw = ImageDraw.Draw(canvas)
        if show_l2:
            draw.rectangle([0, 0, 1920, _px(0.12)], fill=hex_to_rgb(tok["cobalt"]))
            _draw_text_box(draw, 0.80, 0.78, 5.20, 2.40, num_str, size_pt=108.0, bold=True, color_hex=tok["wm"], ea_font=ea_f, latin_font=mono_f)
            _draw_rounded_box(draw, 0.84, 2.24, 11.65, 2.94, fill_hex=tok["cobalt"], border_hex=None, radius=0.06)
            draw.rectangle([_px(0.84), _px(5.04), _px(12.49), _px(5.18)], fill=hex_to_rgb(tok["red"]))
        if show_l3:
            _draw_text_box(draw, 1.32, 2.54, 4.20, 0.40, f"SECTION {num_str}", size_pt=14.5, bold=True, color_hex="#93C5FD", ea_font=ea_f, latin_font=mono_f)
            _draw_head_body(draw, 1.32, 3.04, 10.60, 1.80, heading=clean_t, body=sub_txt, head_pt=36.0, body_pt=16.5, head_color="#FFFFFF", body_color="#E2E8F0", ea_font=ea_f, latin_font=lat_f)

    out_p = Path(output_png)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(str(out_p), format="PNG")
    return out_p


def render_flagship_closing_preview(
    spec: SlideSpec,
    deck: DeckSpec,
    output_png: Path | str,
    layers: Sequence[str] = ("L1", "L2", "L3"),
) -> Optional[Path]:
    theme = resolve_flagship_theme(deck, spec)
    if theme not in FLAGSHIP_THEMES:
        return None
    pal = get_palette(deck.meta.palette_id)
    ea_f, heading_ea, lat_f, mono_f = flagship_fonts(deck, theme)
    c_title, c_sub, author, affiliation, advisor, date_str = _closing_fields(spec, deck)
    show_l2, show_l3 = "L2" in layers, "L3" in layers

    if theme == "journal_spine":
        canvas = Image.new("RGBA", (1920, 1080), (*hex_to_rgb("#F7F8FA"), 255))
        draw = ImageDraw.Draw(canvas)
        tok = _draw_spine_rail_pil(canvas, draw, pal, num_str=f"{spec.slide_no:02d}", vert_label="致谢交流", ea_f=ea_f, heading_ea=heading_ea, mono_f=mono_f, lat_f=lat_f, show_l2=show_l2, show_l3=show_l3)
        if show_l2:
            _draw_text_box(draw, 4.20, 0.64, 8.60, 1.40, "THANK YOU", size_pt=64.0, bold=True, color_hex=tok["wm"], align="right", ea_font=ea_f, latin_font=lat_f)
            _draw_elevated_box(canvas, 1.56, 1.72, 11.00, 4.10, fill_hex="#FFFFFF", border_hex=tok["rule"], border_px=1, radius=0.06)
            draw = ImageDraw.Draw(canvas)
            draw.rectangle([_px(1.56), _px(1.72), _px(12.56), _px(1.82)], fill=hex_to_rgb(tok["navy"]))
        if show_l3:
            _draw_text_box(draw, 2.06, 2.18, 10.00, 0.42, "DISCUSSION & Q&A", size_pt=14.5, bold=True, color_hex=tok["coral"], align="center", ea_font=ea_f, latin_font=mono_f)
            _draw_head_body(draw, 2.06, 2.74, 10.00, 1.70, heading=c_title, body=c_sub, head_pt=34.0, body_pt=16.5, head_color=tok["navy"], body_color=tok["muted"], align="center", ea_font=heading_ea, latin_font=lat_f)
            meta_parts = [x for x in (f"汇报人：{author}" if author else "", f"导师：{advisor}" if advisor else "", affiliation, date_str) if x]
            _draw_text_box(draw, 2.06, 4.86, 10.00, 0.48, "  ·  ".join(meta_parts), size_pt=14.5, bold=True, color_hex=tok["navy"], align="center", ea_font=ea_f, latin_font=lat_f)
    else:
        tok = consult_tokens(pal)
        canvas = Image.new("RGBA", (1920, 1080), (*hex_to_rgb(tok["bg"]), 255))
        draw = ImageDraw.Draw(canvas)
        if show_l2:
            draw.rectangle([0, 0, 1920, _px(0.12)], fill=hex_to_rgb(tok["cobalt"]))
            _draw_text_box(draw, 1.00, 0.54, 11.33, 1.40, "THANK YOU", size_pt=72.0, bold=True, color_hex=tok["wm"], align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_rounded_box(draw, 1.12, 1.56, 11.09, 3.60, fill_hex=tok["cobalt"], border_hex=None, radius=0.06)
            draw.rectangle([_px(1.12), _px(5.04), _px(12.21), _px(5.16)], fill=hex_to_rgb(tok["red"]))
            _draw_elevated_box(canvas, 1.12, 5.42, 5.40, 1.04, fill_hex=tok["panel"], border_hex=tok["border"], border_px=1, radius=0.06)
            _draw_elevated_box(canvas, 6.81, 5.42, 5.40, 1.04, fill_hex=tok["panel"], border_hex=tok["border"], border_px=1, radius=0.06)
            draw = ImageDraw.Draw(canvas)
        if show_l3:
            _draw_text_box(draw, 1.60, 1.94, 10.13, 0.40, "STRATEGIC EXECUTION & Q&A", size_pt=14.5, bold=True, color_hex="#93C5FD", align="center", ea_font=ea_f, latin_font=mono_f)
            _draw_head_body(draw, 1.60, 2.46, 10.13, 1.96, heading=c_title, body=c_sub, head_pt=36.0, body_pt=16.5, head_color="#FFFFFF", body_color="#E2E8F0", align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 1.32, 5.64, 5.00, 0.60, author or "衡远战略分析部", size_pt=15.5, bold=True, color_hex=tok["ink"], align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 7.01, 5.64, 5.00, 0.60, f"{affiliation} · {date_str}".strip(" ·"), size_pt=15.0, bold=True, color_hex=tok["cobalt"], align="center", ea_font=ea_f, latin_font=lat_f)

    out_p = Path(output_png)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(str(out_p), format="PNG")
    return out_p


def render_flagship_header_l2(
    canvas: Image.Image,
    draw: ImageDraw.ImageDraw,
    spec: SlideSpec,
    deck: DeckSpec,
    pal: ScientificPalette,
    *,
    show_l2: bool = True,
    show_l3: bool = True,
) -> ImageDraw.ImageDraw:
    theme = resolve_flagship_theme(deck, spec) or "journal_spine"
    ea_f, heading_ea, lat_f, mono_f = flagship_fonts(deck, theme)
    total = len(deck.slides)

    if theme == "journal_spine":
        if show_l2:
            draw.rectangle([0, 0, 1920, 1080], fill=hex_to_rgb("#F7F8FA"))
        vert_lbl = (spec.section_name or "研究进展").strip()[:4]
        tok = _draw_spine_rail_pil(canvas, draw, pal, num_str=f"{spec.slide_no:02d}", vert_label=vert_lbl, ea_f=ea_f, heading_ea=heading_ea, mono_f=mono_f, lat_f=lat_f, show_l2=show_l2, show_l3=show_l3)
        wm_txt = (spec.eyebrow or "INSIGHT").split("·")[0].strip()[:12]
        if show_l2:
            _draw_text_box(draw, 10.25, 0.16, 2.65, 0.52, wm_txt, size_pt=20.0, bold=True, color_hex=tok["wm"], align="right", ea_font=ea_f, latin_font=mono_f)
            draw.line([_px(1.30), _px(1.08), _px(12.90), _px(1.08)], fill=hex_to_rgb(tok["rule"]), width=2)
        if show_l3:
            title_pt = 19.0 if len(spec.title) > 22 else 21.5
            _draw_text_box(draw, 1.30, 0.18, 8.85, 0.46, spec.title, size_pt=title_pt, bold=True, color_hex=tok["navy"], ea_font=heading_ea, latin_font=lat_f)
            if spec.takeaway:
                _draw_text_box(draw, 1.30, 0.68, 11.40, 0.34, spec.takeaway[:62], size_pt=14.0, color_hex=tok["muted"], ea_font=ea_f, latin_font=lat_f)
        return draw

    tok = consult_tokens(pal)
    if show_l2:
        draw.rectangle([0, 0, 1920, 1080], fill=hex_to_rgb(tok["bg"]))
        draw.rectangle([0, 0, 1920, _px(0.06)], fill=hex_to_rgb(tok["cobalt"]))
        _draw_text_box(draw, 0.42, 0.12, 0.72, 0.78, f"{spec.slide_no:02d}", size_pt=36.0, bold=True, color_hex=tok["wm"], ea_font=ea_f, latin_font=mono_f)
        _draw_rounded_box(draw, 9.84, 0.22, 1.52, 0.34, fill_hex=tok["cobalt"], border_hex=None, radius=0.40)
        draw.line([_px(0.46), _px(1.04), _px(12.87), _px(1.04)], fill=hex_to_rgb(tok["cobalt"]), width=2)
    badge = (spec.takeaway_badge or "Strategy")[:12]
    if show_l3:
        title_pt = 20.0 if len(spec.title) > 22 else 21.5
        _draw_text_box(draw, 1.18, 0.16, 8.46, 0.44, spec.title, size_pt=title_pt, bold=True, color_hex=tok["cobalt"], ea_font=ea_f, latin_font=lat_f)
        _draw_text_box(draw, 9.88, 0.22, 1.44, 0.34, badge, size_pt=11.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=mono_f)
        _draw_text_box(draw, 11.48, 0.22, 1.38, 0.34, f"{spec.slide_no:02d} / {total:02d}", size_pt=11.0, bold=True, color_hex=tok["muted"], align="right", ea_font=ea_f, latin_font=mono_f)
        if spec.takeaway:
            _draw_text_box(draw, 1.18, 0.64, 11.68, 0.34, spec.takeaway[:64], size_pt=14.0, color_hex=tok["muted"], ea_font=ea_f, latin_font=lat_f)
    return draw


def _render_flagship_footer_pil(
    canvas: Image.Image,
    draw: ImageDraw.ImageDraw,
    spec: SlideSpec,
    deck: DeckSpec,
    pal: ScientificPalette,
    theme: str,
    *,
    show_l2: bool,
    show_l3: bool,
) -> None:
    ea_f, _, lat_f, mono_f = flagship_fonts(deck, theme)
    aff = (deck.meta.affiliation or "").strip()
    total = len(deck.slides)
    if theme == "journal_spine":
        tok = spine_tokens(pal)
        ban_txt = ""
        if isinstance(spec.bottom_banner, dict):
            ban_txt = str(spec.bottom_banner.get("text") or "")
        ban_txt = (ban_txt or spec.citation or spec.takeaway or "").strip()[:62]
        if ban_txt:
            if show_l2:
                _draw_rounded_box(draw, 1.30, 6.50, 11.60, 0.44, fill_hex=tok["tint"], border_hex=tok["steel"], border_px=1, radius=0.40)
            if show_l3:
                _draw_text_box(draw, 1.50, 6.50, 11.20, 0.44, f"核心结论：{ban_txt}", size_pt=14.0, bold=True, color_hex=tok["navy"], ea_font=ea_f, latin_font=lat_f)
        if show_l3:
            _draw_text_box(draw, 1.30, 7.04, 8.20, 0.30, spec.citation or spec.footer_left, size_pt=11.0, color_hex=tok["muted"], ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 9.60, 7.04, 3.30, 0.30, f"{aff} · {spec.slide_no:02d}/{total:02d}", size_pt=11.0, color_hex=tok["muted"], align="right", ea_font=ea_f, latin_font=mono_f)
        return

    tok = consult_tokens(pal)
    if show_l2:
        draw.line([_px(0.46), _px(6.94), _px(12.87), _px(6.94)], fill=hex_to_rgb(tok["border"]), width=1)
    if show_l3:
        _draw_text_box(draw, 0.46, 7.00, 8.80, 0.32, spec.footer_left, size_pt=11.0, color_hex=tok["muted"], ea_font=ea_f, latin_font=lat_f)
        _draw_text_box(draw, 9.50, 7.00, 3.37, 0.32, f"{aff} | PAGE {spec.slide_no:03d}".strip(" |"), size_pt=11.0, bold=True, color_hex=tok["muted"], align="right", ea_font=ea_f, latin_font=mono_f)


# ---------------------------------------------------------------------------
# Body Layout Previews (All 26 fg_* Layouts)
# ---------------------------------------------------------------------------

def render_flagship_layout_preview(
    canvas: Image.Image,
    draw: ImageDraw.ImageDraw,
    spec: SlideSpec,
    deck: DeckSpec,
    pal: ScientificPalette,
    show_l1: bool,
    show_l2: bool,
    show_l3: bool,
) -> bool:
    lid = spec.layout_id
    theme = resolve_flagship_theme(deck, spec) or (
        "journal_spine" if lid.value.startswith("fg_spine") or lid.value in (
            "fg_academic_venn_wings", "fg_radial_6method_hub", "fg_swimlane_6stage_exp",
            "fg_dual_branch_tree", "fg_semicircle_3sector", "fg_dual_result_compare",
            "fg_mechanism_4step_strip", "fg_quadrant_cross_4box", "fg_z_zigzag_route",
        ) else "consulting_watermark"
    )
    ea_f, heading_ea, lat_f, mono_f = flagship_fonts(deck, theme)
    dd = dd_dict(spec)

    # ---------------- SET 09 ----------------
    if lid == LayoutId.fg_spine_research_roadmap:
        tok = spine_tokens(pal)
        stages = list(dd.get("stages") or ["菌群代谢", "受体激活", "表观重塑", "突触稳态"])[:4]
        qs = list(dd.get("questions") or ["Q1 代谢底物浓度阈值如何精准标定？", "Q2 特异细胞亚群受体是否排他驱动？", "Q3 跨代/长期干预窗口能否逆转表型？"])[:3]
        insights = ins_items(spec, 3)
        cw = 2.74
        for idx, st in enumerate(stages):
            cx = 1.30 + idx * 2.94
            if show_l2:
                _draw_aa_polygon(canvas, chevron_pts(cx, 1.26, cw, 0.58, tip=0.18, flat_left=(idx == 0)), fill_hex=tok["coral"] if idx == len(stages) - 1 else tok["navy"])
            draw = ImageDraw.Draw(canvas)
            if show_l3:
                _draw_text_box(draw, cx + 0.14, 1.26, cw - 0.32, 0.58, f"0{idx + 1} · {str(st)[:8]}", size_pt=14.5, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
        for idx, (hd, bd, _) in enumerate(insights[:3]):
            rx = 1.30 + idx * 3.94
            if show_l2:
                _draw_elevated_box(canvas, rx, 2.08, 3.72, 2.38, fill_hex="#FFFFFF", border_hex=tok["rule"], border_px=1, radius=0.06)
                _draw_aa_circle(canvas, rx + 0.42, 2.48, 0.24, fill_hex=tok["coral"] if idx == 1 else tok["navy"])
            draw = ImageDraw.Draw(canvas)
            if show_l3:
                _draw_text_box(draw, rx + 0.18, 2.24, 0.48, 0.48, f"0{idx + 1}", size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=mono_f)
                _draw_text_box(draw, rx + 0.78, 2.26, 2.78, 0.44, hd[:12], size_pt=16.5, bold=True, color_hex=tok["navy"], ea_font=heading_ea, latin_font=lat_f)
                _draw_text_box(draw, rx + 0.24, 2.86, 3.24, 1.42, bd[:58], size_pt=14.0, color_hex=tok["muted"], valign="top", line_spacing=1.28, ea_font=ea_f, latin_font=lat_f)
        if show_l2:
            _draw_rounded_box(draw, 1.30, 4.70, 11.60, 1.56, fill_hex="#FFFFFF", border_hex=tok["steel"], border_px=2, dashed=True, radius=0.06)
            _draw_rounded_box(draw, 1.50, 4.54, 2.60, 0.34, fill_hex=tok["coral"], border_hex=None, radius=0.35)
        if show_l3:
            _draw_text_box(draw, 1.50, 4.54, 2.60, 0.34, "核心聚焦问题", size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
        for idx, qt in enumerate(qs):
            qx = 1.52 + idx * 3.80
            if show_l2:
                _draw_rounded_box(draw, qx, 5.02, 3.56, 1.04, fill_hex=tok["soft"], border_hex=None, radius=0.05)
            if show_l3:
                _draw_text_box(draw, qx + 0.16, 5.10, 3.24, 0.88, str(qt)[:40], size_pt=14.0, color_hex=tok["ink"], line_spacing=1.24, ea_font=ea_f, latin_font=lat_f)

    elif lid == LayoutId.fg_academic_venn_wings:
        tok = spine_tokens(pal)
        left_rows = list(dd.get("left_rows") or ["肠道代谢稳态失衡", "短链脂肪酸显著耗竭", "系统炎症信号上行"])[:3]
        right_rows = list(dd.get("right_rows") or ["胶质细胞重塑阻滞", "神经递质清除下降", "认知与焦虑样行为障碍"])[:3]
        if show_l2:
            _draw_aa_circle(canvas, 6.22, 3.82, 1.46, fill_hex=tok["navy"], border_hex=tok["navy"], border_px=2.0, alpha=214)
            _draw_aa_circle(canvas, 7.98, 3.82, 1.46, fill_hex=tok["coral"], border_hex=tok["coral"], border_px=2.0, alpha=214)
            draw = ImageDraw.Draw(canvas)
            _draw_rounded_box(draw, 1.30, 1.36, 3.30, 0.44, fill_hex=tok["navy"], border_hex=None, radius=0.06)
            _draw_rounded_box(draw, 9.60, 1.36, 3.30, 0.44, fill_hex=tok["coral"], border_hex=None, radius=0.06)
        if show_l3:
            _draw_text_box(draw, 4.92, 3.36, 1.70, 0.92, str(dd.get("venn_left") or "外周菌群\n代谢信号"), size_pt=15.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=heading_ea, latin_font=lat_f)
            _draw_text_box(draw, 7.58, 3.36, 1.70, 0.92, str(dd.get("venn_right") or "中枢胶质\n表观重塑"), size_pt=15.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=heading_ea, latin_font=lat_f)
            _draw_text_box(draw, 1.36, 1.36, 3.18, 0.44, str(dd.get("left_title") or "靶向代谢触发维度"), size_pt=15.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 9.66, 1.36, 3.18, 0.44, str(dd.get("right_title") or "下游病理表型耦合"), size_pt=15.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
        for idx in range(3):
            ry = 2.04 + idx * 1.44
            ty_arc = 3.82 if idx == 1 else (3.12 if idx == 0 else 4.52)
            if show_l2:
                _draw_elevated_box(canvas, 1.30, ry, 3.30, 1.18, fill_hex="#FFFFFF", border_hex=tok["rule"], border_px=1, radius=0.06)
                _draw_elevated_box(canvas, 9.60, ry, 3.30, 1.18, fill_hex="#FFFFFF", border_hex=tok["rule"], border_px=1, radius=0.06)
                draw = ImageDraw.Draw(canvas)
                _draw_arrow_line(draw, 4.60, ry + 0.59, 4.92, ty_arc, tok["steel"], dashed=True)
                _draw_arrow_line(draw, 9.28, ty_arc, 9.60, ry + 0.59, tok["coral"], dashed=True)
            if show_l3:
                _draw_text_box(draw, 1.44, ry + 0.14, 0.54, 0.90, f"0{idx + 1}", size_pt=18.0, bold=True, color_hex=tok["navy"], align="center", ea_font=ea_f, latin_font=mono_f)
                _draw_text_box(draw, 2.02, ry + 0.14, 2.46, 0.90, str(left_rows[idx])[:34], size_pt=14.0, color_hex=tok["ink"], ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 9.74, ry + 0.14, 2.44, 0.90, str(right_rows[idx])[:34], size_pt=14.0, color_hex=tok["ink"], ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 12.22, ry + 0.14, 0.56, 0.90, f"0{idx + 1}", size_pt=18.0, bold=True, color_hex=tok["coral"], align="center", ea_font=ea_f, latin_font=mono_f)

    elif lid == LayoutId.fg_radial_6method_hub:
        tok = spine_tokens(pal)
        methods = list(dd.get("methods") or [
            ("单细胞测序", "36,400 个细胞核分群"), ("靶向代谢组", "LC-MS 定量短链脂肪酸"),
            ("ChIP-seq", "全基因组组蛋白乙酰化"), ("空间转录组", "海马亚区定位解析"),
            ("脑片电生理", "突触可塑性微电极记录"), ("药理学干预", "受体拮抗回补验证"),
        ])[:6]
        cx, cy = 7.10, 3.82
        if show_l2:
            _draw_aa_circle(canvas, cx, cy, 1.62, fill_hex=None, border_hex=tok["rule"], border_px=2.0)
            _draw_aa_circle(canvas, cx, cy, 1.02, fill_hex=tok["navy"], border_hex=None)
        draw = ImageDraw.Draw(canvas)
        if show_l3:
            _draw_text_box(draw, cx - 0.88, cy - 0.54, 1.76, 1.08, str(dd.get("hub_label") or "多维验证\n方法体系"), size_pt=17.5, bold=True, color_hex="#FFFFFF", align="center", ea_font=heading_ea, latin_font=lat_f)
        node_pts = [(5.76, 2.38), (5.38, 3.82), (5.76, 5.26), (8.44, 2.38), (8.82, 3.82), (8.44, 5.26)]
        box_ys = [1.46, 3.18, 4.90]
        for idx in range(6):
            hd, bd = methods[idx] if isinstance(methods[idx], (tuple, list)) else (str(methods[idx]), "")
            nx, ny = node_pts[idx]
            is_r = idx >= 3
            bx, by = (9.48 if is_r else 1.30), box_ys[idx % 3]
            if show_l2:
                _draw_arrow_line(draw, nx, ny, bx if is_r else bx + 3.40, by + 0.62, tok["steel"], dashed=True)
                _draw_aa_circle(canvas, nx, ny, 0.25, fill_hex=tok["coral"] if idx % 2 == 1 else tok["navy"], border_hex="#FFFFFF", border_px=2.0)
                draw = ImageDraw.Draw(canvas)
                _draw_rounded_box(draw, bx, by, 3.40, 1.24, fill_hex="#FFFFFF", border_hex=tok["steel"] if is_r else tok["navy"], border_px=2, dashed=True, radius=0.06)
            if show_l3:
                _draw_text_box(draw, nx - 0.25, ny - 0.25, 0.50, 0.50, f"0{idx + 1}", size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=mono_f)
                _draw_head_body(draw, bx + 0.16, by + 0.14, 3.08, 0.96, heading=str(hd)[:14], body=str(bd)[:34], head_pt=15.0, body_pt=14.0, head_color=tok["navy"], body_color=tok["muted"], ea_font=heading_ea, latin_font=lat_f)

    elif lid == LayoutId.fg_swimlane_6stage_exp:
        tok = spine_tokens(pal)
        lanes = list(dd.get("lanes") or [
            ("阶段一", ["模型建立与无菌验证", "定植单株菌株", "代谢产物定量质谱"]),
            ("阶段二", ["单细胞核分离建库", "胶质细胞亚群聚类", "差异基因路径富集"]),
            ("阶段三", ["染色质乙酰化测序", "启动子区峰识别", "核心靶点位点锁定"]),
            ("阶段四", ["原代星形胶质培养", "生理浓度梯度回补", "线粒体呼吸实测"]),
            ("阶段五", ["基因敲除小鼠验证", "特定受体阻断干预", "突触电生理追踪"]),
            ("阶段六", ["独立队列外部复核", "机制闭环整合归因", "转化靶点评估报告"]),
        ])[:6]
        for r_i, lane in enumerate(lanes):
            st_lbl, steps = str(lane[0])[:6], list(lane[1])[:3]
            ry = 1.28 + r_i * 0.85
            fill_st = blend_with_white(tok["navy"], min(0.55, r_i * 0.10))
            if show_l2:
                _draw_rounded_box(draw, 1.30, ry, 1.62, 0.68, fill_hex=fill_st, border_hex=None, radius=0.14)
            if show_l3:
                _draw_text_box(draw, 1.34, ry, 1.54, 0.68, st_lbl, size_pt=14.5, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
            for c_i, st_txt in enumerate(steps):
                sx = 3.22 + c_i * 3.28
                if show_l2:
                    _draw_arrow_line(draw, 2.92 if c_i == 0 else sx - 0.36, ry + 0.34, sx, ry + 0.34, tok["steel"], dashed=True, arrow_end=True)
                    _draw_rounded_box(draw, sx, ry, 2.92, 0.68, fill_hex="#FFFFFF", border_hex=tok["coral"] if (r_i == 5 and c_i == 2) else tok["rule"], border_px=2, dashed=True, radius=0.06)
                if show_l3:
                    _draw_text_box(draw, sx + 0.12, ry + 0.04, 2.68, 0.60, str(st_txt)[:16], size_pt=14.0, bold=(r_i == 5 and c_i == 2), color_hex=tok["ink"], align="center", ea_font=ea_f, latin_font=lat_f)

    elif lid == LayoutId.fg_dual_branch_tree:
        tok = spine_tokens(pal)
        branches = list(dd.get("branches") or [
            {"root": "分支 A：表观激活路径", "subs": [("组蛋白 H3K9ac", "启动子开放度上升 +68%"), ("转录因子募集", "CREB1 协同结合增强")], "summary": "实证：乙酸供体驱动代谢相关基因转录激活"},
            {"root": "分支 B：线粒体稳态路径", "subs": [("ATP 合成速率", "复合体活性提升 1.4 倍"), ("活性氧自由基清除", "氧化应激损伤下降 42%")], "summary": "实证：丙酸信号稳固线粒体膜电位与谷氨酸回收"},
        ])[:2]
        if show_l2:
            _draw_text_box(draw, 6.82, 3.20, 0.56, 0.72, "›", size_pt=38.0, bold=True, color_hex=tok["coral"], align="center", ea_font=ea_f, latin_font=lat_f)
        for b_i, br in enumerate(branches):
            bx, bw = (1.30 if b_i == 0 else 7.42), 5.48
            col = tok["coral"] if b_i == 1 else tok["navy"]
            if show_l2:
                _draw_rounded_box(draw, bx, 1.32, bw, 0.62, fill_hex=col, border_hex=None, radius=0.06)
            if show_l3:
                _draw_text_box(draw, bx + 0.16, 1.32, bw - 0.32, 0.62, str(br.get("root", ""))[:22], size_pt=16.5, bold=True, color_hex="#FFFFFF", align="center", ea_font=heading_ea, latin_font=lat_f)
            for s_i, (sh, sb) in enumerate(list(br.get("subs") or [])[:2]):
                sx = bx + s_i * 2.82
                if show_l2:
                    _draw_arrow_line(draw, sx + 1.33, 1.94, sx + 1.33, 2.34, tok["steel"], dashed=True, arrow_end=True)
                    _draw_rounded_box(draw, sx, 2.38, 2.66, 0.50, fill_hex=tok["slate"], border_hex=None, radius=0.06)
                    _draw_elevated_box(canvas, sx, 2.94, 2.66, 1.56, fill_hex="#FFFFFF", border_hex=tok["rule"], border_px=1, radius=0.06)
                    draw = ImageDraw.Draw(canvas)
                    _draw_arrow_line(draw, sx + 1.33, 4.50, sx + 1.33, 4.94, tok["steel"], dashed=True, arrow_end=True)
                if show_l3:
                    _draw_text_box(draw, sx + 0.08, 2.38, 2.50, 0.50, str(sh)[:14], size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
                    _draw_text_box(draw, sx + 0.16, 3.08, 2.34, 1.28, str(sb)[:40], size_pt=14.0, color_hex=tok["ink"], line_spacing=1.25, ea_font=ea_f, latin_font=lat_f)
            if show_l2:
                _draw_rounded_box(draw, bx, 4.98, bw, 1.24, fill_hex="#FFFFFF", border_hex=col, border_px=2, dashed=True, radius=0.06)
            if show_l3:
                _draw_text_box(draw, bx + 0.24, 5.14, bw - 0.48, 0.92, str(br.get("summary", ""))[:54], size_pt=14.5, bold=True, color_hex=tok["navy"], align="center", ea_font=ea_f, latin_font=lat_f)

    elif lid == LayoutId.fg_semicircle_3sector:
        tok = spine_tokens(pal)
        insights = ins_items(spec, 3)
        cx, cy = 7.10, 5.64
        sec_defs = [(-180.0, -122.0, tok["steel"]), (-118.0, -62.0, tok["navy"]), (-58.0, 0.0, tok["coral"])]
        if show_l2:
            for d0, d1, col in sec_defs:
                _draw_aa_polygon(canvas, annular_sector_pts(cx, cy, 1.24, 2.38, d0, d1, steps=22), fill_hex=col, border_hex="#FFFFFF", border_px=2.0)
            draw = ImageDraw.Draw(canvas)
        if show_l3:
            _draw_text_box(draw, cx - 1.15, cy - 0.92, 2.30, 0.78, "核心实验\n闭环范式", size_pt=16.5, bold=True, color_hex=tok["navy"], align="center", ea_font=heading_ea, latin_font=lat_f)
        for idx, ((cx0, cy0, cw, ch), (hd, bd, _)) in enumerate(zip([(1.30, 3.04, 3.30, 2.28), (5.05, 1.32, 4.10, 1.66), (9.60, 3.04, 3.30, 2.28)], insights)):
            col = sec_defs[idx][2]
            if show_l2:
                _draw_elevated_box(canvas, cx0, cy0, cw, ch, fill_hex="#FFFFFF", border_hex=tok["rule"], border_px=1, radius=0.06)
                draw = ImageDraw.Draw(canvas)
                draw.rectangle([_px(cx0), _px(cy0), _px(cx0 + cw), _px(cy0 + 0.08)], fill=hex_to_rgb(col))
            if show_l3:
                _draw_head_body(draw, cx0 + 0.20, cy0 + 0.22, cw - 0.40, ch - 0.36, heading=f"0{idx + 1} · {hd[:14]}", body=bd[:52], head_pt=15.5, body_pt=14.0, head_color=col, body_color=tok["ink"], ea_font=heading_ea, latin_font=lat_f)

    elif lid == LayoutId.fg_spine_multi_panel_data:
        tok = spine_tokens(pal)
        insights, kpis = ins_items(spec, 3), kpi_items(spec, 2)
        for idx, (hd, _, hl) in enumerate(insights[:3]):
            sx = 1.30 + idx * 3.94
            if show_l2:
                _draw_elevated_box(canvas, sx, 1.24, 3.72, 0.64, fill_hex="#FFFFFF", border_hex=tok["rule"], border_px=1, radius=0.06)
                _draw_aa_circle(canvas, sx + 0.34, 1.56, 0.20, fill_hex=tok["coral"] if idx == 2 else tok["navy"])
            draw = ImageDraw.Draw(canvas)
            if show_l3:
                _draw_text_box(draw, sx + 0.14, 1.36, 0.40, 0.40, str(idx + 1), size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=mono_f)
                _draw_text_box(draw, sx + 0.64, 1.32, 2.94, 0.48, f"{hd[:10]} · {hl[:8]}", size_pt=14.0, bold=True, color_hex=tok["navy"], ea_font=ea_f, latin_font=lat_f)
        if show_l2:
            _draw_elevated_box(canvas, 1.30, 2.02, 7.04, 4.34, fill_hex="#FFFFFF", border_hex=tok["rule"], border_px=1, radius=0.06)
            draw = ImageDraw.Draw(canvas)
        fig_box = get_flagship_figure_box(LayoutId.fg_spine_multi_panel_data)
        assert fig_box is not None
        draw = _render_fig_or_placeholder_pil(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_f=ea_f, lat_f=lat_f)
        for k_i, (kv, kl) in enumerate(kpis[:2]):
            ky = 2.02 + k_i * 1.18
            if show_l2:
                _draw_elevated_box(canvas, 8.56, ky, 4.34, 1.04, fill_hex="#FFFFFF", border_hex=tok["coral"] if k_i == 0 else tok["steel"], border_px=2, radius=0.06)
                draw = ImageDraw.Draw(canvas)
            if show_l3:
                _draw_head_body(draw, 8.76, ky + 0.12, 3.94, 0.80, heading=kv[:14], body=kl[:22], head_pt=22.0, body_pt=14.0, head_color=tok["coral"] if k_i == 0 else tok["navy"], body_color=tok["muted"], ea_font=ea_f, latin_font=mono_f)
        if show_l2:
            _draw_rounded_box(draw, 8.56, 4.38, 4.34, 1.98, fill_hex=tok["soft"], border_hex=tok["rule"], border_px=1, radius=0.06)
        if show_l3:
            _draw_head_body(draw, 8.76, 4.54, 3.94, 1.66, heading=f"机制解读 · {insights[0][0][:10]}", body=insights[0][1][:66], head_pt=15.0, body_pt=14.0, head_color=tok["navy"], body_color=tok["ink"], ea_font=heading_ea, latin_font=lat_f)

    elif lid == LayoutId.fg_dual_result_compare:
        tok = spine_tokens(pal)
        insights, kpis = ins_items(spec, 3), kpi_items(spec, 2)
        if show_l2:
            _draw_elevated_box(canvas, 1.30, 1.28, 6.44, 4.40, fill_hex="#FFFFFF", border_hex=tok["rule"], border_px=1, radius=0.06)
            draw = ImageDraw.Draw(canvas)
        fig_box = get_flagship_figure_box(LayoutId.fg_dual_result_compare)
        assert fig_box is not None
        draw = _render_fig_or_placeholder_pil(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_f=ea_f, lat_f=lat_f)
        for idx, (hd, bd, _) in enumerate(insights[:3]):
            iy = 1.28 + idx * 1.50
            if show_l2:
                _draw_elevated_box(canvas, 7.96, iy, 4.94, 1.34, fill_hex="#FFFFFF", border_hex=tok["rule"], border_px=1, radius=0.06)
                draw = ImageDraw.Draw(canvas)
                draw.rectangle([_px(7.96), _px(iy), _px(8.06), _px(iy + 1.34)], fill=hex_to_rgb(tok["coral"] if idx == 2 else tok["navy"]))
            if show_l3:
                _draw_head_body(draw, 8.20, iy + 0.14, 4.54, 1.06, heading=f"0{idx + 1} · {hd[:14]}", body=bd[:52], head_pt=15.0, body_pt=14.0, head_color=tok["navy"], body_color=tok["muted"], ea_font=heading_ea, latin_font=lat_f)
        if show_l2:
            _draw_rounded_box(draw, 1.30, 5.80, 6.44, 0.56, fill_hex=tok["navy"], border_hex=None, radius=0.06)
        if show_l3:
            _draw_text_box(draw, 1.48, 5.80, 6.08, 0.56, f"{kpis[0][1]}：{kpis[0][0]}   |   {kpis[1][1]}：{kpis[1][0]}", size_pt=14.5, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=mono_f)

    elif lid == LayoutId.fg_mechanism_4step_strip:
        tok = spine_tokens(pal)
        chain = list(dd.get("chain") or ["短链脂肪酸摄入", "转运入脑激活", "H3K9ac 表观升高", "突触可塑性恢复"])[:4]
        insights = ins_items(spec, 4)
        for idx, ch in enumerate(chain):
            cx = 1.30 + idx * 2.94
            if show_l2:
                _draw_rounded_box(draw, cx, 1.24, 2.66, 0.80, fill_hex=tok["coral"] if idx == 3 else "#FFFFFF", border_hex=tok["coral"] if idx == 3 else tok["steel"], border_px=2, radius=0.06)
                if idx < 3:
                    _draw_arrow_line(draw, cx + 2.66, 1.64, cx + 2.94, 1.64, tok["coral"], width=2, arrow_end=True)
            if show_l3:
                _draw_text_box(draw, cx + 0.12, 1.24, 2.42, 0.80, f"STEP 0{idx + 1} · {str(ch)[:10]}", size_pt=14.0, bold=True, color_hex="#FFFFFF" if idx == 3 else tok["navy"], align="center", ea_font=ea_f, latin_font=lat_f)
        if show_l2:
            _draw_elevated_box(canvas, 1.30, 2.24, 6.86, 4.16, fill_hex="#FFFFFF", border_hex=tok["rule"], border_px=1, radius=0.06)
            draw = ImageDraw.Draw(canvas)
        fig_box = get_flagship_figure_box(LayoutId.fg_mechanism_4step_strip)
        assert fig_box is not None
        draw = _render_fig_or_placeholder_pil(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_f=ea_f, lat_f=lat_f)
        for idx, (hd, bd, _) in enumerate(insights[:4]):
            my = 2.24 + idx * 1.07
            if show_l2:
                _draw_elevated_box(canvas, 8.38, my, 4.52, 0.94, fill_hex="#FFFFFF", border_hex=tok["rule"], border_px=1, radius=0.06)
                draw = ImageDraw.Draw(canvas)
            if show_l3:
                _draw_head_body(draw, 8.54, my + 0.08, 4.20, 0.78, heading=f"0{idx + 1} · {hd[:12]}", body=bd[:32], head_pt=14.5, body_pt=14.0, head_color=tok["coral"] if idx == 3 else tok["navy"], body_color=tok["muted"], ea_font=ea_f, latin_font=lat_f)

    elif lid == LayoutId.fg_spine_three_line_table:
        tok = spine_tokens(pal)
        td = spec.table_data or TableData(
            headers=["实验队列", "干预条件", "核心指标", "统计学意义"],
            rows=[["对照组 Ctrl", "生理盐水", "100.0%", "基准线"], ["模型组 Stress", "慢性应激", "58.4%", "p < 0.001"], ["单药组 Acetate", "乙酸补充", "82.6%", "p < 0.01"], ["联合组 SCFA-Mix", "复合短链脂肪酸", "94.2%", "p < 0.001"]],
            caption="Table 1  各组关键定量指标与显著性对照（最优值加粗）", highlight_best=True,
        )
        rows_n, cols_n = len(td.rows) + 1, max(1, len(td.headers))
        row_h = min(0.56, 3.40 / rows_n)
        tbl_h = row_h * rows_n
        cw = 11.60 / cols_n
        best_cells = detect_best_cell_indices(td.headers, td.rows) if td.highlight_best else set()
        if show_l2:
            draw.line([_px(1.30), _px(1.42), _px(12.90), _px(1.42)], fill=hex_to_rgb(tok["navy"]), width=3)
            draw.line([_px(1.30), _px(1.42 + row_h), _px(12.90), _px(1.42 + row_h)], fill=hex_to_rgb(tok["navy"]), width=2)
            draw.line([_px(1.30), _px(1.42 + tbl_h), _px(12.90), _px(1.42 + tbl_h)], fill=hex_to_rgb(tok["navy"]), width=3)
        if show_l3:
            for ci, h_txt in enumerate(td.headers):
                _draw_text_box(draw, 1.30 + ci * cw + 0.10, 1.42, cw - 0.20, row_h, h_txt, size_pt=15.0, bold=True, color_hex=tok["navy"], align="left" if ci == 0 else "center", ea_font=ea_f, latin_font=mono_f)
            for ri, row in enumerate(td.rows):
                ry = 1.42 + (ri + 1) * row_h
                for ci in range(cols_n):
                    val = str(row[ci]) if ci < len(row) else ""
                    is_b = (ri, ci) in best_cells
                    _draw_text_box(draw, 1.30 + ci * cw + 0.10, ry, cw - 0.20, row_h, val, size_pt=14.5, bold=is_b, color_hex=tok["coral"] if is_b else tok["ink"], align="left" if ci == 0 else "center", ea_font=ea_f, latin_font=mono_f)
            if td.caption:
                _draw_text_box(draw, 1.30, 1.42 + tbl_h + 0.14, 11.60, 0.36, td.caption, size_pt=14.0, color_hex=tok["muted"], ea_font=ea_f, latin_font=lat_f)
        for idx, (hd, bd, _) in enumerate(ins_items(spec, 3)):
            bx = 1.30 + idx * 3.94
            if show_l2:
                _draw_elevated_box(canvas, bx, 5.28, 3.72, 1.08, fill_hex="#FFFFFF", border_hex=tok["rule"], border_px=1, radius=0.06)
                draw = ImageDraw.Draw(canvas)
            if show_l3:
                _draw_head_body(draw, bx + 0.18, 5.38, 3.36, 0.88, heading=f"0{idx + 1} · {hd[:12]}", body=bd[:36], head_pt=14.5, body_pt=14.0, head_color=tok["navy"], body_color=tok["muted"], ea_font=ea_f, latin_font=lat_f)

    elif lid == LayoutId.fg_quadrant_cross_4box:
        tok = spine_tokens(pal)
        for idx, ((qx, qy), (hd, bd, _)) in enumerate(zip([(1.30, 1.32), (7.52, 1.32), (1.30, 3.98), (7.52, 3.98)], ins_items(spec, 4))):
            col = tok["coral"] if idx in (1, 2) else tok["navy"]
            if show_l2:
                _draw_elevated_box(canvas, qx, qy, 5.38, 2.38, fill_hex="#FFFFFF", border_hex=tok["rule"], border_px=1, radius=0.06)
                draw = ImageDraw.Draw(canvas)
                draw.rectangle([_px(qx), _px(qy), _px(qx + 5.38), _px(qy + 0.08)], fill=hex_to_rgb(col))
            if show_l3:
                _draw_head_body(draw, qx + 0.28, qy + 0.24, 4.82, 1.94, heading=f"0{idx + 1} · {hd[:14]}", body=bd[:68], head_pt=16.5, body_pt=14.0, head_color=col, body_color=tok["ink"], ea_font=heading_ea, latin_font=lat_f)
        if show_l2:
            _draw_aa_circle(canvas, 7.10, 3.82, 0.68, fill_hex=tok["navy"], border_hex="#FFFFFF", border_px=4.0)
            draw = ImageDraw.Draw(canvas)
        if show_l3:
            _draw_text_box(draw, 6.50, 3.44, 1.20, 0.76, "关键\n问题", size_pt=15.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=heading_ea, latin_font=lat_f)

    elif lid == LayoutId.fg_z_zigzag_route:
        tok = spine_tokens(pal)
        insights, kpis = ins_items(spec, 4), kpi_items(spec, 2)
        if show_l2:
            _draw_arrow_line(draw, 1.40, 3.24, 12.80, 3.24, tok["navy"], width=4, arrow_end=True)
        node_xs = [2.60, 5.60, 8.60, 11.60]
        card_specs = [(1.30, 1.28, True), (4.30, 3.48, False), (7.30, 1.28, True), (10.30, 3.48, False)]
        for idx, (nx, (cx0, cy0, is_top), (hd, bd, _)) in enumerate(zip(node_xs, card_specs, insights)):
            col = tok["coral"] if idx % 2 == 1 else tok["navy"]
            if show_l2:
                _draw_arrow_line(draw, nx, 3.24, nx, cy0 + 1.42 if is_top else cy0, col, width=2, dashed=True)
                _draw_aa_circle(canvas, nx, 3.24, 0.22, fill_hex=col, border_hex="#FFFFFF", border_px=2.0)
                _draw_elevated_box(canvas, cx0, cy0, 2.60, 1.42, fill_hex="#FFFFFF", border_hex=col, border_px=2, radius=0.06)
                draw = ImageDraw.Draw(canvas)
            if show_l3:
                _draw_head_body(draw, cx0 + 0.14, cy0 + 0.12, 2.32, 1.18, heading=f"0{idx + 1} · {hd[:10]}", body=bd[:38], head_pt=14.5, body_pt=14.0, head_color=col, body_color=tok["muted"], ea_font=heading_ea, latin_font=lat_f)
        for bi, (kv, kl) in enumerate(kpis[:2]):
            bx = 1.30 + bi * 5.92
            if show_l2:
                _draw_rounded_box(draw, bx, 5.18, 5.68, 1.18, fill_hex=tok["navy"] if bi == 0 else tok["coral"], border_hex=None, radius=0.06)
            if show_l3:
                _draw_head_body(draw, bx + 0.24, 5.30, 5.20, 0.94, heading=f"{kl}：{kv}", body=insights[bi][1][:44], head_pt=16.0, body_pt=14.0, head_color="#FFFFFF", body_color="#E2E8F0", ea_font=ea_f, latin_font=mono_f)

    elif lid == LayoutId.fg_spine_synthesis_card:
        tok = spine_tokens(pal)
        loop_nodes = list(dd.get("loop") or ["代谢底物供给", "表观激活", "胶质细胞重塑", "环路稳态恢复"])[:4]
        for idx, ln in enumerate(loop_nodes):
            lx = 1.30 + idx * 2.94
            if show_l2:
                _draw_rounded_box(draw, lx, 1.26, 2.66, 0.68, fill_hex=tok["coral"] if idx == 3 else tok["navy"], border_hex=None, radius=0.40)
                if idx < 3:
                    _draw_arrow_line(draw, lx + 2.66, 1.60, lx + 2.94, 1.60, tok["coral"], width=2, arrow_end=True)
            if show_l3:
                _draw_text_box(draw, lx + 0.12, 1.26, 2.42, 0.68, f"{idx + 1}. {str(ln)[:10]}", size_pt=14.5, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
        for idx, (hd, bd, _) in enumerate(ins_items(spec, 4)):
            cx = 1.30 + idx * 2.94
            if show_l2:
                _draw_elevated_box(canvas, cx, 2.22, 2.74, 2.66, fill_hex="#FFFFFF", border_hex=tok["rule"], border_px=1, radius=0.06)
                _draw_aa_circle(canvas, cx + 0.42, 2.62, 0.22, fill_hex=tok["coral"] if idx == 3 else tok["navy"])
                draw = ImageDraw.Draw(canvas)
            if show_l3:
                _draw_text_box(draw, cx + 0.20, 2.40, 0.44, 0.44, f"0{idx + 1}", size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=mono_f)
                _draw_head_body(draw, cx + 0.18, 2.98, 2.38, 1.74, heading=hd[:12], body=bd[:46], head_pt=15.0, body_pt=14.0, head_color=tok["navy"], body_color=tok["muted"], ea_font=heading_ea, latin_font=lat_f)
        out_l = str(dd.get("limitation") or "局限性：样本集中于单一干预时间窗，临床转化剂量需毒理梯度标定")
        out_r = str(dd.get("outlook") or "后续计划：结合时空转录组追踪远端突触可塑性与多中心人群队列复核")
        if show_l2:
            _draw_rounded_box(draw, 1.30, 5.12, 5.66, 1.24, fill_hex=tok["soft"], border_hex=tok["rule"], border_px=1, radius=0.06)
            _draw_rounded_box(draw, 7.24, 5.12, 5.66, 1.24, fill_hex="#FFFFFF", border_hex=tok["coral"], border_px=2, radius=0.06)
        if show_l3:
            _draw_text_box(draw, 1.50, 5.24, 5.26, 1.00, out_l[:56], size_pt=14.0, color_hex=tok["ink"], ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 7.44, 5.24, 5.26, 1.00, out_r[:56], size_pt=14.0, bold=True, color_hex=tok["navy"], ea_font=ea_f, latin_font=lat_f)

    # ---------------- SET 10 ----------------
    elif lid == LayoutId.fg_value_creation_matrix:
        tok = consult_tokens(pal)
        row_lbls = list(dd.get("rows") or ["增长引擎", "现金创造", "资本配置"])[:3]
        cols = list(dd.get("columns") or [
            ("主业营收复合增速", "核心产品年化 +15.8%", "聚焦高毛利质谱仪器", "必赢战役 #1：北美大客户直销突破"),
            ("运营利润率抬升", "毛利率稳步改善 +4.2pp", "供应链自研部件替代", "必赢战役 #2：海外核心模组本土装配"),
            ("股东回报与壁垒", "自由现金流转换 > 88%", "持续研发投入占比 14%", "必赢战役 #3：开放仪器数据生态平台"),
        ])[:3]
        if show_l2:
            _draw_rounded_box(draw, 1.24, 1.22, 11.63, 0.48, fill_hex=tok["cobalt"], border_hex=None, radius=0.06)
        if show_l3:
            _draw_text_box(draw, 1.44, 1.22, 11.23, 0.48, str(dd.get("banner") or "价值创造战略总纲：以高确定性盈利增长驱动长期回报跃升"), size_pt=15.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
        for r_i, (rl, ry, rh) in enumerate(zip(row_lbls, [1.88, 3.36, 4.62], [1.28, 1.08, 1.98])):
            if show_l2:
                _draw_rounded_box(draw, 0.46, ry, 0.64, rh, fill_hex=tok["red"] if r_i == 2 else tok["cobalt"], border_hex=None, radius=0.08)
            if show_l3:
                _draw_text_box(draw, 0.48, ry + 0.08, 0.60, rh - 0.16, stack_cjk_vertical(str(rl), 4), size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", line_spacing=1.08, ea_font=ea_f, latin_font=lat_f)
        for c_i, (r1h, r1b, r2p, r3b) in enumerate(cols):
            cx, cw = 1.24 + c_i * 3.94, 3.74
            if show_l2:
                _draw_rounded_box(draw, cx, 1.88, cw, 1.28, fill_hex=tok["panel"], border_hex=tok["border"], border_px=1, radius=0.06)
                _draw_rounded_box(draw, cx, 3.36, cw, 1.08, fill_hex="#FFFFFF", border_hex=tok["border"], border_px=1, radius=0.06)
                _draw_rounded_box(draw, cx + 0.24, 3.48, cw - 0.48, 0.38, fill_hex=tok["cobalt"], border_hex=None, radius=0.45)
                _draw_rounded_box(draw, cx, 4.62, cw, 1.98, fill_hex=tok["blue_tint"] if c_i != 2 else tok["red_tint"], border_hex=tok["red"] if c_i == 2 else tok["cobalt"], border_px=2, dashed=True, radius=0.06)
            r2_str = str(r2p)
            r2_pill, r2_sub = r2_str.split("|", 1) if "|" in r2_str else ("核心抓手", r2_str)
            if show_l3:
                _draw_head_body(draw, cx + 0.18, 2.00, cw - 0.36, 1.04, heading=str(r1h)[:14], body=str(r1b)[:28], head_pt=17.0, body_pt=14.0, head_color=tok["cobalt"], body_color=tok["muted"], align="center", ea_font=ea_f, latin_font=mono_f)
                _draw_text_box(draw, cx + 0.30, 3.48, cw - 0.60, 0.38, r2_pill[:12], size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, cx + 0.18, 3.94, cw - 0.36, 0.42, r2_sub[:22], size_pt=14.0, color_hex=tok["ink"], align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, cx + 0.22, 4.84, cw - 0.44, 1.54, str(r3b)[:44], size_pt=15.0, bold=True, color_hex=tok["ink"], align="center", ea_font=ea_f, latin_font=lat_f)

    elif lid == LayoutId.fg_first_principles_5step:
        tok = consult_tokens(pal)
        steps = list(dd.get("steps") or [("基础假设", "剥离行业历史包袱"), ("归零还原", "回到物理与成本本源"), ("核心解构", "拆解 BOM 关键模组"), ("架构重构", "自研模块集成替代"), ("市场检验", "整机成本下降 46%")])[:5]
        if show_l2:
            _draw_rounded_box(draw, 0.46, 1.24, 12.41, 0.46, fill_hex=tok["cobalt"], border_hex=None, radius=0.06)
        if show_l3:
            _draw_text_box(draw, 0.66, 1.24, 12.01, 0.46, "FIRST PRINCIPLES  ·  从本质公理重新推导最优解", size_pt=14.5, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=mono_f)
        for idx, (st_h, st_b) in enumerate(steps):
            cx, bx = 1.60 + idx * 2.53, 0.46 + idx * 2.53
            if show_l2:
                if idx in (1, 2, 3):
                    tf, lf, rf = iso_cube_faces(cx, 2.52, 0.48, 0.24, 0.56)
                    _draw_aa_polygon(canvas, tf, fill_hex=tok["blue_tint"] if idx != 3 else tok["cobalt"], border_hex=tok["cobalt"], border_px=1.6)
                    _draw_aa_polygon(canvas, lf, fill_hex="#FFFFFF" if idx == 1 else tok["steel"], border_hex=tok["cobalt"], border_px=1.6)
                    _draw_aa_polygon(canvas, rf, fill_hex=tok["panel"] if idx == 1 else tok["cobalt"], border_hex=tok["cobalt"], border_px=1.6)
                elif idx == 0:
                    _draw_rounded_box(draw, bx + 0.14, 2.18, 2.00, 1.06, fill_hex=tok["panel"], border_hex=tok["border"], border_px=2, radius=0.06)
                else:
                    _draw_aa_circle(canvas, cx, 2.72, 0.52, fill_hex="#FFFFFF", border_hex=tok["red"], border_px=4.0)
                draw = ImageDraw.Draw(canvas)
                if idx < 4:
                    arr_x0 = cx + 1.04 if idx == 0 else cx + 0.62
                    _draw_arrow_line(draw, arr_x0, 2.72, cx + 1.88, 2.72, tok["steel"], width=2, arrow_end=True)
                _draw_rounded_box(draw, bx + 0.14, 3.60, 2.00, 0.46, fill_hex=tok["red"] if idx == 4 else tok["cobalt"], border_hex=None, radius=0.40)
                _draw_arrow_line(draw, cx, 4.06, cx, 4.46, tok["steel"], dashed=True, arrow_end=True)
                _draw_rounded_box(draw, bx, 4.50, 2.28, 2.14, fill_hex=tok["panel"], border_hex=tok["border"], border_px=1, radius=0.06)
            if show_l3:
                if idx == 0:
                    _draw_text_box(draw, bx + 0.20, 2.28, 1.88, 0.86, "行业惯性\n表象束缚", size_pt=14.5, bold=True, color_hex=tok["muted"], align="center", ea_font=ea_f, latin_font=lat_f)
                elif idx == 4:
                    _draw_text_box(draw, cx - 0.44, 2.34, 0.88, 0.76, "最优\n闭环", size_pt=14.5, bold=True, color_hex=tok["red"], align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, bx + 0.18, 3.60, 1.92, 0.46, f"0{idx + 1} · {str(st_h)[:6]}", size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, bx + 0.16, 4.66, 1.96, 1.82, str(st_b)[:42], size_pt=14.0, bold=(idx == 4), color_hex=tok["ink"], align="center", ea_font=ea_f, latin_font=lat_f)

    elif lid == LayoutId.fg_formula_fraction_card:
        tok = consult_tokens(pal)
        lhs = str(dd.get("lhs") or "客户价值\nVALUE")
        num_terms = list(dd.get("numerator") or [("专业可靠度", "设备稳定运行"), ("交付响应度", "SLA 按期履约"), ("生态协同度", "全链路接口开放")])[:3]
        den_term = dd.get("denominator") or ("总拥有成本", "采购 + 运维隐性消耗")
        if show_l2:
            _draw_rounded_box(draw, 0.46, 1.26, 12.41, 3.04, fill_hex=tok["panel"], border_hex=tok["border"], border_px=1, radius=0.06)
            _draw_rounded_box(draw, 0.86, 2.10, 2.20, 1.36, fill_hex="#FFFFFF", border_hex=tok["cobalt"], border_px=2, radius=0.08)
            draw.line([_px(3.92), _px(2.82), _px(12.28), _px(2.82)], fill=hex_to_rgb(tok["cobalt"]), width=4)
            _draw_rounded_box(draw, 6.40, 3.04, 3.40, 1.04, fill_hex=tok["red_tint"], border_hex=tok["red"], border_px=2, radius=0.06)
        if show_l3:
            _draw_text_box(draw, 0.94, 2.18, 2.04, 1.20, lhs, size_pt=20.0, bold=True, color_hex=tok["cobalt"], align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 3.16, 2.38, 0.64, 0.80, "=", size_pt=36.0, bold=True, color_hex=tok["cobalt"], align="center", ea_font=ea_f, latin_font=mono_f)
            _draw_head_body(draw, 6.52, 3.12, 3.16, 0.88, heading=str(den_term[0])[:12], body=str(den_term[1])[:20], head_pt=16.5, body_pt=14.0, head_color=tok["red"], body_color=tok["ink"], align="center", ea_font=ea_f, latin_font=lat_f)
        for idx, (nt, ns) in enumerate(num_terms):
            nx = 3.92 + idx * 2.94
            if show_l2:
                _draw_rounded_box(draw, nx, 1.48, 2.48, 1.10, fill_hex="#FFFFFF", border_hex=tok["border"], border_px=1, radius=0.06)
            if show_l3:
                _draw_head_body(draw, nx + 0.12, 1.56, 2.24, 0.94, heading=str(nt)[:10], body=str(ns)[:14], head_pt=16.5, body_pt=14.0, head_color=tok["ink"], body_color=tok["muted"], align="center", ea_font=ea_f, latin_font=lat_f)
                if idx < 2:
                    _draw_text_box(draw, nx + 2.50, 1.72, 0.42, 0.60, "×", size_pt=24.0, bold=True, color_hex=tok["cobalt"], align="center", ea_font=ea_f, latin_font=mono_f)
        for idx, (hd, bd, _) in enumerate(ins_items(spec, 4)):
            bx = 0.46 + idx * 3.16
            if show_l2:
                _draw_elevated_box(canvas, bx, 4.54, 2.94, 2.16, fill_hex="#FFFFFF", border_hex=tok["border"], border_px=1, radius=0.06)
                draw = ImageDraw.Draw(canvas)
                _draw_rounded_box(draw, bx, 4.54, 2.94, 0.46, fill_hex=tok["red"] if idx == 3 else tok["cobalt"], border_hex=None, radius=0.06)
            if show_l3:
                _draw_text_box(draw, bx + 0.10, 4.54, 2.74, 0.46, hd[:12], size_pt=14.5, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, bx + 0.16, 5.14, 2.62, 1.40, bd[:48], size_pt=14.0, color_hex=tok["ink"], line_spacing=1.25, ea_font=ea_f, latin_font=lat_f)

    elif lid == LayoutId.fg_swot_windmill_4box:
        tok = consult_tokens(pal)
        cx, cy = 6.667, 3.92
        q_cols = [tok["cobalt"], tok["steel"], tok["red"], tok["cobalt_soft"]]
        q_tags = [("S · 优势", (0.46, 1.30)), ("W · 劣势", (8.70, 1.30)), ("T · 威胁", (8.70, 4.30)), ("O · 机会", (0.46, 4.30))]
        if show_l2:
            for qi in range(4):
                _draw_aa_polygon(canvas, windmill_arm_pts(cx, cy, qi, arm_w=1.42, arm_h=0.58, gap=0.08), fill_hex=q_cols[qi], border_hex="#FFFFFF", border_px=2.0)
            _draw_aa_circle(canvas, cx, cy, 0.44, fill_hex="#FFFFFF", border_hex=tok["cobalt"], border_px=2.4)
            draw = ImageDraw.Draw(canvas)
            for qi, (ltr, lx, ly) in enumerate([("S", cx - 0.90, cy - 0.37), ("W", cx + 0.37, cy - 0.90), ("T", cx + 0.90, cy + 0.37), ("O", cx - 0.37, cy + 0.90)]):
                _draw_text_box(draw, lx - 0.24, ly - 0.24, 0.48, 0.48, ltr, size_pt=18.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=mono_f)
        if show_l3:
            _draw_text_box(draw, cx - 0.36, cy - 0.24, 0.72, 0.48, "SWOT", size_pt=14.0, bold=True, color_hex=tok["cobalt"], align="center", ea_font=ea_f, latin_font=mono_f)
        for idx, ((q_lbl, (qx, qy)), (hd, bd, _)) in enumerate(zip(q_tags, ins_items(spec, 4))):
            col = q_cols[idx]
            if show_l2:
                _draw_elevated_box(canvas, qx, qy, 4.16, 2.34, fill_hex="#FFFFFF", border_hex=tok["border"], border_px=1, radius=0.06)
                draw = ImageDraw.Draw(canvas)
                _draw_rounded_box(draw, qx, qy, 4.16, 0.46, fill_hex=col, border_hex=None, radius=0.06)
            if show_l3:
                _draw_text_box(draw, qx + 0.16, qy, 3.84, 0.46, f"{q_lbl}  |  {hd[:10]}", size_pt=14.5, bold=True, color_hex="#FFFFFF", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, qx + 0.20, qy + 0.60, 3.76, 1.56, bd[:56], size_pt=14.0, color_hex=tok["ink"], line_spacing=1.28, ea_font=ea_f, latin_font=lat_f)

    elif lid == LayoutId.fg_porter_5forces_pentagon:
        tok = consult_tokens(pal)
        forces = list(dd.get("forces") or [("买方议价能力 · 中等", "头部科研院所集中采购但看重全生命周期精度与交付"), ("同业竞争强度 · 偏高", "中低端产品同质化，高精度超稳平台具备稀缺壁垒"), ("供应商议价 · 中高", "核心激光器与精密探测器仍需供应链双源备货"), ("潜在进入者 · 偏低", "核心光学装调工艺与标定专利构筑 3 年技术护城河"), ("替代品威胁 · 极低", "本地离线高精分析成为不可替代的基础设施")])[:5]
        cx, cy = 6.667, 4.34
        if show_l2:
            for rad in (1.58, 1.22, 0.86):
                _draw_aa_polygon(canvas, regular_poly_pts(cx, cy, rad, 5, start_deg=-90.0), fill_hex=tok["blue_tint"] if rad == 1.58 else None, border_hex=tok["steel"], border_px=1.4)
            _draw_aa_circle(canvas, cx, cy, 0.56, fill_hex=tok["cobalt"])
            draw = ImageDraw.Draw(canvas)
        if show_l3:
            _draw_text_box(draw, cx - 0.48, cy - 0.34, 0.96, 0.68, "五力\n模型", size_pt=15.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
        card_boxes = [(4.36, 1.22, 4.62, 1.24), (0.46, 2.38, 3.84, 1.72), (9.03, 2.38, 3.84, 1.72), (0.46, 4.56, 3.84, 1.72), (9.03, 4.56, 3.84, 1.72)]
        for idx, ((fx, fy, fw, fh), (fhd, fbd)) in enumerate(zip(card_boxes, forces)):
            col = tok["red"] if idx == 1 else tok["cobalt"]
            if show_l2:
                _draw_elevated_box(canvas, fx, fy, fw, fh, fill_hex="#FFFFFF", border_hex=tok["border"], border_px=1, radius=0.06)
                draw = ImageDraw.Draw(canvas)
                draw.rectangle([_px(fx), _px(fy), _px(fx + fw), _px(fy + 0.07)], fill=hex_to_rgb(col))
            if show_l3:
                _draw_head_body(draw, fx + 0.16, fy + 0.16, fw - 0.32, fh - 0.24, heading=str(fhd)[:16], body=str(fbd)[:40], head_pt=15.0, body_pt=14.0, head_color=col, body_color=tok["muted"], ea_font=ea_f, latin_font=lat_f)

    elif lid == LayoutId.fg_u_shape_thinking:
        tok = consult_tokens(pal)
        if show_l2:
            _draw_rounded_box(draw, 4.10, 1.28, 1.92, 0.44, fill_hex=tok["cobalt"], border_hex=None, radius=0.08)
            _draw_arrow_line(draw, 6.08, 1.50, 7.26, 1.50, tok["red"], width=2, dashed=True, arrow_end=True)
            _draw_rounded_box(draw, 7.32, 1.28, 1.92, 0.44, fill_hex=tok["red"], border_hex=None, radius=0.08)
            _draw_aa_polygon(canvas, u_track_pts(6.667, 2.04, 1.56, 2.48, 0.48), fill_hex=tok["blue_tint"], border_hex=tok["steel"], border_px=1.5)
            _draw_aa_circle(canvas, 6.667, 3.74, 0.72, fill_hex=tok["cobalt"])
            draw = ImageDraw.Draw(canvas)
        if show_l3:
            _draw_text_box(draw, 4.14, 1.28, 1.84, 0.44, "发现问题", size_pt=14.5, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 7.36, 1.28, 1.84, 0.44, "给出解法", size_pt=14.5, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 6.00, 3.36, 1.34, 0.76, "U型\n思考", size_pt=17.5, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
        for idx, ((nx, ny), (cx0, cy0, is_l), (hd, bd, _)) in enumerate(zip([(5.34, 2.54), (5.34, 4.92), (7.99, 4.92), (7.99, 2.54)], [(0.46, 1.72, True), (0.46, 4.30, True), (9.24, 4.30, False), (9.24, 1.72, False)], ins_items(spec, 4))):
            col = tok["red"] if idx == 3 else tok["cobalt"]
            if show_l2:
                _draw_arrow_line(draw, cx0 + 3.62 if is_l else cx0, cy0 + 1.00, nx, ny, col, dashed=True)
                _draw_aa_circle(canvas, nx, ny, 0.24, fill_hex=col, border_hex="#FFFFFF", border_px=2.0)
                _draw_elevated_box(canvas, cx0, cy0, 3.62, 2.00, fill_hex="#FFFFFF", border_hex=tok["border"], border_px=1, radius=0.06)
                draw = ImageDraw.Draw(canvas)
            if show_l3:
                _draw_text_box(draw, nx - 0.24, ny - 0.24, 0.48, 0.48, f"0{idx + 1}", size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=mono_f)
                _draw_head_body(draw, cx0 + 0.18, cy0 + 0.18, 3.26, 1.64, heading=f"0{idx + 1} · {hd[:12]}", body=bd[:48], head_pt=15.5, body_pt=14.0, head_color=col, body_color=tok["ink"], ea_font=ea_f, latin_font=lat_f)

    elif lid == LayoutId.fg_kpi_ring_4col:
        tok = consult_tokens(pal)
        for idx, (kv, kl) in enumerate(kpi_items(spec, 4)):
            bx = 0.46 + idx * 3.16
            col = tok["red"] if idx == 3 else tok["cobalt"]
            frac = parse_pct(kv, 0.85 - idx * 0.08)
            if show_l2:
                _draw_elevated_box(canvas, bx, 1.22, 2.94, 1.72, fill_hex="#FFFFFF", border_hex=tok["border"], border_px=1, radius=0.06)
                _draw_aa_polygon(canvas, annular_sector_pts(bx + 0.72, 2.08, 0.44, 0.62, 0.0, 359.5, steps=28), fill_hex=tok["panel"])
                _draw_aa_polygon(canvas, annular_sector_pts(bx + 0.72, 2.08, 0.44, 0.62, -90.0, -90.0 + 360.0 * frac, steps=24), fill_hex=col)
                draw = ImageDraw.Draw(canvas)
            if show_l3:
                _draw_text_box(draw, bx + 1.40, 1.44, 1.44, 0.46, kv[:10], size_pt=20.0, bold=True, color_hex=col, ea_font=ea_f, latin_font=mono_f)
                _draw_text_box(draw, bx + 1.40, 1.94, 1.44, 0.78, kl[:14], size_pt=14.0, color_hex=tok["muted"], line_spacing=1.18, ea_font=ea_f, latin_font=lat_f)
        if show_l2:
            _draw_elevated_box(canvas, 0.46, 3.12, 8.14, 3.64, fill_hex="#FFFFFF", border_hex=tok["border"], border_px=1, radius=0.06)
            draw = ImageDraw.Draw(canvas)
        fig_box = get_flagship_figure_box(LayoutId.fg_kpi_ring_4col)
        assert fig_box is not None
        draw = _render_fig_or_placeholder_pil(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_f=ea_f, lat_f=lat_f)
        for idx, (hd, bd, _) in enumerate(ins_items(spec, 3)):
            ry = 3.12 + idx * 1.24
            if show_l2:
                _draw_rounded_box(draw, 8.80, ry, 4.07, 1.12, fill_hex=tok["panel"], border_hex=tok["border"], border_px=1, radius=0.06)
            if show_l3:
                _draw_head_body(draw, 8.96, ry + 0.12, 3.75, 0.88, heading=f"0{idx + 1} · {hd[:12]}", body=bd[:32], head_pt=14.5, body_pt=14.0, head_color=tok["cobalt"], body_color=tok["muted"], ea_font=ea_f, latin_font=lat_f)

    elif lid == LayoutId.fg_lever_table_savings:
        tok = consult_tokens(pal)
        levers = list(dd.get("levers") or [("平台架构重构", "统一研发代码底座", "0.8", "压缩重复测试环境与许可支出"), ("组织层级精简", "区域大区扁平协同", "1.9", "管理跨度从 1:5 提升至 1:8"), ("供应链集采", "核心器件双源招标", "0.6", "Top 20 器件单价压降 14%"), ("交付自动化", "产线标定脚本化", "0.9", "单台质谱联调工时降低 32%"), ("算力冷热分层", "集群波谷弹性调度", "0.3", "闲置算力利用率提升至 78%")])[:5]
        if show_l2:
            _draw_elevated_box(canvas, 0.46, 1.24, 3.40, 5.10, fill_hex="#FFFFFF", border_hex=tok["border"], border_px=1, radius=0.06)
            draw = ImageDraw.Draw(canvas)
        fig_box = get_flagship_figure_box(LayoutId.fg_lever_table_savings)
        assert fig_box is not None
        draw = _render_fig_or_placeholder_pil(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_f=ea_f, lat_f=lat_f)
        if show_l3:
            _draw_text_box(draw, 0.60, 1.32, 3.12, 0.38, "年度降本对比 (亿元)", size_pt=14.5, bold=True, color_hex=tok["cobalt"], align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 4.02, 1.24, 4.40, 0.36, "结构性增效杠杆", size_pt=14.5, bold=True, color_hex=tok["cobalt"], ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 8.52, 1.24, 1.00, 0.36, "收益", size_pt=14.5, bold=True, color_hex=tok["red"], align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 9.66, 1.24, 3.21, 0.36, "落地举证", size_pt=14.5, bold=True, color_hex=tok["cobalt"], ea_font=ea_f, latin_font=lat_f)
        for idx, (lh, ld, lval, lex) in enumerate(levers):
            ry = 1.66 + idx * 0.90
            if show_l2:
                _draw_rounded_box(draw, 4.02, ry, 1.74, 0.78, fill_hex=tok["cobalt"], border_hex=None, radius=0.06)
                _draw_rounded_box(draw, 5.82, ry, 2.60, 0.78, fill_hex=tok["panel"], border_hex=tok["border"], border_px=1, radius=0.06)
                _draw_rounded_box(draw, 8.52, ry, 1.00, 0.78, fill_hex="#FFFFFF", border_hex=tok["red"], border_px=2, dashed=True, radius=0.06)
                _draw_rounded_box(draw, 9.66, ry, 3.21, 0.78, fill_hex="#FFFFFF", border_hex=tok["border"], border_px=2, dashed=True, radius=0.06)
            if show_l3:
                _draw_text_box(draw, 4.08, ry, 1.62, 0.78, str(lh)[:10], size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 5.92, ry, 2.40, 0.78, str(ld)[:18], size_pt=14.0, color_hex=tok["ink"], ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 8.54, ry, 0.96, 0.78, str(lval), size_pt=16.5, bold=True, color_hex=tok["red"], align="center", ea_font=ea_f, latin_font=mono_f)
                _draw_text_box(draw, 9.76, ry, 3.01, 0.78, str(lex)[:20], size_pt=14.0, color_hex=tok["muted"], ea_font=ea_f, latin_font=lat_f)
        total_v = str(dd.get("total_savings") or "4.5 亿元")
        if show_l2:
            _draw_rounded_box(draw, 0.46, 6.22, 7.96, 0.50, fill_hex=tok["panel"], border_hex=tok["border"], border_px=1, radius=0.06)
            _draw_rounded_box(draw, 8.52, 6.22, 4.35, 0.50, fill_hex=tok["cobalt"], border_hex=None, radius=0.06)
        if show_l3:
            _draw_text_box(draw, 0.66, 6.22, 7.56, 0.50, str(dd.get("summary") or "结构性杠杆组合可稳定将年度运营费用率压降至 < 62%"), size_pt=14.5, bold=True, color_hex=tok["ink"], ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 8.62, 6.22, 4.15, 0.50, f"合计降本增效：{total_v}", size_pt=15.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=mono_f)

    elif lid == LayoutId.fg_butterfly_vs_bars:
        tok = consult_tokens(pal)
        rows = list(dd.get("rows") or [("一月", 87.4, 112.0), ("三月", 92.5, 118.4), ("五月", 98.4, 126.0), ("七月", 109.7, 141.2), ("九月", 138.6, 162.5), ("十一月", 154.3, 181.8)])[:6]
        max_v = max([max(float(a), float(b)) for _, a, b in rows] + [1.0])
        if show_l2:
            _draw_rounded_box(draw, 0.46, 1.24, 5.74, 0.64, fill_hex=tok["cobalt"], border_hex=None, radius=0.08)
            _draw_rounded_box(draw, 7.13, 1.24, 5.74, 0.64, fill_hex=tok["red"], border_hex=None, radius=0.08)
            _draw_aa_circle(canvas, 6.667, 1.56, 0.34, fill_hex="#FFFFFF", border_hex=tok["cobalt"], border_px=2.5)
            _draw_aa_circle(canvas, 1.26, 4.30, 0.68, fill_hex="#FFFFFF", border_hex=tok["cobalt"], border_px=3.0)
            _draw_aa_circle(canvas, 12.07, 4.30, 0.68, fill_hex="#FFFFFF", border_hex=tok["red"], border_px=3.0)
            draw = ImageDraw.Draw(canvas)
        if show_l3:
            _draw_text_box(draw, 0.62, 1.24, 5.42, 0.64, str(dd.get("left_head") or "2025 实际基线：1,293.2 万"), size_pt=16.5, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=mono_f)
            _draw_text_box(draw, 7.29, 1.24, 5.42, 0.64, str(dd.get("right_head") or "2026 目标跃升：1,649.7 万"), size_pt=16.5, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=mono_f)
            _draw_text_box(draw, 6.32, 1.32, 0.68, 0.48, "VS", size_pt=14.5, bold=True, color_hex=tok["cobalt"], align="center", ea_font=ea_f, latin_font=mono_f)
            _draw_text_box(draw, 0.64, 3.96, 1.24, 0.68, "2025", size_pt=20.0, bold=True, color_hex=tok["cobalt"], align="center", ea_font=ea_f, latin_font=mono_f)
            _draw_text_box(draw, 11.45, 3.96, 1.24, 0.68, "2026", size_pt=20.0, bold=True, color_hex=tok["red"], align="center", ea_font=ea_f, latin_font=mono_f)
        for idx, (lbl, lv, rv) in enumerate(rows):
            ry = 2.18 + idx * 0.74
            lw = max(0.65, 3.74 * (float(lv) / max_v))
            rw = max(0.65, 3.74 * (float(rv) / max_v))
            if show_l2:
                _draw_rounded_box(draw, 6.18, ry, 0.98, 0.52, fill_hex=tok["panel"], border_hex=tok["border"], border_px=1, radius=0.14)
                _draw_rounded_box(draw, 6.04 - lw, ry + 0.04, lw, 0.44, fill_hex=tok["cobalt"], border_hex=None, radius=0.06)
                _draw_rounded_box(draw, 7.30, ry + 0.04, rw, 0.44, fill_hex=tok["red"], border_hex=None, radius=0.06)
            if show_l3:
                _draw_text_box(draw, 6.20, ry, 0.94, 0.52, str(lbl)[:6], size_pt=14.0, bold=True, color_hex=tok["ink"], align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 6.04 - lw + 0.08, ry + 0.04, max(0.60, lw - 0.16), 0.44, f"{lv}", size_pt=14.0, bold=True, color_hex="#FFFFFF", align="left", ea_font=ea_f, latin_font=mono_f)
                _draw_text_box(draw, 7.30 + 0.08, ry + 0.04, max(0.60, rw - 0.16), 0.44, f"{rv}", size_pt=14.0, bold=True, color_hex="#FFFFFF", align="right", ea_font=ea_f, latin_font=mono_f)

    elif lid == LayoutId.fg_funnel_aarrr_metrics:
        tok = consult_tokens(pal)
        tiers = list(dd.get("tiers") or [("ACQUISITION · 获客", "学术大会与渠道曝光引流", "点击转化 +24%", "注册成本 -17%"), ("ACTIVATION · 激活", "零配置样机试用首日导出", "首日完成率 68%", "TTV < 3min"), ("RETENTION · 留存", "团队模板库沉淀周活复用", "30 日留存 48%", "NDR 118%"), ("REVENUE · 变现", "专业版订阅与整机增购", "客单价 +36%", "毛利率 78%"), ("REFERRAL · 传播", "实验室口碑与协作分享裂变", "自然引荐 39%", "LTV/CAC 4.6")])[:5]
        tier_cols = [tok["cobalt"], tok["steel"], blend_with_white(tok["cobalt"], 0.45), tok["red"], blend_with_white(tok["red"], 0.28)]
        if show_l3:
            _draw_text_box(draw, 5.20, 1.20, 4.50, 0.36, "核心转化策略与动作", size_pt=14.5, bold=True, color_hex=tok["cobalt"], ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 9.90, 1.20, 2.97, 0.36, "关键量化指标", size_pt=14.5, bold=True, color_hex=tok["red"], align="center", ea_font=ea_f, latin_font=lat_f)
        for idx, (tlbl, tact, km1, km2) in enumerate(tiers):
            ty = 1.62 + idx * 1.02
            w_top, w_bot = 4.46 - idx * 0.56, 3.92 - idx * 0.52
            if show_l2:
                _draw_aa_polygon(canvas, trapezoid_pts(2.70, ty, w_top, w_bot, 0.90), fill_hex=tier_cols[idx], border_hex="#FFFFFF", border_px=1.5)
                draw = ImageDraw.Draw(canvas)
                _draw_rounded_box(draw, 5.20, ty + 0.04, 4.50, 0.82, fill_hex=tok["panel"], border_hex=tok["border"], border_px=1, radius=0.06)
                _draw_rounded_box(draw, 9.90, ty + 0.04, 1.44, 0.82, fill_hex=tier_cols[idx], border_hex=None, radius=0.06)
                _draw_rounded_box(draw, 11.44, ty + 0.04, 1.43, 0.82, fill_hex="#FFFFFF", border_hex=tier_cols[idx], border_px=2, radius=0.06)
            if show_l3:
                _draw_text_box(draw, 2.70 - w_bot * 0.48, ty + 0.04, w_bot * 0.96, 0.82, str(tlbl)[:18], size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=mono_f)
                _draw_text_box(draw, 5.36, ty + 0.08, 4.18, 0.74, str(tact)[:26], size_pt=14.0, color_hex=tok["ink"], ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 9.94, ty + 0.08, 1.36, 0.74, str(km1)[:12], size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=mono_f)
                _draw_text_box(draw, 11.48, ty + 0.08, 1.35, 0.74, str(km2)[:12], size_pt=14.0, bold=True, color_hex=tier_cols[idx], align="center", ea_font=ea_f, latin_font=mono_f)

    elif lid == LayoutId.fg_pyramid_3d_layers:
        tok = consult_tokens(pal)
        bands = list(dd.get("bands") or [("塔尖 · 核心结论", "聚焦高毛利质谱产线与全球化直销双轮驱动，5 年净利目标翻倍"), ("中层 · 三维支撑", "1. 部件自研可控降本 18%\n2. 海外交付网络本地化提效 2.1x\n3. 订阅数据软件留存率提升至 118%"), ("底层 · 基石保障", "研发与供应链数字化中台贯通，高危交付风险实现季度级熔断")])[:3]
        badges = list(dd.get("badges") or ["结论先行", "归类分组", "逻辑递进"])[:3]
        for idx, ((bh, bb), ry, rh) in enumerate(zip(bands, [1.32, 2.58, 5.18], [1.10, 2.44, 1.42])):
            col = tok["red"] if idx == 2 else tok["cobalt"]
            if show_l2:
                _draw_rounded_box(draw, 0.46, ry, 1.44, rh, fill_hex=col, border_hex=None, radius=0.06)
                _draw_rounded_box(draw, 2.02, ry, 4.62, rh, fill_hex=tok["panel"], border_hex=tok["border"], border_px=1, radius=0.06)
            if show_l3:
                _draw_text_box(draw, 0.50, ry + 0.08, 1.36, rh - 0.16, str(bh)[:10], size_pt=14.5, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 2.20, ry + 0.12, 4.26, rh - 0.24, str(bb)[:90], size_pt=14.0, color_hex=tok["ink"], line_spacing=1.28, ea_font=ea_f, latin_font=lat_f)
        px = 8.76
        tier_defs = [(1.62, 0.04, 1.06, 0.96, tok["cobalt"], tok["steel"], "结论"), (2.68, 1.12, 2.16, 1.06, tok["steel"], tok["cobalt"], "论点组"), (3.84, 2.22, 3.26, 1.16, blend_with_white(tok["cobalt"], 0.30), tok["steel"], "论据拆解"), (5.10, 3.32, 4.30, 1.24, tok["red"], blend_with_white(tok["red"], 0.28), "支撑材料")]
        for top_y, wt, wb, th, c_l, c_r, lbl in tier_defs:
            if show_l2:
                lf, rf = pyramid_tier_faces(px, top_y, wt, wb, th, skew_y=0.08)
                _draw_aa_polygon(canvas, lf, fill_hex=c_l, border_hex="#FFFFFF", border_px=1.5)
                _draw_aa_polygon(canvas, rf, fill_hex=c_r, border_hex="#FFFFFF", border_px=1.5)
            draw = ImageDraw.Draw(canvas)
            if show_l3:
                _draw_text_box(draw, px - wb * 0.45, top_y + th * 0.35, wb * 0.90, th * 0.50, lbl, size_pt=14.5, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
        for bi, btxt in enumerate(badges):
            by = 2.08 + bi * 1.82
            bcol = tok["red"] if bi == 2 else (tok["steel"] if bi == 1 else tok["cobalt"])
            if show_l2:
                _draw_aa_circle(canvas, 12.14, by, 0.68, fill_hex=bcol, border_hex="#FFFFFF", border_px=2.5)
                draw = ImageDraw.Draw(canvas)
            if show_l3:
                _draw_text_box(draw, 11.54, by - 0.36, 1.20, 0.72, str(btxt)[:8], size_pt=15.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)

    elif lid == LayoutId.fg_risk_response_pills:
        tok = consult_tokens(pal)
        pairs = list(dd.get("pairs") or [("核心器件断供风险", "关键传感器交期波动", "安全库存 + 双源备货", "关键器件 90 天缓冲库存与国产替代认证"), ("海外本地合规壁垒", "多国计量标准差异", "本地化认证先行", "设立欧洲校准测试分站实现出厂即合规"), ("软件交付质量风险", "跨端数据版本冲突", "灰度熔断 + 自动化回滚", "上线异常率超 0.5% 自动切换热备镜像")])[:3]
        if show_l3:
            _draw_text_box(draw, 1.60, 1.22, 3.60, 0.40, "风险识别  RISK MANAGEMENT", size_pt=15.5, bold=True, color_hex=tok["cobalt"], align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 8.13, 1.22, 3.60, 0.40, "应对策略  MITIGATION POLICY", size_pt=15.5, bold=True, color_hex=tok["red"], align="center", ea_font=ea_f, latin_font=lat_f)
        if show_l2:
            _draw_arrow_line(draw, 6.667, 1.72, 6.667, 6.66, tok["steel"], width=2, dashed=True)
        for idx, (rk_h, rk_b, rs_h, rs_b) in enumerate(pairs):
            ry = 1.84 + idx * 1.66
            col = tok["red"] if idx == 2 else (tok["steel"] if idx == 1 else tok["cobalt"])
            if show_l2:
                _draw_rounded_box(draw, 0.46, ry, 5.60, 1.40, fill_hex=tok["panel"], border_hex=tok["border"], border_px=1, radius=0.45)
                _draw_rounded_box(draw, 0.46, ry, 2.02, 1.40, fill_hex=col, border_hex=None, radius=0.45)
                _draw_rounded_box(draw, 7.27, ry, 5.60, 1.40, fill_hex=tok["panel"], border_hex=tok["border"], border_px=1, radius=0.45)
                _draw_rounded_box(draw, 10.85, ry, 2.02, 1.40, fill_hex=col, border_hex=None, radius=0.45)
                _draw_aa_circle(canvas, 6.667, ry + 0.70, 0.34, fill_hex="#FFFFFF", border_hex=col, border_px=3.0)
                draw = ImageDraw.Draw(canvas)
            if show_l3:
                _draw_text_box(draw, 0.56, ry + 0.14, 1.82, 1.12, str(rk_h)[:12], size_pt=14.5, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 2.62, ry + 0.14, 3.24, 1.12, str(rk_b)[:38], size_pt=14.0, color_hex=tok["ink"], ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 6.32, ry + 0.46, 0.69, 0.48, f"0{idx + 1}", size_pt=14.0, bold=True, color_hex=col, align="center", ea_font=ea_f, latin_font=mono_f)
                _draw_text_box(draw, 10.95, ry + 0.14, 1.82, 1.12, str(rs_h)[:12], size_pt=14.5, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 7.46, ry + 0.14, 3.24, 1.12, str(rs_b)[:38], size_pt=14.0, color_hex=tok["ink"], ea_font=ea_f, latin_font=lat_f)

    elif lid == LayoutId.fg_6step_chevron_flow:
        tok = consult_tokens(pal)
        top_l = str(dd.get("project_note") or "项目说明：围绕 2026 Q4–2027 全链路实施建立 6 步标准闭环，每两周里程碑验收。")
        top_r = str(dd.get("exec_note") or "执行要点：重点节点单元测试与合规覆盖 >= 85%，异常超过 24 小时强制触发升级。")
        steps = list(dd.get("steps") or [("启动与目标", "明确范围与交付物；组建跨部门班子"), ("计划与任务", "拆解里程碑甘特；锁定核心预算"), ("执行与监控", "双周站会同步进度；实时看板追踪偏差"), ("检查与评审", "阶段门禁核验；偏差根因专项复盘"), ("问题与优化", "客户反馈快速迭代；更新风险清单"), ("收尾与交付", "交付物归档沉淀；召开复盘总结会")])[:6]
        if show_l2:
            _draw_rounded_box(draw, 0.46, 1.24, 5.76, 1.04, fill_hex=tok["panel"], border_hex=tok["cobalt"], border_px=2, radius=0.06)
            _draw_rounded_box(draw, 7.11, 1.24, 5.76, 1.04, fill_hex=tok["panel"], border_hex=tok["red"], border_px=2, radius=0.06)
            _draw_aa_circle(canvas, 6.667, 1.76, 0.36, fill_hex=tok["cobalt"], border_hex="#FFFFFF", border_px=2.5)
            draw = ImageDraw.Draw(canvas)
        if show_l3:
            _draw_text_box(draw, 0.66, 1.32, 5.36, 0.88, top_l[:56], size_pt=14.0, color_hex=tok["ink"], ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 7.31, 1.32, 5.36, 0.88, top_r[:56], size_pt=14.0, color_hex=tok["ink"], ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 6.32, 1.52, 0.69, 0.48, "6步", size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
        cw, gap = 1.92, 0.175
        for idx, (sh, sb) in enumerate(steps):
            sx = 0.46 + idx * (cw + gap)
            col = tok["red"] if idx == 3 else tok["cobalt"]
            if show_l2:
                _draw_elevated_box(canvas, sx, 2.54, cw, 4.16, fill_hex="#FFFFFF", border_hex=col, border_px=2, radius=0.08)
                draw = ImageDraw.Draw(canvas)
                draw.line([_px(sx + 0.24), _px(3.24), _px(sx + cw - 0.24), _px(3.24)], fill=hex_to_rgb(col), width=2)
                if idx < 5:
                    _draw_aa_circle(canvas, sx + cw + gap * 0.5, 4.62, 0.18, fill_hex="#FFFFFF", border_hex=tok["cobalt"], border_px=2.0)
                    draw = ImageDraw.Draw(canvas)
            if show_l3:
                _draw_text_box(draw, sx + 0.10, 2.66, cw - 0.20, 0.54, f"0{idx + 1}", size_pt=26.0, bold=True, color_hex=col, align="center", ea_font=ea_f, latin_font=mono_f)
                _draw_head_body(draw, sx + 0.14, 3.36, cw - 0.28, 3.16, heading=str(sh)[:8], body=str(sb)[:46], head_pt=15.5, body_pt=14.0, head_color=col, body_color=tok["muted"], ea_font=ea_f, latin_font=lat_f)
    else:
        return False

    draw = ImageDraw.Draw(canvas)
    _render_flagship_footer_pil(canvas, draw, spec, deck, pal, theme, show_l2=show_l2, show_l3=show_l3)
    return True
