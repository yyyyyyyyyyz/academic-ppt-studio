"""Shared 2x Supersampled (3840x2160 -> 1920x1080) Typography & Infographic Engine.

Provides studio-grade font weight resolution, CJK/Latin baseline alignment,
inline **bold** highlighting, hanging-indent bullet lists, auto-sized capsule
tag pills, multi-layer aurora/glass surfaces, isometric 3D First-Principles
cubes, mini sparklines/donuts, and crisp Lucide-style icons.
"""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
import math
import re
from pathlib import Path
from typing import Dict, Iterator, List, Optional, Sequence, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from ..figure_factory.palettes import hex_to_rgb
from .font_resolver import (
    font_has_char,
    is_single_weight_display_font,
    is_unified_cjk_latin_font,
    latin_optical_scale,
    optical_bold_stroke_px,
    resolve_pil_font_info,
)

DPI_SS = 288.0  # 13.333 x 7.5 in @ 288 px/in = 3840 x 2160 -> LANCZOS -> 1920 x 1080
W_SS, H_SS = 3840, 2160
W_OUT, H_OUT = 1920, 1080

_BOLD_SPAN_RE = re.compile(r"\*\*(.+?)\*\*")


@dataclass(frozen=True)
class TypoThemeFonts:
    ea: str = "Noto Sans SC"
    heading_ea: str = "Noto Sans SC"
    quote_ea: str = "Noto Sans SC"
    latin: str = "Inter"
    heading_latin: str = "Inter"
    quote_latin: str = "Inter"
    accent_latin: str = "Inter"
    mono: str = "IBM Plex Mono"


_ACTIVE_TYPO_FONTS: ContextVar[Optional[TypoThemeFonts]] = ContextVar("active_typo_fonts", default=None)


@contextmanager
def use_typo_fonts(fonts: Optional[Dict[str, str]]) -> Iterator[None]:
    """Bind active template-specific font roles for all typo_engine drawing calls."""
    if not fonts:
        yield
        return
    ea = fonts.get("ea", "Noto Sans SC")
    heading_ea = fonts.get("heading_ea") or ea
    quote_ea = fonts.get("quote_ea") or ea
    latin = fonts.get("latin", "Inter")
    heading_latin = fonts.get("heading_latin") or latin
    quote_latin = fonts.get("quote_latin") or heading_latin
    if "cormorant" in heading_latin.lower() and "italic" not in quote_latin.lower():
        quote_latin = f"{heading_latin} Italic"
    accent_latin = fonts.get("accent_latin") or heading_latin
    mono = fonts.get("mono") or "IBM Plex Mono"
    token = _ACTIVE_TYPO_FONTS.set(
        TypoThemeFonts(
            ea=ea,
            heading_ea=heading_ea,
            quote_ea=quote_ea,
            latin=latin,
            heading_latin=heading_latin,
            quote_latin=quote_latin,
            accent_latin=accent_latin,
            mono=mono,
        )
    )
    try:
        yield
    finally:
        _ACTIVE_TYPO_FONTS.reset(token)


def px(inches: float) -> int:
    return int(round(inches * DPI_SS))


def pt_px(pt: float) -> int:
    return max(12, int(round(pt * (DPI_SS / 72.0))))


def rgba(hex_s: str, alpha: int = 255) -> Tuple[int, int, int, int]:
    r, g, b = hex_to_rgb(hex_s)
    return (r, g, b, alpha)


def mix_rgb(h1: str, h2: str, t: float) -> Tuple[int, int, int]:
    r1, g1, b1 = hex_to_rgb(h1)
    r2, g2, b2 = hex_to_rgb(h2)
    t_c = max(0.0, min(1.0, float(t)))
    return (
        int(round(r1 + (r2 - r1) * t_c)),
        int(round(g1 + (g2 - g1) * t_c)),
        int(round(b1 + (b2 - b1) * t_c)),
    )


def _is_cjk_char(ch: str) -> bool:
    o = ord(ch)
    return (0x4E00 <= o <= 0x9FFF) or (0x3000 <= o <= 0x303F) or (0xFF00 <= o <= 0xFFEF)


def _resolve_role_fonts(role: str, serif: bool, mono_latin: bool, fallback_only: bool) -> Tuple[str, str]:
    eff_role = (role or "body").lower()
    if eff_role == "body":
        if mono_latin:
            eff_role = "mono"
        elif serif:
            eff_role = "heading"
    if fallback_only:
        ea_fb = "Noto Serif SC" if (serif or eff_role in ("heading", "display", "quote")) else "Noto Sans SC"
        lat_fb = "IBM Plex Mono" if eff_role == "mono" else "Inter"
        return ea_fb, lat_fb
    tf = _ACTIVE_TYPO_FONTS.get()
    if tf is None:
        ea = "Noto Serif SC" if (serif or eff_role in ("heading", "display", "quote")) else "Noto Sans SC"
        lat = "IBM Plex Mono" if (mono_latin or eff_role == "mono") else ("Source Serif 4" if serif else "Inter")
        return ea, lat
    if eff_role in ("display", "heading"):
        return tf.heading_ea, tf.heading_latin
    if eff_role == "quote":
        return tf.quote_ea, tf.quote_latin
    if eff_role == "accent":
        return tf.quote_ea, tf.accent_latin
    if eff_role == "mono":
        return tf.ea, tf.mono
    return tf.ea, tf.latin


def _get_font_with_path(
    pt: float,
    *,
    bold: bool = False,
    weight: Optional[int] = None,
    serif: bool = False,
    mono_latin: bool = False,
    role: str = "body",
    cjk: bool = True,
    fallback_only: bool = False,
    latin_override: Optional[str] = None,
) -> Tuple[ImageFont.FreeTypeFont, str]:
    ea, lat = _resolve_role_fonts(role, serif, mono_latin, fallback_only)
    eff_lat = latin_override or lat
    eff_pt = float(pt) * (latin_optical_scale(eff_lat) if not cjk else 1.0)
    eff_w = weight if weight is not None else (740 if bold else 400)
    fnt, meta = resolve_pil_font_info(
        pt_px(eff_pt),
        is_cjk=cjk,
        bold=bold or (eff_w >= 620),
        weight=eff_w,
        ea_font=ea,
        latin_font=eff_lat,
    )
    return fnt, str(meta.get("path", ""))


def _get_font(
    pt: float,
    *,
    bold: bool = False,
    weight: Optional[int] = None,
    serif: bool = False,
    mono_latin: bool = False,
    role: str = "body",
    cjk: bool = True,
) -> ImageFont.FreeTypeFont:
    fnt, _ = _get_font_with_path(
        pt,
        bold=bold,
        weight=weight,
        serif=serif,
        mono_latin=mono_latin,
        role=role,
        cjk=cjk,
    )
    return fnt


# ---------------------------------------------------------------------------
# Baseline-Aligned Rich Text, Micro-Bullets & Tag Pills
# ---------------------------------------------------------------------------

# Styled segment: (text, font, color_hex, is_bold, font_path)
_RichSeg = Tuple[str, ImageFont.FreeTypeFont, str, bool, str]


def _parse_rich_spans(text: str, base_bold: bool, base_color: str, bold_color: str) -> List[Tuple[str, bool, str]]:
    """Split text into `(chunk, is_bold, color_hex)` honoring `**...**` spans."""
    out: List[Tuple[str, bool, str]] = []
    pos = 0
    for m in _BOLD_SPAN_RE.finditer(text or ""):
        if m.start() > pos:
            out.append((text[pos : m.start()], base_bold, base_color))
        out.append((m.group(1), True, bold_color))
        pos = m.end()
    if pos < len(text or ""):
        out.append(((text or "")[pos:], base_bold, base_color))
    return out or [("", base_bold, base_color)]


_SCI_ATOM_RE = re.compile(
    r"(?:[A-Za-z]+-\d+[A-Za-z0-9αβγδ]*|p\s*[<≤>≥=]\s*0?\.\d+|[nN]\s*=\s*\d+|[+-]?\d+(?:\.\d+)?\s*(?:°C|°F|μm|um|nm|ms|MB/s|GB|KB|MB|wt%|%|mM|nM|uM|h|s|x|×)|\(/[^)\s]{1,10}\))"
)


def _tokenize_plain_segment(chunk: str, is_b: bool, col: str) -> List[Tuple[str, bool, str, bool]]:
    tokens: List[Tuple[str, bool, str, bool]] = []
    eng_buf = ""
    for ch in chunk:
        if ch.isascii() and not ch.isspace() and ch not in "/-–—·•":
            eng_buf += ch
        else:
            if eng_buf:
                tokens.append((eng_buf, is_b, col, False))
                eng_buf = ""
            tokens.append((ch, is_b, col, _is_cjk_char(ch)))
    if eng_buf:
        tokens.append((eng_buf, is_b, col, False))
    return tokens


def _segment_styled_tokens(
    line_text: str,
    pt: float,
    *,
    base_bold: bool,
    regular_weight: int,
    bold_weight: int,
    serif: bool,
    mono_latin: bool,
    base_color: str,
    bold_color: str,
) -> List[Tuple[str, bool, str, bool]]:
    """Tokenize a paragraph preserving **bold** state, atomic scientific units, and English words."""
    tokens: List[Tuple[str, bool, str, bool]] = []  # (tok, is_bold, col, is_cjk)
    spans = _parse_rich_spans(line_text, base_bold, base_color, bold_color)
    for chunk, is_b, col in spans:
        pos = 0
        for m in _SCI_ATOM_RE.finditer(chunk):
            if m.start() > pos:
                tokens.extend(_tokenize_plain_segment(chunk[pos : m.start()], is_b, col))
            atom = m.group(0)
            tokens.append((atom, is_b, col, any(_is_cjk_char(c) for c in atom)))
            pos = m.end()
        if pos < len(chunk):
            tokens.extend(_tokenize_plain_segment(chunk[pos:], is_b, col))
    return tokens


def _tok_font_info(
    pt: float,
    *,
    is_bold: bool,
    regular_weight: int,
    bold_weight: int,
    serif: bool,
    mono_latin: bool,
    role: str,
    is_cjk: bool,
    sample_text: str = "",
) -> Tuple[ImageFont.FreeTypeFont, str]:
    resolved_ea, resolved_lat = _resolve_role_fonts(role, serif, mono_latin, False)
    eff_reg = 435 if (regular_weight == 400 and "noto sans" in resolved_ea.lower()) else regular_weight
    w = bold_weight if is_bold else eff_reg
    if (
        (not is_cjk)
        and (not mono_latin)
        and (not serif)
        and (role or "").lower() in ("body", "heading")
        and is_unified_cjk_latin_font(resolved_ea)
    ):
        u_fnt, u_path = _get_font_with_path(
            pt,
            bold=is_bold,
            weight=w,
            serif=serif,
            mono_latin=mono_latin,
            role=role,
            cjk=True,
        )
        if u_path and (not sample_text or all(font_has_char(u_path, ch) for ch in sample_text if not ch.isspace())):
            return u_fnt, u_path
    lat_override: Optional[str] = None
    if (
        (not is_cjk)
        and "cormorant" in resolved_lat.lower()
        and "italic" not in resolved_lat.lower()
        and any(ch.isdigit() for ch in sample_text)
    ):
        lat_override = "Source Serif 4"
    fnt, path_str = _get_font_with_path(
        pt,
        bold=is_bold,
        weight=w,
        serif=serif,
        mono_latin=mono_latin,
        role=role,
        cjk=is_cjk,
        latin_override=lat_override,
    )
    if sample_text and path_str and any(not font_has_char(path_str, ch) for ch in sample_text if not ch.isspace()):
        return _get_font_with_path(
            pt,
            bold=is_bold,
            weight=w,
            serif=serif,
            mono_latin=mono_latin,
            role=role,
            cjk=is_cjk or any(_is_cjk_char(c) for c in sample_text),
            fallback_only=True,
        )
    return fnt, path_str


def _seg_width_px(draw: ImageDraw.ImageDraw, txt: str, fnt: ImageFont.FreeTypeFont, track_px: float = 0.0) -> float:
    w = _measure_seg(draw, txt, fnt)
    if track_px > 0.0 and len(txt) > 0:
        w += track_px * len(txt)
    return w


def _measure_seg(draw: ImageDraw.ImageDraw, txt: str, fnt: ImageFont.FreeTypeFont) -> float:
    if not txt:
        return 0.0
    try:
        return float(draw.textlength(txt, font=fnt))
    except Exception:
        bb = draw.textbbox((0, 0), txt, font=fnt)
        return float(bb[2] - bb[0])


_NO_LINE_START = frozenset("、，。；：！？）》」】”’%％,.!?;:)]}")
_NO_LINE_END = frozenset("（《「【“‘([")


def _is_cjk_ideograph(ch: str) -> bool:
    o = ord(ch)
    return 0x4E00 <= o <= 0x9FFF


def _needs_pangu_gap(left_txt: str, right_txt: str) -> bool:
    if not left_txt or not right_txt:
        return False
    lc, rc = left_txt[-1], right_txt[0]
    if _is_cjk_ideograph(lc) and rc.isascii() and rc.isalnum():
        return True
    if lc.isascii() and (lc.isalnum() or lc == "%") and _is_cjk_ideograph(rc):
        return True
    return False


def _visible_char_count(line: List[_RichSeg]) -> int:
    plain = "".join(s[0] for s in line).strip()
    return sum(1 for ch in plain if (not ch.isspace()) and (ch not in _NO_LINE_START))


def _wrap_paragraph_tokens(
    draw: ImageDraw.ImageDraw,
    toks: Sequence[Tuple[str, bool, str, bool]],
    max_w_px: float,
    pt: float,
    *,
    regular_weight: int,
    bold_weight: int,
    serif: bool,
    mono_latin: bool,
    role: str,
    track_px: float,
    pangu_px: float,
) -> List[List[_RichSeg]]:
    lines: List[List[_RichSeg]] = []
    cur_segs: List[_RichSeg] = []
    cur_w = 0.0
    for tok, is_b, col, is_cjk in toks:
        if not cur_segs and tok == " ":
            continue
        fnt, path_str = _tok_font_info(
            pt,
            is_bold=is_b,
            regular_weight=regular_weight,
            bold_weight=bold_weight,
            serif=serif,
            mono_latin=mono_latin,
            role=role,
            is_cjk=is_cjk,
            sample_text=tok,
        )
        tw = _seg_width_px(draw, tok, fnt, track_px)
        gap_px = pangu_px if (cur_segs and pangu_px > 0.0 and _needs_pangu_gap(cur_segs[-1][0], tok)) else 0.0
        if cur_segs and (cur_w + gap_px + tw > max_w_px) and tok != " ":
            if tok in _NO_LINE_START:
                cur_segs.append((tok, fnt, col, is_b, path_str))
                lines.append(_merge_adjacent_segs(cur_segs))
                cur_segs = []
                cur_w = 0.0
            else:
                carried: List[_RichSeg] = []
                while len(cur_segs) > 1 and cur_segs[-1][0] in _NO_LINE_END:
                    carried.insert(0, cur_segs.pop())
                lines.append(_merge_adjacent_segs(cur_segs))
                carried.append((tok, fnt, col, is_b, path_str))
                cur_segs = carried
                cur_w = _line_width(draw, cur_segs, track_px=track_px, pangu_px=pangu_px)
        else:
            cur_segs.append((tok, fnt, col, is_b, path_str))
            cur_w += gap_px + tw
    if cur_segs:
        while cur_segs and cur_segs[-1][0] == " ":
            cur_segs.pop()
        if cur_segs:
            lines.append(_merge_adjacent_segs(cur_segs))
    return lines


def _layout_rich_lines(
    draw: ImageDraw.ImageDraw,
    text: str,
    max_w_px: float,
    pt: float,
    *,
    base_bold: bool,
    regular_weight: int,
    bold_weight: int,
    serif: bool,
    mono_latin: bool,
    role: str,
    track_px: float,
    base_color: str,
    bold_color: str,
    pangu_px: float = 0.0,
) -> List[List[_RichSeg]]:
    """Wrap rich text cleanly with CJK kinsoku, optical Pangu gaps, and anti-orphan balancing."""
    wrapped_lines: List[List[_RichSeg]] = []
    clean_text = _clean_glyphs(text or "")
    for para in clean_text.split("\n"):
        if not para:
            wrapped_lines.append([])
            continue
        toks = _segment_styled_tokens(
            para,
            pt,
            base_bold=base_bold,
            regular_weight=regular_weight,
            bold_weight=bold_weight,
            serif=serif,
            mono_latin=mono_latin,
            base_color=base_color,
            bold_color=bold_color,
        )
        p_lines = _wrap_paragraph_tokens(
            draw,
            toks,
            max_w_px,
            pt,
            regular_weight=regular_weight,
            bold_weight=bold_weight,
            serif=serif,
            mono_latin=mono_latin,
            role=role,
            track_px=track_px,
            pangu_px=pangu_px,
        )
        if len(p_lines) == 2 and (role or "").lower() in ("display", "heading") and _visible_char_count(p_lines[-1]) <= 4:
            chosen_split = None
            for delim in ("：", "，", "、", "·", " vs ", " VS "):
                start_idx = 0
                while True:
                    pos = para.find(delim, start_idx)
                    if pos < 0:
                        break
                    left_raw = para[: pos + len(delim)].rstrip()
                    right_raw = para[pos + len(delim) :].lstrip()
                    start_idx = pos + len(delim)
                    if not left_raw or not right_raw:
                        continue
                    l_toks = _segment_styled_tokens(
                        left_raw, pt, base_bold=base_bold, regular_weight=regular_weight,
                        bold_weight=bold_weight, serif=serif, mono_latin=mono_latin,
                        base_color=base_color, bold_color=bold_color,
                    )
                    r_toks = _segment_styled_tokens(
                        right_raw, pt, base_bold=base_bold, regular_weight=regular_weight,
                        bold_weight=bold_weight, serif=serif, mono_latin=mono_latin,
                        base_color=base_color, bold_color=bold_color,
                    )
                    l_line = _wrap_paragraph_tokens(
                        draw, l_toks, max_w_px * 10.0, pt, regular_weight=regular_weight,
                        bold_weight=bold_weight, serif=serif, mono_latin=mono_latin,
                        role=role, track_px=track_px, pangu_px=pangu_px,
                    )
                    r_line = _wrap_paragraph_tokens(
                        draw, r_toks, max_w_px * 10.0, pt, regular_weight=regular_weight,
                        bold_weight=bold_weight, serif=serif, mono_latin=mono_latin,
                        role=role, track_px=track_px, pangu_px=pangu_px,
                    )
                    if len(l_line) == 1 and len(r_line) == 1:
                        lw = _line_width(draw, l_line[0], track_px=track_px, pangu_px=pangu_px)
                        rw = _line_width(draw, r_line[0], track_px=track_px, pangu_px=pangu_px)
                        if lw <= max_w_px and rw <= max_w_px and 0.35 <= (lw / max(lw + rw, 1.0)) <= 0.72:
                            chosen_split = [l_line[0], r_line[0]]
                            break
                if chosen_split is not None:
                    break
            if chosen_split is not None:
                p_lines = chosen_split

        if len(p_lines) >= 2:
            vis_last = _visible_char_count(p_lines[-1])
            last_w = _line_width(draw, p_lines[-1], track_px=track_px, pangu_px=pangu_px)
            if vis_last <= 2 or (vis_last <= 3 and last_w < max_w_px * 0.24):
                best_lines = p_lines
                best_vis = vis_last
                for frac in (0.92, 0.86, 0.80, 0.74):
                    cand = _wrap_paragraph_tokens(
                        draw,
                        toks,
                        max_w_px * frac,
                        pt,
                        regular_weight=regular_weight,
                        bold_weight=bold_weight,
                        serif=serif,
                        mono_latin=mono_latin,
                        role=role,
                        track_px=track_px,
                        pangu_px=pangu_px,
                    )
                    if len(cand) == len(p_lines):
                        c_vis = _visible_char_count(cand[-1])
                        if c_vis >= 3:
                            best_lines = cand
                            break
                        if c_vis > best_vis:
                            best_lines = cand
                            best_vis = c_vis
                p_lines = best_lines

        wrapped_lines.extend(p_lines)
    return wrapped_lines or [[]]


def _merge_adjacent_segs(segs: List[_RichSeg]) -> List[_RichSeg]:
    if not segs:
        return []
    merged: List[_RichSeg] = [segs[0]]
    for txt, fnt, col, is_b, pth in segs[1:]:
        ptxt, pfnt, pcol, pb, ppth = merged[-1]
        if (fnt is pfnt and col == pcol and is_b == pb and pth == ppth) and (not _needs_pangu_gap(ptxt, txt)):
            merged[-1] = (ptxt + txt, pfnt, pcol, pb, ppth)
        else:
            merged.append((txt, fnt, col, is_b, pth))
    return merged


def _line_width(draw: ImageDraw.ImageDraw, line: List[_RichSeg], track_px: float = 0.0, pangu_px: float = 0.0) -> float:
    total = sum(_seg_width_px(draw, txt, fnt, track_px) for txt, fnt, _, _, _ in line)
    if pangu_px > 0.0 and len(line) > 1:
        for idx in range(1, len(line)):
            if _needs_pangu_gap(line[idx - 1][0], line[idx][0]):
                total += pangu_px
    return total


def _clean_glyphs(text: str) -> str:
    """Normalize rare CJK-unit glyphs that lack coverage in Latin/fallback fonts."""
    if not text:
        return ""
    return text.replace("\u2103", "°C").replace("\u2109", "°F")


def draw_rich_text(
    draw: ImageDraw.ImageDraw,
    x_in: float,
    y_in: float,
    w_in: float,
    h_in: float,
    text: str,
    *,
    pt: float = 10.5,
    bold: bool = False,
    weight: Optional[int] = None,
    bold_weight: int = 740,
    serif: bool = False,
    mono_latin: bool = False,
    role: str = "body",
    tracking: float = 0.0,
    color: str = "#334155",
    bold_color: Optional[str] = None,
    align: str = "left",
    valign: str = "top",
    line_spacing: float = 1.44,
    alpha: int = 255,
    auto_fit: bool = True,
) -> float:
    """Draw baseline-aligned, inline-bold formatted text with theme font roles & glyph fallback."""
    text = _clean_glyphs(text)
    if not text:
        return y_in
    x0, y0, bw, bh = px(x_in), px(y_in), max(4, px(w_in)), max(4, px(h_in))
    reg_w = weight if weight is not None else (740 if bold else 400)
    b_col = bold_color or color

    eff_pt = float(pt)
    lines: List[List[_RichSeg]] = []
    min_pt = max(8.0, pt - 1.5) if auto_fit else pt
    pangu_px = 0.0
    while True:
        track_px = max(0.0, float(tracking) * pt_px(eff_pt))
        pangu_px = float(max(1, int(round(pt_px(eff_pt) * 0.14))))
        lines = _layout_rich_lines(
            draw, text, bw, eff_pt,
            base_bold=bold, regular_weight=reg_w, bold_weight=bold_weight,
            serif=serif, mono_latin=mono_latin, role=role, track_px=track_px,
            base_color=color, bold_color=b_col, pangu_px=pangu_px,
        )
        lh = pt_px(eff_pt) * line_spacing
        total_h = len(lines) * lh - (lh - pt_px(eff_pt))
        if (not auto_fit) or (total_h <= bh + 4) or (eff_pt <= min_pt):
            break
        eff_pt = round(eff_pt - 0.5, 1)

    track_px = max(0.0, float(tracking) * pt_px(eff_pt))
    pangu_px = float(max(1, int(round(pt_px(eff_pt) * 0.14))))
    lh = pt_px(eff_pt) * line_spacing
    total_h = len(lines) * lh - (lh - pt_px(eff_pt))
    if valign == "middle":
        cy = y0 + max(0.0, (bh - total_h) * 0.5)
    elif valign == "bottom":
        cy = y0 + max(0.0, bh - total_h)
    else:
        cy = float(y0)

    for line in lines:
        if not line:
            cy += lh
            continue
        lw = _line_width(draw, line, track_px=track_px, pangu_px=pangu_px)
        if align == "center":
            cx = x0 + (bw - lw) * 0.5
        elif align == "right":
            cx = x0 + bw - lw
        else:
            cx = float(x0)

        ascents = []
        for _, fnt, _, _, _ in line:
            try:
                ascents.append(int(fnt.getmetrics()[0]))
            except Exception:
                ascents.append(int(pt_px(eff_pt) * 0.8))
        max_asc = max(ascents) if ascents else int(pt_px(eff_pt) * 0.8)

        for seg_idx, ((txt, fnt, col_hex, is_b, pth), asc) in enumerate(zip(line, ascents)):
            if seg_idx > 0 and pangu_px > 0.0 and _needs_pangu_gap(line[seg_idx - 1][0], txt):
                cx += pangu_px
            y_off = max_asc - asc
            fill_c = rgba(col_hex, alpha)
            sw = optical_bold_stroke_px(pth, fnt.size, is_bold=is_b, dpi=DPI_SS)
            kw_stroke = {"stroke_width": sw, "stroke_fill": fill_c} if sw > 0 else {}
            if track_px > 0.0:
                for ch in txt:
                    draw.text((cx, cy + y_off), ch, font=fnt, fill=fill_c, **kw_stroke)
                    cx += _measure_seg(draw, ch, fnt) + track_px
            else:
                draw.text((cx, cy + y_off), txt, font=fnt, fill=fill_c, **kw_stroke)
                cx += _measure_seg(draw, txt, fnt)
        cy += lh

    return (cy - (lh - pt_px(eff_pt))) / DPI_SS


def draw_bullet_list(
    draw: ImageDraw.ImageDraw,
    x_in: float,
    y_in: float,
    w_in: float,
    h_in: float,
    items: Sequence[str],
    *,
    pt: float = 10.2,
    serif: bool = False,
    role: str = "body",
    color: str = "#334155",
    bold_color: str = "#0F172A",
    marker_color: str = "#173459",
    marker_kind: str = "tri",
    bullet_indent_in: float = 0.16,
    item_gap_in: float = 0.09,
    line_spacing: float = 1.40,
) -> float:
    """Draw 2-4 hanging-indent micro-bullets with inline **bold** highlights."""
    cur_y = y_in
    max_y = y_in + h_in
    text_w = max(0.4, w_in - bullet_indent_in)
    for item in items:
        if cur_y >= max_y - 0.12:
            break
        tri_cy = cur_y + (pt * 0.62) / 72.0
        if marker_kind == "dot":
            r = px(0.032)
            mx, my = px(x_in + 0.045), px(tri_cy)
            draw.ellipse([mx - r, my - r, mx + r, my + r], fill=rgba(marker_color))
        else:
            draw_tiny_tri(draw, x_in + 0.045, tri_cy, w_in=0.065, h_in=0.085, color=marker_color)
        avail_h = max(0.24, max_y - cur_y)
        bottom_y = draw_rich_text(
            draw,
            x_in + bullet_indent_in,
            cur_y,
            text_w,
            avail_h,
            str(item),
            pt=pt,
            serif=serif,
            role=role,
            color=color,
            bold_color=bold_color,
            line_spacing=line_spacing,
            auto_fit=False,
        )
        cur_y = bottom_y + item_gap_in
    return cur_y


def draw_tag_pills(
    canvas: Image.Image,
    x_in: float,
    y_in: float,
    max_w_in: float,
    tags: Sequence[str],
    *,
    pt: float = 9.0,
    role: str = "mono",
    tracking: float = 0.02,
    fill_hex: str = "#EBF2FA",
    text_hex: str = "#173459",
    border_hex: Optional[str] = None,
    pill_h_in: float = 0.27,
    gap_in: float = 0.10,
    pad_x_in: float = 0.14,
    alpha: int = 255,
) -> ImageDraw.ImageDraw:
    """Render auto-measured independent rounded tag pills horizontally."""
    draw = ImageDraw.Draw(canvas)
    f_cjk, p_cjk = _get_font_with_path(pt, bold=True, weight=620, role=role, cjk=True)
    f_lat, p_lat = _get_font_with_path(pt, bold=True, weight=620, role=role, cjk=False)
    fb_cjk, _ = _get_font_with_path(pt, bold=True, weight=620, role=role, cjk=True, fallback_only=True)
    track_px = max(0.0, float(tracking) * pt_px(pt))
    cur_x = x_in
    cur_y = y_in
    right_lim = x_in + max_w_in
    for raw in tags:
        lbl = _clean_glyphs(str(raw or "").strip())
        if not lbl:
            continue
        w_px = 0.0
        p_gap = float(max(1, int(round(pt_px(pt) * 0.14))))
        for ci, ch in enumerate(lbl):
            is_c = _is_cjk_char(ch)
            f_use, p_use = (f_cjk, p_cjk) if is_c else (f_lat, p_lat)
            if p_use and not font_has_char(p_use, ch):
                f_use = fb_cjk
            if ci > 0 and _needs_pangu_gap(lbl[ci - 1], ch):
                w_px += p_gap
            w_px += _measure_seg(draw, ch, f_use) + track_px
        pw = w_px / DPI_SS + 2 * pad_x_in
        if cur_x > x_in and cur_x + pw > right_lim:
            cur_x = x_in
            cur_y += pill_h_in + 0.08
        x0, y0, x1, y1 = px(cur_x), px(cur_y), px(cur_x + pw), px(cur_y + pill_h_in)
        rad = (y1 - y0) // 2
        if alpha < 255:
            lay = Image.new("RGBA", (x1 - x0 + 4, y1 - y0 + 4), (0, 0, 0, 0))
            ld = ImageDraw.Draw(lay)
            ld.rounded_rectangle(
                [2, 2, x1 - x0 + 2, y1 - y0 + 2],
                radius=rad,
                fill=rgba(fill_hex, alpha),
                outline=rgba(border_hex, alpha) if border_hex else None,
                width=2 if border_hex else 0,
            )
            canvas.alpha_composite(lay, (x0 - 2, y0 - 2))
            draw = ImageDraw.Draw(canvas)
        else:
            draw.rounded_rectangle(
                [x0, y0, x1, y1],
                radius=rad,
                fill=rgba(fill_hex),
                outline=rgba(border_hex) if border_hex else None,
                width=2 if border_hex else 0,
            )
        draw_rich_text(
            draw, cur_x, cur_y, pw, pill_h_in, lbl,
            pt=pt, bold=True, weight=620, role=role, tracking=tracking, color=text_hex,
            align="center", valign="middle", line_spacing=1.05, auto_fit=False,
        )
        cur_x += pw + gap_in
    return draw


# ---------------------------------------------------------------------------
# 2x Supersampled Vector, Surface, Sparkline & Isometric 3D Primitives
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
) -> ImageDraw.ImageDraw:
    x0, y0, w, h = px(x_in), px(y_in), max(2, px(w_in)), max(2, px(h_in))
    grad = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    steps = w if horizontal else h
    for i in range(steps):
        t = i / max(1, steps - 1)
        r, g, b = mix_rgb(c1, c2, t)
        if horizontal:
            gd.line([(i, 0), (i, h)], fill=(r, g, b, alpha))
        else:
            gd.line([(0, i), (w, i)], fill=(r, g, b, alpha))
    if radius_in > 0:
        mask = Image.new("L", (w, h), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=px(radius_in), fill=255)
        grad.putalpha(mask)
    canvas.alpha_composite(grad, (x0, y0))
    return ImageDraw.Draw(canvas)


def draw_aurora_mesh(
    canvas: Image.Image,
    base_hex: str,
    blobs: Sequence[Tuple[float, float, float, str, int]],
    *,
    dot_grid: bool = True,
    dot_hex: str = "#FFFFFF",
    dot_alpha: int = 26,
) -> ImageDraw.ImageDraw:
    """Create a rich ambient Gaussian mesh canvas at 2x resolution."""
    base = Image.new("RGBA", (W_SS, H_SS), rgba(base_hex))
    # Work at 1/4 res for silky-smooth blur speed, then upscale bicubic
    qw, qh = W_SS // 4, H_SS // 4
    mesh = Image.new("RGBA", (qw, qh), (0, 0, 0, 0))
    md = ImageDraw.Draw(mesh)
    for cx_f, cy_f, r_f, col_hex, a_val in blobs:
        cx, cy = int(cx_f * qw), int(cy_f * qh)
        rx, ry = int(r_f * qw), int(r_f * qw)
        md.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=rgba(col_hex, a_val))
    mesh = mesh.filter(ImageFilter.GaussianBlur(radius=95))
    mesh_up = mesh.resize((W_SS, H_SS), Image.Resampling.BICUBIC)
    base.alpha_composite(mesh_up)
    if dot_grid:
        gd = ImageDraw.Draw(base)
        step = px(0.28)
        dc = rgba(dot_hex, dot_alpha)
        for gx in range(px(0.28), W_SS - px(0.20), step):
            for gy in range(px(0.28), H_SS - px(0.20), step):
                gd.ellipse([gx - 2, gy - 2, gx + 2, gy + 2], fill=dc)
    canvas.paste(base, (0, 0))
    return ImageDraw.Draw(canvas)


def draw_glass_card(
    canvas: Image.Image,
    x_in: float,
    y_in: float,
    w_in: float,
    h_in: float,
    *,
    fill_hex: str = "#FFFFFF",
    fill_alpha: int = 195,
    border_hex: str = "#FFFFFF",
    border_alpha: int = 210,
    radius_in: float = 0.14,
    shadow: bool = True,
    shadow_alpha: int = 26,
    highlight_top: bool = True,
) -> ImageDraw.ImageDraw:
    """Multi-layer translucent frosted glass card with specular inner rim & ambient drop shadow."""
    x0, y0, w, h = px(x_in), px(y_in), max(4, px(w_in)), max(4, px(h_in))
    rad = px(radius_in)
    if shadow and shadow_alpha > 0:
        pad = 36
        sh = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        sd.rounded_rectangle([pad, pad + 10, pad + w, pad + h + 10], radius=rad, fill=(15, 23, 42, shadow_alpha))
        sh = sh.filter(ImageFilter.GaussianBlur(radius=14))
        canvas.alpha_composite(sh, (x0 - pad, y0 - pad))
    lay = Image.new("RGBA", (w + 6, h + 6), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    ld.rounded_rectangle(
        [3, 3, w + 3, h + 3],
        radius=rad,
        fill=rgba(fill_hex, fill_alpha),
        outline=rgba(border_hex, border_alpha),
        width=3,
    )
    if highlight_top:
        ld.line([(rad // 2 + 12, 5), (w - rad // 2 - 8, 5)], fill=(255, 255, 255, min(255, border_alpha + 25)), width=2)
    canvas.alpha_composite(lay, (x0 - 3, y0 - 3))
    return ImageDraw.Draw(canvas)


def draw_soft_card(
    canvas: Image.Image,
    x_in: float,
    y_in: float,
    w_in: float,
    h_in: float,
    *,
    fill: str = "#FFFFFF",
    border: Optional[str] = None,
    border_pt: float = 0.8,
    radius_in: float = 0.08,
    shadow: bool = False,
    shadow_alpha: int = 16,
) -> ImageDraw.ImageDraw:
    x0, y0, w, h = px(x_in), px(y_in), max(4, px(w_in)), max(4, px(h_in))
    rad = px(radius_in)
    if shadow:
        pad = 28
        sh = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        sd.rounded_rectangle([pad, pad + 6, pad + w, pad + h + 6], radius=rad, fill=(15, 23, 42, shadow_alpha))
        sh = sh.filter(ImageFilter.GaussianBlur(radius=11))
        canvas.alpha_composite(sh, (x0 - pad, y0 - pad))
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        [x0, y0, x0 + w, y0 + h],
        radius=rad,
        fill=rgba(fill),
        outline=rgba(border) if border else None,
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
    x1, y1, x2, y2 = px(x1_in), px(y1_in), px(x2_in), px(y2_in)
    dx, dy = x2 - x1, y2 - y1
    dist = math.hypot(dx, dy)
    if dist < 1:
        return
    ux, uy = dx / dist, dy / dist
    dl, gl = px(dash_in), px(gap_in)
    pos = 0.0
    col = rgba(color)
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
        draw.rectangle([px(x_in), px(y_in), px(x_in + w_in), px(y_in + h_in)], fill=rgba(fill))
    draw_dashed_line(draw, x_in, y_in, x_in + w_in, y_in, color=color, width_pt=width_pt, dash_in=dash_in, gap_in=gap_in)
    draw_dashed_line(draw, x_in + w_in, y_in, x_in + w_in, y_in + h_in, color=color, width_pt=width_pt, dash_in=dash_in, gap_in=gap_in)
    draw_dashed_line(draw, x_in + w_in, y_in + h_in, x_in, y_in + h_in, color=color, width_pt=width_pt, dash_in=dash_in, gap_in=gap_in)
    draw_dashed_line(draw, x_in, y_in + h_in, x_in, y_in, color=color, width_pt=width_pt, dash_in=dash_in, gap_in=gap_in)


def draw_micro_dots(draw: ImageDraw.ImageDraw, rx_in: float, by_in: float, dark: str = "#173459", soft: str = "#CBD7E6") -> None:
    sz = px(0.050)
    gap = px(0.030)
    start_x = px(rx_in) - (4 * sz + 3 * gap)
    y0 = px(by_in) - sz
    for i in range(4):
        c = rgba(dark if i < 3 else soft)
        x = start_x + i * (sz + gap)
        draw.rectangle([x, y0, x + sz, y0 + sz], fill=c)


def draw_tiny_tri(draw: ImageDraw.ImageDraw, cx_in: float, cy_in: float, w_in: float = 0.08, h_in: float = 0.11, color: str = "#173459", direction: str = "right") -> None:
    cx, cy, hw, hh = px(cx_in), px(cy_in), px(w_in * 0.5), px(h_in * 0.5)
    if direction == "down":
        pts = [(cx - hw, cy - hh), (cx + hw, cy - hh), (cx, cy + hh)]
    elif direction == "left":
        pts = [(cx + hw, cy - hh), (cx - hw, cy), (cx + hw, cy + hh)]
    else:
        pts = [(cx - hw, cy - hh), (cx + hw, cy), (cx - hw, cy + hh)]
    draw.polygon(pts, fill=rgba(color))


def draw_arrow_connector(
    draw: ImageDraw.ImageDraw,
    x1_in: float,
    y1_in: float,
    x2_in: float,
    y2_in: float,
    *,
    color: str = "#5B7FAE",
    width_pt: float = 1.1,
    dashed: bool = False,
) -> None:
    if dashed:
        draw_dashed_line(draw, x1_in, y1_in, x2_in, y2_in, color=color, width_pt=width_pt)
    else:
        draw.line([(px(x1_in), px(y1_in)), (px(x2_in), px(y2_in))], fill=rgba(color), width=max(2, int(round(width_pt * 3))))
    ang = math.atan2(y2_in - y1_in, x2_in - x1_in)
    tip_x, tip_y = px(x2_in), px(y2_in)
    al = px(0.085)
    p1 = (tip_x - al * math.cos(ang - 0.45), tip_y - al * math.sin(ang - 0.45))
    p2 = (tip_x - al * math.cos(ang + 0.45), tip_y - al * math.sin(ang + 0.45))
    draw.polygon([(tip_x, tip_y), p1, p2], fill=rgba(color))


def draw_chevron_icon(draw: ImageDraw.ImageDraw, x_in: float, cy_in: float, size_in: float = 0.14, color: str = "#173459", width_pt: float = 1.6) -> None:
    x, cy, r = px(x_in), px(cy_in), px(size_in * 0.5)
    w_px = max(2, int(round(width_pt * 3)))
    draw.line([(x, cy - r), (x + r * 0.85, cy), (x, cy + r)], fill=rgba(color), width=w_px, joint="curve")


def draw_crest(draw: ImageDraw.ImageDraw, cx_in: float, cy_in: float, r_in: float, color: str = "#173459", alpha: int = 255) -> None:
    cx, cy, r = px(cx_in), px(cy_in), px(r_in)
    col = rgba(color, alpha)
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
    cx, cy, r = px(cx_in), px(cy_in), px(r_in)
    col = rgba(color)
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
        pts = [
            (cx - int(r * 0.22), cy - int(r * 0.65)), (cx + int(r * 0.22), cy - int(r * 0.65)),
            (cx + int(r * 0.22), cy - int(r * 0.20)), (cx + int(r * 0.62), cy + int(r * 0.58)),
            (cx - int(r * 0.62), cy + int(r * 0.58)), (cx - int(r * 0.22), cy - int(r * 0.20)),
        ]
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
    elif kind == "chart_up":
        pts = [
            (cx - int(r * 0.65), cy + int(r * 0.42)),
            (cx - int(r * 0.18), cy - int(r * 0.05)),
            (cx + int(r * 0.16), cy + int(r * 0.18)),
            (cx + int(r * 0.65), cy - int(r * 0.45)),
        ]
        draw.line(pts, fill=col, width=w, joint="curve")
        draw.line([(cx + int(r * 0.32), cy - int(r * 0.45)), (cx + int(r * 0.65), cy - int(r * 0.45)), (cx + int(r * 0.65), cy - int(r * 0.12))], fill=col, width=w)
    elif kind == "cpu":
        b = int(r * 0.48)
        draw.rounded_rectangle([cx - b, cy - b, cx + b, cy + b], radius=max(3, b // 4), outline=col, width=w)
        ib = int(r * 0.20)
        draw.rectangle([cx - ib, cy - ib, cx + ib, cy + ib], outline=col, width=max(2, w - 1))
        for d in (-0.24, 0.24):
            off = int(d * r)
            draw.line([(cx + off, cy - b), (cx + off, cy - b - int(r * 0.22))], fill=col, width=w)
            draw.line([(cx + off, cy + b), (cx + off, cy + b + int(r * 0.22))], fill=col, width=w)
            draw.line([(cx - b, cy + off), (cx - b - int(r * 0.22), cy + off)], fill=col, width=w)
            draw.line([(cx + b, cy + off), (cx + b + int(r * 0.22), cy + off)], fill=col, width=w)
    elif kind == "shield":
        pts = [
            (cx, cy - int(r * 0.68)),
            (cx + int(r * 0.56), cy - int(r * 0.44)),
            (cx + int(r * 0.48), cy + int(r * 0.18)),
            (cx, cy + int(r * 0.68)),
            (cx - int(r * 0.48), cy + int(r * 0.18)),
            (cx - int(r * 0.56), cy - int(r * 0.44)),
        ]
        draw.polygon(pts, outline=col, width=w)
    elif kind == "globe":
        rr = int(r * 0.66)
        draw.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=col, width=w)
        draw.ellipse([cx - rr // 2, cy - rr, cx + rr // 2, cy + rr], outline=col, width=max(2, w - 1))
        draw.line([(cx - rr, cy), (cx + rr, cy)], fill=col, width=max(2, w - 1))
    elif kind == "leaf":
        pts = [
            (cx - int(r * 0.56), cy + int(r * 0.56)),
            (cx - int(r * 0.45), cy - int(r * 0.18)),
            (cx + int(r * 0.56), cy - int(r * 0.58)),
            (cx + int(r * 0.26), cy + int(r * 0.44)),
        ]
        draw.polygon(pts, outline=col, width=w)
        draw.line([(cx - int(r * 0.56), cy + int(r * 0.56)), (cx + int(r * 0.34), cy - int(r * 0.34))], fill=col, width=max(2, w - 1))
    elif kind == "zap":
        pts = [
            (cx + int(r * 0.12), cy - int(r * 0.68)),
            (cx - int(r * 0.46), cy + int(r * 0.08)),
            (cx + int(r * 0.02), cy + int(r * 0.08)),
            (cx - int(r * 0.14), cy + int(r * 0.68)),
            (cx + int(r * 0.48), cy - int(r * 0.08)),
            (cx - int(r * 0.02), cy - int(r * 0.08)),
        ]
        draw.polygon(pts, outline=col, width=w)
    elif kind == "check":
        rr = int(r * 0.68)
        draw.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=col, width=w)
        draw.line([(cx - int(r * 0.30), cy + int(r * 0.04)), (cx - int(r * 0.06), cy + int(r * 0.28)), (cx + int(r * 0.36), cy - int(r * 0.24))], fill=col, width=w, joint="curve")
    elif kind == "book":
        draw.line([(cx, cy - int(r * 0.45)), (cx, cy + int(r * 0.55))], fill=col, width=w)
        draw.polygon([(cx, cy - int(r * 0.45)), (cx - int(r * 0.78), cy - int(r * 0.60)), (cx - int(r * 0.78), cy + int(r * 0.38)), (cx, cy + int(r * 0.55))], outline=col, width=w)
        draw.polygon([(cx, cy - int(r * 0.45)), (cx + int(r * 0.78), cy - int(r * 0.60)), (cx + int(r * 0.78), cy + int(r * 0.38)), (cx, cy + int(r * 0.55))], outline=col, width=w)
    else:
        draw.line([(cx, cy - int(r * 0.68)), (cx, cy + int(r * 0.68))], fill=col, width=w)
        draw.line([(cx - int(r * 0.68), cy), (cx + int(r * 0.68), cy)], fill=col, width=w)
        d = int(r * 0.44)
        draw.line([(cx - d, cy - d), (cx + d, cy + d)], fill=col, width=w)
        draw.line([(cx - d, cy + d), (cx + d, cy - d)], fill=col, width=w)


def draw_annular_sector(
    draw: ImageDraw.ImageDraw,
    cx_in: float,
    cy_in: float,
    r_inner_in: float,
    r_outer_in: float,
    deg0: float,
    deg1: float,
    *,
    fill: str,
    border: Optional[str] = "#FFFFFF",
    border_pt: float = 1.6,
    steps: int = 36,
) -> None:
    """Draw a smooth anti-aliased annular sector (`deg` clockwise from +x axis in PIL space)."""
    cx, cy = px(cx_in), px(cy_in)
    ri, ro = px(r_inner_in), px(r_outer_in)
    pts: List[Tuple[float, float]] = []
    for k in range(steps + 1):
        ang = math.radians(deg0 + (deg1 - deg0) * (k / steps))
        pts.append((cx + ro * math.cos(ang), cy + ro * math.sin(ang)))
    for k in range(steps, -1, -1):
        ang = math.radians(deg0 + (deg1 - deg0) * (k / steps))
        pts.append((cx + ri * math.cos(ang), cy + ri * math.sin(ang)))
    draw.polygon(pts, fill=rgba(fill), outline=rgba(border) if border else None)
    if border and border_pt > 0:
        bw = max(2, int(round(border_pt * 3)))
        draw.line(pts + [pts[0]], fill=rgba(border), width=bw, joint="curve")


def draw_donut_gauge(
    draw: ImageDraw.ImageDraw,
    cx_in: float,
    cy_in: float,
    r_in: float,
    thick_in: float,
    fraction: float,
    *,
    track_hex: str = "#E2E8F0",
    fill_hex: str = "#059669",
) -> None:
    cx, cy, ro = px(cx_in), px(cy_in), px(r_in)
    ri = max(4, ro - px(thick_in))
    draw_annular_sector(draw, cx_in, cy_in, ri / DPI_SS, ro / DPI_SS, 0.0, 359.9, fill=track_hex, border=None, steps=48)
    sweep = max(8.0, min(359.5, 360.0 * fraction))
    draw_annular_sector(draw, cx_in, cy_in, ri / DPI_SS, ro / DPI_SS, -90.0, -90.0 + sweep, fill=fill_hex, border=None, steps=48)


def draw_mini_sparkline(
    canvas: Image.Image,
    x_in: float,
    y_in: float,
    w_in: float,
    h_in: float,
    values: Sequence[float],
    *,
    line_hex: str = "#10B981",
    fill_hex: str = "#10B981",
    fill_alpha: int = 48,
    width_pt: float = 1.8,
) -> ImageDraw.ImageDraw:
    vals = list(values) or [0.2, 0.4, 0.38, 0.65, 0.9]
    mn, mx = min(vals), max(vals)
    span = max(1e-6, mx - mn)
    x0, y0, w, h = px(x_in), px(y_in), px(w_in), px(h_in)
    pts = [
        (
            x0 + int(round((i / max(1, len(vals) - 1)) * w)),
            y0 + h - int(round(((v - mn) / span) * (h * 0.84) + h * 0.08)),
        )
        for i, v in enumerate(vals)
    ]
    lay = Image.new("RGBA", (W_SS, H_SS), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    poly = [(pts[0][0], y0 + h)] + pts + [(pts[-1][0], y0 + h)]
    ld.polygon(poly, fill=rgba(fill_hex, fill_alpha))
    canvas.alpha_composite(lay)
    draw = ImageDraw.Draw(canvas)
    draw.line(pts, fill=rgba(line_hex), width=max(3, int(round(width_pt * 3))), joint="curve")
    lx, ly = pts[-1]
    dr = px(0.045)
    draw.ellipse([lx - dr, ly - dr, lx + dr, ly + dr], fill=rgba(line_hex))
    return draw


def draw_mini_bars(
    draw: ImageDraw.ImageDraw,
    x_in: float,
    y_in: float,
    w_in: float,
    h_in: float,
    values: Sequence[float],
    *,
    bar_hex: str = "#CBD5E1",
    active_hex: str = "#2563EB",
    radius_in: float = 0.03,
) -> None:
    vals = list(values) or [0.4, 0.55, 0.7, 0.82, 0.95]
    n = len(vals)
    gap = w_in * 0.08
    bw = (w_in - gap * (n - 1)) / max(1, n)
    mx = max(vals) or 1.0
    for i, v in enumerate(vals):
        frac = max(0.15, v / mx)
        bh = h_in * frac
        bx = x_in + i * (bw + gap)
        by = y_in + h_in - bh
        col = active_hex if i == n - 1 else bar_hex
        draw.rounded_rectangle([px(bx), px(by), px(bx + bw), px(y_in + h_in)], radius=px(radius_in), fill=rgba(col))


# ---------------------------------------------------------------------------
# Isometric 3D Cubes (First Principles: Intact, 27-Exploded, Y-Reconfigured)
# ---------------------------------------------------------------------------

def draw_isometric_cube(
    draw: ImageDraw.ImageDraw,
    cx_px: float,
    cy_px: float,
    r_px: float,
    *,
    top_hex: str = "#DBEAFE",
    left_hex: str = "#60A5FA",
    right_hex: str = "#1D4ED8",
    edge_hex: str = "#1E3A8A",
    edge_w: int = 2,
) -> None:
    """Draw a sharp isometric cube centered around `(cx_px, cy_px)`."""
    dx = r_px * 0.866
    dy = r_px * 0.5
    t = (cx_px, cy_px - r_px)
    tr = (cx_px + dx, cy_px - dy)
    c = (cx_px, cy_px)
    tl = (cx_px - dx, cy_px - dy)
    br = (cx_px + dx, cy_px + dy)
    b = (cx_px, cy_px + r_px)
    bl = (cx_px - dx, cy_px + dy)
    draw.polygon([t, tr, c, tl], fill=rgba(top_hex), outline=rgba(edge_hex))
    draw.polygon([tl, c, b, bl], fill=rgba(left_hex), outline=rgba(edge_hex))
    draw.polygon([c, tr, br, b], fill=rgba(right_hex), outline=rgba(edge_hex))
    if edge_w > 1:
        for poly in ([t, tr, c, tl, t], [tl, c, b, bl, tl], [c, tr, br, b, c]):
            draw.line(poly, fill=rgba(edge_hex), width=edge_w, joint="curve")


def draw_exploded_27_cubes(
    draw: ImageDraw.ImageDraw,
    cx_in: float,
    cy_in: float,
    sub_r_in: float = 0.088,
    spread: float = 1.65,
    *,
    top_hex: str = "#EEF3FA",
    left_hex: str = "#8BA7CE",
    right_hex: str = "#2A4D84",
    edge_hex: str = "#1A3561",
    core_top: str = "#2A4D84",
    core_left: str = "#1F3E70",
    core_right: str = "#142B52",
) -> None:
    """Draw a 3x3x3 deconstructed exploded isometric Rubik cubelet cluster."""
    cx, cy = px(cx_in), px(cy_in)
    sr = px(sub_r_in)
    dx = sr * 0.866 * spread
    dy = sr * 0.5 * spread
    dz = sr * spread
    coords = []
    for ix in (-1, 0, 1):
        for iy in (-1, 0, 1):
            for iz in (-1, 0, 1):
                coords.append((ix + iy - iz, ix, iy, iz))
    coords.sort(key=lambda t: (t[3], t[1] + t[2]))
    for _, ix, iy, iz in coords:
        x_p = cx + (ix - iy) * dx
        y_p = cy + (ix + iy) * dy - iz * dz
        is_core = (ix == 0 and iy == 0 and iz == 0)
        draw_isometric_cube(
            draw, x_p, y_p, sr * 0.88,
            top_hex=core_top if is_core else top_hex,
            left_hex=core_left if is_core else left_hex,
            right_hex=core_right if is_core else right_hex,
            edge_hex=edge_hex,
            edge_w=2,
        )


def draw_y_reconfig_cubes(
    draw: ImageDraw.ImageDraw,
    cx_in: float,
    cy_in: float,
    sub_r_in: float = 0.095,
    *,
    top_hex: str = "#EEF3FA",
    left_hex: str = "#8BA7CE",
    right_hex: str = "#2A4D84",
    edge_hex: str = "#1A3561",
) -> None:
    """Draw a Y-shaped reconfigured assembly of isometric blocks."""
    cx, cy = px(cx_in), px(cy_in)
    sr = px(sub_r_in)
    dx, dy, dz = sr * 0.866, sr * 0.5, sr
    offsets = [
        (0, 0, -1), (0, 0, 0), (0, 0, 1),
        (-1, 0, 1), (-2, 0, 1),
        (0, -1, 1), (0, -2, 1),
        (1, 1, 0),
    ]
    offsets.sort(key=lambda t: (t[2], t[0] + t[1]))
    for ix, iy, iz in offsets:
        x_p = cx + (ix - iy) * dx * 1.12
        y_p = cy + (ix + iy) * dy * 1.12 - iz * dz * 1.12
        draw_isometric_cube(
            draw, x_p, y_p, sr * 0.92,
            top_hex=top_hex, left_hex=left_hex, right_hex=right_hex,
            edge_hex=edge_hex, edge_w=2,
        )


# ---------------------------------------------------------------------------
# High-Craft Micro-Visual Primitives (Washi Tape, Swatches, Telemetry, Tables)
# ---------------------------------------------------------------------------

def draw_washi_tape(
    canvas: Image.Image,
    cx_in: float,
    cy_in: float,
    w_in: float = 1.05,
    h_in: float = 0.24,
    angle_deg: float = -18.0,
    fill_hex: str = "#DFC797",
    alpha: int = 175,
) -> ImageDraw.ImageDraw:
    """Draw a soft translucent rotated washi-tape strip at `(cx_in, cy_in)`."""
    tw, th = max(8, px(w_in)), max(6, px(h_in))
    pad = max(12, tw // 3)
    strip = Image.new("RGBA", (tw + pad * 2, th + pad * 2), (0, 0, 0, 0))
    sd = ImageDraw.Draw(strip)
    sd.rounded_rectangle([pad, pad, pad + tw, pad + th], radius=max(2, px(0.02)), fill=rgba(fill_hex, alpha), outline=rgba("#FFFFFF", min(95, alpha // 2)), width=2)
    # Subtle diagonal fiber texture ticks inside tape
    for ti in range(pad + 6, pad + tw - 4, max(8, px(0.08))):
        sd.line([(ti, pad + 3), (ti - 4, pad + th - 3)], fill=rgba("#FFFFFF", 28), width=1)
    rotated = strip.rotate(-angle_deg, resample=Image.Resampling.BICUBIC, expand=True)
    ox = px(cx_in) - rotated.width // 2
    oy = px(cy_in) - rotated.height // 2
    canvas.alpha_composite(rotated, (ox, oy))
    return ImageDraw.Draw(canvas)


def draw_color_swatches(
    draw: ImageDraw.ImageDraw,
    x_in: float,
    y_in: float,
    swatches: Sequence[Tuple[str, str]],
    *,
    r_in: float = 0.13,
    gap_in: float = 0.88,
    text_hex: str = "#5F5B50",
) -> None:
    """Draw a clean editorial row of pigment swatches (`(hex, label)`)."""
    for idx, (col_hex, lbl) in enumerate(swatches):
        cx = x_in + r_in + idx * gap_in
        cy = y_in + r_in
        draw.ellipse(
            [px(cx - r_in), px(cy - r_in), px(cx + r_in), px(cy + r_in)],
            fill=rgba(col_hex),
            outline=rgba("#CFC5B0"),
            width=2,
        )
        draw_rich_text(
            draw, cx - gap_in * 0.45, y_in + r_in * 2 + 0.06, gap_in * 0.90, 0.24,
            lbl, pt=8.0, bold=True, color=text_hex, align="center", auto_fit=False,
        )


def draw_progress_bar_row(
    draw: ImageDraw.ImageDraw,
    x_in: float,
    y_in: float,
    w_in: float,
    label: str,
    val_text: str,
    frac: float,
    *,
    bar_hex: str = "#2B518F",
    track_hex: str = "#E2E8F0",
    label_hex: str = "#475569",
    val_hex: str = "#141D2E",
    pt: float = 8.6,
) -> None:
    """Draw a compact telemetry progress bar with left label & right metric."""
    draw_rich_text(draw, x_in, y_in, w_in * 0.58, 0.22, label, pt=pt, role="body", color=label_hex, valign="middle", auto_fit=False)
    draw_rich_text(draw, x_in + w_in * 0.54, y_in, w_in * 0.46, 0.22, val_text, pt=pt, bold=True, role="mono", color=val_hex, align="right", valign="middle", auto_fit=False)
    by0 = px(y_in + 0.24)
    bh = max(4, px(0.085))
    bx0, bw = px(x_in), max(8, px(w_in))
    rad = bh // 2
    draw.rounded_rectangle([bx0, by0, bx0 + bw, by0 + bh], radius=rad, fill=rgba(track_hex))
    fw = max(rad * 2, int(round(bw * max(0.04, min(1.0, float(frac))))))
    draw.rounded_rectangle([bx0, by0, bx0 + fw, by0 + bh], radius=rad, fill=rgba(bar_hex))


def draw_trapezoid_tier(
    draw: ImageDraw.ImageDraw,
    cx_in: float,
    y_in: float,
    top_w_in: float,
    bot_w_in: float,
    h_in: float,
    fill_hex: str,
    *,
    border_hex: Optional[str] = None,
    border_pt: float = 1.0,
) -> None:
    """Draw a centered tapered trapezoid pyramid tier cleanly at 2x resolution."""
    pts = [
        (px(cx_in - top_w_in * 0.5), px(y_in)),
        (px(cx_in + top_w_in * 0.5), px(y_in)),
        (px(cx_in + bot_w_in * 0.5), px(y_in + h_in)),
        (px(cx_in - bot_w_in * 0.5), px(y_in + h_in)),
    ]
    draw.polygon(pts, fill=rgba(fill_hex))
    if border_hex:
        draw.line(pts + [pts[0]], fill=rgba(border_hex), width=max(1, int(round(border_pt * 2.0))))


def draw_mini_table(
    draw: ImageDraw.ImageDraw,
    x_in: float,
    y_in: float,
    w_in: float,
    col_fracs: Sequence[float],
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    *,
    head_bg: str = "#EDF2F9",
    head_fg: str = "#132C4E",
    rule_hex: str = "#D6E0EC",
    ink_hex: str = "#142238",
    muted_hex: str = "#5A6B80",
    accent_col: int = -1,
    accent_hex: str = "#C86D51",
    row_h_in: float = 0.30,
    pt: float = 8.4,
) -> float:
    """Draw a Nature-style hairline horizontal-rule table. Returns bottom y (in)."""
    n_cols = len(col_fracs)
    tot = sum(col_fracs) or 1.0
    widths = [w_in * (f / tot) for f in col_fracs]
    if headers and len(headers) >= n_cols:
        hdr_pangu = float(max(1, int(round(pt_px(pt) * 0.14))))
        req_w: List[float] = []
        for ci in range(n_cols):
            h_lines = _layout_rich_lines(
                draw, str(headers[ci]), 1e6, pt, base_bold=True, regular_weight=700, bold_weight=740,
                serif=False, mono_latin=False, role="heading", track_px=0.0,
                base_color=head_fg, bold_color=head_fg, pangu_px=hdr_pangu,
            )
            hw_px = _line_width(draw, h_lines[0], track_px=0.0, pangu_px=hdr_pangu) if h_lines and h_lines[0] else 0.0
            req_w.append((hw_px / DPI_SS) + 0.14)
        for ci in range(n_cols):
            if req_w[ci] > widths[ci] * 1.15:
                need = req_w[ci] - widths[ci]
                donors = [dj for dj in range(n_cols) if dj != ci and widths[dj] > req_w[dj] + 0.08]
                for dj in donors:
                    if need <= 1e-4:
                        break
                    avail = min(widths[dj] * 0.22, max(0.0, widths[dj] - (req_w[dj] + 0.04)))
                    take = min(need, avail)
                    if take > 0.01:
                        widths[dj] -= take
                        widths[ci] += take
                        need -= take
    xs = [x_in]
    for w in widths[:-1]:
        xs.append(xs[-1] + w)

    # Header band + top bold rule
    draw.rectangle([px(x_in), px(y_in), px(x_in + w_in), px(y_in + row_h_in)], fill=rgba(head_bg))
    draw.line([px(x_in), px(y_in), px(x_in + w_in), px(y_in)], fill=rgba(head_fg), width=3)
    for ci in range(min(n_cols, len(headers))):
        draw_rich_text(
            draw, xs[ci] + 0.08, y_in, max(0.20, widths[ci] - 0.16), row_h_in,
            headers[ci], pt=pt, bold=True, role="heading", color=head_fg,
            align="left" if ci == 0 else "right", valign="middle", auto_fit=True,
        )
    draw.line([px(x_in), px(y_in + row_h_in), px(x_in + w_in), px(y_in + row_h_in)], fill=rgba(rule_hex), width=2)

    cur_y = y_in + row_h_in
    for ri, row in enumerate(rows):
        for ci in range(min(n_cols, len(row))):
            is_acc = (ci == accent_col)
            col_c = accent_hex if is_acc else (ink_hex if ci == 0 else muted_hex)
            draw_rich_text(
                draw, xs[ci] + 0.08, cur_y, max(0.20, widths[ci] - 0.16), row_h_in,
                str(row[ci]), pt=pt, bold=(ci == 0 or is_acc), role="body" if ci == 0 else "mono", color=col_c,
                align="left" if ci == 0 else "right", valign="middle", auto_fit=True,
            )
        cur_y += row_h_in
        draw.line(
            [px(x_in), px(cur_y), px(x_in + w_in), px(cur_y)],
            fill=rgba(head_fg if ri == len(rows) - 1 else rule_hex),
            width=3 if ri == len(rows) - 1 else 1,
        )
    return cur_y


# ---------------------------------------------------------------------------
# Engine Image Frame & 2x Save Helpers
# ---------------------------------------------------------------------------

def paste_fit_rgba(
    canvas: Image.Image,
    png_path: str | Path,
    x_in: float,
    y_in: float,
    w_in: float,
    h_in: float,
    pad_in: float = 0.04,
) -> bool:
    p = Path(png_path)
    if not p.is_file():
        return False
    bx, by = px(x_in + pad_in), px(y_in + pad_in)
    bw, bh = max(4, px(w_in - 2 * pad_in)), max(4, px(h_in - 2 * pad_in))
    with Image.open(p) as im:
        rgba_im = im.convert("RGBA")
        sc = min(bw / max(1, rgba_im.width), bh / max(1, rgba_im.height))
        nw, nh = max(2, int(round(rgba_im.width * sc))), max(2, int(round(rgba_im.height * sc)))
        resized = rgba_im.resize((nw, nh), Image.Resampling.LANCZOS)
        canvas.alpha_composite(resized, (bx + (bw - nw) // 2, by + (bh - nh) // 2))
    return True


def draw_engine_frame(
    canvas: Image.Image,
    x_in: float,
    y_in: float,
    w_in: float,
    h_in: float,
    png_path: Optional[str],
    caption: str,
    *,
    fill: str = "#FFFFFF",
    border: Optional[str] = "#CEDAE8",
    cap_color: str = "#2B4C7E",
    dot_dark: str = "#173459",
    dot_soft: str = "#CBD7E6",
    radius_in: float = 0.06,
    shadow: bool = False,
    pad_in: float = 0.08,
) -> ImageDraw.ImageDraw:
    draw = draw_soft_card(canvas, x_in, y_in, w_in, h_in, fill=fill, border=border, border_pt=0.8, radius_in=radius_in, shadow=shadow)
    if caption:
        draw_micro_dots(draw, x_in + w_in - 0.14, y_in + h_in - 0.12, dark=dot_dark, soft=dot_soft)
    cap_h = 0.28 if caption else 0.02
    if png_path:
        paste_fit_rgba(canvas, png_path, x_in, y_in + 0.04, w_in, max(0.4, h_in - cap_h - 0.06), pad_in=pad_in)
        draw = ImageDraw.Draw(canvas)
    if caption:
        draw_rich_text(
            draw, x_in + 0.12, y_in + h_in - 0.28, w_in - 0.56, 0.22,
            caption, pt=8.5, bold=True, weight=620, color=cap_color, valign="middle", line_spacing=1.1,
        )
    return draw


def paste_cover_crop(
    canvas: Image.Image,
    img_path: str | Path,
    x_in: float,
    y_in: float,
    w_in: float,
    h_in: float,
    *,
    radius_in: float = 0.0,
    crop_box_frac: Tuple[float, float, float, float] = (0.0, 0.0, 1.0, 1.0),
    overlay_rgba: Optional[Tuple[int, int, int, int]] = None,
    border_hex: Optional[str] = None,
    border_pt: float = 1.0,
) -> Image.Image:
    """Crop artwork and paste edge-to-edge into `(x_in, y_in, w_in, h_in)` at 2x resolution."""
    x0, y0, tw, th = px(x_in), px(y_in), max(4, px(w_in)), max(4, px(h_in))
    with Image.open(img_path) as im:
        src = im.convert("RGBA")
    sw, sh = src.size
    fx0, fy0, fx1, fy1 = crop_box_frac
    cx0, cy0 = max(0, int(sw * fx0)), max(0, int(sh * fy0))
    cx1, cy1 = max(cx0 + 4, int(sw * fx1)), max(cy0 + 4, int(sh * fy1))
    sub = src.crop((cx0, cy0, cx1, cy1))

    cw, ch = sub.size
    src_ar = cw / max(1, ch)
    dst_ar = tw / max(1, th)
    if src_ar > dst_ar:
        nw = max(4, int(ch * dst_ar))
        off = max(0, (cw - nw) // 2)
        sub = sub.crop((off, 0, off + nw, ch))
    elif src_ar < dst_ar:
        nh = max(4, int(cw / dst_ar))
        off = max(0, (ch - nh) // 2)
        sub = sub.crop((0, off, cw, off + nh))

    tile = sub.resize((tw, th), Image.Resampling.LANCZOS)
    if overlay_rgba is not None:
        veil = Image.new("RGBA", (tw, th), overlay_rgba)
        tile = Image.alpha_composite(tile, veil)

    if radius_in > 0:
        mask = Image.new("L", (tw, th), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, tw - 1, th - 1], radius=px(radius_in), fill=255)
        canvas.paste(tile, (x0, y0), mask)
    else:
        canvas.alpha_composite(tile, (x0, y0))

    if border_hex:
        draw = ImageDraw.Draw(canvas)
        lw = max(1, int(round(border_pt * DPI_SS / 72.0)))
        if radius_in > 0:
            draw.rounded_rectangle([x0, y0, x0 + tw, y0 + th], radius=px(radius_in), outline=rgba(border_hex), width=lw)
        else:
            draw.rectangle([x0, y0, x0 + tw, y0 + th], outline=rgba(border_hex), width=lw)
    return canvas


def paste_soft_white_blend(
    canvas: Image.Image,
    img_path: str | Path,
    x_in: float,
    y_in: float,
    w_in: float,
    h_in: float,
    *,
    white_thresh: int = 246,
    trim_bg: bool = True,
) -> Image.Image:
    """Seamlessly blend isolated light-studio or RGBA artwork onto light slides."""
    with Image.open(img_path) as im:
        has_alpha = im.mode in ("RGBA", "LA")
        rgba_in = np.asarray(im.convert("RGBA"), dtype=np.float32)

    rgb = rgba_in[..., :3]
    orig_a = rgba_in[..., 3] if has_alpha else np.full(rgb.shape[:2], 255.0, dtype=np.float32)
    lum = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    sat = rgb.max(axis=2) - rgb.min(axis=2)

    if trim_bg:
        fg = ((lum < (white_thresh - 6)) | (sat > 14)) & (orig_a > 16)
        ys, xs = np.where(fg)
        if len(xs) > 0 and len(ys) > 0:
            pad = 16
            y0, y1 = max(0, int(ys.min()) - pad), min(rgb.shape[0], int(ys.max()) + pad + 1)
            x0, x1 = max(0, int(xs.min()) - pad), min(rgb.shape[1], int(xs.max()) + pad + 1)
            rgb = rgb[y0:y1, x0:x1]
            lum = lum[y0:y1, x0:x1]
            sat = sat[y0:y1, x0:x1]
            orig_a = orig_a[y0:y1, x0:x1]

    alpha_lum = np.clip((white_thresh - lum) * 14.0 + sat * 10.0, 0.0, 255.0)
    alpha = np.minimum(orig_a, alpha_lum).astype(np.uint8)
    rgba_arr = np.dstack([rgb.astype(np.uint8), alpha])
    fg_img = Image.fromarray(rgba_arr, mode="RGBA")

    bx, by, bw, bh = px(x_in), px(y_in), max(4, px(w_in)), max(4, px(h_in))
    sw, sh = fg_img.size
    scale = min(bw / max(1, sw), bh / max(1, sh))
    rw, rh = max(4, int(sw * scale)), max(4, int(sh * scale))
    resized = fg_img.resize((rw, rh), Image.Resampling.LANCZOS)
    px_pos = bx + (bw - rw) // 2
    py_pos = by + (bh - rh) // 2
    canvas.alpha_composite(resized, (px_pos, py_pos))
    return canvas


def draw_tag_value_row(
    canvas: Image.Image,
    draw: ImageDraw.ImageDraw,
    x_in: float,
    y_in: float,
    tag_w_in: float,
    total_w_in: float,
    row_h_in: float,
    tag: str,
    body: str,
    *,
    tag_fill: str,
    tag_text: str,
    body_color: str = "#374151",
    bold_color: str = "#111827",
    tag_pt: float = 10.8,
    body_pt: float = 12.2,
    line_spacing: float = 1.30,
) -> ImageDraw.ImageDraw:
    """Draw a structured tag-badge + readable body copy row eliminating empty gaps."""
    badge_h = min(0.32, max(0.24, row_h_in * 0.62))
    by = y_in + max(0.02, (row_h_in - badge_h) * 0.42)
    draw_soft_card(canvas, x_in, by, tag_w_in, badge_h, fill=tag_fill, border=None, radius_in=0.06, shadow=False)
    draw = ImageDraw.Draw(canvas)
    draw_rich_text(
        draw, x_in + 0.03, by, tag_w_in - 0.06, badge_h, tag,
        pt=tag_pt, bold=True, role="body", color=tag_text, align="center", valign="middle", auto_fit=True,
    )
    draw_rich_text(
        draw, x_in + tag_w_in + 0.13, y_in, max(0.4, total_w_in - tag_w_in - 0.13), row_h_in, body,
        pt=body_pt, role="body", color=body_color, bold_color=bold_color, line_spacing=line_spacing, valign="middle", auto_fit=True,
    )
    return draw


def draw_conclusion_strip(
    canvas: Image.Image,
    draw: ImageDraw.ImageDraw,
    x_in: float,
    y_in: float,
    w_in: float,
    h_in: float,
    badge_text: str,
    conclusion_text: str,
    *,
    badge_fill: str,
    bar_fill: str,
    bar_border: str,
    text_color: str = "#111827",
    badge_pt: float = 12.2,
    text_pt: float = 13.0,
) -> ImageDraw.ImageDraw:
    """Draw a full-width bottom assertion/takeaway ribbon anchored by a solid theme badge."""
    draw_soft_card(canvas, x_in, y_in, w_in, h_in, fill=bar_fill, border=bar_border, border_pt=0.9, radius_in=0.07, shadow=False)
    bw = min(1.30, max(0.95, w_in * 0.11))
    draw_soft_card(canvas, x_in + 0.09, y_in + 0.06, bw, h_in - 0.12, fill=badge_fill, border=None, radius_in=0.05, shadow=False)
    draw = ImageDraw.Draw(canvas)
    draw_rich_text(
        draw, x_in + 0.11, y_in + 0.06, bw - 0.04, h_in - 0.12, badge_text,
        pt=badge_pt, bold=True, role="body", color="#FFFFFF", align="center", valign="middle", auto_fit=True,
    )
    draw_rich_text(
        draw, x_in + bw + 0.22, y_in + 0.04, max(1.0, w_in - bw - 0.34), h_in - 0.08, conclusion_text,
        pt=text_pt, bold=True, role="body", color=text_color, bold_color=badge_fill, valign="middle", auto_fit=True,
    )
    return draw


def save_2x(canvas: Image.Image, output_png: Path | str) -> Path:
    out_img = canvas.convert("RGB").resize((W_OUT, H_OUT), Image.Resampling.BICUBIC)
    out_p = Path(output_png)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_img.save(str(out_p), format="PNG")
    return out_p
