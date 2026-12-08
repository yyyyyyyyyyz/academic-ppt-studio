"""Shared geometry math, color tokens, and graceful data adapters for Flagship Suites 09 & 10.

Imported 1-to-1 by BOTH `app.builder.flagship_layouts` (native python-pptx) and
`app.qa.flagship_renderer` (1920x1080 Pillow) to guarantee pixel-locked dual-end parity.
"""

from __future__ import annotations

import math
import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

from ..figure_factory.palettes import ScientificPalette, blend_with_white
from ..schemas.deck_spec import CoverTemplateId, DeckSpec, FigureBoxIn, LayoutId, SlideSpec


# ---------------------------------------------------------------------------
# Flagship Themes & Layout Sets
# ---------------------------------------------------------------------------

FLAGSHIP_THEMES = frozenset({"journal_spine", "consulting_watermark"})
FLAGSHIP_COVERS = frozenset({
    CoverTemplateId.cover_journal_spine,
    CoverTemplateId.cover_consulting_model,
})

JOURNAL_SPINE_LAYOUT_ROTATION: Tuple[LayoutId, ...] = (
    LayoutId.fg_spine_research_roadmap,
    LayoutId.fg_academic_venn_wings,
    LayoutId.fg_radial_6method_hub,
    LayoutId.fg_swimlane_6stage_exp,
    LayoutId.fg_dual_branch_tree,
    LayoutId.fg_semicircle_3sector,
    LayoutId.fg_spine_multi_panel_data,
    LayoutId.fg_dual_result_compare,
    LayoutId.fg_mechanism_4step_strip,
    LayoutId.fg_spine_three_line_table,
    LayoutId.fg_quadrant_cross_4box,
    LayoutId.fg_z_zigzag_route,
    LayoutId.fg_spine_synthesis_card,
)

CONSULTING_MODEL_LAYOUT_ROTATION: Tuple[LayoutId, ...] = (
    LayoutId.fg_value_creation_matrix,
    LayoutId.fg_first_principles_5step,
    LayoutId.fg_formula_fraction_card,
    LayoutId.fg_swot_windmill_4box,
    LayoutId.fg_porter_5forces_pentagon,
    LayoutId.fg_u_shape_thinking,
    LayoutId.fg_kpi_ring_4col,
    LayoutId.fg_lever_table_savings,
    LayoutId.fg_butterfly_vs_bars,
    LayoutId.fg_funnel_aarrr_metrics,
    LayoutId.fg_pyramid_3d_layers,
    LayoutId.fg_risk_response_pills,
    LayoutId.fg_6step_chevron_flow,
)

FLAGSHIP_PURE_VECTOR_LAYOUTS = frozenset(
    (set(JOURNAL_SPINE_LAYOUT_ROTATION) | set(CONSULTING_MODEL_LAYOUT_ROTATION))
    - {
        LayoutId.fg_spine_research_roadmap,
        LayoutId.fg_semicircle_3sector,
        LayoutId.fg_spine_multi_panel_data,
        LayoutId.fg_dual_result_compare,
        LayoutId.fg_mechanism_4step_strip,
        LayoutId.fg_kpi_ring_4col,
        LayoutId.fg_lever_table_savings,
    }
)

# Canonical palette defaults for Set 09 (Series C Blue-White Academic) & Set 10
SPINE_NAVY = "#173459"
SPINE_SLATE = "#2B4C7E"
SPINE_STEEL = "#5B7FAE"
SPINE_CORAL = "#5B7FAE"
SPINE_PAPER = "#FFFFFF"
SPINE_CARD = "#FFFFFF"
SPINE_SOFT = "#F4F7FB"
SPINE_RULE = "#CEDAE8"
SPINE_WATERMARK = "#D5E2F1"
SPINE_INK = "#19283D"
SPINE_MUTED = "#49586E"

CONSULT_COBALT = "#0F3482"
CONSULT_STEEL = "#3B6BC4"
CONSULT_ALERT = "#A63A3A"
CONSULT_BLUE_TINT = "#EEF3FB"
CONSULT_RED_TINT = "#FBEFEF"
CONSULT_BG = "#FFFFFF"
CONSULT_PANEL = "#F4F6FA"
CONSULT_BORDER = "#D3DCE8"
CONSULT_WATERMARK = "#E2E8F0"
CONSULT_INK = "#0F172A"
CONSULT_MUTED = "#475569"

SPINE_W = 0.96


def resolve_flagship_theme(deck: DeckSpec, spec: Optional[SlideSpec] = None) -> str:
    vt = (getattr(deck.meta, "visual_theme", "") or "").strip()
    if vt in FLAGSHIP_THEMES:
        return vt
    tpl = getattr(deck.meta, "cover_template", None)
    if tpl == CoverTemplateId.cover_journal_spine:
        return "journal_spine"
    if tpl == CoverTemplateId.cover_consulting_model:
        return "consulting_watermark"
    hv = (getattr(spec, "header_variant", "") or "") if spec else ""
    if hv == "journal_spine":
        return "journal_spine"
    if hv == "consulting_watermark":
        return "consulting_watermark"
    return ""


def flagship_fonts(deck: DeckSpec, theme: str) -> Tuple[str, str, str, str]:
    fonts = (deck.locked_standards.fonts if deck.locked_standards else None) or {}
    ea_f = fonts.get("ea", "Noto Sans SC")
    heading_ea = fonts.get("heading_ea") or ("Noto Serif SC" if theme == "journal_spine" else ea_f)
    lat_f = fonts.get("latin", "Inter")
    mono_f = fonts.get("mono", "IBM Plex Mono")
    return ea_f, heading_ea, lat_f, mono_f


def spine_tokens(pal: ScientificPalette) -> Dict[str, str]:
    """Derive harmonious spine colors while keeping dark-navy authority if default palette used."""
    s1 = pal.s1 or SPINE_NAVY
    s2 = pal.s2 or SPINE_CORAL
    return {
        "navy": s1,
        "slate": blend_with_white(s1, 0.16),
        "steel": blend_with_white(s1, 0.34),
        "tint": blend_with_white(s1, 0.91),
        "coral": s2,
        "coral_tint": blend_with_white(s2, 0.90),
        "paper": SPINE_PAPER,
        "card": SPINE_CARD,
        "soft": SPINE_SOFT,
        "rule": SPINE_RULE,
        "wm": SPINE_WATERMARK,
        "ink": SPINE_INK,
        "muted": SPINE_MUTED,
    }


def consult_tokens(pal: ScientificPalette) -> Dict[str, str]:
    """Derive consulting tokens honoring cobalt+brick-red contrast."""
    c1 = pal.s1 or CONSULT_COBALT
    c2 = pal.s2 or CONSULT_ALERT
    return {
        "cobalt": c1,
        "steel": blend_with_white(c1, 0.28),
        "cobalt_soft": blend_with_white(c1, 0.56),
        "blue_tint": blend_with_white(c1, 0.91),
        "red": c2,
        "red_tint": blend_with_white(c2, 0.91),
        "bg": CONSULT_BG,
        "panel": CONSULT_PANEL,
        "border": CONSULT_BORDER,
        "wm": CONSULT_WATERMARK,
        "ink": CONSULT_INK,
        "muted": CONSULT_MUTED,
    }


def stack_cjk_vertical(text: str, max_chars: int = 4) -> str:
    """Stack short Chinese label vertically line-by-line for spine display."""
    cleaned = re.sub(r"[^A-Za-z0-9\u4e00-\u9fff]", "", (text or "").strip())
    if not cleaned:
        cleaned = "精读"
    chars = list(cleaned[:max_chars])
    return "\n".join(chars)


def get_flagship_figure_box(layout_id: LayoutId) -> Optional[FigureBoxIn]:
    """Return canonical Matplotlib / scientific asset slot boxes for figure-bearing fg_* layouts."""
    mapping = {
        LayoutId.fg_spine_research_roadmap: FigureBoxIn(left=7.10, top=1.24, width=5.65, height=3.80),
        LayoutId.fg_semicircle_3sector: FigureBoxIn(left=0.60, top=1.24, width=2.74, height=1.42),
        LayoutId.fg_spine_multi_panel_data: FigureBoxIn(left=6.48, top=1.24, width=6.22, height=3.40),
        LayoutId.fg_dual_result_compare: FigureBoxIn(left=0.56, top=1.24, width=7.20, height=4.12),
        LayoutId.fg_mechanism_4step_strip: FigureBoxIn(left=0.56, top=2.40, width=7.10, height=4.35),
        LayoutId.fg_kpi_ring_4col: FigureBoxIn(left=0.58, top=3.26, width=7.90, height=3.36),
        LayoutId.fg_lever_table_savings: FigureBoxIn(left=0.56, top=1.74, width=3.20, height=4.34),
    }
    return mapping.get(layout_id)


# ---------------------------------------------------------------------------
# Polygon Vertex Generators (16:9 13.333 x 7.5 inches)
# ---------------------------------------------------------------------------

def regular_poly_pts(
    cx: float,
    cy: float,
    r: float,
    n: int,
    start_deg: float = -90.0,
) -> List[Tuple[float, float]]:
    pts: List[Tuple[float, float]] = []
    for k in range(max(3, n)):
        ang = math.radians(start_deg + 360.0 * k / n)
        pts.append((round(cx + r * math.cos(ang), 4), round(cy + r * math.sin(ang), 4)))
    return pts


def iso_cube_faces(
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    h: float,
) -> Tuple[List[Tuple[float, float]], List[Tuple[float, float]], List[Tuple[float, float]]]:
    """Return (top_face, left_face, right_face) polygons for crisp isometric cubes."""
    top_f = [
        (round(cx, 4), round(cy - ry, 4)),
        (round(cx + rx, 4), round(cy, 4)),
        (round(cx, 4), round(cy + ry, 4)),
        (round(cx - rx, 4), round(cy, 4)),
    ]
    left_f = [
        (round(cx - rx, 4), round(cy, 4)),
        (round(cx, 4), round(cy + ry, 4)),
        (round(cx, 4), round(cy + ry + h, 4)),
        (round(cx - rx, 4), round(cy + h, 4)),
    ]
    right_f = [
        (round(cx, 4), round(cy + ry, 4)),
        (round(cx + rx, 4), round(cy, 4)),
        (round(cx + rx, 4), round(cy + h, 4)),
        (round(cx, 4), round(cy + ry + h, 4)),
    ]
    return top_f, left_f, right_f


def annular_sector_pts(
    cx: float,
    cy: float,
    r_in: float,
    r_out: float,
    deg0: float,
    deg1: float,
    steps: int = 24,
) -> List[Tuple[float, float]]:
    """Closed polygon for an annular arc sector (degrees clockwise from +X in screen Y-down)."""
    pts: List[Tuple[float, float]] = []
    for k in range(steps + 1):
        a = math.radians(deg0 + (deg1 - deg0) * k / steps)
        pts.append((round(cx + r_out * math.cos(a), 4), round(cy + r_out * math.sin(a), 4)))
    for k in range(steps, -1, -1):
        a = math.radians(deg0 + (deg1 - deg0) * k / steps)
        pts.append((round(cx + r_in * math.cos(a), 4), round(cy + r_in * math.sin(a), 4)))
    return pts


def trapezoid_pts(
    cx: float,
    top: float,
    w_top: float,
    w_bot: float,
    h: float,
) -> List[Tuple[float, float]]:
    return [
        (round(cx - w_top * 0.5, 4), round(top, 4)),
        (round(cx + w_top * 0.5, 4), round(top, 4)),
        (round(cx + w_bot * 0.5, 4), round(top + h, 4)),
        (round(cx - w_bot * 0.5, 4), round(top + h, 4)),
    ]


def chevron_pts(
    x: float,
    y: float,
    w: float,
    h: float,
    tip: float = 0.18,
    *,
    flat_left: bool = False,
) -> List[Tuple[float, float]]:
    t = min(tip, w * 0.30)
    if flat_left:
        return [
            (round(x, 4), round(y, 4)),
            (round(x + w - t, 4), round(y, 4)),
            (round(x + w, 4), round(y + h * 0.5, 4)),
            (round(x + w - t, 4), round(y + h, 4)),
            (round(x, 4), round(y + h, 4)),
        ]
    return [
        (round(x, 4), round(y, 4)),
        (round(x + w - t, 4), round(y, 4)),
        (round(x + w, 4), round(y + h * 0.5, 4)),
        (round(x + w - t, 4), round(y + h, 4)),
        (round(x, 4), round(y + h, 4)),
        (round(x + t, 4), round(y + h * 0.5, 4)),
    ]


def pyramid_tier_faces(
    cx: float,
    top: float,
    w_top: float,
    w_bot: float,
    h: float,
    skew_y: float = 0.08,
) -> Tuple[List[Tuple[float, float]], List[Tuple[float, float]]]:
    """Dual-face lit 3D pyramid tier (left lit face, right shaded face)."""
    xl_t = cx - w_top * 0.5
    xr_t = cx + w_top * 0.5
    xl_b = cx - w_bot * 0.5
    xr_b = cx + w_bot * 0.5
    left_face = [
        (round(xl_t, 4), round(top, 4)),
        (round(cx, 4), round(top + skew_y * (0.2 if w_top < 0.1 else 1.0), 4)),
        (round(cx, 4), round(top + h + skew_y, 4)),
        (round(xl_b, 4), round(top + h, 4)),
    ]
    right_face = [
        (round(cx, 4), round(top + skew_y * (0.2 if w_top < 0.1 else 1.0), 4)),
        (round(xr_t, 4), round(top, 4)),
        (round(xr_b, 4), round(top + h, 4)),
        (round(cx, 4), round(top + h + skew_y, 4)),
    ]
    return left_face, right_face


def u_track_pts(
    cx: float,
    top: float,
    half_outer: float,
    stem_h: float,
    thick: float,
    steps: int = 20,
) -> List[Tuple[float, float]]:
    """Thick continuous U-shaped ribbon polygon from upper-left down around bottom curve to upper-right."""
    arc_cy = top + stem_h
    r_out = half_outer
    r_in = max(0.25, half_outer - thick)
    pts: List[Tuple[float, float]] = [
        (round(cx - r_out, 4), round(top, 4)),
        (round(cx - r_in, 4), round(top, 4)),
    ]
    # Inner semicircle from 180 deg to 0 deg (counter-clockwise along bottom)
    for k in range(steps + 1):
        a = math.radians(180.0 - 180.0 * k / steps)
        pts.append((round(cx + r_in * math.cos(a), 4), round(arc_cy + r_in * math.sin(a), 4)))
    pts.append((round(cx + r_in, 4), round(top, 4)))
    pts.append((round(cx + r_out, 4), round(top, 4)))
    # Outer semicircle back from 0 deg to 180 deg
    for k in range(steps + 1):
        a = math.radians(180.0 * k / steps)
        pts.append((round(cx + r_out * math.cos(a), 4), round(arc_cy + r_out * math.sin(a), 4)))
    return pts


def windmill_arm_pts(
    cx: float,
    cy: float,
    quad: int,
    arm_w: float = 1.48,
    arm_h: float = 0.62,
    gap: float = 0.08,
) -> List[Tuple[float, float]]:
    """Swirling L-arm quadrant (0=TL/S, 1=TR/W, 2=BR/O, 3=BL/T) for SWOT windmill."""
    if quad == 0:
        return [
            (round(cx - arm_w, 4), round(cy - gap - arm_h, 4)),
            (round(cx - gap, 4), round(cy - gap - arm_h, 4)),
            (round(cx - gap, 4), round(cy - gap, 4)),
            (round(cx - arm_w + 0.24, 4), round(cy - gap, 4)),
            (round(cx - arm_w, 4), round(cy - gap - 0.24, 4)),
        ]
    if quad == 1:
        return [
            (round(cx + gap, 4), round(cy - arm_w, 4)),
            (round(cx + gap + arm_h, 4), round(cy - arm_w, 4)),
            (round(cx + gap + arm_h, 4), round(cy - gap - 0.24, 4)),
            (round(cx + gap + arm_h - 0.24, 4), round(cy - gap, 4)),
            (round(cx + gap, 4), round(cy - gap, 4)),
        ]
    if quad == 2:
        return [
            (round(cx + gap, 4), round(cy + gap, 4)),
            (round(cx + arm_w, 4), round(cy + gap, 4)),
            (round(cx + arm_w, 4), round(cy + gap + arm_h - 0.22, 4)),
            (round(cx + arm_w - 0.22, 4), round(cy + gap + arm_h, 4)),
            (round(cx + gap, 4), round(cy + gap + arm_h, 4)),
        ]
    return [
        (round(cx - gap - arm_h, 4), round(cy + gap, 4)),
        (round(cx - gap, 4), round(cy + gap, 4)),
        (round(cx - gap, 4), round(cy + arm_w, 4)),
        (round(cx - gap - arm_h + 0.22, 4), round(cy + arm_w, 4)),
        (round(cx - gap - arm_h, 4), round(cy + arm_w - 0.22, 4)),
    ]


# ---------------------------------------------------------------------------
# Graceful Data Adapters (diagram_data -> fallback to SlideSpec insights/kpis)
# ---------------------------------------------------------------------------

def dd_dict(spec: SlideSpec) -> Dict[str, Any]:
    raw = getattr(spec, "diagram_data", None)
    return raw if isinstance(raw, dict) else {}


def ins_items(spec: SlideSpec, count: int = 4) -> List[Tuple[str, str, str]]:
    out: List[Tuple[str, str, str]] = []
    for i, ins in enumerate(spec.insights or []):
        if len(out) >= count:
            break
        hd = (ins.heading or f"要点 {i + 1:02d}").strip()
        bd = (ins.body or "").strip()
        hl = (ins.highlight or hd).strip()
        out.append((hd, bd, hl))
    idx = len(out)
    while len(out) < count:
        idx += 1
        out.append((f"核心维度 {idx:02d}", (spec.takeaway or spec.title)[:34], f"维度 {idx:02d}"))
    return out


def kpi_items(spec: SlideSpec, count: int = 4) -> List[Tuple[str, str]]:
    out: List[Tuple[str, str]] = []
    for kp in (spec.kpis or []):
        if len(out) >= count:
            break
        out.append((str(kp.value or "--").strip(), str(kp.label or "核心指标").strip()))
    while len(out) < count:
        n = len(out) + 1
        out.append((f"{78 + n * 4}%", f"指标项 {n:02d}"))
    return out


def parse_pct(val_str: str, fallback: float = 0.75) -> float:
    m = re.search(r"(\d+(?:\.\d+)?)\s*%", str(val_str or ""))
    if m:
        return max(0.08, min(0.99, float(m.group(1)) / 100.0))
    return fallback
