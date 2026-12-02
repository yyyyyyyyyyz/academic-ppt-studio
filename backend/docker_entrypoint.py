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


SHOWCASE_SPECIMEN_VERSION = "v12_editorial_typog"


# Curated museum-grade landing specimen definition for each of the 6 disciplines
_DISCIPLINE_SPECIMENS: Dict[str, Dict[str, Any]] = {
    "cs_engineering": {
        "palette_id": "custom_465169_8F97AD",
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
        "palette_id": "custom_364654_8D7B68",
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


def main() -> int:
    parser = argparse.ArgumentParser(description="Bootstrap Academic Studio showcase & launch Uvicorn.")
    parser.add_argument("--init-only", action="store_true", help="Pre-build showcase artifacts and exit.")
    args = parser.parse_args()

    ensure_showcase_artifacts()
    ensure_discipline_showcase_plates()
    from app.v6_router import ensure_paradigm_showcase_plates

    ensure_paradigm_showcase_plates()
    if args.init_only:
        return 0

    import uvicorn

    port = int(os.environ.get("PORT", "8080"))
    uvicorn.run("app.main:app", host="0.0.0.0", port=port, proxy_headers=True, forwarded_allow_ips="*")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
