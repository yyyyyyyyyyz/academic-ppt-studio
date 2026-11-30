"""Multi-Discipline Expansion Verification: 6 Disciplines, 8 Origin Plots, 4 Vector Schematics, Dynamic Chrome & Strict Audit."""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ["FIGURE_PROVIDER_MODE"] = "local"
os.environ["LLM_PROVIDER_MODE"] = "local"

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi.testclient import TestClient
from PIL import Image
from pptx import Presentation

import app.main as main_mod
from app.agents.planner_agent import PlannerAgent
from app.builder.ppt_core import compile_deck_to_pptx
from app.config import Settings
from app.disciplines import DISCIPLINES, detect_discipline, get_discipline
from app.figure_factory.factory import ScientificFigureFactory
from app.figure_factory.origin_engine import ORIGIN_PRESET_CATALOG, render_origin_plot
from app.figure_factory.vector_mech import MECH_MODE_CATALOG, render_vector_mechanism
from app.qa.audit_pptx import audit_pptx
from app.qa.slide_renderer import render_slide_preview_png
from app.schemas.deck_spec import ArchetypeId, DisciplineId, EngineType


def test_disciplines_api_and_detection(tmp_path: Path, monkeypatch) -> None:
    test_settings = Settings(
        artifacts_root=tmp_path / "artifacts",
        decks_root=tmp_path / "artifacts" / "decks",
        gallery_root=tmp_path / "artifacts" / "archetype_gallery",
        demo_deck_root=tmp_path / "artifacts" / "demo_deck",
    )
    monkeypatch.setattr(main_mod, "settings", test_settings)
    client = TestClient(main_mod.app)

    res = client.get("/api/disciplines")
    assert res.status_code == 200
    body = res.json()
    assert len(body["disciplines"]) == 6
    assert len(body["origin_presets"]) >= 19
    assert len(body["mech_modes"]) >= 11

    for did, prof in DISCIPLINES.items():
        detected = detect_discipline(prof.sample_outline, title=prof.sample_title)
        assert detected.value == did, f"Expected {did}, got {detected.value}"


def test_new_origin_and_vector_engines_render_clean(tmp_path: Path) -> None:
    new_presets = [
        "bio_volcano_plot",
        "clinical_km_survival",
        "clinical_forest_plot",
        "cs_ablation_bar",
        "cs_roc_curve",
        "cs_confusion_matrix",
        "social_coef_plot",
        "social_radar_profile",
    ]
    for p in new_presets:
        out_p = render_origin_plot(p, tmp_path / f"{p}.png", palette_id="science", dpi=200)
        assert out_p.is_file()
        with Image.open(out_p) as im:
            assert im.width >= 900 and im.height >= 500

    new_mechs = [
        "bio_signaling_pathway",
        "clinical_consort_flow",
        "cs_system_architecture",
        "social_sem_framework",
    ]
    for m in new_mechs:
        out_m = render_vector_mechanism(m, tmp_path / f"{m}.png", palette_id="nejm", dpi=200)
        assert out_m.is_file()
        with Image.open(out_m) as im:
            assert im.width >= 900 and im.height >= 500


def test_all_five_non_chem_disciplines_end_to_end_audit(tmp_path: Path) -> None:
    planner = PlannerAgent()
    factory = ScientificFigureFactory()

    target_discs = [
        DisciplineId.bio_life,
        DisciplineId.clinical_med,
        DisciplineId.materials_energy,
        DisciplineId.cs_engineering,
        DisciplineId.social_econ,
    ]
    for did in target_discs:
        prof = get_discipline(did)
        deck = planner.plan_deck(
            source_text=prof.sample_outline,
            deck_title=prof.sample_title,
            target_slide_count=7,
            palette_id=prof.default_palette_id,
            discipline=did.value,
            is_proposal=False,
        )
        assert deck.meta.discipline == did

        fig_dir = tmp_path / did.value
        for sl in deck.slides:
            if sl.figure_spec:
                factory.render_figure_spec(sl.figure_spec, output_dir=fig_dir / f"s{sl.slide_no}", palette_id=deck.meta.palette_id)

        pptx_path = compile_deck_to_pptx(deck, fig_dir / f"{did.value}.pptx")
        assert pptx_path.is_file()

        report = audit_pptx(pptx_path, deck)
        assert report.passed, f"{did.value} audit failed: {[v.model_dump() for v in report.violations]}"
        assert report.overlap_count == 0
        assert report.out_of_bounds_count == 0
        assert report.unicode_sub_sup_count == 0
        assert report.min_any_pt_observed >= 13.5
        assert report.min_body_pt_observed >= 18.0

        prs = Presentation(str(pptx_path))
        full_txt = "\n".join(
            shp.text_frame.text
            for slide in prs.slides
            for shp in slide.shapes
            if shp.has_text_frame
        )
        assert prof.monogram in full_txt, f"Expected monogram {prof.monogram} in {did.value} deck"
        assert "药效团" not in full_txt, f"Pharma leakage in {did.value} deck"

        # Verify 1920x1080 cover + content previews render cleanly
        cov_png = render_slide_preview_png(deck.slides[0], deck, fig_dir / "cover.png")
        content_sl = next(s for s in deck.slides if s.slide_type.value == "content")
        cnt_png = render_slide_preview_png(content_sl, deck, fig_dir / "content.png")
        for p_img in (cov_png, cnt_png):
            with Image.open(p_img) as im:
                assert im.size == (1920, 1080)


def test_proposal_guard_non_chem_and_api_switch(tmp_path: Path, monkeypatch) -> None:
    test_settings = Settings(
        artifacts_root=tmp_path / "artifacts",
        decks_root=tmp_path / "artifacts" / "decks",
        gallery_root=tmp_path / "artifacts" / "archetype_gallery",
        demo_deck_root=tmp_path / "artifacts" / "demo_deck",
    )
    monkeypatch.setattr(main_mod, "settings", test_settings)
    client = TestClient(main_mod.app)

    cs_prof = get_discipline(DisciplineId.cs_engineering)
    plan_res = client.post(
        "/api/plan",
        json={
            "source_text": cs_prof.sample_outline,
            "target_slide_count": 6,
            "palette_id": "science",
            "discipline": "cs_engineering",
            "is_proposal": True,
        },
    )
    assert plan_res.status_code == 200
    deck = plan_res.json()["deck_spec"]
    assert deck["meta"]["discipline"] == "cs_engineering"
    for sl in deck["slides"]:
        if sl["slide_type"] == "content":
            for ast in (sl.get("figure_spec") or {}).get("assets", []):
                assert ast["engine"] != EngineType.origin_plot.value

    content_sl = next(s for s in deck["slides"] if s["slide_type"] == "content")
    sw_res = client.post(
        "/api/figures/select-or-refine",
        json={
            "deck_id": deck["meta"]["deck_id"],
            "slide_no": content_sl["slide_no"],
            "palette_id": "science",
            "figure_spec": content_sl["figure_spec"],
            "archetype_override": ArchetypeId.A06.value,
            "origin_preset": "cs_ablation_bar",
        },
    )
    assert sw_res.status_code == 200
    sw_body = sw_res.json()
    assert sw_body["figure_spec"]["assets"][0]["engine"] == "origin_plot"
    assert sw_body["figure_spec"]["assets"][0]["preset"] == "cs_ablation_bar"

    assert len(ORIGIN_PRESET_CATALOG) >= 19
    assert len(MECH_MODE_CATALOG) >= 11
