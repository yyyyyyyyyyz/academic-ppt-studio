"""Deterministic Content-to-Layout Router (Academic Studio v6.0).

Routes each planned slide deterministically onto one of the 6 exact-coordinate v6 layouts:
1. `asymmetric_63_37`          — Primary evidence figure + top-right KPI anchor + 3 concise bullets
2. `dual_figure_compare`       — Side-by-side equal-height dual figures + aligned comparison captions
3. `multi_panel_grid`          — 2x2 multi-panel grid + bottom integrated takeaway bar
4. `horizontal_pipeline`       — 3 or 4 stage native editable horizontal vector workflow
5. `academic_three_line_table` — Publication three-line table (no vertical lines, optimal row highlight) + right KPI/bullets
6. `versus_split`              — Left vs Right paradigm/baseline contrast split with central VS badge

Hard invariants enforced:
- NEVER assigns the same `layout_id` to two adjacent slides
- Auto-promotes oversized tables (> 6 rows or > 6 columns) into a visual chart (`asymmetric_63_37`)
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional


V6_LAYOUT_IDS = (
    "asymmetric_63_37",
    "dual_figure_compare",
    "multi_panel_grid",
    "horizontal_pipeline",
    "academic_three_line_table",
    "versus_split",
)


def should_promote_table_to_chart(headers: List[str], rows: List[List[str]]) -> bool:
    """Oversized dense tables (>6 rows or >6 columns) should auto-promote into a visual chart."""
    if not headers or not rows:
        return False
    return len(rows) > 6 or len(headers) > 6


def route_slide_layout(
    *,
    role: str,
    n_figures: int = 0,
    has_table: bool = False,
    table_oversized: bool = False,
    has_pipeline_steps: bool = False,
    is_comparison: bool = False,
    prev_layout_id: Optional[str] = None,
    preferred: Optional[str] = None,
) -> str:
    """Select the optimal v6 layout deterministically while strictly preventing adjacent duplicates."""
    candidates: List[str] = []

    if preferred in V6_LAYOUT_IDS:
        candidates.append(preferred)

    role_low = (role or "").lower()
    if n_figures >= 4:
        candidates.append("multi_panel_grid")
    elif n_figures == 2:
        candidates.append("dual_figure_compare")

    if has_table and not table_oversized:
        candidates.append("academic_three_line_table")
    elif has_table and table_oversized:
        # Oversized table auto-promoted to chart!
        candidates.append("asymmetric_63_37")

    if is_comparison or role_low in ("problem", "versus", "background_vs", "gap"):
        candidates.extend(["versus_split", "dual_figure_compare"])
    elif has_pipeline_steps or role_low in ("method", "pipeline", "roadmap", "plan", "issue_plan"):
        candidates.extend(["horizontal_pipeline", "asymmetric_63_37"])
    elif role_low in ("finding", "data", "result", "evidence", "ablation"):
        candidates.extend(["asymmetric_63_37", "dual_figure_compare", "academic_three_line_table"])
    elif role_low in ("hypothesis", "overview", "mechanism"):
        candidates.extend(["asymmetric_63_37", "horizontal_pipeline", "versus_split"])

    # Full fallback cycle guarantees a non-adjacent valid choice always exists
    for fallback in V6_LAYOUT_IDS:
        if fallback not in candidates:
            candidates.append(fallback)

    for cand in candidates:
        if cand != prev_layout_id:
            return cand
    return V6_LAYOUT_IDS[0]


def enforce_non_adjacent_layouts(slides: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Post-pass guard: guarantees zero adjacent slides share the exact same layout_id."""
    prev: Optional[str] = None
    for s in slides:
        lid = str(s.get("layout_id") or "asymmetric_63_37")
        if lid not in V6_LAYOUT_IDS or lid == prev:
            lid = route_slide_layout(
                role=str(s.get("slide_role") or ""),
                n_figures=len(s.get("figure_assets") or []),
                has_table=bool(s.get("table_data")),
                prev_layout_id=prev,
            )
            s["layout_id"] = lid
        prev = lid
    return slides
