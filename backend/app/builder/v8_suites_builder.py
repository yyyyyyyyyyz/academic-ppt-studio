"""Native Editable python-pptx OOXML Builders for V8.1 Suites (Packs 06 / 07 / 08 / 10).

1:1 OOXML counterpart of `app.qa.v8_suites_renderer`, preserving 100% native
PowerPoint editability:
- Pack 06 (`glassmorphism`): `<p:bg>` porcelain aurora picture + `<a:alpha val="84000"/>` frosted rounded rectangles
- Pack 07 (`morandi_editorial`): Deep navy left spine `#132C4E` + `Noto Serif SC` headings + hairline three-line tables
- Pack 08 (`bento_grid`): Warm parchment `#F9F4E6` + matte pine dark anchor cards + `IBM Plex Mono` telemetry + pigment swatch ovals
- Pack 10 (`consulting_watermark`): Cream loose-leaf paper `#FCF4E1` + punch holes + translucent washi tape + butter-ochre sticky notes
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable, Optional, Tuple

from lxml import etree
from PIL import Image
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

from ..assets.artwork_registry import get_pack_artwork
from ..figure_factory.palettes import ScientificPalette, get_palette
from ..qa.v8_suites_renderer import (
    V8PaletteTokens,
    _clean_text,
    _extract_cover_meta,
    _fig_asset_paths,
    _pick_archetype,
    _safe_dd,
    _toc_entries,
    get_v8_porcelain_bg_image,
    is_v8_suite_deck,
    resolve_v8_tokens,
)
from ..schemas.deck_spec import DeckSpec, SlideSpec, SlideType
from .academic_extras import apply_three_line_table_borders, detect_best_cell_indices
from .v5_layouts import _rgb, add_box_text, add_line, add_rect, add_rounded_box
from .xml_utils import configure_zero_fill_textbox, populate_paragraph


def _v8_fonts(deck: DeckSpec, tok: V8PaletteTokens) -> Tuple[str, str, str, str]:
    fonts = (deck.locked_standards.fonts if deck.locked_standards else None) or {}
    ea_f = fonts.get("ea", "Noto Sans SC")
    heading_ea = fonts.get("heading_ea") or ("Noto Serif SC" if tok.serif_heading else ea_f)
    lat_f = fonts.get("latin", "Inter")
    mono_f = fonts.get("mono") or lat_f
    return ea_f, heading_ea, lat_f, mono_f


def _set_solid_bg(slide, hex_str: str) -> None:
    bg = slide.background
    bg.fill.solid()
    bg.fill.fore_color.rgb = _rgb(hex_str)


def _set_picture_bg(slide, img_path: Path, fallback_hex: str) -> None:
    try:
        _, r_id = slide.part.get_or_add_image_part(str(img_path))
        c_sld = slide._element.cSld
        old = c_sld.find(qn("p:bg"))
        if old is not None:
            c_sld.remove(old)
        bg = etree.Element(qn("p:bg"))
        bg_pr = etree.SubElement(bg, qn("p:bgPr"))
        blip_fill = etree.SubElement(bg_pr, qn("a:blipFill"), dpi="0", rotWithShape="1")
        blip = etree.SubElement(blip_fill, qn("a:blip"))
        blip.set(qn("r:embed"), r_id)
        stretch = etree.SubElement(blip_fill, qn("a:stretch"))
        etree.SubElement(stretch, qn("a:fillRect"))
        etree.SubElement(bg_pr, qn("a:effectLst"))
        c_sld.insert(0, bg)
    except Exception:
        _set_solid_bg(slide, fallback_hex)


def _set_shape_alpha(shape, fill_hex: str, alpha_val: int = 84000) -> None:
    shape.fill.solid()
    shape.fill.fore_color.rgb = _rgb(fill_hex)
    sp_pr = shape._element.spPr
    sf = sp_pr.find(qn("a:solidFill"))
    if sf is None:
        return
    srgb = sf.find(qn("a:srgbClr"))
    if srgb is None:
        return
    for old in srgb.findall(qn("a:alpha")):
        srgb.remove(old)
    etree.SubElement(srgb, qn("a:alpha"), val=str(int(alpha_val)))


def _add_card(
    slide,
    tok: V8PaletteTokens,
    x: float,
    y: float,
    w: float,
    h: float,
    *,
    fill: Optional[str] = None,
    border: Optional[str] = None,
    radius: float = 0.06,
    name: str = "L2_v8_card",
):
    if tok.theme == "glassmorphism":
        shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        shp.adjustments[0] = max(0.01, min(0.5, radius))
        _set_shape_alpha(shp, fill or "#FFFFFF", alpha_val=84000)
        shp.line.color.rgb = _rgb(border or "#FFFFFF")
        shp.line.width = Pt(1.0)
        shp.name = name
        return shp
    return add_rounded_box(
        slide,
        x,
        y,
        w,
        h,
        fill_hex=fill or tok.card,
        border_hex=border or tok.rule,
        border_pt=0.85,
        radius=radius,
        name=name,
    )


def _add_pic_fit(slide, img_path: Path, x: float, y: float, w: float, h: float, *, name: str = "L1_v8_fig") -> None:
    if not img_path.is_file() or w <= 0.05 or h <= 0.05:
        return
    with Image.open(img_path) as im:
        pw, ph = im.size
    if pw <= 0 or ph <= 0:
        return
    ar = pw / ph
    if w / h > ar:
        dh = h
        dw = dh * ar
    else:
        dw = w
        dh = dw / ar
    # Guard audit_pptx <85% slide area cap while maintaining clean margins
    slide_area = 13.333 * 7.5
    if (dw * dh) / slide_area > 0.78:
        sc = (0.78 * slide_area / (dw * dh)) ** 0.5
        dw *= sc
        dh *= sc
    cx = x + 0.5 * (w - dw)
    cy = y + 0.5 * (h - dh)
    pic = slide.shapes.add_picture(str(img_path), Inches(cx), Inches(cy), width=Inches(dw), height=Inches(dh))
    pic.name = name


def _add_cropped_cover_pic(
    slide,
    img_path: Path,
    x: float,
    y: float,
    w: float,
    h: float,
    *,
    name: str = "L1_v8_art",
    tmp_tag: str = "crop",
) -> None:
    if not img_path.is_file() or w <= 0.05 or h <= 0.05:
        return
    # Crop in-memory to match target box aspect ratio cleanly without distortion
    import io

    with Image.open(img_path) as im:
        src = im.convert("RGB")
        sw, sh = src.size
        src_ar = sw / max(1, sh)
        dst_ar = w / max(0.01, h)
        if src_ar > dst_ar:
            nw = max(4, int(sh * dst_ar))
            off = max(0, (sw - nw) // 2)
            src = src.crop((off, 0, off + nw, sh))
        elif src_ar < dst_ar:
            nh = max(4, int(sw / dst_ar))
            off = max(0, (sh - nh) // 2)
            src = src.crop((0, off, sw, off + nh))
        buf = io.BytesIO()
        src.save(buf, format="PNG")
        buf.seek(0)
        pic = slide.shapes.add_picture(buf, Inches(x), Inches(y), width=Inches(w), height=Inches(h))
        pic.name = name


def _apply_slide_bg(slide, tok: V8PaletteTokens) -> None:
    if tok.theme == "glassmorphism":
        _set_picture_bg(slide, get_v8_porcelain_bg_image(), tok.bg)
    else:
        _set_solid_bg(slide, tok.bg)


def _add_punch_holes_pptx(slide, tok: V8PaletteTokens) -> None:
    for hi, hy in enumerate((0.95, 2.35, 3.75, 5.15, 6.55)):
        ov = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(0.24), Inches(hy - 0.11), Inches(0.22), Inches(0.22))
        ov.fill.solid()
        ov.fill.fore_color.rgb = _rgb("#FFFDF8")
        ov.line.color.rgb = _rgb("#D5C5A3")
        ov.line.width = Pt(1.0)
        ov.name = f"L2_punch_{hi}"
    add_line(slide, 0.68, 0.26, 0.68, 7.24, color_hex=tok.rule, width_pt=0.9)


def _add_washi_tape_pptx(slide, x: float, y: float, w: float, h: float, hex_col: str, rot_deg: float = -4.0, name: str = "L2_washi") -> None:
    tp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    _set_shape_alpha(tp, hex_col, alpha_val=76000)
    tp.line.fill.background()
    tp.rotation = rot_deg
    tp.name = name


def _add_swatches_pptx(slide, x: float, y: float, swatches, *, gap: float = 1.12, name_pref: str = "swatch") -> None:
    for idx, (col_hex, lbl) in enumerate(swatches[:5]):
        cx = x + idx * gap
        ov = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(cx), Inches(y), Inches(0.24), Inches(0.24))
        ov.fill.solid()
        ov.fill.fore_color.rgb = _rgb(col_hex)
        ov.line.color.rgb = _rgb("#CFC5B0")
        ov.line.width = Pt(0.75)
        ov.name = f"L2_{name_pref}_{idx}"
        add_box_text(
            slide,
            max(0.0, cx - 0.34),
            y + 0.28,
            0.92,
            0.22,
            lbl,
            size_pt=8.0,
            bold=True,
            color_hex="#5F5B50",
            align=PP_ALIGN.CENTER,
            name=f"L3_meta_sw_{idx}",
        )


def _add_chrome_pptx(slide, spec: SlideSpec, deck: DeckSpec, tok: V8PaletteTokens, total_slides: int, *, spine_label: str = "") -> Tuple[float, float, float]:
    ea_f, heading_ea, lat_f, mono_f = _v8_fonts(deck, tok)

    if tok.theme == "glassmorphism":
        _add_card(slide, tok, 0.54, 0.34, 12.25, 0.62, radius=0.14, name="L2_glass_hdr")
        add_box_text(slide, 0.78, 0.42, 5.10, 0.46, spec.title, size_pt=14.0, bold=True, color_hex=tok.ink, anchor=MSO_ANCHOR.MIDDLE, name="L3_title", ea_font=heading_ea, latin_font=lat_f)
        navs = list(spec.nav_sections or ["产品愿景", "核心架构", "实测表现", "发布路线"])[:4]
        act = int(spec.active_nav_idx or 0) % max(1, len(navs))
        pill_w = 1.62
        for i, nav_lbl in enumerate(navs):
            px0 = 6.08 + i * (pill_w + 0.08)
            is_act = i == act
            if is_act:
                add_rounded_box(slide, px0, 0.47, pill_w, 0.36, fill_hex=tok.primary, border_hex=None, border_pt=0.0, radius=0.35, name=f"L2_nav_pill_{i}")
            add_box_text(slide, px0 + 0.04, 0.47, pill_w - 0.08, 0.36, nav_lbl.split("|")[0][:6], size_pt=9.5, bold=is_act, color_hex="#FFFFFF" if is_act else tok.muted, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_nav_tab_{i}", ea_font=ea_f, latin_font=lat_f)
        aff = (deck.meta.affiliation or "").strip() or deck.meta.major_label or ""
        add_box_text(slide, 0.54, 6.96, 8.20, 0.26, f"{aff}  ·  {spec.eyebrow}".strip(" ·"), size_pt=8.5, color_hex=tok.muted, name="L3_footer_left", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 11.40, 6.96, 1.38, 0.26, f"{spec.slide_no:02d} / {total_slides:02d}", size_pt=8.5, bold=True, color_hex=tok.primary, align=PP_ALIGN.RIGHT, name="L3_page_num", ea_font=ea_f, latin_font=mono_f)
        return 0.54, 1.12, 12.25

    if tok.theme == "morandi_editorial":
        sw = 0.78
        add_rect(slide, 0.0, 0.0, sw, 7.5, fill_hex=tok.primary, border_hex=None, border_pt=0.0, name="L2_spine_bar")
        add_line(slide, 0.24, 0.98, sw - 0.24, 0.98, color_hex=tok.accent, width_pt=2.0)
        add_line(slide, 0.28, 3.05, sw - 0.28, 3.05, color_hex="#385884", width_pt=1.5)
        add_box_text(slide, 0.04, 0.42, sw - 0.08, 0.44, f"{spec.slide_no:02d}", size_pt=20.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_badge_spno", ea_font=heading_ea, latin_font=mono_f)
        sec_zh = (spine_label or spec.section_name or "研究精读").lstrip("0123456789. ")[:4] or "精读"
        add_box_text(slide, 0.08, 1.24, sw - 0.16, 1.65, "\n".join(list(sec_zh)), size_pt=11.0, bold=True, color_hex="#E2ECF8", align=PP_ALIGN.CENTER, line_spacing=1.30, name="L3_meta_spzh", ea_font=heading_ea, latin_font=lat_f)
        en_lbl = (spec.eyebrow or "INSIGHT").split("·")[-1].strip()[:10].upper()
        add_box_text(slide, 0.04, 3.22, sw - 0.08, 0.30, en_lbl, size_pt=7.0, bold=True, color_hex="#8AA6CB", align=PP_ALIGN.CENTER, name="L3_meta_spen", ea_font=ea_f, latin_font=mono_f)
        if spec.slide_type == SlideType.content:
            add_box_text(slide, 1.14, 0.14, 7.20, 0.80, en_lbl, size_pt=44.0, bold=True, color_hex=tok.watermark, name="L2_watermark_hdr", ea_font=ea_f, latin_font=lat_f)
            add_box_text(slide, 1.24, 0.42, 11.40, 0.48, spec.title, size_pt=18.0, bold=True, color_hex=tok.primary, name="L3_title", ea_font=heading_ea, latin_font=lat_f)
            add_box_text(slide, 1.24, 6.98, 11.50, 0.24, f"{deck.meta.affiliation or 'Paper Study'}  ·  Page {spec.slide_no:02d} / {total_slides:02d}", size_pt=8.5, bold=True, color_hex=tok.muted, align=PP_ALIGN.RIGHT, name="L3_footer_r", ea_font=ea_f, latin_font=mono_f)
        return 1.24, 1.06, 11.50

    if tok.theme == "bento_grid":
        add_line(slide, 0.62, 0.92, 12.71, 0.92, color_hex=tok.rule, width_pt=1.0)
        add_line(slide, 0.62, 6.92, 12.71, 6.92, color_hex=tok.rule, width_pt=1.0)
        add_box_text(slide, 0.62, 0.30, 3.20, 0.24, (spec.eyebrow or "EDITORIAL").strip()[:26], size_pt=8.5, bold=True, color_hex=tok.accent, name="L3_badge_ey", ea_font=ea_f, latin_font=mono_f)
        add_box_text(slide, 0.62, 0.52, 10.60, 0.38, spec.title, size_pt=16.0, bold=True, color_hex=tok.ink, name="L3_title", ea_font=heading_ea, latin_font=lat_f)
        add_box_text(slide, 11.40, 0.44, 1.31, 0.34, f"P.{spec.slide_no:02d}", size_pt=12.0, bold=True, color_hex=tok.primary, align=PP_ALIGN.RIGHT, name="L3_page_num", ea_font=heading_ea, latin_font=mono_f)
        add_box_text(slide, 0.62, 6.99, 9.00, 0.24, f"{deck.meta.affiliation or 'Editorial Archive'}  ·  {spec.section_name}", size_pt=8.5, color_hex=tok.muted, name="L3_footer_left", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 10.80, 6.99, 1.91, 0.24, f"{spec.slide_no:02d} / {total_slides:02d}", size_pt=8.5, bold=True, color_hex=tok.primary, align=PP_ALIGN.RIGHT, name="L3_footer_pg", ea_font=ea_f, latin_font=mono_f)
        return 0.62, 1.08, 12.09

    # consulting_watermark (Pack 10)
    _add_punch_holes_pptx(slide, tok)
    add_line(slide, 0.92, 0.96, 12.74, 0.96, color_hex=tok.rule, width_pt=1.0)
    add_rounded_box(slide, 0.92, 0.30, 2.20, 0.24, fill_hex="#E2F0FA", border_hex="#BDD8EE", border_pt=0.75, radius=0.35, name="L2_sec_pill")
    add_box_text(slide, 0.96, 0.30, 2.12, 0.24, (spec.section_name or "NOTEBOOK")[:8], size_pt=8.5, bold=True, color_hex=tok.primary, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_pill_sec", ea_font=ea_f, latin_font=lat_f)
    add_box_text(slide, 0.92, 0.56, 10.20, 0.38, spec.title, size_pt=15.0, bold=True, color_hex=tok.ink, name="L3_title", ea_font=heading_ea, latin_font=lat_f)
    add_box_text(slide, 11.20, 0.42, 1.54, 0.36, f"#{spec.slide_no:02d} / {total_slides:02d}", size_pt=9.5, bold=True, color_hex=tok.primary, align=PP_ALIGN.RIGHT, name="L3_page_num", ea_font=ea_f, latin_font=mono_f)
    add_box_text(slide, 0.92, 7.00, 11.82, 0.24, f"{deck.meta.affiliation or 'Field Journal'}  ·  {spec.eyebrow}", size_pt=8.5, bold=True, color_hex=tok.muted, name="L3_footer_left", ea_font=ea_f, latin_font=mono_f)
    return 0.92, 1.10, 11.82


# ===========================================================================
# Cover / TOC / Divider / Closing Builders
# ===========================================================================

def build_v8_cover_slide(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette) -> bool:
    theme = is_v8_suite_deck(deck, spec)
    if theme is None:
        return False
    tok = resolve_v8_tokens(deck, spec, pal)
    _apply_slide_bg(slide, tok)
    ea_f, heading_ea, lat_f, mono_f = _v8_fonts(deck, tok)
    meta = _extract_cover_meta(deck, spec)
    art_cov = get_pack_artwork(tok.pack_key, "cover")

    if theme == "glassmorphism":
        _add_card(slide, tok, 0.62, 0.60, 7.80, 5.10, radius=0.14, name="L2_glass_hero")
        if art_cov:
            _add_pic_fit(slide, art_cov, 7.85, 0.60, 4.95, 5.10, name="L1_v8_cover_art")
        badge_txt = f"{meta['mono']}  ·  {(deck.meta.major_label or 'SYSTEM LAUNCH').upper()[:22]}"
        add_rounded_box(slide, 1.02, 1.02, 4.20, 0.34, fill_hex=tok.tint, border_hex="#C6D6EC", border_pt=0.75, radius=0.35, name="L2_cov_badge")
        add_box_text(slide, 1.10, 1.02, 4.04, 0.34, badge_txt, size_pt=9.0, bold=True, color_hex=tok.primary, anchor=MSO_ANCHOR.MIDDLE, name="L3_badge_cov", ea_font=ea_f, latin_font=mono_f)
        add_box_text(slide, 1.02, 1.56, 6.75, 1.72, meta["title"], size_pt=26.0, bold=True, color_hex=tok.ink, line_spacing=1.20, name="L3_cov_title", ea_font=heading_ea, latin_font=lat_f)
        if meta["subtitle"]:
            add_box_text(slide, 1.02, 3.42, 6.65, 0.88, meta["subtitle"], size_pt=11.0, color_hex=tok.muted, line_spacing=1.30, name="L3_cov_sub", ea_font=ea_f, latin_font=lat_f)
        meta_line = "  ·  ".join(x for x in (meta["affiliation"], meta["author"], meta["date_str"]) if x)
        add_box_text(slide, 1.02, 5.16, 6.65, 0.34, meta_line, size_pt=9.5, color_hex=tok.muted, name="L3_cov_meta", ea_font=ea_f, latin_font=lat_f)
        for ki, (kv, kl) in enumerate(meta["kpis"]):
            kx = 0.62 + ki * 4.10
            _add_card(slide, tok, kx, 5.92, 3.88, 1.08, radius=0.14, name=f"L2_glass_kpi_{ki}")
            add_box_text(slide, kx + 0.24, 6.06, 3.40, 0.44, kv, size_pt=18.0, bold=True, color_hex=tok.primary, name=f"L3_cov_kv_{ki}", ea_font=ea_f, latin_font=mono_f)
            add_box_text(slide, kx + 0.24, 6.54, 3.40, 0.30, kl, size_pt=9.5, color_hex=tok.muted, name=f"L3_meta_kl_{ki}", ea_font=ea_f, latin_font=lat_f)
        return True

    if theme == "morandi_editorial":
        _add_chrome_pptx(slide, spec, deck, tok, len(deck.slides), spine_label="封面导读")
        add_box_text(slide, 1.08, 0.26, 7.60, 1.10, (meta["mono"] or "PAPER").upper()[:10], size_pt=58.0, bold=True, color_hex=tok.watermark, name="L2_watermark_cov", ea_font=ea_f, latin_font=lat_f)
        if art_cov:
            _add_pic_fit(slide, art_cov, 7.35, 0.68, 5.50, 4.50, name="L1_v8_cover_art")
        add_box_text(slide, 1.24, 0.94, 6.10, 1.76, meta["title"], size_pt=25.0, bold=True, color_hex=tok.primary, line_spacing=1.22, name="L3_cov_title", ea_font=heading_ea, latin_font=lat_f)
        if meta["subtitle"]:
            add_box_text(slide, 1.24, 2.80, 5.85, 0.72, meta["subtitle"], size_pt=10.5, color_hex=tok.secondary, line_spacing=1.30, name="L3_cov_sub", ea_font=ea_f, latin_font=lat_f)
        add_rect(slide, 1.24, 4.64, 0.06, 0.80, fill_hex=tok.accent, border_hex=None, border_pt=0.0, name="L2_quote_bar")
        add_box_text(slide, 1.48, 4.62, 5.40, 0.88, f"{deck.meta.major_label or '深度解析'}：通过定量实证与机制图谱构建完整研究闭环。", size_pt=11.0, color_hex=tok.ink, line_spacing=1.32, name="L3_cov_quote", ea_font=heading_ea, latin_font=lat_f)
        meta_line = "  |  ".join(x for x in (meta["affiliation"], meta["author"], meta["date_str"]) if x)
        add_box_text(slide, 1.24, 6.68, 6.20, 0.32, meta_line, size_pt=9.5, color_hex=tok.muted, name="L3_cov_meta", ea_font=ea_f, latin_font=lat_f)
        _add_card(slide, tok, 8.28, 4.92, 4.52, 2.12, fill="#FFFFFF", name="L2_cov_inset")
        inset_png = next(
            (Path(a.png_path) for sl in deck.slides if sl.slide_type == SlideType.content and sl.figure_spec for a in sl.figure_spec.assets if a.png_path and Path(a.png_path).is_file()),
            None,
        )
        if inset_png:
            _add_pic_fit(slide, inset_png, 8.44, 5.02, 4.20, 1.56, name="L1_v8_cov_inset")
        add_box_text(slide, 8.44, 6.66, 4.20, 0.28, f"{meta['kpis'][0][0]} · {meta['kpis'][0][1]}", size_pt=9.0, bold=True, color_hex=tok.primary, align=PP_ALIGN.CENTER, name="L3_fig_cap_cov", ea_font=ea_f, latin_font=mono_f)
        return True

    if theme == "bento_grid":
        if art_cov:
            _add_cropped_cover_pic(slide, art_cov, 5.82, 0.42, 7.06, 6.66, name="L1_v8_cover_art")
        _add_card(slide, tok, 0.48, 0.42, 5.14, 6.66, fill=tok.card, name="L2_cov_panel")
        add_rect(slide, 0.84, 0.92, 0.72, 0.07, fill_hex=tok.primary, border_hex=None, border_pt=0.0, name="L2_cov_accent")
        add_box_text(slide, 0.84, 1.12, 4.40, 0.28, f"{meta['mono']}  ·  BOTANICAL EDITORIAL", size_pt=9.0, bold=True, color_hex=tok.accent, name="L3_badge_cov", ea_font=ea_f, latin_font=mono_f)
        add_box_text(slide, 0.84, 1.54, 4.44, 1.98, meta["title"], size_pt=23.0, bold=True, color_hex=tok.ink, line_spacing=1.22, name="L3_cov_title", ea_font=heading_ea, latin_font=lat_f)
        if meta["subtitle"]:
            add_box_text(slide, 0.84, 3.68, 4.44, 0.90, meta["subtitle"], size_pt=10.0, color_hex=tok.muted, line_spacing=1.30, name="L3_cov_sub", ea_font=ea_f, latin_font=lat_f)
        _add_swatches_pptx(slide, 0.84, 5.38, tok.swatches, gap=1.12, name_pref="cov_sw")
        meta_line = "  ·  ".join(x for x in (meta["affiliation"], meta["author"], meta["date_str"]) if x)
        add_box_text(slide, 0.84, 6.50, 4.44, 0.30, meta_line, size_pt=9.0, color_hex=tok.muted, name="L3_cov_meta", ea_font=ea_f, latin_font=lat_f)
        return True

    # consulting_watermark (Pack 10)
    _add_punch_holes_pptx(slide, tok)
    _add_card(slide, tok, 6.26, 0.86, 6.46, 4.86, fill="#FFFFFF", border="#DFD2B6", name="L2_cov_frame")
    if art_cov:
        _add_cropped_cover_pic(slide, art_cov, 6.42, 1.02, 6.14, 4.20, name="L1_v8_cover_art")
    _add_washi_tape_pptx(slide, 9.05, 0.68, 0.95, 0.34, "#C4DFEE", rot_deg=-5.0, name="L2_washi_art")
    _add_card(slide, tok, 1.02, 0.72, 4.65, 0.92, fill=tok.tint, border="#DFBC78", name="L2_sticky_cov")
    _add_washi_tape_pptx(slide, 2.86, 0.56, 0.88, 0.32, "#B8D8EE", rot_deg=3.0, name="L2_washi_sticky")
    add_box_text(slide, 1.24, 0.84, 4.20, 0.24, f"{meta['mono']} · FIELD NOTEBOOK", size_pt=8.5, bold=True, color_hex="#7A561D", name="L3_badge_cov", ea_font=ea_f, latin_font=mono_f)
    add_box_text(slide, 1.24, 1.12, 4.20, 0.42, f"{deck.meta.major_label or '手账专题'}  ·  {meta['date_str']}", size_pt=10.5, bold=True, color_hex=tok.ink, name="L3_cov_note", ea_font=ea_f, latin_font=lat_f)
    add_box_text(slide, 1.02, 1.94, 4.78, 1.62, meta["title"], size_pt=23.0, bold=True, color_hex=tok.primary, line_spacing=1.22, name="L3_cov_title", ea_font=heading_ea, latin_font=lat_f)
    if meta["subtitle"]:
        add_box_text(slide, 1.02, 3.84, 4.66, 0.84, meta["subtitle"], size_pt=10.0, color_hex=tok.muted, line_spacing=1.30, name="L3_cov_sub", ea_font=ea_f, latin_font=lat_f)
    add_box_text(slide, 6.42, 5.34, 6.14, 0.30, f"{meta['kpis'][0][0]} · {meta['kpis'][0][1]}   |   {meta['kpis'][1][0]}", size_pt=9.0, bold=True, color_hex=tok.primary, align=PP_ALIGN.CENTER, name="L3_fig_cap_cov", ea_font=ea_f, latin_font=mono_f)
    meta_line = "  ·  ".join(x for x in (meta["affiliation"], meta["author"]) if x)
    add_box_text(slide, 1.02, 6.18, 11.60, 0.36, meta_line, size_pt=9.5, bold=True, color_hex=tok.ink, name="L3_cov_meta", ea_font=ea_f, latin_font=lat_f)
    return True


def build_v8_toc_slide(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette) -> bool:
    theme = is_v8_suite_deck(deck, spec)
    if theme is None:
        return False
    tok = resolve_v8_tokens(deck, spec, pal)
    _apply_slide_bg(slide, tok)
    ea_f, heading_ea, lat_f, mono_f = _v8_fonts(deck, tok)
    entries = _toc_entries(spec, deck)

    if theme == "glassmorphism":
        _add_card(slide, tok, 0.54, 0.42, 12.25, 0.72, radius=0.14, name="L2_toc_hdr")
        _add_card(slide, tok, 0.54, 1.36, 4.10, 5.44, radius=0.18, name="L2_toc_left")
        art_w = get_pack_artwork(tok.pack_key, "wafer_core")
        if art_w:
            _add_pic_fit(slide, art_w, 0.78, 1.85, 3.62, 3.55, name="L1_v8_toc_art")
        add_box_text(slide, 0.82, 0.52, 6.20, 0.52, "CONTENTS  ·  汇报目录总览", size_pt=16.0, bold=True, color_hex=tok.ink, anchor=MSO_ANCHOR.MIDDLE, name="L3_toc_hero", ea_font=heading_ea, latin_font=lat_f)
        add_box_text(slide, 9.60, 0.52, 2.90, 0.52, f"{len(deck.slides)} PAGES  |  4 CHAPTERS", size_pt=9.0, bold=True, color_hex=tok.primary, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE, name="L3_toc_tag", ea_font=ea_f, latin_font=mono_f)
        add_box_text(slide, 0.82, 5.60, 3.54, 0.90, deck.meta.deck_title, size_pt=11.0, bold=True, color_hex=tok.ink, line_spacing=1.30, name="L3_toc_deck", ea_font=ea_f, latin_font=lat_f)
        for idx, (num, zh, en, pg) in enumerate(entries[:4]):
            cy = 1.36 + idx * 1.38
            _add_card(slide, tok, 4.88, cy, 7.91, 1.18, radius=0.14, name=f"L2_toc_row_{idx}")
            add_rounded_box(slide, 5.12, cy + 0.28, 0.66, 0.62, fill_hex=tok.tint if idx % 2 else tok.primary, border_hex=None, border_pt=0.0, radius=0.12, name=f"L2_toc_num_{idx}")
            add_box_text(slide, 5.12, cy + 0.28, 0.66, 0.62, num, size_pt=15.0, bold=True, color_hex=tok.primary if idx % 2 else "#FFFFFF", align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_toc_n_{idx}", ea_font=ea_f, latin_font=mono_f)
            add_box_text(slide, 5.96, cy + 0.22, 5.20, 0.42, zh, size_pt=14.0, bold=True, color_hex=tok.ink, name=f"L3_toc_zh_{idx}", ea_font=heading_ea, latin_font=lat_f)
            add_box_text(slide, 5.96, cy + 0.68, 5.20, 0.28, en[:44], size_pt=9.0, color_hex=tok.muted, name=f"L3_toc_sub_{idx}", ea_font=ea_f, latin_font=lat_f)
            add_box_text(slide, 11.40, cy + 0.34, 1.15, 0.48, f"P.{pg:02d}", size_pt=12.0, bold=True, color_hex=tok.primary, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_toc_page_{idx}", ea_font=ea_f, latin_font=mono_f)
        return True

    if theme == "morandi_editorial":
        _add_chrome_pptx(slide, spec, deck, tok, len(deck.slides), spine_label="目录总览")
        add_box_text(slide, 1.14, 0.18, 8.20, 0.90, "CONTENTS", size_pt=50.0, bold=True, color_hex=tok.watermark, name="L2_watermark_toc", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 1.24, 0.56, 9.60, 0.50, "汇报目录与章节脉络", size_pt=20.0, bold=True, color_hex=tok.primary, name="L3_toc_hero", ea_font=heading_ea, latin_font=lat_f)
        for idx, (num, zh, en, pg) in enumerate(entries[:4]):
            ry = 1.48 + idx * 1.32
            _add_card(slide, tok, 1.24, ry, 11.50, 1.08, radius=0.08, name=f"L2_toc_row_{idx}")
            add_rect(slide, 1.24, ry + 0.22, 0.08, 0.64, fill_hex=tok.accent if idx == 1 else tok.primary, border_hex=None, border_pt=0.0, name=f"L2_toc_bar_{idx}")
            add_box_text(slide, 1.56, ry + 0.22, 0.80, 0.64, num, size_pt=20.0, bold=True, color_hex=tok.accent if idx == 1 else tok.primary, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_toc_n_{idx}", ea_font=heading_ea, latin_font=mono_f)
            add_box_text(slide, 2.52, ry + 0.20, 6.20, 0.40, zh, size_pt=14.5, bold=True, color_hex=tok.ink, name=f"L3_toc_zh_{idx}", ea_font=heading_ea, latin_font=lat_f)
            add_box_text(slide, 2.52, ry + 0.64, 6.20, 0.28, en[:48], size_pt=9.0, color_hex=tok.muted, name=f"L3_toc_sub_{idx}", ea_font=ea_f, latin_font=lat_f)
            add_box_text(slide, 11.42, ry + 0.30, 1.05, 0.48, f"P.{pg:02d}", size_pt=12.0, bold=True, color_hex=tok.primary, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_toc_page_{idx}", ea_font=heading_ea, latin_font=mono_f)
        return True

    if theme == "bento_grid":
        add_line(slide, 0.84, 1.36, 12.49, 1.36, color_hex="#D5CCB4", width_pt=1.0)
        add_box_text(slide, 0.84, 0.42, 4.20, 0.32, "EXHIBITION INDEX", size_pt=10.5, bold=True, color_hex=tok.accent, name="L3_badge_toc", ea_font=ea_f, latin_font=mono_f)
        add_box_text(slide, 0.84, 0.72, 7.60, 0.54, "画册总览与四大章节", size_pt=21.0, bold=True, color_hex=tok.ink, name="L3_toc_hero", ea_font=heading_ea, latin_font=lat_f)
        add_box_text(slide, 9.60, 0.78, 2.88, 0.42, f"{len(deck.slides)} PAGES  ·  2026 EDITION", size_pt=9.5, bold=True, color_hex=tok.primary, align=PP_ALIGN.RIGHT, name="L3_toc_tag", ea_font=ea_f, latin_font=mono_f)
        for idx, (num, zh, en, pg) in enumerate(entries[:4]):
            ry = 1.66 + idx * 1.28
            _add_card(slide, tok, 0.84, ry, 11.65, 1.06, radius=0.08, name=f"L2_toc_row_{idx}")
            add_box_text(slide, 1.12, ry + 0.22, 0.86, 0.62, num, size_pt=20.0, bold=True, color_hex=tok.primary if idx % 2 == 0 else tok.accent, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_toc_n_{idx}", ea_font=heading_ea, latin_font=mono_f)
            add_box_text(slide, 2.18, ry + 0.20, 6.20, 0.40, zh, size_pt=14.0, bold=True, color_hex=tok.ink, name=f"L3_toc_zh_{idx}", ea_font=heading_ea, latin_font=lat_f)
            add_box_text(slide, 2.18, ry + 0.62, 6.20, 0.28, en[:48], size_pt=9.0, color_hex=tok.muted, name=f"L3_toc_sub_{idx}", ea_font=ea_f, latin_font=lat_f)
            add_box_text(slide, 11.00, ry + 0.30, 1.20, 0.44, f"P.{pg:02d}", size_pt=12.0, bold=True, color_hex=tok.ink, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_toc_page_{idx}", ea_font=heading_ea, latin_font=mono_f)
        return True

    # consulting_watermark (Pack 10)
    _add_punch_holes_pptx(slide, tok)
    add_box_text(slide, 1.02, 0.42, 6.80, 0.46, "手账目录  ·  NOTEBOOK CONTENTS", size_pt=17.0, bold=True, color_hex=tok.primary, name="L3_toc_hero", ea_font=heading_ea, latin_font=lat_f)
    add_box_text(slide, 9.60, 0.46, 3.00, 0.36, deck.meta.affiliation or "Field Journal", size_pt=9.5, bold=True, color_hex=tok.muted, align=PP_ALIGN.RIGHT, name="L3_toc_tag", ea_font=ea_f, latin_font=mono_f)
    slot_seq = ("cover", "window", "lighthouse", "sketchbook")
    for idx, (num, zh, en, pg) in enumerate(entries[:4]):
        ry = 1.18 + idx * 1.46
        _add_card(slide, tok, 1.02, ry, 11.72, 1.24, radius=0.08, name=f"L2_toc_row_{idx}")
        img_on_left = idx % 2 == 0
        art_p = get_pack_artwork(tok.pack_key, slot_seq[idx % 4])
        if art_p:
            ix = 1.14 if img_on_left else 8.76
            _add_cropped_cover_pic(slide, art_p, ix, ry + 0.10, 3.84, 1.04, name=f"L1_v8_toc_art_{idx}")
            _add_washi_tape_pptx(slide, ix + 1.45, ry - 0.04, 0.85, 0.24, tok.tint, rot_deg=-3.0 if img_on_left else 3.0, name=f"L2_toc_washi_{idx}")
        tx = 5.22 if img_on_left else 1.28
        add_box_text(slide, tx, ry + 0.20, 0.72, 0.42, num, size_pt=16.5, bold=True, color_hex=tok.accent if idx % 2 else tok.primary, name=f"L3_toc_n_{idx}", ea_font=ea_f, latin_font=mono_f)
        add_box_text(slide, tx + 0.78, ry + 0.18, 5.40, 0.40, zh, size_pt=14.0, bold=True, color_hex=tok.ink, name=f"L3_toc_zh_{idx}", ea_font=heading_ea, latin_font=lat_f)
        add_box_text(slide, tx + 0.78, ry + 0.64, 5.40, 0.30, en[:44], size_pt=9.0, color_hex=tok.muted, name=f"L3_toc_sub_{idx}", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, tx + 6.22, ry + 0.36, 0.96, 0.46, f"P.{pg:02d}", size_pt=11.0, bold=True, color_hex=tok.primary, align=PP_ALIGN.RIGHT, name=f"L3_toc_page_{idx}", ea_font=ea_f, latin_font=mono_f)
    return True


def build_v8_divider_slide(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette) -> bool:
    theme = is_v8_suite_deck(deck, spec)
    if theme is None:
        return False
    tok = resolve_v8_tokens(deck, spec, pal)
    _apply_slide_bg(slide, tok)
    ea_f, heading_ea, lat_f, mono_f = _v8_fonts(deck, tok)
    part_no = (spec.eyebrow or "PART 01").replace("PART", "").strip() or "01"
    part_idx = max(0, (int(part_no) - 1) if part_no.isdigit() else 0)

    if theme == "glassmorphism":
        _add_card(slide, tok, 0.84, 1.06, 11.65, 5.38, radius=0.18, name="L2_div_glass")
        slot = ("cover", "prism_mesh", "wafer_core", "prism_mesh")[part_idx % 4]
        art_p = get_pack_artwork(tok.pack_key, slot)
        if art_p:
            _add_pic_fit(slide, art_p, 8.15, 1.38, 3.96, 4.74, name="L1_v8_div_art")
        add_box_text(slide, 1.42, 1.56, 3.20, 0.60, f"PART {part_no}", size_pt=15.0, bold=True, color_hex=tok.primary, name="L3_div_no", ea_font=ea_f, latin_font=mono_f)
        add_box_text(slide, 1.42, 2.38, 6.45, 1.56, spec.title, size_pt=28.0, bold=True, color_hex=tok.ink, line_spacing=1.20, name="L3_div_title", ea_font=heading_ea, latin_font=lat_f)
        if spec.takeaway:
            add_box_text(slide, 1.42, 4.18, 6.20, 0.72, spec.takeaway, size_pt=11.5, color_hex=tok.muted, name="L3_div_sub", ea_font=ea_f, latin_font=lat_f)
        return True

    if theme == "morandi_editorial":
        _add_chrome_pptx(slide, spec, deck, tok, len(deck.slides), spine_label=f"第{part_no}章")
        slot = ("cover", "cell_pathway", "synapse_hub", "cover")[part_idx % 4]
        art_p = get_pack_artwork(tok.pack_key, slot)
        if art_p:
            _add_pic_fit(slide, art_p, 7.60, 1.18, 5.05, 5.10, name="L1_v8_div_art")
        add_box_text(slide, 1.24, 1.00, 6.20, 1.30, part_no, size_pt=68.0, bold=True, color_hex=tok.watermark, name="L2_watermark_div", ea_font=heading_ea, latin_font=mono_f)
        add_box_text(slide, 1.36, 1.98, 5.90, 0.36, f"SECTION {part_no}  ·  CHAPTER TRANSITION", size_pt=10.5, bold=True, color_hex=tok.accent, name="L3_badge_div", ea_font=ea_f, latin_font=mono_f)
        add_box_text(slide, 1.36, 2.52, 6.00, 1.65, spec.title, size_pt=26.0, bold=True, color_hex=tok.primary, line_spacing=1.22, name="L3_div_title", ea_font=heading_ea, latin_font=lat_f)
        if spec.takeaway:
            add_rect(slide, 1.36, 4.65, 0.08, 0.80, fill_hex=tok.accent, border_hex=None, border_pt=0.0, name="L2_div_bar")
            add_box_text(slide, 1.64, 4.65, 5.65, 0.85, spec.takeaway, size_pt=11.5, color_hex=tok.ink, name="L3_div_sub", ea_font=heading_ea, latin_font=lat_f)
        return True

    if theme == "bento_grid":
        slot = ("cover", "still_life", "apotheca", "still_life")[part_idx % 4]
        art_p = get_pack_artwork(tok.pack_key, slot)
        if art_p:
            _add_cropped_cover_pic(slide, art_p, 6.90, 0.72, 5.68, 6.06, name="L1_v8_div_art")
        _add_card(slide, tok, 0.68, 0.72, 5.92, 6.06, radius=0.12, name="L2_div_panel")
        add_box_text(slide, 1.08, 1.32, 3.00, 0.42, f"PART {part_no}", size_pt=13.0, bold=True, color_hex=tok.accent, name="L3_div_no", ea_font=heading_ea, latin_font=mono_f)
        add_box_text(slide, 1.08, 1.98, 5.10, 1.95, spec.title, size_pt=25.0, bold=True, color_hex=tok.ink, line_spacing=1.22, name="L3_div_title", ea_font=heading_ea, latin_font=lat_f)
        if spec.takeaway:
            add_box_text(slide, 1.08, 4.18, 5.10, 0.72, spec.takeaway, size_pt=10.5, color_hex=tok.muted, name="L3_div_sub", ea_font=ea_f, latin_font=lat_f)
        _add_swatches_pptx(slide, 1.08, 5.38, tok.swatches, gap=1.24, name_pref="div_sw")
        return True

    _add_punch_holes_pptx(slide, tok)
    _add_card(slide, tok, 6.80, 1.04, 5.84, 5.36, fill="#FFFFFF", radius=0.10, name="L2_div_frame")
    slot = ("cover", "window", "lighthouse", "sketchbook")[part_idx % 4]
    art_p = get_pack_artwork(tok.pack_key, slot)
    if art_p:
        _add_cropped_cover_pic(slide, art_p, 6.96, 1.20, 5.52, 4.70, name="L1_v8_div_art")
    _add_washi_tape_pptx(slide, 9.24, 0.88, 1.02, 0.34, tok.tint, rot_deg=-4.0, name="L2_washi_div")
    _add_card(slide, tok, 1.12, 1.44, 5.18, 4.46, radius=0.10, name="L2_div_card")
    add_box_text(slide, 1.48, 1.84, 3.20, 0.32, f"CHAPTER {part_no}", size_pt=10.5, bold=True, color_hex=tok.primary, name="L3_div_no", ea_font=ea_f, latin_font=mono_f)
    add_box_text(slide, 1.48, 2.42, 4.46, 1.72, spec.title, size_pt=24.0, bold=True, color_hex=tok.primary, line_spacing=1.22, name="L3_div_title", ea_font=heading_ea, latin_font=lat_f)
    if spec.takeaway:
        add_box_text(slide, 1.48, 4.38, 4.46, 0.84, spec.takeaway, size_pt=10.5, color_hex=tok.muted, name="L3_div_sub", ea_font=ea_f, latin_font=lat_f)
    return True


def build_v8_closing_slide(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette) -> bool:
    theme = is_v8_suite_deck(deck, spec)
    if theme is None:
        return False
    tok = resolve_v8_tokens(deck, spec, pal)
    _apply_slide_bg(slide, tok)
    ea_f, heading_ea, lat_f, mono_f = _v8_fonts(deck, tok)
    cls_title = (spec.title or "感谢聆听 · 敬请批评指正").strip()
    cls_sub = (spec.takeaway or f"{deck.meta.author}  ·  {deck.meta.affiliation}").strip(" ·")

    if theme == "glassmorphism":
        _add_card(slide, tok, 1.10, 1.18, 11.13, 5.14, radius=0.18, name="L2_cls_glass")
        art_w = get_pack_artwork(tok.pack_key, "wafer_core")
        if art_w:
            _add_pic_fit(slide, art_w, 9.05, 2.05, 2.80, 2.80, name="L1_v8_cls_art")
        add_box_text(slide, 1.62, 1.88, 7.20, 0.40, "THANK YOU  ·  Q & A", size_pt=12.0, bold=True, color_hex=tok.primary, name="L3_cls_kicker", ea_font=ea_f, latin_font=mono_f)
        add_box_text(slide, 1.62, 2.52, 7.20, 1.56, cls_title, size_pt=26.0, bold=True, color_hex=tok.ink, line_spacing=1.20, name="L3_cls_title", ea_font=heading_ea, latin_font=lat_f)
        add_box_text(slide, 1.62, 4.32, 7.20, 0.72, cls_sub, size_pt=11.0, color_hex=tok.muted, name="L3_cls_affil", ea_font=ea_f, latin_font=lat_f)
        return True

    if theme == "morandi_editorial":
        _add_chrome_pptx(slide, spec, deck, tok, len(deck.slides), spine_label="致谢展望")
        art_p = get_pack_artwork(tok.pack_key, "synapse_hub")
        if art_p:
            _add_pic_fit(slide, art_p, 8.20, 1.60, 4.40, 3.80, name="L1_v8_cls_art")
        add_box_text(slide, 1.32, 1.40, 7.00, 1.00, "CLOSING", size_pt=52.0, bold=True, color_hex=tok.watermark, name="L2_watermark_cls", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 1.40, 2.38, 6.60, 1.52, cls_title, size_pt=25.0, bold=True, color_hex=tok.primary, line_spacing=1.22, name="L3_cls_title", ea_font=heading_ea, latin_font=lat_f)
        add_box_text(slide, 1.40, 4.18, 6.40, 0.80, cls_sub, size_pt=11.0, color_hex=tok.muted, name="L3_cls_affil", ea_font=ea_f, latin_font=lat_f)
        return True

    if theme == "bento_grid":
        art_p = get_pack_artwork(tok.pack_key, "apotheca")
        if art_p:
            _add_cropped_cover_pic(slide, art_p, 7.12, 0.96, 5.44, 5.58, name="L1_v8_cls_art")
        _add_card(slide, tok, 0.78, 0.96, 6.08, 5.58, radius=0.12, name="L2_cls_panel")
        add_box_text(slide, 1.18, 1.68, 5.20, 0.36, "THANK YOU · FINALE", size_pt=10.5, bold=True, color_hex=tok.accent, name="L3_cls_kicker", ea_font=ea_f, latin_font=mono_f)
        add_box_text(slide, 1.18, 2.28, 5.20, 1.62, cls_title, size_pt=25.0, bold=True, color_hex=tok.ink, line_spacing=1.22, name="L3_cls_title", ea_font=heading_ea, latin_font=lat_f)
        add_box_text(slide, 1.18, 4.14, 5.20, 0.74, cls_sub, size_pt=10.5, color_hex=tok.muted, name="L3_cls_affil", ea_font=ea_f, latin_font=lat_f)
        _add_swatches_pptx(slide, 1.18, 5.12, tok.swatches, gap=1.24, name_pref="cls_sw")
        return True

    _add_punch_holes_pptx(slide, tok)
    _add_card(slide, tok, 1.14, 1.12, 11.46, 5.26, radius=0.12, name="L2_cls_card")
    art_p = get_pack_artwork(tok.pack_key, "sketchbook")
    if art_p:
        _add_cropped_cover_pic(slide, art_p, 7.12, 1.38, 5.18, 4.74, name="L1_v8_cls_art")
    _add_washi_tape_pptx(slide, 9.28, 1.14, 0.96, 0.32, tok.tint, rot_deg=-4.0, name="L2_washi_cls")
    add_box_text(slide, 1.54, 1.98, 5.28, 0.36, "THANK YOU · SEE YOU NEXT TIDE", size_pt=10.0, bold=True, color_hex=tok.accent, name="L3_cls_kicker", ea_font=ea_f, latin_font=mono_f)
    add_box_text(slide, 1.54, 2.58, 5.28, 1.56, cls_title, size_pt=24.0, bold=True, color_hex=tok.primary, line_spacing=1.22, name="L3_cls_title", ea_font=heading_ea, latin_font=lat_f)
    add_box_text(slide, 1.54, 4.44, 5.28, 0.80, cls_sub, size_pt=10.5, color_hex=tok.muted, name="L3_cls_affil", ea_font=ea_f, latin_font=lat_f)
    return True


# ===========================================================================
# Content Slide Native Builders (Matching All 6 Archetypes 1:1)
# ===========================================================================

def _add_native_table_block(slide, td, x: float, y: float, w: float, h: float, tok: V8PaletteTokens, ea_f: str, heading_ea: str, mono_f: str) -> None:
    if not td or not td.headers or not td.rows:
        return
    rows_c = min(7, len(td.rows) + 1)
    cols_c = len(td.headers)
    t_shp = slide.shapes.add_table(rows_c, cols_c, Inches(x), Inches(y), Inches(w), Inches(min(h, 0.42 * rows_c)))
    t_shp.name = "L1_v8_table"
    apply_three_line_table_borders(t_shp.table, line_hex=tok.primary)
    best = detect_best_cell_indices(td.headers, td.rows[: rows_c - 1], getattr(td, "best_mode", "max")) if getattr(td, "highlight_best", False) else set()
    for ci, hdr in enumerate(td.headers):
        cell = t_shp.table.cell(0, ci)
        cell.fill.solid()
        cell.fill.fore_color.rgb = _rgb(tok.card_soft)
        populate_paragraph(cell.text_frame.paragraphs[0], str(hdr), size_pt=9.8, bold=True, color_hex=tok.primary, align=PP_ALIGN.LEFT if ci == 0 else PP_ALIGN.RIGHT, ea_font=heading_ea, latin_font=mono_f)
    for ri, row in enumerate(td.rows[: rows_c - 1]):
        for ci in range(cols_c):
            val = str(row[ci] if ci < len(row) else "")
            cell = t_shp.table.cell(ri + 1, ci)
            if ri % 2 == 1:
                cell.fill.solid()
                cell.fill.fore_color.rgb = _rgb(tok.card_soft if tok.theme in ("bento_grid", "consulting_watermark") else "#F9FBFD")
            else:
                cell.fill.background()
            is_b = (ri, ci) in best or ci == cols_c - 1
            populate_paragraph(cell.text_frame.paragraphs[0], val, size_pt=9.5, bold=(ci == 0 or is_b), color_hex=tok.accent if is_b else tok.ink, align=PP_ALIGN.LEFT if ci == 0 else PP_ALIGN.RIGHT, ea_font=ea_f, latin_font=mono_f)


def build_v8_content_slide(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, total_slides: int, figure_renderer: Optional[Callable] = None) -> bool:
    theme = is_v8_suite_deck(deck, spec)
    if theme is None:
        return False
    tok = resolve_v8_tokens(deck, spec, pal)
    _apply_slide_bg(slide, tok)
    ea_f, heading_ea, lat_f, mono_f = _v8_fonts(deck, tok)
    rx0, ry0, rw = _add_chrome_pptx(slide, spec, deck, tok, total_slides)

    dd = _safe_dd(spec)
    assets = _fig_asset_paths(spec)
    insights = list(spec.insights or [])
    kpis = list(spec.kpis or [])
    arch = _pick_archetype(spec.layout_id)
    art_slot = str(dd.get("artwork_slot") or "").strip()
    art_p = get_pack_artwork(tok.pack_key, art_slot) if art_slot else None

    banner_h = 0.56
    _add_card(slide, tok, rx0, ry0, rw, banner_h, fill=tok.card_soft if theme in ("bento_grid", "consulting_watermark") else tok.card, border=tok.accent if theme == "morandi_editorial" else tok.rule, radius=0.06, name="L2_takeaway_card")
    if theme == "morandi_editorial":
        add_rect(slide, rx0, ry0 + 0.12, 0.06, banner_h - 0.24, fill_hex=tok.accent, border_hex=None, border_pt=0.0, name="L2_takeaway_bar")
    if spec.takeaway:
        add_box_text(slide, rx0 + 0.20, ry0 + 0.06, rw - 0.40, banner_h - 0.12, spec.takeaway, size_pt=10.5, bold=True, color_hex=tok.ink, anchor=MSO_ANCHOR.MIDDLE, name="L3_takeaway", ea_font=ea_f, latin_font=lat_f)

    by0 = ry0 + banner_h + 0.16
    bh = 6.82 - by0

    if arch == "table_matrix":
        has_fig = bool(assets)
        tbl_w = rw * 0.56 if has_fig else rw
        _add_card(slide, tok, rx0, by0, tbl_w, bh * 0.72, radius=0.08, name="L2_tbl_card")
        if spec.table_data and spec.table_data.headers and spec.table_data.rows:
            _add_native_table_block(slide, spec.table_data, rx0 + 0.20, by0 + 0.16, tbl_w - 0.40, bh * 0.64, tok, ea_f, heading_ea, mono_f)
        elif dd.get("levers"):
            from ..schemas.deck_spec import TableData as _TD
            td_tmp = _TD(headers=["监测 / 杠杆项", "特征说明", "核心指标"], rows=[[lv[0], lv[1], f"{lv[2]} | {lv[3]}"] for lv in dd["levers"][:5]])
            _add_native_table_block(slide, td_tmp, rx0 + 0.20, by0 + 0.16, tbl_w - 0.40, bh * 0.64, tok, ea_f, heading_ea, mono_f)
        bot_y = by0 + bh * 0.75
        bot_h = bh * 0.25
        n_ins = max(1, min(3, len(insights)))
        cw = (tbl_w - 0.18 * (n_ins - 1)) / n_ins
        for i in range(min(3, len(insights))):
            ix = rx0 + i * (cw + 0.18)
            ins = insights[i]
            _add_card(slide, tok, ix, bot_y, cw, bot_h, fill=tok.card_soft if i == 0 else tok.card, radius=0.06, name=f"L2_tbl_ins_{i}")
            add_box_text(slide, ix + 0.12, bot_y + 0.08, cw - 0.24, 0.26, ins.heading[:16], size_pt=10.0, bold=True, color_hex=tok.primary, name=f"L3_tbl_ih_{i}", ea_font=heading_ea, latin_font=lat_f)
            add_box_text(slide, ix + 0.12, bot_y + 0.36, cw - 0.24, max(0.32, bot_h - 0.44), _clean_text(ins.body)[:56], size_pt=9.2, color_hex=tok.muted, name=f"L3_tbl_ib_{i}", ea_font=ea_f, latin_font=lat_f)
        if has_fig:
            fx = rx0 + tbl_w + 0.20
            fw = rw - tbl_w - 0.20
            _add_card(slide, tok, fx, by0, fw, bh, radius=0.08, name="L2_fig_frame")
            _add_pic_fit(slide, Path(assets[0][0]), fx + 0.10, by0 + 0.10, fw - 0.20, bh - 0.46, name="L1_v8_fig_0")
            cap = assets[0][1] or (spec.figure_spec.caption if spec.figure_spec else "")
            if cap:
                add_box_text(slide, fx + 0.12, by0 + bh - 0.32, fw - 0.24, 0.26, cap[:56], size_pt=8.5, bold=True, color_hex=tok.primary, name="L3_fig_cap_0", ea_font=ea_f, latin_font=mono_f)

    elif arch == "compare_vs":
        has_fig = bool(assets)
        main_w = rw * 0.56 if has_fig else rw
        col_w = (main_w - 0.22) * 0.5
        rows_dd = list(dd.get("rows") or [])
        pairs_dd = list(dd.get("pairs") or [])
        left_hdr = str(dd.get("left_head") or ("潜在风险与环境约束" if pairs_dd and not insights else "现状约束 / 痛点基准"))
        right_hdr = str(dd.get("right_head") or ("分级应对与守护预案" if pairs_dd and not insights else "突破路径 / 优胜方案"))

        if not insights and rows_dd:
            max_v = max([max(float(r[1]), float(r[2])) for r in rows_dd if len(r) >= 3] or [1.0])
            for ci, (hdr_txt, val_idx, bar_c, bg_c) in enumerate([
                (left_hdr, 1, tok.muted, tok.card),
                (right_hdr, 2, tok.primary, tok.card_soft),
            ]):
                cx = rx0 + ci * (col_w + 0.22)
                _add_card(slide, tok, cx, by0, col_w, bh, fill=bg_c, radius=0.08, name=f"L2_vs_col_{ci}")
                add_rect(slide, cx, by0, col_w, 0.40, fill_hex=tok.primary if ci == 1 else tok.secondary, border_hex=None, border_pt=0.0, name=f"L2_vs_hdr_{ci}")
                add_box_text(slide, cx + 0.14, by0, col_w - 0.28, 0.40, hdr_txt, size_pt=10.5, bold=True, color_hex="#FFFFFF", anchor=MSO_ANCHOR.MIDDLE, name=f"L3_vs_h_{ci}", ea_font=heading_ea, latin_font=lat_f)
                n_r = max(1, min(6, len(rows_dd)))
                row_h = (bh - 0.64) / n_r
                for ri, rw_item in enumerate(rows_dd[:6]):
                    lbl = str(rw_item[0])
                    val = float(rw_item[val_idx]) if len(rw_item) > val_idx else 0.0
                    ry = by0 + 0.56 + ri * row_h
                    add_box_text(slide, cx + 0.18, ry, col_w * 0.45, 0.26, lbl, size_pt=9.2, bold=True, color_hex=tok.ink, name=f"L3_vs_rl_{ci}_{ri}", ea_font=ea_f, latin_font=lat_f)
                    add_box_text(slide, cx + col_w * 0.55, ry, col_w * 0.35, 0.26, f"{val:.1f} 样方", size_pt=9.2, bold=True, color_hex=bar_c, align=PP_ALIGN.RIGHT, name=f"L3_vs_rv_{ci}_{ri}", ea_font=ea_f, latin_font=mono_f)
                    track_w = col_w - 0.36
                    add_rounded_box(slide, cx + 0.18, ry + 0.30, track_w, 0.14, fill_hex="#E2E8F0", border_hex=None, radius=0.07, name=f"L2_vs_tk_{ci}_{ri}")
                    add_rounded_box(slide, cx + 0.18, ry + 0.30, max(0.18, track_w * min(1.0, val / max(1e-6, max_v))), 0.14, fill_hex=bar_c, border_hex=None, radius=0.07, name=f"L2_vs_br_{ci}_{ri}")
        else:
            if not insights and pairs_dd:
                groups = (
                    [(str(p[0]), str(p[1])) for p in pairs_dd[:4] if len(p) >= 2],
                    [(f"{p[2]} · {p[0]}", str(p[3])) for p in pairs_dd[:4] if len(p) >= 4],
                )
            elif len(insights) >= 4:
                groups = (
                    [(ins.heading, _clean_text(ins.body)) for ins in insights[: len(insights) // 2]],
                    [(ins.heading, _clean_text(ins.body)) for ins in insights[len(insights) // 2 :]],
                )
            else:
                groups = (
                    [(ins.heading, _clean_text(ins.body)) for ins in insights[:2]],
                    [(ins.heading, _clean_text(ins.body)) for ins in (insights[2:4] or insights[:1])],
                )
            for ci, (hdr_txt, pts, bg_c) in enumerate([(left_hdr, groups[0], tok.card), (right_hdr, groups[1], tok.card_soft)]):
                cx = rx0 + ci * (col_w + 0.22)
                _add_card(slide, tok, cx, by0, col_w, bh, fill=bg_c, radius=0.08, name=f"L2_vs_col_{ci}")
                add_rect(slide, cx, by0, col_w, 0.40, fill_hex=tok.primary if ci == 1 else tok.muted, border_hex=None, border_pt=0.0, name=f"L2_vs_hdr_{ci}")
                add_box_text(slide, cx + 0.14, by0, col_w - 0.28, 0.40, hdr_txt, size_pt=10.5, bold=True, color_hex="#FFFFFF", anchor=MSO_ANCHOR.MIDDLE, name=f"L3_vs_h_{ci}", ea_font=heading_ea, latin_font=lat_f)
                row_h = (bh - 0.60) / max(1, len(pts))
                for ri, (ih, ib) in enumerate(pts):
                    ry = by0 + 0.54 + ri * row_h
                    add_box_text(slide, cx + 0.18, ry, col_w - 0.36, 0.28, f"0{ri + 1} · {ih[:16]}", size_pt=10.0, bold=True, color_hex=tok.primary if ci == 1 else tok.secondary, name=f"L3_vs_ih_{ci}_{ri}", ea_font=heading_ea, latin_font=mono_f)
                    add_box_text(slide, cx + 0.18, ry + 0.30, col_w - 0.36, max(0.34, row_h - 0.38), ib[:68], size_pt=9.2, color_hex=tok.ink, name=f"L3_vs_ib_{ci}_{ri}", ea_font=ea_f, latin_font=lat_f)
        if has_fig:
            fx = rx0 + main_w + 0.22
            fw = rw - main_w - 0.22
            _add_card(slide, tok, fx, by0, fw, bh, radius=0.08, name="L2_fig_frame")
            _add_pic_fit(slide, Path(assets[0][0]), fx + 0.10, by0 + 0.10, fw - 0.20, bh - 0.46, name="L1_v8_fig_0")
            cap = assets[0][1] or (spec.figure_spec.caption if spec.figure_spec else "")
            if cap:
                add_box_text(slide, fx + 0.12, by0 + bh - 0.32, fw - 0.24, 0.26, cap[:56], size_pt=8.5, bold=True, color_hex=tok.primary, name="L3_fig_cap_0", ea_font=ea_f, latin_font=mono_f)

    elif arch == "pipeline_ladder":
        steps = list(dd.get("steps") or dd.get("stages") or dd.get("tiers") or dd.get("bands") or [(ins.heading, _clean_text(ins.body)) for ins in insights])[:5]
        badges_dd = list(dd.get("badges") or [])
        has_fig = bool(assets) or bool(art_p)
        has_bot_badges = (not has_fig) and bool(badges_dd)
        top_h = bh * 0.44 if has_fig else (bh * 0.68 if has_bot_badges else bh * 0.94)
        n_st = max(1, len(steps))
        sw_card = (rw - 0.18 * (n_st - 1)) / n_st
        for si, st in enumerate(steps):
            sx = rx0 + si * (sw_card + 0.18)
            sh_t = str(st[0]) if isinstance(st, (list, tuple)) else str(st)
            sb_t = str(st[1]) if isinstance(st, (list, tuple)) and len(st) > 1 else ""
            is_last = si == n_st - 1
            is_dark = (theme == "bento_grid" and is_last)
            _add_card(slide, tok, sx, by0, sw_card, top_h, fill=tok.dark_anchor if is_dark else tok.card, border=tok.accent if is_last else tok.rule, radius=0.08, name=f"L2_pipe_c_{si}")
            h_col = "#FFFFFF" if is_dark else (tok.accent if is_last else tok.primary)
            b_col = "#E7F0EA" if is_dark else tok.ink
            add_box_text(slide, sx + 0.12, by0 + 0.10, sw_card - 0.24, 0.24, f"STEP 0{si + 1}", size_pt=8.5, bold=True, color_hex=h_col, name=f"L3_pill_s_{si}", ea_font=ea_f, latin_font=mono_f)
            add_box_text(slide, sx + 0.12, by0 + 0.34, sw_card - 0.24, 0.34, sh_t[:14], size_pt=10.5, bold=True, color_hex=h_col, name=f"L3_pipe_h_{si}", ea_font=heading_ea, latin_font=lat_f)
            add_box_text(slide, sx + 0.12, by0 + 0.72, sw_card - 0.24, max(0.38, top_h - 0.80), _clean_text(sb_t)[:76], size_pt=9.2, color_hex=b_col, name=f"L3_pipe_b_{si}", ea_font=ea_f, latin_font=lat_f)
        bot_y = by0 + top_h + 0.16
        bot_h = bh - top_h - 0.16
        if assets and bot_h > 1.2:
            if len(assets) >= 2:
                half_w = (rw - 0.20) * 0.5
                for ai in range(2):
                    ax = rx0 + ai * (half_w + 0.20)
                    _add_card(slide, tok, ax, bot_y, half_w, bot_h, radius=0.08, name=f"L2_fig_frame_{ai}")
                    _add_pic_fit(slide, Path(assets[ai][0]), ax + 0.10, bot_y + 0.10, half_w - 0.20, bot_h - 0.44, name=f"L1_v8_fig_{ai}")
                    if assets[ai][1]:
                        add_box_text(slide, ax + 0.12, bot_y + bot_h - 0.30, half_w - 0.24, 0.24, assets[ai][1][:48], size_pt=8.5, bold=True, color_hex=tok.primary, name=f"L3_fig_cap_{ai}", ea_font=ea_f, latin_font=mono_f)
            else:
                fw = rw * 0.62
                _add_card(slide, tok, rx0, bot_y, fw, bot_h, radius=0.08, name="L2_fig_frame_0")
                _add_pic_fit(slide, Path(assets[0][0]), rx0 + 0.10, bot_y + 0.10, fw - 0.20, bot_h - 0.44, name="L1_v8_fig_0")
                cap = assets[0][1] or (spec.figure_spec.caption if spec.figure_spec else "")
                if cap:
                    add_box_text(slide, rx0 + 0.12, bot_y + bot_h - 0.30, fw - 0.24, 0.24, cap[:54], size_pt=8.5, bold=True, color_hex=tok.primary, name="L3_fig_cap_0", ea_font=ea_f, latin_font=mono_f)
                _add_card(slide, tok, rx0 + fw + 0.20, bot_y, rw - fw - 0.20, bot_h, fill=tok.card_soft, radius=0.08, name="L2_pipe_kpi_panel")
                for ki, kp in enumerate(kpis[:2]):
                    kv = kp.value if hasattr(kp, "value") else kp[0]
                    kl = kp.label if hasattr(kp, "label") else kp[1]
                    add_box_text(slide, rx0 + fw + 0.36, bot_y + 0.22 + ki * 1.00, rw - fw - 0.52, 0.44, kv, size_pt=17.0, bold=True, color_hex=tok.primary, name=f"L3_pkv_{ki}", ea_font=ea_f, latin_font=mono_f)
                    add_box_text(slide, rx0 + fw + 0.36, bot_y + 0.68 + ki * 1.00, rw - fw - 0.52, 0.28, kl, size_pt=9.2, color_hex=tok.muted, name=f"L3_pkl_{ki}", ea_font=ea_f, latin_font=lat_f)
        elif art_p and bot_h > 1.2:
            _add_card(slide, tok, rx0, bot_y, rw, bot_h, radius=0.08, name="L2_pipe_art")
            _add_cropped_cover_pic(slide, art_p, rx0 + 0.14, bot_y + 0.12, rw * 0.44, bot_h - 0.24, name="L1_v8_art_pipe")
            sticky = str(dd.get("sticky_note") or spec.takeaway or "")
            add_box_text(slide, rx0 + rw * 0.48, bot_y + 0.24, rw * 0.48, bot_h - 0.48, sticky, size_pt=11.0, bold=True, color_hex=tok.ink, name="L3_pipe_note", ea_font=ea_f, latin_font=lat_f)
        elif badges_dd and bot_h > 0.7:
            bw_b = (rw - 0.18 * (len(badges_dd[:4]) - 1)) / max(1, len(badges_dd[:4]))
            for bi, b_txt in enumerate(badges_dd[:4]):
                bx = rx0 + bi * (bw_b + 0.18)
                _add_card(slide, tok, bx, bot_y, bw_b, bot_h, fill=tok.card_soft if bi % 2 == 0 else tok.tint, radius=0.06, name=f"L2_pipe_bdg_{bi}")
                add_rect(slide, bx, bot_y + 0.12, 0.06, bot_h - 0.24, fill_hex=tok.primary if bi % 2 == 0 else tok.accent, border_hex=None, border_pt=0.0, name=f"L2_pipe_bar_{bi}")
                add_box_text(slide, bx + 0.16, bot_y + 0.10, bw_b - 0.26, 0.24, f"CORE PILLAR 0{bi + 1}", size_pt=8.5, bold=True, color_hex=tok.accent, name=f"L3_pill_bp_{bi}", ea_font=ea_f, latin_font=mono_f)
                add_box_text(slide, bx + 0.16, bot_y + 0.36, bw_b - 0.26, max(0.32, bot_h - 0.46), str(b_txt), size_pt=11.0, bold=True, color_hex=tok.primary, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_badge_bt_{bi}", ea_font=heading_ea, latin_font=lat_f)

    elif arch == "hero_mosaic":
        left_w = rw * 0.56
        right_w = rw - left_w - 0.22
        rx_col = rx0 + left_w + 0.22
        cw = (left_w - 0.18) * 0.5
        ch = (bh - 0.96) * 0.5 if len(insights) > 2 else (bh - 0.80)
        for idx, ins in enumerate(insights[:4]):
            ci, ri = idx % 2, idx // 2
            cx = rx0 + ci * (cw + 0.18)
            cy = by0 + ri * (ch + 0.16)
            is_dark = (theme == "bento_grid" and idx == 0)
            _add_card(slide, tok, cx, cy, cw, ch, fill=tok.dark_anchor if is_dark else tok.card, radius=0.08, name=f"L2_mos_{idx}")
            add_box_text(slide, cx + 0.14, cy + 0.12, cw - 0.28, 0.30, ins.heading[:16], size_pt=10.5, bold=True, color_hex="#FFFFFF" if is_dark else tok.primary, name=f"L3_mos_h_{idx}", ea_font=heading_ea, latin_font=lat_f)
            add_box_text(slide, cx + 0.14, cy + 0.44, cw - 0.28, max(0.36, ch - 0.52), _clean_text(ins.body)[:60], size_pt=9.2, color_hex="#E4ECE6" if is_dark else tok.ink, name=f"L3_mos_b_{idx}", ea_font=ea_f, latin_font=lat_f)
        foot_y = by0 + bh - 0.68
        _add_card(slide, tok, rx0, foot_y, left_w, 0.68, fill=tok.tint if theme == "consulting_watermark" else tok.card_soft, radius=0.06, name="L2_mos_foot")
        if dd.get("swatches"):
            _add_swatches_pptx(slide, rx0 + 0.22, foot_y + 0.08, dd["swatches"][:5], gap=1.18, name_pref="mos_sw")
        elif dd.get("sticky_note"):
            add_box_text(slide, rx0 + 0.18, foot_y + 0.10, left_w - 0.36, 0.48, dd["sticky_note"], size_pt=9.5, bold=True, color_hex=tok.ink, anchor=MSO_ANCHOR.MIDDLE, name="L3_mos_note", ea_font=ea_f, latin_font=lat_f)
        else:
            pill_lbl = "  |  ".join(f"{(k.value if hasattr(k, 'value') else k[0])} {(k.label if hasattr(k, 'label') else k[1])}" for k in kpis[:3])
            add_box_text(slide, rx0 + 0.18, foot_y + 0.12, left_w - 0.36, 0.44, pill_lbl or spec.eyebrow, size_pt=9.5, bold=True, color_hex=tok.primary, anchor=MSO_ANCHOR.MIDDLE, name="L3_mos_kpi", ea_font=ea_f, latin_font=mono_f)
        if art_p and assets:
            top_ah = bh * 0.46
            _add_card(slide, tok, rx_col, by0, right_w, top_ah, radius=0.08, name="L2_mos_art")
            _add_pic_fit(slide, art_p, rx_col + 0.12, by0 + 0.10, right_w - 0.24, top_ah - 0.20, name="L1_v8_mos_art")
            _add_card(slide, tok, rx_col, by0 + top_ah + 0.16, right_w, bh - top_ah - 0.16, radius=0.08, name="L2_fig_frame")
            _add_pic_fit(slide, Path(assets[0][0]), rx_col + 0.10, by0 + top_ah + 0.24, right_w - 0.20, bh - top_ah - 0.56, name="L1_v8_fig_0")
        elif assets:
            _add_card(slide, tok, rx_col, by0, right_w, bh, radius=0.08, name="L2_fig_frame")
            _add_pic_fit(slide, Path(assets[0][0]), rx_col + 0.10, by0 + 0.10, right_w - 0.20, bh - 0.46, name="L1_v8_fig_0")
            cap = assets[0][1] or (spec.figure_spec.caption if spec.figure_spec else "")
            if cap:
                add_box_text(slide, rx_col + 0.12, by0 + bh - 0.32, right_w - 0.24, 0.26, cap[:50], size_pt=8.5, bold=True, color_hex=tok.primary, name="L3_fig_cap_0", ea_font=ea_f, latin_font=mono_f)
        elif art_p:
            _add_card(slide, tok, rx_col, by0, right_w, bh, radius=0.08, name="L2_mos_art")
            _add_cropped_cover_pic(slide, art_p, rx_col + 0.12, by0 + 0.12, right_w - 0.24, bh - 0.24, name="L1_v8_mos_art")

    elif arch == "editorial_multi":
        n_top = max(1, min(3, len(insights)))
        top_h = 1.64
        cw = (rw - 0.18 * (n_top - 1)) / n_top
        for i in range(min(3, len(insights))):
            ix = rx0 + i * (cw + 0.18)
            ins = insights[i]
            _add_card(slide, tok, ix, by0, cw, top_h, radius=0.08, name=f"L2_ed_{i}")
            add_rounded_box(slide, ix + 0.14, by0 + 0.12, 0.38, 0.28, fill_hex=tok.accent if i == 1 else tok.primary, border_hex=None, border_pt=0.0, radius=0.14, name=f"L2_ed_num_{i}")
            add_box_text(slide, ix + 0.14, by0 + 0.12, 0.38, 0.28, f"0{i + 1}", size_pt=8.5, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_pill_ed_{i}", ea_font=ea_f, latin_font=mono_f)
            add_box_text(slide, ix + 0.60, by0 + 0.12, cw - 0.74, 0.28, ins.heading[:16], size_pt=10.5, bold=True, color_hex=tok.primary, name=f"L3_ed_h_{i}", ea_font=heading_ea, latin_font=lat_f)
            add_box_text(slide, ix + 0.14, by0 + 0.48, cw - 0.28, top_h - 0.58, _clean_text(ins.body)[:64], size_pt=9.2, color_hex=tok.ink, name=f"L3_ed_b_{i}", ea_font=ea_f, latin_font=lat_f)
        bot_y = by0 + top_h + 0.18
        bot_h = bh - top_h - 0.18
        if art_p and assets:
            w_l = (rw - 0.22) * 0.52
            _add_card(slide, tok, rx0, bot_y, w_l, bot_h, radius=0.08, name="L2_ed_art")
            _add_pic_fit(slide, art_p, rx0 + 0.12, bot_y + 0.12, w_l - 0.24, bot_h - 0.24, name="L1_v8_ed_art")
            _add_card(slide, tok, rx0 + w_l + 0.22, bot_y, rw - w_l - 0.22, bot_h, radius=0.08, name="L2_fig_frame")
            _add_pic_fit(slide, Path(assets[0][0]), rx0 + w_l + 0.32, bot_y + 0.10, rw - w_l - 0.42, bot_h - 0.46, name="L1_v8_fig_0")
        elif assets:
            w_l = (rw - 0.22) * 0.58 if len(insights) >= 4 else rw
            _add_card(slide, tok, rx0, bot_y, w_l, bot_h, radius=0.08, name="L2_fig_frame")
            _add_pic_fit(slide, Path(assets[0][0]), rx0 + 0.10, bot_y + 0.10, w_l - 0.20, bot_h - 0.46, name="L1_v8_fig_0")
            cap = assets[0][1] or (spec.figure_spec.caption if spec.figure_spec else "")
            if cap:
                add_box_text(slide, rx0 + 0.12, bot_y + bot_h - 0.30, w_l - 0.24, 0.24, cap[:56], size_pt=8.5, bold=True, color_hex=tok.primary, name="L3_fig_cap_0", ea_font=ea_f, latin_font=mono_f)
            if len(insights) >= 4:
                ins4 = insights[3]
                _add_card(slide, tok, rx0 + w_l + 0.22, bot_y, rw - w_l - 0.22, bot_h, fill=tok.card_soft, radius=0.08, name="L2_ed_ins4")
                add_box_text(slide, rx0 + w_l + 0.38, bot_y + 0.18, rw - w_l - 0.54, 0.34, ins4.heading[:16], size_pt=11.0, bold=True, color_hex=tok.accent, name="L3_ed_h4", ea_font=heading_ea, latin_font=lat_f)
                add_box_text(slide, rx0 + w_l + 0.38, bot_y + 0.56, rw - w_l - 0.54, bot_h - 0.74, _clean_text(ins4.body)[:80], size_pt=9.5, color_hex=tok.ink, name="L3_ed_b4", ea_font=ea_f, latin_font=lat_f)
        elif art_p:
            _add_card(slide, tok, rx0, bot_y, rw, bot_h, radius=0.08, name="L2_ed_art")
            _add_cropped_cover_pic(slide, art_p, rx0 + 0.14, bot_y + 0.14, rw * 0.54, bot_h - 0.28, name="L1_v8_ed_art")
            for fi, (fh, fb) in enumerate((dd.get("forces") or [])[:5]):
                add_box_text(slide, rx0 + rw * 0.58, bot_y + 0.16 + fi * 0.56, rw * 0.39, 0.48, f"{fh}：{fb}", size_pt=9.2, color_hex=tok.ink, name=f"L3_ed_f_{fi}", ea_font=ea_f, latin_font=lat_f)
        else:
            _add_card(slide, tok, rx0, bot_y, rw, bot_h, radius=0.08, name="L2_ed_kpi")
            for ki, kp in enumerate(kpis[:3]):
                kv = kp.value if hasattr(kp, "value") else kp[0]
                kl = kp.label if hasattr(kp, "label") else kp[1]
                kx = rx0 + 0.30 + ki * ((rw - 0.60) / max(1, min(3, len(kpis))))
                add_box_text(slide, kx, bot_y + 0.36, 3.20, 0.56, kv, size_pt=21.0, bold=True, color_hex=tok.primary, name=f"L3_ekv_{ki}", ea_font=ea_f, latin_font=mono_f)
                add_box_text(slide, kx, bot_y + 0.98, 3.20, 0.36, kl, size_pt=9.5, color_hex=tok.muted, name=f"L3_ekl_{ki}", ea_font=ea_f, latin_font=lat_f)

    else:
        chart_left = (spec.slide_no % 2 == 0)
        fig_w = rw * 0.54
        txt_w = rw - fig_w - 0.24
        fx = rx0 if chart_left else (rx0 + txt_w + 0.24)
        tx = (rx0 + fig_w + 0.24) if chart_left else rx0
        if assets:
            if len(assets) >= 2:
                top_fh = bh * 0.54
                _add_card(slide, tok, fx, by0, fig_w, top_fh, radius=0.08, name="L2_fig_0")
                _add_pic_fit(slide, Path(assets[0][0]), fx + 0.10, by0 + 0.10, fig_w - 0.20, top_fh - 0.42, name="L1_v8_fig_0")
                _add_card(slide, tok, fx, by0 + top_fh + 0.14, fig_w, bh - top_fh - 0.14, radius=0.08, name="L2_fig_1")
                _add_pic_fit(slide, Path(assets[1][0]), fx + 0.10, by0 + top_fh + 0.22, fig_w - 0.20, bh - top_fh - 0.52, name="L1_v8_fig_1")
            else:
                _add_card(slide, tok, fx, by0, fig_w, bh, radius=0.08, name="L2_fig_0")
                _add_pic_fit(slide, Path(assets[0][0]), fx + 0.10, by0 + 0.10, fig_w - 0.20, bh - 0.46, name="L1_v8_fig_0")
                cap = assets[0][1] or (spec.figure_spec.caption if spec.figure_spec else "")
                if cap:
                    add_box_text(slide, fx + 0.12, by0 + bh - 0.32, fig_w - 0.24, 0.26, cap[:56], size_pt=8.5, bold=True, color_hex=tok.primary, name="L3_fig_cap_0", ea_font=ea_f, latin_font=mono_f)
        elif art_p:
            _add_card(slide, tok, fx, by0, fig_w, bh, radius=0.08, name="L2_sp_art")
            _add_cropped_cover_pic(slide, art_p, fx + 0.14, by0 + 0.14, fig_w - 0.28, bh - 0.28, name="L1_v8_sp_art")
        n_ins = max(1, min(3, len(insights)))
        card_h = (bh - 0.16 * (n_ins - 1)) / n_ins
        for i in range(min(3, len(insights))):
            cy = by0 + i * (card_h + 0.16)
            ins = insights[i]
            _add_card(slide, tok, tx, cy, txt_w, card_h, fill=tok.card_soft if (theme == "consulting_watermark" and i == 0) else tok.card, radius=0.08, name=f"L2_sp_c_{i}")
            add_box_text(slide, tx + 0.16, cy + 0.12, txt_w - 0.32, 0.30, f"0{i + 1} · {ins.heading[:16]}", size_pt=10.5, bold=True, color_hex=tok.accent if i == 1 else tok.primary, name=f"L3_sp_h_{i}", ea_font=heading_ea, latin_font=mono_f)
            add_box_text(slide, tx + 0.16, cy + 0.44, txt_w - 0.32, max(0.36, card_h - 0.54), _clean_text(ins.body)[:72], size_pt=9.5, color_hex=tok.ink, name=f"L3_sp_b_{i}", ea_font=ea_f, latin_font=lat_f)

    return True
