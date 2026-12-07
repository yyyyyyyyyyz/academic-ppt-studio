"""Academic Trio & Safe Tuning Helpers (v6.4).

Cohesive deterministic helpers shared between native python-pptx compilation
and 1920x1080 PIL slide preview rendering:
1. Academic Three-Line Table (best-value highlight + econ significance alignment)
2. Complex LaTeX Formula 600 DPI transparent PNG rendering via matplotlib.mathtext
3. Bottom Literature Citation safe-zone rendering & reference-slide deduplication
4. Safe Tuning Knobs (column_ratio, figure_scale [0.85..1.15], body_font_pt [18..22])
"""

from __future__ import annotations

import io
import re
from typing import Dict, List, Optional, Sequence, Set, Tuple

from lxml import etree
from PIL import Image, ImageDraw
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

from ..figure_factory.palettes import ScientificPalette, hex_to_rgb
from ..mpl_lock import MPL_LOCK
from ..schemas.deck_spec import DeckSpec, FigureBoxIn, InsightItem, SlideSpec, TableData
from .xml_utils import (
    apply_three_line_table_borders,
    bind_xml_dual_font,
    configure_zero_fill_textbox,
    extract_complex_latex_expressions,
    parse_markup_segments,
    populate_paragraph,
)


# ---------------------------------------------------------------------------
# 1. Safe Tuning Knob Geometry Helpers
# ---------------------------------------------------------------------------

_COLUMN_RATIO_MAP: Dict[str, float] = {
    "50:50": 0.50,
    "60:40": 0.60,
    "65:35": 0.65,
}


def resolve_column_split(
    left_in: float,
    total_w_in: float,
    ratio_str: Optional[str],
    default_left_frac: float = 0.50,
    gap_in: float = 0.28,
) -> Tuple[float, float, float, float]:
    """Return (left_x, left_w, right_x, right_w) for two-column slides obeying column_ratio."""
    frac = _COLUMN_RATIO_MAP.get((ratio_str or "").strip(), default_left_frac)
    frac = max(0.35, min(0.68, frac))
    usable = max(1.0, total_w_in - gap_in)
    lw = round(usable * frac, 4)
    rw = round(usable - lw, 4)
    return (round(left_in, 4), lw, round(left_in + lw + gap_in, 4), rw)


def apply_safe_figure_scale(
    box: FigureBoxIn,
    figure_scale: Optional[float],
    canvas_w: float = 13.333,
    canvas_h: float = 7.50,
) -> FigureBoxIn:
    """Scale figure box around its center within [0.85, 1.15] while staying safely inside frame bounds."""
    if figure_scale is None:
        return box
    s = max(0.85, min(1.15, float(figure_scale)))
    if abs(s - 1.0) < 1e-4:
        return box
    cx = box.left + box.width * 0.5
    cy = box.top + box.height * 0.5
    # Cap outward expansion slightly so figure stays inside its container & never overlaps adjacent text
    eff_s = s if s <= 1.0 else min(s, 1.08)
    nw = box.width * eff_s
    nh = box.height * eff_s
    nl = max(0.28, min(canvas_w - 0.28 - nw, cx - nw * 0.5))
    nt = max(1.12, min(canvas_h - 0.68 - nh, cy - nh * 0.5))
    nw = min(nw, canvas_w - 0.28 - nl)
    nh = min(nh, canvas_h - 0.68 - nt)
    return FigureBoxIn(left=round(nl, 4), top=round(nt, 4), width=round(nw, 4), height=round(nh, 4))


def resolve_body_font_pt(spec: SlideSpec, default_pt: float) -> float:
    """Return effective body font size honoring spec.body_font_pt (strictly clamped to 18..22 pt when set)."""
    if spec.body_font_pt is None:
        return default_pt
    return round(max(18.0, min(22.0, float(spec.body_font_pt))), 2)


_BODY_OVERRIDE_SKIP_PREFIXES = (
    "L3_title",
    "L3_cov_",
    "L3_cls_",
    "L3_div_",
    "L3_toc_",
    "L3_nav_",
    "L3_footer_",
    "L3_page_num",
    "L3_eyebrow",
    "L3_citation",
    "L3_caption",
    "L3_asset_lbl_",
    "L3_kpi_val",
    "L3_mol_tag_",
    "L3_pocket_lbl_",
    "L3_p5_tab_",
    "L3_p6_tab_",
    "L3_p5_kv_",
)


def apply_post_build_body_font_override(slide, spec: SlideSpec) -> None:
    """When user explicitly tuned body_font_pt (18-22pt), safely bump content body runs in PPTX."""
    if spec.body_font_pt is None:
        return
    target_pt = max(18.0, min(22.0, float(spec.body_font_pt)))
    for shp in slide.shapes:
        if not shp.has_text_frame:
            continue
        name = getattr(shp, "name", "") or ""
        if any(name.startswith(pref) for pref in _BODY_OVERRIDE_SKIP_PREFIXES):
            continue
        # Only scale real body / takeaway / card insight shapes
        is_body_shape = (
            name in ("L3_takeaway", "L3_pdf_lead_txt")
            or "_body" in name
            or "insight" in name
            or (name.startswith("L3_") and shp.height.inches >= 0.48 and shp.width.inches >= 2.2)
        )
        if not is_body_shape:
            continue
        for para in shp.text_frame.paragraphs:
            for run in para.runs:
                if run.text and run.text.strip():
                    cur = run.font.size.pt if run.font.size else 14.0
                    # Don't shrink headings larger than target_pt
                    if cur <= 22.5:
                        run.font.size = Pt(target_pt)


# ---------------------------------------------------------------------------
# 2. Academic Three-Line Table (Best Highlight + Significance Alignment)
# ---------------------------------------------------------------------------

_LOWER_BETTER_RE = re.compile(
    r"(?:loss|err(?:or)?|rmse|mse|mae|mape|latency|delay|time|runtime|cost|ic50|ec50|ki\b|kd\b|p[-_\s]?val|rsd|flops|param|mem|perp|ppl|fid|wer|cer|误差|损失|延迟|耗时|时间|成本|偏差|残留|↓)",
    re.IGNORECASE,
)
_NUM_LEAD_RE = re.compile(r"^\s*([+-]?\d+(?:,\d{3})*(?:\.\d+)?)")
_SIG_CELL_RE = re.compile(
    r"^\s*([+-]?\d+(?:,\d{3})*(?:\.\d+)?)\s*(\*{1,3}|†|‡)?\s*(?:\(([^)]+)\)|\[([^\]]+)\])?\s*$"
)


def _extract_primary_float(cell_text: str) -> Optional[float]:
    s = (cell_text or "").strip()
    if not s or s in ("-", "—", "–", "N/A", "NA", "nan", ""):
        return None
    # Strip leading symbols like ~ or <
    s_clean = s.lstrip("~≈<>≤≥$¥€")
    m = _NUM_LEAD_RE.match(s_clean)
    if not m:
        return None
    try:
        return float(m.group(1).replace(",", ""))
    except ValueError:
        return None


def detect_best_cell_indices(
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    best_mode: str = "auto",
) -> Set[Tuple[int, int]]:
    """Return {(row_idx, col_idx)} of best value in each numeric data column (skips col 0 labels)."""
    if not headers or not rows:
        return set()
    n_cols = len(headers)
    best_cells: Set[Tuple[int, int]] = set()
    mode = (best_mode or "auto").strip().lower()
    for c_i in range(1, n_cols):
        hdr = str(headers[c_i] or "")
        # Skip sample-size / index / year columns
        if re.match(r"^(?:n|id|#|no\.?|year|年份|序号|样本量)$", hdr.strip(), re.IGNORECASE):
            continue
        vals: List[Tuple[int, float]] = []
        for r_i, row in enumerate(rows):
            if c_i >= len(row):
                continue
            # Ignore pure standard-error continuation rows like "(0.023)"
            raw_cell = str(row[c_i] or "").strip()
            if raw_cell.startswith("(") and raw_cell.endswith(")"):
                continue
            v = _extract_primary_float(raw_cell)
            if v is not None:
                vals.append((r_i, v))
        if len(vals) < 2:
            continue
        want_min = (mode == "min") or (mode == "auto" and bool(_LOWER_BETTER_RE.search(hdr)))
        target = min(v for _, v in vals) if want_min else max(v for _, v in vals)
        # Skip if all numbers identical
        if all(abs(v - target) < 1e-12 for _, v in vals):
            continue
        for r_i, v in vals:
            if abs(v - target) < 1e-12:
                best_cells.add((r_i, c_i))
    return best_cells


def split_significance_cell(val: str) -> Tuple[str, str, str]:
    """Split a regression cell like '0.428*** (0.041)' into (number, stars, se_paren)."""
    s = (val or "").strip()
    m = _SIG_CELL_RE.match(s)
    if not m:
        return (s, "", "")
    num = m.group(1) or ""
    stars = m.group(2) or ""
    se = m.group(3) or m.group(4) or ""
    se_fmt = f"({se.strip()})" if se.strip() else ""
    return (num, stars, se_fmt)


def populate_three_line_table_shape(
    table,
    td: TableData,
    pal: ScientificPalette,
    *,
    ea_font: str = "Noto Sans SC",
    latin_font: str = "Inter",
    body_pt: float = 14.5,
    header_pt: float = 15.0,
) -> None:
    """Apply top 1.5pt / mid 0.75pt / bottom 1.5pt styling, optional best-value highlight & significance alignment."""
    apply_three_line_table_borders(table, line_hex=pal.ink)
    n_cols = len(td.headers)
    eff_body = max(14.0, body_pt)
    eff_hdr = max(14.0, header_pt)
    best_set = detect_best_cell_indices(td.headers, td.rows, td.best_mode) if td.highlight_best else set()

    # Header row
    for c_i, hdr in enumerate(td.headers):
        cell = table.cell(0, c_i)
        cell.margin_left = Inches(0.08)
        cell.margin_right = Inches(0.08)
        cell.margin_top = Inches(0.05)
        cell.margin_bottom = Inches(0.05)
        p = cell.text_frame.paragraphs[0]
        align = PP_ALIGN.LEFT if c_i == 0 else (PP_ALIGN.RIGHT if td.align_significance else PP_ALIGN.CENTER)
        populate_paragraph(
            p,
            str(hdr or ""),
            size_pt=eff_hdr,
            bold=True,
            color_hex=pal.s1,
            align=align,
            line_spacing=1.12,
            ea_font=ea_font,
            latin_font=latin_font,
        )

    # Data rows
    for r_i, row in enumerate(td.rows):
        for c_i in range(n_cols):
            raw_val = str(row[c_i] if c_i < len(row) else "")
            cell = table.cell(r_i + 1, c_i)
            cell.margin_left = Inches(0.08)
            cell.margin_right = Inches(0.08)
            cell.margin_top = Inches(0.04)
            cell.margin_bottom = Inches(0.04)
            is_best = (r_i, c_i) in best_set
            txt_color = pal.s1 if is_best else pal.ink
            tf = cell.text_frame
            p = tf.paragraphs[0]

            if td.align_significance and c_i > 0:
                num, stars, se_fmt = split_significance_cell(raw_val)
                if stars or se_fmt:
                    p.clear()
                    p.alignment = PP_ALIGN.RIGHT
                    p.line_spacing = 1.08
                    r_num = p.add_run()
                    r_num.text = num
                    bind_xml_dual_font(
                        r_num, ea_font=ea_font, latin_font=latin_font,
                        size_pt=eff_body, bold=is_best, color_hex=txt_color,
                    )
                    # Pad star slot with hair space/nbsp so numeric columns align cleanly
                    r_st = p.add_run()
                    r_st.text = stars.ljust(3, "\u2007") if stars else "\u2007\u2007\u2007"
                    bind_xml_dual_font(
                        r_st, ea_font=ea_font, latin_font=latin_font,
                        size_pt=eff_body, bold=bool(stars), color_hex=pal.s1 if stars else txt_color,
                        baseline_kind="sup" if stars else None,
                    )
                    if se_fmt:
                        p2 = tf.add_paragraph()
                        p2.alignment = PP_ALIGN.RIGHT
                        p2.line_spacing = 1.05
                        r_se = p2.add_run()
                        r_se.text = f"{se_fmt}\u2007\u2007\u2007"
                        bind_xml_dual_font(
                            r_se, ea_font=ea_font, latin_font=latin_font,
                            size_pt=14.0, bold=False, color_hex=pal.muted,
                        )
                    continue
                elif raw_val.strip().startswith("(") and raw_val.strip().endswith(")"):
                    populate_paragraph(
                        p,
                        f"{raw_val.strip()}\u2007\u2007\u2007",
                        size_pt=14.0,
                        bold=False,
                        color_hex=pal.muted,
                        align=PP_ALIGN.RIGHT,
                        line_spacing=1.08,
                        ea_font=ea_font,
                        latin_font=latin_font,
                    )
                    continue
                elif _extract_primary_float(raw_val) is not None:
                    populate_paragraph(
                        p,
                        f"{raw_val.strip()}\u2007\u2007\u2007",
                        size_pt=eff_body,
                        bold=is_best,
                        color_hex=txt_color,
                        align=PP_ALIGN.RIGHT,
                        line_spacing=1.10,
                        ea_font=ea_font,
                        latin_font=latin_font,
                    )
                    continue

            align = PP_ALIGN.LEFT if c_i == 0 else PP_ALIGN.CENTER
            populate_paragraph(
                p,
                raw_val,
                size_pt=eff_body,
                bold=is_best,
                color_hex=txt_color,
                align=align,
                line_spacing=1.12,
                ea_font=ea_font,
                latin_font=latin_font,
            )


def render_three_line_table_pil(
    draw: ImageDraw.ImageDraw,
    td: TableData,
    pal: ScientificPalette,
    *,
    left_in: float,
    top_in: float,
    width_in: float,
    max_height_in: float = 4.45,
    scale_px: float = 144.0,
    load_font_fn,
    body_pt: float = 14.5,
) -> float:
    """Draw a publication-grade three-line table onto a PIL slide preview canvas. Returns bottom Y (in)."""
    if not td.headers:
        return top_in

    def _px(v: float) -> int:
        return int(round(v * scale_px))

    n_cols = len(td.headers)
    n_rows = len(td.rows)
    has_se_inline = td.align_significance and any(
        split_significance_cell(str(r[c] if c < len(r) else ""))[2]
        for r in td.rows
        for c in range(1, n_cols)
    )
    hdr_h = 0.48
    row_h = min(0.64 if has_se_inline else 0.50, max(0.36, (max_height_in - hdr_h) / max(1, n_rows)))
    total_h = hdr_h + row_h * n_rows

    # Give column 0 slightly more room for method/variable labels
    if n_cols == 1:
        col_widths = [width_in]
    elif n_cols == 2:
        col_widths = [width_in * 0.48, width_in * 0.52]
    else:
        c0_w = min(width_in * 0.30, max(1.8, width_in / n_cols * 1.38))
        rem = (width_in - c0_w) / (n_cols - 1)
        col_widths = [c0_w] + [rem] * (n_cols - 1)

    col_xs = [left_in]
    for cw in col_widths[:-1]:
        col_xs.append(col_xs[-1] + cw)

    ink_rgb = hex_to_rgb(pal.ink)
    s1_rgb = hex_to_rgb(pal.s1)
    muted_rgb = hex_to_rgb(pal.muted)

    # Top thick rule (1.5 pt -> ~3 px @ 144 DPI)
    draw.line([_px(left_in), _px(top_in), _px(left_in + width_in), _px(top_in)], fill=ink_rgb, width=3)
    # Header separator rule (0.75 pt -> ~2 px)
    mid_y = top_in + hdr_h
    draw.line([_px(left_in), _px(mid_y), _px(left_in + width_in), _px(mid_y)], fill=ink_rgb, width=2)
    # Bottom thick rule (1.5 pt -> ~3 px)
    bot_y = top_in + total_h
    draw.line([_px(left_in), _px(bot_y), _px(left_in + width_in), _px(bot_y)], fill=ink_rgb, width=3)

    best_set = detect_best_cell_indices(td.headers, td.rows, td.best_mode) if td.highlight_best else set()

    def _clean_disp(txt: str) -> str:
        return "".join(seg for seg, _ in parse_markup_segments(str(txt or "")))

    f_hdr = load_font_fn(max(14.0, body_pt + 0.5), bold=True)
    f_body = load_font_fn(max(14.0, body_pt), bold=False)
    f_bold = load_font_fn(max(14.0, body_pt), bold=True)
    f_se = load_font_fn(12.5, bold=False)

    def _draw_cell_str(txt: str, cx_in: float, cy_in: float, cw_in: float, ch_in: float, font, color, align: str) -> None:
        s = _clean_disp(txt)
        pad_px = _px(0.08)
        bbox = draw.textbbox((0, 0), s, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        max_tw = max(8, _px(cw_in) - pad_px * 2)
        while tw > max_tw and len(s) > 2:
            s = s[:-2] + "…"
            bbox = draw.textbbox((0, 0), s, font=font)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        if align == "left":
            tx = _px(cx_in) + pad_px
        elif align == "right":
            tx = _px(cx_in + cw_in) - pad_px - tw
        else:
            tx = _px(cx_in) + (_px(cw_in) - tw) // 2
        ty = _px(cy_in) + max(0, (_px(ch_in) - th) // 2) - bbox[1]
        draw.text((tx, ty), s, font=font, fill=color)

    for c_i, hdr in enumerate(td.headers):
        al = "left" if c_i == 0 else ("right" if td.align_significance else "center")
        _draw_cell_str(hdr, col_xs[c_i], top_in, col_widths[c_i], hdr_h, f_hdr, s1_rgb, al)

    for r_i, row in enumerate(td.rows):
        ry = mid_y + r_i * row_h
        for c_i in range(n_cols):
            val = str(row[c_i] if c_i < len(row) else "")
            is_best = (r_i, c_i) in best_set
            col_rgb = s1_rgb if is_best else ink_rgb
            f_use = f_bold if is_best else f_body
            if td.align_significance and c_i > 0:
                num, stars, se_fmt = split_significance_cell(val)
                if stars or se_fmt:
                    top_txt = f"{num}{stars}"
                    star_pad = "" if stars else "  "
                    if se_fmt:
                        _draw_cell_str(top_txt + star_pad, col_xs[c_i], ry + 0.02, col_widths[c_i], row_h * 0.56, f_use, col_rgb, "right")
                        _draw_cell_str(se_fmt + "  ", col_xs[c_i], ry + row_h * 0.52, col_widths[c_i], row_h * 0.44, f_se, muted_rgb, "right")
                    else:
                        _draw_cell_str(top_txt + star_pad, col_xs[c_i], ry, col_widths[c_i], row_h, f_use, col_rgb, "right")
                    continue
                if val.strip().startswith("(") and val.strip().endswith(")"):
                    _draw_cell_str(val.strip() + "  ", col_xs[c_i], ry, col_widths[c_i], row_h, f_se, muted_rgb, "right")
                    continue
                _draw_cell_str(val.strip() + "  ", col_xs[c_i], ry, col_widths[c_i], row_h, f_use, col_rgb, "right")
                continue
            al = "left" if c_i == 0 else "center"
            _draw_cell_str(val, col_xs[c_i], ry, col_widths[c_i], row_h, f_use, col_rgb, al)

    if td.caption:
        f_cap = load_font_fn(13.0, bold=False)
        draw.text((_px(left_in), _px(bot_y + 0.10)), _clean_disp(td.caption), font=f_cap, fill=muted_rgb)
        return bot_y + 0.36
    return bot_y + 0.08


# ---------------------------------------------------------------------------
# 3. Complex LaTeX Formula 600 DPI Transparent PNG (matplotlib.mathtext)
# ---------------------------------------------------------------------------

def collect_slide_complex_latex(spec: SlideSpec) -> List[str]:
    """Collect unique complex LaTeX formulas from a slide's title, takeaway, insights, and headers."""
    seen: Set[str] = set()
    out: List[str] = []
    texts: List[str] = [spec.title or "", spec.takeaway or ""]
    for ins in spec.insights:
        texts.append(ins.heading or "")
        texts.append(ins.body or "")
    if spec.table_data:
        texts.extend(spec.table_data.headers or [])
    for t in texts:
        for expr in extract_complex_latex_expressions(t):
            if expr not in seen:
                seen.add(expr)
                out.append(expr)
    return out[:2]


def render_latex_mathtext_png_bytes(
    expr: str,
    color_hex: str = "#162032",
    fontsize_pt: float = 16.0,
    dpi: int = 600,
) -> Optional[Tuple[bytes, int, int]]:
    """Render a LaTeX math expression to a tightly cropped 600 DPI transparent PNG in memory."""
    clean = (expr or "").strip().strip("$").strip()
    if not clean:
        return None
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import numpy as np

        with MPL_LOCK:
            fig = plt.figure(figsize=(6.0, 1.2), dpi=dpi)
            fig.patch.set_alpha(0.0)
            ax = fig.add_axes([0, 0, 1, 1])
            ax.axis("off")
            ax.patch.set_alpha(0.0)
            ax.text(
                0.5,
                0.5,
                f"${clean}$",
                fontsize=fontsize_pt,
                color=color_hex,
                ha="center",
                va="center",
                math_fontfamily="dejavusans",
            )
            buf = io.BytesIO()
            fig.savefig(buf, format="png", dpi=dpi, transparent=True, bbox_inches="tight", pad_inches=0.06)
            plt.close(fig)

        buf.seek(0)
        with Image.open(buf) as im:
            rgba = im.convert("RGBA")
            arr = np.asarray(rgba)
            alpha = arr[:, :, 3]
            ys, xs = np.where(alpha > 8)
            if ys.size == 0 or xs.size == 0:
                return None
            pad = max(6, dpi // 60)
            crop = rgba.crop((
                max(0, int(xs.min()) - pad),
                max(0, int(ys.min()) - pad),
                min(rgba.width, int(xs.max()) + 1 + pad),
                min(rgba.height, int(ys.max()) + 1 + pad),
            ))
            out = io.BytesIO()
            crop.save(out, format="PNG", dpi=(dpi, dpi))
            return (out.getvalue(), crop.width, crop.height)
    except Exception:
        return None


def _lock_pic_aspect_ratio(pic) -> None:
    try:
        nv = pic._element.find(qn("p:nvPicPr"))
        if nv is not None:
            cnv = nv.find(qn("p:cNvPicPr"))
            if cnv is not None:
                locks = cnv.find(qn("a:picLocks"))
                if locks is None:
                    locks = etree.SubElement(cnv, qn("a:picLocks"))
                locks.set("noChangeAspect", "1")
    except Exception:
        pass


def attach_complex_latex_equations_pptx(slide, spec: SlideSpec, pal: ScientificPalette) -> None:
    """Insert 600 DPI transparent PNG for any complex LaTeX formula ($\\frac...$, $\\int...$) on the slide."""
    exprs = collect_slide_complex_latex(spec)
    if not exprs:
        return
    is_sb = (spec.header_variant or "") == "left_sidebar"
    base_right = 12.82
    y_top = 6.32 if not spec.citation else 6.26
    target_h = 0.44
    cursor_x = base_right
    for idx, expr in enumerate(reversed(exprs)):
        rendered = render_latex_mathtext_png_bytes(expr, color_hex=pal.ink, fontsize_pt=15.0, dpi=600)
        if not rendered:
            continue
        png_bytes, pw, ph = rendered
        aspect = pw / max(1.0, float(ph))
        w_in = min(3.8, target_h * aspect)
        h_in = w_in / max(0.1, aspect)
        lx = cursor_x - w_in
        if lx < (1.75 if is_sb else 0.55):
            break
        bio = io.BytesIO(png_bytes)
        pic = slide.shapes.add_picture(bio, Inches(lx), Inches(y_top + (target_h - h_in) * 0.5), height=Inches(h_in))
        pic.name = f"L1_latex_eq_{spec.slide_no}_{idx}"
        _lock_pic_aspect_ratio(pic)
        cursor_x = lx - 0.18


def composite_complex_latex_equations_pil(
    canvas: Image.Image,
    spec: SlideSpec,
    pal: ScientificPalette,
    scale_px: float = 144.0,
) -> None:
    """Composite crisp mathtext formula PNGs onto the 1920x1080 PIL slide preview."""
    exprs = collect_slide_complex_latex(spec)
    if not exprs:
        return
    is_sb = (spec.header_variant or "") == "left_sidebar"
    base_right = 12.82
    y_top = 6.32 if not spec.citation else 6.26
    target_h = 0.44
    cursor_x = base_right
    for expr in reversed(exprs):
        rendered = render_latex_mathtext_png_bytes(expr, color_hex=pal.ink, fontsize_pt=15.0, dpi=288)
        if not rendered:
            continue
        png_bytes, pw, ph = rendered
        aspect = pw / max(1.0, float(ph))
        w_in = min(3.8, target_h * aspect)
        h_in = w_in / max(0.1, aspect)
        lx = cursor_x - w_in
        if lx < (1.75 if is_sb else 0.55):
            break
        with Image.open(io.BytesIO(png_bytes)) as im:
            rgba = im.convert("RGBA").resize(
                (max(1, int(round(w_in * scale_px))), max(1, int(round(h_in * scale_px)))),
                Image.Resampling.LANCZOS,
            )
            px = int(round(lx * scale_px))
            py = int(round((y_top + (target_h - h_in) * 0.5) * scale_px))
            canvas.alpha_composite(rgba, dest=(px, py))
        cursor_x = lx - 0.18


# ---------------------------------------------------------------------------
# 4. Bottom Literature Citation Safe-Zone Badge & Reference Aggregation
# ---------------------------------------------------------------------------

def render_citation_footer_pptx(
    slide,
    spec: SlideSpec,
    pal: ScientificPalette,
    *,
    ea_font: str = "Noto Sans SC",
    latin_font: str = "Inter",
) -> None:
    """Place formatted bottom literature citation in the safe footer zone (>= 14pt, zero overlap)."""
    cit = (spec.citation or "").strip()
    if not cit:
        return
    is_sb = (spec.header_variant or "") == "left_sidebar"
    left_in = 1.72 if is_sb else 0.46
    width_in = 7.60 if is_sb else 8.40
    top_in = 7.06
    height_in = 0.30

    # Remove any left footer textboxes colliding with this exact bottom safe zone so audit_pptx sees 0 overlap
    emu = 914400.0
    to_remove = []
    for shp in slide.shapes:
        nm = getattr(shp, "name", "") or ""
        if nm in ("L3_footer_left", "L3_footer_text") or (
            nm.startswith("L3_footer_") and not nm.startswith("L3_footer_p") and (shp.left / emu) < 8.5
        ):
            sy = shp.top / emu
            if sy >= 6.80:
                to_remove.append(shp._element)
    for el in to_remove:
        parent = el.getparent()
        if parent is not None:
            parent.remove(el)

    tb = slide.shapes.add_textbox(Inches(left_in), Inches(top_in), Inches(width_in), Inches(height_in))
    tb.name = "L3_citation"
    configure_zero_fill_textbox(tb, word_wrap=False, anchor=MSO_ANCHOR.MIDDLE)
    p = tb.text_frame.paragraphs[0]
    disp = f"Ref: {cit}" if not cit.lower().startswith(("ref", "source", "来源", "[")) else cit
    populate_paragraph(
        p,
        disp[:92],
        size_pt=14.0,
        bold=False,
        color_hex=pal.muted,
        align=PP_ALIGN.LEFT,
        line_spacing=1.0,
        ea_font=ea_font,
        latin_font=latin_font,
    )


def render_citation_footer_pil(
    draw: ImageDraw.ImageDraw,
    spec: SlideSpec,
    pal: ScientificPalette,
    *,
    scale_px: float = 144.0,
    load_font_fn,
) -> None:
    """Render formatted bottom literature citation on PIL slide preview matching PPTX coordinates."""
    cit = (spec.citation or "").strip()
    if not cit:
        return
    is_sb = (spec.header_variant or "") == "left_sidebar"
    left_in = 1.72 if is_sb else 0.46
    width_in = 7.60 if is_sb else 8.40
    top_in = 7.06
    # Clear soft white strip behind citation so underlying default footer text never shows through
    draw.rectangle(
        [
            int(round((left_in - 0.04) * scale_px)),
            int(round((top_in - 0.02) * scale_px)),
            int(round((left_in + width_in) * scale_px)),
            int(round((top_in + 0.34) * scale_px)),
        ],
        fill=(255, 255, 255, 255),
    )
    disp = f"Ref: {cit}" if not cit.lower().startswith(("ref", "source", "来源", "[")) else cit
    f_cit = load_font_fn(14.0, bold=False)
    draw.text(
        (int(round(left_in * scale_px)), int(round(top_in * scale_px))),
        disp[:92],
        font=f_cit,
        fill=hex_to_rgb(pal.muted),
    )


_REF_SLIDE_RE = re.compile(r"(?:参考文献|主要文献|references?|bibliography)", re.IGNORECASE)


def sync_reference_slide_citations(deck: DeckSpec) -> DeckSpec:
    """If deck contains a References slide, auto-aggregate unique per-slide citations into it."""
    cits: List[str] = []
    seen: Set[str] = set()
    for sl in deck.slides:
        raw = (sl.citation or "").strip()
        if not raw:
            continue
        key = re.sub(r"\s+", " ", raw).lower()
        if key not in seen:
            seen.add(key)
            cits.append(raw)
    if not cits:
        return deck

    ref_slides = [
        sl for sl in deck.slides
        if _REF_SLIDE_RE.search(sl.title or "") or _REF_SLIDE_RE.search(sl.section_name or "")
    ]
    if not ref_slides:
        return deck

    target = ref_slides[0]
    new_insights = [
        InsightItem(index=f"{i + 1:02d}", heading=f"[{i + 1}]", body=c)
        for i, c in enumerate(cits[:12])
    ]
    target.insights = new_insights
    target.pain_points = [f"[{i + 1}] {c}" for i, c in enumerate(cits[:12])]
    if target.layout_id.value == "three_line_table":
        target.table_data = TableData(
            headers=["编号", "引用文献"],
            rows=[[f"[{i + 1}]", c] for i, c in enumerate(cits[:16])],
            caption="自动汇总自各页页底引文角标",
        )
    return deck
