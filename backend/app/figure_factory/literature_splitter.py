"""Literature Figure Extractor & Multi-Panel Auto/Manual Splitter (PDF / DOCX / Composite Image)."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
from typing import Any, Dict, List, Optional, Sequence, Tuple
import uuid

import numpy as np
from PIL import Image

from ..disciplines import get_discipline, resolve_discipline
from ..schemas.deck_spec import DisciplineId


_FIG_CAPTION_PAT = re.compile(
    r"(?im)^[\s]*(?:Fig(?:ure|\.)?|Scheme|Chart|Table|图)\s*(\d+[A-Za-z]?)\s*[.:：|\-]?\s*([^\n]{0,180})"
)

_GRID_PRESETS: Dict[str, Tuple[int, int]] = {
    "grid_1x2": (1, 2),
    "grid_2x1": (2, 1),
    "grid_2x2": (2, 2),
    "grid_1x3": (1, 3),
    "grid_3x1": (3, 1),
    "grid_2x3": (2, 3),
    "grid_3x2": (3, 2),
}


@dataclass
class SplitPanel:
    panel_id: str
    label: str
    bbox_px: List[int]
    bbox_norm: List[float]
    width: int
    height: int
    png_path: str
    panel_tag: str = "子图面板"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ExtractedLiteratureFigure:
    figure_id: str
    page_no: int
    caption: str
    orig_path: str
    width: int
    height: int
    is_composite: bool
    split_mode: str = "auto"
    panels: List[SplitPanel] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "figure_id": self.figure_id,
            "page_no": self.page_no,
            "caption": self.caption,
            "orig_path": self.orig_path,
            "width": self.width,
            "height": self.height,
            "is_composite": self.is_composite,
            "split_mode": self.split_mode,
            "panels": [p.to_dict() for p in self.panels],
        }


def _estimate_border_bg(arr: np.ndarray) -> np.ndarray:
    """Estimate background RGB color from image outer borders (handles white & dark backgrounds cleanly)."""
    h, w, _ = arr.shape
    strip = max(2, min(10, min(h, w) // 25))
    samples = np.concatenate(
        [
            arr[:strip, :, :].reshape(-1, 3),
            arr[max(0, h - strip) :, :, :].reshape(-1, 3),
            arr[:, :strip, :].reshape(-1, 3),
            arr[:, max(0, w - strip) :, :].reshape(-1, 3),
        ],
        axis=0,
    )
    med = np.median(samples, axis=0)
    if float(np.min(med)) >= 232.0:
        return np.array([255, 255, 255], dtype=np.int16)
    if float(np.max(med)) <= 24.0:
        return np.array([0, 0, 0], dtype=np.int16)
    return med.astype(np.int16)


def _foreground_mask(arr: np.ndarray, bg_rgb: np.ndarray, sensitivity: float) -> np.ndarray:
    sens = float(np.clip(sensitivity, 0.1, 0.95))
    tol = int(round(38.0 - 24.0 * sens))
    diff = np.max(np.abs(arr.astype(np.int16) - bg_rgb.reshape(1, 1, 3)), axis=2)
    return diff > tol


def _tight_fg_box(fg: np.ndarray, box: Tuple[int, int, int, int], pad: int = 6) -> Tuple[int, int, int, int]:
    x0, y0, x1, y1 = box
    sub = fg[y0:y1, x0:x1]
    ys, xs = np.where(sub)
    if ys.size == 0 or xs.size == 0:
        return box
    h_tot, w_tot = fg.shape
    nx0 = max(0, x0 + int(xs.min()) - pad)
    nx1 = min(w_tot, x0 + int(xs.max()) + 1 + pad)
    ny0 = max(0, y0 + int(ys.min()) - pad)
    ny1 = min(h_tot, y0 + int(ys.max()) + 1 + pad)
    return (nx0, ny0, max(nx0 + 1, nx1), max(ny0 + 1, ny1))


def _crosses_continuous_spine(
    sub_fg: np.ndarray,
    axis: str,
    r0: int,
    r1: int,
) -> bool:
    """Return True if a candidate blank gutter slices right across a solid axis spine or frame border."""
    h, w = sub_fg.shape
    pad = 8
    if axis == "v":
        c0 = max(0, r0 - pad)
        c1 = min(w, r1 + pad)
        if c1 - c0 < 4:
            return False
        strip = sub_fg[:, c0:c1]
        # Dilate vertically by 1px to survive slight anti-aliasing / 1px horizontal jitter
        if h >= 3:
            dil = strip.copy()
            dil[1:, :] |= strip[:-1, :]
            dil[:-1, :] |= strip[1:, :]
        else:
            dil = strip
        return float(dil.mean(axis=1).max()) >= 0.72
    else:
        y0 = max(0, r0 - pad)
        y1 = min(h, r1 + pad)
        if y1 - y0 < 4:
            return False
        strip = sub_fg[y0:y1, :]
        if w >= 3:
            dil = strip.copy()
            dil[:, 1:] |= strip[:, :-1]
            dil[:, :-1] |= strip[:, 1:]
        else:
            dil = strip
        return float(dil.mean(axis=0).max()) >= 0.72


def _has_left_vertical_spine(fg: np.ndarray, box: Tuple[int, int, int, int]) -> bool:
    """Detect whether a candidate panel possesses a left Y-axis spine or left rectangular border."""
    x0, y0, x1, y1 = box
    bw = x1 - x0
    bh = y1 - y0
    if bw < 20 or bh < 30:
        return False
    # Look inside the left 35% of the panel (allows room for Y-axis tick labels / title on the far left)
    search_x1 = min(x1, x0 + max(18, int(round(bw * 0.35))))
    sub = fg[y0:y1, x0:search_x1]
    if sub.size == 0:
        return False
    # Check longest near-continuous vertical ink run in any column (1px horizontal dilation)
    if sub.shape[1] >= 3:
        dil = sub.copy()
        dil[:, 1:] |= sub[:, :-1]
        dil[:, :-1] |= sub[:, 1:]
    else:
        dil = sub
    col_cov = dil.mean(axis=0)
    return float(col_cov.max()) >= 0.36


def _shares_horizontal_spine(
    fg: np.ndarray,
    left_box: Tuple[int, int, int, int],
    right_box: Tuple[int, int, int, int],
) -> bool:
    """Return True if a horizontal axis line or frame bridges the gap between two adjacent boxes."""
    lx0, ly0, lx1, ly1 = left_box
    rx0, ry0, rx1, ry1 = right_box
    y0 = max(ly0, ry0)
    y1 = min(ly1, ry1)
    if y1 - y0 < 16 or rx0 <= lx1:
        return False
    c0 = max(lx0, lx1 - 12)
    c1 = min(rx1, rx0 + 12)
    strip = fg[y0:y1, c0:c1]
    if strip.size == 0:
        return False
    if strip.shape[0] >= 3:
        dil = strip.copy()
        dil[1:, :] |= strip[:-1, :]
        dil[:-1, :] |= strip[1:, :]
    else:
        dil = strip
    return float(dil.mean(axis=1).max()) >= 0.65


def _merge_axis_fragments(
    fg: np.ndarray,
    boxes: List[Tuple[int, int, int, int]],
    full_w: int,
    full_h: int,
) -> List[Tuple[int, int, int, int]]:
    """Merge horizontally split intra-panel fragments (e.g., bar/raincloud plots missing a Y-axis spine)."""
    if len(boxes) <= 1:
        return boxes

    cur = _sort_reading_order(list(boxes), full_h)
    max_gap_px = max(24, int(round(full_w * 0.055)))

    changed = True
    while changed and len(cur) > 1:
        changed = False
        # Group current boxes into approximate horizontal rows to inspect sibling widths
        widths = [b[2] - b[0] for b in cur]
        max_w = max(widths)
        for i in range(len(cur)):
            if changed:
                break
            a = cur[i]
            aw = a[2] - a[0]
            ah = a[3] - a[1]
            for j in range(i + 1, len(cur)):
                b = cur[j]
                if b[0] < a[0]:
                    continue
                gap = b[0] - a[2]
                if gap < -8 or gap > max_gap_px:
                    continue
                ov_y = min(a[3], b[3]) - max(a[1], b[1])
                min_h = max(1, min(ah, b[3] - b[1]))
                if (ov_y / float(min_h)) < 0.72:
                    continue

                bw = b[2] - b[0]
                merged_w = max(a[2], b[2]) - min(a[0], b[0])
                right_has_yaxis = _has_left_vertical_spine(fg, b)
                bridges_xaxis = _shares_horizontal_spine(fg, a, b)
                matches_sibling_panel = (
                    max_w >= int(round(full_w * 0.34))
                    and aw < max_w * 0.66
                    and bw < max_w * 0.72
                    and merged_w <= max_w * 1.18
                )
                top_offset_orphan = (
                    (b[1] - a[1]) >= max(18, int(round(ah * 0.06)))
                    and not right_has_yaxis
                    and merged_w <= full_w * 0.56
                )
                if bridges_xaxis or (not right_has_yaxis and (matches_sibling_panel or top_offset_orphan)):
                    merged = (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))
                    cur = [box for k, box in enumerate(cur) if k not in (i, j)] + [merged]
                    cur = _sort_reading_order(cur, full_h)
                    changed = True
                    break
    return cur


def _find_best_gutter_split(
    sub_fg: np.ndarray,
    full_w: int,
    full_h: int,
    sensitivity: float,
    depth: int = 0,
) -> Optional[Tuple[str, int, int, float]]:
    """Find strongest interior horizontal or vertical blank gutter separating non-trivial sub-panels."""
    h, w = sub_fg.shape
    min_dim_w = max(84, int(round(0.18 * full_w)))
    min_dim_h = max(84, int(round(0.18 * full_h)))
    if w < min_dim_w * 2 and h < min_dim_h * 2:
        return None

    sens = float(np.clip(sensitivity, 0.1, 0.95))
    # Require genuinely clean blank gutters (even stricter after first split so bar-chart gaps don't over-cut)
    base_dens = 0.014 if depth == 0 else 0.008
    dens_thresh = max(0.0025, base_dens * (1.0 - 0.72 * sens))
    min_gap_frac = 0.018 if depth == 0 else 0.028
    min_gap_px = max(12, int(round(min(full_w, full_h) * min_gap_frac)))
    best: Optional[Tuple[str, int, int, float]] = None

    def _scan_axis(dens: np.ndarray, length: int, min_child: int, axis: str) -> Optional[Tuple[str, int, int, float]]:
        if length < min_child * 2 + min_gap_px:
            return None
        blank = dens <= dens_thresh
        runs: List[Tuple[int, int]] = []
        start: Optional[int] = None
        for idx in range(min_child, length - min_child):
            if blank[idx]:
                if start is None:
                    start = idx
            elif start is not None:
                runs.append((start, idx))
                start = None
        if start is not None:
            runs.append((start, length - min_child))

        best_run: Optional[Tuple[str, int, int, float]] = None
        for r0, r1 in runs:
            rlen = r1 - r0
            if rlen < min_gap_px:
                continue
            mid = (r0 + r1) // 2
            if mid < min_child or (length - mid) < min_child:
                continue
            # Never slice across a continuous horizontal/vertical axis spine or panel border
            if _crosses_continuous_spine(sub_fg, axis, r0, r1):
                continue
            # Validate both sides contain meaningful ink
            if axis == "v":
                left_ratio = float(sub_fg[:, :r0].mean())
                right_ratio = float(sub_fg[:, r1:].mean())
            else:
                left_ratio = float(sub_fg[:r0, :].mean())
                right_ratio = float(sub_fg[r1:, :].mean())
            if left_ratio < 0.015 or right_ratio < 0.015:
                continue
            # Strongly reward truly empty gutters (dens == 0) over noisy intra-plot white spaces
            mean_d = float(dens[r0:r1].mean())
            purity_bonus = 1.35 if mean_d <= 0.0005 else (1.0 - mean_d * 20.0)
            score = rlen * max(0.25, purity_bonus)
            if best_run is None or score > best_run[3]:
                best_run = (axis, r0, r1, score)
        return best_run

    cand_v = _scan_axis(sub_fg.mean(axis=0), w, min_dim_w, "v")
    cand_h = _scan_axis(sub_fg.mean(axis=1), h, min_dim_h, "h")

    if cand_v and cand_h:
        best = cand_v if cand_v[3] >= cand_h[3] else cand_h
    else:
        best = cand_v or cand_h
    return best


def _recursive_split(
    fg: np.ndarray,
    box: Tuple[int, int, int, int],
    full_w: int,
    full_h: int,
    sensitivity: float,
    depth: int = 0,
    max_depth: int = 3,
) -> List[Tuple[int, int, int, int]]:
    tight = _tight_fg_box(fg, box, pad=4)
    x0, y0, x1, y1 = tight
    if depth >= max_depth:
        return [tight]
    sub = fg[y0:y1, x0:x1]
    cut = _find_best_gutter_split(sub, full_w, full_h, sensitivity, depth=depth)
    if cut is None:
        return [tight]

    axis, r0, r1, _ = cut
    mid = (r0 + r1) // 2
    if axis == "v":
        left_box = (x0, y0, x0 + max(1, r0), y1)
        right_box = (x0 + min(x1 - x0 - 1, r1), y0, x1, y1)
        if left_box[2] - left_box[0] < 60 or right_box[2] - right_box[0] < 60:
            return [tight]
        return _recursive_split(fg, left_box, full_w, full_h, sensitivity, depth + 1, max_depth) + _recursive_split(
            fg, right_box, full_w, full_h, sensitivity, depth + 1, max_depth
        )
    else:
        top_box = (x0, y0, x1, y0 + max(1, r0))
        bot_box = (x0, y0 + min(y1 - y0 - 1, r1), x1, y1)
        if top_box[3] - top_box[1] < 60 or bot_box[3] - bot_box[1] < 60:
            return [tight]
        return _recursive_split(fg, top_box, full_w, full_h, sensitivity, depth + 1, max_depth) + _recursive_split(
            fg, bot_box, full_w, full_h, sensitivity, depth + 1, max_depth
        )


def _sort_reading_order(boxes: List[Tuple[int, int, int, int]], full_h: int) -> List[Tuple[int, int, int, int]]:
    if len(boxes) <= 1:
        return boxes
    row_tol = max(28, int(round(0.14 * full_h)))
    ordered = sorted(boxes, key=lambda b: ((b[1] + b[3]) * 0.5, b[0]))
    rows: List[List[Tuple[int, int, int, int]]] = []
    for b in ordered:
        yc = (b[1] + b[3]) * 0.5
        if rows:
            prev_yc = sum((rb[1] + rb[3]) * 0.5 for rb in rows[-1]) / len(rows[-1])
            if abs(yc - prev_yc) <= row_tol:
                rows[-1].append(b)
                continue
        rows.append([b])
    out: List[Tuple[int, int, int, int]] = []
    for row in rows:
        out.extend(sorted(row, key=lambda b: b[0]))
    return out


def classify_panel_tag(
    panel_img: Image.Image,
    discipline: str | DisciplineId = "chem_pharma",
    caption: str = "",
) -> str:
    """Assign a discipline-targeted Chinese figure category tag to a cropped panel."""
    prof = get_discipline(discipline)
    cats = list(prof.figure_panel_categories or ["定量图表", "机理/流程", "显微表征", "对比分析"])
    cap_l = (caption or "").lower()

    # Check caption keywords first for semantic precision
    keyword_map = [
        (("volcano", "火山"), ("差异火山图", "定量图表")),
        (("survival", "kaplan", "生存"), ("KM 生存曲线", "疗效对比")),
        (("forest", "亚组", "森林"), ("亚组森林图", "队列基线")),
        (("consort", "随机", "入组"), ("CONSORT 流程", "研究设计")),
        (("xps", "xrd", "spectrum", "光谱"), ("XPS/XRD 谱学", "理化表征")),
        (("tem", "sem", "afm", "microscop", "电镜", "荧光"), ("TEM/SEM 形貌", "显微荧光", "病理/影像")),
        (("roc", "auc", "confusion", "混淆"), ("ROC/混淆矩阵", "实验指标")),
        (("ablation", "消融", "benchmark"), ("消融对比柱状图", "基准评测")),
        (("arch", "pipeline", "framework", "框架", "架构"), ("模型架构图", "理论框架图")),
        (("sem", "mediation", "中介", "结构方程"), ("SEM 路径模型", "理论框架图")),
        (("pathway", "signaling", "通路", "mechanism", "机理"), ("信号通路机理", "反应机理循环")),
        (("3d", "docking", "pose", "构象", "对接"), ("3D 结合构象", "三维晶体界面")),
        (("synthe", "nmr", "hplc", "合成", "路线"), ("2D 分子/合成路线",)),
    ]
    for kws, preferred_tags in keyword_map:
        if any(kw in cap_l for kw in kws):
            for pt in preferred_tags:
                if pt in cats:
                    return pt

    arr = np.asarray(panel_img.convert("RGB"), dtype=np.float32)
    dark_ratio = float((arr.max(axis=2) < 42).mean())
    if dark_ratio > 0.35:
        for preferred in ("显微荧光", "TEM/SEM 形貌", "3D 结合构象", "病理/影像", "架构对比"):
            if preferred in cats:
                return preferred

    mx = arr.max(axis=2)
    mn = arr.min(axis=2)
    sat = (mx - mn) / np.maximum(mx, 1.0)
    vivid_ratio = float((sat > 0.35).mean())
    # Detect perpendicular X & Y coordinate axes so low-saturation violin/raincloud & line plots are labeled "数据统计图"!
    gray = arr.mean(axis=2)
    dark_px = gray < 155.0
    has_horiz_axis = bool(dark_px.shape[0] > 40 and float(dark_px.mean(axis=1).max()) >= 0.36)
    has_vert_axis = bool(dark_px.shape[1] > 40 and float(dark_px.mean(axis=0).max()) >= 0.34)
    has_axes = has_horiz_axis and has_vert_axis

    if vivid_ratio > 0.24:
        for preferred in ("ROC/混淆矩阵", "实验指标", "数据统计图"):
            if preferred in cats:
                return preferred
        return "数据统计图"

    if has_axes or vivid_ratio >= 0.008:
        return "数据统计图"

    return "示意图"


def segment_composite_figure(
    image_path: Path | str,
    output_dir: Path | str,
    mode: str = "auto",
    sensitivity: float = 0.5,
    custom_boxes: Optional[List[List[float]]] = None,
    discipline: str | DisciplineId = "chem_pharma",
    caption: str = "",
    file_prefix: str = "panel",
) -> List[SplitPanel]:
    """Segment a multi-panel literature figure into cropped standalone sub-panel PNGs."""
    src = Path(image_path)
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    with Image.open(src) as im_raw:
        im_rgb = im_raw.convert("RGB")
        im_rgba = im_raw.convert("RGBA")
        full_w, full_h = im_rgb.size

    arr = np.asarray(im_rgb, dtype=np.uint8)
    bg_rgb = _estimate_border_bg(arr)
    fg = _foreground_mask(arr, bg_rgb, sensitivity=sensitivity)
    norm_mode = (mode or "auto").strip().lower()

    candidate_boxes: List[Tuple[int, int, int, int]] = []
    if norm_mode == "manual" and custom_boxes:
        for nb in custom_boxes[:12]:
            if not isinstance(nb, (list, tuple)) or len(nb) != 4:
                continue
            rx0, ry0, rx1, ry1 = [float(v) for v in nb]
            x0 = int(round(max(0.0, min(1.0, min(rx0, rx1))) * full_w))
            y0 = int(round(max(0.0, min(1.0, min(ry0, ry1))) * full_h))
            x1 = int(round(max(0.0, min(1.0, max(rx0, rx1))) * full_w))
            y1 = int(round(max(0.0, min(1.0, max(ry0, ry1))) * full_h))
            if (x1 - x0) >= 24 and (y1 - y0) >= 24:
                candidate_boxes.append((x0, y0, x1, y1))
    elif norm_mode in _GRID_PRESETS:
        rows, cols = _GRID_PRESETS[norm_mode]
        outer = _tight_fg_box(fg, (0, 0, full_w, full_h), pad=4)
        ox0, oy0, ox1, oy1 = outer
        cw = max(1, (ox1 - ox0) / float(cols))
        ch = max(1, (oy1 - oy0) / float(rows))
        for r in range(rows):
            for c in range(cols):
                bx0 = int(round(ox0 + c * cw))
                by0 = int(round(oy0 + r * ch))
                bx1 = int(round(ox0 + (c + 1) * cw))
                by1 = int(round(oy0 + (r + 1) * ch))
                tight_cell = _tight_fg_box(fg, (bx0, by0, max(bx0 + 1, bx1), max(by0 + 1, by1)), pad=6)
                sub_mask = fg[tight_cell[1] : tight_cell[3], tight_cell[0] : tight_cell[2]]
                if sub_mask.size > 0 and float(sub_mask.mean()) >= 0.01:
                    candidate_boxes.append(tight_cell)
    else:
        outer = _tight_fg_box(fg, (0, 0, full_w, full_h), pad=6)
        split_boxes = _recursive_split(fg, outer, full_w, full_h, sensitivity=sensitivity, depth=0, max_depth=3)
        split_boxes = _merge_axis_fragments(fg, split_boxes, full_w, full_h)
        pad = 6
        padded: List[Tuple[int, int, int, int]] = []
        for x0, y0, x1, y1 in split_boxes[:12]:
            if (x1 - x0) < 40 or (y1 - y0) < 40:
                continue
            padded.append((max(0, x0 - pad), max(0, y0 - pad), min(full_w, x1 + pad), min(full_h, y1 + pad)))
        candidate_boxes = _sort_reading_order(padded, full_h)

    if not candidate_boxes:
        outer = _tight_fg_box(fg, (0, 0, full_w, full_h), pad=6)
        candidate_boxes = [outer]

    # Preserve generous safety margin around axis spines/ticks while never invading neighboring panels
    pad_x = 12 if norm_mode != "manual" else 0
    pad_y = 9 if norm_mode != "manual" else 0
    raw_boxes = list(candidate_boxes[:12])
    panels: List[SplitPanel] = []
    for idx, (x0, y0, x1, y1) in enumerate(raw_boxes):
        sx0 = max(0, x0 - pad_x)
        sy0 = max(0, y0 - pad_y)
        sx1 = min(full_w, x1 + pad_x)
        sy1 = min(full_h, y1 + pad_y)
        if norm_mode != "manual":
            for j, (ox0, oy0, ox1, oy1) in enumerate(raw_boxes):
                if j == idx:
                    continue
                # Same horizontal band -> clamp left/right midpoint
                v_overlap = min(y1, oy1) - max(y0, oy0)
                if v_overlap > 0.25 * min(y1 - y0, oy1 - oy0):
                    if ox0 >= x1:
                        sx1 = min(sx1, (x1 + ox0) // 2)
                    elif ox1 <= x0:
                        sx0 = max(sx0, (ox1 + x0 + 1) // 2)
                # Same vertical band -> clamp top/bottom midpoint
                h_overlap = min(x1, ox1) - max(x0, ox0)
                if h_overlap > 0.25 * min(x1 - x0, ox1 - ox0):
                    if oy0 >= y1:
                        sy1 = min(sy1, (y1 + oy0) // 2)
                    elif oy1 <= y0:
                        sy0 = max(sy0, (oy1 + y0 + 1) // 2)
        label = chr(ord("a") + idx)
        crop = im_rgba.crop((sx0, sy0, sx1, sy1))
        out_p = out_dir / f"{file_prefix}_{label}.png"
        crop.save(str(out_p), format="PNG")
        tag = classify_panel_tag(crop, discipline=discipline, caption=caption)
        x0, y0, x1, y1 = sx0, sy0, sx1, sy1
        panels.append(
            SplitPanel(
                panel_id=f"{file_prefix}_{label}",
                label=label,
                bbox_px=[x0, y0, x1, y1],
                bbox_norm=[
                    round(x0 / float(full_w), 4),
                    round(y0 / float(full_h), 4),
                    round(x1 / float(full_w), 4),
                    round(y1 / float(full_h), 4),
                ],
                width=crop.width,
                height=crop.height,
                png_path=str(out_p),
                panel_tag=tag,
            )
        )
    return panels


def _is_meaningful_figure(im: Image.Image) -> bool:
    w, h = im.size
    if min(w, h) < 110 or (w * h) < 20_000:
        return False
    arr = np.asarray(im.convert("RGB").resize((64, 64)), dtype=np.float32)
    if float(arr.std()) < 4.5:
        return False
    return True


def _decode_pdf_image(img_file: Any) -> Optional[Image.Image]:
    try:
        raw_img = getattr(img_file, "image", None)
        if raw_img is not None:
            return raw_img.convert("RGBA")
    except Exception:
        pass
    try:
        data = getattr(img_file, "data", b"")
        if data:
            with Image.open(BytesIO(data)) as im:
                return im.convert("RGBA")
    except Exception:
        pass
    return None


def extract_figures_from_pdf(
    pdf_path: Path | str,
    output_dir: Path | str,
    max_figures: int = 24,
) -> Tuple[str, List[Dict[str, Any]]]:
    """Extract full text and deduplicated meaningful raster figures + captions from a PDF paper."""
    from pypdf import PdfReader

    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    reader = PdfReader(str(pdf_path))

    page_texts: List[str] = []
    figures: List[Dict[str, Any]] = []
    seen_hashes: set[str] = set()
    fig_counter = 0

    for page_idx, page in enumerate(reader.pages):
        ptxt = page.extract_text() or ""
        page_texts.append(ptxt)
        captions = [
            f"Fig. {m.group(1)} {m.group(2).strip()}".strip()
            for m in _FIG_CAPTION_PAT.finditer(ptxt)
        ]

        try:
            page_imgs = list(page.images)
        except Exception:
            page_imgs = []

        cap_cursor = 0
        for img_obj in page_imgs:
            if fig_counter >= max_figures:
                break
            im = _decode_pdf_image(img_obj)
            if im is None or not _is_meaningful_figure(im):
                continue

            buf = BytesIO()
            im.save(buf, format="PNG")
            png_bytes = buf.getvalue()
            digest = hashlib.sha1(png_bytes).hexdigest()
            if digest in seen_hashes:
                continue
            seen_hashes.add(digest)

            fig_counter += 1
            fig_id = f"fig_{fig_counter:02d}"
            out_png = out_dir / f"pdf_p{page_idx + 1}_{fig_id}.png"
            out_png.write_bytes(png_bytes)

            if cap_cursor < len(captions):
                cap = captions[cap_cursor]
                cap_cursor += 1
            else:
                cap = f"Page {page_idx + 1} Figure {fig_counter}"

            figures.append(
                {
                    "figure_id": fig_id,
                    "page_no": page_idx + 1,
                    "caption": cap[:180],
                    "orig_path": str(out_png),
                    "width": im.width,
                    "height": im.height,
                }
            )

    return "\n\n".join(page_texts).strip(), figures


def extract_figures_from_docx(
    docx_path: Path | str,
    output_dir: Path | str,
    max_figures: int = 24,
) -> Tuple[str, str, List[Dict[str, Any]]]:
    """Extract text, title, and embedded figures + nearby captions from a Word (.docx) file."""
    from docx import Document
    from docx.text.paragraph import Paragraph

    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = Document(str(docx_path))

    rel_attr = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed"
    lines: List[str] = []
    figures: List[Dict[str, Any]] = []
    seen_hashes: set[str] = set()
    title = Path(docx_path).stem
    title_done = False

    pending_figs: List[Dict[str, Any]] = []
    fig_counter = 0

    for child in doc.element.body:
        tag = child.tag.split("}")[-1]
        if tag != "p":
            continue
        para = Paragraph(child, doc)
        txt = para.text.strip()
        if txt:
            lines.append(txt)
            if not title_done and len(txt) <= 64:
                title = txt.lstrip("# ").strip() or title
                title_done = True
            if pending_figs and (_FIG_CAPTION_PAT.match(txt) or len(txt) <= 120):
                for pf in pending_figs:
                    pf["caption"] = txt[:180]
                pending_figs.clear()

        for blip in child.iter():
            if not blip.tag.endswith("}blip") or fig_counter >= max_figures:
                continue
            rid = blip.attrib.get(rel_attr)
            if not rid or rid not in doc.part.related_parts:
                continue
            blob = getattr(doc.part.related_parts[rid], "blob", b"")
            if not blob or len(blob) < 512:
                continue
            try:
                with Image.open(BytesIO(blob)) as raw_im:
                    im = raw_im.convert("RGBA")
            except Exception:
                continue
            if not _is_meaningful_figure(im):
                continue

            buf = BytesIO()
            im.save(buf, format="PNG")
            png_bytes = buf.getvalue()
            digest = hashlib.sha1(png_bytes).hexdigest()
            if digest in seen_hashes:
                continue
            seen_hashes.add(digest)

            fig_counter += 1
            fig_id = f"fig_{fig_counter:02d}"
            out_png = out_dir / f"docx_{fig_id}.png"
            out_png.write_bytes(png_bytes)
            rec = {
                "figure_id": fig_id,
                "page_no": 1,
                "caption": txt[:180] if txt else f"Word Figure {fig_counter}",
                "orig_path": str(out_png),
                "width": im.width,
                "height": im.height,
            }
            figures.append(rec)
            if not txt:
                pending_figs.append(rec)

    return title, "\n".join(lines).strip(), figures


def _guess_title_from_text(raw_text: str, fallback: str) -> str:
    for ln in (raw_text or "").splitlines():
        s = ln.strip().lstrip("# ").strip()
        if 4 <= len(s) <= 84 and not _FIG_CAPTION_PAT.match(s):
            return s
    return fallback


def extract_literature_bundle(
    file_path: Path | str,
    output_dir: Path | str,
    discipline: str = "auto",
    auto_split: bool = True,
    sensitivity: float = 0.5,
) -> Dict[str, Any]:
    """Unified literature figure extractor & sub-panel splitter for PDF, DOCX, and images."""
    src = Path(file_path)
    out_dir = Path(output_dir)
    raw_dir = out_dir / "raw"
    panels_dir = out_dir / "panels"
    raw_dir.mkdir(parents=True, exist_ok=True)
    panels_dir.mkdir(parents=True, exist_ok=True)

    ext = src.suffix.lower()
    raw_text = ""
    raw_title = src.stem
    raw_figs: List[Dict[str, Any]] = []

    if ext == ".pdf":
        raw_text, raw_figs = extract_figures_from_pdf(src, raw_dir)
        raw_title = _guess_title_from_text(raw_text, src.stem)
    elif ext == ".docx":
        raw_title, raw_text, raw_figs = extract_figures_from_docx(src, raw_dir)
    elif ext in {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}:
        with Image.open(src) as im_raw:
            im = im_raw.convert("RGBA")
            out_png = raw_dir / "fig_01.png"
            im.save(str(out_png), format="PNG")
            raw_figs.append(
                {
                    "figure_id": "fig_01",
                    "page_no": 1,
                    "caption": src.stem,
                    "orig_path": str(out_png),
                    "width": im.width,
                    "height": im.height,
                }
            )
    else:
        raw_text = src.read_text(encoding="utf-8", errors="ignore")
        raw_title = _guess_title_from_text(raw_text, src.stem)

    resolved_disc = resolve_discipline(discipline, text=raw_text, title=raw_title)

    extracted: List[ExtractedLiteratureFigure] = []
    for rf in raw_figs:
        fig_id = rf["figure_id"]
        if auto_split:
            panels = segment_composite_figure(
                rf["orig_path"],
                panels_dir / fig_id,
                mode="auto",
                sensitivity=sensitivity,
                discipline=resolved_disc,
                caption=rf["caption"],
                file_prefix=fig_id,
            )
        else:
            with Image.open(rf["orig_path"]) as im_s:
                panels = [
                    SplitPanel(
                        panel_id=f"{fig_id}_a",
                        label="a",
                        bbox_px=[0, 0, im_s.width, im_s.height],
                        bbox_norm=[0.0, 0.0, 1.0, 1.0],
                        width=im_s.width,
                        height=im_s.height,
                        png_path=rf["orig_path"],
                        panel_tag=classify_panel_tag(im_s, resolved_disc, rf["caption"]),
                    )
                ]

        extracted.append(
            ExtractedLiteratureFigure(
                figure_id=fig_id,
                page_no=int(rf["page_no"]),
                caption=str(rf["caption"]),
                orig_path=str(rf["orig_path"]),
                width=int(rf["width"]),
                height=int(rf["height"]),
                is_composite=len(panels) > 1,
                split_mode="auto" if auto_split else "single",
                panels=panels,
            )
        )

    bundle = {
        "session_id": out_dir.name,
        "title": raw_title,
        "detected_discipline": resolved_disc.value,
        "raw_text": raw_text,
        "raw_text_preview": raw_text[:1200],
        "figures": [f.to_dict() for f in extracted],
    }
    (out_dir / "manifest.json").write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")
    return bundle


def resplit_literature_figure(
    session_dir: Path,
    figure_id: str,
    mode: str = "auto",
    sensitivity: float = 0.5,
    custom_boxes: Optional[List[List[float]]] = None,
    discipline: Optional[str] = None,
) -> Dict[str, Any]:
    """Re-segment one extracted figure in a literature session with preset grid or custom boxes."""
    manifest_p = session_dir / "manifest.json"
    if not manifest_p.is_file():
        raise FileNotFoundError(f"Literature session manifest not found: {session_dir.name}")
    manifest = json.loads(manifest_p.read_text(encoding="utf-8"))
    target_fig = next((f for f in manifest.get("figures", []) if f.get("figure_id") == figure_id), None)
    if target_fig is None:
        raise KeyError(f"Figure {figure_id} not found in session {session_dir.name}")

    active_disc = discipline or manifest.get("detected_discipline") or "chem_pharma"
    tag_bust = uuid.uuid4().hex[:6]
    sub_dir = session_dir / "panels" / f"{figure_id}_{tag_bust}"
    panels = segment_composite_figure(
        target_fig["orig_path"],
        sub_dir,
        mode=mode,
        sensitivity=sensitivity,
        custom_boxes=custom_boxes,
        discipline=active_disc,
        caption=target_fig.get("caption", ""),
        file_prefix=figure_id,
    )
    target_fig["split_mode"] = mode
    target_fig["is_composite"] = len(panels) > 1
    target_fig["panels"] = [p.to_dict() for p in panels]
    manifest_p.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return target_fig
