"""Exact-Coordinate Native Editable PPTX Compiler & 1:1 Preview Renderer (Academic Studio v6.0).

Strictly enforces Spec Section 6.2 & 6.4 verbatim:
- Canvas: `13.333 in × 7.500 in` pure white `#FFFFFF`
- Margins: `MARGIN_X = 0.600 in` (net width `12.133 in`)
- Title: `(0.600, 0.420, 12.133, 0.850)` at `24–26 pt` bold
- Top divider: `(0.600, 1.350) -> (12.733, 1.350)` (`0.75 pt`)
- Footer: `(0.600, 6.950, 10.800, 0.350)` at `14 pt`, page number `(11.533, 6.950, 1.200, 0.350)` right-aligned
- All 6 exact-coordinate layouts:
  1. `asymmetric_63_37`
  2. `dual_figure_compare`
  3. `multi_panel_grid`
  4. `horizontal_pipeline`
  5. `academic_three_line_table` (ZERO vertical lines, 1.5pt top/bottom, 0.75pt header rule, `#EDF2F8` optimal row, SOTA bold+underline!)
  6. `versus_split`
- Exact Section 6.4 `apply_academic_font()` XML `<a:latin>`, `<a:ea>`, `<a:cs>` dual-font injection
- Exact Section 6.4 EMU overlay textbox write-back formula for washed figure annotations (`>= 14 pt`)
- 1:1 High-DPI Pillow slide preview renderer (`render_slide_v6_preview`) honoring `L1 / L2 / L3` layer switches
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from PIL import Image, ImageDraw
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls, qn
from pptx.util import Inches, Pt

from app.figure_factory.palettes import hex_to_rgb
from app.qa.font_resolver import resolve_pil_font
from engines.paradigm_components import render_paradigm_component_png
from engines.plot_engine import render_chart_v6
from planner.multi_agent_planner import DeckSpecV6, FigureAssetV6, SlideV6, TablePayloadV6
from planner.paradigm_detector import get_paradigm


CANVAS_W = 13.333
CANVAS_H = 7.500
MARGIN_X = 0.600
NET_W = 12.133
SCALE_PX = 144.0  # 13.333 * 144 = 1920 x 1080 Full HD


def _rgb(hex_str: str) -> RGBColor:
    r, g, b = hex_to_rgb(hex_str or "#222222")
    return RGBColor(r, g, b)


# ---------------------------------------------------------------------------
# Spec Section 6.4 Exact Dual-Font XML Injector & EMU Overlay Formula
# ---------------------------------------------------------------------------

def apply_academic_font(
    run,
    size_pt: float,
    bold: bool = False,
    color_rgb: Optional[RGBColor] = None,
    underline: bool = False,
) -> None:
    """Spec Section 6.4 exact XML dual-font injection (`Arial` + `微软雅黑`)."""
    eff_pt = max(14.0, float(size_pt))
    run.font.name = "Arial"
    run.font.size = Pt(eff_pt)
    run.font.bold = bold
    if underline:
        run.font.underline = True
    if color_rgb is not None:
        run.font.color.rgb = color_rgb
    rPr = run._r.get_or_add_rPr()
    for tag in ("a:latin", "a:ea", "a:cs"):
        for old in rPr.findall(tag, namespaces=rPr.nsmap):
            rPr.remove(old)
    rPr.append(parse_xml(f'<a:latin {nsdecls("a")} typeface="Arial"/>'))
    rPr.append(parse_xml(f'<a:ea {nsdecls("a")} typeface="微软雅黑"/>'))
    rPr.append(parse_xml(f'<a:cs {nsdecls("a")} typeface="Arial"/>'))


def compute_fitted_image_rect(
    box_l: float,
    box_t: float,
    box_w: float,
    box_h: float,
    img_w_px: int,
    img_h_px: int,
) -> Tuple[float, float, float, float]:
    """Exact Spec Section 6.4 aspect-preserving centered container fit `(draw_l, draw_t, draw_w, draw_h)`."""
    iw = max(1, int(img_w_px))
    ih = max(1, int(img_h_px))
    box_ratio = box_w / max(box_h, 1e-6)
    img_ratio = iw / ih
    if img_ratio >= box_ratio:
        draw_w = box_w
        draw_h = box_w / img_ratio
        draw_l = box_l
        draw_t = box_t + (box_h - draw_h) / 2.0
    else:
        draw_h = box_h
        draw_w = box_h * img_ratio
        draw_t = box_t
        draw_l = box_l + (box_w - draw_w) / 2.0
    return (draw_l, draw_t, draw_w, draw_h)


def compute_overlay_emu_rect(
    box_l: float,
    box_t: float,
    box_w: float,
    box_h: float,
    img_w_px: int,
    img_h_px: int,
    tb: Dict[str, Any],
) -> Tuple[float, float, float, float]:
    """Exact Spec Section 6.4 relative-to-inch overlay textbox coordinate write-back."""
    draw_l, draw_t, draw_w, draw_h = compute_fitted_image_rect(box_l, box_t, box_w, box_h, img_w_px, img_h_px)
    tb_l = draw_l + float(tb["x_rel"]) * draw_w
    tb_t = draw_t + float(tb["y_rel"]) * draw_h
    tb_w = max(float(tb["w_rel"]) * draw_w, 0.80)
    tb_h = max(float(tb["h_rel"]) * draw_h, 0.35)
    # Clamp cleanly inside slide bounds
    tb_l = max(0.20, min(tb_l, CANVAS_W - tb_w - 0.15))
    tb_t = max(0.20, min(tb_t, CANVAS_H - tb_h - 0.15))
    return (tb_l, tb_t, tb_w, tb_h)


# ---------------------------------------------------------------------------
# PPTX Shape Helpers
# ---------------------------------------------------------------------------

def _set_white_bg(slide) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = RGBColor(255, 255, 255)


def _add_line(slide, x1: float, y1: float, x2: float, y2: float, color_hex: str, width_pt: float = 0.75, name: str = "L2_rule") -> None:
    conn = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    conn.name = name
    conn.line.color.rgb = _rgb(color_hex)
    conn.line.width = Pt(width_pt)


def _add_rect(slide, x: float, y: float, w: float, h: float, fill_hex: str, name: str = "L2_bar") -> None:
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.name = name
    shp.fill.solid()
    shp.fill.fore_color.rgb = _rgb(fill_hex)
    shp.line.fill.background()


def _add_textbox(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    *,
    size_pt: float = 18.0,
    bold: bool = False,
    color_hex: str = "#222222",
    align: PP_ALIGN = PP_ALIGN.LEFT,
    anchor: MSO_ANCHOR = MSO_ANCHOR.TOP,
    line_spacing: float = 1.35,
    name: str = "L3_text",
) -> None:
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = Inches(0.03)
    tf.margin_right = Inches(0.03)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line_spacing
    run = p.add_run()
    run.text = text
    apply_academic_font(run, size_pt=size_pt, bold=bold, color_rgb=_rgb(color_hex))


def _add_bullets(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    bullets: Sequence[str],
    *,
    accent_hex: str,
    size_pt: float = 18.0,
    line_spacing: float = 1.5,
    name: str = "L3_bullets",
) -> None:
    clean = [str(b).strip()[:28] for b in bullets if str(b).strip()][:3]
    if not clean:
        return
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.02)
    tf.margin_right = Inches(0.02)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    for idx, b_txt in enumerate(clean):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.line_spacing = line_spacing
        p.space_after = Pt(10)
        r_dot = p.add_run()
        r_dot.text = "▪ "
        apply_academic_font(r_dot, size_pt=size_pt, bold=True, color_rgb=_rgb(accent_hex))
        r_body = p.add_run()
        r_body.text = b_txt
        apply_academic_font(r_body, size_pt=size_pt, bold=False, color_rgb=_rgb("#222222"))


def _place_fitted_figure_with_overlays(
    slide,
    asset: FigureAssetV6,
    box_l: float,
    box_t: float,
    box_w: float,
    box_h: float,
    *,
    accent_hex: str,
    lang: str = "zh",
    name_prefix: str = "L1_fig",
) -> None:
    img_p = Path(asset.image_path)
    if not img_p.is_file():
        return
    iw, ih = asset.img_w_px, asset.img_h_px
    try:
        with Image.open(img_p) as im:
            iw, ih = im.size
    except Exception:
        pass
    dl, dt, dw, dh = compute_fitted_image_rect(box_l, box_t, box_w, box_h, iw, ih)
    pic = slide.shapes.add_picture(str(img_p), Inches(dl), Inches(dt), width=Inches(dw), height=Inches(dh))
    pic.name = name_prefix

    # Exact Section 6.4 overlay textbox write-back into L3 editable layer
    for idx, ov in enumerate(asset.overlay_textboxes):
        ov_dict = ov.model_dump()
        tl, tt, tw, th = compute_overlay_emu_rect(box_l, box_t, box_w, box_h, iw, ih, ov_dict)
        txt = (ov.text_zh if lang == "zh" else ov.text_en) or ov.text_zh or ov.text_en
        if not txt:
            continue
        tb = slide.shapes.add_textbox(Inches(tl), Inches(tt), Inches(tw), Inches(th))
        tb.name = f"L3_overlay_{idx}"
        tb.fill.solid()
        tb.fill.fore_color.rgb = RGBColor(255, 255, 255)
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        r = p.add_run()
        r.text = txt
        apply_academic_font(r, size_pt=max(14.0, ov.font_pt), bold=True, color_rgb=_rgb(accent_hex))


def _set_cell_border_xml(cell, *, top: Optional[Tuple[float, str]] = None, bottom: Optional[Tuple[float, str]] = None) -> None:
    """Enforce strict zero-vertical-line academic three-line table borders via OOXML."""
    tcPr = cell._tc.get_or_add_tcPr()
    for tag in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
        for old in tcPr.findall(qn(tag)):
            tcPr.remove(old)

    # Zero vertical lines
    for side in ("lnL", "lnR"):
        tcPr.append(parse_xml(f'<a:{side} {nsdecls("a")} w="0"><a:noFill/></a:{side}>'))

    for side, spec in (("lnT", top), ("lnB", bottom)):
        if spec is None:
            tcPr.append(parse_xml(f'<a:{side} {nsdecls("a")} w="0"><a:noFill/></a:{side}>'))
        else:
            pt_w, col_hex = spec
            w_emu = int(round(pt_w * 12700))
            hx = col_hex.lstrip("#").upper()
            tcPr.append(
                parse_xml(
                    f'<a:{side} {nsdecls("a")} w="{w_emu}" cap="flat" cmpd="sng" algn="ctr">'
                    f'<a:solidFill><a:srgbClr val="{hx}"/></a:solidFill></a:{side}>'
                )
            )


def _find_sota_best_and_second(rows: List[List[str]], col_idx: int) -> Tuple[int, int]:
    """Identify best (bold) and second-best (underlined) row indices for SOTA benchmark tables."""
    scored: List[Tuple[float, int]] = []
    for ri, r in enumerate(rows):
        if col_idx < len(r):
            m = re.search(r"-?\d+(?:\.\d+)?", r[col_idx])
            if m:
                scored.append((float(m.group(0)), ri))
    if len(scored) < 2:
        return (-1, -1)
    scored.sort(key=lambda kv: kv[0], reverse=True)
    return (scored[0][1], scored[1][1])


def _add_three_line_table(
    slide,
    tbl_data: TablePayloadV6,
    *,
    x: float,
    y: float,
    w: float,
    h: float,
    primary_hex: str,
    highlight_bg_hex: str = "#EDF2F8",
) -> None:
    headers = tbl_data.headers[:6]
    rows = tbl_data.rows[:6]
    if not headers or not rows:
        return
    n_rows = len(rows) + 1
    n_cols = len(headers)
    shape = slide.shapes.add_table(n_rows, n_cols, Inches(x), Inches(y), Inches(w), Inches(min(h, 0.52 * n_rows + 0.16)))
    shape.name = "L2_three_line_table"
    table = shape.table

    # Precompute SOTA bold / second-best underline indices per numeric column
    sota_ranks: Dict[int, Tuple[int, int]] = {}
    if tbl_data.table_style == "sota_bold_underline":
        for ci in range(1, n_cols):
            sota_ranks[ci] = _find_sota_best_and_second(rows, ci)

    for ci, hdr in enumerate(headers):
        cell = table.cell(0, ci)
        cell.fill.solid()
        cell.fill.fore_color.rgb = RGBColor(255, 255, 255)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        _set_cell_border_xml(cell, top=(1.5, "#222222"), bottom=(0.75, "#222222"))
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT if ci == 0 else PP_ALIGN.CENTER
        r = p.add_run()
        r.text = str(hdr)
        apply_academic_font(r, size_pt=16.0, bold=True, color_rgb=_rgb(primary_hex))

    for ri, row in enumerate(rows):
        is_opt = ri == tbl_data.highlight_row_idx
        is_last = ri == len(rows) - 1
        is_se_row = tbl_data.table_style == "empirical_regression" and any(str(c).strip().startswith("(") for c in row[1:])
        for ci in range(n_cols):
            val = str(row[ci]) if ci < len(row) else ""
            cell = table.cell(ri + 1, ci)
            cell.fill.solid()
            cell.fill.fore_color.rgb = _rgb(highlight_bg_hex) if is_opt else RGBColor(255, 255, 255)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            _set_cell_border_xml(cell, top=None, bottom=(1.5, "#222222") if is_last else None)
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if ci == 0 else PP_ALIGN.CENTER
            r = p.add_run()
            r.text = val
            best_ri, sec_ri = sota_ranks.get(ci, (-1, -1))
            is_bold = is_opt or (ri == best_ri)
            is_under = (ri == sec_ri) and (sec_ri != best_ri)
            col_rgb = _rgb("#595959") if is_se_row else (_rgb(primary_hex) if is_bold else _rgb("#222222"))
            apply_academic_font(r, size_pt=14.5, bold=is_bold, color_rgb=col_rgb, underline=is_under)


# ---------------------------------------------------------------------------
# Auto-Materialize Missing Slide Figures (Charts / Paradigm Components)
# ---------------------------------------------------------------------------

def ensure_v6_slide_assets(deck: DeckSpecV6, assets_dir: Path) -> None:
    """Materialize data-bound charts and paradigm-exclusive components cleanly at exact container ratio."""
    assets_dir.mkdir(parents=True, exist_ok=True)
    pal_id = deck.theme.palette_id
    ratio_by_layout = {
        "asymmetric_63_37": (7.50, 4.85),
        "dual_figure_compare": (5.85, 3.65),
        "multi_panel_grid": (5.85, 1.72),
    }

    for slide in deck.slides:
        bw, bh = ratio_by_layout.get(slide.layout_id, (7.50, 4.85))
        # Generate chart asset if slide has data_binding and needs figure asset
        if slide.data_binding and slide.layout_id in ("asymmetric_63_37", "dual_figure_compare", "multi_panel_grid"):
            existing_chart = next((a for a in slide.figure_assets if a.asset_id.startswith("CHART_")), None)
            if not existing_chart or not Path(existing_chart.image_path).is_file():
                png_p = assets_dir / f"{slide.slide_id}_{slide.data_binding.chart_type}.png"
                svg_p = assets_dir / f"{slide.slide_id}_{slide.data_binding.chart_type}.svg"
                res = render_chart_v6(
                    slide.data_binding.chart_type,
                    slide.data_binding.table_headers,
                    slide.data_binding.table_rows,
                    output_png=png_p,
                    palette_id=pal_id,
                    width_in=bw,
                    height_in=bh,
                    dpi=300,
                    output_svg=svg_p,
                )
                slide.data_binding.bound_metrics = res["stats"].get("bound_metrics", {})
                with Image.open(png_p) as im:
                    w_px, h_px = im.size
                new_asset = FigureAssetV6(
                    asset_id=f"CHART_{slide.slide_id}",
                    image_path=str(png_p),
                    img_w_px=w_px,
                    img_h_px=h_px,
                    caption=res["stats"].get("summary_text", "")[:72],
                )
                slide.figure_assets = [new_asset] + [a for a in slide.figure_assets if not a.asset_id.startswith("CHART_")]

        # Generate paradigm-exclusive component visual for dual_figure_compare or asymmetric when requested
        if slide.paradigm_component and slide.layout_id in ("dual_figure_compare", "asymmetric_63_37"):
            existing_pc = next((a for a in slide.figure_assets if a.asset_id.startswith("PARADIGM_")), None)
            if not existing_pc or not Path(existing_pc.image_path).is_file():
                pc_png = assets_dir / f"{slide.slide_id}_paradigm_{deck.paradigm}.png"
                render_paradigm_component_png(
                    deck.paradigm,
                    pc_png,
                    palette_id=pal_id,
                    smiles_list=slide.paradigm_component.get("smiles") or None,
                    width_in=bw,
                    height_in=bh,
                )
                with Image.open(pc_png) as im:
                    w_px, h_px = im.size
                slide.figure_assets.insert(
                    0,
                    FigureAssetV6(
                        asset_id=f"PARADIGM_{slide.slide_id}",
                        image_path=str(pc_png),
                        img_w_px=w_px,
                        img_h_px=h_px,
                        caption=get_paradigm(deck.paradigm).exclusive_component_label[:26],
                    ),
                )


# ---------------------------------------------------------------------------
# Main PPTX Compiler (Strict Spec Section 6.2)
# ---------------------------------------------------------------------------

def compile_deck_v6_to_pptx(
    deck: DeckSpecV6,
    output_pptx: Path | str,
    *,
    assets_dir: Optional[Path] = None,
    lang: str = "zh",
) -> Path:
    """Compile DeckSpecV6 into a 100% native editable 16:9 PPTX strictly matching Section 6.2 & 6.4."""
    out_p = Path(output_pptx)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    ensure_v6_slide_assets(deck, assets_dir or (out_p.parent / "_v6_assets"))

    prs = Presentation()
    prs.slide_width = Inches(CANVAS_W)
    prs.slide_height = Inches(CANVAS_H)
    blank = prs.slide_layouts[6]

    colors = deck.theme.colors
    total = len(deck.slides)

    for idx, spec in enumerate(deck.slides, start=1):
        slide = prs.slides.add_slide(blank)
        _set_white_bg(slide)

        # Global master chrome (Spec Section 6.2 verbatim)
        _add_textbox(
            slide, MARGIN_X, 0.420, NET_W, 0.850, spec.action_title[:42],
            size_pt=25.0, bold=True, color_hex=colors.text_dark, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.12, name="L3_title",
        )
        _add_line(slide, MARGIN_X, 1.350, 12.733, 1.350, colors.divider, width_pt=0.75, name="L2_top_divider")

        # Body layout dispatch (exact Section 6.2 coordinates)
        lid = spec.layout_id
        if lid == "asymmetric_63_37":
            if spec.figure_assets:
                _place_fitted_figure_with_overlays(slide, spec.figure_assets[0], 0.600, 1.580, 7.500, 4.850, accent_hex=colors.primary, lang=lang, name_prefix="L1_main_fig")
                cap = spec.figure_assets[0].caption
                if cap:
                    _add_textbox(slide, 0.600, 6.480, 7.500, 0.320, cap[:68], size_pt=14.0, color_hex=colors.text_muted, name="L3_fig_caption")
            if spec.kpi_anchor and spec.kpi_anchor.value:
                _add_rect(slide, 8.533, 1.620, 0.042, 1.100, colors.accent, name="L2_kpi_bar")
                _add_textbox(slide, 8.680, 1.580, 4.053, 0.720, spec.kpi_anchor.value[:14], size_pt=42.0, bold=True, color_hex=colors.primary, anchor=MSO_ANCHOR.MIDDLE, name="L3_kpi_val")
                _add_textbox(slide, 8.680, 2.320, 4.053, 0.380, spec.kpi_anchor.label[:34], size_pt=14.0, color_hex=colors.text_muted, name="L3_kpi_lbl")
            _add_bullets(slide, 8.533, 2.950, 4.200, 3.800, spec.bullets, accent_hex=colors.accent, size_pt=18.0, line_spacing=1.5, name="L3_bullets")

        elif lid == "dual_figure_compare":
            boxes = ((0.600, 1.580, 5.850, 3.650), (6.883, 1.580, 5.850, 3.650))
            for fi, (bx, by, bw, bh) in enumerate(boxes):
                if fi < len(spec.figure_assets):
                    _place_fitted_figure_with_overlays(slide, spec.figure_assets[fi], bx, by, bw, bh, accent_hex=colors.primary, lang=lang, name_prefix=f"L1_dual_{fi}")
                head = spec.figure_assets[fi].caption[:30] if fi < len(spec.figure_assets) and spec.figure_assets[fi].caption else f"对照视角 0{fi + 1}"
                body = spec.bullets[fi] if fi < len(spec.bullets) else "左右共享水平基线实现高精度视觉对照"
                _add_textbox(slide, bx, 5.350, bw, 0.42, head, size_pt=18.0, bold=True, color_hex=colors.primary, name=f"L3_dual_h_{fi}")
                _add_textbox(slide, bx, 5.800, bw, 0.95, body, size_pt=18.0, color_hex=colors.text_dark, line_spacing=1.5, name=f"L3_dual_b_{fi}")

        elif lid == "multi_panel_grid":
            panels = (
                (0.600, 1.550, 5.850, 1.720, 3.300, "A"),
                (6.883, 1.550, 5.850, 1.720, 3.300, "B"),
                (0.600, 3.780, 5.850, 1.720, 5.530, "C"),
                (6.883, 3.780, 5.850, 1.720, 5.530, "D"),
            )
            for pi, (px, py, pw, ph, cap_y, plbl) in enumerate(panels):
                if pi < len(spec.figure_assets):
                    _place_fitted_figure_with_overlays(slide, spec.figure_assets[pi], px, py, pw, ph, accent_hex=colors.primary, lang=lang, name_prefix=f"L1_panel_{plbl}")
                    cap_txt = f"({plbl}) {spec.figure_assets[pi].caption[:40]}"
                else:
                    cap_txt = f"({plbl}) 面板 {plbl} 实测佐证"
                _add_textbox(slide, px, cap_y, pw, 0.300, cap_txt, size_pt=14.0, color_hex=colors.text_muted, name=f"L3_panel_cap_{plbl}")
            _add_line(slide, 0.600, 6.000, 12.733, 6.000, colors.divider, width_pt=0.75, name="L2_grid_sep")
            summary_txt = "  |  ".join(spec.bullets[:2]) or "多面板交叉证据一致支持核心科学结论"
            _add_textbox(slide, 0.600, 6.100, 12.133, 0.700, summary_txt[:66], size_pt=18.0, bold=True, color_hex=colors.primary, anchor=MSO_ANCHOR.MIDDLE, name="L3_grid_summary")

        elif lid == "horizontal_pipeline":
            stages = spec.pipeline_stages[:4] if spec.pipeline_stages else [
                {"step": f"0{i + 1}", "title": f"阶段 {i + 1}", "bullets": [b]}
                for i, b in enumerate((spec.bullets or ["需求建模", "核心构建", "实验验证"])[:3])
            ]
            n_st = len(stages)
            if n_st == 3:
                xs, col_w, gap = (0.600, 4.781, 8.962), 3.770, 0.411
            else:
                xs, col_w, gap = (0.600, 3.727, 6.854, 9.981), 2.750, 0.377
            for si, st in enumerate(stages[: len(xs)]):
                sx = xs[si]
                _add_rect(slide, sx, 1.700, col_w, 0.042, colors.primary if si == n_st - 1 else colors.accent, name=f"L2_pipe_bar_{si}")
                _add_textbox(slide, sx, 1.800, col_w, 0.850, f"{st.get('step', f'0{si+1}')}  {st.get('title', '')}"[:20], size_pt=18.0, bold=True, color_hex=colors.primary, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_pipe_t_{si}")
                _add_bullets(slide, sx, 2.900, col_w, 3.750, st.get("bullets") or [], accent_hex=colors.accent, size_pt=18.0, line_spacing=1.5, name=f"L3_pipe_b_{si}")
                if si < len(xs) - 1:
                    arr_x = sx + col_w + (gap - 0.240) * 0.5
                    arr = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(arr_x), Inches(2.050), Inches(0.240), Inches(0.250))
                    arr.name = f"L2_pipe_arr_{si}"
                    arr.fill.solid()
                    arr.fill.fore_color.rgb = _rgb(colors.accent)
                    arr.line.fill.background()

        elif lid == "academic_three_line_table":
            if spec.table_data:
                _add_three_line_table(slide, spec.table_data, x=0.600, y=1.650, w=7.600, h=4.400, primary_hex=colors.primary, highlight_bg_hex=colors.highlight_bg)
                if spec.table_data.footnote:
                    _add_textbox(slide, 0.600, 6.200, 7.600, 0.520, spec.table_data.footnote[:80], size_pt=14.0, color_hex=colors.text_muted, name="L3_tbl_note")
            if spec.kpi_anchor and spec.kpi_anchor.value:
                _add_rect(slide, 8.633, 1.650, 0.042, 0.960, colors.accent, name="L2_tbl_kpi_bar")
                _add_textbox(slide, 8.780, 1.650, 3.950, 0.660, spec.kpi_anchor.value[:14], size_pt=36.0, bold=True, color_hex=colors.primary, name="L3_tbl_kpi_val")
                _add_textbox(slide, 8.780, 2.320, 3.950, 0.340, spec.kpi_anchor.label[:30], size_pt=14.0, color_hex=colors.text_muted, name="L3_tbl_kpi_lbl")
            _add_bullets(slide, 8.633, 2.900, 4.100, 3.600, spec.bullets, accent_hex=colors.accent, size_pt=18.0, line_spacing=1.5, name="L3_tbl_bullets")

        elif lid == "versus_split":
            vl = spec.versus_left or {"title": "现有研究局限", "bullets": spec.bullets[:2]}
            vr = spec.versus_right or {"title": "本研究突破方案", "bullets": spec.bullets[1:] or spec.bullets[:2]}
            _add_textbox(slide, 0.600, 1.650, 5.650, 0.550, str(vl.get("title", "传统局限"))[:20], size_pt=20.0, bold=True, color_hex=colors.text_muted, name="L3_vs_lh")
            _add_line(slide, 0.600, 2.260, 6.250, 2.260, colors.divider, width_pt=0.75, name="L2_vs_lu")
            _add_bullets(slide, 0.600, 2.500, 5.650, 4.150, vl.get("bullets") or [], accent_hex=colors.text_muted, size_pt=18.0, line_spacing=1.5, name="L3_vs_lb")

            _add_line(slide, 6.666, 1.750, 6.666, 6.550, colors.divider, width_pt=0.75, name="L2_vs_div")
            badge = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(6.406), Inches(3.880), Inches(0.520), Inches(0.520))
            badge.name = "L2_vs_badge"
            badge.fill.solid()
            badge.fill.fore_color.rgb = RGBColor(255, 255, 255)
            badge.line.color.rgb = _rgb(colors.primary)
            badge.line.width = Pt(1.2)
            _add_textbox(slide, 6.406, 3.920, 0.520, 0.440, "VS", size_pt=14.0, bold=True, color_hex=colors.primary, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_vs_txt")

            _add_textbox(slide, 7.083, 1.650, 5.650, 0.550, str(vr.get("title", "本研究方案"))[:20], size_pt=20.0, bold=True, color_hex=colors.primary, name="L3_vs_rh")
            _add_rect(slide, 7.083, 2.240, 5.650, 0.042, colors.primary, name="L2_vs_ru")
            _add_bullets(slide, 7.083, 2.500, 5.650, 4.150, vr.get("bullets") or [], accent_hex=colors.primary, size_pt=18.0, line_spacing=1.5, name="L3_vs_rb")

        # Footer & Page Number (Spec Section 6.2 verbatim)
        _add_textbox(slide, 0.600, 6.950, 10.800, 0.350, (spec.footer_note or f"Academic Studio v6.2 · {deck.paradigm}")[:76], size_pt=14.0, color_hex=colors.text_muted, name="L3_footer")
        _add_textbox(slide, 11.533, 6.950, 1.200, 0.350, f"{idx} / {total}", size_pt=14.0, color_hex=colors.text_muted, align=PP_ALIGN.RIGHT, name="L3_page_num")

        # Speaker Notes including Paradigm Reviewer High-Risk Q&A
        qa_lines = [f"Q{qi + 1}: {qa.question}\nA{qi + 1}: {qa.defense_answer}" for qi, qa in enumerate(spec.speaker_notes.reviewer_qa)]
        notes_blob = "\n\n".join(
            part for part in (
                spec.speaker_notes.oral_script,
                f"[方法细节]\n{spec.speaker_notes.method_details}" if spec.speaker_notes.method_details else "",
                "[审稿人 / 答辩评委高危追问与防御话术]\n" + "\n\n".join(qa_lines) if qa_lines else "",
            )
            if part
        )
        if notes_blob:
            slide.notes_slide.notes_text_frame.text = notes_blob

    prs.save(str(out_p))
    return out_p


# ---------------------------------------------------------------------------
# 1:1 High-DPI Pillow Preview Renderer (L1 / L2 / L3 Layer-Aware)
# ---------------------------------------------------------------------------

def _px(inch_val: float) -> int:
    return int(round(inch_val * SCALE_PX))


def _pil_font(pt: float, bold: bool = False, text: str = ""):
    is_cjk = any(
        ("\u4e00" <= ch <= "\u9fff") or ("\u3000" <= ch <= "\u303f") or ("\uff00" <= ch <= "\uffef")
        for ch in (text or "")
    )
    px_sz = max(14, int(round(pt * (SCALE_PX / 72.0))))
    return resolve_pil_font(px_sz, is_cjk=is_cjk, bold=bold)


def _draw_wrapped(draw: ImageDraw.ImageDraw, x_in: float, y_in: float, w_in: float, text: str, pt: float, bold: bool, color_hex: str, line_mult: float = 1.38, align: str = "left") -> float:
    fnt = _pil_font(pt, bold=bold, text=text)
    max_w = _px(w_in)
    lines: List[str] = []
    cur = ""
    for ch in text:
        if ch == "\n":
            lines.append(cur)
            cur = ""
            continue
        if cur and draw.textlength(cur + ch, font=fnt) > max_w:
            lines.append(cur)
            cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    cy = _px(y_in)
    lh = int(round(getattr(fnt, "size", 24) * line_mult))
    col = hex_to_rgb(color_hex)
    for ln in lines:
        lx = _px(x_in)
        if align == "center":
            lx = _px(x_in) + max(0, int((max_w - draw.textlength(ln, font=fnt)) * 0.5))
        elif align == "right":
            lx = _px(x_in) + max(0, int(max_w - draw.textlength(ln, font=fnt)))
        draw.text((lx, cy), ln, fill=col, font=fnt)
        cy += lh
    return cy / SCALE_PX


def render_slide_v6_preview(
    deck: DeckSpecV6,
    spec: SlideV6,
    slide_no: int,
    output_png: Path | str,
    *,
    layers: Sequence[str] = ("L1", "L2", "L3"),
    lang: str = "zh",
) -> Path:
    """Render a 1920x1080 1:1 preview of any DeckSpecV6 slide matching compile_deck_v6_to_pptx."""
    show_l1 = "L1" in layers
    show_l2 = "L2" in layers
    show_l3 = "L3" in layers

    canvas = Image.new("RGB", (_px(CANVAS_W), _px(CANVAS_H)), (255, 255, 255))
    draw = ImageDraw.Draw(canvas)
    colors = deck.theme.colors
    total = max(len(deck.slides), 1)

    if show_l3:
        _draw_wrapped(draw, MARGIN_X, 0.48, NET_W, spec.action_title[:42], 25.0, True, colors.text_dark, 1.12)
    if show_l2:
        draw.line([(_px(MARGIN_X), _px(1.35)), (_px(12.733), _px(1.35))], fill=hex_to_rgb(colors.divider), width=2)

    def _paste_fig(asset: FigureAssetV6, bx: float, by: float, bw: float, bh: float) -> None:
        img_p = Path(asset.image_path)
        if not img_p.is_file():
            return
        with Image.open(img_p) as im:
            rgba = im.convert("RGBA")
            iw, ih = rgba.size
        dl, dt, dw, dh = compute_fitted_image_rect(bx, by, bw, bh, iw, ih)
        if show_l1:
            res = rgba.resize((max(1, _px(dw)), max(1, _px(dh))), Image.Resampling.LANCZOS)
            canvas.paste(res, (_px(dl), _px(dt)), res)
        if show_l3:
            for ov in asset.overlay_textboxes:
                tl, tt, tw, th = compute_overlay_emu_rect(bx, by, bw, bh, iw, ih, ov.model_dump())
                txt = (ov.text_zh if lang == "zh" else ov.text_en) or ov.text_zh or ov.text_en
                if txt:
                    draw.rectangle([_px(tl), _px(tt), _px(tl + tw), _px(tt + th)], fill=(255, 255, 255), outline=hex_to_rgb(colors.divider), width=1)
                    _draw_wrapped(draw, tl + 0.04, tt + 0.04, tw - 0.08, txt, max(14.0, ov.font_pt), True, colors.primary, 1.15)

    def _draw_bullet_list(bx: float, by: float, bw: float, bullets: Sequence[str], accent_hex: str) -> None:
        if not show_l3:
            return
        cy = by
        for b in [str(x).strip()[:28] for x in bullets if str(x).strip()][:3]:
            cy = _draw_wrapped(draw, bx, cy, bw, f"▪  {b}", 18.0, False, colors.text_dark, 1.48) + 0.14

    lid = spec.layout_id
    if lid == "asymmetric_63_37":
        if spec.figure_assets:
            _paste_fig(spec.figure_assets[0], 0.600, 1.580, 7.500, 4.850)
            if show_l3 and spec.figure_assets[0].caption:
                _draw_wrapped(draw, 0.600, 6.480, 7.500, spec.figure_assets[0].caption[:68], 14.0, False, colors.text_muted)
        if spec.kpi_anchor and spec.kpi_anchor.value:
            if show_l2:
                draw.rectangle([_px(8.533), _px(1.620), _px(8.575), _px(2.720)], fill=hex_to_rgb(colors.accent))
            if show_l3:
                _draw_wrapped(draw, 8.680, 1.580, 4.053, spec.kpi_anchor.value[:14], 40.0, True, colors.primary, 1.05)
                _draw_wrapped(draw, 8.680, 2.340, 4.053, spec.kpi_anchor.label[:34], 14.0, False, colors.text_muted)
        _draw_bullet_list(8.533, 2.950, 4.200, spec.bullets, colors.accent)

    elif lid == "dual_figure_compare":
        for fi, (bx, by, bw, bh) in enumerate(((0.600, 1.580, 5.850, 3.650), (6.883, 1.580, 5.850, 3.650))):
            if fi < len(spec.figure_assets):
                _paste_fig(spec.figure_assets[fi], bx, by, bw, bh)
            if show_l3:
                head = spec.figure_assets[fi].caption[:30] if fi < len(spec.figure_assets) and spec.figure_assets[fi].caption else f"对照视角 0{fi + 1}"
                body = spec.bullets[fi] if fi < len(spec.bullets) else "左右共享水平基线实现直观对照"
                _draw_wrapped(draw, bx, 5.360, bw, head, 18.0, True, colors.primary, 1.2)
                _draw_wrapped(draw, bx, 5.820, bw, body, 18.0, False, colors.text_dark, 1.45)

    elif lid == "multi_panel_grid":
        for pi, (px, py, pw, ph, cap_y, plbl) in enumerate((
            (0.600, 1.550, 5.850, 1.720, 3.300, "A"),
            (6.883, 1.550, 5.850, 1.720, 3.300, "B"),
            (0.600, 3.780, 5.850, 1.720, 5.530, "C"),
            (6.883, 3.780, 5.850, 1.720, 5.530, "D"),
        )):
            if pi < len(spec.figure_assets):
                _paste_fig(spec.figure_assets[pi], px, py, pw, ph)
                cap_txt = f"({plbl}) {spec.figure_assets[pi].caption[:40]}"
            else:
                cap_txt = f"({plbl}) 面板 {plbl} 实测佐证"
            if show_l3:
                _draw_wrapped(draw, px, cap_y, pw, cap_txt, 14.0, False, colors.text_muted)
        if show_l2:
            draw.line([(_px(0.600), _px(6.000)), (_px(12.733), _px(6.000))], fill=hex_to_rgb(colors.divider), width=2)
        if show_l3:
            _draw_wrapped(draw, 0.600, 6.140, 12.133, ("  |  ".join(spec.bullets[:2]) or "跨面板整合核心结论")[:66], 18.0, True, colors.primary)

    elif lid == "horizontal_pipeline":
        stages = spec.pipeline_stages[:4] if spec.pipeline_stages else [
            {"step": f"0{i + 1}", "title": f"阶段 {i + 1}", "bullets": [b]} for i, b in enumerate(spec.bullets[:3])
        ]
        xs, col_w, gap = ((0.600, 4.781, 8.962), 3.770, 0.411) if len(stages) == 3 else ((0.600, 3.727, 6.854, 9.981), 2.750, 0.377)
        for si, st in enumerate(stages[: len(xs)]):
            sx = xs[si]
            if show_l2:
                draw.rectangle([_px(sx), _px(1.700), _px(sx + col_w), _px(1.745)], fill=hex_to_rgb(colors.primary if si == len(stages) - 1 else colors.accent))
                if si < len(xs) - 1:
                    ax0 = _px(sx + col_w + (gap - 0.22) * 0.5)
                    ay = _px(2.170)
                    draw.polygon([(ax0, ay - 12), (ax0 + 26, ay), (ax0, ay + 12)], fill=hex_to_rgb(colors.accent))
            if show_l3:
                _draw_wrapped(draw, sx, 1.920, col_w, f"{st.get('step', f'0{si+1}')}  {st.get('title', '')}"[:20], 18.0, True, colors.primary)
            _draw_bullet_list(sx, 2.900, col_w, st.get("bullets") or [], colors.accent)

    elif lid == "academic_three_line_table":
        if spec.table_data and spec.table_data.headers:
            headers = spec.table_data.headers[:6]
            rows = spec.table_data.rows[:6]
            n_cols = len(headers)
            tx, ty, tw = 0.600, 1.650, 7.600
            row_h = min(0.68, 4.20 / max(len(rows) + 1, 1))
            cw = tw / max(n_cols, 1)
            if show_l2:
                draw.line([(_px(tx), _px(ty)), (_px(tx + tw), _px(ty))], fill=(34, 34, 34), width=4)
                draw.line([(_px(tx), _px(ty + row_h)), (_px(tx + tw), _px(ty + row_h))], fill=(34, 34, 34), width=2)
                draw.line([(_px(tx), _px(ty + row_h * (len(rows) + 1))), (_px(tx + tw), _px(ty + row_h * (len(rows) + 1)))], fill=(34, 34, 34), width=4)
            if show_l3:
                for ci, hdr in enumerate(headers):
                    _draw_wrapped(draw, tx + ci * cw + 0.06, ty + 0.16, cw - 0.12, str(hdr)[:14], 15.5, True, colors.primary, align="left" if ci == 0 else "center")
            for ri, row in enumerate(rows):
                ry = ty + (ri + 1) * row_h
                is_opt = ri == spec.table_data.highlight_row_idx
                if show_l2 and is_opt:
                    draw.rectangle([_px(tx), _px(ry + 0.02), _px(tx + tw), _px(ry + row_h - 0.02)], fill=hex_to_rgb(colors.highlight_bg))
                if show_l3:
                    for ci in range(n_cols):
                        val = str(row[ci]) if ci < len(row) else ""
                        _draw_wrapped(draw, tx + ci * cw + 0.06, ry + 0.16, cw - 0.12, val[:16], 14.5, is_opt, colors.primary if is_opt else colors.text_dark, align="left" if ci == 0 else "center")
            if show_l3 and spec.table_data.footnote:
                _draw_wrapped(draw, 0.600, 6.200, 7.600, spec.table_data.footnote[:80], 14.0, False, colors.text_muted)
        if spec.kpi_anchor and spec.kpi_anchor.value:
            if show_l2:
                draw.rectangle([_px(8.633), _px(1.650), _px(8.675), _px(2.610)], fill=hex_to_rgb(colors.accent))
            if show_l3:
                _draw_wrapped(draw, 8.780, 1.650, 3.950, spec.kpi_anchor.value[:14], 36.0, True, colors.primary, 1.05)
                _draw_wrapped(draw, 8.780, 2.340, 3.950, spec.kpi_anchor.label[:30], 14.0, False, colors.text_muted)
        _draw_bullet_list(8.633, 2.900, 4.100, spec.bullets, colors.accent)

    elif lid == "versus_split":
        vl = spec.versus_left or {"title": "现有研究局限", "bullets": spec.bullets[:2]}
        vr = spec.versus_right or {"title": "本研究突破方案", "bullets": spec.bullets[1:] or spec.bullets[:2]}
        if show_l3:
            _draw_wrapped(draw, 0.600, 1.680, 5.650, str(vl.get("title", "传统局限"))[:20], 20.0, True, colors.text_muted)
            _draw_wrapped(draw, 7.083, 1.680, 5.650, str(vr.get("title", "本研究方案"))[:20], 20.0, True, colors.primary)
        if show_l2:
            draw.line([(_px(0.600), _px(2.260)), (_px(6.250), _px(2.260))], fill=hex_to_rgb(colors.divider), width=2)
            draw.rectangle([_px(7.083), _px(2.240), _px(12.733), _px(2.285)], fill=hex_to_rgb(colors.primary))
            draw.line([(_px(6.666), _px(1.750)), (_px(6.666), _px(6.550))], fill=hex_to_rgb(colors.divider), width=2)
            draw.ellipse([_px(6.406), _px(3.880), _px(6.926), _px(4.400)], fill=(255, 255, 255), outline=hex_to_rgb(colors.primary), width=3)
        if show_l3:
            _draw_wrapped(draw, 6.406, 4.000, 0.520, "VS", 14.0, True, colors.primary, align="center")
        _draw_bullet_list(0.600, 2.500, 5.650, vl.get("bullets") or [], colors.text_muted)
        _draw_bullet_list(7.083, 2.500, 5.650, vr.get("bullets") or [], colors.primary)

    if show_l3:
        _draw_wrapped(draw, 0.600, 6.950, 10.800, (spec.footer_note or f"Academic Studio v6.2 · {deck.paradigm}")[:76], 14.0, False, colors.text_muted)
        _draw_wrapped(draw, 11.533, 6.950, 1.200, f"{slide_no} / {total}", 14.0, False, colors.text_muted, align="right")

    out_p = Path(output_png)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(str(out_p), "PNG")
    return out_p
