"""Academic Studio v6.2.1 Visual Sync, 5 Refined Nav Bars & Template-to-Word Full Pipeline Suite."""

from __future__ import annotations

import io
from pathlib import Path

from fastapi.testclient import TestClient
import numpy as np
from PIL import Image, ImageDraw
from pptx import Presentation

from app import main as app_main
from app.builder.ppt_core import compile_deck_to_pptx
from app.builder.v5_layouts import get_content_region
from app.qa.slide_renderer import render_slide_preview_png
from app.qa.v5_renderer import _wrap_styled_spans
from app.schemas.deck_spec import TemplatePackId
from app.templates import build_template_skeleton_deck
from engines.plot_engine import (
    NATURE_BLUE_PINK_RAMP,
    NATURE_EDITORIAL_COLORS,
    render_chart_v6,
)

client = TestClient(app_main.app)


def test_v621_nature_editorial_default_palette_svg_and_pareto(tmp_path: Path) -> None:
    # 1. Single-series bar chart uses Blue-Pink Editorial Ramp by default + exports crisp SVG
    r_single = client.post(
        "/api/v6/charts/render",
        json={
            "chart_type": "bar_swarm_sig",
            "headers": ["Group", "Accuracy (%)"],
            "rows": [
                ["Baseline", "78.4 ± 1.9"],
                ["Dense-SOTA", "85.2 ± 1.6"],
                ["Ablation", "89.1 ± 1.4"],
                ["Ours (Full)", "94.6 ± 1.1"],
            ],
            "dpi": 200,
        },
    )
    assert r_single.status_code == 200
    d1 = r_single.json()
    assert d1["color_preset"] == "nature_editorial"
    assert d1["active_colors"][:4] == NATURE_BLUE_PINK_RAMP[:4]
    svg_resp = client.get(d1["urls"]["svg"])
    assert svg_resp.status_code == 200
    assert "<svg" in svg_resp.text.lower()

    # 2. Multi-series grouped bar uses crisp Nature Editorial palette by default
    r_multi = client.post(
        "/api/v6/charts/render",
        json={
            "chart_type": "grouped_bar",
            "headers": ["Stage", "Baseline", "Proposed", "Oracle"],
            "rows": [
                ["Stage I", "2.1 ± 0.2", "2.6 ± 0.2", "3.1 ± 0.2"],
                ["Stage II", "2.8 ± 0.3", "4.7 ± 0.4", "5.2 ± 0.3"],
                ["Stage III", "3.5 ± 0.3", "7.1 ± 0.4", "7.8 ± 0.4"],
            ],
            "dpi": 200,
        },
    )
    assert r_multi.status_code == 200
    d2 = r_multi.json()
    assert d2["color_preset"] == "nature_editorial"
    assert d2["active_colors"][:3] == NATURE_EDITORIAL_COLORS[:3]

    # 3. Pareto scatter renders cleanly without error
    out_pareto = tmp_path / "pareto.png"
    res_p = render_chart_v6(
        "pareto_scatter",
        ["Model", "Accuracy (%)", "Latency (ms)"],
        [["Baseline", "81.2", "42.6"], ["Dense-SOTA", "89.4", "36.2"], ["Ours (Sparse)", "94.6", "18.4"]],
        output_png=out_pareto,
        dpi=200,
    )
    assert out_pareto.is_file() and out_pareto.stat().st_size > 10_000
    assert res_p["color_preset"] == "nature_editorial"


def test_v621_five_distinct_refined_nav_bars_pptx_and_pil_sync(tmp_path: Path) -> None:
    expected_nav_markers = {
        TemplatePackId.editorial_precision: ("nav_tabs", "L2_nav_active_line_"),
        TemplatePackId.modular_defense: ("diamond_minimal", "L2_rail_dia_"),
        TemplatePackId.executive_minimal: ("trapezoid_hang", "L2_chamfer_badge"),
        TemplatePackId.journal_2026_tabs: ("top_tab_cards", "L2_tab_pill_"),
        TemplatePackId.sidebar_arch_curve: ("left_sidebar", "L2_sidebar_bg"),
    }

    assert get_content_region("left_sidebar").left == 1.62
    assert get_content_region("left_sidebar").width == 11.32

    header_strips = []
    for pack_id, (exp_variant, exp_shape_prefix) in expected_nav_markers.items():
        deck = build_template_skeleton_deck(
            pack_id,
            discipline="general",
            deck_id=f"v621_nav_{pack_id.value}",
            render_placeholders_dir=tmp_path / "slots",
        )
        # Verify Slide #04 (nature_grouped_bar) and #06 (kinetics_spline) persist preset + plot_data
        s4 = next(s for s in deck.slides if s.slide_no == 4)
        s6 = next(s for s in deck.slides if s.slide_no == 6)
        assert s4.header_variant == exp_variant
        assert s4.figure_spec and s4.figure_spec.assets[0].preset == "nature_grouped_bar"
        assert "categories" in (s4.figure_spec.assets[0].plot_data or {})
        assert s6.figure_spec and s6.figure_spec.assets[0].preset == "kinetics_spline"
        assert "x" in (s6.figure_spec.assets[0].plot_data or {})

        # Render Slide #04 PIL preview and inspect top/left nav uniqueness
        png_p = tmp_path / f"{pack_id.value}_s04.png"
        render_slide_preview_png(s4, deck, png_p)
        assert png_p.is_file() and png_p.stat().st_size > 20_000
        with Image.open(png_p) as im:
            arr = np.asarray(im.convert("RGB"))
            # Capture top 120px + left 220px signature
            header_strips.append((pack_id.value, arr[:120, :, :], arr[:, :220, :]))

        # Compile 1-slide PPTX for Slide #04 and verify native nav shape marker exists
        mini_deck = deck.model_copy(update={"slides": [s4]})
        pptx_p = tmp_path / f"{pack_id.value}_s04.pptx"
        compile_deck_to_pptx(mini_deck, pptx_p)
        prs = Presentation(str(pptx_p))
        shape_names = [sh.name for sh in prs.slides[0].shapes]
        assert any(n.startswith(exp_shape_prefix) for n in shape_names), (
            f"{pack_id.value} missing expected nav shape prefix {exp_shape_prefix}: {shape_names}"
        )

    # Confirm all 5 suites have unmistakably distinct nav visuals (non-zero pairwise pixel diff)
    for i in range(len(header_strips)):
        for j in range(i + 1, len(header_strips)):
            n1, top1, left1 = header_strips[i]
            n2, top2, left2 = header_strips[j]
            diff = float(np.mean(np.abs(top1.astype(float) - top2.astype(float)))) + float(
                np.mean(np.abs(left1.astype(float) - left2.astype(float)))
            )
            assert diff > 2.5, f"Suites {n1} and {n2} nav chrome look too similar (diff={diff:.2f})"


def test_v621_anti_orphan_cjk_wrapping_and_operator_glue() -> None:
    canvas = Image.new("RGB", (800, 200), (255, 255, 255))
    draw = ImageDraw.Draw(canvas)

    # 1. Operator glue: `< 2.4%` stays attached as one unit (never splits `<` and `2.4%`)
    spans_op = [("跨批次验证偏差指标严格控制于 RSD < 2.4% 范围内", None, False, "#242E3C")]
    lines_op = _wrap_styled_spans(draw, spans_op, max_w=310, eff_pt=14.0)
    plain_lines_op = ["".join(t for t, _, _, _ in ln).strip() for ln in lines_op]
    assert not any(ln.endswith("<") or ln.startswith("2.4%") for ln in plain_lines_op), (
        f"Operator split across lines: {plain_lines_op}"
    )

    # 2. CJK orphan prevention: never leaves a single lonely character on final line
    spans_cjk = [("多模态稀疏门控架构在跨基准评测中展现出优异的迁移稳健性", None, False, "#242E3C")]
    for test_w in range(260, 440, 12):
        lines_c = _wrap_styled_spans(draw, spans_cjk, max_w=test_w, eff_pt=14.0)
        if len(lines_c) >= 2:
            last_clean = "".join(t for t, _, _, _ in lines_c[-1]).strip().rstrip("。，、；：！？")
            assert len(last_clean) >= 2, f"Single CJK orphan at max_w={test_w}: {lines_c}"


def test_v621_word_pipeline_preserves_selected_template_end_to_end() -> None:
    sample_doc = (
        "# 基于异质界面调控的高稳定性催化体系研究\n\n"
        "## 1. 研究背景与核心科学问题\n"
        "传统催化体系在高电流密度下存在活性位点团聚与选择性衰减问题，亟需通过界面电子重构提升稳态性能。\n\n"
        "## 2. 定量实验对比与关键结果\n"
        "优化体系在 100 mA/cm2 工况下产率提升至 94.5%，较对照组提高 38.2%（p < 0.001），连续运行 1000 小时衰减低于 2.1%。\n"
    )
    resp = client.post(
        "/api/v6/plan",
        data={
            "scene": "defense",
            "title": "异质界面催化体系研究汇报",
            "raw_text": sample_doc,
            "palette_id": "custom_364654_8D7B68",
            "template_id": "sidebar_arch_curve",
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    spec = body["deck_spec"]
    assert spec["meta"]["template_pack_id"] == "sidebar_arch_curve"
    assert spec["meta"]["palette_id"] == "custom_364654_8D7B68"
    assert spec["meta"]["cover_template"] == "chevron_v_cut_banner"
    assert all(sl["header_variant"] == "left_sidebar" for sl in spec["slides"])

    # Downloaded PPTX strictly reflects Suite 05 (left_sidebar) arch-dome sidebar!
    pptx_resp = client.get(body["pptx_url"])
    assert pptx_resp.status_code == 200
    prs = Presentation(io.BytesIO(pptx_resp.content))
    assert len(prs.slides) >= 1
    first_names = [sh.name for sh in prs.slides[0].shapes]
    assert "L2_sidebar_bg" in first_names, f"Expected Suite 05 sidebar in exported PPTX, got: {first_names}"
