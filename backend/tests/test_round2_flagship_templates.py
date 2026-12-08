"""Round 2 Tests: Flagship 20-Page Suites 09 (Journal Spine) & 10 (Consulting Mental Models)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from app.builder.ppt_core import compile_deck_to_pptx
from app.qa.audit_pptx import audit_pptx
from app.qa.slide_renderer import render_slide_preview_png
from app.schemas.deck_spec import (
    DeckMeta,
    DeckSpec,
    DesignStyle,
    FLAGSHIP_LAYOUT_IDS,
    InsightItem,
    KpiItem,
    LayoutId,
    SlideSpec,
    SlideType,
    TableData,
    TemplatePackId,
)
from app.templates import (
    apply_template_pack_to_deck,
    build_template_skeleton_deck,
    list_template_packs,
)

FORBIDDEN_TOKENS = (
    "清华大学",
    "浙江大学",
    "Apple",
    "华为",
    "Nature",
    "NPG",
    "麦肯锡",
    "McKinsey",
    "Volkswagen",
    "微软雅黑",
    "Microsoft YaHei",
)


def test_round2_10_packs_compliance_and_flagship_distinct_layouts(tmp_path: Path) -> None:
    packs = list_template_packs()
    assert len(packs) == 10
    assert all(len(p.blueprint) == 20 for p in packs)

    by_id = {p.id: p for p in packs}
    assert by_id[TemplatePackId.journal_spine_editorial].visual_theme == "journal_spine"
    assert by_id[TemplatePackId.consulting_mental_models].visual_theme == "consulting_watermark"

    for pid, expected_theme in (
        (TemplatePackId.journal_spine_editorial, "journal_spine"),
        (TemplatePackId.consulting_mental_models, "consulting_watermark"),
    ):
        deck = build_template_skeleton_deck(
            pid,
            render_placeholders_dir=tmp_path / "slots" / pid.value,
        )
        assert len(deck.slides) == 20
        assert deck.meta.visual_theme == expected_theme
        assert deck.meta.is_synthetic_demo is True

        raw_json = deck.model_dump_json(by_alias=True)
        for bad in FORBIDDEN_TOKENS:
            assert bad not in raw_json, f"Forbidden token {bad!r} in {pid.value}"

        content_lids = [sl.layout_id for sl in deck.slides if sl.slide_type == SlideType.content]
        assert len(content_lids) == 13
        assert len(set(content_lids)) == 13
        assert all(lid in FLAGSHIP_LAYOUT_IDS for lid in content_lids)


def test_round2_flagship_pptx_audit_and_nonblank_previews(tmp_path: Path) -> None:
    for pid in (TemplatePackId.journal_spine_editorial, TemplatePackId.consulting_mental_models):
        deck = build_template_skeleton_deck(
            pid,
            render_placeholders_dir=tmp_path / "slots" / pid.value,
        )
        pptx_path = compile_deck_to_pptx(deck, tmp_path / f"{pid.value}.pptx")
        assert pptx_path.is_file()

        report = audit_pptx(pptx_path, deck_spec=deck)
        assert report.passed, f"{pid.value} audit failed: {[v.model_dump() for v in report.violations]}"
        assert report.overlap_count == 0
        assert report.out_of_bounds_count == 0
        assert report.missing_xml_font_runs == 0
        assert report.slides_missing_figure == []

        for sl in deck.slides:
            out_png = tmp_path / "png" / pid.value / f"slide_{sl.slide_no:02d}.png"
            render_slide_preview_png(sl, deck, out_png)
            assert out_png.is_file()
            arr = np.asarray(Image.open(out_png).convert("RGB"), dtype=np.float32)
            assert float(arr.std()) > 12.0, f"{pid.value} slide {sl.slide_no} unexpectedly blank"


def test_round2_apply_flagship_pack_preserves_user_data_zero_demo_leak() -> None:
    user_deck = DeckSpec(
        meta=DeckMeta(
            deck_id="user_custom_test",
            deck_title="用户自研纳米催化剂催化寿命实验",
            deck_subtitle="工业级连续流稳定性评估",
            author="用户作者",
            affiliation="催化剂研发中心",
            is_synthetic_demo=False,
        ),
        slides=[
            SlideSpec(
                slide_no=1,
                slide_type=SlideType.cover,
                layout_id=LayoutId.cover,
                title="用户自研纳米催化剂催化寿命实验",
                takeaway="工业级连续流稳定性评估",
            ),
            SlideSpec(
                slide_no=2,
                slide_type=SlideType.content,
                layout_id=LayoutId.frameless_63_37,
                section_name="核心发现",
                title="用户实测：连续运行 500h 选择性维持 97.4%",
                takeaway="活性位点分散度决定长周期抗积碳能力",
                insights=[
                    InsightItem(index="01", heading="高分散活性相", body="粒子尺寸稳定控制在 2.1 nm 以内", highlight="2.1 nm"),
                    InsightItem(index="02", heading="抗烧结表界面", body="强金属-载体相互作用抑制迁移团聚", highlight="SMSI"),
                ],
                kpis=[KpiItem(label="持续稳定性", value="500 h", color_token="s1")],
                diagram_data={"stale": ["must_be_cleared"]},
            ),
            SlideSpec(
                slide_no=3,
                slide_type=SlideType.content,
                layout_id=LayoutId.three_line_table,
                section_name="性能对照",
                title="用户三线表对照结果",
                takeaway="优胜催化剂在转化率与 TOF 上显著领先",
                table_data=TableData(
                    headers=["样本", "转化率", "选择性"],
                    rows=[["Cat-A", "92.1%", "95.4%"], ["Cat-B", "96.8%", "97.4%"]],
                    highlight_best=True,
                ),
                diagram_data={"stale": ["must_be_cleared"]},
            ),
        ],
    )

    for pid in (TemplatePackId.journal_spine_editorial, TemplatePackId.consulting_mental_models):
        cloned = DeckSpec.model_validate(user_deck.model_dump(by_alias=True))
        out = apply_template_pack_to_deck(cloned, pid)
        assert out.slides[1].title == "用户实测：连续运行 500h 选择性维持 97.4%"
        assert out.slides[1].diagram_data == {}
        assert out.slides[2].diagram_data == {}
        raw = out.model_dump_json(by_alias=True)
        for demo_tok in ("星枢", "衡远", "SCFA", "Ast-PGC1a", "XS-14"):
            assert demo_tok not in raw, f"Demo leak {demo_tok!r} into user deck for {pid.value}"


def test_round2_pack09_series_c_scientific_engines(tmp_path: Path) -> None:
    """Pack 09 Series C must embed real ChemDraw ACS-1996, Studio PBR 3D, and OriginPro PNG assets."""
    deck = build_template_skeleton_deck(
        TemplatePackId.journal_spine_editorial,
        render_placeholders_dir=tmp_path / "slots_p09",
    )
    engines_seen = set()
    for sl in deck.slides:
        if sl.figure_spec and sl.figure_spec.assets:
            for asset in sl.figure_spec.assets:
                assert asset.png_path and Path(asset.png_path).is_file(), f"Missing PNG on slide {sl.slide_no}"
                engines_seen.add(asset.engine.value)
    assert {"chemdraw_rdkit", "cylview_3d", "origin_plot"}.issubset(engines_seen), f"Engines missing: {engines_seen}"
