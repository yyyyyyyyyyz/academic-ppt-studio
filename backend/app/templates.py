"""Full-Deck Academic PPT Template Packs (v7.5 — Differentiated 3 Suites × 20 Pages).

Provides 3 strongly differentiated ~20-page academic presentation suites:
1. editorial_precision — 青岚 · 顶刊典藏版 (Archival Ivory Canvas + Bilingual Nav-Tabs + Split-Panel TOC + Classic Hero Dividers)
2. modular_defense   — 曜石 · 高密答辩版 (Cool Studio Canvas + Multi-Color Header Strip + 2x2 Floating Card TOC + Framed Hero Dividers)
3. executive_minimal — 朱砂 · 战略看板版 (Crisp Swiss White + 5-Color Spectrum Rule + 2-Column Editorial TOC + Asymmetric Dividers)
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont

from .agents.art_director_agent import ArtDirectorAgent
from .builder.v5_layouts import get_v5_figure_box
from .disciplines import get_discipline, resolve_discipline
from .figure_factory.palettes import get_palette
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
            title=f"{pack_title} · 学术汇报整套模板",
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
    ("六区复合全景图", "BENTO PANORAMA", "左侧主图联动右 3 KPI、2×2 嵌套子卡及底部四阶段工作流"),
    ("多维因果鱼骨归因", "CAUSE FISHBONE", "居中主轴辐射上下四因分支与右侧靶心，精准溯源科学瓶颈"),
    ("文献脉络双栏卡片", "LIT SYNTHESIS", "左卡提炼前人研究突破节点，右卡承接高清构效或机制图谱"),
    ("四级漏斗精准筛选", "FUNNEL SCREENING", "阶段标识 + 五色收敛漏斗 + 留存率胶囊与右三列判据看板"),
    ("三层同心洋葱架构", "CONCENTRIC LAYERS", "内核假说—方法层—场景层同心递进，联动四维拆解卡片"),
    ("四阶跃迁柱梯演进", "STEP LADDER", "四级柱梯递增呈现性能跃迁、增量百分比与右双对照看板"),
    ("四×三泳道甘特图", "SWIMLANE GANTT", "四阶段表头纵贯基础/核心/验证三泳道交错甘特里程碑条"),
    ("多维数据仪表台", "DATA DASHBOARD", "左侧原生可编辑三线表联动右侧高清量化对比图表"),
    ("立题依据三框总览", "RESEARCH RATIONALE", "顶部目标横幅统领三栏递进卡片，清晰拆解立题边界"),
    ("双维四象限矩阵", "2X2 MATRIX", "四象限精准定位技术优势、潜在风险与差异化壁垒"),
    ("左右对撞 VS 双翼", "VS CENTER WING", "传统局限与创新方案左右对称冲撞，直观凸显核心突破"),
    ("左图右链三步验证", "3-STEP CHAIN", "主视觉验证图谱配三步递进卡片完成定量实验闭环论证"),
    ("三柱成果亮点展示", "TRI-COLUMN", "三列高对比立柱卡片并行总结论文创新贡献与学术价值"),
]

_FOCUS_YAOSHI: List[Tuple[str, str, str]] = [
    ("四级漏斗与留存矩阵", "FUNNEL TRIAGE", "左侧阶段徽章+收敛漏斗+留存率胶囊，右侧承接图谱与三列判据"),
    ("六区复合信息板", "BENTO DASHBOARD", "紧凑六区块同屏整合主图谱、三指标带、2×2 微卡与底部四阶段条"),
    ("四阶跃迁柱梯对比", "STEP EVOLUTION", "竖向递进柱梯配合虚线增量趋势箭头，高亮核心指标跃升幅度"),
    ("多维因果鱼骨拆解", "FISHBONE ROOT", "上下四向鱼骨分枝汇聚右侧靶心总结，快速揭示关键调控因子"),
    ("四×三甘特里程碑轨", "SWIMLANE TRACKS", "四阶段列网格搭配三轨交错颜色进度条，清晰呈现跨期交付节点"),
    ("三层同心靶点拆解", "CONCENTRIC CORE", "科学内核向应用外环逐层辐射，右侧同步四维要点与验证实证"),
    ("痛点箭头拆解列表", "PAIN POINTS", "左图锚定临床/催化瓶颈，右侧三组高对比箭头卡逐项破题"),
    ("优劣势双栏对撞卡", "DUAL COMPARE", "五色边界清晰划分传统路线瓶颈与新方案性能增益"),
    ("分层实施路线矩阵", "LAYERED ROADMAP", "自顶向下拆解研究目标、关键路线与可考核实验指标"),
    ("定量实证对照看板", "METRICS BOARD", "实测三线表联动原位表征曲线，强化现场答辩数据说服力"),
    ("结构与机制三柱流", "MECHANISM FLOW", "构象可视化结合上下游反应路径实现跨尺度机理阐明"),
    ("中心辐射拓扑体系", "HUB & SPOKE", "中心研究核心辐射外围四大子课题模块构建完整闭环"),
    ("三大亮点核心总结", "THREE HIGHLIGHTS", "三栏等高立柱对比呈现理论深度、方法普适性与转化潜力"),
]

_FOCUS_ZHUSHA: List[Tuple[str, str, str]] = [
    ("四×三战略泳道图", "SWIMLANE PLAN", "瑞士极简四阶段轴线联动三轨交错里程碑，一目了然项目排期"),
    ("三层同心架构图", "CONCENTRIC MODEL", "同心靶环映射科学假说内核、方法学底座与跨学科应用场景"),
    ("多维因果鱼骨矩阵", "CAUSE MATRIX", "结构化因果树状分支梳理实验归因，精准指向核心科学假设"),
    ("六区复合成果板", "BENTO SUMMARY", "低干扰高精度网格集成三 KPI、四象限子卡与底部四步推进条"),
    ("四阶成熟度跃迁梯", "TRL LADDER", "四级递进柱梯明确各阶段里程碑阈值与基线跃升对比"),
    ("四级筛选漏斗看板", "FUNNEL METRICS", "递进漏斗联合留存百分比与右三列准入判据实现透明质控"),
    ("双维四象限决策图", "QUADRANT ANALYSIS", "双轴四象限定位关键矛盾、可控变量与风险规避优先级"),
    ("范式对照 VS 双翼", "PARADIGM VS", "极简双翼对照突出传统策略瓶颈与新范式定量收益"),
    ("文献综述演化对比", "LIT EVOLUTION", "综述卡配机理图谱高效展示前人工作脉络与本课题空白"),
    ("双卡对照与定量柱", "DUAL VALIDATION", "双栏镜像卡片配合定量指示条形成紧凑实验对比闭环"),
    ("五阶箭头推进时序", "PHASE TIMELINE", "横向箭头流梳理年度推进目标并联动实验表征节奏"),
    ("关键表征与统计表", "METRICS TABLE", "简洁三线表与双解析卡集中汇报高置信度统计结果"),
    ("图表驱动三步推演", "EVIDENCE CHAIN", "左侧核心实证图像驱动右侧三步逻辑递进结论"),
]


_EDITORIAL_LAYOUTS = [
    LayoutId.bento_mosaic_grid,
    LayoutId.fishbone_cause_matrix,
    LayoutId.lit_overview_dual_card,
    LayoutId.funnel_screening_flow,
    LayoutId.concentric_target_layers,
    LayoutId.step_ladder_evolution,
    LayoutId.swimlane_roadmap_grid,
    LayoutId.data_dashboard_table,
    LayoutId.bg_top_summary_3box,
    LayoutId.quadrant_2x2_matrix,
    LayoutId.vs_center_wing,
    LayoutId.fig_left_3step_chain,
    LayoutId.tri_column_showcase,
]

_MODULAR_LAYOUTS = [
    LayoutId.funnel_screening_flow,
    LayoutId.bento_mosaic_grid,
    LayoutId.step_ladder_evolution,
    LayoutId.fishbone_cause_matrix,
    LayoutId.swimlane_roadmap_grid,
    LayoutId.concentric_target_layers,
    LayoutId.pain_points_left_arrows,
    LayoutId.dual_compare_cards,
    LayoutId.roadmap_layered_matrix,
    LayoutId.data_dashboard_table,
    LayoutId.mechanism_3col_flow,
    LayoutId.hub_spoke_radial,
    LayoutId.tri_column_showcase,
]

_EXECUTIVE_LAYOUTS = [
    LayoutId.swimlane_roadmap_grid,
    LayoutId.concentric_target_layers,
    LayoutId.fishbone_cause_matrix,
    LayoutId.bento_mosaic_grid,
    LayoutId.step_ladder_evolution,
    LayoutId.funnel_screening_flow,
    LayoutId.quadrant_2x2_matrix,
    LayoutId.vs_center_wing,
    LayoutId.lit_overview_dual_card,
    LayoutId.dual_compare_cards,
    LayoutId.timeline_chevron_flow,
    LayoutId.data_dashboard_table,
    LayoutId.fig_left_3step_chain,
]


TEMPLATE_PACKS: Dict[TemplatePackId, TemplatePackProfile] = {
    TemplatePackId.editorial_precision: TemplatePackProfile(
        id=TemplatePackId.editorial_precision,
        name="青岚 · 顶刊典藏版",
        short_title="青岚典藏版",
        subtitle="温润米白画布 + 双语梯形导航顶栏 + 莫兰迪五色和谐阶 · 博硕答辩/综述首选",
        description="复刻顶刊审稿与学位答辩黄金比例：温润米白底色搭配梯形双语顶栏、左竖条拼贴目录与莫兰迪五色阶，兼顾结构严密与高雅质感。",
        cover_template=CoverTemplateId.hero_band_bottom_bar,
        header_variant="nav_tabs",
        design_style=DesignStyle.defense_modular,
        recommended_palette_id="sci_morandi_catalysis",
        canvas_bg_hex="#FAF9F6",
        theme_tags=["温润米白画布", "梯形双语顶栏", "答辩/综述首选"],
        content_layouts=_EDITORIAL_LAYOUTS,
        blueprint=_content_blueprint(
            "青岚 · 顶刊典藏版",
            "温润米白画布 + 双语梯形导航顶栏 + 莫兰迪五色和谐阶",
            _EDITORIAL_LAYOUTS,
            _FOCUS_QINGLAN,
        ),
    ),
    TemplatePackId.modular_defense: TemplatePackProfile(
        id=TemplatePackId.modular_defense,
        name="曜石 · 高密答辩版",
        short_title="曜石答辩版",
        subtitle="冷灰视觉浮卡 + 五色实心进度顶栏 + 2×2 卡片目录 · 开题/国奖竞赛首选",
        description="吸收小红书高赞信息图视觉规范：浅冷灰背景烘托纯白圆角浮卡，五色全亮进度页眉与四分卡片目录强力提升信息扫描速度。",
        cover_template=CoverTemplateId.floating_rounded_hero_card,
        header_variant="solid_bar",
        design_style=DesignStyle.defense_modular,
        recommended_palette_id="sci_nanoconfined_xps",
        canvas_bg_hex="#F3F6FB",
        theme_tags=["冷灰视觉浮卡", "实心色带进度栏", "开题/竞赛首选"],
        content_layouts=_MODULAR_LAYOUTS,
        blueprint=_content_blueprint(
            "曜石 · 高密答辩版",
            "冷灰视觉浮卡 + 五色实心进度顶栏 + 2×2 卡片目录",
            _MODULAR_LAYOUTS,
            _FOCUS_YAOSHI,
        ),
    ),
    TemplatePackId.executive_minimal: TemplatePackProfile(
        id=TemplatePackId.executive_minimal,
        name="朱砂 · 战略看板版",
        short_title="朱砂看板版",
        subtitle="瑞士极简留白 + 五色谱带细线页眉 + 双栏编辑目录 · 组会/基金答辩首选",
        description="致敬国际战略咨询与基金答辩报告审美：纯白画布叠加五色微型谱带页眉、瑞士双栏大号数字目录与非对称章节过渡页，清晰锐利。",
        cover_template=CoverTemplateId.top_bottom_bands_framed,
        header_variant="editorial",
        design_style=DesignStyle.consulting_editorial,
        recommended_palette_id="nejm",
        canvas_bg_hex="#FFFFFF",
        theme_tags=["瑞士极简网格", "五色谱带页眉", "组会/基金首选"],
        content_layouts=_EXECUTIVE_LAYOUTS,
        blueprint=_content_blueprint(
            "朱砂 · 战略看板版",
            "瑞士极简留白 + 五色谱带细线页眉 + 双栏编辑目录",
            _EXECUTIVE_LAYOUTS,
            _FOCUS_ZHUSHA,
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
    """Fast deterministic high-DPI placeholder graphic showing rich 5-color + alert spectrum."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.is_file():
        return str(out_path)

    pal = get_palette(palette_id)
    roles = pal.slide_roles()
    c1, c2, c3, c4, c5, alert = roles["c1"], roles["c2"], roles["c3"], roles["c4"], roles["c5"], roles["alert"]

    W, H = 960, 620
    img = Image.new("RGB", (W, H), "#FFFFFF")
    draw = ImageDraw.Draw(img)

    draw.rounded_rectangle((6, 6, W - 7, H - 7), radius=20, fill="#F8FAFC", outline=roles["borders"][0], width=3)
    for gx in range(80, W - 40, 80):
        draw.line((gx, 60, gx, H - 56), fill="#EEF2F7", width=2)
    for gy in range(90, H - 56, 72):
        draw.line((52, gy, W - 52, gy), fill="#EEF2F7", width=2)

    # Top spectrum bar showcasing all 5 harmonious colors + alert accent
    sw_colors = [c1, c2, c3, c4, c5, alert]
    for i, col in enumerate(sw_colors):
        x0 = 46 + i * 34
        draw.rounded_rectangle((x0, 24, x0 + 26, 36), radius=6, fill=col)

    base_y = H - 90
    draw.line((68, 76, 68, base_y), fill="#64748B", width=3)
    draw.line((68, base_y, W - 64, base_y), fill="#64748B", width=3)

    heights = [195, 305, 255, 380, 335, 430]
    bar_cols = [c1, c2, c3, c4, c5, alert]
    pts: List[Tuple[int, int]] = []
    for i, h_val in enumerate(heights):
        bx = 115 + i * 128
        by = base_y - h_val
        draw.rounded_rectangle((bx, by, bx + 64, base_y - 2), radius=8, fill=bar_cols[i])
        pts.append((bx + 32, max(82, by - 24)))

    draw.line(pts, fill=c1, width=4)
    for idx, (px, py) in enumerate(pts):
        col = alert if idx == len(pts) - 1 else bar_cols[idx]
        draw.ellipse((px - 10, py - 10, px + 10, py + 10), fill=col, outline="#FFFFFF", width=3)

    f_lbl = _load_pil_font(20)
    f_sub = _load_pil_font(16)
    draw.text((264, 18), f"5-COLOR DATA / MECH SLOT · {layout_id.value}", fill="#334155", font=f_lbl)
    draw.text((76, H - 46), "五色协同图谱插槽 · 支持 Word 导入真表绘图 / 拆图替换 / 分子构象", fill="#64748B", font=f_sub)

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
            fig_box = get_v5_figure_box(lid)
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
                footer_left=f"{pack.name} · 20页整套骨架",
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
                    caption=f"Fig. {s_no}  {lid.value} 图谱插槽",
                    overall_qa_score=9.3,
                    qa_passed=True,
                ),
            )
            director._populate_v5_defaults(sl, is_proposal=False)
            slides.append(sl)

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
