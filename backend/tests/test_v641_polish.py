"""Regression tests for v6.4.1 UX polish & P0/P1/P2 audit fixes."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.builder.v5_covers import _deck_monogram
from app.disciplines import get_discipline
from app.main import app
from app.schemas.deck_spec import DeckMeta, DeckSpec, DisciplineId, TemplatePackId
from app.templates import build_template_skeleton_deck
from billing.redeem_codes import get_indie_pricing_config
from engines.stats_engine import analyze_table_stats
from planner.paradigm_detector import get_paradigm


def test_stats_engine_never_self_compares_when_first_row_is_max() -> None:
    """P0 fix: must NEVER emit '性能增益 达 3.8（较 性能增益 +0.0%，p < 0.001）'."""
    report = analyze_table_stats(
        headers=["指标维度", "量化值"],
        rows=[
            ["性能增益", "3.8"],
            ["拟合优度", "0.992"],
            ["重现精度", "1.8"],
        ],
    )
    summary = report["summary_text"]
    bm = report["bound_metrics"]
    assert bm["best_group"] == "性能增益"
    assert bm["ctrl_group"] != "性能增益", f"Self-comparison detected: {summary}"
    assert "较 性能增益 +0.0%" not in summary, f"Self-comparison in summary: {summary}"

    # Equal values must never claim p < 0.001
    eq_report = analyze_table_stats(
        headers=["Group", "Score"],
        rows=[["A", "50.0"], ["B", "50.0"]],
    )
    assert "p < 0.001" not in eq_report["summary_text"]
    assert eq_report["bound_metrics"]["stars"] == "ns"


def test_cs_ablation_slide04_binds_real_benchmark_plot_data() -> None:
    """Round 1: _render_template_visual_asset CS recipe carries Benchmark Score (%), and 04 demo binds real plot_data."""
    from app.templates import _render_template_visual_asset
    from app.schemas.deck_spec import LayoutId

    with tempfile.TemporaryDirectory() as td:
        _, _, _, param, pd_cs = _render_template_visual_asset(
            Path(td) / "cs.png",
            "custom_5B4E6E_9E93B0",
            0,
            LayoutId.pdf_banner_dualfig_bottom,
            7.2,
            4.2,
            "cs_engineering",
        )
        assert param == "cs_ablation_bar"
        assert (pd_cs or {}).get("categories") == ["Accuracy", "F1-Score", "mAP@50"]
        assert (pd_cs or {}).get("ylabel") == "Benchmark Score (%)"
        assert len((pd_cs or {}).get("series") or []) == 4

        deck = build_template_skeleton_deck(
            TemplatePackId.journal_2026_tabs,
            palette_id="custom_3A5B56_7E9E97",
            discipline="cs_engineering",
            deck_id="test_cs_bind",
            render_placeholders_dir=Path(td),
            render_slide_nos={1, 2, 3, 4},
        )
        sl4 = next(s for s in deck.slides if s.slide_no == 4)
        assert sl4.figure_spec is not None and sl4.figure_spec.assets
        a0 = sl4.figure_spec.assets[0]
        pd = a0.plot_data or {}
        assert pd.get("categories") and len(pd.get("series") or []) >= 2


def test_university_monogram_derivation_replaces_generic_cs_badge() -> None:
    """P2 fix: when cover shows Tsinghua University, circular crest derives THU instead of CS."""
    disc = get_discipline(DisciplineId.cs_engineering)
    deck = DeckSpec(
        meta=DeckMeta(
            deck_id="test_thu",
            deck_title="前沿成果报告",
            discipline=DisciplineId.cs_engineering,
            monogram="CS",
            university_zh="清华大学",
            university_en="Tsinghua University",
            affiliation="清华大学",
        ),
        slides=[],
    )
    assert _deck_monogram(deck, disc) == "THU"

    # Generic English university fallback
    deck_en = DeckSpec(
        meta=DeckMeta(
            deck_id="test_ex",
            deck_title="Demo",
            discipline=DisciplineId.cs_engineering,
            monogram="CS",
            university_zh="示例大学",
            university_en="Example University",
        ),
        slides=[],
    )
    assert _deck_monogram(deck_en, disc) == "EU"

    # Explicit custom non-discipline monogram stays intact
    deck_custom = DeckSpec(
        meta=DeckMeta(
            deck_id="test_custom",
            deck_title="Demo",
            discipline=DisciplineId.cs_engineering,
            monogram="LAB",
            university_zh="清华大学",
        ),
        slides=[],
    )
    assert _deck_monogram(deck_custom, disc) == "LAB"


def test_pricing_copy_and_paradigm_consistency() -> None:
    """P1/P2 fix: no markdown backticks, no '填回此处', no '三角色对抗策划', unified CS naming & palette."""
    cfg = get_indie_pricing_config()
    assert "填回" not in cfg["shop_note"]
    assert "填入此处" in cfg["shop_note"]
    all_features = "\n".join(f for p in cfg["plans"] for f in p["features"])
    assert "`" not in all_features, f"Raw markdown backtick in features: {all_features}"
    assert "三角色对抗策划" not in all_features
    assert "智能梳理大纲" in all_features

    p_cs = get_paradigm("cs_eng")
    d_cs = get_discipline("cs_engineering")
    assert p_cs.name == "计算、AI 与工程"
    assert d_cs.name == "计算、AI 与工程"
    assert p_cs.short_name == "计算 AI"
    assert d_cs.short_name == "计算 AI"
    # Matches one of the 5 curated themes in PaletteSelector (暮紫灰岚)
    assert p_cs.default_palette_id == "custom_5B4E6E_9E93B0"


def test_literature_sample_four_panels_and_generic_stat_tags() -> None:
    """P1 fix: 2x2 sample produces 4 panels, clean title without dangling parentheses, sensible tags."""
    client = TestClient(app)
    res = client.post("/api/literature/sample?discipline=cs_engineering")
    assert res.status_code == 200
    body = res.json()
    assert body["title"] == "2×2 组合图内置示例"
    figs = body["figures"]
    assert len(figs) == 1
    panels = figs[0]["panels"]
    assert len(panels) == 4
    assert [p["label"] for p in panels] == ["a", "b", "c", "d"]
    # None of the 4 statistical chart panels should be mislabeled as "模型架构图"
    for pan in panels:
        assert pan["panel_tag"] != "模型架构图"
        assert pan["panel_tag"] in ("数据统计图", "示意图", "ROC/混淆矩阵", "实验指标")
    # Panel (a) right edge must stay cleanly to the left of panel (b) left edge (no overlap)
    assert panels[0]["bbox_px"][2] <= panels[1]["bbox_px"][0]


def test_template_showcase_grid_fast_mosaic_returns_5_packs() -> None:
    """P0 fix: showcase-grid returns all 5 template packs with cover + 3 mini slides cleanly."""
    client = TestClient(app)
    res = client.get("/api/templates/showcase-grid?discipline=cs_engineering")
    assert res.status_code == 200
    packs = res.json()["packs"]
    assert len(packs) == 10
    for pk in packs:
        assert pk["cover_slide"] and pk["cover_slide"]["thumb_url"]
        assert len(pk["mini_slides"]) == 3
