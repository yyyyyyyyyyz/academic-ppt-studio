"""End-to-end tests for true 5-color chromatic harmony, 6 complex infographic layouts,
3 strongly differentiated 20-page academic template suites, and Template API routes.
"""

from __future__ import annotations

import hashlib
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
from app.figure_factory.palettes import PALETTES, _hex_hls, _hue_diff, get_palette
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


def test_five_color_chromatic_harmony_and_dual_custom_palette() -> None:
    # Monochromatic journal classics stay within their authentic tonal hue family;
    # multi-hue palettes keep chromatic separation without gray filler.
    mono_journal_ids = {"lancet", "cell", "nature", "science", "nejm", "wong"}
    for pid, pal in PALETTES.items():
        if pid == "medical_gray":
            continue
        roles = pal.slide_roles()
        accents = roles["accents"]
        assert len(accents) == 5
        assert len({c.upper() for c in accents}) == 5, f"Duplicate accent hexes in {pid}: {accents}"
        assert len(roles.get("ramp", [])) >= 5
        sats = [_hex_hls(hx)[2] for hx in accents]
        hues = [_hex_hls(hx)[0] for hx in accents]
        min_sat = 0.10 if pid in mono_journal_ids else 0.16
        assert all(s >= min_sat for s in sats), f"Found gray/low-saturation accent in {pid}: {accents} (sats={sats})"
        if pid in mono_journal_ids:
            assert roles["c1"] == pal.s1
            base_hue = _hex_hls(pal.s1)[0]
            assert all(_hue_diff(h, base_hue) <= 45.0 for h in hues[:4]), (
                f"Monochrome journal palette {pid} drifted into off-palette rainbow hues: {accents}"
            )
        else:
            max_span = max(_hue_diff(hues[i], hues[j]) for i in range(len(hues)) for j in range(i + 1, len(hues)))
            assert max_span >= 22.0, f"Expected multi-hue separation in {pid}: {accents}"

    base = get_palette("lancet")
    rot2 = get_palette("lancet__p2")
    assert rot2.slide_roles()["c1"] != base.slide_roles()["c1"]

    dual = get_palette("custom_1B6B52_D95F02")
    dual_roles = dual.slide_roles()
    assert dual.s1 == "#1B6B52"
    assert dual.alert == "#D95F02"
    assert len(dual_roles["accents"]) == 5


def test_six_complex_xiaohongshu_layouts_compile_render_and_audit(tmp_path: Path) -> None:
    complex_layouts = [
        LayoutId.bento_mosaic_grid,
        LayoutId.funnel_screening_flow,
        LayoutId.step_ladder_evolution,
        LayoutId.swimlane_roadmap_grid,
        LayoutId.fishbone_cause_matrix,
        LayoutId.concentric_target_layers,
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
            title="六套复杂信息图与五色学术配色验证",
            takeaway="Bento + 漏斗 + 柱梯 + 甘特泳道 + 鱼骨归因 + 同心靶环",
        )
    ]

    for idx, lid in enumerate(complex_layouts, start=2):
        sl = SlideSpec(
            slide_no=idx,
            slide_type=SlideType.content,
            layout_id=lid,
            header_variant="nav_tabs",
            section_name=f"模块 {idx - 1}",
            eyebrow=f"SECTION {idx - 1:02d}",
            title=f"复杂排版验证 {lid.value}",
            takeaway="五色协调配色搭配多层视觉框架建立清晰学术叙事层级",
            takeaway_badge="核心结论",
            takeaway_highlight="多维协同",
            kpis=[
                KpiItem(value="94.8%", label="选择性增益", color_token="s1"),
                KpiItem(value="3.9x", label="富集倍数", color_token="s2"),
                KpiItem(value="p<0.001", label="统计显著", color_token="alert"),
            ],
            insights=[
                InsightItem(index="01", heading="背景痛点", body="传统单维评价难以兼顾多参数权衡", highlight="瓶颈识别"),
                InsightItem(index="02", heading="精准设计", body="引入双功能模块化协同策略", highlight="结构创新"),
                InsightItem(index="03", heading="实验确证", body="体内外指标一致证实显著增益", highlight="定量证据"),
                InsightItem(index="04", heading="转化前景", body="具备向大规模放大制备明确路径", highlight="工程落地"),
            ],
            nav_sections=["立题背景|Background", "多维筛选|Screening", "机理演化|Mechanism", "总结展望|Summary"],
            active_nav_idx=(idx - 2) % 4,
            speaker_notes="复杂排版审计页。",
        )
        directed = director.direct_slide(
            sl,
            palette_id="sci_morandi_catalysis",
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
                palette_id="sci_morandi_catalysis",
            )
        slides.append(directed)

    deck = DeckSpec(
        meta=DeckMeta(
            deck_id="test_6_complex_layouts",
            deck_title="六套复杂学术信息图验证",
            palette_id="sci_morandi_catalysis",
            design_style=DesignStyle.defense_modular,
            template_pack_id=TemplatePackId.editorial_precision,
        ),
        slides=slides,
    )

    pptx_path = compile_deck_to_pptx(deck, tmp_path / "six_complex_layouts.pptx")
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


def test_five_differentiated_20page_template_packs_compile_and_audit(tmp_path: Path) -> None:
    packs = list_template_packs()
    assert len(packs) == 10
    names = [p.name for p in packs]
    assert any("典藏蓝" in n for n in names)
    assert any("菱徽极简白" in n for n in names)
    assert any("倒梯形顶栏" in n for n in names)
    assert any("胶囊页签" in n for n in names)
    assert any("拱顶侧栏" in n for n in names)

    cov_hashes = set()
    toc_hashes = set()
    div_hashes = set()
    hdr_hashes = set()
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

        # Verify rich non-repeating figure PNGs across content slides
        fig_hashes = set()
        for sl in deck.slides:
            if sl.slide_type == SlideType.content and sl.figure_spec and sl.figure_spec.assets:
                for asset in sl.figure_spec.assets:
                    if asset.png_path and Path(asset.png_path).is_file():
                        fig_hashes.add(hashlib.md5(Path(asset.png_path).read_bytes()).hexdigest())
        if pack.id not in (
            TemplatePackId.journal_spine_editorial,
            TemplatePackId.consulting_mental_models,
            TemplatePackId.bento_grid_pro,
        ):
            assert len(fig_hashes) >= 6, f"Expected >= 6 distinct figure PNGs in {pack.id.value}, got {len(fig_hashes)}"

        pptx_p = compile_deck_to_pptx(deck, tmp_path / f"{pack.id.value}_20p.pptx")
        assert pptx_p.is_file()
        report = audit_pptx(pptx_p, deck)
        assert report.passed, f"Pack {pack.id.value} audit failed: {[v.model_dump() for v in report.violations]}"
        assert report.overlap_count == 0
        assert report.out_of_bounds_count == 0

        cov_png = render_slide_preview_png(deck.slides[0], deck, tmp_path / f"{pack.id.value}_cov.png")
        toc_png = render_slide_preview_png(deck.slides[1], deck, tmp_path / f"{pack.id.value}_toc.png")
        div_png = render_slide_preview_png(deck.slides[2], deck, tmp_path / f"{pack.id.value}_div.png")
        c1_png = render_slide_preview_png(deck.slides[3], deck, tmp_path / f"{pack.id.value}_c1.png")
        cov_hashes.add(hashlib.md5(cov_png.read_bytes()).hexdigest())
        toc_hashes.add(hashlib.md5(toc_png.read_bytes()).hexdigest())
        div_hashes.add(hashlib.md5(div_png.read_bytes()).hexdigest())
        hdr_hashes.add(hashlib.md5(c1_png.read_bytes()).hexdigest())

    assert len(cov_hashes) == 10, "Each template suite must produce a distinct Cover architecture"
    assert len(toc_hashes) == 10, "Each template suite must produce a distinct TOC architecture"
    assert len(div_hashes) == 10, "Each template suite must produce a distinct Part Divider architecture"
    assert len(hdr_hashes) == 10, "Each template suite must produce distinct Content Header & layout visuals"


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
    assert len(tpls) == 10
    assert all(t["page_count"] == 20 for t in tpls)

    res_poster = client.post(
        "/api/templates/poster",
        json={"template_pack_id": "sidebar_arch_curve"},
    )
    assert res_poster.status_code == 200
    poster_body = res_poster.json()
    assert len(poster_body["left_thumbs"]) == 8
    assert len(poster_body["hero_slides"]) == 3
    assert poster_body["hero_slides"][0]["preview_url"].startswith("/api/artifacts/")

    res_prev = client.post(
        "/api/templates/preview-pack",
        json={"template_pack_id": "journal_2026_tabs"},
    )
    assert res_prev.status_code == 200
    prev_body = res_prev.json()
    assert prev_body["page_count"] == 20
    assert len(prev_body["pages"]) == 20
    assert prev_body["pages"][0]["preview_url"].startswith("/api/artifacts/")

    res_skel = client.post(
        "/api/templates/skeleton",
        json={"template_pack_id": "executive_minimal"},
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
            "palette_id": "sci_morandi_catalysis",
            "rerender_figures": False,
        },
    )
    assert res_apply.status_code == 200
    applied_deck = res_apply.json()["deck_spec"]
    assert applied_deck["meta"]["template_pack_id"] == "editorial_precision"
    assert applied_deck["meta"]["cover_template"] == "hero_band_bottom_bar"
    assert applied_deck["meta"]["palette_id"] == "sci_morandi_catalysis"
