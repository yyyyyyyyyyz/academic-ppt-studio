"""Pure-Memory Institutional Branding & Logo Inserter for python-pptx.

Compliance red line:
- Zero built-in university logo images or SVGs.
- Zero server-side disk storage or logging of user-uploaded logos.
- Decodes base64 strictly into transient in-memory `io.BytesIO` streams, inserts native
  aspect-locked Picture shapes via `slide.shapes.add_picture(..., height=...)`, and
  immediately closes/discards every stream inside `finally` blocks.
"""

from __future__ import annotations

import base64
import io
from dataclasses import dataclass
from typing import Optional, Sequence, Tuple

from lxml import etree
from PIL import Image
from pptx.oxml.ns import qn
from pptx.util import Inches

from ..schemas.deck_spec import (
    CoverTemplateId,
    DeckSpec,
    InstitutionBranding,
    LayoutId,
    SlideSpec,
    SlideType,
    TemplatePackId,
)

MAX_LOGO_DECODED_BYTES = 5 * 1024 * 1024  # 5 MB safety ceiling
MAX_LOGO_DIM_PX = 1600


@dataclass(frozen=True)
class LogoSlotIn:
    left_in: float
    top_in: float
    max_w_in: float
    target_h_in: float
    align: str  # "left" | "center" | "right"
    is_dark_bg: bool
    remove_shape_names: Tuple[str, ...] = ()
    remove_shape_prefixes: Tuple[str, ...] = ()


@dataclass
class PreparedBranding:
    logo_bytes: Optional[bytes] = None
    logo_white_bytes: Optional[bytes] = None
    show_on_cover: bool = True
    show_on_content_slides: bool = True
    show_on_closing: bool = True
    cover_position: str = "top_left"
    content_position: str = "header_right"

    @property
    def has_logo(self) -> bool:
        return bool(self.logo_bytes or self.logo_white_bytes)

    def clear(self) -> None:
        self.logo_bytes = None
        self.logo_white_bytes = None


def decode_logo_bytes(raw_or_data_url: Optional[str]) -> Optional[bytes]:
    """Decode base64/DataURL image strictly in memory and normalize to RGBA PNG bytes."""
    if not raw_or_data_url:
        return None
    txt = raw_or_data_url.strip()
    if not txt:
        return None
    if txt.startswith("data:"):
        comma_idx = txt.find(",")
        if comma_idx < 0:
            return None
        header = txt[:comma_idx].lower()
        if ";base64" not in header:
            return None
        txt = txt[comma_idx + 1 :].strip()

    try:
        decoded = base64.b64decode(txt, validate=False)
    except Exception:
        return None

    if not decoded or len(decoded) > MAX_LOGO_DECODED_BYTES:
        return None

    in_bio = io.BytesIO(decoded)
    out_bio = io.BytesIO()
    try:
        with Image.open(in_bio) as im:
            im.load()
            w, h = im.size
            if w <= 0 or h <= 0:
                return None
            if max(w, h) > MAX_LOGO_DIM_PX:
                sc = MAX_LOGO_DIM_PX / float(max(w, h))
                im = im.resize((max(1, int(round(w * sc))), max(1, int(round(h * sc)))), Image.Resampling.LANCZOS)
            rgba = im.convert("RGBA")
            rgba.save(out_bio, format="PNG")
            return out_bio.getvalue()
    except Exception:
        return None
    finally:
        in_bio.close()
        out_bio.close()


def prepare_branding(branding: Optional[InstitutionBranding]) -> PreparedBranding:
    if branding is None:
        return PreparedBranding()
    logo_b = decode_logo_bytes(branding.logo_base64)
    white_b = decode_logo_bytes(branding.logo_white_base64)
    return PreparedBranding(
        logo_bytes=logo_b,
        logo_white_bytes=white_b,
        show_on_cover=bool(branding.show_on_cover),
        show_on_content_slides=bool(branding.show_on_content_slides),
        show_on_closing=bool(branding.show_on_closing),
        cover_position=branding.cover_position or "top_left",
        content_position=branding.content_position or "header_right",
    )


def merge_branding_text_into_deck(deck: DeckSpec, branding: Optional[InstitutionBranding]) -> DeckSpec:
    """Return a pure-text copy of DeckSpec updated with branding signature fields (never stores logo base64)."""
    if branding is None:
        return deck
    copied = deck.model_copy(deep=True)
    uz = (branding.university_zh or "").strip()
    ue = (branding.university_en or "").strip()
    dep = (branding.department or "").strip()
    if uz:
        copied.meta.university_zh = uz
    if ue:
        copied.meta.university_en = ue
    if dep:
        copied.meta.department = dep
    if uz or dep:
        if uz and dep:
            copied.meta.affiliation = dep if dep.startswith(uz) else f"{uz} · {dep}"
        else:
            copied.meta.affiliation = uz or dep
    if (branding.author or "").strip():
        copied.meta.author = branding.author.strip()
    if (branding.advisor or "").strip():
        copied.meta.advisor = branding.advisor.strip()
    if (branding.date_str or "").strip():
        copied.meta.date_str = branding.date_str.strip()
    return copied


def resolve_logo_slot(spec: SlideSpec, deck: DeckSpec, prepared: PreparedBranding) -> Optional[LogoSlotIn]:
    """Mirror `frontend/src/utils/logoPlacement.ts` 1:1 on the 13.333 x 7.5 in canvas."""
    cover_tpl = deck.meta.cover_template or CoverTemplateId.hero_band_bottom_bar
    header_variant = spec.header_variant or "nav_tabs"
    is_pdf = spec.layout_id.value.startswith("pdf_")

    # 1. Cover slide (Slide 1): fixed target height 0.58-0.60 in (spec: 0.55-0.65 in)
    if spec.slide_type == SlideType.cover or spec.layout_id == LayoutId.cover:
        if not prepared.show_on_cover:
            return None
        is_right = prepared.cover_position == "top_right"

        if cover_tpl == CoverTemplateId.top_bottom_bands_framed:
            return LogoSlotIn(
                left_in=10.12 if is_right else 0.72,
                top_in=0.52,
                max_w_in=2.50,
                target_h_in=0.60,
                align="right" if is_right else "left",
                is_dark_bg=True,
                remove_shape_names=("L3_nav_crest",),
                remove_shape_prefixes=("L2_cov_crest",),
            )

        if cover_tpl == CoverTemplateId.chevron_v_cut_banner:
            return LogoSlotIn(
                left_in=10.18 if is_right else 0.64,
                top_in=0.44,
                max_w_in=2.50,
                target_h_in=0.60,
                align="right" if is_right else "left",
                is_dark_bg=True,
                remove_shape_names=("L3_nav_crest",),
                remove_shape_prefixes=("L2_cov_crest",),
            )

        if cover_tpl == CoverTemplateId.left_aligned_rounded_panel:
            if is_right:
                return LogoSlotIn(
                    left_in=7.20,
                    top_in=0.19,
                    max_w_in=2.28,
                    target_h_in=0.58,
                    align="right",
                    is_dark_bg=False,
                    remove_shape_names=("L3_nav_crest",),
                    remove_shape_prefixes=("L2_cov_crest",),
                )
            return LogoSlotIn(
                left_in=0.56,
                top_in=0.19,
                max_w_in=2.50,
                target_h_in=0.58,
                align="left",
                is_dark_bg=False,
            )

        if cover_tpl == CoverTemplateId.floating_rounded_hero_card:
            if is_right:
                return LogoSlotIn(
                    left_in=7.20,
                    top_in=0.27,
                    max_w_in=2.28,
                    target_h_in=0.58,
                    align="right",
                    is_dark_bg=False,
                    remove_shape_names=("L3_nav_crest",),
                    remove_shape_prefixes=("L2_cov_crest",),
                )
            return LogoSlotIn(
                left_in=0.46,
                top_in=0.30,
                max_w_in=2.50,
                target_h_in=0.58,
                align="left",
                is_dark_bg=False,
                remove_shape_prefixes=("L2_cov_menu_rule_",),
            )

        # Suite 01 (`hero_band_bottom_bar`)
        if is_right:
            return LogoSlotIn(
                left_in=7.20,
                top_in=0.31,
                max_w_in=2.28,
                target_h_in=0.58,
                align="right",
                is_dark_bg=False,
                remove_shape_names=("L3_nav_crest",),
                remove_shape_prefixes=("L2_cov_crest",),
            )
        return LogoSlotIn(
            left_in=0.60,
            top_in=0.36,
            max_w_in=2.50,
            target_h_in=0.58,
            align="left",
            is_dark_bg=False,
            remove_shape_prefixes=("L2_cov_menu_rule_",),
        )

    # 2. Closing slide (Slide 20): target height 0.58-0.60 in
    if spec.slide_type == SlideType.closing or spec.layout_id == LayoutId.closing:
        if not prepared.show_on_closing:
            return None
        is_right = prepared.cover_position == "top_right"

        if cover_tpl == CoverTemplateId.top_bottom_bands_framed:
            return LogoSlotIn(
                left_in=10.12 if is_right else 0.72,
                top_in=0.46,
                max_w_in=2.50,
                target_h_in=0.60,
                align="right" if is_right else "left",
                is_dark_bg=True,
                remove_shape_names=("L3_nav_crest",),
                remove_shape_prefixes=("L2_cls_crest",),
            )

        if cover_tpl == CoverTemplateId.chevron_v_cut_banner:
            return LogoSlotIn(
                left_in=10.18 if is_right else 0.64,
                top_in=0.42,
                max_w_in=2.50,
                target_h_in=0.60,
                align="right" if is_right else "left",
                is_dark_bg=True,
                remove_shape_names=("L3_nav_crest",),
                remove_shape_prefixes=("L2_cls_crest",),
            )

        if cover_tpl == CoverTemplateId.left_aligned_rounded_panel:
            if is_right:
                return LogoSlotIn(
                    left_in=7.36,
                    top_in=0.19,
                    max_w_in=2.28,
                    target_h_in=0.58,
                    align="right",
                    is_dark_bg=False,
                    remove_shape_names=("L3_nav_crest",),
                    remove_shape_prefixes=("L2_cls_crest",),
                )
            return LogoSlotIn(
                left_in=0.56,
                top_in=0.19,
                max_w_in=2.50,
                target_h_in=0.58,
                align="left",
                is_dark_bg=False,
            )

        # Suite 01 & Suite 02 white closing stage
        if is_right:
            return LogoSlotIn(
                left_in=7.36,
                top_in=0.27,
                max_w_in=2.28,
                target_h_in=0.58,
                align="right",
                is_dark_bg=False,
                remove_shape_names=("L3_nav_crest",),
                remove_shape_prefixes=("L2_cls_crest",),
            )
        return LogoSlotIn(
            left_in=0.46,
            top_in=0.30,
            max_w_in=2.50,
            target_h_in=0.58,
            align="left",
            is_dark_bg=False,
            remove_shape_prefixes=("L2_cls_menu_",),
        )

    # 3. TOC, Part Divider & Content slides (Slides 2-19): target height 0.28-0.32 in
    if not prepared.show_on_content_slides:
        return None

    if spec.slide_type == SlideType.toc or spec.layout_id == LayoutId.toc:
        pack = getattr(deck.meta, "template_pack_id", TemplatePackId.editorial_precision)
        crest_right = 9.64 if pack == TemplatePackId.editorial_precision else 9.88
        return LogoSlotIn(
            left_in=crest_right - 1.50,
            top_in=0.38,
            max_w_in=1.50,
            target_h_in=0.32,
            align="right",
            is_dark_bg=False,
            remove_shape_names=("L2_toc_crest_o",),
        )

    if spec.slide_type == SlideType.part_divider or spec.layout_id == LayoutId.part_divider:
        return LogoSlotIn(
            left_in=8.12,
            top_in=0.40,
            max_w_in=1.52,
            target_h_in=0.32,
            align="right",
            is_dark_bg=False,
            remove_shape_names=("L3_nav_crest",),
            remove_shape_prefixes=("L2_div_crest",),
        )

    # Content slides
    if prepared.content_position == "footer_left":
        x0 = 1.62 if header_variant == "left_sidebar" else 0.46
        return LogoSlotIn(
            left_in=x0,
            top_in=7.13,
            max_w_in=1.45,
            target_h_in=0.29,
            align="left",
            is_dark_bg=False,
        )

    if header_variant == "left_sidebar":
        return LogoSlotIn(
            left_in=0.16,
            top_in=0.46,
            max_w_in=1.03,
            target_h_in=0.32,
            align="center",
            is_dark_bg=True,
            remove_shape_names=("L2_sb_crest_out", "L3_nav_crest"),
        )

    if header_variant == "solid_bar":
        return LogoSlotIn(
            left_in=0.40,
            top_in=0.14,
            max_w_in=0.90,
            target_h_in=0.30,
            align="left",
            is_dark_bg=True,
            remove_shape_names=("L2_solid_crest", "L3_nav_crest"),
        )

    if header_variant == "editorial":
        return LogoSlotIn(
            left_in=10.30,
            top_in=0.32,
            max_w_in=1.24,
            target_h_in=0.30,
            align="right",
            is_dark_bg=False,
        )

    if not is_pdf and header_variant == "nav_tabs":
        return LogoSlotIn(
            left_in=12.12,
            top_in=0.14,
            max_w_in=0.75,
            target_h_in=0.30,
            align="right",
            is_dark_bg=False,
            remove_shape_names=("L3_nav_crest",),
        )

    # Suites 01-04 (`nav_tabs`, `diamond_minimal`, `trapezoid_hang`, `top_tab_cards`): right of L3_title
    return LogoSlotIn(
        left_in=11.44,
        top_in=0.75,
        max_w_in=1.43,
        target_h_in=0.30,
        align="right",
        is_dark_bg=False,
    )


def _remove_superseded_placeholders(
    slide,
    exact_names: Sequence[str],
    prefixes: Sequence[str],
    is_toc: bool = False,
) -> None:
    if not exact_names and not prefixes:
        return
    name_set = set(exact_names)
    to_remove = []
    for shp in list(slide.shapes):
        nm = getattr(shp, "name", "") or ""
        if nm in name_set or any(nm.startswith(pref) for pref in prefixes):
            to_remove.append(shp._element)
        elif is_toc and nm == "L3_toc_tag":
            # Only remove the tiny monogram circle text on the right (x > 8.5 in), keeping left TOC kicker tag!
            left_in = shp.left / 914400.0
            if left_in > 8.5:
                to_remove.append(shp._element)
    for el in to_remove:
        parent = el.getparent()
        if parent is not None:
            parent.remove(el)


def _lock_picture_aspect_ratio(pic) -> None:
    """Set OOXML `<a:picLocks noChangeAspect="1"/>` so PowerPoint/WPS strictly locks aspect ratio."""
    nv_pic_pr = pic._element.find(qn("p:nvPicPr"))
    if nv_pic_pr is None:
        return
    c_nv_pic_pr = nv_pic_pr.find(qn("p:cNvPicPr"))
    if c_nv_pic_pr is None:
        return
    existing = c_nv_pic_pr.find(qn("a:picLocks"))
    if existing is None:
        existing = etree.SubElement(c_nv_pic_pr, qn("a:picLocks"))
    existing.set("noChangeAspect", "1")


def apply_logo_to_slide(
    slide,
    spec: SlideSpec,
    deck: DeckSpec,
    prepared: PreparedBranding,
) -> bool:
    """Insert an ephemeral in-memory transparent logo picture into `slide`. Returns True if inserted."""
    if not prepared.has_logo:
        return False
    slot = resolve_logo_slot(spec, deck, prepared)
    if slot is None:
        return False

    img_bytes = (
        (prepared.logo_white_bytes or prepared.logo_bytes)
        if slot.is_dark_bg
        else (prepared.logo_bytes or prepared.logo_white_bytes)
    )
    if not img_bytes:
        return False

    is_toc = spec.slide_type == SlideType.toc or spec.layout_id == LayoutId.toc
    _remove_superseded_placeholders(slide, slot.remove_shape_names, slot.remove_shape_prefixes, is_toc=is_toc)

    bio = io.BytesIO(img_bytes)
    try:
        with Image.open(bio) as im:
            px_w, px_h = im.size
        if px_w <= 0 or px_h <= 0:
            return False

        aspect = float(px_w) / float(px_h)
        h_in = slot.target_h_in
        w_in = h_in * aspect
        if w_in > slot.max_w_in:
            scale = slot.max_w_in / w_in
            w_in = slot.max_w_in
            h_in = h_in * scale

        if slot.align == "right":
            x_in = slot.left_in + (slot.max_w_in - w_in)
        elif slot.align == "center":
            x_in = slot.left_in + (slot.max_w_in - w_in) * 0.5
        else:
            x_in = slot.left_in
        y_in = slot.top_in + (slot.target_h_in - h_in) * 0.5

        bio.seek(0)
        # Pass ONLY height so python-pptx computes exact proportional width without distortion
        pic = slide.shapes.add_picture(bio, Inches(x_in), Inches(y_in), height=Inches(h_in))
        pic.name = f"L2_inst_logo_{spec.slide_type.value}"
        _lock_picture_aspect_ratio(pic)
        return True
    finally:
        bio.close()
