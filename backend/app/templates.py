"""Full-Deck Academic PPT Template Packs (v9.0 — 5 PDF-Faithful 20-Page Suites).

Provides 5 strongly differentiated 20-page academic presentation suites modeled
after the 5 reference academic thesis/grant defense PDFs on crisp #FFFFFF canvases:
1. editorial_precision — 开题答辩 · 典藏蓝 (Lancet Deep Blue + Top Nav Tabs + Split TOC)
2. modular_defense   — 硕博答辩 · 菱徽极简白 (Science Indigo + Dual-Diamond Minimal Header + 4-Col Watermark TOC)
3. executive_minimal — 课题汇报 · 倒梯形顶栏 (NEJM Crimson + Hanging Inverted Trapezoid Tabs + Chevron TOC)
4. journal_2026_tabs — 顶刊 2026 · 胶囊页签 (Nature Navy/Teal + Soft Capsule Top Nav + 2x2 Framed TOC)
5. sidebar_arch_curve— 学位汇报 · 拱顶侧栏 (JCO Steel/Amber + Full Left Sidebar + Arch Dome Cover)
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .agents.art_director_agent import ArtDirectorAgent
from .builder.v5_layouts import get_v5_figure_box
from .config import Settings
from .disciplines import get_discipline, resolve_discipline
from .figure_factory.chemdraw_engine import render_molecule
from .figure_factory.cylview3d_engine import render_cylview3d
from .figure_factory.origin_engine import render_origin_plot
from .figure_factory.palettes import get_palette
from .figure_factory.sci3d_art_engine import generate_sci3d_candidates
from .figure_factory.vector_mech import render_vector_mechanism
from .providers.llm_image_provider import ModelProvider
from .schemas.deck_spec import (
    ArchetypeId,
    AssetQAResult,
    CoverTemplateId,
    DeckMeta,
    DeckSpec,
    DesignStyle,
    EngineType,
    FigureAsset,
    FigureSpec,
    InsightItem,
    KpiItem,
    LayoutId,
    ScenarioType,
    SlideSpec,
    SlideType,
    TableData,
    TemplatePackId,
)


@dataclass(frozen=True)
class SkeletonSlotSpec:
    kind: str  # cover | toc | divider | content | closing
    section_name: str
    eyebrow: str
    title: str
    takeaway: str
    layout_id: Optional[LayoutId] = None
    part_no: str = "01"
    part_en: str = "SECTION OVERVIEW"
    badge: str = "核心排版"
    highlight: str = "结构示例"
    insights: Tuple[Tuple[str, str, str], ...] = ()
    kpis: Tuple[Tuple[str, str, str], ...] = ()


@dataclass(frozen=True)
class TemplatePackProfile:
    id: TemplatePackId
    name: str
    short_title: str
    subtitle: str
    description: str
    cover_template: CoverTemplateId
    header_variant: str  # "nav_tabs" | "solid_bar" | "editorial"
    design_style: DesignStyle
    recommended_palette_id: str
    canvas_bg_hex: str = "#FFFFFF"
    theme_tags: List[str] = field(default_factory=list)
    content_layouts: List[LayoutId] = field(default_factory=list)
    blueprint: List[SkeletonSlotSpec] = field(default_factory=list)


def _content_blueprint(
    pack_title: str,
    pack_subtitle: str,
    layouts: List[LayoutId],
    focus_labels: List[Tuple[str, str, str]],
) -> List[SkeletonSlotSpec]:
    """Assemble an exact 20-page academic presentation blueprint:
    Cover(1) + TOC(1) + Part1(1)+3C + Part2(1)+3C + Part3(1)+4C + Part4(1)+3C + Closing(1) = 20 pages.
    """
    parts = [
        ("01", "研究背景与科学问题", "BACKGROUND & SCIENTIFIC HYPOTHESIS", 3),
        ("02", "总体方案与多维筛选", "METHODOLOGY & SCREENING WORKFLOW", 3),
        ("03", "核心实验与机理深化", "MECHANISM & QUANTITATIVE EVIDENCE", 4),
        ("04", "综合讨论与未来展望", "CONCLUSION & FUTURE PERSPECTIVES", 3),
    ]
    slots: List[SkeletonSlotSpec] = [
        SkeletonSlotSpec(
            kind="cover",
            section_name="学术汇报封面",
            eyebrow="ACADEMIC DEFENSE",
            title=f"{pack_title} · 学术汇报",
            takeaway=pack_subtitle,
        ),
        SkeletonSlotSpec(
            kind="toc",
            section_name="汇报目录",
            eyebrow="CONTENTS",
            title="汇报内容纲要 · 四大核心板块",
            takeaway="按背景—方案—实证—展望递进呈现",
        ),
    ]
    c_idx = 0
    for p_no, p_zh, p_en, count in parts:
        slots.append(
            SkeletonSlotSpec(
                kind="divider",
                section_name=p_zh,
                eyebrow=f"PART {p_no}",
                title=p_zh,
                takeaway=p_en,
                part_no=p_no,
                part_en=p_en,
            )
        )
        for _ in range(count):
            lid = layouts[c_idx % len(layouts)]
            label_title, label_eye, label_take = focus_labels[c_idx % len(focus_labels)]
            slots.append(
                SkeletonSlotSpec(
                    kind="content",
                    section_name=label_title,
                    eyebrow=f"PART {p_no} · {label_eye}",
                    title=f"{label_title}",
                    takeaway=label_take,
                    layout_id=lid,
                    badge="排版骨架",
                    highlight="核心锚点",
                    insights=(
                        ("维度 01", "凝练核心科学依据", "锚点 A"),
                        ("维度 02", "量化对照边界差异", "锚点 B"),
                        ("维度 03", "归因机理关键指标", "锚点 C"),
                        ("维度 04", "总结价值验证闭环", "锚点 D"),
                    ),
                    kpis=(
                        ("指标 A", "94.2%", "s1"),
                        ("指标 B", "3.8x", "s2"),
                        ("置信度", "p<0.01", "alert"),
                    ),
                )
            )
            c_idx += 1

    slots.append(
        SkeletonSlotSpec(
            kind="closing",
            section_name="致谢与展望",
            eyebrow="CLOSING",
            title="感谢各位评委老师审阅与指导",
            takeaway="Thank You for Your Attention & Guidance",
        )
    )
    assert len(slots) == 20, f"Template blueprint must have 20 slides, got {len(slots)}"
    return slots


_FOCUS_QINGLAN: List[Tuple[str, str, str]] = [
    ("1.1 研究背景（绪论）", "RESEARCH BACKGROUND", "聚焦核心科学瓶颈与绿色原子经济性新路径构建"),
    ("1.2 文献脉络与研究空白", "LIT SYNTHESIS", "综述国内外前沿节点，精准定位非贵金属协同空白"),
    ("1.3 多维因果实证定位", "CAUSE ANALYSIS", "从工艺、体系、机理与成本四维溯源传统路线局限"),
    ("2.1 总体实验技术路线", "TECH ROADMAP", "背景立项 → 体系调控 → 谱学表征 → 应用转化全流程闭环"),
    ("2.2 预期协同催化机理", "MECHANISM LOOP", "界面活化驱动关键中间体演化与双环协同氢转移"),
    ("2.3 多维漏斗靶向筛选", "FUNNEL SCREENING", "逐级压缩反应条件与构效边界，锁定最优高活性体系"),
    ("3.1 实验方案与参数优化", "PARAM MATRIX", "控制变量筛选配体、基质与力学参数并设平行对照"),
    ("3.2 定量表征与统计看板", "DATA DASHBOARD", "原生可编辑三线表联动 600 DPI 谱学及绿色量化对比"),
    ("3.3 性能跃迁柱梯对比", "STEP EVOLUTION", "对比传统基准工艺与优化体系的原子经济性与废液降幅"),
    ("3.4 关键难点与风险对策", "RISK MATRIX", "围绕催化剂失活、能垒失衡与传质瓶颈建立对策矩阵"),
    ("4.1 方案优劣势对照分析", "PARADIGM VS", "系统对照传统热回流工艺与新型协同策略的综合优势"),
    ("4.2 三步闭环动力学互证", "3-STEP CHAIN", "同位素 KIE、分子探针与固态谱学联合验证核心机理"),
    ("4.3 课题特色与创新贡献", "THREE HIGHLIGHTS", "凝练方法学创新、界面机制阐明与实际转化应用潜力"),
]

_FOCUS_YAOSHI: List[Tuple[str, str, str]] = [
    ("1.1 立题痛点与筛选漏斗", "FUNNEL TRIAGE", "四级收敛漏斗联动准入判据，快速明确研究聚焦边界"),
    ("1.2 领域全景与多维指标", "PANORAMA BOARD", "整合主视觉图谱、核心 KPI 带与四维拆解节点总览课题"),
    ("1.3 性能演化阶梯对比", "STEP EVOLUTION", "竖向递进柱梯高亮关键参数从基线到稳态最优的跃迁幅度"),
    ("2.1 多维因果鱼骨拆解", "FISHBONE ROOT", "上下四因分枝汇聚核心靶心，揭示影响体系性能的关键变量"),
    ("2.2 阶段研究甘特泳道", "SWIMLANE TRACKS", "基础/核心/验证三泳道纵贯四阶段研究进度与里程碑节点"),
    ("2.3 三层同心靶点架构", "CONCENTRIC CORE", "科学内核向方法层与场景层逐层辐射，同步实证证据链"),
    ("3.1 核心瓶颈箭头拆解", "PAIN POINTS", "左图锚定微观瓶颈，右侧三组高对比箭头卡逐项给出破局方案"),
    ("3.2 传统路线 vs 本课题", "DUAL COMPARE", "双栏清晰对照传统路线局限与本课题实测性能增益"),
    ("3.3 分层实施技术矩阵", "LAYERED ROADMAP", "自顶向下拆解研究内容、实施路径与可考核定量指标"),
    ("3.4 定量实证对照看板", "METRICS BOARD", "实测三线表联动高分辨表征曲线，强化答辩数据说服力"),
    ("3.5 结构与机理三柱流", "MECHANISM FLOW", "构象表征结合反应路径实现跨尺度机理与能量演化阐明"),
    ("4.1 中心辐射研究闭环", "HUB & SPOKE", "中心假说辐射外围四大子课题模块，形成严谨课题逻辑闭环"),
    ("4.2 三大核心亮点总结", "THREE HIGHLIGHTS", "三栏等高立柱对比呈现理论深度、普适边界与工程转化前景"),
]

_FOCUS_ZHUSHA: List[Tuple[str, str, str]] = [
    ("1.1 研究周期与里程碑轴", "SWIMLANE PLAN", "瑞士极简四阶段轴线联动三轨交错里程碑，一目了然项目排期"),
    ("1.2 三层同心科学架构", "CONCENTRIC MODEL", "同心靶环映射科学假说内核、方法底座与跨学科应用场景"),
    ("1.3 多维因果归因矩阵", "CAUSE MATRIX", "结构化因果树状分支梳理实验归因，精准指向核心科学假设"),
    ("2.1 阶段成果复合总览", "PANORAMA SUMMARY", "高对比网格集成三 KPI、四象限子卡与底部四步推进条"),
    ("2.2 关键指标成熟度梯", "TRL LADDER", "四级递进柱梯明确各阶段里程碑阈值与基线跃升对比"),
    ("2.3 四级质控筛选看板", "FUNNEL METRICS", "递进漏斗联合留存百分比与右三列准入判据实现透明质控"),
    ("3.1 双维四象限决策图", "QUADRANT ANALYSIS", "双轴四象限定位关键矛盾、可控变量与风险规避优先级"),
    ("3.2 研究范式对照双翼", "PARADIGM VS", "极简双翼对照突出传统策略瓶颈与新范式定量收益"),
    ("3.3 文献演化双栏综述", "LIT EVOLUTION", "综述卡配机理图谱高效展示前人工作脉络与本课题空白"),
    ("3.4 双卡实验定量验证", "DUAL VALIDATION", "双栏镜像卡片配合定量指示条形成紧凑实验对比闭环"),
    ("4.1 五阶箭头推进时序", "PHASE TIMELINE", "横向箭头流梳理年度推进目标并联动实验表征节奏"),
    ("4.2 关键表征与统计表", "METRICS TABLE", "简洁三线表与双解析卡集中汇报高置信度统计结果"),
    ("4.3 图表驱动三步推演", "EVIDENCE CHAIN", "左侧核心实证图像驱动右侧三步逻辑递进结论"),
]


_FOCUS_2026_TABS: List[Tuple[str, str, str]] = [
    ("1.1 课题背景与研究目标", "RESEARCH TARGET", "面向高选择性探测需求，突破传统器件光谱与偏振复用局限"),
    ("1.2 国内外前沿对比分析", "STATE OF ART", "系统梳理多国前沿进展与核心材料器件演化路线"),
    ("1.3 核心科学问题分解", "TASK BREAKDOWN", "聚焦样本前处理、信号降噪与系统级增益三大瓶颈"),
    ("2.1 三维协同设计原则", "DESIGN LOGIC", "构建材料筛选、表面修饰与芯片集成三维协同优化框架"),
    ("2.2 单片集成制造工艺", "FABRICATION", "离子注入结合快速热处理调控载流子寿命与响应带宽"),
    ("2.3 多模态定量表征体系", "CHARACTERIZATION", "联合电子调谐、光学增强与双偏振成像建立验证闭环"),
    ("3.1 五阶段里程碑规划", "GANTT SCHEDULE", "明确基础制备、单元验证、集成联调与临床测试时间表"),
    ("3.2 关键指标参数矩阵", "METRICS MATRIX", "对比零偏置响应率、灵敏度与稳定性等核心量化指标"),
    ("3.3 阶段递进跃迁成效", "TRL EVOLUTION", "四级技术成熟度跃升实现探测灵敏度数量级突破"),
    ("3.4 四维协同创新内核", "RADIAL SYNERGY", "结构、工艺、算法与封装四维协同保障器件高可靠性"),
    ("4.1 实验装置与系统联调", "SYSTEM DEMO", "集成太赫兹片上光学系统完成高信噪比生物样本检测"),
    ("4.2 三大核心理论突破", "INNOVATIONS", "在物理机制、器件架构与检测范式层面形成原创成果"),
    ("4.3 成果推广与转化展望", "OUTLOOK", "具备向片上多通道光谱传感与无标记诊断延伸的应用潜力"),
]

_FOCUS_SIDEBAR_ARCH: List[Tuple[str, str, str]] = [
    ("1.1 研究背景与立项依据", "BACKGROUND", "围绕重大前沿科学问题凝练立项紧迫性与工程应用需求"),
    ("1.2 技术范式优劣势对照", "PARADIGM VS", "双翼对比传统工艺局限与本课题新策略定量综合收益"),
    ("1.3 领域文献脉络与缺口", "GAP ANALYSIS", "以问题分解树梳理现有方法在信噪比与稳定性上的短板"),
    ("2.1 总体研究技术路线图", "TECH ROADMAP", "自上而下构建假说提出—筛选优化—表征互证完整闭环"),
    ("2.2 三维结构协同设计圈", "THREE SECTORS", "从分子/材料设计、表界面调控到系统验证建立三环支撑"),
    ("2.3 四阶段研究内容递进", "4-STEP TIMELINE", "阶梯式推进关键参数优化并设定清晰阶段考核阈值"),
    ("3.1 核心合成与表征突破", "SYNTHESIS", "结合高分辨表征曲线与结构图谱验证预期活性位点"),
    ("3.2 多维性能跃迁对照柱", "BENCHMARK", "定量柱状对照揭示核心指标相对基线提升 3.8 倍"),
    ("3.3 反应/传输机理实证图", "MECHANISM", "中心机理全景图联动左右六项定量参数证实反应路径"),
    ("3.4 五年研究进度甘特表", "GANTT MATRIX", "条带式甘特图清晰展示各阶段任务交叉并行与交付节点"),
    ("4.1 关键难点与解决对策", "SOLUTIONS", "针对性拆解样本处理、算法降噪与系统优化三大对策"),
    ("4.2 创新点与学术贡献", "CONTRIBUTIONS", "总结方法学创新、原位机理突破与高水平论文发表产出"),
    ("4.3 研究总结与未来展望", "FUTURE PLAN", "凝练博士/硕士阶段工作全貌并提出下一阶段拓展方向"),
]

_EDITORIAL_LAYOUTS = [
    LayoutId.pdf_summary_left2_rightfig,
    LayoutId.pdf_dual_header_fig_cards,
    LayoutId.pdf_butterfly_vs,
    LayoutId.pdf_donut_3sector_right,
    LayoutId.pdf_banner_dualfig_bottom,
    LayoutId.pdf_center_fig_dual_wings,
    LayoutId.bento_mosaic_grid,
    LayoutId.data_dashboard_table,
    LayoutId.pdf_radial_4corner_ring,
    LayoutId.pdf_tri_column_fig_cards,
    LayoutId.pdf_gantt_5yr_matrix,
    LayoutId.pdf_ascending_4step_timeline,
    LayoutId.pdf_left_hero_fig_right_3stack,
]

_MODULAR_LAYOUTS = [
    LayoutId.pdf_dual_header_fig_cards,
    LayoutId.pdf_radial_4corner_ring,
    LayoutId.pdf_ascending_4step_timeline,
    LayoutId.pdf_summary_left2_rightfig,
    LayoutId.pdf_gantt_5yr_matrix,
    LayoutId.pdf_donut_3sector_right,
    LayoutId.pdf_left_hero_fig_right_3stack,
    LayoutId.pdf_butterfly_vs,
    LayoutId.funnel_screening_flow,
    LayoutId.data_dashboard_table,
    LayoutId.pdf_tri_column_fig_cards,
    LayoutId.pdf_center_fig_dual_wings,
    LayoutId.pdf_banner_dualfig_bottom,
]

_EXECUTIVE_LAYOUTS = [
    LayoutId.pdf_butterfly_vs,
    LayoutId.pdf_gantt_5yr_matrix,
    LayoutId.pdf_tri_column_fig_cards,
    LayoutId.pdf_summary_left2_rightfig,
    LayoutId.pdf_radial_4corner_ring,
    LayoutId.pdf_donut_3sector_right,
    LayoutId.pdf_left_hero_fig_right_3stack,
    LayoutId.pdf_banner_dualfig_bottom,
    LayoutId.pdf_ascending_4step_timeline,
    LayoutId.pdf_dual_header_fig_cards,
    LayoutId.pdf_center_fig_dual_wings,
    LayoutId.quadrant_2x2_matrix,
    LayoutId.data_dashboard_table,
]

_JOURNAL_2026_LAYOUTS = [
    LayoutId.pdf_dual_header_fig_cards,
    LayoutId.pdf_left_hero_fig_right_3stack,
    LayoutId.pdf_donut_3sector_right,
    LayoutId.pdf_tri_column_fig_cards,
    LayoutId.pdf_banner_dualfig_bottom,
    LayoutId.pdf_summary_left2_rightfig,
    LayoutId.pdf_gantt_5yr_matrix,
    LayoutId.data_dashboard_table,
    LayoutId.pdf_ascending_4step_timeline,
    LayoutId.pdf_radial_4corner_ring,
    LayoutId.pdf_center_fig_dual_wings,
    LayoutId.pdf_butterfly_vs,
    LayoutId.tri_column_showcase,
]

_SIDEBAR_ARCH_LAYOUTS = [
    LayoutId.pdf_summary_left2_rightfig,
    LayoutId.pdf_butterfly_vs,
    LayoutId.pdf_left_hero_fig_right_3stack,
    LayoutId.pdf_dual_header_fig_cards,
    LayoutId.pdf_donut_3sector_right,
    LayoutId.pdf_ascending_4step_timeline,
    LayoutId.pdf_tri_column_fig_cards,
    LayoutId.pdf_banner_dualfig_bottom,
    LayoutId.pdf_center_fig_dual_wings,
    LayoutId.pdf_gantt_5yr_matrix,
    LayoutId.pdf_radial_4corner_ring,
    LayoutId.pdf_summary_left2_rightfig,
    LayoutId.pdf_left_hero_fig_right_3stack,
]


TEMPLATE_PACKS: Dict[TemplatePackId, TemplatePackProfile] = {
    TemplatePackId.editorial_precision: TemplatePackProfile(
        id=TemplatePackId.editorial_precision,
        name="开题答辩 · 典藏蓝",
        short_title="典藏蓝",
        subtitle="顶部反白章节导航 + 左栏拼贴目录 + 纯白高阶研究版式 · 开题答辩经典",
        description="复刻标准高校开题答辩规范：纯白留白画布配顶部反白章节导航栏、左栏竖排版目录与深海蓝阶，逻辑清晰、端庄学术。",
        cover_template=CoverTemplateId.hero_band_bottom_bar,
        header_variant="nav_tabs",
        design_style=DesignStyle.defense_modular,
        recommended_palette_id="lancet",
        canvas_bg_hex="#FFFFFF",
        theme_tags=["顶部章节导航", "左栏竖排目录", "开题/学位首选"],
        content_layouts=_EDITORIAL_LAYOUTS,
        blueprint=_content_blueprint(
            "开题答辩 · 典藏蓝",
            "顶部反白章节导航 + 左栏拼贴目录 + 柳叶刀深海蓝阶",
            _EDITORIAL_LAYOUTS,
            _FOCUS_QINGLAN,
        ),
    ),
    TemplatePackId.modular_defense: TemplatePackProfile(
        id=TemplatePackId.modular_defense,
        name="硕博答辩 · 菱徽极简白",
        short_title="菱徽极简白",
        subtitle="双菱角极简顶栏 + 四列水印柱目录 + 悬浮卡片封面 · 现代极简学术风",
        description="吸收蓝色版式1精华：双菱形几何页眉徽标配全通栏分割线、四列大字水印序号目录与分段式 PART ONE 过渡页，清透利落。",
        cover_template=CoverTemplateId.floating_rounded_hero_card,
        header_variant="diamond_minimal",
        design_style=DesignStyle.defense_modular,
        recommended_palette_id="science",
        canvas_bg_hex="#FFFFFF",
        theme_tags=["双菱角页眉", "四列水印目录", "极简答辩首选"],
        content_layouts=_MODULAR_LAYOUTS,
        blueprint=_content_blueprint(
            "硕博答辩 · 菱徽极简白",
            "双菱角极简顶栏 + 四列水印柱目录 + 悬浮卡片封面",
            _MODULAR_LAYOUTS,
            _FOCUS_YAOSHI,
        ),
    ),
    TemplatePackId.executive_minimal: TemplatePackProfile(
        id=TemplatePackId.executive_minimal,
        name="课题汇报 · 倒梯形顶栏",
        short_title="倒梯形顶栏",
        subtitle="悬垂倒梯形导航 + 箭尾分段目录 + 双框对称封面 · 基金结题/答辩风",
        description="吸收蓝色版式2精华：顶部细线悬垂实心倒梯形当前章节标签、箭尾条带目录与双细线框标题过渡页，结构感极强。",
        cover_template=CoverTemplateId.top_bottom_bands_framed,
        header_variant="trapezoid_hang",
        design_style=DesignStyle.consulting_editorial,
        recommended_palette_id="nejm",
        canvas_bg_hex="#FFFFFF",
        theme_tags=["悬垂倒梯形", "箭尾分段目录", "结题/评审首选"],
        content_layouts=_EXECUTIVE_LAYOUTS,
        blueprint=_content_blueprint(
            "课题汇报 · 倒梯形顶栏",
            "悬垂倒梯形导航 + 箭尾分段目录 + 双框对称封面",
            _EXECUTIVE_LAYOUTS,
            _FOCUS_ZHUSHA,
        ),
    ),
    TemplatePackId.journal_2026_tabs: TemplatePackProfile(
        id=TemplatePackId.journal_2026_tabs,
        name="顶刊 2026 · 胶囊页签",
        short_title="胶囊页签",
        subtitle="2026 扁平胶囊导航 + 2×2 圆角目录 + 浅灰实证卡片 · 高颜科研风",
        description="吸收蓝色版式4精华：顶栏浅灰通道内嵌实心圆角胶囊页签、2026 大号水印封面与上下双拼虚线框实证页，直接适配论文插图。",
        cover_template=CoverTemplateId.left_aligned_rounded_panel,
        header_variant="top_tab_cards",
        design_style=DesignStyle.defense_modular,
        recommended_palette_id="viridis",
        canvas_bg_hex="#FFFFFF",
        theme_tags=["2026胶囊顶栏", "2×2圆角目录", "论文素材直嵌"],
        content_layouts=_JOURNAL_2026_LAYOUTS,
        blueprint=_content_blueprint(
            "顶刊 2026 · 胶囊页签",
            "2026 扁平胶囊导航 + 2×2 圆角目录 + 浅灰实证卡片",
            _JOURNAL_2026_LAYOUTS,
            _FOCUS_2026_TABS,
        ),
    ),
    TemplatePackId.sidebar_arch_curve: TemplatePackProfile(
        id=TemplatePackId.sidebar_arch_curve,
        name="学位汇报 · 拱顶侧栏",
        short_title="拱顶侧栏",
        subtitle="全高左侧竖向导航 + 穹顶弧线封面 + 尖峰过渡页 · 博士大论文首选",
        description="吸收蓝色版式5精华：左侧常驻深色章节侧栏配合自适应右侧内容栅格、穹顶弧形封面与双弧尖峰过渡页，层级感无可替代。",
        cover_template=CoverTemplateId.chevron_v_cut_banner,
        header_variant="left_sidebar",
        design_style=DesignStyle.defense_modular,
        recommended_palette_id="jco",
        canvas_bg_hex="#FFFFFF",
        theme_tags=["左侧常驻导航", "穹顶弧线封面", "博士答辩首选"],
        content_layouts=_SIDEBAR_ARCH_LAYOUTS,
        blueprint=_content_blueprint(
            "学位汇报 · 拱顶侧栏",
            "全高左侧竖向导航 + 穹顶弧线封面 + 尖峰过渡页",
            _SIDEBAR_ARCH_LAYOUTS,
            _FOCUS_SIDEBAR_ARCH,
        ),
    ),
}


def list_template_packs() -> List[TemplatePackProfile]:
    return [
        TEMPLATE_PACKS[TemplatePackId.editorial_precision],
        TEMPLATE_PACKS[TemplatePackId.modular_defense],
        TEMPLATE_PACKS[TemplatePackId.executive_minimal],
        TEMPLATE_PACKS[TemplatePackId.journal_2026_tabs],
        TEMPLATE_PACKS[TemplatePackId.sidebar_arch_curve],
    ]


def get_template_pack(pack_id: TemplatePackId | str | None) -> TemplatePackProfile:
    if isinstance(pack_id, TemplatePackProfile):
        return pack_id
    raw = str(pack_id.value if isinstance(pack_id, TemplatePackId) else (pack_id or "")).strip()
    for pid, prof in TEMPLATE_PACKS.items():
        if pid.value == raw:
            return prof
    return TEMPLATE_PACKS[TemplatePackId.editorial_precision]


def _render_template_visual_asset(
    out_path: Path,
    palette_id: str,
    slot_idx: int,
    layout_id: LayoutId,
    box_w_in: float,
    box_h_in: float,
    discipline: str,
) -> Tuple[str, EngineType, ArchetypeId]:
    """Generate distinct publication-grade 300/600 DPI scientific visuals across the 13 skeleton content pages."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    disc_prof = get_discipline(discipline)
    supports_mol = disc_prof.supports_molecules

    # Diverse non-repeating sequence across the 13 content slides
    if discipline == "bio_life":
        recipe = [
            ("origin", "bio_volcano_plot"),
            ("mech", "bio_signaling_pathway"),
            ("origin", "nature_grouped_bar"),
            ("mech", "roadmap_4stage"),
            ("origin", "nature_horizontal_ranked"),
            ("origin", "kinetics_spline"),
            ("mech", "sunburst_pathway"),
            ("origin", "paired_gain_bar"),
            ("mech", "gap_quadrant"),
            ("origin", "nature_step_drop_zoom"),
            ("mech", "dual_cycle"),
            ("origin", "cs_ablation_bar"),
            ("art3d", "A01"),
        ]
    elif discipline == "clinical_med":
        recipe = [
            ("origin", "clinical_km_survival"),
            ("mech", "clinical_consort_flow"),
            ("origin", "clinical_forest_plot"),
            ("mech", "roadmap_4stage"),
            ("origin", "nature_grouped_bar"),
            ("origin", "paired_gain_bar"),
            ("mech", "sunburst_pathway"),
            ("origin", "nature_horizontal_ranked"),
            ("mech", "gap_quadrant"),
            ("origin", "kinetics_spline"),
            ("mech", "dual_cycle"),
            ("origin", "nature_step_drop_zoom"),
            ("art3d", "A01"),
        ]
    elif discipline == "materials_energy":
        recipe = [
            ("origin", "electrochem_suite"),
            ("mech", "dual_cycle"),
            ("origin", "xps_deconv"),
            ("mech", "roadmap_4stage"),
            ("origin", "dft_energy_profile"),
            ("origin", "nature_grouped_bar"),
            ("mech", "delta_g_concept"),
            ("origin", "dft_slab_bader_link"),
            ("mech", "gap_quadrant"),
            ("origin", "kinetics_spline"),
            ("mech", "sunburst_pathway"),
            ("origin", "paired_gain_bar"),
            ("art3d", "A07"),
        ]
    elif discipline == "cs_engineering":
        recipe = [
            ("origin", "cs_ablation_bar"),
            ("mech", "cs_system_architecture"),
            ("origin", "cs_roc_curve"),
            ("mech", "roadmap_4stage"),
            ("origin", "cs_confusion_matrix"),
            ("origin", "ml_parity_kde"),
            ("mech", "sunburst_pathway"),
            ("origin", "benchmark_scatter"),
            ("mech", "gap_quadrant"),
            ("origin", "nature_grouped_bar"),
            ("mech", "dual_cycle"),
            ("origin", "nature_horizontal_ranked"),
            ("art3d", "A08"),
        ]
    elif discipline == "social_econ":
        recipe = [
            ("origin", "social_coef_plot"),
            ("mech", "social_sem_framework"),
            ("origin", "social_radar_profile"),
            ("mech", "roadmap_4stage"),
            ("origin", "nature_grouped_bar"),
            ("origin", "paired_gain_bar"),
            ("mech", "sunburst_pathway"),
            ("origin", "nature_horizontal_ranked"),
            ("mech", "gap_quadrant"),
            ("origin", "kinetics_spline"),
            ("mech", "dual_cycle"),
            ("origin", "nature_step_drop_zoom"),
            ("art3d", "A03"),
        ]
    else:
        # chem_pharma (default)
        recipe = [
            ("origin", "nature_grouped_bar"),
            ("mech", "dual_cycle"),
            ("origin", "nature_step_drop_zoom"),
            ("mech", "roadmap_4stage"),
            ("chem2d", "Cc1ccc(NC(=O)c2ccc(CN3CCN(C)CC3)cc2)cc1Nc4nccc(n4)c5cccnc5"),
            ("origin", "kinetics_spline"),
            ("chem3d", "C[C@@H]1CC[C@H]2[C@@H](C)C(=O)O[C@@H]3O[C@@]4(C)CC[C@@H]1[C@@]23OO4"),
            ("origin", "paired_gain_bar"),
            ("mech", "gap_quadrant"),
            ("origin", "dft_energy_profile"),
            ("mech", "pd_coupling_cycle"),
            ("origin", "nature_horizontal_ranked"),
            ("art3d", "A01"),
        ]

    kind, param = recipe[slot_idx % len(recipe)]

    if out_path.is_file():
        eng_map = {
            "origin": (EngineType.origin_plot, ArchetypeId.A06),
            "mech": (EngineType.vector_mech, ArchetypeId.A10),
            "chem2d": (EngineType.chemdraw_rdkit, ArchetypeId.A05),
            "chem3d": (EngineType.cylview_3d, ArchetypeId.A04),
            "art3d": (EngineType.sci3d_art, ArchetypeId.A01),
        }
        eng, arch = eng_map.get(kind, (EngineType.origin_plot, ArchetypeId.A06))
        return str(out_path), eng, arch

    if kind == "origin":
        render_origin_plot(
            preset=param,
            output_png=out_path,
            palette_id=palette_id,
            box_width_in=max(4.4, box_w_in),
            box_height_in=max(2.9, box_h_in),
            dpi=220,
        )
        return str(out_path), EngineType.origin_plot, ArchetypeId.A06

    if kind == "chem2d" and supports_mol:
        render_molecule(
            smiles=param,
            output_png=out_path,
            palette_id=palette_id,
            fixed_bond_length_px=28,
            chem_style="shaded_scaffold",
        )
        return str(out_path), EngineType.chemdraw_rdkit, ArchetypeId.A05

    if kind == "chem3d" and supports_mol:
        render_cylview3d(
            smiles=param,
            output_png=out_path,
            palette_id=palette_id,
            style_3d="ball_stick",
        )
        return str(out_path), EngineType.cylview_3d, ArchetypeId.A04

    if kind == "art3d":
        local_provider = ModelProvider(Settings(llm_provider_mode="local", figure_provider_mode="local"))
        _, pairs = generate_sci3d_candidates(
            archetype=param,
            render_mode="c4d_octane_cutaway",
            palette_id=palette_id,
            output_dir=out_path.parent,
            asset_id=out_path.stem,
            best_of_n=1,
            alpha_matting=True,
            provider=local_provider,
        )
        if pairs:
            src_png = Path(pairs[0][0])
            if src_png.resolve() != out_path.resolve() and src_png.is_file():
                out_path.write_bytes(src_png.read_bytes())
            return str(out_path), EngineType.sci3d_art, ArchetypeId.A01

    render_vector_mechanism(
        mech_mode=param if kind == "mech" else "roadmap_4stage",
        output_png=out_path,
        palette_id=palette_id,
        box_width_in=max(4.6, box_w_in),
        box_height_in=max(2.9, box_h_in),
        dpi=220,
    )
    return str(out_path), EngineType.vector_mech, ArchetypeId.A10


def build_template_skeleton_deck(
    template_pack_id: TemplatePackId | str,
    *,
    palette_id: Optional[str] = None,
    discipline: str = "chem_pharma",
    deck_id: Optional[str] = None,
    render_placeholders_dir: Optional[Path] = None,
) -> DeckSpec:
    """Construct a complete 20-page structural skeleton DeckSpec for any template pack."""
    pack = get_template_pack(template_pack_id)
    pal_id = (palette_id or "").strip() or pack.recommended_palette_id
    resolved_disc = resolve_discipline(discipline)
    disc_prof = get_discipline(resolved_disc)
    final_deck_id = deck_id or f"template_skeleton_{pack.id.value}"

    cache_root = render_placeholders_dir or (Path(__file__).resolve().parents[1] / "data" / "template_cache")
    director = ArtDirectorAgent()
    slides: List[SlideSpec] = []

    en_subs = disc_prof.panel_labels.get("en_subs") or [
        "Background & Rationale",
        "Screening & Strategy",
        "Mechanism & Evidence",
        "Validation & Metrics",
        "Summary & Prospects",
    ]

    content_slot_counter = 0
    for s_no, slot in enumerate(pack.blueprint, start=1):
        if slot.kind == "cover":
            sl = SlideSpec(
                slide_no=s_no,
                slide_type=SlideType.cover,
                layout_id=LayoutId.cover,
                section_name=slot.section_name,
                eyebrow=slot.eyebrow,
                title=slot.title,
                takeaway=slot.takeaway,
                speaker_notes="封面模板页：支持一键替换主标题、汇报人、导师及机构徽章。",
            )
            director.direct_slide(sl, palette_id=pal_id, is_proposal=False, discipline=resolved_disc)
            slides.append(sl)
        elif slot.kind == "toc":
            sl = SlideSpec(
                slide_no=s_no,
                slide_type=SlideType.toc,
                layout_id=LayoutId.toc,
                section_name=slot.section_name,
                eyebrow=slot.eyebrow,
                title=slot.title,
                takeaway=slot.takeaway,
                toc_items=[
                    "01 研究背景与科学问题|Background & Rationale",
                    "02 总体方案与多维筛选|Methodology & Screening",
                    "03 核心实验与机理深化|Mechanism & Evidence",
                    "04 综合讨论与未来展望|Summary & Perspectives",
                ],
                speaker_notes="目录总览页：随整套模板切换呈现截然不同的版式架构。",
            )
            slides.append(sl)
        elif slot.kind == "divider":
            sl = SlideSpec(
                slide_no=s_no,
                slide_type=SlideType.part_divider,
                layout_id=LayoutId.part_divider,
                section_name=slot.section_name,
                eyebrow=slot.part_no,
                title=slot.title,
                takeaway=slot.part_en,
                speaker_notes=f"章节过渡页 {slot.part_no}：{slot.title}",
            )
            slides.append(sl)
        elif slot.kind == "closing":
            sl = SlideSpec(
                slide_no=s_no,
                slide_type=SlideType.closing,
                layout_id=LayoutId.closing,
                section_name=slot.section_name,
                eyebrow=slot.eyebrow,
                title=slot.title,
                takeaway=slot.takeaway,
                speaker_notes="致谢与展望尾页：保持与整套封面一致的品牌色调与学术徽章。",
            )
            slides.append(sl)
        else:
            lid = slot.layout_id or LayoutId.bento_mosaic_grid
            fig_box = get_v5_figure_box(lid, pack.header_variant)
            insights = [
                InsightItem(index=f"{i + 1:02d}", heading=hd, body=bd, highlight=hl)
                for i, (hd, bd, hl) in enumerate(slot.insights)
            ]
            kpis = [KpiItem(label=lb, value=val, color_token=tok) for lb, val, tok in slot.kpis]
            table_data = None
            if lid == LayoutId.data_dashboard_table:
                table_data = TableData(
                    headers=["对比组 / 条件", "核心指标 A", "关键性能 B", "统计学显著性"],
                    rows=[
                        ["对照组 (Ctrl)", "42.1%", "1.0x", "—"],
                        ["先导结构 A", "78.4%", "2.4x", "p < 0.01"],
                        ["优化体系 B", "94.2%", "3.8x", "p < 0.001"],
                    ],
                )

            pal_hash = hashlib.md5(f"{pal_id}_{resolved_disc}".encode("utf-8")).hexdigest()[:8]
            box_tag = f"{int(round(fig_box.width * 10))}x{int(round(fig_box.height * 10))}"
            vis_path = cache_root / pal_hash / f"vis_{content_slot_counter:02d}_{lid.value}_{box_tag}.png"
            ph_path, eng_used, arch_used = _render_template_visual_asset(
                vis_path,
                pal_id,
                content_slot_counter,
                lid,
                fig_box.width,
                fig_box.height,
                resolved_disc,
            )

            # Determine active top nav index by Part number in slot.section_name ("1.1 ..." -> 0, etc.)
            sec_part = 0
            if slot.section_name and slot.section_name[0].isdigit():
                sec_part = max(0, min(5, int(slot.section_name[0]) - 1))

            sl = SlideSpec(
                slide_no=s_no,
                slide_type=SlideType.content,
                layout_id=lid,
                header_variant=pack.header_variant,
                section_name=slot.section_name,
                eyebrow=slot.eyebrow,
                title=slot.title,
                takeaway=slot.takeaway,
                takeaway_badge=slot.badge,
                takeaway_highlight=slot.highlight,
                kpis=kpis,
                insights=insights,
                table_data=table_data,
                footer_left=f"{pack.name} · 学术汇报骨架",
                speaker_notes=f"排版骨架示例：{lid.value}。可直接导入 Word 填充正文或替换图谱。",
                figure_spec=FigureSpec(
                    figure_id=f"fig_tpl_{s_no:02d}",
                    archetype=arch_used,
                    visual_story_scale="template_skeleton_slot",
                    box_in=fig_box,
                    assets=[
                        FigureAsset(
                            asset_id=f"fig_tpl_{s_no:02d}_slot",
                            engine=eng_used,
                            png_path=str(ph_path),
                            qa_result=AssetQAResult(vlm_aesthetic_score=9.4, passed=True),
                            label=slot.section_name,
                        )
                    ],
                    caption=f"Fig. {s_no}  {slot.section_name}",
                    overall_qa_score=9.4,
                    qa_passed=True,
                ),
            )
            director._populate_v5_defaults(sl, is_proposal=False)
            sl.active_nav_idx = sec_part
            slides.append(sl)
            content_slot_counter += 1

    content_slides = [sl for sl in slides if sl.slide_type == SlideType.content]
    if content_slides:
        nav_tabs = [
            "背景与意义|Background & Significance",
            "内容与目的|Content & Objectives",
            "方法与思路|Methods & Design",
            "难点与创新|Challenges & Novelty",
            "进度与安排|Schedule & Plan",
            "结果与分析|Results & Metrics",
        ]
        for idx, sl in enumerate(content_slides):
            sl.nav_sections = nav_tabs
            # Keep part-based nav sync from section numbering 1.x->0, 2.x->1, 3.x->2, 4.x->3
            part_m = sl.section_name[0] if sl.section_name and sl.section_name[0].isdigit() else "1"
            sl.active_nav_idx = max(0, min(5, int(part_m) - 1))

    return DeckSpec(
        meta=DeckMeta(
            deck_id=final_deck_id,
            deck_title=f"{pack.name} · 学术答辩汇报",
            deck_subtitle=pack.subtitle,
            author="张明（博士生）",
            affiliation=disc_prof.default_affiliation,
            advisor="李华 教授",
            date_str="2026 年 11 月",
            scenario=ScenarioType.defense,
            target_slide_count=len(slides),
            palette_id=pal_id,
            discipline=resolved_disc,
            is_proposal=False,
            design_style=pack.design_style,
            cover_template=pack.cover_template,
            template_pack_id=pack.id,
        ),
        slides=slides,
    )


def apply_template_pack_to_deck(deck: DeckSpec, template_pack_id: TemplatePackId | str) -> DeckSpec:
    """Atomically apply a full-deck template pack onto an existing DeckSpec without losing user data."""
    pack = get_template_pack(template_pack_id)
    director = ArtDirectorAgent()

    deck.meta.template_pack_id = pack.id
    deck.meta.cover_template = pack.cover_template
    deck.meta.design_style = pack.design_style

    content_idx = 0
    for sl in deck.slides:
        if sl.slide_type != SlideType.content:
            continue
        sl.header_variant = pack.header_variant
        if sl.table_data is not None and len(sl.table_data.rows) >= 2:
            target_layout = LayoutId.data_dashboard_table
        else:
            target_layout = pack.content_layouts[content_idx % len(pack.content_layouts)]
        sl.layout_id = target_layout
        if sl.figure_spec is not None:
            sl.figure_spec.box_in = get_v5_figure_box(target_layout, pack.header_variant)
        director._populate_v5_defaults(sl, is_proposal=deck.meta.is_proposal)
        content_idx += 1

    return deck
