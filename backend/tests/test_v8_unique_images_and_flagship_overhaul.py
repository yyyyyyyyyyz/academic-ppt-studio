"""V8.1 Verification: 10-Pack Zero Shared Images, 13/13 Unique Layouts, Compliance, and Native PPTX Audit."""

from __future__ import annotations

import hashlib
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.agents.planner_agent import PlannerAgent
from app.assets.artwork_registry import verify_disjoint_pack_artworks
from app.builder.ppt_core import compile_deck_to_pptx
from app.qa.audit_pptx import audit_pptx
from app.schemas.deck_spec import ScenarioType, SlideType, TemplatePackId
from app.templates import build_template_skeleton_deck, list_template_packs

FORBIDDEN_TOKENS = [
    "Apple",
    "Nature",
    "NPG",
    "麦肯锡",
    "McKinsey",
    "Volkswagen",
    "清华大学",
    "浙江大学",
    "华为",
    "微软雅黑",
    "Microsoft YaHei",
    "陈明远",
    "周景深",
    "苏清禾",
]


def test_disjoint_artwork_assets_verified() -> None:
    report = verify_disjoint_pack_artworks()
    assert len(report) == 4
    all_paths = [Path(p) for paths in report.values() for p in paths]
    assert len(all_paths) == 13
    assert all(p.is_file() for p in all_paths)
    md5s = [hashlib.md5(p.read_bytes()).hexdigest() for p in all_paths]
    assert len(md5s) == len(set(md5s)), "Duplicate MD5 found across staged pack artworks"


def test_all_10_packs_unique_layouts_zero_forbidden_and_zero_shared_media(tmp_path: Path) -> None:
    packs = list_template_packs()
    assert len(packs) == 10

    cache_root = tmp_path / "slot_cache_v900"
    layout_tuples_01_05: list[tuple[str, ...]] = []
    pack_media_hashes: dict[str, set[str]] = {}

    for pack in packs:
        pid = pack.id.value
        for tok in FORBIDDEN_TOKENS:
            assert tok not in pack.name, f"Forbidden token {tok!r} in pack.name: {pack.name}"
            assert tok not in pack.description, f"Forbidden token {tok!r} in pack.description: {pid}"

        deck = build_template_skeleton_deck(
            pack.id,
            render_placeholders_dir=cache_root,
        )
        assert len(deck.slides) == 20, f"{pid} expected 20 slides, got {len(deck.slides)}"

        content_layouts = [
            sl.layout_id.value for sl in deck.slides if sl.slide_type == SlideType.content
        ]
        assert len(content_layouts) == 13, f"{pid} expected 13 content slides"
        assert len(set(content_layouts)) == 13, (
            f"{pid} has duplicate content layouts: {content_layouts}"
        )

        if pid in {
            "editorial_precision",
            "modular_defense",
            "executive_minimal",
            "journal_2026_tabs",
            "sidebar_arch_curve",
        }:
            layout_tuples_01_05.append(tuple(content_layouts))

        serialized = json.dumps(deck.model_dump(mode="json"), ensure_ascii=False)
        assert "\u2103" not in serialized, f"Raw unicode celsius tofu glyph leaked in {pid}"
        for tok in FORBIDDEN_TOKENS:
            assert tok not in serialized, f"Forbidden token {tok!r} leaked in DeckSpec of {pid}"

        if pid in {"bento_grid_pro", "consulting_mental_models"}:
            for sl in deck.slides:
                assert sl.table_data is None, f"Pack {pid} slide {sl.slide_no} must not contain scientific data tables"
                assert sl.figure_spec is None, f"Pack {pid} slide {sl.slide_no} must not contain OriginPro/scientific figure_spec"

        pptx_path = tmp_path / f"{pid}.pptx"
        compile_deck_to_pptx(deck, pptx_path)
        assert pptx_path.is_file() and pptx_path.stat().st_size > 20_000

        audit = audit_pptx(pptx_path, deck_spec=deck)
        assert audit.passed, f"audit_pptx failed for {pid}: {[v.message for v in audit.violations]}"
        assert len(audit.violations) == 0, (
            f"Unexpected violations for {pid}: {[v.message for v in audit.violations]}"
        )

        # Collect embedded image MD5 hashes inside ppt/media/*
        hashes: set[str] = set()
        with zipfile.ZipFile(pptx_path, "r") as zf:
            for member in zf.namelist():
                if member.startswith("ppt/media/"):
                    raw = zf.read(member)
                    if len(raw) >= 2048:
                        hashes.add(hashlib.md5(raw).hexdigest())
        pack_media_hashes[pid] = hashes

    # Packs 01-05 must NOT all share identical layout rosters
    assert len(set(layout_tuples_01_05)) == 5, (
        "Packs 01-05 should each have a distinct ordered content layout roster"
    )

    # Strict cross-pack media uniqueness across ALL 10 compiled PPTX files
    seen_hash_owner: dict[str, str] = {}
    for pid, hashes in pack_media_hashes.items():
        for h in hashes:
            if h in seen_hash_owner:
                raise AssertionError(
                    f"Shared embedded image hash {h} detected between packs {seen_hash_owner[h]} and {pid}"
                )
            seen_hash_owner[h] = pid


def test_user_deck_has_zero_demo_copy_leak() -> None:
    agent = PlannerAgent()
    user_text = (
        "# 1. 引言与研究目标\n"
        "探索新型小分子抑制剂对靶点酶活性的调控作用。\n\n"
        "# 2. 实验方法与合成策略\n"
        "采用多步汇聚有机合成并对产物进行 NMR/HRMS 表征。\n\n"
        "# 3. 结论与下一步计划\n"
        "完成动物药代动力学验证。\n"
    )
    deck = agent.plan_deck(
        source_text=user_text,
        deck_title="用户自定义药化研究报告",
        scenario=ScenarioType.defense,
        target_slide_count=8,
        template_pack_id=TemplatePackId.journal_spine_editorial,
    )
    assert deck.meta.is_synthetic_demo is False
    dump_str = json.dumps(deck.model_dump(mode="json"), ensure_ascii=False)
    for leaked in ("SCFA", "XS-14", "LUMINA OS", "MCC950", "素屿", "海屿海岸", "Coastal Journal"):
        assert leaked not in dump_str, f"Demo copy {leaked!r} leaked into user deck!"


def test_bundled_ofl_fonts_distinct_and_10_packs_differentiated() -> None:
    import numpy as np
    from PIL import Image, ImageDraw
    from app.qa.font_resolver import BUNDLED_FONTS_DIR, resolve_pil_font

    expected_ttfs = [
        "HarmonyOS_Sans_SC_Regular.ttf",
        "HarmonyOS_Sans_SC_Medium.ttf",
        "HarmonyOS_Sans_SC_Bold.ttf",
        "ChillRoundGothic_Regular.otf",
        "ChillRoundGothic_Medium.otf",
        "ChillRoundGothic_Bold.otf",
        "LXGWNeoXiHei.ttf",
        "ZCOOLXiaoWei-Regular.ttf",
        "LXGWWenKaiLite-Regular.ttf",
        "LXGWWenKaiLite-Medium.ttf",
        "SmileySans-Oblique.ttf",
        "LXGWMarkerGothic-Regular.ttf",
        "Inter[opsz,wght].ttf",
        "PlusJakartaSans[wght].ttf",
        "SpaceGrotesk[wght].ttf",
        "SourceSerif4[opsz,wght].ttf",
        "CormorantGaramond[wght].ttf",
        "CormorantGaramond-Italic[wght].ttf",
        "Quicksand[wght].ttf",
        "Caveat[wght].ttf",
        "JetBrainsMono[wght].ttf",
        "IBMPlexMono-Regular.ttf",
        "IBMPlexMono-SemiBold.ttf",
    ]
    for fname in expected_ttfs:
        fp = BUNDLED_FONTS_DIR / fname
        assert fp.is_file(), f"Missing bundled OFL font: {fp}"

    cjk_voices = [
        "HarmonyOS Sans SC",
        "ChillRoundGothic",
        "Noto Sans SC",
        "Noto Serif SC",
        "LXGW Neo XiHei",
        "ZCOOL XiaoWei",
        "LXGW WenKai Lite",
        "Smiley Sans",
        "LXGW Marker Gothic",
    ]
    rendered_arrays: dict[str, np.ndarray] = {}
    sample_text = "靶向蛋白降解机制"
    for family in cjk_voices:
        fnt = resolve_pil_font(42, is_cjk=True, weight=600, ea_font=family)
        img = Image.new("L", (460, 72), color=255)
        draw = ImageDraw.Draw(img)
        draw.text((12, 12), sample_text, font=fnt, fill=0)
        rendered_arrays[family] = np.asarray(img, dtype=np.float32)

    for i, fa in enumerate(cjk_voices):
        for fb in cjk_voices[i + 1 :]:
            mean_diff = float(np.mean(np.abs(rendered_arrays[fa] - rendered_arrays[fb])))
            assert mean_diff > 4.0, f"Fonts {fa!r} and {fb!r} look nearly identical (diff={mean_diff:.2f})"

    packs = list_template_packs()
    assert len(packs) == 10
    typo_tuples: list[tuple[str, str, str, str]] = []
    for pack in packs:
        deck = build_template_skeleton_deck(pack.id)
        fonts = (deck.locked_standards.fonts if deck.locked_standards else None) or {}
        tup = (
            fonts.get("heading_ea") or fonts.get("ea", ""),
            fonts.get("ea", ""),
            fonts.get("heading_latin") or fonts.get("latin", ""),
            fonts.get("latin", ""),
        )
        typo_tuples.append(tup)

    assert len(set(typo_tuples)) >= 7, f"Expected >=7 distinct pack font pairings, got {len(set(typo_tuples))}: {typo_tuples}"
    for idx in range(len(typo_tuples) - 1):
        assert typo_tuples[idx] != typo_tuples[idx + 1], (
            f"Consecutive packs {packs[idx].id.value} and {packs[idx+1].id.value} share identical font tuple {typo_tuples[idx]}"
        )


def test_matplotlib_origin_and_vector_mech_zero_cjk_glyph_warnings(tmp_path: Path) -> None:
    import warnings
    from app.figure_factory.origin_engine import render_origin_plot

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        render_origin_plot(
            "kinetics_spline",
            tmp_path / "k.png",
            plot_data={"title": "靶向蛋白降解动力学曲线", "x_label": "时间 (h)", "y_label": "抑制率 (%)"},
            latin_font="Inter",
            ea_font="Noto Sans SC",
            dpi=150,
        )

    bad = [
        str(w.message)
        for w in caught
        if "missing from font" in str(w.message) or "Font family" in str(w.message)
    ]
    assert not bad, f"Unexpected Matplotlib CJK font warnings: {bad}"


def test_v84_kpi_normalization_and_anti_orphan_typography() -> None:
    from PIL import Image, ImageDraw
    from app.qa.font_resolver import BUNDLED_FONTS_DIR, optical_bold_stroke_px
    from app.qa.typo_engine import DPI_SS, _layout_rich_lines, _line_width, px

    d06 = build_template_skeleton_deck(TemplatePackId.glassmorphism_lumen)
    s06_values = {kp.value for sl in d06.slides for kp in (sl.kpis or [])}
    s06_labels = {kp.label for sl in d06.slides for kp in (sl.kpis or [])}
    assert "38 ms" in s06_values and "-64%" in s06_values
    assert "38 ms" not in s06_labels and "-64%" not in s06_labels

    d07 = build_template_skeleton_deck(TemplatePackId.morandi_atelier)
    s07_values = {kp.value for sl in d07.slides for kp in (sl.kpis or [])}
    s07_labels = {kp.label for sl in d07.slides for kp in (sl.kpis or [])}
    assert "n = 48" in s07_values and "94.2%" in s07_values
    assert "n = 48" not in s07_labels and "94.2%" not in s07_labels

    d03 = build_template_skeleton_deck(TemplatePackId.executive_minimal)
    cov_sub = (d03.slides[0].takeaway or d03.meta.deck_subtitle or "").strip()
    assert cov_sub.endswith("CHARACTERIZATION"), f"Unexpected truncated subtitle: {cov_sub!r}"

    im = Image.new("RGB", (400, 200), (255, 255, 255))
    draw = ImageDraw.Draw(im)
    for sample in (
        "大面积暖羊皮米白承载呼吸感，拒绝压抑工业色块",
        "发布开源 Schema 与增量日志规范，支持一键接入",
    ):
        for w_in in (3.00, 3.25, 3.55):
            lines = _layout_rich_lines(
                draw,
                sample,
                px(w_in),
                9.5,
                base_bold=False,
                regular_weight=400,
                bold_weight=700,
                serif=False,
                mono_latin=False,
                role="body",
                track_px=0.0,
                base_color="#111111",
                bold_color="#111111",
                pangu_px=float(int(round((9.5 * DPI_SS / 72.0) * 0.14))),
            )
            if len(lines) >= 2:
                last_txt = "".join(seg[0] for seg in lines[-1]).strip().rstrip("。，、；：！？.,;:!?)）]")
                assert len(last_txt) >= 2, f"Orphan last line {last_txt!r} for {sample!r} at {w_in}in"

    p_text = "经多因素方差检验各对照与干预组间差异达到 p < 0.001 显著性"
    for w_in in (3.10, 3.40, 3.80):
        p_lines = _layout_rich_lines(
            draw,
            p_text,
            px(w_in),
            9.5,
            base_bold=False,
            regular_weight=400,
            bold_weight=700,
            serif=False,
            mono_latin=False,
            role="body",
            track_px=0.0,
            base_color="#111111",
            bold_color="#111111",
            pangu_px=4.0,
        )
        assert any("p < 0.001" in "".join(s[0] for s in ln) for ln in p_lines), (
            f"'p < 0.001' split across lines at {w_in}in: {[ ''.join(s[0] for s in ln) for ln in p_lines ]}"
        )

    assert optical_bold_stroke_px(str(BUNDLED_FONTS_DIR / "SmileySans-Oblique.ttf"), 80, is_bold=True, dpi=DPI_SS) == 0
    sz_14pt = int(round(14.0 * DPI_SS / 72.0))
    assert optical_bold_stroke_px(str(BUNDLED_FONTS_DIR / "ZCOOLXiaoWei-Regular.ttf"), sz_14pt, is_bold=True, dpi=DPI_SS) == 0

    from app.qa.font_resolver import is_unified_cjk_latin_font
    assert is_unified_cjk_latin_font("HarmonyOS Sans SC") is True
    assert is_unified_cjk_latin_font("ChillRoundGothic") is True
    assert is_unified_cjk_latin_font("LXGW WenKai Lite") is False

    bio_text = "靶向调控 Caspase-1/NLRP3 炎性小体与 IL-1β 分泌抑制效率提升"
    for w_in in (3.00, 3.25, 3.55):
        bio_lines = _layout_rich_lines(
            draw,
            bio_text,
            px(w_in),
            12.0,
            base_bold=False,
            regular_weight=400,
            bold_weight=700,
            serif=False,
            mono_latin=False,
            role="body",
            track_px=0.0,
            base_color="#111111",
            bold_color="#111111",
            pangu_px=float(int(round((12.0 * DPI_SS / 72.0) * 0.14))),
        )
        assert any("Caspase-1" in "".join(s[0] for s in ln) for ln in bio_lines), (
            f"'Caspase-1' split across lines at {w_in}in: {[ ''.join(s[0] for s in ln) for ln in bio_lines ]}"
        )
