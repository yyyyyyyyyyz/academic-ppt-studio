"""V8.1 Flagship Visual Suites Renderer (2x Supersampled -> 1920x1080 PNG).

Covers the 4 visual-artwork & craft-driven flagship suites:
- ``glassmorphism`` (Pack 06): Light porcelain frost, 84% frosted glass cards, crisp glacier cobalt #2B518F, 3D crystal artwork
- ``morandi_editorial`` (Pack 07): Deep navy left spine #132C4E, off-white #F7F9FC, terracotta #C86D51, watercolor neuro-biology, hairline tables
- ``bento_grid`` (Pack 08): Warm parchment #F9F4E6, botanical pine #43785B & roasted ochre #8C5620, fine-art oil canvases, pigment swatches
- ``consulting_watermark`` (Pack 10): Warm cream loose-leaf punch-hole binder paper #FCF4E1, cerulean #1E7CB8, butter-ochre sticky notes & washi tape

Strict design guarantees:
- Zero demo copy leaks onto user-owned decks (all copy driven by DeckSpec / SlideSpec).
- Full L1/L2/L3 layer toggling support for visual editor synchronization.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from PIL import Image, ImageDraw

from ..assets.artwork_registry import get_pack_artwork
from ..figure_factory.palettes import ScientificPalette, blend_with_white, get_palette, hex_to_rgb
from ..schemas.deck_spec import CoverTemplateId, DeckSpec, LayoutId, SlideSpec, SlideType, TemplatePackId
from .typo_engine import (
    DPI_SS,
    H_SS,
    W_SS,
    draw_arrow_connector,
    draw_aurora_mesh,
    draw_bullet_list,
    draw_color_swatches,
    draw_dashed_line,
    draw_donut_gauge,
    draw_engine_frame,
    draw_glass_card,
    draw_gradient_rect,
    draw_lucide_icon,
    draw_mini_bars,
    draw_mini_sparkline,
    draw_mini_table,
    draw_progress_bar_row,
    draw_rich_text,
    draw_soft_card,
    draw_tag_pills,
    draw_washi_tape,
    mix_rgb,
    paste_cover_crop,
    paste_fit_rgba,
    paste_soft_white_blend,
    px,
    rgba,
    save_2x,
)


V8_SUITE_THEMES = frozenset({"glassmorphism", "morandi_editorial", "bento_grid", "consulting_watermark"})


@dataclass(frozen=True)
class V8PaletteTokens:
    theme: str
    pack_key: str
    bg: str
    card: str
    card_soft: str
    primary: str
    secondary: str
    accent: str
    tint: str
    ink: str
    muted: str
    rule: str
    watermark: str
    dark_anchor: str
    serif_heading: bool
    swatches: Tuple[Tuple[str, str], ...]


_THEME_DEFAULTS: Dict[str, V8PaletteTokens] = {
    "glassmorphism": V8PaletteTokens(
        theme="glassmorphism",
        pack_key="glassmorphism_lumen",
        bg="#F6F8FC",
        card="#FFFFFF",
        card_soft="#EEF3FB",
        primary="#2B518F",
        secondary="#7E9AC2",
        accent="#2B518F",
        tint="#EBF1FA",
        ink="#141D2E",
        muted="#5B6982",
        rule="#DCE5F2",
        watermark="#E9EFF9",
        dark_anchor="#1D3A69",
        serif_heading=False,
        swatches=(("#2B518F", "冰川钴蓝"), ("#7E9AC2", "薄雾矢车"), ("#F6F8FC", "冰瓷净白"), ("#E4ECF8", "磨砂高光")),
    ),
    "morandi_editorial": V8PaletteTokens(
        theme="morandi_editorial",
        pack_key="morandi_atelier",
        bg="#F7F9FC",
        card="#FFFFFF",
        card_soft="#EDF2F9",
        primary="#132C4E",
        secondary="#3D6291",
        accent="#C86D51",
        tint="#FBF1ED",
        ink="#142238",
        muted="#5A6B80",
        rule="#D6E0EC",
        watermark="#E7EEF6",
        dark_anchor="#132C4E",
        serif_heading=True,
        swatches=(("#132C4E", "深海藏青"), ("#C86D51", "陶土珊瑚"), ("#5E80AC", "板岩青灰"), ("#F7F9FC", "期刊柔白")),
    ),
    "bento_grid": V8PaletteTokens(
        theme="bento_grid",
        pack_key="bento_grid_pro",
        bg="#F9F4E6",
        card="#FFFCF5",
        card_soft="#F2EBD7",
        primary="#43785B",
        secondary="#6E947A",
        accent="#8C5620",
        tint="#F5E9D6",
        ink="#1D2A1F",
        muted="#5F5B50",
        rule="#DFD5BF",
        watermark="#ECE4CE",
        dark_anchor="#264635",
        serif_heading=True,
        swatches=(("#43785B", "松涧苍绿"), ("#8C5620", "烤栗琥珀"), ("#EBDDBB", "羊皮宣纸"), ("#264635", "深山墨松")),
    ),
    "consulting_watermark": V8PaletteTokens(
        theme="consulting_watermark",
        pack_key="consulting_mental_models",
        bg="#FCF4E1",
        card="#FFFDF7",
        card_soft="#F7EDCE",
        primary="#1E7CB8",
        secondary="#5C8EC4",
        accent="#C47E28",
        tint="#EED39A",
        ink="#2B323C",
        muted="#686F7A",
        rule="#E5D7BA",
        watermark="#F1E5C8",
        dark_anchor="#1E7CB8",
        serif_heading=False,
        swatches=(("#1E7CB8", "晴空海蓝"), ("#EED39A", "黄油便利"), ("#B8D6EC", "水彩波纹"), ("#FCF4E1", "奶油活页")),
    ),
}


def is_v8_suite_deck(deck: DeckSpec, spec: Optional[SlideSpec] = None) -> Optional[str]:
    """Return V8 visual theme identifier for Packs 06/07/08/10, or None for Classic 01-05 & Series C 09."""
    vt = (getattr(deck.meta, "visual_theme", "") or "").strip()
    if vt in V8_SUITE_THEMES:
        return vt
    pid = getattr(deck.meta, "template_pack_id", None)
    if pid == TemplatePackId.glassmorphism_lumen:
        return "glassmorphism"
    if pid == TemplatePackId.morandi_atelier:
        return "morandi_editorial"
    if pid == TemplatePackId.bento_grid_pro:
        return "bento_grid"
    if pid == TemplatePackId.consulting_mental_models:
        return "consulting_watermark"
    cov = getattr(deck.meta, "cover_template", None)
    if cov == CoverTemplateId.cover_glass_aurora:
        return "glassmorphism"
    if cov == CoverTemplateId.cover_morandi_editorial:
        return "morandi_editorial"
    if cov == CoverTemplateId.cover_bento_mosaic:
        return "bento_grid"
    if cov == CoverTemplateId.cover_consulting_model:
        return "consulting_watermark"
    if spec is not None:
        hv = (getattr(spec, "header_variant", "") or "").strip()
        if hv == "glass_capsule":
            return "glassmorphism"
        if hv == "morandi_journal":
            return "morandi_editorial"
        if hv == "bento_pills":
            return "bento_grid"
        if hv == "consulting_watermark":
            return "consulting_watermark"
    return None


def resolve_v8_tokens(deck: DeckSpec, spec: Optional[SlideSpec] = None, pal: Optional[ScientificPalette] = None) -> V8PaletteTokens:
    theme = is_v8_suite_deck(deck, spec) or "glassmorphism"
    base = _THEME_DEFAULTS[theme]
    if pal is None:
        pal = get_palette(deck.meta.palette_id)
    # Honor user custom palettes only when palette differs from empty or when user deck applies custom palette
    default_pal_map = {
        "glassmorphism": "custom_2B518F_7E9AC2",
        "morandi_editorial": "custom_132C4E_C86D51",
        "bento_grid": "custom_43785B_8C5620",
        "consulting_watermark": "custom_1E7CB8_D8A84E",
    }
    if deck.meta.palette_id and deck.meta.palette_id != default_pal_map.get(theme) and not getattr(deck.meta, "is_synthetic_demo", False):
        return V8PaletteTokens(
            theme=base.theme,
            pack_key=base.pack_key,
            bg=base.bg,
            card=base.card,
            card_soft=blend_with_white(pal.s1, 0.90),
            primary=pal.s1,
            secondary=pal.s2,
            accent=pal.alert or pal.s2,
            tint=blend_with_white(pal.alert or pal.s1, 0.86),
            ink=base.ink,
            muted=base.muted,
            rule=base.rule,
            watermark=blend_with_white(pal.s1, 0.91),
            dark_anchor=pal.s1,
            serif_heading=base.serif_heading,
            swatches=((pal.s1, "主色"), (pal.s2, "辅色"), (pal.alert or pal.s3, "焦点"), (base.bg, "基底")),
        )
    return base


@lru_cache(maxsize=6)
def get_v8_porcelain_bg_image(cache_dir_str: str = "") -> Path:
    """Cached soft porcelain gradient mesh background (used by Pack 06 PPTX <p:bg>)."""
    base = Path(cache_dir_str) if cache_dir_str else (Path(__file__).resolve().parents[1] / "data" / "template_cache")
    base.mkdir(parents=True, exist_ok=True)
    out = base / "v810_porcelain_aurora_bg.png"
    if out.is_file() and out.stat().st_size > 20_000:
        return out
    bg = Image.new("RGBA", (W_SS, H_SS), rgba("#F6F8FC"))
    draw_aurora_mesh(
        bg,
        "#F6F8FC",
        [
            (0.18, 0.16, 0.42, "#CFE0F7", 180),
            (0.84, 0.22, 0.46, "#D9E7F9", 170),
            (0.68, 0.84, 0.44, "#E2ECF8", 160),
        ],
        dot_grid=True,
        dot_hex="#9DB7DB",
        dot_alpha=22,
    )
    bg.convert("RGB").resize((1920, 1080), Image.Resampling.LANCZOS).save(str(out), format="PNG")
    return out


def _clean_text(raw: str) -> str:
    return "；".join(p.strip() for p in (raw or "").split("|") if p.strip())


def _safe_dd(spec: SlideSpec) -> Dict[str, Any]:
    return dict(getattr(spec, "diagram_data", None) or {})


def _extract_cover_meta(deck: DeckSpec, spec: SlideSpec) -> Dict[str, Any]:
    """Extract safe cover metadata & KPI cards without leaking demo tokens onto user decks."""
    title = (spec.title or deck.meta.deck_title or "专题研究报告").strip()
    subtitle = (spec.takeaway or deck.meta.deck_subtitle or "").strip()
    aff = (deck.meta.affiliation or "").strip()
    author = (deck.meta.author or "").strip()
    date_s = (deck.meta.date_str or "2026 年 12 月").strip()
    mono = (deck.meta.monogram or "").strip() or "LAB"
    is_demo = bool(getattr(deck.meta, "is_synthetic_demo", False))
    demo_id = (getattr(deck.meta, "demo_doc_id", "") or "").strip()

    tags: List[str] = []
    for sl in deck.slides:
        if sl.slide_type == SlideType.part_divider and sl.section_name:
            tags.append(sl.section_name.strip()[:10])
        if len(tags) >= 4:
            break
    if not tags:
        tags = ["核心议题", "方法体系", "实证对比", "展望总结"]

    kpis: List[Tuple[str, str]] = []
    for sl in deck.slides:
        for kp in (sl.kpis or []):
            v = (kp.value if hasattr(kp, "value") else kp.get("value", "")).strip()
            l = (kp.label if hasattr(kp, "label") else kp.get("label", "")).strip()
            if v and l and len(v) <= 14:
                kpis.append((v, l))
            if len(kpis) >= 3:
                break
        if len(kpis) >= 3:
            break
    while len(kpis) < 3:
        defaults = [(f"{len(deck.slides)} P", "全套结构页"), ("600 DPI", "原生导出"), ("2026", "最新规范")]
        kpis.append(defaults[len(kpis)])

    return {
        "title": title,
        "subtitle": subtitle,
        "affiliation": aff,
        "author": author,
        "date_str": date_s,
        "mono": mono,
        "tags": tags[:4],
        "kpis": kpis[:3],
        "is_demo": is_demo,
        "demo_id": demo_id,
    }


def _toc_entries(spec: SlideSpec, deck: DeckSpec) -> List[Tuple[str, str, str, int]]:
    """Build deterministic `(num, zh, en, target_slide_no)` list from spec & deck."""
    from ..builder.v5_layouts import _resolve_toc_page_numbers

    raw = list(spec.toc_items or [])
    if not raw:
        raw = [
            f"{i:02d} {sl.section_name or sl.title}|{sl.takeaway or 'SECTION'}"
            for i, sl in enumerate((s for s in deck.slides if s.slide_type == SlideType.part_divider), 1)
        ]
    if not raw:
        raw = ["01 背景立题|BACKGROUND", "02 核心方案|ARCHITECTURE", "03 实验证据|BENCHMARKS", "04 总结展望|OUTLOOK"]
    pgs = _resolve_toc_page_numbers(deck, raw)
    out: List[Tuple[str, str, str, int]] = []
    for idx, item in enumerate(raw[:6]):
        if "|" in item:
            zh_part, en_part = item.split("|", 1)
        else:
            zh_part, en_part = item, ""
        zh_clean = zh_part.strip()
        num = f"{idx + 1:02d}"
        parts = zh_clean.split(" ", 1)
        if len(parts) == 2 and parts[0].isdigit():
            num = parts[0].zfill(2)
            zh_clean = parts[1].strip()
        out.append((num, zh_clean, en_part.strip() or f"PART {num}", pgs[idx] if idx < len(pgs) else (idx * 4 + 3)))
    return out


# ===========================================================================
# Canvas & Chrome Drawing per Theme
# ===========================================================================

def _new_canvas_06(tok: V8PaletteTokens) -> Image.Image:
    canvas = Image.new("RGBA", (W_SS, H_SS), rgba(tok.bg))
    draw_aurora_mesh(
        canvas,
        tok.bg,
        [
            (0.18, 0.16, 0.42, "#CFE0F7", 180),
            (0.84, 0.22, 0.46, "#D9E7F9", 170),
            (0.68, 0.84, 0.44, "#E2ECF8", 160),
        ],
        dot_grid=True,
        dot_hex="#9DB7DB",
        dot_alpha=22,
    )
    return canvas


def _draw_chrome_06(canvas: Image.Image, spec: SlideSpec, deck: DeckSpec, tok: V8PaletteTokens, *, show_l2: bool, show_l3: bool) -> ImageDraw.ImageDraw:
    draw = ImageDraw.Draw(canvas)
    navs = list(spec.nav_sections or ["产品愿景", "核心架构", "实测表现", "发布路线"])[:4]
    act = int(spec.active_nav_idx or 0) % max(1, len(navs))
    if show_l2:
        draw_glass_card(canvas, 0.54, 0.34, 12.25, 0.62, fill_hex="#FFFFFF", fill_alpha=218, border_hex="#FFFFFF", border_alpha=248, radius_in=0.14, shadow=True, shadow_alpha=10)
        draw = ImageDraw.Draw(canvas)
    pill_w = 1.62
    for i, nav_lbl in enumerate(navs):
        px0 = 6.08 + i * (pill_w + 0.08)
        is_act = i == act
        if show_l2 and is_act:
            draw.rounded_rectangle([px(px0), px(0.47), px(px0 + pill_w), px(0.83)], radius=px(0.14), fill=rgba(tok.primary))
        if show_l3:
            draw_rich_text(draw, px0 + 0.06, 0.47, pill_w - 0.12, 0.36, nav_lbl.split("|")[0][:6], pt=8.6, bold=is_act, color="#FFFFFF" if is_act else tok.muted, align="center", valign="middle", auto_fit=False)
    if show_l3:
        draw_rich_text(draw, 0.78, 0.43, 5.10, 0.44, spec.title, pt=13.5, bold=True, color=tok.ink, valign="middle", auto_fit=True)
        aff = (deck.meta.affiliation or "").strip() or deck.meta.major_label or ""
        draw_rich_text(draw, 0.54, 6.96, 8.20, 0.26, f"{aff}  ·  {spec.eyebrow}".strip(" ·"), pt=8.2, color=tok.muted, valign="middle")
        draw_rich_text(draw, 11.40, 6.96, 1.38, 0.26, f"{spec.slide_no:02d} / {len(deck.slides):02d}", pt=8.4, bold=True, color=tok.primary, align="right", valign="middle")
    return draw


def _draw_chrome_07(canvas: Image.Image, spec: SlideSpec, deck: DeckSpec, tok: V8PaletteTokens, *, show_l2: bool, show_l3: bool, spine_label: str = "") -> ImageDraw.ImageDraw:
    draw = ImageDraw.Draw(canvas)
    sw = 0.78
    sec_num = f"{spec.slide_no:02d}"
    sec_zh = (spine_label or spec.section_name or "研究精读").lstrip("0123456789. ")[:4] or "精读"
    en_lbl = (spec.eyebrow or "RESEARCH").split("·")[-1].strip()[:10].upper()
    if show_l2:
        draw.rectangle([0, 0, px(sw), H_SS], fill=rgba(tok.primary))
        draw.line([px(0.24), px(0.98), px(sw - 0.24), px(0.98)], fill=rgba(tok.accent), width=3)
        draw.line([px(0.28), px(3.05), px(sw - 0.28), px(3.05)], fill=rgba("#385884"), width=2)
        draw_lucide_icon(draw, sw * 0.5, 6.92, "layers", r_in=0.14, color="#9BB6D9")
    if show_l3:
        draw_rich_text(draw, 0.04, 0.42, sw - 0.08, 0.44, sec_num, pt=21.0, bold=True, serif=True, color="#FFFFFF", align="center", valign="middle", auto_fit=False)
        draw_rich_text(draw, 0.08, 1.24, sw - 0.16, 1.65, "\n".join(list(sec_zh)), pt=11.5, bold=True, serif=True, color="#E2ECF8", align="center", line_spacing=1.35, auto_fit=False)
        draw_rich_text(draw, 0.04, 3.22, sw - 0.08, 0.30, en_lbl, pt=6.6, bold=True, color="#8AA6CB", align="center", auto_fit=False)
        if spec.slide_type == SlideType.content:
            wm = (spec.eyebrow or "INSIGHT").split("·")[-1].strip()[:12].upper()
            draw_rich_text(draw, 1.14, 0.18, 7.20, 0.92, wm, pt=52.0, bold=True, color=tok.watermark, auto_fit=False)
            draw_rich_text(draw, 1.24, 0.42, 11.40, 0.48, spec.title, pt=20.0, bold=True, serif=True, color=tok.primary, auto_fit=True)
            draw_rich_text(draw, 1.24, 6.98, 11.50, 0.24, f"{deck.meta.affiliation or 'Paper Study'}  ·  Page {spec.slide_no:02d} / {len(deck.slides):02d}", pt=8.2, bold=True, color=tok.muted, align="right")
    return draw


def _draw_chrome_08(canvas: Image.Image, spec: SlideSpec, deck: DeckSpec, tok: V8PaletteTokens, *, show_l2: bool, show_l3: bool) -> ImageDraw.ImageDraw:
    draw = ImageDraw.Draw(canvas)
    if show_l2:
        draw.line([px(0.62), px(0.92), px(12.71), px(0.92)], fill=rgba(tok.rule), width=2)
        draw.line([px(0.62), px(6.92), px(12.71), px(6.92)], fill=rgba(tok.rule), width=2)
    if show_l3:
        ey_clean = (spec.eyebrow or "EDITORIAL").strip()[:26]
        draw_rich_text(draw, 0.62, 0.32, 3.20, 0.24, ey_clean, pt=8.5, bold=True, color=tok.accent, auto_fit=False)
        draw_rich_text(draw, 0.62, 0.54, 10.60, 0.36, spec.title, pt=16.5, bold=True, serif=True, color=tok.ink, auto_fit=True)
        draw_rich_text(draw, 11.40, 0.44, 1.31, 0.34, f"P.{spec.slide_no:02d}", pt=12.0, bold=True, serif=True, color=tok.primary, align="right", auto_fit=False)
        draw_rich_text(draw, 0.62, 6.99, 9.00, 0.24, f"{deck.meta.affiliation or 'Editorial Archive'}  ·  {spec.section_name}", pt=8.2, color=tok.muted)
        draw_rich_text(draw, 10.80, 6.99, 1.91, 0.24, f"{spec.slide_no:02d} / {len(deck.slides):02d}", pt=8.2, bold=True, color=tok.primary, align="right")
    return draw


def _draw_punch_holes_10(canvas: Image.Image, tok: V8PaletteTokens) -> ImageDraw.ImageDraw:
    draw = ImageDraw.Draw(canvas)
    for hy in (0.95, 2.35, 3.75, 5.15, 6.55):
        draw.ellipse([px(0.24), px(hy - 0.11), px(0.46), px(hy + 0.11)], fill=rgba("#FFFDF8"), outline=rgba("#D5C5A3"), width=2)
    draw.line([px(0.68), px(0.26), px(0.68), px(7.24)], fill=rgba(tok.rule), width=2)
    return draw


def _draw_chrome_10(canvas: Image.Image, spec: SlideSpec, deck: DeckSpec, tok: V8PaletteTokens, *, show_l2: bool, show_l3: bool) -> ImageDraw.ImageDraw:
    draw = ImageDraw.Draw(canvas)
    if show_l2:
        draw = _draw_punch_holes_10(canvas, tok)
        draw.line([px(0.92), px(0.96), px(12.74), px(0.96)], fill=rgba(tok.rule), width=2)
    if show_l3:
        draw = draw_tag_pills(canvas, 0.92, 0.30, 3.40, [(spec.section_name or "NOTEBOOK")[:8]], pt=8.4, fill_hex="#E2F0FA", text_hex=tok.primary, border_hex="#BDD8EE", pill_h_in=0.25)
        draw = ImageDraw.Draw(canvas)
        draw_rich_text(draw, 0.92, 0.56, 10.20, 0.38, spec.title, pt=15.5, bold=True, color=tok.ink, auto_fit=True)
        draw_rich_text(draw, 11.20, 0.42, 1.54, 0.36, f"#{spec.slide_no:02d} / {len(deck.slides):02d}", pt=9.5, bold=True, color=tok.primary, align="right")
        draw_rich_text(draw, 0.92, 7.00, 11.82, 0.24, f"{deck.meta.affiliation or 'Field Journal'}  ·  {spec.eyebrow}", pt=8.2, bold=True, color=tok.muted)
    return draw


# ===========================================================================
# Structural Slide Renderers (Cover / TOC / Divider / Closing)
# ===========================================================================

def render_v8_cover_preview(spec: SlideSpec, deck: DeckSpec, output_png: Path | str, layers: Sequence[str] = ("L1", "L2", "L3")) -> Optional[Path]:
    theme = is_v8_suite_deck(deck, spec)
    if theme is None:
        return None
    pal = get_palette(deck.meta.palette_id)
    tok = resolve_v8_tokens(deck, spec, pal)
    meta = _extract_cover_meta(deck, spec)
    show_l1, show_l2, show_l3 = "L1" in layers, "L2" in layers, "L3" in layers

    if theme == "glassmorphism":
        cv = _new_canvas_06(tok)
        draw = ImageDraw.Draw(cv)
        if show_l2:
            draw = draw_glass_card(cv, 0.62, 0.60, 7.80, 5.10, fill_hex="#FFFFFF", fill_alpha=216, border_hex="#FFFFFF", border_alpha=250, radius_in=0.20, shadow=True, shadow_alpha=12)
            draw = ImageDraw.Draw(cv)
        art_cov = get_pack_artwork(tok.pack_key, "cover")
        if show_l1 and art_cov:
            paste_soft_white_blend(cv, art_cov, 7.80, 0.55, 5.15, 5.20, white_thresh=248)
            draw = ImageDraw.Draw(cv)
        if show_l3:
            badge_txt = f"{meta['mono']}  ·  {(deck.meta.major_label or 'SYSTEM LAUNCH').upper()[:22]}"
            draw = draw_tag_pills(cv, 1.02, 1.02, 5.20, [badge_txt], pt=8.8, fill_hex=tok.tint, text_hex=tok.primary, border_hex="#C6D6EC", pill_h_in=0.32)
            draw = ImageDraw.Draw(cv)
            draw_rich_text(draw, 1.02, 1.56, 6.75, 1.72, meta["title"], pt=28.0, bold=True, color=tok.ink, line_spacing=1.22, auto_fit=True)
            if meta["subtitle"]:
                draw_rich_text(draw, 1.02, 3.42, 6.65, 0.88, meta["subtitle"], pt=11.0, color=tok.muted, line_spacing=1.35, auto_fit=True)
            draw = draw_tag_pills(cv, 1.02, 4.58, 6.60, meta["tags"], pt=8.6, fill_hex="#F4F7FC", text_hex=tok.primary, border_hex=tok.rule, pill_h_in=0.30, gap_in=0.10)
            draw = ImageDraw.Draw(cv)
            meta_line = "  ·  ".join(x for x in (meta["affiliation"], meta["author"], meta["date_str"]) if x)
            draw_rich_text(draw, 1.02, 5.20, 6.60, 0.30, meta_line, pt=9.0, color=tok.muted)
        for ki, (kv, kl) in enumerate(meta["kpis"]):
            kx = 0.62 + ki * 4.10
            if show_l2:
                draw = draw_glass_card(cv, kx, 5.92, 3.88, 1.08, fill_hex="#FFFFFF", fill_alpha=216, border_hex="#FFFFFF", border_alpha=248, radius_in=0.16, shadow=True, shadow_alpha=10)
                draw = ImageDraw.Draw(cv)
            if show_l3:
                draw_rich_text(draw, kx + 0.24, 6.08, 3.40, 0.42, kv, pt=19.0, bold=True, color=tok.primary)
                draw_rich_text(draw, kx + 0.24, 6.54, 3.40, 0.30, kl, pt=9.2, color=tok.muted)
        return save_2x(cv, output_png)

    if theme == "morandi_editorial":
        cv = Image.new("RGBA", (W_SS, H_SS), rgba(tok.bg))
        draw = _draw_chrome_07(cv, spec, deck, tok, show_l2=show_l2, show_l3=show_l3, spine_label="封面导读")
        art_cov = get_pack_artwork(tok.pack_key, "cover")
        if show_l1 and art_cov:
            paste_soft_white_blend(cv, art_cov, 7.35, 0.68, 5.65, 4.65, white_thresh=240)
            draw = ImageDraw.Draw(cv)
        if show_l2:
            draw.rectangle([px(1.24), px(4.64), px(1.30), px(5.44)], fill=rgba(tok.accent))
            draw_dashed_line(draw, 9.85, 3.00, 10.50, 4.86, color=tok.accent, width_pt=1.0)
        if show_l3:
            wm = (meta["mono"] or "PAPER").upper()[:10]
            draw_rich_text(draw, 1.08, 0.30, 7.60, 1.25, wm, pt=72.0, bold=True, color=tok.watermark, auto_fit=False)
            draw_rich_text(draw, 1.24, 0.94, 6.10, 1.76, meta["title"], pt=27.0, bold=True, serif=True, color=tok.primary, line_spacing=1.24, auto_fit=True)
            if meta["subtitle"]:
                draw_rich_text(draw, 1.24, 2.80, 5.85, 0.72, meta["subtitle"], pt=10.5, color=tok.secondary, line_spacing=1.32, auto_fit=True)
            draw = draw_tag_pills(cv, 1.24, 3.74, 5.90, meta["tags"], pt=8.8, fill_hex="#FFFFFF", text_hex=tok.primary, border_hex=tok.rule, pill_h_in=0.32, gap_in=0.10)
            draw = ImageDraw.Draw(cv)
            lead_q = f"{deck.meta.major_label or '深度解析'}：通过定量实证与机制图谱构建完整研究闭环。"
            draw_rich_text(draw, 1.48, 4.62, 5.40, 0.88, lead_q, pt=11.0, serif=True, color=tok.ink, line_spacing=1.38)
            meta_line = "  |  ".join(x for x in (meta["affiliation"], meta["author"], meta["date_str"]) if x)
            draw_rich_text(draw, 1.24, 6.68, 6.20, 0.32, meta_line, pt=9.0, color=tok.muted)
        # Bottom-right highlight figure/inset card (real asset if present on slide 4 else KPI card)
        if show_l2:
            draw = draw_soft_card(cv, 8.28, 4.92, 4.52, 2.12, fill="#FFFFFF", border=tok.rule, border_pt=0.8, radius_in=0.10, shadow=True)
            draw = ImageDraw.Draw(cv)
        inset_png = None
        for sl in deck.slides:
            if sl.slide_type == SlideType.content and sl.figure_spec and sl.figure_spec.assets:
                for a in sl.figure_spec.assets:
                    if a.png_path and Path(a.png_path).is_file():
                        inset_png = a.png_path
                        break
            if inset_png:
                break
        if show_l1 and inset_png:
            paste_fit_rgba(cv, inset_png, 8.44, 5.02, 4.20, 1.56, pad_in=0.04)
            draw = ImageDraw.Draw(cv)
        if show_l3:
            cap = f"{meta['kpis'][0][0]} · {meta['kpis'][0][1]}" if inset_png else f"{meta['kpis'][0][0]}  {meta['kpis'][0][1]}"
            draw_rich_text(draw, 8.44, 6.66, 4.20, 0.28, cap, pt=8.6, bold=True, color=tok.primary, align="center")
        return save_2x(cv, output_png)

    if theme == "bento_grid":
        cv = Image.new("RGBA", (W_SS, H_SS), rgba(tok.bg))
        draw = ImageDraw.Draw(cv)
        art_cov = get_pack_artwork(tok.pack_key, "cover")
        if show_l1 and art_cov:
            paste_cover_crop(cv, art_cov, 5.82, 0.42, 7.06, 6.66, radius_in=0.14, border_hex=tok.rule, border_pt=0.9)
            draw = ImageDraw.Draw(cv)
        if show_l2:
            draw = draw_soft_card(cv, 0.48, 0.42, 5.14, 6.66, fill=tok.card, border=tok.rule, border_pt=0.8, radius_in=0.14)
            draw = ImageDraw.Draw(cv)
            draw.rectangle([px(0.84), px(0.92), px(1.56), px(0.99)], fill=rgba(tok.primary))
            draw_color_swatches(draw, 0.84, 5.38, tok.swatches, r_in=0.12, gap_in=1.12, text_hex=tok.muted)
        if show_l3:
            ey = f"{meta['mono']}  ·  BOTANICAL EDITORIAL"
            draw_rich_text(draw, 0.84, 1.12, 4.40, 0.28, ey, pt=8.8, bold=True, color=tok.accent)
            draw_rich_text(draw, 0.84, 1.54, 4.44, 1.98, meta["title"], pt=24.0, bold=True, serif=True, color=tok.ink, line_spacing=1.24, auto_fit=True)
            if meta["subtitle"]:
                draw_rich_text(draw, 0.84, 3.68, 4.44, 0.90, meta["subtitle"], pt=10.0, color=tok.muted, line_spacing=1.36, auto_fit=True)
            draw = draw_tag_pills(cv, 0.84, 4.74, 4.44, meta["tags"][:3], pt=8.4, fill_hex=tok.card_soft, text_hex=tok.primary, border_hex=tok.rule, pill_h_in=0.28, gap_in=0.08)
            draw = ImageDraw.Draw(cv)
            meta_line = "  ·  ".join(x for x in (meta["affiliation"], meta["author"], meta["date_str"]) if x)
            draw_rich_text(draw, 0.84, 6.50, 4.44, 0.30, meta_line, pt=8.8, color=tok.muted)
        return save_2x(cv, output_png)

    # theme == "consulting_watermark" (Pack 10: Warm Cream Coastal Journal)
    cv = Image.new("RGBA", (W_SS, H_SS), rgba(tok.bg))
    draw = _draw_punch_holes_10(cv, tok) if show_l2 else ImageDraw.Draw(cv)
    if show_l2:
        draw = draw_soft_card(cv, 6.26, 0.86, 6.46, 4.86, fill="#FFFFFF", border="#DFD2B6", border_pt=0.9, radius_in=0.10, shadow=True, shadow_alpha=18)
        draw = ImageDraw.Draw(cv)
    art_cov = get_pack_artwork(tok.pack_key, "cover")
    if show_l1 and art_cov:
        paste_cover_crop(cv, art_cov, 6.42, 1.02, 6.14, 4.20, radius_in=0.08)
        draw = ImageDraw.Draw(cv)
    if show_l2:
        draw = draw_washi_tape(cv, 9.05, 0.68, 0.95, 0.34, fill_hex="#C4DFEE", alpha=198, angle_deg=-5.0)
        draw = draw_soft_card(cv, 1.02, 0.72, 4.65, 0.92, fill=tok.tint, border="#DFBC78", border_pt=0.8, radius_in=0.08)
        draw = draw_washi_tape(cv, 2.86, 0.56, 0.88, 0.32, fill_hex="#B8D8EE", alpha=195, angle_deg=3.0)
        draw = ImageDraw.Draw(cv)
        for ly in (3.76, 4.24, 4.72):
            draw.line([px(1.02), px(ly), px(5.68), px(ly)], fill=rgba("#E7D8BA"), width=2)
    if show_l3:
        note_top = f"{meta['mono']} · FIELD NOTEBOOK"
        draw_rich_text(draw, 1.24, 0.84, 4.20, 0.24, note_top, pt=8.4, bold=True, color="#7A561D")
        draw_rich_text(draw, 1.24, 1.12, 4.20, 0.42, f"{deck.meta.major_label or '手账专题'}  ·  {meta['date_str']}", pt=10.5, bold=True, color=tok.ink)
        draw_rich_text(draw, 1.02, 1.94, 4.78, 1.62, meta["title"], pt=24.0, bold=True, color=tok.primary, line_spacing=1.24, auto_fit=True)
        if meta["subtitle"]:
            draw_rich_text(draw, 1.02, 3.84, 4.66, 0.84, meta["subtitle"], pt=10.0, color=tok.muted, line_spacing=1.34, auto_fit=True)
        draw_rich_text(draw, 6.42, 5.34, 6.14, 0.30, f"{meta['kpis'][0][0]} · {meta['kpis'][0][1]}   |   {meta['kpis'][1][0]}", pt=8.8, bold=True, color=tok.primary, align="center")
        meta_line = "  ·  ".join(x for x in (meta["affiliation"], meta["author"]) if x)
        draw_rich_text(draw, 1.02, 6.18, 11.60, 0.36, meta_line, pt=9.5, bold=True, color=tok.ink)
    return save_2x(cv, output_png)


def render_v8_toc_preview(spec: SlideSpec, deck: DeckSpec, output_png: Path | str, layers: Sequence[str] = ("L1", "L2", "L3")) -> Optional[Path]:
    theme = is_v8_suite_deck(deck, spec)
    if theme is None:
        return None
    pal = get_palette(deck.meta.palette_id)
    tok = resolve_v8_tokens(deck, spec, pal)
    entries = _toc_entries(spec, deck)
    show_l1, show_l2, show_l3 = "L1" in layers, "L2" in layers, "L3" in layers

    if theme == "glassmorphism":
        cv = _new_canvas_06(tok)
        draw = ImageDraw.Draw(cv)
        if show_l2:
            draw = draw_glass_card(cv, 0.54, 0.42, 12.25, 0.72, fill_hex="#FFFFFF", fill_alpha=220, border_hex="#FFFFFF", radius_in=0.14, shadow=True, shadow_alpha=10)
            draw = draw_glass_card(cv, 0.54, 1.36, 4.10, 5.44, fill_hex="#FFFFFF", fill_alpha=216, border_hex="#FFFFFF", radius_in=0.18, shadow=True, shadow_alpha=12)
            draw = ImageDraw.Draw(cv)
        art_w = get_pack_artwork(tok.pack_key, "wafer_core")
        if show_l1 and art_w:
            paste_soft_white_blend(cv, art_w, 0.78, 1.85, 3.62, 3.55, white_thresh=248)
            draw = ImageDraw.Draw(cv)
        if show_l3:
            draw_rich_text(draw, 0.82, 0.52, 6.20, 0.52, "CONTENTS  ·  汇报目录总览", pt=16.5, bold=True, color=tok.ink, valign="middle")
            draw_rich_text(draw, 9.60, 0.52, 2.90, 0.52, f"{len(deck.slides)} PAGES  |  4 CHAPTERS", pt=9.0, bold=True, color=tok.primary, align="right", valign="middle")
            draw_rich_text(draw, 0.82, 5.60, 3.54, 0.90, deck.meta.deck_title, pt=11.0, bold=True, color=tok.ink, line_spacing=1.35)
        for idx, (num, zh, en, pg) in enumerate(entries[:4]):
            cy = 1.36 + idx * 1.38
            if show_l2:
                draw = draw_glass_card(cv, 4.88, cy, 7.91, 1.18, fill_hex="#FFFFFF", fill_alpha=222, border_hex="#FFFFFF", radius_in=0.14, shadow=True, shadow_alpha=8)
                draw = ImageDraw.Draw(cv)
                draw.rounded_rectangle([px(5.12), px(cy + 0.28), px(5.78), px(cy + 0.90)], radius=px(0.10), fill=rgba(tok.tint if idx % 2 else tok.primary))
            if show_l3:
                draw_rich_text(draw, 5.12, cy + 0.28, 0.66, 0.62, num, pt=15.0, bold=True, color=tok.primary if idx % 2 else "#FFFFFF", align="center", valign="middle", auto_fit=False)
                draw_rich_text(draw, 5.96, cy + 0.24, 5.20, 0.40, zh, pt=14.0, bold=True, color=tok.ink)
                draw_rich_text(draw, 5.96, cy + 0.68, 5.20, 0.28, en[:44], pt=8.8, color=tok.muted)
                draw_rich_text(draw, 11.40, cy + 0.34, 1.15, 0.48, f"P.{pg:02d}", pt=12.5, bold=True, color=tok.primary, align="right", valign="middle")
        return save_2x(cv, output_png)

    if theme == "morandi_editorial":
        cv = Image.new("RGBA", (W_SS, H_SS), rgba(tok.bg))
        draw = _draw_chrome_07(cv, spec, deck, tok, show_l2=show_l2, show_l3=show_l3, spine_label="目录总览")
        if show_l3:
            draw_rich_text(draw, 1.14, 0.20, 8.20, 1.00, "CONTENTS", pt=58.0, bold=True, color=tok.watermark, auto_fit=False)
            draw_rich_text(draw, 1.24, 0.56, 9.60, 0.50, "汇报目录与章节脉络", pt=22.0, bold=True, serif=True, color=tok.primary)
        for idx, (num, zh, en, pg) in enumerate(entries[:4]):
            ry = 1.48 + idx * 1.32
            if show_l2:
                draw = draw_soft_card(cv, 1.24, ry, 11.50, 1.08, fill=tok.card, border=tok.rule, border_pt=0.8, radius_in=0.10, shadow=True)
                draw = ImageDraw.Draw(cv)
                draw.rectangle([px(1.24), px(ry + 0.22), px(1.32), px(ry + 0.86)], fill=rgba(tok.accent if idx == 1 else tok.primary))
            if show_l3:
                draw_rich_text(draw, 1.56, ry + 0.22, 0.80, 0.64, num, pt=22.0, bold=True, serif=True, color=tok.accent if idx == 1 else tok.primary, valign="middle", auto_fit=False)
                draw_rich_text(draw, 2.52, ry + 0.20, 6.20, 0.40, zh, pt=15.0, bold=True, serif=True, color=tok.ink)
                draw_rich_text(draw, 2.52, ry + 0.64, 6.20, 0.28, en[:48], pt=9.0, color=tok.muted)
                draw_dashed_line(draw, 8.90, ry + 0.54, 11.30, ry + 0.54, color=tok.rule, width_pt=0.9)
                draw_rich_text(draw, 11.42, ry + 0.30, 1.05, 0.48, f"P.{pg:02d}", pt=13.0, bold=True, serif=True, color=tok.primary, align="right", valign="middle")
        return save_2x(cv, output_png)

    if theme == "bento_grid":
        cv = Image.new("RGBA", (W_SS, H_SS), rgba(tok.bg))
        art_cov = get_pack_artwork(tok.pack_key, "cover")
        if show_l1 and art_cov:
            paste_cover_crop(cv, art_cov, 0.0, 0.0, 13.333, 7.5, overlay_rgba=(249, 244, 230, 212))
        draw = ImageDraw.Draw(cv)
        if show_l2:
            draw.line([px(0.84), px(1.36), px(12.49), px(1.36)], fill=rgba("#D5CCB4"), width=2)
        if show_l3:
            draw_rich_text(draw, 0.84, 0.42, 4.20, 0.32, "EXHIBITION INDEX", pt=10.5, bold=True, color=tok.accent)
            draw_rich_text(draw, 0.84, 0.72, 7.60, 0.54, "画册总览与四大章节", pt=23.0, bold=True, serif=True, color=tok.ink)
            draw_rich_text(draw, 9.60, 0.78, 2.88, 0.42, f"{len(deck.slides)} PAGES  ·  2026 EDITION", pt=9.5, bold=True, color=tok.primary, align="right")
        for idx, (num, zh, en, pg) in enumerate(entries[:4]):
            ry = 1.66 + idx * 1.28
            if show_l2:
                draw = draw_soft_card(cv, 0.84, ry, 11.65, 1.06, fill=tok.card, border=tok.rule, border_pt=0.9, radius_in=0.10, shadow=True, shadow_alpha=12)
                draw = ImageDraw.Draw(cv)
            if show_l3:
                draw_rich_text(draw, 1.12, ry + 0.22, 0.86, 0.62, num, pt=21.0, bold=True, serif=True, color=tok.primary if idx % 2 == 0 else tok.accent, valign="middle", auto_fit=False)
                draw_rich_text(draw, 2.18, ry + 0.20, 6.20, 0.40, zh, pt=14.5, bold=True, serif=True, color=tok.ink)
                draw_rich_text(draw, 2.18, ry + 0.62, 6.20, 0.28, en[:48], pt=8.8, color=tok.muted)
                draw_rich_text(draw, 11.00, ry + 0.30, 1.20, 0.44, f"P.{pg:02d}", pt=12.5, bold=True, serif=True, color=tok.ink, align="right", valign="middle")
        return save_2x(cv, output_png)

    # theme == "consulting_watermark" (Pack 10 alternating strips)
    cv = Image.new("RGBA", (W_SS, H_SS), rgba(tok.bg))
    draw = _draw_punch_holes_10(cv, tok) if show_l2 else ImageDraw.Draw(cv)
    if show_l3:
        draw_rich_text(draw, 1.02, 0.42, 6.80, 0.46, "手账目录  ·  NOTEBOOK CONTENTS", pt=18.5, bold=True, color=tok.primary)
        draw_rich_text(draw, 9.60, 0.46, 3.00, 0.36, deck.meta.affiliation or "Field Journal", pt=9.5, bold=True, color=tok.muted, align="right")
    slot_seq = ("cover", "window", "lighthouse", "sketchbook")
    for idx, (num, zh, en, pg) in enumerate(entries[:4]):
        ry = 1.18 + idx * 1.46
        art_p = get_pack_artwork(tok.pack_key, slot_seq[idx % 4])
        if show_l2:
            draw = draw_soft_card(cv, 1.02, ry, 11.72, 1.24, fill=tok.card, border=tok.rule, border_pt=0.9, radius_in=0.10, shadow=True, shadow_alpha=12)
            draw = ImageDraw.Draw(cv)
        img_on_left = idx % 2 == 0
        if show_l1 and art_p:
            ix = 1.14 if img_on_left else 8.76
            paste_cover_crop(cv, art_p, ix, ry + 0.10, 3.84, 1.04, radius_in=0.06)
            draw = draw_washi_tape(cv, ix + 1.45, ry - 0.04, 0.85, 0.24, fill_hex=tok.tint, alpha=190, angle_deg=-3.0 if img_on_left else 3.0)
            draw = ImageDraw.Draw(cv)
        if show_l3:
            tx = 5.22 if img_on_left else 1.28
            draw_rich_text(draw, tx, ry + 0.20, 0.72, 0.42, num, pt=18.0, bold=True, color=tok.accent if idx % 2 else tok.primary)
            draw_rich_text(draw, tx + 0.78, ry + 0.18, 5.40, 0.40, zh, pt=14.0, bold=True, color=tok.ink)
            draw_rich_text(draw, tx + 0.78, ry + 0.64, 5.40, 0.30, en[:44], pt=9.0, color=tok.muted)
            draw_rich_text(draw, tx + 6.22, ry + 0.36, 0.96, 0.46, f"P.{pg:02d}", pt=11.5, bold=True, color=tok.primary, align="right")
    return save_2x(cv, output_png)


def render_v8_divider_preview(spec: SlideSpec, deck: DeckSpec, output_png: Path | str, layers: Sequence[str] = ("L1", "L2", "L3")) -> Optional[Path]:
    theme = is_v8_suite_deck(deck, spec)
    if theme is None:
        return None
    pal = get_palette(deck.meta.palette_id)
    tok = resolve_v8_tokens(deck, spec, pal)
    show_l1, show_l2, show_l3 = "L1" in layers, "L2" in layers, "L3" in layers
    part_no = (spec.eyebrow or "PART 01").replace("PART", "").strip() or "01"
    part_idx = max(0, (int(part_no) - 1) if part_no.isdigit() else 0)

    if theme == "glassmorphism":
        cv = _new_canvas_06(tok)
        slot = ("cover", "prism_mesh", "wafer_core", "prism_mesh")[part_idx % 4]
        art_p = get_pack_artwork(tok.pack_key, slot)
        if show_l2:
            draw = draw_glass_card(cv, 0.84, 1.06, 11.65, 5.38, fill_hex="#FFFFFF", fill_alpha=216, border_hex="#FFFFFF", radius_in=0.22, shadow=True, shadow_alpha=14)
        if show_l1 and art_p:
            paste_soft_white_blend(cv, art_p, 8.15, 1.38, 3.96, 4.74, white_thresh=248)
        draw = ImageDraw.Draw(cv)
        if show_l3:
            draw_rich_text(draw, 1.42, 1.56, 3.20, 0.72, f"PART {part_no}", pt=15.0, bold=True, color=tok.primary)
            draw_rich_text(draw, 1.42, 2.38, 6.45, 1.56, spec.title, pt=30.0, bold=True, color=tok.ink, line_spacing=1.22, auto_fit=True)
            if spec.takeaway:
                draw_rich_text(draw, 1.42, 4.18, 6.20, 0.72, spec.takeaway, pt=11.5, color=tok.muted, line_spacing=1.35)
            draw_rich_text(draw, 1.42, 5.56, 6.20, 0.34, f"{deck.meta.deck_title}  ·  Slide {spec.slide_no:02d}", pt=9.2, color=tok.muted)
        return save_2x(cv, output_png)

    if theme == "morandi_editorial":
        cv = Image.new("RGBA", (W_SS, H_SS), rgba(tok.bg))
        draw = _draw_chrome_07(cv, spec, deck, tok, show_l2=show_l2, show_l3=show_l3, spine_label=f"第{part_no}章")
        slot = ("cover", "cell_pathway", "synapse_hub", "cover")[part_idx % 4]
        art_p = get_pack_artwork(tok.pack_key, slot)
        if show_l1 and art_p:
            paste_soft_white_blend(cv, art_p, 7.60, 1.18, 5.05, 5.10, white_thresh=244)
            draw = ImageDraw.Draw(cv)
        if show_l2:
            draw.rectangle([px(1.36), px(4.65), px(1.44), px(5.45)], fill=rgba(tok.accent))
        if show_l3:
            draw_rich_text(draw, 1.24, 1.05, 6.20, 1.45, part_no, pt=84.0, bold=True, serif=True, color=tok.watermark, auto_fit=False)
            draw_rich_text(draw, 1.36, 1.98, 5.90, 0.36, f"SECTION {part_no}  ·  CHAPTER TRANSITION", pt=10.5, bold=True, color=tok.accent)
            draw_rich_text(draw, 1.36, 2.52, 6.00, 1.65, spec.title, pt=28.0, bold=True, serif=True, color=tok.primary, line_spacing=1.24, auto_fit=True)
            if spec.takeaway:
                draw_rich_text(draw, 1.64, 4.65, 5.65, 0.85, spec.takeaway, pt=11.5, serif=True, color=tok.ink, line_spacing=1.35)
        return save_2x(cv, output_png)

    if theme == "bento_grid":
        cv = Image.new("RGBA", (W_SS, H_SS), rgba(tok.bg))
        slot = ("cover", "still_life", "apotheca", "still_life")[part_idx % 4]
        art_p = get_pack_artwork(tok.pack_key, slot)
        if show_l1 and art_p:
            paste_cover_crop(cv, art_p, 6.90, 0.72, 5.68, 6.06, radius_in=0.14, border_hex=tok.rule, border_pt=1.0)
        draw = ImageDraw.Draw(cv)
        if show_l2:
            draw = draw_soft_card(cv, 0.68, 0.72, 5.92, 6.06, fill=tok.card, border=tok.rule, border_pt=0.9, radius_in=0.14)
            draw = ImageDraw.Draw(cv)
            draw_color_swatches(draw, 1.08, 5.38, tok.swatches, r_in=0.12, gap_in=1.24, text_hex=tok.muted)
        if show_l3:
            draw_rich_text(draw, 1.08, 1.32, 3.00, 0.42, f"PART {part_no}", pt=13.5, bold=True, serif=True, color=tok.accent)
            draw_rich_text(draw, 1.08, 1.98, 5.10, 1.95, spec.title, pt=27.0, bold=True, serif=True, color=tok.ink, line_spacing=1.24, auto_fit=True)
            if spec.takeaway:
                draw_rich_text(draw, 1.08, 4.18, 5.10, 0.72, spec.takeaway, pt=10.5, color=tok.muted, line_spacing=1.35)
        return save_2x(cv, output_png)

    # theme == "consulting_watermark" (Pack 10)
    cv = Image.new("RGBA", (W_SS, H_SS), rgba(tok.bg))
    draw = _draw_punch_holes_10(cv, tok) if show_l2 else ImageDraw.Draw(cv)
    slot = ("cover", "window", "lighthouse", "sketchbook")[part_idx % 4]
    art_p = get_pack_artwork(tok.pack_key, slot)
    if show_l2:
        draw = draw_soft_card(cv, 6.80, 1.04, 5.84, 5.36, fill="#FFFFFF", border=tok.rule, border_pt=0.9, radius_in=0.12, shadow=True, shadow_alpha=14)
        draw = ImageDraw.Draw(cv)
    if show_l1 and art_p:
        paste_cover_crop(cv, art_p, 6.96, 1.20, 5.52, 4.70, radius_in=0.08)
        draw = draw_washi_tape(cv, 9.24, 0.88, 1.02, 0.34, fill_hex=tok.tint, alpha=198, angle_deg=-4.0)
        draw = ImageDraw.Draw(cv)
    if show_l2:
        draw = draw_soft_card(cv, 1.12, 1.44, 5.18, 4.46, fill=tok.card, border=tok.rule, border_pt=0.9, radius_in=0.12)
        draw = ImageDraw.Draw(cv)
    if show_l3:
        draw = draw_tag_pills(cv, 1.48, 1.84, 3.20, [f"CHAPTER {part_no}"], pt=9.0, fill_hex="#E2F0FA", text_hex=tok.primary, pill_h_in=0.30)
        draw = ImageDraw.Draw(cv)
        draw_rich_text(draw, 1.48, 2.42, 4.46, 1.72, spec.title, pt=25.0, bold=True, color=tok.primary, line_spacing=1.24, auto_fit=True)
        if spec.takeaway:
            draw_rich_text(draw, 1.48, 4.38, 4.46, 0.84, spec.takeaway, pt=10.5, color=tok.muted, line_spacing=1.35)
    return save_2x(cv, output_png)


def render_v8_closing_preview(spec: SlideSpec, deck: DeckSpec, output_png: Path | str, layers: Sequence[str] = ("L1", "L2", "L3")) -> Optional[Path]:
    theme = is_v8_suite_deck(deck, spec)
    if theme is None:
        return None
    pal = get_palette(deck.meta.palette_id)
    tok = resolve_v8_tokens(deck, spec, pal)
    show_l1, show_l2, show_l3 = "L1" in layers, "L2" in layers, "L3" in layers
    cls_title = (spec.title or "感谢聆听 · 敬请批评指正").strip()
    cls_sub = (spec.takeaway or f"{deck.meta.author}  ·  {deck.meta.affiliation}").strip(" ·")

    if theme == "glassmorphism":
        cv = _new_canvas_06(tok)
        if show_l2:
            draw_glass_card(cv, 1.10, 1.18, 11.13, 5.14, fill_hex="#FFFFFF", fill_alpha=218, border_hex="#FFFFFF", radius_in=0.22, shadow=True, shadow_alpha=14)
        art_w = get_pack_artwork(tok.pack_key, "wafer_core")
        if show_l1 and art_w:
            paste_soft_white_blend(cv, art_w, 9.05, 2.05, 2.80, 2.80, white_thresh=248)
        draw = ImageDraw.Draw(cv)
        if show_l3:
            draw_rich_text(draw, 1.62, 1.88, 7.20, 0.40, "THANK YOU  ·  Q & A", pt=12.0, bold=True, color=tok.primary)
            draw_rich_text(draw, 1.62, 2.52, 7.20, 1.56, cls_title, pt=28.0, bold=True, color=tok.ink, line_spacing=1.22, auto_fit=True)
            draw_rich_text(draw, 1.62, 4.32, 7.20, 0.72, cls_sub, pt=11.0, color=tok.muted)
        return save_2x(cv, output_png)

    if theme == "morandi_editorial":
        cv = Image.new("RGBA", (W_SS, H_SS), rgba(tok.bg))
        draw = _draw_chrome_07(cv, spec, deck, tok, show_l2=show_l2, show_l3=show_l3, spine_label="致谢展望")
        art_p = get_pack_artwork(tok.pack_key, "synapse_hub")
        if show_l1 and art_p:
            paste_soft_white_blend(cv, art_p, 8.20, 1.60, 4.40, 3.80, white_thresh=245)
            draw = ImageDraw.Draw(cv)
        if show_l3:
            draw_rich_text(draw, 1.32, 1.48, 7.00, 1.10, "CLOSING", pt=60.0, bold=True, color=tok.watermark, auto_fit=False)
            draw_rich_text(draw, 1.40, 2.38, 6.60, 1.52, cls_title, pt=26.0, bold=True, serif=True, color=tok.primary, line_spacing=1.24, auto_fit=True)
            draw_rich_text(draw, 1.40, 4.18, 6.40, 0.80, cls_sub, pt=11.0, color=tok.muted, line_spacing=1.35)
        return save_2x(cv, output_png)

    if theme == "bento_grid":
        cv = Image.new("RGBA", (W_SS, H_SS), rgba(tok.bg))
        art_p = get_pack_artwork(tok.pack_key, "apotheca")
        if show_l1 and art_p:
            paste_cover_crop(cv, art_p, 7.12, 0.96, 5.44, 5.58, radius_in=0.14, border_hex=tok.rule, border_pt=0.9)
        draw = ImageDraw.Draw(cv)
        if show_l2:
            draw = draw_soft_card(cv, 0.78, 0.96, 6.08, 5.58, fill=tok.card, border=tok.rule, border_pt=0.9, radius_in=0.14)
            draw = ImageDraw.Draw(cv)
            draw_color_swatches(draw, 1.18, 5.12, tok.swatches, r_in=0.12, gap_in=1.24, text_hex=tok.muted)
        if show_l3:
            draw_rich_text(draw, 1.18, 1.68, 5.20, 0.36, "THANK YOU · FINALE", pt=10.5, bold=True, color=tok.accent)
            draw_rich_text(draw, 1.18, 2.28, 5.20, 1.62, cls_title, pt=26.0, bold=True, serif=True, color=tok.ink, line_spacing=1.24, auto_fit=True)
            draw_rich_text(draw, 1.18, 4.14, 5.20, 0.74, cls_sub, pt=10.5, color=tok.muted)
        return save_2x(cv, output_png)

    cv = Image.new("RGBA", (W_SS, H_SS), rgba(tok.bg))
    draw = _draw_punch_holes_10(cv, tok) if show_l2 else ImageDraw.Draw(cv)
    art_p = get_pack_artwork(tok.pack_key, "sketchbook")
    if show_l2:
        draw = draw_soft_card(cv, 1.14, 1.12, 11.46, 5.26, fill=tok.card, border=tok.rule, border_pt=0.9, radius_in=0.14, shadow=True, shadow_alpha=12)
        draw = ImageDraw.Draw(cv)
    if show_l1 and art_p:
        paste_cover_crop(cv, art_p, 7.12, 1.38, 5.18, 4.74, radius_in=0.10)
        draw = draw_washi_tape(cv, 9.28, 1.14, 0.96, 0.32, fill_hex=tok.tint, alpha=198, angle_deg=-4.0)
        draw = ImageDraw.Draw(cv)
    if show_l3:
        draw_rich_text(draw, 1.54, 1.98, 5.28, 0.36, "THANK YOU · SEE YOU NEXT TIDE", pt=10.0, bold=True, color=tok.accent)
        draw_rich_text(draw, 1.54, 2.58, 5.28, 1.56, cls_title, pt=25.0, bold=True, color=tok.primary, line_spacing=1.24, auto_fit=True)
        draw_rich_text(draw, 1.54, 4.44, 5.28, 0.80, cls_sub, pt=10.5, color=tok.muted)
    return save_2x(cv, output_png)


# ===========================================================================
# Content Slide Renderers (13 Unique Layouts per Suite across 6 Micro-Crafted Archetypes)
# ===========================================================================

def _pick_archetype(lid: LayoutId) -> str:
    if lid in (LayoutId.three_line_table, LayoutId.data_dashboard_table, LayoutId.fg_lever_table_savings, LayoutId.pdf_gantt_5yr_matrix):
        return "table_matrix"
    if lid in (LayoutId.pdf_butterfly_vs, LayoutId.dual_compare_cards, LayoutId.quadrant_2x2_matrix, LayoutId.vs_center_wing, LayoutId.fg_swot_windmill_4box, LayoutId.fg_butterfly_vs_bars, LayoutId.fg_risk_response_pills):
        return "compare_vs"
    if lid in (LayoutId.mechanism_3col_flow, LayoutId.funnel_screening_flow, LayoutId.step_ladder_evolution, LayoutId.swimlane_roadmap_grid, LayoutId.timeline_chevron_flow, LayoutId.pdf_ascending_4step_timeline, LayoutId.fg_funnel_aarrr_metrics, LayoutId.fg_pyramid_3d_layers, LayoutId.fg_6step_chevron_flow):
        return "pipeline_ladder"
    if lid in (LayoutId.bento_mosaic_grid, LayoutId.lit_overview_dual_card, LayoutId.fg_value_creation_matrix, LayoutId.fg_u_shape_thinking):
        return "hero_mosaic"
    if lid in (LayoutId.pdf_donut_3sector_right, LayoutId.pdf_banner_dualfig_bottom, LayoutId.pdf_radial_4corner_ring, LayoutId.pdf_center_fig_dual_wings, LayoutId.pdf_tri_column_fig_cards, LayoutId.bg_top_summary_3box, LayoutId.concentric_target_layers, LayoutId.fishbone_cause_matrix, LayoutId.hub_spoke_radial, LayoutId.fg_formula_fraction_card, LayoutId.fg_porter_5forces_pentagon):
        return "editorial_multi"
    return "split_chart"


def _fig_asset_paths(spec: SlideSpec) -> List[Tuple[str, str]]:
    if not spec.figure_spec or not spec.figure_spec.assets:
        return []
    return [(a.png_path, a.label or "") for a in spec.figure_spec.assets if a.png_path and Path(a.png_path).is_file()]


def _draw_theme_card(canvas: Image.Image, tok: V8PaletteTokens, x: float, y: float, w: float, h: float, *, fill: Optional[str] = None, border: Optional[str] = None, radius: float = 0.10, shadow: bool = True) -> ImageDraw.ImageDraw:
    if tok.theme == "glassmorphism":
        return draw_glass_card(canvas, x, y, w, h, fill_hex=fill or "#FFFFFF", fill_alpha=218, border_hex=border or "#FFFFFF", border_alpha=248, radius_in=radius, shadow=shadow, shadow_alpha=10)
    return draw_soft_card(canvas, x, y, w, h, fill=fill or tok.card, border=border or tok.rule, border_pt=0.85, radius_in=radius, shadow=shadow, shadow_alpha=12)


def render_v8_content_preview(spec: SlideSpec, deck: DeckSpec, output_png: Path | str, layers: Sequence[str] = ("L1", "L2", "L3")) -> Optional[Path]:
    theme = is_v8_suite_deck(deck, spec)
    if theme is None:
        return None
    pal = get_palette(deck.meta.palette_id)
    tok = resolve_v8_tokens(deck, spec, pal)
    show_l1, show_l2, show_l3 = "L1" in layers, "L2" in layers, "L3" in layers

    if theme == "glassmorphism":
        cv = _new_canvas_06(tok)
        draw = _draw_chrome_06(cv, spec, deck, tok, show_l2=show_l2, show_l3=show_l3)
        rx0, ry0, rw = 0.54, 1.12, 12.25
    elif theme == "morandi_editorial":
        cv = Image.new("RGBA", (W_SS, H_SS), rgba(tok.bg))
        draw = _draw_chrome_07(cv, spec, deck, tok, show_l2=show_l2, show_l3=show_l3)
        rx0, ry0, rw = 1.24, 1.06, 11.50
    elif theme == "bento_grid":
        cv = Image.new("RGBA", (W_SS, H_SS), rgba(tok.bg))
        draw = _draw_chrome_08(cv, spec, deck, tok, show_l2=show_l2, show_l3=show_l3)
        rx0, ry0, rw = 0.62, 1.08, 12.09
    else:
        cv = Image.new("RGBA", (W_SS, H_SS), rgba(tok.bg))
        draw = _draw_chrome_10(cv, spec, deck, tok, show_l2=show_l2, show_l3=show_l3)
        rx0, ry0, rw = 0.92, 1.10, 11.82

    dd = _safe_dd(spec)
    assets = _fig_asset_paths(spec)
    insights = list(spec.insights or [])
    kpis = list(spec.kpis or [])
    arch = _pick_archetype(spec.layout_id)
    art_slot = str(dd.get("artwork_slot") or "").strip()
    art_p = get_pack_artwork(tok.pack_key, art_slot) if art_slot else None

    # Takeaway banner band at ry0
    banner_h = 0.56
    if show_l2:
        fill_b = tok.card_soft if theme in ("bento_grid", "consulting_watermark") else tok.card
        bdr_b = tok.accent if theme == "morandi_editorial" else tok.rule
        draw = _draw_theme_card(cv, tok, rx0, ry0, rw, banner_h, fill=fill_b, border=bdr_b, radius=0.08, shadow=(theme == "glassmorphism"))
        draw = ImageDraw.Draw(cv)
        if theme == "morandi_editorial":
            draw.rectangle([px(rx0), px(ry0 + 0.12), px(rx0 + 0.06), px(ry0 + banner_h - 0.12)], fill=rgba(tok.accent))
    if show_l3 and spec.takeaway:
        draw_rich_text(draw, rx0 + 0.20, ry0 + 0.08, rw - 0.40, banner_h - 0.16, spec.takeaway, pt=10.4, bold=True, color=tok.ink, valign="middle", auto_fit=True)

    by0 = ry0 + banner_h + 0.16
    bh = 6.82 - by0

    # Dispatch cleanly across the 6 high-craft layout archetypes
    if arch == "table_matrix":
        td = spec.table_data
        has_fig = bool(assets)
        tbl_w = rw * 0.56 if has_fig else rw
        if show_l2:
            draw = _draw_theme_card(cv, tok, rx0, by0, tbl_w, bh * 0.72, radius=0.10)
            draw = ImageDraw.Draw(cv)
        if td and td.headers and td.rows:
            n_c = len(td.headers)
            fracs = [1.55] + [1.0] * max(1, n_c - 1)
            if show_l3:
                draw_mini_table(
                    draw, rx0 + 0.22, by0 + 0.20, tbl_w - 0.44, fracs[:n_c],
                    td.headers, td.rows[:6],
                    head_bg=tok.card_soft, head_fg=tok.primary, rule_hex=tok.rule,
                    ink_hex=tok.ink, muted_hex=tok.muted, accent_col=n_c - 1, accent_hex=tok.accent,
                    row_h_in=min(0.42, (bh * 0.62) / max(2, len(td.rows) + 1)), pt=8.8,
                )
        elif dd.get("levers"):
            rows = [[lv[0], lv[1], f"{lv[2]} | {lv[3]}"] for lv in dd["levers"][:5]]
            if show_l3:
                draw_mini_table(
                    draw, rx0 + 0.22, by0 + 0.20, tbl_w - 0.44, [1.4, 1.0, 1.5],
                    ["监测 / 杠杆项", "特征说明", "核心指标"], rows,
                    head_bg=tok.card_soft, head_fg=tok.primary, rule_hex=tok.rule,
                    ink_hex=tok.ink, muted_hex=tok.muted, accent_col=2, accent_hex=tok.accent,
                    row_h_in=0.40, pt=8.6,
                )
        # Bottom insight strip under table
        bot_y = by0 + bh * 0.75
        bot_h = bh * 0.25
        n_ins = max(1, min(3, len(insights)))
        cw = (tbl_w - 0.18 * (n_ins - 1)) / n_ins
        for i in range(min(3, len(insights))):
            ix = rx0 + i * (cw + 0.18)
            ins = insights[i]
            if show_l2:
                draw = _draw_theme_card(cv, tok, ix, bot_y, cw, bot_h, fill=tok.card_soft if i == 0 else tok.card, radius=0.08, shadow=False)
                draw = ImageDraw.Draw(cv)
            if show_l3:
                draw_rich_text(draw, ix + 0.14, bot_y + 0.10, cw - 0.28, 0.28, ins.heading, pt=9.8, bold=True, serif=tok.serif_heading, color=tok.primary)
                draw_rich_text(draw, ix + 0.14, bot_y + 0.40, cw - 0.28, bot_h - 0.48, _clean_text(ins.body), pt=8.4, color=tok.muted, line_spacing=1.22, auto_fit=True)
        if has_fig:
            fx = rx0 + tbl_w + 0.20
            fw = rw - tbl_w - 0.20
            if show_l1 or show_l2:
                draw = draw_engine_frame(cv, fx, by0, fw, bh, assets[0][0] if show_l1 else None, assets[0][1] or spec.figure_spec.caption if show_l3 else "", fill=tok.card, border=tok.rule, cap_color=tok.primary, dot_dark=tok.primary, dot_soft=tok.rule, radius_in=0.10)
                draw = ImageDraw.Draw(cv)

    elif arch == "compare_vs":
        # Two contrasted side columns + optional right figure or quantitative bar ledger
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
                if show_l2:
                    draw = _draw_theme_card(cv, tok, cx, by0, col_w, bh, fill=bg_c, radius=0.10)
                    draw = ImageDraw.Draw(cv)
                    draw.rectangle([px(cx), px(by0), px(cx + col_w), px(by0 + 0.44)], fill=rgba(tok.primary if ci == 1 else tok.secondary))
                if show_l3:
                    draw_rich_text(draw, cx + 0.16, by0, col_w - 0.32, 0.44, hdr_txt, pt=10.5, bold=True, color="#FFFFFF", valign="middle")
                    n_r = max(1, min(6, len(rows_dd)))
                    row_h = (bh - 0.66) / n_r
                    for ri, rw_item in enumerate(rows_dd[:6]):
                        lbl = str(rw_item[0])
                        val = float(rw_item[val_idx]) if len(rw_item) > val_idx else 0.0
                        ry = by0 + 0.58 + ri * row_h
                        draw_progress_bar_row(draw, cx + 0.20, ry + 0.06, col_w - 0.40, lbl, f"{val:.1f} 样方", val / max(1e-6, max_v), bar_hex=bar_c, track_hex="#E2E8F0", label_hex=tok.ink, val_hex=bar_c, pt=9.2)
        else:
            if not insights and pairs_dd:
                left_pts = [(str(p[0]), str(p[1])) for p in pairs_dd[:4] if len(p) >= 2]
                right_pts = [(f"{p[2]} · {p[0]}", str(p[3])) for p in pairs_dd[:4] if len(p) >= 4]
            elif len(insights) >= 4:
                left_pts = [(ins.heading, _clean_text(ins.body)) for ins in insights[: len(insights) // 2]]
                right_pts = [(ins.heading, _clean_text(ins.body)) for ins in insights[len(insights) // 2 :]]
            else:
                left_pts = [(ins.heading, _clean_text(ins.body)) for ins in insights[:2]]
                right_pts = [(ins.heading, _clean_text(ins.body)) for ins in (insights[2:4] or insights[:1])]
            for ci, (hdr_txt, pts, acc_c, bg_c) in enumerate([
                (left_hdr, left_pts, tok.secondary, tok.card),
                (right_hdr, right_pts, tok.accent if theme != "glassmorphism" else tok.primary, tok.card_soft),
            ]):
                cx = rx0 + ci * (col_w + 0.22)
                if show_l2:
                    draw = _draw_theme_card(cv, tok, cx, by0, col_w, bh, fill=bg_c, radius=0.10)
                    draw = ImageDraw.Draw(cv)
                    draw.rectangle([px(cx), px(by0), px(cx + col_w), px(by0 + 0.42)], fill=rgba(tok.primary if ci == 1 else tok.muted))
                if show_l3:
                    draw_rich_text(draw, cx + 0.16, by0, col_w - 0.32, 0.42, hdr_txt, pt=10.5, bold=True, color="#FFFFFF", valign="middle")
                    row_h = (bh - 0.62) / max(1, len(pts))
                    for ri, (ih, ib) in enumerate(pts):
                        ry = by0 + 0.56 + ri * row_h
                        if ri > 0 and show_l2:
                            draw_dashed_line(draw, cx + 0.18, ry - 0.08, cx + col_w - 0.18, ry - 0.08, color=tok.rule, width_pt=0.8)
                        draw_rich_text(draw, cx + 0.20, ry, col_w - 0.40, 0.28, f"0{ri + 1} · {ih}", pt=10.2, bold=True, serif=tok.serif_heading, color=acc_c)
                        draw_rich_text(draw, cx + 0.20, ry + 0.30, col_w - 0.40, max(0.36, row_h - 0.38), ib, pt=8.8, color=tok.ink, line_spacing=1.26, auto_fit=True)
        if has_fig:
            fx = rx0 + main_w + 0.22
            fw = rw - main_w - 0.22
            if show_l1 or show_l2:
                draw = draw_engine_frame(cv, fx, by0, fw, bh, assets[0][0] if show_l1 else None, (assets[0][1] or spec.figure_spec.caption) if show_l3 else "", fill=tok.card, border=tok.rule, cap_color=tok.primary, dot_dark=tok.primary, dot_soft=tok.rule, radius_in=0.10)
                draw = ImageDraw.Draw(cv)

    elif arch == "pipeline_ladder":
        steps = dd.get("steps") or dd.get("stages") or dd.get("tiers") or dd.get("bands") or [
            (ins.heading, _clean_text(ins.body)) for ins in insights
        ]
        steps = list(steps)[:5]
        badges_dd = list(dd.get("badges") or [])
        has_fig = bool(assets) or bool(art_p)
        has_bot_badges = (not has_fig) and bool(badges_dd)
        top_h = bh * 0.44 if has_fig else (bh * 0.68 if has_bot_badges else bh * 0.94)
        n_st = max(1, len(steps))
        sw_card = (rw - 0.18 * (n_st - 1)) / n_st
        for si, st in enumerate(steps):
            sx = rx0 + si * (sw_card + 0.18)
            if isinstance(st, (list, tuple)):
                sh = str(st[0])
                sb = str(st[1]) if len(st) > 1 else ""
            else:
                sh, sb = str(st), ""
            is_last = si == n_st - 1
            if show_l2:
                fill_s = tok.dark_anchor if (theme == "bento_grid" and is_last) else tok.card
                draw = _draw_theme_card(cv, tok, sx, by0, sw_card, top_h, fill=fill_s, border=tok.accent if is_last else tok.rule, radius=0.10)
                draw = ImageDraw.Draw(cv)
                if si < n_st - 1:
                    draw_arrow_connector(draw, sx + sw_card + 0.02, by0 + top_h * 0.5, sx + sw_card + 0.16, by0 + top_h * 0.5, color=tok.primary, width_pt=1.0)
            if show_l3:
                h_col = "#FFFFFF" if (theme == "bento_grid" and is_last) else (tok.accent if is_last else tok.primary)
                b_col = "#E7F0EA" if (theme == "bento_grid" and is_last) else tok.ink
                draw_rich_text(draw, sx + 0.14, by0 + 0.12, sw_card - 0.28, 0.24, f"STEP 0{si + 1}", pt=8.0, bold=True, color=h_col)
                draw_rich_text(draw, sx + 0.14, by0 + 0.36, sw_card - 0.28, 0.36, sh[:14], pt=10.8, bold=True, serif=tok.serif_heading, color=h_col)
                draw_rich_text(draw, sx + 0.14, by0 + 0.76, sw_card - 0.28, max(0.40, top_h - 0.86), _clean_text(sb), pt=8.8, color=b_col, line_spacing=1.26, auto_fit=True)
        bot_y = by0 + top_h + 0.16
        bot_h = bh - top_h - 0.16
        if assets and bot_h > 1.2:
            if len(assets) >= 2:
                half_w = (rw - 0.20) * 0.5
                draw = draw_engine_frame(cv, rx0, bot_y, half_w, bot_h, assets[0][0] if show_l1 else None, assets[0][1] if show_l3 else "", fill=tok.card, border=tok.rule, cap_color=tok.primary, dot_dark=tok.primary, dot_soft=tok.rule, radius_in=0.10)
                draw = draw_engine_frame(cv, rx0 + half_w + 0.20, bot_y, half_w, bot_h, assets[1][0] if show_l1 else None, assets[1][1] if show_l3 else "", fill=tok.card, border=tok.rule, cap_color=tok.primary, dot_dark=tok.primary, dot_soft=tok.rule, radius_in=0.10)
            else:
                draw = draw_engine_frame(cv, rx0, bot_y, rw * 0.62, bot_h, assets[0][0] if show_l1 else None, (assets[0][1] or spec.figure_spec.caption) if show_l3 else "", fill=tok.card, border=tok.rule, cap_color=tok.primary, dot_dark=tok.primary, dot_soft=tok.rule, radius_in=0.10)
                draw = _draw_theme_card(cv, tok, rx0 + rw * 0.64, bot_y, rw * 0.36, bot_h, fill=tok.card_soft, radius=0.10)
                draw = ImageDraw.Draw(cv)
                if show_l3:
                    for ki, kp in enumerate(kpis[:2]):
                        kv = kp.value if hasattr(kp, "value") else kp[0]
                        kl = kp.label if hasattr(kp, "label") else kp[1]
                        draw_rich_text(draw, rx0 + rw * 0.66, bot_y + 0.26 + ki * 1.05, rw * 0.32, 0.44, kv, pt=18.0, bold=True, color=tok.primary)
                        draw_rich_text(draw, rx0 + rw * 0.66, bot_y + 0.70 + ki * 1.05, rw * 0.32, 0.30, kl, pt=8.8, color=tok.muted)
        elif art_p and bot_h > 1.2:
            if show_l2:
                draw = _draw_theme_card(cv, tok, rx0, bot_y, rw, bot_h, radius=0.10)
                draw = ImageDraw.Draw(cv)
            if show_l1:
                paste_cover_crop(cv, art_p, rx0 + 0.14, bot_y + 0.12, rw * 0.44, bot_h - 0.24, radius_in=0.08)
                draw = ImageDraw.Draw(cv)
            if show_l3:
                sticky = str(dd.get("sticky_note") or spec.takeaway or "")
                draw_rich_text(draw, rx0 + rw * 0.48, bot_y + 0.24, rw * 0.49, bot_h - 0.48, sticky, pt=11.0, bold=True, color=tok.ink, line_spacing=1.35)
        elif badges_dd and bot_h > 0.7:
            bw_b = (rw - 0.18 * (len(badges_dd[:4]) - 1)) / max(1, len(badges_dd[:4]))
            for bi, b_txt in enumerate(badges_dd[:4]):
                bx = rx0 + bi * (bw_b + 0.18)
                if show_l2:
                    draw = _draw_theme_card(cv, tok, bx, bot_y, bw_b, bot_h, fill=tok.card_soft if bi % 2 == 0 else tok.tint, radius=0.08, shadow=False)
                    draw = ImageDraw.Draw(cv)
                    draw.rectangle([px(bx), px(bot_y + 0.14), px(bx + 0.07), px(bot_y + bot_h - 0.14)], fill=rgba(tok.primary if bi % 2 == 0 else tok.accent))
                if show_l3:
                    draw_rich_text(draw, bx + 0.18, bot_y + 0.12, bw_b - 0.30, 0.26, f"CORE PILLAR 0{bi + 1}", pt=8.2, bold=True, color=tok.accent)
                    draw_rich_text(draw, bx + 0.18, bot_y + 0.42, bw_b - 0.30, bot_h - 0.54, str(b_txt), pt=11.5, bold=True, serif=tok.serif_heading, color=tok.primary, valign="middle")

    elif arch == "hero_mosaic":
        # Asymmetric Bento / Mosaic Grid: Left dense cards + telemetry/swatches, Right Artwork or Chart
        left_w = rw * 0.56
        right_w = rw - left_w - 0.22
        rx_col = rx0 + left_w + 0.22
        n_cards = max(1, min(4, len(insights)))
        cw = (left_w - 0.18) * 0.5
        ch = (bh - 0.96) * 0.5 if n_cards > 2 else (bh - 0.80)
        for idx, ins in enumerate(insights[:4]):
            col_i, row_i = idx % 2, idx // 2
            cx = rx0 + col_i * (cw + 0.18)
            cy = by0 + row_i * (ch + 0.16)
            if show_l2:
                is_dark = (theme == "bento_grid" and idx == 0)
                draw = _draw_theme_card(cv, tok, cx, cy, cw, ch, fill=tok.dark_anchor if is_dark else tok.card, radius=0.10)
                draw = ImageDraw.Draw(cv)
            if show_l3:
                is_dark = (theme == "bento_grid" and idx == 0)
                hc = "#FFFFFF" if is_dark else tok.primary
                bc = "#E4ECE6" if is_dark else tok.ink
                draw_rich_text(draw, cx + 0.16, cy + 0.14, cw - 0.32, 0.32, ins.heading, pt=10.5, bold=True, serif=tok.serif_heading, color=hc)
                draw_rich_text(draw, cx + 0.16, cy + 0.48, cw - 0.32, max(0.36, ch - 0.58), _clean_text(ins.body), pt=8.8, color=bc, line_spacing=1.24, auto_fit=True)
        # Bottom left accent strip (swatches / progress bars / sticky note)
        foot_y = by0 + bh - 0.68
        if show_l2:
            draw = _draw_theme_card(cv, tok, rx0, foot_y, left_w, 0.68, fill=tok.tint if theme == "consulting_watermark" else tok.card_soft, radius=0.08, shadow=False)
            draw = ImageDraw.Draw(cv)
        if show_l3:
            if dd.get("swatches"):
                draw_color_swatches(draw, rx0 + 0.22, foot_y + 0.12, dd["swatches"][:5], r_in=0.11, gap_in=1.18, text_hex=tok.muted)
            elif dd.get("telemetry"):
                t0 = dd["telemetry"][0]
                draw_progress_bar_row(draw, rx0 + 0.20, foot_y + 0.14, left_w - 0.40, t0[0], t0[1], t0[2], bar_hex=tok.primary, track_hex="#DCE6F5", label_hex=tok.ink, val_hex=tok.primary, pt=8.6)
            elif dd.get("sticky_note"):
                draw_rich_text(draw, rx0 + 0.20, foot_y + 0.10, left_w - 0.40, 0.48, dd["sticky_note"], pt=9.5, bold=True, color=tok.ink, valign="middle")
            else:
                draw_tag_pills(cv, rx0 + 0.16, foot_y + 0.18, left_w - 0.32, [f"{(k.value if hasattr(k, 'value') else k[0])} {(k.label if hasattr(k, 'label') else k[1])}" for k in kpis[:3]], pt=8.4, fill_hex="#FFFFFF", text_hex=tok.primary, border_hex=tok.rule, pill_h_in=0.30)
                draw = ImageDraw.Draw(cv)
        # Right column: Artwork top + Chart bottom OR full Chart
        if art_p and assets:
            top_ah = bh * 0.46
            if show_l2:
                draw = _draw_theme_card(cv, tok, rx_col, by0, right_w, top_ah, radius=0.10)
                draw = ImageDraw.Draw(cv)
            if show_l1:
                if theme in ("glassmorphism", "morandi_editorial"):
                    paste_soft_white_blend(cv, art_p, rx_col + 0.18, by0 + 0.12, right_w - 0.36, top_ah - 0.24, white_thresh=245)
                else:
                    paste_cover_crop(cv, art_p, rx_col + 0.12, by0 + 0.12, right_w - 0.24, top_ah - 0.24, radius_in=0.08)
            draw = draw_engine_frame(cv, rx_col, by0 + top_ah + 0.16, right_w, bh - top_ah - 0.16, assets[0][0] if show_l1 else None, assets[0][1] if show_l3 else "", fill=tok.card, border=tok.rule, cap_color=tok.primary, dot_dark=tok.primary, dot_soft=tok.rule, radius_in=0.10)
        elif assets:
            draw = draw_engine_frame(cv, rx_col, by0, right_w, bh, assets[0][0] if show_l1 else None, (assets[0][1] or spec.figure_spec.caption) if show_l3 else "", fill=tok.card, border=tok.rule, cap_color=tok.primary, dot_dark=tok.primary, dot_soft=tok.rule, radius_in=0.10)
        elif art_p:
            draw = _draw_theme_card(cv, tok, rx_col, by0, right_w, bh, radius=0.10)
            if show_l1:
                paste_cover_crop(cv, art_p, rx_col + 0.14, by0 + 0.14, right_w - 0.28, bh - 0.28, radius_in=0.08)

    elif arch == "editorial_multi":
        # 3 horizontal summary cards at top + wide visual showcase / artwork + chart bottom
        n_top = max(1, min(3, len(insights)))
        top_h = 1.64
        cw = (rw - 0.18 * (n_top - 1)) / n_top
        for i in range(min(3, len(insights))):
            ix = rx0 + i * (cw + 0.18)
            ins = insights[i]
            if show_l2:
                draw = _draw_theme_card(cv, tok, ix, by0, cw, top_h, radius=0.10)
                draw = ImageDraw.Draw(cv)
                draw.rounded_rectangle([px(ix + 0.16), px(by0 + 0.14), px(ix + 0.54), px(by0 + 0.44)], radius=px(0.06), fill=rgba(tok.accent if i == 1 else tok.primary))
            if show_l3:
                draw_rich_text(draw, ix + 0.16, by0 + 0.14, 0.38, 0.30, f"0{i + 1}", pt=9.0, bold=True, color="#FFFFFF", align="center", valign="middle", auto_fit=False)
                draw_rich_text(draw, ix + 0.64, by0 + 0.14, cw - 0.80, 0.30, ins.heading, pt=10.5, bold=True, serif=tok.serif_heading, color=tok.primary, valign="middle")
                draw_rich_text(draw, ix + 0.16, by0 + 0.52, cw - 0.32, top_h - 0.64, _clean_text(ins.body), pt=8.8, color=tok.ink, line_spacing=1.24, auto_fit=True)
        bot_y = by0 + top_h + 0.18
        bot_h = bh - top_h - 0.18
        if art_p and assets:
            w_l = (rw - 0.22) * 0.52
            if show_l2:
                draw = _draw_theme_card(cv, tok, rx0, bot_y, w_l, bot_h, radius=0.10)
            if show_l1:
                if theme in ("glassmorphism", "morandi_editorial"):
                    paste_soft_white_blend(cv, art_p, rx0 + 0.16, bot_y + 0.14, w_l - 0.32, bot_h - 0.28, white_thresh=245)
                else:
                    paste_cover_crop(cv, art_p, rx0 + 0.14, bot_y + 0.14, w_l - 0.28, bot_h - 0.28, radius_in=0.08)
            draw = draw_engine_frame(cv, rx0 + w_l + 0.22, bot_y, rw - w_l - 0.22, bot_h, assets[0][0] if show_l1 else None, (assets[0][1] or spec.figure_spec.caption) if show_l3 else "", fill=tok.card, border=tok.rule, cap_color=tok.primary, dot_dark=tok.primary, dot_soft=tok.rule, radius_in=0.10)
        elif assets:
            w_l = (rw - 0.22) * 0.58 if len(insights) >= 4 else rw
            draw = draw_engine_frame(cv, rx0, bot_y, w_l, bot_h, assets[0][0] if show_l1 else None, (assets[0][1] or spec.figure_spec.caption) if show_l3 else "", fill=tok.card, border=tok.rule, cap_color=tok.primary, dot_dark=tok.primary, dot_soft=tok.rule, radius_in=0.10)
            if len(insights) >= 4:
                draw = _draw_theme_card(cv, tok, rx0 + w_l + 0.22, bot_y, rw - w_l - 0.22, bot_h, fill=tok.card_soft, radius=0.10)
                draw = ImageDraw.Draw(cv)
                if show_l3:
                    ins4 = insights[3]
                    draw_rich_text(draw, rx0 + w_l + 0.42, bot_y + 0.20, rw - w_l - 0.62, 0.34, ins4.heading, pt=11.0, bold=True, serif=tok.serif_heading, color=tok.accent)
                    draw_rich_text(draw, rx0 + w_l + 0.42, bot_y + 0.58, rw - w_l - 0.62, bot_h - 0.78, _clean_text(ins4.body), pt=9.2, color=tok.ink, line_spacing=1.32, auto_fit=True)
        elif art_p:
            draw = _draw_theme_card(cv, tok, rx0, bot_y, rw, bot_h, radius=0.10)
            if show_l1:
                paste_cover_crop(cv, art_p, rx0 + 0.16, bot_y + 0.14, rw * 0.55, bot_h - 0.28, radius_in=0.08)
                draw = ImageDraw.Draw(cv)
            if show_l3 and dd.get("forces"):
                for fi, (fh, fb) in enumerate(dd["forces"][:5]):
                    draw_rich_text(draw, rx0 + rw * 0.58, bot_y + 0.18 + fi * 0.58, rw * 0.39, 0.52, f"**{fh}**：{fb}", pt=8.6, color=tok.muted, bold_color=tok.primary, line_spacing=1.2)
        else:
            # Rich 2x2 or progress fallback (never hollow!)
            draw = _draw_theme_card(cv, tok, rx0, bot_y, rw, bot_h, radius=0.10)
            draw = ImageDraw.Draw(cv)
            if show_l3:
                for ki, kp in enumerate(kpis[:3]):
                    kv = kp.value if hasattr(kp, "value") else kp[0]
                    kl = kp.label if hasattr(kp, "label") else kp[1]
                    kx = rx0 + 0.30 + ki * ((rw - 0.60) / max(1, min(3, len(kpis))))
                    draw_rich_text(draw, kx, bot_y + 0.36, 3.20, 0.56, kv, pt=22.0, bold=True, color=tok.primary)
                    draw_rich_text(draw, kx, bot_y + 0.98, 3.20, 0.36, kl, pt=9.5, color=tok.muted)

    else:
        # "split_chart": Alternates Left Chart / Right Cards depending on slide_no parity
        chart_left = (spec.slide_no % 2 == 0)
        fig_w = rw * 0.54
        txt_w = rw - fig_w - 0.24
        fx = rx0 if chart_left else (rx0 + txt_w + 0.24)
        tx = (rx0 + fig_w + 0.24) if chart_left else rx0
        if assets:
            if len(assets) >= 2:
                top_fh = bh * 0.54
                draw = draw_engine_frame(cv, fx, by0, fig_w, top_fh, assets[0][0] if show_l1 else None, assets[0][1] if show_l3 else "", fill=tok.card, border=tok.rule, cap_color=tok.primary, dot_dark=tok.primary, dot_soft=tok.rule, radius_in=0.10)
                draw = draw_engine_frame(cv, fx, by0 + top_fh + 0.14, fig_w, bh - top_fh - 0.14, assets[1][0] if show_l1 else None, assets[1][1] if show_l3 else "", fill=tok.card, border=tok.rule, cap_color=tok.primary, dot_dark=tok.primary, dot_soft=tok.rule, radius_in=0.10)
            else:
                draw = draw_engine_frame(cv, fx, by0, fig_w, bh, assets[0][0] if show_l1 else None, (assets[0][1] or spec.figure_spec.caption) if show_l3 else "", fill=tok.card, border=tok.rule, cap_color=tok.primary, dot_dark=tok.primary, dot_soft=tok.rule, radius_in=0.10)
        elif art_p:
            draw = _draw_theme_card(cv, tok, fx, by0, fig_w, bh, radius=0.10)
            if show_l1:
                paste_cover_crop(cv, art_p, fx + 0.14, by0 + 0.14, fig_w - 0.28, bh - 0.28, radius_in=0.08)
        n_ins = max(1, min(3, len(insights)))
        card_h = (bh - 0.16 * (n_ins - 1)) / n_ins
        for i in range(min(3, len(insights))):
            cy = by0 + i * (card_h + 0.16)
            ins = insights[i]
            if show_l2:
                draw = _draw_theme_card(cv, tok, tx, cy, txt_w, card_h, fill=tok.card_soft if (theme == "consulting_watermark" and i == 0) else tok.card, radius=0.10)
                draw = ImageDraw.Draw(cv)
            if show_l3:
                draw_rich_text(draw, tx + 0.18, cy + 0.14, txt_w - 0.36, 0.32, f"0{i + 1} · {ins.heading}", pt=10.8, bold=True, serif=tok.serif_heading, color=tok.accent if i == 1 else tok.primary)
                draw_rich_text(draw, tx + 0.18, cy + 0.48, txt_w - 0.36, max(0.36, card_h - 0.58), _clean_text(ins.body), pt=9.2, color=tok.ink, line_spacing=1.28, auto_fit=True)

    return save_2x(cv, output_png)
