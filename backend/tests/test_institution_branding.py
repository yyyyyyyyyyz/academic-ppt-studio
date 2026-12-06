"""Regression & Compliance Test Suite for Institutional Branding & Zero-Disk-Storage Logo Export."""

from __future__ import annotations

import base64
from dataclasses import replace
import io
import json
import os
from pathlib import Path

os.environ["LLM_PROVIDER_MODE"] = "local"
os.environ["FIGURE_PROVIDER_MODE"] = "local"

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.oxml.ns import qn
from pptx.util import Inches

from app import main as app_main
from app.builder.ppt_core import compile_deck_to_pptx
from app.qa.audit_pptx import audit_pptx
from app.schemas.deck_spec import (
    CoverTemplateId,
    DeckMeta,
    DeckSpec,
    DesignStyle,
    InstitutionBranding,
    LayoutId,
    SlideSpec,
    SlideType,
    TemplatePackId,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
EMU_PER_INCH = 914400.0


def _make_png_data_url(width: int, height: int, rgba: tuple[int, int, int, int]) -> str:
    im = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)
    draw.ellipse([4, 4, width - 5, height - 5], fill=rgba)
    bio = io.BytesIO()
    im.save(bio, format="PNG")
    b64 = base64.b64encode(bio.getvalue()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def _make_mini_deck(pack_id: TemplatePackId, cover_tpl: CoverTemplateId, header_variant: str) -> DeckSpec:
    return DeckSpec(
        meta=DeckMeta(
            deck_id=f"test_brand_{pack_id.value}",
            deck_title="多尺度催化机理与定量实证研究",
            deck_subtitle="Multiscale Catalysis & Quantitative Verification",
            author="陈晨",
            affiliation="浙江工业大学 · 药学院",
            university_zh="浙江工业大学",
            university_en="Zhejiang University of Technology",
            department="药学院",
            advisor="王教授",
            date_str="2026 年 12 月",
            palette_id="custom_004B8D_C5A059",
            design_style=DesignStyle.defense_modular,
            cover_template=cover_tpl,
            template_pack_id=pack_id,
        ),
        slides=[
            SlideSpec(slide_no=1, slide_type=SlideType.cover, layout_id=LayoutId.cover, title="多尺度催化机理与定量实证研究"),
            SlideSpec(slide_no=2, slide_type=SlideType.toc, layout_id=LayoutId.toc, title="目录", toc_items=["研究背景|Background", "实验方案|Methods", "结果分析|Results", "结论展望|Summary"]),
            SlideSpec(slide_no=3, slide_type=SlideType.part_divider, layout_id=LayoutId.part_divider, eyebrow="PART 01", title="研究背景"),
            SlideSpec(
                slide_no=4,
                slide_type=SlideType.content,
                layout_id=LayoutId.pdf_butterfly_vs,
                header_variant=header_variant,
                section_name="01 研究背景与科学问题",
                title="1.1 传统范式与前沿突破对比",
                takeaway="核心误差降低 34.2%（p < 0.001）",
            ),
            SlideSpec(slide_no=5, slide_type=SlideType.closing, layout_id=LayoutId.closing, title="敬请各位老师批评指正！"),
        ],
    )


def test_zero_builtin_university_logo_assets_and_valid_json() -> None:
    uni_path = REPO_ROOT / "frontend" / "src" / "data" / "universities.json"
    assert uni_path.is_file()
    data = json.loads(uni_path.read_text(encoding="utf-8"))
    assert 150 <= len(data) <= 260, f"Expected >= 150 universities, got {len(data)}"
    ids = [row["id"] for row in data]
    assert len(ids) == len(set(ids)), "Duplicate university id found in universities.json"
    by_id = {row["id"]: row for row in data}
    assert "zjut" in by_id and by_id["zjut"]["nameZh"] == "浙江工业大学"
    assert "tsinghua" in by_id and by_id["tsinghua"]["nameZh"] == "清华大学"
    assert "pku" in by_id and "zju" in by_id
    for row in data:
        assert set(["id", "nameZh", "nameEn", "abbr", "primaryColor", "accentColor"]).issubset(row.keys())
        assert row["primaryColor"].startswith("#") and len(row["primaryColor"]) == 7
        assert row["accentColor"].startswith("#") and len(row["accentColor"]) == 7
        row_dump = json.dumps(row)
        assert "data:image" not in row_dump
        assert "<svg" not in row_dump
        assert "logo" not in row

    # Verify zero built-in university logo images or SVGs in source trees
    for root_dir in (REPO_ROOT / "frontend" / "src", REPO_ROOT / "frontend" / "public", REPO_ROOT / "backend" / "app"):
        for p in root_dir.rglob("*"):
            if p.is_file() and p.suffix.lower() in (".svg", ".png", ".jpg", ".jpeg", ".webp", ".ico"):
                low = p.name.lower()
                assert not any(tok in low for tok in ("logo", "crest", "emblem", "univ", "badge", "tsinghua", "zjut", "pku")), (
                    f"Unexpected bundled logo asset found: {p}"
                )


def test_branding_repr_redacts_base64() -> None:
    b = InstitutionBranding(
        logo_base64="data:image/png;base64,SUPER_SECRET_LOGO_PAYLOAD_12345",
        logo_white_base64="data:image/png;base64,SUPER_SECRET_WHITE_PAYLOAD_67890",
        university_zh="浙江工业大学",
    )
    txt = repr(b)
    assert "SUPER_SECRET_LOGO_PAYLOAD_12345" not in txt
    assert "SUPER_SECRET_WHITE_PAYLOAD_67890" not in txt
    assert "redacted" in txt


def test_all_5_suites_logo_placement_aspect_lock_dark_inversion_and_audit() -> None:
    color_logo_sq = _make_png_data_url(300, 300, (0, 75, 141, 255))
    white_logo_sq = _make_png_data_url(300, 300, (255, 255, 255, 255))
    color_logo_wide = _make_png_data_url(560, 160, (0, 75, 141, 255))  # 3.5:1 wide wordmark
    white_logo_wide = _make_png_data_url(560, 160, (255, 255, 255, 255))

    suites = [
        (TemplatePackId.editorial_precision, CoverTemplateId.hero_band_bottom_bar, "nav_tabs", False, False),
        (TemplatePackId.modular_defense, CoverTemplateId.floating_rounded_hero_card, "diamond_minimal", False, False),
        (TemplatePackId.executive_minimal, CoverTemplateId.top_bottom_bands_framed, "trapezoid_hang", True, False),
        (TemplatePackId.journal_2026_tabs, CoverTemplateId.left_aligned_rounded_panel, "top_tab_cards", False, False),
        (TemplatePackId.sidebar_arch_curve, CoverTemplateId.chevron_v_cut_banner, "left_sidebar", True, True),
    ]

    for pack_id, cover_tpl, hdr_var, cover_is_dark, content_is_dark in suites:
        for logo_c, logo_w, expected_ratio, is_wide in (
            (color_logo_sq, white_logo_sq, 1.0, False),
            (color_logo_wide, white_logo_wide, 3.5, True),
        ):
            for cover_pos in ("top_left", "top_right"):
                deck = _make_mini_deck(pack_id, cover_tpl, hdr_var)
                branding = InstitutionBranding(
                    logo_base64=logo_c,
                    logo_white_base64=logo_w,
                    show_on_cover=True,
                    show_on_content_slides=True,
                    show_on_closing=True,
                    cover_position=cover_pos,
                    content_position="header_right",
                    university_zh="浙江工业大学",
                    university_en="Zhejiang University of Technology",
                    department="药学院",
                )
                buf = io.BytesIO()
                compile_deck_to_pptx(deck, buf, institution_branding=branding)

                # Audit in-memory with zero logo-title overlap
                report = audit_pptx(buf, deck_spec=deck)
                logo_overlaps = [v for v in report.violations if v.rule == "logo_title_overlap"]
                oob = [v for v in report.violations if v.rule == "bounds"]
                assert not logo_overlaps, f"{pack_id.value} ({cover_pos}, wide={is_wide}): {logo_overlaps}"
                assert not oob, f"{pack_id.value} ({cover_pos}, wide={is_wide}): {oob}"

                buf.seek(0)
                prs = Presentation(buf)
                # Verify cover logo picture, height, aspect ratio, picLocks, and light/dark pixel color
                cov_pics = [s for s in prs.slides[0].shapes if s.shape_type == MSO_SHAPE_TYPE.PICTURE and s.name.startswith("L2_inst_logo")]
                assert len(cov_pics) == 1
                cp = cov_pics[0]
                cw = cp.width / EMU_PER_INCH
                ch = cp.height / EMU_PER_INCH
                assert abs((cw / ch) - expected_ratio) < 0.03
                if not is_wide:
                    assert 0.55 <= ch <= 0.65
                c_nv_pic_pr = cp._element.find(qn("p:nvPicPr")).find(qn("p:cNvPicPr"))
                locks = c_nv_pic_pr.find(qn("a:picLocks"))
                assert locks is not None and locks.get("noChangeAspect") == "1"

                with Image.open(io.BytesIO(cp.image.blob)) as im_cov:
                    r, g, b, _ = im_cov.convert("RGBA").getpixel((im_cov.width // 2, im_cov.height // 2))
                    if cover_is_dark:
                        assert (r, g, b) == (255, 255, 255), f"Expected white logo on dark cover {pack_id.value}"
                    else:
                        assert (r, g, b) == (0, 75, 141), f"Expected color logo on light cover {pack_id.value}"

                # Verify content header logo height, aspect ratio & dark sidebar white inversion
                cnt_pics = [s for s in prs.slides[3].shapes if s.shape_type == MSO_SHAPE_TYPE.PICTURE and s.name.startswith("L2_inst_logo")]
                assert len(cnt_pics) == 1
                hp = cnt_pics[0]
                assert abs(((hp.width / EMU_PER_INCH) / (hp.height / EMU_PER_INCH)) - expected_ratio) < 0.03
                if not is_wide:
                    assert 0.28 <= (hp.height / EMU_PER_INCH) <= 0.33
                with Image.open(io.BytesIO(hp.image.blob)) as im_cnt:
                    r, g, b, _ = im_cnt.convert("RGBA").getpixel((im_cnt.width // 2, im_cnt.height // 2))
                    if content_is_dark:
                        assert (r, g, b) == (255, 255, 255), f"Expected white logo on dark sidebar {pack_id.value}"
                    else:
                        assert (r, g, b) == (0, 75, 141), f"Expected color logo on light header {pack_id.value}"

                # Verify closing slide logo exists
                cls_pics = [s for s in prs.slides[4].shapes if s.shape_type == MSO_SHAPE_TYPE.PICTURE and s.name.startswith("L2_inst_logo")]
                assert len(cls_pics) == 1
                buf.close()


def test_audit_pptx_catches_logo_title_overlap() -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    sl = prs.slides.add_slide(prs.slide_layouts[6])
    tb = sl.shapes.add_textbox(Inches(0.5), Inches(0.5), Inches(6.0), Inches(0.8))
    tb.name = "L3_title"
    tb.text_frame.text = "Test Title"

    im = Image.new("RGBA", (120, 120), (10, 40, 90, 255))
    img_bio = io.BytesIO()
    im.save(img_bio, format="PNG")
    img_bio.seek(0)
    pic = sl.shapes.add_picture(img_bio, Inches(1.0), Inches(0.6), height=Inches(0.5))
    pic.name = "L2_inst_logo_content"

    out_bio = io.BytesIO()
    prs.save(out_bio)
    out_bio.seek(0)
    rep = audit_pptx(out_bio)
    assert any(v.rule == "logo_title_overlap" for v in rep.violations)
    assert not rep.passed


def test_api_build_pptx_with_logo_never_writes_logo_to_disk(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(
        app_main,
        "settings",
        replace(app_main.settings, artifacts_root=tmp_path, decks_root=tmp_path / "decks"),
    )
    client = TestClient(app_main.app)

    deck = _make_mini_deck(
        TemplatePackId.editorial_precision,
        CoverTemplateId.hero_band_bottom_bar,
        "nav_tabs",
    )
    deck.meta.deck_id = "ephemeral_zero_disk_deck"
    unique_color_logo = _make_png_data_url(180, 180, (17, 123, 211, 255))
    unique_white_logo = _make_png_data_url(180, 180, (255, 255, 255, 255))
    b64_sig = unique_color_logo.split(",", 1)[1][:32]

    resp = client.post(
        "/api/build/pptx",
        json={
            "deck_spec": deck.model_dump(by_alias=True, mode="json"),
            "run_qa_loop": False,
            "institution_branding": {
                "logo_base64": unique_color_logo,
                "logo_white_base64": unique_white_logo,
                "show_on_cover": True,
                "show_on_content_slides": False,
                "show_on_closing": True,
                "university_zh": "浙江工业大学",
                "university_en": "Zhejiang University of Technology",
            },
        },
    )
    assert resp.status_code == 200, resp.text
    payload = resp.json()
    assert payload["pptx_url"] is None
    assert payload["pptx_base64"]
    raw_pptx = base64.b64decode(payload["pptx_base64"])

    # Verify decoded PPTX has logo on cover & closing ONLY (show_on_content_slides=False)
    prs = Presentation(io.BytesIO(raw_pptx))
    assert any(s.name.startswith("L2_inst_logo") for s in prs.slides[0].shapes)
    assert not any(s.name.startswith("L2_inst_logo") for s in prs.slides[3].shapes)
    assert any(s.name.startswith("L2_inst_logo") for s in prs.slides[4].shapes)

    # STRICT ZERO-DISK CHECK: no .pptx, no .png logo, and no logo base64 in deck_spec.json!
    created_files = [p for p in tmp_path.rglob("*") if p.is_file()]
    assert not any(p.suffix.lower() == ".pptx" for p in created_files), f"Branded PPTX leaked to disk: {created_files}"
    assert not any(p.suffix.lower() in (".png", ".jpg", ".webp") for p in created_files), f"Logo image leaked to disk: {created_files}"
    for p in created_files:
        txt = p.read_text(encoding="utf-8", errors="ignore")
        assert b64_sig not in txt, f"Logo base64 leaked into {p}"
