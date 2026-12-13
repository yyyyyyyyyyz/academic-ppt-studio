"""Slide Preview Renderer — LibreOffice soffice (when available) + Deterministic High-Res PIL Layer Renderer."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

from PIL import Image, ImageDraw, ImageFont

from ..builder.academic_extras import (
    apply_safe_figure_scale,
    composite_complex_latex_equations_pil,
    render_citation_footer_pil,
    render_three_line_table_pil,
    resolve_body_font_pt,
    resolve_column_split,
)
from ..builder.v5_layouts import extract_visual_metric_bars
from ..builder.xml_utils import normalize_scientific_markup, parse_markup_segments
from ..figure_factory.palettes import ScientificPalette, blend_with_white, get_palette, hex_to_rgb
from ..figure_factory.vector_mech import compute_external_bitangents
from ..schemas.deck_spec import DeckSpec, DesignStyle, FigureBoxIn, LayoutId, SlideSpec, SlideType, TableData, V5_LAYOUT_IDS
from .font_resolver import resolve_pil_font
from .v5_cover_renderer import (
    render_v5_closing_preview,
    render_v5_cover_preview,
    render_v5_part_divider_preview,
)
from .v5_renderer import render_v5_slide_preview, render_v5_toc_preview


SCALE_PX_PER_IN = 144.0  # 13.333 * 144 = 1920 x 1080 Full-HD crisp preview


def _load_font(
    size_pt: float,
    bold: bool = False,
    is_latin: bool = False,
    ea_font: str = "Noto Sans SC",
    latin_font: str = "Inter",
) -> ImageFont.FreeTypeFont:
    px = max(12, int(round(size_pt * (SCALE_PX_PER_IN / 72.0))))
    return resolve_pil_font(px, is_cjk=not is_latin, bold=bold, ea_font=ea_font, latin_font=latin_font)


def _in_to_px(val: float) -> int:
    return int(round(val * SCALE_PX_PER_IN))


def _has_cjk(text: str) -> bool:
    return any("\u4e00" <= ch <= "\u9fff" for ch in text)


def _draw_wrapped_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    x: int,
    y: int,
    max_w: int,
    font: ImageFont.FreeTypeFont,
    color: Tuple[int, int, int],
    line_spacing: float = 1.4,
    align: str = "left",
    bold: bool = False,
    ea_font: str = "Noto Sans SC",
    latin_font: str = "Inter",
) -> None:
    norm_raw = normalize_scientific_markup(text or "")
    has_markup = ("_{" in norm_raw) or ("^{" in norm_raw)
    clean = norm_raw.replace("_{", "").replace("^{", "").replace("}", "")
    font_sz = font.size if hasattr(font, "size") else 18
    path_low = str(getattr(font, "path", "")).lower()
    bold_guess = bold or ("bd" in path_low) or ("bold" in path_low)
    if _has_cjk(clean):
        font = _load_font(font_sz / (SCALE_PX_PER_IN / 72.0), bold=bold_guess, is_latin=False, ea_font=ea_font, latin_font=latin_font)

    def _draw_markup_line(raw_line: str, tx: int, cy: int) -> None:
        if not has_markup or (("_{" not in raw_line) and ("^{" not in raw_line)):
            draw.text((tx, cy), raw_line.replace("_{", "").replace("^{", "").replace("}", ""), font=font, fill=color)
            return
        sub_pt = max(9.0, (font_sz / (SCALE_PX_PER_IN / 72.0)) * 0.68)
        sub_font = _load_font(sub_pt, bold=bold_guess, is_latin=not _has_cjk(raw_line), ea_font=ea_font, latin_font=latin_font)
        cx = tx
        for seg, kind in parse_markup_segments(raw_line):
            if not seg:
                continue
            f_use = sub_font if kind in ("sub", "sup") else font
            dy = int(round(font_sz * 0.28)) if kind == "sub" else (int(round(-font_sz * 0.14)) if kind == "sup" else 0)
            draw.text((cx, cy + dy), seg, font=f_use, fill=color)
            bb = draw.textbbox((0, 0), seg, font=f_use)
            cx += max(0, bb[2] - bb[0])

    lines: List[str] = []
    for raw_ln in (norm_raw if has_markup else clean).split("\n"):
        if not raw_ln:
            lines.append("")
            continue
        cur = ""
        plain_ln = raw_ln.replace("_{", "").replace("^{", "").replace("}", "")
        if not has_markup:
            tokens = raw_ln.split(" ") if not _has_cjk(raw_ln) else list(raw_ln)
            sep = " " if not _has_cjk(raw_ln) else ""
        else:
            # Keep _{...} / ^{...} atomic during wrap
            import re as _re
            tokens = _re.findall(r"[_^]\{[^}]+\}|[^\s_^]+|\s+", raw_ln) if not _has_cjk(plain_ln) else _re.findall(r"[_^]\{[^}]+\}|.", raw_ln)
            sep = ""
        for tok in tokens:
            test = f"{cur}{sep}{tok}" if cur else tok
            test_plain = test.replace("_{", "").replace("^{", "").replace("}", "")
            bbox = draw.textbbox((0, 0), test_plain, font=font)
            if (bbox[2] - bbox[0]) > max_w and cur.strip():
                lines.append(cur)
                cur = tok.lstrip() if sep == "" and not _has_cjk(plain_ln) else tok
            else:
                cur = test
        if cur:
            lines.append(cur)

    line_h = int(round(font_sz * line_spacing))
    cy = y
    for ln in lines:
        ln_plain = ln.replace("_{", "").replace("^{", "").replace("}", "")
        bbox = draw.textbbox((0, 0), ln_plain, font=font)
        lw = bbox[2] - bbox[0]
        tx = x
        if align == "center":
            tx = x + (max_w - lw) // 2
        elif align == "right":
            tx = x + max_w - lw
        _draw_markup_line(ln, tx, cy)
        cy += line_h


def render_slide_preview_png(
    spec: SlideSpec,
    deck: DeckSpec,
    output_png: Path | str,
    layers: Sequence[str] = ("L1", "L2", "L3"),
) -> Path:
    """Render a high-res PNG preview of a SlideSpec with optional L1/L2/L3 layer toggling."""
    if spec.slide_type == SlideType.cover:
        cov_out = render_v5_cover_preview(spec, deck, output_png, layers=layers)
        if cov_out is not None:
            return cov_out
    if spec.slide_type == SlideType.part_divider:
        div_out = render_v5_part_divider_preview(spec, deck, output_png, layers=layers)
        if div_out is not None:
            return div_out
    if spec.slide_type == SlideType.closing:
        cls_out = render_v5_closing_preview(spec, deck, output_png, layers=layers)
        if cls_out is not None:
            return cls_out
    if spec.slide_type == SlideType.toc and deck.meta.design_style != DesignStyle.zero_fill_frameless:
        return render_v5_toc_preview(spec, deck, output_png, layers=layers)
    from .v8_suites_renderer import render_v8_content_preview
    v8_out = render_v8_content_preview(spec, deck, output_png, layers=layers)
    if v8_out is not None:
        return v8_out
    if spec.layout_id in V5_LAYOUT_IDS:
        v5_out = render_v5_slide_preview(spec, deck, output_png, layers=layers)
        if v5_out is not None:
            return v5_out
    w, h = 1920, 1080
    pal = get_palette(deck.meta.palette_id)
    v_theme = (getattr(deck.meta, "visual_theme", "") or "classic_white").strip()
    fonts_cfg = deck.locked_standards.fonts or {}
    ea_f = fonts_cfg.get("ea", "Noto Sans SC")
    heading_ea = fonts_cfg.get("heading_ea") or ea_f
    lat_f = fonts_cfg.get("latin", "Inter")
    mono_f = fonts_cfg.get("mono") or lat_f

    if v_theme in ("glassmorphism", "morandi_editorial", "bento_grid"):
        from .theme_atelier_renderer import create_themed_content_canvas
        canvas = create_themed_content_canvas(deck, pal, spec.slide_no)
    else:
        canvas = Image.new("RGBA", (w, h), (255, 255, 255, 255))
    draw = ImageDraw.Draw(canvas)
    total = len(deck.slides)

    show_l1 = "L1" in layers
    show_l2 = "L2" in layers
    show_l3 = "L3" in layers

    s1 = hex_to_rgb(pal.s1)
    s2 = hex_to_rgb(pal.s2)
    s3 = hex_to_rgb(pal.s3)
    ink = hex_to_rgb(pal.ink)
    muted = hex_to_rgb(pal.muted)
    line_c = hex_to_rgb(pal.line)
    alert_c = hex_to_rgb(pal.alert)

    lx, lw, rx, rw = resolve_column_split(
        0.46,
        12.40,
        spec.column_ratio,
        default_left_frac=0.50 if spec.layout_id == LayoutId.split_50_50 else 0.63,
        gap_in=0.46,
    )
    div_x = lx + lw + 0.23
    is_two_col = spec.layout_id in (LayoutId.frameless_63_37, LayoutId.split_50_50) and bool(spec.column_ratio)
    is_tlt = spec.layout_id == LayoutId.three_line_table
    body_pt = resolve_body_font_pt(spec, 18.0)
    has_valid_fig_png = bool(
        spec.figure_spec
        and any(a.png_path and Path(a.png_path).is_file() for a in spec.figure_spec.assets)
    )

    # Resolve shared figure box once so Layer 1 image and Layer 3 caption always match (fixes #12 orphan caption)
    resolved_fig_box: Optional[FigureBoxIn] = None
    if spec.figure_spec:
        if is_tlt and has_valid_fig_png:
            _, _, trx, trw = resolve_column_split(0.56, 12.20, spec.column_ratio, default_left_frac=0.54, gap_in=0.30)
            raw_box = FigureBoxIn(left=trx, top=1.64, width=trw, height=4.60)
        elif is_two_col:
            raw_box = FigureBoxIn(left=lx, top=spec.figure_spec.box_in.top, width=lw, height=spec.figure_spec.box_in.height)
        elif spec.layout_id == LayoutId.full_roadmap and has_valid_fig_png and spec.insights:
            fb = spec.figure_spec.box_in
            cap_reserve = 0.44 if spec.figure_spec.caption else 0.16
            max_bot = 5.88 - cap_reserve
            safe_top = min(fb.top, 1.72)
            safe_h = min(fb.height, max(2.60, max_bot - safe_top))
            raw_box = FigureBoxIn(left=fb.left, top=safe_top, width=fb.width, height=safe_h)
        else:
            raw_box = spec.figure_spec.box_in
        resolved_fig_box = apply_safe_figure_scale(raw_box, getattr(spec, "figure_scale", 1.0))
        if spec.layout_id == LayoutId.full_roadmap and has_valid_fig_png and spec.insights:
            max_bot = 5.44 if spec.figure_spec.caption else 5.72
            if resolved_fig_box.top + resolved_fig_box.height > max_bot:
                resolved_fig_box = FigureBoxIn(
                    left=resolved_fig_box.left,
                    top=resolved_fig_box.top,
                    width=resolved_fig_box.width,
                    height=max(2.40, max_bot - resolved_fig_box.top),
                )

    # Layer 1: Scientific figure PNGs
    if show_l1 and spec.figure_spec and resolved_fig_box is not None:
        box = resolved_fig_box
        for asset in spec.figure_spec.assets:
            if not asset.png_path or not Path(asset.png_path).exists():
                continue
            nb = asset.norm_box if len(asset.norm_box) == 4 else [0.0, 0.0, 1.0, 1.0]
            ax = _in_to_px(box.left + nb[0] * box.width)
            ay = _in_to_px(box.top + nb[1] * box.height)
            aw = _in_to_px(nb[2] * box.width)
            ah = _in_to_px(nb[3] * box.height)
            with Image.open(asset.png_path) as im:
                rgba = im.convert("RGBA")
                if asset.engine.value == "chemdraw_rdkit" and asset.physical_width_in and asset.physical_height_in:
                    lock_w = _in_to_px(asset.physical_width_in)
                    lock_h = _in_to_px(asset.physical_height_in)
                    scale = min(1.0, aw / max(lock_w, 1), ah / max(lock_h, 1))
                    nw = max(1, int(round(lock_w * scale)))
                    nh = max(1, int(round(lock_h * scale)))
                else:
                    scale = min(aw / max(rgba.width, 1), ah / max(rgba.height, 1))
                    nw = max(1, int(round(rgba.width * scale)))
                    nh = max(1, int(round(rgba.height * scale)))
                resized = rgba.resize((nw, nh), Image.Resampling.LANCZOS)
                px = ax + (aw - nw) // 2
                py = ay + (ah - nh) // 2
                canvas.alpha_composite(resized, dest=(px, py))

    # Layer 2: Vector skeletons & overlays
    if show_l2:
        if spec.slide_type == SlideType.content:
            if v_theme in ("glassmorphism", "morandi_editorial", "bento_grid"):
                from .theme_atelier_renderer import render_themed_slide_chrome_l2
                render_themed_slide_chrome_l2(canvas, draw, spec, deck, pal, is_tlt=is_tlt)
                draw = ImageDraw.Draw(canvas)
            else:
                if total >= 11:
                    seg_w = 12.40 / total
                    for i in range(total):
                        col = s1 if i + 1 == spec.slide_no else (hex_to_rgb(pal.s4) if i + 1 < spec.slide_no else line_c)
                        draw.rectangle([_in_to_px(0.46 + i * seg_w), _in_to_px(0.08), _in_to_px(0.46 + (i + 1) * seg_w - 0.03), _in_to_px(0.125)], fill=col)

                draw.line([_in_to_px(0.46), _in_to_px(1.48), _in_to_px(1.71), _in_to_px(1.48)], fill=s1, width=3)
                draw.line([_in_to_px(1.71), _in_to_px(1.48), _in_to_px(12.86), _in_to_px(1.48)], fill=line_c, width=1)
                draw.line([_in_to_px(0.46), _in_to_px(6.94), _in_to_px(12.86), _in_to_px(6.94)], fill=line_c, width=1)

            if spec.layout_id == LayoutId.frameless_63_37:
                dx = div_x if is_two_col else 8.42
                bx_bar = rx if is_two_col else 8.68
                draw.line([_in_to_px(dx), _in_to_px(1.72), _in_to_px(dx), _in_to_px(6.72)], fill=line_c, width=1)
                if not (spec.table_data and spec.table_data.headers):
                    cur_y = 1.70 + (1.18 if spec.kpis else 0.0)
                    for _ in spec.insights[:3]:
                        draw.rectangle([_in_to_px(bx_bar), _in_to_px(cur_y + 0.06), _in_to_px(bx_bar + 0.042), _in_to_px(cur_y + 0.38)], fill=s1)
                        cur_y += 1.32
            elif spec.layout_id == LayoutId.split_50_50:
                dx = div_x if is_two_col else 6.72
                draw.line([_in_to_px(dx), _in_to_px(1.72), _in_to_px(dx), _in_to_px(6.72)], fill=line_c, width=1)
        elif spec.slide_type == SlideType.cover:
            draw.line([_in_to_px(0.65), _in_to_px(1.35), _in_to_px(2.25), _in_to_px(1.35)], fill=s1, width=5)
            draw.line([_in_to_px(0.65), _in_to_px(5.10), _in_to_px(6.80), _in_to_px(5.10)], fill=line_c, width=1)

        if spec.figure_spec:
            for ov in spec.figure_spec.native_overlays:
                col = hex_to_rgb(pal.token(ov.color_token))
                if ov.type == "zoom_lens_frame" and ov.source_circle_in and ov.target_circle_in:
                    sx, sy, sr = ov.source_circle_in
                    tx, ty, tr = ov.target_circle_in
                    draw.ellipse([_in_to_px(sx - sr), _in_to_px(sy - sr), _in_to_px(sx + sr), _in_to_px(sy + sr)], outline=col, width=2)
                    draw.ellipse([_in_to_px(tx - tr), _in_to_px(ty - tr), _in_to_px(tx + tr), _in_to_px(ty + tr)], outline=col, width=3)
                    for p1, p2 in compute_external_bitangents((sx, sy, sr), (tx, ty, tr)):
                        draw.line([_in_to_px(p1[0]), _in_to_px(p1[1]), _in_to_px(p2[0]), _in_to_px(p2[1])], fill=col, width=2)
                elif ov.type in ("arrow", "dashed_connector", "reaction_arrow") and ov.from_in and ov.to_in:
                    x1, y1 = _in_to_px(ov.from_in[0]), _in_to_px(ov.from_in[1])
                    x2, y2 = _in_to_px(ov.to_in[0]), _in_to_px(ov.to_in[1])
                    draw.line([x1, y1, x2, y2], fill=col, width=3)
                    # Draw arrowhead at (x2, y2)
                    import math
                    ang = math.atan2(y2 - y1, x2 - x1)
                    ah_len = 12
                    p_left = (x2 - ah_len * math.cos(ang - 0.45), y2 - ah_len * math.sin(ang - 0.45))
                    p_right = (x2 - ah_len * math.cos(ang + 0.45), y2 - ah_len * math.sin(ang + 0.45))
                    draw.polygon([(x2, y2), p_left, p_right], fill=col)
                    if ov.label and show_l3:
                        mx = _in_to_px(0.5 * (ov.from_in[0] + ov.to_in[0]) - 0.85)
                        my = _in_to_px(min(ov.from_in[1], ov.to_in[1]) - 0.36)
                        _draw_wrapped_text(draw, ov.label, mx, my, _in_to_px(1.70), _load_font(14.0, True, True), col, 1.1, align="center")

    # Layer 3: Native typography
    if show_l3:
        if spec.slide_type == SlideType.cover:
            _draw_wrapped_text(draw, spec.eyebrow, _in_to_px(0.65), _in_to_px(0.92), _in_to_px(6.4), _load_font(14.5, True, True), s3)
            _draw_wrapped_text(draw, deck.meta.deck_title, _in_to_px(0.65), _in_to_px(1.56), _in_to_px(6.5), _load_font(28.0, True), s1, 1.25)
            _draw_wrapped_text(draw, deck.meta.deck_subtitle, _in_to_px(0.65), _in_to_px(3.32), _in_to_px(6.4), _load_font(18.0), muted, 1.4)
            _draw_wrapped_text(draw, f"汇报人：{deck.meta.author}   |   {deck.meta.affiliation}", _in_to_px(0.65), _in_to_px(5.26), _in_to_px(6.4), _load_font(18.0, True), ink)
        elif spec.slide_type == SlideType.closing:
            _draw_wrapped_text(draw, spec.title or "敬请各位专家批评指正", _in_to_px(1.5), _in_to_px(2.60), _in_to_px(10.33), _load_font(32.0, True), s1, align="center")
            _draw_wrapped_text(draw, spec.takeaway or f"{deck.meta.author} · {deck.meta.affiliation}", _in_to_px(1.8), _in_to_px(3.70), _in_to_px(9.73), _load_font(18.0), muted, align="center")
        elif spec.slide_type == SlideType.part_divider:
            _draw_wrapped_text(draw, spec.eyebrow, _in_to_px(1.1), _in_to_px(2.45), _in_to_px(11.0), _load_font(15.0, True, True), s3)
            _draw_wrapped_text(draw, spec.title, _in_to_px(1.1), _in_to_px(3.05), _in_to_px(11.0), _load_font(30.0, True), s1)
        else:
            _draw_wrapped_text(draw, spec.eyebrow, _in_to_px(0.46), _in_to_px(0.23), _in_to_px(8.50), _load_font(14.25, True, True, ea_font=ea_f, latin_font=mono_f), s3, bold=True, ea_font=ea_f, latin_font=mono_f)
            _draw_wrapped_text(draw, f"{spec.slide_no:02d} / {total:02d}", _in_to_px(11.60), _in_to_px(0.23), _in_to_px(1.27), _load_font(14.25, True, True, ea_font=ea_f, latin_font=mono_f), muted, align="right", bold=True, ea_font=ea_f, latin_font=mono_f)
            _draw_wrapped_text(draw, spec.title, _in_to_px(0.46), _in_to_px(0.52), _in_to_px(12.40), _load_font(24.0, True, ea_font=heading_ea, latin_font=lat_f), s1, 1.1, bold=True, ea_font=heading_ea, latin_font=lat_f)
            if spec.takeaway:
                _draw_wrapped_text(draw, spec.takeaway, _in_to_px(0.46), _in_to_px(1.03), _in_to_px(12.40), _load_font(18.0, ea_font=ea_f, latin_font=lat_f), (51, 65, 85), 1.2, ea_font=ea_f, latin_font=lat_f)
            if spec.figure_spec and resolved_fig_box is not None:
                box = resolved_fig_box
                has_any_png = has_valid_fig_png
                if show_l3 and has_any_png:
                    for asset in spec.figure_spec.assets:
                        if asset.label:
                            nb = asset.norm_box if len(asset.norm_box) == 4 else [0.0, 0.0, 1.0, 1.0]
                            a_left = box.left + nb[0] * box.width
                            a_top = box.top + nb[1] * box.height
                            a_w = nb[2] * box.width
                            a_h = nb[3] * box.height
                            lbl_top = (a_top + a_h + 0.04) if (nb[1] + nb[3] <= 0.90) else (a_top + a_h - 0.34)
                            _draw_wrapped_text(
                                draw, asset.label,
                                _in_to_px(a_left), _in_to_px(lbl_top),
                                _in_to_px(a_w), _load_font(14.0, True, True, ea_font=ea_f, latin_font=lat_f), ink, 1.15, align="center", bold=True, ea_font=ea_f, latin_font=lat_f,
                            )
                if has_any_png and spec.figure_spec.caption:
                    if spec.layout_id == LayoutId.full_roadmap and spec.insights:
                        cap_top = min(box.top + box.height + 0.06, 5.52)
                    else:
                        cap_top = min(max(box.top + box.height + 0.08, 6.22 if spec.layout_id == LayoutId.frameless_63_37 else box.top + box.height + 0.08), 6.34)
                    _draw_wrapped_text(draw, spec.figure_spec.caption, _in_to_px(box.left), _in_to_px(cap_top), _in_to_px(box.width), _load_font(13.5, False, True, ea_font=ea_f, latin_font=mono_f), muted, 1.15, ea_font=ea_f, latin_font=mono_f)
            _draw_wrapped_text(draw, spec.footer_left, _in_to_px(0.46), _in_to_px(7.02), _in_to_px(8.2), _load_font(14.0, False, True, ea_font=ea_f, latin_font=lat_f), muted, ea_font=ea_f, latin_font=lat_f)
            footer_right_txt = (deck.meta.affiliation or "").strip()
            if footer_right_txt:
                _draw_wrapped_text(draw, footer_right_txt, _in_to_px(9.10), _in_to_px(7.02), _in_to_px(3.76), _load_font(14.0, False, True, ea_font=ea_f, latin_font=lat_f), muted, align="right", ea_font=ea_f, latin_font=lat_f)

            if spec.slide_type == SlideType.toc:
                for idx, item in enumerate((spec.toc_items or [])[:6]):
                    y = 2.05 + idx * 0.78
                    _draw_wrapped_text(draw, f"0{idx+1}   {item}", _in_to_px(0.85), _in_to_px(y), _in_to_px(11.2), _load_font(20.0, True), ink)
            elif is_tlt or (spec.table_data and spec.table_data.headers):
                if spec.table_data and spec.table_data.headers:
                    td = spec.table_data
                else:
                    kpi_list = (spec.kpis or [])[:4]
                    ins_list = spec.insights or []
                    if kpi_list:
                        notes = []
                        for idx_k in range(len(kpi_list)):
                            if idx_k < len(ins_list):
                                ins_k = ins_list[idx_k]
                                note_txt = (f"{ins_k.heading}：{ins_k.body}" if ins_k.heading else ins_k.body).strip()
                                notes.append(note_txt[:34])
                            else:
                                notes.append("")
                        if any(notes):
                            td = TableData(
                                headers=["项目 / 维度", "核心指标", "要点说明"],
                                rows=[[k.label, k.value, notes[i] or "关键观测项"] for i, k in enumerate(kpi_list)],
                                caption="",
                                highlight_best=False,
                            )
                        else:
                            td = TableData(
                                headers=["项目 / 维度", "核心指标"],
                                rows=[[k.label, k.value] for k in kpi_list],
                                caption="",
                                highlight_best=False,
                            )
                    elif ins_list:
                        td = TableData(
                            headers=["项目 / 维度", "关键特征", "要点说明"],
                            rows=[[ins.heading, ins.highlight or "核心项", ins.body[:36]] for ins in ins_list[:4]],
                            caption="",
                            highlight_best=False,
                        )
                    else:
                        td = TableData(
                            headers=["项目 / 维度", "核心指标"],
                            rows=[["示例项", "待补充"]],
                            caption="",
                            highlight_best=False,
                        )
                has_fig_img = has_valid_fig_png
                if is_tlt and not has_fig_img:
                    t_left, t_top, t_w = 0.56, 1.76, 12.20
                    max_h = 3.55 if spec.insights else 4.55
                elif is_tlt and has_fig_img:
                    tlx, tlw, _, _ = resolve_column_split(0.56, 12.20, spec.column_ratio, default_left_frac=0.54, gap_in=0.30)
                    t_left, t_top, t_w, max_h = tlx, 1.68, tlw, 4.55
                else:
                    t_left, t_top, t_w, max_h = (rx, 1.72, rw, 3.0) if is_two_col else (8.68, 1.72, 4.18, 3.0)
                t_bot = render_three_line_table_pil(
                    draw, td, pal,
                    left_in=t_left, top_in=t_top, width_in=t_w, max_height_in=max_h,
                    scale_px=SCALE_PX_PER_IN,
                    load_font_fn=lambda pt, bold=False: _load_font(pt, bold=bold, is_latin=False, ea_font=ea_f, latin_font=lat_f),
                    body_pt=max(14.0, min(18.0, spec.body_font_pt or 14.5)),
                )
                if is_tlt and not has_fig_img and spec.insights and t_bot + 0.40 < 6.30:
                    ins_y = t_bot + 0.25
                    n_ins = min(3, len(spec.insights))
                    cw = (t_w - 0.24 * (n_ins - 1)) / n_ins
                    for i, ins in enumerate(spec.insights[:3]):
                        ix = t_left + i * (cw + 0.24)
                        _draw_wrapped_text(draw, f"{ins.index}  {ins.heading}", _in_to_px(ix), _in_to_px(ins_y), _in_to_px(cw), _load_font(15.0, True, ea_font=heading_ea, latin_font=lat_f), s1, 1.15, bold=True, ea_font=heading_ea, latin_font=lat_f)
                        _draw_wrapped_text(draw, ins.body[:52], _in_to_px(ix), _in_to_px(ins_y + 0.34), _in_to_px(cw), _load_font(body_pt if spec.body_font_pt else 14.5, ea_font=ea_f, latin_font=lat_f), ink, 1.25, ea_font=ea_f, latin_font=lat_f)
                elif not is_tlt:
                    cur_y = t_bot + 0.20
                    for ins in spec.insights[:2]:
                        if show_l2:
                            draw.rectangle([_in_to_px(t_left), _in_to_px(cur_y + 0.06), _in_to_px(t_left + 0.042), _in_to_px(cur_y + 0.38)], fill=s1)
                        _draw_wrapped_text(draw, f"{ins.index}  {ins.heading}", _in_to_px(t_left + 0.14), _in_to_px(cur_y), _in_to_px(t_w - 0.14), _load_font(18.0, True, ea_font=heading_ea, latin_font=lat_f), ink, 1.15, bold=True, ea_font=heading_ea, latin_font=lat_f)
                        _draw_wrapped_text(draw, ins.body, _in_to_px(t_left + 0.14), _in_to_px(cur_y + 0.38), _in_to_px(t_w - 0.14), _load_font(body_pt, ea_font=ea_f, latin_font=lat_f), ink, 1.38, ea_font=ea_f, latin_font=lat_f)
                        cur_y += 1.32
            elif spec.layout_id == LayoutId.full_roadmap:
                ins_list = list(spec.insights or [])
                if has_valid_fig_png:
                    if ins_list:
                        n_ins = min(3, len(ins_list))
                        col_w = 12.2 / max(n_ins, 1)
                        for idx, ins in enumerate(ins_list[:3]):
                            ix = 0.56 + idx * col_w
                            _draw_wrapped_text(draw, f"{ins.index}  {ins.heading}", _in_to_px(ix), _in_to_px(5.95), _in_to_px(col_w - 0.25), _load_font(17.5, True, ea_font=heading_ea, latin_font=lat_f), s1, 1.1, bold=True, ea_font=heading_ea, latin_font=lat_f)
                            _draw_wrapped_text(draw, ins.body[:54], _in_to_px(ix), _in_to_px(6.30), _in_to_px(col_w - 0.25), _load_font(14.5, ea_font=ea_f, latin_font=lat_f), ink, 1.24, ea_font=ea_f, latin_font=lat_f)
                else:
                    # Native structured horizontal milestone roadmap when no external PNG exists (fixes empty #05/#09)
                    stages = ins_list[:4]
                    if not stages:
                        stages = []
                    n_st = max(3, min(4, len(stages))) if stages else 3
                    gap_x = 0.28
                    tot_w = 12.20
                    card_w = (tot_w - gap_x * (n_st - 1)) / n_st
                    track_y = 2.26
                    if show_l1 or show_l2:
                        draw.line([_in_to_px(0.56 + card_w * 0.5), _in_to_px(track_y), _in_to_px(0.56 + tot_w - card_w * 0.5), _in_to_px(track_y)], fill=line_c, width=3)
                    pale_s1 = hex_to_rgb(blend_with_white(pal.s1, 0.90))
                    soft_bg = (246, 247, 250)
                    for si in range(n_st):
                        cx_card = 0.56 + si * (card_w + gap_x)
                        mid_x = cx_card + card_w * 0.5
                        st_item = stages[si] if si < len(stages) else None
                        st_idx = st_item.index if st_item else f"0{si + 1}"
                        st_head = (st_item.heading if st_item else f"阶段 {si + 1}")[:14]
                        st_body = (st_item.body if st_item else (spec.takeaway or "按计划推进阶段目标"))[:74]
                        st_hl = (st_item.highlight if st_item and st_item.highlight else f"STAGE {si + 1:02d}")[:12]
                        r_nd = 0.24
                        if show_l1 or show_l2:
                            draw.ellipse([_in_to_px(mid_x - r_nd), _in_to_px(track_y - r_nd), _in_to_px(mid_x + r_nd), _in_to_px(track_y + r_nd)], fill=s1 if si == n_st - 1 else (255, 255, 255), outline=s1, width=3)
                            draw.rounded_rectangle([_in_to_px(cx_card), _in_to_px(2.74), _in_to_px(cx_card + card_w), _in_to_px(5.78)], radius=10, fill=pale_s1 if si == n_st - 1 else soft_bg, outline=line_c, width=2)
                            draw.rectangle([_in_to_px(cx_card + 0.16), _in_to_px(2.86), _in_to_px(cx_card + 0.56), _in_to_px(2.91)], fill=s1)
                            if si < n_st - 1:
                                ax0 = cx_card + card_w + 0.05
                                ax1 = ax0 + gap_x - 0.10
                                ay_m = 4.26
                                draw.line([_in_to_px(ax0), _in_to_px(ay_m), _in_to_px(ax1), _in_to_px(ay_m)], fill=s1, width=2)
                        if show_l3:
                            _draw_wrapped_text(draw, st_idx, _in_to_px(mid_x - r_nd), _in_to_px(track_y - 0.13), _in_to_px(r_nd * 2), _load_font(13.0, True, True, ea_font=ea_f, latin_font=mono_f), (255, 255, 255) if si == n_st - 1 else s1, 1.0, align="center", bold=True, ea_font=ea_f, latin_font=mono_f)
                            _draw_wrapped_text(draw, st_head, _in_to_px(cx_card + 0.16), _in_to_px(3.04), _in_to_px(card_w - 0.32), _load_font(16.5, True, ea_font=heading_ea, latin_font=lat_f), s1, 1.18, bold=True, ea_font=heading_ea, latin_font=lat_f)
                            _draw_wrapped_text(draw, st_body, _in_to_px(cx_card + 0.16), _in_to_px(3.56), _in_to_px(card_w - 0.32), _load_font(14.5, ea_font=ea_f, latin_font=lat_f), ink, 1.32, ea_font=ea_f, latin_font=lat_f)
                            _draw_wrapped_text(draw, f"▪ {st_hl}", _in_to_px(cx_card + 0.16), _in_to_px(5.26), _in_to_px(card_w - 0.32), _load_font(13.5, True, ea_font=ea_f, latin_font=mono_f), s2, 1.1, bold=True, ea_font=ea_f, latin_font=mono_f)
                    if show_l2:
                        draw.rounded_rectangle([_in_to_px(0.56), _in_to_px(5.98), _in_to_px(12.76), _in_to_px(6.66)], radius=8, fill=soft_bg, outline=line_c, width=1)
                    if show_l3:
                        bot_txt = (spec.takeaway or (ins_list[0].body if ins_list else "分阶段推进与闭环验证")).strip()[:76]
                        _draw_wrapped_text(draw, f"核心路线目标：{bot_txt}", _in_to_px(0.78), _in_to_px(6.14), _in_to_px(11.76), _load_font(15.0, True, ea_font=ea_f, latin_font=lat_f), ink, 1.2, bold=True, ea_font=ea_f, latin_font=lat_f)
            else:
                if not has_valid_fig_png and spec.layout_id in (LayoutId.frameless_63_37, LayoutId.split_50_50):
                    # Structured left-hand visual executive dashboard when figure_spec PNG is absent (eliminates empty 63% left canvas)
                    fl_x = lx
                    fl_w = lw if is_two_col else (6.00 if spec.layout_id == LayoutId.split_50_50 else 7.70)
                    pale_s1 = hex_to_rgb(blend_with_white(pal.s1, 0.90))
                    soft_bg = (246, 247, 250)
                    lead_quote = (spec.takeaway or (spec.insights[0].body if spec.insights else spec.title)).strip()[:84]
                    if show_l1 or show_l2:
                        draw.rounded_rectangle([_in_to_px(fl_x), _in_to_px(1.74), _in_to_px(fl_x + fl_w), _in_to_px(2.86)], radius=10, fill=pale_s1, outline=line_c, width=1)
                        draw.rectangle([_in_to_px(fl_x), _in_to_px(1.86), _in_to_px(fl_x + 0.08), _in_to_px(2.74)], fill=s1)
                    if show_l3:
                        _draw_wrapped_text(draw, lead_quote, _in_to_px(fl_x + 0.24), _in_to_px(1.90), _in_to_px(fl_w - 0.42), _load_font(16.0, True, ea_font=heading_ea, latin_font=lat_f), ink, 1.28, bold=True, ea_font=heading_ea, latin_font=lat_f)
                    bars = extract_visual_metric_bars(spec, max_bars=3)
                    if len(bars) < 2:
                        bars = [
                            ((ins_i.highlight or ins_i.heading)[:10], ins_i.heading[:12], 0.90 - idx_i * 0.14)
                            for idx_i, ins_i in enumerate((spec.insights or [])[:3])
                        ]
                    for bi, (blbl, bval, bfrac) in enumerate(bars[:3]):
                        by_row = 3.12 + bi * 0.88
                        if show_l1 or show_l2:
                            draw.rounded_rectangle([_in_to_px(fl_x), _in_to_px(by_row + 0.42), _in_to_px(fl_x + fl_w), _in_to_px(by_row + 0.64)], radius=8, fill=(234, 236, 240))
                            draw.rounded_rectangle([_in_to_px(fl_x), _in_to_px(by_row + 0.42), _in_to_px(fl_x + max(0.36, fl_w * bfrac)), _in_to_px(by_row + 0.64)], radius=8, fill=s1 if bi == 0 else (s2 if bi == 1 else s3))
                        if show_l3:
                            _draw_wrapped_text(draw, f"0{bi + 1} · {blbl}", _in_to_px(fl_x), _in_to_px(by_row), _in_to_px(fl_w * 0.62), _load_font(15.0, True, ea_font=ea_f, latin_font=lat_f), ink, 1.1, bold=True, ea_font=ea_f, latin_font=lat_f)
                            _draw_wrapped_text(draw, str(bval)[:16], _in_to_px(fl_x + fl_w * 0.62), _in_to_px(by_row), _in_to_px(fl_w * 0.38), _load_font(15.0, True, True, ea_font=ea_f, latin_font=mono_f), s1, 1.1, align="right", bold=True, ea_font=ea_f, latin_font=mono_f)
                    if spec.insights:
                        step_y = 5.86
                        n_c = min(3, len(spec.insights))
                        sw = (fl_w - 0.18 * (n_c - 1)) / n_c
                        for ci, ins_c in enumerate(spec.insights[:n_c]):
                            sx_c = fl_x + ci * (sw + 0.18)
                            if show_l1 or show_l2:
                                draw.rounded_rectangle([_in_to_px(sx_c), _in_to_px(step_y), _in_to_px(sx_c + sw), _in_to_px(step_y + 0.72)], radius=8, fill=soft_bg, outline=line_c, width=1)
                            if show_l3:
                                _draw_wrapped_text(draw, f"{ins_c.index} {ins_c.heading[:10]}", _in_to_px(sx_c + 0.12), _in_to_px(step_y + 0.18), _in_to_px(sw - 0.24), _load_font(14.0, True, ea_font=ea_f, latin_font=lat_f), s1, 1.1, bold=True, ea_font=ea_f, latin_font=lat_f)
                col_l = (rx if is_two_col else (6.98 if spec.layout_id == LayoutId.split_50_50 else 8.68))
                col_w = (rw if is_two_col else (5.88 if spec.layout_id == LayoutId.split_50_50 else 4.18))
                cur_y = 1.70
                if spec.kpis:
                    slot_w = col_w / len(spec.kpis[:2])
                    for idx, kp in enumerate(spec.kpis[:2]):
                        kx = col_l + idx * slot_w
                        _draw_wrapped_text(draw, kp.value, _in_to_px(kx), _in_to_px(cur_y), _in_to_px(slot_w - 0.1), _load_font(34.0, True, True, ea_font=ea_f, latin_font=mono_f), hex_to_rgb(pal.token(kp.color_token)), bold=True, ea_font=ea_f, latin_font=mono_f)
                        _draw_wrapped_text(draw, kp.label, _in_to_px(kx), _in_to_px(cur_y + 0.58), _in_to_px(slot_w - 0.1), _load_font(14.0, ea_font=ea_f, latin_font=lat_f), muted, ea_font=ea_f, latin_font=lat_f)
                    cur_y += 1.18
                for ins in spec.insights[:3]:
                    _draw_wrapped_text(draw, f"{ins.index}  {ins.heading}", _in_to_px(col_l + 0.14), _in_to_px(cur_y), _in_to_px(col_w - 0.14), _load_font(18.0, True, ea_font=heading_ea, latin_font=lat_f), ink, 1.15, bold=True, ea_font=heading_ea, latin_font=lat_f)
                    _draw_wrapped_text(draw, ins.body, _in_to_px(col_l + 0.14), _in_to_px(cur_y + 0.38), _in_to_px(col_w - 0.14), _load_font(body_pt, ea_font=ea_f, latin_font=lat_f), ink, 1.38, ea_font=ea_f, latin_font=lat_f)
                    cur_y += 1.32

            composite_complex_latex_equations_pil(canvas, spec, pal, scale_px=SCALE_PX_PER_IN)
            render_citation_footer_pil(
                draw, spec, pal, scale_px=SCALE_PX_PER_IN,
                load_font_fn=lambda pt, bold=False: _load_font(pt, bold=bold, is_latin=False),
            )

    out_p = Path(output_png)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(str(out_p), format="PNG")
    return out_p


def render_deck_previews(deck: DeckSpec, output_dir: Path | str, pptx_path: Optional[Path | str] = None) -> List[Path]:
    """Render all slides to PNG previews (using LibreOffice if installed, else deterministic PIL renderer)."""
    out_d = Path(output_dir)
    out_d.mkdir(parents=True, exist_ok=True)

    soffice = shutil.which("soffice")
    if soffice and pptx_path and Path(pptx_path).exists():
        try:
            pdf_dir = out_d / "_lo_pdf"
            pdf_dir.mkdir(exist_ok=True)
            subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", str(pdf_dir), str(pptx_path)], check=True, timeout=60)
        except Exception:
            pass

    paths: List[Path] = []
    for spec in deck.slides:
        out_p = out_d / f"slide_{spec.slide_no:02d}.png"
        render_slide_preview_png(spec, deck, out_p)
        paths.append(out_p)
    return paths
