"""High-Craft Atelier Visual Themes Renderer (1920x1080 Pillow) — Batch 1 (06 / 07 / 08).

Provides 1:1 visual parity with native python-pptx builders (`app.builder.theme_atelier`):
- 06 glassmorphism_lumen (`glassmorphism`): Luminous aurora mesh backdrop + 84% opacity (alpha=214)
  frosted glass cards with crisp 1px specular white rims + dark ink contrast.
- 07 morandi_atelier (`morandi_editorial`): Warm oat canvas (#F4F1EC), sage/dusty-rose/taupe
  editorial cuts, generous whitespace, and genuine Noto Serif SC headings.
- 08 bento_grid_pro (`bento_grid`): Cool mist grid (#F2F4F8), crisp rounded Bento tiles,
  high-contrast dark #141923 KPI anchor card, IBM Plex Mono numerals, status badges.
"""

from __future__ import annotations

from contextvars import ContextVar
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from ..figure_factory.palettes import ScientificPalette, blend_with_white, get_palette, hex_to_rgb
from ..schemas.deck_spec import CoverTemplateId, DeckSpec, SlideSpec
from ..builder.v5_covers import (
    _build_meta_items,
    _clean_div_title,
    _closing_fields,
    _cover_meta_fields,
    _deck_monogram,
    _parse_part_number,
    _resolve_affiliation,
)
from .v5_renderer import (
    _clean_section_heading,
    _draw_rounded_box,
    _draw_text_box,
    _px,
    _split_bilingual,
)
from ..disciplines import get_discipline


_CURRENT_ATELIER_THEME: ContextVar[str] = ContextVar("ATELIER_THEME", default="classic_white")

ATELIER_THEMES = frozenset({"glassmorphism", "morandi_editorial", "bento_grid"})
ATELIER_COVERS = frozenset({
    CoverTemplateId.cover_glass_aurora,
    CoverTemplateId.cover_morandi_editorial,
    CoverTemplateId.cover_bento_mosaic,
})

# Palette constants for Batch 1 Atelier styles
GLASS_TEXT_INK = "#0F172A"
GLASS_TEXT_MUTED = "#475569"
GLASS_CARD_ALPHA = 214  # 84% opacity (matches PPTX <a:alpha val="84000"/>)

MORANDI_BG = "#F4F1EC"
MORANDI_SAGE = "#7C8C7E"
MORANDI_ROSE = "#C2A69C"
MORANDI_TAUPE = "#9E8C7A"
MORANDI_INK = "#2B2D2F"
MORANDI_MUTED = "#6E6A64"
MORANDI_RULE = "#D6CFC5"
MORANDI_CARD = "#FBF9F6"

BENTO_BG = "#F2F4F8"
BENTO_CARD = "#FFFFFF"
BENTO_DARK = "#141923"
BENTO_BORDER = "#DCE2EC"
BENTO_INK = "#0F172A"
BENTO_MUTED = "#64748B"


def get_current_atelier_theme() -> str:
    return _CURRENT_ATELIER_THEME.get()


def set_current_atelier_theme(theme: str):
    return _CURRENT_ATELIER_THEME.set(theme)


def reset_current_atelier_theme(token) -> None:
    _CURRENT_ATELIER_THEME.reset(token)


def resolve_atelier_theme(deck: DeckSpec, spec: Optional[SlideSpec] = None) -> str:
    vt = (getattr(deck.meta, "visual_theme", "") or "").strip()
    if vt in ATELIER_THEMES:
        return vt
    tpl = getattr(deck.meta, "cover_template", None)
    if tpl == CoverTemplateId.cover_glass_aurora:
        return "glassmorphism"
    if tpl == CoverTemplateId.cover_morandi_editorial:
        return "morandi_editorial"
    if tpl == CoverTemplateId.cover_bento_mosaic:
        return "bento_grid"
    hv = (getattr(spec, "header_variant", "") or "") if spec else ""
    if hv == "glass_capsule":
        return "glassmorphism"
    if hv == "morandi_journal":
        return "morandi_editorial"
    if hv == "bento_pills":
        return "bento_grid"
    return "classic_white"


def _atelier_fonts(deck: DeckSpec) -> Tuple[str, str, str, str]:
    fonts = (deck.locked_standards.fonts if deck.locked_standards else None) or {}
    ea_f = fonts.get("ea", "Noto Sans SC")
    heading_ea = fonts.get("heading_ea", ea_f)
    lat_f = fonts.get("latin", "Inter")
    mono_f = fonts.get("mono", "IBM Plex Mono")
    return ea_f, heading_ea, lat_f, mono_f


def resolve_atelier_cover_cards(deck: DeckSpec, mono: str, date_str: str) -> Dict[str, str]:
    """Derive cover KPI/badge copy dynamically so demo brand copy never leaks onto user decks."""
    demo_id = (getattr(deck.meta, "demo_doc_id", "") or "").strip()
    is_demo = bool(getattr(deck.meta, "is_synthetic_demo", False))
    yr = next((p for p in (date_str or "").replace(".", " ").split() if len(p) == 4 and p.isdigit()), "2026")
    total_pg = max(1, len(deck.slides))

    if is_demo and demo_id == "demo_06_lumina_os3":
        return {
            "glass_badge": f"{mono} · LUMINA 3.0 ENGINE",
            "g_v1": "42 ms", "g_l1": "跨端状态首帧同步时延",
            "g_v2": "99.94%", "g_l2": "DAG 增量快照一致性",
            "g_v3": "ZERO COPY", "g_l3": "本地优先 · 84% 透叠规范",
            "bento_badge": f"{mono} · OVERVIEW",
            "b_dk_t": "CORE BENCHMARK", "b_dk_v": "42 ms", "b_dk_s": "跨端同步 · 零拷贝共享",
            "b_c1_v": str(total_pg), "b_c1_l": "架构演进与实证页",
            "b_c2_v": yr, "b_c2_l": "全链路协同发布",
            "morandi_brand": f"{mono}\n{yr}",
        }
    if is_demo and demo_id == "demo_08_yunfan_q4review":
        return {
            "glass_badge": f"{mono} · Q4 REVIEW",
            "g_v1": "+34.2%", "g_l1": "核心 ARR 同比增速",
            "g_v2": "118.4%", "g_l2": "净金额留存率 NDR",
            "g_v3": "78.6%", "g_l3": "综合毛利率与单位经济模型",
            "bento_badge": f"{mono} · Q4 REVIEW",
            "b_dk_t": "CORE ARR GROWTH", "b_dk_v": "+34.2%", "b_dk_s": "NDR 118.4% · 毛利率 78.6%",
            "b_c1_v": str(total_pg), "b_c1_l": "模块化议题页",
            "b_c2_v": "Q4", "b_c2_l": "全指标闭环复盘",
            "morandi_brand": f"{mono}\n{yr}",
        }
    if is_demo and demo_id == "demo_07_suyu_brand2026":
        return {
            "glass_badge": f"{mono} · BRAND STRATEGY",
            "g_v1": "45%", "g_l1": "敏感肌研发复购核心人群",
            "g_v2": "+48%", "g_l2": "旗舰微囊精华目标增速",
            "g_v3": yr, "g_l3": "东方植物活性萃取战略",
            "bento_badge": f"{mono} · STRATEGY GRID",
            "b_dk_t": "BRAND TARGET", "b_dk_v": "+48%", "b_dk_s": "核心人群渗透与心智复购",
            "b_c1_v": str(total_pg), "b_c1_l": "品牌策略与洞察页",
            "b_c2_v": yr, "b_c2_l": "年度产品矩阵路线",
            "morandi_brand": f"SUYU\n{yr}",
        }

    # User-authored or switched deck: extract dynamically from deck slides!
    found_kpis: List[Tuple[str, str]] = []
    for sl in deck.slides:
        for kp in (sl.kpis or []):
            if kp.value and kp.label and len(found_kpis) < 2:
                found_kpis.append((str(kp.value)[:10], str(kp.label)[:16]))
    v1, l1 = found_kpis[0] if len(found_kpis) >= 1 else (f"{total_pg} P", "结构化演示文稿页数")
    v2, l2 = found_kpis[1] if len(found_kpis) >= 2 else (deck.meta.scenario.value.upper()[:10], "多维度逻辑与实证表达")
    scen_tag = deck.meta.scenario.value.replace("_", " ").upper()[:18]
    return {
        "glass_badge": f"{mono} · {scen_tag}",
        "g_v1": v1, "g_l1": l1,
        "g_v2": v2, "g_l2": l2,
        "g_v3": yr, "g_l3": (deck.meta.affiliation or "核心观点与数据呈现")[:20],
        "bento_badge": f"{mono} · {scen_tag}",
        "b_dk_t": "KEY METRIC ANCHOR", "b_dk_v": v1, "b_dk_s": l1,
        "b_c1_v": str(total_pg), "b_c1_l": "全篇页数总览",
        "b_c2_v": yr, "b_c2_l": "主题与数据对齐",
        "morandi_brand": f"{mono}\n{yr}",
    }


def get_or_create_aurora_backdrop_png(cache_dir: Optional[Path] = None, variant: str = "content") -> Path:
    """Generate and cache a 1920x1080 luminous aurora mesh gradient PNG for glassmorphism slides."""
    root = cache_dir or (Path(__file__).resolve().parents[1] / "data" / "template_cache" / "atelier_assets")
    root.mkdir(parents=True, exist_ok=True)
    out_p = root / f"aurora_{variant}_v670.png"
    if out_p.is_file() and out_p.stat().st_size > 15000:
        return out_p

    w, h = 960, 540
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    xn = xx / float(w)
    yn = yy / float(h)

    base = np.zeros((h, w, 3), dtype=np.float32)
    base[:, :, 0] = 237.0
    base[:, :, 1] = 242.0
    base[:, :, 2] = 255.0

    if variant == "cover":
        blobs = [
            (0.16, 0.22, 0.28, (186.0, 206.0, 254.0), 0.78),
            (0.82, 0.18, 0.30, (214.0, 198.0, 255.0), 0.72),
            (0.55, 0.85, 0.34, (176.0, 232.0, 248.0), 0.70),
            (0.90, 0.76, 0.26, (206.0, 214.0, 255.0), 0.56),
        ]
    else:
        blobs = [
            (0.10, 0.14, 0.32, (202.0, 218.0, 254.0), 0.62),
            (0.88, 0.18, 0.30, (224.0, 210.0, 254.0), 0.58),
            (0.32, 0.90, 0.34, (194.0, 238.0, 250.0), 0.54),
            (0.84, 0.84, 0.28, (216.0, 224.0, 255.0), 0.45),
        ]

    for cx, cy, rad, col, strength in blobs:
        d2 = ((xn - cx) ** 2 + (yn - cy) ** 2) / (rad * rad)
        wgt = np.exp(-d2)[:, :, None] * strength
        target = np.array(col, dtype=np.float32)[None, None, :]
        base = base * (1.0 - wgt) + target * wgt

    arr = np.clip(base, 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, mode="RGB").resize((1920, 1080), Image.Resampling.BICUBIC)
    tmp = out_p.with_suffix(".tmp.png")
    img.save(str(tmp), format="PNG", optimize=True)
    tmp.replace(out_p)
    return out_p


def draw_glass_rounded_rect(
    canvas: Image.Image,
    l_in: float,
    t_in: float,
    w_in: float,
    h_in: float,
    *,
    radius: float = 0.08,
    alpha: int = GLASS_CARD_ALPHA,
    tint_hex: str = "#FFFFFF",
    border_hex: str = "#FFFFFF",
    border_alpha: int = 238,
    border_px: int = 2,
    shadow_alpha: int = 16,
    blur_px: int = 8,
) -> None:
    """Composite a 84% translucent frosted glass card with crisp white specular rim onto RGBA canvas."""
    x0, y0 = _px(l_in), _px(t_in)
    x1, y1 = _px(l_in + w_in), _px(t_in + h_in)
    rad = max(6, int(round(min(x1 - x0, y1 - y0) * radius)))
    pad = blur_px * 2 + 10
    bx0, by0 = max(0, x0 - pad), max(0, y0 - pad)
    bx1, by1 = min(1920, x1 + pad), min(1080, y1 + pad + 6)

    if shadow_alpha > 0:
        sh = Image.new("RGBA", (bx1 - bx0, by1 - by0), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        sd.rounded_rectangle(
            [x0 - bx0, y0 - by0 + 5, x1 - bx0, y1 - by0 + 5],
            radius=rad,
            fill=(30, 41, 82, shadow_alpha),
        )
        sh = sh.filter(ImageFilter.GaussianBlur(radius=blur_px))
        canvas.alpha_composite(sh, dest=(bx0, by0))

    card = Image.new("RGBA", (bx1 - bx0, by1 - by0), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    tr, tg, tb = hex_to_rgb(tint_hex)
    br, bg, bb = hex_to_rgb(border_hex)
    cd.rounded_rectangle(
        [x0 - bx0, y0 - by0, x1 - bx0, y1 - by0],
        radius=rad,
        fill=(tr, tg, tb, max(0, min(255, alpha))),
        outline=(br, bg, bb, max(0, min(255, border_alpha))) if border_px > 0 else None,
        width=border_px,
    )
    canvas.alpha_composite(card, dest=(bx0, by0))


def create_themed_content_canvas(deck: DeckSpec, pal: ScientificPalette, slide_no: int = 1) -> Image.Image:
    """Create the 1920x1080 themed background RGBA canvas for content slides."""
    theme = resolve_atelier_theme(deck)
    if theme == "glassmorphism":
        bg_p = get_or_create_aurora_backdrop_png(variant="content")
        with Image.open(bg_p) as im:
            return im.convert("RGBA")
    if theme == "morandi_editorial":
        r, g, b = hex_to_rgb(MORANDI_BG)
        canvas = Image.new("RGBA", (1920, 1080), (r, g, b, 255))
        draw = ImageDraw.Draw(canvas)
        # Subtle warm stone margin hairline at right bottom
        draw.rectangle([0, 0, _px(0.10), 1080], fill=(*hex_to_rgb(MORANDI_SAGE), 255))
        return canvas
    if theme == "bento_grid":
        r, g, b = hex_to_rgb(BENTO_BG)
        return Image.new("RGBA", (1920, 1080), (r, g, b, 255))
    return Image.new("RGBA", (1920, 1080), (255, 255, 255, 255))


def _resolve_footer_affil(deck: DeckSpec) -> str:
    aff = _resolve_affiliation(deck)
    return aff or "Academic Studio"


def render_themed_slide_chrome_l2(
    canvas: Image.Image,
    draw: ImageDraw.ImageDraw,
    spec: SlideSpec,
    deck: DeckSpec,
    pal: ScientificPalette,
    is_tlt: bool = False,
) -> None:
    """Apply subtle footer/border polish hook called from slide_renderer."""
    _ = is_tlt
    theme = resolve_atelier_theme(deck, spec)
    if theme == "morandi_editorial":
        draw.line([_px(0.46), _px(7.04), _px(12.87), _px(7.04)], fill=hex_to_rgb(MORANDI_RULE), width=1)
    elif theme == "bento_grid":
        draw.line([_px(0.46), _px(7.04), _px(12.87), _px(7.04)], fill=hex_to_rgb(BENTO_BORDER), width=1)


def render_atelier_header_l2(
    canvas: Image.Image,
    draw: ImageDraw.ImageDraw,
    spec: SlideSpec,
    deck: DeckSpec,
    pal: ScientificPalette,
    *,
    show_l2: bool = True,
    show_l3: bool = True,
) -> ImageDraw.ImageDraw:
    """Render top navigation & title chrome for 06/07/08 themes. Returns refreshed ImageDraw."""
    theme = resolve_atelier_theme(deck, spec)
    ea_f, heading_ea, lat_f, mono_f = _atelier_fonts(deck)
    roles = pal.slide_roles()
    c1, c2 = roles["c1"], roles["c2"]
    total = len(deck.slides)
    tabs_raw = (spec.nav_sections or ["总览", "架构", "实证", "展望"])[:6]
    active_idx = max(0, min(spec.active_nav_idx, len(tabs_raw) - 1))
    sec_heading = (spec.title or spec.section_name or "专题页").strip()

    if theme == "glassmorphism":
        if show_l2:
            draw_glass_rounded_rect(
                canvas, 0.44, 0.14, 12.45, 0.44,
                radius=0.45, alpha=214, tint_hex="#FFFFFF", border_hex="#FFFFFF", border_alpha=240, border_px=2, shadow_alpha=12, blur_px=6,
            )
            draw = ImageDraw.Draw(canvas)
        n_tabs = max(len(tabs_raw), 1)
        pill_area_w = 8.40
        pill_w = min(2.00, pill_area_w / n_tabs)
        for ti, raw_t in enumerate(tabs_raw):
            cn_lbl, _ = _split_bilingual(raw_t, ti)
            lbl_short = cn_lbl[:6]
            tx = 0.56 + ti * (pill_w + 0.08)
            if ti == active_idx:
                if show_l2:
                    _draw_rounded_box(draw, tx, 0.20, pill_w, 0.32, fill_hex=c1, border_hex=None, radius=0.48)
                if show_l3:
                    _draw_text_box(draw, tx + 0.04, 0.20, pill_w - 0.08, 0.32, lbl_short, size_pt=11.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
            else:
                if show_l3:
                    _draw_text_box(draw, tx + 0.04, 0.20, pill_w - 0.08, 0.32, lbl_short, size_pt=11.0, bold=False, color_hex=GLASS_TEXT_MUTED, align="center", ea_font=ea_f, latin_font=lat_f)
        if show_l3:
            _draw_text_box(draw, 11.40, 0.20, 1.35, 0.32, f"{spec.slide_no:02d} / {total:02d}", size_pt=11.0, bold=True, color_hex=c1, align="right", ea_font=ea_f, latin_font=mono_f)
            _draw_text_box(draw, 0.46, 0.60, 12.38, 0.38, sec_heading, size_pt=20.0, bold=True, color_hex=GLASS_TEXT_INK, ea_font=ea_f, latin_font=lat_f)
            if not spec.layout_id.value.startswith("pdf_") and spec.takeaway:
                _draw_text_box(draw, 0.46, 0.98, 12.38, 0.25, spec.takeaway[:54], size_pt=14.0, color_hex=GLASS_TEXT_MUTED, ea_font=ea_f, latin_font=lat_f)
        return draw

    if theme == "morandi_editorial":
        if show_l2:
            draw.rectangle([_px(0.46), _px(0.22), _px(0.60), _px(0.36)], fill=hex_to_rgb(MORANDI_SAGE))
            draw.line([_px(0.46), _px(0.56), _px(12.87), _px(0.56)], fill=hex_to_rgb(MORANDI_RULE), width=2)
        n_tabs = max(len(tabs_raw), 1)
        tab_w = min(2.05, 8.20 / n_tabs)
        for ti, raw_t in enumerate(tabs_raw):
            cn_lbl, _ = _split_bilingual(raw_t, ti)
            tx = 3.45 + ti * tab_w
            is_act = ti == active_idx
            if show_l2 and is_act:
                draw.rectangle([_px(tx + 0.16), _px(0.53), _px(tx + tab_w - 0.16), _px(0.57)], fill=hex_to_rgb(MORANDI_ROSE))
            if show_l3:
                _draw_text_box(draw, tx, 0.15, tab_w, 0.34, cn_lbl[:7], size_pt=11.0, bold=is_act, color_hex=MORANDI_INK if is_act else MORANDI_MUTED, align="center", ea_font=ea_f, latin_font=lat_f)
        if show_l3:
            _draw_text_box(draw, 0.72, 0.15, 2.60, 0.34, (spec.eyebrow or "EDITORIAL")[:18], size_pt=14.0, bold=True, color_hex=MORANDI_TAUPE, ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 11.75, 0.15, 1.12, 0.34, f"{spec.slide_no:02d} / {total:02d}", size_pt=10.5, bold=True, color_hex=MORANDI_SAGE, align="right", ea_font=ea_f, latin_font=mono_f)
            _draw_text_box(draw, 0.46, 0.60, 12.40, 0.38, sec_heading, size_pt=20.5, bold=True, color_hex=MORANDI_INK, ea_font=heading_ea, latin_font=lat_f)
            if not spec.layout_id.value.startswith("pdf_") and spec.takeaway:
                _draw_text_box(draw, 0.46, 0.98, 12.40, 0.25, spec.takeaway[:54], size_pt=14.0, color_hex=MORANDI_MUTED, ea_font=ea_f, latin_font=lat_f)
        return draw

    # bento_grid
    if show_l2:
        _draw_rounded_box(draw, 0.46, 0.14, 12.41, 0.44, fill_hex=BENTO_CARD, border_hex=BENTO_BORDER, border_px=1, radius=0.40)
    n_tabs = max(len(tabs_raw), 1)
    pill_w = min(2.05, 8.20 / n_tabs)
    for ti, raw_t in enumerate(tabs_raw):
        cn_lbl, _ = _split_bilingual(raw_t, ti)
        tx = 0.56 + ti * (pill_w + 0.08)
        if ti == active_idx:
            if show_l2:
                _draw_rounded_box(draw, tx, 0.20, pill_w, 0.32, fill_hex=BENTO_DARK, border_hex=None, radius=0.45)
            if show_l3:
                _draw_text_box(draw, tx + 0.04, 0.20, pill_w - 0.08, 0.32, cn_lbl[:6], size_pt=11.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
        else:
            if show_l3:
                _draw_text_box(draw, tx + 0.04, 0.20, pill_w - 0.08, 0.32, cn_lbl[:6], size_pt=11.0, bold=False, color_hex=BENTO_MUTED, align="center", ea_font=ea_f, latin_font=lat_f)
    if show_l3:
        _draw_text_box(draw, 11.40, 0.20, 1.35, 0.32, f"P.{spec.slide_no:02d} / {total:02d}", size_pt=11.0, bold=True, color_hex=c1, align="right", ea_font=ea_f, latin_font=mono_f)
        _draw_text_box(draw, 0.46, 0.60, 12.38, 0.38, sec_heading, size_pt=20.0, bold=True, color_hex=BENTO_INK, ea_font=ea_f, latin_font=lat_f)
        if not spec.layout_id.value.startswith("pdf_") and spec.takeaway:
            _draw_text_box(draw, 0.46, 0.98, 12.38, 0.25, spec.takeaway[:54], size_pt=14.0, color_hex=BENTO_MUTED, ea_font=ea_f, latin_font=lat_f)
    return draw


# ---------------------------------------------------------------------------
# Cover Renderers (06 / 07 / 08)
# ---------------------------------------------------------------------------

def render_atelier_cover_preview(
    spec: SlideSpec,
    deck: DeckSpec,
    output_png: Path | str,
    layers: Sequence[str] = ("L1", "L2", "L3"),
) -> Optional[Path]:
    theme = resolve_atelier_theme(deck, spec)
    if theme not in ATELIER_THEMES:
        return None

    pal: ScientificPalette = get_palette(deck.meta.palette_id)
    roles = pal.slide_roles()
    c1, c2 = roles["c1"], roles["c2"]
    ea_f, heading_ea, lat_f, mono_f = _atelier_fonts(deck)
    title, subtitle, author, affiliation, advisor, date_str = _cover_meta_fields(spec, deck)
    disc = get_discipline(getattr(deck.meta, "discipline", None))
    mono = _deck_monogram(deck, disc)
    cards = resolve_atelier_cover_cards(deck, mono, date_str)
    show_l2, show_l3 = "L2" in layers, "L3" in layers

    if theme == "glassmorphism":
        bg_p = get_or_create_aurora_backdrop_png(variant="cover")
        with Image.open(bg_p) as im:
            canvas = im.convert("RGBA")
        if show_l2:
            draw_glass_rounded_rect(
                canvas, 0.68, 0.88, 8.20, 5.74,
                radius=0.05, alpha=GLASS_CARD_ALPHA, tint_hex="#FFFFFF", border_hex="#FFFFFF", border_alpha=245, border_px=2, shadow_alpha=20, blur_px=12,
            )
            draw_glass_rounded_rect(
                canvas, 9.18, 0.88, 3.46, 1.72,
                radius=0.09, alpha=GLASS_CARD_ALPHA, tint_hex="#FFFFFF", border_hex="#FFFFFF", border_alpha=240, border_px=2, shadow_alpha=14, blur_px=8,
            )
            draw_glass_rounded_rect(
                canvas, 9.18, 2.84, 3.46, 1.72,
                radius=0.09, alpha=GLASS_CARD_ALPHA, tint_hex="#FFFFFF", border_hex="#FFFFFF", border_alpha=240, border_px=2, shadow_alpha=14, blur_px=8,
            )
            draw_glass_rounded_rect(
                canvas, 9.18, 4.80, 3.46, 1.82,
                radius=0.09, alpha=GLASS_CARD_ALPHA, tint_hex="#EEF2FF", border_hex="#FFFFFF", border_alpha=240, border_px=2, shadow_alpha=14, blur_px=8,
            )
        draw = ImageDraw.Draw(canvas)
        if show_l2:
            _draw_rounded_box(draw, 1.06, 1.32, 4.10, 0.46, fill_hex=c1, border_hex=None, radius=0.50)
            _draw_rounded_box(draw, 1.06, 5.52, 7.42, 0.03, fill_hex=blend_with_white(c1, 0.62), border_hex=None, radius=0.0)
        if show_l3:
            _draw_text_box(draw, 1.12, 1.32, 3.98, 0.46, cards["glass_badge"], size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=mono_f)
            _draw_text_box(draw, 1.06, 2.02, 7.45, 2.15, title, size_pt=34.0 if len(title) > 18 else 38.0, bold=True, color_hex=GLASS_TEXT_INK, line_spacing=1.18, ea_font=ea_f, latin_font=lat_f)
            if subtitle:
                _draw_text_box(draw, 1.06, 4.26, 7.45, 0.96, subtitle, size_pt=15.5, color_hex=GLASS_TEXT_MUTED, line_spacing=1.30, ea_font=ea_f, latin_font=lat_f)
            meta_line = "  |  ".join([x for x in (author, affiliation, date_str) if x])
            _draw_text_box(draw, 1.06, 5.74, 7.45, 0.50, meta_line, size_pt=14.0, bold=True, color_hex=c1, ea_font=ea_f, latin_font=lat_f)

            # Floating right glass metric tiles
            _draw_text_box(draw, 9.48, 1.12, 2.86, 0.72, cards["g_v1"], size_pt=32.0, bold=True, color_hex=c1, ea_font=ea_f, latin_font=mono_f)
            _draw_text_box(draw, 9.48, 1.88, 2.86, 0.44, cards["g_l1"], size_pt=14.0, color_hex=GLASS_TEXT_MUTED, ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 9.48, 3.08, 2.86, 0.72, cards["g_v2"], size_pt=32.0, bold=True, color_hex=c2, ea_font=ea_f, latin_font=mono_f)
            _draw_text_box(draw, 9.48, 3.84, 2.86, 0.44, cards["g_l2"], size_pt=14.0, color_hex=GLASS_TEXT_MUTED, ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 9.48, 5.06, 2.86, 0.64, cards["g_v3"], size_pt=22.0, bold=True, color_hex=GLASS_TEXT_INK, ea_font=ea_f, latin_font=mono_f)
            _draw_text_box(draw, 9.48, 5.76, 2.86, 0.56, cards["g_l3"], size_pt=14.0, color_hex=c1, ea_font=ea_f, latin_font=lat_f)

    elif theme == "morandi_editorial":
        canvas = Image.new("RGBA", (1920, 1080), (*hex_to_rgb(MORANDI_BG), 255))
        draw = ImageDraw.Draw(canvas)
        if show_l2:
            # Left editorial sage cut
            draw.rectangle([0, 0, _px(4.20), 1080], fill=hex_to_rgb(MORANDI_SAGE))
            # Dusty rose architectural overlapping rectangle + delicate cream arch
            draw.rectangle([_px(3.38), _px(4.56), _px(4.92), _px(6.62)], fill=hex_to_rgb(MORANDI_ROSE))
            draw.ellipse([_px(0.95), _px(1.22), _px(3.25), _px(3.52)], outline=hex_to_rgb(MORANDI_BG), width=3)
            draw.line([_px(5.48), _px(1.26), _px(12.42), _px(1.26)], fill=hex_to_rgb(MORANDI_RULE), width=2)
            draw.line([_px(5.48), _px(5.68), _px(12.42), _px(5.68)], fill=hex_to_rgb(MORANDI_RULE), width=2)
        if show_l3:
            _draw_text_box(draw, 0.95, 1.98, 2.30, 0.80, mono, size_pt=30.0, bold=True, color_hex=MORANDI_BG, align="center", ea_font=heading_ea, latin_font=lat_f)
            _draw_text_box(draw, 0.55, 5.95, 2.65, 0.90, "2026\nEDITION", size_pt=18.0, bold=True, color_hex=MORANDI_BG, align="left", line_spacing=1.20, ea_font=ea_f, latin_font=mono_f)
            _draw_text_box(draw, 5.48, 0.76, 6.94, 0.38, "BRAND STRATEGY & ARCHITECTURE", size_pt=14.0, bold=True, color_hex=MORANDI_TAUPE, ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 5.48, 1.76, 6.94, 2.24, title, size_pt=34.0 if len(title) > 16 else 38.0, bold=True, color_hex=MORANDI_INK, line_spacing=1.22, ea_font=heading_ea, latin_font=lat_f)
            if subtitle:
                _draw_text_box(draw, 5.48, 4.18, 6.94, 1.05, subtitle, size_pt=15.5, color_hex=MORANDI_MUTED, line_spacing=1.35, ea_font=ea_f, latin_font=lat_f)
            meta_line = "  ·  ".join([x for x in (author, affiliation, date_str) if x])
            _draw_text_box(draw, 5.48, 5.96, 6.94, 0.52, meta_line, size_pt=14.0, bold=True, color_hex=MORANDI_SAGE, ea_font=ea_f, latin_font=lat_f)

    else:
        # bento_grid
        canvas = Image.new("RGBA", (1920, 1080), (*hex_to_rgb(BENTO_BG), 255))
        draw = ImageDraw.Draw(canvas)
        if show_l2:
            # Main left white bento hero card
            _draw_rounded_box(draw, 0.54, 0.58, 7.82, 4.92, fill_hex=BENTO_CARD, border_hex=BENTO_BORDER, border_px=2, radius=0.05)
            # Bottom-left metadata bento strip
            _draw_rounded_box(draw, 0.54, 5.74, 7.82, 1.18, fill_hex=BENTO_CARD, border_hex=BENTO_BORDER, border_px=2, radius=0.14)
            # Top-right Dark KPI anchor bento card
            _draw_rounded_box(draw, 8.62, 0.58, 4.17, 3.06, fill_hex=BENTO_DARK, border_hex=None, radius=0.07)
            # Middle-right accent card
            _draw_rounded_box(draw, 8.62, 3.88, 2.00, 3.04, fill_hex=c1, border_hex=None, radius=0.09)
            _draw_rounded_box(draw, 10.82, 3.88, 1.97, 3.04, fill_hex=BENTO_CARD, border_hex=BENTO_BORDER, border_px=2, radius=0.09)
            _draw_rounded_box(draw, 0.94, 1.02, 3.45, 0.44, fill_hex=blend_with_white(c1, 0.88), border_hex=None, radius=0.45)
        if show_l3:
            _draw_text_box(draw, 1.00, 1.02, 3.33, 0.44, cards["bento_badge"], size_pt=14.0, bold=True, color_hex=c1, align="center", ea_font=ea_f, latin_font=mono_f)
            _draw_text_box(draw, 0.94, 1.72, 7.02, 2.15, title, size_pt=34.0 if len(title) > 16 else 38.0, bold=True, color_hex=BENTO_INK, line_spacing=1.18, ea_font=ea_f, latin_font=lat_f)
            if subtitle:
                _draw_text_box(draw, 0.94, 4.02, 7.02, 1.08, subtitle, size_pt=15.0, color_hex=BENTO_MUTED, line_spacing=1.32, ea_font=ea_f, latin_font=lat_f)
            meta_line = "   |   ".join([x for x in (author, affiliation, date_str) if x])
            _draw_text_box(draw, 0.94, 6.02, 7.02, 0.60, meta_line, size_pt=14.0, bold=True, color_hex=BENTO_INK, ea_font=ea_f, latin_font=lat_f)

            _draw_text_box(draw, 8.94, 0.90, 3.55, 0.38, cards["b_dk_t"], size_pt=14.0, bold=True, color_hex=blend_with_white(c2, 0.55), ea_font=ea_f, latin_font=mono_f)
            _draw_text_box(draw, 8.94, 1.44, 3.55, 1.05, cards["b_dk_v"], size_pt=42.0 if len(cards["b_dk_v"]) <= 7 else 32.0, bold=True, color_hex="#FFFFFF", ea_font=ea_f, latin_font=mono_f)
            _draw_text_box(draw, 8.94, 2.74, 3.55, 0.56, cards["b_dk_s"], size_pt=14.0, color_hex="#CBD5E1", ea_font=ea_f, latin_font=lat_f)

            _draw_text_box(draw, 8.82, 4.30, 1.60, 0.92, cards["b_c1_v"], size_pt=42.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=mono_f)
            _draw_text_box(draw, 8.82, 5.42, 1.60, 0.85, cards["b_c1_l"], size_pt=14.0, bold=True, color_hex="#E2E8F0", align="center", ea_font=ea_f, latin_font=lat_f)

            _draw_text_box(draw, 11.00, 4.30, 1.60, 0.92, cards["b_c2_v"], size_pt=38.0, bold=True, color_hex=c1, align="center", ea_font=ea_f, latin_font=mono_f)
            _draw_text_box(draw, 11.00, 5.42, 1.60, 0.85, cards["b_c2_l"], size_pt=14.0, bold=True, color_hex=BENTO_MUTED, align="center", ea_font=ea_f, latin_font=lat_f)

    out_p = Path(output_png)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(str(out_p), format="PNG")
    return out_p


# ---------------------------------------------------------------------------
# TOC Renderers (06 / 07 / 08)
# ---------------------------------------------------------------------------

def render_atelier_toc_preview(
    spec: SlideSpec,
    deck: DeckSpec,
    output_png: Path | str,
    layers: Sequence[str] = ("L1", "L2", "L3"),
) -> Optional[Path]:
    theme = resolve_atelier_theme(deck, spec)
    if theme not in ATELIER_THEMES:
        return None

    pal = get_palette(deck.meta.palette_id)
    roles = pal.slide_roles()
    c1, c2 = roles["c1"], roles["c2"]
    ea_f, heading_ea, lat_f, mono_f = _atelier_fonts(deck)
    show_l2, show_l3 = "L2" in layers, "L3" in layers
    items = (spec.toc_items or ["01 核心议题|Part 01", "02 方案设计|Part 02", "03 实验实证|Part 03", "04 总结展望|Part 04"])[:4]
    from ..builder.v5_layouts import _resolve_toc_page_numbers
    toc_pages = _resolve_toc_page_numbers(deck, items)

    if theme == "glassmorphism":
        canvas = create_themed_content_canvas(deck, pal, spec.slide_no)
        if show_l2:
            draw_glass_rounded_rect(canvas, 0.58, 0.72, 3.68, 6.06, radius=0.06, alpha=GLASS_CARD_ALPHA)
            for idx in range(len(items)):
                ry = 0.72 + idx * 1.56
                draw_glass_rounded_rect(canvas, 4.54, ry, 8.20, 1.34, radius=0.10, alpha=GLASS_CARD_ALPHA)
        draw = ImageDraw.Draw(canvas)
        if show_l3:
            _draw_text_box(draw, 0.88, 1.25, 3.08, 0.42, "AGENDA · 04 MODULES", size_pt=14.0, bold=True, color_hex=c1, ea_font=ea_f, latin_font=mono_f)
            _draw_text_box(draw, 0.88, 1.80, 3.08, 1.12, "目录总览", size_pt=38.0, bold=True, color_hex=GLASS_TEXT_INK, ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 0.88, 3.22, 3.08, 1.30, spec.takeaway or "按架构演进—协同协议—实证基准—路线落地依次展开", size_pt=14.5, color_hex=GLASS_TEXT_MUTED, line_spacing=1.35, ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 0.88, 5.82, 3.08, 0.50, _resolve_footer_affil(deck), size_pt=14.0, bold=True, color_hex=c1, ea_font=ea_f, latin_font=lat_f)

        for idx, raw in enumerate(items):
            ry = 0.72 + idx * 1.56
            cn, en = _split_bilingual(raw, idx)
            pg_no = toc_pages[idx] if idx < len(toc_pages) else (idx + 3)
            if show_l2:
                _draw_rounded_box(draw, 4.84, ry + 0.30, 0.74, 0.74, fill_hex=c1 if idx % 2 == 0 else c2, border_hex=None, radius=0.28)
            if show_l3:
                _draw_text_box(draw, 4.84, ry + 0.30, 0.74, 0.74, f"{idx+1:02d}", size_pt=20.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=mono_f)
                _draw_text_box(draw, 5.82, ry + 0.24, 5.40, 0.48, cn, size_pt=20.0, bold=True, color_hex=GLASS_TEXT_INK, ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 5.82, ry + 0.74, 5.40, 0.36, en, size_pt=14.0, color_hex=GLASS_TEXT_MUTED, ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 11.38, ry + 0.44, 1.05, 0.44, f"P.{pg_no:02d}", size_pt=14.0, bold=True, color_hex=c1, align="right", ea_font=ea_f, latin_font=mono_f)

    elif theme == "morandi_editorial":
        canvas = create_themed_content_canvas(deck, pal, spec.slide_no)
        draw = ImageDraw.Draw(canvas)
        if show_l2:
            draw.rectangle([_px(0.56), _px(0.72), _px(4.10), _px(6.78)], fill=hex_to_rgb(MORANDI_CARD), outline=hex_to_rgb(MORANDI_RULE), width=2)
            draw.rectangle([_px(0.56), _px(0.72), _px(4.10), _px(1.52)], fill=hex_to_rgb(MORANDI_SAGE))
        if show_l3:
            _draw_text_box(draw, 0.84, 0.88, 3.00, 0.50, "CONTENTS", size_pt=14.0, bold=True, color_hex=MORANDI_BG, ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 0.84, 2.02, 3.00, 1.15, "全案目录", size_pt=36.0, bold=True, color_hex=MORANDI_INK, ea_font=heading_ea, latin_font=lat_f)
            _draw_text_box(draw, 0.84, 3.40, 3.00, 1.50, spec.takeaway or "低饱和莫兰迪视觉秩序与品牌策略演进路径", size_pt=14.5, color_hex=MORANDI_MUTED, line_spacing=1.40, ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 0.84, 5.98, 3.00, 0.44, _resolve_footer_affil(deck), size_pt=14.0, bold=True, color_hex=MORANDI_TAUPE, ea_font=ea_f, latin_font=lat_f)

        for idx, raw in enumerate(items):
            ry = 0.84 + idx * 1.54
            cn, en = _split_bilingual(raw, idx)
            pg_no = toc_pages[idx] if idx < len(toc_pages) else (idx + 3)
            if show_l2:
                draw.line([_px(4.65), _px(ry + 1.28), _px(12.68), _px(ry + 1.28)], fill=hex_to_rgb(MORANDI_RULE), width=2)
            if show_l3:
                _draw_text_box(draw, 4.65, ry + 0.14, 1.00, 0.90, f"{idx+1:02d}", size_pt=32.0, bold=True, color_hex=MORANDI_ROSE if idx % 2 else MORANDI_SAGE, ea_font=heading_ea, latin_font=lat_f)
                _draw_text_box(draw, 5.75, ry + 0.16, 5.65, 0.54, cn, size_pt=21.0, bold=True, color_hex=MORANDI_INK, ea_font=heading_ea, latin_font=lat_f)
                _draw_text_box(draw, 5.75, ry + 0.72, 5.65, 0.40, en, size_pt=14.0, color_hex=MORANDI_MUTED, ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, 11.55, ry + 0.36, 1.12, 0.42, f"P.{pg_no:02d}", size_pt=14.0, bold=True, color_hex=MORANDI_TAUPE, align="right", ea_font=ea_f, latin_font=mono_f)

    else:
        # bento_grid: Dark left bento column + 2x2 crisp right Bento tiles
        canvas = create_themed_content_canvas(deck, pal, spec.slide_no)
        draw = ImageDraw.Draw(canvas)
        if show_l2:
            _draw_rounded_box(draw, 0.54, 0.64, 3.74, 6.22, fill_hex=BENTO_DARK, border_hex=None, radius=0.06)
        if show_l3:
            _draw_text_box(draw, 0.86, 1.04, 3.10, 0.36, "NAVIGATION GRID", size_pt=14.0, bold=True, color_hex=blend_with_white(c2, 0.55), ea_font=ea_f, latin_font=mono_f)
            _draw_text_box(draw, 0.86, 1.60, 3.10, 1.05, "报告目录", size_pt=36.0, bold=True, color_hex="#FFFFFF", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 0.86, 2.94, 3.10, 1.45, spec.takeaway or "四大经营模块按目标—归因—效率—落地网格化组织", size_pt=14.5, color_hex="#CBD5E1", line_spacing=1.35, ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 0.86, 5.95, 3.10, 0.46, _resolve_footer_affil(deck), size_pt=14.0, bold=True, color_hex="#94A3B8", ea_font=ea_f, latin_font=lat_f)

        coords = [(4.56, 0.64), (8.78, 0.64), (4.56, 3.88), (8.78, 3.88)]
        for idx, raw in enumerate(items):
            bx, by = coords[idx]
            bw, bh = 3.98, 2.98
            cn, en = _split_bilingual(raw, idx)
            pg_no = toc_pages[idx] if idx < len(toc_pages) else (idx + 3)
            if show_l2:
                _draw_rounded_box(draw, bx, by, bw, bh, fill_hex=BENTO_CARD, border_hex=BENTO_BORDER, border_px=2, radius=0.07)
                _draw_rounded_box(draw, bx + 0.30, by + 0.30, 1.16, 0.44, fill_hex=blend_with_white(c1, 0.88) if idx % 2 == 0 else blend_with_white(c2, 0.86), border_hex=None, radius=0.35)
            if show_l3:
                _draw_text_box(draw, bx + 0.30, by + 0.30, 1.16, 0.44, f"PART {idx+1:02d}", size_pt=14.0, bold=True, color_hex=c1 if idx % 2 == 0 else c2, align="center", ea_font=ea_f, latin_font=mono_f)
                _draw_text_box(draw, bx + 2.76, by + 0.30, 0.94, 0.44, f"P.{pg_no:02d}", size_pt=14.0, bold=True, color_hex=BENTO_MUTED, align="right", ea_font=ea_f, latin_font=mono_f)
                _draw_text_box(draw, bx + 0.30, by + 1.10, bw - 0.60, 0.92, cn, size_pt=21.0, bold=True, color_hex=BENTO_INK, line_spacing=1.22, ea_font=ea_f, latin_font=lat_f)
                _draw_text_box(draw, bx + 0.30, by + 2.14, bw - 0.60, 0.44, en, size_pt=14.0, color_hex=BENTO_MUTED, ea_font=ea_f, latin_font=lat_f)

    out_p = Path(output_png)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(str(out_p), format="PNG")
    return out_p


# ---------------------------------------------------------------------------
# Divider & Closing Renderers (06 / 07 / 08)
# ---------------------------------------------------------------------------

def render_atelier_divider_preview(
    spec: SlideSpec,
    deck: DeckSpec,
    output_png: Path | str,
    layers: Sequence[str] = ("L1", "L2", "L3"),
) -> Optional[Path]:
    theme = resolve_atelier_theme(deck, spec)
    if theme not in ATELIER_THEMES:
        return None

    pal = get_palette(deck.meta.palette_id)
    roles = pal.slide_roles()
    c1, c2 = roles["c1"], roles["c2"]
    ea_f, heading_ea, lat_f, mono_f = _atelier_fonts(deck)
    p_num = _parse_part_number(spec)
    num_str = f"{p_num:02d}"
    clean_t = _clean_div_title(spec.title)
    sub_txt = (spec.takeaway or "").strip() or f"PART {num_str}"
    show_l2, show_l3 = "L2" in layers, "L3" in layers

    if theme == "glassmorphism":
        canvas = create_themed_content_canvas(deck, pal, spec.slide_no)
        if show_l2:
            draw_glass_rounded_rect(canvas, 1.56, 1.56, 10.21, 4.38, radius=0.06, alpha=GLASS_CARD_ALPHA, blur_px=12)
        draw = ImageDraw.Draw(canvas)
        if show_l2:
            _draw_rounded_box(draw, 5.46, 2.02, 2.41, 0.44, fill_hex=c1, border_hex=None, radius=0.45)
        if show_l3:
            _draw_text_box(draw, 5.46, 2.02, 2.41, 0.44, f"PART · {num_str}", size_pt=14.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=mono_f)
            _draw_text_box(draw, 2.00, 2.84, 9.33, 1.30, clean_t, size_pt=38.0, bold=True, color_hex=GLASS_TEXT_INK, align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 2.20, 4.38, 8.93, 0.54, sub_txt, size_pt=16.0, color_hex=GLASS_TEXT_MUTED, align="center", ea_font=ea_f, latin_font=lat_f)

    elif theme == "morandi_editorial":
        block_col = (MORANDI_SAGE, MORANDI_ROSE, MORANDI_TAUPE, MORANDI_SAGE)[(p_num - 1) % 4]
        canvas = create_themed_content_canvas(deck, pal, spec.slide_no)
        draw = ImageDraw.Draw(canvas)
        if show_l2:
            draw.rectangle([0, 0, _px(4.75), 1080], fill=hex_to_rgb(block_col))
            draw.line([_px(5.48), _px(4.32), _px(12.40), _px(4.32)], fill=hex_to_rgb(MORANDI_RULE), width=2)
        if show_l3:
            _draw_text_box(draw, 0.60, 2.40, 3.55, 2.10, num_str, size_pt=108.0, bold=True, color_hex=MORANDI_BG, align="center", ea_font=heading_ea, latin_font=lat_f)
            _draw_text_box(draw, 5.48, 2.05, 6.92, 0.42, f"CHAPTER {num_str}", size_pt=14.0, bold=True, color_hex=MORANDI_TAUPE, ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 5.48, 2.66, 6.92, 1.36, clean_t, size_pt=38.0, bold=True, color_hex=MORANDI_INK, ea_font=heading_ea, latin_font=lat_f)
            _draw_text_box(draw, 5.48, 4.58, 6.92, 0.64, sub_txt, size_pt=16.0, color_hex=MORANDI_MUTED, ea_font=ea_f, latin_font=lat_f)

    else:
        # bento_grid
        canvas = create_themed_content_canvas(deck, pal, spec.slide_no)
        draw = ImageDraw.Draw(canvas)
        if show_l2:
            _draw_rounded_box(draw, 0.64, 0.86, 12.05, 3.68, fill_hex=BENTO_DARK, border_hex=None, radius=0.06)
            _draw_rounded_box(draw, 0.64, 4.82, 3.82, 1.82, fill_hex=BENTO_CARD, border_hex=BENTO_BORDER, border_px=2, radius=0.09)
            _draw_rounded_box(draw, 4.75, 4.82, 3.82, 1.82, fill_hex=BENTO_CARD, border_hex=BENTO_BORDER, border_px=2, radius=0.09)
            _draw_rounded_box(draw, 8.87, 4.82, 3.82, 1.82, fill_hex=c1, border_hex=None, radius=0.09)
        if show_l3:
            _draw_text_box(draw, 1.06, 1.24, 3.00, 0.40, f"SECTION {num_str}", size_pt=14.0, bold=True, color_hex=blend_with_white(c2, 0.55), ea_font=ea_f, latin_font=mono_f)
            _draw_text_box(draw, 1.06, 1.92, 11.20, 1.20, clean_t, size_pt=38.0, bold=True, color_hex="#FFFFFF", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 1.06, 3.36, 11.20, 0.52, sub_txt, size_pt=16.0, color_hex="#CBD5E1", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 0.92, 5.20, 3.26, 0.42, "DATA DRIVEN", size_pt=14.0, bold=True, color_hex=c1, ea_font=ea_f, latin_font=mono_f)
            _draw_text_box(draw, 0.92, 5.72, 3.26, 0.56, "核心指标统一对齐", size_pt=15.0, bold=True, color_hex=BENTO_INK, ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 5.03, 5.20, 3.26, 0.42, "MODULAR GRID", size_pt=14.0, bold=True, color_hex=c2, ea_font=ea_f, latin_font=mono_f)
            _draw_text_box(draw, 5.03, 5.72, 3.26, 0.56, "分级对比与根因归属", size_pt=15.0, bold=True, color_hex=BENTO_INK, ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 9.15, 5.20, 3.26, 0.42, "ACTIONABLE", size_pt=14.0, bold=True, color_hex="#E2E8F0", ea_font=ea_f, latin_font=mono_f)
            _draw_text_box(draw, 9.15, 5.72, 3.26, 0.56, "闭环里程碑可追踪", size_pt=15.0, bold=True, color_hex="#FFFFFF", ea_font=ea_f, latin_font=lat_f)

    out_p = Path(output_png)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(str(out_p), format="PNG")
    return out_p


def render_atelier_closing_preview(
    spec: SlideSpec,
    deck: DeckSpec,
    output_png: Path | str,
    layers: Sequence[str] = ("L1", "L2", "L3"),
) -> Optional[Path]:
    theme = resolve_atelier_theme(deck, spec)
    if theme not in ATELIER_THEMES:
        return None

    pal = get_palette(deck.meta.palette_id)
    roles = pal.slide_roles()
    c1, c2 = roles["c1"], roles["c2"]
    ea_f, heading_ea, lat_f, mono_f = _atelier_fonts(deck)
    c_title, c_sub, author, affiliation, advisor, date_str = _closing_fields(spec, deck)
    meta_items = [lbl for _, lbl in _build_meta_items(author, advisor, "", date_str)]
    if affiliation:
        meta_items.append(affiliation)
    show_l2, show_l3 = "L2" in layers, "L3" in layers

    if theme == "glassmorphism":
        bg_p = get_or_create_aurora_backdrop_png(variant="cover")
        with Image.open(bg_p) as im:
            canvas = im.convert("RGBA")
        if show_l2:
            draw_glass_rounded_rect(canvas, 1.36, 1.48, 10.61, 4.54, radius=0.06, alpha=GLASS_CARD_ALPHA, blur_px=12)
        draw = ImageDraw.Draw(canvas)
        if show_l3:
            _draw_text_box(draw, 2.00, 1.98, 9.33, 0.42, "THANK YOU · Q&A", size_pt=14.0, bold=True, color_hex=c1, align="center", ea_font=ea_f, latin_font=mono_f)
            _draw_text_box(draw, 1.80, 2.58, 9.73, 1.30, c_title, size_pt=40.0, bold=True, color_hex=GLASS_TEXT_INK, align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 2.00, 4.02, 9.33, 0.62, c_sub, size_pt=16.0, color_hex=GLASS_TEXT_MUTED, align="center", ea_font=ea_f, latin_font=lat_f)
            if meta_items:
                _draw_text_box(draw, 2.00, 4.96, 9.33, 0.48, "  ·  ".join(meta_items[:3]), size_pt=14.0, bold=True, color_hex=c1, align="center", ea_font=ea_f, latin_font=lat_f)

    elif theme == "morandi_editorial":
        disc_c = get_discipline(getattr(deck.meta, "discipline", None))
        cards_cls = resolve_atelier_cover_cards(deck, _deck_monogram(deck, disc_c), date_str)
        canvas = create_themed_content_canvas(deck, pal, spec.slide_no)
        draw = ImageDraw.Draw(canvas)
        if show_l2:
            draw.rectangle([_px(9.10), 0, 1920, 1080], fill=hex_to_rgb(MORANDI_SAGE))
            draw.line([_px(1.10), _px(4.78), _px(8.20), _px(4.78)], fill=hex_to_rgb(MORANDI_RULE), width=2)
        if show_l3:
            _draw_text_box(draw, 1.10, 1.95, 7.20, 0.42, "CLOSING REMARKS", size_pt=14.0, bold=True, color_hex=MORANDI_TAUPE, ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 1.10, 2.54, 7.20, 1.48, c_title, size_pt=40.0, bold=True, color_hex=MORANDI_INK, ea_font=heading_ea, latin_font=lat_f)
            _draw_text_box(draw, 1.10, 5.06, 7.20, 0.60, c_sub, size_pt=16.0, color_hex=MORANDI_MUTED, ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 1.10, 5.92, 7.20, 0.44, "  ·  ".join(meta_items[:3]), size_pt=14.0, bold=True, color_hex=MORANDI_SAGE, ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 9.45, 3.15, 3.40, 1.20, cards_cls["morandi_brand"], size_pt=34.0, bold=True, color_hex=MORANDI_BG, align="center", line_spacing=1.18, ea_font=heading_ea, latin_font=lat_f)

    else:
        # bento_grid
        canvas = create_themed_content_canvas(deck, pal, spec.slide_no)
        draw = ImageDraw.Draw(canvas)
        if show_l2:
            _draw_rounded_box(draw, 0.84, 1.04, 11.65, 3.92, fill_hex=BENTO_DARK, border_hex=None, radius=0.06)
            _draw_rounded_box(draw, 0.84, 5.24, 5.68, 1.24, fill_hex=BENTO_CARD, border_hex=BENTO_BORDER, border_px=2, radius=0.14)
            _draw_rounded_box(draw, 6.81, 5.24, 5.68, 1.24, fill_hex=BENTO_CARD, border_hex=BENTO_BORDER, border_px=2, radius=0.14)
        if show_l3:
            _draw_text_box(draw, 1.26, 1.56, 10.80, 0.40, "NEXT QUARTER EXECUTION", size_pt=14.0, bold=True, color_hex=blend_with_white(c2, 0.55), align="center", ea_font=ea_f, latin_font=mono_f)
            _draw_text_box(draw, 1.26, 2.24, 10.80, 1.32, c_title, size_pt=40.0, bold=True, color_hex="#FFFFFF", align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 1.26, 3.74, 10.80, 0.54, c_sub, size_pt=16.0, color_hex="#CBD5E1", align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 1.16, 5.56, 5.04, 0.60, author or "云帆经营分析部", size_pt=15.0, bold=True, color_hex=BENTO_INK, align="center", ea_font=ea_f, latin_font=lat_f)
            _draw_text_box(draw, 7.13, 5.56, 5.04, 0.60, f"{affiliation} · {date_str}".strip(" ·"), size_pt=14.5, bold=True, color_hex=c1, align="center", ea_font=ea_f, latin_font=lat_f)

    out_p = Path(output_png)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(str(out_p), format="PNG")
    return out_p
