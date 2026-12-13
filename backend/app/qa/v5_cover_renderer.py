"""1920x1080 High-DPI Preview Renderer for the 5 Theme-Adaptive Academic Suites (v9.0)."""

from __future__ import annotations

from pathlib import Path
from typing import Optional, Sequence

from PIL import Image, ImageDraw

from ..builder.v5_covers import (
    _PART_WORDS,
    _SCENARIO_LABELS,
    _adaptive_cover_title_pt,
    _arch_dome_polygon_pts,
    _arch_dome_rim_pts,
    _build_meta_items,
    _clean_div_title,
    _closing_fields,
    _cover_meta_fields,
    _cusp_footer_polygon_pts,
    _cusp_footer_rim_pts,
    _deck_major,
    _deck_monogram,
    _parse_part_number,
    _resolve_affiliation,
)
from ..disciplines import get_discipline
from ..figure_factory.palettes import ScientificPalette, blend_with_white, darken_hex, get_palette, hex_to_rgb
from ..schemas.deck_spec import CoverTemplateId, DeckSpec, DesignStyle, SlideSpec, TemplatePackId
from .v5_renderer import (
    _draw_rounded_box,
    _draw_text_box,
    _px,
)


def _draw_crest(
    draw: ImageDraw.ImageDraw,
    cx_in: float,
    cy_in: float,
    size_in: float,
    stroke_hex: str,
    ea_f: str,
    lat_f: str,
    monogram: str = "Rx",
    show_l2: bool = True,
    show_l3: bool = True,
) -> None:
    r = size_in * 0.5
    col = hex_to_rgb(stroke_hex)
    if show_l2:
        draw.ellipse([_px(cx_in - r), _px(cy_in - r), _px(cx_in + r), _px(cy_in + r)], outline=col, width=3)
        ir = size_in * 0.36
        draw.ellipse([_px(cx_in - ir), _px(cy_in - ir), _px(cx_in + ir), _px(cy_in + ir)], outline=col, width=2)
    if show_l3:
        mono_scale = 13.8 if len(monogram) >= 4 else (16.2 if len(monogram) == 3 else 20.0)
        _draw_text_box(
            draw,
            cx_in - r,
            cy_in - r,
            size_in,
            size_in,
            monogram,
            size_pt=max(9.2, size_in * mono_scale),
            bold=True,
            color_hex=stroke_hex,
            align="center",
            ea_font=ea_f,
            latin_font=lat_f,
        )


def _px_pts(pts):
    return [(_px(x), _px(y)) for x, y in pts]


def render_v5_cover_preview(
    spec: SlideSpec,
    deck: DeckSpec,
    output_png: Path | str,
    layers: Sequence[str] = ("L1", "L2", "L3"),
) -> Optional[Path]:
    """Render any of the 5 theme-adaptive cover templates, V8.1 Suites 06/07/08/10, Flagship 09, or Atelier at 1920x1080."""
    from .v8_suites_renderer import render_v8_cover_preview
    v8_out = render_v8_cover_preview(spec, deck, output_png, layers=layers)
    if v8_out is not None:
        return v8_out
    from .flagship_renderer import render_flagship_cover_preview
    fg_out = render_flagship_cover_preview(spec, deck, output_png, layers=layers)
    if fg_out is not None:
        return fg_out
    from .theme_atelier_renderer import render_atelier_cover_preview
    atelier_out = render_atelier_cover_preview(spec, deck, output_png, layers=layers)
    if atelier_out is not None:
        return atelier_out
    from ..builder.v5_covers import _hex_luma, _resolve_scenario_label, _should_use_swiss_pure_white_cover

    pal: ScientificPalette = get_palette(deck.meta.palette_id)
    disc = get_discipline(getattr(deck.meta, "discipline", None))
    mono = _deck_monogram(deck, disc)
    fonts = deck.locked_standards.fonts or {}
    ea_f = fonts.get("ea", "Noto Sans SC")
    heading_ea = fonts.get("heading_ea") or ea_f
    lat_f = fonts.get("latin", "Inter")
    heading_lat = fonts.get("heading_latin") or lat_f
    show_l2, show_l3 = "L2" in layers, "L3" in layers

    title, subtitle, author, affiliation, advisor, date_str = _cover_meta_fields(spec, deck)
    univ_en = (getattr(deck.meta, "university_en", "") or "").strip()[:72]
    scen_txt = _resolve_scenario_label(deck, title)
    major_lbl = _deck_major(deck, disc)
    meta_items = _build_meta_items(author, advisor, major_lbl, date_str)
    meta_labels = [lbl for _, lbl in meta_items]

    canvas = Image.new("RGBA", (1920, 1080), (255, 255, 255, 255))
    draw = ImageDraw.Draw(canvas)

    if _should_use_swiss_pure_white_cover(deck, pal):
        accent = pal.alert if _hex_luma(pal.s1) < 42.0 and pal.alert else pal.s1
        sec_col = pal.s2 if pal.s2 and pal.s2.upper() != "#FFFFFF" else "#3C5488"
        if show_l2:
            draw.rectangle([_px(0.78), _px(0.62), _px(1.70), _px(0.675)], fill=hex_to_rgb(accent))
            draw.line([_px(1.70), _px(0.65), _px(12.55), _px(0.65)], fill=hex_to_rgb("#E5E7EB"), width=2)
            draw.line([_px(0.78), _px(4.08), _px(3.40), _px(4.08)], fill=hex_to_rgb(accent), width=3)
            bar_cols = ["#E5E7EB", "#CBD5E1", sec_col, accent]
            bar_hs = [0.62, 1.04, 1.52, 2.08]
            for bi, (bc, bh) in enumerate(zip(bar_cols, bar_hs)):
                bx = 10.92 + bi * 0.40
                draw.rectangle([_px(bx), _px(5.18 - bh), _px(bx + 0.24), _px(5.18)], fill=hex_to_rgb(bc))
            draw.line([_px(10.82), _px(5.18), _px(12.55), _px(5.18)], fill=(15, 15, 15), width=2)
            draw.line([_px(0.78), _px(5.88), _px(12.55), _px(5.88)], fill=(15, 15, 15), width=3)
            draw.line([_px(0.78), _px(5.95), _px(12.55), _px(5.95)], fill=hex_to_rgb("#D1D5DB"), width=1)
        if show_l3:
            _draw_text_box(draw, 0.78, 0.92, 5.20, 0.38, scen_txt, size_pt=14.0, bold=True, color_hex=accent, align="left", ea_font=ea_f, latin_font=lat_f)
            if affiliation:
                _draw_text_box(draw, 6.40, 0.92, 6.15, 0.38, affiliation, size_pt=14.0, color_hex="#4A4A46", align="right", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 0.78, 1.96, 9.60, 1.92, title, size_pt=_adaptive_cover_title_pt(title, 38.0), bold=True, color_hex="#0F0F0F", align="left", line_spacing=1.22, ea_font=heading_ea, latin_font=heading_lat)
            if subtitle:
                _draw_text_box(draw, 0.78, 4.30, 9.20, 0.86, subtitle, size_pt=15.0, color_hex="#4A4A46", align="left", valign="top", line_spacing=1.35, ea_font=ea_f, latin_font=lat_f)
            if meta_labels:
                cw = min(3.20, 11.77 / len(meta_labels))
                for idx, lbl in enumerate(meta_labels):
                    _draw_text_box(draw, 0.78 + idx * cw, 6.18, cw - 0.16, 0.44, lbl, size_pt=14.0, color_hex="#4A4A46", align="left", ea_font=ea_f, latin_font=lat_f)
        out_p = Path(output_png)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        canvas.convert("RGB").save(str(out_p), format="PNG")
        return out_p

    tpl = deck.meta.cover_template or CoverTemplateId.hero_band_bottom_bar

    if tpl == CoverTemplateId.hero_band_bottom_bar:
        if show_l2:
            draw.rectangle([0, 0, 1920, _px(5.96)], fill=(255, 255, 255))
            _draw_rounded_box(draw, 0.36, 0.24, 12.61, 5.44, fill_hex="#FFFFFF", border_hex="#DCE2EA", border_px=2, radius=0.02)
            draw.rectangle([0, _px(5.96), 1920, _px(6.04)], fill=hex_to_rgb(pal.s2))
            draw.rectangle([0, _px(6.04), 1920, 1080], fill=hex_to_rgb(pal.s1))
            for mi in range(3):
                draw.rectangle([_px(0.62), _px(0.48 + mi * 0.08), _px(0.88), _px(0.508 + mi * 0.08)], fill=hex_to_rgb(pal.s1))
            draw.line([_px(4.40), _px(3.30), _px(8.93), _px(3.30)], fill=hex_to_rgb(pal.s2), width=2)
        if affiliation:
            _draw_crest(draw, 9.26, 0.60, 0.46, pal.s1, ea_f, lat_f, monogram=mono, show_l2=show_l2, show_l3=show_l3)
        if show_l3:
            if affiliation:
                _draw_text_box(draw, 9.58, 0.34 if univ_en else 0.38, 3.16, 0.36 if univ_en else 0.44, affiliation, size_pt=14.5 if univ_en else 15.0, bold=True, color_hex=pal.s1, align="left", ea_font=ea_f, latin_font=lat_f)
            if univ_en:
                _draw_text_box(draw, 9.58, 0.70, 3.16, 0.24, univ_en, size_pt=9.5, color_hex="#64748B", align="left", valign="top", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 2.40, 1.24, 8.53, 0.38, scen_txt, size_pt=14.5, bold=True, color_hex=pal.s2, align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 0.90, 1.82, 11.53, 1.32, title, size_pt=_adaptive_cover_title_pt(title, 38.0), bold=True, color_hex=pal.s1, align="center", line_spacing=1.18, ea_font=heading_ea, latin_font=heading_lat)
            if subtitle:
                _draw_text_box(draw, 1.60, 3.48, 10.13, 0.68, subtitle, size_pt=14.0, color_hex="#5A6577", align="center", valign="top", line_spacing=1.24, ea_font=ea_f, latin_font=lat_f)

        if meta_labels:
            cw = min(3.20, 11.40 / len(meta_labels))
            start_x = 6.667 - (len(meta_labels) * cw) * 0.5
            for idx, lbl in enumerate(meta_labels):
                px = start_x + idx * cw
                if show_l2 and idx > 0:
                    draw.line([_px(px - 0.06), _px(6.50), _px(px - 0.06), _px(7.02)], fill=hex_to_rgb(blend_with_white(pal.s1, 0.45)), width=2)
                if show_l3:
                    _draw_text_box(draw, px + 0.04, 6.46, cw - 0.14, 0.60, lbl, size_pt=14.0, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)

    elif tpl == CoverTemplateId.floating_rounded_hero_card:
        if show_l2:
            draw.rectangle([0, _px(5.10), 1920, 1080], fill=hex_to_rgb(pal.s1))
            draw.rectangle([0, _px(5.10), 1920, _px(5.15)], fill=hex_to_rgb(pal.s2))
            _draw_rounded_box(draw, 0.0, -0.30, 13.333, 5.66, fill_hex="#FFFFFF", border_hex=None, border_px=0, radius=0.075)
            # Dual-diamond emblem at top-left matching v5_covers.py 1:1
            draw.polygon(_px_pts([(0.62, 0.42), (0.76, 0.56), (0.62, 0.70), (0.48, 0.56)]), fill=hex_to_rgb(pal.s1))
            draw.polygon(_px_pts([(0.84, 0.45), (0.95, 0.56), (0.84, 0.67), (0.73, 0.56)]), fill=(255, 255, 255), outline=hex_to_rgb(pal.s2), width=3)
            draw.line([_px(3.60), _px(3.92), _px(6.46), _px(3.92)], fill=hex_to_rgb(blend_with_white(pal.s1, 0.62)), width=2)
            draw.polygon(_px_pts([(6.6665, 3.83), (6.7565, 3.92), (6.6665, 4.01), (6.5765, 3.92)]), fill=hex_to_rgb(pal.s1))
            draw.line([_px(6.87), _px(3.92), _px(9.73), _px(3.92)], fill=hex_to_rgb(blend_with_white(pal.s1, 0.62)), width=2)
        if affiliation:
            _draw_crest(draw, 9.26, 0.56, 0.46, pal.s1, ea_f, lat_f, monogram=mono, show_l2=show_l2, show_l3=show_l3)
        if show_l3:
            if affiliation:
                _draw_text_box(draw, 9.58, 0.30 if univ_en else 0.34, 3.24, 0.36 if univ_en else 0.44, affiliation, size_pt=14.5 if univ_en else 15.0, bold=True, color_hex=pal.s1, align="left", ea_font=ea_f, latin_font=lat_f)
            if univ_en:
                _draw_text_box(draw, 9.58, 0.66, 3.24, 0.24, univ_en, size_pt=9.5, color_hex="#64748B", align="left", valign="top", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 2.00, 1.32, 9.33, 0.42, scen_txt, size_pt=16.5, bold=True, color_hex=pal.s2, align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 0.85, 1.88, 11.63, 1.24, title, size_pt=_adaptive_cover_title_pt(title, 38.0), bold=True, color_hex=pal.s1, align="center", line_spacing=1.15, ea_font=heading_ea, latin_font=heading_lat)
            if subtitle:
                _draw_text_box(draw, 1.20, 3.24, 10.93, 0.42, subtitle, size_pt=14.0, color_hex="#5A6577", align="center", ea_font=ea_f, latin_font=lat_f)

        coords_s2 = [(2.78, 5.74), (7.12, 5.74), (2.78, 6.44), (7.12, 6.44)]
        for idx, (_ico, lbl) in enumerate(meta_items):
            mx, my = coords_s2[idx]
            if show_l2:
                draw.rectangle([_px(mx + 0.06), _px(my + 0.04), _px(mx + 0.105), _px(my + 0.32)], fill=hex_to_rgb(blend_with_white(pal.s1, 0.72)))
            if show_l3:
                _draw_text_box(draw, mx + 0.22, my - 0.02, 3.92, 0.40, lbl, size_pt=14.5, color_hex="#FFFFFF", align="left", ea_font=ea_f, latin_font=lat_f)

    elif tpl == CoverTemplateId.top_bottom_bands_framed:
        if show_l2:
            draw.rectangle([0, 0, 1920, _px(5.20)], fill=hex_to_rgb(pal.s1))
            _draw_rounded_box(draw, 0.44, 0.34, 12.45, 4.52, fill_hex=None, border_hex=blend_with_white(pal.s1, 0.60), border_px=2, radius=0.015)
            draw.rectangle([0, _px(5.20), 1920, _px(5.26)], fill=(255, 255, 255))
            draw.rectangle([0, _px(5.26), 1920, _px(5.32)], fill=hex_to_rgb(pal.s2))
            draw.rectangle([0, _px(5.32), 1920, 1080], fill=(255, 255, 255))
        if affiliation:
            _draw_crest(draw, 6.667, 1.06, 0.88, "#FFFFFF", ea_f, lat_f, monogram=mono, show_l2=show_l2, show_l3=show_l3)
        if show_l3:
            _draw_text_box(draw, 2.00, 1.72, 9.33, 0.42, scen_txt, size_pt=17.0, color_hex=blend_with_white(pal.s1, 0.85), align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 0.90, 2.26, 11.53, 1.24, title, size_pt=_adaptive_cover_title_pt(title, 38.0), bold=True, color_hex="#FFFFFF", align="center", line_spacing=1.15, ea_font=heading_ea, latin_font=heading_lat)
            if subtitle:
                _draw_text_box(draw, 1.40, 3.68, 10.53, 0.42, subtitle[:64], size_pt=14.0, color_hex=blend_with_white(pal.s1, 0.78), align="center", ea_font=ea_f, latin_font=lat_f)
            aff_line_s3 = f"{affiliation}  |  {univ_en}" if (affiliation and univ_en) else (affiliation or univ_en)
            if aff_line_s3:
                _draw_text_box(draw, 1.80, 4.24, 9.73, 0.32, aff_line_s3, size_pt=11.0, color_hex=blend_with_white(pal.s1, 0.86), align="center", ea_font=ea_f, latin_font=lat_f)
        if meta_labels:
            cw = min(2.90, 11.40 / len(meta_labels))
            start_x = 6.667 - (len(meta_labels) * cw) * 0.5
            for idx, txt in enumerate(meta_labels):
                cx = start_x + idx * cw
                if show_l2:
                    draw.rectangle([_px(cx), _px(6.26), _px(cx + 0.04), _px(6.56)], fill=hex_to_rgb(pal.s1))
                if show_l3:
                    _draw_text_box(draw, cx + 0.14, 6.18, cw - 0.18, 0.46, txt, size_pt=14.5, color_hex="#242E3C", align="left", ea_font=ea_f, latin_font=lat_f)

    elif tpl == CoverTemplateId.left_aligned_rounded_panel:
        if show_l2:
            draw.rectangle([0, 0, 1920, _px(0.96)], fill=(255, 255, 255))
            draw.rectangle([0, _px(0.96), 1920, _px(4.20)], fill=hex_to_rgb(pal.s1))
            draw.rectangle([0, _px(4.20), 1920, _px(4.26)], fill=hex_to_rgb(pal.s2))
            draw.rectangle([0, _px(4.26), 1920, 1080], fill=(255, 255, 255))
            draw.rectangle([_px(0.98), _px(0.45), _px(1.42), _px(0.495)], fill=hex_to_rgb(pal.s1))
            if subtitle:
                draw.rectangle([_px(1.02), _px(4.68), _px(1.07), _px(5.56)], fill=hex_to_rgb(pal.s1))
            draw.line([_px(1.02), _px(6.02), _px(12.31), _px(6.02)], fill=hex_to_rgb("#DCE2EA"), width=2)
        if affiliation:
            _draw_crest(draw, 9.26, 0.48, 0.46, pal.s1, ea_f, lat_f, monogram=mono, show_l2=show_l2, show_l3=show_l3)
        if show_l3:
            if affiliation:
                _draw_text_box(draw, 9.58, 0.22 if univ_en else 0.26, 3.24, 0.36 if univ_en else 0.44, affiliation, size_pt=14.5 if univ_en else 15.0, bold=True, color_hex=pal.s1, align="left", ea_font=ea_f, latin_font=lat_f)
            if univ_en:
                _draw_text_box(draw, 9.58, 0.58, 3.24, 0.24, univ_en, size_pt=9.5, color_hex="#64748B", align="left", valign="top", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 0.98, 1.32, 8.20, 2.38, title, size_pt=_adaptive_cover_title_pt(title, 36.0), bold=True, color_hex="#FFFFFF", align="left", line_spacing=1.18, ea_font=heading_ea, latin_font=heading_lat)
            _draw_text_box(draw, 9.30, 2.66, 3.16, 1.08, "2026", size_pt=56.0, bold=True, color_hex=blend_with_white(pal.s1, 0.30), align="right", valign="bottom", line_spacing=0.95, ea_font=heading_ea, latin_font=heading_lat)
            if subtitle:
                _draw_text_box(draw, 1.24, 4.64, 11.10, 0.96, subtitle, size_pt=14.5, color_hex="#334155", align="left", line_spacing=1.35, ea_font=ea_f, latin_font=lat_f)
        if meta_labels:
            cw = min(2.90, 11.29 / len(meta_labels))
            for idx, lbl in enumerate(meta_labels):
                px = 1.02 + idx * cw
                if show_l3:
                    _draw_text_box(draw, px, 6.24, cw - 0.12, 0.44, lbl, size_pt=14.0, bold=True, color_hex=pal.s1, align="left", ea_font=ea_f, latin_font=lat_f)

    else:  # chevron_v_cut_banner (Suite 5 · Sweeping arch dome)
        if show_l2:
            draw.rectangle([0, 0, 1920, 1080], fill=(255, 255, 255))
            draw.polygon(_px_pts(_arch_dome_rim_pts(3.62, 4.92, thickness=0.10)), fill=hex_to_rgb(pal.s2))
            draw.polygon(_px_pts(_arch_dome_polygon_pts(3.62, 4.92)), fill=hex_to_rgb(pal.s1))
        if affiliation:
            _draw_crest(draw, 6.667, 0.94, 0.88, "#FFFFFF", ea_f, lat_f, monogram=mono, show_l2=show_l2, show_l3=show_l3)
        if show_l3:
            _draw_text_box(draw, 2.00, 1.58, 9.33, 0.42, scen_txt, size_pt=17.0, color_hex=blend_with_white(pal.s1, 0.82), align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 0.90, 2.08, 11.53, 1.24, title, size_pt=_adaptive_cover_title_pt(title, 38.0), bold=True, color_hex="#FFFFFF", align="center", line_spacing=1.15, ea_font=heading_ea, latin_font=heading_lat)
            if subtitle:
                _draw_text_box(draw, 1.40, 3.44, 10.53, 0.42, subtitle[:64], size_pt=14.0, color_hex=blend_with_white(pal.s1, 0.78), align="center", ea_font=ea_f, latin_font=lat_f)
        if meta_labels:
            cw = min(3.10, 11.44 / len(meta_labels))
            start_x = 6.667 - (len(meta_labels) * cw) * 0.5
            for idx, lbl in enumerate(meta_labels):
                px = start_x + idx * cw
                if show_l2 and idx > 0:
                    draw.line([_px(px - 0.06), _px(5.64), _px(px - 0.06), _px(6.02)], fill=hex_to_rgb("#CBD5E1"), width=2)
                if show_l3:
                    _draw_text_box(draw, px + 0.04, 5.58, cw - 0.14, 0.48, lbl, size_pt=14.5, bold=True, color_hex=pal.s1, align="center", ea_font=ea_f, latin_font=lat_f)
        if show_l3:
            note_s5 = f"{affiliation} · {univ_en}" if (affiliation and univ_en) else (affiliation or univ_en)
            if note_s5:
                _draw_text_box(draw, 1.60, 6.32, 10.13, 0.58, note_s5, size_pt=14.0, color_hex="#5A6577", align="center", line_spacing=1.22, ea_font=ea_f, latin_font=lat_f)

    out_p = Path(output_png)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(str(out_p), format="PNG")
    return out_p


def render_v5_part_divider_preview(
    spec: SlideSpec,
    deck: DeckSpec,
    output_png: Path | str,
    layers: Sequence[str] = ("L1", "L2", "L3"),
) -> Optional[Path]:
    """Render all 5 pack-differentiated Part Dividers, V8.1 Suites 06/07/08/10, Flagship 09, or Atelier at 1920x1080."""
    from .v8_suites_renderer import render_v8_divider_preview
    v8_out = render_v8_divider_preview(spec, deck, output_png, layers=layers)
    if v8_out is not None:
        return v8_out
    from .flagship_renderer import render_flagship_divider_preview
    fg_out = render_flagship_divider_preview(spec, deck, output_png, layers=layers)
    if fg_out is not None:
        return fg_out
    from .theme_atelier_renderer import render_atelier_divider_preview
    atelier_out = render_atelier_divider_preview(spec, deck, output_png, layers=layers)
    if atelier_out is not None:
        return atelier_out
    if deck.meta.cover_template is None and deck.meta.design_style == DesignStyle.zero_fill_frameless:
        return None

    pal: ScientificPalette = get_palette(deck.meta.palette_id)
    roles = pal.slide_roles()
    disc = get_discipline(getattr(deck.meta, "discipline", None))
    aff_div = _resolve_affiliation(deck)
    clean_div_t = _clean_div_title(spec.title)
    fonts = deck.locked_standards.fonts or {}
    ea_f = fonts.get("ea", "Noto Sans SC")
    heading_ea = fonts.get("heading_ea") or ea_f
    lat_f = fonts.get("latin", "Inter")
    heading_lat = fonts.get("heading_latin") or lat_f
    show_l2, show_l3 = "L2" in layers, "L3" in layers

    p_num = _parse_part_number(spec)
    num_str = f"{p_num:02d}"
    part_pill_txt = _PART_WORDS.get(p_num, f"PART {num_str}")
    sub_txt = (spec.takeaway or "").strip()
    div_desc_txt = sub_txt if sub_txt else f"{clean_div_t} · 核心要点与数据"
    chips = (spec.figure_chips or [])[:3]
    pack = getattr(deck.meta, "template_pack_id", TemplatePackId.editorial_precision)

    canvas = Image.new("RGBA", (1920, 1080), (255, 255, 255, 255))
    draw = ImageDraw.Draw(canvas)

    if pack == TemplatePackId.modular_defense:
        if show_l2:
            draw.rectangle([0, 0, _px(3.45), _px(2.24)], fill=hex_to_rgb(pal.s1))
            draw.rectangle([0, _px(2.24), _px(3.45), _px(5.26)], fill=(255, 255, 255))
            draw.rectangle([0, _px(5.26), _px(3.45), 1080], fill=hex_to_rgb(pal.s1))
        if aff_div:
            _draw_crest(draw, 9.40, 0.56, 0.50, pal.s1, ea_f, lat_f, monogram=_deck_monogram(deck, disc), show_l2=show_l2, show_l3=show_l3)
        if show_l3:
            _draw_text_box(draw, 0.25, 2.50, 2.95, 2.50, f"PART\n{part_pill_txt.split()[-1]}", size_pt=38.0, bold=True, color_hex=pal.s1, align="center", line_spacing=1.22, ea_font=ea_f, latin_font=lat_f)
            if aff_div:
                _draw_text_box(draw, 9.74, 0.34, 3.22, 0.44, aff_div, size_pt=15.0, bold=True, color_hex=pal.s1, align="left", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 4.35, 2.36, 1.15, 0.90, num_str, size_pt=40.0, bold=True, color_hex=pal.s1, align="left", ea_font=heading_ea, latin_font=heading_lat)
            _draw_text_box(draw, 5.56, 2.36, 7.20, 0.90, clean_div_t, size_pt=_adaptive_cover_title_pt(clean_div_t, 36.0), bold=True, color_hex=pal.s1, align="left", ea_font=heading_ea, latin_font=heading_lat)
            if sub_txt:
                _draw_text_box(draw, 5.56, 3.30, 7.20, 0.44, sub_txt, size_pt=15.5, color_hex=pal.ink, align="left", ea_font=ea_f, latin_font=lat_f)
            for idx, ch_txt in enumerate(chips):
                _draw_text_box(draw, 5.56, 4.02 + idx * 0.56, 6.80, 0.46, f"•   {ch_txt}", size_pt=17.5, color_hex=pal.ink, align="left", ea_font=ea_f, latin_font=lat_f)

    elif pack == TemplatePackId.executive_minimal:
        if aff_div:
            _draw_crest(draw, 9.40, 0.56, 0.50, pal.s1, ea_f, lat_f, monogram=_deck_monogram(deck, disc), show_l2=show_l2, show_l3=show_l3)
        if show_l2:
            draw.rectangle([0, _px(1.32), 1920, _px(1.40)], fill=hex_to_rgb(pal.s4))
            draw.rectangle([0, _px(1.44), 1920, _px(5.74)], fill=hex_to_rgb(pal.s1))
            draw.rectangle([0, _px(5.78), 1920, _px(5.86)], fill=hex_to_rgb(pal.s4))
            _draw_text_box(draw, 3.50, 1.66, 6.33, 0.90, f"PART {num_str}", size_pt=48.0, bold=False, color_hex=blend_with_white(pal.s3, 0.25), align="center", ea_font=ea_f, latin_font=lat_f)
        if show_l3:
            if aff_div:
                _draw_text_box(draw, 9.74, 0.34, 3.22, 0.44, aff_div, size_pt=15.0, bold=True, color_hex=pal.s1, align="left", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 1.00, 2.66, 11.33, 1.10, clean_div_t, size_pt=_adaptive_cover_title_pt(clean_div_t, 40.0), bold=True, color_hex="#FFFFFF", align="center", ea_font=heading_ea, latin_font=heading_lat)
            _draw_text_box(draw, 2.00, 4.02, 9.33, 0.96, div_desc_txt, size_pt=14.5, color_hex="#E2E8F0", align="center", line_spacing=1.30, ea_font=ea_f, latin_font=lat_f)
            for idx, ch_txt in enumerate(chips):
                _draw_text_box(draw, 2.65 + idx * 2.85, 6.26, 2.60, 0.46, f"•  {ch_txt}", size_pt=16.0, bold=True, color_hex=pal.s1, align="center", ea_font=ea_f, latin_font=lat_f)

    elif pack == TemplatePackId.journal_2026_tabs:
        if show_l2:
            for mi in range(3):
                draw.rectangle([_px(0.38), _px(0.40 + mi * 0.09), _px(0.66), _px(0.435 + mi * 0.09)], fill=hex_to_rgb(pal.s1))
            _draw_text_box(draw, 5.16, 1.12, 3.00, 0.92, num_str, size_pt=54.0, bold=True, color_hex=blend_with_white(pal.s3, 0.46), align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_rounded_box(draw, 5.56, 2.20, 2.21, 0.40, fill_hex="#F2F4F7", border_hex=None, radius=0.45)
            draw.rectangle([0, _px(5.88), 1920, _px(6.02)], fill=hex_to_rgb(blend_with_white(pal.s3, 0.52)))
            draw.rectangle([0, _px(6.02), 1920, 1080], fill=hex_to_rgb(pal.s1))
        if aff_div:
            _draw_crest(draw, 9.40, 0.56, 0.50, pal.s1, ea_f, lat_f, monogram=_deck_monogram(deck, disc), show_l2=show_l2, show_l3=show_l3)
        if show_l3:
            if aff_div:
                _draw_text_box(draw, 9.74, 0.34, 3.22, 0.44, aff_div, size_pt=15.0, bold=True, color_hex=pal.s1, align="left", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 5.56, 2.20, 2.21, 0.40, part_pill_txt, size_pt=14.5, bold=True, color_hex=pal.s1, align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 1.20, 2.86, 10.93, 1.04, clean_div_t, size_pt=_adaptive_cover_title_pt(clean_div_t, 40.0), bold=True, color_hex=pal.s1, align="center", ea_font=heading_ea, latin_font=heading_lat)
            if sub_txt and sub_txt.strip() not in (div_desc_txt or ""):
                _draw_text_box(draw, 1.80, 4.02, 9.73, 0.42, sub_txt[:68], size_pt=14.0, color_hex=pal.s2, align="center", ea_font=ea_f, latin_font=lat_f)
            for idx, ch_txt in enumerate(chips):
                _draw_text_box(draw, 2.65 + idx * 2.85, 4.72, 2.60, 0.42, f"•  {ch_txt}", size_pt=15.0, bold=True, color_hex=pal.ink, align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 2.00, 6.26, 9.33, 0.96, div_desc_txt, size_pt=14.5, color_hex="#FFFFFF", align="center", line_spacing=1.28, ea_font=ea_f, latin_font=lat_f)

    elif pack == TemplatePackId.sidebar_arch_curve:
        if show_l2:
            for mi in range(3):
                draw.rectangle([_px(0.38), _px(0.40 + mi * 0.09), _px(0.66), _px(0.435 + mi * 0.09)], fill=hex_to_rgb(pal.s1))
            _draw_text_box(draw, 5.16, 1.12, 3.00, 0.92, num_str, size_pt=54.0, bold=True, color_hex=blend_with_white(pal.s3, 0.46), align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_rounded_box(draw, 5.56, 2.20, 2.21, 0.40, fill_hex="#F2F4F7", border_hex=None, radius=0.45)
            draw.polygon(_px_pts(_cusp_footer_rim_pts(5.06, 5.92, lift=0.09)), fill=hex_to_rgb(blend_with_white(pal.s3, 0.52)))
            draw.polygon(_px_pts(_cusp_footer_polygon_pts(5.06, 5.92)), fill=hex_to_rgb(pal.s1))
        if aff_div:
            _draw_crest(draw, 9.40, 0.56, 0.50, pal.s1, ea_f, lat_f, monogram=_deck_monogram(deck, disc), show_l2=show_l2, show_l3=show_l3)
        if show_l3:
            if aff_div:
                _draw_text_box(draw, 9.74, 0.34, 3.22, 0.44, aff_div, size_pt=15.0, bold=True, color_hex=pal.s1, align="left", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 5.56, 2.20, 2.21, 0.40, part_pill_txt, size_pt=14.5, bold=True, color_hex=pal.s1, align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 1.20, 2.86, 10.93, 1.04, clean_div_t, size_pt=_adaptive_cover_title_pt(clean_div_t, 40.0), bold=True, color_hex=pal.s1, align="center", ea_font=heading_ea, latin_font=heading_lat)
            if sub_txt and sub_txt.strip() not in (div_desc_txt or ""):
                _draw_text_box(draw, 1.80, 4.02, 9.73, 0.42, sub_txt[:68], size_pt=14.0, color_hex=pal.s2, align="center", ea_font=ea_f, latin_font=lat_f)
            for idx, ch_txt in enumerate(chips):
                _draw_text_box(draw, 2.65 + idx * 2.85, 4.66, 2.60, 0.42, f"•  {ch_txt}", size_pt=15.0, bold=True, color_hex=pal.ink, align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 2.20, 6.22, 8.93, 0.98, div_desc_txt, size_pt=14.5, color_hex="#FFFFFF", align="center", line_spacing=1.28, ea_font=ea_f, latin_font=lat_f)

    else:  # editorial_precision (Suite 1)
        deep_emboss = blend_with_white(roles["c3"], 0.30)
        chip_fill = darken_hex(roles["c1"], 0.24)
        chip_border = blend_with_white(roles["c3"], 0.35)
        if aff_div:
            _draw_crest(draw, 9.40, 0.56, 0.50, pal.s1, ea_f, lat_f, monogram=_deck_monogram(deck, disc), show_l2=show_l2, show_l3=show_l3)
            if show_l3:
                _draw_text_box(draw, 9.74, 0.34, 3.22, 0.44, aff_div, size_pt=15.0, bold=True, color_hex=pal.s1, align="left", ea_font=ea_f, latin_font=lat_f)
        if show_l2:
            draw.rectangle([0, _px(1.44), 1920, _px(5.75)], fill=hex_to_rgb(roles["c1"]))
            draw.rectangle([0, _px(1.40), 1920, _px(1.44)], fill=hex_to_rgb(pal.s3))
            draw.rectangle([0, _px(5.75), 1920, _px(5.79)], fill=hex_to_rgb(pal.s4))
            _draw_text_box(draw, 5.36, 1.54, 2.61, 0.74, num_str, size_pt=48.0, bold=True, color_hex=deep_emboss, align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_rounded_box(draw, 5.56, 2.38, 2.21, 0.38, fill_hex="#FFFFFF", border_hex=None, radius=0.45)
            draw.line([_px(4.20), _px(4.52), _px(9.13), _px(4.52)], fill=hex_to_rgb(chip_border), width=2)
        if show_l3:
            _draw_text_box(draw, 5.56, 2.38, 2.21, 0.38, part_pill_txt, size_pt=14.0, bold=True, color_hex=roles["c1"], align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 1.20, 2.94, 10.93, 1.04, clean_div_t, size_pt=_adaptive_cover_title_pt(clean_div_t, 40.0), bold=True, color_hex="#FFFFFF", align="center", line_spacing=1.10, ea_font=heading_ea, latin_font=heading_lat)
            if sub_txt:
                _draw_text_box(draw, 1.80, 4.04, 9.73, 0.36, sub_txt[:72], size_pt=14.0, color_hex=blend_with_white(pal.s5, 0.38), align="center", ea_font=ea_f, latin_font=lat_f)
        chip_w, gap = 2.24, 0.36
        start_x = 6.667 - (len(chips) * chip_w + max(0, len(chips) - 1) * gap) * 0.5
        for idx, ch_txt in enumerate(chips):
            cx = start_x + idx * (chip_w + gap)
            if show_l2:
                _draw_rounded_box(draw, cx, 4.76, chip_w, 0.38, fill_hex=chip_fill, border_hex=chip_border, border_px=1, radius=0.45)
            if show_l3:
                _draw_text_box(draw, cx + 0.06, 4.76, chip_w - 0.12, 0.38, ch_txt, size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)

    out_p = Path(output_png)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(str(out_p), format="PNG")
    return out_p


def render_v5_closing_preview(
    spec: SlideSpec,
    deck: DeckSpec,
    output_png: Path | str,
    layers: Sequence[str] = ("L1", "L2", "L3"),
) -> Optional[Path]:
    """Render any of the 5 cover-matched Closing slides, V8.1 Suites 06/07/08/10, Flagship 09, or Atelier at 1920x1080."""
    from .v8_suites_renderer import render_v8_closing_preview
    v8_out = render_v8_closing_preview(spec, deck, output_png, layers=layers)
    if v8_out is not None:
        return v8_out
    from .flagship_renderer import render_flagship_closing_preview
    fg_out = render_flagship_closing_preview(spec, deck, output_png, layers=layers)
    if fg_out is not None:
        return fg_out
    from .theme_atelier_renderer import render_atelier_closing_preview
    atelier_out = render_atelier_closing_preview(spec, deck, output_png, layers=layers)
    if atelier_out is not None:
        return atelier_out
    tpl = deck.meta.cover_template
    if tpl is None:
        if deck.meta.design_style == DesignStyle.zero_fill_frameless:
            return None
        tpl = CoverTemplateId.hero_band_bottom_bar

    pal: ScientificPalette = get_palette(deck.meta.palette_id)
    disc = get_discipline(getattr(deck.meta, "discipline", None))
    fonts = deck.locked_standards.fonts or {}
    ea_f = fonts.get("ea", "Noto Sans SC")
    heading_ea = fonts.get("heading_ea") or ea_f
    lat_f = fonts.get("latin", "Inter")
    heading_lat = fonts.get("heading_latin") or lat_f
    show_l2, show_l3 = "L2" in layers, "L3" in layers

    c_title, c_sub, author, affiliation, advisor, date_str = _closing_fields(spec, deck)
    scen_kicker = _SCENARIO_LABELS.get(deck.meta.scenario.value, "汇报演示")
    major_lbl = _deck_major(deck, disc)
    meta_items = _build_meta_items(author, advisor, major_lbl, date_str)
    meta_labels = [lbl for _, lbl in meta_items]

    canvas = Image.new("RGBA", (1920, 1080), (255, 255, 255, 255))
    draw = ImageDraw.Draw(canvas)

    if tpl == CoverTemplateId.hero_band_bottom_bar:
        if show_l2:
            draw.rectangle([0, 0, 1920, _px(5.92)], fill=(255, 255, 255))
            draw.rectangle([0, _px(5.92), 1920, _px(6.04)], fill=hex_to_rgb(blend_with_white(pal.s3, 0.48)))
            draw.rectangle([0, _px(6.04), 1920, 1080], fill=hex_to_rgb(pal.s1))
            for mi in range(3):
                draw.rectangle([_px(0.38), _px(0.40 + mi * 0.09), _px(0.66), _px(0.435 + mi * 0.09)], fill=hex_to_rgb(pal.s1))
        if affiliation:
            _draw_crest(draw, 9.40, 0.56, 0.50, pal.s1, ea_f, lat_f, monogram=_deck_monogram(deck, disc), show_l2=show_l2, show_l3=show_l3)
        if show_l3:
            if affiliation:
                _draw_text_box(draw, 9.74, 0.34, 3.22, 0.44, affiliation, size_pt=16.0, bold=True, color_hex=pal.s1, align="left", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 2.40, 1.54, 8.53, 0.44, scen_kicker, size_pt=17.0, color_hex=pal.ink, align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 1.00, 2.08, 11.33, 1.24, c_title, size_pt=42.0, bold=True, color_hex=pal.s1, align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 1.60, 3.44, 10.13, 0.48, c_sub, size_pt=18.0, bold=True, color_hex=pal.s2, align="center", valign="top", ea_font=ea_f, latin_font=lat_f)
        if meta_labels:
            pw = min(2.66, (11.2 - max(0, len(meta_labels) - 1) * 0.28) / len(meta_labels))
            gap = 0.28
            sx = 6.667 - (len(meta_labels) * pw + (len(meta_labels) - 1) * gap) * 0.5
            for idx, ptxt in enumerate(meta_labels):
                px = sx + idx * (pw + gap)
                if show_l2:
                    _draw_rounded_box(draw, px, 4.30, pw, 0.48, fill_hex="#F3F6FA", border_hex="#DCE4F0", border_px=1, radius=0.45)
                if show_l3:
                    _draw_text_box(draw, px + 0.08, 4.30, pw - 0.16, 0.48, ptxt, size_pt=14.0, bold=True, color_hex=pal.s1, align="center", ea_font=ea_f, latin_font=lat_f)
        if show_l3:
            bot_parts = [p for p in (affiliation, major_lbl, f"导师：{advisor}" if advisor else "") if p]
            if bot_parts:
                _draw_text_box(draw, 1.20, 6.26, 10.93, 0.44, " · ".join(bot_parts), size_pt=14.0, color_hex="#E2E8F0", align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 2.00, 6.72 if bot_parts else 6.52, 9.33, 0.44, (deck.meta.deck_title or "感谢聆听")[:36], size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)

    elif tpl == CoverTemplateId.floating_rounded_hero_card:
        if show_l2:
            draw.rectangle([0, _px(5.10), 1920, 1080], fill=hex_to_rgb(pal.s1))
            _draw_rounded_box(draw, 0.0, -0.30, 13.333, 5.72, fill_hex="#FFFFFF", border_hex=None, border_px=0, radius=0.055)
            for mi in range(3):
                draw.rectangle([_px(0.38), _px(0.40 + mi * 0.09), _px(0.66), _px(0.435 + mi * 0.09)], fill=hex_to_rgb(pal.s1))
            draw.line([_px(2.75), _px(4.10), _px(10.58), _px(4.10)], fill=hex_to_rgb(pal.s1), width=3)
        if affiliation:
            _draw_crest(draw, 9.40, 0.56, 0.50, pal.s1, ea_f, lat_f, monogram=_deck_monogram(deck, disc), show_l2=show_l2, show_l3=show_l3)
        if show_l3:
            if affiliation:
                _draw_text_box(draw, 9.74, 0.34, 3.22, 0.44, affiliation, size_pt=16.0, bold=True, color_hex=pal.s1, align="left", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 2.00, 1.48, 9.33, 0.44, scen_kicker, size_pt=18.0, bold=True, color_hex=pal.ink, align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 0.90, 2.06, 11.53, 1.24, c_title, size_pt=42.0, bold=True, color_hex=pal.s1, align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 1.40, 3.40, 10.53, 0.44, c_sub, size_pt=18.0, bold=True, color_hex=pal.s2, align="center", ea_font=ea_f, latin_font=lat_f)
        coords_c2 = [(2.78, 5.82), (7.12, 5.82), (2.78, 6.46), (7.12, 6.46)]
        for idx, (ico, lbl) in enumerate(meta_items):
            mx, my = coords_c2[idx]
            if show_l2:
                _draw_rounded_box(draw, mx, my, 0.38, 0.38, fill_hex="#FFFFFF", border_hex=None, radius=0.18)
            if show_l3:
                _draw_text_box(draw, mx, my, 0.38, 0.38, ico, size_pt=14.0, bold=True, color_hex=pal.s1, align="center", ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, mx + 0.50, my - 0.02, 3.60, 0.42, lbl, size_pt=15.0, color_hex="#FFFFFF", align="left", ea_font=ea_f, latin_font=lat_f)

    elif tpl == CoverTemplateId.top_bottom_bands_framed:
        if show_l2:
            draw.rectangle([0, 0, 1920, _px(5.18)], fill=hex_to_rgb(pal.s1))
            draw.rectangle([0, _px(5.18), 1920, _px(5.26)], fill=(255, 255, 255))
            draw.rectangle([0, _px(5.26), 1920, _px(5.34)], fill=hex_to_rgb(pal.s2))
            draw.rectangle([0, _px(5.34), 1920, 1080], fill=(255, 255, 255))
        if affiliation:
            _draw_crest(draw, 6.667, 0.96, 0.96, "#FFFFFF", ea_f, lat_f, monogram=_deck_monogram(deck, disc), show_l2=show_l2, show_l3=show_l3)
        if show_l3:
            _draw_text_box(draw, 2.00, 1.68, 9.33, 0.44, scen_kicker, size_pt=18.5, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 0.80, 2.26, 11.73, 1.24, c_title, size_pt=42.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=heading_ea, latin_font=heading_lat)
            _draw_text_box(draw, 1.40, 3.68, 10.53, 0.44, c_sub, size_pt=18.0, bold=True, color_hex=blend_with_white(pal.s5, 0.45), align="center", ea_font=ea_f, latin_font=lat_f)
        if meta_labels:
            cw = min(2.90, 11.40 / len(meta_labels))
            sx = 6.667 - (len(meta_labels) * cw) * 0.5
            for idx, txt in enumerate(meta_labels):
                cx = sx + idx * cw
                if show_l2:
                    draw.rectangle([_px(cx), _px(6.26), _px(cx + 0.04), _px(6.56)], fill=hex_to_rgb(pal.s1))
                if show_l3:
                    _draw_text_box(draw, cx + 0.12, 6.18, cw - 0.16, 0.46, txt, size_pt=15.0, color_hex=pal.ink, align="left", ea_font=ea_f, latin_font=lat_f)

    elif tpl == CoverTemplateId.left_aligned_rounded_panel:
        if show_l2:
            draw.rectangle([0, 0, 1920, _px(0.96)], fill=(255, 255, 255))
            draw.rectangle([0, _px(0.96), 1920, _px(4.18)], fill=hex_to_rgb(pal.s1))
            draw.rectangle([0, _px(4.18), 1920, 1080], fill=(255, 255, 255))
            draw.rectangle([_px(1.02), _px(4.62), _px(1.08), _px(5.46)], fill=hex_to_rgb(pal.s1))
        if affiliation:
            _draw_crest(draw, 9.40, 0.48, 0.50, pal.s1, ea_f, lat_f, monogram=_deck_monogram(deck, disc), show_l2=show_l2, show_l3=show_l3)
        if show_l3:
            if affiliation:
                _draw_text_box(draw, 9.74, 0.26, 3.22, 0.44, affiliation, size_pt=16.0, bold=True, color_hex=pal.s1, align="left", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 0.98, 1.38, 7.20, 2.30, c_title, size_pt=40.0, bold=True, color_hex="#FFFFFF", align="left", ea_font=heading_ea, latin_font=heading_lat)
            _draw_text_box(draw, 8.32, 2.24, 4.58, 1.90, "2026", size_pt=84.0, bold=True, color_hex=blend_with_white(pal.s1, 0.28), align="right", valign="bottom", line_spacing=0.95, ea_font=heading_ea, latin_font=heading_lat)
            _draw_text_box(draw, 1.24, 4.60, 11.10, 0.90, f"{c_sub}\n欢迎交流与提问。", size_pt=15.0, color_hex=pal.ink, align="left", line_spacing=1.35, ea_font=ea_f, latin_font=lat_f)
        if meta_labels:
            pw = min(2.48, (11.2 - max(0, len(meta_labels) - 1) * 0.24) / len(meta_labels))
            gap = 0.24
            start_x = 6.667 - (len(meta_labels) * pw + (len(meta_labels) - 1) * gap) * 0.5
            for idx, lbl in enumerate(meta_labels):
                px = start_x + idx * (pw + gap)
                if show_l2:
                    _draw_rounded_box(draw, px, 6.24, pw, 0.48, fill_hex="#F2F4F7", border_hex=None, radius=0.45)
                if show_l3:
                    _draw_text_box(draw, px + 0.08, 6.24, pw - 0.16, 0.48, lbl, size_pt=14.0, bold=True, color_hex=pal.s1, align="center", ea_font=ea_f, latin_font=lat_f)

    else:  # chevron_v_cut_banner (Suite 5 · Sweeping arch dome)
        if show_l2:
            draw.polygon(_px_pts(_arch_dome_rim_pts(3.62, 4.94, thickness=0.12)), fill=hex_to_rgb(blend_with_white(pal.s3, 0.56)))
            draw.polygon(_px_pts(_arch_dome_polygon_pts(3.62, 4.94)), fill=hex_to_rgb(pal.s1))
        if affiliation:
            _draw_crest(draw, 6.667, 0.92, 0.92, "#FFFFFF", ea_f, lat_f, monogram=_deck_monogram(deck, disc), show_l2=show_l2, show_l3=show_l3)
        if show_l3:
            _draw_text_box(draw, 2.00, 1.56, 9.33, 0.42, scen_kicker, size_pt=18.5, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 0.90, 2.10, 11.53, 1.24, c_title, size_pt=42.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=heading_ea, latin_font=heading_lat)
            _draw_text_box(draw, 1.40, 3.46, 10.53, 0.44, c_sub, size_pt=18.0, bold=True, color_hex=blend_with_white(pal.s5, 0.45), align="center", ea_font=ea_f, latin_font=lat_f)
        if meta_labels:
            pw = min(2.48, (11.2 - max(0, len(meta_labels) - 1) * 0.24) / len(meta_labels))
            gap = 0.24
            start_x = 6.667 - (len(meta_labels) * pw + (len(meta_labels) - 1) * gap) * 0.5
            for idx, lbl in enumerate(meta_labels):
                px = start_x + idx * (pw + gap)
                if show_l2:
                    _draw_rounded_box(draw, px, 5.58, pw, 0.46, fill_hex="#F2F4F7", border_hex=None, radius=0.45)
                if show_l3:
                    _draw_text_box(draw, px + 0.08, 5.58, pw - 0.16, 0.46, lbl, size_pt=14.0, bold=True, color_hex=pal.s1, align="center", ea_font=ea_f, latin_font=lat_f)

    out_p = Path(output_png)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(str(out_p), format="PNG")
    return out_p
