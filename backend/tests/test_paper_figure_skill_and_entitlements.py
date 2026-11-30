"""Tests for Paper-to-Figure Skill, multi-preset figure generation, slide apply, and Free/Pro billing metadata."""

from __future__ import annotations

import io
import sys
from pathlib import Path

from docx import Document
from fastapi.testclient import TestClient
from PIL import Image

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import app.main as main_mod
from app.config import Settings
from app.schemas.deck_spec import TemplatePackId
from app.templates import build_template_skeleton_deck


def _make_sample_docx_bytes() -> bytes:
    doc = Document()
    doc.add_heading("Synergistic Ni/Photoredox C-N Cross-Coupling", level=1)
    doc.add_paragraph(
        "Mechanistic DFT and kinetic isotope studies reveal that ligand L4 lowers the "
        "activation barrier delta G to 14.8 kcal/mol and achieves 94.5% isolated yield across aryl bromides."
    )
    tbl = doc.add_table(rows=4, cols=3)
    headers = ["Catalyst", "Yield (%)", "TOF (h-1)"]
    rows = [
        ["Control NiBr2", "32.4", "8.2"],
        ["Ni + dtbbpy", "68.5", "24.1"],
        ["Ni + L4 (Ours)", "94.5", "62.8"],
    ]
    for j, h in enumerate(headers):
        tbl.cell(0, j).text = h
    for i, row in enumerate(rows, start=1):
        for j, val in enumerate(row):
            tbl.cell(i, j).text = val
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _configure_test_settings(tmp_path: Path, monkeypatch) -> Settings:
    test_settings = Settings(
        artifacts_root=tmp_path / "artifacts",
        decks_root=tmp_path / "artifacts" / "decks",
        gallery_root=tmp_path / "artifacts" / "archetype_gallery",
        demo_deck_root=tmp_path / "artifacts" / "demo_deck",
    )
    test_settings.artifacts_root.mkdir(parents=True, exist_ok=True)
    test_settings.decks_root.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(main_mod, "settings", test_settings)
    return test_settings


def test_paper_to_figure_skill_and_all_presets(tmp_path: Path, monkeypatch) -> None:
    test_settings = _configure_test_settings(tmp_path, monkeypatch)
    client = TestClient(main_mod.app)

    res_skill = client.get("/api/skills/paper-to-figure")
    assert res_skill.status_code == 200
    skill_body = res_skill.json()
    assert len(skill_body["presets"]) == 6
    assert "Paper-to-Figure" in skill_body["content"] or len(skill_body["content"]) > 80

    sample_text = (
        "Title: Cov-Inhibitor Nirmatrelvir Analogues\n"
        "IC50 (nM): WT=19.2, S2=6.4, S4=3.8\n"
        "Selectivity index improved 4.5-fold with oral bioavailability F = 52.3%."
    )
    for preset in ["mechanism_cycle", "dual_metric_chart", "energy_kinetics", "gap_positioning", "tech_roadmap", "graphical_abstract_ai"]:
        res_gen = client.post(
            "/api/paper-figure/generate",
            data={
                "paper_text": sample_text,
                "paper_title": "Nirmatrelvir Analogue Study",
                "figure_type": preset,
                "palette_id": "lancet",
                "discipline": "chem_pharma",
                "use_ai_image": "false",
            },
        )
        assert res_gen.status_code == 200, f"Preset {preset} failed: {res_gen.text}"
        body = res_gen.json()
        assert body["palette_id"] == "lancet"
        assert len(body["figures"]) >= 1
        fig0 = body["figures"][0]
        assert fig0["prompt_blueprint"]
        assert fig0["png_url"].startswith("/api/artifacts/")
        rel = Path(fig0["rel_path"])
        png_disk = test_settings.artifacts_root / rel
        assert png_disk.is_file()
        img = Image.open(png_disk)
        assert img.width >= 600 and img.height >= 400
        if preset == "dual_metric_chart":
            assert fig0.get("source_urls", {}).get("csv")


def test_paper_figure_docx_upload_and_apply_to_slide(tmp_path: Path, monkeypatch) -> None:
    test_settings = _configure_test_settings(tmp_path, monkeypatch)
    client = TestClient(main_mod.app)

    docx_bytes = _make_sample_docx_bytes()
    res_gen = client.post(
        "/api/paper-figure/generate",
        files={"file": ("catalysis_paper.docx", docx_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        data={
            "figure_type": "dual_metric_chart",
            "palette_id": "nejm",
            "discipline": "auto",
            "use_ai_image": "false",
        },
    )
    assert res_gen.status_code == 200, res_gen.text
    body = res_gen.json()
    assert len(body["figures"]) >= 1
    fig_rel_path = body["figures"][0]["rel_path"]

    # Create a target deck and verify /api/paper-figure/apply works end-to-end
    deck = build_template_skeleton_deck(
        TemplatePackId.editorial_precision,
        palette_id="lancet",
        render_placeholders_dir=test_settings.artifacts_root / "slot_cache",
    )
    deck_dir = test_settings.decks_root / deck.meta.deck_id
    deck_dir.mkdir(parents=True, exist_ok=True)
    content_slide = next(s for s in deck.slides if s.figure_spec and s.figure_spec.assets)
    asset_id = content_slide.figure_spec.assets[0].asset_id

    res_apply = client.post(
        "/api/paper-figure/apply",
        json={
            "deck_id": deck.meta.deck_id,
            "slide_no": content_slide.slide_no,
            "asset_id": asset_id,
            "figure_rel_path": fig_rel_path,
            "label": "Catalyst Benchmark Comparison",
            "sublabel": "Extracted from Word table",
        },
    )
    assert res_apply.status_code == 200, res_apply.text
    applied = res_apply.json()
    assert applied["png_url"].startswith("/api/artifacts/")
    assert Path(applied["asset"]["png_path"]).is_file()


def test_billing_status_exposes_feature_tiers_and_code_prefixes(tmp_path: Path, monkeypatch) -> None:
    _configure_test_settings(tmp_path, monkeypatch)
    client = TestClient(main_mod.app)

    res = client.get("/api/billing/status")
    assert res.status_code == 200
    body = res.json()
    tiers = body.get("feature_tiers", [])
    prefixes = body.get("code_prefixes", [])
    assert any(t.get("tier") == "free" for t in tiers)
    assert any(t.get("tier") == "pro" for t in tiers)
    prefix_ids = {p.get("prefix") for p in prefixes}
    assert {"PRO", "XHS", "LAB"}.issubset(prefix_ids)
