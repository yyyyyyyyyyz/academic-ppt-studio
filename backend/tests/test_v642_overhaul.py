"""Golden-path verification tests for v6.4.2 Comprehensive Visual & Engine Overhaul."""

from __future__ import annotations

import os
from pathlib import Path
import sys
import tempfile

from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "backend"))

from backend.app.main import app  # noqa: E402
from backend.engines.plot_engine import render_chart_v6  # noqa: E402


GOLDEN_REPORT_MD = """# 智能客服系统季度项目汇报

## 1. 项目背景与目标
- 传统工单人工分流耗时较长，平均首次响应延迟高达 800ms，高峰期排队明显。
- 本季度核心目标是将自动解决率提升 42%，单次调用成本压降至 0.08元 以内，用户满意度达到 90%。

## 2. 核心方案与架构升级
- 引入意图分层路由与轻量知识库检索，避免冗长上下文重复计算。
- 建立灰度发布与自动回滚机制，确保线上可用性与数据安全可控。

## 3. 性能对比数据表
| 版本 | 自动解决率 | 响应延迟 | 单次成本 | 满意度 |
| --- | --- | --- | --- | --- |
| 旧版规则引擎 | 48% | 800ms | 0.21元 | 72% |
| 检索增强 v1 | 69% | 460ms | 0.12元 | 83% |
| 分层路由 v2 | 90% | 240ms | 0.08元 | 90% |

## 4. 下一步计划
- 阶段一：完成多渠道工单灰度放量，覆盖全部标准售后场景。
- 阶段二：补齐异常意图监控看板与周度人工抽检闭环。
- 阶段三：推进语音客服接入验证与跨部门知识库协同更新。
"""

FORBIDDEN_LEAKS = [
    "清华大学",
    "林教授",
    "张明",
    "Solvent-free",
    "Mechanochem.",
    "NMR & kinetics",
    "体外动力学及体内药效学",
    "2026 Q2",
    "Variant A",
    "CUSTOM_",
    "Please feel free to criticize",
    "School of Pharmaceutical Sciences",
    "药学院计算与合成实验室",
    "（续）（续）",
    "(续) (续)",
]


def test_golden_path_zero_ai_4section_markdown_table():
    """Zero API Key -> 4-section report w/ Markdown table & numbers -> clean PPTX passing audit."""
    client = TestClient(app)
    resp = client.post(
        "/api/plan",
        json={
            "source_text": GOLDEN_REPORT_MD,
            "deck_title": "智能客服系统季度项目汇报",
            "author": "",
            "affiliation": "",
            "advisor": "",
            "date_str": "",
            "scenario": "defense",
            "target_slide_count": 0,
            "palette_id": "custom_2563EB_60A5FA",
            "discipline": "auto",
            "is_proposal": False,
            "design_style": "defense_modular",
            "cover_template": "hero_band_bottom_bar",
            "template_pack_id": "editorial_precision",
        },
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    deck = data["deck_spec"]
    slides = deck["slides"]
    content_slides = [s for s in slides if s["slide_type"] == "content"]

    # 1. All 4 real sections preserved (including section 4 下一步计划), zero forced padding/duplication
    assert len(content_slides) == 4, [s["title"] for s in content_slides]
    titles_joined = " | ".join(s["title"] for s in content_slides)
    assert "项目背景" in titles_joined
    assert "核心方案" in titles_joined
    assert "性能对比" in titles_joined
    assert "下一步计划" in titles_joined
    assert "（续）" not in titles_joined and "(续)" not in titles_joined

    # 2. Pure-text chapters must NOT get fake figures
    for s in content_slides:
        assert s.get("figure_spec") is None, f"Unexpected fake figure on slide: {s['title']}"

    # 3. Markdown pipe table parsed cleanly into native three_line_table with 3 rows x 5 cols
    table_slide = next(s for s in content_slides if "性能对比" in s["title"])
    assert table_slide["layout_id"] == "three_line_table"
    td = table_slide["table_data"]
    assert td is not None
    assert td["headers"] == ["版本", "自动解决率", "响应延迟", "单次成本", "满意度"]
    assert len(td["rows"]) == 3
    assert td["rows"][2][0] == "分层路由 v2"
    assert "0.08元" in td["rows"][2][3]

    # 4. Critical numbers preserved intact (no 42%->4, 800ms->800, 90%->9, 0.08元->0.0 slicing)
    serialized = str(deck)
    for token in ("42%", "800ms", "90%", "0.08元"):
        assert token in serialized, f"Missing intact numeric token {token} in deck_spec"

    # 5. Zero fake template contamination / hardcoded author / leaked palette ID
    for leak in FORBIDDEN_LEAKS:
        assert leak not in serialized, f"Forbidden leak found in deck_spec: {leak}"

    # 6. Build actual PPTX and inspect XML text + audit_pptx gate
    build_resp = client.post(
        "/api/build/pptx",
        json={"deck_spec": deck, "run_qa_loop": True},
    )
    assert build_resp.status_code == 200, build_resp.text
    build_data = build_resp.json()
    audit = build_data["audit_report"]
    assert audit["overlap_count"] == 0, audit.get("violations")
    assert audit["passed"] is True, audit.get("violations")

    # Verify compiled PPTX text contains real user data and zero forbidden leaks
    from pptx import Presentation

    pptx_url = build_data["pptx_url"]
    assert pptx_url.startswith("/api/artifacts/")
    dl = client.get(pptx_url)
    assert dl.status_code == 200 and len(dl.content) > 10_000
    with tempfile.NamedTemporaryFile(suffix=".pptx", delete=False) as tf:
        tf.write(dl.content)
        tmp_path = tf.name
    try:
        prs = Presentation(tmp_path)
        all_texts = []
        for sl in prs.slides:
            for shp in sl.shapes:
                if shp.has_text_frame:
                    all_texts.append(shp.text_frame.text)
                if shp.has_table:
                    for row in shp.table.rows:
                        for cell in row.cells:
                            all_texts.append(cell.text)
        joined = "\n".join(all_texts)
        for leak in FORBIDDEN_LEAKS:
            assert leak not in joined, f"Forbidden leak found inside PPTX: {leak}"
        assert "0.08元" in joined
        assert "800ms" in joined
        assert "感谢聆听" in joined
        assert "Q & A" in joined
        # TOC must never render stray ". 项目背景" dot residue
        assert "\n. 项目背景" not in joined and " . 项目背景" not in joined
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


def test_splitter_sample_caption_and_chart_tags():
    """Built-in 2x2 sample hides raw filename & tags statistical plots as 数据统计图."""
    client = TestClient(app)
    resp = client.post("/api/literature/sample", json={"discipline": "bio_life"})
    assert resp.status_code == 200, resp.text
    payload = resp.json()
    figs = payload.get("figures") or []
    assert len(figs) == 1
    assert "source_sample_composite_2x2" not in (figs[0].get("caption") or "")
    panels = figs[0].get("panels") or []
    assert len(panels) == 4
    stat_count = sum(1 for p in panels if p.get("panel_tag") == "数据统计图")
    assert stat_count >= 3, [(p.get("label"), p.get("panel_tag")) for p in panels]


def test_plot_engine_global_palette_deepest_on_hero_series():
    """In global color_preset, last/hero series (Ours) gets the darkest primary color, not Baseline."""
    with tempfile.TemporaryDirectory() as td:
        out_dir = Path(td)
        res = render_chart_v6(
            chart_type="grouped_bar",
            headers=["Metric", "Baseline", "+Sparse", "Ours"],
            rows=[["Acc", "80.1", "87.4", "94.6"], ["F1", "78.2", "85.9", "92.8"]],
            output_png=out_dir / "test_stepped.png",
            palette_id="custom_2563EB_60A5FA",
            color_preset="global",
        )
        colors = res.get("active_colors") or []
        assert len(colors) >= 3, colors

        def _luma(hx: str) -> float:
            h = hx.lstrip("#")
            r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
            return 0.299 * r + 0.587 * g + 0.114 * b

        # Baseline (first) must be noticeably lighter than Ours (last)
        assert _luma(colors[0]) > _luma(colors[-1]) + 35, f"Inverted colors: {colors}"


def test_v65_npg_palette_pure_white_canvas_and_clean_billing_copy():
    """Verify v6.5 design-system gates: NPG colors, clean Pro plans, zero internal pack footer leaks, clean SEM."""
    from engines.plot_engine import NATURE_EDITORIAL_COLORS
    from engines.stats_engine import analyze_table_stats
    from billing.redeem_codes import get_indie_pricing_config
    from app.templates import build_template_skeleton_deck
    from app.schemas.deck_spec import TemplatePackId
    from app.figure_factory.vector_mech import render_vector_mechanism

    assert {"#3C5488", "#E64B35", "#00A087", "#4DBBD5", "#F39B7F"}.issubset(set(NATURE_EDITORIAL_COLORS))

    cfg = get_indie_pricing_config()
    all_feat_text = "\n".join(f for p in cfg["plans"] for f in p["features"])
    assert "视觉自愈" not in all_feat_text
    assert ".astudio.json" not in all_feat_text
    assert "5 套经典模板 + 5 套纯白无框模板" in all_feat_text
    assert "24 种统计图表预览与标清下载" in all_feat_text

    # Stats engine must never emit blank control comparison or "+0.0%" with p < 0.001
    st = analyze_table_stats(["Group", ""], [["", "10.0"], ["A", "10.0"]])
    summary = str(st.get("summary_text") or "")
    assert "较  " not in summary
    assert "+0.0%" not in summary

    # Executive minimal pack must not leak internal shape name into slide footers or cross-discipline phrases
    with tempfile.TemporaryDirectory() as td:
        deck = build_template_skeleton_deck(
            TemplatePackId.executive_minimal,
            palette_id="custom_374151_F39B7F",
            discipline="general",
            render_placeholders_dir=Path(td),
            render_slide_nos=set(),
        )
        for sl in deck.slides:
            assert "倒梯形顶栏" not in (sl.footer_left or "")
            joined_ins = " ".join(f"{i.heading} {i.body}" for i in (sl.insights or []))
            assert "缺乏物理机理约束" not in joined_ins
            assert "多维消融拆解" not in joined_ins

        sem_png = render_vector_mechanism("social_sem", Path(td) / "sem.png", palette_id="custom_3C5488_E64B35")
        assert sem_png.exists() and sem_png.stat().st_size > 8_000


def test_v65_three_line_table_no_blank_third_column_and_clean_covers():
    """Verify #12 fallback table omits blank 3rd column and covers render pure #FFFFFF canvas (no #FAFAF8)."""
    from app.builder.ppt_core import compile_deck_to_pptx
    from app.qa.v5_cover_renderer import render_v5_cover_preview
    from app.schemas.deck_spec import (
        CoverTemplateId,
        DeckMeta,
        DeckSpec,
        KpiItem,
        LayoutId,
        SlideSpec,
        SlideType,
    )
    from PIL import Image
    from pptx import Presentation

    deck = DeckSpec(
        meta=DeckMeta(
            deck_id="t_v65_tlt",
            deck_title="纯白画布与三线表回归",
            author="",
            affiliation="",
            palette_id="custom_3C5488_E64B35",
            cover_template=CoverTemplateId.left_aligned_rounded_panel,
        ),
        slides=[
            SlideSpec(
                slide_no=1,
                slide_type=SlideType.cover,
                layout_id=LayoutId.cover,
                title="纯白画布与三线表回归",
                takeaway="零假署名与纯白底色校验",
            ),
            SlideSpec(
                slide_no=2,
                slide_type=SlideType.content,
                layout_id=LayoutId.three_line_table,
                section_name="核心指标",
                title="核心指标汇总",
                takeaway="仅有 KPI 时自动采用 2 列三线表，无空白说明列",
                kpis=[
                    KpiItem(label="自动解决率", value="90%"),
                    KpiItem(label="响应延迟", value="240ms"),
                ],
                insights=[],
                table_data=None,
            ),
        ],
    )
    with tempfile.TemporaryDirectory() as td:
        out_pptx = Path(td) / "out.pptx"
        compile_deck_to_pptx(deck, out_pptx)
        prs = Presentation(str(out_pptx))
        s2_tables = [sh.table for sh in prs.slides[1].shapes if sh.has_table]
        assert len(s2_tables) == 1
        tbl = s2_tables[0]
        assert len(tbl.columns) == 2
        assert tbl.cell(0, 0).text == "项目 / 维度"
        assert tbl.cell(0, 1).text == "核心指标"

        cov_png = render_v5_cover_preview(deck.slides[0], deck, Path(td) / "cov.png")
        assert cov_png is not None
        with Image.open(cov_png) as im:
            px = im.convert("RGB").getpixel((20, 1060))
            assert px == (255, 255, 255), f"Expected pure white cover background, got {px}"


def test_v66_scientific_markup_guards_h2_and_repairs_co2():
    """2026 H2 must NOT become H_{2}; chemical CO2/H2 still subscript; mistyped CO² repairs to CO_{2}."""
    from app.builder.xml_utils import normalize_scientific_markup

    assert "H_{2}" not in normalize_scientific_markup("2026 H2 推进计划与里程碑")
    assert "H_{2}" not in normalize_scientific_markup("FY26 H2 预算与交付节奏")
    assert "H_{2}" not in normalize_scientific_markup("H2 规划重点")

    chem = normalize_scientific_markup("电催化 CO2 还原与 H2 析出副反应")
    assert "CO_{2}" in chem and "H_{2}" in chem

    repaired = normalize_scientific_markup("CO² 捕集率 92% 且 Fe^{2+} 价态稳定")
    assert "CO_{2}" in repaired
    assert "Fe^{2+}" in repaired


def test_v66_toc_page_numbers_never_point_to_p02():
    """TOC page numbers must map to actual content/divider slides (>= 3), never P.02 TOC itself."""
    from app.builder.v5_layouts import _resolve_toc_page_numbers
    from app.schemas.deck_spec import DeckMeta, DeckSpec, LayoutId, SlideSpec, SlideType

    deck = DeckSpec(
        meta=DeckMeta(deck_id="t_v66_toc", deck_title="阶段复盘简报"),
        slides=[
            SlideSpec(slide_no=1, title="封面", slide_type=SlideType.cover, layout_id=LayoutId.cover, takeaway=""),
            SlideSpec(slide_no=2, title="目录", slide_type=SlideType.toc, layout_id=LayoutId.toc, takeaway="", toc_items=["背景目标", "关键数据", "下阶段计划"]),
            SlideSpec(slide_no=3, title="背景与目标", section_name="背景目标", slide_type=SlideType.content, layout_id=LayoutId.split_50_50, takeaway=""),
            SlideSpec(slide_no=4, title="核心指标对比", section_name="关键数据", slide_type=SlideType.content, layout_id=LayoutId.three_line_table, takeaway=""),
            SlideSpec(slide_no=5, title="2026 H2 路线图", section_name="下阶段计划", slide_type=SlideType.content, layout_id=LayoutId.full_roadmap, takeaway=""),
            SlideSpec(slide_no=6, title="致谢", slide_type=SlideType.closing, layout_id=LayoutId.closing, takeaway=""),
        ],
    )
    pages = _resolve_toc_page_numbers(deck, ["背景目标", "关键数据", "下阶段计划"])
    assert pages == [3, 4, 5], f"Expected [3, 4, 5], got {pages}"
    assert all(p >= 3 for p in pages)


def test_v66_mixed_unit_metric_bars_not_crushed_by_800ms():
    """Mixed-unit KPIs (42%, 800ms, 0.08元) must not normalize 800ms to 1.0 and crush smaller metrics."""
    from app.builder.v5_layouts import extract_visual_metric_bars
    from app.schemas.deck_spec import KpiItem, LayoutId, SlideSpec, SlideType

    spec = SlideSpec(
        slide_no=3,
        slide_type=SlideType.content,
        layout_id=LayoutId.split_50_50,
        title="性能与成本对比",
        takeaway="",
        kpis=[
            KpiItem(label="效率提升", value="42%"),
            KpiItem(label="P95 延迟", value="800ms"),
            KpiItem(label="单次成本", value="0.08元"),
        ],
    )
    bars = extract_visual_metric_bars(spec)
    assert len(bars) == 3
    by_lbl = {lbl: frac for lbl, _, frac in bars}
    assert abs(by_lbl["效率提升"] - 0.42) < 0.02
    assert by_lbl["P95 延迟"] < 0.85, f"800ms should not hit 1.0 bar width: {bars}"
    assert by_lbl["单次成本"] >= 0.30, f"0.08元 should not be crushed to floor: {bars}"


def test_v66_incremental_non_academic_template_and_restored_5_classic_packs():
    """Verify original 5 20-page classic packs are intact (clean footer) + incremental project_brief loads its own blueprint."""
    from app.schemas.deck_spec import DesignStyle, TemplatePackId
    from app.templates import build_incremental_template_deck, build_template_skeleton_deck, list_template_packs

    packs = list_template_packs()
    assert len(packs) == 10
    by_id = {p.id: p for p in packs}
    assert "倒梯形顶栏" in by_id[TemplatePackId.executive_minimal].name
    for pid in (
        TemplatePackId.editorial_precision,
        TemplatePackId.modular_defense,
        TemplatePackId.executive_minimal,
        TemplatePackId.journal_2026_tabs,
        TemplatePackId.sidebar_arch_curve,
    ):
        d = build_template_skeleton_deck(pid, render_slide_nos=set())
        assert len(d.slides) == 20, f"{pid} expected 20 slides, got {len(d.slides)}"
        for sp in d.slides:
            fl = (sp.footer_left or "")
            assert "倒梯形顶栏" not in fl, f"Pack name leaked into footer_left: {fl}"
            assert "前沿学术成果专题报告" not in (sp.title or "")

    pb = build_incremental_template_deck("project_brief")
    assert len(pb.slides) >= 10
    assert pb.meta.deck_title == "Q4 重点项目交付与阶段复盘简报"
    assert pb.meta.design_style == DesignStyle.zero_fill_frameless
    assert "前沿学术成果专题报告" not in pb.meta.deck_title


def test_v66_swiss_pure_white_cover_has_no_black_banner_occlusion():
    """Near-black primary palette (custom_0F0F0F_E64B35) must render pure white cover band (no black slab)."""
    from PIL import Image
    from app.qa.v5_cover_renderer import render_v5_cover_preview
    from app.schemas.deck_spec import DeckMeta, DeckSpec, DesignStyle, LayoutId, SlideSpec, SlideType

    deck = DeckSpec(
        meta=DeckMeta(
            deck_id="t_v66_cov",
            deck_title="Q4 重点项目复盘与推进计划",
            deck_subtitle="",
            author="",
            affiliation="",
            palette_id="custom_0F0F0F_E64B35",
            design_style=DesignStyle.zero_fill_frameless,
        ),
        slides=[
            SlideSpec(slide_no=1, title="Q4 重点项目复盘与推进计划", slide_type=SlideType.cover, layout_id=LayoutId.cover, takeaway=""),
        ],
    )
    with tempfile.TemporaryDirectory() as td:
        cov_png = render_v5_cover_preview(deck.slides[0], deck, Path(td) / "swiss_cov.png")
        assert cov_png is not None
        with Image.open(cov_png) as im:
            rgb = im.convert("RGB")
            assert rgb.getpixel((20, 220)) == (255, 255, 255), f"Black banner leaked at (20,220): {rgb.getpixel((20,220))}"
            assert rgb.getpixel((20, 1060)) == (255, 255, 255), f"Expected white bottom at (20,1060): {rgb.getpixel((20,1060))}"


def test_v662_classic_5_packs_4chapter_nav_monotonic_order_and_no_buzzwords():
    """All 5 classic 20p packs must use 4-chapter nav aligned w/ TOC, monotonic 1.x->4.x order, and clean copy."""
    from app.schemas.deck_spec import LayoutId, SlideType, TemplatePackId
    from app.templates import build_template_skeleton_deck

    for pid in (
        TemplatePackId.editorial_precision,
        TemplatePackId.modular_defense,
        TemplatePackId.executive_minimal,
        TemplatePackId.journal_2026_tabs,
        TemplatePackId.sidebar_arch_curve,
    ):
        d = build_template_skeleton_deck(pid, render_slide_nos=set())
        assert len(d.slides) == 20
        content_sls = [s for s in d.slides if s.slide_type == SlideType.content]
        assert len(content_sls) == 13
        # Strictly 4 nav chapters matching #02 TOC
        for cs in content_sls:
            assert len(cs.nav_sections) == 4, f"{pid} slide {cs.slide_no} has {len(cs.nav_sections)} nav tabs"
            assert 0 <= cs.active_nav_idx <= 3
        # Monotonic order: Part 1 (1.1-1.3) never contains 实验结果 or 甘特/进度; Part 2 (2.1) never contains 研究背景
        p1_titles = " ".join(s.title for s in content_sls[:3])
        assert "实验结果" not in p1_titles and "甘特" not in p1_titles and "进度安排" not in p1_titles
        assert "研究背景" not in content_sls[3].title
        assert content_sls[11].layout_id == LayoutId.pdf_gantt_5yr_matrix, f"{pid} Gantt should be at 4.2 (idx 11)"

        blob = d.model_dump_json()
        for bad in ("3.8x", "3.8 倍", "0.994", "3.2x", "-34.2%", "研究生学术研究与创新中心"):
            assert bad not in blob, f"Forbidden placeholder {bad!r} found in {pid}"


def test_v662_02_diamond_cover_and_unified_thu_crest_on_cover_and_toc():
    """02 modular_defense cover must emit diamond shapes, and THU university crest/name must match on cover & TOC."""
    from pptx import Presentation
    from app.builder.ppt_core import compile_deck_to_pptx
    from app.qa.v5_cover_renderer import render_v5_cover_preview
    from app.qa.v5_renderer import render_v5_toc_preview
    from app.schemas.deck_spec import TemplatePackId
    from app.templates import build_template_skeleton_deck

    deck = build_template_skeleton_deck(TemplatePackId.modular_defense, render_slide_nos=set())
    deck.meta.university_zh = "清华大学"
    deck.meta.affiliation = "清华大学"
    deck.meta.monogram = "THU"

    with tempfile.TemporaryDirectory() as td:
        out_pptx = Path(td) / "mod.pptx"
        compile_deck_to_pptx(deck, out_pptx)
        prs = Presentation(str(out_pptx))
        s1_names = {sh.name for sh in prs.slides[0].shapes}
        assert "L2_cov_dia_solid" in s1_names and "L2_cov_dia_ring" in s1_names
        s2_texts = "\n".join(sh.text_frame.text for sh in prs.slides[1].shapes if sh.has_text_frame)
        assert "清华大学" in s2_texts and "THU" in s2_texts
        assert "AC" not in s2_texts

        c02 = render_v5_cover_preview(deck.slides[0], deck, Path(td) / "c02.png")
        t02 = render_v5_toc_preview(deck.slides[1], deck, Path(td) / "t02.png")
        assert c02 and c02.stat().st_size > 10000
        assert t02 and t02.stat().st_size > 10000


def test_v662_fast_apply_three_line_focus_and_chart_render_cache():
    """fast_preview=True applies three_line_focus quickly & /api/v6/charts/render caches deterministic requests."""
    client = TestClient(app)
    sk = client.post(
        "/api/templates/skeleton",
        json={"template_pack_id": "editorial_precision", "discipline": "general"},
    )
    assert sk.status_code == 200
    ds = sk.json()["deck_spec"]

    ap = client.post(
        "/api/templates/apply",
        json={
            "deck_spec": ds,
            "template_pack_id": "executive_minimal",
            "palette_id": "custom_374151_E64B35",
            "design_style": "zero_fill_frameless",
            "cover_template": "top_bottom_bands_framed",
            "rerender_figures": False,
            "fast_preview": True,
            "active_slide_no": 4,
            "template_variant": "three_line_focus",
        },
    )
    assert ap.status_code == 200
    ap_json = ap.json()
    assert set(ap_json["artifact_urls"].keys()) == {"slide_01", "slide_04"}
    assert ap_json["deck_spec"]["meta"]["design_style"] == "zero_fill_frameless"
    assert any(s["layout_id"] == "three_line_table" for s in ap_json["deck_spec"]["slides"] if s["slide_type"] == "content")

    req_chart = {
        "chart_type": "bar_swarm_sig",
        "headers": ["Ctrl", "Treat"],
        "rows": [["10.0 ± 1.0", "18.5 ± 1.2"], ["10.5 ± 0.9", "19.1 ± 1.1"]],
        "palette_id": "npg_classic",
        "color_preset": "nature_editorial",
        "sig_mode": "cld",
        "dpi": 180,
    }
    r1 = client.post("/api/v6/charts/render", json=req_chart)
    r2 = client.post("/api/v6/charts/render", json=req_chart)
    assert r1.status_code == 200 and r2.status_code == 200
    assert r1.json()["run_id"].startswith("cache_")
    assert r1.json()["run_id"] == r2.json()["run_id"]


def test_v662_step_drop_inset_chart_layout():
    """_plot_nature_step_drop_zoom separates inset zoom axes & -72.0% label from main chart bars."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from app.figure_factory.origin_engine import _plot_nature_step_drop_zoom
    from app.figure_factory.palettes import get_palette

    fig = plt.figure(figsize=(6.2, 4.0), dpi=180)
    try:
        _plot_nature_step_drop_zoom(
            fig,
            get_palette("npg_classic"),
            {
                "categories": ["Raw", "Ablation 1", "Ablation 2", "Ablation 3", "Opt A", "Opt B"],
                "values": [41.0, 32.5, 13.7, 5.9, 0.50, 0.14],
                "drops": [],
            },
        )
        assert len(fig.axes) == 2
        main_texts = [t.get_text() for t in fig.axes[0].texts]
        inset_texts = [t.get_text() for t in fig.axes[1].texts]
        assert "-57.8%" in main_texts
        assert "-72.0%" not in main_texts
        assert "-72.0%" in inset_texts
        inset_bbox = fig.axes[1].get_position()
        assert inset_bbox.x0 >= 0.60
    finally:
        plt.close(fig)
