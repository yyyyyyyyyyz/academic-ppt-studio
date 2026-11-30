"""Full-Deck Academic PPT Template Packs (v7.0).

Provides 3 cohesive ~20-page academic presentation suites:
1. editorial_precision — 套系 01 · 顶刊典雅栏式
2. modular_defense   — 套系 02 · 精工卡片信息流
3. executive_minimal — 套系 03 · 现代极简双带风

Each template pack unifies cover, TOC, section dividers, header navigation chrome,
complex Xiaohongshu-inspired content layout skeletons, 5-color primary+accent hierarchy,
and closing slide styling into one atomic preset.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont

from .agents.art_director_agent import ArtDirectorAgent
from .disciplines import get_discipline, resolve_discipline
from .figure_factory.palettes import get_palette
from .builder.v5_layouts import get_v5_figure_box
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
    FigureBoxIn,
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
    theme_tags: List[str] = field(default_factory=list)
    content_layouts: List[LayoutId] = field(default_factory=list)
    blueprint: List[SkeletonSlotSpec] = field(default_factory=list)


def _content_blueprint(layouts: List[LayoutId], focus_labels: List[Tuple[str, str, str]]) -> List[SkeletonSlotSpec]:
    """Assemble an exact 20-page academic defense blueprint:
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
            title="学术课题研究进展与答辩汇报框架",
            takeaway="Research Progress & Structured Defense Presentation",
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
                    title=f"{label_title}（排版骨架 {c_idx + 1:02d}）",
                    takeaway=label_take,
                    layout_id=lid,
                    badge="结构占位",
                    highlight="核心锚点",
                    insights=(
                        ("维度 01", "占位要点 A · 凝练核心科学依据", "锚点 A"),
                        ("维度 02", "占位要点 B · 对比对照组与边界", "锚点 B"),
                        ("维度 03", "占位要点 C · 归因机理与指标差异", "锚点 C"),
                        ("维度 04", "占位要点 D · 总结价值与验证路径", "锚点 D"),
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


_FOCUS_LABELS_EDITORIAL: List[Tuple[str, str, str]] = [
    ("领域演进与Bento全景", "BENTO PANORAMA", "顶刊多维拼贴网格，一页呈现痛点、定量、目标与对比"),
    ("文献脉络双栏卡片", "LITERATURE REVIEW", "左卡提炼文献突破节点，右卡承接高清机理图谱"),
    ("立题依据三框总览", "RESEARCH RATIONALE", "顶部横幅提炼问题域，三栏卡片逐层剖析技术瓶颈"),
    ("四级漏斗精准筛选", "FUNNEL SCREENING", "由粗筛到先导验证的逐级收敛比例与核心判据"),
    ("中心辐射总体框架", "RADIAL ARCHITECTURE", "中心核心假说联动四周四大创新维度与实施路径"),
    ("三栏机理可视化流", "MECHANISM 3-COL", "图谱居中联动左侧结构设计与右侧关键构效指标"),
    ("四阶梯递进演化", "STEP LADDER", "四级阶梯递增呈现性能跃迁与关键科学突破节点"),
    ("多维数据仪表台", "DATA DASHBOARD", "左侧原生可编辑三线表联动右侧高清量化对比图"),
    ("双维四象限矩阵", "2X2 MATRIX", "四象限精准定位技术优势、潜在风险与差异化壁垒"),
    ("左右对撞中心VS构图", "VS CENTER WING", "传统局限与创新方案左右对撞，直观凸显核心突破"),
    ("三泳道并行路线图", "SWIMLANE ROADMAP", "横跨三个阶段的三条并行泳道与关键里程碑节点"),
    ("左图右链三步验证", "3-STEP CHAIN", "主视觉验证图谱配三步递进卡片完成闭环论证"),
    ("三柱成果亮点展示", "TRI-COLUMN", "三列高对比柱卡并行总结核心成果与工程价值"),
]

_FOCUS_LABELS_MODULAR: List[Tuple[str, str, str]] = [
    ("多维漏斗筛选路径", "FUNNEL TRIAGE", "层级收窄漏斗直观展现候选体系富集与淘汰依据"),
    ("左图右卡痛点拆解", "PAIN POINTS", "左图锚定科学矛盾，右侧三组箭头卡逐项破题"),
    ("高密度Bento信息板", "BENTO MOSAIC", "2×3 非对称模块承载定量指标、结论摘要与对比"),
    ("四阶跃迁演化阶梯", "STEP EVOLUTION", "由基础验证向体系化应用逐级攀升的量化路线"),
    ("优劣势双栏对撞卡", "DUAL COMPARE", "双栏镜像卡片对照传统路线与新策略核心差异"),
    ("四段箭头推进时序", "CHEVRON FLOW", "横向箭头流梳理阶段目标，下方同步嵌合视觉图谱"),
    ("跨轨道协同甘特泳道", "SWIMLANE TRACKS", "多轨道实验排期与中期考核交付节点并行对齐"),
    ("分层实施路线矩阵", "LAYERED ROADMAP", "自顶向下的关键科学目标拆解与实验子课题矩阵"),
    ("战略决策四象限图", "QUADRANT MATRIX", "基于难度与创新度的四象限矩阵评估方案优先级"),
    ("定量实证对照看板", "DATA BOARD", "高精度实测三线表联动原位曲线或柱状定量对比"),
    ("结构与机制三柱流", "MECHANISM FLOW", "构象可视化结合上下游反应路径实现跨尺度阐明"),
    ("多中心拓扑体系图", "HUB & SPOKE", "中心靶点辐射外围模块化策略构建完整技术体系"),
    ("三大亮点核心总结", "THREE HIGHLIGHTS", "三栏等高卡片高对比度凝练论文创新贡献与指标"),
]

_FOCUS_LABELS_MINIMAL: List[Tuple[str, str, str]] = [
    ("三轨并行研究蓝图", "SWIMLANE PLAN", "极简三泳道展现理论设计、实验验证与表征推进"),
    ("核心瓶颈四象限剖析", "QUADRANT ANALYSIS", "双轴四象限定位关键矛盾、可控变量与解决策略"),
    ("范式对照VS双翼布局", "PARADIGM VS", "极简双翼对照突出传统策略局限与新范式收益"),
    ("高阶Bento成果总览", "BENTO SUMMARY", "低干扰网格整合关键数字、结构卡片与结论锚点"),
    ("技术成熟度阶梯图", "TRL LADDER", "四级递增阶梯明确各里程碑验收标准与定量阈值"),
    ("双卡对照与量化验证", "DUAL VALIDATION", "双栏卡片配合定量指示条形成紧凑对比闭环"),
    ("渐进式靶点/样品筛选", "SCREENING FUNNEL", "四阶收窄漏斗清晰界定每一轮筛选的判定门槛"),
    ("核心价值三栏矩阵", "VALUE PILLARS", "三柱结构聚焦机制深度、通用性拓展与应用潜力"),
    ("领域文献综述对比", "LIT SYNTHESIS", "综述卡配机理图谱高效展示前人工作与课题空白"),
    ("周期性阶段演进流", "PHASE TIMELINE", "四阶段推进箭头清晰标示任务分工与预期产出"),
    ("关键表征与数据总表", "METRICS TABLE", "简洁三线表与双解析卡集中汇报高置信度统计结果"),
    ("多层级工作任务矩阵", "WORK MATRIX", "上中下三层矩阵统筹方法学建立与跨尺度验证"),
    ("图表驱动三步推演", "EVIDENCE CHAIN", "左侧核心实证图像驱动右侧三步逻辑递进结论"),
]


TEMPLATE_PACKS: Dict[TemplatePackId, TemplatePackProfile] = {
    TemplatePackId.editorial_precision: TemplatePackProfile(
        id=TemplatePackId.editorial_precision,
        name="套系 01 · 顶刊典雅栏式",
        short_title="顶刊典雅栏式",
        subtitle="顶部导航栏 + Bento/漏斗/阶梯精编骨架 · 适合答辩与综述",
        description="复刻顶刊审稿与博硕答辩标准：通栏高亮封面、顶部章节导航标签页、13 种高频学术信息图骨架与学术规范致谢尾页全套统一。",
        cover_template=CoverTemplateId.hero_band_bottom_bar,
        header_variant="nav_tabs",
        design_style=DesignStyle.defense_modular,
        recommended_palette_id="sci_angew_blue_orange",
        theme_tags=["顶部导航栏", "20页全套", "答辩/综述首选"],
        content_layouts=[
            LayoutId.bento_mosaic_grid,
            LayoutId.lit_overview_dual_card,
            LayoutId.bg_top_summary_3box,
            LayoutId.funnel_screening_flow,
            LayoutId.hub_spoke_radial,
            LayoutId.mechanism_3col_flow,
            LayoutId.step_ladder_evolution,
            LayoutId.data_dashboard_table,
            LayoutId.quadrant_2x2_matrix,
            LayoutId.vs_center_wing,
            LayoutId.swimlane_roadmap_grid,
            LayoutId.fig_left_3step_chain,
            LayoutId.tri_column_showcase,
        ],
        blueprint=_content_blueprint(
            [
                LayoutId.bento_mosaic_grid,
                LayoutId.lit_overview_dual_card,
                LayoutId.bg_top_summary_3box,
                LayoutId.funnel_screening_flow,
                LayoutId.hub_spoke_radial,
                LayoutId.mechanism_3col_flow,
                LayoutId.step_ladder_evolution,
                LayoutId.data_dashboard_table,
                LayoutId.quadrant_2x2_matrix,
                LayoutId.vs_center_wing,
                LayoutId.swimlane_roadmap_grid,
                LayoutId.fig_left_3step_chain,
                LayoutId.tri_column_showcase,
            ],
            _FOCUS_LABELS_EDITORIAL,
        ),
    ),
    TemplatePackId.modular_defense: TemplatePackProfile(
        id=TemplatePackId.modular_defense,
        name="套系 02 · 精工卡片信息流",
        short_title="精工卡片信息流",
        subtitle="悬浮圆角封面 + 实心主题页眉 + 高密度信息图 · 适合开题/中期",
        description="吸收小红书高频获奖学术模板骨架：主色实心页眉强化区块边界，突出漏斗筛选、箭头痛点、泳道规划与高密度 Bento 卡片。",
        cover_template=CoverTemplateId.floating_rounded_hero_card,
        header_variant="solid_bar",
        design_style=DesignStyle.defense_modular,
        recommended_palette_id="sci_nanoconfined_xps",
        theme_tags=["小红书爆款骨架", "实心色带页眉", "开题/中期首选"],
        content_layouts=[
            LayoutId.funnel_screening_flow,
            LayoutId.pain_points_left_arrows,
            LayoutId.bento_mosaic_grid,
            LayoutId.step_ladder_evolution,
            LayoutId.dual_compare_cards,
            LayoutId.timeline_chevron_flow,
            LayoutId.swimlane_roadmap_grid,
            LayoutId.roadmap_layered_matrix,
            LayoutId.quadrant_2x2_matrix,
            LayoutId.data_dashboard_table,
            LayoutId.mechanism_3col_flow,
            LayoutId.hub_spoke_radial,
            LayoutId.tri_column_showcase,
        ],
        blueprint=_content_blueprint(
            [
                LayoutId.funnel_screening_flow,
                LayoutId.pain_points_left_arrows,
                LayoutId.bento_mosaic_grid,
                LayoutId.step_ladder_evolution,
                LayoutId.dual_compare_cards,
                LayoutId.timeline_chevron_flow,
                LayoutId.swimlane_roadmap_grid,
                LayoutId.roadmap_layered_matrix,
                LayoutId.quadrant_2x2_matrix,
                LayoutId.data_dashboard_table,
                LayoutId.mechanism_3col_flow,
                LayoutId.hub_spoke_radial,
                LayoutId.tri_column_showcase,
            ],
            _FOCUS_LABELS_MODULAR,
        ),
    ),
    TemplatePackId.executive_minimal: TemplatePackProfile(
        id=TemplatePackId.executive_minimal,
        name="套系 03 · 现代极简双带风",
        short_title="现代极简双带风",
        subtitle="上下边框封面 + 极简咨询级页眉 + 留白线条架构 · 适合组会/基金",
        description="去繁就简的现代科研汇报审美：上下横带居中封面、高对比咨询级双色细线页眉，配合泳道图、四象限与双翼对比凸显实验逻辑。",
        cover_template=CoverTemplateId.top_bottom_bands_framed,
        header_variant="editorial",
        design_style=DesignStyle.consulting_editorial,
        recommended_palette_id="sci_high_entropy_echem",
        theme_tags=["咨询级极简", "上下横带封面", "组会/基金首选"],
        content_layouts=[
            LayoutId.swimlane_roadmap_grid,
            LayoutId.quadrant_2x2_matrix,
            LayoutId.vs_center_wing,
            LayoutId.bento_mosaic_grid,
            LayoutId.step_ladder_evolution,
            LayoutId.dual_compare_cards,
            LayoutId.funnel_screening_flow,
            LayoutId.tri_column_showcase,
            LayoutId.lit_overview_dual_card,
            LayoutId.timeline_chevron_flow,
            LayoutId.data_dashboard_table,
            LayoutId.roadmap_layered_matrix,
            LayoutId.fig_left_3step_chain,
        ],
        blueprint=_content_blueprint(
            [
                LayoutId.swimlane_roadmap_grid,
                LayoutId.quadrant_2x2_matrix,
                LayoutId.vs_center_wing,
                LayoutId.bento_mosaic_grid,
                LayoutId.step_ladder_evolution,
                LayoutId.dual_compare_cards,
                LayoutId.funnel_screening_flow,
                LayoutId.tri_column_showcase,
                LayoutId.lit_overview_dual_card,
                LayoutId.timeline_chevron_flow,
                LayoutId.data_dashboard_table,
                LayoutId.roadmap_layered_matrix,
                LayoutId.fig_left_3step_chain,
            ],
            _FOCUS_LABELS_MINIMAL,
        ),
    ),
}


def list_template_packs() -> List[TemplatePackProfile]:
    return [
        TEMPLATE_PACKS[TemplatePackId.editorial_precision],
        TEMPLATE_PACKS[TemplatePackId.modular_defense],
        TEMPLATE_PACKS[TemplatePackId.executive_minimal],
    ]


def get_template_pack(pack_id: TemplatePackId | str | None) -> TemplatePackProfile:
    if isinstance(pack_id, TemplatePackProfile):
        return pack_id
    raw = str(pack_id.value if isinstance(pack_id, TemplatePackId) else (pack_id or "")).strip()
    for pid, prof in TEMPLATE_PACKS.items():
        if pid.value == raw:
            return prof
    return TEMPLATE_PACKS[TemplatePackId.editorial_precision]


def _load_pil_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for fp in (
        "C:/Windows/Fonts/msyhbd.ttc",
        "C:/Windows/Fonts/msyh.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ):
        if Path(fp).is_file():
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _render_skeleton_figure_png(out_path: Path, palette_id: str, layout_id: LayoutId) -> str:
    """Fast deterministic high-DPI placeholder graphic showing clean geometric structure + 5-color accents."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.is_file():
        return str(out_path)

    pal = get_palette(palette_id)
    roles = pal.slide_roles()
    c1, c2, c3, c4, alert = roles["c1"], roles["c2"], roles["c3"], roles["c4"], roles["alert"]

    W, H = 960, 620
    img = Image.new("RGB", (W, H), "#FFFFFF")
    draw = ImageDraw.Draw(img)

    # Outer dashed/clean scientific canvas frame
    draw.rounded_rectangle((6, 6, W - 7, H - 7), radius=20, fill="#F8FAFC", outline=roles["borders"][0], width=3)
    # Subtle scientific coordinate grid
    for gx in range(80, W - 40, 80):
        draw.line((gx, 60, gx, H - 56), fill="#EEF2F7", width=2)
    for gy in range(90, H - 56, 72):
        draw.line((52, gy, W - 52, gy), fill="#EEF2F7", width=2)

    # Top spectrum/palette bar showing all 5 colors of current theme
    sw_colors = [c1, c2, c3, c4, alert]
    for i, col in enumerate(sw_colors):
        x0 = 48 + i * 38
        draw.rounded_rectangle((x0, 26, x0 + 30, 38), radius=6, fill=col)

    # Stylized multi-series bars + trend spline + node diagram inside placeholder
    base_y = H - 90
    draw.line((68, 76, 68, base_y), fill="#64748B", width=3)
    draw.line((68, base_y, W - 64, base_y), fill="#64748B", width=3)

    heights = [190, 295, 250, 370, 325, 420]
    bar_cols = [c2, c1, c3, c1, c4, alert]
    pts: List[Tuple[int, int]] = []
    for i, h_val in enumerate(heights):
        bx = 120 + i * 126
        by = base_y - h_val
        draw.rounded_rectangle((bx, by, bx + 64, base_y - 2), radius=8, fill=bar_cols[i])
        pts.append((bx + 32, max(82, by - 24)))

    draw.line(pts, fill=c1, width=4)
    for idx, (px, py) in enumerate(pts):
        col = alert if idx == len(pts) - 1 else c2
        draw.ellipse((px - 10, py - 10, px + 10, py + 10), fill=col, outline="#FFFFFF", width=3)

    f_lbl = _load_pil_font(22)
    f_sub = _load_pil_font(17)
    draw.text((260, 20), f"CHART / MOLECULE / MECH SLOT · {layout_id.value}", fill="#334155", font=f_lbl)
    draw.text((76, H - 46), "模板可视化占位图 · 导入 Word / 上传图谱 / 右侧 AI 引擎一键替换为真数据图", fill="#64748B", font=f_sub)

    img.save(str(out_path), format="PNG")
    return str(out_path)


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

    for s_no, slot in enumerate(pack.blueprint, start=1):
        if slot.kind == "cover":
            sl = SlideSpec(
                slide_no=s_no,
                slide_type=SlideType.cover,
                layout_id=LayoutId.cover,
                section_name=slot.section_name,
                eyebrow=slot.eyebrow,
                title=f"{pack.name} · 学术汇报整套模板",
                takeaway=pack.subtitle,
                speaker_notes="封面模板页：支持一键替换主标题、汇报人、导师及机构徽章。",
            )
            director.direct_slide(
                sl,
                palette_id=pal_id,
                is_proposal=False,
                discipline=resolved_disc,
            )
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
                speaker_notes="目录总览页：展示四段式汇报结构与双语学术索引。",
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
            fig_box = get_v5_figure_box(lid)
            insights = [
                InsightItem(index=f"{i + 1:02d}", heading=hd, body=bd, highlight=hl)
                for i, (hd, bd, hl) in enumerate(slot.insights)
            ]
            kpis = [
                KpiItem(label=lb, value=val, color_token=tok)
                for lb, val, tok in slot.kpis
            ]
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

            # Fast deterministic high-DPI placeholder diagram keyed cleanly by palette + layout
            pal_hash = hashlib.md5(pal_id.encode("utf-8")).hexdigest()[:8]
            ph_path = cache_root / pal_hash / f"slot_{lid.value}.png"
            _render_skeleton_figure_png(ph_path, pal_id, lid)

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
                footer_left=f"{pack.name} · 20页整套骨架示例",
                speaker_notes=f"排版骨架示例：{lid.value}。可直接导入 Word 填充正文或替换图谱。",
                figure_spec=FigureSpec(
                    figure_id=f"fig_tpl_{s_no:02d}",
                    archetype=ArchetypeId.A10,
                    visual_story_scale="template_skeleton_slot",
                    box_in=fig_box,
                    assets=[
                        FigureAsset(
                            asset_id=f"fig_tpl_{s_no:02d}_slot",
                            engine=EngineType.vector_mech,
                            mech_mode="roadmap_4stage",
                            png_path=str(ph_path),
                            qa_result=AssetQAResult(vlm_aesthetic_score=9.3, passed=True),
                            label=slot.section_name,
                        )
                    ],
                    caption=f"Fig. {s_no}  {lid.value} 图谱 / 数据插槽",
                    overall_qa_score=9.3,
                    qa_passed=True,
                ),
            )
            director._populate_v5_defaults(sl, is_proposal=False)
            slides.append(sl)

    # Sync top navigation bar tabs across content slides
    content_slides = [sl for sl in slides if sl.slide_type == SlideType.content]
    if content_slides:
        nav_tabs = [
            f"{(sl.section_name[:6])}|{en_subs[idx % len(en_subs)]}"
            for idx, sl in enumerate(content_slides[:5])
        ]
        for idx, sl in enumerate(content_slides):
            sl.nav_sections = nav_tabs
            sl.active_nav_idx = idx % len(nav_tabs)

    return DeckSpec(
        meta=DeckMeta(
            deck_id=final_deck_id,
            deck_title=f"{pack.name} · 20页学术汇报标准骨架",
            deck_subtitle=pack.subtitle,
            author="Dr. Scholar · 汇报人",
            affiliation=disc_prof.default_affiliation,
            advisor="Prof. Advisor · 指导教师",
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
            sl.figure_spec.box_in = get_v5_figure_box(target_layout)
        director._populate_v5_defaults(sl, is_proposal=deck.meta.is_proposal)
        content_idx += 1

    return deck
