"""Publication-Grade Dynamic Mechanism Figure Renderer (BioRender / Blender 3D / ChemDraw Hybrid).

Generates multi-format deliverables from a normalized MechanismBlueprint:
- 300 DPI crisp white-canvas PNG
- Editable Vector SVG & Print-ready PDF
- Single-slide editable 16:9 PPTX (with bilingual Figure Legend in Speaker Notes)
- Optional native ChemDraw `.cdxml` + `.svg` when RDKit molecules are present
- Optional runnable Blender 4.x Cycles `.py` script when Blender 3D mode is active
"""

from __future__ import annotations

from ..config import bootstrap_matplotlib_env

bootstrap_matplotlib_env()

import datetime as _dt
import math
import textwrap
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as patches
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

from ..mpl_lock import MPL_LOCK
from ..providers.llm_image_provider import ModelProvider
from ..qa.font_resolver import configure_matplotlib_cjk_fonts
from .blender_3d_engine import render_blender_grade_scene, select_blender_scene_for_context
from .chem_grounding import canonicalize_smiles
from .chemdraw_engine import render_molecule
from .mechanism_svg_engine import extract_reaction_conditions
from .palettes import ScientificPalette, blend_with_white, get_palette


_ASPECT_DIMS_IN: Dict[str, Tuple[float, float]] = {
    "16:9": (13.333, 7.5),
    "4:3": (11.2, 8.4),
    "1:1": (9.6, 9.6),
    "3:4": (8.4, 11.2),
}


def _wrap_text(txt: str, width: int) -> str:
    s = str(txt or "").strip()
    if not s:
        return ""
    if len(s) <= width:
        return s
    return "\n".join(textwrap.wrap(s, width=width, break_long_words=True)[:2])


def _render_mol_sprite(
    smiles: str,
    out_png: Path,
    out_svg: Optional[Path],
    palette_id: str,
    chem_style: str = "acs1996",
) -> Tuple[Optional[Path], Optional[Path], Optional[Path]]:
    canon = canonicalize_smiles(smiles)
    if not canon:
        return None, None, None
    try:
        res = render_molecule(
            smiles=canon,
            output_png=out_png,
            output_svg=out_svg,
            palette_id=palette_id,
            fixed_bond_length_px=26,
            chem_style=chem_style,
            supersample=2,
        )
        return res.png_path, res.svg_path, res.cdxml_path
    except Exception:
        return None, None, None


def _place_image_aspect_fit(
    ax: Any,
    img_path: Path,
    cx: float,
    cy: float,
    max_w: float,
    max_h: float,
    zorder: int = 5,
) -> None:
    if not img_path.is_file():
        return
    with Image.open(img_path) as im:
        rgba = im.convert("RGBA")
        iw, ih = rgba.size
        arr = np.asarray(rgba)
    if iw <= 0 or ih <= 0:
        return
    scale = min(max_w / iw, max_h / ih)
    disp_w = iw * scale
    disp_h = ih * scale
    ax.imshow(
        arr,
        extent=(cx - disp_w * 0.5, cx + disp_w * 0.5, cy - disp_h * 0.5, cy + disp_h * 0.5),
        aspect="equal",
        interpolation="lanczos",
        zorder=zorder,
    )


def _draw_phospholipid_membrane(
    ax: Any,
    x_pos: float,
    y_bot: float,
    y_top: float,
    pal: ScientificPalette,
) -> None:
    """Draw a vertical double-layer phospholipid bilayer dividing extracellular vs cytoplasm zones."""
    dx = 0.14
    step_y = 0.22
    ys = np.arange(y_bot + 0.18, y_top - 0.12, step_y)
    # Soft band under bilayer
    band = patches.Rectangle(
        (x_pos - dx * 1.15, y_bot + 0.06),
        dx * 2.3,
        max(0.2, y_top - y_bot - 0.12),
        facecolor=blend_with_white(pal.s3, 0.84),
        edgecolor="none",
        zorder=2,
    )
    ax.add_patch(band)

    head_col = blend_with_white(pal.s2, 0.25)
    tail_col = blend_with_white(pal.s1, 0.55)
    for yy in ys:
        # Left & right hydrophilic polar head circles
        ax.add_patch(patches.Circle((x_pos - dx, float(yy)), 0.055, facecolor=head_col, edgecolor=pal.s1, lw=0.7, zorder=4))
        ax.add_patch(patches.Circle((x_pos + dx, float(yy)), 0.055, facecolor=head_col, edgecolor=pal.s1, lw=0.7, zorder=4))
        # Twin inward hydrophobic tails
        for dy_tail in (-0.022, 0.022):
            ax.plot([x_pos - dx + 0.05, x_pos - 0.015], [yy + dy_tail, yy + dy_tail], color=tail_col, lw=0.75, zorder=3)
            ax.plot([x_pos + dx - 0.05, x_pos + 0.015], [yy + dy_tail, yy + dy_tail], color=tail_col, lw=0.75, zorder=3)

    ax.text(
        x_pos,
        y_top + 0.10,
        "细胞质膜",
        ha="center",
        va="bottom",
        fontsize=8.5,
        fontweight="bold",
        color=pal.muted,
        bbox=dict(boxstyle="round,pad=0.15", facecolor="#FFFFFF", edgecolor="none"),
        zorder=6,
    )


def _draw_nuclear_boundary(
    ax: Any,
    x_pos: float,
    y_bot: float,
    y_top: float,
    pal: ScientificPalette,
) -> None:
    """Draw a crisp curved double dashed nuclear envelope."""
    ys = np.linspace(y_bot + 0.08, y_top - 0.08, 40)
    arch = np.sin((ys - y_bot) / max(0.1, (y_top - y_bot)) * math.pi) * 0.14
    xs1 = x_pos - arch
    xs2 = x_pos + 0.09 - arch
    ax.plot(xs1, ys, color=pal.s1, lw=1.6, ls="--", zorder=3)
    ax.plot(xs2, ys, color=blend_with_white(pal.s1, 0.45), lw=1.1, ls=":", zorder=3)
    ax.text(
        x_pos,
        y_top + 0.10,
        "核膜",
        ha="center",
        va="bottom",
        fontsize=8.5,
        fontweight="bold",
        color=pal.muted,
        bbox=dict(boxstyle="round,pad=0.15", facecolor="#FFFFFF", edgecolor="none"),
        zorder=6,
    )


def _draw_biological_icon(
    ax: Any,
    icon_type: str,
    cx: float,
    cy: float,
    radius: float,
    color_main: str,
    color_soft: str,
    pal: ScientificPalette,
    mol_sprite: Optional[Path] = None,
    label_hint: str = "",
) -> None:
    """Draw a crisp BioRender-inspired vector biological/chemical icon centered at (cx, cy)."""
    r = radius
    if icon_type == "small_molecule" and mol_sprite and mol_sprite.is_file():
        _place_image_aspect_fit(ax, mol_sprite, cx, cy, r * 2.75, r * 1.95, zorder=7)
        return

    if icon_type == "small_molecule":
        # Stylized hexagonal pharmacophore ring + substituent
        hex_patch = patches.RegularPolygon((cx - r * 0.18, cy), numVertices=6, radius=r * 0.62, orientation=math.radians(30), facecolor=color_soft, edgecolor=color_main, lw=1.9, zorder=6)
        ax.add_patch(hex_patch)
        ax.add_patch(patches.Circle((cx - r * 0.18, cy), r * 0.28, facecolor="none", edgecolor=color_main, lw=1.1, ls="--", zorder=7))
        ax.plot([cx + r * 0.36, cx + r * 0.74], [cy, cy + r * 0.30], color=color_main, lw=1.8, zorder=7)
        ax.add_patch(patches.Circle((cx + r * 0.76, cy + r * 0.32), r * 0.16, facecolor=pal.alert, edgecolor=color_main, lw=1.0, zorder=8))
        return

    if icon_type == "receptor":
        # Y-shaped transmembrane receptor dimer
        for sgn in (-1.0, 1.0):
            pts = [
                (cx + sgn * r * 0.12, cy - r * 0.72),
                (cx + sgn * r * 0.12, cy + r * 0.05),
                (cx + sgn * r * 0.56, cy + r * 0.62),
            ]
            ax.plot([p[0] for p in pts], [p[1] for p in pts], color=color_main, lw=3.2, solid_capstyle="round", zorder=7)
            ax.add_patch(patches.Circle((cx + sgn * r * 0.56, cy + r * 0.62), r * 0.16, facecolor=color_soft, edgecolor=color_main, lw=1.3, zorder=8))
        ax.add_patch(patches.Circle((cx, cy + r * 0.68), r * 0.20, facecolor=pal.alert, edgecolor="#FFFFFF", lw=1.0, zorder=9))
        return

    if icon_type == "nanoparticle":
        # Core-shell LNP / nanocarrier with surface ligands
        ax.add_patch(patches.Circle((cx, cy), r * 0.78, facecolor=color_soft, edgecolor=color_main, lw=2.0, zorder=6))
        ax.add_patch(patches.Circle((cx, cy), r * 0.44, facecolor="#FFFFFF", edgecolor=color_main, lw=1.3, ls="--", zorder=7))
        for ang_deg in (30, 150, 270):
            a = math.radians(ang_deg)
            ax.add_patch(patches.Circle((cx + r * 0.20 * math.cos(a), cy + r * 0.20 * math.sin(a)), r * 0.14, facecolor=pal.alert, zorder=8))
        for ang_deg in range(0, 360, 60):
            a = math.radians(ang_deg)
            px, py = cx + r * 0.88 * math.cos(a), cy + r * 0.88 * math.sin(a)
            ax.add_patch(patches.Circle((px, py), r * 0.10, facecolor=color_main, zorder=8))
        return

    if icon_type == "antibody":
        # Classic Y-shaped IgG immunoglobulin
        for sgn in (-1.0, 1.0):
            ax.plot([cx + sgn * r * 0.08, cx + sgn * r * 0.08], [cy - r * 0.72, cy + r * 0.02], color=color_main, lw=2.6, solid_capstyle="round", zorder=7)
            ax.plot([cx + sgn * r * 0.08, cx + sgn * r * 0.62], [cy + r * 0.02, cy + r * 0.62], color=color_main, lw=2.6, solid_capstyle="round", zorder=7)
            ax.plot([cx + sgn * r * 0.34, cx + sgn * r * 0.78], [cy - r * 0.02, cy + r * 0.42], color=color_soft, lw=2.2, solid_capstyle="round", zorder=7)
        return

    if icon_type == "dna_rna":
        # Stylized double helix / transcript strand
        xs = np.linspace(cx - r * 0.75, cx + r * 0.75, 48)
        phase = (xs - cx) / max(0.05, r * 0.45) * math.pi
        y1 = cy + r * 0.34 * np.sin(phase)
        y2 = cy - r * 0.34 * np.sin(phase)
        ax.plot(xs, y1, color=color_main, lw=2.0, zorder=7)
        ax.plot(xs, y2, color=pal.s2, lw=2.0, zorder=7)
        for idx in range(4, len(xs) - 4, 7):
            ax.plot([xs[idx], xs[idx]], [y1[idx], y2[idx]], color=color_soft, lw=1.4, zorder=6)
        return

    if icon_type == "mitochondria":
        outer = patches.FancyBboxPatch(
            (cx - r * 0.78, cy - r * 0.44),
            r * 1.56,
            r * 0.88,
            boxstyle=f"round,pad=0.02,rounding_size={r * 0.42}",
            facecolor=color_soft,
            edgecolor=color_main,
            lw=1.8,
            zorder=6,
        )
        ax.add_patch(outer)
        xs = np.linspace(cx - r * 0.56, cx + r * 0.56, 25)
        ys = cy + r * 0.22 * np.sin((xs - cx) / max(0.05, r * 0.16) * math.pi)
        ax.plot(xs, ys, color=color_main, lw=1.4, zorder=7)
        return

    if icon_type == "cell":
        ax.add_patch(patches.Circle((cx, cy), r * 0.74, facecolor=color_soft, edgecolor=color_main, lw=1.8, zorder=6))
        ax.add_patch(patches.Circle((cx - r * 0.12, cy + r * 0.08), r * 0.34, facecolor=blend_with_white(color_main, 0.55), edgecolor=color_main, lw=1.2, zorder=7))
        return

    if icon_type == "catalyst":
        poly = patches.RegularPolygon((cx, cy), numVertices=6, radius=r * 0.72, facecolor=color_soft, edgecolor=color_main, lw=2.0, zorder=6)
        ax.add_patch(poly)
        ax.add_patch(patches.Circle((cx, cy), r * 0.28, facecolor=pal.alert, edgecolor="#FFFFFF", lw=1.0, zorder=7))
        return

    if icon_type == "outcome":
        star_pts = []
        for k in range(10):
            ang = math.radians(k * 36 - 90)
            rad = r * (0.76 if k % 2 == 0 else 0.42)
            star_pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
        ax.add_patch(patches.Polygon(star_pts, closed=True, facecolor=color_soft, edgecolor=color_main, lw=1.6, zorder=6))
        return

    if icon_type == "assay":
        plate = patches.FancyBboxPatch((cx - r * 0.72, cy - r * 0.46), r * 1.44, r * 0.92, boxstyle="round,pad=0.02,rounding_size=0.08", facecolor=color_soft, edgecolor=color_main, lw=1.6, zorder=6)
        ax.add_patch(plate)
        for gx in (-0.36, 0.0, 0.36):
            for gy in (-0.18, 0.18):
                ax.add_patch(patches.Circle((cx + gx * r, cy + gy * r), r * 0.11, facecolor=color_main if gx <= 0 else pal.alert, zorder=7))
        return

    # Default: crisp globular signaling protein + optional 'P' phosphorylation tag
    pill = patches.FancyBboxPatch(
        (cx - r * 0.78, cy - r * 0.44),
        r * 1.56,
        r * 0.88,
        boxstyle=f"round,pad=0.02,rounding_size={r * 0.36}",
        facecolor=color_soft,
        edgecolor=color_main,
        lw=1.8,
        zorder=6,
    )
    ax.add_patch(pill)
    if any(k in label_hint.lower() for k in ("p-", "phospho", "erk", "mek", "akt", "stat")):
        ax.add_patch(patches.Circle((cx + r * 0.62, cy + r * 0.34), r * 0.24, facecolor=pal.alert, edgecolor="#FFFFFF", lw=1.0, zorder=8))
        ax.text(cx + r * 0.62, cy + r * 0.34, "P", ha="center", va="center", fontsize=7.5, fontweight="bold", color="#FFFFFF", zorder=9)


def _draw_node_card(
    ax: Any,
    node: Dict[str, str],
    cx: float,
    cy: float,
    card_w: float,
    card_h: float,
    pal: ScientificPalette,
    label_mode: str,
    mol_sprite: Optional[Path] = None,
) -> None:
    emp = node.get("emphasis", "normal")
    if emp == "inhibitor":
        main_col = pal.alert
        fill_col = blend_with_white(pal.alert, 0.88)
    elif emp == "alert":
        main_col = pal.alert
        fill_col = blend_with_white(pal.alert, 0.90)
    elif emp == "primary":
        main_col = pal.s1
        fill_col = blend_with_white(pal.s1, 0.88)
    else:
        main_col = pal.s2
        fill_col = "#FFFFFF"

    card = patches.FancyBboxPatch(
        (cx - card_w * 0.5, cy - card_h * 0.5),
        card_w,
        card_h,
        boxstyle="round,pad=0.02,rounding_size=0.16",
        facecolor=fill_col,
        edgecolor=main_col,
        lw=1.7 if emp in ("primary", "inhibitor", "alert") else 1.2,
        zorder=4,
    )
    ax.add_patch(card)

    has_sub = bool(node.get("sublabel")) and label_mode != "unlabeled_overlay"
    icon_cy = cy + (card_h * 0.16 if label_mode != "unlabeled_overlay" else 0.0)
    icon_r = min(card_w, card_h) * (0.24 if label_mode != "unlabeled_overlay" else 0.34)
    _draw_biological_icon(
        ax,
        node.get("icon_type", "protein"),
        cx,
        icon_cy,
        icon_r,
        color_main=main_col,
        color_soft=blend_with_white(main_col, 0.62),
        pal=pal,
        mol_sprite=mol_sprite,
        label_hint=node.get("label", ""),
    )

    if label_mode != "unlabeled_overlay":
        lbl_y = cy - card_h * (0.17 if has_sub else 0.25)
        ax.text(
            cx,
            lbl_y,
            _wrap_text(node.get("label", ""), 14),
            ha="center",
            va="center",
            fontsize=10.5,
            fontweight="bold",
            color=pal.ink,
            zorder=8,
        )
        if has_sub:
            ax.text(
                cx,
                cy - card_h * 0.37,
                _wrap_text(node.get("sublabel", ""), 18),
                ha="center",
                va="center",
                fontsize=8.0,
                color=pal.muted,
                zorder=8,
            )


def _draw_mechanism_edge(
    ax: Any,
    x1: float,
    y1: float,
    w1: float,
    h1: float,
    x2: float,
    y2: float,
    w2: float,
    h2: float,
    kind: str,
    label: str,
    pal: ScientificPalette,
    label_mode: str,
) -> None:
    """Connect card borders cleanly with arrow or perpendicular blunt T-bar inhibition."""
    dx = x2 - x1
    dy = y2 - y1
    dist = math.hypot(dx, dy)
    if dist < 1e-4:
        return
    ux, uy = dx / dist, dy / dist

    # Compute exact perimeter intersection offset for rounded rectangle
    def _border_offset(ux_v: float, uy_v: float, w: float, h: float) -> float:
        tx = (w * 0.5 + 0.08) / max(abs(ux_v), 1e-4)
        ty = (h * 0.5 + 0.08) / max(abs(uy_v), 1e-4)
        return min(tx, ty)

    off1 = _border_offset(ux, uy, w1, h1)
    off2 = _border_offset(ux, uy, w2, h2)
    if off1 + off2 >= dist:
        off1 = dist * 0.25
        off2 = dist * 0.25

    sx, sy = x1 + ux * off1, y1 + uy * off1
    ex, ey = x2 - ux * off2, y2 - uy * off2

    if kind == "inhibition":
        col = pal.alert
        ax.plot([sx, ex], [sy, ey], color=col, lw=2.3, zorder=5, solid_capstyle="round")
        # Draw crisp perpendicular T-bar cap at endpoint
        px, py = -uy * 0.14, ux * 0.14
        ax.plot([ex - px, ex + px], [ey - py, ey + py], color=col, lw=2.8, zorder=6, solid_capstyle="round")
    elif kind == "indirect":
        col = pal.muted
        ax.annotate(
            "",
            xy=(ex, ey),
            xytext=(sx, sy),
            arrowprops=dict(arrowstyle="-|>,head_width=0.25,head_length=0.35", lw=1.7, ls="--", color=col, shrinkA=0, shrinkB=0),
            zorder=5,
        )
    elif kind == "transport":
        col = pal.s2
        ax.annotate(
            "",
            xy=(ex, ey),
            xytext=(sx, sy),
            arrowprops=dict(arrowstyle="-|>,head_width=0.30,head_length=0.40", lw=2.2, color=col, shrinkA=0, shrinkB=0),
            zorder=5,
        )
    else:
        col = pal.s1
        ax.annotate(
            "",
            xy=(ex, ey),
            xytext=(sx, sy),
            arrowprops=dict(arrowstyle="-|>,head_width=0.30,head_length=0.42", lw=2.2, color=col, shrinkA=0, shrinkB=0),
            zorder=5,
        )

    if label and label_mode != "unlabeled_overlay" and dist > 1.2:
        mx, my = (sx + ex) * 0.5, (sy + ey) * 0.5 + (0.14 if abs(dy) < 0.35 else 0.0)
        ax.text(
            mx,
            my,
            label[:10],
            ha="center",
            va="center",
            fontsize=8.2,
            fontweight="bold",
            color=col,
            bbox=dict(boxstyle="round,pad=0.14", facecolor="#FFFFFF", edgecolor="none"),
            zorder=7,
        )


def _draw_header_and_steps(
    ax: Any,
    w_lim: float,
    h_lim: float,
    blueprint: Dict[str, Any],
    pal: ScientificPalette,
    label_mode: str,
) -> Tuple[float, float]:
    """Render crisp top title banner & bottom causal step strip; return safe inner (y_bot, y_top)."""
    if label_mode == "unlabeled_overlay":
        return 0.25, h_lim - 0.25

    title = str(blueprint.get("title") or "")
    subtitle = str(blueprint.get("subtitle") or "")
    ax.text(0.45, h_lim - 0.42, _wrap_text(title, 44), ha="left", va="center", fontsize=15.0, fontweight="bold", color=pal.ink, zorder=10)
    if subtitle:
        ax.text(w_lim - 0.45, h_lim - 0.42, subtitle[:42], ha="right", va="center", fontsize=9.5, color=pal.muted, zorder=10)
    ax.plot([0.45, w_lim - 0.45], [h_lim - 0.76, h_lim - 0.76], color=pal.line, lw=1.0, zorder=3)

    steps = [str(s).strip() for s in (blueprint.get("steps") or []) if str(s).strip()][:4]
    y_bot = 0.25
    if steps:
        strip_h = 0.72
        strip_y = 0.22
        xs = np.linspace(0.55, w_lim - 0.55, len(steps) + 1)
        for idx, st in enumerate(steps):
            bx = xs[idx]
            bw = (xs[idx + 1] - xs[idx]) - 0.14
            pill = patches.FancyBboxPatch(
                (bx, strip_y),
                bw,
                strip_h,
                boxstyle="round,pad=0.02,rounding_size=0.12",
                facecolor=blend_with_white(pal.s1, 0.93),
                edgecolor=pal.line,
                lw=0.9,
                zorder=3,
            )
            ax.add_patch(pill)
            ax.add_patch(patches.Circle((bx + 0.24, strip_y + strip_h * 0.5), 0.16, facecolor=pal.s1, zorder=4))
            ax.text(bx + 0.24, strip_y + strip_h * 0.5, f"{idx + 1}", ha="center", va="center", fontsize=8.5, fontweight="bold", color="#FFFFFF", zorder=5)
            ax.text(
                bx + 0.50,
                strip_y + strip_h * 0.5,
                _wrap_text(st, max(14, int(bw * 6.8))),
                ha="left",
                va="center",
                fontsize=8.6,
                color=pal.ink,
                zorder=5,
            )
        y_bot = strip_y + strip_h + 0.22
    return y_bot, h_lim - 0.92


def _draw_pathway_mechanism(
    ax: Any,
    w_lim: float,
    h_lim: float,
    blueprint: Dict[str, Any],
    pal: ScientificPalette,
    mol_sprites: Dict[str, Path],
) -> None:
    label_mode = str(blueprint.get("label_mode") or "short_labels")
    y_bot, y_top = _draw_header_and_steps(ax, w_lim, h_lim, blueprint, pal, label_mode)

    zones = list(blueprint.get("zones") or [])[:4]
    nodes = list(blueprint.get("nodes") or [])
    edges = list(blueprint.get("edges") or [])
    n_zones = max(1, len(zones))

    x_left, x_right = 0.45, w_lim - 0.45
    total_w = x_right - x_left
    gap = 0.34
    zone_w = (total_w - gap * (n_zones - 1)) / n_zones

    zone_bounds: Dict[str, Tuple[float, float]] = {}
    tints = [
        blend_with_white(pal.s5, 0.72),
        blend_with_white(pal.s4, 0.80),
        blend_with_white(pal.s3, 0.84),
        blend_with_white(pal.s6, 0.72),
    ]
    for zi, z in enumerate(zones):
        zx = x_left + zi * (zone_w + gap)
        zone_bounds[z["id"]] = (zx, zx + zone_w)
        z_rect = patches.FancyBboxPatch(
            (zx, y_bot),
            zone_w,
            y_top - y_bot - 0.28,
            boxstyle="round,pad=0.02,rounding_size=0.22",
            facecolor=tints[zi % len(tints)],
            edgecolor=blend_with_white(pal.s2, 0.65),
            lw=1.0,
            zorder=1,
        )
        ax.add_patch(z_rect)
        if label_mode != "unlabeled_overlay":
            ax.text(
                zx + 0.18,
                y_top - 0.48,
                str(z.get("title") or ""),
                ha="left",
                va="center",
                fontsize=10.0,
                fontweight="bold",
                color=pal.s1,
                zorder=5,
            )

        # Render biological compartment divider between adjacent zones
        if zi < n_zones - 1:
            sep_x = zx + zone_w + gap * 0.5
            z_kind = z.get("zone_kind", "")
            next_kind = zones[zi + 1].get("zone_kind", "")
            if z_kind == "extracellular" or zi == 0:
                _draw_phospholipid_membrane(ax, sep_x, y_bot + 0.08, y_top - 0.38, pal)
            elif next_kind == "nucleus" or zi == n_zones - 2:
                _draw_nuclear_boundary(ax, sep_x, y_bot + 0.08, y_top - 0.38, pal)

    # Distribute nodes cleanly inside their zones without overlap
    zone_nodes: Dict[str, List[Dict[str, str]]] = {z["id"]: [] for z in zones}
    for n in nodes:
        zid = n.get("zone_id")
        if zid not in zone_nodes:
            zid = zones[0]["id"]
        zone_nodes[zid].append(n)

    node_pos: Dict[str, Tuple[float, float, float, float]] = {}
    usable_y_bot = y_bot + 0.25
    usable_y_top = y_top - 0.72
    for z in zones:
        zn = zone_nodes[z["id"]]
        if not zn:
            continue
        zx0, zx1 = zone_bounds[z["id"]]
        cx = (zx0 + zx1) * 0.5
        card_w = min(2.45, (zx1 - zx0) * 0.84)
        cnt = len(zn)
        card_h = min(1.85, (usable_y_top - usable_y_bot - 0.26 * (cnt - 1)) / max(1, cnt))
        ys = np.linspace(usable_y_top - card_h * 0.5, usable_y_bot + card_h * 0.5, cnt) if cnt > 1 else [(usable_y_top + usable_y_bot) * 0.5]
        for n, cy in zip(zn, ys):
            node_pos[n["id"]] = (cx, float(cy), card_w, card_h)
            _draw_node_card(
                ax,
                n,
                cx,
                float(cy),
                card_w,
                card_h,
                pal,
                label_mode,
                mol_sprite=mol_sprites.get(n.get("smiles", "")),
            )

    for e in edges:
        if e["source"] in node_pos and e["target"] in node_pos:
            x1, y1, w1, h1 = node_pos[e["source"]]
            x2, y2, w2, h2 = node_pos[e["target"]]
            _draw_mechanism_edge(ax, x1, y1, w1, h1, x2, y2, w2, h2, e.get("kind", "activation"), e.get("label", ""), pal, label_mode)


def _draw_review_multipanel(
    ax: Any,
    w_lim: float,
    h_lim: float,
    blueprint: Dict[str, Any],
    pal: ScientificPalette,
    mol_sprites: Dict[str, Path],
) -> None:
    label_mode = str(blueprint.get("label_mode") or "short_labels")
    y_bot, y_top = _draw_header_and_steps(ax, w_lim, h_lim, blueprint, pal, label_mode)
    zones = list(blueprint.get("zones") or [])[:2]
    if len(zones) < 2:
        zones = [
            {"id": "panel_a", "title": "a  对照 / 病理机制组", "zone_kind": "panel_a"},
            {"id": "panel_b", "title": "b  靶向干预 / 联合治疗组", "zone_kind": "panel_b"},
        ]

    nodes = list(blueprint.get("nodes") or [])
    edges = list(blueprint.get("edges") or [])
    panel_gap = 0.42
    pw = (w_lim - 0.90 - panel_gap) * 0.5
    node_pos: Dict[str, Tuple[float, float, float, float]] = {}

    for pi, z in enumerate(zones):
        px = 0.45 + pi * (pw + panel_gap)
        bg = blend_with_white(pal.alert if pi == 0 else pal.s1, 0.94)
        bd = blend_with_white(pal.alert if pi == 0 else pal.s1, 0.55)
        card = patches.FancyBboxPatch(
            (px, y_bot),
            pw,
            y_top - y_bot - 0.12,
            boxstyle="round,pad=0.02,rounding_size=0.20",
            facecolor=bg,
            edgecolor=bd,
            lw=1.4,
            zorder=1,
        )
        ax.add_patch(card)
        if label_mode != "unlabeled_overlay":
            ax.text(
                px + 0.22,
                y_top - 0.36,
                str(z.get("title") or ("a  对照组" if pi == 0 else "b  干预组")),
                ha="left",
                va="center",
                fontsize=11.5,
                fontweight="bold",
                color=pal.alert if pi == 0 else pal.s1,
                zorder=6,
            )

        p_nodes = [n for n in nodes if n.get("zone_id") == z["id"]]
        if not p_nodes:
            half = max(1, len(nodes) // 2)
            p_nodes = nodes[:half] if pi == 0 else nodes[half:]
        cnt = max(1, len(p_nodes))
        cx = px + pw * 0.5
        cw = min(2.85, pw * 0.72)
        ch = min(1.38, (y_top - y_bot - 1.0 - 0.28 * (cnt - 1)) / cnt)
        ys = np.linspace(y_top - 0.78 - ch * 0.5, y_bot + 0.32 + ch * 0.5, cnt) if cnt > 1 else [(y_top + y_bot - 0.3) * 0.5]
        for n, cy in zip(p_nodes, ys):
            node_pos[n["id"]] = (cx, float(cy), cw, ch)
            _draw_node_card(ax, n, cx, float(cy), cw, ch, pal, label_mode, mol_sprite=mol_sprites.get(n.get("smiles", "")))

    for e in edges:
        if e["source"] in node_pos and e["target"] in node_pos:
            x1, y1, w1, h1 = node_pos[e["source"]]
            x2, y2, w2, h2 = node_pos[e["target"]]
            _draw_mechanism_edge(ax, x1, y1, w1, h1, x2, y2, w2, h2, e.get("kind", "activation"), e.get("label", ""), pal, label_mode)


def _draw_chemdraw_reaction(
    ax: Any,
    w_lim: float,
    h_lim: float,
    blueprint: Dict[str, Any],
    pal: ScientificPalette,
    mol_sprites: Dict[str, Path],
) -> None:
    label_mode = str(blueprint.get("label_mode") or "short_labels")
    y_bot, y_top = _draw_header_and_steps(ax, w_lim, h_lim, blueprint, pal, label_mode)

    nodes = list(blueprint.get("nodes") or [])
    compounds = list(blueprint.get("compounds") or [])
    # Build reaction sequence stages (3 items cleanly spaced horizontally)
    stages: List[Dict[str, str]] = []
    for n in nodes[:3]:
        stages.append(n)
    if not stages:
        for idx, c in enumerate(compounds[:3]):
            stages.append({"id": f"c{idx}", "label": c["name"], "sublabel": c.get("role", ""), "icon_type": "small_molecule", "emphasis": "primary", "smiles": c["smiles"]})

    mid_y = (y_bot + y_top) * 0.50
    n_st = max(2, len(stages))
    x_centers = np.linspace(1.85, w_lim - 1.85, n_st)
    box_w = min(2.85, (w_lim - 1.6) / n_st * 0.80)
    box_h = min(2.65, (y_top - y_bot) * 0.68)

    for idx, st in enumerate(stages):
        cx = float(x_centers[idx])
        smi = st.get("smiles") or (compounds[idx]["smiles"] if idx < len(compounds) else "")
        sp_path = mol_sprites.get(smi) if smi else None
        card = patches.FancyBboxPatch(
            (cx - box_w * 0.5, mid_y - box_h * 0.5),
            box_w,
            box_h,
            boxstyle="round,pad=0.02,rounding_size=0.16",
            facecolor="#FFFFFF",
            edgecolor=pal.s1 if idx == n_st - 1 else pal.line,
            lw=1.7 if idx == n_st - 1 else 1.2,
            zorder=3,
        )
        ax.add_patch(card)
        if sp_path and sp_path.is_file():
            _place_image_aspect_fit(ax, sp_path, cx, mid_y + 0.16, box_w * 0.86, box_h * 0.62, zorder=6)
        else:
            _draw_biological_icon(
                ax,
                st.get("icon_type", "catalyst"),
                cx,
                mid_y + 0.18,
                min(box_w, box_h) * 0.24,
                color_main=pal.s1,
                color_soft=blend_with_white(pal.s1, 0.72),
                pal=pal,
            )
        if label_mode != "unlabeled_overlay":
            ax.text(cx, mid_y - box_h * 0.34, _wrap_text(st.get("label", ""), 18), ha="center", va="center", fontsize=10.5, fontweight="bold", color=pal.ink, zorder=7)
            if st.get("sublabel"):
                ax.text(cx, mid_y - box_h * 0.44, _wrap_text(st["sublabel"], 20), ha="center", va="center", fontsize=8.5, color=pal.muted, zorder=7)

        if idx < n_st - 1:
            nx = float(x_centers[idx + 1])
            ax1 = cx + box_w * 0.5 + 0.12
            ax2 = nx - box_w * 0.5 - 0.12
            ax.annotate(
                "",
                xy=(ax2, mid_y + 0.05),
                xytext=(ax1, mid_y + 0.05),
                arrowprops=dict(arrowstyle="-|>,head_width=0.28,head_length=0.40", lw=2.2, color=pal.s1),
                zorder=6,
            )
            if label_mode != "unlabeled_overlay":
                src_txt = str(blueprint.get("source_text") or blueprint.get("title") or "")
                top_c, bot_c = extract_reaction_conditions(src_txt)
                if idx == 0 and top_c:
                    ax.text((ax1 + ax2) * 0.5, mid_y + 0.26, top_c, ha="center", va="bottom", fontsize=8.8, fontweight="bold", color=pal.s1, linespacing=1.35, zorder=7)
                if idx == n_st - 2 and bot_c:
                    ax.text((ax1 + ax2) * 0.5, mid_y - 0.14, bot_c, ha="center", va="top", fontsize=8.4, color=pal.ink, zorder=7)


def _draw_blender_delivery(
    ax: Any,
    w_lim: float,
    h_lim: float,
    blueprint: Dict[str, Any],
    pal: ScientificPalette,
    blender_png: Path,
) -> None:
    label_mode = str(blueprint.get("label_mode") or "short_labels")
    y_bot, y_top = _draw_header_and_steps(ax, w_lim, h_lim, blueprint, pal, label_mode)

    nodes = list(blueprint.get("nodes") or [])[:5]
    # Focal 3D render stage on left/center
    stage_cx = w_lim * 0.36
    stage_cy = (y_bot + y_top) * 0.50
    stage_w = w_lim * 0.54
    stage_h = (y_top - y_bot) * 0.86

    stage_frame = patches.FancyBboxPatch(
        (stage_cx - stage_w * 0.5, stage_cy - stage_h * 0.5),
        stage_w,
        stage_h,
        boxstyle="round,pad=0.02,rounding_size=0.22",
        facecolor=blend_with_white(pal.s5, 0.78),
        edgecolor=pal.line,
        lw=1.1,
        zorder=1,
    )
    ax.add_patch(stage_frame)
    _place_image_aspect_fit(ax, blender_png, stage_cx, stage_cy, stage_w * 0.90, stage_h * 0.90, zorder=5)

    # Right rail: numbered leader callouts connecting to the 3D specimen
    rail_x = w_lim * 0.68
    rail_w = w_lim * 0.28
    cnt = max(1, len(nodes))
    ys = np.linspace(y_top - 0.55, y_bot + 0.45, cnt) if cnt > 1 else [stage_cy]
    card_h = min(1.05, (y_top - y_bot - 0.55) / cnt - 0.14)

    # Keep center 3D specimen leader lines anchored cleanly onto the sphere/object silhouette
    anchor_offsets = [0.06, 0.14, 0.10, 0.12, 0.08]
    for idx, (n, cy) in enumerate(zip(nodes, ys)):
        box = patches.FancyBboxPatch(
            (rail_x, float(cy) - card_h * 0.5),
            rail_w,
            card_h,
            boxstyle="round,pad=0.02,rounding_size=0.14",
            facecolor="#FFFFFF",
            edgecolor=pal.alert if n.get("emphasis") in ("inhibitor", "alert") else pal.s1,
            lw=1.3,
            zorder=4,
        )
        ax.add_patch(box)
        anchor_x = stage_cx + stage_w * anchor_offsets[idx % len(anchor_offsets)]
        ax.plot([anchor_x, rail_x], [float(cy), float(cy)], color=pal.s2, lw=1.2, ls="--", zorder=6)
        ax.add_patch(patches.Circle((anchor_x, float(cy)), 0.065, facecolor=pal.alert if n.get("emphasis") in ("inhibitor", "alert") else pal.s1, edgecolor="#FFFFFF", lw=0.8, zorder=7))
        ax.add_patch(patches.Circle((rail_x + 0.24, float(cy)), 0.16, facecolor=pal.s1, zorder=7))
        ax.text(rail_x + 0.24, float(cy), f"{idx + 1}", ha="center", va="center", fontsize=8.5, fontweight="bold", color="#FFFFFF", zorder=8)
        if label_mode != "unlabeled_overlay":
            ax.text(rail_x + 0.50, float(cy) + (0.11 if n.get("sublabel") else 0.0), _wrap_text(n.get("label", ""), 14), ha="left", va="center", fontsize=9.8, fontweight="bold", color=pal.ink, zorder=8)
            if n.get("sublabel"):
                ax.text(rail_x + 0.50, float(cy) - 0.16, _wrap_text(n["sublabel"], 18), ha="left", va="center", fontsize=8.0, color=pal.muted, zorder=8)


def _draw_experimental_workflow(
    ax: Any,
    w_lim: float,
    h_lim: float,
    blueprint: Dict[str, Any],
    pal: ScientificPalette,
    mol_sprites: Dict[str, Path],
) -> None:
    label_mode = str(blueprint.get("label_mode") or "short_labels")
    y_bot, y_top = _draw_header_and_steps(ax, w_lim, h_lim, blueprint, pal, label_mode)

    nodes = list(blueprint.get("nodes") or [])[:4]
    n_cnt = max(2, len(nodes))
    x_centers = np.linspace(1.65, w_lim - 1.65, n_cnt)
    cw = min(2.55, (w_lim - 1.4) / n_cnt * 0.78)
    ch = min(3.25, (y_top - y_bot) * 0.78)
    cy = (y_bot + y_top) * 0.50

    for idx, n in enumerate(nodes):
        cx = float(x_centers[idx])
        card = patches.FancyBboxPatch(
            (cx - cw * 0.5, cy - ch * 0.5),
            cw,
            ch,
            boxstyle="round,pad=0.02,rounding_size=0.18",
            facecolor="#FFFFFF",
            edgecolor=pal.s1 if idx == n_cnt - 1 else pal.line,
            lw=1.6 if idx == n_cnt - 1 else 1.1,
            zorder=3,
        )
        ax.add_patch(card)
        badge = patches.FancyBboxPatch(
            (cx - cw * 0.28, cy + ch * 0.5 - 0.24),
            cw * 0.56,
            0.34,
            boxstyle="round,pad=0.02,rounding_size=0.10",
            facecolor=pal.s1,
            edgecolor="none",
            zorder=5,
        )
        ax.add_patch(badge)
        if label_mode != "unlabeled_overlay":
            ax.text(cx, cy + ch * 0.5 - 0.07, f"STEP 0{idx + 1}", ha="center", va="center", fontsize=8.5, fontweight="bold", color="#FFFFFF", zorder=6)
        _draw_biological_icon(
            ax,
            n.get("icon_type", "assay"),
            cx,
            cy + 0.16,
            min(cw, ch) * 0.24,
            color_main=pal.s1,
            color_soft=blend_with_white(pal.s1, 0.72),
            pal=pal,
            mol_sprite=mol_sprites.get(n.get("smiles", "")),
        )
        if label_mode != "unlabeled_overlay":
            ax.text(cx, cy - ch * 0.24, _wrap_text(n.get("label", ""), 14), ha="center", va="center", fontsize=10.5, fontweight="bold", color=pal.ink, zorder=7)
            if n.get("sublabel"):
                ax.text(cx, cy - ch * 0.37, _wrap_text(n["sublabel"], 18), ha="center", va="center", fontsize=8.2, color=pal.muted, zorder=7)

        if idx < n_cnt - 1:
            ax.annotate(
                "",
                xy=(float(x_centers[idx + 1]) - cw * 0.5 - 0.08, cy),
                xytext=(cx + cw * 0.5 + 0.08, cy),
                arrowprops=dict(arrowstyle="-|>,head_width=0.26,head_length=0.38", lw=2.2, color=pal.s1),
                zorder=6,
            )


def export_mechanism_single_slide_pptx(
    *,
    png_path: Path,
    output_pptx: Path,
    title: str,
    legend_zh: str,
    legend_en: str,
) -> Path:
    """Create an editable 16:9 PowerPoint file embedding the mechanism figure + bilingual Speaker Notes."""
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    slide = prs.slides.add_slide(prs.slide_layouts[6])

    # Crisp header text box
    tb = slide.shapes.add_textbox(Inches(0.55), Inches(0.32), Inches(12.2), Inches(0.55))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = title[:64]
    p.font.size = Pt(20)
    p.font.bold = True
    p.font.color.rgb = RGBColor(17, 24, 39)

    # Fit PNG cleanly onto white stage preserving aspect ratio
    with Image.open(png_path) as im:
        iw, ih = im.size
    max_w, max_h = 12.1, 5.75
    scale = min(max_w / max(1, iw), max_h / max(1, ih))
    disp_w, disp_h = iw * scale, ih * scale
    left_in = (13.333 - disp_w) * 0.5
    top_in = 0.96 + (max_h - disp_h) * 0.5
    slide.shapes.add_picture(str(png_path), Inches(left_in), Inches(top_in), width=Inches(disp_w), height=Inches(disp_h))

    # Bottom caption bar
    cap_tb = slide.shapes.add_textbox(Inches(0.55), Inches(6.85), Inches(12.2), Inches(0.45))
    ctf = cap_tb.text_frame
    ctf.word_wrap = True
    cp = ctf.paragraphs[0]
    cp.text = legend_zh[:140]
    cp.alignment = PP_ALIGN.LEFT
    cp.font.size = Pt(10.5)
    cp.font.color.rgb = RGBColor(71, 85, 105)

    # Full bilingual Figure Legend in Speaker Notes
    notes_slide = slide.notes_slide
    notes_slide.notes_text_frame.text = f"{legend_zh}\n\n{legend_en}".strip()

    output_pptx.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(output_pptx))
    return output_pptx


def render_mechanism_bundle(
    *,
    output_dir: Path,
    version_no: int,
    blueprint: Dict[str, Any],
    render_engine: str = "vector_hybrid",
    provider: Optional[ModelProvider] = None,
    reference_image_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Render PNG + SVG + PDF + single-slide PPTX (+ optional CDXML / Blender .py) for a version."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    v_tag = f"v{version_no:02d}"

    palette_id = str(blueprint.get("palette_id") or "editorial_cool")
    pal = get_palette(palette_id)
    ftype = str(blueprint.get("figure_type") or "pathway_mechanism")
    style = str(blueprint.get("style_preset") or "biorender_clean")
    aspect = str(blueprint.get("canvas_aspect") or "16:9")
    label_mode = str(blueprint.get("label_mode") or "short_labels")
    compiled_prompt = str(blueprint.get("compiled_prompt") or "")

    box_w_in, box_h_in = _ASPECT_DIMS_IN.get(aspect, (13.333, 7.5))
    png_path = out_dir / f"mechanism_{v_tag}.png"
    svg_path = out_dir / f"mechanism_{v_tag}.svg"
    pdf_path = out_dir / f"mechanism_{v_tag}.pdf"
    pptx_path = out_dir / f"mechanism_{v_tag}.pptx"

    sources: Dict[str, str] = {}
    qa_notes: List[str] = []
    engine_label = f"BioRender/Vector ({style})"

    # Pre-render RDKit SMILES sprites + CDXML for any chemical nodes/compounds
    mol_sprites: Dict[str, Path] = {}
    all_smiles: List[str] = []
    for n in blueprint.get("nodes") or []:
        if n.get("smiles"):
            all_smiles.append(str(n["smiles"]))
    for c in blueprint.get("compounds") or []:
        if c.get("smiles"):
            all_smiles.append(str(c["smiles"]))
    for idx, smi in enumerate(dict.fromkeys(all_smiles)):
        sp_png, sp_svg, sp_cdxml = _render_mol_sprite(
            smi,
            out_dir / f"{v_tag}_mol_{idx}.png",
            out_dir / f"{v_tag}_mol_{idx}.svg" if idx == 0 else None,
            palette_id=palette_id,
            chem_style="acs1996",
        )
        if sp_png:
            mol_sprites[smi] = sp_png
        if idx == 0 and sp_cdxml and sp_cdxml.is_file():
            sources["cdxml"] = str(sp_cdxml)

    # Cloud AI Image Path when explicitly chosen and active
    used_cloud_ai = False
    if render_engine == "ai_cloud" and provider and provider.active_image_backend() != "local":
        raw_ai_png = out_dir / f"mechanism_{v_tag}_cloud_raw.png"
        ok_ai = provider.generate_image(
            compiled_prompt,
            raw_ai_png,
            timeout=70.0,
            aspect_ratio=aspect,
            reference_image_path=reference_image_path,
        )
        if ok_ai and raw_ai_png.is_file():
            used_cloud_ai = True
            engine_label = f"Cloud AI ({provider.active_image_backend()})"
            qa_notes.append(f"已调用云端图像模型（{provider.active_image_backend()}）生成机制底图并封装白底高清输出。")
            with MPL_LOCK:
                configure_matplotlib_cjk_fonts("Inter", "Noto Sans SC")
                fig, ax = plt.subplots(figsize=(box_w_in, box_h_in), dpi=300)
                fig.patch.set_facecolor("#FFFFFF")
                ax.set_facecolor("#FFFFFF")
                ax.set_xlim(0, box_w_in)
                ax.set_ylim(0, box_h_in)
                ax.set_aspect("equal")
                ax.axis("off")
                y_bot, y_top = _draw_header_and_steps(ax, box_w_in, box_h_in, blueprint, pal, label_mode)
                _place_image_aspect_fit(ax, raw_ai_png, box_w_in * 0.5, (y_bot + y_top) * 0.5, box_w_in - 0.9, y_top - y_bot - 0.15, zorder=5)
                fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
                fig.savefig(str(png_path), dpi=300, facecolor="#FFFFFF")
                fig.savefig(str(svg_path), facecolor="#FFFFFF")
                fig.savefig(str(pdf_path), facecolor="#FFFFFF")
                plt.close(fig)

    if not used_cloud_ai:
        if render_engine == "ai_cloud":
            qa_notes.append("当前未检测到可用云端生图模型 Key，已自动无缝回落至高定矢量 / Blender / ChemDraw 确定性渲染引擎。")

        blender_png: Optional[Path] = None
        if ftype == "blender_delivery" or style == "blender_3d":
            scene_id = str(blueprint.get("blender_scene") or select_blender_scene_for_context("chem_pharma", str(blueprint.get("title") or "")))
            bpy_path = out_dir / f"mechanism_{v_tag}_blender.py"
            blender_png = out_dir / f"mechanism_{v_tag}_3d_stage.png"
            _, bpy_out = render_blender_grade_scene(
                scene_id,
                blender_png,
                palette_id=palette_id,
                width=1200,
                height=800,
                export_bpy_path=bpy_path,
            )
            if bpy_out and bpy_out.is_file():
                sources["blender_py"] = str(bpy_out)
            engine_label = f"Blender 3D PBR + Vector ({scene_id})"

        with MPL_LOCK:
            configure_matplotlib_cjk_fonts("Inter", "Noto Sans SC")
            fig, ax = plt.subplots(figsize=(box_w_in, box_h_in), dpi=300)
            fig.patch.set_facecolor("#FFFFFF")
            ax.set_facecolor("#FFFFFF")
            ax.set_xlim(0, box_w_in)
            ax.set_ylim(0, box_h_in)
            ax.set_aspect("equal")
            ax.axis("off")

            if ftype == "review_multipanel":
                _draw_review_multipanel(ax, box_w_in, box_h_in, blueprint, pal, mol_sprites)
                engine_label = "BioRender 双面板对比矢量"
            elif ftype == "chemdraw_reaction":
                _draw_chemdraw_reaction(ax, box_w_in, box_h_in, blueprint, pal, mol_sprites)
                engine_label = "ChemDraw ACS 1996 + RDKit"
            elif ftype == "blender_delivery" and blender_png and blender_png.is_file():
                _draw_blender_delivery(ax, box_w_in, box_h_in, blueprint, pal, blender_png)
            elif ftype == "experimental_workflow":
                _draw_experimental_workflow(ax, box_w_in, box_h_in, blueprint, pal, mol_sprites)
                engine_label = "实验技术路线矢量"
            elif style == "blender_3d" and blender_png and blender_png.is_file():
                _draw_blender_delivery(ax, box_w_in, box_h_in, blueprint, pal, blender_png)
            else:
                _draw_pathway_mechanism(ax, box_w_in, box_h_in, blueprint, pal, mol_sprites)
                engine_label = "BioRender 极简矢量通路"

            fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
            fig.savefig(str(png_path), dpi=300, facecolor="#FFFFFF")
            fig.savefig(str(svg_path), facecolor="#FFFFFF")
            fig.savefig(str(pdf_path), facecolor="#FFFFFF")
            plt.close(fig)

    if svg_path.is_file():
        sources["svg"] = str(svg_path)
    if pdf_path.is_file():
        sources["pdf"] = str(pdf_path)

    export_mechanism_single_slide_pptx(
        png_path=png_path,
        output_pptx=pptx_path,
        title=str(blueprint.get("title") or "Mechanism Schematic"),
        legend_zh=str(blueprint.get("legend_zh") or ""),
        legend_en=str(blueprint.get("legend_en") or ""),
    )
    if pptx_path.is_file():
        sources["pptx"] = str(pptx_path)

    w_px, h_px = 1600, 900
    if png_path.is_file():
        with Image.open(png_path) as im:
            w_px, h_px = im.size

    if not qa_notes:
        qa_notes.append("已完成 SVG 矢量、印刷级 PDF 与可编辑单页 PPTX 封装。")

    return {
        "version_id": v_tag,
        "version_no": version_no,
        "title": blueprint.get("title"),
        "png_path": str(png_path),
        "width": w_px,
        "height": h_px,
        "engine": engine_label,
        "sources": sources,
        "compiled_prompt": compiled_prompt,
        "qa_notes": qa_notes,
        "created_at": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
    }
