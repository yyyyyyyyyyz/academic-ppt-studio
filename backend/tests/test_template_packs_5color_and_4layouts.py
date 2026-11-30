"""End-to-end tests for 5-color primary rotation, 4 new Xiaohongshu layouts,
and 3 complete 20-page academic template packs + API routes.
"""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import app.main as main_mod
from app.agents.art_director_agent import ArtDirectorAgent
from app.builder.ppt_core import compile_deck_to_pptx
from app.config import Settings
from app.figure_factory.factory import ScientificFigureFactory
from app.figure_factory.palettes import PALETTES, get_palette
from app.qa.audit_pptx import audit_pptx
from app.qa.slide_renderer import render_slide_preview_png
from app.schemas.deck_spec import (
    DeckMeta,
    DeckSpec,
    DesignStyle,
    InsightItem,
    KpiItem,
    LayoutId,
    SlideSpec,
    SlideType,
    TemplatePackId,
)
from app.templates import build_template_skeleton_deck, list_template_packs


def test_five_color_primary_rotation_and_dual_custom_palette() -> None:
    base = get_palette("lancet")
    rot2 = get_palette("lancet__p2")
    roles_base = base.slide_roles()
    roles_rot2 = rot2.slide_roles()

    assert len(roles_base["accents"]) == 5
    assert roles_rot2["c1"] != roles_base["c1"]
    assert len({c.upper() for c in roles_rot2["accents"]}) == 5

    dual = get_palette("custom_1B6B52_D95F02")
    dual_roles = dual.slide_roles()
    assert dual.s1 == "#1B6B52"
    assert dual.alert == "#D95F02"
    assert len(dual_roles["accents"]) == 5
    assert dual_roles["alert"] == "#D95F02" or dual_roles["alert"].startswith("#")
    assert len(PALETTES) == 15


def test_four_new_xiaohongshu_layouts_compile_render_and_audit(tmp_path: Path) -> None:
    new_layouts = [
        LayoutId.bento_mosaic_grid,
        LayoutId.funnel_screening_flow,
        LayoutId.step_ladder_evolution,
        LayoutId.swimlane_roadmap_grid,
    ]
    director = ArtDirectorAgent()
    factory = ScientificFigureFactory(settings=Settings())

    slides = [
        SlideSpec(
            slide_no=1,
            slide_type=SlideType.cover,
            layout_id=LayoutId.cover,
            section_name="封面",
            eyebrow="DEFENSE",
            title="全新复杂排版与 5 色配色验证",
            takeaway="Bento + 漏斗 + 阶梯 + 泳道四套信息图骨架",
        )
    ]

    for idx, lid in enumerate(new_layouts, start=2):
        sl = SlideSpec(
            slide_no=idx,
            slide_type=SlideType.content,
            layout_id=lid,
            header_variant="nav_tabs",
            section_name=f"模块 {idx - 1}",
            eyebrow=f"SECTION {idx - 1:02d}",
            title=f"复杂学术排版实证 {lid.value}",
            takeaway="通过多色卡片分级与清晰留白建立高可读学术信息层次",
            takeaway_badge="核心结论",
            takeaway_highlight="结构跃迁",
            kpis=[
                KpiItem(label="选择性", value="94.8%", color_token="s1"),
                KpiItem(label="富集倍", value="3.9x", color_token="s2"),
                KpiItem(label="显著性", value="p<0.001", color_token="alert"),
            ],
            insights=[
                InsightItem(index="01", heading="背景痛点", body="传统单维评价难以兼顾多参数权衡。", highlight="瓶颈"),
                InsightItem(index="02", heading="精准设计", body="引入双功能模块化协同策略提升稳定性。", highlight="创新"),
                InsightItem(index="03", heading="实验确证", body="体内外指标一致证明显著生物学增益。", highlight="证据"),
                InsightItem(index="04", heading="转化前景", body="具备向大规模工程放大制备的明确路径。", highlight="展望"),
            ],
            nav_sections=["立题背景|Background", "多维筛选|Screening", "机理演化|Mechanism", "总结展望|Summary"],
            active_nav_idx=(idx - 2) % 4,
            speaker_notes="复杂排版测试页。",
        )
        # Keep chosen layout explicit while letting ArtDirector build figure_spec & layout defaults
        directed = director.direct_slide(
            sl,
            palette_id="sci_angew_blue_orange",
            is_proposal=False,
            content_index=idx - 2,
            design_style=DesignStyle.defense_modular,
            visual_plan={"layout_id": lid.value},
        )
        directed.layout_id = lid
        director._populate_v5_defaults(directed, is_proposal=False)
        if directed.figure_spec:
            factory.render_figure_spec(
                directed.figure_spec,
                output_dir=tmp_path / f"figs_{idx:02d}",
                palette_id="sci_angew_blue_orange",
            )
        slides.append(directed)

    deck = DeckSpec(
        meta=DeckMeta(
            deck_id="test_4_new_layouts",
            deck_title="四套复杂学术信息图测试",
            palette_id="sci_angew_blue_orange",
            design_style=DesignStyle.defense_modular,
            template_pack_id=TemplatePackId.editorial_precision,
        ),
        slides=slides,
    )

    pptx_path = compile_deck_to_pptx(deck, tmp_path / "four_new_layouts.pptx")
    assert pptx_path.is_file()

    report = audit_pptx(pptx_path, deck)
    assert report.passed, f"Audit failed: {[v.model_dump() for v in report.violations]}"
    assert report.overlap_count == 0
    assert report.out_of_bounds_count == 0
    assert report.min_any_pt_observed >= 13.5

    for sl in slides[1:]:
        png_p = render_slide_preview_png(sl, deck, tmp_path / f"preview_{sl.layout_id.value}.png")
        img = Image.open(png_p)
        assert img.size == (1920, 1080)


def test_three_20page_template_packs_compile_and_audit(tmp_path: Path) -> None:
    packs = list_template_packs()
    assert len(packs) == 3

    for pack in packs:
        deck = build_template_skeleton_deck(
            pack.id,
            render_placeholders_dir=tmp_path / "slot_cache" / pack.id.value,
        )
        assert len(deck.slides) == 20
        assert deck.slides[0].slide_type == SlideType.cover
        assert deck.slides[1].slide_type == SlideType.toc
        assert deck.slides[-1].slide_type == SlideType.closing
        assert deck.meta.template_pack_id == pack.id

        pptx_p = compile_deck_to_pptx(deck, tmp_path / f"{pack.id.value}_20p.pptx")
        assert pptx_p.is_file()
        report = audit_pptx(pptx_p, deck)
        assert report.passed, f"Pack {pack.id.value} audit failed: {[v.model_dump() for v in report.violations]}"
        assert report.overlap_count == 0
        assert report.out_of_bounds_count == 0


def test_template_gallery_and_apply_endpoints(tmp_path: Path, monkeypatch) -> None:
    test_settings = Settings(
        artifacts_root=tmp_path / "artifacts",
        decks_root=tmp_path / "artifacts" / "decks",
        gallery_root=tmp_path / "artifacts" / "archetype_gallery",
        demo_deck_root=tmp_path / "artifacts" / "demo_deck",
    )
    monkeypatch.setattr(main_mod, "settings", test_settings)
    client = TestClient(main_mod.app)

    res_list = client.get("/api/templates")
    assert res_list.status_code == 200
    tpls = res_list.json()["templates"]
    assert len(tpls) == 3
    assert all(t["page_count"] == 20 for t in tpls)

    res_prev = client.post(
        "/api/templates/preview-pack",
        json={"template_pack_id": "modular_defense", "palette_id": "lancet__p1"},
    )
    assert res_prev.status_code == 200
    prev_body = res_prev.json()
    assert prev_body["page_count"] == 20
    assert len(prev_body["pages"]) == 20
    assert prev_body["pages"][0]["preview_url"].startswith("/api/artifacts/")

    res_skel = client.post(
        "/api/templates/skeleton",
        json={"template_pack_id": "executive_minimal", "palette_id": "custom_1B6B52_D95F02"},
    )
    assert res_skel.status_code == 200
    skel_body = res_skel.json()
    deck_spec = skel_body["deck_spec"]
    assert len(deck_spec["slides"]) == 20
    assert deck_spec["meta"]["template_pack_id"] == "executive_minimal"

    res_apply = client.post(
        "/api/templates/apply",
        json={
            "deck_spec": deck_spec,
            "template_pack_id": "editorial_precision",
            "palette_id": "sci_angew_blue_orange",
            "rerender_figures": False,
        },
    )
    assert res_apply.status_code == 200
    applied_deck = res_apply.json()["deck_spec"]
    assert applied_deck["meta"]["template_pack_id"] == "editorial_precision"
    assert applied_deck["meta"]["cover_template"] == "hero_band_bottom_bar"
    assert applied_deck["meta"]["palette_id"] == "sci_angew_blue_orange"
