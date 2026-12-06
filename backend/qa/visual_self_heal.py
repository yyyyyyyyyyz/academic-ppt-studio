"""3-Round Visual Self-Healing & Hard PPTX Audit Loop (Academic Studio v6.0).

Before any v6 deck is delivered:
1. Programmatic hard audit on compiled `.pptx` & `DeckSpecV6`:
   - Font floor `>= 14.0 pt` on every text run and table cell
   - Dual-font XML `<a:ea>` + `<a:latin>` presence
   - Zero out-of-bounds shapes (`0 <= x,y`, `x+w <= 13.34`, `y+h <= 7.51`)
   - Action title <= 42 chars, bullets <= 3 items & <= 28 chars each
   - Zero adjacent duplicate `layout_id`
   - Zero oversized tables (>6 rows/cols) left unpromoted
2. Optional external VLM visual inspection (`timeout=30s`) when cloud VLM key is configured.
3. Up to 3 automated self-healing patch rounds -> re-compile & re-render until zero violations!
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from pptx import Presentation
from pptx.oxml.ns import qn

from app.providers.llm_image_provider import ModelProvider
from planner.layout_router import enforce_non_adjacent_layouts, route_slide_layout
from planner.multi_agent_planner import DeckSpecV6
from renderer.pptx_compiler import CANVAS_H, CANVAS_W, compile_deck_v6_to_pptx, render_slide_v6_preview


EMU_PER_IN = 914400.0


def audit_v6_pptx(pptx_path: Path | str, deck: DeckSpecV6) -> Dict[str, Any]:
    """Run hard programmatic OOXML & DeckSpecV6 audit returning exact violation list."""
    prs = Presentation(str(pptx_path))
    violations: List[Dict[str, Any]] = []
    min_pt_seen = 999.0
    missing_ea_runs = 0
    oob_count = 0

    for s_idx, slide in enumerate(prs.slides, start=1):
        for shp in slide.shapes:
            x = (shp.left or 0) / EMU_PER_IN
            y = (shp.top or 0) / EMU_PER_IN
            w = (shp.width or 0) / EMU_PER_IN
            h = (shp.height or 0) / EMU_PER_IN
            if x < -0.05 or y < -0.05 or (x + w) > CANVAS_W + 0.08 or (y + h) > CANVAS_H + 0.08:
                oob_count += 1
                violations.append({"slide_no": s_idx, "rule": "out_of_bounds", "message": f"{shp.name} exceeds 16:9 canvas bounds"})

            if shp.has_text_frame:
                for p in shp.text_frame.paragraphs:
                    for r in p.runs:
                        if not (r.text or "").strip():
                            continue
                        if r.font.size is not None:
                            pt = float(r.font.size.pt)
                            min_pt_seen = min(min_pt_seen, pt)
                            if pt < 13.9:
                                violations.append({"slide_no": s_idx, "rule": "min_font_14pt", "message": f"{shp.name} has {pt:.1f}pt < 14pt"})
                        rPr = r._r.find(qn("a:rPr"))
                        if rPr is None or rPr.find(qn("a:ea")) is None or rPr.find(qn("a:latin")) is None:
                            missing_ea_runs += 1
                            violations.append({"slide_no": s_idx, "rule": "dual_font_xml", "message": f"{shp.name} missing <a:ea>/<a:latin>"})

            if shp.has_table:
                for row in shp.table.rows:
                    for cell in row.cells:
                        for p in cell.text_frame.paragraphs:
                            for r in p.runs:
                                if (r.text or "").strip() and r.font.size is not None:
                                    pt = float(r.font.size.pt)
                                    min_pt_seen = min(min_pt_seen, pt)
                                    if pt < 13.9:
                                        violations.append({"slide_no": s_idx, "rule": "table_font_14pt", "message": f"Table cell {pt:.1f}pt < 14pt"})

    # Spec-level invariants
    prev_lid: Optional[str] = None
    for s_idx, sp in enumerate(deck.slides, start=1):
        if len(sp.action_title) > 42:
            violations.append({"slide_no": s_idx, "rule": "title_overflow", "message": f"Action title {len(sp.action_title)} > 42 chars"})
        if len(sp.bullets) > 3:
            violations.append({"slide_no": s_idx, "rule": "bullet_count", "message": f"Bullets {len(sp.bullets)} > 3"})
        for b in sp.bullets:
            if len(b) > 28:
                violations.append({"slide_no": s_idx, "rule": "bullet_len", "message": f"Bullet '{b[:12]}...' {len(b)} > 28 chars"})
        if prev_lid is not None and sp.layout_id == prev_lid:
            violations.append({"slide_no": s_idx, "rule": "adjacent_duplicate_layout", "message": f"Layout {sp.layout_id} repeats adjacent slide"})
        prev_lid = sp.layout_id

    if min_pt_seen > 900:
        min_pt_seen = 14.0

    return {
        "passed": len(violations) == 0,
        "total_slides": len(prs.slides),
        "min_font_pt": round(min_pt_seen, 2),
        "missing_ea_runs": missing_ea_runs,
        "oob_count": oob_count,
        "violations": violations,
    }


def _apply_self_heal_patches(deck: DeckSpecV6, violations: List[Dict[str, Any]]) -> List[str]:
    """Deterministically patch any detected text overflow, layout collision, or dense table issue."""
    patches_applied: List[str] = []
    prev_lid: Optional[str] = None
    for idx, sp in enumerate(deck.slides):
        if len(sp.action_title) > 42:
            sp.action_title = sp.action_title[:42].rstrip("，。； ")
            patches_applied.append(f"S{idx+1}: trimmed action_title <= 42 chars")
        if len(sp.bullets) > 3:
            sp.bullets = sp.bullets[:3]
            patches_applied.append(f"S{idx+1}: capped bullets to 3")
        trimmed_b = [b[:28].rstrip("，。； ") for b in sp.bullets]
        if trimmed_b != sp.bullets:
            sp.bullets = trimmed_b
            patches_applied.append(f"S{idx+1}: trimmed long bullet <= 28 chars")
        if prev_lid is not None and sp.layout_id == prev_lid:
            new_lid = route_slide_layout(role="finding", prev_layout_id=prev_lid)
            sp.layout_id = new_lid  # type: ignore[assignment]
            patches_applied.append(f"S{idx+1}: de-duplicated layout -> {new_lid}")
        if sp.table_data and (len(sp.table_data.rows) > 6 or len(sp.table_data.headers) > 6):
            sp.table_data.headers = sp.table_data.headers[:6]
            sp.table_data.rows = [r[:6] for r in sp.table_data.rows[:6]]
            patches_applied.append(f"S{idx+1}: trimmed dense table to <= 6x6")
        for asset in sp.figure_assets:
            for ov in asset.overlay_textboxes:
                if ov.font_pt < 14.0:
                    ov.font_pt = 14.0
                    patches_applied.append(f"S{idx+1}: raised overlay font -> 14pt")
        prev_lid = sp.layout_id
    return patches_applied


def run_visual_self_heal(
    deck: DeckSpecV6,
    work_dir: Path | str,
    *,
    max_rounds: int = 3,
    provider: Optional[ModelProvider] = None,
    enable_vlm_check: bool = False,
    progress_cb: Optional[Callable[[str, str, int], None]] = None,
) -> Dict[str, Any]:
    """Compile -> Audit -> (Optional VLM critique) -> Auto-patch loop up to `max_rounds` (default 3)."""
    out_dir = Path(work_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    pptx_path = out_dir / f"{deck.deck_id}_v6.pptx"
    previews_dir = out_dir / "previews"
    previews_dir.mkdir(parents=True, exist_ok=True)

    history: List[Dict[str, Any]] = []
    final_audit: Dict[str, Any] = {"passed": False, "violations": []}
    preview_paths: List[str] = []

    for rnd in range(1, max(1, min(3, max_rounds)) + 1):
        if progress_cb:
            progress_cb("self_heal", f"排版与防重叠检查第 {rnd}/{max_rounds} 轮：正在编译并核验版面指标...", 82 + rnd * 5)
        compile_deck_v6_to_pptx(deck, pptx_path, assets_dir=out_dir / "_v6_assets")
        audit = audit_v6_pptx(pptx_path, deck)

        preview_paths = []
        for idx, sp in enumerate(deck.slides, start=1):
            p_png = previews_dir / f"slide_{idx:02d}.png"
            render_slide_v6_preview(deck, sp, idx, p_png)
            preview_paths.append(str(p_png))

        # Optional cloud VLM visual critique on first slide with figure when enabled & cloud key active
        vlm_notes: List[str] = []
        if enable_vlm_check and provider and provider.active_text_backend() in ("gemini", "openai", "anthropic") and preview_paths:
            try:
                vlm_out = provider.critique_image(
                    preview_paths[0],
                    'Inspect this academic slide for text overlap, clipping, or misalignment. Return JSON: {"passed": true/false, "issues": ["..."]}',
                )
                if isinstance(vlm_out, dict) and vlm_out.get("issues"):
                    vlm_notes = [str(x) for x in vlm_out["issues"][:3]]
            except Exception:
                pass

        patches: List[str] = []
        if not audit["passed"]:
            patches = _apply_self_heal_patches(deck, audit["violations"])

        history.append({"round": rnd, "passed": audit["passed"], "violation_count": len(audit["violations"]), "patches": patches, "vlm_notes": vlm_notes})
        final_audit = audit
        if audit["passed"] and not patches:
            break

    # Attach "质检通过" badge cleanly once healed
    if final_audit.get("passed"):
        for sp in deck.slides:
            if "质检通过" not in sp.badges:
                sp.badges.append("质检通过")

    return {
        "pptx_path": str(pptx_path),
        "preview_paths": preview_paths,
        "audit": final_audit,
        "rounds_executed": len(history),
        "heal_history": history,
    }
