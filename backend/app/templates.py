"""Full-Deck Academic PPT Template Packs (v11.0 — 5 Low-Saturation Morandi Cross-Disciplinary Suites).

Provides 5 strongly differentiated 20-page academic presentation suites with:
- 5 curated low-saturation Morandi editorial palettes (calm, refined, publication-grade)
- Universal cross-disciplinary scholarly copy by default (`general`), PLUS full domain adaptation
  across all 6 disciplines (生物生命 / 临床医学 / 材料能源 / 计算机工程 / 社科经管 / 药学化学)
- 11 pixel-faithful reference-PDF content layouts + 5 distinct Cover / TOC / Divider / Header architectures
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .agents.art_director_agent import ArtDirectorAgent
from .builder.flagship_geom import (
    CONSULTING_MODEL_LAYOUT_ROTATION,
    FLAGSHIP_PURE_VECTOR_LAYOUTS,
    JOURNAL_SPINE_LAYOUT_ROTATION,
)
from .builder.v5_layouts import get_v5_figure_box
from .config import Settings
from .demo_documents import (
    DemoContentSlideSpec,
    SyntheticDemoDocument,
    get_demo_document_for_pack,
)
from .disciplines import get_discipline, resolve_discipline
from .figure_factory.chemdraw_engine import render_molecule
from .figure_factory.cylview3d_engine import render_cylview3d
from .figure_factory.origin_engine import render_origin_plot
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
    DisciplineId,
    EngineType,
    FigureAsset,
    FigureSpec,
    InsightItem,
    KpiItem,
    LayoutId,
    LockedStandards,
    ScenarioType,
    SlideSpec,
    SlideType,
    TableData,
    FLAGSHIP_LAYOUT_IDS,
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
    badge: str = "核心要点"
    highlight: str = ""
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
    header_variant: str
    design_style: DesignStyle
    recommended_palette_id: str
    canvas_bg_hex: str = "#FFFFFF"
    theme_tags: List[str] = field(default_factory=list)
    content_layouts: List[LayoutId] = field(default_factory=list)
    blueprint: List[SkeletonSlotSpec] = field(default_factory=list)
    visual_theme: str = "classic_white"
    fonts: Dict[str, str] = field(default_factory=lambda: {"ea": "Noto Sans SC", "latin": "Inter"})
    domain_tag: str = "学术汇报"


_PURE_VECTOR_PDF_LAYOUTS = frozenset({
    LayoutId.pdf_butterfly_vs,
    LayoutId.pdf_donut_3sector_right,
    LayoutId.pdf_radial_4corner_ring,
    LayoutId.pdf_gantt_5yr_matrix,
    LayoutId.pdf_ascending_4step_timeline,
})

_NO_PNG_REQUIRED_LAYOUTS = _PURE_VECTOR_PDF_LAYOUTS | FLAGSHIP_PURE_VECTOR_LAYOUTS | frozenset({
    LayoutId.three_line_table,
    LayoutId.fishbone_cause_matrix,
})

_PURE_VECTOR_USER_ROTATION: Tuple[LayoutId, ...] = (
    LayoutId.pdf_butterfly_vs,
    LayoutId.pdf_donut_3sector_right,
    LayoutId.pdf_radial_4corner_ring,
    LayoutId.pdf_ascending_4step_timeline,
)


def _blueprint_from_demo_doc(
    doc: SyntheticDemoDocument,
    *,
    cover_eyebrow: str = "ACADEMIC DEFENSE",
) -> List[SkeletonSlotSpec]:
    """Build exact 20-page SkeletonSlotSpec sequence 1:1 from a SyntheticDemoDocument."""
    slots: List[SkeletonSlotSpec] = [
        SkeletonSlotSpec(
            kind="cover",
            section_name="汇报封面",
            eyebrow=cover_eyebrow,
            title=doc.deck_title,
            takeaway=doc.deck_subtitle,
        ),
        SkeletonSlotSpec(
            kind="toc",
            section_name="汇报目录",
            eyebrow="CONTENTS",
            title="汇报内容纲要 · 四大核心板块",
            takeaway="按背景与问题—方案与设计—实证与数据—结论与规划递进呈现",
        ),
    ]
    idx = 0
    for part in doc.parts:
        slots.append(
            SkeletonSlotSpec(
                kind="divider",
                section_name=part.zh,
                eyebrow=f"PART {part.part_no}",
                title=part.zh,
                takeaway=part.en,
                part_no=part.part_no,
                part_en=part.en,
            )
        )
        for _ in range(part.content_count):
            d_sl = doc.slides[idx]
            slots.append(
                SkeletonSlotSpec(
                    kind="content",
                    section_name=d_sl.section_name,
                    eyebrow=d_sl.eyebrow,
                    title=d_sl.title,
                    takeaway=d_sl.takeaway,
                    layout_id=d_sl.layout_id,
                    badge=d_sl.badge,
                    highlight=d_sl.highlight or (d_sl.insights[0][2] if (d_sl.insights and len(d_sl.insights[0]) >= 3) else ""),
                    insights=d_sl.insights,
                    kpis=d_sl.kpis,
                )
            )
            idx += 1
    slots.append(
        SkeletonSlotSpec(
            kind="closing",
            section_name="致谢与展望",
            eyebrow="CLOSING",
            title=doc.closing_title,
            takeaway=doc.closing_subtitle,
        )
    )
    assert len(slots) == 20, f"Demo doc {doc.doc_id} expected 20 slots, got {len(slots)}"
    return slots


# ---------------------------------------------------------------------------
# Universal Cross-Disciplinary Scholarly Copy (Default for All 5 Suites)
# ---------------------------------------------------------------------------

_UNIVERSAL_LAYOUT_COPY: Dict[LayoutId, Tuple[Tuple[Tuple[str, str, str], ...], Tuple[Tuple[str, str, str], ...]]] = {
    LayoutId.pdf_summary_left2_rightfig: (
        (
            ("核心研究瓶颈", "精度泛化失衡：复杂多变量场景难以兼顾高拟合与迁移稳健性\n边界表征缺失：关键系统约束条件尚未形成统一量化基准", "精度与泛化"),
            ("本课题创新路径", "多尺度耦合框架：融合自适应正则约束，兼顾精度与运行效率\n定量协同改进：全区间核心指标提升 28%，批次 RSD < 2.4%", "多尺度协同"),
            ("定量实证图谱", "多组独立对照证实核心指标提升 28%，复现变异系数低于 2.4%", "28% 提升"),
        ),
        (("综合增益", "+28.4%", "s1"), ("核心准确率", "94.6%", "s2"), ("统计显著性", "p < 0.001", "s3")),
    ),
    LayoutId.pdf_butterfly_vs: (
        (
            ("研究视角", "单因素静态分析：依赖经验设定\n耦合刻画不足：忽略非线性交互", "静态单因素"),
            ("前沿热点", "纯数据驱动局限：小样本易过拟合\n可解释性薄弱：复杂边界下泛化稳定性待提升", "泛化局限"),
            ("应用现状", "迁移成本偏高：跨场景适配困难\n一致性波动大：缺少标准化工作流", "迁移成本高"),
            ("本课题范式", "机理与数据双驱：构建统一约束模型\n动态自适应调节：复杂工况精准收敛", "双驱动框架"),
            ("方法突破", "分层特征解耦：引入不确定性量化\n核心误差显著下降：较主流基线降低 18.5%", "误差降幅"),
            ("推广价值", "模块化可扩展：跨平台交叉复核达标\n稳健高效输出：统计显著 p < 0.001", "跨场景验证"),
        ),
        (("传统\n范式", "旧范式", "s1"), ("前沿\n突破", "新范式", "s2")),
    ),
    LayoutId.pdf_dual_header_fig_cards: (
        (
            ("理论意义", "定量因果厘清：揭示关键控制变量与宏观响应映射规律\n跨尺度建模：完善理性设计与机理推演的普适理论依据", "因果机制"),
            ("实践意义", "标准化工作流：建立低成本、高可复现实验与评估闭环\n跨场景稳态：缩短研发周期并加速成果向工程应用转化", "标准转化"),
            ("机理验证", "多维度对照与敏感性分析锁定主导因子", "主导因子"),
            ("示范应用", "多组独立基准与真实场景完成跨批复核", "跨批复核"),
        ),
        (("误差降幅", "-18.5%", "s1"), ("综合效能", "93.4%", "s2"), ("复现精度", "96.8%", "s3")),
    ),
    LayoutId.pdf_donut_3sector_right: (
        (
            ("理论框架构建", "瓶颈梳理与建模：建立兼顾可解释性与统计表达的统一分析指标体系", "理论框架"),
            ("核心机制解析", "多模态融合归因：定量揭示关键子模块边际贡献与协同演化规律", "机制解析"),
            ("系统验证转化", "跨场景消融评测：在 6 组基准验证稳健性，形成开源标准化方案", "系统验证"),
            ("总体目标凝练", "贯通科学假说、方法构建与实证验证三大环节，产出原创高水平学术成果。", "学术闭环"),
        ),
        (("基准数据集", "6 组", "s1"), ("核心指标", "+38%", "s2"), ("预期产出", "3 篇顶刊", "s3")),
    ),
    LayoutId.pdf_banner_dualfig_bottom: (
        (
            ("结构设计与核心优化机制", "多层次协同约束：消除复杂干扰漂移\n全区间线性稳健：保持高度一致响应", "协同约束"),
            ("多维定量表征与统计互证", "三轮独立交叉复核：效能提升 26.4%\n方差分析验证：组间极显著 p < 0.001", "统计互证"),
            ("综合结论", "理论推演与定量实测高度吻合，证实新方法具备显著综合优势。", "闭环支撑"),
        ),
        (("性能增益", "+26.4%", "s1"), ("拟合优度", "0.962", "s2"), ("重现精度", "RSD 1.8%", "s3")),
    ),
    LayoutId.pdf_center_fig_dual_wings: (
        (
            ("理论模型推演", "边界条件推导：明确核心参数稳态区间\n设计空间锁定：提前规避失效盲区", "理论推演"),
            ("鲁棒性边界预测", "极端工况压测：模拟多维扰动响应\n抗扰能力提升：衰减斜率平缓 52%", "抗扰边界"),
            ("关键消融实证", "逐项模块剥离：验证主干机制贡献\n核心增益占比：贡献总提升 68.4%", "消融实证"),
            ("多批次复核验证", "五轮盲测采样：检验跨批次稳定性\n误差严格受控：标准差低于 1.6%", "盲测复核"),
        ),
        (("核心增益", "+68.4%", "s1"), ("方差控制", "< 1.6%", "s2"), ("信度水平", "99.5%", "s3")),
    ),
    LayoutId.pdf_radial_4corner_ring: (
        (
            ("痛点凝练与假说确立", "文献计量溯源：锁定精度与效率权衡矛盾\n科学假说确立：提出多维协同核心假设", "假说确立"),
            ("多维建模与理性设计", "特征空间重构：建立定量优化目标函数\n基准对照确立：高效收敛最优候选方案", "理性设计"),
            ("多模态实证与机理解析", "高精度表征整合：联合控制变量实验验证\n统计归因闭环：持续反馈迭代理论模型", "实证迭代"),
            ("鲁棒评测与转化示范", "跨平台多批验证：核验极端条件稳定性\n成果规范固化：形成可推广技术与方案", "示范推广"),
        ),
        (("评估维度", "4 大类", "s1"), ("模型精度", "R2 = 0.95", "s2"), ("验证样本", "n = 120", "s3")),
    ),
    LayoutId.pdf_tri_column_fig_cards: (
        (
            ("方法创新", "分层自适应解耦：周期缩短 65%\n高置信定量输出：兼顾速度与精度", "分层解耦"),
            ("理论创新", "跨尺度定量映射：突破黑箱局限\n物理机制可解释：奠定理性设计基础", "定量映射"),
            ("应用示范", "真实多场景验证：综合准确率 94.2%\n优异抗干扰鲁棒：具备规模转化潜力", "真实示范"),
        ),
        (("效率提升", "+24.8%", "s1"), ("综合准确率", "94.2%", "s2"), ("误差降幅", "-18.5%", "s3")),
    ),
    LayoutId.pdf_gantt_5yr_matrix: (
        (
            ("文献调研与基线搭建", "完成前沿脉络梳理、基准数据集整理与评价指标体系构建", "基线建模"),
            ("核心模型与方案构建", "完成关键算法/实验体系设计、参数敏感性筛选与初步验证", "方案构建"),
            ("多维实证与机理深化", "完成全量对照消融、多模态表征分析与顶刊论文投稿", "机理深化"),
            ("系统示范与学位结题", "完成跨场景鲁棒性复核、成果固化与学位论文定稿答辩", "结题答辩"),
        ),
        (("总周期", "5 年", "s1"), ("核心模块", "4 项", "s2"), ("关键节点", "8 个", "s3")),
    ),
    LayoutId.pdf_ascending_4step_timeline: (
        (
            ("立项调研基准", "文献综述与平台搭建\n确立基线与定量边界", "基线确立"),
            ("核心方案优化", "三轮正交参数迭代\n核心指标提升超 30%", "方案锁定"),
            ("多维机理互证", "实证消融与理论闭环\n完成顶刊投稿与修回", "机理闭环"),
            ("示范应用结题", "跨场景泛化与专利交付\n高质量完成学位答辩", "成果交付"),
        ),
        (("阶段一", "第一期", "s1"), ("阶段二", "第二期", "s2"), ("阶段三", "第三期", "s3"), ("阶段四", "第四期", "s1")),
    ),
    LayoutId.pdf_left_hero_fig_right_3stack: (
        (
            ("定量趋势与主效应解读", "全区间领先对照：核心指标综合提升 28.4%\n良好线性拟合：多组实测相关系数达 0.96", "趋势显著"),
            ("机制归因与敏感性分析", "关键因素拆解：识别主导效果变化的核心变量\n高扰动稳健输出：有效抑制复杂边界衰减", "机制稳健"),
            ("统计置信与边界结论", "三组独立重复：方差分析极显著 p < 0.001\n优异跨场景复现：满足统计检验规范", "高可重复"),
        ),
        (("综合增益", "+28.4%", "s1"), ("拟合优度", "0.96", "s2"), ("置信水平", "p < 0.001", "s3")),
    ),
}

# Domain-specific metadata & high-impact copy adaptations for all 6 explicit disciplines
_DISCIPLINE_META: Dict[str, Dict[str, Any]] = {
    "general": {
        "monogram": "AS",
        "affiliation": "示例研究中心",
        "major_label": "跨学科综合研究",
        "gantt_rows": [
            ["阶段模块一", "前沿文献综述、基准模型复现与评价指标体系搭建", "", "", "", ""],
            ["阶段模块二", "", "核心方法设计与多维度控制变量实验筛选", "", "", ""],
            ["阶段模块三", "", "", "多模态定量表征、机理归因与期刊论文投稿", "", ""],
            ["阶段模块四", "", "", "", "跨场景泛化验证、成果专利固化与学位答辩", ""],
        ],
    },
    "bio_life": {
        "monogram": "Bio",
        "affiliation": "生命科学学院细胞与分子生物学实验室",
        "major_label": "生物学 / 生命科学",
        "lead_override": {
            LayoutId.pdf_summary_left2_rightfig: "解析肿瘤免疫微环境关键调控通路，揭示效应 T 细胞耗竭逆转的分子机制",
            LayoutId.pdf_left_hero_fig_right_3stack: "单细胞转录组与流式定量证实靶向干预显著重塑免疫微环境并提升应答率",
        },
        "gantt_rows": [
            ["组学筛选", "单细胞 RNA-seq 测序、差异基因富集与候选靶点锁定", "", "", "", ""],
            ["机制解析", "", "CRISPR 敲除株构建、ChIP-seq 与下游信号通路验证", "", "", ""],
            ["动物药效", "", "", "多模型小鼠抑瘤评测与免疫浸润多色流式定量分析", "", ""],
            ["转化总结", "", "", "", "临床队列相关性复核、高水平论文发表与学位答辩", ""],
        ],
    },
    "clinical_med": {
        "monogram": "Med",
        "affiliation": "附属医院临床医学研究中心",
        "major_label": "临床医学",
        "lead_override": {
            LayoutId.pdf_summary_left2_rightfig: "基于多中心前瞻性队列构建精准预后分层模型，显著改善高危患者生存获益",
            LayoutId.pdf_left_hero_fig_right_3stack: "Kaplan-Meier 生存分析与多因素 Cox 回归证实联合方案显著降低不良事件风险",
        },
        "gantt_rows": [
            ["队列入组", "多中心伦理审批、临床基线采集与生物样本库建立", "", "", "", ""],
            ["标志物筛选", "", "多组学血浆标志物筛选与预测列线图模型构建", "", "", ""],
            ["随访验证", "", "", "中位 36 个月生存随访、外部队列验证与亚组森林图分析", "", ""],
            ["指南转化", "", "", "", "临床路径规范撰写、顶刊论著发表与成果推广答辩", ""],
        ],
    },
    "materials_energy": {
        "monogram": "Mat",
        "affiliation": "材料科学与新能源研究院",
        "major_label": "材料科学与工程",
        "lead_override": {
            LayoutId.pdf_summary_left2_rightfig: "构筑高比能异质结界面电极材料，协同突破载流子传输迟缓与长循环衰减瓶颈",
            LayoutId.pdf_left_hero_fig_right_3stack: "电化学阻抗与原位 XPS 表征揭示界面电子重构显著降低反应过电位",
        },
        "gantt_rows": [
            ["材料构筑", "前驱体可控合成、异质结界面调控与晶体结构表征", "", "", "", ""],
            ["电化学评测", "", "半电池/全电池循环寿命、倍率性能与界面阻抗测试", "", "", ""],
            ["原位机理", "", "", "原位 XRD/XPS 演化追踪与 DFT 吸附能垒理论计算", "", ""],
            ["器件放大", "", "", "", "软包电芯工艺放大、稳定性评估与学位论文答辩", ""],
        ],
    },
    "cs_engineering": {
        "monogram": "CS",
        "affiliation": "计算机科学与智能系统实验室",
        "major_label": "计算机科学 / 人工智能",
        "lead_override": {
            LayoutId.pdf_summary_left2_rightfig: "面向多模态长程推理需求，提出轻量稀疏注意力与跨模态对齐协同架构",
            LayoutId.pdf_left_hero_fig_right_3stack: "六大公开基准与全量消融实验证实所提模型兼顾 SOTA 精度与低推理延迟",
        },
        "gantt_rows": [
            ["架构设计", "多模态表征统一框架设计、基准数据集清洗与复现", "", "", "", ""],
            ["训练优化", "", "稀疏注意力算子实现、分布式预训练与指令微调", "", "", ""],
            ["基准评测", "", "", "六大权威榜单 SOTA 对比、消融实验与延迟压测", "", ""],
            ["开源部署", "", "", "", "边缘端量化部署、代码权重开源与顶会论文答辩", ""],
        ],
    },
    "social_econ": {
        "monogram": "Eco",
        "affiliation": "经济与管理科学研究院",
        "major_label": "经济学 / 管理科学",
        "lead_override": {
            LayoutId.pdf_summary_left2_rightfig: "基于多期双重差分与面板数据模型，定量识别核心政策冲击对全要素生产率的净效应",
            LayoutId.pdf_left_hero_fig_right_3stack: "平行趋势检验、安慰剂测试与机制异质性回归证实实证结论稳健可靠",
        },
        "gantt_rows": [
            ["理论假设", "制度背景梳理、博弈/均衡理论建模与研究假说提出", "", "", "", ""],
            ["面板构建", "", "多源宏观与微观企业面板数据匹配、变量测度构建", "", "", ""],
            ["因果识别", "", "", "多期 DID 基准回归、工具变量内生性与稳健性检验", "", ""],
            ["政策建议", "", "", "", "异质性机制阐释、政策模拟报告撰写与论文答辩", ""],
        ],
    },
    "chem_pharma": {
        "monogram": "Rx",
        "affiliation": "药学院计算与合成实验室",
        "major_label": "药物化学",
        "lead_override": {
            LayoutId.pdf_summary_left2_rightfig: "聚焦难成药靶点选择性瓶颈，提出构象预组织先导优化与绿色催化合成新路径",
            LayoutId.pdf_left_hero_fig_right_3stack: "构效关系定量表征与动力学互证证实优选化合物活性显著提升且脱靶风险降低",
        },
        "gantt_rows": [
            ["虚拟筛选", "靶点口袋构象分析、药效团建模与候选分子库初筛", "", "", "", ""],
            ["合成优化", "", "先导骨架定向合成、多轮构效关系迭代与理化性质优化", "", "", ""],
            ["活性机理", "", "", "酶学 IC50 测定、细胞选择性及共晶/动力学机理互证", "", ""],
            ["成药评估", "", "", "", "体内药代动力学评估、发明专利申报与学位答辩", ""],
        ],
    },
}


# Section title & lead sentence strictly aligned with each PDF layout's exact visual semantics
_LAYOUT_SECTION_META: Dict[LayoutId, List[Tuple[str, str, str]]] = {
    LayoutId.pdf_summary_left2_rightfig: [
        ("研究背景与核心科学问题", "RESEARCH BACKGROUND", "聚焦领域核心科学瓶颈，提出多尺度协同优化与定量验证新路径"),
        ("关键问题深化与实证定位", "PROBLEM ANALYSIS", "结合预实验定量表征结果，精准锚定核心性能提升的关键调控变量"),
    ],
    LayoutId.pdf_butterfly_vs: [
        ("国内外研究现状与范式对比", "STATE OF ART VS", "系统对照传统方法局限与本课题双驱动新范式的综合性能优势"),
    ],
    LayoutId.pdf_dual_header_fig_cards: [
        ("课题研究的理论与实践意义", "SIGNIFICANCE", "从基础机理理论突破与标准化应用转化两个维度系统阐明课题价值"),
        ("实验方案与转化路径验证", "TRANSLATION", "联动定量表征数据与三阶转化路径，验证体系鲁棒性与规模化可行性"),
    ],
    LayoutId.pdf_donut_3sector_right: [
        ("总体研究目标体系", "RESEARCH OBJECTIVES", "围绕核心科学假说，构建理论框架—机制解析—系统验证三维递进目标"),
    ],
    LayoutId.pdf_banner_dualfig_bottom: [
        ("核心研究内容与技术方案", "RESEARCH CONTENT", "面向高精度与强泛化需求，构建结构优化与多维定量表征验证闭环"),
        ("关键机制验证与多维表征", "MECHANISM PROOF", "联用控制变量实验与定量统计分析，从微观层面证实核心协同规律"),
    ],
    LayoutId.pdf_center_fig_dual_wings: [
        ("理论依据与实验支撑", "THEORETICAL BASIS", "左右对称梳理理论模型推演与关键消融实验互证，形成严谨证据链"),
    ],
    LayoutId.pdf_radial_4corner_ring: [
        ("总体研究思路与技术闭环", "RESEARCH STRATEGY", "以核心科学假说为轴心，辐射痛点凝练、理性设计、实证解析与转化示范"),
    ],
    LayoutId.pdf_tri_column_fig_cards: [
        ("核心创新点与量化对标", "KEY INNOVATIONS", "从方法创新、理论创新与应用示范三大维度定量呈现核心突破幅度"),
        ("多维成果对比与推广价值", "IMPACT SUMMARY", "整合实测表征图谱、性能增益指标与三阶转化路径验证推广潜力"),
    ],
    LayoutId.pdf_gantt_5yr_matrix: [
        ("研究进度安排与里程碑计划", "SCHEDULE MATRIX", "明确 2026—2030 年四大核心研究模块的交叉推进节奏与交付节点"),
    ],
    LayoutId.pdf_ascending_4step_timeline: [
        ("阶段递进目标与预期成果", "PHASED MILESTONES", "沿四个关键时间节点递进推进研究深度，最终完成顶刊论文与示范交付"),
    ],
    LayoutId.pdf_left_hero_fig_right_3stack: [
        ("核心实验结果与机理讨论", "RESULTS & DISCUSSION", "以定量表征图谱为核心锚点，逐层递进阐释主效应趋势、归因机制与置信度"),
        ("综合结论与未来研究展望", "CONCLUSION & OUTLOOK", "系统总结核心实证支撑的科学发现，明确下一阶段拓展与转化方向"),
    ],
}


# Part-aligned 13 content slot titles (strictly monotonic: 1.x Background -> 2.x Methods -> 3.x Evidence -> 4.x Schedule & Outlook)
_PART_SLOT_META: List[Tuple[str, str, str]] = [
    ("核心研究背景与痛点", "RESEARCH BACKGROUND", "聚焦领域核心科学瓶颈，阐明多尺度协同研究切入点"),
    ("国内外研究现状对比", "LITERATURE REVIEW", "系统梳理现有主流方法局限，明确本课题对比优势"),
    ("课题选题意义与价值", "SIGNIFICANCE", "从基础理论突破与标准化应用转化两方面阐明选题价值"),
    ("总体研究目标体系", "RESEARCH OBJECTIVES", "围绕核心科学假说，构建理论框架—方法设计—验证闭环"),
    ("总体技术路线与方案", "RESEARCH STRATEGY", "确立分阶段设计思路、关键控制变量与系统技术框架"),
    ("核心方法设计与理论推导", "METHODOLOGY & THEORY", "结合理论模型推演与方案构筑细节，形成严谨论证主线"),
    ("定量实证与基准对照", "QUANTITATIVE EVIDENCE", "通过多组独立对照与统计检验证实所提方案的核心增益"),
    ("多维表征与机理解析", "MECHANISM ANALYSIS", "联用控制变量实验与定量拟合归因，揭示主导调控机制"),
    ("关键消融与鲁棒性验证", "ABLATION & ROBUSTNESS", "开展模块剥离与极端边界测试，验证方法跨场景稳定性"),
    ("核心创新点与综合优势", "KEY INNOVATIONS", "从方法、理论与实证应用三维定量汇总课题主要突破"),
    ("综合讨论与关键发现", "DISCUSSION", "归纳核心实证结论与边界条件，回应预研核心关切"),
    ("研究进度与里程碑安排", "SCHEDULE MATRIX", "明确 2026—2030 年四大核心研究模块的交叉推进节奏与交付节点"),
    ("阶段成果规划与未来展望", "FUTURE OUTLOOK", "梳理专利论文成果规划与下一阶段放大验证方向"),
]


def _content_blueprint(
    pack_title: str,
    pack_subtitle: str,
    layouts: List[LayoutId],
) -> List[SkeletonSlotSpec]:
    """Assemble an exact 20-page academic presentation blueprint:
    Cover(1) + TOC(1) + Part1(1)+3C + Part2(1)+3C + Part3(1)+4C + Part4(1)+3C + Closing(1) = 20 pages.
    """
    parts = [
        ("01", "研究背景与科学问题", "BACKGROUND & SCIENTIFIC HYPOTHESIS", 3),
        ("02", "总体方案与核心方法", "METHODOLOGY & RESEARCH DESIGN", 3),
        ("03", "核心实验与机理深化", "QUANTITATIVE EVIDENCE & MECHANISM", 4),
        ("04", "综合讨论与未来展望", "CONCLUSION & FUTURE PERSPECTIVES", 3),
    ]
    slots: List[SkeletonSlotSpec] = [
        SkeletonSlotSpec(
            kind="cover",
            section_name="学术汇报封面",
            eyebrow="ACADEMIC DEFENSE",
            title=pack_title,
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
    for part_i, (p_no, p_zh, p_en, count) in enumerate(parts, start=1):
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
        for sub_i in range(1, count + 1):
            lid = layouts[c_idx % len(layouts)]
            base_title, label_eye, label_take = _PART_SLOT_META[c_idx % len(_PART_SLOT_META)]
            label_title = f"{part_i}.{sub_i} {base_title}"
            ins_pack, kpi_pack = _UNIVERSAL_LAYOUT_COPY[lid]
            slots.append(
                SkeletonSlotSpec(
                    kind="content",
                    section_name=label_title,
                    eyebrow=f"PART {p_no} · {label_eye}",
                    title=label_title,
                    takeaway=label_take,
                    layout_id=lid,
                    badge="核心要点",
                    highlight=ins_pack[0][2],
                    insights=ins_pack,
                    kpis=kpi_pack,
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


_EDITORIAL_LAYOUTS = [
    LayoutId.pdf_summary_left2_rightfig,
    LayoutId.pdf_butterfly_vs,
    LayoutId.pdf_dual_header_fig_cards,
    LayoutId.pdf_donut_3sector_right,
    LayoutId.pdf_radial_4corner_ring,
    LayoutId.pdf_banner_dualfig_bottom,
    LayoutId.pdf_center_fig_dual_wings,
    LayoutId.pdf_left_hero_fig_right_3stack,
    LayoutId.pdf_summary_left2_rightfig,
    LayoutId.pdf_tri_column_fig_cards,
    LayoutId.pdf_left_hero_fig_right_3stack,
    LayoutId.pdf_gantt_5yr_matrix,
    LayoutId.pdf_ascending_4step_timeline,
]

_MODULAR_LAYOUTS = [
    LayoutId.pdf_dual_header_fig_cards,
    LayoutId.pdf_butterfly_vs,
    LayoutId.pdf_summary_left2_rightfig,
    LayoutId.pdf_donut_3sector_right,
    LayoutId.pdf_radial_4corner_ring,
    LayoutId.pdf_center_fig_dual_wings,
    LayoutId.pdf_banner_dualfig_bottom,
    LayoutId.pdf_left_hero_fig_right_3stack,
    LayoutId.pdf_dual_header_fig_cards,
    LayoutId.pdf_tri_column_fig_cards,
    LayoutId.pdf_left_hero_fig_right_3stack,
    LayoutId.pdf_gantt_5yr_matrix,
    LayoutId.pdf_ascending_4step_timeline,
]

_EXECUTIVE_LAYOUTS = [
    LayoutId.pdf_left_hero_fig_right_3stack,
    LayoutId.pdf_butterfly_vs,
    LayoutId.pdf_dual_header_fig_cards,
    LayoutId.pdf_donut_3sector_right,
    LayoutId.pdf_radial_4corner_ring,
    LayoutId.pdf_summary_left2_rightfig,
    LayoutId.pdf_banner_dualfig_bottom,
    LayoutId.pdf_center_fig_dual_wings,
    LayoutId.pdf_summary_left2_rightfig,
    LayoutId.pdf_tri_column_fig_cards,
    LayoutId.pdf_left_hero_fig_right_3stack,
    LayoutId.pdf_gantt_5yr_matrix,
    LayoutId.pdf_ascending_4step_timeline,
]

_JOURNAL_2026_LAYOUTS = [
    LayoutId.pdf_banner_dualfig_bottom,
    LayoutId.pdf_butterfly_vs,
    LayoutId.pdf_summary_left2_rightfig,
    LayoutId.pdf_donut_3sector_right,
    LayoutId.pdf_radial_4corner_ring,
    LayoutId.pdf_dual_header_fig_cards,
    LayoutId.pdf_left_hero_fig_right_3stack,
    LayoutId.pdf_center_fig_dual_wings,
    LayoutId.pdf_summary_left2_rightfig,
    LayoutId.pdf_tri_column_fig_cards,
    LayoutId.pdf_left_hero_fig_right_3stack,
    LayoutId.pdf_gantt_5yr_matrix,
    LayoutId.pdf_ascending_4step_timeline,
]

_SIDEBAR_ARCH_LAYOUTS = [
    LayoutId.pdf_center_fig_dual_wings,
    LayoutId.pdf_butterfly_vs,
    LayoutId.pdf_dual_header_fig_cards,
    LayoutId.pdf_donut_3sector_right,
    LayoutId.pdf_radial_4corner_ring,
    LayoutId.pdf_banner_dualfig_bottom,
    LayoutId.pdf_summary_left2_rightfig,
    LayoutId.pdf_left_hero_fig_right_3stack,
    LayoutId.pdf_dual_header_fig_cards,
    LayoutId.pdf_tri_column_fig_cards,
    LayoutId.pdf_left_hero_fig_right_3stack,
    LayoutId.pdf_gantt_5yr_matrix,
    LayoutId.pdf_ascending_4step_timeline,
]


TEMPLATE_PACKS: Dict[TemplatePackId, TemplatePackProfile] = {
    TemplatePackId.editorial_precision: TemplatePackProfile(
        id=TemplatePackId.editorial_precision,
        name="开题答辩 · 典藏蓝",
        short_title="典藏蓝",
        subtitle="雾岚低饱和灰蓝 · 顶部反白章节导航 · 左栏拼贴目录 · 全学科开题经典",
        description="复刻高校高规格开题答辩规范：低饱和雾岚深蓝配纯白留白画布、顶部反白导航栏与左栏竖排目录，克制沉稳、全学科通用。",
        cover_template=CoverTemplateId.hero_band_bottom_bar,
        header_variant="nav_tabs",
        design_style=DesignStyle.defense_modular,
        recommended_palette_id="custom_2E475D_7D96A8",
        canvas_bg_hex="#FFFFFF",
        theme_tags=["低饱和雾岚蓝", "顶部章节导航", "全学科开题首选"],
        content_layouts=_EDITORIAL_LAYOUTS,
        blueprint=_blueprint_from_demo_doc(
            get_demo_document_for_pack(TemplatePackId.editorial_precision),
            cover_eyebrow="GRADUATE THESIS DEFENSE",
        ),
        visual_theme="classic_white",
        fonts={"ea": "Noto Sans SC", "latin": "Inter"},
        domain_tag="研究生答辩",
    ),
    TemplatePackId.modular_defense: TemplatePackProfile(
        id=TemplatePackId.modular_defense,
        name="硕博答辩 · 菱徽极简白",
        short_title="菱徽极简白",
        subtitle="暮紫低饱和灰岚 · 双菱角极简顶栏 · 柔灰胶囊目录 · 现代极简学术风",
        description="低饱和暮紫灰岚搭配双倾斜菱形几何页眉、柔灰圆角胶囊目录与分段式 PART ONE 过渡页，清透克制、呼吸感十足。",
        cover_template=CoverTemplateId.floating_rounded_hero_card,
        header_variant="diamond_minimal",
        design_style=DesignStyle.defense_modular,
        recommended_palette_id="custom_5B4E6E_9E93B0",
        canvas_bg_hex="#FFFFFF",
        theme_tags=["低饱和暮紫灰", "节点导轨顶栏", "硕博答辩首选"],
        content_layouts=_MODULAR_LAYOUTS,
        blueprint=_blueprint_from_demo_doc(
            get_demo_document_for_pack(TemplatePackId.modular_defense),
            cover_eyebrow="PHARMA THESIS PROPOSAL",
        ),
        visual_theme="classic_white",
        fonts={"ea": "Noto Sans SC", "latin": "Inter"},
        domain_tag="医药开题",
    ),
    TemplatePackId.executive_minimal: TemplatePackProfile(
        id=TemplatePackId.executive_minimal,
        name="课题汇报 · 倒梯形顶栏",
        short_title="倒梯形顶栏",
        subtitle="檀棕低饱和绛灰 · 悬垂倒梯形导航 · 典雅双框封面 · 课题结题/评审风",
        description="低饱和玫瑰檀棕配顶部通栏悬垂倒梯形标签、极简对齐目录与典雅双框封面，纯白画布、庄重有秩序感。",
        cover_template=CoverTemplateId.top_bottom_bands_framed,
        header_variant="trapezoid_hang",
        design_style=DesignStyle.consulting_editorial,
        recommended_palette_id="custom_7A4A48_B08A7E",
        canvas_bg_hex="#FFFFFF",
        theme_tags=["低饱和檀棕灰", "倒梯形顶栏", "课题结题首选"],
        content_layouts=_EXECUTIVE_LAYOUTS,
        blueprint=_blueprint_from_demo_doc(
            get_demo_document_for_pack(TemplatePackId.executive_minimal),
            cover_eyebrow="MATERIALS MILESTONE REVIEW",
        ),
        visual_theme="classic_white",
        fonts={"ea": "Noto Sans SC", "latin": "Inter"},
        domain_tag="材料进展",
    ),
    TemplatePackId.journal_2026_tabs: TemplatePackProfile(
        id=TemplatePackId.journal_2026_tabs,
        name="顶刊 2026 · 胶囊页签",
        short_title="胶囊页签",
        subtitle="苍松低饱和雾绿 · 2026 顶栏圆角页签 · 白底描边目录 · 顶刊论文风",
        description="低饱和苍松桉叶灰绿配 4 枚独立圆顶页签、2026 杂志大字水印封面与白底细描边目录，直接适配各学科插图。",
        cover_template=CoverTemplateId.left_aligned_rounded_panel,
        header_variant="top_tab_cards",
        design_style=DesignStyle.defense_modular,
        recommended_palette_id="custom_3A5B56_7E9E97",
        canvas_bg_hex="#FFFFFF",
        theme_tags=["低饱和苍松绿", "2026顶栏页签", "论文插图直嵌"],
        content_layouts=_JOURNAL_2026_LAYOUTS,
        blueprint=_blueprint_from_demo_doc(
            get_demo_document_for_pack(TemplatePackId.journal_2026_tabs),
            cover_eyebrow="EMPIRICAL ECONOMICS 2026",
        ),
        visual_theme="classic_white",
        fonts={"ea": "Noto Sans SC", "latin": "Inter"},
        domain_tag="经管实证",
    ),
    TemplatePackId.sidebar_arch_curve: TemplatePackProfile(
        id=TemplatePackId.sidebar_arch_curve,
        name="学位汇报 · 拱顶侧栏",
        short_title="拱顶侧栏",
        subtitle="石墨砚蓝×暖砂金 · 全高左侧常驻导航 · 穹顶弧线封面 · 博士大论文首选",
        description="低饱和石墨砚蓝配暖砂金细边、左侧全高常驻章节导航与穹顶弧线封面，长报告章节脉络一目了然。",
        cover_template=CoverTemplateId.chevron_v_cut_banner,
        header_variant="left_sidebar",
        design_style=DesignStyle.defense_modular,
        recommended_palette_id="custom_6E5B43_B49D7E",
        canvas_bg_hex="#FFFFFF",
        theme_tags=["低饱和暖岩金", "左侧拱顶导航", "博士大论文首选"],
        content_layouts=_SIDEBAR_ARCH_LAYOUTS,
        blueprint=_blueprint_from_demo_doc(
            get_demo_document_for_pack(TemplatePackId.sidebar_arch_curve),
            cover_eyebrow="ENGINEERING PROJECT CLOSING",
        ),
        visual_theme="classic_white",
        fonts={"ea": "Noto Sans SC", "latin": "Inter"},
        domain_tag="工科结题",
    ),
    TemplatePackId.glassmorphism_lumen: TemplatePackProfile(
        id=TemplatePackId.glassmorphism_lumen,
        name="玻璃拟态光感风 · 极光透叠",
        short_title="玻璃拟态",
        subtitle="弥散极光柔光渐变 · 84% 磨砂透叠卡片 · 1px 高光描边 · 科技产品发布",
        description="基于弥散渐变光源与 84% 不透明度磨砂玻璃图层构建，搭配微光胶囊顶栏与低密度核心指标大字，专为前沿软件与系统架构发布设计。",
        cover_template=CoverTemplateId.cover_glass_aurora,
        header_variant="glass_capsule",
        design_style=DesignStyle.defense_modular,
        recommended_palette_id="custom_4F6BED_7C5CFF",
        canvas_bg_hex="#EEF2FF",
        theme_tags=["84% 磨砂卡片", "弥散柔光渐变", "产品发布首选"],
        content_layouts=[sl.layout_id for sl in get_demo_document_for_pack(TemplatePackId.glassmorphism_lumen).slides],
        blueprint=_blueprint_from_demo_doc(
            get_demo_document_for_pack(TemplatePackId.glassmorphism_lumen),
            cover_eyebrow="LUMINA OS 3.0 LAUNCH",
        ),
        visual_theme="glassmorphism",
        fonts={"ea": "Noto Sans SC", "latin": "Inter", "mono": "IBM Plex Mono"},
        domain_tag="科技发布",
    ),
    TemplatePackId.morandi_atelier: TemplatePackProfile(
        id=TemplatePackId.morandi_atelier,
        name="高级莫兰迪风 · 杂志留白",
        short_title="莫兰迪风",
        subtitle="燕麦暖纸基底 · 鼠尾草绿×灰粉双色 · Noto Serif 衬线标题 · 品牌策略提案",
        description="采用低饱和燕麦色画布、鼠尾草绿与玫瑰灰粉非对称杂志切割，配合原生 Noto Serif SC 衬线标题与大留白呼吸节奏，凸显品牌与设计提案质感。",
        cover_template=CoverTemplateId.cover_morandi_editorial,
        header_variant="morandi_journal",
        design_style=DesignStyle.consulting_editorial,
        recommended_palette_id="custom_5F7062_C2A69C",
        canvas_bg_hex="#F4F1EC",
        theme_tags=["Noto Serif 衬线", "燕麦鼠尾草色板", "品牌提案首选"],
        content_layouts=[sl.layout_id for sl in get_demo_document_for_pack(TemplatePackId.morandi_atelier).slides],
        blueprint=_blueprint_from_demo_doc(
            get_demo_document_for_pack(TemplatePackId.morandi_atelier),
            cover_eyebrow="SUYU 2026 BRAND STRATEGY",
        ),
        visual_theme="morandi_editorial",
        fonts={"ea": "Noto Sans SC", "heading_ea": "Noto Serif SC", "latin": "Inter", "mono": "IBM Plex Mono"},
        domain_tag="品牌策略",
    ),
    TemplatePackId.bento_grid_pro: TemplatePackProfile(
        id=TemplatePackId.bento_grid_pro,
        name="Bento 便当格风 · 精密仪表",
        short_title="Bento 网格",
        subtitle="精密圆角模块拼装 · 深墨指标锚点 · IBM Plex Mono 数值 · 季度经营复盘",
        description="将每页组织为严谨圆角 Bento 模块网格，辅以深色高对比 KPI 主砖、轻量状态徽章与等宽统计数字，清晰呈现增长归因与经营指标。",
        cover_template=CoverTemplateId.cover_bento_mosaic,
        header_variant="bento_pills",
        design_style=DesignStyle.defense_modular,
        recommended_palette_id="custom_2563EB_059669",
        canvas_bg_hex="#F2F4F8",
        theme_tags=["Bento 模块拼装", "深墨数据锚点", "经营复盘首选"],
        content_layouts=[sl.layout_id for sl in get_demo_document_for_pack(TemplatePackId.bento_grid_pro).slides],
        blueprint=_blueprint_from_demo_doc(
            get_demo_document_for_pack(TemplatePackId.bento_grid_pro),
            cover_eyebrow="Q4 BUSINESS REVIEW",
        ),
        visual_theme="bento_grid",
        fonts={"ea": "Noto Sans SC", "latin": "Inter", "mono": "IBM Plex Mono"},
        domain_tag="经营复盘",
    ),
    TemplatePackId.journal_spine_editorial: TemplatePackProfile(
        id=TemplatePackId.journal_spine_editorial,
        name="09 硕士开题答辩 · 蓝白学术风",
        short_title="蓝白开题风",
        subtitle="深蓝学术导航顶栏 · 出版级精细字阶 · ChemDraw + 3D PBR + OriginPro 实景图谱",
        description="经典高校硕士开题答辩蓝白静态视觉体系：6 栏顶导、无框柔灰卡片、细虚线工艺与 13 套学术逻辑骨架，内嵌 ChemDraw 2D、Studio PBR 3D 与 OriginPro 定量图表。",
        cover_template=CoverTemplateId.cover_journal_spine,
        header_variant="journal_spine",
        design_style=DesignStyle.defense_modular,
        recommended_palette_id="custom_173459_5B7FAE",
        canvas_bg_hex="#FFFFFF",
        theme_tags=["开题答辩", "蓝白学术", "ChemDraw+3D", "高定 20 页"],
        content_layouts=list(JOURNAL_SPINE_LAYOUT_ROTATION),
        blueprint=_blueprint_from_demo_doc(
            get_demo_document_for_pack(TemplatePackId.journal_spine_editorial),
            cover_eyebrow="THESIS PROPOSAL",
        ),
        visual_theme="journal_spine",
        fonts={"ea": "Noto Sans SC", "heading_ea": "Noto Serif SC", "latin": "Inter", "mono": "IBM Plex Mono"},
        domain_tag="开题答辩",
    ),
    TemplatePackId.consulting_mental_models: TemplatePackProfile(
        id=TemplatePackId.consulting_mental_models,
        name="10 咨询战略 · 思维模型风",
        short_title="战略模型风",
        subtitle="浅灰巨号水印 · 钴蓝砖红对比 · 13 套经典咨询战略模型骨架",
        description="融合 150pt 浅灰编号水印与高结构决策框架（等距五步阶梯、SWOT 风车、波特五力、U 型破局、AARRR 漏斗、3D 金字塔），适配商业战略与管培汇报。",
        cover_template=CoverTemplateId.cover_consulting_model,
        header_variant="consulting_watermark",
        design_style=DesignStyle.consulting_editorial,
        recommended_palette_id="custom_0F3482_A63A3A",
        canvas_bg_hex="#FFFFFF",
        theme_tags=["巨号水印", "思维模型", "战略咨询", "高定 20 页"],
        content_layouts=list(CONSULTING_MODEL_LAYOUT_ROTATION),
        blueprint=_blueprint_from_demo_doc(
            get_demo_document_for_pack(TemplatePackId.consulting_mental_models),
            cover_eyebrow="STRATEGY & MENTAL MODELS",
        ),
        visual_theme="consulting_watermark",
        fonts={"ea": "Noto Sans SC", "latin": "Inter", "mono": "IBM Plex Mono"},
        domain_tag="战略咨询",
    ),
}


def list_template_packs() -> List[TemplatePackProfile]:
    return [
        TEMPLATE_PACKS[TemplatePackId.editorial_precision],
        TEMPLATE_PACKS[TemplatePackId.modular_defense],
        TEMPLATE_PACKS[TemplatePackId.executive_minimal],
        TEMPLATE_PACKS[TemplatePackId.journal_2026_tabs],
        TEMPLATE_PACKS[TemplatePackId.sidebar_arch_curve],
        TEMPLATE_PACKS[TemplatePackId.glassmorphism_lumen],
        TEMPLATE_PACKS[TemplatePackId.morandi_atelier],
        TEMPLATE_PACKS[TemplatePackId.bento_grid_pro],
        TEMPLATE_PACKS[TemplatePackId.journal_spine_editorial],
        TEMPLATE_PACKS[TemplatePackId.consulting_mental_models],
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
) -> Tuple[str, EngineType, ArchetypeId, str, Optional[Dict[str, Any]]]:
    """Generate distinct publication-grade scientific visuals matched to discipline (universal by default)."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    is_general = discipline in ("general", "auto", "")
    disc_prof = get_discipline(None if is_general else discipline)
    supports_mol = (not is_general) and disc_prof.supports_molecules

    plot_data_override: Optional[Dict[str, Any]] = None
    if is_general:
        # Universal cross-disciplinary quantitative charts (zero domain-specific jargon!)
        universal_recipe: List[Tuple[str, str, Optional[Dict[str, Any]]]] = [
            ("origin", "nature_grouped_bar", {
                "categories": ["Stage I", "Stage II", "Stage III", "Stage IV"],
                "series": [
                    {"name": "Baseline", "values": [2.1, 2.8, 3.5, 4.1], "errors": [0.22, 0.26, 0.30, 0.34]},
                    {"name": "Proposed", "values": [2.6, 4.7, 7.1, 9.2], "errors": [0.24, 0.38, 0.45, 0.52]},
                ],
                "ylabel": "Performance Index",
            }),
            ("origin", "kinetics_spline", {
                "x": [0, 10, 20, 30, 45, 60, 90, 120],
                "series": [
                    {"name": "Proposed", "y": [0, 30, 58, 78, 90, 94, 96, 96], "marker": "o", "hollow": False},
                    {"name": "Baseline", "y": [0, 15, 31, 43, 54, 61, 67, 69], "marker": "s", "hollow": True},
                    {"name": "Control", "y": [0, 5, 9, 13, 17, 20, 22, 24], "marker": "^", "hollow": True},
                ],
                "xlabel": "Iteration / Time (min)",
                "ylabel": "Convergence Score (%)",
                "peak_note": "96% at t = 45",
            }),
            ("origin", "paired_gain_bar", {
                "categories": ["Group A", "Group B", "Group C", "Group D"],
                "control": [44.0, 61.5, 49.2, 52.8],
                "this_work": [88.4, 92.1, 86.5, 85.2],
                "control_label": "Baseline",
                "work_label": "Proposed",
                "ylabel": "Evaluation Metric (%)",
            }),
            ("origin", "nature_horizontal_ranked", {
                "labels": ["Baseline", "Method A", "Method B", "Method C", "Proposed"],
                "values": [18.0, 36.0, 54.0, 74.0, 94.0],
                "xlabel": "Normalized Efficiency (%)",
            }),
            ("origin", "cs_roc_curve", {
                "labels": ["Proposed (AUC = 0.962)", "Model B (AUC = 0.914)", "Model A (AUC = 0.878)", "Linear (AUC = 0.821)"],
            }),
            ("origin", "benchmark_scatter", {
                "xlabel": "Relative Complexity / Cost",
                "ylabel": "Overall Accuracy (%)",
            }),
            ("origin", "social_radar_profile", {
                "dimensions": ["Accuracy", "Robustness", "Efficiency", "Scalability", "Interpretability", "Generalization"],
                "series": [
                    {"name": "Proposed Framework", "values": [92, 90, 88, 91, 89, 93], "ls": "-"},
                    {"name": "Benchmark SOTA", "values": [76, 74, 72, 75, 70, 73], "ls": "--"},
                    {"name": "Classical Baseline", "values": [58, 60, 62, 56, 61, 57], "ls": ":"},
                ],
            }),
            ("origin", "nature_step_drop_zoom", {
                "categories": ["Raw", "Ablation 1", "Ablation 2", "Ablation 3", "Opt A", "Opt B"],
                "ylabel": "Residual Error Rate (%)",
            }),
        ]
        kind, param, plot_data_override = universal_recipe[slot_idx % len(universal_recipe)]
    else:
        if discipline == "bio_life":
            recipe = [
                ("origin", "bio_volcano_plot"),
                ("origin", "nature_grouped_bar"),
                ("origin", "kinetics_spline"),
                ("origin", "paired_gain_bar"),
                ("origin", "nature_horizontal_ranked"),
                ("mech", "bio_signaling_pathway"),
                ("origin", "nature_step_drop_zoom"),
                ("origin", "cs_ablation_bar"),
            ]
        elif discipline == "clinical_med":
            recipe = [
                ("origin", "clinical_km_survival"),
                ("origin", "clinical_forest_plot"),
                ("origin", "nature_grouped_bar"),
                ("origin", "paired_gain_bar"),
                ("origin", "nature_horizontal_ranked"),
                ("mech", "clinical_consort_flow"),
                ("origin", "kinetics_spline"),
                ("origin", "nature_step_drop_zoom"),
            ]
        elif discipline == "materials_energy":
            recipe = [
                ("origin", "electrochem_suite"),
                ("origin", "xps_deconv"),
                ("origin", "dft_energy_profile"),
                ("origin", "nature_grouped_bar"),
                ("origin", "kinetics_spline"),
                ("origin", "paired_gain_bar"),
                ("origin", "nature_horizontal_ranked"),
                ("origin", "dft_slab_bader_link"),
            ]
        elif discipline == "cs_engineering":
            recipe = [
                ("origin", "cs_ablation_bar"),
                ("origin", "cs_roc_curve"),
                ("origin", "cs_confusion_matrix"),
                ("origin", "benchmark_scatter"),
                ("origin", "ml_parity_kde"),
                ("mech", "cs_system_architecture"),
                ("origin", "nature_grouped_bar"),
                ("origin", "nature_horizontal_ranked"),
            ]
        elif discipline == "social_econ":
            recipe = [
                ("origin", "social_coef_plot"),
                ("origin", "social_radar_profile"),
                ("origin", "nature_grouped_bar"),
                ("origin", "paired_gain_bar"),
                ("origin", "nature_horizontal_ranked"),
                ("mech", "social_sem_framework"),
                ("origin", "kinetics_spline"),
                ("origin", "benchmark_scatter"),
            ]
        else:
            # chem_pharma (only when explicitly chosen!)
            recipe = [
                ("origin", "nature_grouped_bar"),
                ("origin", "kinetics_spline"),
                ("origin", "paired_gain_bar"),
                ("chem2d", "Cc1ccc(NC(=O)c2ccc(CN3CCN(C)CC3)cc2)cc1Nc4nccc(n4)c5cccnc5"),
                ("origin", "dft_energy_profile"),
                ("origin", "nature_horizontal_ranked"),
                ("chem3d", "C[C@@H]1CC[C@H]2[C@@H](C)C(=O)O[C@@H]3O[C@@]4(C)CC[C@@H]1[C@@]23OO4"),
                ("origin", "nature_step_drop_zoom"),
            ]
        kind, param = recipe[slot_idx % len(recipe)]
        if kind == "origin":
            _origin_defaults: Dict[str, Dict[str, Any]] = {
                "cs_ablation_bar": {
                    "categories": ["Accuracy", "F1-Score", "mAP@50"],
                    "series": [
                        {"name": "Baseline", "values": [81.2, 79.5, 76.4]},
                        {"name": "+Sparse Attn", "values": [86.8, 85.1, 82.9]},
                        {"name": "+Cross-Modal", "values": [90.4, 88.9, 87.2]},
                        {"name": "Ours (Full)", "values": [94.6, 92.8, 91.5]},
                    ],
                    "ylabel": "Benchmark Score (%)",
                },
                "cs_roc_curve": {
                    "labels": [
                        "Ours (AUC = 0.962)",
                        "Transformer (AUC = 0.914)",
                        "GNN Baseline (AUC = 0.878)",
                        "Linear (AUC = 0.821)",
                    ],
                },
                "nature_grouped_bar": {
                    "categories": ["Stage I", "Stage II", "Stage III", "Stage IV"],
                    "series": [
                        {"name": "Baseline", "values": [2.1, 2.8, 3.5, 4.1], "errors": [0.22, 0.26, 0.30, 0.34]},
                        {"name": "Proposed", "values": [2.6, 4.7, 7.1, 9.2], "errors": [0.24, 0.38, 0.45, 0.52]},
                    ],
                    "ylabel": "Performance Index",
                },
                "kinetics_spline": {
                    "x": [0, 10, 20, 30, 45, 60, 90, 120],
                    "series": [
                        {"name": "Proposed", "y": [0, 30, 58, 78, 90, 94, 96, 96], "marker": "o", "hollow": False},
                        {"name": "Baseline", "y": [0, 15, 31, 43, 54, 61, 67, 69], "marker": "s", "hollow": True},
                        {"name": "Control", "y": [0, 5, 9, 13, 17, 20, 22, 24], "marker": "^", "hollow": True},
                    ],
                    "xlabel": "Time (min)",
                    "ylabel": "Response (%)",
                },
                "paired_gain_bar": {
                    "categories": ["Group A", "Group B", "Group C", "Group D"],
                    "control": [44.0, 61.5, 49.2, 52.8],
                    "this_work": [88.4, 92.1, 86.5, 85.2],
                    "control_label": "Baseline",
                    "work_label": "Proposed",
                    "ylabel": "Evaluation Metric (%)",
                },
                "nature_horizontal_ranked": {
                    "labels": ["Baseline", "Method A", "Method B", "Method C", "Proposed"],
                    "values": [18.0, 36.0, 54.0, 74.0, 94.0],
                    "xlabel": "Normalized Efficiency (%)",
                },
                "social_radar_profile": {
                    "dimensions": ["Accuracy", "Robustness", "Efficiency", "Scalability", "Interpretability", "Generalization"],
                    "series": [
                        {"name": "Proposed Framework", "values": [92, 90, 88, 91, 89, 93], "ls": "-"},
                        {"name": "Benchmark SOTA", "values": [76, 74, 72, 75, 70, 73], "ls": "--"},
                        {"name": "Classical Baseline", "values": [58, 60, 62, 56, 61, 57], "ls": ":"},
                    ],
                },
            }
            if param in _origin_defaults:
                plot_data_override = dict(_origin_defaults[param])

    if out_path.is_file():
        eng_map = {
            "origin": (EngineType.origin_plot, ArchetypeId.A06),
            "mech": (EngineType.vector_mech, ArchetypeId.A10),
            "chem2d": (EngineType.chemdraw_rdkit, ArchetypeId.A05),
            "chem3d": (EngineType.cylview_3d, ArchetypeId.A04),
            "art3d": (EngineType.sci3d_art, ArchetypeId.A01),
        }
        eng, arch = eng_map.get(kind, (EngineType.origin_plot, ArchetypeId.A06))
        return str(out_path), eng, arch, param, plot_data_override

    if kind == "origin":
        render_origin_plot(
            preset=param,
            output_png=out_path,
            palette_id=palette_id,
            box_width_in=max(4.4, box_w_in),
            box_height_in=max(2.9, box_h_in),
            dpi=220,
            plot_data=plot_data_override,
        )
        return str(out_path), EngineType.origin_plot, ArchetypeId.A06, param, plot_data_override

    if kind == "chem2d" and supports_mol:
        render_molecule(
            smiles=param,
            output_png=out_path,
            palette_id=palette_id,
            fixed_bond_length_px=28,
            chem_style="shaded_scaffold",
        )
        return str(out_path), EngineType.chemdraw_rdkit, ArchetypeId.A05, param, None

    if kind == "chem3d" and supports_mol:
        render_cylview3d(
            smiles=param,
            output_png=out_path,
            palette_id=palette_id,
            style_3d="ball_stick",
        )
        return str(out_path), EngineType.cylview_3d, ArchetypeId.A04, param, None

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
            return str(out_path), EngineType.sci3d_art, ArchetypeId.A01, param, None

    render_vector_mechanism(
        mech_mode=param if kind == "mech" else "roadmap_4stage",
        output_png=out_path,
        palette_id=palette_id,
        box_width_in=max(4.6, box_w_in),
        box_height_in=max(2.9, box_h_in),
        dpi=220,
    )
    return str(out_path), EngineType.vector_mech, ArchetypeId.A10, param, None


def _slot_cache_dir(cache_root: Path) -> Path:
    if cache_root.name in ("slot_cache_v690", "slot_cache_v680", "slot_cache_v670", "slot_cache_v662"):
        p = cache_root.parent / "slot_cache_v690"
    else:
        p = cache_root / "slot_cache_v690"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _render_demo_visual_to_cache(
    *,
    fig_kind: str,
    fig_param: str,
    fig_data: Optional[Dict[str, Any]],
    palette_id: str,
    box_w_in: float,
    box_h_in: float,
    cache_dir: Path,
    fonts: Optional[Dict[str, str]] = None,
) -> Tuple[str, EngineType, ArchetypeId]:
    """Render a deterministic demo/recovery visual into content-hash cache (no re-render on cache hit)."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    sig_payload = json.dumps(
        {
            "v": "v690",
            "pal": palette_id,
            "kind": fig_kind,
            "param": fig_param,
            "w": round(float(box_w_in), 2),
            "h": round(float(box_h_in), 2),
            "data": fig_data or {},
        },
        sort_keys=True,
        ensure_ascii=False,
    )
    digest = hashlib.md5(sig_payload.encode("utf-8")).hexdigest()[:16]
    out_path = cache_dir / f"{fig_kind}_{digest}.png"

    eng_map = {
        "origin": (EngineType.origin_plot, ArchetypeId.A06),
        "mech": (EngineType.vector_mech, ArchetypeId.A10),
        "chem2d": (EngineType.chemdraw_rdkit, ArchetypeId.A05),
        "chem3d": (EngineType.cylview_3d, ArchetypeId.A04),
    }
    eng, arch = eng_map.get(fig_kind, (EngineType.vector_mech, ArchetypeId.A10))

    if out_path.is_file() and out_path.stat().st_size > 1024:
        return str(out_path), eng, arch

    ea_font = (fonts or {}).get("ea", "Noto Sans SC")
    latin_font = (fonts or {}).get("latin", "Inter")
    if fig_kind == "origin":
        render_origin_plot(
            preset=fig_param,
            output_png=out_path,
            palette_id=palette_id,
            box_width_in=max(4.4, float(box_w_in)),
            box_height_in=max(2.9, float(box_h_in)),
            dpi=300,
            plot_data=fig_data,
            latin_font=latin_font,
            ea_font=ea_font,
        )
    elif fig_kind == "chem2d":
        render_molecule(
            smiles=fig_param,
            output_png=out_path,
            palette_id=palette_id,
            fixed_bond_length_px=34,
            chem_style="acs1996",
            heteroatom_theme_sync=True,
            supersample=3,
            dpi=600,
        )
    elif fig_kind == "chem3d":
        render_cylview3d(
            smiles=fig_param,
            output_png=out_path,
            palette_id=palette_id,
            rotation_deg=(18.0, -26.0, 10.0),
            target_width_px=1200,
            dpi=600,
            style_3d="ball_stick",
        )
    else:
        render_vector_mechanism(
            mech_mode=fig_param or "roadmap_4stage",
            output_png=out_path,
            palette_id=palette_id,
            mech_data=fig_data,
            box_width_in=max(4.6, float(box_w_in)),
            box_height_in=max(2.9, float(box_h_in)),
            dpi=220,
        )
    return str(out_path), eng, arch


def ensure_slide_visual_ready(
    sl: SlideSpec,
    deck: DeckSpec,
    cache_root: Path,
    *,
    allow_synthetic: bool = False,
    slot_idx: int = 0,
) -> bool:
    """Guarantee figure-bearing slides have a valid cached PNG before preview or PPTX build.

    Uses MD5 content-hash caching under `slot_cache_v670` so rapid slide switching hits disk in <1ms.
    """
    if sl.slide_type != SlideType.content:
        return False

    hv = sl.header_variant or (get_template_pack(deck.meta.template_pack_id).header_variant if deck.meta.template_pack_id else "nav_tabs")
    pal_id = (deck.meta.palette_id or "").strip() or "custom_2E475D_7D96A8"
    cache_dir = _slot_cache_dir(cache_root)
    fonts = deck.locked_standards.fonts if deck.locked_standards else None

    try:
        if sl.figure_spec and sl.figure_spec.assets:
            all_ready = all(a.png_path and Path(a.png_path).is_file() and Path(a.png_path).stat().st_size > 1024 for a in sl.figure_spec.assets)
            if all_ready:
                return True
            box_in = sl.figure_spec.box_in or get_v5_figure_box(sl.layout_id, hv)
            recovered = False
            for a in sl.figure_spec.assets:
                if a.png_path and Path(a.png_path).is_file() and Path(a.png_path).stat().st_size > 1024:
                    continue
                if a.engine == EngineType.origin_plot:
                    kind, param, pdata = "origin", (a.preset or "nature_grouped_bar"), (dict(a.plot_data) if a.plot_data else None)
                elif a.engine == EngineType.chemdraw_rdkit and a.smiles:
                    kind, param, pdata = "chem2d", a.smiles, None
                elif a.engine == EngineType.cylview_3d and a.smiles:
                    kind, param, pdata = "chem3d", a.smiles, None
                else:
                    kind, param, pdata = "mech", (a.mech_mode or "roadmap_4stage"), (dict(a.plot_data) if a.plot_data else None)
                png_s, _, _ = _render_demo_visual_to_cache(
                    fig_kind=kind,
                    fig_param=param,
                    fig_data=pdata,
                    palette_id=pal_id,
                    box_w_in=box_in.width,
                    box_h_in=box_in.height,
                    cache_dir=cache_dir,
                    fonts=fonts,
                )
                a.png_path = png_s
                recovered = True
            return recovered

        if not allow_synthetic or sl.layout_id in _NO_PNG_REQUIRED_LAYOUTS:
            return False

        fig_box = get_v5_figure_box(sl.layout_id, hv)
        disc_key = deck.meta.discipline.value if deck.meta.discipline else "general"
        sig = hashlib.md5(f"{pal_id}_{disc_key}_{slot_idx}_{sl.layout_id.value}_{fig_box.width:.2f}x{fig_box.height:.2f}".encode("utf-8")).hexdigest()[:14]
        out_p = cache_dir / f"syn_{sig}.png"
        ph_path, eng_used, arch_used, param_used, plot_data_used = _render_template_visual_asset(
            out_p,
            pal_id,
            slot_idx,
            sl.layout_id,
            fig_box.width,
            fig_box.height,
            disc_key,
        )
        sl.figure_spec = FigureSpec(
            figure_id=f"fig_rec_{sl.slide_no:02d}",
            archetype=arch_used,
            visual_story_scale="recovered_slot",
            box_in=fig_box,
            assets=[
                FigureAsset(
                    asset_id=f"fig_rec_{sl.slide_no:02d}_slot",
                    engine=eng_used,
                    png_path=str(ph_path),
                    preset=param_used if eng_used == EngineType.origin_plot else None,
                    plot_data=dict(plot_data_used) if plot_data_used else {},
                    mech_mode=param_used if eng_used == EngineType.vector_mech else None,
                    smiles=param_used if eng_used in (EngineType.chemdraw_rdkit, EngineType.cylview_3d) else None,
                    qa_result=AssetQAResult(vlm_aesthetic_score=9.5, passed=True),
                    label="",
                )
            ],
            caption=f"Fig. {sl.slide_no}  {sl.section_name or sl.title}",
            overall_qa_score=9.5,
            qa_passed=True,
        )
        return True
    except Exception:
        return False


def build_template_skeleton_deck(
    template_pack_id: TemplatePackId | str,
    *,
    palette_id: Optional[str] = None,
    discipline: str = "general",
    deck_id: Optional[str] = None,
    render_placeholders_dir: Optional[Path] = None,
    render_slide_nos: Optional[set[int]] = None,
) -> DeckSpec:
    """Construct a complete 20-page bespoke DeckSpec bound 1:1 to each template's original synthetic demo doc."""
    pack = get_template_pack(template_pack_id)
    doc = get_demo_document_for_pack(pack.id)
    pal_id = (palette_id or "").strip() or pack.recommended_palette_id
    disc_key = (discipline or "").strip().lower()
    if disc_key in ("", "auto", "general"):
        meta_disc = resolve_discipline(doc.discipline)
    else:
        meta_disc = resolve_discipline(disc_key)

    final_deck_id = deck_id or f"template_skeleton_{pack.id.value}"
    cache_root = render_placeholders_dir or (Path(__file__).resolve().parents[1] / "data" / "template_cache")
    cache_dir = _slot_cache_dir(cache_root)
    director = ArtDirectorAgent()
    slides: List[SlideSpec] = []

    toc_items = [f"{p.part_no} {p.zh}|{p.en}" for p in doc.parts]
    nav_tabs = [p.nav_tab for p in doc.parts]

    # Build content slide queue aligned to doc.slides & doc.parts
    s_no = 1
    cover_slot = pack.blueprint[0]
    cover_sl = SlideSpec(
        slide_no=s_no,
        slide_type=SlideType.cover,
        layout_id=LayoutId.cover,
        section_name=cover_slot.section_name,
        eyebrow=cover_slot.eyebrow,
        title=doc.deck_title,
        takeaway=doc.deck_subtitle,
        footer_left=doc.deck_title[:36],
        speaker_notes="封面模板页：支持一键替换主标题、署名与机构徽章。",
    )
    director.direct_slide(cover_sl, palette_id=pal_id, is_proposal=False, discipline=meta_disc)
    slides.append(cover_sl)
    s_no += 1

    toc_slot = pack.blueprint[1]
    slides.append(
        SlideSpec(
            slide_no=s_no,
            slide_type=SlideType.toc,
            layout_id=LayoutId.toc,
            section_name=toc_slot.section_name,
            eyebrow=toc_slot.eyebrow,
            title=toc_slot.title,
            takeaway=toc_slot.takeaway,
            toc_items=toc_items,
            speaker_notes="目录总览页：随整套模板切换呈现对应的版式骨架。",
        )
    )
    s_no += 1

    doc_content_idx = 0
    for part_idx, part in enumerate(doc.parts):
        slides.append(
            SlideSpec(
                slide_no=s_no,
                slide_type=SlideType.part_divider,
                layout_id=LayoutId.part_divider,
                section_name=part.zh,
                eyebrow=f"PART {part.part_no}",
                title=part.zh,
                takeaway=part.en,
                speaker_notes=f"章节过渡页 {part.part_no}：{part.zh}",
            )
        )
        s_no += 1

        for _ in range(part.content_count):
            d_sl: DemoContentSlideSpec = doc.slides[doc_content_idx]
            lid = d_sl.layout_id
            fig_box = get_v5_figure_box(lid, pack.header_variant)
            insights = []
            for i, item in enumerate(d_sl.insights):
                if len(item) >= 3:
                    hd, bd, hl = item[0], item[1], item[2]
                elif len(item) == 2:
                    a, b = item[0], item[1]
                    if len(a) > len(b) and len(b) <= 10:
                        hd, bd, hl = b, a, b
                    else:
                        hd, bd, hl = a, b, ""
                else:
                    hd, bd, hl = f"要点 {i + 1:02d}", (item[0] if item else ""), ""
                insights.append(InsightItem(index=f"{i + 1:02d}", heading=hd, body=bd, highlight=hl))
            kpis = [KpiItem(label=kp[0], value=kp[1], color_token=kp[2] if len(kp) > 2 else "s1") for kp in d_sl.kpis]

            table_data = None
            if d_sl.table_headers and d_sl.table_rows:
                table_data = TableData(
                    headers=list(d_sl.table_headers),
                    rows=[list(r) for r in d_sl.table_rows],
                    caption=d_sl.table_caption,
                    highlight_best=d_sl.highlight_best,
                )

            fig_spec_obj = None
            has_any_fig = bool((d_sl.fig_kind and d_sl.fig_param) or d_sl.extra_figs)
            if has_any_fig and (render_slide_nos is None or s_no in render_slide_nos):
                built_assets: List[FigureAsset] = []
                arch_main = ArchetypeId.A06
                if d_sl.fig_kind and d_sl.fig_param:
                    ph_path, eng_used, arch_used = _render_demo_visual_to_cache(
                        fig_kind=d_sl.fig_kind,
                        fig_param=d_sl.fig_param,
                        fig_data=d_sl.fig_data,
                        palette_id=pal_id,
                        box_w_in=fig_box.width,
                        box_h_in=fig_box.height,
                        cache_dir=cache_dir,
                        fonts=pack.fonts,
                    )
                    arch_main = arch_used
                    built_assets.append(
                        FigureAsset(
                            asset_id=f"fig_tpl_{s_no:02d}_slot",
                            engine=eng_used,
                            png_path=str(ph_path),
                            preset=d_sl.fig_param if eng_used == EngineType.origin_plot else None,
                            plot_data=dict(d_sl.fig_data) if d_sl.fig_data else {},
                            mech_mode=d_sl.fig_param if eng_used == EngineType.vector_mech else None,
                            smiles=d_sl.fig_param if eng_used in (EngineType.chemdraw_rdkit, EngineType.cylview_3d) else None,
                            qa_result=AssetQAResult(vlm_aesthetic_score=9.6, passed=True),
                            label="",
                        )
                    )
                for ex_i, (ef_kind, ef_param, ef_data, ef_lbl) in enumerate(d_sl.extra_figs or (), start=1):
                    ep_path, e_eng, e_arch = _render_demo_visual_to_cache(
                        fig_kind=ef_kind,
                        fig_param=ef_param,
                        fig_data=ef_data,
                        palette_id=pal_id,
                        box_w_in=3.4,
                        box_h_in=2.4,
                        cache_dir=cache_dir,
                        fonts=pack.fonts,
                    )
                    if not built_assets:
                        arch_main = e_arch
                    built_assets.append(
                        FigureAsset(
                            asset_id=f"fig_tpl_{s_no:02d}_ex{ex_i}",
                            engine=e_eng,
                            png_path=str(ep_path),
                            preset=ef_param if e_eng == EngineType.origin_plot else None,
                            plot_data=dict(ef_data) if ef_data else {},
                            mech_mode=ef_param if e_eng == EngineType.vector_mech else None,
                            smiles=ef_param if e_eng in (EngineType.chemdraw_rdkit, EngineType.cylview_3d) else None,
                            qa_result=AssetQAResult(vlm_aesthetic_score=9.6, passed=True),
                            label=str(ef_lbl or ""),
                        )
                    )
                fig_spec_obj = FigureSpec(
                    figure_id=f"fig_tpl_{s_no:02d}",
                    archetype=arch_main,
                    visual_story_scale="template_demo_slot",
                    box_in=fig_box,
                    assets=built_assets,
                    caption=d_sl.fig_caption or f"Fig. {s_no}  {d_sl.section_name}",
                    overall_qa_score=9.6,
                    qa_passed=True,
                )

            sl = SlideSpec(
                slide_no=s_no,
                slide_type=SlideType.content,
                layout_id=lid,
                header_variant=pack.header_variant,
                section_name=d_sl.section_name,
                eyebrow=d_sl.eyebrow,
                title=d_sl.title,
                takeaway=d_sl.takeaway,
                takeaway_badge=d_sl.badge,
                takeaway_highlight=d_sl.highlight or (d_sl.insights[0][2] if (d_sl.insights and len(d_sl.insights[0]) >= 3) else ""),
                kpis=kpis,
                insights=insights,
                table_data=table_data,
                nav_sections=list(nav_tabs),
                active_nav_idx=part_idx,
                footer_left=doc.deck_title[:36],
                speaker_notes=f"{pack.domain_tag} · {lid.value}，支持替换为个人实测数据或论文原图。",
                figure_spec=fig_spec_obj,
                mermaid_code=d_sl.mermaid_code,
                icon_tokens=list(d_sl.icon_tokens),
                diagram_data=dict(d_sl.diagram_data) if d_sl.diagram_data else {},
            )
            director._populate_v5_defaults(sl, is_proposal=False)
            sl.nav_sections = list(nav_tabs)
            sl.active_nav_idx = part_idx
            slides.append(sl)
            s_no += 1
            doc_content_idx += 1

    slides.append(
        SlideSpec(
            slide_no=s_no,
            slide_type=SlideType.closing,
            layout_id=LayoutId.closing,
            section_name="致谢与展望",
            eyebrow="CLOSING",
            title=doc.closing_title,
            takeaway=doc.closing_subtitle,
            speaker_notes="尾页：延续整套模板色彩秩序与机构视觉系统。",
        )
    )
    assert len(slides) == 20, f"Expected 20 slides for {pack.id.value}, got {len(slides)}"

    return DeckSpec(
        meta=DeckMeta(
            deck_id=final_deck_id,
            deck_title=doc.deck_title,
            deck_subtitle=doc.deck_subtitle,
            author=doc.author,
            affiliation=doc.affiliation,
            advisor=doc.advisor,
            date_str=doc.date_str,
            scenario=doc.scenario,
            target_slide_count=len(slides),
            palette_id=pal_id,
            discipline=meta_disc,
            is_proposal=False,
            design_style=pack.design_style,
            cover_template=pack.cover_template,
            template_pack_id=pack.id,
            monogram=doc.monogram,
            major_label=doc.major_label,
            content_source="template_demo",
            is_synthetic_demo=doc.is_synthetic_demo,
            demo_doc_id=doc.doc_id,
            visual_theme=pack.visual_theme,
        ),
        slides=slides,
        locked_standards=LockedStandards(fonts=dict(pack.fonts)),
    )


def apply_template_pack_to_deck(
    deck: DeckSpec,
    template_pack_id: TemplatePackId | str,
    *,
    design_style_override: Optional[DesignStyle] = None,
    cover_template_override: Optional[CoverTemplateId] = None,
    template_variant: Optional[str] = None,
) -> DeckSpec:
    """Atomically apply a full-deck template pack onto an existing DeckSpec without losing user data."""
    pack = get_template_pack(template_pack_id)
    director = ArtDirectorAgent()

    deck.meta.template_pack_id = pack.id
    deck.meta.cover_template = cover_template_override or pack.cover_template
    deck.meta.design_style = design_style_override or pack.design_style
    deck.meta.visual_theme = pack.visual_theme
    if deck.locked_standards is None:
        deck.locked_standards = LockedStandards(fonts=dict(pack.fonts))
    else:
        deck.locked_standards.fonts = dict(pack.fonts)
    variant_clean = (template_variant or "").strip()

    content_idx = 0
    pure_text_idx = 0
    for sl in deck.slides:
        if sl.slide_type != SlideType.content:
            continue
        sl.header_variant = pack.header_variant
        has_fig_intent = bool(sl.figure_spec and sl.figure_spec.assets)
        has_table = sl.table_data is not None and len(sl.table_data.rows) >= 1

        if pack.id == TemplatePackId.journal_spine_editorial:
            if has_table and len(sl.table_data.rows) >= 1:
                target_layout = LayoutId.fg_spine_three_line_table
            elif has_fig_intent:
                _fig_rot = (
                    LayoutId.fg_spine_multi_panel_data,
                    LayoutId.fg_dual_result_compare,
                    LayoutId.fg_mechanism_4step_strip,
                )
                target_layout = _fig_rot[content_idx % len(_fig_rot)]
            else:
                _pv_09 = [
                    lid
                    for lid in JOURNAL_SPINE_LAYOUT_ROTATION
                    if lid in FLAGSHIP_PURE_VECTOR_LAYOUTS and lid != LayoutId.fg_spine_three_line_table
                ]
                target_layout = _pv_09[pure_text_idx % len(_pv_09)]
                pure_text_idx += 1
        elif pack.id == TemplatePackId.consulting_mental_models:
            if has_table and len(sl.table_data.rows) >= 1:
                target_layout = LayoutId.fg_lever_table_savings
            elif has_fig_intent:
                _fig_rot = (LayoutId.fg_kpi_ring_4col, LayoutId.fg_lever_table_savings)
                target_layout = _fig_rot[content_idx % len(_fig_rot)]
            else:
                _pv_10 = [lid for lid in CONSULTING_MODEL_LAYOUT_ROTATION if lid in FLAGSHIP_PURE_VECTOR_LAYOUTS]
                target_layout = _pv_10[pure_text_idx % len(_pv_10)]
                pure_text_idx += 1
        elif sl.layout_id == LayoutId.three_line_table:
            target_layout = LayoutId.three_line_table
        elif has_table and len(sl.table_data.rows) >= 2 and sl.layout_id != LayoutId.pdf_gantt_5yr_matrix:
            target_layout = LayoutId.three_line_table
        elif variant_clean == "three_line_focus":
            if has_table or (sl.kpis and content_idx % 2 == 0):
                target_layout = LayoutId.three_line_table
            else:
                target_layout = LayoutId.split_50_50 if content_idx % 2 == 1 else LayoutId.frameless_63_37
        elif not has_fig_intent and not deck.meta.is_synthetic_demo and not has_table:
            # Pure-text user slide: route to self-contained pure-vector layouts (zero blank figure boxes!)
            target_layout = _PURE_VECTOR_USER_ROTATION[pure_text_idx % len(_PURE_VECTOR_USER_ROTATION)]
            pure_text_idx += 1
        else:
            target_layout = pack.content_layouts[content_idx % len(pack.content_layouts)]
        sl.layout_id = target_layout
        if not deck.meta.is_synthetic_demo:
            sl.diagram_data = {}
        if sl.figure_spec is not None:
            sl.figure_spec.box_in = get_v5_figure_box(target_layout, pack.header_variant)
        director._populate_v5_defaults(sl, is_proposal=deck.meta.is_proposal)
        content_idx += 1

    return deck


# ---------------------------------------------------------------------------
# 5 Incremental Pure-White Frameless Template Variants (06–10)
# Appended after the 5 restored classic 20-page packs — each loads its OWN
# distinct non-academic / data blueprint (never falls back to generic report).
# ---------------------------------------------------------------------------

INCREMENTAL_TEMPLATE_VARIANTS: Dict[str, Dict[str, Any]] = {
    "nature_mono": {
        "name": "极简黑白期刊",
        "pack_id": TemplatePackId.editorial_precision,
        "cover_template": CoverTemplateId.hero_band_bottom_bar,
        "palette_id": "custom_0F0F0F_E64B35",
        "discipline": "cs_engineering",
        "scenario": ScenarioType.group_meeting,
        "deck_title": "年度工作总结与关键指标简报",
        "author": "示例汇报组",
        "affiliation": "示例机构 · 综合业务部",
        "markdown": """# 年度工作总结与关键指标简报

## 1. 年度核心目标完成概览
- 全年 4 项核心里程碑按期交付，重点项目准时率提升至 96%。
- 内部协作文档返工率下降 38%，关键流程平均审批周期缩短 45%。

## 2. 重点工作推进脉络
- 上半年完成基础数据口径统一与核心流程梳理。
- 下半年完成自动化报表上线与跨部门协同评审机制落地。

## 3. 季度关键指标对照（定量图表）
| 季度 | 任务交付率 | 平均周期(天) | 返工率 | 满意度 |
| --- | --- | --- | --- | --- |
| Q1 | 84% | 6.8 | 18.2% | 81% |
| Q2 | 89% | 5.4 | 14.5% | 85% |
| Q3 | 93% | 4.3 | 12.1% | 89% |
| Q4 | 96% | 3.7 | 11.2% | 92% |

## 4. 资源投入与产出效率
- 核心团队人均交付项同比增长 28%，外部采购费用压降 19%。
- 标准化模板复用覆盖 74% 日常汇报与评审场景。

## 5. 跨部门协同难点梳理
- 需求变更冻结窗口偏晚，导致上线前两周联调压力集中。
- 数据权限审批跨 3 个系统，新成员接入耗时偏长。

## 6. 已落地改进举措
- 建立双周需求冻结与影响评估清单，紧急插单比例降至 8%。
- 合并权限申请入口，新成员环境开通时间由 3 天缩短至 4 小时。

## 7. 标杆项目成果展示
- 项目 A：上线 90 天节省人工工时 1,240 小时，错误率下降 71%。
- 项目 B：完成全量历史档案结构化归档，检索耗时降至 1.2 秒。

## 8. 风险清单与应对策略
- 人员技能单点风险：推行核心模块双人互备与月度内部分享。
- 旺季容量波动：提前 30 天执行压测并预留弹性配额。

## 9. 2026 H2 重点推进计划
- 阶段一：扩展自动化校验至全部对外交付文档。
- 阶段二：建立季度复盘知识库与可复用指标看板。
""",
    },
    "npg_data": {
        "name": "定量数据双栏",
        "pack_id": TemplatePackId.modular_defense,
        "cover_template": CoverTemplateId.floating_rounded_hero_card,
        "palette_id": "custom_3C5488_E64B35",
        "discipline": "social_econ",
        "scenario": ScenarioType.group_meeting,
        "deck_title": "多维业务与实验数据定量分析报告",
        "author": "数据分析组",
        "affiliation": "定量分析中心",
        "markdown": """# 多维业务与实验数据定量分析报告

## 1. 分析背景与数据口径
- 汇总 2026 年度 4 个季度、共 48,600 条有效观测记录。
- 剔除缺失关键主键样本 1.4%，统一采用 95% 置信区间汇报均值差异。

## 2. 总体分布与核心结论
- 方案 C 在转化效率与成本控制上均显著优于对照组（p < 0.001）。
- 高频用户贡献 62% 总增量，尾部低活跃群组留存待改善。

## 3. 多方案核心指标对比（定量图表）
| 方案分组 | 样本量 | 核心转化率 | 单次成本 | 净增益 |
| --- | --- | --- | --- | --- |
| 对照组 | 12,100 | 4.8% | 18.4元 | 基准 |
| 方案 A | 12,200 | 5.9% | 15.2元 | +22.9% |
| 方案 B | 12,150 | 6.7% | 13.6元 | +39.6% |
| 方案 C | 12,150 | 7.8% | 11.4元 | +62.5% |

## 4. 分层亚组稳健性检验（定量图表）
| 细分群体 | 对照均值 | 方案 C 均值 | 相对提升 | 显著性 |
| --- | --- | --- | --- | --- |
| 新注册用户 | 3.2% | 5.4% | +68.8% | p<0.001 |
| 活跃回访 | 6.4% | 9.8% | +53.1% | p<0.001 |
| 团队账号 | 8.1% | 11.6% | +43.2% | p=0.004 |

## 5. 时间序列趋势与季节效应
- 工作日峰值集中在 10:00–11:30 与 14:30–17:00，周末回落约 28%。
- 3 月、6 月与 11 月呈现明显周期性冲高特征。

## 6. 相关性与关键驱动因子
- 首次操作完成时长与 30 日留存呈显著负相关（r = -0.64）。
- 导出成功率每提升 1 个百分点，次周复访率提升 0.42 个百分点。

## 7. 异常点排查与数据清洗
- 识别 3 处活动当日瞬时流量尖峰，已做 winsorize 缩尾核验。
- 排除爬虫与重复刷新样本后，主结论方向与幅度保持一致。

## 8. 敏感性与反事实校验
- 更换匹配带宽与协变量集合后，核心效应估计值波动小于 2.1%。

## 9. 结论汇总与决策建议
- 建议全面切换至方案 C，并同步针对新用户优化前 3 分钟引导路径。
""",
    },
    "project_brief": {
        "name": "项目复盘简报",
        "pack_id": TemplatePackId.journal_2026_tabs,
        "cover_template": CoverTemplateId.left_aligned_rounded_panel,
        "palette_id": "custom_00A087_3C5488",
        "discipline": "cs_engineering",
        "scenario": ScenarioType.group_meeting,
        "deck_title": "Q4 重点项目交付与阶段复盘简报",
        "author": "项目管理组",
        "affiliation": "产品与交付中心",
        "markdown": """# Q4 重点项目交付与阶段复盘简报

## 1. 项目复盘摘要与核心 KPI
- 自动解决率由 48% 提升至 90%（+42%），首次响应延迟降至 240ms。
- 实际总投入 29.5 万元，较原预算 48 万元节省 38.5%。

## 2. 立项目标与实际达成对比（定量图表）
| 考核指标 | 立项基线 | 设定目标 | 实际达成 | 状态 |
| --- | --- | --- | --- | --- |
| 自动解决率 | 48% | 80% | 90% | 超额达成 |
| 平均延迟 | 800ms | 350ms | 240ms | 超额达成 |
| 单次成本 | 0.21元 | 0.12元 | 0.08元 | 超额达成 |
| 客户满意度 | 72% | 86% | 90% | 达标 |

## 3. 三阶段里程碑进度回顾
- 10 月：完成需求冻结、分层路由原型与离线基准集构建。
- 11 月：完成增量索引上线与 3 轮灰度放量，延迟下降 54%。
- 12 月：通过 3 倍峰值压测，完成全渠道切换与回滚演练。

## 4. 关键版本迭代对比（定量图表）
| 版本 | 上线日期 | 解决率 | 延迟 | 异常率 |
| --- | --- | --- | --- | --- |
| v1.0 规则版 | 10-08 | 48% | 800ms | 4.2% |
| v1.5 检索版 | 11-02 | 69% | 460ms | 2.1% |
| v2.0 路由版 | 12-05 | 90% | 240ms | 0.4% |

## 5. 做得好的 3 项关键经验
- 先建 500 条真实工单回归集再迭代，避免「改好一处、坏掉三处」。
- 全程保留 30 秒一键切流开关，灰度期间零客诉升级。
- 研发与一线客服每周联合抽检 50 条会话，快速收敛长尾问题。

## 6. 暴露的问题与根因剖析
- 第 6 周知识库字段变更未通知下游，导致 2 小时内命中率短暂下滑。
- 初期缺少低置信度兜底提示，少量复杂退款场景转人工偏慢。

## 7. 团队协作与工时复盘
- 总计投入 6 人·月，后端与解析占 45%、前端交互 30%、评测运维 25%。

## 8. 固化后的防错机制
- 接口 Schema 变更强制触发 CI 契约测试与下游负责人审批。
- 建立异常波动自动告警与低置信度会话每日汇总报表。

## 9. 下季度行动清单与负责人
- M1：补齐逆向物流实时接口与移动端富文本卡片展示。
- M2：上线语音流式转写试点，控制首字延迟在 350ms 内。
""",
    },
    "tech_paper": {
        "name": "技术白皮书",
        "pack_id": TemplatePackId.sidebar_arch_curve,
        "cover_template": CoverTemplateId.chevron_v_cut_banner,
        "palette_id": "custom_1E293B_4DBBD5",
        "discipline": "cs_engineering",
        "scenario": ScenarioType.midterm,
        "deck_title": "分布式文档解析与渲染引擎技术白皮书",
        "author": "平台架构组",
        "affiliation": "基础研发部",
        "markdown": """# 分布式文档解析与渲染引擎技术白皮书

## 1. 设计背景与核心挑战
- 面向高并发文档转演示文稿场景，解决同步渲染阻塞与内存抖动问题。
- 保障用户私有文档与品牌素材零服务端落盘。

## 2. 系统总体分层架构
- 网关层：统一鉴权、令牌桶限流与流式大文件校验。
- 解析层：确定性 AST 解析器，抽取标题树、段落、公式与表格。
- 编译层：无锁渲染进程池 + 原生 XML 打包器，输出标准 .pptx。

## 3. 核心协议与数据契约
- 采用强类型 JSON Schema 约束页面、图层、图框坐标与字体绑定。
- L1（配图）/ L2（版式线框）/ L3（文字与表格）三层解耦渲染。

## 4. 并发调度与缓存策略
- 模板缓存引入版本前缀隔离，发版即自动失效避免脏图残留。
- 图表渲染按内容哈希做 LRU 复用，高频切换配色耗时降低 68%。

## 5. 压测基准性能对比（定量图表）
| 架构方案 | 单页 P95 | 15页导出 P95 | 峰值 QPS | 内存峰值 |
| --- | --- | --- | --- | --- |
| 单进程同步 | 1,420ms | 18.4s | 6.2 | 1.8GB |
| 线程池版 | 890ms | 11.2s | 11.5 | 1.6GB |
| 进程池流水线 | 310ms | 3.8s | 38.4 | 1.3GB |

## 6. 安全边界与隐私合规
- 校徽 PNG 仅存浏览器本地 IndexedDB，导出时随内存流单次传入。
- 请求结束 `finally` 块立即释放临时缓冲区，磁盘零留存。

## 7. 可观测性与熔断降级
- 采集分阶段耗时（解析 / 图表 / 合成 / 质检）与错误率指标。
- 进程池异常率超过 1% 自动降级至安全串行通道。

## 8. 版本演进与部署规划
- 支持 Docker 单镜像一键部署与 GitHub Actions 自动化发布。
- 2026 H2 计划引入增量页面 Diff 渲染与 WebAssembly 客户端预览。
""",
    },
    "three_line_focus": {
        "name": "极简三线表专题",
        "pack_id": TemplatePackId.executive_minimal,
        "cover_template": CoverTemplateId.top_bottom_bands_framed,
        "palette_id": "custom_374151_E64B35",
        "discipline": "social_econ",
        "scenario": ScenarioType.group_meeting,
        "deck_title": "极简三线表与实证对照数据汇编",
        "author": "实证分析组",
        "affiliation": "研究与评测部",
        "markdown": """# 极简三线表与实证对照数据汇编

## 1. 三线表排版规范说明
- 全表取消竖线与花哨底色，仅保留顶线、栏目线与底线三道水平规则线。
- 数值统一等宽右对齐，最优结果采用加粗或单点缀色高亮。

## 2. 样本描述性统计表
| 变量名称 | 样本量 | 均值 | 标准差 | 中位数 |
| --- | --- | --- | --- | --- |
| 响应时长(ms) | 4,820 | 242.6 | 38.4 | 236.0 |
| 自动解决率(%) | 4,820 | 89.4 | 4.2 | 90.1 |
| 单次成本(元) | 4,820 | 0.084 | 0.015 | 0.080 |
| 满意度评分 | 4,820 | 4.58 | 0.34 | 4.60 |

## 3. 主模型基准对比表
| 模型方法 | 准确率 | F1 分数 | 延迟(ms) | 显存(GB) |
| --- | --- | --- | --- | --- |
| 规则基线 | 71.2% | 0.684 | 18 | 0.4 |
| 轻量分类 | 82.6% | 0.809 | 64 | 1.1 |
| 检索增强 v1 | 88.4% | 0.871 | 460 | 2.8 |
| 分层路由 v2 | 94.6% | 0.938 | 240 | 1.6 |

## 4. 模块消融对照表
| 消融配置 | 准确率 | 相对变化 | 延迟(ms) | 成本降幅 |
| --- | --- | --- | --- | --- |
| 完整方案 | 94.6% | 基准 | 240 | -62% |
| 去语义缓存 | 94.4% | -0.2pp | 395 | -38% |
| 去分层路由 | 91.8% | -2.8pp | 440 | -21% |
| 去增量索引 | 89.1% | -5.5pp | 235 | -60% |

## 5. 渠道 ROI 与转化表
| 渠道 | 预算(万) | 新增客户 | 转化率 | ROI |
| --- | --- | --- | --- | --- |
| 内容搜索 | 180 | 1,420 | 7.8% | 4.6x |
| 社群转介 | 65 | 860 | 9.4% | 5.8x |
| 行业联名 | 90 | 510 | 6.2% | 3.5x |
| 信息流 | 240 | 980 | 4.1% | 2.4x |

## 6. 季度留存队列追踪表
| 注册队列 | 7日留存 | 30日留存 | 90日留存 | 续费率 |
| --- | --- | --- | --- | --- |
| Q1 | 68.4% | 61.2% | 48.6% | 71.2% |
| Q2 | 72.1% | 66.8% | 53.4% | 75.8% |
| Q3 | 75.6% | 70.9% | 57.9% | 79.4% |
| Q4 | 79.2% | 74.5% | 61.8% | 82.1% |

## 7. 关键发现与后续补充
- 所有表格均为 PowerPoint 原生可编辑表格对象，双击单元格即可修改数字。
- 支持直接粘贴 Markdown / Excel / CSV 数据自动转为出版级三线表。
""",
    },
}


def build_incremental_template_deck(
    variant_id: str,
    *,
    palette_id: Optional[str] = None,
    deck_id: Optional[str] = None,
    figures_dir: Optional[Path] = None,
) -> DeckSpec:
    """Build a tailored multi-page pure-white DeckSpec for incremental template variants 06–10."""
    from .agents.planner_agent import PlannerAgent
    from .config import Settings
    from .figure_factory.factory import ScientificFigureFactory

    cfg = INCREMENTAL_TEMPLATE_VARIANTS.get(variant_id) or INCREMENTAL_TEMPLATE_VARIANTS["project_brief"]
    eff_pal = (palette_id or "").strip() or str(cfg["palette_id"])
    planner = PlannerAgent(provider=None)
    deck = planner.plan_deck(
        source_text=str(cfg["markdown"]),
        deck_title=str(cfg["deck_title"]),
        author=str(cfg["author"]),
        affiliation=str(cfg["affiliation"]),
        date_str="2026.12",
        scenario=cfg["scenario"],
        target_slide_count=0,
        palette_id=eff_pal,
        discipline=str(cfg["discipline"]),
        is_proposal=False,
        design_style=DesignStyle.zero_fill_frameless,
        cover_template=cfg["cover_template"],
        template_pack_id=cfg["pack_id"],
        include_dividers=False,
        deck_id=deck_id or f"tpl_var_{variant_id}",
    )
    deck.meta.design_style = DesignStyle.zero_fill_frameless
    deck.meta.content_source = "template_demo"
    deck.meta.is_synthetic_demo = True
    deck.meta.demo_doc_id = f"var_{variant_id}"
    deck.meta.visual_theme = "classic_white"
    cache_root = (
        figures_dir.parent
        if figures_dir is not None
        else (Path(__file__).resolve().parents[1] / "data" / "template_cache")
    )
    factory = ScientificFigureFactory(settings=Settings()) if figures_dir is not None else None
    for idx, sl in enumerate(deck.slides):
        if sl.slide_type != SlideType.content:
            continue
        if factory is not None and sl.figure_spec is not None:
            factory.render_figure_spec(
                sl.figure_spec,
                output_dir=figures_dir / f"slide_{sl.slide_no:02d}",
                palette_id=eff_pal,
                is_proposal=False,
            )
        ensure_slide_visual_ready(sl, deck, cache_root, allow_synthetic=True, slot_idx=idx)
    return deck
