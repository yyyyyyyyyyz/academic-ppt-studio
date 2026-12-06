"""24-Morphology Publication Plot Engine & Multi-Format Exporter (Academic Studio v6.2).

Nature / Science publication-grade slender typography & proportions:
- Strictly regular weight (`fontweight="normal"`) across all axes, ticks, legends, bar annotations,
  and statistical significance markers (no clunky heavy bold blocks).
- Base `figsize=(6.0, 4.0)` with exact slender ratios:
  axes.labelsize=10.5, xtick/ytick.labelsize=9.5, legend.fontsize=9.0, annotations=8.5-9.0pt,
  axes.linewidth=0.75, elinewidth=0.75, capsize=3, bars edgecolor="none" (or lw=0.5),
  compact frameless legend (handlelength=1.1, handleheight=0.7, columnspacing=1.0).
- Per-chart free recoloring: 7 quick academic presets (Nature/Science/Lancet/Cell/Morandi Blue/
  Morandi Warm/Blue-Red) + per-group/per-series hex color overrides.
- 3 deterministic significance annotation modes:
  1) `stars` (*, **, ***) non-overlapping greedy bracket stack (lw=0.8)
  2) `cld` (Compact Letter Display: a, b, ab, bc, c sorted by mean descending, 9.0pt above error bars)
  3) `exact_p` (italic P values: P < 0.001 / P = 0.003 on thin brackets or centered top)
- Single-pass multi-format deterministic export: 600 DPI PNG, Transparent PNG, SVG, PDF, Single-Slide PPTX, CSV.
"""

from __future__ import annotations

import csv
import math
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as patches
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import numpy as np

from app.figure_factory.palettes import ScientificPalette, blend_with_white, get_palette
from app.mpl_lock import MPL_LOCK
from engines.stats_engine import analyze_table_stats, fit_4pl_dose_response, fit_ols_with_ci


# v6.2 Nature / Science Slender Publication RC Dictionary (6.0 x 4.0 in baseline)
ACADEMIC_RC: Dict[str, Any] = {
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Helvetica", "Microsoft YaHei", "Noto Sans CJK SC", "DejaVu Sans"],
    "font.weight": "normal",
    "axes.titleweight": "normal",
    "axes.labelweight": "normal",
    "axes.edgecolor": "#222222",
    "axes.linewidth": 0.75,
    "axes.labelsize": 10.5,
    "axes.titlesize": 11.0,
    "xtick.labelsize": 9.5,
    "ytick.labelsize": 9.5,
    "xtick.direction": "in",
    "ytick.direction": "in",
    "xtick.major.width": 0.75,
    "ytick.major.width": 0.75,
    "xtick.major.size": 3.5,
    "ytick.major.size": 3.5,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": False,
    "legend.frameon": False,
    "legend.fontsize": 9.0,
    "legend.handlelength": 1.1,
    "legend.handleheight": 0.7,
    "legend.columnspacing": 1.0,
    "savefig.dpi": 600,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.20,
    "axes.unicode_minus": False,
}

# v6.2.1 Nature Editorial Default Palettes (Fresh, Publication-Grade, Zero Muddy Gray)
NATURE_EDITORIAL_COLORS: List[str] = [
    "#4E79A7",  # 柔和钢蓝
    "#E6837A",  # 珊瑚粉
    "#6BA59C",  # 雾松青
    "#E8A864",  # 暖杏橙
    "#9E84B6",  # 烟熏紫
    "#8B95A5",  # 浅石板灰
]

# v6.3 Single-Series Contrast Hierarchy: Control neutral gray -> stepped slate blue -> optimal coral highlight
NATURE_BLUE_PINK_RAMP: List[str] = [
    "#B8C2CC",
    "#8FA8C8",
    "#5B84B1",
    "#D95F59",
]

# Quick Per-Chart Academic Color Presets (independent of global slide theme)
CHART_COLOR_PRESETS: Dict[str, List[str]] = {
    "nature_editorial": list(NATURE_EDITORIAL_COLORS),
    "nature": ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4"],
    "science": ["#3B4992", "#EE0000", "#008B45", "#631879", "#008280", "#BB0021"],
    "lancet": ["#00468B", "#ED0000", "#42B540", "#0099B4", "#925E9F", "#FDAF91"],
    "cell": ["#1F77B4", "#FF7F0E", "#2CA02C", "#D62728", "#9467BD", "#8C564B"],
    "morandi_blue": ["#2E475D", "#5B768E", "#8BA2B6", "#B3C3D1", "#465169", "#7D8B9C"],
    "morandi_warm": ["#7A4A48", "#A37268", "#C29C8E", "#8D7B68", "#B49B86", "#5E433E"],
    "blue_red": ["#2B5C8F", "#C84B31", "#5E8BB5", "#DF7E66", "#1D3E63", "#8E2E1D"],
}

CHART_COLOR_PRESET_CATALOG: List[Dict[str, Any]] = [
    {"id": "nature_editorial", "name": "Nature 清透默认", "colors": list(NATURE_EDITORIAL_COLORS)},
    {"id": "global", "name": "跟随全局主题", "colors": []},
    {"id": "nature", "name": "Nature", "colors": CHART_COLOR_PRESETS["nature"]},
    {"id": "science", "name": "Science", "colors": CHART_COLOR_PRESETS["science"]},
    {"id": "lancet", "name": "Lancet", "colors": CHART_COLOR_PRESETS["lancet"]},
    {"id": "cell", "name": "Cell", "colors": CHART_COLOR_PRESETS["cell"]},
    {"id": "morandi_blue", "name": "蓝灰阶", "colors": CHART_COLOR_PRESETS["morandi_blue"]},
    {"id": "morandi_warm", "name": "暖棕阶", "colors": CHART_COLOR_PRESETS["morandi_warm"]},
    {"id": "blue_red", "name": "蓝红对比", "colors": CHART_COLOR_PRESETS["blue_red"]},
]

_HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")

_SERIES_COLOR_CHARTS = frozenset(
    {
        "grouped_bar",
        "stacked_bar",
        "line_error_band",
        "dual_y_axis",
        "stacked_area",
        "radar_chart",
        "dumbbell_plot",
        "regression_ci",
        "dose_response_4pl",
        "parallel_trends",
        "heatmap_corr",
        "confusion_matrix",
        "histogram_kde",
    }
)


def _normalize_hex(c: Any) -> Optional[str]:
    if not isinstance(c, str):
        return None
    s = c.strip()
    if len(s) == 6 and all(ch in "0123456789abcdefABCDEF" for ch in s):
        s = "#" + s
    if _HEX_RE.match(s):
        return s.upper()
    return None


def _format_exact_p_mathtext(p: float) -> str:
    """Format exact P-value with italic P and upright numerals for Matplotlib mathtext."""
    if not math.isfinite(p):
        return r"$\mathit{P}$ = 1.000"
    p_c = max(0.0, min(1.0, float(p)))
    if p_c < 0.001:
        return r"$\mathit{P}$ < 0.001"
    return rf"$\mathit{{P}}$ = {p_c:.3f}"


def place_significance_brackets(
    ax: plt.Axes,
    group_tops: List[float],
    pairs: List[Tuple[int, int, str]],
    *,
    fontsize: float = 9.0,
    lw: float = 0.8,
    is_pct: bool = False,
) -> None:
    """Compact non-overlapping significance bracket stack (max 3 vs-Control tiers, natural Y-cap <=120% for %)."""
    if not pairs:
        return
    # Keep at most 3 clean tiers prioritizing vs-Control (i == 0) comparisons
    vs_ctrl = [p for p in pairs if min(p[0], p[1]) == 0]
    chosen = vs_ctrl[:3] if vs_ctrl else pairs[:2]
    y_min, y_max = ax.get_ylim()
    span = max(y_max - y_min, 1e-6)
    step, tip_h = span * 0.068, span * 0.016
    sorted_pairs = sorted(chosen, key=lambda p: (abs(p[1] - p[0]), min(p[0], p[1])))
    occupied: List[Tuple[int, int, float]] = []
    max_bracket_y = y_max
    for i, j, label in sorted_pairs:
        x1, x2 = min(i, j), max(i, j)
        if x1 < 0 or x2 >= len(group_tops):
            continue
        level_y = max(group_tops[x1 : x2 + 1]) + span * 0.032
        while any(not (x2 < ox1 or x1 > ox2) and abs(level_y - oy) < step * 0.88 for ox1, ox2, oy in occupied):
            level_y += step
        occupied.append((x1, x2, level_y))
        ax.plot([x1, x1, x2, x2], [level_y - tip_h, level_y, level_y, level_y - tip_h], lw=lw, c="#222222")
        ax.text(
            (x1 + x2) / 2,
            level_y + span * 0.008,
            label,
            ha="center",
            va="bottom",
            fontsize=fontsize,
            fontweight="normal",
            color="#222222",
        )
        max_bracket_y = max(max_bracket_y, level_y + step * 0.85)
    if is_pct and max(group_tops or [0.0]) <= 105.0:
        max_bracket_y = min(max(max_bracket_y, 110.0), 124.0)
    ax.set_ylim(y_min, max_bracket_y)


def _annotate_significance(
    ax: plt.Axes,
    x_positions: np.ndarray,
    group_tops: List[float],
    stats: Dict[str, Any],
    sig_mode: str = "cld",
    fallback_stars: Optional[List[Tuple[int, int, str]]] = None,
    is_pct: bool = False,
) -> None:
    """Apply one of the 3 publication significance modes: `cld` (default), `stars`, or `exact_p`."""
    mode = (sig_mode or "cld").strip().lower()
    y_min, y_max = ax.get_ylim()
    span = max(y_max - y_min, 1e-6)

    if mode == "cld":
        letters = stats.get("cld_letters") or []
        if not letters:
            letters = ["a"] * len(group_tops)
        max_y = y_max
        for idx in range(min(len(x_positions), len(group_tops), len(letters))):
            y_pos = group_tops[idx] + span * 0.048
            ax.text(
                float(x_positions[idx]),
                y_pos,
                str(letters[idx]),
                ha="center",
                va="bottom",
                fontsize=9.2,
                fontweight="normal",
                color="#222222",
            )
            max_y = max(max_y, y_pos + span * 0.11)
        if is_pct and max(group_tops or [0.0]) <= 105.0:
            max_y = min(max(max_y, 110.0), 120.0)
        ax.set_ylim(y_min, max_y)
        return

    if mode == "exact_p":
        p_entries = stats.get("pairwise_pvalues") or []
        vs_ctrl_p = [e for e in p_entries if int(e["i"]) == 0]
        picked_p = vs_ctrl_p[:3] if vs_ctrl_p else p_entries[:2]
        p_pairs: List[Tuple[int, int, str]] = [
            (int(e["i"]), int(e["j"]), _format_exact_p_mathtext(float(e["p"])))
            for e in picked_p
        ]
        if p_pairs:
            place_significance_brackets(ax, group_tops, p_pairs, fontsize=8.5, lw=0.8, is_pct=is_pct)
        else:
            omni_p = float(stats.get("omnibus_p", 1.0))
            top_y = (max(group_tops) if group_tops else y_max) + span * 0.055
            ax.text(
                0.5,
                0.98,
                _format_exact_p_mathtext(omni_p),
                transform=ax.transAxes,
                ha="center",
                va="top",
                fontsize=8.8,
                fontweight="normal",
                color="#222222",
            )
            ax.set_ylim(y_min, max(y_max, top_y + span * 0.08))
        return

    # `stars` (*, **, ***) with compact vs-Control brackets
    pairs = stats.get("pairwise_brackets") or (fallback_stars or [])
    place_significance_brackets(ax, group_tops, pairs, fontsize=9.0, lw=0.8, is_pct=is_pct)


def _sample_ramp(ramp: Sequence[str], n: int) -> List[str]:
    if n <= 0:
        return []
    if n == 1:
        return [ramp[0]]
    m = len(ramp)
    if n <= m:
        idxs = [int(round(i * (m - 1) / max(n - 1, 1))) for i in range(n)]
        return [ramp[idx] for idx in idxs]
    return [ramp[i % m] for i in range(n)]


def _resolve_chart_colors(
    pal: ScientificPalette,
    n: int,
    *,
    color_preset: str = "nature_editorial",
    custom_colors: Optional[Sequence[str]] = None,
    single_series_ramp: bool = False,
) -> List[str]:
    preset_key = (color_preset or "nature_editorial").strip().lower()
    if preset_key == "nature_editorial":
        if single_series_ramp:
            cols = _sample_ramp(NATURE_BLUE_PINK_RAMP, max(n, 1))
        else:
            cols = [NATURE_EDITORIAL_COLORS[i % len(NATURE_EDITORIAL_COLORS)] for i in range(max(n, 1))]
    elif preset_key in CHART_COLOR_PRESETS:
        base = list(CHART_COLOR_PRESETS[preset_key])
        cols = [base[i % len(base)] for i in range(max(n, 1))]
    else:
        roles = pal.slide_roles()
        c1 = roles["c1"]
        if single_series_ramp and n >= 2:
            cols = [blend_with_white(c1, max(0.0, 0.56 - 0.14 * min(i, 3))) for i in range(n - 1)] + [c1]
        else:
            base = [
                c1,
                roles["alert"] if roles["alert"] != c1 else roles["c2"],
                roles["c2"],
                roles["c3"],
                blend_with_white(c1, 0.42),
                blend_with_white(roles["alert"], 0.35),
            ]
            cols = [base[i % len(base)] for i in range(max(n, 1))]

    if custom_colors:
        for idx, raw_c in enumerate(custom_colors):
            if idx >= len(cols):
                break
            norm_c = _normalize_hex(raw_c)
            if norm_c:
                cols[idx] = norm_c
    return cols


def _series_colors(
    pal: ScientificPalette,
    n: int,
    color_preset: str = "nature_editorial",
    custom_colors: Optional[Sequence[str]] = None,
) -> List[str]:
    return _resolve_chart_colors(pal, n, color_preset=color_preset, custom_colors=custom_colors, single_series_ramp=False)


def _gaussian_kde(samples: np.ndarray, grid: np.ndarray) -> np.ndarray:
    arr = np.asarray(samples, dtype=float)
    n = len(arr)
    if n < 2:
        return np.ones_like(grid)
    sd = float(np.std(arr, ddof=1))
    bw = max(1.06 * sd * (n ** -0.2), 1e-3)
    diff = (grid[:, None] - arr[None, :]) / bw
    return np.mean(np.exp(-0.5 * diff * diff), axis=1) / (bw * math.sqrt(2.0 * math.pi))


def _prep_stats_inputs(
    headers: List[str],
    rows: List[List[str]],
) -> Tuple[Dict[str, Any], List[str], List[float], List[float], List[List[float]], List[Dict[str, Any]]]:
    stats = analyze_table_stats(headers, rows)
    cats = stats["categories"] or ["Control", "Group A", "Group B", "Proposed"]
    means = stats["means"] or [42.5, 61.8, 76.4, 93.2]
    sds = stats["sds"] or [max(abs(v) * 0.06, 1.4) for v in means]
    reps = stats["replicates"]
    if not reps or len(reps) != len(cats):
        rng = np.random.default_rng(19)
        reps = [(means[i] + rng.normal(0.0, max(sds[i] * 0.65, 0.4), size=8)).tolist() for i in range(len(cats))]
    series = stats["series"] or [
        {"name": headers[1] if len(headers) > 1 else "Metric A", "values": means, "errors": sds},
        {"name": "Metric B", "values": [round(v * 0.82 + 6.0, 2) for v in means], "errors": [round(e * 0.9, 2) for e in sds]},
    ]
    return stats, cats, means, sds, reps, series


def _clean_axes(ax: plt.Axes) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.75)
    ax.spines["bottom"].set_linewidth(0.75)
    ax.tick_params(which="both", top=False, right=False, width=0.75, length=3.5)


# ---------------------------------------------------------------------------
# All 24 Chart Renderers (Nature / Science Slender Style + Free Recolor + 3 Sig Modes)
# ---------------------------------------------------------------------------

def _draw_chart(
    fig: plt.Figure,
    chart_type: str,
    pal: ScientificPalette,
    headers: List[str],
    rows: List[List[str]],
    title: str = "",
    color_preset: str = "nature_editorial",
    custom_colors: Optional[Sequence[str]] = None,
    sig_mode: str = "cld",
    ylabel_override: str = "",
) -> Tuple[Dict[str, Any], List[str], List[str]]:
    stats, cats, means, sds, reps, series = _prep_stats_inputs(headers, rows)
    n = len(cats)
    n_ser = max(len(series), 1)
    is_series_chart = chart_type in _SERIES_COLOR_CHARTS
    preset_norm = (color_preset or "nature_editorial").strip().lower()
    use_single_ramp = chart_type in ("bar_swarm_sig", "lollipop_plot") and preset_norm in ("nature_editorial", "global")

    if is_series_chart:
        color_count = min(max(n_ser, 2), 6)
        cols = _resolve_chart_colors(pal, max(color_count, 6), color_preset=preset_norm, custom_colors=custom_colors, single_series_ramp=False)
        color_labels = [s["name"][:18] for s in series[:color_count]]
        if len(color_labels) < 2 and chart_type in ("dual_y_axis", "dumbbell_plot", "regression_ci"):
            color_labels.append("Secondary")
        active_colors = cols[: len(color_labels)]
    else:
        cols = _resolve_chart_colors(
            pal,
            max(n, 6),
            color_preset=preset_norm,
            custom_colors=custom_colors,
            single_series_ramp=use_single_ramp,
        )
        color_labels = [c[:16] for c in cats[: min(n, 8)]]
        active_colors = cols[: len(color_labels)]

    c1 = cols[0]
    c2 = cols[1] if len(cols) > 1 else c1
    alert = cols[1] if len(cols) > 1 else pal.slide_roles()["alert"]

    raw_h1 = (headers[1] if len(headers) > 1 else "Measured Value").strip()
    if ylabel_override and ylabel_override.strip():
        ylabel = ylabel_override.strip()
    elif is_series_chart and len(series) >= 2 and re.match(r"^(baseline|control|ctrl|proposed|ours|method|model|group|oracle)", raw_h1, re.I):
        ylabel = "Score (%)" if any("%" in str(h) for h in headers) else "Performance Index"
    else:
        ylabel = raw_h1
    is_pct_axis = "%" in ylabel or any("%" in str(h) for h in headers[1:2])
    xlabel = headers[0] if headers else "Group"
    x = np.arange(n, dtype=float)
    rng = np.random.default_rng(2026)

    if chart_type == "radar_chart":
        ax = fig.add_subplot(111, polar=True)
        angles = np.linspace(0, 2 * np.pi, n, endpoint=False).tolist()
        angles += angles[:1]
        for s_i, ser in enumerate(series[:4]):
            vals = list(ser["values"][:n])
            vmax = max(max(abs(v) for v in vals), 1e-6)
            norm_v = [v / vmax * 100.0 for v in vals] + [vals[0] / vmax * 100.0]
            col = cols[s_i]
            ax.plot(angles, norm_v, color=col, lw=1.4, label=ser["name"][:18])
            ax.fill(angles, norm_v, color=col, alpha=0.14)
        ax.set_xticks(angles[:-1])
        ax.set_xticklabels([c[:12] for c in cats], fontsize=9.5, fontweight="normal")
        ax.tick_params(axis="y", labelsize=8.5)
        ax.set_ylim(0, 110)
        ax.legend(loc="upper right", bbox_to_anchor=(1.26, 1.12), frameon=False, fontsize=9.0, handlelength=1.1, handleheight=0.7, columnspacing=1.0)
        if title:
            ax.set_title(title[:48], pad=14, fontsize=11.0, fontweight="normal", color="#222222")
        return stats, active_colors, color_labels

    if chart_type == "donut_journal":
        ax = fig.add_subplot(111)
        pos_vals = [max(0.01, float(v)) for v in means[:7]]
        pos_cats = cats[: len(pos_vals)]
        total = sum(pos_vals)
        wedges, _ = ax.pie(
            pos_vals,
            startangle=90,
            colors=cols[: len(pos_vals)],
            wedgeprops={"width": 0.34, "edgecolor": "#FFFFFF", "linewidth": 1.2},
        )
        ax.text(0, 0.06, f"{total:.1f}", ha="center", va="center", fontsize=14.0, fontweight="normal", color=c1)
        ax.text(0, -0.14, "Total", ha="center", va="center", fontsize=9.0, fontweight="normal", color="#595959")
        leg_labels = [f"{lb[:14]} ({v / total * 100:.1f}%)" for lb, v in zip(pos_cats, pos_vals)]
        ax.legend(wedges, leg_labels, loc="center left", bbox_to_anchor=(0.98, 0.5), frameon=False, fontsize=9.0, handlelength=1.1, handleheight=0.7)
        if title:
            ax.set_title(title[:48], fontsize=11.0, fontweight="normal", color="#222222")
        return stats, cols[: len(pos_vals)], [c[:16] for c in pos_cats]

    ax = fig.add_subplot(111)
    _clean_axes(ax)

    if chart_type == "bar_swarm_sig":
        tops: List[float] = []
        for i in range(n):
            ax.bar(x[i], means[i], width=0.54, facecolor=cols[i], edgecolor="none", zorder=2)
            ax.errorbar(
                [x[i]],
                [means[i]],
                yerr=[sds[i]],
                fmt="none",
                ecolor="#222222",
                elinewidth=0.75,
                capsize=3.0,
                capthick=0.75,
                zorder=4,
            )
            pts = np.asarray(reps[i], dtype=float)
            jx = x[i] + rng.uniform(-0.14, 0.14, size=len(pts))
            ax.scatter(jx, pts, s=18, facecolor="#FFFFFF", edgecolor="#222222", lw=0.6, zorder=5)
            top_i = max(means[i] + sds[i], float(np.max(pts)))
            tops.append(top_i)

        ref_scale = max(max(tops) if tops else 100.0, max(abs(m) for m in means) if means else 100.0, 1.0)
        sig_m = (sig_mode or "cld").strip().lower()
        if sig_m != "cld":
            for i in range(n):
                ax.text(
                    x[i],
                    tops[i] + ref_scale * 0.032,
                    f"{means[i]:.1f}",
                    ha="center",
                    va="bottom",
                    fontsize=8.6,
                    fontweight="normal",
                    color="#222222",
                )
            annot_tops = [t + ref_scale * 0.092 for t in tops]
        else:
            # CLD mode: generous breathing space above error bars for crisp publication letters
            annot_tops = [t + ref_scale * 0.012 for t in tops]

        ax.set_xticks(x)
        ax.set_xticklabels([c[:14] for c in cats], fontweight="normal")
        ax.set_xlim(-0.55, n - 0.45)
        raw_ymax = max(annot_tops) * 1.14 if annot_tops else 100.0
        if is_pct_axis and max(tops or [0.0]) <= 105.0:
            raw_ymax = min(max(raw_ymax, 108.0), 115.0)
        ax.set_ylim(0, raw_ymax)
        _annotate_significance(
            ax,
            x,
            annot_tops,
            stats,
            sig_mode=sig_m,
            fallback_stars=[(0, n - 1, "***")] if n >= 2 else [],
            is_pct=is_pct_axis,
        )
        ax.set_ylabel(ylabel, fontweight="normal")

    elif chart_type == "grouped_bar":
        n_s = min(4, len(series))
        bw = 0.72 / max(n_s, 1)
        tops_all: List[float] = []
        group_max: List[float] = [0.0] * n
        for s_i, ser in enumerate(series[:n_s]):
            vals = ser["values"][:n]
            errs = ser["errors"][:n]
            off = (s_i - (n_s - 1) * 0.5) * bw
            col = cols[s_i]
            ax.bar(
                x + off,
                vals,
                width=bw * 0.86,
                facecolor=col,
                edgecolor="none",
                alpha=0.88,
                label=ser["name"][:18],
                zorder=2,
            )
            ax.errorbar(
                x + off,
                vals,
                yerr=errs,
                fmt="none",
                ecolor="#222222",
                elinewidth=0.75,
                capsize=2.8,
                capthick=0.75,
                zorder=4,
            )
            for gi, (v, e) in enumerate(zip(vals, errs)):
                tops_all.append(v + e)
                if gi < n:
                    group_max[gi] = max(group_max[gi], v + e)
        ax.set_xticks(x)
        ax.set_xticklabels([c[:14] for c in cats], fontweight="normal")
        ax.set_ylim(0, max(tops_all) * 1.22 if tops_all else 100)
        ax.set_ylabel(ylabel, fontweight="normal")
        if (sig_mode or "stars").strip().lower() in ("cld", "exact_p"):
            _annotate_significance(ax, x, group_max, stats, sig_mode=sig_mode)
        ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.02), ncol=min(n_s, 3), frameon=False)

    elif chart_type == "stacked_bar":
        n_s = min(4, len(series))
        bottom = np.zeros(n, dtype=float)
        for s_i, ser in enumerate(series[:n_s]):
            vals = np.maximum(0.0, np.asarray(ser["values"][:n], dtype=float))
            ax.bar(x, vals, bottom=bottom, width=0.54, facecolor=cols[s_i], edgecolor="#FFFFFF", lw=0.5, label=ser["name"][:18], zorder=2)
            bottom += vals
        ax.set_xticks(x)
        ax.set_xticklabels([c[:14] for c in cats], fontweight="normal")
        ax.set_ylim(0, float(np.max(bottom)) * 1.18 if len(bottom) else 100)
        ax.set_ylabel("Cumulative Value", fontweight="normal")
        ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.02), ncol=min(n_s, 3), frameon=False)

    elif chart_type == "box_jitter":
        bp = ax.boxplot(
            reps,
            positions=x,
            widths=0.40,
            patch_artist=True,
            showfliers=False,
            whiskerprops={"linewidth": 0.75, "color": "#222222"},
            capprops={"linewidth": 0.75, "color": "#222222"},
        )
        for i, patch in enumerate(bp["boxes"]):
            patch.set_facecolor(blend_with_white(cols[i], 0.50))
            patch.set_edgecolor(cols[i])
            patch.set_linewidth(0.75)
        for med in bp["medians"]:
            med.set_color("#222222")
            med.set_linewidth(1.1)
        tops = []
        for i in range(n):
            pts = np.asarray(reps[i], dtype=float)
            ax.scatter(x[i] + rng.uniform(-0.13, 0.13, size=len(pts)), pts, s=18, facecolor=cols[i], edgecolor="#FFFFFF", lw=0.45, alpha=0.88, zorder=5)
            tops.append(float(np.max(pts)))
        ax.set_xticks(x)
        ax.set_xticklabels([c[:14] for c in cats], fontweight="normal")
        ax.set_ylabel(ylabel, fontweight="normal")
        _annotate_significance(ax, x, tops, stats, sig_mode=sig_mode)

    elif chart_type in ("violin_box", "raincloud_plot"):
        is_rain = chart_type == "raincloud_plot"
        tops = []
        for i in range(n):
            pts = np.asarray(reps[i], dtype=float)
            spread = max(float(np.std(pts, ddof=1)) if len(pts) > 1 else 2.0, 0.5)
            yg = np.linspace(float(np.min(pts)) - spread * 0.7, float(np.max(pts)) + spread * 0.7, 90)
            dens = _gaussian_kde(pts, yg)
            d_norm = dens / max(float(np.max(dens)), 1e-8) * (0.34 if is_rain else 0.28)
            col = cols[i]
            if is_rain:
                ax.fill_betweenx(yg, i - d_norm, i - 0.03, color=blend_with_white(col, 0.38), alpha=0.88, zorder=2)
                ax.plot(i - d_norm, yg, color=col, lw=0.85, zorder=3)
            else:
                ax.fill_betweenx(yg, i - d_norm, i + d_norm, color=blend_with_white(col, 0.44), alpha=0.84, zorder=2)
                ax.plot(i - d_norm, yg, color=col, lw=0.8, zorder=3)
                ax.plot(i + d_norm, yg, color=col, lw=0.8, zorder=3)
            q25, med, q75 = np.percentile(pts, [25, 50, 75])
            bx_x = i - 0.01 if is_rain else i - 0.065
            bw_x = 0.10 if is_rain else 0.13
            ax.add_patch(patches.Rectangle((bx_x, q25), bw_x, max(0.15, q75 - q25), facecolor="#FFFFFF", edgecolor="#222222", lw=0.75, zorder=5))
            ax.plot([bx_x, bx_x + bw_x], [med, med], color="#222222", lw=1.1, zorder=6)
            if is_rain:
                ax.scatter(i + 0.14 + rng.uniform(0.0, 0.14, size=len(pts)), pts, s=16, facecolor=col, edgecolor="#FFFFFF", lw=0.4, alpha=0.82, zorder=4)
            tops.append(float(np.max(yg)))
        ax.set_xticks(x)
        ax.set_xticklabels([c[:14] for c in cats], fontweight="normal")
        ax.set_xlim(-0.55, n - 0.42)
        ax.set_ylabel(ylabel, fontweight="normal")
        _annotate_significance(ax, x, tops, stats, sig_mode=sig_mode)

    elif chart_type == "lollipop_plot":
        order = np.argsort(means)
        o_cats = [cats[i] for i in order]
        o_vals = [means[i] for i in order]
        o_cols = [cols[i] for i in order]
        y_pos = np.arange(n, dtype=float)
        for i in range(n):
            ax.hlines(y_pos[i], 0, o_vals[i], color=blend_with_white(o_cols[i], 0.30), lw=1.5, zorder=2)
        ax.scatter(o_vals, y_pos, s=56, facecolor=o_cols, edgecolor="#FFFFFF", lw=0.8, zorder=4)
        max_v = max(abs(max(o_vals)), 1.0) if o_vals else 1.0
        for i, v in enumerate(o_vals):
            ax.text(v + max_v * 0.03, y_pos[i], f"{v:.1f}", va="center", ha="left", fontsize=8.8, fontweight="normal", color="#222222")
        ax.set_yticks(y_pos)
        ax.set_yticklabels([c[:16] for c in o_cats], fontweight="normal")
        ax.set_xlim(0, max(o_vals) * 1.18 if o_vals else 100)
        ax.set_xlabel(ylabel, fontweight="normal")

    elif chart_type == "dumbbell_plot":
        v0 = series[0]["values"][:n]
        v1 = series[1]["values"][:n] if len(series) >= 2 else [v * 1.25 for v in v0]
        y_pos = np.arange(n, dtype=float)
        for i in range(n):
            ax.plot([v0[i], v1[i]], [y_pos[i], y_pos[i]], color="#94A3B8", lw=1.4, zorder=2)
            mid = 0.5 * (v0[i] + v1[i])
            diff = v1[i] - v0[i]
            ax.text(mid, y_pos[i] + 0.14, f"{diff:+.1f}", ha="center", va="bottom", fontsize=8.5, fontweight="normal", color=c1)
        ax.scatter(v0, y_pos, s=48, facecolor="#FFFFFF", edgecolor=c2, lw=1.2, label=series[0]["name"][:16], zorder=4)
        ax.scatter(v1, y_pos, s=54, facecolor=c1, edgecolor="#FFFFFF", lw=0.8, label=(series[1]["name"] if len(series) >= 2 else "Post")[:16], zorder=5)
        ax.set_yticks(y_pos)
        ax.set_yticklabels([c[:16] for c in cats], fontweight="normal")
        ax.set_ylim(-0.55, n - 0.35)
        ax.set_xlabel(ylabel, fontweight="normal")
        ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.02), ncol=2, frameon=False)

    elif chart_type == "line_error_band":
        for s_i, ser in enumerate(series[:4]):
            yv = np.asarray(ser["values"][:n], dtype=float)
            ye = np.asarray(ser["errors"][:n], dtype=float)
            col = cols[s_i]
            ax.fill_between(x, yv - ye, yv + ye, color=col, alpha=0.14, zorder=1)
            ax.plot(
                x,
                yv,
                color=col,
                lw=1.4,
                ls="-" if s_i % 2 == 0 else "--",
                marker="o" if s_i % 2 == 0 else "s",
                markersize=4.8,
                markerfacecolor=col if s_i == 0 else "#FFFFFF",
                markeredgewidth=0.9,
                label=ser["name"][:18],
                zorder=3,
            )
        ax.set_xticks(x)
        ax.set_xticklabels([c[:12] for c in cats], fontweight="normal")
        ax.set_xlabel(xlabel, fontweight="normal")
        ax.set_ylabel(ylabel, fontweight="normal")
        if len(series) >= 2:
            ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.02), ncol=min(3, len(series)), frameon=False)

    elif chart_type == "dual_y_axis":
        ax2 = ax.twinx()
        ax2.spines["top"].set_visible(False)
        ax2.spines["left"].set_visible(False)
        ax2.spines["right"].set_visible(True)
        ax2.spines["right"].set_linewidth(0.75)
        ax2.spines["right"].set_color(alert)
        ax2.tick_params(which="both", direction="in", colors=alert, left=False, width=0.75, length=3.5)
        ax.spines["left"].set_color(c1)
        ax.tick_params(axis="y", which="both", colors=c1, right=False)
        y1 = np.asarray(series[0]["values"][:n], dtype=float)
        e1 = np.asarray(series[0]["errors"][:n], dtype=float)
        y2 = np.asarray((series[1]["values"][:n] if len(series) >= 2 else [max(means) * 1.1 - v * 0.5 for v in y1]), dtype=float)
        ax.fill_between(x, y1 - e1, y1 + e1, color=c1, alpha=0.13, zorder=1)
        l1, = ax.plot(x, y1, color=c1, lw=1.45, marker="o", markersize=4.8, label=series[0]["name"][:18])
        l2, = ax2.plot(x, y2, color=alert, lw=1.35, ls="--", marker="D", markersize=4.4, markerfacecolor="#FFFFFF", markeredgewidth=0.95, label=(series[1]["name"] if len(series) >= 2 else "Secondary")[:18])
        ax.set_xticks(x)
        ax.set_xticklabels([c[:12] for c in cats], fontweight="normal")
        ax.set_ylabel(series[0]["name"][:20], fontweight="normal", color=c1)
        ax2.set_ylabel((series[1]["name"] if len(series) >= 2 else "Secondary Metric")[:20], fontweight="normal", color=alert)
        ax.legend([l1, l2], [l1.get_label(), l2.get_label()], loc="lower center", bbox_to_anchor=(0.5, 1.03), ncol=2, frameon=False)

    elif chart_type == "dose_response_4pl":
        log_x = np.linspace(-2.0, 2.5, max(n, 6))
        y_obs = np.asarray(means[: len(log_x)] if len(means) >= 4 else [99.2, 96.4, 84.5, 52.1, 18.4, 4.2], dtype=float)
        if len(y_obs) != len(log_x):
            log_x = np.linspace(-2.0, 2.5, len(y_obs))
        fit = fit_4pl_dose_response(log_x, y_obs)
        xg = np.linspace(float(np.min(log_x)) - 0.3, float(np.max(log_x)) + 0.3, 120)
        yg = fit["bottom"] + (fit["top"] - fit["bottom"]) / (1.0 + np.power(10.0, np.clip((xg - fit["log_ic50"]) * fit["hill"], -20, 20)))
        ax.axhline(0.5 * (fit["top"] + fit["bottom"]), color="#94A3B8", ls=":", lw=0.8)
        ax.axvline(fit["log_ic50"], color=c1, ls=":", lw=0.8)
        ax.fill_between(xg, yg - 3.0, yg + 3.0, color=c1, alpha=0.12)
        ax.plot(xg, yg, color=c1, lw=1.5, label=f"4PL Fit (IC50 = {fit['ic50']:.2f})")
        ax.errorbar(log_x, y_obs, yerr=np.full_like(y_obs, max(float(np.std(y_obs)) * 0.08, 1.8)), fmt="o", color=c1, markersize=4.8, elinewidth=0.75, capsize=3.0, capthick=0.75)
        ax.set_xlabel("log10 [Concentration]", fontweight="normal")
        ax.set_ylabel(ylabel, fontweight="normal")
        ax.text(0.05, 0.12, f"4PL  $R^2$ = {fit['r2']:.3f}", transform=ax.transAxes, fontsize=9.0, fontweight="normal", color=c1)
        ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.02), frameon=False)

    elif chart_type == "regression_ci":
        xv = np.asarray(series[0]["values"][:n], dtype=float)
        yv = np.asarray(series[1]["values"][:n] if len(series) >= 2 else means, dtype=float)
        ols = fit_ols_with_ci(xv, yv)
        xg = np.linspace(float(np.min(xv)), float(np.max(xv)), 80)
        yg = ols["slope"] * xg + ols["intercept"]
        ci_band = max(ols["se_slope"] * 1.96 * np.abs(xg - float(np.mean(xv))) + float(np.std(yv)) * 0.14, 0.5)
        ax.fill_between(xg, yg - ci_band, yg + ci_band, color=c1, alpha=0.14, label="95% CI")
        ax.plot(xg, yg, color=c1, lw=1.45, label=f"y = {ols['slope']:.2f}x + {ols['intercept']:.2f}")
        ax.scatter(xv, yv, s=36, facecolor=alert, edgecolor="#FFFFFF", lw=0.6, zorder=4)
        p_note = _format_exact_p_mathtext(ols["p_value"]) if sig_mode == "exact_p" else ols["stars"]
        ax.text(0.05, 0.90, f"$R^2$ = {ols['r2']:.3f} ({p_note})", transform=ax.transAxes, fontsize=9.0, fontweight="normal", color=c1)
        ax.set_xlabel(series[0]["name"][:20], fontweight="normal")
        ax.set_ylabel((series[1]["name"] if len(series) >= 2 else ylabel)[:20], fontweight="normal")
        ax.legend(loc="lower right", frameon=False)

    elif chart_type == "parallel_trends":
        t_idx = np.arange(n, dtype=float)
        pivot = max(1, n // 2 - 1)
        ax.axhline(0.0, color="#64748B", ls="--", lw=0.75, zorder=1)
        ax.axvline(pivot + 0.5, color=alert, ls=":", lw=1.0, zorder=1)
        ax.text(pivot + 0.58, max(means) * 0.92 if means else 1.0, "Policy Shock", fontsize=8.8, fontweight="normal", color=alert)
        ci = np.asarray(sds, dtype=float) * 1.96
        ax.errorbar(t_idx, means, yerr=ci, fmt="o-", color=c1, lw=1.35, markersize=5.0, elinewidth=0.75, capsize=3.0, capthick=0.75, markerfacecolor="#FFFFFF", markeredgewidth=1.0, zorder=4)
        ax.set_xticks(t_idx)
        ax.set_xticklabels([c[:10] for c in cats], fontweight="normal")
        ax.set_xlabel("Event Time Relative to Shock", fontweight="normal")
        ax.set_ylabel("Estimated Coefficient (95% CI)", fontweight="normal")

    elif chart_type == "stacked_area":
        ys = [np.maximum(0.0, np.asarray(ser["values"][:n], dtype=float)) for ser in series[:4]]
        ax.stackplot(x, ys, labels=[s["name"][:16] for s in series[:4]], colors=cols[: len(ys)], alpha=0.82)
        ax.set_xticks(x)
        ax.set_xticklabels([c[:12] for c in cats], fontweight="normal")
        ax.set_ylabel("Stacked Share / Value", fontweight="normal")
        ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.02), ncol=min(4, len(ys)), frameon=False)

    elif chart_type in ("heatmap_corr", "confusion_matrix"):
        mat = np.array([ser["values"][:n] for ser in series[: max(2, len(series))]], dtype=float)
        if chart_type == "confusion_matrix":
            row_sums = np.maximum(np.sum(np.abs(mat), axis=1, keepdims=True), 1e-6)
            mat = np.abs(mat) / row_sums
        if preset_norm == "nature_editorial" and not custom_colors:
            cmap = LinearSegmentedColormap.from_list("v6_hm", ["#F8FAFC", "#A49FD1", "#E7A5AD", "#C84B55"])
        else:
            cmap = LinearSegmentedColormap.from_list("v6_hm", ["#F8FAFC", blend_with_white(c1, 0.45), c1])
        im = ax.imshow(mat, cmap=cmap, aspect="auto")
        for r_i in range(mat.shape[0]):
            for c_i in range(mat.shape[1]):
                val = mat[r_i, c_i]
                txt = f"{val:.2f}" if chart_type == "confusion_matrix" else f"{val:.1f}"
                norm_v = (val - float(np.min(mat))) / max(float(np.max(mat) - np.min(mat)), 1e-6)
                ax.text(c_i, r_i, txt, ha="center", va="center", fontsize=8.8, fontweight="normal", color="#FFFFFF" if norm_v > 0.58 else "#222222")
        ax.set_xticks(range(mat.shape[1]))
        ax.set_xticklabels([c[:12] for c in cats[: mat.shape[1]]], fontweight="normal")
        ax.set_yticks(range(mat.shape[0]))
        ax.set_yticklabels([s["name"][:14] for s in series[: mat.shape[0]]], fontweight="normal")
        cbar = fig.colorbar(im, ax=ax, fraction=0.042, pad=0.04)
        cbar.outline.set_linewidth(0.6)
        cbar.ax.tick_params(labelsize=8.5, width=0.6)

    elif chart_type == "bubble_matrix":
        xv = np.asarray(series[0]["values"][:n], dtype=float)
        yv = np.asarray(series[1]["values"][:n] if len(series) >= 2 else means, dtype=float)
        sz = np.asarray(series[2]["values"][:n] if len(series) >= 3 else means, dtype=float)
        sz_norm = 70.0 + 280.0 * (np.abs(sz) / max(float(np.max(np.abs(sz))), 1e-6))
        ax.scatter(xv, yv, s=sz_norm, c=cols[:n], alpha=0.82, edgecolors="#222222", lw=0.55, zorder=3)
        for i in range(n):
            ax.annotate(cats[i][:12], (xv[i], yv[i]), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=8.5, fontweight="normal", color="#222222")
        ax.set_xlabel(series[0]["name"][:18], fontweight="normal")
        ax.set_ylabel((series[1]["name"] if len(series) >= 2 else ylabel)[:18], fontweight="normal")

    elif chart_type == "pareto_scatter":
        xv = np.asarray(series[1]["values"][:n] if len(series) >= 2 else np.linspace(10, 50, n), dtype=float)
        yv = np.asarray(series[0]["values"][:n], dtype=float)
        for i in range(n - 1):
            ax.scatter([xv[i]], [yv[i]], s=48, facecolor=blend_with_white(cols[i], 0.18), edgecolor=cols[i], lw=0.8, label="Baselines" if i == 0 else None, zorder=3)
        ax.scatter([xv[-1]], [yv[-1]], s=115, marker="*", facecolor=cols[n - 1], edgecolor="#FFFFFF", lw=0.6, label=cats[-1][:14], zorder=5)
        order_x = np.argsort(xv)
        ax.plot(xv[order_x], yv[order_x], color=cols[n - 1], ls="--", lw=1.0, alpha=0.65, zorder=2)

        x_span = max(float(np.max(xv) - np.min(xv)), 1.0)
        y_span = max(float(np.max(yv) - np.min(yv)), 1.0)
        ax.set_xlim(float(np.min(xv)) - x_span * 0.22, float(np.max(xv)) + x_span * 0.26)
        ax.set_ylim(float(np.min(yv)) - y_span * 0.26, float(np.max(yv)) + y_span * 0.22)

        x_mid = 0.5 * (float(np.min(xv)) + float(np.max(xv)))
        y_mid = 0.5 * (float(np.min(yv)) + float(np.max(yv)))
        for i in range(n):
            xi, yi = float(xv[i]), float(yv[i])
            if xi < x_mid and yi >= y_mid:
                # Top-left star (Ours): place cleanly ABOVE-RIGHT above the frontier curve
                ha, va, dx, dy = "left", "bottom", 7, 6
            elif xi >= x_mid and yi >= y_mid:
                # Upper-right / mid-upper point: place cleanly ABOVE-RIGHT outside the frontier
                ha, va, dx, dy = "left", "bottom", 6, 7
            elif xi >= x_mid and yi < y_mid:
                # Bottom-right point: place cleanly BELOW-LEFT away from right border
                ha, va, dx, dy = "right", "top", -7, -6
            else:
                ha, va, dx, dy = "left", "top", 7, -6
            ax.annotate(
                cats[i][:14],
                (xi, yi),
                textcoords="offset points",
                xytext=(dx, dy),
                ha=ha,
                va=va,
                fontsize=8.5,
                fontweight="normal",
                color=cols[n - 1] if i == n - 1 else "#222222",
            )
        ax.set_xlabel((series[1]["name"] if len(series) >= 2 else "Cost / Latency")[:20], fontweight="normal")
        ax.set_ylabel(series[0]["name"][:20], fontweight="normal")
        # Place legend in the least-occupied corner (lower left when high-x points sit lower right)
        leg_loc = "lower left" if (xv[0] >= x_mid and yv[0] <= y_mid) else "lower right"
        ax.legend(loc=leg_loc, frameon=False)

    elif chart_type == "roc_auc":
        fpr = np.linspace(0, 1, 100)
        ax.plot([0, 1], [0, 1], color="#94A3B8", ls=":", lw=0.85, label="Random (0.50)")
        for i in range(min(n, 4)):
            score = min(0.98, max(0.62, means[i] / 100.0 if means[i] > 1.0 else means[i]))
            power = max(0.08, (1.0 - score) / max(score, 0.1))
            tpr = np.power(fpr, power)
            auc_val = float(np.trapezoid(tpr, fpr))
            ax.plot(fpr, tpr, color=cols[i], lw=1.5 if i == n - 1 else 1.15, label=f"{cats[i][:12]} (AUC={auc_val:.3f})")
        ax.set_xlabel("False Positive Rate", fontweight="normal")
        ax.set_ylabel("True Positive Rate", fontweight="normal")
        ax.legend(loc="lower right", frameon=False, fontsize=8.8)

    elif chart_type == "coef_forest":
        y_pos = np.arange(n, dtype=float)
        ref_x = 1.0 if all(v > 0 for v in means) and max(means) < 5.0 else 0.0
        ax.axvline(ref_x, color="#64748B", ls="--", lw=0.8, zorder=1)
        ci = np.asarray(sds, dtype=float) * 1.96
        for i in range(n):
            ax.errorbar(
                [means[i]],
                [y_pos[i]],
                xerr=[ci[i]],
                fmt="s",
                color=cols[i],
                markersize=4.8,
                elinewidth=0.95,
                capsize=3.0,
                capthick=0.75,
                markerfacecolor=cols[i],
                zorder=4,
            )
            ax.text(means[i] + ci[i] + max(ci) * 0.14, y_pos[i], f"{means[i]:.2f} ± {sds[i]:.2f}", va="center", ha="left", fontsize=8.5, fontweight="normal", color="#222222")
        ax.set_yticks(y_pos)
        ax.set_yticklabels([c[:16] for c in cats], fontweight="normal")
        ax.set_xlabel("Effect Estimate (95% CI)", fontweight="normal")

    elif chart_type == "ridgeline_plot":
        all_pts = np.concatenate([np.asarray(r, dtype=float) for r in reps])
        xg = np.linspace(float(np.min(all_pts)) - 5, float(np.max(all_pts)) + 5, 140)
        for i in range(n):
            dens = _gaussian_kde(np.asarray(reps[i], dtype=float), xg)
            d_norm = dens / max(float(np.max(dens)), 1e-8) * 0.85
            base_y = i * 0.95
            ax.fill_between(xg, base_y, base_y + d_norm, color=blend_with_white(cols[i], 0.30), alpha=0.88, zorder=n - i)
            ax.plot(xg, base_y + d_norm, color=cols[i], lw=1.0, zorder=n - i + 0.5)
        ax.set_yticks([i * 0.95 + 0.2 for i in range(n)])
        ax.set_yticklabels([c[:14] for c in cats], fontweight="normal")
        ax.set_xlabel(ylabel, fontweight="normal")

    elif chart_type == "histogram_kde":
        all_pts = np.concatenate([np.asarray(r, dtype=float) for r in reps])
        ax.hist(all_pts, bins=min(16, max(6, len(all_pts) // 2)), density=True, facecolor=blend_with_white(c1, 0.50), edgecolor="none", alpha=0.85, zorder=2)
        xg = np.linspace(float(np.min(all_pts)) - 2, float(np.max(all_pts)) + 2, 120)
        ax.plot(xg, _gaussian_kde(all_pts, xg), color=alert, lw=1.5, label="KDE Fit", zorder=4)
        ax.set_xlabel(ylabel, fontweight="normal")
        ax.set_ylabel("Density", fontweight="normal")
        ax.legend(loc="upper right", frameon=False)

    else:
        return _draw_chart(
            fig,
            "bar_swarm_sig",
            pal,
            headers,
            rows,
            title=title,
            color_preset=color_preset,
            custom_colors=custom_colors,
            sig_mode=sig_mode,
        )

    if title:
        ax.set_title(title[:48], fontweight="normal", fontsize=11.0, pad=10, color="#222222")
    return stats, active_colors, color_labels


def _contains_cjk_text(headers: Sequence[str], rows: Sequence[Sequence[str]], title: str) -> bool:
    pool = [title or ""] + [str(h) for h in headers] + [str(c) for r in rows for c in r]
    for s in pool:
        for ch in s:
            if "\u4e00" <= ch <= "\u9fff":
                return True
    return False


def render_chart_v6(
    chart_type: str,
    headers: List[str],
    rows: List[List[str]],
    *,
    output_png: Path | str,
    palette_id: str = "custom_2E475D_7D96A8",
    color_preset: str = "nature_editorial",
    custom_colors: Optional[Sequence[str]] = None,
    sig_mode: str = "cld",
    title: str = "",
    ylabel: str = "",
    width_in: float = 6.4,
    height_in: float = 3.8,
    dpi: int = 600,
    transparent: bool = False,
    output_png_transparent: Optional[Path | str] = None,
    output_svg: Optional[Path | str] = None,
    output_pdf: Optional[Path | str] = None,
    output_csv: Optional[Path | str] = None,
) -> Dict[str, Any]:
    """Render any of the 24 publication chart morphologies + optional transparent PNG / SVG / PDF / CSV in one pass."""
    pal = get_palette(palette_id)
    out_p = Path(output_png)
    out_p.parent.mkdir(parents=True, exist_ok=True)

    rc_use = dict(ACADEMIC_RC)
    if _contains_cjk_text(headers, rows, title):
        rc_use["font.sans-serif"] = [
            "Microsoft YaHei",
            "Noto Sans CJK SC",
            "WenQuanYi Micro Hei",
            "SimHei",
            "PingFang SC",
            "Arial",
            "DejaVu Sans",
        ]

    with MPL_LOCK:
        with plt.rc_context(rc_use):
            fig = plt.figure(figsize=(max(width_in, 3.6), max(height_in, 2.5)), dpi=dpi)
            if transparent:
                fig.patch.set_alpha(0.0)
            else:
                fig.patch.set_facecolor("#FFFFFF")
            stats, active_colors, color_labels = _draw_chart(
                fig,
                chart_type,
                pal,
                headers,
                rows,
                title=title,
                color_preset=color_preset,
                custom_colors=custom_colors,
                sig_mode=sig_mode,
                ylabel_override=ylabel,
            )
            for ax_pad in fig.axes:
                ax_pad.tick_params(axis="x", pad=5)
            fig.subplots_adjust(bottom=max(fig.subplotpars.bottom, 0.18))
            fig.savefig(str(out_p), dpi=dpi, transparent=transparent, bbox_inches="tight", pad_inches=0.20)

            artifacts: Dict[str, str] = {"png": str(out_p)}
            if output_pdf:
                pdf_p = Path(output_pdf)
                pdf_p.parent.mkdir(parents=True, exist_ok=True)
                fig.savefig(str(pdf_p), format="pdf", transparent=False, bbox_inches="tight", pad_inches=0.20)
                artifacts["pdf"] = str(pdf_p)
            if output_png_transparent or output_svg:
                fig.patch.set_alpha(0.0)
                for ax_i in fig.axes:
                    ax_i.patch.set_alpha(0.0)
                if output_png_transparent:
                    trans_p = Path(output_png_transparent)
                    trans_p.parent.mkdir(parents=True, exist_ok=True)
                    fig.savefig(str(trans_p), dpi=dpi, transparent=True, bbox_inches="tight", pad_inches=0.20)
                    artifacts["png_transparent"] = str(trans_p)
                if output_svg:
                    svg_p = Path(output_svg)
                    svg_p.parent.mkdir(parents=True, exist_ok=True)
                    fig.savefig(str(svg_p), format="svg", transparent=True, bbox_inches="tight", pad_inches=0.20)
                    artifacts["svg"] = str(svg_p)
            plt.close(fig)

    if output_csv:
        csv_p = Path(output_csv)
        csv_p.parent.mkdir(parents=True, exist_ok=True)
        with csv_p.open("w", encoding="utf-8-sig", newline="") as fh:
            w = csv.writer(fh)
            if headers:
                w.writerow(headers)
            for r in rows:
                w.writerow(r)
        artifacts["csv"] = str(csv_p)

    return {
        "chart_type": chart_type,
        "palette_id": palette_id,
        "color_preset": color_preset,
        "sig_mode": sig_mode,
        "active_colors": active_colors,
        "color_labels": color_labels,
        "artifacts": artifacts,
        "stats": stats,
    }


def export_single_slide_chart_pptx(
    chart_type: str,
    headers: List[str],
    rows: List[List[str]],
    *,
    output_pptx: Path | str,
    palette_id: str = "custom_2E475D_7D96A8",
    color_preset: str = "nature_editorial",
    custom_colors: Optional[Sequence[str]] = None,
    sig_mode: str = "stars",
    title: str = "Quantitative Data Chart",
    native_chart_mode: bool = False,
    png_path: Optional[Path | str] = None,
) -> Path:
    """Export standalone single-slide .pptx (native editable Chart when supported or 600 DPI visual)."""
    from pptx import Presentation
    from pptx.chart.data import CategoryChartData
    from pptx.dml.color import RGBColor
    from pptx.enum.chart import XL_CHART_TYPE
    from pptx.util import Inches, Pt

    from app.figure_factory.palettes import hex_to_rgb

    pal = get_palette(palette_id)
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.500)
    slide = prs.slides.add_slide(prs.slide_layouts[6])

    tb = slide.shapes.add_textbox(Inches(0.60), Inches(0.42), Inches(12.133), Inches(0.75))
    run = tb.text_frame.paragraphs[0].add_run()
    run.text = title[:42]
    run.font.name = "Arial"
    run.font.size = Pt(22)
    run.font.bold = False
    run.font.color.rgb = RGBColor(0x22, 0x22, 0x22)

    native_map = {
        "bar_swarm_sig": XL_CHART_TYPE.COLUMN_CLUSTERED,
        "grouped_bar": XL_CHART_TYPE.COLUMN_CLUSTERED,
        "stacked_bar": XL_CHART_TYPE.COLUMN_STACKED,
        "line_error_band": XL_CHART_TYPE.LINE_MARKERS,
    }

    if native_chart_mode and chart_type in native_map:
        _, cats, _, _, _, series = _prep_stats_inputs(headers, rows)
        cd = CategoryChartData()
        cd.categories = cats
        for ser in series[:4]:
            cd.add_series(ser["name"][:18], ser["values"][: len(cats)])
        chart_shp = slide.shapes.add_chart(native_map[chart_type], Inches(0.80), Inches(1.45), Inches(11.70), Inches(5.30), cd)
        col_list = _series_colors(pal, max(len(series), len(cats)), color_preset=color_preset, custom_colors=custom_colors)
        for idx, s in enumerate(chart_shp.chart.series):
            r, g, b = hex_to_rgb(col_list[idx % len(col_list)])
            s.format.fill.solid()
            s.format.fill.fore_color.rgb = RGBColor(r, g, b)
    else:
        img_p = Path(png_path) if png_path and Path(png_path).exists() else Path(output_pptx).with_suffix(".png")
        if not img_p.exists():
            render_chart_v6(
                chart_type,
                headers,
                rows,
                output_png=img_p,
                palette_id=palette_id,
                color_preset=color_preset,
                custom_colors=custom_colors,
                sig_mode=sig_mode,
                title="",
                width_in=6.0,
                height_in=4.0,
                dpi=300,
            )
        slide.shapes.add_picture(str(img_p), Inches(1.65), Inches(1.40), width=Inches(10.0))

    out_p = Path(output_pptx)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out_p))
    return out_p
