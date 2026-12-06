"""Verification Tests: Deployment Cache Headers, 6-Discipline Showcase Plates, Literature Splitter & Parameter Overrides."""

from __future__ import annotations

import os
import sys
from io import BytesIO
from pathlib import Path

os.environ["FIGURE_PROVIDER_MODE"] = "local"
os.environ["LLM_PROVIDER_MODE"] = "local"

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from docx import Document
from docx.shared import Inches
from fastapi.testclient import TestClient
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw
from pypdf import PdfReader, PdfWriter

import app.main as main_mod
from app.config import Settings
from app.figure_factory.literature_splitter import segment_composite_figure
from app.qa.audit_pptx import audit_pptx
from app.schemas.deck_spec import DeckSpec


def _make_composite_2x2_png(path: Path, dark_bg: bool = False) -> Path:
    bg = (10, 14, 22) if dark_bg else (255, 255, 255)
    im = Image.new("RGB", (920, 680), bg)
    draw = ImageDraw.Draw(im)
    colors = [(181, 18, 27), (0, 70, 139), (29, 107, 72), (217, 119, 6)]
    boxes = [
        (40, 40, 410, 300),
        (500, 40, 880, 300),
        (40, 370, 410, 640),
        (500, 370, 880, 640),
    ]
    for idx, ((x0, y0, x1, y1), col) in enumerate(zip(boxes, colors)):
        draw.rectangle([x0, y0, x1, y1], outline=col, width=4, fill=(245, 248, 252) if not dark_bg else (25, 38, 56))
        draw.line([(x0 + 25, y1 - 30), (x1 - 25, y0 + 35)], fill=col, width=6)
        draw.ellipse([x0 + 60 + idx * 10, y0 + 50, x0 + 160, y0 + 150], fill=col)
    im.save(path, format="PNG")
    return path


def _make_pdf_with_embedded_figure(pdf_path: Path, fig_png: Path) -> Path:
    """Create a 1-page PDF embedding a raster composite figure via matplotlib -> pypdf verifiable."""
    fig = plt.figure(figsize=(8.2, 6.0), dpi=150)
    ax = fig.add_axes([0.08, 0.12, 0.84, 0.72])
    ax.imshow(np.asarray(Image.open(fig_png)))
    ax.axis("off")
    fig.text(0.10, 0.90, "Multi-omics Tumor Immune Atlas (Single-cell RNA-seq)", fontsize=12, fontweight="bold")
    fig.text(0.10, 0.04, "Fig. 1 Differential volcano, survival curve and confocal microscopy panels.", fontsize=10)
    fig.savefig(str(pdf_path), format="pdf", dpi=150)
    plt.close(fig)
    return pdf_path


def test_health_spa_cache_headers_and_showcase_plates(tmp_path: Path, monkeypatch) -> None:
    test_settings = Settings(
        artifacts_root=tmp_path / "artifacts",
        decks_root=tmp_path / "artifacts" / "decks",
        gallery_root=tmp_path / "artifacts" / "archetype_gallery",
        demo_deck_root=tmp_path / "artifacts" / "demo_deck",
    )
    monkeypatch.setattr(main_mod, "settings", test_settings)

    mock_dist = tmp_path / "frontend_dist"
    (mock_dist / "assets").mkdir(parents=True)
    (mock_dist / "index.html").write_text("<html><body>Academic Studio</body></html>", encoding="utf-8")
    (mock_dist / "assets" / "index-abc123.js").write_text("console.log('ok');", encoding="utf-8")
    monkeypatch.setattr(main_mod, "_frontend_dist_dir", lambda: mock_dist)

    client = TestClient(main_mod.app)

    h = client.get("/api/health")
    assert h.status_code == 200
    assert h.json()["version"] == "6.3.0"
    assert "build_sha" in h.json()
    assert "no-store" in h.headers.get("cache-control", "").lower()

    idx_resp = client.get("/")
    assert idx_resp.status_code == 200
    assert "no-store" in idx_resp.headers.get("cache-control", "").lower()

    js_resp = client.get("/assets/index-abc123.js")
    assert js_resp.status_code == 200
    assert "immutable" in js_resp.headers.get("cache-control", "").lower()

    sp_resp = client.get("/api/showcase/plates")
    assert sp_resp.status_code == 200
    plates = sp_resp.json()["plates"]
    assert len(plates) == 6
    for pl in plates:
        assert pl["preview_url"]
        img_resp = client.get(pl["preview_url"])
        assert img_resp.status_code == 200
        with Image.open(BytesIO(img_resp.content)) as im:
            assert im.size == (1920, 1080)


def test_segment_composite_white_dark_grid_and_manual(tmp_path: Path) -> None:
    white_fig = _make_composite_2x2_png(tmp_path / "comp_white.png", dark_bg=False)
    panels_w = segment_composite_figure(
        white_fig,
        tmp_path / "out_white",
        mode="auto",
        sensitivity=0.55,
        discipline="bio_life",
        caption="Fig. 1 Single-cell volcano and immunofluorescence microscopy",
    )
    assert len(panels_w) == 4
    assert [p.label for p in panels_w] == ["a", "b", "c", "d"]
    for p in panels_w:
        assert Path(p.png_path).is_file()
        assert p.width >= 200 and p.height >= 160

    dark_fig = _make_composite_2x2_png(tmp_path / "comp_dark.png", dark_bg=True)
    panels_d = segment_composite_figure(
        dark_fig,
        tmp_path / "out_dark",
        mode="auto",
        sensitivity=0.55,
        discipline="bio_life",
    )
    assert len(panels_d) == 4

    panels_g = segment_composite_figure(
        white_fig,
        tmp_path / "out_grid",
        mode="grid_2x2",
        discipline="cs_engineering",
    )
    assert len(panels_g) == 4

    panels_m = segment_composite_figure(
        white_fig,
        tmp_path / "out_manual",
        mode="manual",
        custom_boxes=[[0.02, 0.02, 0.48, 0.48], [0.52, 0.52, 0.98, 0.98]],
        discipline="social_econ",
    )
    assert len(panels_m) == 2
    assert [p.label for p in panels_m] == ["a", "b"]


def test_literature_extract_resplit_apply_and_build_deck(tmp_path: Path, monkeypatch) -> None:
    test_settings = Settings(
        artifacts_root=tmp_path / "artifacts",
        decks_root=tmp_path / "artifacts" / "decks",
        gallery_root=tmp_path / "artifacts" / "archetype_gallery",
        demo_deck_root=tmp_path / "artifacts" / "demo_deck",
    )
    monkeypatch.setattr(main_mod, "settings", test_settings)
    client = TestClient(main_mod.app)

    # 1. PDF literature extract + auto sub-panel split
    comp_png = _make_composite_2x2_png(tmp_path / "src_comp.png", dark_bg=False)
    pdf_p = _make_pdf_with_embedded_figure(tmp_path / "paper_bio.pdf", comp_png)
    with pdf_p.open("rb") as fh:
        ext_resp = client.post(
            "/api/literature/extract",
            data={"discipline": "bio_life", "auto_split": "true", "sensitivity": "0.55"},
            files={"file": ("paper_bio.pdf", fh, "application/pdf")},
        )
    assert ext_resp.status_code == 200
    ext_data = ext_resp.json()
    session_id = ext_data["session_id"]
    assert ext_data["detected_discipline"] == "bio_life"
    assert len(ext_data["figures"]) >= 1
    first_fig = ext_data["figures"][0]
    assert len(first_fig["panels"]) >= 2

    # 2. Interactive resplit (grid_2x2 and manual box)
    rs_resp = client.post(
        "/api/literature/resplit",
        json={
            "session_id": session_id,
            "figure_id": first_fig["figure_id"],
            "mode": "grid_2x2",
            "discipline": "bio_life",
        },
    )
    assert rs_resp.status_code == 200
    grid_panels = rs_resp.json()["figure"]["panels"]
    assert len(grid_panels) == 4
    assert client.get(grid_panels[0]["png_url"]).status_code == 200

    # 3. Build full PPTX deck from selected split sub-panels & verify strict audit_pptx
    selected = [
        {"panel_rel_path": p["rel_path"], "caption": f"Fig. 1({p['label']}) Sub-panel", "tag": p["panel_tag"]}
        for p in grid_panels[:3]
    ]
    bd_resp = client.post(
        "/api/literature/build-deck",
        json={
            "session_id": session_id,
            "selected_panels": selected,
            "deck_title": "单细胞多组学文献精读与子图拆解汇报",
            "discipline": "bio_life",
            "palette_id": "immunology",
            "target_slide_count": 6,
            "scenario": "literature_review",
        },
    )
    assert bd_resp.status_code == 200
    deck_spec = bd_resp.json()["deck_spec"]
    deck_id = deck_spec["meta"]["deck_id"]
    assert any(
        sl.get("figure_spec") and sl["figure_spec"]["assets"][0]["engine"] == "uploaded_image"
        for sl in deck_spec["slides"]
    )

    build_res = client.post("/api/build/pptx", json={"deck_spec": deck_spec, "run_qa_loop": True})
    assert build_res.status_code == 200
    audit = build_res.json()["audit_report"]
    assert audit["passed"] is True, f"Audit failed: {audit['violations']}"
    assert audit["overlap_count"] == 0
    assert audit["out_of_bounds_count"] == 0

    # 4. Single-slide apply-panel into existing deck
    ap_resp = client.post(
        "/api/literature/apply-panel",
        json={
            "deck_id": deck_id,
            "slide_no": 3,
            "asset_id": "lit_panel_1",
            "panel_rel_path": grid_panels[3]["rel_path"],
            "label": "免疫组化 (d)",
        },
    )
    assert ap_resp.status_code == 200
    assert client.get(ap_resp.json()["png_url"]).status_code == 200

    # 5. DOCX embedded composite extraction check
    docx_p = tmp_path / "manuscript.docx"
    doc = Document()
    doc.add_heading("多模态视觉感知研究", level=1)
    doc.add_paragraph("采用双流稀疏注意力架构，AUROC = 0.962。")
    doc.add_picture(str(comp_png), width=Inches(5.0))
    doc.add_paragraph("Fig. 1 Architecture and ablation experiments.")
    doc.save(str(docx_p))
    with docx_p.open("rb") as fh2:
        dx_resp = client.post(
            "/api/literature/extract",
            data={"discipline": "cs_engineering", "auto_split": "true"},
            files={"file": ("manuscript.docx", fh2, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        )
    assert dx_resp.status_code == 200
    assert len(dx_resp.json()["figures"]) == 1
    assert len(dx_resp.json()["figures"][0]["panels"]) == 4


def test_discipline_targeted_parameter_overrides_in_refine(tmp_path: Path, monkeypatch) -> None:
    test_settings = Settings(
        artifacts_root=tmp_path / "artifacts",
        decks_root=tmp_path / "artifacts" / "decks",
        gallery_root=tmp_path / "artifacts" / "archetype_gallery",
        demo_deck_root=tmp_path / "artifacts" / "demo_deck",
    )
    monkeypatch.setattr(main_mod, "settings", test_settings)
    client = TestClient(main_mod.app)

    disc_resp = client.get("/api/disciplines")
    assert disc_resp.status_code == 200
    discs = disc_resp.json()["disciplines"]
    assert all(d.get("hero_title") and d.get("figure_panel_categories") for d in discs)

    # Plan a cs_engineering deck with explicit diagram/chart tags and refine architecture + ablation labels
    plan_cs = client.post(
        "/api/plan",
        json={
            "source_text": "# 多模态稀疏注意力\n## 1. 系统架构设计（机理路线）\n采用双流编码器与稀疏交叉注意力，延迟降至 11 ms。\n## 2. 消融实验（定量图表）\nAccuracy 达到 94.6%。",
            "discipline": "cs_engineering",
            "palette_id": "science",
            "target_slide_count": 5,
        },
    )
    assert plan_cs.status_code == 200
    cs_deck = plan_cs.json()["deck_spec"]
    target_sl = next(sl for sl in cs_deck["slides"] if sl.get("figure_spec"))

    ref_mech = client.post(
        "/api/figures/select-or-refine",
        json={
            "deck_id": cs_deck["meta"]["deck_id"],
            "slide_no": target_sl["slide_no"],
            "palette_id": "science",
            "figure_spec": target_sl["figure_spec"],
            "archetype_override": "A10_vector_cycle",
            "mech_mode_override": "cs_system_architecture",
            "mech_data_override": {"core_title": "Custom Transformer Backbone", "head": "Classification Head 95.1%"},
        },
    )
    assert ref_mech.status_code == 200
    rf_spec = ref_mech.json()["figure_spec"]
    assert rf_spec["assets"][0]["mech_data"]["core_title"] == "Custom Transformer Backbone"

    ref_plot = client.post(
        "/api/figures/select-or-refine",
        json={
            "deck_id": cs_deck["meta"]["deck_id"],
            "slide_no": target_sl["slide_no"],
            "palette_id": "science",
            "figure_spec": rf_spec,
            "archetype_override": "A06_origin_suite",
            "origin_preset": "bio_volcano_plot",
            "plot_data_override": {"gene_names": "IFNG, CCL5, LAG3, HAVCR2"},
        },
    )
    assert ref_plot.status_code == 200
    rp_spec = ref_plot.json()["figure_spec"]
    assert rp_spec["assets"][0]["plot_data"]["gene_names"] == "IFNG, CCL5, LAG3, HAVCR2"


def test_nav_tab_integrity_and_layout_dedup(tmp_path: Path) -> None:
    from app.agents.planner_agent import PlannerAgent, _clean_nav_tab_label, _derive_heading_from_sentence
    from app.builder.ppt_core import compile_deck_to_pptx
    from app.disciplines import get_discipline
    from app.figure_factory.factory import ScientificFigureFactory

    assert "CONSORT" in _clean_nav_tab_label("2. CONSORT 队列设计与入组流程", 1)
    assert "XPS" in _clean_nav_tab_label("3. 原位 XPS 与结构表征", 2)
    assert "DFT" in _clean_nav_tab_label("4. DFT 自由能台阶与机理结论", 3)
    assert "ROC" in _clean_nav_tab_label("4. ROC 判别与混淆矩阵验证", 3)

    h = _derive_heading_from_sentence("传统 Transformer 全局注意力复杂度随序列呈平方增长", 1)
    assert "Transformer" in h or not h.endswith("Transform")

    planner = PlannerAgent()
    factory = ScientificFigureFactory()
    for did in ("clinical_med", "materials_energy", "cs_engineering"):
        prof = get_discipline(did)
        deck = planner.plan_deck(
            source_text=prof.sample_outline,
            deck_title=prof.sample_title,
            target_slide_count=7,
            palette_id=prof.default_palette_id,
            discipline=did,
            is_proposal=False,
        )
        for sl in deck.slides:
            if sl.figure_spec:
                factory.render_figure_spec(sl.figure_spec, output_dir=tmp_path / did / f"s{sl.slide_no}", palette_id=deck.meta.palette_id)
        pptx_p = compile_deck_to_pptx(deck, tmp_path / f"{did}_dedup.pptx")
        rep = audit_pptx(pptx_p, deck)
        assert rep.passed, f"{did} audit violations: {rep.violations}"
        assert rep.overlap_count == 0
        assert rep.out_of_bounds_count == 0
