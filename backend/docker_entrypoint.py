"""Cloud Container Entrypoint & Showcase Bootstrapper for Academic PPT Design Studio.

Ensures curated Nature Editorial & 6-Discipline v11 Morandi showcase plates exist locally,
then starts the single-port FastAPI server on 0.0.0.0:$PORT.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Any, Dict, Optional

BACKEND_DIR = Path(__file__).resolve().parent
REPO_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
SCRIPTS_DIR = REPO_ROOT / "skill" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from app.agents.qa_agent import SlideVisualQAAgent
from app.builder.v5_layouts import get_v5_figure_box
from app.config import Settings, get_settings
from app.disciplines import DISCIPLINES, get_discipline
from app.figure_factory.chemdraw_engine import render_molecule
from app.figure_factory.factory import ScientificFigureFactory
from app.figure_factory.origin_engine import render_origin_plot
from app.qa.slide_renderer import render_slide_preview_png
from app.schemas.deck_spec import (
    ArchetypeId,
    AssetQAResult,
    CoverTemplateId,
    DeckMeta,
    DeckSpec,
    DesignStyle,
    DisciplineId,
    EngineType,
    FigureAsset,
    FigureSpec,
    InsightItem,
    KpiItem,
    LayoutId,
    ScenarioType,
    SlideSpec,
    SlideType,
    TemplatePackId,
)


SHOWCASE_SPECIMEN_VERSION = "v641_editorial_typog"


# Curated museum-grade landing specimen definition for each of the 6 disciplines
_DISCIPLINE_SPECIMENS: Dict[str, Dict[str, Any]] = {
    "cs_engineering": {
        "palette_id": "custom_5B4E6E_9E93B0",
        "pack_id": TemplatePackId.journal_2026_tabs,
        "header_variant": "top_tab_cards",
        "layout_id": LayoutId.pdf_left_hero_fig_right_3stack,
        "active_nav_idx": 2,
        "section_name": "3.1 多模态长程推理消融与精度对标",
        "title": "3.1 多模态长程推理消融与精度对标",
        "takeaway": "稀疏跨模态注意力机制在六大公开基准实现 SOTA 精度，并将显存占用降低 48%",
        "fig_kind": "origin",
        "fig_param": "cs_ablation_bar",
        "fig_caption": "Fig. 3  核心模块消融对比与长序列推理延迟实测",
        "insights": [
            ("跨模态门控主效应", "长文档问答跃升：较稠密基线精度提升 +6.4%\n推理效率翻倍：高并发场景吞吐提升 2.1x", "门控主效应"),
            ("参数效率与显存压缩", "键值缓存剪枝：32K 显存峰值压缩 -48.2%\n单卡全精部署：支持本地高效微调与推理", "显存压缩"),
            ("跨基准鲁棒泛化", "六大榜单全面领先：跨任务均达 p < 0.001\n零过拟合风险：长尾科学图表稳定泛化", "六基准领先"),
        ],
        "kpis": [("精度增益", "+6.4%", "s1"), ("显存降幅", "-48.2%", "s2"), ("吞吐提升", "2.1x", "s3")],
    },
    "bio_life": {
        "palette_id": "custom_3A5B56_7E9E97",
        "pack_id": TemplatePackId.modular_defense,
        "header_variant": "diamond_minimal",
        "layout_id": LayoutId.pdf_summary_left2_rightfig,
        "active_nav_idx": 0,
        "section_name": "1.2 肿瘤免疫微环境单细胞差异表达图谱",
        "title": "1.2 肿瘤免疫微环境单细胞差异表达图谱",
        "takeaway": "单细胞转录组测序揭示关键转录因子调控网络，有效逆转实体瘤效应 CD8+ T 细胞耗竭表型",
        "fig_kind": "origin",
        "fig_param": "bio_volcano_plot",
        "fig_caption": "Fig. 1  单细胞 RNA-seq 差异表达火山图（n = 48,200）",
        "affiliation_override": "生命科学学院重点实验室",
        "insights": [
            ("免疫耗竭核心瓶颈", "抑制受体高表达：浸润 CD8+ T 细胞深度失能\n临床应答率受限：传统 PD-1 单抗不足 25%", "T细胞耗竭"),
            ("靶向重编程干预策略", "CRISPR 筛查锚定：锁定上游关键代谢检查点\n杀伤活性逆转：效应细胞因子恢复 3.6 倍", "代谢重编程"),
            ("转录组定量验证", "差异基因富集显著聚焦于干扰素响应轴（FDR < 0.001）", "单细胞互证"),
        ],
        "kpis": [("杀伤活性", "3.6x", "s1"), ("浸润提升", "+62%", "s2"), ("FDR 阈值", "< 0.001", "s3")],
    },
    "clinical_med": {
        "palette_id": "custom_7A4A48_B08A7E",
        "pack_id": TemplatePackId.executive_minimal,
        "header_variant": "trapezoid_hang",
        "layout_id": LayoutId.pdf_left_hero_fig_right_3stack,
        "active_nav_idx": 5,
        "section_name": "4.1 多中心前瞻性队列无进展生存期分析",
        "title": "4.1 多中心前瞻性队列无进展生存期分析",
        "takeaway": "多中心随机对照随访证实，生物标志物指导的联合分层方案显著延长高危队列中位生存期",
        "fig_kind": "origin",
        "fig_param": "clinical_km_survival",
        "fig_caption": "Fig. 4  多中心队列 36 个月 Kaplan-Meier 无进展生存曲线（N = 642）",
        "insights": [
            ("生存获益显著拉开", "36 个月 PFS 达 74.8%：较对照组高 23.5 个百分点\n死亡/进展风险减半：风险比达 HR = 0.49", "HR = 0.49"),
            ("多因素亚组一致性", "Cox 回归校正：平衡年龄、分期与基线评分\n高危亚组稳健：各分层均呈现一致获益趋势", "亚组稳健"),
            ("安全性与依从性平衡", "不良反应可控：三级以上事件无差异（p = 0.42）\n路径推广价值：依从性优异适配多中心应用", "安全可控"),
        ],
        "kpis": [("风险比 HR", "0.49", "s1"), ("3年 PFS", "74.8%", "s2"), ("Log-rank", "p < 0.001", "s3")],
    },
    "materials_energy": {
        "palette_id": "custom_6E5B43_B49D7E",
        "pack_id": TemplatePackId.sidebar_arch_curve,
        "header_variant": "left_sidebar",
        "layout_id": LayoutId.pdf_dual_header_fig_cards,
        "active_nav_idx": 2,
        "section_name": "3.2 异质结界面电子重构与能垒调控机制",
        "title": "3.2 异质结界面电子重构与能垒调控机制",
        "takeaway": "通过精准构筑双相异质结界面，显著优化中间体吸附自由能并实现高倍率长循环稳定运行",
        "fig_kind": "origin",
        "fig_param": "dft_energy_profile",
        "fig_caption": "Fig. 3  关键反应路径 DFT 吉布斯自由能剖面对比",
        "insights": [
            ("界面电子理论意义", "d 带中心连续调制：厘清异质界面电荷重分布\n决速步能垒大降：由 1.42 eV 显著降至 0.68 eV", "d带中心调控"),
            ("器件工程实践意义", "高倍率长稳运行：100 mA/cm^{2} 稳态运行 1000 h\n低成本规模放大：适配安时级软包电极制备", "千小时稳态"),
            ("原位表征", "原位 XPS 证实界面活性位点价态可逆演化", "原位互证"),
            ("软包放大", "安时级软包 500 圈容量保持率达 91.4%", "器件放大"),
        ],
        "kpis": [("决速步能垒", "0.68 eV", "s1"), ("容量保持率", "91.4%", "s2"), ("稳定时长", "> 1000 h", "s3")],
    },
    "social_econ": {
        "palette_id": "custom_2E475D_7D96A8",
        "pack_id": TemplatePackId.editorial_precision,
        "header_variant": "nav_tabs",
        "layout_id": LayoutId.pdf_banner_dualfig_bottom,
        "active_nav_idx": 3,
        "section_name": "3.3 政策冲击因果识别与动态效应检验",
        "title": "3.3 政策冲击因果识别与动态效应检验",
        "takeaway": "多期双重差分与事件研究法证实，数字基建政策对企业全要素生产率具有显著且持续的正向促进效应",
        "fig_kind": "origin",
        "fig_param": "social_coef_plot",
        "fig_caption": "Fig. 3  政策实施前后动态边际效应与 95% 置信区间估计",
        "insights": [
            ("平行趋势与动态持续性", "事前趋势严格成立：各期系数围绕零值不显著\n事后净效应持续放大：第 4 期 TFP 净增 +8.6%", "动态放大"),
            ("稳健性与机制异质性", "多重检验稳健：安慰剂与工具变量复核 p < 0.01\n双重传导渠道：融资约束缓解与研发溢出主导", "双重渠道"),
        ],
        "kpis": [("TFP 净增", "+8.6%", "s1"), ("样本量 N", "14,820", "s2"), ("显著性", "p < 0.01", "s3")],
    },
    "chem_pharma": {
        "palette_id": "custom_2E475D_7D96A8",
        "pack_id": TemplatePackId.editorial_precision,
        "header_variant": "nav_tabs",
        "layout_id": LayoutId.pdf_center_fig_dual_wings,
        "active_nav_idx": 1,
        "section_name": "2.1 非共价变构抑制剂构象设计与构效关系",
        "title": "2.1 非共价变构抑制剂构象设计与构效关系",
        "takeaway": "引入构象预组织骨架精准避开 C797S 突变位点，兼顾纳摩尔级抑酶活性与优异口服药代性质",
        "fig_kind": "chem2d",
        "fig_param": "COc1cc(N(C)CCN(C)C)c(NC(=O)C=C)cc1Nc2nccc(n2)c3cn(C)c4ccccc34",
        "fig_caption": "Fig. 2  优选先导化合物 2D 药效团结构与关键结合位点",
        "insights": [
            ("变构口袋结合推演", "双齿氢键锚定：核心杂环精准锁定铰链区\n非共价抗耐药：深度契合口袋避开 C797S", "双齿氢键"),
            ("理化性质协同优化", "极性尾链调控：cLogP = 3.1，溶解度升 4.5 倍\n成药性优异：满足五规则且低 hERG 风险", "成药性平衡"),
            ("酶学与细胞活性实证", "纳摩尔抑酶活性：三突变体 IC50 达 4.2 nM\n高选择性窗口：较野生型选择性超 85 倍", "4.2 nM 活性"),
            ("体内药代与抑瘤验证", "口服吸收优异：小鼠生物利用度 F = 64.2%\n显著在体抑瘤：21 天给药 TGI 达 91.8%", "TGI 91.8%"),
        ],
        "kpis": [("三突变 IC50", "4.2 nM", "s1"), ("选择性比", "> 85x", "s2"), ("口服 F%", "64.2%", "s3")],
    },
}


def ensure_showcase_artifacts(artifacts_root: Path | None = None) -> bool:
    """Build curated Nature Editorial showcase plates in-process if not already present."""
    base_settings = get_settings(ensure_dirs=False)
    root = Path(artifacts_root) if artifacts_root is not None else base_settings.artifacts_root
    target_dir = root / "decks" / "nature_editorial_showcase"
    previews_dir = target_dir / "previews"

    expected = [previews_dir / f"slide_{i:02d}.png" for i in range(1, 5)]
    if all(p.is_file() and p.stat().st_size > 10_000 for p in expected) and (target_dir / "nature_editorial_showcase.pptx").is_file():
        return False

    from build_nature_editorial_showcase import build_spec

    deck = build_spec()
    run_settings = Settings(
        repo_root=REPO_ROOT,
        artifacts_root=root,
        decks_root=root / "decks",
        gallery_root=root / "archetype_gallery",
        demo_deck_root=root / "demo_deck",
        skill_root=REPO_ROOT / "skill",
        figure_provider_mode="local",
        llm_provider_mode="local",
    )
    target_dir.mkdir(parents=True, exist_ok=True)
    qa_agent = SlideVisualQAAgent(factory=ScientificFigureFactory(settings=run_settings))
    pptx_path, report, _ = qa_agent.build_and_verify(deck, target_dir, max_rounds=2)
    (target_dir / "deck_spec.json").write_text(deck.model_dump_json(by_alias=True, indent=2), encoding="utf-8")
    if not report.passed or not pptx_path.exists():
        raise RuntimeError(f"Failed to bootstrap showcase deck: {report.violations}")
    return True


def ensure_discipline_showcase_plates(
    artifacts_root: Optional[Path] = None,
    force: bool = False,
) -> Dict[str, Path]:
    """Ensure one museum-grade 1920x1080 v11 Morandi showcase PNG exists for each of the 6 disciplines."""
    base_settings = get_settings(ensure_dirs=False)
    root = Path(artifacts_root) if artifacts_root is not None else base_settings.artifacts_root
    out_dir = root / "decks" / "discipline_showcase"
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp_file = out_dir / ".specimen_version"
    stale = (not stamp_file.is_file()) or (stamp_file.read_text(encoding="utf-8").strip() != SHOWCASE_SPECIMEN_VERSION)

    result: Dict[str, Path] = {}
    missing_ids = []
    for did in DISCIPLINES:
        plate_p = out_dir / f"{did}.png"
        result[did] = plate_p
        if force or stale or not (plate_p.is_file() and plate_p.stat().st_size > 12_000):
            missing_ids.append(did)

    if not missing_ids:
        return result

    nav_tabs = [
        "背景与意义|Background",
        "内容与目标|Objectives",
        "方法与思路|Methods",
        "难点与创新|Innovation",
        "进度与安排|Schedule",
        "结果与分析|Results",
    ]

    for did in missing_ids:
        prof = get_discipline(did)
        cfg = _DISCIPLINE_SPECIMENS.get(did, _DISCIPLINE_SPECIMENS["cs_engineering"])
        lid: LayoutId = cfg["layout_id"]
        hdr: str = cfg["header_variant"]
        pal_id: str = cfg["palette_id"]
        fig_box = get_v5_figure_box(lid, hdr)

        fig_dir = out_dir / f"_fig_v11_{did}"
        fig_dir.mkdir(parents=True, exist_ok=True)
        fig_png = fig_dir / f"{did}_specimen.png"

        if cfg["fig_kind"] == "chem2d":
            render_molecule(
                smiles=cfg["fig_param"],
                output_png=fig_png,
                palette_id=pal_id,
                fixed_bond_length_px=28,
                chem_style="shaded_scaffold",
            )
            eng_used, arch_used = EngineType.chemdraw_rdkit, ArchetypeId.A05
        else:
            render_origin_plot(
                preset=cfg["fig_param"],
                output_png=fig_png,
                palette_id=pal_id,
                box_width_in=max(4.4, fig_box.width),
                box_height_in=max(2.9, fig_box.height),
                dpi=240,
            )
            eng_used, arch_used = EngineType.origin_plot, ArchetypeId.A06

        sl = SlideSpec(
            slide_no=4,
            slide_type=SlideType.content,
            layout_id=lid,
            header_variant=hdr,
            section_name=cfg["section_name"],
            eyebrow=f"SPECIMEN · {prof.monogram}",
            title=cfg["title"],
            takeaway=cfg["takeaway"],
            nav_sections=nav_tabs,
            active_nav_idx=cfg["active_nav_idx"],
            insights=[
                InsightItem(index=f"{i + 1:02d}", heading=h, body=b, highlight=hl)
                for i, (h, b, hl) in enumerate(cfg["insights"])
            ],
            kpis=[KpiItem(label=lb, value=val, color_token=tok) for lb, val, tok in cfg["kpis"]],
            figure_spec=FigureSpec(
                figure_id=f"fig_spec_{did}",
                archetype=arch_used,
                visual_story_scale="v11_specimen",
                box_in=fig_box,
                assets=[
                    FigureAsset(
                        asset_id=f"fig_spec_{did}_a0",
                        engine=eng_used,
                        png_path=str(fig_png),
                        qa_result=AssetQAResult(vlm_aesthetic_score=9.6, passed=True),
                        label="",
                    )
                ],
                caption=cfg["fig_caption"],
                overall_qa_score=9.6,
                qa_passed=True,
            ),
        )
        deck = DeckSpec(
            meta=DeckMeta(
                deck_id=f"discipline_showcase_{did}",
                deck_title=prof.sample_title,
                author="Academic Studio",
                affiliation=cfg.get("affiliation_override") or prof.default_affiliation,
                scenario=ScenarioType.defense,
                target_slide_count=12,
                palette_id=pal_id,
                discipline=DisciplineId(did),
                design_style=DesignStyle.defense_modular,
                cover_template=CoverTemplateId.hero_band_bottom_bar,
                template_pack_id=cfg["pack_id"],
                monogram=prof.monogram,
                major_label=prof.panel_labels.get("major_label", prof.short_name),
            ),
            slides=[sl],
        )
        render_slide_preview_png(sl, deck, out_dir / f"{did}.png")

    stamp_file.write_text(SHOWCASE_SPECIMEN_VERSION, encoding="utf-8")
    return result


def ensure_template_gallery_cache(artifacts_root: Optional[Path] = None) -> Dict[str, Path]:
    """Pre-build all 5 default Morandi template packs (all 20 slides) at Docker build time for 0ms modal opening."""
    import re
    from app.templates import build_template_skeleton_deck, list_template_packs

    base_settings = get_settings(ensure_dirs=False)
    root = Path(artifacts_root) if artifacts_root is not None else base_settings.artifacts_root
    gallery_root = root / "decks" / "template_gallery"
    gallery_root.mkdir(parents=True, exist_ok=True)
    slot_cache = gallery_root / "slot_cache_v641"

    built: Dict[str, Path] = {}
    for pack in list_template_packs():
        pal_id = pack.recommended_palette_id
        safe_pal = re.sub(r"[^A-Za-z0-9_-]", "_", pal_id)[:40]
        cache_dir = gallery_root / f"v641_{pack.id.value}__{safe_pal}__general"
        cache_dir.mkdir(parents=True, exist_ok=True)
        deck_json = cache_dir / "deck_spec.json"
        if deck_json.is_file():
            deck = DeckSpec.model_validate_json(deck_json.read_text(encoding="utf-8"))
        else:
            deck = build_template_skeleton_deck(
                pack.id,
                palette_id=pal_id,
                discipline="general",
                deck_id="template_gallery",
                render_placeholders_dir=slot_cache,
            )
            deck_json.write_text(deck.model_dump_json(by_alias=True, indent=2), encoding="utf-8")

        previews_dir = cache_dir / "previews"
        previews_dir.mkdir(parents=True, exist_ok=True)
        from PIL import Image as _PILImage

        for sl in deck.slides:
            p_png = previews_dir / f"slide_{sl.slide_no:02d}.png"
            if not p_png.is_file() or p_png.stat().st_size < 4000:
                render_slide_preview_png(sl, deck, p_png)
            t_jpg = previews_dir / f"thumb_{sl.slide_no:02d}.jpg"
            if not t_jpg.is_file() or t_jpg.stat().st_size < 1500 or t_jpg.stat().st_mtime < p_png.stat().st_mtime:
                with _PILImage.open(p_png) as _im:
                    _rgb = _im.convert("RGB")
                    _rgb.thumbnail((480, 270), _PILImage.Resampling.LANCZOS)
                    _rgb.save(str(t_jpg), format="JPEG", quality=84, optimize=True)
        built[pack.id.value] = cache_dir
    return built


def ensure_paradigm_demo_skeleton_cache(artifacts_root: Optional[Path] = None) -> Dict[str, Path]:
    """Pre-warm the 4 homepage paradigm demo skeleton decks so '体验 4 大范式示例' opens in <0.4s without ever hanging."""
    import re
    from app.templates import build_template_skeleton_deck

    base_settings = get_settings(ensure_dirs=False)
    root = Path(artifacts_root) if artifacts_root is not None else base_settings.artifacts_root
    gallery_root = root / "decks" / "template_gallery"
    gallery_root.mkdir(parents=True, exist_ok=True)
    slot_cache = gallery_root / "slot_cache_v641"

    demo_combos = [
        (TemplatePackId.journal_2026_tabs, "custom_5B4E6E_9E93B0", "cs_engineering"),
        (TemplatePackId.modular_defense, "custom_3A5B56_7E9E97", "bio_life"),
        (TemplatePackId.editorial_precision, "custom_2E475D_7D96A8", "chem_pharma"),
        (TemplatePackId.executive_minimal, "custom_7A4A48_B08A7E", "social_econ"),
    ]
    built: Dict[str, Path] = {}
    for pack_id, pal_id, disc in demo_combos:
        safe_pal = re.sub(r"[^A-Za-z0-9_-]", "_", pal_id)[:40]
        cache_dir = gallery_root / f"v641_{pack_id.value}__{safe_pal}__{disc}"
        cache_dir.mkdir(parents=True, exist_ok=True)
        deck_json = cache_dir / "deck_spec.json"
        if deck_json.is_file():
            deck = DeckSpec.model_validate_json(deck_json.read_text(encoding="utf-8"))
        else:
            deck = build_template_skeleton_deck(
                pack_id,
                palette_id=pal_id,
                discipline=disc,
                deck_id="template_gallery",
                render_placeholders_dir=slot_cache,
            )
            deck_json.write_text(deck.model_dump_json(by_alias=True, indent=2), encoding="utf-8")
        previews_dir = cache_dir / "previews"
        previews_dir.mkdir(parents=True, exist_ok=True)
        for sl in deck.slides:
            p_png = previews_dir / f"slide_{sl.slide_no:02d}.png"
            if not p_png.is_file() or p_png.stat().st_size < 4000:
                render_slide_preview_png(sl, deck, p_png)
        built[disc] = cache_dir
    return built


def ensure_free_2page_sample_pptx(artifacts_root: Optional[Path] = None, force: bool = False) -> Path:
    """Pre-build a static 2-page 100% native editable sample .pptx (zero runtime CPU on user download).

    Slide 1: Top-journal three-line table (zero vertical lines, optimal row highlight, Arial + Microsoft YaHei >=14pt) + KPI anchor.
    Slide 2: Native editable PowerPoint Chart + 600 DPI figure + reviewer Q&A speaker notes.
    """
    from pptx import Presentation
    from pptx.chart.data import CategoryChartData
    from pptx.dml.color import RGBColor
    from pptx.enum.chart import XL_CHART_TYPE
    from pptx.util import Inches

    from app.figure_factory.palettes import hex_to_rgb
    from engines.plot_engine import render_chart_v6
    from planner.multi_agent_planner import (
        DataBindingV6,
        DeckSpecV6,
        KpiAnchorV6,
        ReviewerQAV6,
        SlideV6,
        SpeakerNotesV6,
        TablePayloadV6,
        build_theme_v6,
    )
    from renderer.pptx_compiler import compile_deck_v6_to_pptx

    base_settings = get_settings(ensure_dirs=False)
    root = Path(artifacts_root) if artifacts_root is not None else base_settings.artifacts_root
    out_dir = root / "decks" / "sample_2page_v61"
    out_dir.mkdir(parents=True, exist_ok=True)
    pptx_p = out_dir / "Academic_Studio_2Page_Sample.pptx"
    stamp_p = out_dir / ".version"
    ver = "v62_sample_r1"
    if not force and pptx_p.is_file() and pptx_p.stat().st_size > 25_000 and stamp_p.is_file() and stamp_p.read_text(encoding="utf-8").strip() == ver:
        return pptx_p

    pal_id = "custom_2E475D_7D96A8"
    theme = build_theme_v6(pal_id, "editorial_precision")
    headers = ["Method / Group", "Accuracy (%)", "F1-Score (%)", "Latency (ms)"]
    rows = [
        ["Baseline (Dense)", "81.2 ± 1.8", "79.5 ± 1.9", "42.6"],
        ["Ablation (w/o Gate)", "88.4 ± 1.5", "87.2 ± 1.6", "28.9"],
        ["Ours (Sparse Gate)", "94.6 ± 1.1", "93.9 ± 1.2", "18.4"],
    ]

    slide1 = SlideV6(
        slide_id="SAMPLE_01",
        layout_id="academic_three_line_table",
        action_title="跨模态稀疏门控使推理精度跃升至 94.6%，延迟降低 56.8%",
        kpi_anchor=KpiAnchorV6(value="+13.4%", label="较基线精度绝对提升 (p < 0.001)"),
        bullets=[
            "顶刊无竖线三线表：文字、单元格与配色全部原生可编辑",
            "最优指标自动加粗高亮，次优指标自动下划线对齐",
            "中英双字体 XML 规范：微软雅黑 + Arial，正文 ≥ 14pt",
        ],
        footer_note="Academic Studio v6.4 免费 2 页原生可编辑示例 · 支持 PowerPoint / WPS / Mac 打开即改",
        table_data=TablePayloadV6(
            headers=headers,
            rows=rows,
            highlight_row_idx=2,
            table_style="sota_bold_underline",
            footnote="注：均值 ± SD（n = 5）；最优行为高亮显示，所有单元格可直接双击编辑。",
        ),
        speaker_notes=SpeakerNotesV6(
            oral_script="本页展示顶刊规范三线表与量化锚点，支持在 PowerPoint / WPS 中直接修改任意文字、表格数值与主题配色。",
            reviewer_qa=[
                ReviewerQAV6(
                    question="精度提升是否以显存或推理延迟增加为代价？",
                    defense_answer="恰恰相反，稀疏门控在提升 +13.4% 精度的同时，将推理延迟由 42.6 ms 压缩至 18.4 ms（-56.8%）。",
                )
            ],
        ),
    )

    slide2 = SlideV6(
        slide_id="SAMPLE_02",
        layout_id="asymmetric_63_37",
        action_title="确定性统计图表与原生可编辑柱状图双模校验（零幻觉）",
        kpi_anchor=KpiAnchorV6(value="2.3×", label="端到端吞吐加速比 (*** p < 0.001)"),
        bullets=[
            "左侧为 PowerPoint 原生可编辑数据图表（右键可改 Excel 数据）",
            "支持 24 种顶刊形态一键切换与 600 DPI SVG / PDF 导出",
            "演讲备注内自动附带答辩评委高危追问与防御话术",
        ],
        footer_note="Academic Studio v6.4 免费 2 页原生可编辑示例 · 双击图表即可修改底层数据",
        data_binding=DataBindingV6(
            source_id="SAMPLE_TBL",
            chart_type="bar_swarm_sig",
            table_headers=["Group", "Accuracy (%)"],
            table_rows=[["Baseline", "81.2 ± 1.8"], ["Ablation", "88.4 ± 1.5"], ["Ours", "94.6 ± 1.1"]],
        ),
        speaker_notes=SpeakerNotesV6(
            oral_script="第 2 页内嵌 PowerPoint 原生可编辑图表对象，在 Windows PowerPoint、WPS 演示及 Mac PowerPoint 中均可直接双击编辑数据系列。",
            reviewer_qa=[
                ReviewerQAV6(
                    question="统计学显著性检验方法与样本前提是否合规？",
                    defense_answer="确定性统计引擎先校验正态性与方差齐性，再执行 Welch t / ANOVA 与 Holm-Bonferroni 校正，杜绝人工算错。",
                )
            ],
        ),
    )

    deck_v6 = DeckSpecV6(
        deck_id="sample_2page_v61",
        title="Academic Studio v6.4 原生可编辑示例（2 页）",
        scene="defense",
        paradigm="cs_eng",
        theme=theme,
        slides=[slide1, slide2],
    )
    compile_deck_v6_to_pptx(deck_v6, pptx_p, assets_dir=out_dir / "assets")

    # Replace Slide 2's picture with a real native PowerPoint editable Chart object for cross-platform editing demo
    prs = Presentation(str(pptx_p))
    if len(prs.slides) >= 2:
        sl2 = prs.slides[1]
        for shp in list(sl2.shapes):
            if shp.shape_type == 13:  # MSO_SHAPE_TYPE.PICTURE
                shp._element.getparent().remove(shp._element)
        cd = CategoryChartData()
        cd.categories = ["Baseline", "Ablation", "Ours (Sparse)"]
        cd.add_series("Accuracy (%)", (81.2, 88.4, 94.6))
        cd.add_series("F1-Score (%)", (79.5, 87.2, 93.9))
        chart_shp = sl2.shapes.add_chart(
            XL_CHART_TYPE.COLUMN_CLUSTERED,
            Inches(0.60),
            Inches(1.62),
            Inches(7.45),
            Inches(4.75),
            cd,
        )
        chart_shp.name = "L1_native_editable_chart"
        for idx, ser in enumerate(chart_shp.chart.series):
            hex_c = theme.colors.primary if idx == 0 else theme.colors.accent
            r, g, b = hex_to_rgb(hex_c)
            ser.format.fill.solid()
            ser.format.fill.fore_color.rgb = RGBColor(r, g, b)
        prs.save(str(pptx_p))

    # Also keep one crisp reference chart PNG in out_dir for fast preview if needed
    render_chart_v6(
        "bar_swarm_sig",
        ["Group", "Accuracy (%)"],
        [["Baseline", "81.2 ± 1.8"], ["Ablation", "88.4 ± 1.5"], ["Ours", "94.6 ± 1.1"]],
        output_png=out_dir / "sample_chart.png",
        palette_id=pal_id,
        dpi=200,
    )
    stamp_p.write_text(ver, encoding="utf-8")
    return pptx_p


def ensure_sample_literature_composite(artifacts_root: Optional[Path] = None, force: bool = False) -> Path:
    """Pre-build a crisp 2x2 top-journal composite figure for 1-click Literature Splitter trial."""
    from PIL import Image, ImageDraw
    from app.qa.font_resolver import resolve_pil_font
    from engines.plot_engine import render_chart_v6

    base_settings = get_settings(ensure_dirs=False)
    root = Path(artifacts_root) if artifacts_root is not None else base_settings.artifacts_root
    out_dir = root / "decks" / "sample_lit_composite"
    out_dir.mkdir(parents=True, exist_ok=True)
    comp_p = out_dir / "sample_composite_2x2.png"
    if not force and comp_p.is_file() and comp_p.stat().st_size > 20_000:
        return comp_p

    panels_cfg = [
        ("a", "bar_swarm_sig", "custom_2E475D_7D96A8", ["Group", "Yield (%)"], [["Ctrl", "38.2 ± 2.8"], ["L1", "68.5 ± 2.1"], ["L2", "94.5 ± 1.3"]]),
        ("b", "raincloud_plot", "custom_3A5B56_7E9E97", ["Cohort", "Response (%)"], [["Ctrl", "24.5 ± 3.1"], ["Mono", "51.4 ± 3.6"], ["Combo", "84.2 ± 2.9"]]),
        ("c", "line_error_band", "custom_5B4E6E_9E93B0", ["Time", "Model A", "Ours"], [["0h", "42 ± 2", "45 ± 2"], ["6h", "58 ± 3", "74 ± 2"], ["12h", "67 ± 3", "89 ± 2"], ["24h", "71 ± 3", "95 ± 1"]]),
        ("d", "heatmap_corr", "custom_7A4A48_B08A7E", ["Metric", "M1", "M2", "M3"], [["Acc", "78", "86", "95"], ["F1", "76", "85", "94"], ["Speed", "42", "68", "92"]]),
    ]
    cell_w, cell_h, gap, pad = 640, 440, 46, 36
    canvas = Image.new("RGB", (pad * 2 + cell_w * 2 + gap, pad * 2 + cell_h * 2 + gap), (255, 255, 255))
    draw = ImageDraw.Draw(canvas)
    lbl_fnt = resolve_pil_font(28, is_cjk=False, bold=True)

    for idx, (tag, ctype, pid, hdrs, rws) in enumerate(panels_cfg):
        sub_p = out_dir / f"panel_{tag}.png"
        render_chart_v6(ctype, hdrs, rws, output_png=sub_p, palette_id=pid, width_in=5.4, height_in=3.7, dpi=150)
        with Image.open(sub_p) as im:
            rgb = im.convert("RGB")
            rgb.thumbnail((cell_w - 28, cell_h - 24), Image.Resampling.LANCZOS)
            col_i, row_i = idx % 2, idx // 2
            ox = pad + col_i * (cell_w + gap)
            oy = pad + row_i * (cell_h + gap)
            canvas.paste(rgb, (ox + 26, oy + 16))
            draw.text((ox + 4, oy + 4), f"({tag})", fill=(26, 32, 41), font=lbl_fnt)

    canvas.save(str(comp_p), "PNG")
    return comp_p


def main() -> int:
    parser = argparse.ArgumentParser(description="Bootstrap Academic Studio showcase & launch Uvicorn.")
    parser.add_argument("--init-only", action="store_true", help="Pre-build showcase artifacts and exit.")
    args = parser.parse_args()

    ensure_showcase_artifacts()
    ensure_discipline_showcase_plates()
    from app.v6_router import ensure_paradigm_showcase_plates

    ensure_paradigm_showcase_plates()
    ensure_template_gallery_cache()
    ensure_paradigm_demo_skeleton_cache()
    ensure_free_2page_sample_pptx()
    ensure_sample_literature_composite()
    if args.init_only:
        return 0

    import uvicorn

    port = int(os.environ.get("PORT", "8080"))
    uvicorn.run("app.main:app", host="0.0.0.0", port=port, proxy_headers=True, forwarded_allow_ips="*")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
