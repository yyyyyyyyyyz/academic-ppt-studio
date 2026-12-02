"""Deterministic Publication Multi-Panel Collage Composer (Academic Studio v6.2).

Zero AI compute cost — pure Pillow millisecond composition for Nature / Science multi-panel figures:
- Layouts: `1x2` (horizontal pair), `2x1` (vertical pair), `2x2` (4-panel grid)
- Uniform equal-width / equal-height cell alignment with publication margins
- Automatic top-left 12 pt bold Arial panel labels: `a, b, c, d` or `(a), (b), (c), (d)` (toggleable)
- Simultaneous 600 DPI exports: white-bg PNG, transparent-bg PNG, print-ready PDF + fast web preview PNG.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from PIL import Image, ImageDraw

from app.qa.font_resolver import resolve_pil_font


COLLAGE_LAYOUTS: Dict[str, Tuple[int, int, int, int]] = {
    # layout_id -> (rows, cols, cell_w_at_600dpi, cell_h_at_600dpi)
    "1x2": (1, 2, 1740, 1260),
    "2x1": (2, 1, 2100, 1380),
    "2x2": (2, 2, 1740, 1240),
}


def _fit_rgba_to_box(img: Image.Image, max_w: int, max_h: int) -> Image.Image:
    """Scale image preserving exact aspect ratio using LANCZOS to fit inside (max_w, max_h)."""
    rgba = img.convert("RGBA")
    sw, sh = rgba.size
    if sw <= 0 or sh <= 0:
        return Image.new("RGBA", (max(1, max_w), max(1, max_h)), (255, 255, 255, 0))
    scale = min(max_w / float(sw), max_h / float(sh))
    nw = max(1, int(round(sw * scale)))
    nh = max(1, int(round(sh * scale)))
    return rgba.resize((nw, nh), Image.Resampling.LANCZOS)


def compose_scientific_collage(
    image_paths: Sequence[Optional[Path | str]],
    *,
    layout: str = "1x2",
    output_png: Path | str,
    output_png_transparent: Optional[Path | str] = None,
    output_pdf: Optional[Path | str] = None,
    output_preview_png: Optional[Path | str] = None,
    show_labels: bool = True,
    label_style: str = "plain",  # "plain" -> a, b, c, d | "paren" -> (a), (b), (c), (d)
    dpi: int = 600,
) -> Dict[str, Any]:
    """Compose 2 or 4 figures into a single publication-grade aligned multi-panel figure."""
    lay = (layout or "1x2").strip().lower()
    if lay not in COLLAGE_LAYOUTS:
        lay = "1x2"
    rows, cols, base_cw, base_ch = COLLAGE_LAYOUTS[lay]
    total_slots = rows * cols

    eff_dpi = max(150, min(600, int(dpi or 600)))
    dpi_scale = eff_dpi / 600.0
    cell_w = max(320, int(round(base_cw * dpi_scale)))
    cell_h = max(240, int(round(base_ch * dpi_scale)))
    margin = max(20, int(round(78 * dpi_scale)))
    gap_x = max(24, int(round(92 * dpi_scale)))
    gap_y = max(24, int(round(92 * dpi_scale)))

    # Exact 12 pt bold Arial at effective DPI (12 pt * 600 / 72 = 100 px)
    label_px = max(18, int(round(12.0 * eff_dpi / 72.0)))
    label_font = resolve_pil_font(label_px, is_cjk=False, bold=True)
    style_key = (label_style or "plain").strip().lower()
    use_paren = style_key in ("paren", "parentheses", "(a)")

    # Reserve clean top-left gutter so the 12 pt bold label never collides with subfigure y-axis labels
    gutter_x = int(round(label_px * (1.75 if use_paren else 1.25))) if show_labels else 0
    gutter_y = int(round(label_px * 0.18)) if show_labels else 0

    canvas_w = margin * 2 + cols * cell_w + (cols - 1) * gap_x
    canvas_h = margin * 2 + rows * cell_h + (rows - 1) * gap_y

    white_canvas = Image.new("RGB", (canvas_w, canvas_h), (255, 255, 255))
    trans_canvas = Image.new("RGBA", (canvas_w, canvas_h), (255, 255, 255, 0))
    draw_w = ImageDraw.Draw(white_canvas)
    draw_t = ImageDraw.Draw(trans_canvas)

    letters = "abcdefgh"
    filled_count = 0

    for slot_idx in range(total_slots):
        r_i = slot_idx // cols
        c_i = slot_idx % cols
        ox = margin + c_i * (cell_w + gap_x)
        oy = margin + r_i * (cell_h + gap_y)

        src = image_paths[slot_idx] if slot_idx < len(image_paths) else None
        if src and Path(src).is_file():
            with Image.open(src) as im_raw:
                avail_w = max(80, cell_w - gutter_x)
                avail_h = max(80, cell_h - gutter_y)
                fitted = _fit_rgba_to_box(im_raw, avail_w, avail_h)
                px = ox + gutter_x + (avail_w - fitted.width) // 2
                py = oy + gutter_y + (avail_h - fitted.height) // 2
                white_canvas.paste(fitted, (px, py), fitted)
                trans_canvas.paste(fitted, (px, py), fitted)
                filled_count += 1

        if show_labels:
            ch = letters[slot_idx % len(letters)]
            lbl = f"({ch})" if use_paren else ch
            lx = ox + int(round(label_px * 0.08))
            ly = oy + int(round(label_px * 0.04))
            draw_w.text((lx, ly), lbl, fill=(18, 22, 28), font=label_font)
            draw_t.text((lx, ly), lbl, fill=(18, 22, 28, 255), font=label_font)

    out_p = Path(output_png)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    white_canvas.save(str(out_p), format="PNG", dpi=(eff_dpi, eff_dpi))
    artifacts: Dict[str, str] = {"png": str(out_p)}

    if output_png_transparent:
        tp = Path(output_png_transparent)
        tp.parent.mkdir(parents=True, exist_ok=True)
        trans_canvas.save(str(tp), format="PNG", dpi=(eff_dpi, eff_dpi))
        artifacts["png_transparent"] = str(tp)

    if output_pdf:
        pdf_p = Path(output_pdf)
        pdf_p.parent.mkdir(parents=True, exist_ok=True)
        white_canvas.save(str(pdf_p), format="PDF", resolution=float(eff_dpi))
        artifacts["pdf"] = str(pdf_p)

    if output_preview_png:
        prev_p = Path(output_preview_png)
        prev_p.parent.mkdir(parents=True, exist_ok=True)
        prev_im = white_canvas.copy()
        prev_im.thumbnail((1400, 1100), Image.Resampling.LANCZOS)
        prev_im.save(str(prev_p), format="PNG", optimize=True)
        artifacts["preview"] = str(prev_p)

    return {
        "layout": lay,
        "rows": rows,
        "cols": cols,
        "slot_count": total_slots,
        "filled_count": filled_count,
        "width_px": canvas_w,
        "height_px": canvas_h,
        "dpi": eff_dpi,
        "show_labels": show_labels,
        "label_style": "paren" if use_paren else "plain",
        "artifacts": artifacts,
    }
