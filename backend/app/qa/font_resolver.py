"""Cross-platform PIL & Matplotlib font resolution (Open-Source Noto CJK / Inter / IBM Plex)."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from PIL import ImageFont

MATPLOTLIB_CJK_SANS: List[str] = [
    "Noto Sans CJK SC",
    "Noto Sans SC",
    "WenQuanYi Zen Hei",
    "Inter",
    "Liberation Sans",
    "DejaVu Sans",
]

_FONT_SEARCH_DIRS: List[Path] = [
    Path(r"C:\Windows\Fonts"),
    Path("/usr/share/fonts/opentype/noto"),
    Path("/usr/share/fonts/truetype/noto"),
    Path("/usr/share/fonts/opentype/ibm-plex"),
    Path("/usr/share/fonts/truetype/ibm-plex"),
    Path("/usr/share/fonts/truetype/inter"),
    Path("/usr/share/fonts/opentype/inter"),
    Path("/usr/share/fonts/truetype/wqy"),
    Path("/usr/share/fonts/truetype/liberation"),
    Path("/usr/share/fonts/truetype/dejavu"),
    Path("/usr/share/fonts"),
]


@lru_cache(maxsize=64)
def _find_font_file(filename: str) -> str | None:
    for root in _FONT_SEARCH_DIRS:
        if not root.exists():
            continue
        direct = root / filename
        if direct.is_file():
            return str(direct)
    for root in _FONT_SEARCH_DIRS:
        if not root.exists():
            continue
        try:
            for hit in root.rglob(filename):
                if hit.is_file():
                    return str(hit)
        except OSError:
            continue
    return None


@lru_cache(maxsize=512)
def _load_cached_font(
    path_str: str,
    size_px: int,
    weight: int = 460,
    prefer_sc: bool = True,
) -> ImageFont.FreeTypeFont:
    font: Optional[ImageFont.FreeTypeFont] = None
    if path_str.lower().endswith(".ttc") and prefer_sc:
        for idx in range(6):
            try:
                cand = ImageFont.truetype(path_str, size=size_px, index=idx)
                fam = " ".join(str(x) for x in cand.getname()) if hasattr(cand, "getname") else ""
                if "sc" in fam.lower() or "hans" in fam.lower():
                    font = cand
                    break
            except Exception:
                continue
    if font is None:
        font = ImageFont.truetype(path_str, size=size_px)
    try:
        axes = font.get_variation_axes()
        if axes:
            min_w = int(axes[0].get("minimum", 100))
            max_w = int(axes[0].get("maximum", 900))
            eff_w = max(min_w, min(max_w, int(weight)))
            font.set_variation_by_axes([eff_w])
    except Exception:
        pass
    return font


def _candidate_filenames(*, is_cjk: bool, bold: bool, ea_font: str, latin_font: str) -> List[str]:
    ea_low = (ea_font or "").lower()
    lat_low = (latin_font or "").lower()
    if is_cjk:
        if ("serif" in ea_low) or ("宋" in (ea_font or "")) or ("simsun" in ea_low):
            return (
                [
                    "NotoSerifCJK-Bold.ttc",
                    "NotoSerifSC-Bold.otf",
                    "NotoSerifSC-VF.ttf",
                    "NotoSerifCJK-Regular.ttc",
                    "STSONG.TTF",
                    "simsun.ttc",
                    "NotoSansCJK-Bold.ttc",
                    "NotoSansSC-VF.ttf",
                ]
                if bold
                else [
                    "NotoSerifCJK-Regular.ttc",
                    "NotoSerifSC-Regular.otf",
                    "NotoSerifSC-VF.ttf",
                    "STSONG.TTF",
                    "simsun.ttc",
                    "NotoSansCJK-Regular.ttc",
                    "NotoSansSC-VF.ttf",
                ]
            )
        return (
            [
                "NotoSansCJK-Bold.ttc",
                "NotoSansSC-Bold.otf",
                "NotoSansSC-VF.ttf",
                "NotoSansCJK-Regular.ttc",
                "wqy-zenhei.ttc",
                "msyhbd.ttc",
                "msyh.ttc",
            ]
            if bold
            else [
                "NotoSansCJK-Regular.ttc",
                "NotoSansSC-Regular.otf",
                "NotoSansSC-VF.ttf",
                "NotoSansCJK-Bold.ttc",
                "wqy-zenhei.ttc",
                "wqy-microhei.ttc",
                "msyh.ttc",
            ]
        )

    if ("mono" in lat_low) or ("plex" in lat_low) or ("jetbrains" in lat_low):
        return (
            [
                "IBMPlexMono-Bold.ttf",
                "IBMPlexMono-SemiBold.otf",
                "DejaVuSansMono-Bold.ttf",
                "LiberationMono-Bold.ttf",
                "consolab.ttf",
                "DejaVuSansMono.ttf",
            ]
            if bold
            else [
                "IBMPlexMono-Regular.ttf",
                "IBMPlexMono-Regular.otf",
                "DejaVuSansMono.ttf",
                "LiberationMono-Regular.ttf",
                "consola.ttf",
            ]
        )
    if ("serif" in lat_low) or ("times" in lat_low):
        return (
            [
                "NotoSerif-Bold.ttf",
                "NotoSerifCJK-Bold.ttc",
                "NotoSerifSC-VF.ttf",
                "LiberationSerif-Bold.ttf",
                "DejaVuSerif-Bold.ttf",
            ]
            if bold
            else [
                "NotoSerif-Regular.ttf",
                "NotoSerifCJK-Regular.ttc",
                "NotoSerifSC-VF.ttf",
                "LiberationSerif-Regular.ttf",
                "DejaVuSerif.ttf",
            ]
        )
    return (
        [
            "Inter-Bold.ttf",
            "Inter-SemiBold.otf",
            "Inter.ttc",
            "segoeuib.ttf",
            "LiberationSans-Bold.ttf",
            "DejaVuSans-Bold.ttf",
            "NotoSansCJK-Bold.ttc",
            "NotoSansSC-VF.ttf",
            "arialbd.ttf",
        ]
        if bold
        else [
            "Inter-Regular.ttf",
            "Inter.ttc",
            "segoeui.ttf",
            "LiberationSans-Regular.ttf",
            "DejaVuSans.ttf",
            "NotoSansCJK-Regular.ttc",
            "NotoSansSC-VF.ttf",
            "arial.ttf",
        ]
    )


def resolve_pil_font_info(
    size_px: int,
    *,
    is_cjk: bool,
    bold: bool = False,
    weight: Optional[int] = None,
    ea_font: str = "Noto Sans SC",
    latin_font: str = "Inter",
) -> Tuple[ImageFont.FreeTypeFont, Dict[str, str]]:
    """Resolve a TrueType font cleanly and return `(font, diagnostic_meta)`."""
    px = max(10, int(size_px))
    eff_weight = int(weight) if weight is not None else (710 if bold else 460)
    cands = _candidate_filenames(is_cjk=is_cjk, bold=bold, ea_font=ea_font, latin_font=latin_font)
    for fn in cands:
        found = _find_font_file(fn)
        if found:
            try:
                fnt = _load_cached_font(found, px, weight=eff_weight, prefer_sc=is_cjk)
                fam = str(fnt.getname()[0]) if hasattr(fnt, "getname") else fn
                return fnt, {"path": found, "family": fam, "weight": str(eff_weight)}
            except Exception:
                continue
    return ImageFont.load_default(), {"path": "default", "family": "default", "weight": str(eff_weight)}


def resolve_pil_font(
    size_px: int,
    *,
    is_cjk: bool,
    bold: bool = False,
    weight: Optional[int] = None,
    ea_font: str = "Noto Sans SC",
    latin_font: str = "Inter",
) -> ImageFont.FreeTypeFont:
    """Resolve an open-source TrueType font cleanly on both Windows and Linux Docker environments."""
    fnt, _ = resolve_pil_font_info(
        size_px,
        is_cjk=is_cjk,
        bold=bold,
        weight=weight,
        ea_font=ea_font,
        latin_font=latin_font,
    )
    return fnt
