"""Cloud Container Entrypoint & Showcase Bootstrapper for Academic PPT Design Studio.

Ensures the curated Nature Editorial showcase plates exist locally (built in-process from
skill/scripts/build_nature_editorial_showcase.py when missing after a clean Git checkout),
then starts the single-port FastAPI server on 0.0.0.0:$PORT.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Dict, Optional

BACKEND_DIR = Path(__file__).resolve().parent
REPO_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
SCRIPTS_DIR = REPO_ROOT / "skill" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from app.agents.planner_agent import PlannerAgent
from app.agents.qa_agent import SlideVisualQAAgent
from app.config import Settings, get_settings
from app.disciplines import DISCIPLINES, get_discipline
from app.figure_factory.factory import ScientificFigureFactory
from app.qa.slide_renderer import render_slide_preview_png
from app.schemas.deck_spec import DesignStyle, ScenarioType, SlideType


def ensure_showcase_artifacts(artifacts_root: Path | None = None) -> bool:
    """Build curated Nature Editorial showcase plates in-process if not already present."""
    base_settings = get_settings(ensure_dirs=False)
    root = Path(artifacts_root) if artifacts_root is not None else base_settings.artifacts_root
    target_dir = root / "decks" / "nature_editorial_showcase"
    previews_dir = target_dir / "previews"

    expected = [previews_dir / f"slide_{i:02d}.png" for i in range(1, 5)]
    if all(p.is_file() and p.stat().st_size > 10_000 for p in expected) and (target_dir / "nature_editorial_showcase.pptx").is_file():
        return False

    from build_nature_editorial_showcase import build_spec

    deck = build_spec()
    run_settings = Settings(
        repo_root=REPO_ROOT,
        artifacts_root=root,
        decks_root=root / "decks",
        gallery_root=root / "archetype_gallery",
        demo_deck_root=root / "demo_deck",
        skill_root=REPO_ROOT / "skill",
        figure_provider_mode="local",
        llm_provider_mode="local",
    )
    target_dir.mkdir(parents=True, exist_ok=True)
    qa_agent = SlideVisualQAAgent(factory=ScientificFigureFactory(settings=run_settings))
    pptx_path, report, _ = qa_agent.build_and_verify(deck, target_dir, max_rounds=2)
    (target_dir / "deck_spec.json").write_text(deck.model_dump_json(by_alias=True, indent=2), encoding="utf-8")
    if not report.passed or not pptx_path.exists():
        raise RuntimeError(f"Failed to bootstrap showcase deck: {report.violations}")
    return True


def _pick_signature_slide(deck, disc_id: str):
    content_slides = [s for s in deck.slides if s.slide_type == SlideType.content]
    if not content_slides:
        return deck.slides[0]
    preferred = {
        "chem_pharma": ("cylview_3d", "chemdraw_rdkit"),
        "bio_life": ("bio_signaling_pathway", "bio_volcano_plot"),
        "clinical_med": ("clinical_km_survival", "clinical_consort_flow", "clinical_forest_plot"),
        "materials_energy": ("origin_plot", "delta_g_concept"),
        "cs_engineering": ("cs_system_architecture", "cs_ablation_bar", "cs_roc_curve"),
        "social_econ": ("social_sem_framework", "social_coef_plot", "social_radar_profile"),
    }.get(disc_id, ("origin_plot",))

    for sl in content_slides:
        if not sl.figure_spec:
            continue
        for asset in sl.figure_spec.assets:
            keys = {asset.engine.value, asset.preset or "", asset.mech_mode or ""}
            if keys & set(preferred):
                return sl
    return content_slides[0]


def ensure_discipline_showcase_plates(
    artifacts_root: Optional[Path] = None,
    force: bool = False,
) -> Dict[str, Path]:
    """Ensure one signature 1920x1080 showcase PNG exists for each of the 6 disciplines."""
    base_settings = get_settings(ensure_dirs=False)
    root = Path(artifacts_root) if artifacts_root is not None else base_settings.artifacts_root
    out_dir = root / "decks" / "discipline_showcase"
    out_dir.mkdir(parents=True, exist_ok=True)

    result: Dict[str, Path] = {}
    missing_ids = []
    for did in DISCIPLINES:
        plate_p = out_dir / f"{did}.png"
        result[did] = plate_p
        if force or not (plate_p.is_file() and plate_p.stat().st_size > 12_000):
            missing_ids.append(did)

    if not missing_ids:
        return result

    run_settings = Settings(
        repo_root=REPO_ROOT,
        artifacts_root=root,
        decks_root=root / "decks",
        gallery_root=root / "archetype_gallery",
        demo_deck_root=root / "demo_deck",
        skill_root=REPO_ROOT / "skill",
        figure_provider_mode="local",
        llm_provider_mode="local",
    )
    planner = PlannerAgent()
    factory = ScientificFigureFactory(settings=run_settings)

    for did in missing_ids:
        prof = get_discipline(did)
        deck = planner.plan_deck(
            source_text=prof.sample_outline,
            deck_title=prof.sample_title,
            author="Academic Studio",
            affiliation=prof.default_affiliation,
            scenario=ScenarioType.defense,
            target_slide_count=7,
            palette_id=prof.default_palette_id,
            discipline=did,
            is_proposal=False,
            deck_id=f"discipline_showcase_{did}",
            design_style=DesignStyle.defense_modular,
        )
        sig_slide = _pick_signature_slide(deck, did)
        if sig_slide.figure_spec:
            factory.render_figure_spec(
                sig_slide.figure_spec,
                output_dir=out_dir / f"_fig_{did}",
                palette_id=deck.meta.palette_id,
                is_proposal=False,
            )
        render_slide_preview_png(sig_slide, deck, out_dir / f"{did}.png")

    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Bootstrap Academic Studio showcase & launch Uvicorn.")
    parser.add_argument("--init-only", action="store_true", help="Pre-build showcase artifacts and exit.")
    args = parser.parse_args()

    ensure_showcase_artifacts()
    ensure_discipline_showcase_plates()
    if args.init_only:
        return 0

    import uvicorn

    port = int(os.environ.get("PORT", "8080"))
    uvicorn.run("app.main:app", host="0.0.0.0", port=port, log_level="info")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
