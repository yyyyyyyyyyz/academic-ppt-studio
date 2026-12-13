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

    cache_root = tmp_path / "slot_cache_v820"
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
