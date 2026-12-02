"""Academic Studio v6.1 Hotfix & Template Gallery Full Regression Suite."""

from __future__ import annotations

import io
import os
import time
from pathlib import Path

from fastapi.testclient import TestClient
from pptx import Presentation
from pptx.oxml.ns import qn

import app.main as main_mod
from app.config import Settings
from app.qa.audit_pptx import audit_pptx
from app.templates import build_template_skeleton_deck
from app.schemas.deck_spec import TemplatePackId


def test_v61_template_showcase_grid_1plus3_and_fast_pptx_export(tmp_path: Path, monkeypatch) -> None:
    test_settings = Settings(
        repo_root=main_mod.settings.repo_root,
        artifacts_root=tmp_path / "artifacts",
        decks_root=tmp_path / "artifacts" / "decks",
        gallery_root=tmp_path / "artifacts" / "archetype_gallery",
        demo_deck_root=tmp_path / "artifacts" / "demo_deck",
        skill_root=main_mod.settings.skill_root,
    )
    monkeypatch.setattr(main_mod, "settings", test_settings)
    client = TestClient(main_mod.app)

    # 1. 5-column horizontal template gallery batch endpoint (1+3 mosaic)
    r = client.get("/api/templates/showcase-grid?discipline=general")
    assert r.status_code == 200
    data = r.json()
    packs = data["packs"]
    assert len(packs) == 5
    for pk in packs:
        assert pk["cover_slide"] is not None
        assert pk["cover_slide"]["slide_no"] == 1
        assert len(pk["mini_slides"]) == 3
        assert [m["slide_no"] for m in pk["mini_slides"]] == [2, 3, 4]

    # 2. Fast PPTX export (run_qa_loop=False) compiles directly in seconds & passes audit_pptx
    deck = build_template_skeleton_deck(
        TemplatePackId.editorial_precision,
        palette_id="custom_2E475D_7D96A8",
        discipline="general",
        deck_id="fast_export_v61",
        render_placeholders_dir=tmp_path / "slot_cache",
    )
    t0 = time.perf_counter()
    br = client.post("/api/build/pptx", json={"deck_spec": deck.model_dump(by_alias=True), "run_qa_loop": False})
    elapsed = time.perf_counter() - t0
    assert br.status_code == 200
    body = br.json()
    assert body["pptx_url"].endswith(".pptx")
    assert body["audit_report"]["passed"] is True
    assert elapsed < 25.0


def test_v61_free_2page_sample_pptx_cross_platform_xml_and_lit_sample(tmp_path: Path, monkeypatch) -> None:
    test_settings = Settings(
        repo_root=main_mod.settings.repo_root,
        artifacts_root=tmp_path / "artifacts",
        decks_root=tmp_path / "artifacts" / "decks",
        gallery_root=tmp_path / "artifacts" / "archetype_gallery",
        demo_deck_root=tmp_path / "artifacts" / "demo_deck",
        skill_root=main_mod.settings.skill_root,
    )
    monkeypatch.setattr(main_mod, "settings", test_settings)
    client = TestClient(main_mod.app)

    # 1. Download static 2-page free native editable sample PPTX
    sr = client.get("/api/sample/pptx")
    assert sr.status_code == 200
    assert len(sr.content) > 25_000
    sample_file = tmp_path / "downloaded_sample.pptx"
    sample_file.write_bytes(sr.content)

    # Inspect XML for cross-platform Windows PowerPoint / WPS / Mac fidelity:
    # Slide 1 has native Table, Slide 2 has native editable Chart, dual-font XML present, min pt >= 14
    prs = Presentation(str(sample_file))
    assert len(prs.slides) == 2
    assert any(s.has_table for s in prs.slides[0].shapes), "Slide 1 must contain native editable three-line Table"
    assert any(s.has_chart for s in prs.slides[1].shapes), "Slide 2 must contain native editable PowerPoint Chart"

    found_ea = False
    min_pt = 999.0
    for sl in prs.slides:
        for shp in sl.shapes:
            if not shp.has_text_frame:
                continue
            for p in shp.text_frame.paragraphs:
                for run in p.runs:
                    if run.font.size is not None:
                        min_pt = min(min_pt, float(run.font.size.pt))
                    rpr = run._r.find(qn("a:rPr"))
                    if rpr is not None and rpr.find(qn("a:ea")) is not None:
                        found_ea = True
    assert found_ea, "Must inject <a:ea> Microsoft YaHei XML font for cross-platform rendering"
    assert min_pt >= 14.0, f"Minimum font size dropped below 14pt: {min_pt}"

    rep = audit_pptx(sample_file)
    assert rep.unicode_sub_sup_count == 0

    # 2. Built-in 1-click Literature Splitter 2x2 sample composite
    lr = client.post("/api/literature/sample?discipline=general")
    assert lr.status_code == 200
    lbody = lr.json()
    assert lbody["figures"]
    assert len(lbody["figures"][0]["panels"]) >= 2


def test_v61_guards_scanned_pdf_file_limits_cleanup_copy_and_funnel(tmp_path: Path, monkeypatch) -> None:
    test_settings = Settings(
        repo_root=main_mod.settings.repo_root,
        artifacts_root=tmp_path / "artifacts",
        decks_root=tmp_path / "artifacts" / "decks",
        gallery_root=tmp_path / "artifacts" / "archetype_gallery",
        demo_deck_root=tmp_path / "artifacts" / "demo_deck",
        skill_root=main_mod.settings.skill_root,
    )
    monkeypatch.setattr(main_mod, "settings", test_settings)
    monkeypatch.setattr(main_mod, "funnel_tracker", main_mod.FunnelTracker(tmp_path / "funnel.json"))
    monkeypatch.setenv("ADMIN_SECRET", "v61_secret_test")

    import app.v6_router as v6_mod

    monkeypatch.setattr(v6_mod, "_settings", lambda: test_settings)
    monkeypatch.setattr(v6_mod, "_funnel_tracker", lambda: main_mod.funnel_tracker)

    client = TestClient(main_mod.app)

    # 1. Fixed copy & entitlements (no 3 templates / 10 palettes, no 算工范式)
    bst = client.get("/api/billing/status").json()
    tier_txt = " ".join(f"{t['name']} {t['desc']}" for t in bst["feature_tiers"])
    assert "5 套莫兰迪模板" in tier_txt and "15 套顶刊配色" in tier_txt
    assert "3 套顶刊模板" not in tier_txt

    pmeta = client.get("/api/v6/paradigms").json()
    cs_prof = next(p for p in pmeta["paradigms"] if p["id"] == "cs_eng")
    assert cs_prof["short_name"] == "计算 / AI 范式"

    # 2. Upload size hard limit (>5MB table rejected with 413 friendly Chinese message)
    big_csv = b"Group,Val\n" + (b"A,12.3\n" * 900_000)  # > 5MB
    tr = client.post("/api/v6/charts/parse-table", files={"file": ("big.csv", io.BytesIO(big_csv), "text/csv")})
    assert tr.status_code == 413
    assert "文件较大" in tr.json()["detail"]

    # 3. Scanned image-only PDF (minimal blank PDF page with zero text) rejected cleanly with HTTP 422
    from pypdf import PdfWriter

    pw = PdfWriter()
    pw.add_blank_page(width=595, height=842)
    pdf_buf = io.BytesIO()
    pw.write(pdf_buf)
    pdf_buf.seek(0)
    pr = client.post("/api/v6/plan", files={"file": ("scanned.pdf", pdf_buf, "application/pdf")})
    assert pr.status_code == 422
    assert "扫描版 PDF" in pr.json()["detail"]

    # 4. 24-hour TTL cleanup sweeps expired decks/charts/washers while keeping protected showcase caches
    old_deck = test_settings.decks_root / "deck_expired_old"
    keep_sample = test_settings.decks_root / "sample_2page_v61"
    old_chart = test_settings.artifacts_root / "v6_charts" / "chart_expired_old"
    for p in (old_deck, keep_sample, old_chart):
        p.mkdir(parents=True, exist_ok=True)
        (p / "dummy.txt").write_text("x", encoding="utf-8")
    old_ts = time.time() - 30 * 3600.0
    os.utime(old_deck, (old_ts, old_ts))
    os.utime(keep_sample, (old_ts, old_ts))
    os.utime(old_chart, (old_ts, old_ts))

    removed = main_mod.cleanup_old_temp_artifacts(test_settings.artifacts_root, ttl_hours=24.0)
    assert removed >= 2
    assert not old_deck.exists()
    assert not old_chart.exists()
    assert keep_sample.exists(), "Protected static sample cache must never be deleted!"

    # 5. Lightweight 4-node funnel analytics + ADMIN_SECRET protection
    for ev in ("home_visit", "open_studio_or_import", "click_export", "click_get_code"):
        fr = client.post("/api/v6/funnel/event", json={"event": ev})
        assert fr.status_code == 200
        assert fr.json()["ok"] is True

    assert client.get("/api/admin/funnel").status_code == 403
    af = client.get("/api/admin/funnel", headers={"X-Admin-Secret": "v61_secret_test"})
    assert af.status_code == 200
    totals = af.json()["totals"]
    assert totals["home_visit"] == 1
    assert totals["open_studio_or_import"] == 1
    assert totals["click_export"] == 1
    assert totals["click_get_code"] == 1
