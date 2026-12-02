"""Academic Studio v6.0 Full-Stack Acceptance Test Suite.

Verifies every item in Section 7 of Antigravity+Complete+Spec+V6.md:
1. Headingless flat-text extraction + VIRTUAL_TBL implicit numeric comparison mining
2. Four scientific paradigms auto-detection + exclusive components + 4 showcase plates
3. Three-agent adversarial planning + strict DeckSpecV6 schema + zero adjacent duplicate layouts
4. Deterministic statistical engine (normality, Levene, Welch t, Mann-Whitney, ANOVA, Kruskal, Grubbs/IQR, 4PL IC50, OLS)
5. 24-morphology chart recommender + plot renderer (ACADEMIC_RC + place_significance_brackets) + multi-format export + .xlsx parser
6. Deep Figure Washer Pro (dark fluorescence enhancement + Scale bar preservation + >=14pt bilingual overlays + EMU write-back)
7. Dual-channel Chart Reconstructor (pixel bar tracker -> Engine 2 table)
8. Exact 6-layout PPTX compiler (Section 6.2/6.4) + 3-round Visual Self-Healing loop
9. FastAPI v6 routes, SSE streaming & Indie Monetization daily anti-abuse rate limits
"""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image
from pptx import Presentation

from app.billing import BillingError, BillingStore
from app.main import app
from billing.redeem_codes import RedeemCodeManager, get_indie_pricing_config
from engines.chart_recommender import CHART_CATALOG_V6, recommend_charts_for_table
from engines.chart_reconstructor import reconstruct_chart_data
from engines.figure_washer_pro import wash_figure_pro
from engines.paradigm_components import render_paradigm_component_png
from engines.plot_engine import export_single_slide_chart_pptx, render_chart_v6
from engines.stats_engine import analyze_table_stats, detect_outliers, fit_4pl_dose_response, fit_ols_with_ci
from parsers.docx_extractor import extract_from_plain_text, parse_tabular_file
from planner.layout_router import V6_LAYOUT_IDS, route_slide_layout, should_promote_table_to_chart
from planner.multi_agent_planner import FigureAssetV6, OverlayTextboxV6, plan_deck_v6
from planner.paradigm_detector import PARADIGM_IDS, detect_paradigm
from planner.semantic_atomizer import atomize_document
from qa.visual_self_heal import audit_v6_pptx, run_visual_self_heal
from renderer.pptx_compiler import compile_deck_v6_to_pptx, compute_overlay_emu_rect


def test_headingless_flat_text_atomization_virtual_table_and_self_heal(tmp_path: Path):
    raw_notes = (
        "传统稀疏检索在长篇科研论文问答中召回率不足且显存占用过高。"
        "针对该瓶颈我们提出动态门控注意力压缩框架以降低计算复杂度。"
        "在多组盲测对比实验中，对照组Ctrl准确率 61.2 ± 2.8%，基线模型Base准确率 74.5 ± 2.2%，"
        "消融模型Ablation准确率 83.4 ± 1.9%，本研究完整方案Ours准确率达到 94.8 ± 1.1%（p < 0.001）。"
        "下一步计划补充跨语言长尾泛化评测并完善开源推理部署。"
    )
    doc = extract_from_plain_text(raw_notes)
    assert doc.flat_text_mode is True

    atom_res = atomize_document(doc)
    assert len(atom_res.atoms) >= 3
    assert len(atom_res.virtual_tables) >= 1
    vt = atom_res.virtual_tables[0]
    assert vt.source_kind == "VIRTUAL_TBL"
    assert len(vt.rows) >= 3

    deck_v6 = plan_deck_v6(doc, scene="defense")
    assert deck_v6.schema_version == "6.0"
    assert deck_v6.paradigm == "cs_eng"
    assert len(deck_v6.slides) >= 5

    # Strict adjacent layout non-repetition & speaker_notes reviewer_qa
    for i in range(1, len(deck_v6.slides)):
        assert deck_v6.slides[i].layout_id != deck_v6.slides[i - 1].layout_id
    for sp in deck_v6.slides:
        assert len(sp.action_title) <= 42
        assert len(sp.bullets) <= 3
        assert len(sp.speaker_notes.reviewer_qa) == 2

    heal = run_visual_self_heal(deck_v6, tmp_path / "heal_run", max_rounds=3)
    assert heal["audit"]["passed"] is True
    assert heal["audit"]["min_font_pt"] >= 14.0
    assert heal["audit"]["missing_ea_runs"] == 0
    assert heal["audit"]["oob_count"] == 0
    assert Path(heal["pptx_path"]).is_file()


def test_four_paradigm_auto_detection_and_exclusive_components(tmp_path: Path):
    samples = {
        "life_med": "单细胞转录组测序与共聚焦荧光显微镜切片证实肿瘤微环境 CD8+ T 细胞耗竭逆转，患者无进展生存期显著延长。",
        "chem_mat": "钯配体催化芳基卤代物偶联反应产率 94.5%，XPS 与 DFT 吸附能垒证实异质结界面活性位点，SMILES: c1ccccc1。",
        "cs_eng": "基于稀疏 Transformer 注意力的多模态大模型在 SOTA 基准消融实验中提升精度并降低 GPU 推理延迟。",
        "econ_soc": "基于面板数据双重差分 DID 与工具变量 2SLS 回归检验政策冲击对企业全要素生产率 TFP 的中介效应与异质性。",
    }
    for expected_pid, txt in samples.items():
        prof, conf = detect_paradigm(txt)
        assert prof.id == expected_pid, f"Expected {expected_pid}, got {prof.id} ({conf})"
        out_png = tmp_path / f"comp_{expected_pid}.png"
        res = render_paradigm_component_png(expected_pid, out_png, palette_id=prof.default_palette_id)
        assert out_png.is_file() and out_png.stat().st_size > 4000
        assert res["component"] == prof.exclusive_component


def test_deterministic_stats_engine_outliers_4pl_and_ols():
    # Raw replicate table with obvious outlier
    headers = ["Group", "Response"]
    rows = [
        ["Ctrl", "40.2"], ["Ctrl", "42.1"], ["Ctrl", "41.5"], ["Ctrl", "39.8"], ["Ctrl", "43.0"],
        ["Treated", "88.5"], ["Treated", "90.1"], ["Treated", "89.4"], ["Treated", "91.2"], ["Treated", "90.5"], ["Treated", "22.0"],
    ]
    rep = analyze_table_stats(headers, rows)
    assert rep["mode"] == "raw_replicates"
    assert rep["omnibus_p"] < 0.05
    assert len(rep["outliers"]) >= 1
    assert any(o["value"] == 22.0 for o in rep["outliers"])

    # 4PL IC50 fit
    fit = fit_4pl_dose_response([-2.0, -1.0, 0.0, 0.5, 1.0, 2.0], [99.0, 96.5, 82.0, 54.0, 20.0, 3.5])
    assert 0.2 <= fit["log_ic50"] <= 0.9
    assert fit["r2"] > 0.97

    # OLS fit
    ols = fit_ols_with_ci([1, 2, 3, 4, 5], [2.1, 4.0, 6.2, 7.9, 10.1])
    assert abs(ols["slope"] - 2.0) < 0.15
    assert ols["r2"] > 0.99


def test_24_chart_recommender_renderer_xlsx_and_native_pptx(tmp_path: Path):
    assert len(CHART_CATALOG_V6) == 24
    # Negative values should disable donut_journal & stacked_bar
    rec_neg = recommend_charts_for_table(["Factor", "Beta"], [["X1", "-0.42"], ["X2", "0.85"], ["X3", "-0.12"]])
    by_id = {c["id"]: c for c in rec_neg["charts"]}
    assert by_id["donut_journal"]["valid"] is False
    assert by_id["coef_forest"]["valid"] is True

    # Multi-format render across diverse morphologies
    headers = ["Group", "Accuracy (%)", "Latency (ms)"]
    rows = [["Ctrl", "62.4 ± 2.8", "42.0"], ["Base", "78.5 ± 2.1", "31.5"], ["Ours", "94.6 ± 1.2", "18.4"]]
    for cid in ("bar_swarm_sig", "raincloud_plot", "dual_y_axis", "pareto_scatter", "heatmap_corr", "donut_journal"):
        out_png = tmp_path / f"{cid}.png"
        out_svg = tmp_path / f"{cid}.svg"
        out_pdf = tmp_path / f"{cid}.pdf"
        out_csv = tmp_path / f"{cid}.csv"
        res = render_chart_v6(
            cid, headers, rows, output_png=out_png, dpi=150, output_svg=out_svg, output_pdf=out_pdf, output_csv=out_csv
        )
        assert out_png.stat().st_size > 4000
        assert "<svg" in out_svg.read_text(encoding="utf-8", errors="ignore")[:500]
        assert out_pdf.stat().st_size > 2000
        assert out_csv.is_file()
        assert res["stats"]["bound_metrics"]["best_group"] == "Ours"

    # Native editable single-slide PPTX export
    pptx_p = tmp_path / "native_chart.pptx"
    export_single_slide_chart_pptx("grouped_bar", headers, rows, output_pptx=pptx_p, native_chart_mode=True)
    prs = Presentation(str(pptx_p))
    assert any(shp.has_chart for shp in prs.slides[0].shapes)

    # Zero-dep .xlsx parsing verification
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr(
            "xl/sharedStrings.xml",
            '<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><si><t>Group</t></si><si><t>Score</t></si><si><t>Ctrl</t></si><si><t>Ours</t></si></sst>',
        )
        zf.writestr(
            "xl/worksheets/sheet1.xml",
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'
            '<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c></row>'
            '<row r="2"><c r="A2" t="s"><v>2</v></c><c r="B2"><v>65.5</v></c></row>'
            '<row r="3"><c r="A3" t="s"><v>3</v></c><c r="B3"><v>93.2</v></c></row>'
            "</sheetData></worksheet>",
        )
    tbl = parse_tabular_file(filename="demo.xlsx", file_bytes=buf.getvalue())
    assert tbl.headers == ["Group", "Score"]
    assert tbl.rows == [["Ctrl", "65.5"], ["Ours", "93.2"]]


def test_deep_washer_scalebar_protection_overlay_emu_and_chart_reconstructor(tmp_path: Path):
    # 1. Dark fluorescence micrograph with 20 um Scale bar
    raw_fl = tmp_path / "dark_fl.png"
    washed_fl = tmp_path / "washed_fl.png"
    render_paradigm_component_png("life_med", raw_fl)
    w_res = wash_figure_pro(raw_fl, washed_fl, paradigm="life_med", scalebar_label="20 µm", protect_scalebar=True, fluorescence_enhance=True, upscale_factor=2)
    assert w_res["is_dark_microscopy"] is True
    assert w_res["scalebar_protected"] is True
    assert w_res["washed_w_px"] > w_res["orig_w_px"]
    for ov in w_res["overlay_textboxes"]:
        assert ov["font_pt"] >= 14.0

    # Verify exact Section 6.4 EMU overlay write-back stays strictly within slide bounds
    tl, tt, tw, th = compute_overlay_emu_rect(0.60, 1.58, 7.50, 4.85, 960, 640, w_res["overlay_textboxes"][0])
    assert 0.5 <= tl <= 12.5 and 1.5 <= tt <= 6.8 and tw >= 0.8 and th >= 0.35

    # Verify washed asset + overlays compile cleanly into native PPTX L3 textboxes
    doc = extract_from_plain_text("肿瘤微环境单细胞测序结果显示 CD8+ T 细胞显著激活，对照组 24.5%，低剂量 48.2%，高剂量 86.4%。")
    deck_v6 = plan_deck_v6(doc, scene="defense")
    deck_v6.slides[2].figure_assets = [
        FigureAssetV6(
            asset_id="WASH_01",
            image_path=str(washed_fl),
            img_w_px=w_res["washed_w_px"],
            img_h_px=w_res["washed_h_px"],
            caption="荧光洗图重标",
            washed=True,
            scalebar_protected=True,
            overlay_textboxes=[OverlayTextboxV6(**ov) for ov in w_res["overlay_textboxes"]],
        )
    ]
    pptx_out = tmp_path / "washed_deck.pptx"
    compile_deck_v6_to_pptx(deck_v6, pptx_out, assets_dir=tmp_path / "assets")
    audit = audit_v6_pptx(pptx_out, deck_v6)
    assert audit["passed"] is True

    # 2. Chart Reconstructor on a rendered bar plot
    bar_png = tmp_path / "bar_src.png"
    render_chart_v6("bar_swarm_sig", ["Group", "Val"], [["A", "30"], ["B", "60"], ["C", "90"]], output_png=bar_png, dpi=150)
    recon = reconstruct_chart_data(bar_png, y_min=0.0, y_max=100.0)
    assert len(recon["rows"]) >= 2
    assert recon["channel_used"] == "pixel_tracker_cpu"


def test_v6_fastapi_routes_sse_stream_and_indie_billing_limits(tmp_path: Path):
    client = TestClient(app)

    r_meta = client.get("/api/v6/paradigms")
    assert r_meta.status_code == 200
    body = r_meta.json()
    assert len(body["paradigms"]) == 4
    assert len(body["scenes"]) == 4
    assert len(body["chart_catalog"]) == 24
    assert len(body["pricing"]["plans"]) == 3

    r_show = client.get("/api/v6/showcase/paradigms")
    assert r_show.status_code == 200
    assert len(r_show.json()["plates"]) == 4

    # SSE streaming test with headingless raw text
    r_sse = client.post(
        "/api/v6/plan/stream",
        data={
            "scene": "group_meeting",
            "raw_text": "对照组收率 42.0 ± 2.1%，催化剂A收率 68.5 ± 1.8%，最优配体L2收率 94.5 ± 1.2%，动力学验证稳定。",
        },
    )
    assert r_sse.status_code == 200
    assert "event: progress" in r_sse.text
    assert "event: done" in r_sse.text

    # Indie 30-day pass daily anti-abuse quota enforcement
    store = BillingStore(tmp_path / "v6_billing.db")
    mgr = RedeemCodeManager(store)
    pass_codes = mgr.batch_generate_for_tier("pass_30d", count=1)
    code = pass_codes[0]["code"]
    assert code.startswith("PASS-")
    cap = get_indie_pricing_config()["daily_limits"]["full_deck"]
    for _ in range(cap):
        mgr.check_and_consume_v6(code, action="v6_full_deck")
    hit_limit = False
    try:
        mgr.check_and_consume_v6(code, action="v6_full_deck")
    except BillingError as exc:
        hit_limit = exc.reason == "daily_limit"
    assert hit_limit is True
