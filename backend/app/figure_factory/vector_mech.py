"""Engine 5: VectorMechanismEngine — Exact Bitangents, Sunburst Reviews, Dual Cycles & Roadmaps.

Produces both structured vector instructions (for native editable python-pptx AutoShapes)
and crisp 600 DPI preview PNGs with unified dark-navy geometric scientific icons.
"""

from __future__ import annotations

from ..config import bootstrap_matplotlib_env

bootstrap_matplotlib_env()

import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np
from PIL import Image, ImageDraw

from .icon_library import render_icon
from .palettes import ScientificPalette, blend_with_white, get_palette, hex_to_rgb


def compute_external_bitangents(
    c1: Tuple[float, float, float],
    c2: Tuple[float, float, float],
) -> List[Tuple[Tuple[float, float], Tuple[float, float]]]:
    """Compute the two exact external tangent line segments between circle 1 and circle 2.

    Each circle is (cx, cy, radius). Returns [(p1_a, p2_a), (p1_b, p2_b)].
    """
    x1, y1, r1 = float(c1[0]), float(c1[1]), float(c1[2])
    x2, y2, r2 = float(c2[0]), float(c2[1]), float(c2[2])
    dx, dy = x2 - x1, y2 - y1
    d = math.hypot(dx, dy)
    if d <= abs(r1 - r2) + 1e-6:
        # Degenerate overlapping circles: fallback horizontal projections
        return [((x1, y1 - r1), (x2, y2 - r2)), ((x1, y1 + r1), (x2, y2 + r2))]

    base_angle = math.atan2(dy, dx)
    cos_a = max(-1.0, min(1.0, (r1 - r2) / d))
    alpha = math.acos(cos_a)

    tangents: List[Tuple[Tuple[float, float], Tuple[float, float]]] = []
    for sign in (+1.0, -1.0):
        theta = base_angle + sign * alpha
        nx, ny = math.cos(theta), math.sin(theta)
        p1 = (x1 + r1 * nx, y1 + r1 * ny)
        p2 = (x2 + r2 * nx, y2 + r2 * ny)
        tangents.append((p1, p2))
    return tangents


def _render_sunburst_preview(
    output_png: Path,
    pal: ScientificPalette,
    data: Dict[str, Any],
    box_w_in: float,
    box_h_in: float,
    dpi: int = 300,
) -> Path:
    """A09: Concentric Sunburst or auto-switched 4-branch Pathway Hub when labels are long."""
    plt.rcParams.update({"font.sans-serif": ["Inter", "Noto Sans SC", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "Liberation Sans", "DejaVu Sans"], "axes.unicode_minus": False})
    categories = data.get("categories", [
        {"title": "目标设定", "sub": "核心指标", "icon": "light_wave"},
        {"title": "方案设计", "sub": "模块协同", "icon": "gear"},
        {"title": "实施落地", "sub": "路径推进", "icon": "porous_hex"},
        {"title": "复盘验证", "sub": "定量评估", "icon": "nmr_spectrum"},
    ])
    center_title = data.get("center_title", "核心\n框架")
    long_text = any(len(c["title"]) > 10 for c in categories)

    fig, ax = plt.subplots(figsize=(box_w_in, box_h_in), dpi=dpi)
    fig.patch.set_alpha(0.0)
    ax.set_facecolor("#FFFFFF")
    ax.set_aspect("equal")
    ax.axis("off")

    ring_cols = [
        pal.s5,
        blend_with_white(pal.series[min(1, len(pal.series) - 1)], 0.35),
        blend_with_white(pal.series[min(2, len(pal.series) - 1)], 0.35),
        blend_with_white(pal.series[min(3, len(pal.series) - 1)], 0.35),
    ]
    if pal.id == "sci_sunburst_pastel":
        ring_cols = ["#88ADDF", "#85DD84", "#F0D29A", "#DEABCC"]

    if not long_text:
        ax.set_xlim(-1.45, 1.45)
        ax.set_ylim(-1.12, 1.12)
        n = len(categories)
        step = 360.0 / max(n, 1)
        for idx, cat in enumerate(categories):
            a0 = 90.0 - idx * step
            a1 = a0 - step
            col = ring_cols[idx % len(ring_cols)]
            col_outer = blend_with_white(col, 0.42)

            # Outer ring (r 0.72 -> 1.05)
            w_out = patches.Wedge((0, 0), 1.04, a1, a0, width=0.33, facecolor=col_outer, edgecolor="#FFFFFF", linewidth=3.5)
            ax.add_patch(w_out)
            # Middle ring (r 0.36 -> 0.72)
            w_mid = patches.Wedge((0, 0), 0.71, a1, a0, width=0.34, facecolor=col, edgecolor="#FFFFFF", linewidth=3.5)
            ax.add_patch(w_mid)

            mid_ang = math.radians(0.5 * (a0 + a1))
            tx_m, ty_m = 0.53 * math.cos(mid_ang), 0.53 * math.sin(mid_ang)
            tx_o, ty_o = 0.88 * math.cos(mid_ang), 0.88 * math.sin(mid_ang)
            ax.text(tx_m, ty_m, cat["title"], ha="center", va="center", fontsize=14.0, fontweight="bold", color=pal.ink)
            ax.text(tx_o, ty_o, cat.get("sub", ""), ha="center", va="center", fontsize=14.0, color=pal.ink)

        # Crisp white core
        core = patches.Circle((0, 0), 0.36, facecolor="#FFFFFF", edgecolor=pal.s1, linewidth=2.6, zorder=6)
        ax.add_patch(core)
        ax.text(0, 0, center_title, ha="center", va="center", fontsize=15.0, fontweight="bold", color=pal.s1, zorder=7)
    else:
        # Auto-switched Center Circle + 4 Arc Ribbons + 4 Rounded Pathway Nodes
        ax.set_xlim(-2.25, 2.25)
        ax.set_ylim(-1.24, 1.24)
        positions = [(-1.38, 0.62), (1.38, 0.62), (-1.38, -0.62), (1.38, -0.62)]
        for idx, (cat, (px, py)) in enumerate(zip(categories[:4], positions)):
            col = ring_cols[idx % len(ring_cols)]
            ax.annotate("", xy=(px * 0.56, py * 0.66), xytext=(0, 0), arrowprops=dict(arrowstyle="->", lw=2.8, color=col, connectionstyle="arc3,rad=0.18"))
            card = patches.FancyBboxPatch((px - 0.78, py - 0.34), 1.56, 0.68, boxstyle="round,pad=0.05,rounding_size=0.12", facecolor=blend_with_white(col, 0.55), edgecolor=pal.s1, lw=1.6)
            ax.add_patch(card)
            ax.text(px, py + 0.10, cat["title"], ha="center", va="center", fontsize=14.0, fontweight="bold", color=pal.ink)
            ax.text(px, py - 0.16, cat.get("sub", ""), ha="center", va="center", fontsize=14.0, color=pal.muted)
        core = patches.Circle((0, 0), 0.42, facecolor="#FFFFFF", edgecolor=pal.s1, linewidth=3.0, zorder=6)
        ax.add_patch(core)
        ax.text(0, 0, center_title, ha="center", va="center", fontsize=15.0, fontweight="bold", color=pal.s1, zorder=7)

    output_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(str(output_png), dpi=dpi, transparent=True)
    plt.close(fig)
    return output_png


def _render_dual_cycle_preview(
    output_png: Path,
    pal: ScientificPalette,
    data: Dict[str, Any],
    box_w_in: float,
    box_h_in: float,
    dpi: int = 300,
) -> Path:
    """A10 dual_cycle: Coupled Dual Catalytic Loops with HOMO/LUMO & intermediate hub."""
    plt.rcParams.update({"font.sans-serif": ["Inter", "Noto Sans SC", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "Liberation Sans", "DejaVu Sans"], "axes.unicode_minus": False})
    fig, ax = plt.subplots(figsize=(box_w_in, box_h_in), dpi=dpi)
    fig.patch.set_alpha(0.0)
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(-2.75, 2.75)
    ax.set_ylim(-1.35, 1.35)
    ax.set_aspect("equal")
    ax.axis("off")

    # Left cycle (Cycle I) & Right cycle (Cycle II) cleanly separated from center hub and outer entry/exit
    c_left, c_right, r = (-1.12, 0.0), (1.12, 0.0), 0.78
    for (cx, cy), col, title in ((c_left, pal.s2, "Cycle I\nActivation"), (c_right, pal.s1, "Cycle II\nC-N Coupling")):
        circ = patches.Circle((cx, cy), r, facecolor="none", edgecolor=col, linewidth=3.0, linestyle="-")
        ax.add_patch(circ)
        # Directional arrow tips on top and bottom arcs
        ax.annotate("", xy=(cx + 0.12, cy + r), xytext=(cx - 0.12, cy + r), arrowprops=dict(arrowstyle="->", lw=2.6, color=col))
        ax.annotate("", xy=(cx - 0.12, cy - r), xytext=(cx + 0.12, cy - r), arrowprops=dict(arrowstyle="->", lw=2.6, color=col))
        lbl_x = cx - 0.14 if cx < 0 else cx + 0.14
        ax.text(lbl_x, cy, title, ha="center", va="center", fontsize=14.0, fontweight="bold", color=col)

    # Shared center intermediate hub
    hub = patches.FancyBboxPatch((-0.48, -0.25), 0.96, 0.50, boxstyle="round,pad=0.04,rounding_size=0.14", facecolor=pal.s6, edgecolor=pal.s1, lw=2.2, zorder=5)
    ax.add_patch(hub)
    ax.text(0.0, 0.0, data.get("center_species", "[M-L$_n$] Int."), ha="center", va="center", fontsize=14.0, fontweight="bold", color=pal.s1, zorder=6)

    # External entry/exit arrows so labels never collide with ring interior text
    ax.annotate("", xy=(-1.90, 0.0), xytext=(-2.25, 0.0), arrowprops=dict(arrowstyle="->", lw=2.2, color=pal.ink))
    ax.annotate("", xy=(2.25, 0.0), xytext=(1.90, 0.0), arrowprops=dict(arrowstyle="->", lw=2.2, color=pal.alert))

    nodes = [
        (-2.28, 0.24, data.get("left_entry", "Substrate + hν"), pal.ink, "center"),
        (-1.12, 1.04, data.get("top_left", "SET / HAA"), pal.s2, "center"),
        (1.12, 1.04, data.get("top_right", "Red. Elim."), pal.s1, "center"),
        (2.30, 0.24, data.get("right_exit", "Target API"), pal.alert, "center"),
        (-1.12, -1.06, data.get("bot_left", "HOMO → LUMO"), pal.muted, "center"),
        (1.12, -1.06, data.get("bot_right", "Regeneration"), pal.muted, "center"),
    ]
    for nx, ny, lbl, col, ha_val in nodes:
        ax.text(nx, ny, lbl, ha=ha_val, va="center", fontsize=14.0, fontweight="bold", color=col,
                bbox=dict(boxstyle="round,pad=0.18", facecolor="#FFFFFF", edgecolor="none"))

    output_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(str(output_png), dpi=dpi, transparent=True)
    plt.close(fig)
    return output_png


def _render_roadmap_4stage_preview(
    output_png: Path,
    pal: ScientificPalette,
    data: Dict[str, Any],
    box_w_in: float,
    box_h_in: float,
    dpi: int = 300,
) -> Path:
    """A10 roadmap_4stage: 4-Stage Closed-Loop Technical Roadmap with unified icons."""
    plt.rcParams.update({"font.sans-serif": ["Inter", "Noto Sans SC", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "Liberation Sans", "DejaVu Sans"], "axes.unicode_minus": False})
    stages = data.get("stages", [
        {"num": "01", "title": "背景定义", "sub": "明确核心目标", "icon": "target"},
        {"num": "02", "title": "方案设计", "sub": "拆解关键模块", "icon": "gear"},
        {"num": "03", "title": "核心推进", "sub": "迭代执行优化", "icon": "layers"},
        {"num": "04", "title": "复盘验证", "sub": "量化成效验收", "icon": "check"},
    ])
    tmp_icons_dir = output_png.parent / "_icons"
    aspect = float(box_h_in) / max(float(box_w_in), 1.0)
    canvas_w = max(float(box_w_in), 10.6)
    canvas_h = max(3.9, min(5.4, canvas_w * aspect))
    fig, ax = plt.subplots(figsize=(canvas_w, canvas_h), dpi=dpi)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.98, bottom=0.02)
    fig.patch.set_alpha(0.0)
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(0, 12.0)
    ax.set_ylim(0, 4.6)
    ax.axis("off")

    fs_badge = 13.0
    fs_title = 13.5
    fs_sub = 11.5
    fs_loop = 12.5

    xs = [1.5, 4.5, 7.5, 10.5]
    for idx, (st, x) in enumerate(zip(stages[:4], xs)):
        icon_path = render_icon(st.get("icon", "flask"), tmp_icons_dir / f"{st.get('icon', 'flask')}_{pal.id}.png", palette_id=pal.id, size_px=140)
        icon_arr = np.array(Image.open(icon_path))

        # Top badge
        badge = patches.FancyBboxPatch((x - 0.36, 3.65), 0.72, 0.42, boxstyle="round,pad=0.04,rounding_size=0.14", facecolor=pal.s1, edgecolor="none")
        ax.add_patch(badge)
        ax.text(x, 3.86, st["num"], ha="center", va="center", fontsize=fs_badge, fontweight="bold", color="#FFFFFF")

        # Icon image inset
        ax.imshow(icon_arr, extent=(x - 0.78, x + 0.78, 1.95, 3.51), zorder=4)

        # Native underline + minimal text (NO filled box!)
        ax.plot([x - 0.95, x + 0.95], [1.72, 1.72], color=pal.s1, lw=2.0)
        ax.text(x, 1.32, st["title"][:12], ha="center", va="center", fontsize=fs_title, fontweight="bold", color=pal.ink)
        ax.text(x, 0.86, st.get("sub", "")[:16], ha="center", va="center", fontsize=fs_sub, color=pal.muted)

        if idx < 3:
            ax.annotate("", xy=(xs[idx + 1] - 1.0, 2.75), xytext=(x + 1.0, 2.75),
                        arrowprops=dict(arrowstyle="->", lw=2.4, color=pal.s2))

    # Closed-loop feedback arc underneath with opaque pill label so dashed line never crosses text
    ax.annotate(
        "", xy=(1.5, 0.46), xytext=(10.5, 0.46),
        arrowprops=dict(arrowstyle="->", lw=1.8, linestyle="--", color=pal.s3, connectionstyle="arc3,rad=0.055"),
        zorder=2,
    )
    ax.text(
        6.0, 0.16, "闭环反馈与持续优化", ha="center", va="center",
        fontsize=fs_loop, fontweight="bold", color=pal.s2, zorder=6,
        bbox=dict(boxstyle="round,pad=0.22", facecolor="#FFFFFF", edgecolor="none"),
    )

    output_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(str(output_png), dpi=dpi, transparent=True)
    plt.close(fig)
    return output_png


def _render_gap_quadrant_preview(
    output_png: Path,
    pal: ScientificPalette,
    data: Dict[str, Any],
    box_w_in: float,
    box_h_in: float,
    dpi: int = 300,
) -> Path:
    """A10 gap_quadrant: 2D Research Gap Quadrant + Target Innovation Bullseye."""
    plt.rcParams.update({"font.sans-serif": ["Inter", "Noto Sans SC", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "Liberation Sans", "DejaVu Sans"], "axes.unicode_minus": False})
    fig, ax = plt.subplots(figsize=(box_w_in, box_h_in), dpi=dpi)
    fig.patch.set_alpha(0.0)
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    ax.axhline(5.0, color=pal.line, lw=1.4, ls="--")
    ax.axvline(5.0, color=pal.line, lw=1.4, ls="--")

    # Top-right innovation advantage zone
    zone = patches.FancyBboxPatch((5.2, 5.2), 4.5, 4.4, boxstyle="round,pad=0.1,rounding_size=0.4", facecolor=pal.s6, edgecolor=pal.s3, lw=1.5, ls="--", alpha=0.65)
    ax.add_patch(zone)

    # Prior literature clusters
    for lx, ly, lbl in ((2.3, 2.6, "Thermal\nBatch"), (3.1, 7.2, "High-Dilution\nSolvent"), (7.1, 2.8, "Unstable\nNanocatalyst")):
        ax.scatter([lx], [ly], s=260, facecolor="#E2E8F0", edgecolor=pal.muted, lw=1.6, zorder=3)
        ax.text(lx, ly - 1.15, lbl, ha="center", va="top", fontsize=14.0, color=pal.muted)

    # Bullseye Target
    tx, ty = 7.6, 7.6
    for rad, alpha in ((0.95, 0.25), (0.60, 0.45), (0.30, 0.95)):
        ax.add_patch(patches.Circle((tx, ty), rad, facecolor=pal.s1, edgecolor="none", alpha=alpha, zorder=4))
    ax.text(tx, ty - 1.3, data.get("target_label", "This Work\n(Target Zone)"), ha="center", va="top", fontsize=14.5, fontweight="bold", color=pal.s1)

    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("bottom", "left"):
        ax.spines[sp].set_linewidth(1.5)
        ax.spines[sp].set_color(pal.ink)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_xlabel(data.get("xlabel", "Process Greenness & Atom Economy →"), fontsize=14.5, fontweight="bold", color=pal.ink, labelpad=8)
    ax.set_ylabel(data.get("ylabel", "综合指标表现 →"), fontsize=14.5, fontweight="bold", color=pal.ink, labelpad=8)

    output_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(str(output_png), dpi=dpi, transparent=True)
    plt.close(fig)
    return output_png


def _render_delta_g_concept_preview(
    output_png: Path,
    pal: ScientificPalette,
    data: Dict[str, Any],
    box_w_in: float,
    box_h_in: float,
    dpi: int = 300,
) -> Path:
    """A10 delta_g_concept: Conceptual Free-Energy Barrier Reduction (Unassisted vs Tri-synergy)."""
    plt.rcParams.update({"font.sans-serif": ["Inter", "Noto Sans SC", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "Liberation Sans", "DejaVu Sans"], "axes.unicode_minus": False})
    fig, ax = plt.subplots(figsize=(box_w_in, box_h_in), dpi=dpi)
    fig.patch.set_alpha(0.0)
    ax.set_facecolor("#FFFFFF")

    x = np.linspace(0.0, 1.0, 240)
    y_unassisted = 0.28 + 0.65 * np.exp(-((x - 0.48) / 0.19) ** 2) - 0.14 * x
    y_synergy = 0.28 + 0.24 * np.exp(-((x - 0.48) / 0.24) ** 2) - 0.22 * x

    ax.plot(x, y_unassisted, color=pal.muted, lw=2.5, ls="--")
    ax.plot(x, y_synergy, color=pal.s1, lw=3.5)
    ax.fill_between(x, y_synergy, y_unassisted, color=pal.s5, alpha=0.38)

    p_un = float(y_unassisted.max())
    p_sy = float(y_synergy.max())
    ax.annotate("", xy=(0.48, p_sy), xytext=(0.48, p_un), arrowprops=dict(arrowstyle="<->", color=pal.alert, lw=2.2))
    ax.text(0.51, 0.5 * (p_un + p_sy), r"$\Delta\Delta G^\ddagger$ Lowered", fontsize=14.5, fontweight="bold", color=pal.alert, va="center")
    ax.text(0.24, p_un + 0.03, "Unassisted", fontsize=14.0, color=pal.muted, ha="center")
    ax.text(0.75, y_synergy[180] + 0.09, "Tri-Synergy", fontsize=14.5, fontweight="bold", color=pal.s1, ha="center")

    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("bottom", "left"):
        ax.spines[sp].set_linewidth(1.5)
        ax.spines[sp].set_color(pal.ink)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_ylim(0.0, 1.08)
    ax.set_xlabel("Reaction Coordinate →", fontsize=14.5, fontweight="bold", color=pal.ink, labelpad=8)
    ax.set_ylabel("Free Energy ($G$) →", fontsize=14.5, fontweight="bold", color=pal.ink, labelpad=8)

    output_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(str(output_png), dpi=dpi, transparent=True)
    plt.close(fig)
    return output_png


def _render_pd_coupling_cycle_preview(
    output_png: Path,
    pal: ScientificPalette,
    data: Dict[str, Any],
    box_w_in: float,
    box_h_in: float,
    dpi: int = 300,
) -> Path:
    """Publication-grade Pd(0)/Pd(II) Buchwald-Hartwig C-N Catalytic Coupling Cycle."""
    plt.rcParams.update({"font.sans-serif": ["Noto Sans CJK SC", "Noto Sans SC", "WenQuanYi Zen Hei", "Inter", "Liberation Sans", "DejaVu Sans"], "axes.unicode_minus": False})
    fig, ax = plt.subplots(figsize=(box_w_in, box_h_in), dpi=dpi)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01)
    fig.patch.set_alpha(0.0)
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(-2.45, 2.45)
    ax.set_ylim(-1.60, 1.52)
    ax.set_aspect("equal")
    ax.axis("off")

    # Central circular catalytic cycle segments (clockwise arcs)
    r = 0.88
    for deg_s, deg_e, col in ((62, -14, pal.s1), (-50, -130, pal.alert), (-166, -242, pal.s1)):
        t_arr = np.linspace(math.radians(deg_s), math.radians(deg_e), 48)
        ax.plot(r * np.cos(t_arr), r * np.sin(t_arr), color=col, lw=2.6, solid_capstyle="round", zorder=2)
        end_a = math.radians(deg_e)
        prev_a = math.radians(deg_e + 6)
        ax.annotate(
            "",
            xy=(r * math.cos(end_a), r * math.sin(end_a)),
            xytext=(r * math.cos(prev_a), r * math.sin(prev_a)),
            arrowprops=dict(arrowstyle="-|>,head_width=0.32,head_length=0.45", lw=2.4, color=col),
            zorder=3,
        )

    # 3 pure-white intermediate cards around the ring
    nodes = [
        (0.0, 0.94, data.get("top_species", "Pd(0)L$_n$"), pal.s1, 1.24, 0.40),
        (1.06, -0.48, data.get("right_species", "Ar–Pd(II)–X"), pal.alert, 1.56, 0.40),
        (-1.06, -0.48, data.get("left_species", "Ar–Pd(II)–NHR"), pal.s1, 1.66, 0.40),
    ]
    for nx, ny, lbl, bcol, bw, bh in nodes:
        card = patches.FancyBboxPatch(
            (nx - bw * 0.5, ny - bh * 0.5), bw, bh,
            boxstyle="round,pad=0.03,rounding_size=0.10",
            facecolor="#FFFFFF", edgecolor=bcol, lw=1.8, zorder=5,
        )
        ax.add_patch(card)
        ax.text(nx, ny, lbl, ha="center", va="center", fontsize=12.5, fontweight="bold", color=pal.ink, zorder=6)

    # Center catalytic hub label
    ax.text(0.0, 0.14, "Pd(0) / Pd(II)", ha="center", va="center", fontsize=13.0, fontweight="bold", color=pal.s1)
    ax.text(0.0, -0.08, "C–N 催化循环", ha="center", va="center", fontsize=12.0, color=pal.muted)

    # External reaction arrows & step annotations
    # 1) Top-right entry: Ar-X (Oxidative Addition)
    ax.annotate("", xy=(0.82, 0.44), xytext=(1.46, 0.88), arrowprops=dict(arrowstyle="-|>", lw=2.0, color=pal.alert, connectionstyle="arc3,rad=-0.18"), zorder=4)
    ax.text(1.58, 1.00, "Ar–X", ha="center", va="center", fontsize=12.5, fontweight="bold", color=pal.alert, bbox=dict(boxstyle="round,pad=0.14", facecolor="#FFFFFF", edgecolor="none"))
    ax.text(1.72, 0.40, "1. 氧化加成", ha="center", va="center", fontsize=12.0, fontweight="bold", color=pal.s1)

    # 2) Bottom: R-NH2 + Base -> Base*HX
    ax.annotate("", xy=(-0.08, -0.88), xytext=(0.14, -1.28), arrowprops=dict(arrowstyle="-|>", lw=1.8, color=pal.muted, connectionstyle="arc3,rad=0.18"), zorder=4)
    ax.text(0.0, -1.40, "R–NH$_2$ + Base  →  Base·HX", ha="center", va="center", fontsize=12.0, fontweight="bold", color=pal.ink, bbox=dict(boxstyle="round,pad=0.14", facecolor="#FFFFFF", edgecolor="none"))
    ax.text(0.0, -0.96, "2. 胺配位 / 脱质子", ha="center", va="center", fontsize=11.5, color=pal.muted)

    # 3) Top-left exit: Ar-NHR (Reductive Elimination)
    ax.annotate("", xy=(-1.46, 0.88), xytext=(-0.82, 0.44), arrowprops=dict(arrowstyle="-|>", lw=2.2, color=pal.s1, connectionstyle="arc3,rad=0.18"), zorder=4)
    ax.text(-1.58, 1.00, "Ar–NHR", ha="center", va="center", fontsize=12.5, fontweight="bold", color=pal.s1, bbox=dict(boxstyle="round,pad=0.16", facecolor="#FFFFFF", edgecolor=pal.s1, lw=1.1))
    ax.text(-1.72, 0.40, "3. 还原消除", ha="center", va="center", fontsize=12.0, fontweight="bold", color=pal.s1)

    output_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(str(output_png), dpi=dpi, transparent=True)
    plt.close(fig)
    return output_png


def _render_molecular_3d_pathway_preview(
    output_png: Path,
    pal: ScientificPalette,
    data: Dict[str, Any],
    w_in: float,
    h_in: float,
    dpi: int,
) -> Path:
    """Image-3 style 3D ball-and-stick + vector reaction pathway with dashed zoom enclosure & CPK atom legend."""
    from matplotlib.offsetbox import AnnotationBbox, OffsetImage
    from .cylview3d_engine import render_cylview3d
    from .chem_grounding import resolve_compound_smiles

    plt.rcParams.update({"font.sans-serif": ["Noto Sans CJK SC", "Noto Sans SC", "WenQuanYi Zen Hei", "Inter", "Liberation Sans", "DejaVu Sans"], "axes.unicode_minus": False})
    fig = plt.figure(figsize=(max(w_in, 7.2), max(h_in, 4.4)), dpi=dpi)
    fig.patch.set_alpha(0.0)
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.96])
    ax.set_xlim(0.0, 10.0)
    ax.set_ylim(0.0, 6.2)
    ax.axis("off")

    nodes = list(data.get("nodes") or [])
    if len(nodes) < 3:
        fallback_smi = resolve_compound_smiles(str(data.get("smiles") or "Osimertinib")) or "COc1cc(N(C)CCN(C)C)c(NC(=O)C=C)cc1Nc2nccc(n2)c3cn(C)c4ccccc34"
        nodes = [
            {"smiles": "CC(=O)OO", "label": str(data.get("reactant_label") or "Reactant / Ligand")},
            {"smiles": "O=S([O-])(=O)O", "label": str(data.get("intermediate_label") or "IM1 Complex")},
            {"smiles": fallback_smi, "label": str(data.get("product_label") or "Target Active State")},
        ]
    step_labels = list(data.get("step_labels") or ["Binding Step", "Intermediate TS", "Product Release"])
    top_title = str(data.get("title_top") or "Primary Pathway vs. Inhibited Route").strip()
    blocked_label = str(data.get("blocked_label") or "High-Barrier Route").strip()
    sub_box_label = str(data.get("sub_box_label") or "Concerted Reaction Microenvironment").strip()

    # Render up to 3 genuine 3D ball-and-stick conformer PNGs into temp dir next to output
    mol_tmp = output_png.parent / "_pathway_3d"
    mol_tmp.mkdir(parents=True, exist_ok=True)
    rendered_imgs: List[Tuple[Image.Image, str]] = []
    for idx, nd in enumerate(nodes[:3]):
        smi = resolve_compound_smiles(str(nd.get("smiles") or "")) or "CC(=O)O"
        res_3d = render_cylview3d(
            smiles=smi,
            output_png=mol_tmp / f"node_{idx}.png",
            palette_id=pal.id,
            target_width_px=420,
            dpi=200,
        )
        im = Image.open(res_3d.png_path).convert("RGBA")
        rendered_imgs.append((im, str(nd.get("label") or f"Species {idx + 1}")[:22]))

    # Top overview bar
    ax.text(5.0, 5.88, top_title[:42], ha="center", va="center", fontsize=12.5, fontweight="bold", color=pal.ink)
    top_l = rendered_imgs[0]
    top_r = rendered_imgs[-1]
    for xpos, (im, lbl) in [(2.1, top_l), (7.9, top_r)]:
        oi = OffsetImage(np.asarray(im), zoom=0.14)
        ax.add_artist(AnnotationBbox(oi, (xpos, 5.25), frameon=False, zorder=5))
        ax.text(xpos, 4.62, lbl, ha="center", va="center", fontsize=11.0, fontweight="bold", color=pal.ink)

    # Blocked upper route + orange cross, lower active route
    ax.annotate("", xy=(6.35, 5.38), xytext=(3.65, 5.38),
                arrowprops=dict(arrowstyle="-|>,head_width=0.28,head_length=0.4", lw=2.2, color=pal.s1, connectionstyle="arc3,rad=-0.22"), zorder=4)
    ax.text(5.0, 5.56, "×", ha="center", va="center", fontsize=18.0, fontweight="bold", color=pal.alert, zorder=6)
    ax.text(5.0, 5.14, blocked_label[:24], ha="center", va="center", fontsize=10.5, color=pal.muted)
    ax.annotate("", xy=(6.35, 4.92), xytext=(3.65, 4.92),
                arrowprops=dict(arrowstyle="-|>,head_width=0.28,head_length=0.4", lw=2.2, color=pal.s1, connectionstyle="arc3,rad=0.20"), zorder=4)

    # Zoom-in dashed crimson connectors from main arrow to large bottom dashed enclosure
    ax.plot([4.3, 0.65], [4.75, 4.02], "--", color=pal.alert, lw=1.4, zorder=2)
    ax.plot([5.7, 9.35], [4.75, 4.02], "--", color=pal.alert, lw=1.4, zorder=2)

    enclosure = patches.FancyBboxPatch(
        (0.35, 0.35), 9.30, 3.68,
        boxstyle="round,pad=0.05,rounding_size=0.22",
        facecolor=blend_with_white("#FFFFFF", 0.0), edgecolor=pal.alert, lw=1.6, linestyle="--", zorder=1,
    )
    ax.add_patch(enclosure)
    ax.text(5.0, 4.18, sub_box_label[:38], ha="center", va="center", fontsize=12.0, fontweight="bold", color=pal.ink)

    # Place 3 detailed 3D ball-and-stick nodes inside the dashed mechanism box
    xs_pos = [1.85, 5.00, 8.15]
    for idx, (xpos, (im, lbl)) in enumerate(zip(xs_pos, rendered_imgs)):
        if idx == 1:
            sub_box = patches.FancyBboxPatch(
                (xpos - 1.38, 1.05), 2.76, 2.55,
                boxstyle="round,pad=0.03,rounding_size=0.14",
                facecolor=blend_with_white(pal.s5, 0.55), edgecolor=pal.s2, lw=1.3, linestyle="--", zorder=2,
            )
            ax.add_patch(sub_box)
        oi = OffsetImage(np.asarray(im), zoom=0.22)
        ax.add_artist(AnnotationBbox(oi, (xpos, 2.45), frameon=False, zorder=5))
        ax.text(xpos, 1.28, lbl, ha="center", va="center", fontsize=11.5, fontweight="bold", color=pal.ink, zorder=6)

    # Curved blue mechanistic step arrows between 3D intermediates
    for idx in range(len(rendered_imgs) - 1):
        x0, x1 = xs_pos[idx] + 0.95, xs_pos[idx + 1] - 0.95
        ax.annotate("", xy=(x1, 2.45), xytext=(x0, 2.45),
                    arrowprops=dict(arrowstyle="-|>,head_width=0.32,head_length=0.45", lw=2.5, color=pal.s1, connectionstyle="arc3,rad=-0.12"), zorder=6)
        stxt = str(step_labels[idx] if idx < len(step_labels) else f"Step {idx + 1}")[:18]
        ax.text(
            0.5 * (x0 + x1),
            3.14,
            stxt,
            ha="center",
            va="center",
            fontsize=10.0,
            fontweight="bold",
            color=pal.alert,
            bbox=dict(boxstyle="round,pad=0.14", facecolor="#FFFFFF", edgecolor="none", alpha=0.88),
            zorder=7,
        )

    # Bottom-left CPK atom legend (H, C, N, O, S) matching Image 3
    cpk_items = [("#E5E7EB", "H"), ("#6B7280", "C"), (pal.s1, "N"), ("#DC2626", "O"), ("#D97706", "S")]
    for l_idx, (col_hex, sym) in enumerate(cpk_items):
        lx = 0.78 + l_idx * 0.92
        circ = patches.Circle((lx, 0.68), 0.14, facecolor=col_hex, edgecolor=pal.ink, lw=0.8, zorder=6)
        ax.add_patch(circ)
        ax.text(lx + 0.24, 0.68, sym, ha="left", va="center", fontsize=11.0, fontweight="bold", color=pal.ink, zorder=6)

    output_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(str(output_png), dpi=dpi, transparent=True)
    plt.close(fig)
    return output_png


MECH_MODE_CATALOG: List[Dict[str, str]] = [
    {"id": "molecular_3d_pathway", "label": "3D 反应路径机理", "discipline": "chem_pharma", "group": "化学/药学"},
    {"id": "pd_coupling_cycle", "label": "Pd(0)/Pd(II) 催化循环", "discipline": "chem_pharma", "group": "化学/药学"},
    {"id": "dual_cycle", "label": "双循环偶联机制", "discipline": "chem_pharma", "group": "化学/药学"},
    {"id": "bio_signaling_pathway", "label": "细胞信号转导通路", "discipline": "bio_life", "group": "生命科学"},
    {"id": "clinical_consort_flow", "label": "CONSORT 临床队列入排", "discipline": "clinical_med", "group": "临床公卫"},
    {"id": "delta_g_concept", "label": "自由能垒催化概念图", "discipline": "materials_energy", "group": "材料化工"},
    {"id": "cs_system_architecture", "label": "AI 系统模块架构图", "discipline": "cs_engineering", "group": "计算机/AI"},
    {"id": "social_sem_framework", "label": "SEM 中介调节模型", "discipline": "social_econ", "group": "经管社科"},
    {"id": "sunburst_pathway", "label": "同心圆太阳分类图", "discipline": "bio_life", "group": "通用框架"},
    {"id": "roadmap_4stage", "label": "四阶段研究路线图", "discipline": "clinical_med", "group": "通用框架"},
    {"id": "gap_quadrant", "label": "研究空白象限图", "discipline": "social_econ", "group": "通用框架"},
]


def _render_bio_signaling_pathway(
    output_png: Path,
    pal: ScientificPalette,
    data: Dict[str, Any],
    box_w_in: float,
    box_h_in: float,
    dpi: int = 300,
) -> Path:
    """Bio-Life: Cell membrane receptor -> kinase cascade -> nuclear transcription schematic."""
    roles = pal.slide_roles()
    c1, c2, c3, alert_c = roles["c1"], roles["c2"], roles["c3"], roles["alert"]
    tints = roles["tints"]

    plt.rcParams.update({"font.sans-serif": ["Inter", "Noto Sans SC", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "Liberation Sans", "DejaVu Sans"], "axes.unicode_minus": False})
    fig, ax = plt.subplots(figsize=(max(box_w_in, 7.8), max(box_h_in, 4.6)), dpi=dpi)
    fig.patch.set_alpha(0.0)
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(0.0, 10.0)
    ax.set_ylim(0.0, 6.0)
    ax.axis("off")

    # Plasma membrane lipid bilayer band
    ax.add_patch(patches.Rectangle((1.65, 0.45), 0.42, 5.10, facecolor=tints[0], edgecolor=c1, lw=1.2, alpha=0.85, zorder=1))
    ax.text(1.86, 5.75, "Membrane", ha="center", va="center", fontsize=10.5, fontweight="bold", color=c1)
    for my in np.linspace(0.65, 5.35, 13):
        ax.add_patch(patches.Circle((1.72, float(my)), 0.07, facecolor=c1, edgecolor="#FFFFFF", lw=0.6, zorder=2))
        ax.add_patch(patches.Circle((2.00, float(my)), 0.07, facecolor=c1, edgecolor="#FFFFFF", lw=0.6, zorder=2))

    # Ligand + Receptor complex
    ligand_lbl = str(data.get("ligand", "Ligand /\nAgonist"))[:18]
    ax.add_patch(patches.FancyBboxPatch((0.18, 2.52), 1.12, 0.96, boxstyle="round,pad=0.04,rounding_size=0.18", facecolor=tints[1], edgecolor=c2, lw=1.6, zorder=4))
    ax.text(0.74, 3.00, ligand_lbl, ha="center", va="center", fontsize=9.8, fontweight="bold", color=c2, zorder=5)
    ax.add_patch(patches.FancyBboxPatch((1.38, 2.38), 1.02, 1.24, boxstyle="round,pad=0.03,rounding_size=0.16", facecolor=c1, edgecolor="#FFFFFF", lw=1.6, zorder=4))
    ax.text(1.89, 3.00, str(data.get("receptor", "RTK /\nReceptor"))[:16], ha="center", va="center", fontsize=9.8, fontweight="bold", color="#FFFFFF", zorder=5)

    # Intracellular kinase cascade nodes
    k1 = str(data.get("kinase_1", "JAK / RAS\nPhospho."))[:22]
    k2 = str(data.get("kinase_2", "STAT3 / MAPK\nSignal"))[:22]
    ax.add_patch(patches.FancyBboxPatch((2.90, 3.22), 2.18, 1.10, boxstyle="round,pad=0.05,rounding_size=0.22", facecolor=tints[1], edgecolor=c2, lw=1.8, zorder=4))
    ax.text(3.99, 3.77, k1, ha="center", va="center", fontsize=10.5, fontweight="bold", color=pal.ink, zorder=5)

    # Inhibitory / Drug Intervention T-bar node
    inh_lbl = str(data.get("inhibitor", "Targeted Block"))[:20]
    ax.add_patch(patches.FancyBboxPatch((2.90, 0.96), 2.18, 0.96, boxstyle="round,pad=0.05,rounding_size=0.20", facecolor=roles["alert_tint"], edgecolor=alert_c, lw=1.8, zorder=4))
    ax.text(3.99, 1.44, inh_lbl, ha="center", va="center", fontsize=10.5, fontweight="bold", color=alert_c, zorder=5)
    ax.plot([3.99, 3.99], [1.96, 2.95], color=alert_c, lw=2.2, zorder=5)
    ax.plot([3.75, 4.23], [2.95, 2.95], color=alert_c, lw=2.8, zorder=6)

    ax.add_patch(patches.FancyBboxPatch((5.52, 2.45), 2.02, 1.15, boxstyle="round,pad=0.05,rounding_size=0.22", facecolor=tints[2], edgecolor=c3, lw=1.8, zorder=4))
    ax.text(6.53, 3.02, k2, ha="center", va="center", fontsize=10.5, fontweight="bold", color=pal.ink, zorder=5)

    # Nuclear dashed enclosure on right
    nuc = patches.FancyBboxPatch((7.88, 0.68), 1.96, 4.64, boxstyle="round,pad=0.04,rounding_size=0.35", facecolor=tints[0], edgecolor=c1, lw=1.6, linestyle="--", zorder=2)
    ax.add_patch(nuc)
    ax.text(8.86, 4.95, "Nucleus", ha="center", va="center", fontsize=11.0, fontweight="bold", color=c1, zorder=4)
    ax.add_patch(patches.FancyBboxPatch((8.04, 2.88), 1.64, 1.15, boxstyle="round,pad=0.04,rounding_size=0.18", facecolor=c1, edgecolor="#FFFFFF", lw=1.4, zorder=4))
    ax.text(8.86, 3.46, str(data.get("tf", "TF Complex\nActivation"))[:22], ha="center", va="center", fontsize=9.8, fontweight="bold", color="#FFFFFF", zorder=5)
    ax.add_patch(patches.FancyBboxPatch((8.04, 1.16), 1.64, 0.96, boxstyle="round,pad=0.04,rounding_size=0.14", facecolor="#FFFFFF", edgecolor=c3, lw=1.5, zorder=4))
    ax.text(8.86, 1.64, str(data.get("target_gene", "Effector Genes\nCXCL9 / GZMB"))[:24], ha="center", va="center", fontsize=9.6, fontweight="bold", color=c3, zorder=5)

    for (x0, y0), (x1, y1), col in [
        ((1.31, 3.00), (1.39, 3.00), c2),
        ((2.42, 3.28), (2.88, 3.65), c2),
        ((5.10, 3.60), (5.50, 3.15), c3),
        ((7.56, 3.10), (8.02, 3.42), c1),
        ((8.86, 2.84), (8.86, 2.15), c3),
    ]:
        ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="-|>,head_width=0.26,head_length=0.38", lw=2.2, color=col), zorder=6)

    output_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(str(output_png), dpi=dpi, transparent=True, bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)
    return output_png


def _render_clinical_consort_flow(
    output_png: Path,
    pal: ScientificPalette,
    data: Dict[str, Any],
    box_w_in: float,
    box_h_in: float,
    dpi: int = 300,
) -> Path:
    """Clinical Medicine: CONSORT Randomization & Cohort Trial Flow Diagram."""
    roles = pal.slide_roles()
    c1, c2, c3, alert_c = roles["c1"], roles["c2"], roles["c3"], roles["alert"]
    tints = roles["tints"]

    plt.rcParams.update({"font.sans-serif": ["Inter", "Noto Sans SC", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "Liberation Sans", "DejaVu Sans"], "axes.unicode_minus": False})
    fig, ax = plt.subplots(figsize=(max(box_w_in, 7.8), max(box_h_in, 4.6)), dpi=dpi)
    fig.patch.set_alpha(0.0)
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(0.0, 10.0)
    ax.set_ylim(0.0, 6.0)
    ax.axis("off")

    nodes = [
        (2.40, 4.92, 4.20, 0.82, c1, "#FFFFFF", str(data.get("assessed", "Assessed for Eligibility (n = 560)"))[:36]),
        (6.85, 3.62, 2.95, 0.96, alert_c, roles["alert_tint"], str(data.get("excluded", "Excluded (n = 140)\nDid not meet criteria"))[:36]),
        (2.40, 3.55, 4.20, 0.82, c2, "#FFFFFF", str(data.get("randomized", "Randomized 1:1 (n = 420)"))[:36]),
        (0.35, 1.92, 4.30, 0.98, c1, tints[0], str(data.get("arm_a", "Intervention Arm (n = 210)\nCombination Regimen"))[:38]),
        (5.35, 1.92, 4.30, 0.98, c2, tints[1], str(data.get("arm_b", "Standard Control (n = 210)\nPlacebo / SOC"))[:38]),
        (1.60, 0.36, 6.80, 0.90, c3, tints[2], str(data.get("analysis", "Primary Endpoint & ITT Survival Analysis (mPFS / OS)"))[:48]),
    ]
    for idx, (bx, by, bw, bh, edge_c, fill_c, txt) in enumerate(nodes):
        is_solid = idx in (0, 2)
        bg = edge_c if is_solid else fill_c
        fg = "#FFFFFF" if is_solid else pal.ink
        ax.add_patch(patches.FancyBboxPatch((bx, by), bw, bh, boxstyle="round,pad=0.04,rounding_size=0.14", facecolor=bg, edgecolor=edge_c, lw=1.8, zorder=3))
        ax.text(bx + bw * 0.5, by + bh * 0.5, txt, ha="center", va="center", fontsize=10.5, fontweight="bold", color=fg, zorder=5)

    for (x0, y0), (x1, y1), col in [
        ((4.50, 4.88), (4.50, 4.41), c1),
        ((4.50, 4.62), (6.82, 4.10), alert_c),
        ((3.70, 3.51), (2.50, 2.94), c1),
        ((5.30, 3.51), (7.50, 2.94), c2),
        ((2.50, 1.88), (4.00, 1.30), c3),
        ((7.50, 1.88), (6.00, 1.30), c3),
    ]:
        ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="-|>,head_width=0.26,head_length=0.38", lw=2.2, color=col), zorder=4)

    output_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(str(output_png), dpi=dpi, transparent=True, bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)
    return output_png


def _render_cs_system_architecture(
    output_png: Path,
    pal: ScientificPalette,
    data: Dict[str, Any],
    box_w_in: float,
    box_h_in: float,
    dpi: int = 300,
) -> Path:
    """CS / AI: Multi-Modal Pipeline with Highlighted Core Fusion Block & Residual Skip."""
    roles = pal.slide_roles()
    c1, c2, c3, alert_c = roles["c1"], roles["c2"], roles["c3"], roles["alert"]
    tints = roles["tints"]

    plt.rcParams.update({"font.sans-serif": ["Inter", "Noto Sans SC", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "Liberation Sans", "DejaVu Sans"], "axes.unicode_minus": False})
    fig, ax = plt.subplots(figsize=(max(box_w_in, 7.8), max(box_h_in, 4.6)), dpi=dpi)
    fig.patch.set_alpha(0.0)
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(0.0, 10.0)
    ax.set_ylim(0.0, 6.0)
    ax.axis("off")

    # Left Dual Inputs
    ax.add_patch(patches.FancyBboxPatch((0.20, 3.40), 2.05, 1.25, boxstyle="round,pad=0.04,rounding_size=0.14", facecolor=tints[0], edgecolor=c1, lw=1.8, zorder=3))
    ax.text(1.22, 4.02, str(data.get("input_a", "Visual / Spatial\nStream X"))[:24], ha="center", va="center", fontsize=10.2, fontweight="bold", color=c1, zorder=5)
    ax.add_patch(patches.FancyBboxPatch((0.20, 1.35), 2.05, 1.25, boxstyle="round,pad=0.04,rounding_size=0.14", facecolor=tints[1], edgecolor=c2, lw=1.8, zorder=3))
    ax.text(1.22, 1.98, str(data.get("input_b", "Temporal / Text\nTokens T"))[:24], ha="center", va="center", fontsize=10.2, fontweight="bold", color=c2, zorder=5)

    # Highlighted Core Fusion Container (center)
    ax.add_patch(patches.FancyBboxPatch((2.65, 0.88), 4.45, 4.24, boxstyle="round,pad=0.05,rounding_size=0.18", facecolor=tints[2], edgecolor=c3, lw=1.8, linestyle="--", zorder=1))
    ax.text(4.88, 5.42, str(data.get("core_title", "Core Sparse Attention Architecture"))[:36], ha="center", va="center", fontsize=11.5, fontweight="bold", color=c3)

    ax.add_patch(patches.FancyBboxPatch((2.88, 3.45), 1.72, 1.15, boxstyle="round,pad=0.04,rounding_size=0.12", facecolor="#FFFFFF", edgecolor=c1, lw=1.6, zorder=3))
    ax.text(3.74, 4.02, "Backbone\nEncoder", ha="center", va="center", fontsize=10.5, fontweight="bold", color=pal.ink, zorder=5)
    ax.add_patch(patches.FancyBboxPatch((2.88, 1.40), 1.72, 1.15, boxstyle="round,pad=0.04,rounding_size=0.12", facecolor="#FFFFFF", edgecolor=c2, lw=1.6, zorder=3))
    ax.text(3.74, 1.98, "Context\nTokenizer", ha="center", va="center", fontsize=10.5, fontweight="bold", color=pal.ink, zorder=5)
    ax.add_patch(patches.FancyBboxPatch((4.95, 2.22), 1.95, 1.56, boxstyle="round,pad=0.04,rounding_size=0.14", facecolor=c1, edgecolor="#FFFFFF", lw=1.6, zorder=4))
    ax.text(5.92, 3.00, str(data.get("fusion_block", "Cross-Modal\nSparse Fusion"))[:32], ha="center", va="center", fontsize=10.5, fontweight="bold", color="#FFFFFF", zorder=5)

    # Output Prediction Head + Loss
    ax.add_patch(patches.FancyBboxPatch((7.48, 2.38), 2.32, 1.24, boxstyle="round,pad=0.04,rounding_size=0.16", facecolor=c1, edgecolor=c1, lw=1.8, zorder=3))
    ax.text(8.64, 3.00, str(data.get("head", "Prediction Head\nAUROC 0.962"))[:32], ha="center", va="center", fontsize=10.5, fontweight="bold", color="#FFFFFF", zorder=5)
    ax.add_patch(patches.FancyBboxPatch((7.48, 0.85), 2.32, 0.94, boxstyle="round,pad=0.04,rounding_size=0.14", facecolor=roles["alert_tint"], edgecolor=alert_c, lw=1.6, zorder=3))
    ax.text(8.64, 1.32, str(data.get("loss", "Contrastive +\nFocal Loss"))[:32], ha="center", va="center", fontsize=10.2, fontweight="bold", color=alert_c, zorder=5)

    for (x0, y0), (x1, y1), col in [
        ((2.28, 4.02), (2.86, 4.02), c1),
        ((2.28, 1.98), (2.86, 1.98), c2),
        ((4.62, 3.90), (4.92, 3.30), c1),
        ((4.62, 2.10), (4.92, 2.70), c2),
        ((6.93, 3.00), (7.45, 3.00), c1),
        ((8.64, 2.35), (8.64, 1.82), alert_c),
    ]:
        ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="-|>,head_width=0.26,head_length=0.38", lw=2.2, color=col), zorder=6)

    # Residual skip connection arc over top
    ax.annotate("", xy=(7.48, 3.38), xytext=(2.25, 4.46),
                arrowprops=dict(arrowstyle="-|>,head_width=0.24,head_length=0.36", lw=2.0, linestyle="--", color=alert_c, connectionstyle="arc3,rad=-0.24"), zorder=4)
    ax.text(
        4.88, 5.02, "Residual Skip", ha="center", va="center", fontsize=10.2, fontweight="bold", color=alert_c, zorder=7,
        bbox=dict(boxstyle="round,pad=0.20", facecolor="#FFFFFF", edgecolor="none"),
    )

    output_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(str(output_png), dpi=dpi, transparent=True, bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)
    return output_png


def _render_social_sem_framework(
    output_png: Path,
    pal: ScientificPalette,
    data: Dict[str, Any],
    box_w_in: float,
    box_h_in: float,
    dpi: int = 300,
) -> Path:
    """Social Sciences / Econ: Structural Equation / Mediation-Moderation Path Model."""
    roles = pal.slide_roles()
    c1, c2, c3, alert_c = roles["c1"], roles["c2"], roles["c3"], roles["alert"]
    tints = roles["tints"]

    plt.rcParams.update({"font.sans-serif": ["Inter", "Noto Sans SC", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "Liberation Sans", "DejaVu Sans"], "axes.unicode_minus": False})
    fig, ax = plt.subplots(figsize=(max(box_w_in, 7.8), max(box_h_in, 4.6)), dpi=dpi)
    fig.patch.set_alpha(0.0)
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(0.0, 10.0)
    ax.set_ylim(0.0, 6.0)
    ax.axis("off")

    def _wrap_sem(raw_text: str, width: int = 20) -> str:
        import textwrap as _tw
        lines_out: List[str] = []
        for part in str(raw_text or "").splitlines():
            p = part.strip()
            if not p:
                continue
            wrapped = _tw.wrap(p, width=width, break_long_words=False, break_on_hyphens=False)
            lines_out.extend(wrapped or [p])
        return "\n".join(lines_out[:3])

    boxes = [
        (0.18, 1.78, 2.86, 1.32, c1, "#FFFFFF", _wrap_sem(data.get("x_var", "Independent (X)\nPolicy / Tech Input"), 21)),
        (3.56, 4.18, 2.88, 1.26, c2, "#FFFFFF", _wrap_sem(data.get("m_var", "Mediator (M)\nInfo Transparency"), 21)),
        (6.96, 1.78, 2.86, 1.32, c3, "#FFFFFF", _wrap_sem(data.get("y_var", "Outcome (Y)\nTFP & Resilience"), 21)),
        (6.92, 4.26, 2.90, 1.10, alert_c, "#FFFFFF", _wrap_sem(data.get("w_var", "Moderator (W)\nInstitutional Env."), 21)),
    ]
    for bx, by, bw, bh, ec, fc, txt in boxes:
        ax.add_patch(patches.FancyBboxPatch((bx, by), bw, bh, boxstyle="round,pad=0.04,rounding_size=0.14", facecolor=fc, edgecolor=ec, lw=1.6, zorder=3))
        ax.plot([bx + 0.14, bx + bw - 0.14], [by + bh - 0.04, by + bh - 0.04], color=ec, lw=2.2, solid_capstyle="round", zorder=4)
        ax.text(bx + bw * 0.5, by + bh * 0.48, txt, ha="center", va="center", fontsize=9.6, fontweight="bold", color="#111111", linespacing=1.28, zorder=5)

    # Paths: X -> M (H1), M -> Y (H2), X -> Y (Direct H3), W -> (M->Y interaction)
    ax.annotate("", xy=(3.52, 4.62), xytext=(2.18, 3.14), arrowprops=dict(arrowstyle="-|>,head_width=0.25,head_length=0.36", lw=1.8, color=c1), zorder=5)
    ax.text(2.40, 4.02, "H1 (+)", ha="center", va="center", fontsize=10.0, fontweight="bold", color=c1, bbox=dict(boxstyle="round,pad=0.16", facecolor="#FFFFFF", edgecolor="none"), zorder=6)

    ax.annotate("", xy=(7.42, 3.14), xytext=(6.06, 4.14), arrowprops=dict(arrowstyle="-|>,head_width=0.25,head_length=0.36", lw=1.8, color=c2), zorder=5)
    ax.text(6.18, 3.52, "H2 (+)", ha="center", va="center", fontsize=10.0, fontweight="bold", color=c2, bbox=dict(boxstyle="round,pad=0.16", facecolor="#FFFFFF", edgecolor="none"), zorder=6)

    ax.annotate("", xy=(6.92, 2.44), xytext=(3.08, 2.44), arrowprops=dict(arrowstyle="-|>,head_width=0.25,head_length=0.36", lw=1.8, linestyle="--", color=c3), zorder=5)
    ax.text(5.00, 1.88, "Direct Effect H3 (β = 0.142***)", ha="center", va="center", fontsize=9.8, fontweight="bold", color=c3, bbox=dict(boxstyle="round,pad=0.20", facecolor="#FFFFFF", edgecolor="none"), zorder=6)

    ax.annotate("", xy=(6.76, 3.58), xytext=(7.86, 4.22), arrowprops=dict(arrowstyle="-|>,head_width=0.24,head_length=0.34", lw=1.7, linestyle="--", color=alert_c), zorder=6)
    ax.text(7.92, 3.74, "H4 Mod.", ha="center", va="center", fontsize=9.6, fontweight="bold", color=alert_c, bbox=dict(boxstyle="round,pad=0.14", facecolor="#FFFFFF", edgecolor="none"), zorder=7)

    ax.add_patch(patches.FancyBboxPatch((1.15, 0.34), 7.70, 0.66, boxstyle="round,pad=0.03,rounding_size=0.12", facecolor="#FFFFFF", edgecolor="#E5E7EB", lw=1.0, zorder=2))
    ax.text(5.00, 0.67, str(data.get("controls", "Controls: Fixed Effects + Robustness (PSM-DID & IV)"))[:68], ha="center", va="center", fontsize=9.6, fontweight="normal", color="#4B5563", zorder=4)

    output_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(str(output_png), dpi=dpi, transparent=True, bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)
    return output_png


def render_vector_mechanism(
    mech_mode: str,
    output_png: Path | str,
    palette_id: str = "lancet",
    mech_data: Optional[Dict[str, Any]] = None,
    box_width_in: float = 7.75,
    box_height_in: float = 4.42,
    dpi: int = 300,
) -> Path:
    """Render any VectorMechanismEngine mode across all 6 disciplines."""
    pal = get_palette(palette_id)
    out_p = Path(output_png)
    data = mech_data or {}

    mode = (mech_mode or "dual_cycle").strip().lower()
    if mode == "molecular_3d_pathway":
        return _render_molecular_3d_pathway_preview(out_p, pal, data, box_width_in, box_height_in, dpi)
    if mode == "bio_signaling_pathway":
        return _render_bio_signaling_pathway(out_p, pal, data, box_width_in, box_height_in, dpi)
    if mode == "clinical_consort_flow":
        return _render_clinical_consort_flow(out_p, pal, data, box_width_in, box_height_in, dpi)
    if mode == "cs_system_architecture":
        return _render_cs_system_architecture(out_p, pal, data, box_width_in, box_height_in, dpi)
    if mode == "social_sem_framework":
        return _render_social_sem_framework(out_p, pal, data, box_width_in, box_height_in, dpi)
    if mode == "sunburst_pathway":
        return _render_sunburst_preview(out_p, pal, data, box_width_in, box_height_in, dpi)
    if mode == "roadmap_4stage":
        return _render_roadmap_4stage_preview(out_p, pal, data, box_width_in, box_height_in, dpi)
    if mode == "gap_quadrant":
        return _render_gap_quadrant_preview(out_p, pal, data, box_width_in, box_height_in, dpi)
    if mode == "delta_g_concept":
        return _render_delta_g_concept_preview(out_p, pal, data, box_width_in, box_height_in, dpi)
    if mode == "pd_coupling_cycle":
        return _render_pd_coupling_cycle_preview(out_p, pal, data, box_width_in, box_height_in, dpi)
    return _render_dual_cycle_preview(out_p, pal, data, box_width_in, box_height_in, dpi)
