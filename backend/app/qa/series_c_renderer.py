"""2x Supersampled (3840x2160 -> 1920x1080 LANCZOS) Series C Blue-White Academic Renderer.

Designer-grade Pack 09 (`journal_spine`) renderer matching the approved Series C
benchmark across Cover, TOC, Part Dividers, Closing, Top 6-Tab Flush Navigation,
and all 13 `fg_*` content layouts with native ChemDraw ACS-1996, Studio PBR 3D,
and OriginPro 600 DPI visual frame compositing.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from ..builder.academic_extras import detect_best_cell_indices
from ..builder.flagship_geom import dd_dict, flagship_fonts, ins_items, kpi_items
from ..builder.v5_covers import (
    _clean_div_title,
    _closing_fields,
    _cover_meta_fields,
    _parse_part_number,
)
from ..figure_factory.palettes import ScientificPalette, blend_with_white, darken_hex, get_palette, hex_to_rgb
from ..schemas.deck_spec import DeckSpec, LayoutId, SlideSpec, TableData
from .font_resolver import font_has_char, resolve_pil_font_info

DPI_SS = 288.0  # 13.333 x 7.5 in @ 288 px/in = 3840 x 2160 -> LANCZOS -> 1920 x 1080
W_SS, H_SS = 3840, 2160
W_OUT, H_OUT = 1920, 1080

DEFAULT_NAV_TABS: Tuple[str, ...] = (
    "研究背景",
    "研究目标与内容",
    "预实验结果",
    "拟解决关键问题",
    "预期成果与展望",
    "研究特色与创新点",
)


def series_c_tokens(pal: Optional[ScientificPalette] = None) -> Dict[str, str]:
    """Derive monochromatic royal-navy Series C palette tokens."""
    s1 = (pal.s1 if pal else "#173459").strip()
    if s1.upper() == "#173459":
        return {
            "navy_deep": "#122947",
            "navy": "#173459",
            "navy_mid": "#2B4C7E",
            "steel": "#5B7FAE",
            "ice_mid": "#90ADD2",
            "ice_light": "#D5E2F1",
            "mist": "#F4F7FB",
            "mist_alt": "#EDF2F8",
            "rule": "#CEDAE8",
            "ink": "#19283D",
            "body": "#374151",
            "muted": "#64748B",
            "white": "#FFFFFF",
        }
    steel = pal.s2 if (pal and pal.s2.upper() != s1.upper()) else "#5B7FAE"
    return {
        "navy_deep": darken_hex(s1, 0.22),
        "navy": s1,
        "navy_mid": blend_with_white(s1, 0.16),
        "steel": steel,
        "ice_mid": blend_with_white(steel, 0.35),
        "ice_light": blend_with_white(steel, 0.72),
        "mist": "#F4F7FB",
        "mist_alt": "#EDF2F8",
        "rule": "#CEDAE8",
        "ink": "#19283D",
        "body": "#374151",
        "muted": "#64748B",
        "white": "#FFFFFF",
    }


def _px(inches: float) -> int:
    return int(round(inches * DPI_SS))


def _pt_px(pt: float) -> int:
    return max(12, int(round(pt * (DPI_SS / 72.0))))


def _rgba(hex_s: str, alpha: int = 255) -> Tuple[int, int, int, int]:
    r, g, b = hex_to_rgb(hex_s)
    return (r, g, b, alpha)


def _mix_rgb(h1: str, h2: str, t: float) -> Tuple[int, int, int]:
    r1, g1, b1 = hex_to_rgb(h1)
    r2, g2, b2 = hex_to_rgb(h2)
    return (
        int(round(r1 + (r2 - r1) * t)),
        int(round(g1 + (g2 - g1) * t)),
        int(round(b1 + (b2 - b1) * t)),
    )


def _is_cjk_char(ch: str) -> bool:
    o = ord(ch)
    return (0x4E00 <= o <= 0x9FFF) or (0x3000 <= o <= 0x303F) or (0xFF00 <= o <= 0xFFEF)


def _get_font(pt: float, *, bold: bool = False, serif: bool = False, cjk: bool = True) -> ImageFont.FreeTypeFont:
    ea = "Noto Serif SC" if serif else "HarmonyOS Sans SC"
    fnt, _ = resolve_pil_font_info(
        _pt_px(pt),
        is_cjk=True if (not serif and cjk) else cjk,
        bold=bold,
        weight=680 if bold else 420,
        ea_font=ea,
        latin_font="Inter",
    )
    return fnt


def _segment_text(text: str, pt: float, bold: bool, serif: bool) -> List[Tuple[str, ImageFont.FreeTypeFont]]:
    f_cjk = _get_font(pt, bold=bold, serif=serif, cjk=True)
    cjk_path = str(getattr(f_cjk, "path", ""))
    f_lat = _get_font(pt, bold=bold, serif=serif, cjk=False)
    segs: List[Tuple[str, ImageFont.FreeTypeFont]] = []
    buf = ""
    cur_cjk: Optional[bool] = None
    for ch in text:
        flag = _is_cjk_char(ch) or ((not serif) and bool(cjk_path) and font_has_char(cjk_path, ch))
        if cur_cjk is None:
            cur_cjk = flag
            buf = ch
        elif flag == cur_cjk:
            buf += ch
        else:
            segs.append((buf, f_cjk if cur_cjk else f_lat))
            buf = ch
            cur_cjk = flag
    if buf:
        segs.append((buf, f_cjk if cur_cjk else f_lat))
    return segs


def _measure_line_w(draw: ImageDraw.ImageDraw, text: str, pt: float, bold: bool, serif: bool) -> float:
    w = 0.0
    for seg, fnt in _segment_text(text, pt, bold, serif):
        bb = draw.textbbox((0, 0), seg, font=fnt)
        w += bb[2] - bb[0]
    return w


_KINSOKU_NO_START = frozenset("，。、；：！？）》】」』”’·…—%.,;:!?)")


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, max_w_px: float, pt: float, bold: bool, serif: bool) -> List[str]:
    lines: List[str] = []
    for para in (text or "").split("\n"):
        if not para:
            lines.append("")
            continue
        cur = ""
        tokens: List[str] = []
        eng_buf = ""
        for ch in para:
            if ch.isascii() and not ch.isspace():
                eng_buf += ch
            else:
                if eng_buf:
                    tokens.append(eng_buf)
                    eng_buf = ""
                tokens.append(ch)
        if eng_buf:
            tokens.append(eng_buf)
        for tok in tokens:
            cand = (cur + tok) if (cur or tok != " ") else ""
            if cand and _measure_line_w(draw, cand, pt, bold, serif) > max_w_px and cur.strip():
                if tok in _KINSOKU_NO_START:
                    stripped = cur.rstrip()
                    if len(stripped) > 1:
                        lines.append(stripped[:-1])
                        cur = stripped[-1] + tok
                    else:
                        lines.append(stripped)
                        cur = tok
                else:
                    lines.append(cur.rstrip())
                    cur = tok.lstrip()
            else:
                cur = cand
        if cur:
            lines.append(cur.rstrip())
    return lines or [""]


def draw_text(
    draw: ImageDraw.ImageDraw,
    x_in: float,
    y_in: float,
    w_in: float,
    h_in: float,
    text: str,
    *,
    pt: float = 10.5,
    bold: bool = False,
    serif: bool = False,
    color: str = "#49586E",
    align: str = "left",
    valign: str = "top",
    line_spacing: float = 1.44,
    alpha: int = 255,
) -> None:
    if not text:
        return
    x0, y0, bw, bh = _px(x_in), _px(y_in), _px(w_in), _px(h_in)
    lines = _wrap_text(draw, text, bw, pt, bold, serif)
    lh = _pt_px(pt) * line_spacing
    total_h = len(lines) * lh - (lh - _pt_px(pt))
    if valign == "middle":
        cy = y0 + max(0.0, (bh - total_h) * 0.5)
    elif valign == "bottom":
        cy = y0 + max(0.0, bh - total_h)
    else:
        cy = float(y0)
    col = _rgba(color, alpha)
    for ln in lines:
        lw = _measure_line_w(draw, ln, pt, bold, serif)
        if align == "center":
            cx = x0 + (bw - lw) * 0.5
        elif align == "right":
            cx = x0 + bw - lw
        else:
            cx = float(x0)
        for seg, fnt in _segment_text(ln, pt, bold, serif):
            draw.text((cx, cy), seg, font=fnt, fill=col)
            bb = draw.textbbox((0, 0), seg, font=fnt)
            cx += bb[2] - bb[0]
        cy += lh


# ---------------------------------------------------------------------------
# 2x Supersampled Vector Primitives
# ---------------------------------------------------------------------------

def draw_gradient_rect(
    canvas: Image.Image,
    x_in: float,
    y_in: float,
    w_in: float,
    h_in: float,
    c1: str,
    c2: str,
    *,
    horizontal: bool = False,
    radius_in: float = 0.0,
    alpha: int = 255,
) -> None:
    x0, y0, w, h = _px(x_in), _px(y_in), max(2, _px(w_in)), max(2, _px(h_in))
    grad = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    steps = w if horizontal else h
    for i in range(steps):
        t = i / max(1, steps - 1)
        r, g, b = _mix_rgb(c1, c2, t)
        if horizontal:
            gd.line([(i, 0), (i, h)], fill=(r, g, b, alpha))
        else:
            gd.line([(0, i), (w, i)], fill=(r, g, b, alpha))
    if radius_in > 0:
        mask = Image.new("L", (w, h), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=_px(radius_in), fill=255)
        grad.putalpha(mask)
    canvas.alpha_composite(grad, (x0, y0))


def draw_soft_card(
    canvas: Image.Image,
    x_in: float,
    y_in: float,
    w_in: float,
    h_in: float,
    *,
    fill: str = "#FFFFFF",
    border: Optional[str] = None,
    border_pt: float = 0.9,
    radius_in: float = 0.06,
    shadow: bool = False,
) -> ImageDraw.ImageDraw:
    x0, y0, w, h = _px(x_in), _px(y_in), _px(w_in), _px(h_in)
    rad = _px(radius_in)
    if shadow:
        pad = 24
        sh = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        sd.rounded_rectangle([pad, pad + 5, pad + w, pad + h + 5], radius=rad, fill=(18, 41, 71, 20))
        sh = sh.filter(ImageFilter.GaussianBlur(radius=9))
        canvas.alpha_composite(sh, (x0 - pad, y0 - pad))
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        [x0, y0, x0 + w, y0 + h],
        radius=rad,
        fill=_rgba(fill),
        outline=_rgba(border) if border else None,
        width=max(1, int(round(border_pt * 3))) if border else 0,
    )
    return draw


def draw_dashed_line(
    draw: ImageDraw.ImageDraw,
    x1_in: float,
    y1_in: float,
    x2_in: float,
    y2_in: float,
    *,
    color: str = "#CEDAE8",
    width_pt: float = 0.9,
    dash_in: float = 0.065,
    gap_in: float = 0.045,
) -> None:
    x1, y1, x2, y2 = _px(x1_in), _px(y1_in), _px(x2_in), _px(y2_in)
    dx, dy = x2 - x1, y2 - y1
    dist = math.hypot(dx, dy)
    if dist < 1:
        return
    ux, uy = dx / dist, dy / dist
    dl, gl = _px(dash_in), _px(gap_in)
    pos = 0.0
    col = _rgba(color)
    w_px = max(1, int(round(width_pt * 3)))
    while pos < dist:
        end = min(dist, pos + dl)
        draw.line([(x1 + ux * pos, y1 + uy * pos), (x1 + ux * end, y1 + uy * end)], fill=col, width=w_px)
        pos += dl + gl


def draw_dashed_rect(
    draw: ImageDraw.ImageDraw,
    x_in: float,
    y_in: float,
    w_in: float,
    h_in: float,
    *,
    fill: Optional[str] = "#FFFFFF",
    color: str = "#8FA6C3",
    width_pt: float = 0.9,
    dash_in: float = 0.065,
    gap_in: float = 0.048,
) -> None:
    if fill:
        draw.rectangle([_px(x_in), _px(y_in), _px(x_in + w_in), _px(y_in + h_in)], fill=_rgba(fill))
    draw_dashed_line(draw, x_in, y_in, x_in + w_in, y_in, color=color, width_pt=width_pt, dash_in=dash_in, gap_in=gap_in)
    draw_dashed_line(draw, x_in + w_in, y_in, x_in + w_in, y_in + h_in, color=color, width_pt=width_pt, dash_in=dash_in, gap_in=gap_in)
    draw_dashed_line(draw, x_in + w_in, y_in + h_in, x_in, y_in + h_in, color=color, width_pt=width_pt, dash_in=dash_in, gap_in=gap_in)
    draw_dashed_line(draw, x_in, y_in + h_in, x_in, y_in, color=color, width_pt=width_pt, dash_in=dash_in, gap_in=gap_in)


def draw_micro_dots(draw: ImageDraw.ImageDraw, rx_in: float, by_in: float, dark: str = "#173459", soft: str = "#CBD7E6") -> None:
    sz = _px(0.050)
    gap = _px(0.030)
    start_x = _px(rx_in) - (4 * sz + 3 * gap)
    y0 = _px(by_in) - sz
    for i in range(4):
        c = _rgba(dark if i < 3 else soft)
        x = start_x + i * (sz + gap)
        draw.rectangle([x, y0, x + sz, y0 + sz], fill=c)


def draw_tiny_tri_right(draw: ImageDraw.ImageDraw, cx_in: float, cy_in: float, w_in: float = 0.08, h_in: float = 0.11, color: str = "#173459") -> None:
    cx, cy, hw, hh = _px(cx_in), _px(cy_in), _px(w_in * 0.5), _px(h_in * 0.5)
    draw.polygon([(cx - hw, cy - hh), (cx + hw, cy), (cx - hw, cy + hh)], fill=_rgba(color))


def draw_chevron_icon(draw: ImageDraw.ImageDraw, x_in: float, cy_in: float, size_in: float = 0.14, color: str = "#173459", width_pt: float = 1.6) -> None:
    x, cy, r = _px(x_in), _px(cy_in), _px(size_in * 0.5)
    w_px = max(2, int(round(width_pt * 3)))
    draw.line([(x, cy - r), (x + r * 0.85, cy), (x, cy + r)], fill=_rgba(color), width=w_px, joint="curve")


def draw_crest(draw: ImageDraw.ImageDraw, cx_in: float, cy_in: float, r_in: float, color: str = "#173459", alpha: int = 255) -> None:
    """Original hexagonal academic emblem (zero university trademarks)."""
    cx, cy, r = _px(cx_in), _px(cy_in), _px(r_in)
    col = _rgba(color, alpha)
    w_out = max(2, int(round(r * 0.10)))
    w_in = max(1, int(round(r * 0.06)))
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col, width=w_out)
    ir = r * 0.78
    draw.ellipse([cx - ir, cy - ir, cx + ir, cy + ir], outline=col, width=w_in)
    pts = []
    hr = r * 0.44
    for k in range(6):
        ang = math.radians(-90 + k * 60)
        pts.append((cx + hr * math.cos(ang), cy + hr * math.sin(ang)))
    draw.polygon(pts, outline=col, width=max(2, int(round(r * 0.07))))
    draw.ellipse([cx - r * 0.11, cy - r * 0.11, cx + r * 0.11, cy + r * 0.11], fill=col)


def draw_lucide_icon(draw: ImageDraw.ImageDraw, cx_in: float, cy_in: float, kind: str, *, r_in: float = 0.22, color: str = "#173459") -> None:
    cx, cy, r = _px(cx_in), _px(cy_in), _px(r_in)
    col = _rgba(color)
    w = max(3, int(round(r * 0.15)))
    if kind == "layers":
        for dy in (-0.42, 0.0, 0.42):
            yy = cy + int(dy * r)
            pts = [(cx, yy - int(r * 0.22)), (cx + int(r * 0.72), yy), (cx, yy + int(r * 0.22)), (cx - int(r * 0.72), yy)]
            draw.polygon(pts, outline=col, width=w)
    elif kind == "molecule":
        pts = [(cx + int(r * 0.58 * math.cos(math.radians(60 * k))), cy + int(r * 0.58 * math.sin(math.radians(60 * k)))) for k in range(6)]
        draw.polygon(pts, outline=col, width=w)
        for px0, py0 in (pts[0], pts[2], pts[4]):
            draw.ellipse([px0 - w * 1.4, py0 - w * 1.4, px0 + w * 1.4, py0 + w * 1.4], fill=col)
    elif kind == "flask":
        pts = [(cx - int(r * 0.22), cy - int(r * 0.65)), (cx + int(r * 0.22), cy - int(r * 0.65)),
               (cx + int(r * 0.22), cy - int(r * 0.20)), (cx + int(r * 0.62), cy + int(r * 0.58)),
               (cx - int(r * 0.62), cy + int(r * 0.58)), (cx - int(r * 0.22), cy - int(r * 0.20))]
        draw.polygon(pts, outline=col, width=w)
        draw.line([(cx - int(r * 0.34), cy + int(r * 0.24)), (cx + int(r * 0.34), cy + int(r * 0.24))], fill=col, width=w)
    elif kind == "target":
        for frac in (0.72, 0.42):
            draw.ellipse([cx - int(r * frac), cy - int(r * frac), cx + int(r * frac), cy + int(r * frac)], outline=col, width=w)
        draw.ellipse([cx - int(r * 0.14), cy - int(r * 0.14), cx + int(r * 0.14), cy + int(r * 0.14)], fill=col)
    elif kind == "bar":
        bw = max(4, int(r * 0.24))
        for i, h_frac in enumerate((0.45, 0.78, 0.58)):
            bx = cx + int((i - 1) * r * 0.46) - bw // 2
            by = cy + int(r * 0.55)
            draw.rectangle([bx, by - int(r * 1.15 * h_frac), bx + bw, by], outline=col, width=w)
    elif kind == "spark":
        draw.line([(cx, cy - int(r * 0.68)), (cx, cy + int(r * 0.68))], fill=col, width=w)
        draw.line([(cx - int(r * 0.68), cy), (cx + int(r * 0.68), cy)], fill=col, width=w)
        d = int(r * 0.44)
        draw.line([(cx - d, cy - d), (cx + d, cy + d)], fill=col, width=w)
        draw.line([(cx - d, cy + d), (cx + d, cy - d)], fill=col, width=w)
    elif kind == "book":
        draw.line([(cx, cy - int(r * 0.45)), (cx, cy + int(r * 0.55))], fill=col, width=w)
        draw.polygon([(cx, cy - int(r * 0.45)), (cx - int(r * 0.78), cy - int(r * 0.60)), (cx - int(r * 0.78), cy + int(r * 0.38)), (cx, cy + int(r * 0.55))], outline=col, width=w)
        draw.polygon([(cx, cy - int(r * 0.45)), (cx + int(r * 0.78), cy - int(r * 0.60)), (cx + int(r * 0.78), cy + int(r * 0.38)), (cx, cy + int(r * 0.55))], outline=col, width=w)


# ---------------------------------------------------------------------------
# Navigation Helpers & Chrome
# ---------------------------------------------------------------------------

def _clean_prose(txt: str) -> str:
    return "；".join(p.strip() for p in (txt or "").split("|") if p.strip())


def _extract_row_text(item: Any) -> str:
    if isinstance(item, (tuple, list)) and len(item) >= 2:
        return str(item[1])
    return str(item)


def _bucket_multi_panel_assets(assets: List[Any]) -> Tuple[Optional[Any], Optional[Any], Optional[Any]]:
    if not assets:
        return None, None, None
    c2d = next((a for a in assets if a.engine.value == "chemdraw_rdkit"), None)
    c3d = next((a for a in assets if a.engine.value == "cylview_3d"), None)
    plt = next((a for a in assets if a.engine.value not in ("chemdraw_rdkit", "cylview_3d")), None)
    if c2d or c3d or plt:
        rem = [a for a in assets if a not in (c2d, c3d, plt)]
        if c2d is None and rem:
            c2d = rem.pop(0)
        if c3d is None and rem:
            c3d = rem.pop(0)
        if plt is None and rem:
            plt = rem.pop(0)
        return c2d, c3d, plt
    a0 = assets[0] if len(assets) > 0 else None
    a1 = assets[1] if len(assets) > 1 else None
    a2 = assets[2] if len(assets) > 2 else None
    return a0, a1, a2


def resolve_nav_tab_index(spec: SlideSpec) -> int:
    sec = (spec.section_name or "").strip()
    if any(k in sec for k in ("成果", "展望")):
        return 4
    if any(k in sec for k in ("特色", "创新", "总结", "闭环")):
        return 5
    if any(k in sec for k in ("核心问题", "关键问题", "难点", "瓶颈")):
        return 3
    if any(k in sec for k in ("预实验", "结果", "进度", "数据", "量效", "药效")):
        return 2
    if any(k in sec for k in ("目标", "内容", "方案", "路线", "方法")):
        return 1
    if any(k in sec for k in ("背景", "现状")):
        return 0
    ttl = (spec.title or "").strip()
    if any(k in ttl for k in ("特色", "创新", "总结")):
        return 5
    if any(k in ttl for k in ("成果", "展望")):
        return 4
    if any(k in ttl for k in ("关键问题", "难点", "瓶颈")):
        return 3
    if any(k in ttl for k in ("预实验", "结果")):
        return 2
    if any(k in ttl for k in ("目标", "内容", "方法", "路线")):
        return 1
    return 0


def _draw_top_chrome(
    canvas: Image.Image,
    spec: SlideSpec,
    deck: DeckSpec,
    tok: Dict[str, str],
    *,
    show_l2: bool = True,
    show_l3: bool = True,
) -> ImageDraw.ImageDraw:
    tabs = list(DEFAULT_NAV_TABS)
    active_idx = resolve_nav_tab_index(spec)
    tw = 13.333 / len(tabs)
    th = 0.44
    draw = ImageDraw.Draw(canvas)

    if show_l2:
        for i in range(len(tabs)):
            x0 = i * tw
            if i == active_idx:
                draw.rectangle([_px(x0), 0, _px(x0 + tw), _px(th)], fill=_rgba(tok["navy"]))
            else:
                draw_gradient_rect(canvas, x0, 0.0, tw, th, "#F4F7FA", "#E6EEF7", horizontal=False)
                draw = ImageDraw.Draw(canvas)
        draw.line([0, _px(th), W_SS, _px(th)], fill=_rgba(tok["rule"]), width=2)
        draw_chevron_icon(draw, 0.52, 0.73, size_in=0.14, color=tok["navy"], width_pt=1.8)
        draw_dashed_line(draw, 0.48, 1.03, 12.85, 1.03, color=tok["rule"], width_pt=0.8)
        draw_crest(draw, 12.64, 0.73, 0.21, color=tok["navy"], alpha=76)

    if show_l3:
        for i, lbl in enumerate(tabs):
            x0 = i * tw
            draw_text(
                draw, x0 + 0.04, 0.0, tw - 0.08, th, lbl,
                pt=11.0 if i == active_idx else 10.5,
                bold=(i == active_idx),
                serif=True,
                color=tok["white"] if i == active_idx else tok["muted"],
                align="center",
                valign="middle",
                line_spacing=1.1,
            )
        clean_title = (spec.title or "").strip()
        if "|" in clean_title or "｜" in clean_title:
            hdr_txt = clean_title.replace("｜", " | ")
        else:
            sec_num = f"{active_idx + 1:02d}"
            hdr_txt = f"{sec_num} | {clean_title}"
        draw_text(draw, 0.70, 0.50, 11.40, 0.44, hdr_txt, pt=13.5, bold=True, serif=True, color=tok["navy"], valign="middle", line_spacing=1.1)
        total = max(1, len(deck.slides))
        draw_text(draw, 11.75, 7.16, 1.12, 0.22, f"{spec.slide_no:02d} / {total:02d}", pt=8.5, bold=True, color=tok["muted"], align="right", valign="middle", line_spacing=1.0)
    return draw


# ---------------------------------------------------------------------------
# Engine Frame & Asset Compositing
# ---------------------------------------------------------------------------

def _paste_fit_rgba(canvas: Image.Image, png_path: str | Path, x_in: float, y_in: float, w_in: float, h_in: float, pad_in: float = 0.04) -> bool:
    p = Path(png_path)
    if not p.is_file():
        return False
    bx, by = _px(x_in + pad_in), _px(y_in + pad_in)
    bw, bh = max(4, _px(w_in - 2 * pad_in)), max(4, _px(h_in - 2 * pad_in))
    with Image.open(p) as im:
        rgba = im.convert("RGBA")
        sc = min(bw / max(1, rgba.width), bh / max(1, rgba.height))
        nw, nh = max(2, int(round(rgba.width * sc))), max(2, int(round(rgba.height * sc)))
        resized = rgba.resize((nw, nh), Image.Resampling.BICUBIC)
        canvas.alpha_composite(resized, (bx + (bw - nw) // 2, by + (bh - nh) // 2))
    return True


def _draw_engine_frame(
    canvas: Image.Image,
    x_in: float,
    y_in: float,
    w_in: float,
    h_in: float,
    png_path: Optional[str],
    caption: str,
    tok: Dict[str, str],
    *,
    show_l1: bool,
    show_l2: bool,
    show_l3: bool,
    pad_in: float = 0.08,
) -> ImageDraw.ImageDraw:
    draw = ImageDraw.Draw(canvas)
    if show_l2:
        draw = draw_soft_card(canvas, x_in, y_in, w_in, h_in, fill=tok["white"], border=tok["rule"], border_pt=0.8, radius_in=0.05)
        if caption:
            draw_micro_dots(draw, x_in + w_in - 0.14, y_in + h_in - 0.12, dark=tok["navy"])
    cap_h = 0.28 if caption else 0.02
    if show_l1 and png_path:
        _paste_fit_rgba(canvas, png_path, x_in, y_in + 0.04, w_in, max(0.4, h_in - cap_h - 0.06), pad_in=pad_in)
        draw = ImageDraw.Draw(canvas)
    if show_l3 and caption:
        draw_text(draw, x_in + 0.12, y_in + h_in - 0.28, w_in - 0.56, 0.22, caption, pt=9.5, bold=True, color=tok["navy_mid"], valign="middle", line_spacing=1.1)
    return draw


def _save_2x(canvas: Image.Image, output_png: Path | str) -> Path:
    out_img = canvas.convert("RGB").resize((W_OUT, H_OUT), Image.Resampling.BICUBIC)
    out_p = Path(output_png)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_img.save(str(out_p), format="PNG")
    return out_p


# ---------------------------------------------------------------------------
# Chrome Slides (Cover / TOC / Divider / Closing)
# ---------------------------------------------------------------------------

def render_series_c_cover_preview(
    spec: SlideSpec,
    deck: DeckSpec,
    output_png: Path | str,
    layers: Sequence[str] = ("L1", "L2", "L3"),
) -> Path:
    pal = get_palette(deck.meta.palette_id)
    tok = series_c_tokens(pal)
    show_l2, show_l3 = "L2" in layers, "L3" in layers
    title, subtitle, author, affiliation, advisor, date_str = _cover_meta_fields(spec, deck)
    dd = dd_dict(spec)
    en_sub = str(dd.get("cover_en_sub") or subtitle or "THESIS PROPOSAL DEFENSE · MEDICINAL CHEMISTRY")

    canvas = Image.new("RGBA", (W_SS, H_SS), _rgba(tok["white"]))
    draw = ImageDraw.Draw(canvas)
    if show_l2:
        # Clean diagonal white + navy gradient wedge cover (matching Slide 01 prototype)
        draw_gradient_rect(canvas, 5.20, 0.0, 8.133, 7.50, tok["navy"], tok["navy_deep"], horizontal=False)
        draw = ImageDraw.Draw(canvas)
        draw.polygon([(0, 0), (_px(6.60), 0), (_px(5.10), H_SS), (0, H_SS)], fill=_rgba(tok["white"]))
        draw.polygon([(_px(6.60), 0), (_px(6.70), 0), (_px(5.20), H_SS), (_px(5.10), H_SS)], fill=_rgba(tok["ice_light"], 230))
        # Top-right subtle academic emblem
        draw_crest(draw, 11.78, 1.38, 0.56, color=tok["white"], alpha=220)
        # Academic emblem next to affiliation header
        draw_crest(draw, 0.88, 1.00, 0.25, color=tok["navy"])
        # Hero navy gradient bar behind title
        draw_gradient_rect(canvas, 0.64, 2.74, 11.45, 2.28, tok["navy_mid"], tok["navy_deep"], horizontal=True, radius_in=0.05)
        draw = ImageDraw.Draw(canvas)
        draw.rectangle([_px(0.64), _px(2.74), _px(0.72), _px(5.02)], fill=_rgba(tok["ice_mid"]))
        draw_micro_dots(draw, 11.90, 4.86, dark=tok["ice_mid"], soft=tok["navy_mid"])

    if show_l3:
        aff_show = affiliation or "星枢药学研究院"
        en_aff = str(dd.get("cover_aff_en") or "XINGSHU INSTITUTE OF PHARMACEUTICAL SCIENCES")
        draw_text(draw, 1.24, 0.80, 4.60, 0.24, aff_show, pt=13.5, bold=True, serif=True, color=tok["navy"])
        draw_text(draw, 1.24, 1.06, 4.80, 0.20, en_aff, pt=8.0, color=tok["muted"])
        draw_text(draw, 0.66, 2.18, 4.60, 0.42, (spec.eyebrow or "硕士学位论文开题答辩")[:18], pt=18.5, bold=True, serif=True, color=tok["navy"])
        title_pt = 26.0 if len(title) > 22 else 28.5
        draw_text(draw, 1.00, 3.04, 10.65, 1.15, title, pt=title_pt, bold=True, serif=True, color=tok["white"], line_spacing=1.28)
        sub_pt = 9.5 if len(en_sub) > 72 else 10.5
        draw_text(draw, 1.00, 4.24, 10.65, 0.54, en_sub[:115], pt=sub_pt, serif=False, color=tok["ice_light"], line_spacing=1.32)
        meta_lines = []
        if author:
            meta_lines.append(f"汇报人：{author}")
        if advisor:
            meta_lines.append(f"指导教师：{advisor}")
        if date_str:
            meta_lines.append(f"答辩日期：{date_str}")
        draw_text(draw, 0.72, 5.56, 4.50, 1.20, "\n".join(meta_lines), pt=11.0, bold=False, color=tok["body"], line_spacing=1.65)
        draw_text(draw, 6.20, 6.62, 6.50, 0.36, "GRADUATE THESIS PROPOSAL · ACADEMIC RESEARCH", pt=9.5, bold=True, color=tok["ice_mid"], align="right")

    return _save_2x(canvas, output_png)


def render_series_c_toc_preview(
    spec: SlideSpec,
    deck: DeckSpec,
    output_png: Path | str,
    layers: Sequence[str] = ("L1", "L2", "L3"),
) -> Path:
    pal = get_palette(deck.meta.palette_id)
    tok = series_c_tokens(pal)
    show_l2, show_l3 = "L2" in layers, "L3" in layers
    canvas = Image.new("RGBA", (W_SS, H_SS), _rgba(tok["white"]))
    draw = ImageDraw.Draw(canvas)

    from ..builder.v5_layouts import _resolve_toc_page_numbers, _split_bilingual

    items = list(spec.toc_items or spec.bullets or ["研究背景与临床需求", "研究目标与核心内容", "预实验基础与关键结果", "技术路径与预期成果"])[:4]
    toc_pages = _resolve_toc_page_numbers(deck, items)

    if show_l2:
        draw_gradient_rect(canvas, 0.0, 0.0, 4.10, 7.50, tok["navy"], tok["navy_deep"], horizontal=False)
        draw = ImageDraw.Draw(canvas)
        draw_crest(draw, 1.02, 1.05, 0.28, color=tok["white"], alpha=220)
        draw_dashed_line(draw, 0.68, 2.90, 3.25, 2.90, color=tok["steel"], width_pt=0.9)
        draw.rectangle([_px(4.10), 0, _px(4.16), H_SS], fill=_rgba(tok["ice_light"]))

    if show_l3:
        draw_text(draw, 0.68, 1.90, 2.90, 0.65, "目录", pt=34.0, bold=True, serif=True, color=tok["white"])
        draw_text(draw, 0.68, 2.52, 2.90, 0.30, "CONTENTS · OUTLINE", pt=10.0, bold=True, color=tok["ice_mid"])
        draw_text(draw, 0.68, 3.20, 2.95, 1.80, deck.meta.deck_title, pt=12.0, bold=False, serif=True, color=tok["ice_light"], line_spacing=1.55)
        draw_text(draw, 0.68, 6.45, 2.95, 0.45, deck.meta.affiliation or "星枢药学研究院", pt=10.5, bold=True, color=tok["ice_mid"])

    # Right 2x2 airy chapter cards
    coords = [(4.78, 1.38), (8.88, 1.38), (4.78, 4.18), (8.88, 4.18)]
    cw, ch = 3.74, 2.38
    for idx, raw in enumerate(items[:4]):
        cx, cy = coords[idx]
        cn, en = _split_bilingual(raw, idx)
        if show_l2:
            draw = draw_soft_card(canvas, cx, cy, cw, ch, fill=tok["mist"], border=tok["rule"], border_pt=0.8, radius_in=0.06)
            draw.rectangle([_px(cx), _px(cy), _px(cx + cw), _px(cy + 0.08)], fill=_rgba(tok["navy"] if idx % 2 == 0 else tok["steel"]))
            draw_micro_dots(draw, cx + cw - 0.16, cy + ch - 0.14, dark=tok["navy"])
        if show_l3:
            pg = toc_pages[idx] if idx < len(toc_pages) else (idx * 4 + 3)
            draw_text(draw, cx + 0.24, cy + 0.28, 0.90, 0.56, f"{idx + 1:02d}", pt=26.0, bold=True, color=tok["navy"], line_spacing=1.0)
            draw_text(draw, cx + cw - 1.10, cy + 0.34, 0.86, 0.30, f"P.{pg:02d}", pt=10.5, bold=True, color=tok["steel"], align="right")
            draw_text(draw, cx + 0.24, cy + 1.02, cw - 0.48, 0.44, cn[:18], pt=14.0, bold=True, serif=True, color=tok["ink"])
            if en:
                draw_text(draw, cx + 0.24, cy + 1.54, cw - 0.48, 0.54, en[:54], pt=9.5, color=tok["body"], line_spacing=1.35)

    return _save_2x(canvas, output_png)


def render_series_c_divider_preview(
    spec: SlideSpec,
    deck: DeckSpec,
    output_png: Path | str,
    layers: Sequence[str] = ("L1", "L2", "L3"),
) -> Path:
    pal = get_palette(deck.meta.palette_id)
    tok = series_c_tokens(pal)
    show_l2, show_l3 = "L2" in layers, "L3" in layers
    p_num = _parse_part_number(spec)
    num_str = f"{p_num:02d}"
    clean_t = _clean_div_title(spec.title)
    sub_txt = (spec.takeaway or "").strip() or f"PART {num_str}"

    canvas = Image.new("RGBA", (W_SS, H_SS), _rgba(tok["navy_deep"]))
    draw = ImageDraw.Draw(canvas)
    if show_l2:
        draw_gradient_rect(canvas, 0.0, 0.0, 13.333, 7.50, tok["navy"], tok["navy_deep"], horizontal=True)
        draw = ImageDraw.Draw(canvas)
        # Subtle mist bottom band
        draw.rectangle([0, _px(5.85), W_SS, H_SS], fill=_rgba(tok["white"]))
        draw.rectangle([0, _px(5.80), W_SS, _px(5.85)], fill=_rgba(tok["ice_mid"]))
        # Top-right subtle academic emblem & subtle open-book line watermark
        draw_crest(draw, 12.18, 1.08, 0.44, color=tok["white"], alpha=210)
        draw_lucide_icon(draw, 10.60, 4.10, "book", r_in=1.20, color=tok["steel"])
        draw_dashed_line(draw, 1.15, 2.66, 7.80, 2.66, color=tok["steel"], width_pt=0.9)

    if show_l3:
        draw_text(draw, 1.15, 1.48, 4.40, 0.90, f"PART {num_str}", pt=40.0, bold=True, color=tok["ice_mid"])
        draw_text(draw, 1.15, 2.95, 9.20, 0.88, clean_t, pt=30.0, bold=True, serif=True, color=tok["white"], line_spacing=1.2)
        draw_text(draw, 1.15, 3.92, 8.80, 0.85, sub_txt[:70], pt=13.0, color=tok["ice_light"], line_spacing=1.45)
        draw_text(draw, 1.15, 6.26, 9.60, 0.44, f"{deck.meta.affiliation or '星枢药学研究院'}  ·  {deck.meta.deck_title}", pt=10.5, bold=True, color=tok["navy"])
        draw_text(draw, 11.40, 6.26, 1.20, 0.44, f"{spec.slide_no:02d} / {len(deck.slides):02d}", pt=10.5, bold=True, color=tok["steel"], align="right")

    return _save_2x(canvas, output_png)


def render_series_c_closing_preview(
    spec: SlideSpec,
    deck: DeckSpec,
    output_png: Path | str,
    layers: Sequence[str] = ("L1", "L2", "L3"),
) -> Path:
    pal = get_palette(deck.meta.palette_id)
    tok = series_c_tokens(pal)
    show_l2, show_l3 = "L2" in layers, "L3" in layers
    c_title, c_sub, author, affiliation, advisor, date_str = _closing_fields(spec, deck)

    canvas = Image.new("RGBA", (W_SS, H_SS), _rgba(tok["mist"]))
    draw = ImageDraw.Draw(canvas)
    if show_l2:
        draw_gradient_rect(canvas, 0.0, 0.0, 13.333, 4.45, tok["navy"], tok["navy_deep"], horizontal=False)
        draw = ImageDraw.Draw(canvas)
        draw_crest(draw, 12.12, 1.10, 0.44, color=tok["white"], alpha=220)
        draw_lucide_icon(draw, 6.667, 1.48, "book", r_in=0.40, color=tok["ice_light"])
        draw_dashed_line(draw, 4.20, 3.12, 9.133, 3.12, color=tok["steel"], width_pt=0.9)
        pills = [
            f"汇报人：{author or 'XX'}",
            f"导师：{advisor or 'XX 教授'}",
            f"{affiliation or '星枢药学研究院'} · {date_str}".strip(" ·"),
        ]
        for idx in range(3):
            px0 = 1.32 + idx * 3.68
            draw = draw_soft_card(canvas, px0, 5.12, 3.34, 1.16, fill=tok["white"], border=tok["rule"], border_pt=0.8, radius_in=0.06, shadow=True)
            draw.rectangle([_px(px0), _px(5.12), _px(px0 + 0.08), _px(6.28)], fill=_rgba(tok["navy"]))
            draw_micro_dots(draw, px0 + 3.18, 6.12, dark=tok["navy"])
    if show_l3:
        draw_text(draw, 1.80, 2.04, 9.73, 0.85, c_title or "恳请各位老师批评指正！", pt=34.0, bold=True, serif=True, color=tok["white"], align="center", valign="middle")
        draw_text(draw, 2.20, 3.32, 8.93, 0.56, c_sub or "THANK YOU FOR YOUR ATTENTION & GUIDANCE", pt=12.5, color=tok["ice_light"], align="center", valign="middle")
        pills = [
            ("汇报人", author or "XX"),
            ("指导教师", advisor or "XX 教授"),
            ("单位与日期", f"{affiliation or '星枢药学研究院'} · {date_str}".strip(" ·")),
        ]
        for idx, (k_lbl, v_lbl) in enumerate(pills):
            px0 = 1.32 + idx * 3.68
            draw_text(draw, px0 + 0.26, 5.28, 2.86, 0.28, k_lbl, pt=9.5, bold=True, color=tok["steel"])
            draw_text(draw, px0 + 0.26, 5.62, 2.86, 0.44, v_lbl, pt=11.5, bold=True, serif=True, color=tok["ink"])

    return _save_2x(canvas, output_png)


# ---------------------------------------------------------------------------
# All 13 `fg_*` Series C Content Layouts (2x Supersampled)
# ---------------------------------------------------------------------------

def _build_series_c_content_canvas(
    spec: SlideSpec,
    deck: DeckSpec,
    layers: Sequence[str] = ("L1", "L2", "L3"),
) -> Optional[Image.Image]:
    pal = get_palette(deck.meta.palette_id)
    tok = series_c_tokens(pal)
    show_l1, show_l2, show_l3 = "L1" in layers, "L2" in layers, "L3" in layers
    dd = dd_dict(spec)
    lid = spec.layout_id
    assets = list(spec.figure_spec.assets) if spec.figure_spec else []
    insights = ins_items(spec, 4)
    kpis = kpi_items(spec, 4)

    canvas = Image.new("RGBA", (W_SS, H_SS), _rgba(tok["white"]))
    draw = _draw_top_chrome(canvas, spec, deck, tok, show_l2=show_l2, show_l3=show_l3)

    # 1) fg_spine_research_roadmap (#04 Research Background + OriginPro + ChemDraw)
    if lid == LayoutId.fg_spine_research_roadmap:
        if len(assets) >= 2:
            draw = _draw_engine_frame(canvas, 0.56, 1.24, 4.84, 3.04, assets[0].png_path, assets[0].label or "OriginPro 流行病学与靶点关联图", tok, show_l1=show_l1, show_l2=show_l2, show_l3=show_l3)
            draw = _draw_engine_frame(canvas, 0.56, 4.44, 4.84, 2.48, assets[1].png_path, assets[1].label or "ChemDraw ACS-1996 分子结构", tok, show_l1=show_l1, show_l2=show_l2, show_l3=show_l3)
        elif len(assets) == 1:
            draw = _draw_engine_frame(canvas, 0.56, 1.24, 4.84, 5.68, assets[0].png_path, assets[0].label or "定量文献综述与分子基线图", tok, show_l1=show_l1, show_l2=show_l2, show_l3=show_l3)
        else:
            if show_l2:
                draw = draw_soft_card(canvas, 0.56, 1.24, 4.84, 5.68, fill=tok["mist"], border=tok["rule"], radius_in=0.06)
                draw_lucide_icon(draw, 2.98, 3.60, "bar", r_in=0.65, color=tok["steel"])
        rows = insights[:3]
        for idx, (hd, bd, _) in enumerate(rows):
            ry = 1.24 + idx * 1.94
            if show_l2:
                draw = draw_soft_card(canvas, 5.72, ry, 7.06, 1.72, fill=tok["mist"], border=None, radius_in=0.05)
                draw.rectangle([_px(5.72), _px(ry), _px(5.80), _px(ry + 1.72)], fill=_rgba(tok["navy"]))
                draw_micro_dots(draw, 12.60, ry + 1.56, dark=tok["navy"])
            if show_l3:
                draw_text(draw, 6.00, ry + 0.16, 0.56, 0.42, f"0{idx + 1}", pt=19.0, bold=True, color=tok["navy"])
                draw_text(draw, 6.62, ry + 0.18, 5.90, 0.36, hd[:22], pt=14.0, bold=True, serif=True, color=tok["navy"])
                draw_text(draw, 6.62, ry + 0.60, 5.90, 0.98, _clean_prose(bd)[:96], pt=12.4, color=tok["body"], line_spacing=1.38)

    # 2) fg_academic_venn_wings (#05 Venn + Left & Right Wings)
    elif lid == LayoutId.fg_academic_venn_wings:
        raw_l = list(dd.get("left_points") or dd.get("left_rows") or ["靶点选择性窗口重构", "共晶结构口袋耦合", "口服代谢稳定性优化"])[:3]
        raw_r = list(dd.get("right_points") or dd.get("right_rows") or ["微摩尔级到纳摩尔级跃迁", "细胞内表观组学响应", "在体肿瘤模型滞留验证"])[:3]
        left_rows = [_extract_row_text(x) for x in raw_l]
        right_rows = [_extract_row_text(x) for x in raw_r]
        left_t = str(dd.get("left_title") or "理性分子设计").replace("\n", "")
        right_t = str(dd.get("right_title") or "体内外活性验证").replace("\n", "")
        vl = str(dd.get("venn_left") or "药物化学\n结构改造")
        vr = str(dd.get("venn_right") or "表观药理\n机制解析")
        cx1, cy1, r1 = 5.32, 3.86, 1.46
        cx2, cy2, r2 = 7.98, 3.86, 1.46
        if show_l2:
            draw = draw_soft_card(canvas, 0.48, 1.24, 3.22, 5.66, fill=tok["mist"], border=None, radius_in=0.06)
            draw = draw_soft_card(canvas, 9.63, 1.24, 3.22, 5.66, fill=tok["mist"], border=None, radius_in=0.06)
            draw_micro_dots(draw, 3.54, 6.72, dark=tok["navy"])
            draw_micro_dots(draw, 12.68, 6.72, dark=tok["navy"])
            v_layer = Image.new("RGBA", (W_SS, H_SS), (0, 0, 0, 0))
            vd = ImageDraw.Draw(v_layer)
            vd.ellipse([_px(cx1 - r1), _px(cy1 - r1), _px(cx1 + r1), _px(cy1 + r1)], fill=_rgba(tok["navy"], 212), outline=_rgba(tok["white"], 240), width=4)
            vd.ellipse([_px(cx2 - r2), _px(cy2 - r2), _px(cx2 + r2), _px(cy2 + r2)], fill=_rgba(tok["steel"], 198), outline=_rgba(tok["white"], 240), width=4)
            canvas.alpha_composite(v_layer)
            draw = ImageDraw.Draw(canvas)
            draw_dashed_line(draw, 3.70, 2.86, 4.18, 2.86, color=tok["steel"])
            draw_dashed_line(draw, 3.70, 4.86, 4.18, 4.86, color=tok["steel"])
            draw_dashed_line(draw, 9.12, 2.86, 9.63, 2.86, color=tok["steel"])
            draw_dashed_line(draw, 9.12, 4.86, 9.63, 4.86, color=tok["steel"])
        if show_l3:
            draw_text(draw, 0.72, 1.48, 2.74, 0.36, left_t, pt=13.5, bold=True, serif=True, color=tok["navy"])
            draw_text(draw, 9.87, 1.48, 2.74, 0.36, right_t, pt=13.5, bold=True, serif=True, color=tok["navy"], align="right")
            for idx in range(3):
                ry = 2.10 + idx * 1.48
                draw_text(draw, 0.72, ry, 2.74, 0.28, f"0{idx + 1}", pt=12.0, bold=True, color=tok["steel"])
                draw_text(draw, 0.72, ry + 0.30, 2.74, 0.98, str(left_rows[idx])[:48], pt=12.0, color=tok["body"], line_spacing=1.36)
                draw_text(draw, 9.87, ry, 2.74, 0.28, f"0{idx + 1}", pt=12.0, bold=True, color=tok["steel"], align="right")
                draw_text(draw, 9.87, ry + 0.30, 2.74, 0.98, str(right_rows[idx])[:48], pt=12.0, color=tok["body"], align="right", line_spacing=1.36)
            draw_text(draw, 4.12, 3.42, 1.72, 0.88, vl, pt=12.5, bold=True, serif=True, color=tok["white"], align="center", valign="middle", line_spacing=1.25)
            draw_text(draw, 6.08, 3.52, 1.14, 0.72, "协同\n交集", pt=10.5, bold=True, color=tok["white"], align="center", valign="middle", line_spacing=1.18)
            draw_text(draw, 7.46, 3.42, 1.72, 0.88, vr, pt=12.5, bold=True, serif=True, color=tok["white"], align="center", valign="middle", line_spacing=1.25)

    # 3) fg_radial_6method_hub (#06 Symmetrical 6-Node Radial Study Methods)
    elif lid == LayoutId.fg_radial_6method_hub:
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
        ring_r = 2.02
        hub_r = 0.74
        icons = ["layers", "molecule", "flask", "target", "bar", "spark"]
        angles = [-142, -180, 142, -38, 0, 38]
        card_pos = [(0.54, 1.48), (0.54, 3.30), (0.54, 5.12), (9.16, 1.48), (9.16, 3.30), (9.16, 5.12)]
        cw, ch = 3.63, 1.50
        if show_l2:
            draw.ellipse([_px(cx - ring_r), _px(cy - ring_r), _px(cx + ring_r), _px(cy + ring_r)], outline=_rgba(tok["rule"]), width=4)
            draw.ellipse([_px(cx - hub_r), _px(cy - hub_r), _px(cx + hub_r), _px(cy + hub_r)], fill=_rgba(tok["navy"]))
            draw.ellipse([_px(cx - hub_r * 0.85), _px(cy - hub_r * 0.85), _px(cx + hub_r * 0.85), _px(cy + hub_r * 0.85)], outline=_rgba(tok["ice_mid"], 140), width=2)
        for i in range(6):
            hd, bd = methods[i] if isinstance(methods[i], (tuple, list)) else (str(methods[i]), "")
            ang = math.radians(angles[i])
            nx, ny = cx + ring_r * math.cos(ang), cy + ring_r * math.sin(ang)
            bx, by = card_pos[i]
            is_right = i >= 3
            if show_l2:
                anchor_x = bx if is_right else bx + cw
                draw_dashed_line(draw, nx, ny, anchor_x, by + ch * 0.5, color=tok["ice_mid"], width_pt=0.9)
                draw = draw_soft_card(canvas, bx, by, cw, ch, fill=tok["mist"], border=None, radius_in=0.05)
                draw_micro_dots(draw, bx + cw - 0.14, by + ch - 0.12, dark=tok["navy"])
                nr = 0.34
                draw.ellipse([_px(nx - nr), _px(ny - nr), _px(nx + nr), _px(ny + nr)], fill=_rgba(tok["white"]), outline=_rgba(tok["navy"]), width=4)
                draw_lucide_icon(draw, nx, ny, icons[i % 6], r_in=0.20, color=tok["navy"])
            if show_l3:
                draw_text(draw, bx + 0.22, by + 0.18, cw - 0.44, 0.34, str(hd)[:16], pt=12.0, bold=True, serif=True, color=tok["navy"])
                draw_text(draw, bx + 0.22, by + 0.56, cw - 0.44, ch - 0.72, str(bd)[:58], pt=9.5, color=tok["body"], line_spacing=1.42)
        if show_l3:
            draw_text(draw, cx - 0.68, cy - 0.36, 1.36, 0.72, hub_lbl, pt=13.5, bold=True, serif=True, color=tok["white"], align="center", valign="middle", line_spacing=1.2)

    # 4) fg_swimlane_6stage_exp (#08 6-Column Technical Roadmap Swimlane)
    elif lid == LayoutId.fg_swimlane_6stage_exp:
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
        n = 6
        col_w = 1.92
        gap = 0.13
        x_start = 0.58
        box_top = 1.84
        box_h = 4.44 if milestones else 4.98
        for i in range(n):
            lane = lanes[i]
            st_lbl = str(lane[0])[:12]
            steps = list(lane[1])[:4]
            deliv = str(lane[3])[:18] if len(lane) > 3 else ""
            cx = x_start + i * (col_w + gap)
            c1, c2, h_txt_col = ramp[i]
            if show_l2:
                draw_gradient_rect(canvas, cx, 1.24, col_w, 0.48, c1, c2, horizontal=True, radius_in=0.04)
                draw = ImageDraw.Draw(canvas)
                draw_dashed_rect(draw, cx, box_top, col_w, box_h, fill=tok["white"], color="#8FA6C3", width_pt=0.9)
                if not deliv:
                    draw_micro_dots(draw, cx + col_w - 0.10, box_top + box_h - 0.12, dark=tok["navy"])
                if i < n - 1:
                    draw_tiny_tri_right(draw, cx + col_w + gap * 0.5, box_top + box_h * 0.5, color=tok["navy"])
            n_st = max(1, len(steps))
            deliv_y = box_top + box_h - 0.48
            avail_h = ((deliv_y - 0.12) if deliv else (box_top + box_h - 0.16)) - 2.00
            gap_y = 0.11 if n_st <= 3 else 0.08
            card_h = min(1.38, max(0.74, (avail_h - (n_st - 1) * gap_y) / n_st))
            step_gap = card_h + gap_y
            if show_l3:
                draw_text(draw, cx + 0.06, 1.24, col_w - 0.12, 0.48, st_lbl, pt=10.6, bold=True, serif=True, color=h_txt_col, align="center", valign="middle")
            for si, st_txt in enumerate(steps):
                sy = 2.00 + si * step_gap
                if show_l2:
                    draw_soft_card(canvas, cx + 0.12, sy, col_w - 0.24, card_h, fill=tok["mist"], border=None, radius_in=0.04)
                    draw = ImageDraw.Draw(canvas)
                if show_l3:
                    draw_text(draw, cx + 0.20, sy + 0.07, col_w - 0.40, 0.20, f"STEP {i+1}.{si+1}", pt=8.2, bold=True, color=tok["steel"])
                    draw_text(draw, cx + 0.20, sy + 0.28, col_w - 0.40, max(0.36, card_h - 0.34), str(st_txt)[:34], pt=8.9, color=tok["ink"], line_spacing=1.24)
            if deliv:
                if show_l2:
                    draw_soft_card(canvas, cx + 0.12, deliv_y, col_w - 0.24, 0.36, fill=tok["ice_light"], border=tok["rule"], border_pt=0.6, radius_in=0.04)
                    draw = ImageDraw.Draw(canvas)
                if show_l3:
                    draw_text(draw, cx + 0.16, deliv_y + 0.02, col_w - 0.32, 0.32, deliv, pt=8.2, bold=True, color=tok["navy"], align="center", valign="middle")
        if milestones:
            pw = (12.17 - 0.18 * (len(milestones) - 1)) / len(milestones)
            for mi, m_item in enumerate(milestones):
                mk, mv = (str(m_item[0]), str(m_item[1])) if isinstance(m_item, (list, tuple)) and len(m_item) >= 2 else (f"里程碑 {mi + 1}", str(m_item))
                mx = 0.58 + mi * (pw + 0.18)
                if show_l2:
                    draw_soft_card(canvas, mx, 6.42, pw, 0.42, fill=tok["ice_light"], border=tok["rule"], border_pt=0.7, radius_in=0.04)
                    draw = ImageDraw.Draw(canvas)
                    draw.rectangle([_px(mx), _px(6.42), _px(mx + 0.07), _px(6.84)], fill=_rgba(tok["navy"]))
                if show_l3:
                    draw_text(draw, mx + 0.16, 6.43, pw - 0.26, 0.40, f"{mk}：{mv}"[:36], pt=9.2, bold=True, color=tok["navy_deep"], align="left", valign="middle")

    # 5) fg_dual_branch_tree (#09 Top Banner + 4 Dual-Branch Cards)
    elif lid == LayoutId.fg_dual_branch_tree:
        branches = list(dd.get("branches") or [
            {"root": "结构设计及合成轴", "subs": [("骨架跃迁设计", "精准修饰末端氟取代提升细胞穿透力"), ("衍生物高通量合成", "完成 18 个全新分子的纯化与结构鉴定")], "summary": "形成结构多样性先导库"},
            {"root": "体外药效与成药性轴", "subs": [("亚型选择性验证", "酶学筛选锁定亚纳摩尔高选择性探针"), ("血浆稳定性评估", "口服吸收与肝微粒体半衰期达标评估")], "summary": "确立候选化合物临床前潜力"},
        ])[:2]
        top_banner = str(dd.get("tree_banner") or spec.takeaway or "研究内容一：以构效关系解析与分子精准合成为基础的先导物发现")
        if show_l2:
            draw_gradient_rect(canvas, 0.56, 1.22, 12.21, 0.66, tok["navy"], tok["navy_deep"], horizontal=True, radius_in=0.05)
            draw = ImageDraw.Draw(canvas)
            draw.line([_px(6.667), _px(1.88), _px(6.667), _px(2.14)], fill=_rgba(tok["navy"]), width=4)
            draw.line([_px(3.55), _px(2.14), _px(9.78), _px(2.14)], fill=_rgba(tok["navy"]), width=4)
            draw.line([_px(3.55), _px(2.14), _px(3.55), _px(2.34)], fill=_rgba(tok["navy"]), width=4)
            draw.line([_px(9.78), _px(2.14), _px(9.78), _px(2.34)], fill=_rgba(tok["navy"]), width=4)
        if show_l3:
            draw_text(draw, 0.78, 1.24, 11.77, 0.62, top_banner[:66], pt=12.5, bold=True, serif=True, color=tok["white"], align="center", valign="middle")

        for b_i, br in enumerate(branches):
            bx = 0.56 if b_i == 0 else 6.80
            bw = 5.97
            if show_l2:
                draw = draw_soft_card(canvas, bx, 2.34, bw, 0.52, fill=tok["ice_light"], border=None, radius_in=0.05)
                draw.line([_px(bx + bw * 0.5), _px(2.86), _px(bx + bw * 0.5), _px(3.04)], fill=_rgba(tok["steel"]), width=3)
                draw.line([_px(bx + 1.44), _px(3.04), _px(bx + bw - 1.44), _px(3.04)], fill=_rgba(tok["steel"]), width=3)
            if show_l3:
                draw_text(draw, bx + 0.16, 2.34, bw - 0.32, 0.52, str(br.get("root", ""))[:26], pt=12.0, bold=True, serif=True, color=tok["navy"], align="center", valign="middle")
            subs = list(br.get("cols") or br.get("subs") or [])[:2]
            for s_i, (sh, sb) in enumerate(subs):
                sx = bx + s_i * 3.06
                sb_txt = "\n".join(f"• {x}" for x in sb) if isinstance(sb, (list, tuple)) else _clean_prose(str(sb))
                if show_l2:
                    draw = draw_soft_card(canvas, sx, 3.16, 2.91, 2.48, fill=tok["mist"], border=tok["rule"], border_pt=0.7, radius_in=0.05)
                    draw.rectangle([_px(sx), _px(3.16), _px(sx + 2.91), _px(3.22)], fill=_rgba(tok["navy"]))
                    draw_micro_dots(draw, sx + 2.75, 5.50, dark=tok["navy"])
                if show_l3:
                    draw_text(draw, sx + 0.18, 3.34, 2.55, 0.38, str(sh)[:16], pt=13.2, bold=True, serif=True, color=tok["navy"])
                    draw_text(draw, sx + 0.18, 3.80, 2.55, 1.56, sb_txt[:80], pt=11.8, color=tok["body"], line_spacing=1.38)
            if show_l2:
                draw = draw_soft_card(canvas, bx, 5.84, bw, 0.96, fill=tok["white"], border=tok["steel"], border_pt=0.9, radius_in=0.05)
            if show_l3:
                draw_text(draw, bx + 0.24, 5.96, bw - 0.48, 0.72, f"阶段里程碑：{str(br.get('summary', ''))[:52]}", pt=12.2, bold=True, color=tok["navy"], align="center", valign="middle")

    # 6) fg_semicircle_3sector (#10 ChemDraw + 3D PBR + Right 3-Sector Research Content)
    elif lid == LayoutId.fg_semicircle_3sector:
        # Left scientific visuals: ChemDraw 2D + Studio PBR 3D stacked (or asset[0] tall)
        if len(assets) >= 2:
            draw = _draw_engine_frame(canvas, 0.56, 1.24, 4.92, 2.68, assets[0].png_path, assets[0].label or "ChemDraw ACS-1996 2D 分子结构", tok, show_l1=show_l1, show_l2=show_l2, show_l3=show_l3)
            draw = _draw_engine_frame(canvas, 0.56, 4.08, 4.92, 2.86, assets[1].png_path, assets[1].label or "Studio PBR 3D 构象视角", tok, show_l1=show_l1, show_l2=show_l2, show_l3=show_l3)
        elif len(assets) == 1:
            draw = _draw_engine_frame(canvas, 0.56, 1.24, 4.92, 5.70, assets[0].png_path, assets[0].label or "ChemDraw / 3D 分子结构图", tok, show_l1=show_l1, show_l2=show_l2, show_l3=show_l3)
        else:
            if show_l2:
                draw = draw_soft_card(canvas, 0.56, 1.24, 4.92, 5.70, fill=tok["mist"], border=tok["rule"], radius_in=0.06)
                draw_lucide_icon(draw, 3.02, 3.80, "molecule", r_in=0.72, color=tok["steel"])

        # Right column: 3 crisp Mist cards + 1/2/3 navy disc badges (clean non-overlapping horizontal flow)
        for idx, (hd, bd, _) in enumerate(insights[:3]):
            ry = 1.24 + idx * 1.94
            if show_l2:
                draw = draw_soft_card(canvas, 5.82, ry, 6.96, 1.74, fill=tok["mist"], border=None, radius_in=0.05)
                cx_d, cy_d, r_d = _px(6.48), _px(ry + 0.87), _px(0.32)
                draw.ellipse([cx_d - r_d, cy_d - r_d, cx_d + r_d, cy_d + r_d], fill=_rgba(tok["navy"] if idx != 1 else tok["steel"]))
                draw_micro_dots(draw, 12.60, ry + 1.58, dark=tok["navy"])
            if show_l3:
                draw_text(draw, 6.16, ry + 0.55, 0.64, 0.64, f"0{idx + 1}", pt=13.0, bold=True, color=tok["white"], align="center", valign="middle")
                draw_text(draw, 7.06, ry + 0.20, 5.45, 0.36, hd[:20], pt=13.8, bold=True, serif=True, color=tok["navy"])
                draw_text(draw, 7.06, ry + 0.62, 5.45, 0.96, _clean_prose(bd)[:92], pt=12.2, color=tok["body"], line_spacing=1.38)

    # 7) fg_spine_multi_panel_data (#12 ChemDraw + PBR 3D + OriginPro Multi-Panel Results)
    elif lid == LayoutId.fg_spine_multi_panel_data:
        a2d, a3d, aplt = _bucket_multi_panel_assets(assets)
        if a2d and a3d and aplt:
            draw = _draw_engine_frame(canvas, 0.56, 1.22, 5.82, 2.52, a2d.png_path, a2d.label or "ChemDraw ACS-1996 化学结构式", tok, show_l1=show_l1, show_l2=show_l2, show_l3=show_l3)
            draw = _draw_engine_frame(canvas, 0.56, 3.88, 5.82, 3.04, a3d.png_path, a3d.label or "Studio PBR 3D 最优能量构象", tok, show_l1=show_l1, show_l2=show_l2, show_l3=show_l3)
            draw = _draw_engine_frame(canvas, 6.62, 1.22, 6.16, 4.02, aplt.png_path, aplt.label or "OriginPro 600 DPI 酶学选择性直方图", tok, show_l1=show_l1, show_l2=show_l2, show_l3=show_l3)
        elif aplt or a2d:
            first_a = a2d or aplt
            second_a = aplt if a2d else a3d
            draw = _draw_engine_frame(canvas, 0.56, 1.22, 5.82, 5.70, first_a.png_path if first_a else None, (first_a.label if first_a else None) or "分子结构与构象图", tok, show_l1=show_l1, show_l2=show_l2, show_l3=show_l3)
            draw = _draw_engine_frame(canvas, 6.62, 1.22, 6.16, 4.02, second_a.png_path if second_a else None, (second_a.label if second_a else None) or "OriginPro 定量柱状图", tok, show_l1=show_l1, show_l2=show_l2, show_l3=show_l3)
        elif show_l2:
            draw = draw_soft_card(canvas, 6.62, 1.22, 6.16, 4.02, fill=tok["mist"], border=tok["rule"], radius_in=0.05)

        if show_l2:
            draw = draw_soft_card(canvas, 6.62, 5.38, 6.16, 1.54, fill=tok["mist"], border=None, radius_in=0.05)
            draw.rectangle([_px(6.62), _px(5.38), _px(6.70), _px(6.92)], fill=_rgba(tok["navy"]))
            draw_micro_dots(draw, 12.60, 6.76, dark=tok["navy"])
        if show_l3:
            k0_v, k0_l = kpis[0] if kpis else ("18.4 nM", "HDAC3 IC50")
            k1_v, k1_l = kpis[1] if len(kpis) > 1 else ("42.8 ×", "选择性提升")
            raw_sum = _clean_prose(insights[0][1]) if insights else "结构修饰后分子在酶学和细胞层面均展现显著选择性优势。"
            sum_parts = [p.strip() for p in raw_sum.split("；") if p.strip()]
            sum_txt = "；".join(sum_parts[:2]) if len("；".join(sum_parts[:2])) <= 96 else raw_sum[:96]
            draw_text(draw, 6.90, 5.50, 5.65, 0.36, f"核心量化发现：{k0_l} ({k0_v})  ·  {k1_l} ({k1_v})", pt=13.0, bold=True, serif=True, color=tok["navy"])
            draw_text(draw, 6.90, 5.90, 5.65, 0.92, sum_txt, pt=11.8, color=tok["body"], line_spacing=1.38)

    # 8) fg_dual_result_compare (#13 Large OriginPro Plot + 3 Right Evidence Cards)
    elif lid == LayoutId.fg_dual_result_compare:
        if assets:
            draw = _draw_engine_frame(canvas, 0.56, 1.24, 6.64, 5.66, assets[0].png_path, assets[0].label or "OriginPro 600 DPI 蛋白质组学火山图", tok, show_l1=show_l1, show_l2=show_l2, show_l3=show_l3)
        elif show_l2:
            draw = draw_soft_card(canvas, 0.56, 1.24, 6.64, 5.66, fill=tok["mist"], border=tok["rule"], radius_in=0.06)
            draw_lucide_icon(draw, 3.88, 3.80, "bar", r_in=0.72, color=tok["steel"])

        for idx, (hd, bd, _) in enumerate(insights[:3]):
            ry = 1.24 + idx * 1.94
            if show_l2:
                draw = draw_soft_card(canvas, 7.48, ry, 5.30, 1.74, fill=tok["mist"], border=None, radius_in=0.05)
                draw.rectangle([_px(7.48), _px(ry), _px(7.56), _px(ry + 1.74)], fill=_rgba(tok["navy"] if idx == 0 else tok["steel"]))
                draw_micro_dots(draw, 12.60, ry + 1.58, dark=tok["navy"])
            if show_l3:
                draw_text(draw, 7.76, ry + 0.18, 4.82, 0.36, f"0{idx + 1} · {hd[:18]}", pt=13.8, bold=True, serif=True, color=tok["navy"])
                draw_text(draw, 7.76, ry + 0.60, 4.82, 0.98, bd[:82], pt=12.2, color=tok["body"], line_spacing=1.38)

    # 9) fg_mechanism_4step_strip (#14 4-Step Flow Top + OriginPro Paired Gain Bottom-Left + 4 Cards Bottom-Right)
    elif lid == LayoutId.fg_mechanism_4step_strip:
        chain = list(dd.get("chain") or ["受体招募", "构象锁定", "乙酰化激活", "增殖阻滞"])[:4]
        cw = 2.84
        gap = 0.28
        for idx, st in enumerate(chain):
            cx = 0.56 + idx * (cw + gap)
            c1, c2 = (tok["navy"], tok["navy_deep"]) if idx == 3 else (tok["mist"], tok["mist_alt"])
            if show_l2:
                draw_gradient_rect(canvas, cx, 1.22, cw, 0.64, c1, c2, horizontal=True, radius_in=0.05)
                draw = ImageDraw.Draw(canvas)
                if idx < 3:
                    draw_tiny_tri_right(draw, cx + cw + gap * 0.5, 1.54, color=tok["navy"])
            if show_l3:
                draw_text(draw, cx + 0.10, 1.24, cw - 0.20, 0.60, f"STEP 0{idx + 1} · {str(st)[:10]}", pt=10.5, bold=True, serif=True, color=tok["white"] if idx == 3 else tok["navy"], align="center", valign="middle")

        if assets:
            draw = _draw_engine_frame(canvas, 0.56, 2.04, 6.24, 4.88, assets[0].png_path, assets[0].label or "OriginPro 600 DPI 体内外配对增益对照图", tok, show_l1=show_l1, show_l2=show_l2, show_l3=show_l3)
        elif show_l2:
            draw = draw_soft_card(canvas, 0.56, 2.04, 6.24, 4.88, fill=tok["mist"], border=tok["rule"], radius_in=0.05)

        for idx, (hd, bd, _) in enumerate(insights[:4]):
            ry = 2.04 + idx * 1.24
            if show_l2:
                draw = draw_soft_card(canvas, 7.04, ry, 5.74, 1.12, fill=tok["mist"], border=None, radius_in=0.05)
                draw_micro_dots(draw, 12.60, ry + 0.98, dark=tok["navy"])
            if show_l3:
                draw_text(draw, 7.26, ry + 0.12, 5.30, 0.32, f"0{idx + 1} · {hd[:18]}", pt=12.5, bold=True, serif=True, color=tok["navy"])
                draw_text(draw, 7.26, ry + 0.46, 5.30, 0.58, bd[:64], pt=11.0, color=tok["body"], line_spacing=1.30)

    # 10) fg_spine_three_line_table (#15 Academic 3-Line Table + Right Methodology Notes)
    elif lid == LayoutId.fg_spine_three_line_table:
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
        hdr_h = 0.62
        tbl_h = hdr_h + n_rows * row_h
        col_w = tw / max(1, n_cols)
        best_set = detect_best_cell_indices(td.headers, td.rows, td.best_mode) if td.highlight_best else set()

        if show_l2:
            draw.rectangle([_px(tx), _px(ty), _px(tx + tw), _px(ty + hdr_h)], fill=_rgba(tok["mist"]))
            draw.line([_px(tx), _px(ty), _px(tx + tw), _px(ty)], fill=_rgba(tok["navy"]), width=6)
            draw.line([_px(tx), _px(ty + hdr_h), _px(tx + tw), _px(ty + hdr_h)], fill=_rgba(tok["navy"]), width=3)
            draw.line([_px(tx), _px(ty + tbl_h), _px(tx + tw), _px(ty + tbl_h)], fill=_rgba(tok["navy"]), width=6)
            for r_i in range(n_rows):
                if r_i % 2 == 1:
                    ry0 = ty + hdr_h + r_i * row_h
                    draw.rectangle([_px(tx), _px(ry0 + 0.02), _px(tx + tw), _px(ry0 + row_h - 0.02)], fill=_rgba("#F9FBFD"))
        if show_l3:
            for c_i, htxt in enumerate(td.headers):
                draw_text(draw, tx + c_i * col_w + 0.14, ty + 0.06, col_w - 0.28, hdr_h - 0.12, str(htxt), pt=12.4, bold=True, serif=True, color=tok["navy"], align="left" if c_i == 0 else "center", valign="middle")
            for r_i, row in enumerate(td.rows):
                ry0 = ty + hdr_h + r_i * row_h
                for c_i in range(n_cols):
                    val = str(row[c_i] if c_i < len(row) else "")
                    is_b = (r_i, c_i) in best_set
                    draw_text(draw, tx + c_i * col_w + 0.14, ry0 + 0.04, col_w - 0.28, row_h - 0.08, val, pt=11.8, bold=is_b, color=tok["navy"] if is_b else tok["ink"], align="left" if c_i == 0 else "center", valign="middle")
            if td.caption:
                draw_text(draw, tx, ty + tbl_h + 0.14, tw, 0.34, td.caption, pt=10.8, color=tok["muted"])

        # Bottom 3 summary insight mist cards
        for idx, (hd, bd, _) in enumerate(insights[:3]):
            bx = 0.56 + idx * 4.16
            by = 5.18
            if show_l2:
                draw = draw_soft_card(canvas, bx, by, 3.88, 1.66, fill=tok["mist"], border=None, radius_in=0.05)
                draw_micro_dots(draw, bx + 3.72, by + 1.50, dark=tok["navy"])
            if show_l3:
                draw_text(draw, bx + 0.20, by + 0.16, 3.48, 0.34, f"0{idx + 1} · {hd[:14]}", pt=12.8, bold=True, serif=True, color=tok["navy"])
                draw_text(draw, bx + 0.20, by + 0.54, 3.48, 0.98, bd[:66], pt=11.6, color=tok["body"], line_spacing=1.34)

    # 11) fg_quadrant_cross_4box (#17 2x2 Key Technical Problems Quadrant Matrix)
    elif lid == LayoutId.fg_quadrant_cross_4box:
        q_pos = [(0.56, 1.28), (6.88, 1.28), (0.56, 4.18), (6.88, 4.18)]
        cw, ch = 5.89, 2.66
        if show_l2:
            draw_dashed_line(draw, 6.667, 1.28, 6.667, 6.84, color=tok["ice_mid"], width_pt=1.0)
            draw_dashed_line(draw, 0.56, 4.06, 12.77, 4.06, color=tok["ice_mid"], width_pt=1.0)
        for idx, ((qx, qy), (hd, bd, _)) in enumerate(zip(q_pos, insights[:4])):
            if show_l2:
                draw = draw_soft_card(canvas, qx, qy, cw, ch, fill=tok["mist"], border=None, radius_in=0.06)
                draw.rectangle([_px(qx), _px(qy), _px(qx + cw), _px(qy + 0.08)], fill=_rgba(tok["navy"] if idx in (0, 3) else tok["steel"]))
                draw_micro_dots(draw, qx + cw - 0.16, qy + ch - 0.14, dark=tok["navy"])
            if show_l3:
                draw_text(draw, qx + 0.26, qy + 0.26, 0.72, 0.48, f"Q{idx + 1}", pt=18.0, bold=True, color=tok["navy"])
                draw_text(draw, qx + 1.02, qy + 0.28, cw - 1.32, 0.40, hd[:20], pt=14.2, bold=True, serif=True, color=tok["navy"])
                draw_text(draw, qx + 0.26, qy + 0.86, cw - 0.52, 1.60, bd[:96], pt=12.4, color=tok["body"], line_spacing=1.40)

    # 12) fg_z_zigzag_route (#18 Expected Outcomes Top Strip + 3 Future Outlook Columns)
    elif lid == LayoutId.fg_z_zigzag_route:
        top_items = insights[:3]
        for idx, (hd, bd, _) in enumerate(top_items):
            bx = 0.56 + idx * 4.16
            if show_l2:
                draw = draw_soft_card(canvas, bx, 1.26, 3.88, 2.52, fill=tok["mist"], border=None, radius_in=0.06)
                draw.rectangle([_px(bx), _px(1.26), _px(bx + 3.88), _px(1.34)], fill=_rgba(tok["navy"] if idx % 2 == 0 else tok["steel"]))
                draw_micro_dots(draw, bx + 3.72, 3.64, dark=tok["navy"])
            if show_l3:
                draw_text(draw, bx + 0.22, 1.46, 3.44, 0.38, f"预期成果 0{idx + 1} · {hd[:12]}", pt=13.2, bold=True, serif=True, color=tok["navy"])
                draw_text(draw, bx + 0.22, 1.94, 3.44, 1.60, bd[:80], pt=12.0, color=tok["body"], line_spacing=1.38)

        if show_l2:
            draw_dashed_line(draw, 0.56, 4.04, 12.77, 4.04, color=tok["rule"], width_pt=0.9)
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
            if show_l2:
                draw_gradient_rect(canvas, bx, 4.26, 3.88, 0.52, tok["navy"], tok["navy_mid"], horizontal=True, radius_in=0.04)
                draw = ImageDraw.Draw(canvas)
                draw = draw_soft_card(canvas, bx, 4.86, 3.88, 1.98, fill=tok["white"], border=tok["rule"], border_pt=0.8, radius_in=0.05)
                draw_micro_dots(draw, bx + 3.72, 6.70, dark=tok["navy"])
            if show_l3:
                draw_text(draw, bx + 0.16, 4.26, 3.56, 0.52, str(oh)[:18], pt=13.2, bold=True, serif=True, color=tok["white"], align="center", valign="middle")
                draw_text(draw, bx + 0.22, 5.04, 3.44, 1.62, str(ob)[:72], pt=12.2, color=tok["body"], line_spacing=1.40)

    # 13) fg_spine_synthesis_card (#19 Research Features & Innovations 3-Row Left Pill + Right Academic Card)
    elif lid == LayoutId.fg_spine_synthesis_card:
        rows = insights[:3]
        for idx, (hd, bd, hl) in enumerate(rows):
            ry = 1.32 + idx * 1.92
            c1, c2 = (tok["navy"], tok["navy_deep"]) if idx == 0 else ((tok["navy_mid"], tok["navy"]) if idx == 1 else (tok["steel"], tok["navy_mid"]))
            if show_l2:
                draw_gradient_rect(canvas, 0.56, ry, 3.12, 1.66, c1, c2, horizontal=True, radius_in=0.06)
                draw = draw_soft_card(canvas, 3.92, ry, 8.85, 1.66, fill=tok["mist"], border=None, radius_in=0.06)
                draw_micro_dots(draw, 12.60, ry + 1.50, dark=tok["navy"])
            if show_l3:
                draw_text(draw, 0.72, ry + 0.26, 2.80, 0.40, f"INNOVATION 0{idx + 1}", pt=9.5, bold=True, color=tok["ice_light"], align="center")
                draw_text(draw, 0.72, ry + 0.70, 2.80, 0.68, hd[:14], pt=13.5, bold=True, serif=True, color=tok["white"], align="center", valign="middle")
                tag_str = f"核心亮点：{_clean_prose(hl)}" if hl else "理论机制与化学空间创新"
                draw_text(draw, 4.22, ry + 0.20, 8.30, 0.36, tag_str[:38], pt=13.2, bold=True, serif=True, color=tok["navy"])
                draw_text(draw, 4.22, ry + 0.62, 8.30, 0.92, _clean_prose(bd)[:110], pt=12.4, color=tok["body"], line_spacing=1.40)
    else:
        return None

    return canvas


def render_series_c_content_preview(
    spec: SlideSpec,
    deck: DeckSpec,
    output_png: Path | str,
    layers: Sequence[str] = ("L1", "L2", "L3"),
) -> Optional[Path]:
    res = _build_series_c_content_canvas(spec, deck, layers=layers)
    if res is None:
        return None
    return _save_2x(res, output_png)


def composite_series_c_content_onto(
    target_canvas: Image.Image,
    spec: SlideSpec,
    deck: DeckSpec,
    layers: Sequence[str] = ("L1", "L2", "L3"),
) -> bool:
    res = _build_series_c_content_canvas(spec, deck, layers=layers)
    if res is None:
        return False
    out_rgba = res.resize((W_OUT, H_OUT), Image.Resampling.BICUBIC)
    if target_canvas.mode == "RGBA":
        target_canvas.paste(out_rgba, (0, 0), out_rgba)
    else:
        target_canvas.paste(out_rgba.convert("RGB"), (0, 0))
    return True
