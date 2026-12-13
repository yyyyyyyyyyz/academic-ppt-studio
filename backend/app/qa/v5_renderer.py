"""1920x1080 High-DPI Preview Renderer for v5.0 Defense Modular & Consulting Layouts.

Matches v5_layouts.py & native_visuals.py 1-to-1 (at 144 px/in) including:
- Elevated pure-white (#FFFFFF) cards with soft Gaussian drop shadows and crisp #D6E0EC borders
- Dedicated split-panel 目录 (TOC) preview with geometric hexagons & full wrapped title
- Deep-navy bilingual trapezoid cutout top header bar + double vector chevrons
- True native-style lowered subscripts and raised superscripts via parse_markup_segments
- Edge-anchored 3D callout leaders with target anchor dots & pocket subsite overlays
"""

from __future__ import annotations

import math
import re
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from ..builder.v5_layouts import (
    _clean_section_heading,
    _rounded_trapezoid_pts,
    _sidebar_arch_top_pts,
    _split_bilingual,
    extract_visual_metric_bars,
    get_v5_figure_box,
    _pack_canvas_hex,
    split_card_head_body,
)
from ..builder.xml_utils import (
    detect_highlight_metric,
    parse_markup_segments,
    split_editorial_points,
)
from ..disciplines import get_discipline
from ..figure_factory.palettes import ScientificPalette, blend_with_white, get_palette, hex_to_rgb
from ..figure_factory.vector_mech import compute_external_bitangents
from ..schemas.deck_spec import DeckSpec, FigureBoxIn, InsightItem, KpiItem, LayoutId, SlideSpec, TemplatePackId, V5_LAYOUT_IDS
from .font_resolver import (
    font_has_char,
    is_single_weight_display_font,
    latin_optical_scale,
    optical_bold_stroke_px,
    resolve_pil_font,
)


SCALE = 144.0  # 13.333 * 144 = 1920 x 1080


def _px(val_in: float) -> int:
    return int(round(val_in * SCALE))


def _resolve_strategy_badge_color(raw: Optional[str], pal: ScientificPalette, idx: int) -> str:
    """Resolve strategy card badge color dynamically against active palette multi-color roles."""
    roles = pal.slide_roles()
    accents = roles["accents"]
    val = (raw or "").strip()
    if not val or val in ("s1", "#00468B", "#D97706"):
        return accents[idx % 4]
    if val == "s2":
        return roles["c2"]
    if val == "s3":
        return roles["c3"]
    if val == "alert":
        return roles["alert"]
    if val in ("s4", "s5", "s6", "ink", "muted"):
        return pal.token(val)
    return val


def _has_cjk(text: str) -> bool:
    return any(
        "\u3000" <= ch <= "\u303f" or "\u4e00" <= ch <= "\u9fff" or "\uff00" <= ch <= "\uffef"
        for ch in text
    )


def _v5_seg_width(draw: ImageDraw.ImageDraw, txt: str, fnt: ImageFont.FreeTypeFont) -> float:
    w = draw.textlength(txt, font=fnt)
    f_path = str(getattr(fnt, "path", "") or "").lower()
    if txt and "smiley" in f_path:
        sz = max(10, int(getattr(fnt, "size", 24)))
        w += len(txt) * max(1.0, sz * 0.03)
    return float(w)


def _draw_glyph_safe_run(
    draw: ImageDraw.ImageDraw,
    x: float,
    y: float,
    txt: str,
    fnt: ImageFont.FreeTypeFont,
    fill_rgb: Tuple[int, int, int],
    *,
    bold: bool = False,
) -> float:
    """Draw text with per-character fallback, Cormorant lining numerals, and optical bold/tracking."""
    if not txt:
        return x
    f_path = str(getattr(fnt, "path", "") or "")
    f_low = f_path.lower()
    sz = max(10, int(getattr(fnt, "size", 24)))
    is_smiley = "smiley" in f_low
    need_corm_lining = ("cormorant" in f_low) and ("italic" not in f_low) and any(ch.isdigit() for ch in txt)
    if (not need_corm_lining) and (not is_smiley) and ((not f_path) or all(font_has_char(f_path, ch) for ch in txt)):
        sw = optical_bold_stroke_px(f_path, sz, is_bold=bold, dpi=SCALE)
        if sw > 0:
            draw.text((x, y), txt, font=fnt, fill=fill_rgb, stroke_width=sw, stroke_fill=fill_rgb)
        else:
            draw.text((x, y), txt, font=fnt, fill=fill_rgb)
        return x + draw.textlength(txt, font=fnt)

    fb_cjk = resolve_pil_font(sz, is_cjk=True, bold=bold, ea_font="Noto Sans SC", latin_font="Inter")
    fb_lat = resolve_pil_font(sz, is_cjk=False, bold=bold, ea_font="Noto Sans SC", latin_font="Inter")
    lining_lat = resolve_pil_font(max(10, int(round(sz * 0.94))), is_cjk=False, bold=bold, ea_font="Noto Sans SC", latin_font="Source Serif 4") if need_corm_lining else None
    tpx = max(1.0, sz * 0.03) if is_smiley else 0.0
    cx = x
    for ch in txt:
        if lining_lat is not None and ch.isdigit():
            use_f = lining_lat
        else:
            use_f = fnt if ((not f_path) or font_has_char(f_path, ch)) else (fb_cjk if _has_cjk(ch) else fb_lat)
        use_p = str(getattr(use_f, "path", "") or "")
        sw = optical_bold_stroke_px(use_p, sz, is_bold=bold, dpi=SCALE)
        if sw > 0:
            draw.text((cx, y), ch, font=use_f, fill=fill_rgb, stroke_width=sw, stroke_fill=fill_rgb)
        else:
            draw.text((cx, y), ch, font=use_f, fill=fill_rgb)
        cx += draw.textlength(ch, font=use_f) + tpx
    return cx


def _font(
    size_pt: float,
    bold: bool = False,
    text_hint: str = "",
    ea_font: str = "Noto Sans SC",
    latin_font: str = "Inter",
) -> ImageFont.FreeTypeFont:
    px = max(10, int(round(max(7.5, size_pt) * (SCALE / 72.0))))
    return resolve_pil_font(
        px,
        is_cjk=_has_cjk(text_hint),
        bold=bold,
        ea_font=ea_font,
        latin_font=latin_font,
    )


def _draw_dashed_line(
    draw: ImageDraw.ImageDraw,
    x1: int, y1: int, x2: int, y2: int,
    fill: Tuple[int, int, int],
    width: int = 2,
    dash: int = 10,
    gap: int = 7,
) -> None:
    dx, dy = x2 - x1, y2 - y1
    dist = math.hypot(dx, dy)
    if dist < 1:
        return
    ux, uy = dx / dist, dy / dist
    pos = 0.0
    while pos < dist:
        end = min(pos + dash, dist)
        draw.line([x1 + ux * pos, y1 + uy * pos, x1 + ux * end, y1 + uy * end], fill=fill, width=width)
        pos += dash + gap


def _draw_rounded_box(
    draw: ImageDraw.ImageDraw,
    l_in: float, t_in: float, w_in: float, h_in: float,
    fill_hex: Optional[str] = "#FFFFFF",
    border_hex: Optional[str] = "#D6E0EC",
    border_px: int = 1,
    dashed: bool = False,
    radius: float = 0.08,
) -> None:
    x0, y0 = _px(l_in), _px(t_in)
    x1, y1 = _px(l_in + w_in), _px(t_in + h_in)
    rad = max(4, int(round(min(x1 - x0, y1 - y0) * radius)))
    fill_rgb = (*hex_to_rgb(fill_hex), 255) if fill_hex else None

    if not dashed:
        out_rgb = (*hex_to_rgb(border_hex), 255) if (border_hex and border_px > 0) else None
        draw.rounded_rectangle([x0, y0, x1, y1], radius=rad, fill=fill_rgb, outline=out_rgb, width=border_px)
    else:
        if fill_rgb:
            draw.rounded_rectangle([x0, y0, x1, y1], radius=rad, fill=fill_rgb)
        if border_hex:
            bc = hex_to_rgb(border_hex)
            _draw_dashed_line(draw, x0 + rad, y0, x1 - rad, y0, bc, width=border_px)
            _draw_dashed_line(draw, x0 + rad, y1, x1 - rad, y1, bc, width=border_px)
            _draw_dashed_line(draw, x0, y0 + rad, x0, y1 - rad, bc, width=border_px)
            _draw_dashed_line(draw, x1, y0 + rad, x1, y1 - rad, bc, width=border_px)
            draw.arc([x0, y0, x0 + 2 * rad, y0 + 2 * rad], 180, 270, fill=bc, width=border_px)
            draw.arc([x1 - 2 * rad, y0, x1, y0 + 2 * rad], 270, 360, fill=bc, width=border_px)
            draw.arc([x0, y1 - 2 * rad, x0 + 2 * rad, y1], 90, 180, fill=bc, width=border_px)
            draw.arc([x1 - 2 * rad, y1 - 2 * rad, x1, y1], 0, 90, fill=bc, width=border_px)


def _draw_elevated_box(
    canvas: Image.Image,
    l_in: float, t_in: float, w_in: float, h_in: float,
    fill_hex: str = "#FFFFFF",
    border_hex: Optional[str] = "#D6E0EC",
    border_px: int = 1,
    dashed: bool = False,
    radius: float = 0.08,
    shadow_alpha: int = 6,
    blur_px: int = 3,
) -> None:
    """Draw a pure-white card (or 84% frosted glass / theme-matched card) with soft drop shadow."""
    from .theme_atelier_renderer import (
        ATELIER_THEMES,
        BENTO_BORDER,
        GLASS_CARD_ALPHA,
        MORANDI_CARD,
        MORANDI_RULE,
        draw_glass_rounded_rect,
        get_current_atelier_theme,
    )

    v_theme = get_current_atelier_theme()
    if v_theme in ATELIER_THEMES:
        f_up = (fill_hex or "").upper()
        if v_theme == "glassmorphism" and f_up in ("#FFFFFF", "#F8FAFC", "#F9FAFB", "#F2F4F7"):
            draw_glass_rounded_rect(
                canvas,
                l_in,
                t_in,
                w_in,
                h_in,
                radius=radius,
                alpha=GLASS_CARD_ALPHA,
                tint_hex="#FFFFFF",
                border_hex="#FFFFFF",
                border_alpha=240,
                border_px=max(1, border_px),
                shadow_alpha=max(12, shadow_alpha),
                blur_px=max(6, blur_px),
            )
            return
        if v_theme == "morandi_editorial" and f_up == "#FFFFFF":
            fill_hex = MORANDI_CARD
            if (border_hex or "").upper() in ("#D6E0EC", "#CBD5E1"):
                border_hex = MORANDI_RULE
        elif v_theme == "bento_grid" and (border_hex or "").upper() == "#D6E0EC":
            border_hex = BENTO_BORDER

    x0, y0 = _px(l_in), _px(t_in)
    x1, y1 = _px(l_in + w_in), _px(t_in + h_in)
    rad = max(4, int(round(min(x1 - x0, y1 - y0) * radius)))
    pad = blur_px * 2 + 6
    bx0, by0 = max(0, x0 - pad), max(0, y0 - pad)
    bx1, by1 = min(1920, x1 + pad), min(1080, y1 + pad + 4)
    sh_patch = Image.new("RGBA", (bx1 - bx0, by1 - by0), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh_patch)
    sd.rounded_rectangle(
        [x0 - bx0, y0 - by0 + 3, x1 - bx0, y1 - by0 + 3],
        radius=rad,
        fill=(15, 23, 42, shadow_alpha),
    )
    sh_patch = sh_patch.filter(ImageFilter.GaussianBlur(radius=blur_px))
    canvas.alpha_composite(sh_patch, dest=(bx0, by0))

    d = ImageDraw.Draw(canvas)
    _draw_rounded_box(d, l_in, t_in, w_in, h_in, fill_hex=fill_hex, border_hex=border_hex, border_px=border_px, dashed=dashed, radius=radius)


def _draw_chamfered_header_tab(
    canvas: Image.Image,
    draw: ImageDraw.ImageDraw,
    l_in: float, t_in: float, w_in: float, h_in: float,
    text: str,
    fill_hex: str,
    text_color: str = "#FFFFFF",
    radius: float = 0.18,
    size_pt: float = 14.0,
    ea_font: str = "Noto Sans SC",
    latin_font: str = "Inter",
    show_l2: bool = True,
    show_l3: bool = True,
) -> None:
    if show_l2:
        _draw_elevated_box(canvas, l_in, t_in, w_in, h_in, fill_hex=fill_hex, border_hex=None, border_px=0, radius=radius, shadow_alpha=18, blur_px=4)
        hi_rgb = hex_to_rgb(blend_with_white(fill_hex, 0.55))
        draw.line([_px(l_in + 0.16), _px(t_in + 0.03), _px(l_in + w_in - 0.16), _px(t_in + 0.03)], fill=hi_rgb, width=1)
    if show_l3:
        _draw_text_box(draw, l_in + 0.06, t_in, w_in - 0.12, h_in, text, size_pt=size_pt, bold=True, color_hex=text_color, align="center", ea_font=ea_font, latin_font=latin_font)


def _draw_trapezoid_cutout(draw: ImageDraw.ImageDraw, l_in: float, t_in: float, w_in: float, h_in: float, fill_hex: str = "#FFFFFF", slope: float = 0.055) -> None:
    x0, y0, x1, y1 = _px(l_in), _px(t_in), _px(l_in + w_in), _px(t_in + h_in)
    dx = int(round((x1 - x0) * slope))
    poly = [(x0 + dx, y0), (x1 - dx, y0), (x1, y1), (x0, y1)]
    draw.polygon(poly, fill=(*hex_to_rgb(fill_hex), 255))


def _draw_chevron(draw: ImageDraw.ImageDraw, l_in: float, t_in: float, w_in: float, h_in: float, fill_hex: str) -> None:
    x0, y0, x1, y1 = _px(l_in), _px(t_in), _px(l_in + w_in), _px(t_in + h_in)
    ym = (y0 + y1) // 2
    tip = max(5, min(int((x1 - x0) * 0.42), int((y1 - y0) * 0.48)))
    poly = [(x0, y0), (x1 - tip, y0), (x1, ym), (x1 - tip, y1), (x0, y1), (x0 + tip, ym)]
    draw.polygon(poly, fill=(*hex_to_rgb(fill_hex), 255))


def _draw_hexagon_outline(canvas: Image.Image, l_in: float, t_in: float, w_in: float, h_in: float, alpha: int = 36) -> None:
    x0, y0, x1, y1 = _px(l_in), _px(t_in), _px(l_in + w_in), _px(t_in + h_in)
    dx = int(round((x1 - x0) * 0.25))
    ym = (y0 + y1) // 2
    pts = [(x0 + dx, y0), (x1 - dx, y0), (x1, ym), (x1 - dx, y1), (x0 + dx, y1), (x0, ym), (x0 + dx, y0)]
    ov = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.line(pts, fill=(255, 255, 255, alpha), width=2)
    canvas.alpha_composite(ov)


def _draw_down_arrow(draw: ImageDraw.ImageDraw, cx_in: float, top_in: float, w_in: float, h_in: float, fill_hex: str) -> None:
    x0, y0 = _px(cx_in - w_in / 2), _px(top_in)
    x1, y1 = _px(cx_in + w_in / 2), _px(top_in + h_in)
    xm = (x0 + x1) // 2
    sw = max(4, (x1 - x0) // 4)
    y_head = y0 + int((y1 - y0) * 0.45)
    poly = [(xm - sw, y0), (xm + sw, y0), (xm + sw, y_head), (x1, y_head), (xm, y1), (x0, y_head), (xm - sw, y_head)]
    draw.polygon(poly, fill=(*hex_to_rgb(fill_hex), 255))


def _draw_right_arrow_shape(draw: ImageDraw.ImageDraw, l_in: float, cy_in: float, w_in: float, h_in: float, fill_hex: str) -> None:
    x0, y0 = _px(l_in), _px(cy_in - h_in / 2)
    x1, y1 = _px(l_in + w_in), _px(cy_in + h_in / 2)
    ym = (y0 + y1) // 2
    sh = max(3, (y1 - y0) // 4)
    x_head = x0 + int((x1 - x0) * 0.48)
    poly = [(x0, ym - sh), (x_head, ym - sh), (x_head, y0), (x1, ym), (x_head, y1), (x_head, ym + sh), (x0, ym + sh)]
    draw.polygon(poly, fill=(*hex_to_rgb(fill_hex), 255))


def _draw_left_arrow_shape(draw: ImageDraw.ImageDraw, l_in: float, cy_in: float, w_in: float, h_in: float, fill_hex: str) -> None:
    x0, y0 = _px(l_in), _px(cy_in - h_in / 2)
    x1, y1 = _px(l_in + w_in), _px(cy_in + h_in / 2)
    ym = (y0 + y1) // 2
    sh = max(3, (y1 - y0) // 4)
    x_head = x1 - int((x1 - x0) * 0.48)
    poly = [(x1, ym - sh), (x_head, ym - sh), (x_head, y0), (x0, ym), (x_head, y1), (x_head, ym + sh), (x1, ym + sh)]
    draw.polygon(poly, fill=(*hex_to_rgb(fill_hex), 255))


def _draw_polygon(
    draw: ImageDraw.ImageDraw,
    pts_in: Sequence[Tuple[float, float]],
    fill_hex: Optional[str],
    border_hex: Optional[str] = None,
    border_px: int = 1,
) -> None:
    if not pts_in:
        return
    poly = [(_px(x), _px(y)) for x, y in pts_in]
    fill_rgba = (*hex_to_rgb(fill_hex), 255) if fill_hex else None
    out_rgba = (*hex_to_rgb(border_hex), 255) if (border_hex and border_px > 0) else None
    if fill_rgba:
        draw.polygon(poly, fill=fill_rgba, outline=out_rgba if border_px <= 1 else None)
    elif out_rgba and border_px <= 1:
        draw.polygon(poly, fill=None, outline=out_rgba)
    if out_rgba and border_px > 1:
        draw.line(poly + [poly[0]], fill=out_rgba, width=border_px, joint="curve")


def _draw_vector_crest_mini(
    draw: ImageDraw.ImageDraw,
    cx_in: float,
    cy_in: float,
    diam_in: float,
    color_hex: str,
    monogram: str,
    ea_f: str,
    latin_f: str,
    show_l2: bool = True,
    show_l3: bool = True,
) -> None:
    r = diam_in * 0.5
    if show_l2:
        draw.ellipse(
            [_px(cx_in - r), _px(cy_in - r), _px(cx_in + r), _px(cy_in + r)],
            outline=hex_to_rgb(color_hex),
            width=2,
        )
    if show_l3:
        _draw_text_box(
            draw,
            cx_in - r,
            cy_in - r,
            diam_in,
            diam_in,
            monogram,
            size_pt=9.5,
            bold=True,
            color_hex=color_hex,
            align="center",
            ea_font=ea_f,
            latin_font=latin_f,
        )


_CJK_NO_LINE_START = set("，。、；：！？）》】」』%％.,;:!?)]}·—")
_CJK_NO_LINE_END = set("（《【「『([{")


def _wrap_styled_spans_raw(
    draw: ImageDraw.ImageDraw,
    spans: List[Tuple[str, Optional[str], bool, str]],
    max_w: float,
    eff_pt: float,
    ea_font: str = "Noto Sans SC",
    latin_font: str = "Inter",
) -> List[List[Tuple[str, ImageFont.FreeTypeFont, Optional[str], str]]]:
    """Wrap rich inline spans `(text, base_kind, bold_flag, color_hex)` with CJK kinsoku protection."""
    wrapped_lines: List[List[Tuple[str, ImageFont.FreeTypeFont, Optional[str], str]]] = []
    cur_line: List[Tuple[str, ImageFont.FreeTypeFont, Optional[str], str]] = []
    cur_w = 0.0

    def _flush():
        nonlocal cur_line, cur_w
        if cur_line:
            wrapped_lines.append(cur_line)
        cur_line = []
        cur_w = 0.0

    for sp_txt, b_kind, is_bold, col_hex in spans:
        pt_use = eff_pt * (0.72 if b_kind in ("sub", "sup") else 1.0)
        fnt_use = _font(pt_use, bold=is_bold, text_hint=sp_txt, ea_font=ea_font, latin_font=latin_font)

        if b_kind in ("sub", "sup"):
            w_tok = _v5_seg_width(draw, sp_txt, fnt_use)
            if cur_line and cur_w + w_tok > max_w:
                _flush()
            cur_line.append((sp_txt, fnt_use, b_kind, col_hex))
            cur_w += w_tok
            continue

        # Tokenize into whitespace, operator-glued ASCII numbers/units (e.g. `< 2.4%`), or single CJK / punctuation chars
        pieces = re.findall(r"\s+|(?:[<>≤≥≈±]\s*)?[A-Za-z0-9._/%+-]+|.", sp_txt)
        for piece in pieces:
            w_p = _v5_seg_width(draw, piece, fnt_use)
            is_kinsoku_start = len(piece) == 1 and piece in _CJK_NO_LINE_START
            if cur_line and cur_w + w_p > max_w:
                if not piece.strip():
                    continue
                if is_kinsoku_start and cur_w + w_p <= max_w * 1.07:
                    # Optical punctuation hang: keep trailing comma/period on previous line
                    pass
                elif is_kinsoku_start:
                    # Pull previous single character down with punctuation so line never starts with comma/period
                    last_t, last_f, last_bk, last_col = cur_line[-1]
                    if last_bk is None and len(last_t) > 1:
                        carry = last_t[-1]
                        cur_line[-1] = (last_t[:-1], last_f, None, last_col)
                        _flush()
                        cur_line.append((carry, last_f, None, last_col))
                        cur_w = _v5_seg_width(draw, carry, last_f)
                    else:
                        _flush()
                else:
                    # Check if previous token ended with an opening bracket (no-line-end)
                    last_t, last_f, last_bk, last_col = cur_line[-1]
                    if last_bk is None and len(last_t) >= 1 and last_t[-1] in _CJK_NO_LINE_END:
                        carry = last_t[-1]
                        if len(last_t) > 1:
                            cur_line[-1] = (last_t[:-1], last_f, None, last_col)
                        else:
                            cur_line.pop()
                        _flush()
                        cur_line.append((carry, last_f, None, last_col))
                        cur_w = _v5_seg_width(draw, carry, last_f)
                    else:
                        _flush()

            if cur_line and cur_line[-1][2] is None and cur_line[-1][3] == col_hex and cur_line[-1][1] == fnt_use:
                prev_t, prev_f, _, _ = cur_line[-1]
                cur_line[-1] = (prev_t + piece, prev_f, None, col_hex)
            else:
                cur_line.append((piece, fnt_use, None, col_hex))
            cur_w += w_p

    if cur_line:
        wrapped_lines.append(cur_line)
    return wrapped_lines or [[]]


def _wrap_styled_spans(
    draw: ImageDraw.ImageDraw,
    spans: List[Tuple[str, Optional[str], bool, str]],
    max_w: int,
    eff_pt: float,
    ea_font: str = "Noto Sans SC",
    latin_font: str = "Inter",
) -> List[List[Tuple[str, ImageFont.FreeTypeFont, Optional[str], str]]]:
    wrapped_lines = _wrap_styled_spans_raw(draw, spans, float(max_w), eff_pt, ea_font=ea_font, latin_font=latin_font)

    # Anti-orphan CJK balancing (v8.4): try balanced re-wrap before tucking
    if len(wrapped_lines) >= 2:
        last_ln = wrapped_lines[-1]
        prev_ln = wrapped_lines[-2]
        last_plain = "".join(t for t, _, _, _ in last_ln).strip()
        prev_plain = "".join(t for t, _, _, _ in prev_ln).strip()
        clean_last = last_plain.rstrip("。，、；：！？.,;:!?)）]")
        if 1 <= len(clean_last) <= 2 and len(prev_plain) >= 6:
            balanced = False
            for frac in (0.90, 0.84, 0.78):
                cand = _wrap_styled_spans_raw(draw, spans, float(max_w) * frac, eff_pt, ea_font=ea_font, latin_font=latin_font)
                if len(cand) == len(wrapped_lines):
                    c_clean = "".join(t for t, _, _, _ in cand[-1]).strip().rstrip("。，、；：！？.,;:!?)）]")
                    if len(c_clean) >= 3:
                        wrapped_lines = cand
                        balanced = True
                        break
            if not balanced:
                prev_w = sum(_v5_seg_width(draw, t, f) for t, f, _, _ in prev_ln)
                last_w = sum(_v5_seg_width(draw, t, f) for t, f, _, _ in last_ln)
                if prev_w + last_w <= max_w * 1.015:
                    prev_ln.extend(last_ln)
                    wrapped_lines.pop()
                elif prev_ln and prev_ln[-1][2] is None:
                    pt, pf, pbk, pcol = prev_ln[-1]
                    if len(pt) >= 5 and _has_cjk(pt[-2:]):
                        pull_n = 2 if len(clean_last) == 1 else 1
                        if not re.search(r"[A-Za-z0-9.%]$", pt[:-pull_n]):
                            carry = pt[-pull_n:]
                            prev_ln[-1] = (pt[:-pull_n], pf, pbk, pcol)
                            last_ln.insert(0, (carry, pf, pbk, pcol))

    return wrapped_lines or [[]]


def _tokenize_rich_lines(
    draw: ImageDraw.ImageDraw,
    text: str,
    max_w: int,
    eff_pt: float,
    bold: bool,
    highlight_phrase: Optional[str],
    ea_font: str,
    latin_font: str,
) -> List[List[Tuple[str, ImageFont.FreeTypeFont, Optional[str], bool]]]:
    """Split text into wrapped visual lines with CJK kinsoku protection & native sub/sup."""
    chunks: List[Tuple[str, bool]] = []
    if highlight_phrase and highlight_phrase in text:
        idx = text.index(highlight_phrase)
        if idx > 0:
            chunks.append((text[:idx], False))
        chunks.append((highlight_phrase, True))
        if idx + len(highlight_phrase) < len(text):
            chunks.append((text[idx + len(highlight_phrase):], False))
    else:
        chunks.append((text, False))

    raw_lines: List[List[Tuple[str, Optional[str], bool, str]]] = [[]]
    for c_txt, is_hi in chunks:
        for seg_txt, b_kind in parse_markup_segments(c_txt):
            if not seg_txt:
                continue
            sub_parts = seg_txt.split("\n")
            for p_i, sp in enumerate(sub_parts):
                if p_i > 0:
                    raw_lines.append([])
                if sp:
                    raw_lines[-1].append((sp, b_kind, bold or is_hi, "HI" if is_hi else "BASE"))

    wrapped_lines: List[List[Tuple[str, ImageFont.FreeTypeFont, Optional[str], bool]]] = []
    for r_spans in raw_lines:
        if not r_spans:
            wrapped_lines.append([])
            continue
        for w_line in _wrap_styled_spans(draw, r_spans, max_w, eff_pt, ea_font, latin_font):
            wrapped_lines.append([(t, f, bk, col == "HI") for t, f, bk, col in w_line])
    return wrapped_lines or [[]]


def _draw_structured_card_body(
    draw: ImageDraw.ImageDraw,
    l_in: float,
    t_in: float,
    w_in: float,
    h_in: float,
    text: str,
    *,
    size_pt: float = 14.0,
    color_hex: str = "#242E3C",
    accent_hex: str = "#2E475D",
    on_dark: bool = False,
    align: str = "left",
    valign: str = "middle",
    line_spacing: float = 1.36,
    para_space_pt: float = 5.5,
    max_points: int = 2,
    max_chars: int = 76,
    ea_font: str = "Noto Sans SC",
    latin_font: str = "Inter",
) -> None:
    """1:1 Pillow counterpart of `add_structured_card_body` — crisp multi-point editorial typography."""
    points = split_editorial_points(text, max_points=max_points, max_chars=max_chars)
    if not points:
        return
    eff_pt = max(9.0, size_pt)
    x0, y0, mw, mh = _px(l_in), _px(t_in), _px(w_in), _px(h_in)
    base_fnt = _font(eff_pt, bold=False, text_hint=text, ea_font=ea_font, latin_font=latin_font)
    base_sz = getattr(base_fnt, "size", 24)
    line_h = int(round(base_sz * line_spacing))
    para_gap = max(6, int(round(para_space_pt * (SCALE / 72.0))))

    use_bullet = len(points) >= 2 or bool(points[0][0])
    lead_color = "#FFFFFF" if on_dark else "#1A2029"
    body_color = "#FFFFFF" if on_dark else color_hex
    bullet_color = "#FFFFFF" if on_dark else accent_hex
    metric_color = "#FFFFFF" if on_dark else accent_hex

    para_blocks: List[List[List[Tuple[str, ImageFont.FreeTypeFont, Optional[str], str]]]] = []
    for lead, body in points:
        spans: List[Tuple[str, Optional[str], bool, str]] = []
        if use_bullet:
            spans.append(("▪ ", None, True, bullet_color))
        if lead:
            spans.append((f"{lead}：", None, True, lead_color))
        hi_metric = detect_highlight_metric(body)
        chunks: List[Tuple[str, bool]] = []
        if hi_metric and hi_metric in body:
            mi = body.index(hi_metric)
            if mi > 0:
                chunks.append((body[:mi], False))
            chunks.append((hi_metric, True))
            if mi + len(hi_metric) < len(body):
                chunks.append((body[mi + len(hi_metric):], False))
        else:
            chunks.append((body, False))
        for c_txt, is_hi in chunks:
            for seg_txt, b_kind in parse_markup_segments(c_txt):
                if seg_txt:
                    spans.append((seg_txt, b_kind, is_hi, metric_color if is_hi else body_color))
        para_blocks.append(_wrap_styled_spans(draw, spans, mw, eff_pt, ea_font, latin_font))

    total_lines = sum(len(blk) for blk in para_blocks)
    total_h = total_lines * line_h + max(0, len(para_blocks) - 1) * para_gap
    # Slight adaptive tightening ONLY if tall block barely exceeds mh
    if total_h > mh and total_lines > 0:
        line_h = max(int(base_sz * 1.16), int((mh - max(0, len(para_blocks) - 1) * 4) / total_lines))
        para_gap = 4
        total_h = total_lines * line_h + max(0, len(para_blocks) - 1) * para_gap

    if valign == "middle":
        cy = y0 + max(0, (mh - total_h) // 2)
    elif valign == "bottom":
        cy = y0 + max(0, mh - total_h)
    else:
        cy = y0

    for bi, blk in enumerate(para_blocks):
        for tokens in blk:
            lw = sum(draw.textlength(t_txt, font=t_fnt) for t_txt, t_fnt, _, _ in tokens)
            if align == "center":
                cx = x0 + (mw - lw) * 0.5
            elif align == "right":
                cx = x0 + mw - lw
            else:
                cx = float(x0)
            for t_txt, t_fnt, b_kind, col_hex in tokens:
                dy = 0
                if b_kind == "sub":
                    dy = int(round(base_sz * 0.30))
                elif b_kind == "sup":
                    dy = -int(round(base_sz * 0.16))
                cx = _draw_glyph_safe_run(draw, cx, cy + dy, t_txt, t_fnt, hex_to_rgb(col_hex), bold=False)
            cy += line_h
        if bi < len(para_blocks) - 1:
            cy += para_gap


def _draw_text_box(
    draw: ImageDraw.ImageDraw,
    l_in: float, t_in: float, w_in: float, h_in: float,
    text: str,
    size_pt: float = 14.0,
    bold: bool = False,
    color_hex: str = "#162032",
    highlight_phrase: Optional[str] = None,
    highlight_color_hex: Optional[str] = None,
    align: str = "left",
    valign: str = "middle",
    line_spacing: float = 1.15,
    ea_font: str = "Noto Sans SC",
    latin_font: str = "Inter",
) -> None:
    if not text:
        return
    eff_pt = max(9.0, size_pt)
    x0, y0, mw, mh = _px(l_in), _px(t_in), _px(w_in), _px(h_in)
    base_fnt = _font(eff_pt, bold=bold, text_hint=text, ea_font=ea_font, latin_font=latin_font)
    lines = _tokenize_rich_lines(draw, text, mw, eff_pt, bold, highlight_phrase, ea_font, latin_font)
    base_sz = getattr(base_fnt, "size", 24)
    line_h = int(round(base_sz * line_spacing))
    total_h = line_h * len(lines)

    if valign == "middle":
        cy = y0 + max(0, (mh - total_h) // 2)
    elif valign == "bottom":
        cy = y0 + max(0, mh - total_h)
    else:
        cy = y0

    base_rgb = hex_to_rgb(color_hex)
    hi_rgb = hex_to_rgb(highlight_color_hex or color_hex)

    for tokens in lines:
        lw = sum(_v5_seg_width(draw, t_txt, t_fnt) for t_txt, t_fnt, _, _ in tokens)
        if align == "center":
            cx = x0 + (mw - lw) * 0.5
        elif align == "right":
            cx = x0 + mw - lw
        else:
            cx = float(x0)

        for t_txt, t_fnt, b_kind, is_hi in tokens:
            dy = 0
            if b_kind == "sub":
                dy = int(round(base_sz * 0.28))
            elif b_kind == "sup":
                dy = -int(round(base_sz * 0.14))
            cx = _draw_glyph_safe_run(draw, cx, cy + dy, t_txt, t_fnt, hi_rgb if is_hi else base_rgb, bold=bold)
        cy += line_h


def _composite_figure_assets(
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
    if not spec.figure_spec or not any(a.png_path and Path(a.png_path).exists() for a in spec.figure_spec.assets):
        from .pdf_renderer import _draw_pdf_figure_fallback_pil
        _draw_pdf_figure_fallback_pil(
            canvas, draw, spec, pal, box, show_l1, show_l2, show_l3,
            ea_font=ea_font, latin_font=latin_font,
        )
        return
    from ..builder.academic_extras import apply_safe_figure_scale
    box = apply_safe_figure_scale(box, getattr(spec, "figure_scale", 1.0))
    src = spec.figure_spec.box_in
    sx = box.width / max(src.width, 1e-4)
    sy = box.height / max(src.height, 1e-4)

    def remap(pt: List[float]) -> List[float]:
        return [
            box.left + ((pt[0] - src.left) / max(src.width, 1e-4)) * box.width,
            box.top + ((pt[1] - src.top) / max(src.height, 1e-4)) * box.height,
        ]

    if show_l1:
        for asset in spec.figure_spec.assets:
            if not asset.png_path or not Path(asset.png_path).exists():
                continue
            nb = asset.norm_box if len(asset.norm_box) == 4 else [0.0, 0.0, 1.0, 1.0]
            ax = _px(box.left + nb[0] * box.width)
            ay = _px(box.top + nb[1] * box.height)
            aw = _px(nb[2] * box.width)
            ah = _px(nb[3] * box.height)
            reserve_lbl = bool(show_l3 and asset.label and (nb[1] + nb[3] > 0.90) and (nb[3] * box.height > 1.0))
            ah_fig = max(1, ah - _px(0.36)) if reserve_lbl else ah
            with Image.open(asset.png_path) as im:
                rgba = im.convert("RGBA")
                if asset.engine.value == "chemdraw_rdkit" and asset.physical_width_in and asset.physical_height_in:
                    lock_w = _px(asset.physical_width_in * min(sx, sy, 1.0))
                    lock_h = _px(asset.physical_height_in * min(sx, sy, 1.0))
                    sc = min(1.0, aw / max(lock_w, 1), ah_fig / max(lock_h, 1))
                    nw, nh = max(1, int(round(lock_w * sc))), max(1, int(round(lock_h * sc)))
                else:
                    sc = min(aw / max(rgba.width, 1), ah_fig / max(rgba.height, 1))
                    nw, nh = max(1, int(round(rgba.width * sc))), max(1, int(round(rgba.height * sc)))
                resized = rgba.resize((nw, nh), Image.Resampling.LANCZOS)
                canvas.alpha_composite(resized, dest=(ax + (aw - nw) // 2, ay + (ah_fig - nh) // 2))

            if show_l3 and asset.label:
                lbl_top = (box.top + nb[1] * box.height + nb[3] * box.height + 0.02) if (nb[1] + nb[3] <= 0.90) else (box.top + (nb[1] + nb[3]) * box.height - 0.34)
                _draw_text_box(draw, box.left + nb[0] * box.width, lbl_top, nb[2] * box.width, 0.34, asset.label, size_pt=14.0, bold=True, color_hex=pal.ink, align="center", line_spacing=1.10, ea_font=ea_font, latin_font=latin_font)

    for ov in spec.figure_spec.native_overlays:
        col_hex = pal.token(ov.color_token)
        col = hex_to_rgb(col_hex)
        if ov.type == "zoom_lens_frame" and ov.source_circle_in and ov.target_circle_in and show_l2:
            s_xy = remap(ov.source_circle_in[:2])
            t_xy = remap(ov.target_circle_in[:2])
            rs = min(sx, sy)
            sr, tr = ov.source_circle_in[2] * rs, ov.target_circle_in[2] * rs
            draw.ellipse([_px(s_xy[0] - sr), _px(s_xy[1] - sr), _px(s_xy[0] + sr), _px(s_xy[1] + sr)], outline=col, width=2)
            draw.ellipse([_px(t_xy[0] - tr), _px(t_xy[1] - tr), _px(t_xy[0] + tr), _px(t_xy[1] + tr)], outline=col, width=3)
            for p1, p2 in compute_external_bitangents((s_xy[0], s_xy[1], sr), (t_xy[0], t_xy[1], tr)):
                _draw_dashed_line(draw, _px(p1[0]), _px(p1[1]), _px(p2[0]), _px(p2[1]), col, width=2)
        elif ov.type in ("arrow", "dashed_connector", "reaction_arrow") and ov.from_in and ov.to_in:
            fp, tp = remap(ov.from_in), remap(ov.to_in)
            if show_l2:
                x1, y1, x2, y2 = _px(fp[0]), _px(fp[1]), _px(tp[0]), _px(tp[1])
                draw.line([x1, y1, x2, y2], fill=col, width=3)
                ang = math.atan2(y2 - y1, x2 - x1)
                ah = 14
                draw.polygon([(x2, y2), (x2 - ah * math.cos(ang - 0.45), y2 - ah * math.sin(ang - 0.45)), (x2 - ah * math.cos(ang + 0.45), y2 - ah * math.sin(ang + 0.45))], fill=col)
            if ov.label:
                if ov.type == "reaction_arrow":
                    parts = [p.strip() for p in ov.label.split("|", 1)]
                    top_lbl = parts[0]
                    bot_lbl = parts[1] if len(parts) > 1 else ""
                    span_w = abs(tp[0] - fp[0])
                    pill_w = min(1.30, max(1.04, span_w + 0.28))
                    cx_a = 0.5 * (fp[0] + tp[0])
                    cy_a = 0.5 * (fp[1] + tp[1])
                    if show_l2:
                        _draw_rounded_box(draw, cx_a - pill_w * 0.5, cy_a - 0.36, pill_w, 0.28, fill_hex="#FFFFFF", border_hex=col_hex, border_px=1, radius=0.45)
                    if show_l3:
                        _draw_text_box(draw, cx_a - pill_w * 0.5, cy_a - 0.36, pill_w, 0.28, top_lbl, size_pt=14.0, bold=True, color_hex=col_hex, align="center", line_spacing=1.0, ea_font=ea_font, latin_font=latin_font)
                        if bot_lbl:
                            _draw_text_box(draw, cx_a - pill_w * 0.5, cy_a + 0.10, pill_w, 0.26, bot_lbl, size_pt=14.0, bold=True, color_hex=pal.s2, align="center", line_spacing=1.0, ea_font=ea_font, latin_font=latin_font)
                elif show_l3:
                    mx = 0.5 * (fp[0] + tp[0]) - 0.95
                    my = min(fp[1], tp[1]) - 0.38
                    _draw_text_box(draw, mx, my, 1.90, 0.32, ov.label, size_pt=14.0, bold=True, color_hex=col_hex, align="center", line_spacing=1.1, ea_font=ea_font, latin_font=latin_font)
        elif ov.type == "pocket_subsite":
            if ov.source_circle_in:
                s_xy = remap(ov.source_circle_in[:2])
                rs = min(sx, sy)
                sr = ov.source_circle_in[2] * rs
                if show_l2:
                    # Subtle dashed pocket arc
                    cx_p, cy_p, r_p = _px(s_xy[0]), _px(s_xy[1]), _px(sr)
                    for deg in range(0, 360, 18):
                        draw.arc([cx_p - r_p, cy_p - r_p, cx_p + r_p, cy_p + r_p], deg, deg + 10, fill=col, width=2)
                if show_l3 and ov.label:
                    _draw_text_box(draw, s_xy[0] - 0.52, s_xy[1] - sr - 0.22, 1.04, 0.22, ov.label, size_pt=10.5, bold=True, color_hex=col_hex, align="center", ea_font=ea_font, latin_font=latin_font)
            if ov.from_in and ov.to_in:
                fp, tp = remap(ov.from_in), remap(ov.to_in)
                if show_l2:
                    x1, y1, x2, y2 = _px(fp[0]), _px(fp[1]), _px(tp[0]), _px(tp[1])
                    _draw_dashed_line(draw, x1, y1, x2, y2, col, width=2, dash=8, gap=5)
                    ang = math.atan2(y2 - y1, x2 - x1)
                    ah = 11
                    draw.polygon([(x2, y2), (x2 - ah * math.cos(ang - 0.45), y2 - ah * math.sin(ang - 0.45)), (x2 - ah * math.cos(ang + 0.45), y2 - ah * math.sin(ang + 0.45))], fill=col)
                    r_d = _px(0.045)
                    draw.ellipse([x1 - r_d, y1 - r_d, x1 + r_d, y1 + r_d], fill=(*col, 255), outline=(255, 255, 255, 255), width=2)
                if show_l3 and ov.sublabel:
                    _draw_text_box(draw, fp[0] - 0.65, fp[1] - 0.26, 1.30, 0.22, ov.sublabel, size_pt=10.5, bold=True, color_hex=col_hex, align="center", ea_font=ea_font, latin_font=latin_font)


def render_v5_toc_preview(
    spec: SlideSpec,
    deck: DeckSpec,
    output_png: Path | str,
    layers: Sequence[str] = ("L1", "L2", "L3"),
) -> Path:
    """Render differentiated TOC layouts at 1920x1080 matching v5_layouts.py / v8_suites_builder.py / flagship_layouts.py 1-to-1."""
    from .v8_suites_renderer import render_v8_toc_preview
    v8_out = render_v8_toc_preview(spec, deck, output_png, layers=layers)
    if v8_out is not None:
        return v8_out
    from .flagship_renderer import render_flagship_toc_preview
    fg_out = render_flagship_toc_preview(spec, deck, output_png, layers=layers)
    if fg_out is not None:
        return fg_out
    from .theme_atelier_renderer import render_atelier_toc_preview
    atelier_out = render_atelier_toc_preview(spec, deck, output_png, layers=layers)
    if atelier_out is not None:
        return atelier_out
    pal = get_palette(deck.meta.palette_id)
    roles = pal.slide_roles()
    accents, tints, borders = roles["accents"], roles["tints"], roles["borders"]
    fonts = deck.locked_standards.fonts or {}
    ea_f, lat_f = fonts.get("ea", "Noto Sans SC"), fonts.get("latin", "Inter")
    heading_ea = fonts.get("heading_ea") or ea_f
    heading_lat = fonts.get("heading_latin") or lat_f
    mono_f = fonts.get("mono") or lat_f
    show_l2, show_l3 = "L2" in layers, "L3" in layers

    bg_rgb = hex_to_rgb(_pack_canvas_hex(deck))
    canvas = Image.new("RGBA", (1920, 1080), (*bg_rgb, 255))
    draw = ImageDraw.Draw(canvas)
    from ..builder.v5_covers import _deck_monogram, _resolve_affiliation

    pack = getattr(deck.meta, "template_pack_id", TemplatePackId.editorial_precision)
    disc_toc = get_discipline(getattr(deck.meta, "discipline", None))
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
        # Suite 2 (PDF #1 P3): Left solid panel + centered 目录 / CONTENTS + Right soft-gray rounded capsule pills
        if show_l2:
            draw.rectangle([0, 0, _px(3.50), 1080], fill=hex_to_rgb(pal.s1))
            draw.line([_px(0.90), _px(4.02), _px(2.60), _px(4.02)], fill=hex_to_rgb(blend_with_white(pal.s1, 0.55)), width=2)
        if show_l3:
            _draw_text_box(draw, 0.40, 2.50, 2.70, 1.05, "目录", size_pt=54.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=heading_ea, latin_font=heading_lat)
            _draw_text_box(draw, 0.40, 4.34, 2.70, 0.44, "C O N T E N T S", size_pt=16.0, bold=False, color_hex="#FFFFFF", align="center", ea_font=heading_ea, latin_font=heading_lat)
        if aff_toc:
            _draw_vector_crest_mini(draw, 9.64, 0.54, 0.46, pal.s1, mono_toc, ea_f, lat_f, show_l2=show_l2, show_l3=show_l3)
            if show_l3:
                _draw_text_box(draw, 9.98, 0.32, 3.00, 0.44, aff_toc, size_pt=14.0, bold=True, color_hex=pal.s1, ea_font=ea_f, latin_font=lat_f)

        n = len(items)
        pill_h = 0.80 if n <= 4 else 0.70
        step_y = 1.18 if n <= 4 else (1.02 if n == 5 else 0.90)
        start_y = max(1.06, 3.92 - ((n - 1) * step_y + pill_h) * 0.5)
        for idx, raw in enumerate(items):
            ry = start_y + idx * step_y
            cn, _ = _split_bilingual(raw, idx)
            cn_clean = re.sub(r"^\d{1,2}\s*[.、．:：)）-]?\s*", "", cn).strip() or cn
            if show_l2:
                _draw_rounded_box(draw, 5.00, ry, 5.18, pill_h, fill_hex="#F2F3F5", border_hex=None, radius=0.50)
            if show_l3:
                _draw_text_box(draw, 5.36, ry, 0.88, pill_h, f"{idx + 1:02d}", size_pt=24.0, bold=True, color_hex=pal.s1, align="center", ea_font=ea_f, latin_font=mono_f)
                _draw_text_box(draw, 6.32, ry, 3.68, pill_h, cn_clean, size_pt=21.0, bold=True, color_hex=pal.ink, ea_font=heading_ea, latin_font=heading_lat)

        out_p = Path(output_png)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        canvas.convert("RGB").save(str(out_p), format="PNG")
        return out_p

    if pack == TemplatePackId.executive_minimal:
        # Suite 3 (PDF #2 P3): Left solid deep panel w/ 3-bar icon + white vertical trim + Right offset-shadow squares & dotted lines
        if show_l2:
            draw.rectangle([0, 0, _px(4.22), 1080], fill=hex_to_rgb(pal.s1))
            draw.line([_px(4.10), 0, _px(4.10), 1080], fill=(255, 255, 255), width=3)
            for mi in range(3):
                my = 0.36 + mi * 0.09
                draw.rectangle([_px(0.36), _px(my), _px(0.64), _px(my + 0.03)], fill=(255, 255, 255))
        if show_l3:
            _draw_text_box(draw, 0.50, 2.58, 3.10, 1.15, "目录", size_pt=58.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 0.50, 4.24, 3.10, 0.44, "C O N T E N T S", size_pt=17.0, bold=False, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
        if aff_toc:
            _draw_vector_crest_mini(draw, 9.64, 0.54, 0.46, pal.s1, mono_toc, ea_f, lat_f, show_l2=show_l2, show_l3=show_l3)
            if show_l3:
                _draw_text_box(draw, 9.98, 0.32, 3.00, 0.44, aff_toc, size_pt=14.0, bold=True, color_hex=pal.s1, ea_font=ea_f, latin_font=lat_f)

        n = len(items)
        sq = 0.74 if n <= 4 else 0.66
        step_y = 1.24 if n <= 4 else (1.06 if n == 5 else 0.94)
        start_y = max(1.06, 3.96 - ((n - 1) * step_y + sq) * 0.5)
        sh_hex = blend_with_white(pal.s1, 0.78)
        for idx, raw in enumerate(items):
            ry = start_y + idx * step_y
            cn, _ = _split_bilingual(raw, idx)
            cn_clean = re.sub(r"^\d{1,2}\s*[.、．:：)）-]?\s*", "", cn).strip() or cn
            if show_l2:
                _draw_rounded_box(draw, 5.40, ry, sq, sq, fill_hex=pal.s1, border_hex=None, radius=0.14)
                _draw_dashed_line(draw, _px(6.56), _px(ry + sq - 0.02), _px(12.44), _px(ry + sq - 0.02), hex_to_rgb("#CBD5E1"), width=2, dash=4, gap=4)
            if show_l3:
                _draw_text_box(draw, 5.40, ry, sq, sq, f"{idx + 1:02d}", size_pt=24.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 6.56, ry + 0.04, 5.88, sq - 0.10, cn_clean, size_pt=21.0, bold=True, color_hex=pal.ink, ea_font=ea_f, latin_font=lat_f)

        out_p = Path(output_png)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        canvas.convert("RGB").save(str(out_p), format="PNG")
        return out_p

    if pack == TemplatePackId.journal_2026_tabs:
        # Suite 4 (PDF #3 P3): Left solid panel + pale vertical trim + Vertical 目录/CONTENTS + Right crisp white outlined pill bars
        if show_l2:
            draw.rectangle([0, 0, _px(3.34), 1080], fill=hex_to_rgb(pal.s1))
            draw.rectangle([_px(3.34), 0, _px(3.48), 1080], fill=hex_to_rgb(blend_with_white(pal.s1, 0.62)))
        if show_l3:
            _draw_text_box(draw, 0.68, 2.24, 1.30, 3.00, "目\n录", size_pt=64.0, bold=True, color_hex="#FFFFFF", align="center", line_spacing=1.05, ea_font=heading_ea, latin_font=heading_lat)
            _draw_text_box(draw, 2.02, 2.38, 0.56, 2.75, "C\nO\nN\nT\nE\nN\nT\nS", size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", line_spacing=1.18, ea_font=heading_ea, latin_font=heading_lat)
        if aff_toc:
            _draw_vector_crest_mini(draw, 9.64, 0.54, 0.46, pal.s1, mono_toc, ea_f, lat_f, show_l2=show_l2, show_l3=show_l3)
            if show_l3:
                _draw_text_box(draw, 9.98, 0.32, 3.00, 0.44, aff_toc, size_pt=14.0, bold=True, color_hex=pal.s1, ea_font=ea_f, latin_font=lat_f)

        n = len(items)
        pill_h = 0.80 if n <= 4 else 0.70
        step_y = 1.18 if n <= 4 else (1.02 if n == 5 else 0.90)
        start_y = max(1.06, 3.92 - ((n - 1) * step_y + pill_h) * 0.5)
        for idx, raw in enumerate(items):
            ry = start_y + idx * step_y
            cn, _ = _split_bilingual(raw, idx)
            cn_clean = re.sub(r"^\d{1,2}\s*[.、．:：)）-]?\s*", "", cn).strip() or cn
            if show_l2:
                _draw_rounded_box(draw, 5.04, ry, 5.14, pill_h, fill_hex="#FFFFFF", border_hex="#CBD5E1", border_px=2, radius=0.50)
            if show_l3:
                _draw_text_box(draw, 5.42, ry, 0.86, pill_h, f"{idx + 1:02d}", size_pt=24.0, bold=True, color_hex=pal.s1, align="center", ea_font=ea_f, latin_font=mono_f)
                _draw_text_box(draw, 6.36, ry, 3.64, pill_h, cn_clean, size_pt=21.0, bold=True, color_hex=pal.ink, ea_font=heading_ea, latin_font=heading_lat)

        out_p = Path(output_png)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        canvas.convert("RGB").save(str(out_p), format="PNG")
        return out_p

    if pack == TemplatePackId.sidebar_arch_curve:
        # Suite 5 (PDF #4 P3): Left solid deep panel + pale vertical trim + Right home-plate chevron bars
        if show_l2:
            draw.rectangle([0, 0, _px(3.48), 1080], fill=hex_to_rgb(pal.s1))
            draw.rectangle([_px(3.54), 0, _px(3.64), 1080], fill=hex_to_rgb(blend_with_white(pal.s1, 0.72)))
        if show_l3:
            _draw_text_box(draw, 0.76, 2.24, 1.30, 3.00, "目\n录", size_pt=64.0, bold=True, color_hex="#FFFFFF", align="center", line_spacing=1.05, ea_font=heading_ea, latin_font=heading_lat)
            _draw_text_box(draw, 2.12, 2.38, 0.56, 2.75, "C\nO\nN\nT\nE\nN\nT\nS", size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", line_spacing=1.18, ea_font=heading_ea, latin_font=heading_lat)
        if aff_toc:
            _draw_vector_crest_mini(draw, 9.64, 0.54, 0.46, pal.s1, mono_toc, ea_f, lat_f, show_l2=show_l2, show_l3=show_l3)
            if show_l3:
                _draw_text_box(draw, 9.98, 0.32, 3.00, 0.44, aff_toc, size_pt=14.0, bold=True, color_hex=pal.s1, ea_font=ea_f, latin_font=lat_f)

        n = len(items)
        bar_h = 0.76 if n <= 4 else 0.68
        step_y = 1.22 if n <= 4 else (1.04 if n == 5 else 0.92)
        start_y = max(1.06, 3.92 - ((n - 1) * step_y + bar_h) * 0.5)
        for idx, raw in enumerate(items):
            ry = start_y + idx * step_y
            cn, _ = _split_bilingual(raw, idx)
            cn_clean = re.sub(r"^\d{1,2}\s*[.、．:：)）-]?\s*", "", cn).strip() or cn
            if show_l2:
                draw.rectangle([_px(5.10), _px(ry), _px(11.02), _px(ry + bar_h)], fill=hex_to_rgb("#F6F7F9"), outline=hex_to_rgb("#E5E7EB"), width=1)
                _draw_polygon(draw, [(5.10, ry), (5.92, ry), (6.12, ry + bar_h * 0.5), (5.92, ry + bar_h), (5.10, ry + bar_h)], pal.s1)
            if show_l3:
                _draw_text_box(draw, 5.14, ry, 0.80, bar_h, f"{idx + 1:02d}", size_pt=22.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=mono_f)
                _draw_text_box(draw, 6.46, ry, 4.40, bar_h, cn_clean, size_pt=21.0, bold=True, color_hex=pal.s1, ea_font=heading_ea, latin_font=heading_lat)

        out_p = Path(output_png)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        canvas.convert("RGB").save(str(out_p), format="PNG")
        return out_p

    # Suite 1 (开题答辩 · 典藏蓝): Reference PDF Page 2 Split-Panel TOC
    sub_tint = blend_with_white(pal.s4, 0.56)
    rule_tint = blend_with_white(pal.s3, 0.42)
    if show_l2:
        draw.rectangle([0, 0, _px(3.45), 1080], fill=hex_to_rgb(roles["c1"]))
    if aff_toc:
        _draw_vector_crest_mini(draw, 9.40, 0.54, 0.44, roles["c1"], mono_toc, ea_f, lat_f, show_l2=show_l2, show_l3=show_l3)
    if show_l3:
        _is_defense_toc = any(k in (deck.meta.deck_title or "") for k in ("答辩", "开题", "学位", "博士", "硕士"))
        toc_kicker = "ACADEMIC RESEARCH · THESIS DEFENSE" if _is_defense_toc else (disc_toc.en_kicker or "PRESENTATION · OVERVIEW")
        _draw_text_box(draw, 0.34, 0.36, 2.82, 0.30, toc_kicker, size_pt=10.5, bold=True, color_hex=sub_tint, ea_font=ea_f, latin_font=lat_f)
        _draw_text_box(draw, 0.56, 1.88, 1.10, 2.95, "目\n录", size_pt=72.0, bold=True, color_hex="#FFFFFF", align="center", line_spacing=1.02, ea_font=heading_ea, latin_font=heading_lat)

        tw, th = _px(1.60), _px(0.44)
        tmp = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        td = ImageDraw.Draw(tmp)
        _draw_text_box(td, 0.0, 0.0, 1.60, 0.44, "CONTENTS", size_pt=16.5, bold=True, color_hex=sub_tint, align="center", ea_font=heading_ea, latin_font=heading_lat)
        rot_patch = tmp.rotate(-90, expand=True)
        cx_rot = _px(1.76 + 0.80) - rot_patch.width // 2
        cy_rot = _px(3.12 + 0.22) - rot_patch.height // 2
        canvas.alpha_composite(rot_patch, dest=(cx_rot, cy_rot))
        draw = ImageDraw.Draw(canvas)

        _draw_text_box(draw, 0.34, 6.02, 2.82, 0.68, deck.meta.deck_title, size_pt=11.0, bold=True, color_hex="#FFFFFF", valign="bottom", line_spacing=1.15, ea_font=ea_f, latin_font=lat_f)
        if deck.meta.deck_subtitle:
            _draw_text_box(draw, 0.34, 6.76, 2.82, 0.38, deck.meta.deck_subtitle, size_pt=9.5, color_hex=sub_tint, valign="top", line_spacing=1.1, ea_font=ea_f, latin_font=lat_f)
        if aff_toc:
            _draw_text_box(draw, 9.74, 0.32, 3.22, 0.42, aff_toc, size_pt=14.0, bold=True, color_hex=roles["c1"], align="left", ea_font=ea_f, latin_font=lat_f)

    n = len(items)
    tile_s = 0.78 if n <= 4 else 0.72
    step_y = 1.32 if n <= 3 else (1.16 if n == 4 else (1.04 if n == 5 else 0.94))
    total_h = (n - 1) * step_y + tile_s
    start_y = max(0.96, 3.86 - total_h * 0.5)

    from ..builder.v5_layouts import _resolve_toc_page_numbers
    toc_pages = _resolve_toc_page_numbers(deck, items)
    for idx, raw in enumerate(items):
        ry = start_y + idx * step_y
        cn, en = _split_bilingual(raw, idx)
        cn_clean = re.sub(r"^\d{1,2}\s*[.、．:：)）-]?\s*", "", cn).strip() or cn
        tile_c = roles["c1"]
        if show_l2:
            _draw_rounded_box(draw, 4.66, ry, tile_s, tile_s, fill_hex=tile_c, border_hex=None, radius=0.14)
            _draw_dashed_line(draw, _px(5.74), _px(ry + tile_s - 0.02), _px(12.44), _px(ry + tile_s - 0.02), hex_to_rgb(rule_tint), width=2, dash=4, gap=4)
        if show_l3:
            _draw_text_box(draw, 4.66, ry, tile_s, tile_s, f"{idx+1:02d}", size_pt=24.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=mono_f)
            _draw_text_box(draw, 5.74, ry + (0.04 if en else 0.16), 5.80, 0.44, cn_clean, size_pt=21.5, bold=True, color_hex=pal.ink, ea_font=heading_ea, latin_font=heading_lat)
            if en:
                _draw_text_box(draw, 5.74, ry + 0.46, 5.60, 0.24, en, size_pt=11.5, color_hex="#64748B", ea_font=ea_f, latin_font=lat_f)
            pg_no = toc_pages[idx] if idx < len(toc_pages) else (idx + 3)
            _draw_text_box(draw, 11.62, ry + 0.16, 0.82, 0.34, f"P.{pg_no:02d}", size_pt=11.5, bold=True, color_hex=roles["c2"], align="right", ea_font=ea_f, latin_font=mono_f)

    out_p = Path(output_png)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(str(out_p), format="PNG")
    return out_p


def render_v5_slide_preview(
    spec: SlideSpec,
    deck: DeckSpec,
    output_png: Path | str,
    layers: Sequence[str] = ("L1", "L2", "L3"),
) -> Optional[Path]:
    """Render any v5.0 / pdf_* / V8.1 Suite / Atelier content slide at 1920x1080 with theme context cleanup."""
    from .v8_suites_renderer import render_v8_content_preview
    v8_out = render_v8_content_preview(spec, deck, output_png, layers=layers)
    if v8_out is not None:
        return v8_out
    from .theme_atelier_renderer import reset_current_atelier_theme, resolve_atelier_theme, set_current_atelier_theme

    v_theme = resolve_atelier_theme(deck, spec)
    tok = set_current_atelier_theme(v_theme)
    try:
        return _render_v5_slide_preview_impl(spec, deck, output_png, layers=layers, v_theme=v_theme)
    finally:
        reset_current_atelier_theme(tok)


def _render_v5_slide_preview_impl(
    spec: SlideSpec,
    deck: DeckSpec,
    output_png: Path | str,
    layers: Sequence[str] = ("L1", "L2", "L3"),
    v_theme: str = "classic_white",
) -> Optional[Path]:
    """Internal implementation for v5.0 / pdf_* / Atelier content slide rendering."""
    if spec.layout_id not in V5_LAYOUT_IDS:
        return None

    pal = get_palette(deck.meta.palette_id)
    disc = get_discipline(getattr(deck.meta, "discipline", None))
    disc_mono = (getattr(deck.meta, "monogram", None) or "").strip() or disc.monogram
    pl = disc.panel_labels
    roles = pal.slide_roles()
    accents, tints, borders = roles["accents"], roles["tints"], roles["borders"]
    c1, c2, c3, alert_c = roles["c1"], roles["c2"], roles["c3"], roles["alert"]
    fonts = deck.locked_standards.fonts or {}
    ea_f = fonts.get("ea", "Noto Sans SC")
    heading_ea = fonts.get("heading_ea") or ea_f
    lat_f = fonts.get("latin", "Inter")
    heading_lat = fonts.get("heading_latin") or lat_f
    mono_f = fonts.get("mono") or lat_f
    total = len(deck.slides)
    show_l1, show_l2, show_l3 = "L1" in layers, "L2" in layers, "L3" in layers

    bg_rgb = hex_to_rgb(_pack_canvas_hex(deck))
    canvas = Image.new("RGBA", (1920, 1080), (*bg_rgb, 255))
    draw = ImageDraw.Draw(canvas)

    # 1. Header Chrome (1:1 synced with v5_layouts.py)
    is_pdf = spec.layout_id.value.startswith("pdf_")
    variant = spec.header_variant or "nav_tabs"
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

    if variant in ("journal_spine", "consulting_watermark"):
        from .flagship_renderer import render_flagship_header_l2
        draw = render_flagship_header_l2(canvas, draw, spec, deck, pal, show_l2=show_l2, show_l3=show_l3)
    elif variant in ("glass_capsule", "morandi_journal", "bento_pills"):
        from .theme_atelier_renderer import render_atelier_header_l2
        draw = render_atelier_header_l2(canvas, draw, spec, deck, pal, show_l2=show_l2, show_l3=show_l3)
    elif variant == "diamond_minimal":
        # Suite 02 (菱徽极简白 · 节点导轨): 0.75 pt horizontal progress rail + solid diamond active node + hollow circles
        n_tabs = max(len(tabs_raw), 1)
        x_first = 1.05
        x_last = 12.28
        rail_y = 0.23
        step_x = (x_last - x_first) / max(n_tabs - 1, 1) if n_tabs > 1 else 0.0
        if show_l2 and n_tabs > 1:
            draw.line([_px(x_first), _px(rail_y), _px(x_last), _px(rail_y)], fill=hex_to_rgb("#CBD5E1"), width=2)
            if active_idx > 0:
                draw.line([_px(x_first), _px(rail_y), _px(x_first + active_idx * step_x), _px(rail_y)], fill=hex_to_rgb(pal.s1), width=2)
        lbl_w = min(1.92, (12.40 / n_tabs) - 0.06)
        for t_i, raw_tab in enumerate(tabs_raw):
            nx = (x_first + t_i * step_x) if n_tabs > 1 else 6.666
            cn_lbl, _ = _split_bilingual(raw_tab, t_i, en_subs=pl.get("en_subs"))
            if t_i == active_idx:
                if show_l2:
                    r_dia = 0.065
                    _draw_polygon(draw, [(nx, rail_y - r_dia), (nx + r_dia, rail_y), (nx, rail_y + r_dia), (nx - r_dia, rail_y)], pal.s1)
                if show_l3:
                    _draw_text_box(draw, nx - lbl_w * 0.5, 0.32, lbl_w, 0.26, cn_lbl, size_pt=12.0, bold=True, color_hex=pal.s1, align="center", ea_font=ea_f, latin_font=lat_f)
            else:
                if show_l2:
                    r_dot = 0.048
                    draw.ellipse([_px(nx - r_dot), _px(rail_y - r_dot), _px(nx + r_dot), _px(rail_y + r_dot)], fill=(255, 255, 255), outline=hex_to_rgb("#94A3B8"), width=2)
                if show_l3:
                    _draw_text_box(draw, nx - lbl_w * 0.5, 0.32, lbl_w, 0.26, cn_lbl, size_pt=11.0, bold=False, color_hex="#94A3B8", align="center", ea_font=ea_f, latin_font=lat_f)
        if show_l2:
            draw.line([_px(0.46), _px(0.61), _px(12.87), _px(0.61)], fill=hex_to_rgb("#E2E8F0"), width=1)
        if show_l3:
            _draw_text_box(draw, 0.46, 0.70, 11.80, 0.40, sec_raw if is_pdf else sec_heading, size_pt=20.5, bold=True, color_hex=pal.s1, ea_font=heading_ea, latin_font=heading_lat)
            if not is_pdf:
                _draw_text_box(draw, 0.46, 1.08, 12.41, 0.34, spec.takeaway, size_pt=14.0, bold=False, color_hex=pal.ink, highlight_phrase=spec.takeaway_highlight, highlight_color_hex=c2, ea_font=ea_f, latin_font=lat_f)
    elif variant == "trapezoid_hang":
        # Suite 03 (暖灰极简商务): Top-left chamfered dark badge + pure-white right progress bars
        n_tabs = max(len(tabs_raw), 1)
        active_cn, _ = _split_bilingual(tabs_raw[active_idx], active_idx, en_subs=pl.get("en_subs"))
        badge_h = 0.56
        if show_l2:
            _draw_polygon(draw, [(0.0, 0.0), (3.78, 0.0), (3.63, badge_h), (0.0, badge_h)], pal.s1)
            draw.line([_px(0.90), _px(0.14), _px(0.90), _px(0.42)], fill=hex_to_rgb(blend_with_white(pal.s1, 0.45)), width=2)
        if show_l3:
            _draw_text_box(draw, 0.28, 0.04, 0.56, 0.48, f"{active_idx + 1:02d}", size_pt=16.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 1.04, 0.04, 2.48, 0.48, active_cn[:10], size_pt=14.0, bold=True, color_hex="#FFFFFF", align="left", ea_font=ea_f, latin_font=lat_f)

        bar_area_x = 4.24
        bar_area_w = 8.62
        gap_b = 0.18
        seg_w = (bar_area_w - gap_b * (n_tabs - 1)) / n_tabs
        for t_i, raw_tab in enumerate(tabs_raw):
            sx = bar_area_x + t_i * (seg_w + gap_b)
            cn_lbl, _ = _split_bilingual(raw_tab, t_i, en_subs=pl.get("en_subs"))
            is_act = t_i == active_idx
            if show_l3:
                _draw_text_box(draw, sx, 0.10, seg_w, 0.22, f"{t_i + 1:02d} {cn_lbl[:5]}", size_pt=10.5 if is_act else 10.0, bold=is_act, color_hex=pal.s1 if is_act else "#94A3B8", align="left", ea_font=ea_f, latin_font=lat_f)
            if show_l2:
                bar_col = pal.s1 if is_act else (blend_with_white(pal.s1, 0.65) if t_i < active_idx else "#E2E8F0")
                _draw_rounded_box(draw, sx, 0.38, seg_w, 0.055, fill_hex=bar_col, border_hex=None, radius=0.50)
        if show_l2:
            draw.line([0, _px(0.58), 1920, _px(0.58)], fill=hex_to_rgb("#E2E8F0"), width=1)
        if show_l3:
            _draw_text_box(draw, 0.46, 0.70, 11.80, 0.40, sec_raw if is_pdf else sec_heading, size_pt=20.5, bold=True, color_hex=pal.s1, ea_font=heading_ea, latin_font=heading_lat)
            if not is_pdf:
                _draw_text_box(draw, 0.46, 1.08, 12.41, 0.34, spec.takeaway, size_pt=14.0, bold=False, color_hex=pal.ink, highlight_phrase=spec.takeaway_highlight, highlight_color_hex=c2, ea_font=ea_f, latin_font=lat_f)
    elif variant == "top_tab_cards":
        # Suite 04 (胶囊页签): Adaptive left title (no brutal truncation) + deduplicated right pills
        raw_deck_t = (deck.meta.deck_title or "汇报演示").strip()
        short_deck_t = raw_deck_t if len(raw_deck_t) <= 18 else (raw_deck_t[:17].rstrip() + "…")
        hdr_pt = 12.2 if len(short_deck_t) <= 11 else (11.0 if len(short_deck_t) <= 15 else 10.0)
        if show_l2:
            draw.rectangle([_px(0.46), _px(0.19), _px(0.505), _px(0.43)], fill=hex_to_rgb(pal.s1))
        if show_l3:
            _draw_text_box(draw, 0.60, 0.12, 3.24, 0.38, short_deck_t, size_pt=hdr_pt, bold=True, color_hex=pal.ink, align="left", ea_font=ea_f, latin_font=lat_f)

        dedup_tabs: List[str] = []
        active_mapped = 0
        for t_i, raw_tab in enumerate(tabs_raw):
            cn_lbl, _ = _split_bilingual(raw_tab, t_i, en_subs=pl.get("en_subs"))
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
                if show_l2:
                    _draw_rounded_box(draw, tx, 0.15, pill_w, 0.33, fill_hex=pal.s1, border_hex=None, radius=0.50)
                if show_l3:
                    _draw_text_box(draw, tx + 0.04, 0.15, pill_w - 0.08, 0.33, lbl_show, size_pt=p_pt, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
            else:
                if show_l2:
                    _draw_rounded_box(draw, tx, 0.15, pill_w, 0.33, fill_hex=None, border_hex="#CBD5E1", border_px=2, radius=0.50)
                if show_l3:
                    _draw_text_box(draw, tx + 0.04, 0.15, pill_w - 0.08, 0.33, lbl_show, size_pt=p_pt, bold=False, color_hex="#64748B", align="center", ea_font=ea_f, latin_font=lat_f)
        if show_l2:
            draw.line([_px(0.46), _px(0.60), _px(12.87), _px(0.60)], fill=hex_to_rgb("#E2E8F0"), width=1)
        if show_l3:
            _draw_text_box(draw, 0.46, 0.70, 11.80, 0.40, sec_raw if is_pdf else sec_heading, size_pt=20.5, bold=True, color_hex=pal.s1, ea_font=heading_ea, latin_font=heading_lat)
            if not is_pdf:
                _draw_text_box(draw, 0.46, 1.08, 12.41, 0.34, spec.takeaway, size_pt=14.0, bold=False, color_hex=pal.ink, highlight_phrase=spec.takeaway_highlight, highlight_color_hex=c2, ea_font=ea_f, latin_font=lat_f)
    elif variant == "left_sidebar":
        # Suite 05 (拱顶侧栏 · 左侧竖向目录): Ultra-narrow 1.35 in arch-dome dark left sidebar + 3pt accent bar
        sb_w = 1.35
        if show_l2:
            _draw_polygon(draw, _sidebar_arch_top_pts(sb_w, crown_h=0.22, total_h=7.50), pal.s1)
            draw.ellipse([_px(0.32), _px(0.28), _px(1.03), _px(0.99)], outline=hex_to_rgb(blend_with_white(pal.s1, 0.60)), width=2)
            draw.line([_px(0.24), _px(1.14), _px(1.11), _px(1.14)], fill=hex_to_rgb(blend_with_white(pal.s1, 0.38)), width=1)
        if show_l3:
            _draw_text_box(draw, 0.24, 0.34, 0.87, 0.58, disc_mono, size_pt=15.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
        step_y = 0.88
        start_y = 1.34
        for t_i, raw_tab in enumerate(tabs_raw):
            ty = start_y + t_i * step_y
            cn_lbl, _ = _split_bilingual(raw_tab, t_i, en_subs=pl.get("en_subs"))
            if t_i == active_idx:
                if show_l2:
                    _draw_rounded_box(draw, 0.12, ty, sb_w - 0.20, 0.72, fill_hex=blend_with_white(pal.s1, 0.14), border_hex=None, radius=0.10)
                    draw.rectangle([_px(0.04), _px(ty + 0.08), _px(0.082), _px(ty + 0.64)], fill=hex_to_rgb(blend_with_white(pal.s1, 0.76)))
                if show_l3:
                    _draw_text_box(draw, 0.18, ty + 0.06, sb_w - 0.26, 0.24, f"{t_i + 1:02d}", size_pt=10.5, bold=True, color_hex="#FFFFFF", align="left", ea_font=ea_f, latin_font=lat_f)
                    _draw_text_box(draw, 0.18, ty + 0.30, sb_w - 0.26, 0.36, cn_lbl[:5], size_pt=11.5, bold=True, color_hex="#FFFFFF", align="left", ea_font=ea_f, latin_font=lat_f)
            else:
                if show_l3:
                    _draw_text_box(draw, 0.18, ty + 0.06, sb_w - 0.26, 0.24, f"{t_i + 1:02d}", size_pt=10.0, bold=False, color_hex="#CBD5E1", align="left", ea_font=ea_f, latin_font=lat_f)
                    _draw_text_box(draw, 0.18, ty + 0.30, sb_w - 0.26, 0.36, cn_lbl[:5], size_pt=11.0, bold=False, color_hex="#E2E8F0", align="left", ea_font=ea_f, latin_font=lat_f)
        if show_l3:
            _draw_text_box(draw, 1.62, 0.26, 11.20, 0.46, sec_raw if is_pdf else sec_heading, size_pt=21.0, bold=True, color_hex=pal.s1, ea_font=heading_ea, latin_font=heading_lat)
        if show_l2:
            draw.line([_px(1.62), _px(0.78), _px(12.87), _px(0.78)], fill=hex_to_rgb("#E2E8F0"), width=1)
    elif variant == "editorial":
        if show_l2:
            for si in range(5):
                x0 = 0.42 + si * 0.28
                draw.rectangle([_px(x0), _px(0.16), _px(x0 + 0.24), _px(0.22)], fill=hex_to_rgb(accents[si]))
            _draw_rounded_box(draw, 11.68, 0.30, 1.25, 0.34, fill_hex=tints[0], border_hex=borders[0], border_px=1, radius=0.40)
            draw.rectangle([_px(0.42), _px(0.84), _px(0.49), _px(1.14)], fill=hex_to_rgb(c1))
            draw.line([_px(0.42), _px(1.26), _px(12.91), _px(1.26)], fill=hex_to_rgb("#CBD5E1"), width=2)
        if show_l3:
            _draw_text_box(draw, 0.42, 0.26, 10.90, 0.46, spec.title, size_pt=20.5, bold=True, color_hex=pal.ink, ea_font=heading_ea, latin_font=heading_lat)
            _draw_text_box(draw, 11.68, 0.30, 1.25, 0.34, f"{spec.slide_no:02d} / {total:02d}", size_pt=11.5, bold=True, color_hex=c1, align="center", ea_font=ea_f, latin_font=mono_f)
            _draw_text_box(draw, 0.58, 0.78, 12.32, 0.42, spec.takeaway, size_pt=14.0, color_hex=pal.muted, highlight_phrase=spec.takeaway_highlight, highlight_color_hex=c2, ea_font=ea_f, latin_font=lat_f)
    elif variant == "solid_bar":
        if show_l2:
            draw.rectangle([0, 0, 1920, _px(0.58)], fill=hex_to_rgb(c1))
            draw.rectangle([0, _px(0.58), 1920, _px(0.62)], fill=hex_to_rgb(pal.s3))
            _draw_rounded_box(draw, 0.40, 0.11, 0.86, 0.36, fill_hex="#FFFFFF", border_hex=None, radius=0.35)
            _draw_rounded_box(draw, 11.68, 0.12, 1.25, 0.34, fill_hex=c2, border_hex=None, radius=0.35)
            _draw_rounded_box(draw, 0.40, 0.80, 1.24, 0.32, fill_hex=c1, border_hex=None, radius=0.14)
            draw.line([_px(0.40), _px(1.24), _px(12.93), _px(1.24)], fill=hex_to_rgb("#CBD5E1"), width=2)
        if show_l3:
            _draw_text_box(draw, 0.40, 0.11, 0.86, 0.36, disc.monogram, size_pt=11.5, bold=True, color_hex=c1, align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 1.40, 0.08, 9.80, 0.42, _clean_section_heading(spec), size_pt=18.5, bold=True, color_hex="#FFFFFF", ea_font=heading_ea, latin_font=heading_lat)
            _draw_text_box(draw, 11.68, 0.12, 1.25, 0.34, f"P.{spec.slide_no:02d}/{total:02d}", size_pt=11.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 0.40, 0.80, 1.24, 0.32, spec.takeaway_badge or "核心要点", size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 1.76, 0.76, 11.17, 0.40, spec.takeaway, size_pt=14.5, bold=True, color_hex=pal.ink, highlight_phrase=spec.takeaway_highlight, highlight_color_hex=c2, ea_font=ea_f, latin_font=lat_f)
    else:
        # Default & Suite 01 (典藏蓝 · 经典标尺线): Minimal horizontal text TOC + 2.5pt active underline + 0.5pt hairline
        nav_start_x = 0.46
        nav_total_w = 11.70
        tab_w = nav_total_w / max(len(tabs_raw), 1)
        for t_i, raw_tab in enumerate(tabs_raw):
            tx = nav_start_x + t_i * tab_w
            cn_lbl, _ = _split_bilingual(raw_tab, t_i, en_subs=pl.get("en_subs"))
            if t_i == active_idx:
                if show_l3:
                    _draw_text_box(draw, tx + 0.04, 0.11, tab_w - 0.08, 0.38, cn_lbl, size_pt=13.5, bold=True, color_hex=pal.s1, align="center", ea_font=ea_f, latin_font=lat_f)
                if show_l2:
                    ul_w = min(1.06, tab_w * 0.56)
                    ul_x = tx + (tab_w - ul_w) * 0.5
                    draw.rectangle([_px(ul_x), _px(0.545), _px(ul_x + ul_w), _px(0.58)], fill=hex_to_rgb(pal.s1))
            else:
                if show_l3:
                    _draw_text_box(draw, tx + 0.04, 0.11, tab_w - 0.08, 0.38, cn_lbl, size_pt=13.0, bold=False, color_hex="#64748B", align="center", ea_font=ea_f, latin_font=lat_f)
        if show_l3:
            _draw_text_box(draw, 12.28, 0.14, 0.58, 0.32, disc_mono, size_pt=10.0, bold=True, color_hex="#94A3B8", align="right", ea_font=ea_f, latin_font=lat_f)
        if show_l2:
            draw.line([_px(0.46), _px(0.58), _px(12.87), _px(0.58)], fill=hex_to_rgb("#CBD5E1"), width=1)

        if is_pdf:
            if show_l3:
                _draw_text_box(draw, 0.46, 0.70, 11.80, 0.40, sec_raw, size_pt=20.5, bold=True, color_hex=pal.s1, ea_font=heading_ea, latin_font=heading_lat)
        else:
            if show_l2:
                draw.rectangle([_px(0.40), _px(0.70), _px(0.46), _px(0.94)], fill=hex_to_rgb(c1))
                draw.line([_px(0.40), _px(1.01), _px(12.93), _px(1.01)], fill=hex_to_rgb("#CBD5E1"), width=2)
                if spec.takeaway_badge:
                    _draw_rounded_box(draw, 0.40, 1.07, 1.24, 0.30, fill_hex=c1, border_hex=None, radius=0.08)
            if show_l3:
                _draw_text_box(draw, 0.54, 0.65, 9.20, 0.34, sec_heading, size_pt=18.5, bold=True, color_hex=c1, ea_font=heading_ea, latin_font=heading_lat)
                _draw_text_box(draw, 9.90, 0.69, 3.03, 0.26, f"{sec_short} · {spec.slide_no:02d} / {total:02d}", size_pt=11.0, color_hex="#64748B", align="right", ea_font=ea_f, latin_font=mono_f)
                if spec.takeaway_badge:
                    _draw_text_box(draw, 0.40, 1.07, 1.24, 0.30, spec.takeaway_badge, size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
                    _draw_text_box(draw, 1.76, 1.04, 11.17, 0.36, spec.takeaway, size_pt=14.5, bold=True, color_hex=pal.ink, highlight_phrase=spec.takeaway_highlight, highlight_color_hex=c2, ea_font=ea_f, latin_font=lat_f)
                else:
                    _draw_text_box(draw, 0.40, 1.04, 12.53, 0.36, spec.takeaway, size_pt=14.5, bold=True, color_hex=pal.ink, highlight_phrase=spec.takeaway_highlight, highlight_color_hex=c2, ea_font=ea_f, latin_font=lat_f)

    # 2. Body Layout Dispatch
    fig_box = get_v5_figure_box(spec.layout_id, spec.header_variant or "nav_tabs")

    from ..schemas.deck_spec import FLAGSHIP_LAYOUT_IDS
    if spec.layout_id in FLAGSHIP_LAYOUT_IDS:
        from .flagship_renderer import render_flagship_layout_preview
        render_flagship_layout_preview(canvas, draw, spec, deck, pal, show_l1, show_l2, show_l3)
        draw = ImageDraw.Draw(canvas)
    elif spec.layout_id.value.startswith("pdf_"):
        from .pdf_renderer import render_pdf_layout_preview
        render_pdf_layout_preview(
            canvas, draw, spec, deck, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_f, latin_font=lat_f,
        )
        draw = ImageDraw.Draw(canvas)
    elif spec.layout_id == LayoutId.lit_overview_dual_card:
        if show_l2:
            _draw_rounded_box(draw, 0.40, 1.48, 8.44, 4.64, fill_hex="#FFFFFF", border_hex=pal.s3, border_px=2, dashed=True, radius=0.05)
        p_title_box = (spec.figure_bottom_note or pl["lit_overview"]).split("|")[0]
        _draw_chamfered_header_tab(canvas, draw, 1.72, 1.35, 5.80, 0.30, p_title_box, fill_hex=c1, ea_font=ea_f, latin_font=lat_f, show_l2=show_l2, show_l3=show_l3)
        assets_n = len(spec.figure_spec.assets) if spec.figure_spec else 0
        if show_l2:
            if assets_n <= 1:
                _draw_elevated_box(canvas, 0.52, 1.84, 8.20, 2.96, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.06)
            else:
                _draw_elevated_box(canvas, 0.52, 1.84, 3.42, 2.96, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.06)
                _draw_elevated_box(canvas, 5.28, 1.84, 3.42, 2.96, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.06)
            draw = ImageDraw.Draw(canvas)

        _composite_figure_assets(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_f, latin_font=lat_f)

        if spec.figure_spec:
            tag_xs = (0.62, 5.38)
            for idx, asset in enumerate(spec.figure_spec.assets[:2]):
                if asset.sublabel:
                    tx = tag_xs[idx]
                    if show_l2:
                        _draw_rounded_box(draw, tx, 1.92, 1.54, 0.24, fill_hex="#FFFFFF", border_hex=pal.s4, border_px=1, radius=0.45)
                    if show_l3:
                        _draw_text_box(draw, tx + 0.04, 1.92, 1.46, 0.24, asset.sublabel, size_pt=14.0, bold=True, color_hex=accents[idx % 4], align="center", ea_font=ea_f, latin_font=lat_f)

        for idx, ins in enumerate(spec.insights[:2]):
            cx = 0.52 + idx * 4.16
            ac_c = accents[idx % 4]
            if show_l2:
                _draw_elevated_box(canvas, cx, 4.92, 4.02, 1.08, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.08)
                draw = ImageDraw.Draw(canvas)
                draw.rectangle([_px(cx + 0.02), _px(4.94), _px(cx + 4.00), _px(5.28)], fill=hex_to_rgb(tints[idx % 4]))
                _draw_rounded_box(draw, cx + 0.10, 4.97, 0.40, 0.28, fill_hex=ac_c, border_hex=None, radius=0.22)
            if show_l3:
                _draw_text_box(draw, cx + 0.10, 4.97, 0.40, 0.28, ins.index, size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, cx + 0.56, 4.95, 3.38, 0.32, ins.heading, size_pt=14.5, bold=True, color_hex=ac_c, ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, cx + 0.14, 5.31, 3.74, 0.65, ins.body, size_pt=14.0, color_hex=pal.ink, highlight_phrase=ins.highlight, highlight_color_hex=alert_c, valign="top", line_spacing=1.10, ea_font=ea_f, latin_font=lat_f)

        prof = spec.profile_card or {}
        if show_l2:
            _draw_elevated_box(canvas, 8.98, 1.48, 3.95, 3.26, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.06)
            draw = ImageDraw.Draw(canvas)
            draw.line([_px(9.12), _px(2.88), _px(12.79), _px(2.88)], fill=hex_to_rgb("#D6E0EC"), width=2)
        _draw_chamfered_header_tab(canvas, draw, 9.38, 1.35, 3.15, 0.30, prof.get("journal_badge", "SCIENCE 2021 · 文献档案"), fill_hex=c1, ea_font=ea_f, latin_font=lat_f, show_l2=show_l2, show_l3=show_l3)
        if show_l3:
            _draw_text_box(draw, 9.12, 1.80, 3.67, 0.70, prof.get("paper_title", deck.meta.deck_title[:48]), size_pt=14.0, bold=True, color_hex=c1, valign="top", line_spacing=1.12, ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 9.12, 2.52, 3.67, 0.30, prof.get("authors", spec.footer_left), size_pt=11.5, color_hex="#64748B", valign="top", ea_font=ea_f, latin_font=lat_f)
            metrics = prof.get("metrics") or [(k.label, k.value) for k in spec.kpis[:3]] or [("Ki", "3.11 nM"), ("EC50", "74.5 nM")]
            my = 2.96
            for m_i, (m_lbl, m_val) in enumerate(metrics[:4]):
                _draw_text_box(draw, 9.12, my, 1.42, 0.38, str(m_lbl), size_pt=14.0, color_hex=pal.ink, ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 10.56, my, 2.23, 0.38, str(m_val), size_pt=14.0, bold=True, color_hex=accents[m_i % 4], align="right", ea_font=ea_f, latin_font=lat_f)
                if show_l2:
                    draw.line([_px(9.12), _px(my + 0.40), _px(12.79), _px(my + 0.40)], fill=hex_to_rgb("#E2E8F0"), width=1)
                my += 0.43
        if show_l2:
            _draw_elevated_box(canvas, 8.98, 4.88, 3.95, 1.24, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.06)
            draw = ImageDraw.Draw(canvas)
        _draw_chamfered_header_tab(canvas, draw, 9.95, 4.74, 2.01, 0.30, "设计核心", fill_hex=c2, ea_font=ea_f, latin_font=lat_f, show_l2=show_l2, show_l3=show_l3)
        if show_l3:
            _draw_text_box(draw, 9.12, 5.14, 3.67, 0.90, prof.get("focus_text", spec.takeaway), size_pt=14.0, color_hex=pal.ink, valign="top", line_spacing=1.12, ea_font=ea_f, latin_font=lat_f)

    elif spec.layout_id == LayoutId.mechanism_3col_flow:
        if show_l2:
            _draw_elevated_box(canvas, 0.40, 1.54, 3.25, 4.58, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.06)
            _draw_elevated_box(canvas, 3.95, 1.50, 5.44, 4.64, fill_hex="#FFFFFF", border_hex=c2, border_px=2, dashed=True, radius=0.06)
            _draw_elevated_box(canvas, 9.69, 1.54, 3.25, 4.58, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.06)
            draw = ImageDraw.Draw(canvas)
            _draw_right_arrow_shape(draw, 3.71, 3.82, 0.18, 0.24, c1)
            _draw_right_arrow_shape(draw, 9.45, 3.82, 0.18, 0.24, c3)
        _draw_chamfered_header_tab(canvas, draw, 0.88, 1.39, 2.30, 0.30, pl["mech_left"], fill_hex=c1, ea_font=ea_f, latin_font=lat_f, show_l2=show_l2, show_l3=show_l3)
        _draw_chamfered_header_tab(canvas, draw, 5.02, 1.36, 3.30, 0.30, "三维构象与口袋结合模式", fill_hex=c2, ea_font=ea_f, latin_font=lat_f, show_l2=show_l2, show_l3=show_l3)
        _draw_chamfered_header_tab(canvas, draw, 10.17, 1.39, 2.30, 0.30, "关键结构优势", fill_hex=c3, ea_font=ea_f, latin_font=lat_f, show_l2=show_l2, show_l3=show_l3)

        l_cards = spec.left_cards or [{"heading": i.heading, "body": i.body} for i in spec.insights[:3]]
        for idx, lc in enumerate(l_cards[:3]):
            cy = 1.84 + idx * 1.42
            ac_c = accents[idx % 4]
            if show_l2:
                _draw_elevated_box(canvas, 0.54, cy, 2.97, 1.16, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.06)
                draw = ImageDraw.Draw(canvas)
                draw.rectangle([_px(0.56), _px(cy + 0.02), _px(3.49), _px(cy + 0.36)], fill=hex_to_rgb(tints[idx % 4]))
                draw.rectangle([_px(0.54), _px(cy + 0.06), _px(0.60), _px(cy + 1.10)], fill=hex_to_rgb(ac_c))
                if idx < min(len(l_cards), 3) - 1:
                    draw.ellipse([_px(1.90), _px(cy + 1.18), _px(2.14), _px(cy + 1.40)], fill=hex_to_rgb(accents[(idx + 1) % 4]))
            if show_l3:
                _draw_text_box(draw, 0.68, cy + 0.03, 2.78, 0.32, lc.get("heading", ""), size_pt=14.5, bold=True, color_hex=ac_c, ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 0.68, cy + 0.38, 2.78, 0.74, lc.get("body", ""), size_pt=14.0, color_hex=pal.ink, valign="top", line_spacing=1.08, ea_font=ea_f, latin_font=lat_f)
                if idx < min(len(l_cards), 3) - 1:
                    _draw_text_box(draw, 1.90, cy + 1.17, 0.24, 0.24, "+", size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)

        _composite_figure_assets(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_f, latin_font=lat_f)

        for cb in spec.callout_badges[:4]:
            bx, by, bw = float(cb.get("x_in", 4.05)), float(cb.get("y_in", 1.78)), max(1.68, float(cb.get("w_in", 1.82)))
            bh = 0.34
            c_hex = pal.token(cb.get("color_token", "s1"))
            if show_l2:
                if "target_x_in" in cb and "target_y_in" in cb:
                    tx_t, ty_t = float(cb["target_x_in"]), float(cb["target_y_in"])
                    start_y = (by + bh) if ty_t > (by + bh * 0.5) else by
                    _draw_dashed_line(draw, _px(bx + bw * 0.5), _px(start_y), _px(tx_t), _px(ty_t), hex_to_rgb(c_hex), width=2)
                    r_d = _px(0.045)
                    dx_p, dy_p = _px(tx_t), _px(ty_t)
                    draw.ellipse([dx_p - r_d, dy_p - r_d, dx_p + r_d, dy_p + r_d], fill=(*hex_to_rgb(c_hex), 255), outline=(255, 255, 255, 255), width=2)
                _draw_elevated_box(canvas, bx, by, bw, bh, fill_hex="#FFFFFF", border_hex=c_hex, border_px=2, radius=0.45, shadow_alpha=14, blur_px=4)
                draw = ImageDraw.Draw(canvas)
            if show_l3:
                _draw_text_box(draw, bx + 0.04, by, bw - 0.08, bh, str(cb.get("text", "")), size_pt=14.0, bold=True, color_hex=c_hex, align="center", ea_font=ea_f, latin_font=lat_f)

        r_chain = spec.right_chain or [{"title": k.value, "body": k.label} for k in spec.kpis[:2]] + [{"title": "高选择性", "body": "低脱靶与口服稳定"}]
        for idx, rc in enumerate(r_chain[:3]):
            ry = 1.90 + idx * 1.40
            rc_col = accents[idx % 4]
            if show_l2:
                _draw_elevated_box(canvas, 9.83, ry, 2.97, 1.06, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.08)
                draw = ImageDraw.Draw(canvas)
                draw.rectangle([_px(9.85), _px(ry + 0.02), _px(12.78), _px(ry + 0.08)], fill=hex_to_rgb(rc_col))
                if idx < 2:
                    _draw_down_arrow(draw, 11.31, ry + 1.10, 0.24, 0.24, accents[(idx + 1) % 4])
            if show_l3:
                _draw_text_box(draw, 9.93, ry + 0.12, 2.77, 0.34, rc.get("title", ""), size_pt=14.5, bold=True, color_hex=rc_col, align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 9.93, ry + 0.46, 2.77, 0.54, rc.get("body", ""), size_pt=14.0, color_hex=pal.ink, align="center", line_spacing=1.08, ea_font=ea_f, latin_font=lat_f)

    elif spec.layout_id == LayoutId.data_dashboard_table:
        if show_l2:
            _draw_elevated_box(canvas, 0.40, 1.50, 7.58, 4.64, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.06)
            draw = ImageDraw.Draw(canvas)
        _draw_chamfered_header_tab(canvas, draw, 2.10, 1.36, 4.18, 0.30, "定量指标可视化看板与结构对照", fill_hex=c1, ea_font=ea_f, latin_font=lat_f, show_l2=show_l2, show_l3=show_l3)

        kpis = spec.kpis[:3] or [{"value": "34–50%", "label": "大鼠口服生物利用度", "color_token": "s1"}, {"value": "35×", "label": "较先导暴露提升", "color_token": "s2"}, {"value": "5.1 h", "label": "大鼠半衰期 t1/2", "color_token": "s3"}]
        kpi_cycle = [c1, c2, alert_c]
        for idx, kp in enumerate(kpis[:3]):
            val = kp.value if hasattr(kp, "value") else kp["value"]
            lbl = kp.label if hasattr(kp, "label") else kp["label"]
            ctok = kp.color_token if hasattr(kp, "color_token") else kp.get("color_token", "s1")
            k_col = alert_c if ctok == "alert" else (accents[idx % 4] if ctok in ("s1", "s2", "s3") else pal.token(ctok))
            if idx == 2 and ctok == "s1":
                k_col = kpi_cycle[2]
            tx = 0.54 + idx * 2.48
            if show_l2:
                _draw_elevated_box(canvas, tx, 1.84, 2.34, 0.88, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.08)
                draw = ImageDraw.Draw(canvas)
                draw.rectangle([_px(tx + 0.02), _px(1.84), _px(tx + 2.32), _px(1.91)], fill=hex_to_rgb(k_col))
            if show_l3:
                _draw_text_box(draw, tx + 0.12, 1.93, 2.10, 0.40, val, size_pt=21.0, bold=True, color_hex=k_col, align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, tx + 0.12, 2.34, 2.10, 0.34, lbl, size_pt=14.0, color_hex=pal.muted, align="center", ea_font=ea_f, latin_font=lat_f)

        bars = extract_visual_metric_bars(spec, max_bars=4)
        if bars:
            dash_fig_box = FigureBoxIn(left=0.54, top=2.86, width=4.02, height=3.16)
            if show_l2:
                _draw_rounded_box(draw, 0.54, 2.86, 4.02, 3.16, fill_hex="#FFFFFF", border_hex="#E2E8F0", border_px=1, radius=0.06)
                _draw_elevated_box(canvas, 4.68, 2.86, 3.16, 3.16, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.06)
                draw = ImageDraw.Draw(canvas)
                draw.rectangle([_px(4.70), _px(2.88), _px(7.82), _px(3.22)], fill=hex_to_rgb(tints[1]))
            if show_l3:
                _draw_text_box(draw, 4.78, 2.88, 2.96, 0.34, "关键指标柱状对比", size_pt=14.0, bold=True, color_hex=c2, ea_font=ea_f, latin_font=lat_f)
            for b_i, (b_lbl, b_val, b_frac) in enumerate(bars):
                by = 3.30 + b_i * 0.66
                col_b = accents[b_i % 4]
                if show_l3:
                    _draw_text_box(draw, 4.78, by, 1.78, 0.28, b_lbl, size_pt=14.0, color_hex=pal.ink, ea_font=ea_f, latin_font=lat_f)
                    _draw_text_box(draw, 6.58, by, 1.16, 0.28, b_val, size_pt=14.0, bold=True, color_hex=col_b, align="right", ea_font=ea_f, latin_font=lat_f)
                if show_l2:
                    _draw_rounded_box(draw, 4.78, by + 0.32, 2.96, 0.16, fill_hex="#EDF2F7", border_hex=None, radius=0.45)
                    _draw_rounded_box(draw, 4.78, by + 0.32, max(0.32, 2.96 * b_frac), 0.16, fill_hex=col_b, border_hex=None, radius=0.45)
        else:
            dash_fig_box = fig_box

        _composite_figure_assets(canvas, draw, spec, pal, dash_fig_box, show_l1, show_l2, show_l3, ea_font=ea_f, latin_font=lat_f)

        td = spec.table_data
        table_bottom = 3.92
        if td and td.headers:
            rows_count = len(td.rows) + 1
            cols_count = len(td.headers)
            row_h = min(0.46, 2.38 / max(rows_count, 2))
            col_w = 4.81 / max(cols_count, 1)
            if show_l2:
                draw.rectangle([_px(8.12), _px(1.50), _px(12.93), _px(1.50 + row_h)], fill=hex_to_rgb(c1))
                for r_i in range(len(td.rows)):
                    ry = 1.50 + (r_i + 1) * row_h
                    draw.rectangle([_px(8.12), _px(ry), _px(12.93), _px(ry + row_h)], fill=(255, 255, 255))
                    draw.line([_px(8.12), _px(ry + row_h), _px(12.93), _px(ry + row_h)], fill=hex_to_rgb("#E2E8F0"), width=1)
            if show_l3:
                for c_i, hdr in enumerate(td.headers):
                    _draw_text_box(draw, 8.12 + c_i * col_w + 0.06, 1.50, col_w - 0.12, row_h, hdr, size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center" if c_i > 0 else "left", ea_font=ea_f, latin_font=lat_f)
                for r_i, row in enumerate(td.rows):
                    ry = 1.50 + (r_i + 1) * row_h
                    for c_i, val in enumerate(row[:cols_count]):
                        is_last = c_i == cols_count - 1
                        _draw_text_box(draw, 8.12 + c_i * col_w + 0.06, ry, col_w - 0.12, row_h, val, size_pt=14.0, bold=is_last, color_hex=c2 if is_last else pal.ink, align="center" if c_i > 0 else "left", ea_font=ea_f, latin_font=lat_f)
            table_bottom = 1.50 + row_h * rows_count

        scards = spec.strategy_cards or [
            {"badge": "策略", "badge_color": "s2" if idx == 0 else "s3", "title": i.heading, "body": i.body}
            for idx, i in enumerate(spec.insights[:2])
        ]
        cur_y = table_bottom + 0.14
        avail_h = max(0.88, (6.14 - cur_y - 0.10 * max(len(scards) - 1, 0)) / max(len(scards), 1))
        for idx, sc in enumerate(scards[:2]):
            sy = cur_y + idx * (avail_h + 0.10)
            bcol = _resolve_strategy_badge_color(sc.get("badge_color"), pal, idx)
            if show_l2:
                _draw_elevated_box(canvas, 8.12, sy, 4.81, avail_h, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.06)
                draw = ImageDraw.Draw(canvas)
                draw.rectangle([_px(8.20), _px(sy + 0.12), _px(8.26), _px(sy + avail_h - 0.12)], fill=hex_to_rgb(bcol))
                _draw_rounded_box(draw, 8.34, sy + 0.10, 1.14, 0.28, fill_hex=bcol, border_hex=None, radius=0.14)
            if show_l3:
                _draw_text_box(draw, 8.34, sy + 0.10, 1.14, 0.28, sc.get("badge", "策略"), size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 9.56, sy + 0.08, 3.26, 0.32, sc.get("title", ""), size_pt=14.5, bold=True, color_hex=pal.ink, ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 8.34, sy + 0.44, 4.46, avail_h - 0.50, sc.get("body", ""), size_pt=14.0, color_hex=pal.muted, valign="top", line_spacing=1.08, ea_font=ea_f, latin_font=lat_f)

    elif spec.layout_id == LayoutId.bg_top_summary_3box:
        top_tint = tints[0]
        if show_l2:
            _draw_elevated_box(canvas, 0.40, 1.48, 12.53, 0.96, fill_hex=top_tint, border_hex="#D6E0EC", border_px=1, radius=0.06)
            draw = ImageDraw.Draw(canvas)
            _draw_rounded_box(draw, 0.48, 1.56, 1.28, 0.80, fill_hex=c1, border_hex=None, radius=0.10)
        if show_l3:
            _draw_text_box(draw, 0.48, 1.56, 1.28, 0.80, "核心目标", size_pt=14.5, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
            lines = spec.pain_points[:3] or [f"{ins.heading}：{ins.body}" for ins in spec.insights[:3]]
            cols_n = max(1, min(3, len(lines)))
            col_w = 10.90 / cols_n
            for idx, ln in enumerate(lines[:cols_n]):
                lx = 1.88 + idx * col_w
                _draw_text_box(draw, lx + 0.06, 1.54, col_w - 0.12, 0.84, ln, size_pt=14.0, color_hex=pal.ink, ea_font=ea_f, latin_font=lat_f)
                if show_l2 and idx < cols_n - 1:
                    draw.line([_px(lx + col_w), _px(1.62), _px(lx + col_w), _px(2.30)], fill=hex_to_rgb("#CBD5E1"), width=2)

        boxes = [
            (0.40, 3.82, spec.left_cards[0].get("heading", "01 核心痛点") if spec.left_cards else "01 核心痛点", alert_c),
            (4.50, 4.30, pl["bg_mid"], c1),
            (9.08, 3.85, spec.right_chain[0].get("title", "03 预期突破") if spec.right_chain else "03 预期突破", c2),
        ]
        for bx, bw, bt, tab_c in boxes:
            if show_l2:
                _draw_elevated_box(canvas, bx, 2.64, bw, 3.46, fill_hex="#FFFFFF", border_hex=blend_with_white(tab_c, 0.52), border_px=2, dashed=True, radius=0.05)
                draw = ImageDraw.Draw(canvas)
            _draw_chamfered_header_tab(canvas, draw, bx + 0.45, 2.52, bw - 0.90, 0.30, bt, fill_hex=tab_c, ea_font=ea_f, latin_font=lat_f, show_l2=show_l2, show_l3=show_l3)
        if show_l2:
            for ax, ac in ((4.24, alert_c), (8.82, c2)):
                _draw_chevron(draw, ax, 4.24, 0.22, 0.28, ac)
        for idx, ins in enumerate(spec.insights[:2]):
            cy = 3.04 + idx * 1.48
            lc_col = alert_c if idx == 0 else c2
            if show_l2:
                _draw_elevated_box(canvas, 0.56, cy, 3.50, 1.32, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.06)
                draw = ImageDraw.Draw(canvas)
                draw.ellipse([_px(0.68), _px(cy + 0.12), _px(0.98), _px(cy + 0.42)], fill=hex_to_rgb(lc_col))
            if show_l3:
                _draw_text_box(draw, 0.68, cy + 0.12, 0.30, 0.30, f"0{idx + 1}", size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 1.06, cy + 0.10, 2.88, 0.34, ins.heading, size_pt=14.5, bold=True, color_hex=lc_col, ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 0.68, cy + 0.48, 3.26, 0.76, ins.body, size_pt=14.0, color_hex=pal.ink, valign="top", ea_font=ea_f, latin_font=lat_f)
        r_items = spec.right_chain or [{"title": k.value, "body": k.label} for k in spec.kpis[:2]] or [{"title": spec.takeaway[:14], "body": spec.section_name}]
        for idx, rc in enumerate(r_items[:2]):
            cy = 3.04 + idx * 1.48
            rc_col = c1 if idx == 0 else c3
            if show_l2:
                _draw_elevated_box(canvas, 9.24, cy, 3.53, 1.32, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.06)
                draw = ImageDraw.Draw(canvas)
                draw.rectangle([_px(9.26), _px(cy + 0.02), _px(12.75), _px(cy + 0.10)], fill=hex_to_rgb(rc_col))
            if show_l3:
                _draw_text_box(draw, 9.38, cy + 0.16, 3.25, 0.36, rc.get("title", ""), size_pt=15.0, bold=True, color_hex=rc_col, align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 9.38, cy + 0.54, 3.25, 0.70, rc.get("body", ""), size_pt=14.0, color_hex=pal.ink, align="center", valign="top", ea_font=ea_f, latin_font=lat_f)
        _composite_figure_assets(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_f, latin_font=lat_f)
        if spec.figure_spec:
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
            if show_l2:
                _draw_rounded_box(draw, 4.64, 5.64, 1.88, 0.34, fill_hex=tints[0], border_hex=pal.s4, border_px=1, radius=0.28)
                _draw_rounded_box(draw, 6.62, 5.64, 2.04, 0.34, fill_hex=tints[1], border_hex=pal.s4, border_px=1, radius=0.28)
            if show_l3:
                _draw_text_box(draw, 4.66, 5.64, 1.84, 0.34, tag_l, size_pt=14.0, bold=True, color_hex=c1, align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 6.64, 5.64, 2.00, 0.34, tag_r, size_pt=14.0, bold=True, color_hex=c2, align="center", ea_font=ea_f, latin_font=lat_f)

    elif spec.layout_id == LayoutId.pain_points_left_arrows:
        pts = spec.pain_points or [f"{ins.heading}：{ins.body}" for ins in spec.insights[:3]]
        n = min(3, max(2, len(pts)))
        row_h = min(1.42, (4.58 - 0.14 * (n - 1)) / n)
        pt_cols = [alert_c, c2, c3]
        for idx, pt in enumerate(pts[:n]):
            ry = 1.54 + idx * (row_h + 0.14)
            c_head, c_body = split_card_head_body(pt, f"关键痛点 0{idx + 1}")
            cy_arr = ry + 0.34 + (row_h - 0.34) * 0.5 - 0.16
            p_col = pt_cols[idx % len(pt_cols)]
            if show_l2:
                _draw_elevated_box(canvas, 0.40, ry, 5.06, row_h, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.06)
                draw = ImageDraw.Draw(canvas)
                _draw_rounded_box(draw, 0.40, ry, 5.06, 0.34, fill_hex=p_col, border_hex=None, radius=0.06)
                draw.ellipse([_px(4.98), _px(cy_arr), _px(5.32), _px(cy_arr + 0.34)], fill=hex_to_rgb(p_col))
            if show_l3:
                _draw_text_box(draw, 0.54, ry, 4.78, 0.34, c_head, size_pt=14.0, bold=True, color_hex="#FFFFFF", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 0.54, ry + 0.38, 4.34, row_h - 0.44, c_body, size_pt=14.0, color_hex=pal.ink, valign="top", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 4.98, cy_arr, 0.34, 0.34, "→", size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
        if show_l2:
            _draw_elevated_box(canvas, 5.66, 1.54, 7.27, 4.58, fill_hex="#FFFFFF", border_hex=pal.s3, border_px=2, dashed=True, radius=0.05)
            draw = ImageDraw.Draw(canvas)
        _draw_chamfered_header_tab(canvas, draw, 7.46, 1.42, 3.68, 0.30, "关键科学问题与微界面机制", fill_hex=c1, ea_font=ea_f, latin_font=lat_f, show_l2=show_l2, show_l3=show_l3)
        if show_l2:
            _draw_rounded_box(draw, 5.82, 1.78, 6.94, 0.42, fill_hex=tints[0], border_hex=pal.s3, border_px=1, dashed=True, radius=0.10)
        if show_l3:
            _draw_text_box(draw, 5.92, 1.78, 6.74, 0.42, f"核心瓶颈：{spec.takeaway[:36]}", size_pt=14.0, bold=True, color_hex=c1, align="center", ea_font=ea_f, latin_font=lat_f)
        _composite_figure_assets(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_f, latin_font=lat_f)
        chips = spec.figure_chips or ["限域调控", "低能垒", "高选择性", "定量互证"]
        cw = 6.94 / max(len(chips[:4]), 1)
        for idx, ch in enumerate(chips[:4]):
            cx = 5.82 + idx * cw
            if show_l2:
                _draw_elevated_box(canvas, cx + 0.04, 5.18, cw - 0.08, 0.38, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.14)
                draw = ImageDraw.Draw(canvas)
                draw.rectangle([_px(cx + 0.12), _px(5.26), _px(cx + 0.18), _px(5.48)], fill=hex_to_rgb(accents[idx % 4]))
            if show_l3:
                _draw_text_box(draw, cx + 0.18, 5.18, cw - 0.24, 0.38, ch, size_pt=14.0, bold=True, color_hex=pal.ink, align="center", ea_font=ea_f, latin_font=lat_f)
        if show_l3:
            _draw_text_box(draw, 5.82, 5.64, 6.94, 0.40, spec.figure_bottom_note or spec.takeaway, size_pt=14.0, bold=True, color_hex=alert_c, align="center", ea_font=ea_f, latin_font=lat_f)

    elif spec.layout_id == LayoutId.fig_left_3step_chain:
        if show_l2:
            _draw_elevated_box(canvas, 0.40, 1.54, 7.76, 4.58, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.05)
            draw = ImageDraw.Draw(canvas)
        _draw_chamfered_header_tab(canvas, draw, 1.68, 1.41, 5.20, 0.30, spec.section_name[:22] or "多尺度表征与实验验证", fill_hex=c1, size_pt=14.0, ea_font=ea_f, latin_font=lat_f, show_l2=show_l2, show_l3=show_l3)
        _composite_figure_assets(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_f, latin_font=lat_f)
        chain = spec.right_chain or [{"title": ins.heading, "body": ins.body} for ins in spec.insights[:3]]
        for idx, item in enumerate(chain[:3]):
            ry = 1.56 + idx * 1.56
            ac_c = accents[idx % 4]
            if show_l2:
                _draw_rounded_box(draw, 8.34, ry, 1.24, 1.24, fill_hex=ac_c, border_hex=None, radius=0.08)
                draw.ellipse([_px(8.78), _px(ry + 0.12), _px(9.14), _px(ry + 0.46)], fill=(255, 255, 255))
                _draw_elevated_box(canvas, 9.66, ry, 3.27, 1.24, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.08)
                draw = ImageDraw.Draw(canvas)
                draw.rectangle([_px(9.66), _px(ry + 0.10), _px(9.72), _px(ry + 1.14)], fill=hex_to_rgb(tints[idx % 4]))
                if idx < 2:
                    _draw_down_arrow(draw, 10.66, ry + 1.27, 0.32, 0.26, accents[(idx + 1) % 4])
            if show_l3:
                _draw_text_box(draw, 8.78, ry + 0.12, 0.36, 0.34, f"0{idx + 1}", size_pt=14.0, bold=True, color_hex=ac_c, align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 8.38, ry + 0.50, 1.16, 0.68, item.get("title", f"阶段 {idx+1}"), size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 9.78, ry + 0.08, 3.04, 1.08, item.get("body", ""), size_pt=14.0, color_hex=pal.ink, ea_font=ea_f, latin_font=lat_f)

    elif spec.layout_id == LayoutId.vs_center_wing:
        l_cards = spec.left_cards or [{"heading": ins.heading or "传统路径", "body": ins.body} for ins in spec.insights[:2]]
        r_cards = spec.right_chain or [{"title": k.label, "body": k.value} for k in spec.kpis[:2]] or [{"title": "核心优势", "body": spec.takeaway}]
        for idx, lc in enumerate(l_cards[:2]):
            cy = 1.58 + idx * 2.26
            lc_col = alert_c if idx == 0 else c2
            if show_l2:
                _draw_elevated_box(canvas, 0.40, cy, 3.12, 2.08, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.06)
                draw = ImageDraw.Draw(canvas)
                _draw_rounded_box(draw, 0.40, cy, 3.12, 0.36, fill_hex=lc_col, border_hex=None, radius=0.06)
                _draw_right_arrow_shape(draw, 3.55, cy + 1.03, 0.18, 0.26, lc_col)
            if show_l3:
                _draw_text_box(draw, 0.48, cy, 2.96, 0.36, lc.get("heading", ""), size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 0.54, cy + 0.44, 2.84, 1.54, lc.get("body", ""), size_pt=14.0, color_hex=pal.ink, valign="top", ea_font=ea_f, latin_font=lat_f)
        if show_l2:
            _draw_elevated_box(canvas, 3.76, 1.54, 5.80, 4.58, fill_hex="#FFFFFF", border_hex=pal.s3, border_px=2, dashed=True, radius=0.06)
            draw = ImageDraw.Draw(canvas)
        _draw_chamfered_header_tab(canvas, draw, 4.96, 1.40, 3.40, 0.30, "核心结构与机制对比", fill_hex=c1, ea_font=ea_f, latin_font=lat_f, show_l2=show_l2, show_l3=show_l3)
        _composite_figure_assets(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_f, latin_font=lat_f)
        if show_l2:
            _draw_rounded_box(draw, 4.06, 5.62, 5.20, 0.38, fill_hex=tints[0], border_hex=pal.s4, border_px=1, radius=0.24)
        if show_l3:
            _draw_text_box(draw, 4.16, 5.62, 5.00, 0.38, "⇄  结构演进与定量性能双向印证", size_pt=14.0, bold=True, color_hex=c1, align="center", ea_font=ea_f, latin_font=lat_f)
        for idx, rc in enumerate(r_cards[:2]):
            cy = 1.58 + idx * 2.26
            rc_col = c1 if idx == 0 else c3
            if show_l2:
                _draw_elevated_box(canvas, 9.81, cy, 3.12, 2.08, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.06)
                draw = ImageDraw.Draw(canvas)
                _draw_rounded_box(draw, 9.81, cy, 3.12, 0.36, fill_hex=rc_col, border_hex=None, radius=0.06)
                _draw_left_arrow_shape(draw, 9.59, cy + 1.03, 0.18, 0.26, rc_col)
            if show_l3:
                _draw_text_box(draw, 9.89, cy, 2.96, 0.36, rc.get("title", ""), size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 9.95, cy + 0.44, 2.84, 1.54, rc.get("body", ""), size_pt=14.0, color_hex=pal.ink, valign="top", ea_font=ea_f, latin_font=lat_f)

    elif spec.layout_id == LayoutId.roadmap_layered_matrix:
        for ry, rh, tag, r_col in ((1.52, 1.30, "研究目标", accents[0]), (2.94, 1.82, "技术路线", accents[1]), (4.88, 1.24, "核心指标", accents[2])):
            if show_l2:
                _draw_rounded_box(draw, 0.40, ry, 0.82, rh, fill_hex=r_col, border_hex=None, radius=0.08)
                _draw_elevated_box(canvas, 1.30, ry, 7.58, rh, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.06)
                draw = ImageDraw.Draw(canvas)
            if show_l3:
                _draw_text_box(draw, 0.42, ry, 0.78, rh, tag, size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)

        row1_items = spec.insights[:3] or [InsightItem(index="01", heading="目标聚焦", body=spec.takeaway[:24])]
        for idx, ins in enumerate(row1_items):
            cx = 1.42 + idx * 2.48
            ac_c = accents[idx % 4]
            if show_l2:
                _draw_rounded_box(draw, cx, 1.62, 2.26, 1.10, fill_hex=tints[idx % 4], border_hex="#D6E0EC", border_px=1, radius=0.06)
                _draw_rounded_box(draw, cx + 0.08, 1.68, 2.10, 0.30, fill_hex=ac_c, border_hex=None, radius=0.10)
                if idx < len(row1_items) - 1:
                    _draw_right_arrow_shape(draw, cx + 2.29, 2.17, 0.16, 0.22, ac_c)
            if show_l3:
                _draw_text_box(draw, cx + 0.12, 1.68, 2.02, 0.30, f"{ins.index} {ins.heading[:8]}", size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, cx + 0.08, 2.02, 2.10, 0.64, ins.body[:26], size_pt=14.0, color_hex=pal.ink, valign="top", line_spacing=1.05, ea_font=ea_f, latin_font=lat_f)

        _composite_figure_assets(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_f, latin_font=lat_f)
        wf_steps = [
            ("设计合成与骨架修饰", spec.insights[0].body[:22] if spec.insights else "构建代表分子与路线"),
            ("表征验证与性能评估", spec.insights[-1].body[:22] if spec.insights else "活性、选择性与构象"),
        ]
        for idx, (wt, wb) in enumerate(wf_steps):
            wy = 3.04 + idx * 0.94
            wf_c = accents[idx % 4]
            if show_l2:
                _draw_rounded_box(draw, 5.22, wy, 3.52, 0.68, fill_hex="#FFFFFF", border_hex=pal.s3, border_px=1, radius=0.08)
                draw.rectangle([_px(5.28), _px(wy + 0.08), _px(5.34), _px(wy + 0.60)], fill=hex_to_rgb(wf_c))
                if idx == 0:
                    _draw_down_arrow(draw, 6.99, wy + 0.71, 0.22, 0.20, accents[1])
            if show_l3:
                _draw_text_box(draw, 5.42, wy + 0.04, 3.24, 0.30, wt, size_pt=14.0, bold=True, color_hex=wf_c, ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 5.42, wy + 0.34, 3.24, 0.30, wb, size_pt=14.0, color_hex=pal.muted, ea_font=ea_f, latin_font=lat_f)

        row3_kpis = (
            [(k.value, k.label, alert_c if k.color_token == "alert" else accents[i % 4]) for i, k in enumerate(spec.kpis[:3])]
            if spec.kpis
            else [(ins.highlight or ins.heading[:8], ins.heading[:12], accents[i % 4]) for i, ins in enumerate(spec.insights[:3])]
        )
        if not row3_kpis:
            row3_kpis = [("目标达成", "阶段验证", accents[0])]
        r3_w = 7.34 / max(len(row3_kpis), 1) - 0.10
        for idx, (mv, ml, mc) in enumerate(row3_kpis[:3]):
            mx = 1.42 + idx * (r3_w + 0.14)
            if show_l2:
                _draw_rounded_box(draw, mx, 4.98, r3_w, 1.04, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.06)
                draw.rectangle([_px(mx + 0.02), _px(5.00), _px(mx + r3_w - 0.02), _px(5.06)], fill=hex_to_rgb(mc))
            if show_l3:
                _draw_text_box(draw, mx + 0.08, 5.10, r3_w - 0.16, 0.44, str(mv)[:12], size_pt=18.0, bold=True, color_hex=mc, align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, mx + 0.08, 5.56, r3_w - 0.16, 0.36, str(ml)[:14], size_pt=14.0, color_hex=pal.ink, align="center", ea_font=ea_f, latin_font=lat_f)

        if show_l2:
            _draw_elevated_box(canvas, 9.06, 1.54, 3.87, 4.58, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.06)
            draw = ImageDraw.Draw(canvas)
        _draw_chamfered_header_tab(canvas, draw, 9.72, 1.39, 2.55, 0.30, "闭环实施与转化路径", fill_hex=c2, ea_font=ea_f, latin_font=lat_f, show_l2=show_l2, show_l3=show_l3)
        nodes = spec.right_chain or [{"title": ins.heading} for ins in spec.insights[:3]] + [{"title": "定量成果产出"}]
        for idx, nd in enumerate(nodes[:4]):
            ny = 1.94 + idx * 1.04
            is_last = idx == min(len(nodes[:4]), 4) - 1
            nd_c = accents[idx % 4]
            if show_l2:
                _draw_elevated_box(canvas, 9.26, ny, 3.47, 0.72, fill_hex=c1 if is_last else "#FFFFFF", border_hex=c1 if is_last else "#D6E0EC", border_px=2 if is_last else 1, radius=0.45)
                draw = ImageDraw.Draw(canvas)
                draw.ellipse([_px(9.38), _px(ny + 0.17), _px(9.76), _px(ny + 0.55)], fill=(255, 255, 255) if is_last else hex_to_rgb(nd_c))
                if not is_last:
                    _draw_down_arrow(draw, 11.00, ny + 0.75, 0.24, 0.24, nd_c)
            if show_l3:
                _draw_text_box(draw, 9.38, ny + 0.17, 0.38, 0.38, f"0{idx + 1}", size_pt=14.0, bold=True, color_hex=c1 if is_last else "#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 9.84, ny, 2.76, 0.72, nd.get("title", ""), size_pt=14.0, bold=True, color_hex="#FFFFFF" if is_last else pal.ink, align="center", ea_font=ea_f, latin_font=lat_f)

    elif spec.layout_id == LayoutId.timeline_chevron_flow:
        steps = (spec.chevron_steps[:4] if spec.chevron_steps else [f"{ins.index} {ins.heading[:10]}" for ins in spec.insights[:4]]) or ["01 问题提出", "02 分子设计", "03 机理验证", "04 定量突破"]
        while len(steps) < 4:
            steps.append(f"0{len(steps) + 1} 阶段推进")
        for idx, st in enumerate(steps[:4]):
            sx = 0.40 + idx * 3.17
            if show_l2:
                _draw_chevron(draw, sx, 1.46, 3.02, 0.56, accents[idx % 4])
            if show_l3:
                _draw_text_box(draw, sx + 0.22, 1.48, 2.58, 0.52, st[:14], size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
        if show_l2:
            _draw_elevated_box(canvas, 0.40, 2.24, 6.82, 3.88, fill_hex="#FFFFFF", border_hex=pal.s3, border_px=2, dashed=True, radius=0.05)
            draw = ImageDraw.Draw(canvas)
        _draw_chamfered_header_tab(canvas, draw, 1.91, 2.12, 3.80, 0.30, "核心结构与阶段流程", fill_hex=c1, ea_font=ea_f, latin_font=lat_f, show_l2=show_l2, show_l3=show_l3)
        _composite_figure_assets(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_f, latin_font=lat_f)
        right_items = spec.insights[:3] or [InsightItem(index="01", heading="阶段目标", body=spec.takeaway)]
        for idx, ins in enumerate(right_items[:3]):
            cy = 2.24 + idx * 1.34
            badge_c = accents[idx % 4]
            if show_l2:
                _draw_elevated_box(canvas, 7.42, cy, 5.51, 1.20, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.06)
                draw = ImageDraw.Draw(canvas)
                draw.rectangle([_px(7.48), _px(cy + 0.12), _px(7.54), _px(cy + 1.08)], fill=hex_to_rgb(badge_c))
                draw.ellipse([_px(7.66), _px(cy + 0.12), _px(8.00), _px(cy + 0.46)], fill=hex_to_rgb(badge_c))
            if show_l3:
                _draw_text_box(draw, 7.66, cy + 0.12, 0.34, 0.34, ins.index, size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 8.10, cy + 0.10, 4.68, 0.36, ins.heading, size_pt=14.5, bold=True, color_hex=badge_c, ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 7.66, cy + 0.50, 5.12, 0.62, ins.body, size_pt=14.0, color_hex=pal.ink, valign="top", line_spacing=1.08, ea_font=ea_f, latin_font=lat_f)

    elif spec.layout_id == LayoutId.quadrant_2x2_matrix:
        cards = spec.left_cards[:4] if len(spec.left_cards) >= 4 else [{"heading": ins.heading, "body": ins.body} for ins in spec.insights[:4]]
        defaults = [
            {"heading": "科学假说与立题", "body": spec.takeaway[:36] or "聚焦关键科学痛点与研究切入点。"},
            pl["quad_fallback_2"],
            {"heading": "作用机制与互证", "body": "结合实证分析与多维表征验证核心假设。"},
            {"heading": "定量性能评估", "body": "系统评测核心性能、显著性与稳健边界。"},
        ]
        while len(cards) < 4:
            cards.append(defaults[len(cards)])
        for idx, cd in enumerate(cards[:4]):
            col, row = idx % 2, idx // 2
            cx, cy = 0.40 + col * 3.96, 1.48 + row * 2.42
            hdr_c = accents[idx % 4]
            if show_l2:
                _draw_elevated_box(canvas, cx, cy, 3.78, 2.22, fill_hex="#FFFFFF", border_hex=borders[idx % 4], border_px=1, radius=0.06)
                draw = ImageDraw.Draw(canvas)
                _draw_rounded_box(draw, cx, cy, 3.78, 0.40, fill_hex=hdr_c, border_hex=None, radius=0.06)
                _draw_rounded_box(draw, cx + 0.10, cy + 0.06, 0.42, 0.28, fill_hex="#FFFFFF", border_hex=None, radius=0.22)
            if show_l3:
                _draw_text_box(draw, cx + 0.10, cy + 0.06, 0.42, 0.28, f"0{idx + 1}", size_pt=14.0, bold=True, color_hex=hdr_c, align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, cx + 0.60, cy + 0.02, 3.08, 0.36, cd.get("heading", ""), size_pt=14.5, bold=True, color_hex="#FFFFFF", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, cx + 0.14, cy + 0.48, 3.50, 1.64, cd.get("body", ""), size_pt=14.0, color_hex=pal.ink, valign="top", line_spacing=1.12, ea_font=ea_f, latin_font=lat_f)
        if show_l2:
            _draw_elevated_box(canvas, 8.34, 1.48, 4.59, 4.64, fill_hex="#FFFFFF", border_hex=pal.s3, border_px=2, dashed=True, radius=0.05)
            draw = ImageDraw.Draw(canvas)
        _draw_chamfered_header_tab(canvas, draw, 9.14, 1.35, 3.00, 0.30, pl["quad_right"], fill_hex=c1, ea_font=ea_f, latin_font=lat_f, show_l2=show_l2, show_l3=show_l3)
        _composite_figure_assets(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_f, latin_font=lat_f)
        raw_kpis = list(spec.kpis[:2]) or [
            {"value": spec.insights[0].highlight or "关键聚焦", "label": spec.insights[0].heading[:10] if spec.insights else "核心指标", "color_token": "s1"},
            {"value": spec.insights[-1].highlight or "定量验证", "label": spec.insights[-1].heading[:10] if spec.insights else "研究优势", "color_token": "s2"},
        ]
        kpis = []
        seen_k = set()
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
            k_col = alert_c if ctok == "alert" else accents[idx % 4]
            kw = 4.31 if len(kpis) == 1 else 2.08
            kx = 8.48 + idx * 2.23
            if show_l2:
                _draw_rounded_box(draw, kx, 4.92, kw, 1.08, fill_hex=tints[idx % 4], border_hex="#D6E0EC", border_px=1, radius=0.08)
                draw.rectangle([_px(kx + 0.04), _px(4.94), _px(kx + kw - 0.04), _px(4.99)], fill=hex_to_rgb(k_col))
            if show_l3:
                _draw_text_box(draw, kx + 0.08, 5.02, kw - 0.16, 0.44, str(val)[:16], size_pt=17.0, bold=True, color_hex=k_col, align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, kx + 0.08, 5.48, kw - 0.16, 0.44, str(lbl)[:16], size_pt=14.0, color_hex=pal.ink, align="center", ea_font=ea_f, latin_font=lat_f)

    elif spec.layout_id == LayoutId.hub_spoke_radial:
        if show_l2:
            _draw_elevated_box(canvas, 0.40, 1.48, 4.88, 4.64, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.06)
            draw = ImageDraw.Draw(canvas)
            draw.ellipse([_px(0.76), _px(1.72), _px(4.92), _px(5.88)], fill=hex_to_rgb(tints[0]), outline=hex_to_rgb(pal.s4), width=2)
            draw.ellipse([_px(1.06), _px(2.02), _px(4.62), _px(5.58)], fill=(255, 255, 255), outline=hex_to_rgb(c2), width=3)
            draw.ellipse([_px(1.35), _px(2.31), _px(4.33), _px(5.29)], fill=(255, 255, 255), outline=hex_to_rgb(c1), width=2)
        _draw_chamfered_header_tab(canvas, draw, 1.54, 1.35, 2.60, 0.30, "核心体系构筑", fill_hex=c1, ea_font=ea_f, latin_font=lat_f, show_l2=show_l2, show_l3=show_l3)
        _composite_figure_assets(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_f, latin_font=lat_f)
        spoke_items = spec.insights[:3] or [InsightItem(index="01", heading="体系协同", body=spec.takeaway)]
        for idx, ins in enumerate(spoke_items[:3]):
            cy = 1.54 + idx * 1.56
            mid_y = cy + 0.69
            hdr_c = accents[idx % 4]
            if show_l2:
                _draw_dashed_line(draw, _px(4.92), _px(mid_y), _px(5.52), _px(mid_y), hex_to_rgb(hdr_c), width=2)
                draw.ellipse([_px(4.84), _px(mid_y - 0.08), _px(5.00), _px(mid_y + 0.08)], fill=hex_to_rgb(hdr_c), outline=(255, 255, 255), width=2)
                _draw_elevated_box(canvas, 5.52, cy, 7.41, 1.38, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.06)
                draw = ImageDraw.Draw(canvas)
                _draw_rounded_box(draw, 5.52, cy, 7.41, 0.38, fill_hex=hdr_c, border_hex=None, radius=0.06)
                _draw_rounded_box(draw, 5.62, cy + 0.05, 0.42, 0.28, fill_hex="#FFFFFF", border_hex=None, radius=0.22)
            if show_l3:
                _draw_text_box(draw, 5.62, cy + 0.05, 0.42, 0.28, ins.index, size_pt=14.0, bold=True, color_hex=hdr_c, align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 6.14, cy + 0.02, 6.66, 0.34, ins.heading, size_pt=14.5, bold=True, color_hex="#FFFFFF", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 5.66, cy + 0.44, 7.12, 0.86, ins.body, size_pt=14.0, color_hex=pal.ink, valign="top", line_spacing=1.10, ea_font=ea_f, latin_font=lat_f)

    elif spec.layout_id == LayoutId.dual_compare_cards:
        if show_l2:
            _draw_elevated_box(canvas, 0.40, 1.50, 5.82, 4.62, fill_hex="#FFFFFF", border_hex=roles["alert_border"], border_px=1, radius=0.06)
            draw = ImageDraw.Draw(canvas)
            _draw_rounded_box(draw, 0.40, 1.50, 5.82, 0.42, fill_hex=alert_c, border_hex=None, radius=0.06)
        if show_l3:
            _draw_text_box(draw, 0.52, 1.52, 5.58, 0.38, "现有方案与研究瓶颈", size_pt=14.5, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)

        l_cards = spec.left_cards or [{"heading": i.heading, "body": i.body} for i in spec.insights[:3]]
        for idx, lc in enumerate(l_cards[:3]):
            sy = 2.04 + idx * 1.32
            if show_l2:
                _draw_rounded_box(draw, 0.56, sy, 5.50, 1.20, fill_hex=roles["alert_tint"], border_hex="#E2E8F0", border_px=1, radius=0.06)
                draw.ellipse([_px(0.68), _px(sy + 0.12), _px(0.98), _px(sy + 0.42)], fill=hex_to_rgb(alert_c))
            if show_l3:
                _draw_text_box(draw, 0.68, sy + 0.12, 0.30, 0.30, f"0{idx + 1}", size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 1.06, sy + 0.10, 4.86, 0.34, lc.get("heading", ""), size_pt=14.5, bold=True, color_hex=alert_c, ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 0.68, sy + 0.48, 5.24, 0.64, lc.get("body", ""), size_pt=14.0, color_hex=pal.ink, valign="top", line_spacing=1.08, ea_font=ea_f, latin_font=lat_f)

        if show_l2:
            draw.line([_px(6.22), _px(3.82), _px(6.35), _px(3.82)], fill=hex_to_rgb(alert_c), width=3)
            draw.line([_px(6.98), _px(3.82), _px(7.11), _px(3.82)], fill=hex_to_rgb(c1), width=3)
            draw.ellipse([_px(6.345), _px(3.50), _px(6.985), _px(4.14)], fill=hex_to_rgb(c2), outline=(255, 255, 255), width=3)
            _draw_elevated_box(canvas, 7.11, 1.50, 5.82, 4.62, fill_hex="#FFFFFF", border_hex=borders[0], border_px=2, radius=0.06)
            draw = ImageDraw.Draw(canvas)
            _draw_rounded_box(draw, 7.11, 1.50, 5.82, 0.42, fill_hex=c1, border_hex=None, radius=0.06)
            _draw_rounded_box(draw, 7.27, 2.04, 5.50, 2.94, fill_hex="#FFFFFF", border_hex="#E2E8F0", border_px=1, radius=0.05)
        if show_l3:
            _draw_text_box(draw, 6.345, 3.50, 0.64, 0.64, "VS", size_pt=16.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 7.23, 1.52, 5.58, 0.38, "本研究突破与实证验证", size_pt=14.5, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
        _composite_figure_assets(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_f, latin_font=lat_f)
        raw_r_cards = spec.right_chain or [{"title": k.value, "body": k.label} for k in spec.kpis[:2]] or [{"title": "方法突破", "body": spec.title[:16] or "关键性能显著跃升"}]
        r_cards = []
        seen_rc = set()
        for rc in raw_r_cards:
            sig = (str(rc.get("title", "")), str(rc.get("body", "")))
            if sig not in seen_rc:
                seen_rc.add(sig)
                r_cards.append(rc)
        for idx, rc in enumerate(r_cards[:2]):
            rw = 5.50 if len(r_cards) == 1 else 2.66
            rx = 7.27 + idx * 2.84
            rc_col = c2 if idx == 0 else c3
            if show_l2:
                _draw_rounded_box(draw, rx, 5.10, rw, 0.88, fill_hex=tints[idx + 1], border_hex="#D6E0EC", border_px=1, radius=0.06)
                draw.rectangle([_px(rx + 0.06), _px(5.18), _px(rx + 0.12), _px(5.90)], fill=hex_to_rgb(rc_col))
            if show_l3:
                _draw_text_box(draw, rx + 0.18, 5.14, rw - 0.28, 0.38, str(rc.get("title", ""))[:18], size_pt=15.5, bold=True, color_hex=rc_col, ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, rx + 0.18, 5.52, rw - 0.28, 0.38, str(rc.get("body", ""))[:24], size_pt=14.0, color_hex=pal.ink, ea_font=ea_f, latin_font=lat_f)

    elif spec.layout_id == LayoutId.tri_column_showcase:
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
            if show_l2:
                _draw_elevated_box(canvas, cx, 1.48, 3.96, 1.62, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.06)
                draw = ImageDraw.Draw(canvas)
                draw.rectangle([_px(cx + 0.02), _px(1.50), _px(cx + 3.94), _px(1.57)], fill=hex_to_rgb(accent))
                draw.ellipse([_px(cx + 0.14), _px(1.64), _px(cx + 0.46), _px(1.96)], fill=hex_to_rgb(accent))
                if idx < 2:
                    _draw_chevron(draw, cx + 4.02, 2.15, 0.21, 0.28, accents[(idx + 1) % 4])
            if show_l3:
                _draw_text_box(draw, cx + 0.14, 1.64, 0.32, 0.32, ins.index, size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, cx + 0.54, 1.62, 3.28, 0.36, ins.heading, size_pt=14.5, bold=True, color_hex=accent, ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, cx + 0.14, 2.04, 3.68, 0.98, ins.body, size_pt=14.0, color_hex=pal.ink, valign="top", line_spacing=1.10, ea_font=ea_f, latin_font=lat_f)
        if show_l2:
            _draw_elevated_box(canvas, 0.40, 3.34, 8.22, 2.78, fill_hex="#FFFFFF", border_hex=pal.s3, border_px=2, dashed=True, radius=0.05)
            _draw_elevated_box(canvas, 8.82, 3.34, 4.11, 2.78, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.06)
            draw = ImageDraw.Draw(canvas)
        _draw_chamfered_header_tab(canvas, draw, 2.71, 3.21, 3.60, 0.30, "核心图谱与机理示意", fill_hex=c1, ea_font=ea_f, latin_font=lat_f, show_l2=show_l2, show_l3=show_l3)
        _composite_figure_assets(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_f, latin_font=lat_f)
        _draw_chamfered_header_tab(canvas, draw, 9.58, 3.21, 2.60, 0.30, "核心结论与指标", fill_hex=c2, ea_font=ea_f, latin_font=lat_f, show_l2=show_l2, show_l3=show_l3)
        right_rows = [{"title": k.value, "body": k.label} for k in spec.kpis[:2]] if spec.kpis else [{"title": ins.highlight or ins.heading[:10], "body": ins.heading[:14]} for ins in spec.insights[:2]]
        for idx, rr in enumerate(right_rows[:2]):
            ky = 3.64 + idx * 1.24
            col = accents[idx % 4]
            if show_l2:
                _draw_rounded_box(draw, 8.98, ky, 3.79, 1.10, fill_hex=tints[idx % 4], border_hex="#D6E0EC", border_px=1, radius=0.06)
                draw.rectangle([_px(9.04), _px(ky + 0.12), _px(9.10), _px(ky + 0.98)], fill=hex_to_rgb(col))
            if show_l3:
                _draw_text_box(draw, 9.18, ky + 0.10, 3.48, 0.42, str(rr.get("title", ""))[:16], size_pt=16.5, bold=True, color_hex=col, ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 9.18, ky + 0.54, 3.48, 0.48, str(rr.get("body", ""))[:20], size_pt=14.0, color_hex=pal.ink, ea_font=ea_f, latin_font=lat_f)

    elif spec.layout_id == LayoutId.bento_mosaic_grid:
        c4 = roles.get("c4", accents[3 % len(accents)])
        c5 = roles.get("c5", accents[4 % len(accents)])
        if show_l2:
            _draw_elevated_box(canvas, 0.40, 1.50, 6.20, 3.16, fill_hex="#FFFFFF", border_hex=c1, border_px=2, dashed=True, radius=0.06)
            draw = ImageDraw.Draw(canvas)
        _draw_chamfered_header_tab(canvas, draw, 1.70, 1.35, 3.60, 0.30, "核心实验与图谱总览", fill_hex=c1, ea_font=ea_f, latin_font=lat_f, show_l2=show_l2, show_l3=show_l3)
        _composite_figure_assets(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_f, latin_font=lat_f)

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
            if show_l2:
                _draw_elevated_box(canvas, kx, 1.50, 1.95, 1.08, fill_hex="#FFFFFF", border_hex=borders[[0, 1, 3][idx]], border_px=1, radius=0.07)
                draw = ImageDraw.Draw(canvas)
                draw.rectangle([_px(kx + 0.04), _px(1.52), _px(kx + 1.91), _px(1.58)], fill=hex_to_rgb(kc))
                _draw_rounded_box(draw, kx + 0.18, 2.38, 1.59, 0.08, fill_hex=kpi_tints[idx], border_hex=None, radius=0.4)
                _draw_rounded_box(draw, kx + 0.18, 2.38, 1.59 * kpi_fills[idx], 0.08, fill_hex=kc, border_hex=None, radius=0.4)
            if show_l3:
                _draw_text_box(draw, kx + 0.10, 1.60, 1.75, 0.42, str(kp.value)[:10], size_pt=18.0, bold=True, color_hex=kc, align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, kx + 0.10, 2.02, 1.75, 0.30, str(kp.label)[:10], size_pt=14.0, color_hex=pal.ink, align="center", ea_font=ea_f, latin_font=lat_f)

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
            cx, cy = 6.78 + (idx % 2) * 3.15, 2.72 + (idx // 2) * 1.04
            mc = accents[idx % 4]
            if show_l2:
                _draw_elevated_box(canvas, cx, cy, 3.00, 0.92, fill_hex="#FFFFFF", border_hex=borders[idx % 4], border_px=1, radius=0.07)
                draw = ImageDraw.Draw(canvas)
                draw.ellipse([_px(cx + 0.12), _px(cy + 0.12), _px(cx + 0.44), _px(cy + 0.44)], fill=hex_to_rgb(mc))
            if show_l3:
                _draw_text_box(draw, cx + 0.12, cy + 0.12, 0.32, 0.32, f"0{idx + 1}", size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, cx + 0.50, cy + 0.10, 2.38, 0.34, ins.heading[:11], size_pt=14.5, bold=True, color_hex=mc, ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, cx + 0.12, cy + 0.50, 2.76, 0.34, ins.body[:14], size_pt=14.0, color_hex=pal.ink, ea_font=ea_f, latin_font=lat_f)

        if show_l2:
            _draw_elevated_box(canvas, 0.40, 4.80, 12.53, 1.30, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.06)
            draw = ImageDraw.Draw(canvas)
        stage_cols = [c1, c2, c3, c5]
        stage_tints = [tints[0], tints[1], tints[2], tints[4]]
        stage_tags = ["阶段 01", "阶段 02", "阶段 03", "阶段 04"]
        for idx in range(4):
            sx = 0.56 + idx * 3.10
            sc = stage_cols[idx]
            item = ins_list[idx]
            if show_l2:
                _draw_rounded_box(draw, sx, 4.92, 2.90, 1.06, fill_hex=stage_tints[idx], border_hex=borders[idx if idx < 3 else 4], border_px=1, radius=0.07)
                _draw_rounded_box(draw, sx + 0.10, 5.00, 0.96, 0.30, fill_hex=sc, border_hex=None, radius=0.28)
                if idx < 3:
                    _draw_chevron(draw, sx + 2.93, 5.32, 0.14, 0.24, stage_cols[idx + 1])
            if show_l3:
                _draw_text_box(draw, sx + 0.10, 5.00, 0.96, 0.30, stage_tags[idx], size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, sx + 1.12, 4.98, 1.70, 0.34, item.heading[:8], size_pt=14.5, bold=True, color_hex=sc, ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, sx + 0.10, 5.42, 2.70, 0.44, (item.highlight or item.body)[:13], size_pt=14.0, color_hex=pal.ink, ea_font=ea_f, latin_font=lat_f)

    elif spec.layout_id == LayoutId.funnel_screening_flow:
        c4 = roles.get("c4", accents[3 % len(accents)])
        c5 = roles.get("c5", accents[4 % len(accents)])
        if show_l2:
            _draw_elevated_box(canvas, 0.40, 1.50, 6.32, 4.62, fill_hex="#FFFFFF", border_hex=borders[0], border_px=1, radius=0.06)
            draw = ImageDraw.Draw(canvas)
            _draw_rounded_box(draw, 0.40, 1.50, 6.32, 0.42, fill_hex=c1, border_hex=None, radius=0.06)
        if show_l3:
            _draw_text_box(draw, 0.54, 1.52, 6.04, 0.38, "四级递进筛选漏斗与留存转化矩阵", size_pt=14.5, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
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
            if show_l2:
                _draw_rounded_box(draw, 0.52, fy + 0.14, 0.84, 0.54, fill_hex=fcol, border_hex=None, radius=0.24)
                _draw_dashed_line(draw, _px(1.38), _px(fy + 0.41), _px(fx), _px(fy + 0.41), hex_to_rgb(fcol), width=2)
                _draw_rounded_box(draw, fx, fy, fw, 0.80, fill_hex=fcol, border_hex=None, radius=0.14)
                _draw_dashed_line(draw, _px(fx + fw), _px(fy + 0.41), _px(5.46), _px(fy + 0.41), hex_to_rgb(fcol), width=2)
                _draw_rounded_box(draw, 5.48, fy + 0.14, 1.12, 0.54, fill_hex=tier_tints[idx], border_hex=fcol, border_px=2, radius=0.22)
                if idx < 3:
                    cy_tri = fy + 0.88
                    draw.polygon([(_px(x_mid - 0.12), _px(cy_tri - 0.04)), (_px(x_mid + 0.12), _px(cy_tri - 0.04)), (_px(x_mid), _px(cy_tri + 0.07))], fill=hex_to_rgb(tier_cols[idx + 1]))
            if show_l3:
                _draw_text_box(draw, 0.52, fy + 0.14, 0.84, 0.54, f"S{idx + 1}", size_pt=15.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, fx + 0.10, fy + 0.06, fw - 0.20, 0.34, str(item["heading"])[:10], size_pt=14.5, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, fx + 0.10, fy + 0.40, fw - 0.20, 0.34, str(item["body"])[:12], size_pt=14.0, color_hex="#F8FAFC", align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 5.48, fy + 0.14, 1.12, 0.54, retentions[idx], size_pt=14.0, bold=True, color_hex=fcol, align="center", ea_font=ea_f, latin_font=lat_f)
        if show_l2:
            _draw_elevated_box(canvas, 6.88, 1.50, 6.05, 4.62, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.06)
            draw = ImageDraw.Draw(canvas)
            _draw_rounded_box(draw, 6.98, 1.78, 5.85, 2.88, fill_hex="#FFFFFF", border_hex=c2, border_px=2, dashed=True, radius=0.05)
        _draw_chamfered_header_tab(canvas, draw, 8.50, 1.35, 2.80, 0.30, "筛选验证图谱", fill_hex=c2, ea_font=ea_f, latin_font=lat_f, show_l2=show_l2, show_l3=show_l3)
        _composite_figure_assets(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_f, latin_font=lat_f)
        r_cols = [c2, c4, c5]
        r_tints = [tints[1], tints[3], tints[4]]
        r_metrics = list(spec.kpis[:3])
        while len(r_metrics) < 3:
            r_metrics.append(KpiItem(value=["1000+", "94.2%", "+26.4%"][len(r_metrics)], label=["初筛通量", "富集纯度", "活性提升"][len(r_metrics)], color_token="s2"))
        for idx, km in enumerate(r_metrics[:3]):
            px = 7.00 + idx * 1.98
            pc = r_cols[idx]
            if show_l2:
                _draw_rounded_box(draw, px, 4.84, 1.86, 1.14, fill_hex=r_tints[idx], border_hex=borders[[1, 3, 4][idx]], border_px=1, radius=0.06)
                draw.rectangle([_px(px + 0.04), _px(4.86), _px(px + 1.82), _px(4.92)], fill=hex_to_rgb(pc))
            if show_l3:
                _draw_text_box(draw, px + 0.08, 4.98, 1.70, 0.44, str(km.value)[:10], size_pt=17.0, bold=True, color_hex=pc, align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, px + 0.08, 5.46, 1.70, 0.42, str(km.label)[:10], size_pt=14.0, color_hex=pal.ink, align="center", ea_font=ea_f, latin_font=lat_f)

    elif spec.layout_id == LayoutId.step_ladder_evolution:
        c4 = roles.get("c4", accents[3 % len(accents)])
        if show_l2:
            _draw_elevated_box(canvas, 0.40, 1.50, 6.86, 4.62, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.06)
            draw = ImageDraw.Draw(canvas)
            for gy in (2.56, 3.64, 4.72):
                _draw_dashed_line(draw, _px(0.60), _px(gy), _px(7.06), _px(gy), hex_to_rgb("#E2E8F0"), width=1)
            draw.line([_px(0.58), _px(5.82), _px(7.08), _px(5.82)], fill=hex_to_rgb(c1), width=3)
            _draw_rounded_box(draw, 0.60, 1.66, 2.52, 0.44, fill_hex=roles["alert_tint"], border_hex=roles["alert_border"], border_px=1, radius=0.20)
            draw.rectangle([_px(0.68), _px(1.74), _px(0.74), _px(2.02)], fill=hex_to_rgb(alert_c))
        if show_l3:
            _draw_text_box(draw, 0.80, 1.66, 2.26, 0.44, "+240% 关键性能跃迁", size_pt=14.0, bold=True, color_hex=alert_c, ea_font=ea_f, latin_font=lat_f)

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
            card_t = pt - 0.92
            if show_l2:
                _draw_rounded_box(draw, cx, pt, 1.42, ph, fill_hex=pcol, border_hex=None, radius=0.08)
                _draw_elevated_box(canvas, cx - 0.06, card_t, 1.54, 0.80, fill_hex="#FFFFFF", border_hex=pcol, border_px=2, radius=0.08)
                draw = ImageDraw.Draw(canvas)
            if show_l3:
                _draw_text_box(draw, cx + 0.08, 5.82 - 0.96, 1.26, 0.42, f"0{idx + 1}", size_pt=18.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, cx + 0.08, 5.82 - 0.50, 1.26, 0.36, pillar_tags[idx], size_pt=14.0, bold=True, color_hex="#F8FAFC", align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, cx - 0.02, card_t + 0.06, 1.46, 0.32, str(step_items[idx]["heading"])[:7], size_pt=14.0, bold=True, color_hex=pcol, align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, cx - 0.02, card_t + 0.40, 1.46, 0.34, str(step_items[idx]["body"])[:6], size_pt=14.0, color_hex=pal.ink, align="center", ea_font=ea_f, latin_font=lat_f)

        if show_l2:
            _draw_elevated_box(canvas, 7.42, 1.50, 5.51, 4.62, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.06)
            draw = ImageDraw.Draw(canvas)
            _draw_rounded_box(draw, 7.52, 1.78, 5.31, 2.88, fill_hex="#FFFFFF", border_hex=c1, border_px=2, dashed=True, radius=0.05)
        _draw_chamfered_header_tab(canvas, draw, 8.78, 1.35, 2.80, 0.30, "演进对比实证", fill_hex=c1, ea_font=ea_f, latin_font=lat_f, show_l2=show_l2, show_l3=show_l3)
        _composite_figure_assets(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_f, latin_font=lat_f)
        comp_specs = [
            (7.52, 2.58, c4, tints[3], spec.kpis[1].value if len(spec.kpis) > 1 else "基线对照", spec.kpis[1].label if len(spec.kpis) > 1 else "传统单步路线"),
            (10.25, 2.58, alert_c, roles["alert_tint"], spec.kpis[0].value if spec.kpis else "阶梯突破", spec.kpis[0].label if spec.kpis else "最优稳态指标"),
        ]
        for cx, cw, cc, ct, cval, clbl in comp_specs:
            if show_l2:
                _draw_rounded_box(draw, cx, 4.84, cw, 1.12, fill_hex=ct, border_hex=cc, border_px=2, radius=0.06)
                draw.rectangle([_px(cx + 0.06), _px(4.94), _px(cx + 0.13), _px(5.86)], fill=hex_to_rgb(cc))
            if show_l3:
                _draw_text_box(draw, cx + 0.18, 4.92, cw - 0.26, 0.42, str(cval)[:12], size_pt=17.0, bold=True, color_hex=cc, ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, cx + 0.18, 5.40, cw - 0.26, 0.44, str(clbl)[:14], size_pt=14.0, color_hex=pal.ink, ea_font=ea_f, latin_font=lat_f)

    elif spec.layout_id == LayoutId.swimlane_roadmap_grid:
        c4 = roles.get("c4", accents[3 % len(accents)])
        c5 = roles.get("c5", accents[4 % len(accents)])
        if show_l2:
            _draw_elevated_box(canvas, 0.40, 1.50, 8.18, 4.62, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.06)
            draw = ImageDraw.Draw(canvas)
            _draw_rounded_box(draw, 0.52, 1.62, 1.24, 0.40, fill_hex="#334155", border_hex=None, radius=0.14)
        if show_l3:
            _draw_text_box(draw, 0.52, 1.62, 1.24, 0.40, "层级/阶段", size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
        phase_cols = [c1, c2, c3, c5]
        phase_names = ["P1 机制设计", "P2 构筑优化", "P3 定量验证", "P4 应用转化"]
        for pi in range(4):
            px = 1.84 + pi * 1.66
            if show_l2:
                _draw_rounded_box(draw, px, 1.62, 1.58, 0.40, fill_hex=phase_cols[pi], border_hex=None, radius=0.14)
                if pi < 3:
                    _draw_dashed_line(draw, _px(px + 1.62), _px(2.08), _px(px + 1.62), _px(5.96), hex_to_rgb("#E2E8F0"), width=2)
            if show_l3:
                _draw_text_box(draw, px + 0.04, 1.62, 1.50, 0.40, phase_names[pi], size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)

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
            if show_l2:
                _draw_elevated_box(canvas, 0.52, ly, 1.24, 1.18, fill_hex=lcol, border_hex=None, border_px=0, radius=0.06)
                _draw_rounded_box(draw, 1.84, ly, 6.62, 1.18, fill_hex=lane_tints[row], border_hex=lane_borders[row], border_px=1, radius=0.06)
            if show_l3:
                _draw_text_box(draw, 0.54, ly, 1.20, 1.18, lane_titles[row], size_pt=15.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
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
            for (bx, bw, bcol), (bh, bb) in zip(gantt_bars[row], [(h1, b1), (h2, b2)]):
                if show_l2:
                    _draw_elevated_box(canvas, bx, ly + 0.14, bw, 0.90, fill_hex="#FFFFFF", border_hex=bcol, border_px=2, radius=0.08)
                    draw = ImageDraw.Draw(canvas)
                    draw.rectangle([_px(bx + 0.06), _px(ly + 0.22), _px(bx + 0.13), _px(ly + 0.96)], fill=hex_to_rgb(bcol))
                if show_l3:
                    _draw_text_box(draw, bx + 0.18, ly + 0.18, bw - 0.28, 0.34, bh, size_pt=14.0, bold=True, color_hex=bcol, ea_font=ea_f, latin_font=lat_f)
                    _draw_text_box(draw, bx + 0.18, ly + 0.54, bw - 0.28, 0.36, bb, size_pt=14.0, color_hex=pal.ink, ea_font=ea_f, latin_font=lat_f)

        if show_l2:
            _draw_elevated_box(canvas, 8.74, 1.50, 4.19, 4.62, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.06)
            draw = ImageDraw.Draw(canvas)
            _draw_rounded_box(draw, 8.84, 1.78, 3.99, 2.90, fill_hex="#FFFFFF", border_hex=c4, border_px=2, dashed=True, radius=0.05)
        _draw_chamfered_header_tab(canvas, draw, 9.44, 1.35, 2.80, 0.30, "架构与路线示意", fill_hex=c4, ea_font=ea_f, latin_font=lat_f, show_l2=show_l2, show_l3=show_l3)
        _composite_figure_assets(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_f, latin_font=lat_f)
        d_kpis = [
            (8.84, 1.94, c3, tints[2], spec.kpis[0].value if spec.kpis else "三轨协同", spec.kpis[0].label if spec.kpis else "闭环推进"),
            (10.89, 1.94, alert_c, roles["alert_tint"], spec.kpis[1].value if len(spec.kpis) > 1 else "100%", spec.kpis[1].label if len(spec.kpis) > 1 else "里程碑达成"),
        ]
        for dx, dw, dc, dt, dv, dl in d_kpis:
            if show_l2:
                _draw_rounded_box(draw, dx, 4.84, dw, 1.12, fill_hex=dt, border_hex=dc, border_px=2, radius=0.06)
                draw.rectangle([_px(dx + 0.04), _px(4.86), _px(dx + dw - 0.04), _px(4.92)], fill=hex_to_rgb(dc))
            if show_l3:
                _draw_text_box(draw, dx + 0.08, 4.98, dw - 0.16, 0.42, str(dv)[:10], size_pt=16.5, bold=True, color_hex=dc, align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, dx + 0.08, 5.46, dw - 0.16, 0.40, str(dl)[:10], size_pt=14.0, color_hex=pal.ink, align="center", ea_font=ea_f, latin_font=lat_f)

    elif spec.layout_id == LayoutId.fishbone_cause_matrix:
        c4 = roles.get("c4", accents[3 % len(accents)])
        c5 = roles.get("c5", accents[4 % len(accents)])
        if show_l2:
            _draw_elevated_box(canvas, 0.40, 1.50, 8.16, 4.62, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.06)
            draw = ImageDraw.Draw(canvas)
            draw.line([_px(0.64), _px(3.81), _px(6.86), _px(3.81)], fill=hex_to_rgb(c1), width=4)
            _draw_elevated_box(canvas, 6.90, 3.16, 1.50, 1.30, fill_hex=alert_c, border_hex=None, border_px=0, radius=0.14)
            draw = ImageDraw.Draw(canvas)
        if show_l3:
            _draw_text_box(draw, 6.96, 3.24, 1.38, 1.14, "核心归因\n目标靶心", size_pt=15.0, bold=True, color_hex="#FFFFFF", align="center", line_spacing=1.18, ea_font=ea_f, latin_font=lat_f)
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
            if show_l2:
                draw.line([_px(lx1), _px(ly1), _px(lx2), _px(ly2)], fill=hex_to_rgb(fc), width=3)
                draw.ellipse([_px(lx2 - 0.10), _px(ly2 - 0.10), _px(lx2 + 0.10), _px(ly2 + 0.10)], fill=hex_to_rgb(fc), outline=(255, 255, 255), width=2)
                _draw_elevated_box(canvas, fx, fy, 2.94, 1.72, fill_hex=ft, border_hex=fb, border_px=2, radius=0.07)
                draw = ImageDraw.Draw(canvas)
                draw.rectangle([_px(fx + 0.04), _px(fy + 0.02), _px(fx + 2.90), _px(fy + 0.09)], fill=hex_to_rgb(fc))
                _draw_rounded_box(draw, fx + 0.12, fy + 0.16, 0.48, 0.30, fill_hex=fc, border_hex=None, radius=0.24)
            if show_l3:
                _draw_text_box(draw, fx + 0.12, fy + 0.16, 0.48, 0.30, f"F{idx + 1}", size_pt=13.5, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
                hd_txt = (ins.heading or f"因素 {idx + 1}").strip()[:10]
                hd_pt = 14.0 if len(hd_txt) <= 6 else 12.2
                _draw_text_box(draw, fx + 0.66, fy + 0.14, 2.18, 0.36, hd_txt, size_pt=hd_pt, bold=True, color_hex=fc, line_spacing=1.0, ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, fx + 0.12, fy + 0.62, 2.70, 0.98, (ins.body or "")[:44], size_pt=13.2, color_hex=pal.ink, valign="top", line_spacing=1.18, ea_font=ea_f, latin_font=lat_f)
        has_real_kpis = bool(spec.kpis and len(spec.kpis) >= 1)
        fig_h_box = 2.96 if has_real_kpis else 4.16
        if show_l2:
            _draw_elevated_box(canvas, 8.72, 1.50, 4.21, 4.62, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.06)
            draw = ImageDraw.Draw(canvas)
            _draw_rounded_box(draw, 8.82, 1.76, 4.01, fig_h_box, fill_hex="#FFFFFF", border_hex=c5, border_px=2, dashed=True, radius=0.05)
        _draw_chamfered_header_tab(canvas, draw, 9.42, 1.35, 2.80, 0.30, "关联图谱" if spec.figure_spec else "核心摘要", fill_hex=c5, ea_font=ea_f, latin_font=lat_f, show_l2=show_l2, show_l3=show_l3)
        if spec.figure_spec:
            from ..schemas.deck_spec import FigureBoxIn as _FBI
            _composite_figure_assets(canvas, draw, spec, pal, _FBI(left=8.88, top=1.82, width=3.89, height=fig_h_box - 0.12), show_l1, show_l2, show_l3, ea_font=ea_f, latin_font=lat_f)
        elif show_l3 and spec.takeaway:
            _draw_text_box(draw, 9.04, 2.18, 3.56, fig_h_box - 0.80, spec.takeaway, size_pt=15.0, color_hex=pal.ink, align="left", line_spacing=1.35, ea_font=ea_f, latin_font=lat_f)
        if has_real_kpis:
            akpis = [
                (8.82, 1.94 if len(spec.kpis) > 1 else 4.01, c5, tints[4], spec.kpis[0].value, spec.kpis[0].label),
            ]
            if len(spec.kpis) > 1:
                akpis.append((10.88, 1.95, alert_c, roles["alert_tint"], spec.kpis[1].value, spec.kpis[1].label))
            for ax, aw, ac, at, av, al in akpis:
                if show_l2:
                    _draw_rounded_box(draw, ax, 4.86, aw, 1.10, fill_hex=at, border_hex=ac, border_px=2, radius=0.06)
                    draw.rectangle([_px(ax + 0.04), _px(4.88), _px(ax + aw - 0.04), _px(4.94)], fill=hex_to_rgb(ac))
                if show_l3:
                    _draw_text_box(draw, ax + 0.08, 5.00, aw - 0.16, 0.42, str(av)[:14], size_pt=16.0, bold=True, color_hex=ac, align="center", ea_font=ea_f, latin_font=lat_f)
                    _draw_text_box(draw, ax + 0.08, 5.46, aw - 0.16, 0.40, str(al)[:14], size_pt=13.5, color_hex=pal.ink, align="center", ea_font=ea_f, latin_font=lat_f)

    elif spec.layout_id == LayoutId.concentric_target_layers:
        c4 = roles.get("c4", accents[3 % len(accents)])
        c5 = roles.get("c5", accents[4 % len(accents)])
        if show_l2:
            _draw_elevated_box(canvas, 0.40, 1.50, 4.60, 4.62, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.06)
            draw = ImageDraw.Draw(canvas)
            for rx, ry, rd, rfill, rbor, rpx in [
                (0.74, 1.96, 3.92, tints[2], c3, 3),
                (1.36, 2.58, 2.68, tints[1], c2, 3),
                (1.96, 3.18, 1.48, c1, c1, 0),
            ]:
                draw.ellipse([_px(rx), _px(ry), _px(rx + rd), _px(ry + rd)], fill=hex_to_rgb(rfill), outline=hex_to_rgb(rbor) if rpx else None, width=rpx)
            _draw_rounded_box(draw, 1.56, 1.62, 2.28, 0.34, fill_hex=c3, border_hex=None, radius=0.30)
        if show_l3:
            _draw_text_box(draw, 1.56, 1.62, 2.28, 0.34, "外环 · 应用场景层", size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 1.60, 2.76, 2.20, 0.34, "中环 · 方法平台层", size_pt=14.0, bold=True, color_hex=c2, align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 2.02, 3.44, 1.36, 0.96, "科学内核\n核心假说", size_pt=15.0, bold=True, color_hex="#FFFFFF", align="center", line_spacing=1.12, ea_font=ea_f, latin_font=lat_f)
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
            if show_l2:
                draw.line([_px(4.66), _px(cy + 0.53), _px(5.14), _px(cy + 0.53)], fill=hex_to_rgb(cc), width=3)
                _draw_elevated_box(canvas, 5.16, cy, 3.70, 1.06, fill_hex="#FFFFFF", border_hex=card_borders[idx], border_px=2, radius=0.07)
                draw = ImageDraw.Draw(canvas)
                draw.ellipse([_px(5.28), _px(cy + 0.14), _px(5.64), _px(cy + 0.50)], fill=hex_to_rgb(cc))
            if show_l3:
                _draw_text_box(draw, 5.28, cy + 0.14, 0.36, 0.36, f"0{idx + 1}", size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 5.72, cy + 0.12, 3.00, 0.36, ins.heading[:12], size_pt=14.5, bold=True, color_hex=cc, ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 5.28, cy + 0.54, 3.44, 0.42, ins.body[:18], size_pt=14.0, color_hex=pal.ink, ea_font=ea_f, latin_font=lat_f)
        if show_l2:
            _draw_elevated_box(canvas, 9.04, 1.50, 3.89, 4.62, fill_hex="#FFFFFF", border_hex="#D6E0EC", border_px=1, radius=0.06)
            draw = ImageDraw.Draw(canvas)
            _draw_rounded_box(draw, 9.14, 1.78, 3.69, 2.94, fill_hex="#FFFFFF", border_hex=c1, border_px=2, dashed=True, radius=0.05)
        _draw_chamfered_header_tab(canvas, draw, 9.68, 1.35, 2.60, 0.30, "结构验证图谱", fill_hex=c1, ea_font=ea_f, latin_font=lat_f, show_l2=show_l2, show_l3=show_l3)
        _composite_figure_assets(canvas, draw, spec, pal, fig_box, show_l1, show_l2, show_l3, ea_font=ea_f, latin_font=lat_f)
        hl_val = spec.kpis[0].value if spec.kpis else "三环一体"
        hl_lbl = spec.kpis[0].label if spec.kpis else "从科学假说到场景落地"
        if show_l2:
            _draw_rounded_box(draw, 9.14, 4.86, 3.69, 1.10, fill_hex=roles["alert_tint"], border_hex=roles["alert_border"], border_px=2, radius=0.06)
            draw.rectangle([_px(9.22), _px(4.96), _px(9.30), _px(5.86)], fill=hex_to_rgb(alert_c))
        if show_l3:
            _draw_text_box(draw, 9.38, 4.94, 3.34, 0.42, str(hl_val)[:14], size_pt=16.5, bold=True, color_hex=alert_c, ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 9.38, 5.42, 3.34, 0.44, str(hl_lbl)[:18], size_pt=14.0, color_hex=pal.ink, ea_font=ea_f, latin_font=lat_f)

    # 3. Elevated Pure-White Bottom Banner + Footer
    is_pdf = spec.layout_id.value.startswith("pdf_")
    is_fg = spec.layout_id in FLAGSHIP_LAYOUT_IDS
    is_sb = (spec.header_variant or "") == "left_sidebar"
    if not is_pdf and not is_fg:
        banner = spec.bottom_banner or {}
        mode = banner.get("mode", "bar")
        y, h = 6.26, 0.48
        if mode == "triple_pill":
            if show_l2:
                _draw_elevated_box(canvas, 0.40, y, 3.65, h, fill_hex="#FFFFFF", border_hex=pal.s4, border_px=1, radius=0.45)
                _draw_elevated_box(canvas, 4.46, y - 0.02, 4.41, h + 0.04, fill_hex="#FFFFFF", border_hex=pal.s1, border_px=2, radius=0.45)
                _draw_elevated_box(canvas, 9.28, y, 3.65, h, fill_hex="#FFFFFF", border_hex=pal.s4, border_px=1, radius=0.45)
                draw = ImageDraw.Draw(canvas)
                _draw_right_arrow_shape(draw, 4.12, y + h / 2, 0.28, 0.16, pal.s2)
                _draw_right_arrow_shape(draw, 8.94, y + h / 2, 0.28, 0.16, pal.s2)
            if show_l3:
                _draw_text_box(draw, 0.50, y, 3.45, h, banner.get("left", "高选择性构象预组织"), size_pt=14.0, bold=True, color_hex=pal.s1, align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 4.58, y - 0.02, 4.17, h + 0.04, banner.get("center", spec.takeaway[:26] or "核心机理突破"), size_pt=14.0, bold=True, color_hex=pal.s1, align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 9.38, y, 3.45, h, banner.get("right", "可逆共价低脱靶风险"), size_pt=14.0, bold=True, color_hex=pal.s1, align="center", ea_font=ea_f, latin_font=lat_f)
        elif mode == "solid_bar":
            if show_l2:
                _draw_elevated_box(canvas, 0.40, y, 12.53, h, fill_hex=pal.s1, border_hex=None, border_px=0, radius=0.18)
                draw = ImageDraw.Draw(canvas)
                _draw_rounded_box(draw, 0.48, y + 0.07, 1.38, h - 0.14, fill_hex="#FFFFFF", border_hex=None, radius=0.22)
            if show_l3:
                _draw_text_box(draw, 0.48, y + 0.07, 1.38, h - 0.14, banner.get("badge", "突破"), size_pt=14.0, bold=True, color_hex=pal.s1, align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 2.02, y, 10.76, h, banner.get("text", spec.takeaway), size_pt=14.0, bold=True, color_hex="#FFFFFF", ea_font=ea_f, latin_font=lat_f)
        else:
            badge_c = "#B91C1C" if mode == "rose_quote" else pal.s1
            if show_l2:
                draw.line([_px(0.40), _px(y - 0.06), _px(12.93), _px(y - 0.06)], fill=hex_to_rgb("#CBD5E1"), width=2)
                _draw_rounded_box(draw, 0.40, y + 0.04, 1.44, h - 0.08, fill_hex=badge_c, border_hex=None, radius=0.08)
            if show_l3:
                _draw_text_box(draw, 0.40, y + 0.04, 1.44, h - 0.08, banner.get("badge", "核心总结"), size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
                b_text = (banner.get("text") or "").strip()
                if not b_text or b_text == (spec.takeaway or "").strip():
                    alt = next((ins.body for ins in reversed(spec.insights) if ins.body and ins.body.strip() != (spec.takeaway or "").strip()), "")
                    b_text = alt or (f"核心结论：{spec.title}" if (spec.takeaway or "").strip() else spec.title)
                _draw_text_box(draw, 2.00, y, 10.93, h, b_text, size_pt=14.5, bold=True, color_hex=pal.ink, ea_font=ea_f, latin_font=lat_f)

    if not is_pdf and not is_fg and show_l3:
        aff_foot = deck.meta.affiliation
        if not aff_foot or aff_foot in ("School of Pharmaceutical Sciences", "药学院计算与合成实验室"):
            aff_foot = disc.default_affiliation
        fx0 = 2.62 if is_sb else 0.40
        fw_left = 7.00 if is_sb else 9.20
        _draw_text_box(draw, fx0, 6.90, fw_left, 0.32, spec.footer_left, size_pt=11.0, color_hex="#64748B", ea_font=ea_f, latin_font=lat_f)
        _draw_text_box(draw, 9.80, 6.90, 3.13, 0.32, f"{aff_foot} · {spec.slide_no:02d}/{total:02d}", size_pt=11.0, color_hex="#64748B", align="right", ea_font=ea_f, latin_font=lat_f)

    if show_l3:
        from ..builder.academic_extras import composite_complex_latex_equations_pil, render_citation_footer_pil
        from .font_resolver import resolve_pil_font as _res_pil_font
        composite_complex_latex_equations_pil(canvas, spec, pal, scale_px=144.0)
        draw = ImageDraw.Draw(canvas)
        render_citation_footer_pil(
            draw, spec, pal, scale_px=144.0,
            load_font_fn=lambda pt, bold=False: _res_pil_font(max(12, int(round(pt * 2.0))), is_cjk=True, bold=bold),
        )

    if v_theme in ("glassmorphism", "morandi_editorial", "bento_grid") and show_l2:
        from .theme_atelier_renderer import render_themed_slide_chrome_l2
        render_themed_slide_chrome_l2(canvas, draw, spec, deck, pal, is_tlt=False)

    out_p = Path(output_png)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(str(out_p), format="PNG")
    return out_p
