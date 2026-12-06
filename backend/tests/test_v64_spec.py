"""Comprehensive Regression Suite for Academic Studio v6.4 Spec."""

from __future__ import annotations

import base64
import dataclasses
import io
import json
import os
import sys
from pathlib import Path

os.environ["LLM_PROVIDER_MODE"] = "local"
os.environ["FIGURE_PROVIDER_MODE"] = "local"

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from docx import Document
from fastapi.testclient import TestClient
from PIL import Image
from pptx import Presentation
from pptx.oxml.ns import qn

import app.main as main_mod
import app.v6_router as v6_mod
from app.builder.academic_extras import detect_best_cell_indices, render_latex_mathtext_png_bytes
from app.builder.ppt_core import compile_deck_to_pptx
from app.builder.xml_utils import parse_markup_segments
from app.config import Settings
from app.figure_factory.literature_splitter import segment_composite_figure
from app.qa.audit_pptx import audit_pptx
from app.qa.slide_renderer import render_slide_preview_png
from app.schemas.deck_spec import (
    CoverTemplateId,
    DeckMeta,
    DeckSpec,
    DesignStyle,
    EngineType,
    FigureAsset,
    FigureBoxIn,
    FigureSpec,
    InsightItem,
    LayoutId,
    SlideSpec,
    SlideType,
    TableData,
    TemplatePackId,
)
from docker_entrypoint import ensure_sample_literature_composite


def _make_png_file(path: Path, w: int = 360, h: int = 240, rgb=(46, 71, 93)) -> Path:
    im = Image.new("RGBA", (w, h), (*rgb, 255))
    im.save(path, format="PNG")
    return path


def _make_png_data_url(w: int = 120, h: int = 120, rgba=(46, 71, 93, 255)) -> str:
    im = Image.new("RGBA", (w, h), rgba)
    bio = io.BytesIO()
    im.save(bio, format="PNG")
    return "data:image/png;base64," + base64.b64encode(bio.getvalue()).decode("ascii")


def test_builtin_2x2_sample_auto_split_always_returns_4_panels(tmp_path: Path) -> None:
    sample_img = ensure_sample_literature_composite(tmp_path / "artifacts")
    for sens in (0.35, 0.5, 0.65):
        panels = segment_composite_figure(sample_img, tmp_path / f"out_{sens}", mode="auto", sensitivity=sens)
        assert len(panels) == 4, f"sens={sens} expected 4 panels, got {len(panels)}"
        assert [p.label for p in panels] == ["a", "b", "c", "d"]
        for p in panels:
            assert p.width >= 480 and p.height >= 360, f"Panel {p.label} looks over-sliced: {p.width}x{p.height}"


def test_single_figure_standalone_export_png600_and_pptx(tmp_path: Path, monkeypatch) -> None:
    test_settings = Settings(
        artifacts_root=tmp_path / "artifacts",
        decks_root=tmp_path / "artifacts" / "decks",
        gallery_root=tmp_path / "artifacts" / "archetype_gallery",
        demo_deck_root=tmp_path / "artifacts" / "demo_deck",
    )
    monkeypatch.setattr(main_mod, "settings", test_settings)
    monkeypatch.setattr(v6_mod, "_settings", lambda: test_settings)
    client = TestClient(main_mod.app)

    panel_p = test_settings.artifacts_root / "decks" / "s1" / "panel_a.png"
    panel_p.parent.mkdir(parents=True, exist_ok=True)
    _make_png_file(panel_p, 640, 420)

    r_png = client.post(
        "/api/v6/figures/export-single",
        json={"rel_path": "decks/s1/panel_a.png", "format": "png_600", "title": "Panel A"},
    )
    assert r_png.status_code == 200
    with Image.open(io.BytesIO(r_png.content)) as im:
        dpi = im.info.get("dpi", (0, 0))
        assert round(dpi[0]) == 600 and round(dpi[1]) == 600
        assert max(im.size) >= 1600

    r_pptx = client.post(
        "/api/v6/figures/export-single",
        json={
            "rel_path": "decks/s1/panel_a.png",
            "format": "pptx",
            "title": "CO_2 Reduction Panel (a)",
            "caption": "Fig. 1a  Standalone export",
            "overlays": [{"text_zh": "对照组 Ctrl", "font_pt": 15, "x_norm": 0.1, "y_norm": 0.1}],
        },
    )
    assert r_pptx.status_code == 200
    prs = Presentation(io.BytesIO(r_pptx.content))
    assert len(prs.slides) == 1
    pics = [s for s in prs.slides[0].shapes if s.name == "L1_standalone_figure"]
    assert len(pics) == 1
    locks = pics[0]._element.find(qn("p:nvPicPr")).find(qn("p:cNvPicPr")).find(qn("a:picLocks"))
    assert locks is not None and locks.get("noChangeAspect") == "1"
    assert any(s.has_text_frame and "对照组 Ctrl" in s.text_frame.text for s in prs.slides[0].shapes)


def test_academic_three_line_table_best_highlight_significance_and_audit(tmp_path: Path) -> None:
    sota_best = detect_best_cell_indices(
        ["Method", "Top-1 (%)", "Latency (ms) ↓"],
        [["Base", "80.1", "45.0"], ["Ours", "94.6 ± 0.6", "18.2"]],
        best_mode="auto",
    )
    assert (1, 1) in sota_best  # highest Top-1
    assert (1, 2) in sota_best  # lowest Latency

    deck = DeckSpec(
        meta=DeckMeta(
            deck_id="tlt_test",
            deck_title="学术三线表与显著性验证",
            affiliation="示例大学 · 某研究中心",
            palette_id="custom_2E475D_7D96A8",
            design_style=DesignStyle.defense_modular,
            template_pack_id=TemplatePackId.editorial_precision,
            cover_template=CoverTemplateId.hero_band_bottom_bar,
        ),
        slides=[
            SlideSpec(slide_no=1, slide_type=SlideType.cover, layout_id=LayoutId.cover, title="封面"),
            SlideSpec(
                slide_no=2,
                slide_type=SlideType.content,
                layout_id=LayoutId.three_line_table,
                title="SOTA 消融对比",
                takeaway="本方法在精度与延迟上均达最优（R^2 = 0.98）",
                table_data=TableData(
                    headers=["Method", "Top-1 (%)", "Latency (ms) ↓"],
                    rows=[
                        ["Baseline", "81.2 ± 1.4", "46.8"],
                        ["Proposed", "94.6 ± 0.6", "18.4"],
                    ],
                    caption="Table 1  Benchmark summary.",
                    highlight_best=True,
                    best_mode="auto",
                    align_significance=False,
                ),
                citation="Zhang et al., Nat. Mach. Intell., 2025",
            ),
            SlideSpec(
                slide_no=3,
                slide_type=SlideType.content,
                layout_id=LayoutId.three_line_table,
                title="经管回归显著性表",
                takeaway="政策虚拟变量在 1% 水平显著",
                table_data=TableData(
                    headers=["Variable", "Model (1)", "Model (2)"],
                    rows=[
                        ["Policy × Post", "0.312** (0.118)", "0.428*** (0.082)"],
                        ["R^2", "0.241", "0.512"],
                    ],
                    highlight_best=False,
                    align_significance=True,
                ),
            ),
            SlideSpec(slide_no=4, slide_type=SlideType.closing, layout_id=LayoutId.closing, title="致谢"),
        ],
    )
    buf = io.BytesIO()
    compile_deck_to_pptx(deck, buf)
    report = audit_pptx(buf, deck_spec=deck)
    assert report.passed, f"Audit failed: {report.violations}"
    assert report.overlap_count == 0
    assert report.unicode_sub_sup_count == 0

    buf.seek(0)
    prs = Presentation(buf)
    tbl_s2 = next(s.table for s in prs.slides[1].shapes if s.has_table)
    # Check 3-line OOXML border widths: top 1.5pt (19050), header bottom 0.75pt (9525), bottom 1.5pt (19050), no vertical border
    tc_top = tbl_s2.cell(0, 0)._tc.find(qn("a:tcPr"))
    assert tc_top.find(qn("a:lnT")).get("w") == str(int(round(1.5 * 12700)))
    assert tc_top.find(qn("a:lnB")).get("w") == str(int(round(0.75 * 12700)))
    assert tc_top.find(qn("a:lnL")).find(qn("a:noFill")) is not None
    tc_bot = tbl_s2.cell(2, 0)._tc.find(qn("a:tcPr"))
    assert tc_bot.find(qn("a:lnB")).get("w") == str(int(round(1.5 * 12700)))
    # Best value cell bolded
    assert tbl_s2.cell(2, 1).text_frame.paragraphs[0].runs[0].font.bold is True
    assert tbl_s2.cell(2, 2).text_frame.paragraphs[0].runs[0].font.bold is True

    # Significance table superscript stars + second paragraph (SE)
    tbl_s3 = next(s.table for s in prs.slides[2].shapes if s.has_table)
    sig_tf = tbl_s3.cell(1, 2).text_frame
    assert len(sig_tf.paragraphs) == 2
    assert "(0.082)" in sig_tf.paragraphs[1].text
    star_run = sig_tf.paragraphs[0].runs[1]
    assert star_run._r.find(qn("a:rPr")).get("baseline") == "30000"

    # Preview renders cleanly
    prev_p = render_slide_preview_png(deck.slides[1], deck, tmp_path / "tlt_prev.png")
    assert prev_p.is_file()


def test_formula_chemical_sub_sup_mathtext_citation_ref_sync_and_autofix_audit(tmp_path: Path) -> None:
    assert parse_markup_segments("CO_2") == [("CO", None), ("2", "sub")]
    assert parse_markup_segments("Fe^{3+}") == [("Fe", None), ("3+", "sup")]
    assert parse_markup_segments("$E = mc^2$") == [("E = mc", None), ("2", "sup")]
    assert parse_markup_segments(r"$\Delta G = -12.4$") == [("Δ G = -12.4", None)]
    assert parse_markup_segments("slide_no") == [("slide_no", None)]

    # Complex LaTeX 600 DPI PNG
    png_res = render_latex_mathtext_png_bytes(r"\frac{-b \pm \sqrt{b^2 - 4ac}}{2a}", dpi=600)
    assert png_res is not None
    raw_png, pw, ph = png_res
    assert pw > 100 and ph > 40
    with Image.open(io.BytesIO(raw_png)) as im:
        assert im.mode == "RGBA"

    fig_p = _make_png_file(tmp_path / "fig.png")
    deck = DeckSpec(
        meta=DeckMeta(
            deck_id="chem_cite_test",
            deck_title="CO₂ 与公式测试",
            affiliation="示例大学",
            palette_id="custom_2E475D_7D96A8",
            design_style=DesignStyle.defense_modular,
            template_pack_id=TemplatePackId.editorial_precision,
        ),
        slides=[
            SlideSpec(slide_no=1, slide_type=SlideType.cover, layout_id=LayoutId.cover, title="CO₂ 还原"),
            SlideSpec(
                slide_no=2,
                slide_type=SlideType.content,
                layout_id=LayoutId.pdf_summary_left2_rightfig,
                title="CO_2 活化与 $E = mc^2$",
                takeaway=r"比表面积 320 m²/g，能量方程 $\frac{\Delta G}{RT} = -4.2$",
                insights=[InsightItem(index="01", heading="铁离子", body="Fe^{3+} 催化 R^2 = 0.99")],
                figure_spec=FigureSpec(
                    figure_id="f1",
                    assets=[FigureAsset(asset_id="a1", engine=EngineType.uploaded_image, png_path=str(fig_p))],
                ),
                citation="Zhang et al., Nat. Chem., 2025",
            ),
            SlideSpec(
                slide_no=3,
                slide_type=SlideType.content,
                layout_id=LayoutId.pdf_left_hero_fig_right_3stack,
                header_variant="left_sidebar",
                title="对照结果",
                takeaway="重复引用应自动去重",
                figure_spec=FigureSpec(
                    figure_id="f2",
                    assets=[FigureAsset(asset_id="a2", engine=EngineType.uploaded_image, png_path=str(fig_p))],
                ),
                citation="Zhang et al., Nat. Chem., 2025",
            ),
            SlideSpec(
                slide_no=4,
                slide_type=SlideType.content,
                layout_id=LayoutId.three_line_table,
                title="参考文献",
                section_name="参考文献",
            ),
            SlideSpec(slide_no=5, slide_type=SlideType.closing, layout_id=LayoutId.closing, title="谢谢"),
        ],
    )
    buf = io.BytesIO()
    compile_deck_to_pptx(deck, buf)
    report = audit_pptx(buf, deck_spec=deck)
    assert report.unicode_sub_sup_count == 0
    assert report.auto_fixed_sub_sup_count >= 3  # ₂ (title), ₂ (cover), ² (takeaway)
    assert report.overlap_count == 0
    assert report.passed, f"Audit violations: {report.violations}"

    buf.seek(0)
    prs = Presentation(buf)
    # Complex LaTeX embedded as aspect-locked image
    assert any(s.name.startswith("L1_latex_eq_") for s in prs.slides[1].shapes)
    # Citation rendered on slide 2 & 3
    assert any(s.name == "L3_citation" and "Zhang et al." in s.text_frame.text for s in prs.slides[1].shapes)
    assert any(s.name == "L3_citation" and "Zhang et al." in s.text_frame.text for s in prs.slides[2].shapes)
    # Deduplicated into References slide (only 1 row + 1 header row)
    ref_tbl = next(s.table for s in prs.slides[3].shapes if s.has_table)
    assert len(ref_tbl.rows) == 2
    assert "Zhang et al., Nat. Chem., 2025" in ref_tbl.cell(1, 1).text


def test_safe_tuning_knobs_modify_geometry_and_pass_audit(tmp_path: Path) -> None:
    fig_p = _make_png_file(tmp_path / "knob_fig.png", 600, 400)

    def _compile(ratio: str, scale: float, font_pt: float):
        deck = DeckSpec(
            meta=DeckMeta(
                deck_id="knob_test",
                deck_title="微调测试",
                palette_id="custom_2E475D_7D96A8",
                design_style=DesignStyle.defense_modular,
            ),
            slides=[
                SlideSpec(
                    slide_no=1,
                    slide_type=SlideType.content,
                    layout_id=LayoutId.pdf_left_hero_fig_right_3stack,
                    title="拆图微调页",
                    takeaway="测试栏宽比例、主图缩放与字号",
                    insights=[InsightItem(index="01", heading="结论", body="主图与文本比例平滑联动。")],
                    figure_spec=FigureSpec(
                        figure_id="kf",
                        assets=[FigureAsset(asset_id="ka", engine=EngineType.uploaded_image, png_path=str(fig_p))],
                    ),
                    column_ratio=ratio,
                    figure_scale=scale,
                    body_font_pt=font_pt,
                )
            ],
        )
        bio = io.BytesIO()
        compile_deck_to_pptx(deck, bio)
        rep = audit_pptx(bio, deck_spec=deck)
        assert rep.passed, f"ratio={ratio} scale={scale} pt={font_pt} failed: {rep.violations}"
        bio.seek(0)
        prs = Presentation(bio)
        sld = prs.slides[0]
        frame = next(s for s in sld.shapes if s.name == "L2_p27_fig_frame")
        pic = next(s for s in sld.shapes if s.name == "L1_ka")
        body_shp = next(s for s in sld.shapes if s.name == "L3_p27_cb_0")
        body_sz = body_shp.text_frame.paragraphs[0].runs[0].font.size.pt
        return frame.width.inches, pic.width.inches, body_sz

    fw_50, pw_small, pt_18 = _compile("50:50", 0.85, 18.0)
    fw_65, pw_large, pt_21 = _compile("65:35", 1.10, 21.5)
    assert fw_65 > fw_50 + 1.0
    assert pw_large > pw_small + 0.8
    assert pt_18 == 18.0 and pt_21 == 21.5


def test_guest_free_trial_rate_limit_and_6_slide_cap(tmp_path: Path, monkeypatch) -> None:
    test_settings = Settings(
        repo_root=tmp_path,
        artifacts_root=tmp_path / "artifacts",
        decks_root=tmp_path / "artifacts" / "decks",
        gallery_root=tmp_path / "artifacts" / "archetype_gallery",
        demo_deck_root=tmp_path / "artifacts" / "demo_deck",
    )
    monkeypatch.setattr(main_mod, "settings", test_settings)
    monkeypatch.setattr(v6_mod, "_settings", lambda: test_settings)
    monkeypatch.delenv("BILLING_DB_PATH", raising=False)
    client = TestClient(main_mod.app)

    hdrs = {"X-Forwarded-For": "203.0.113.42", "X-Device-Fingerprint": "fp_unit_test_001"}
    st0 = client.get("/api/v6/trial/status", headers=hdrs).json()
    assert st0 == {"remaining": 1, "limit": 1, "max_slides": 6}

    long_prose = "\n\n".join(
        f"第{i}章 实验结果与机理分析：对照组平均值为 {60 + i} ± 2.1%，处理组显著提升至 {80 + i} ± 1.3%（p < 0.001）。" * 3
        for i in range(1, 10)
    )
    r1 = client.post(
        "/api/v6/plan/stream",
        headers=hdrs,
        data={"scene": "defense", "raw_text": long_prose, "title": "试跑文档", "use_free_trial": "true"},
    )
    assert r1.status_code == 200
    assert "event: done" in r1.text
    done_line = r1.text.split("event: done\ndata: ", 1)[1].split("\n\n", 1)[0]
    done_payload = json.loads(done_line)
    assert len(done_payload["deck_spec"]["slides"]) <= 6
    assert done_payload["trial_used"] is True
    assert done_payload["trial_remaining"] == 0

    # Second attempt from same IP (even with a different fingerprint) blocked with 402
    r2 = client.post(
        "/api/v6/plan/stream",
        headers={"X-Forwarded-For": "203.0.113.42", "X-Device-Fingerprint": "fp_other_999"},
        data={"scene": "defense", "raw_text": long_prose, "use_free_trial": "true"},
    )
    assert r2.status_code == 402

    # Second attempt from different IP but same fingerprint also blocked with 402
    r3 = client.post(
        "/api/v6/plan/stream",
        headers={"X-Forwarded-For": "203.0.113.99", "X-Device-Fingerprint": "fp_unit_test_001"},
        data={"scene": "defense", "raw_text": long_prose, "use_free_trial": "true"},
    )
    assert r3.status_code == 402


def test_word_outline_export_and_in_memory_word_sync_zero_disk_logo(tmp_path: Path, monkeypatch) -> None:
    test_settings = dataclasses.replace(
        main_mod.settings,
        artifacts_root=tmp_path / "artifacts",
        decks_root=tmp_path / "artifacts" / "decks",
    )
    monkeypatch.setattr(main_mod, "settings", test_settings)
    client = TestClient(main_mod.app)

    deck = DeckSpec(
        meta=DeckMeta(
            deck_id="word_sync_v64",
            deck_title="Word 双向同步验证",
            author="研究员",
            affiliation="示例大学 · 某研究中心",
            palette_id="custom_2E475D_7D96A8",
            design_style=DesignStyle.zero_fill_frameless,
        ),
        slides=[
            SlideSpec(slide_no=1, slide_type=SlideType.cover, layout_id=LayoutId.cover, title="封面"),
            SlideSpec(
                slide_no=2,
                slide_type=SlideType.content,
                layout_id=LayoutId.three_line_table,
                title="核心定量对比",
                takeaway="CO_2 转化率达 92.4%",
                table_data=TableData(headers=["Cat", "Conv (%)"], rows=[["A", "65.0"], ["B", "92.4"]]),
                citation="Li et al., Science, 2025",
            ),
        ],
    )

    # 1. Export Word Outline (.docx)
    r_out = client.post("/api/export/word-outline", json={"deck_spec": deck.model_dump(by_alias=True, mode="json")})
    assert r_out.status_code == 200
    doc = Document(io.BytesIO(r_out.content))
    full_txt = "\n".join(p.text for p in doc.paragraphs)
    assert "Word 双向同步验证" in full_txt
    assert "参考文献汇总" in full_txt
    assert "Li et al., Science, 2025" in full_txt
    assert len(doc.tables) == 1

    # 2. Pure-memory Word sync with institutional logo (zero disk storage!)
    upd = Document()
    upd.add_heading("1. 核心定量对比", level=1)
    upd.add_paragraph("更新后的核心结论：CO2 转化率提升至 96.8%（p < 0.001）。")
    upd_buf = io.BytesIO()
    upd.save(upd_buf)
    upd_buf.seek(0)

    logo_b64 = _make_png_data_url(120, 120, (12, 88, 166, 255))
    r_sync = client.post(
        "/api/sync/word",
        files={"docx_file": ("updated.docx", upd_buf, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        data={
            "deck_id": "word_sync_v64",
            "deck_spec_json": deck.model_dump_json(by_alias=True),
            "institution_branding_json": json.dumps({"logo_base64": logo_b64, "university_zh": "示例大学"}),
        },
    )
    assert r_sync.status_code == 200, r_sync.text
    payload = r_sync.json()
    assert payload["synced_pptx_url"] is None
    assert payload["synced_pptx_base64"]
    assert 2 in payload["updated_slides"]
    # Confirm zero .pptx or logo written to disk
    disk_files = list(test_settings.artifacts_root.rglob("*.pptx")) if test_settings.artifacts_root.exists() else []
    assert disk_files == []
    prs = Presentation(io.BytesIO(base64.b64decode(payload["synced_pptx_base64"])))
    assert any("96.8%" in (s.text_frame.text if s.has_text_frame else "") for s in prs.slides[1].shapes)
