"""High-Craft Atelier Native python-pptx Builders — Batch 1 (06 / 07 / 08).

Mirrors `app.qa.theme_atelier_renderer` 1:1 with native editable AutoShapes,
dual-font XML text runs, aurora picture slide background + <a:alpha val="84000"/>
frosted glass cards for 06, genuine Noto Serif SC headings on #F4F1EC for 07,
and dark #141923 KPI anchor Bento grid + IBM Plex Mono numerals for 08.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional, Tuple

from lxml import etree
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

from ..disciplines import get_discipline
from ..figure_factory.palettes import ScientificPalette, blend_with_white, get_palette
from ..qa.theme_atelier_renderer import (
    ATELIER_THEMES,
    BENTO_BG,
    BENTO_BORDER,
    BENTO_CARD,
    BENTO_DARK,
    BENTO_INK,
    BENTO_MUTED,
    GLASS_TEXT_INK,
    GLASS_TEXT_MUTED,
    MORANDI_BG,
    MORANDI_CARD,
    MORANDI_INK,
    MORANDI_MUTED,
    MORANDI_ROSE,
    MORANDI_RULE,
    MORANDI_SAGE,
    MORANDI_TAUPE,
    get_or_create_aurora_backdrop_png,
    resolve_atelier_cover_cards,
    resolve_atelier_theme,
)
from ..schemas.deck_spec import DeckSpec, SlideSpec
from .v5_covers import (
    _build_meta_items,
    _clean_div_title,
    _closing_fields,
    _cover_meta_fields,
    _deck_monogram,
    _parse_part_number,
    _resolve_affiliation,
)
from .v5_layouts import (
    _resolve_toc_page_numbers,
    _rgb,
    _split_bilingual,
    add_box_text,
    add_line,
    add_rect,
    add_rounded_box,
)


def _atelier_fonts(deck: DeckSpec) -> Tuple[str, str, str, str]:
    fonts = (deck.locked_standards.fonts if deck.locked_standards else None) or {}
    ea_f = fonts.get("ea", "Noto Sans SC")
    heading_ea = fonts.get("heading_ea", ea_f)
    lat_f = fonts.get("latin", "Inter")
    mono_f = fonts.get("mono", "IBM Plex Mono")
    return ea_f, heading_ea, lat_f, mono_f


def _set_solid_bg(slide, hex_color: str) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = _rgb(hex_color)


def _set_picture_bg(slide, png_path: Path) -> None:
    """Attach native OOXML <p:bg><p:bgPr><a:blipFill> picture background (zero spTree shape!)."""
    try:
        _, r_id = slide.part.get_or_add_image_part(str(png_path))
        c_sld = slide._element.cSld
        old_bg = c_sld.find(qn("p:bg"))
        if old_bg is not None:
            c_sld.remove(old_bg)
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
        _set_solid_bg(slide, "#EEF2FF")


def _set_shape_fill_alpha(shape, fill_hex: str, alpha_val: int = 84000) -> None:
    """Set solid RGB fill + exact <a:alpha val='84000'/> OOXML translucency."""
    shape.fill.solid()
    shape.fill.fore_color.rgb = _rgb(fill_hex)
    sp_pr = shape._element.spPr
    solid_fill = sp_pr.find(qn("a:solidFill"))
    if solid_fill is None:
        return
    srgb = solid_fill.find(qn("a:srgbClr"))
    if srgb is None:
        return
    for old in srgb.findall(qn("a:alpha")):
        srgb.remove(old)
    etree.SubElement(srgb, qn("a:alpha"), val=str(int(alpha_val)))


def _add_glass_card_pptx(
    slide,
    l_in: float,
    t_in: float,
    w_in: float,
    h_in: float,
    *,
    fill_hex: str = "#FFFFFF",
    alpha_val: int = 84000,
    border_hex: str = "#FFFFFF",
    border_pt: float = 1.0,
    radius: float = 0.08,
    name: str = "L2_glass_card",
):
    shp = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        Inches(l_in),
        Inches(t_in),
        Inches(w_in),
        Inches(h_in),
    )
    shp.adjustments[0] = max(0.01, min(0.5, radius))
    _set_shape_fill_alpha(shp, fill_hex, alpha_val=alpha_val)
    if border_hex and border_pt > 0:
        shp.line.color.rgb = _rgb(border_hex)
        shp.line.width = Pt(border_pt)
    else:
        shp.line.fill.background()
    shp.name = name
    return shp


def _set_shape_fonts_xml(shape, *, ea_font: Optional[str] = None, latin_font: Optional[str] = None) -> None:
    if not getattr(shape, "has_text_frame", False):
        return
    for p in shape.text_frame.paragraphs:
        for r in p.runs:
            r_pr = r._r.get_or_add_rPr()
            if latin_font:
                r.font.name = latin_font
                lat_el = r_pr.find(qn("a:latin"))
                if lat_el is None:
                    lat_el = etree.SubElement(r_pr, qn("a:latin"))
                lat_el.set("typeface", latin_font)
            if ea_font:
                ea_el = r_pr.find(qn("a:ea"))
                if ea_el is None:
                    ea_el = etree.SubElement(r_pr, qn("a:ea"))
                ea_el.set("typeface", ea_font)


def _apply_theme_canvas_bg(slide, deck: DeckSpec, variant: str = "content") -> str:
    theme = resolve_atelier_theme(deck)
    if theme == "glassmorphism":
        _set_picture_bg(slide, get_or_create_aurora_backdrop_png(variant=variant))
    elif theme == "morandi_editorial":
        _set_solid_bg(slide, MORANDI_BG)
    elif theme == "bento_grid":
        _set_solid_bg(slide, BENTO_BG)
    return theme


# ---------------------------------------------------------------------------
# Cover Builder (06 / 07 / 08)
# ---------------------------------------------------------------------------

def build_atelier_cover_slide(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette) -> bool:
    theme = resolve_atelier_theme(deck, spec)
    if theme not in ATELIER_THEMES:
        return False

    _apply_theme_canvas_bg(slide, deck, variant="cover")
    roles = pal.slide_roles()
    c1, c2 = roles["c1"], roles["c2"]
    ea_f, heading_ea, lat_f, mono_f = _atelier_fonts(deck)
    title, subtitle, author, affiliation, advisor, date_str = _cover_meta_fields(spec, deck)
    disc = get_discipline(getattr(deck.meta, "discipline", None))
    mono = _deck_monogram(deck, disc)
    cards = resolve_atelier_cover_cards(deck, mono, date_str)

    if theme == "glassmorphism":
        _add_glass_card_pptx(slide, 0.68, 0.88, 8.20, 5.74, radius=0.05, alpha_val=84000, name="L2_cov_glass_hero")
        _add_glass_card_pptx(slide, 9.18, 0.88, 3.46, 1.72, radius=0.09, alpha_val=84000, name="L2_cov_glass_m1")
        _add_glass_card_pptx(slide, 9.18, 2.84, 3.46, 1.72, radius=0.09, alpha_val=84000, name="L2_cov_glass_m2")
        _add_glass_card_pptx(slide, 9.18, 4.80, 3.46, 1.82, fill_hex="#EEF2FF", radius=0.09, alpha_val=84000, name="L2_cov_glass_m3")

        add_rounded_box(slide, 1.06, 1.32, 4.10, 0.46, fill_hex=c1, border_hex=None, radius=0.50, name="L2_cov_badge")
        add_box_text(slide, 1.12, 1.32, 3.98, 0.46, cards["glass_badge"], size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_cov_badge", ea_font=ea_f, latin_font=mono_f)
        add_box_text(slide, 1.06, 2.02, 7.45, 2.15, title, size_pt=34.0 if len(title) > 18 else 38.0, bold=True, color_hex=GLASS_TEXT_INK, line_spacing=1.18, name="L3_cov_title", ea_font=ea_f, latin_font=lat_f)
        if subtitle:
            add_box_text(slide, 1.06, 4.26, 7.45, 0.96, subtitle, size_pt=15.5, color_hex=GLASS_TEXT_MUTED, line_spacing=1.30, name="L3_cov_sub", ea_font=ea_f, latin_font=lat_f)
        add_rect(slide, 1.06, 5.52, 7.42, 0.03, fill_hex=blend_with_white(c1, 0.62), name="L2_cov_rule")
        meta_line = "  |  ".join([x for x in (author, affiliation, date_str) if x])
        add_box_text(slide, 1.06, 5.74, 7.45, 0.50, meta_line, size_pt=14.0, bold=True, color_hex=c1, name="L3_cov_meta", ea_font=ea_f, latin_font=lat_f)

        add_box_text(slide, 9.48, 1.12, 2.86, 0.72, cards["g_v1"], size_pt=32.0, bold=True, color_hex=c1, name="L3_cov_kpi1", ea_font=ea_f, latin_font=mono_f)
        add_box_text(slide, 9.48, 1.88, 2.86, 0.44, cards["g_l1"], size_pt=14.0, color_hex=GLASS_TEXT_MUTED, name="L3_cov_kpi1_lbl", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 9.48, 3.08, 2.86, 0.72, cards["g_v2"], size_pt=32.0, bold=True, color_hex=c2, name="L3_cov_kpi2", ea_font=ea_f, latin_font=mono_f)
        add_box_text(slide, 9.48, 3.84, 2.86, 0.44, cards["g_l2"], size_pt=14.0, color_hex=GLASS_TEXT_MUTED, name="L3_cov_kpi2_lbl", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 9.48, 5.06, 2.86, 0.64, cards["g_v3"], size_pt=22.0, bold=True, color_hex=GLASS_TEXT_INK, name="L3_cov_kpi3", ea_font=ea_f, latin_font=mono_f)
        add_box_text(slide, 9.48, 5.76, 2.86, 0.56, cards["g_l3"], size_pt=14.0, color_hex=c1, name="L3_cov_kpi3_lbl", ea_font=ea_f, latin_font=lat_f)
        return True

    if theme == "morandi_editorial":
        add_rect(slide, 0.0, 0.0, 4.20, 7.50, fill_hex=MORANDI_SAGE, name="L2_cov_sage_band")
        add_rect(slide, 3.38, 4.56, 1.54, 2.06, fill_hex=MORANDI_ROSE, name="L2_cov_rose_cut")
        ring = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(0.95), Inches(1.22), Inches(2.30), Inches(2.30))
        ring.fill.background()
        ring.line.color.rgb = _rgb(MORANDI_BG)
        ring.line.width = Pt(2.2)
        ring.name = "L2_cov_arch_ring"
        add_box_text(slide, 0.95, 1.98, 2.30, 0.80, mono, size_pt=30.0, bold=True, color_hex=MORANDI_BG, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_cov_mono", ea_font=heading_ea, latin_font=lat_f)
        add_box_text(slide, 0.55, 5.95, 2.65, 0.90, "2026\nEDITION", size_pt=18.0, bold=True, color_hex=MORANDI_BG, align=PP_ALIGN.LEFT, line_spacing=1.20, name="L3_cov_edition", ea_font=ea_f, latin_font=mono_f)

        add_box_text(slide, 5.48, 0.76, 6.94, 0.38, "BRAND STRATEGY & ARCHITECTURE", size_pt=14.0, bold=True, color_hex=MORANDI_TAUPE, name="L3_cov_eyebrow", ea_font=ea_f, latin_font=lat_f)
        add_line(slide, 5.48, 1.26, 12.42, 1.26, color_hex=MORANDI_RULE, width_pt=1.2)
        add_box_text(slide, 5.48, 1.76, 6.94, 2.24, title, size_pt=34.0 if len(title) > 16 else 38.0, bold=True, color_hex=MORANDI_INK, line_spacing=1.22, name="L3_cov_title", ea_font=heading_ea, latin_font=lat_f)
        if subtitle:
            add_box_text(slide, 5.48, 4.18, 6.94, 1.05, subtitle, size_pt=15.5, color_hex=MORANDI_MUTED, line_spacing=1.35, name="L3_cov_sub", ea_font=ea_f, latin_font=lat_f)
        add_line(slide, 5.48, 5.68, 12.42, 5.68, color_hex=MORANDI_RULE, width_pt=1.2)
        meta_line = "  ·  ".join([x for x in (author, affiliation, date_str) if x])
        add_box_text(slide, 5.48, 5.96, 6.94, 0.52, meta_line, size_pt=14.0, bold=True, color_hex=MORANDI_SAGE, name="L3_cov_meta", ea_font=ea_f, latin_font=lat_f)
        return True

    # bento_grid
    add_rounded_box(slide, 0.54, 0.58, 7.82, 4.92, fill_hex=BENTO_CARD, border_hex=BENTO_BORDER, border_pt=1.0, radius=0.05, name="L2_cov_bento_hero")
    add_rounded_box(slide, 0.54, 5.74, 7.82, 1.18, fill_hex=BENTO_CARD, border_hex=BENTO_BORDER, border_pt=1.0, radius=0.14, name="L2_cov_bento_meta")
    add_rounded_box(slide, 8.62, 0.58, 4.17, 3.06, fill_hex=BENTO_DARK, border_hex=None, radius=0.07, name="L2_cov_bento_dark")
    add_rounded_box(slide, 8.62, 3.88, 2.00, 3.04, fill_hex=c1, border_hex=None, radius=0.09, name="L2_cov_bento_acc")
    add_rounded_box(slide, 10.82, 3.88, 1.97, 3.04, fill_hex=BENTO_CARD, border_hex=BENTO_BORDER, border_pt=1.0, radius=0.09, name="L2_cov_bento_q4")

    add_rounded_box(slide, 0.94, 1.02, 3.45, 0.44, fill_hex=blend_with_white(c1, 0.88), border_hex=None, radius=0.45, name="L2_cov_bento_pill")
    add_box_text(slide, 1.00, 1.02, 3.33, 0.44, cards["bento_badge"], size_pt=14.0, bold=True, color_hex=c1, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_cov_badge", ea_font=ea_f, latin_font=mono_f)
    add_box_text(slide, 0.94, 1.72, 7.02, 2.15, title, size_pt=34.0 if len(title) > 16 else 38.0, bold=True, color_hex=BENTO_INK, line_spacing=1.18, name="L3_cov_title", ea_font=ea_f, latin_font=lat_f)
    if subtitle:
        add_box_text(slide, 0.94, 4.02, 7.02, 1.08, subtitle, size_pt=15.0, color_hex=BENTO_MUTED, line_spacing=1.32, name="L3_cov_sub", ea_font=ea_f, latin_font=lat_f)
    meta_line = "   |   ".join([x for x in (author, affiliation, date_str) if x])
    add_box_text(slide, 0.94, 6.02, 7.02, 0.60, meta_line, size_pt=14.0, bold=True, color_hex=BENTO_INK, name="L3_cov_meta", ea_font=ea_f, latin_font=lat_f)

    add_box_text(slide, 8.94, 0.90, 3.55, 0.38, cards["b_dk_t"], size_pt=14.0, bold=True, color_hex=blend_with_white(c2, 0.55), name="L3_cov_dk_lbl", ea_font=ea_f, latin_font=mono_f)
    add_box_text(slide, 8.94, 1.44, 3.55, 1.05, cards["b_dk_v"], size_pt=42.0 if len(cards["b_dk_v"]) <= 7 else 32.0, bold=True, color_hex="#FFFFFF", name="L3_cov_dk_val", ea_font=ea_f, latin_font=mono_f)
    add_box_text(slide, 8.94, 2.74, 3.55, 0.56, cards["b_dk_s"], size_pt=14.0, color_hex="#CBD5E1", name="L3_cov_dk_sub", ea_font=ea_f, latin_font=lat_f)
    add_box_text(slide, 8.82, 4.30, 1.60, 0.92, cards["b_c1_v"], size_pt=42.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, name="L3_cov_c1_val", ea_font=ea_f, latin_font=mono_f)
    add_box_text(slide, 8.82, 5.42, 1.60, 0.85, cards["b_c1_l"], size_pt=14.0, bold=True, color_hex="#E2E8F0", align=PP_ALIGN.CENTER, name="L3_cov_c1_lbl", ea_font=ea_f, latin_font=lat_f)
    add_box_text(slide, 11.00, 4.30, 1.60, 0.92, cards["b_c2_v"], size_pt=38.0, bold=True, color_hex=c1, align=PP_ALIGN.CENTER, name="L3_cov_c2_val", ea_font=ea_f, latin_font=mono_f)
    add_box_text(slide, 11.00, 5.42, 1.60, 0.85, cards["b_c2_l"], size_pt=14.0, bold=True, color_hex=BENTO_MUTED, align=PP_ALIGN.CENTER, name="L3_cov_c2_lbl", ea_font=ea_f, latin_font=lat_f)
    return True


# ---------------------------------------------------------------------------
# TOC Builder (06 / 07 / 08)
# ---------------------------------------------------------------------------

def build_atelier_toc_slide(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette) -> bool:
    theme = resolve_atelier_theme(deck, spec)
    if theme not in ATELIER_THEMES:
        return False

    _apply_theme_canvas_bg(slide, deck, variant="content")
    roles = pal.slide_roles()
    c1, c2 = roles["c1"], roles["c2"]
    ea_f, heading_ea, lat_f, mono_f = _atelier_fonts(deck)
    affil = _resolve_affiliation(deck) or "Academic Studio"
    items = (spec.toc_items or ["01 核心议题|Part 01", "02 方案设计|Part 02", "03 实验实证|Part 03", "04 总结展望|Part 04"])[:4]
    toc_pages = _resolve_toc_page_numbers(deck, items)

    if theme == "glassmorphism":
        _add_glass_card_pptx(slide, 0.58, 0.72, 3.68, 6.06, radius=0.06, alpha_val=84000, name="L2_toc_glass_left")
        add_box_text(slide, 0.88, 1.25, 3.08, 0.42, "AGENDA · 04 MODULES", size_pt=14.0, bold=True, color_hex=c1, name="L3_toc_tag", ea_font=ea_f, latin_font=mono_f)
        add_box_text(slide, 0.88, 1.80, 3.08, 1.12, "目录总览", size_pt=38.0, bold=True, color_hex=GLASS_TEXT_INK, name="L3_toc_hero", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 0.88, 3.22, 3.08, 1.30, spec.takeaway or "按架构演进—协同协议—实证基准—路线落地依次展开", size_pt=14.5, color_hex=GLASS_TEXT_MUTED, line_spacing=1.35, name="L3_toc_sub", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 0.88, 5.82, 3.08, 0.50, affil, size_pt=14.0, bold=True, color_hex=c1, name="L3_toc_affil", ea_font=ea_f, latin_font=lat_f)

        for idx, raw in enumerate(items):
            ry = 0.72 + idx * 1.56
            cn, en = _split_bilingual(raw, idx)
            pg_no = toc_pages[idx] if idx < len(toc_pages) else (idx + 3)
            _add_glass_card_pptx(slide, 4.54, ry, 8.20, 1.34, radius=0.10, alpha_val=84000, name=f"L2_toc_card_{idx}")
            add_rounded_box(slide, 4.84, ry + 0.30, 0.74, 0.74, fill_hex=c1 if idx % 2 == 0 else c2, border_hex=None, radius=0.28, name=f"L2_toc_num_{idx}")
            add_box_text(slide, 4.84, ry + 0.30, 0.74, 0.74, f"{idx+1:02d}", size_pt=20.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_toc_num_{idx}", ea_font=ea_f, latin_font=mono_f)
            add_box_text(slide, 5.82, ry + 0.24, 5.40, 0.48, cn, size_pt=20.0, bold=True, color_hex=GLASS_TEXT_INK, name=f"L3_toc_item_{idx}", ea_font=ea_f, latin_font=lat_f)
            add_box_text(slide, 5.82, ry + 0.74, 5.40, 0.36, en, size_pt=14.0, color_hex=GLASS_TEXT_MUTED, name=f"L3_toc_en_{idx}", ea_font=ea_f, latin_font=lat_f)
            add_box_text(slide, 11.38, ry + 0.44, 1.05, 0.44, f"P.{pg_no:02d}", size_pt=14.0, bold=True, color_hex=c1, align=PP_ALIGN.RIGHT, name=f"L3_toc_pg_{idx}", ea_font=ea_f, latin_font=mono_f)
        return True

    if theme == "morandi_editorial":
        add_rect(slide, 0.56, 0.72, 3.54, 6.06, fill_hex=MORANDI_CARD, border_hex=MORANDI_RULE, border_pt=1.0, name="L2_toc_left_panel")
        add_rect(slide, 0.56, 0.72, 3.54, 0.80, fill_hex=MORANDI_SAGE, name="L2_toc_left_hdr")
        add_box_text(slide, 0.84, 0.88, 3.00, 0.50, "CONTENTS", size_pt=14.0, bold=True, color_hex=MORANDI_BG, name="L3_toc_tag", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 0.84, 2.02, 3.00, 1.15, "全案目录", size_pt=36.0, bold=True, color_hex=MORANDI_INK, name="L3_toc_hero", ea_font=heading_ea, latin_font=lat_f)
        add_box_text(slide, 0.84, 3.40, 3.00, 1.50, spec.takeaway or "低饱和莫兰迪视觉秩序与品牌策略演进路径", size_pt=14.5, color_hex=MORANDI_MUTED, line_spacing=1.40, name="L3_toc_sub", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 0.84, 5.98, 3.00, 0.44, affil, size_pt=14.0, bold=True, color_hex=MORANDI_TAUPE, name="L3_toc_affil", ea_font=ea_f, latin_font=lat_f)

        for idx, raw in enumerate(items):
            ry = 0.84 + idx * 1.54
            cn, en = _split_bilingual(raw, idx)
            pg_no = toc_pages[idx] if idx < len(toc_pages) else (idx + 3)
            add_line(slide, 4.65, ry + 1.28, 12.68, ry + 1.28, color_hex=MORANDI_RULE, width_pt=1.0)
            add_box_text(slide, 4.65, ry + 0.14, 1.00, 0.90, f"{idx+1:02d}", size_pt=32.0, bold=True, color_hex=MORANDI_ROSE if idx % 2 else MORANDI_SAGE, name=f"L3_toc_num_{idx}", ea_font=heading_ea, latin_font=lat_f)
            add_box_text(slide, 5.75, ry + 0.16, 5.65, 0.54, cn, size_pt=21.0, bold=True, color_hex=MORANDI_INK, name=f"L3_toc_item_{idx}", ea_font=heading_ea, latin_font=lat_f)
            add_box_text(slide, 5.75, ry + 0.72, 5.65, 0.40, en, size_pt=14.0, color_hex=MORANDI_MUTED, name=f"L3_toc_en_{idx}", ea_font=ea_f, latin_font=lat_f)
            add_box_text(slide, 11.55, ry + 0.36, 1.12, 0.42, f"P.{pg_no:02d}", size_pt=14.0, bold=True, color_hex=MORANDI_TAUPE, align=PP_ALIGN.RIGHT, name=f"L3_toc_pg_{idx}", ea_font=ea_f, latin_font=mono_f)
        return True

    # bento_grid
    add_rounded_box(slide, 0.54, 0.64, 3.74, 6.22, fill_hex=BENTO_DARK, border_hex=None, radius=0.06, name="L2_toc_bento_dark")
    add_box_text(slide, 0.86, 1.04, 3.10, 0.36, "NAVIGATION GRID", size_pt=14.0, bold=True, color_hex=blend_with_white(c2, 0.55), name="L3_toc_tag", ea_font=ea_f, latin_font=mono_f)
    add_box_text(slide, 0.86, 1.60, 3.10, 1.05, "报告目录", size_pt=36.0, bold=True, color_hex="#FFFFFF", name="L3_toc_hero", ea_font=ea_f, latin_font=lat_f)
    add_box_text(slide, 0.86, 2.94, 3.10, 1.45, spec.takeaway or "四大经营模块按目标—归因—效率—落地网格化组织", size_pt=14.5, color_hex="#CBD5E1", line_spacing=1.35, name="L3_toc_sub", ea_font=ea_f, latin_font=lat_f)
    add_box_text(slide, 0.86, 5.95, 3.10, 0.46, affil, size_pt=14.0, bold=True, color_hex="#94A3B8", name="L3_toc_affil", ea_font=ea_f, latin_font=lat_f)

    coords = [(4.56, 0.64), (8.78, 0.64), (4.56, 3.88), (8.78, 3.88)]
    for idx, raw in enumerate(items):
        bx, by = coords[idx]
        bw, bh = 3.98, 2.98
        cn, en = _split_bilingual(raw, idx)
        pg_no = toc_pages[idx] if idx < len(toc_pages) else (idx + 3)
        add_rounded_box(slide, bx, by, bw, bh, fill_hex=BENTO_CARD, border_hex=BENTO_BORDER, border_pt=1.0, radius=0.07, name=f"L2_toc_card_{idx}")
        pill_bg = blend_with_white(c1, 0.88) if idx % 2 == 0 else blend_with_white(c2, 0.86)
        add_rounded_box(slide, bx + 0.30, by + 0.30, 1.16, 0.44, fill_hex=pill_bg, border_hex=None, radius=0.35, name=f"L2_toc_pill_{idx}")
        add_box_text(slide, bx + 0.30, by + 0.30, 1.16, 0.44, f"PART {idx+1:02d}", size_pt=14.0, bold=True, color_hex=c1 if idx % 2 == 0 else c2, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_toc_num_{idx}", ea_font=ea_f, latin_font=mono_f)
        add_box_text(slide, bx + 2.76, by + 0.30, 0.94, 0.44, f"P.{pg_no:02d}", size_pt=14.0, bold=True, color_hex=BENTO_MUTED, align=PP_ALIGN.RIGHT, name=f"L3_toc_pg_{idx}", ea_font=ea_f, latin_font=mono_f)
        add_box_text(slide, bx + 0.30, by + 1.10, bw - 0.60, 0.92, cn, size_pt=21.0, bold=True, color_hex=BENTO_INK, line_spacing=1.22, name=f"L3_toc_item_{idx}", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, bx + 0.30, by + 2.14, bw - 0.60, 0.44, en, size_pt=14.0, color_hex=BENTO_MUTED, name=f"L3_toc_en_{idx}", ea_font=ea_f, latin_font=lat_f)
    return True


# ---------------------------------------------------------------------------
# Part Divider & Closing Builders (06 / 07 / 08)
# ---------------------------------------------------------------------------

def build_atelier_divider_slide(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette) -> bool:
    theme = resolve_atelier_theme(deck, spec)
    if theme not in ATELIER_THEMES:
        return False

    _apply_theme_canvas_bg(slide, deck, variant="content")
    roles = pal.slide_roles()
    c1, c2 = roles["c1"], roles["c2"]
    ea_f, heading_ea, lat_f, mono_f = _atelier_fonts(deck)
    p_num = _parse_part_number(spec)
    num_str = f"{p_num:02d}"
    clean_t = _clean_div_title(spec.title)
    sub_txt = (spec.takeaway or "").strip() or f"PART {num_str}"

    if theme == "glassmorphism":
        _add_glass_card_pptx(slide, 1.56, 1.56, 10.21, 4.38, radius=0.06, alpha_val=84000, name="L2_div_glass_card")
        add_rounded_box(slide, 5.46, 2.02, 2.41, 0.44, fill_hex=c1, border_hex=None, radius=0.45, name="L2_div_pill")
        add_box_text(slide, 5.46, 2.02, 2.41, 0.44, f"PART · {num_str}", size_pt=14.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_div_part", ea_font=ea_f, latin_font=mono_f)
        add_box_text(slide, 2.00, 2.84, 9.33, 1.30, clean_t, size_pt=38.0, bold=True, color_hex=GLASS_TEXT_INK, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_div_title", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 2.20, 4.38, 8.93, 0.54, sub_txt, size_pt=16.0, color_hex=GLASS_TEXT_MUTED, align=PP_ALIGN.CENTER, name="L3_div_sub", ea_font=ea_f, latin_font=lat_f)
        return True

    if theme == "morandi_editorial":
        block_col = (MORANDI_SAGE, MORANDI_ROSE, MORANDI_TAUPE, MORANDI_SAGE)[(p_num - 1) % 4]
        add_rect(slide, 0.0, 0.0, 4.75, 7.50, fill_hex=block_col, name="L2_div_left_block")
        add_line(slide, 5.48, 4.32, 12.40, 4.32, color_hex=MORANDI_RULE, width_pt=1.2)
        add_box_text(slide, 0.60, 2.40, 3.55, 2.10, num_str, size_pt=108.0, bold=True, color_hex=MORANDI_BG, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_div_num", ea_font=heading_ea, latin_font=lat_f)
        add_box_text(slide, 5.48, 2.05, 6.92, 0.42, f"CHAPTER {num_str}", size_pt=14.0, bold=True, color_hex=MORANDI_TAUPE, name="L3_div_part", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 5.48, 2.66, 6.92, 1.36, clean_t, size_pt=38.0, bold=True, color_hex=MORANDI_INK, name="L3_div_title", ea_font=heading_ea, latin_font=lat_f)
        add_box_text(slide, 5.48, 4.58, 6.92, 0.64, sub_txt, size_pt=16.0, color_hex=MORANDI_MUTED, name="L3_div_sub", ea_font=ea_f, latin_font=lat_f)
        return True

    # bento_grid
    add_rounded_box(slide, 0.64, 0.86, 12.05, 3.68, fill_hex=BENTO_DARK, border_hex=None, radius=0.06, name="L2_div_bento_dark")
    add_rounded_box(slide, 0.64, 4.82, 3.82, 1.82, fill_hex=BENTO_CARD, border_hex=BENTO_BORDER, border_pt=1.0, radius=0.09, name="L2_div_b1")
    add_rounded_box(slide, 4.75, 4.82, 3.82, 1.82, fill_hex=BENTO_CARD, border_hex=BENTO_BORDER, border_pt=1.0, radius=0.09, name="L2_div_b2")
    add_rounded_box(slide, 8.87, 4.82, 3.82, 1.82, fill_hex=c1, border_hex=None, radius=0.09, name="L2_div_b3")

    add_box_text(slide, 1.06, 1.24, 3.00, 0.40, f"SECTION {num_str}", size_pt=14.0, bold=True, color_hex=blend_with_white(c2, 0.55), name="L3_div_part", ea_font=ea_f, latin_font=mono_f)
    add_box_text(slide, 1.06, 1.92, 11.20, 1.20, clean_t, size_pt=38.0, bold=True, color_hex="#FFFFFF", name="L3_div_title", ea_font=ea_f, latin_font=lat_f)
    add_box_text(slide, 1.06, 3.36, 11.20, 0.52, sub_txt, size_pt=16.0, color_hex="#CBD5E1", name="L3_div_sub", ea_font=ea_f, latin_font=lat_f)

    add_box_text(slide, 0.92, 5.20, 3.26, 0.42, "DATA DRIVEN", size_pt=14.0, bold=True, color_hex=c1, name="L3_div_b1_t", ea_font=ea_f, latin_font=mono_f)
    add_box_text(slide, 0.92, 5.72, 3.26, 0.56, "核心指标统一对齐", size_pt=15.0, bold=True, color_hex=BENTO_INK, name="L3_div_b1_b", ea_font=ea_f, latin_font=lat_f)
    add_box_text(slide, 5.03, 5.20, 3.26, 0.42, "MODULAR GRID", size_pt=14.0, bold=True, color_hex=c2, name="L3_div_b2_t", ea_font=ea_f, latin_font=mono_f)
    add_box_text(slide, 5.03, 5.72, 3.26, 0.56, "分级对比与根因归属", size_pt=15.0, bold=True, color_hex=BENTO_INK, name="L3_div_b2_b", ea_font=ea_f, latin_font=lat_f)
    add_box_text(slide, 9.15, 5.20, 3.26, 0.42, "ACTIONABLE", size_pt=14.0, bold=True, color_hex="#E2E8F0", name="L3_div_b3_t", ea_font=ea_f, latin_font=mono_f)
    add_box_text(slide, 9.15, 5.72, 3.26, 0.56, "闭环里程碑可追踪", size_pt=15.0, bold=True, color_hex="#FFFFFF", name="L3_div_b3_b", ea_font=ea_f, latin_font=lat_f)
    return True


def build_atelier_closing_slide(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette) -> bool:
    theme = resolve_atelier_theme(deck, spec)
    if theme not in ATELIER_THEMES:
        return False

    _apply_theme_canvas_bg(slide, deck, variant="cover")
    roles = pal.slide_roles()
    c1, c2 = roles["c1"], roles["c2"]
    ea_f, heading_ea, lat_f, mono_f = _atelier_fonts(deck)
    c_title, c_sub, author, affiliation, advisor, date_str = _closing_fields(spec, deck)
    meta_items = [lbl for _, lbl in _build_meta_items(author, advisor, "", date_str)]
    if affiliation:
        meta_items.append(affiliation)

    if theme == "glassmorphism":
        _add_glass_card_pptx(slide, 1.36, 1.48, 10.61, 4.54, radius=0.06, alpha_val=84000, name="L2_cls_glass_card")
        add_box_text(slide, 2.00, 1.98, 9.33, 0.42, "THANK YOU · Q&A", size_pt=14.0, bold=True, color_hex=c1, align=PP_ALIGN.CENTER, name="L3_cls_tag", ea_font=ea_f, latin_font=mono_f)
        add_box_text(slide, 1.80, 2.58, 9.73, 1.30, c_title, size_pt=40.0, bold=True, color_hex=GLASS_TEXT_INK, align=PP_ALIGN.CENTER, name="L3_cls_title", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 2.00, 4.02, 9.33, 0.62, c_sub, size_pt=16.0, color_hex=GLASS_TEXT_MUTED, align=PP_ALIGN.CENTER, name="L3_cls_sub", ea_font=ea_f, latin_font=lat_f)
        if meta_items:
            add_box_text(slide, 2.00, 4.96, 9.33, 0.48, "  ·  ".join(meta_items[:3]), size_pt=14.0, bold=True, color_hex=c1, align=PP_ALIGN.CENTER, name="L3_cls_meta", ea_font=ea_f, latin_font=lat_f)
        return True

    if theme == "morandi_editorial":
        disc_c = get_discipline(getattr(deck.meta, "discipline", None))
        cards_cls = resolve_atelier_cover_cards(deck, _deck_monogram(deck, disc_c), date_str)
        add_rect(slide, 9.10, 0.0, 4.233, 7.50, fill_hex=MORANDI_SAGE, name="L2_cls_sage_band")
        add_line(slide, 1.10, 4.78, 8.20, 4.78, color_hex=MORANDI_RULE, width_pt=1.2)
        add_box_text(slide, 1.10, 1.95, 7.20, 0.42, "CLOSING REMARKS", size_pt=14.0, bold=True, color_hex=MORANDI_TAUPE, name="L3_cls_tag", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 1.10, 2.54, 7.20, 1.48, c_title, size_pt=40.0, bold=True, color_hex=MORANDI_INK, name="L3_cls_title", ea_font=heading_ea, latin_font=lat_f)
        add_box_text(slide, 1.10, 5.06, 7.20, 0.60, c_sub, size_pt=16.0, color_hex=MORANDI_MUTED, name="L3_cls_sub", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 1.10, 5.92, 7.20, 0.44, "  ·  ".join(meta_items[:3]), size_pt=14.0, bold=True, color_hex=MORANDI_SAGE, name="L3_cls_meta", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 9.45, 3.15, 3.40, 1.20, cards_cls["morandi_brand"], size_pt=34.0, bold=True, color_hex=MORANDI_BG, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.18, name="L3_cls_brand", ea_font=heading_ea, latin_font=lat_f)
        return True

    # bento_grid
    add_rounded_box(slide, 0.84, 1.04, 11.65, 3.92, fill_hex=BENTO_DARK, border_hex=None, radius=0.06, name="L2_cls_bento_dark")
    add_rounded_box(slide, 0.84, 5.24, 5.68, 1.24, fill_hex=BENTO_CARD, border_hex=BENTO_BORDER, border_pt=1.0, radius=0.14, name="L2_cls_bento_l")
    add_rounded_box(slide, 6.81, 5.24, 5.68, 1.24, fill_hex=BENTO_CARD, border_hex=BENTO_BORDER, border_pt=1.0, radius=0.14, name="L2_cls_bento_r")
    add_box_text(slide, 1.26, 1.56, 10.80, 0.40, "NEXT QUARTER EXECUTION", size_pt=14.0, bold=True, color_hex=blend_with_white(c2, 0.55), align=PP_ALIGN.CENTER, name="L3_cls_tag", ea_font=ea_f, latin_font=mono_f)
    add_box_text(slide, 1.26, 2.24, 10.80, 1.32, c_title, size_pt=40.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, name="L3_cls_title", ea_font=ea_f, latin_font=lat_f)
    add_box_text(slide, 1.26, 3.74, 10.80, 0.54, c_sub, size_pt=16.0, color_hex="#CBD5E1", align=PP_ALIGN.CENTER, name="L3_cls_sub", ea_font=ea_f, latin_font=lat_f)
    add_box_text(slide, 1.16, 5.56, 5.04, 0.60, author or "云帆经营分析部", size_pt=15.0, bold=True, color_hex=BENTO_INK, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_cls_l", ea_font=ea_f, latin_font=lat_f)
    add_box_text(slide, 7.13, 5.56, 5.04, 0.60, f"{affiliation} · {date_str}".strip(" ·"), size_pt=14.5, bold=True, color_hex=c1, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_cls_r", ea_font=ea_f, latin_font=lat_f)
    return True


# ---------------------------------------------------------------------------
# Header Chrome & Post-Pass Theme Styling for Content Slides (06 / 07 / 08)
# ---------------------------------------------------------------------------

def add_atelier_header(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette, total_slides: int) -> Optional[float]:
    variant = (spec.header_variant or "").strip()
    if variant not in ("glass_capsule", "morandi_journal", "bento_pills"):
        return None

    roles = pal.slide_roles()
    c1 = roles["c1"]
    ea_f, heading_ea, lat_f, mono_f = _atelier_fonts(deck)
    tabs_raw = (spec.nav_sections or ["总览", "架构", "实证", "展望"])[:6]
    active_idx = max(0, min(spec.active_nav_idx, len(tabs_raw) - 1))
    sec_heading = (spec.title or spec.section_name or "专题页").strip()

    if variant == "glass_capsule":
        _add_glass_card_pptx(slide, 0.44, 0.14, 12.45, 0.44, radius=0.45, alpha_val=84000, name="L2_hdr_pill")
        n_tabs = max(len(tabs_raw), 1)
        pill_w = min(2.00, 8.40 / n_tabs)
        for ti, raw_t in enumerate(tabs_raw):
            cn_lbl, _ = _split_bilingual(raw_t, ti)
            lbl_short = cn_lbl[:6]
            tx = 0.56 + ti * (pill_w + 0.08)
            if ti == active_idx:
                add_rounded_box(slide, tx, 0.20, pill_w, 0.32, fill_hex=c1, border_hex=None, radius=0.48, name=f"L2_hdr_pill_act_{ti}")
                add_box_text(slide, tx + 0.04, 0.20, pill_w - 0.08, 0.32, lbl_short, size_pt=11.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_nav_tab_{ti}", ea_font=ea_f, latin_font=lat_f)
            else:
                add_box_text(slide, tx + 0.04, 0.20, pill_w - 0.08, 0.32, lbl_short, size_pt=11.0, bold=False, color_hex=GLASS_TEXT_MUTED, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_nav_tab_{ti}", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 11.40, 0.20, 1.35, 0.32, f"{spec.slide_no:02d} / {total_slides:02d}", size_pt=11.0, bold=True, color_hex=c1, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE, name="L3_page_num", ea_font=ea_f, latin_font=mono_f)
        add_box_text(slide, 0.46, 0.60, 12.38, 0.38, sec_heading, size_pt=20.0, bold=True, color_hex=GLASS_TEXT_INK, name="L3_title", ea_font=ea_f, latin_font=lat_f)
        if not spec.layout_id.value.startswith("pdf_") and spec.takeaway:
            add_box_text(slide, 0.46, 0.98, 12.38, 0.25, spec.takeaway[:54], size_pt=14.0, color_hex=GLASS_TEXT_MUTED, name="L3_takeaway", ea_font=ea_f, latin_font=lat_f)
        return 1.16

    if variant == "morandi_journal":
        add_rect(slide, 0.46, 0.22, 0.14, 0.14, fill_hex=MORANDI_SAGE, name="L2_morandi_rule")
        add_line(slide, 0.46, 0.56, 12.87, 0.56, color_hex=MORANDI_RULE, width_pt=1.0)
        n_tabs = max(len(tabs_raw), 1)
        tab_w = min(2.05, 8.20 / n_tabs)
        for ti, raw_t in enumerate(tabs_raw):
            cn_lbl, _ = _split_bilingual(raw_t, ti)
            tx = 3.45 + ti * tab_w
            is_act = ti == active_idx
            if is_act:
                add_rect(slide, tx + 0.16, 0.53, tab_w - 0.32, 0.04, fill_hex=MORANDI_ROSE, name=f"L2_morandi_act_{ti}")
            add_box_text(slide, tx, 0.15, tab_w, 0.34, cn_lbl[:7], size_pt=11.0, bold=is_act, color_hex=MORANDI_INK if is_act else MORANDI_MUTED, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_nav_tab_{ti}", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 0.72, 0.15, 2.60, 0.34, (spec.eyebrow or "EDITORIAL")[:18], size_pt=14.0, bold=True, color_hex=MORANDI_TAUPE, anchor=MSO_ANCHOR.MIDDLE, name="L3_eyebrow", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, 11.75, 0.15, 1.12, 0.34, f"{spec.slide_no:02d} / {total_slides:02d}", size_pt=10.5, bold=True, color_hex=MORANDI_SAGE, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE, name="L3_page_num", ea_font=ea_f, latin_font=mono_f)
        add_box_text(slide, 0.46, 0.60, 12.40, 0.38, sec_heading, size_pt=20.5, bold=True, color_hex=MORANDI_INK, name="L3_title", ea_font=heading_ea, latin_font=lat_f)
        if not spec.layout_id.value.startswith("pdf_") and spec.takeaway:
            add_box_text(slide, 0.46, 0.98, 12.40, 0.25, spec.takeaway[:54], size_pt=14.0, color_hex=MORANDI_MUTED, name="L3_takeaway", ea_font=ea_f, latin_font=lat_f)
        return 1.16

    # bento_pills
    add_rounded_box(slide, 0.46, 0.14, 12.41, 0.44, fill_hex=BENTO_CARD, border_hex=BENTO_BORDER, border_pt=0.75, radius=0.40, name="L2_bento_hdr_bar")
    n_tabs = max(len(tabs_raw), 1)
    pill_w = min(2.05, 8.20 / n_tabs)
    for ti, raw_t in enumerate(tabs_raw):
        cn_lbl, _ = _split_bilingual(raw_t, ti)
        tx = 0.56 + ti * (pill_w + 0.08)
        if ti == active_idx:
            add_rounded_box(slide, tx, 0.20, pill_w, 0.32, fill_hex=BENTO_DARK, border_hex=None, radius=0.45, name=f"L2_bento_pill_act_{ti}")
            add_box_text(slide, tx + 0.04, 0.20, pill_w - 0.08, 0.32, cn_lbl[:6], size_pt=11.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_nav_tab_{ti}", ea_font=ea_f, latin_font=lat_f)
        else:
            add_box_text(slide, tx + 0.04, 0.20, pill_w - 0.08, 0.32, cn_lbl[:6], size_pt=11.0, bold=False, color_hex=BENTO_MUTED, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_nav_tab_{ti}", ea_font=ea_f, latin_font=lat_f)
    add_box_text(slide, 11.40, 0.20, 1.35, 0.32, f"P.{spec.slide_no:02d} / {total_slides:02d}", size_pt=11.0, bold=True, color_hex=c1, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE, name="L3_page_num", ea_font=ea_f, latin_font=mono_f)
    add_box_text(slide, 0.46, 0.60, 12.38, 0.38, sec_heading, size_pt=20.0, bold=True, color_hex=BENTO_INK, name="L3_title", ea_font=ea_f, latin_font=lat_f)
    if not spec.layout_id.value.startswith("pdf_") and spec.takeaway:
        add_box_text(slide, 0.46, 0.98, 12.38, 0.25, spec.takeaway[:54], size_pt=14.0, color_hex=BENTO_MUTED, name="L3_takeaway", ea_font=ea_f, latin_font=lat_f)
    return 1.16


def apply_atelier_slide_theme_pptx(slide, spec: SlideSpec, deck: DeckSpec, pal: ScientificPalette) -> None:
    """Post-process content slides built by v5/pdf layouts to inject 06/07/08 materials & typography."""
    theme = _apply_theme_canvas_bg(slide, deck, variant="content")
    if theme not in ATELIER_THEMES:
        return
    ea_f, heading_ea, lat_f, mono_f = _atelier_fonts(deck)

    for shp in slide.shapes:
        sname = (getattr(shp, "name", "") or "")
        if theme == "glassmorphism":
            # Make pure-white/card containers frosted at exact 84% opacity (<a:alpha val="84000"/>)
            if sname.startswith("L2_") and not any(k in sname for k in ("hdr_pill", "banner", "dot", "badge", "tab")):
                sp_pr = getattr(shp._element, "spPr", None)
                solid_fill = sp_pr.find(qn("a:solidFill")) if sp_pr is not None else None
                srgb = solid_fill.find(qn("a:srgbClr")) if solid_fill is not None else None
                cur_val = (srgb.get("val", "") if srgb is not None else "").upper()
                if cur_val in ("FFFFFF", "F8FAFC", "F9FAFB", "F2F4F7"):
                    _set_shape_fill_alpha(shp, "#FFFFFF", alpha_val=84000)
                    shp.line.color.rgb = _rgb("#FFFFFF")
                    shp.line.width = Pt(1.0)
        elif theme == "morandi_editorial":
            if sname == "L3_title" or sname.startswith("L3_toc_"):
                _set_shape_fonts_xml(shp, ea_font=heading_ea, latin_font=lat_f)
            elif sname.startswith("L2_") and getattr(shp, "line", None) is not None:
                sp_pr = getattr(shp._element, "spPr", None)
                solid_fill = sp_pr.find(qn("a:solidFill")) if sp_pr is not None else None
                srgb = solid_fill.find(qn("a:srgbClr")) if solid_fill is not None else None
                if srgb is not None and srgb.get("val", "").upper() == "FFFFFF":
                    shp.fill.fore_color.rgb = _rgb(MORANDI_CARD)
                    shp.line.color.rgb = _rgb(MORANDI_RULE)
        elif theme == "bento_grid":
            if "kpi" in sname.lower() or sname == "L3_page_num":
                _set_shape_fonts_xml(shp, ea_font=ea_f, latin_font=mono_f)
