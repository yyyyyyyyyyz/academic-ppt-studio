"""Cross-platform PIL & Matplotlib font resolution (Bundled SIL OFL Suite + System CJK/Inter)."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Dict, FrozenSet, List, Optional, Tuple

from PIL import ImageFont

BUNDLED_FONTS_DIR: Path = Path(__file__).resolve().parents[1] / "assets" / "fonts"

MATPLOTLIB_CJK_SANS: List[str] = [
    "HarmonyOS Sans SC",
    "Noto Sans CJK SC",
    "LXGW Neo XiHei",
    "Noto Sans SC",
    "WenQuanYi Zen Hei",
    "Inter",
    "Liberation Sans",
    "DejaVu Sans",
]

_FONT_SEARCH_DIRS: List[Path] = [
    BUNDLED_FONTS_DIR,
    Path("/usr/local/share/fonts/custom"),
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

_SINGLE_WEIGHT_DISPLAY_FILES = frozenset({
    "ZCOOLXiaoWei-Regular.ttf",
    "LXGWNeoXiHei.ttf",
    "LXGWMarkerGothic-Regular.ttf",
    "SmileySans-Oblique.ttf",
})


@lru_cache(maxsize=128)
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
    weight: int = 400,
    prefer_sc: bool = True,
    opsz_pt: Optional[float] = None,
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
            target_opsz = float(opsz_pt) if opsz_pt is not None else max(12.0, size_px / 4.0)
            vals: List[float] = []
            for ax in axes:
                raw_name = ax.get("name", b"")
                ax_name = raw_name.decode("utf-8", errors="ignore").lower() if isinstance(raw_name, (bytes, bytearray)) else str(raw_name).lower()
                min_v = float(ax.get("minimum", 100))
                max_v = float(ax.get("maximum", 900))
                def_v = float(ax.get("default", min_v))
                if "weight" in ax_name or "wght" in ax_name:
                    vals.append(max(min_v, min(max_v, float(weight))))
                elif "optical" in ax_name or "opsz" in ax_name:
                    vals.append(max(min_v, min(max_v, target_opsz)))
                else:
                    vals.append(def_v)
            font.set_variation_by_axes(vals)
    except Exception:
        pass
    return font


@lru_cache(maxsize=64)
def get_font_cmap(path_str: str) -> FrozenSet[int]:
    """Read Unicode codepoints covered by a font file via fontTools (cached)."""
    if not path_str or path_str == "default":
        return frozenset()
    try:
        from fontTools.ttLib import TTFont

        kwargs: Dict[str, object] = {"lazy": True}
        if path_str.lower().endswith(".ttc"):
            kwargs["fontNumber"] = 0
        with TTFont(path_str, **kwargs) as tt:
            cmap = tt.getBestCmap() or {}
            return frozenset(cmap.keys())
    except Exception:
        return frozenset()


def font_has_char(path_str: str, ch: str) -> bool:
    if not ch or ch.isspace():
        return True
    cmap = get_font_cmap(path_str)
    if not cmap:
        return True
    return ord(ch) in cmap


def is_single_weight_display_font(path_str: str) -> bool:
    if not path_str:
        return False
    return Path(path_str).name in _SINGLE_WEIGHT_DISPLAY_FILES


def optical_bold_stroke_px(path_str: str, size_px: int, *, is_bold: bool, dpi: float = 288.0) -> int:
    """Return refined optical stroke width (px) for single-weight display fonts; 0 prevents small-size bloat."""
    if (not is_bold) or (not is_single_weight_display_font(path_str)):
        return 0
    fname = Path(path_str).name
    pt = size_px * 72.0 / max(dpi, 72.0)
    if fname == "SmileySans-Oblique.ttf":
        return 0
    if fname == "ZCOOLXiaoWei-Regular.ttf":
        return 1 if pt >= 20.0 else 0
    if fname == "LXGWMarkerGothic-Regular.ttf":
        return 1 if pt >= 18.0 else 0
    if fname == "LXGWNeoXiHei.ttf":
        return max(1, int(round(size_px * 0.012))) if pt >= 9.0 else 0
    return 1 if pt >= 16.0 else 0


def latin_optical_scale(latin_font: str) -> float:
    """Return x-height/cap-height optical multiplier so Latin faces harmonize with CJK neighbors."""
    low = (latin_font or "").lower()
    if "caveat" in low:
        return 1.24
    if "cormorant" in low:
        return 1.12
    if any(k in low for k in ("space grotesk", "jetbrains", "ibm plex mono")):
        return 0.94
    return 1.0


@lru_cache(maxsize=1)
def register_bundled_matplotlib_fonts() -> None:
    """Register all bundled SIL OFL .ttf/.otf files with Matplotlib fontManager."""
    if not BUNDLED_FONTS_DIR.is_dir():
        return
    try:
        from matplotlib import font_manager

        for ext in ("*.ttf", "*.otf"):
            for fp in sorted(BUNDLED_FONTS_DIR.glob(ext)):
                try:
                    font_manager.fontManager.addfont(str(fp))
                except Exception:
                    continue
    except Exception:
        pass


@lru_cache(maxsize=1)
def _installed_mpl_font_names() -> FrozenSet[str]:
    register_bundled_matplotlib_fonts()
    try:
        from matplotlib import font_manager

        return frozenset(f.name for f in font_manager.fontManager.ttflist)
    except Exception:
        return frozenset()


def build_matplotlib_font_chain(latin_font: str = "Inter", ea_font: str = "Noto Sans SC") -> List[str]:
    """Return an explicit ordered list of installed font families for Matplotlib per-glyph CJK+Latin fallback."""
    installed = _installed_mpl_font_names()
    raw: List[str] = []
    if latin_font:
        raw.append(latin_font)

    ea_clean = (ea_font or "").strip()
    if ea_clean in ("HarmonyOS Sans SC", "HarmonyOS Sans"):
        raw.extend(["HarmonyOS Sans SC", "Noto Sans CJK SC", "Noto Sans SC"])
    elif ea_clean == "Noto Sans SC":
        raw.extend(["Noto Sans CJK SC", "HarmonyOS Sans SC", "LXGW Neo XiHei"])
    elif ea_clean == "Noto Serif SC":
        raw.extend(["Noto Serif CJK SC", "LXGW WenKai Lite", "ZCOOL XiaoWei"])
    elif ea_clean:
        raw.append(ea_clean)

    is_serif = any(k in (latin_font or "") for k in ("Serif", "Garamond", "Times"))
    raw.extend(["Noto Sans CJK SC", "HarmonyOS Sans SC", "LXGW Neo XiHei", "LXGW WenKai Lite"])
    if is_serif:
        raw.extend(["Noto Serif CJK SC", "DejaVu Serif"])
    raw.append("DejaVu Sans")

    chain: List[str] = []
    for name in raw:
        if name and name in installed and name not in chain:
            chain.append(name)
    return chain or ["DejaVu Sans"]


def configure_matplotlib_cjk_fonts(latin_font: str = "Inter", ea_font: str = "Noto Sans SC") -> List[str]:
    """Configure Matplotlib rcParams with an explicit font-family list so CJK labels never render as tofu."""
    import matplotlib.pyplot as plt

    chain = build_matplotlib_font_chain(latin_font=latin_font, ea_font=ea_font)
    plt.rcParams.update({
        "font.family": chain,
        "font.sans-serif": chain,
        "font.serif": chain,
        "axes.unicode_minus": False,
    })
    return chain


def is_unified_cjk_latin_font(ea_font: str) -> bool:
    """Return True when the CJK family carries matched ASCII/digits for unified body baseline."""
    low = (ea_font or "").lower()
    return any(k in low for k in ("harmony", "鸿蒙", "chill", "寒蝉", "noto sans"))


def _candidate_filenames(*, is_cjk: bool, bold: bool, ea_font: str, latin_font: str) -> List[str]:
    ea_low = (ea_font or "").lower()
    lat_low = (latin_font or "").lower()
    if is_cjk:
        if ("harmony" in ea_low) or ("鸿蒙" in (ea_font or "")):
            return (
                [
                    "HarmonyOS_Sans_SC_Bold.ttf",
                    "HarmonyOS_Sans_SC_Medium.ttf",
                    "NotoSansCJK-Bold.ttc",
                    "NotoSansSC-VF.ttf",
                ]
                if bold
                else [
                    "HarmonyOS_Sans_SC_Regular.ttf",
                    "HarmonyOS_Sans_SC_Medium.ttf",
                    "NotoSansCJK-Regular.ttc",
                    "NotoSansSC-VF.ttf",
                ]
            )
        if ("chill" in ea_low) or ("寒蝉" in (ea_font or "")):
            return (
                [
                    "ChillRoundGothic_Bold.otf",
                    "ChillRoundGothic_Medium.otf",
                    "NotoSansCJK-Bold.ttc",
                ]
                if bold
                else [
                    "ChillRoundGothic_Regular.otf",
                    "ChillRoundGothic_Medium.otf",
                    "NotoSansCJK-Regular.ttc",
                ]
            )
        if ("marker" in ea_low) or ("漫黑" in (ea_font or "")):
            return [
                "LXGWMarkerGothic-Regular.ttf",
                "LXGWWenKaiLite-Medium.ttf",
                "LXGWWenKaiLite-Regular.ttf",
                "NotoSansCJK-Bold.ttc",
                "NotoSansSC-VF.ttf",
            ]
        if ("wenkai" in ea_low) or ("文楷" in (ea_font or "")):
            return (
                [
                    "LXGWWenKaiLite-Medium.ttf",
                    "LXGWWenKaiLite-Regular.ttf",
                    "NotoSerifCJK-Bold.ttc",
                    "NotoSerifSC-VF.ttf",
                ]
                if bold
                else [
                    "LXGWWenKaiLite-Regular.ttf",
                    "LXGWWenKaiLite-Medium.ttf",
                    "NotoSerifCJK-Regular.ttc",
                    "NotoSerifSC-VF.ttf",
                ]
            )
        if ("xiaowei" in ea_low) or ("小薇" in (ea_font or "")):
            return [
                "ZCOOLXiaoWei-Regular.ttf",
                "NotoSerifCJK-Bold.ttc",
                "NotoSerifSC-VF.ttf",
                "NotoSansCJK-Bold.ttc",
            ]
        if ("smiley" in ea_low) or ("得意黑" in (ea_font or "")):
            return [
                "SmileySans-Oblique.ttf",
                "LXGWNeoXiHei.ttf",
                "NotoSansCJK-Bold.ttc",
                "NotoSansSC-VF.ttf",
            ]
        if ("neoxihei" in ea_low) or ("neo xihei" in ea_low) or ("新晰黑" in (ea_font or "")):
            return [
                "LXGWNeoXiHei.ttf",
                "NotoSansCJK-Bold.ttc" if bold else "NotoSansCJK-Regular.ttc",
                "NotoSansSC-VF.ttf",
            ]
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

    if "caveat" in lat_low:
        return [
            "Caveat[wght].ttf",
            "Quicksand[wght].ttf",
            "Inter[opsz,wght].ttf",
        ]
    if "quicksand" in lat_low:
        return [
            "Quicksand[wght].ttf",
            "PlusJakartaSans[wght].ttf",
            "Inter[opsz,wght].ttf",
        ]
    if ("cormorant" in lat_low) or ("garamond" in lat_low):
        if "italic" in lat_low:
            return [
                "CormorantGaramond-Italic[wght].ttf",
                "CormorantGaramond[wght].ttf",
                "SourceSerif4[opsz,wght].ttf",
            ]
        return [
            "CormorantGaramond[wght].ttf",
            "SourceSerif4[opsz,wght].ttf",
            "NotoSerifCJK-Regular.ttc",
        ]
    if "space grotesk" in lat_low:
        return [
            "SpaceGrotesk[wght].ttf",
            "PlusJakartaSans[wght].ttf",
            "Inter[opsz,wght].ttf",
        ]
    if "plus jakarta" in lat_low:
        return [
            "PlusJakartaSans[wght].ttf",
            "Inter[opsz,wght].ttf",
        ]
    if "jetbrains" in lat_low:
        return [
            "JetBrainsMono[wght].ttf",
            "IBMPlexMono-SemiBold.ttf" if bold else "IBMPlexMono-Regular.ttf",
            "DejaVuSansMono-Bold.ttf" if bold else "DejaVuSansMono.ttf",
        ]
    if ("mono" in lat_low) or ("plex" in lat_low):
        return (
            [
                "IBMPlexMono-SemiBold.ttf",
                "IBMPlexMono-Bold.ttf",
                "IBMPlexMono-SemiBold.otf",
                "JetBrainsMono[wght].ttf",
                "DejaVuSansMono-Bold.ttf",
                "LiberationMono-Bold.ttf",
                "consolab.ttf",
                "DejaVuSansMono.ttf",
            ]
            if bold
            else [
                "IBMPlexMono-Regular.ttf",
                "IBMPlexMono-Regular.otf",
                "JetBrainsMono[wght].ttf",
                "DejaVuSansMono.ttf",
                "LiberationMono-Regular.ttf",
                "consola.ttf",
            ]
        )
    if ("source serif" in lat_low) or ("serif" in lat_low) or ("times" in lat_low):
        return (
            [
                "SourceSerif4[opsz,wght].ttf",
                "NotoSerif-Bold.ttf",
                "NotoSerifCJK-Bold.ttc",
                "NotoSerifSC-VF.ttf",
                "LiberationSerif-Bold.ttf",
                "DejaVuSerif-Bold.ttf",
            ]
            if bold
            else [
                "SourceSerif4[opsz,wght].ttf",
                "NotoSerif-Regular.ttf",
                "NotoSerifCJK-Regular.ttc",
                "NotoSerifSC-VF.ttf",
                "LiberationSerif-Regular.ttf",
                "DejaVuSerif.ttf",
            ]
        )
    return (
        [
            "Inter[opsz,wght].ttf",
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
            "Inter[opsz,wght].ttf",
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
    eff_weight = int(weight) if weight is not None else (740 if bold else 400)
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
