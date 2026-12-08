"""Round 1 Acceptance Tests: P0 Blank-Area Recovery + Batch 1 High-Craft 20p Packs (01–08)."""

from __future__ import annotations

import zipfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from app.builder.ppt_core import compile_deck_to_pptx
from app.qa.audit_pptx import audit_pptx
from app.qa.font_resolver import resolve_pil_font
from app.qa.slide_renderer import render_slide_preview_png
from app.schemas.deck_spec import (
    CoverTemplateId,
    DeckMeta,
    DeckSpec,
    DesignStyle,
    InsightItem,
    KpiItem,
    LayoutId,
    ScenarioType,
    SlideSpec,
    SlideType,
    TemplatePackId,
)
from app.templates import (
    apply_template_pack_to_deck,
    build_incremental_template_deck,
    build_template_skeleton_deck,
    ensure_slide_visual_ready,
    list_template_packs,
)


def _roi_std(img_path: Path, box_in: tuple[float, float, float, float]) -> float:
    scale = 144.0
    x0, y0, x1, y1 = [int(round(v * scale)) for v in box_in]
    with Image.open(img_path) as im:
        arr = np.asarray(im.convert("RGB"), dtype=np.float32)
    roi = arr[y0:y1, x0:x1]
    return float(np.std(roi))


def test_round1_8_packs_20p_original_docs_and_compliance(tmp_path: Path) -> None:
    packs = list_template_packs()
    assert len(packs) == 10

    doc_ids = set()
    titles = set()
    forbidden = ("清华大学", "陈明远", "周景深", "苏清禾", "Apple", "华为", "微软雅黑", "Microsoft YaHei")

    for pack in packs:
        assert "Nature" not in pack.name and "NPG" not in pack.name
        deck = build_template_skeleton_deck(
            pack.id,
            render_placeholders_dir=tmp_path / "cache",
        )
        assert len(deck.slides) == 20, f"{pack.id.value} expected 20 slides"
        assert deck.meta.is_synthetic_demo is True
        assert deck.meta.content_source == "template_demo"
        assert deck.meta.demo_doc_id
        doc_ids.add(deck.meta.demo_doc_id)
        titles.add(deck.meta.deck_title)

        raw_json = deck.model_dump_json(by_alias=True)
        for bad in forbidden:
            assert bad not in raw_json, f"Forbidden token {bad!r} found in {pack.id.value}"

        if pack.id in (
            TemplatePackId.glassmorphism_lumen,
            TemplatePackId.morandi_atelier,
            TemplatePackId.bento_grid_pro,
            TemplatePackId.consulting_mental_models,
        ):
            content_lids = [sl.layout_id for sl in deck.slides if sl.slide_type == SlideType.content]
            assert len(content_lids) == 13
            assert len(set(content_lids)) == 13, f"{pack.id.value} must have 13 unique content layouts"
            assert deck.meta.advisor == ""
        else:
            assert deck.meta.author == "XX"
            assert deck.meta.advisor == "XX 教授"

    assert len(doc_ids) == 10
    assert len(titles) == 10


def test_round1_06_07_08_pptx_xml_fonts_alpha_and_serif_check(tmp_path: Path) -> None:
    # Check PIL font resolver loads visually distinct Noto Sans SC vs Noto Serif SC
    sans_f = resolve_pil_font(56, is_cjk=True, bold=True, ea_font="Noto Sans SC")
    serif_f = resolve_pil_font(56, is_cjk=True, bold=True, ea_font="Noto Serif SC")
    im_a = Image.new("L", (220, 96), 255)
    im_b = Image.new("L", (220, 96), 255)
    ImageDraw.Draw(im_a).text((10, 10), "素屿东方", font=sans_f, fill=0)
    ImageDraw.Draw(im_b).text((10, 10), "素屿东方", font=serif_f, fill=0)
    pixel_diff = float(np.mean(np.abs(np.asarray(im_a, dtype=np.float32) - np.asarray(im_b, dtype=np.float32))))
    assert pixel_diff > 5.0, f"Noto Serif SC fell back to sans-serif (diff={pixel_diff})"

    checks = [
        (TemplatePackId.glassmorphism_lumen, 'val="84000"'),
        (TemplatePackId.morandi_atelier, "Noto Serif SC"),
        (TemplatePackId.bento_grid_pro, "IBM Plex Mono"),
    ]
    for pid, xml_token in checks:
        deck = build_template_skeleton_deck(pid, render_placeholders_dir=tmp_path / "cache")
        pptx_p = compile_deck_to_pptx(deck, tmp_path / f"{pid.value}.pptx")
        assert pptx_p.is_file()
        report = audit_pptx(pptx_p, deck)
        assert report.passed, f"{pid.value} audit failed: {[v.model_dump() for v in report.violations]}"

        with zipfile.ZipFile(pptx_p, "r") as zf:
            xml_blob = "".join(
                zf.read(n).decode("utf-8", errors="ignore")
                for n in zf.namelist()
                if n.startswith("ppt/slides/slide") and n.endswith(".xml")
            )
        assert xml_token in xml_blob, f"Expected XML token {xml_token!r} missing in {pid.value} PPTX"


def test_p0_blank_area_recovery_and_pure_text_switch(tmp_path: Path) -> None:
    # 1. Even with figure_spec=None on figure-bearing layouts, fallback visuals render non-blank content
    base_meta = DeckMeta(
        deck_id="t_p0_blank",
        deck_title="空白区回归测试",
        deck_subtitle="测试",
        author="XX",
        affiliation="XX 实验室",
        scenario=ScenarioType.defense,
        target_slide_count=3,
        palette_id="custom_7A4A48_B08A7E",
        design_style=DesignStyle.defense_modular,
        cover_template=CoverTemplateId.top_bottom_bands_framed,
        template_pack_id=TemplatePackId.executive_minimal,
    )
    probe_cases = [
        (LayoutId.pdf_left_hero_fig_right_3stack, "trapezoid_hang", (0.55, 2.15, 6.45, 6.35)),
        (LayoutId.pdf_banner_dualfig_bottom, "top_tab_cards", (0.65, 2.40, 12.60, 4.45)),
        (LayoutId.pdf_summary_left2_rightfig, "nav_tabs", (6.70, 2.35, 12.65, 6.75)),
        (LayoutId.frameless_63_37, "solid_bar", (0.55, 1.65, 8.00, 6.00)),
        (LayoutId.full_roadmap, "solid_bar", (0.65, 1.75, 12.60, 5.55)),
    ]
    for idx, (lid, hv, roi_box) in enumerate(probe_cases):
        sl = SlideSpec(
            slide_no=idx + 1,
            slide_type=SlideType.content,
            layout_id=lid,
            header_variant=hv,
            section_name="核心实验对比",
            title=f"测试页 {lid.value}",
            takeaway="验证无外部 PNG 时仍具备高信息密度的结构化矢量兜底渲染。",
            insights=[
                InsightItem(index="01", heading="阶段目标", body="建立控制变量并验证性能增益达 24.6%", highlight="24.6%"),
                InsightItem(index="02", heading="结构特征", body="界面结合稳定性提升至 96.2%", highlight="96.2%"),
                InsightItem(index="03", heading="验证结论", body="多批次复现误差控制在 1.5% 以内", highlight="1.5%"),
            ],
            kpis=[
                KpiItem(label="综合效率", value="96.2%", color_token="s1"),
                KpiItem(label="稳定性提升", value="+24.6%", color_token="s2"),
                KpiItem(label="重复误差", value="1.5%", color_token="s3"),
            ],
            figure_spec=None,
        )
        deck = DeckSpec(meta=base_meta, slides=[sl])
        if lid in (LayoutId.frameless_63_37, LayoutId.full_roadmap):
            deck.meta.design_style = DesignStyle.zero_fill_frameless
        png_p = render_slide_preview_png(sl, deck, tmp_path / f"empty_{lid.value}.png")
        std_val = _roi_std(png_p, roi_box)
        assert std_val > 12.0, f"Blank ROI detected for {lid.value} without figure_spec: std={std_val:.2f}"

    # 2. Pack 03 & 04 full builds have non-blank figures
    for pid, sl_idx, roi in [
        (TemplatePackId.executive_minimal, 3, (0.55, 2.15, 6.45, 6.35)),
        (TemplatePackId.journal_2026_tabs, 3, (0.65, 2.40, 12.60, 4.45)),
    ]:
        d = build_template_skeleton_deck(pid, render_placeholders_dir=tmp_path / "slot_root")
        png_p = render_slide_preview_png(d.slides[sl_idx], d, tmp_path / f"real_{pid.value}.png")
        assert _roi_std(png_p, roi) > 15.0

    # 3. Incremental 09 & 10 builds have non-blank visual frames
    for vid in ("tech_paper", "three_line_focus"):
        inc_d = build_incremental_template_deck(vid, figures_dir=tmp_path / f"inc_{vid}" / "figures")
        assert inc_d.meta.is_synthetic_demo is True
        for sl in inc_d.slides:
            if sl.slide_type == SlideType.content:
                png_p = render_slide_preview_png(sl, inc_d, tmp_path / f"inc_{vid}_{sl.slide_no:02d}.png")
                assert _roi_std(png_p, (0.50, 1.50, 8.20, 6.00)) > 10.0

    # 4. Pure-text user deck applied to 03/04/06 preserves user text, avoids empty figure slots, and does NOT leak Lumina copy
    user_deck = DeckSpec(
        meta=DeckMeta(
            deck_id="u_pure_text",
            deck_title="个人临床随访方法探讨",
            deck_subtitle="前瞻性队列多中心设计",
            author="用户作者",
            affiliation="自主研究组",
            scenario=ScenarioType.group_meeting,
            target_slide_count=3,
            palette_id="custom_3C5488_E64B35",
            content_source="user_input",
            is_synthetic_demo=False,
        ),
        slides=[
            SlideSpec(slide_no=1, slide_type=SlideType.cover, layout_id=LayoutId.cover, title="个人临床随访方法探讨", takeaway="前瞻性队列多中心设计"),
            SlideSpec(
                slide_no=2,
                slide_type=SlideType.content,
                layout_id=LayoutId.frameless_63_37,
                section_name="研究路线",
                title="用户纯文本入组筛选标准",
                takeaway="严格纳入排除边界保证多中心基线可比性",
                insights=[
                    InsightItem(index="01", heading="纳入标准", body="经病理确诊且签署知情同意的成年受试者", highlight="知情同意"),
                    InsightItem(index="02", heading="分层随机", body="按研究中心与基线分期执行动态区组随机", highlight="动态随机"),
                ],
                figure_spec=None,
            ),
            SlideSpec(slide_no=3, slide_type=SlideType.closing, layout_id=LayoutId.closing, title="感谢交流", takeaway="敬请指正"),
        ],
    )
    applied = apply_template_pack_to_deck(user_deck, TemplatePackId.glassmorphism_lumen)
    assert applied.slides[1].layout_id in (
        LayoutId.pdf_butterfly_vs,
        LayoutId.pdf_donut_3sector_right,
        LayoutId.pdf_radial_4corner_ring,
        LayoutId.pdf_ascending_4step_timeline,
    )
    assert applied.slides[1].title == "用户纯文本入组筛选标准"
    pptx_u = compile_deck_to_pptx(applied, tmp_path / "user_glass.pptx")
    with zipfile.ZipFile(pptx_u, "r") as zf:
        cov_xml = zf.read("ppt/slides/slide1.xml").decode("utf-8", errors="ignore")
    assert "LUMINA 3.0" not in cov_xml


def test_ensure_slide_visual_ready_hash_cache_hit(tmp_path: Path) -> None:
    d = build_template_skeleton_deck(
        TemplatePackId.executive_minimal,
        render_placeholders_dir=tmp_path / "cache",
        render_slide_nos={1, 2, 3, 4},
    )
    target_sl = next(sl for sl in d.slides if sl.slide_no > 4 and sl.slide_type == SlideType.content and sl.layout_id == LayoutId.pdf_left_hero_fig_right_3stack)
    assert target_sl.figure_spec is None

    ok1 = ensure_slide_visual_ready(target_sl, d, tmp_path / "cache", allow_synthetic=True, slot_idx=target_sl.slide_no)
    assert ok1 is True
    assert target_sl.figure_spec is not None
    png1 = Path(target_sl.figure_spec.assets[0].png_path)
    assert png1.is_file() and "slot_cache_v680" in str(png1)
    mtime1 = png1.stat().st_mtime_ns

    ok2 = ensure_slide_visual_ready(target_sl, d, tmp_path / "cache", allow_synthetic=True, slot_idx=target_sl.slide_no)
    assert ok2 is True
    assert png1.stat().st_mtime_ns == mtime1
