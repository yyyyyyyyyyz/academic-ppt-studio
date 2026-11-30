"""6-Discipline Registry, Auto-Detection & Domain Copy Adapters."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .schemas.deck_spec import DisciplineId


@dataclass(frozen=True)
class DisciplineProfile:
    id: DisciplineId
    name: str
    short_name: str
    monogram: str
    description: str
    default_affiliation: str
    cover_tagline: str
    default_palette_id: str
    supports_molecules: bool
    recommended_origin_presets: List[str]
    recommended_mech_modes: List[str]
    panel_labels: Dict[str, Any]
    sample_title: str
    sample_outline: str
    keywords: Tuple[str, ...]
    en_kicker: str = ""
    hero_title: str = ""
    hero_subtitle: str = ""
    capability_pillars: Tuple[Dict[str, str], ...] = ()
    primary_engines: Tuple[str, ...] = ("origin_plot", "vector_mech", "lit_split")
    figure_panel_categories: Tuple[str, ...] = ()
    layout_labels: Dict[str, str] = None  # type: ignore[assignment]
    quick_compounds: Tuple[Dict[str, str], ...] = ()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id.value,
            "name": self.name,
            "short_name": self.short_name,
            "monogram": self.monogram,
            "description": self.description,
            "default_affiliation": self.default_affiliation,
            "cover_tagline": self.cover_tagline,
            "default_palette_id": self.default_palette_id,
            "supports_molecules": self.supports_molecules,
            "recommended_origin_presets": list(self.recommended_origin_presets),
            "recommended_mech_modes": list(self.recommended_mech_modes),
            "sample_title": self.sample_title,
            "sample_outline": self.sample_outline,
            "en_kicker": self.en_kicker or self.cover_tagline,
            "hero_title": self.hero_title or self.name,
            "hero_subtitle": self.hero_subtitle or self.description,
            "capability_pillars": [dict(x) for x in self.capability_pillars],
            "primary_engines": list(self.primary_engines),
            "figure_panel_categories": list(self.figure_panel_categories),
            "layout_labels": dict(self.layout_labels or {}),
            "quick_compounds": [dict(x) for x in self.quick_compounds],
        }


DISCIPLINES: Dict[str, DisciplineProfile] = {
    DisciplineId.chem_pharma.value: DisciplineProfile(
        id=DisciplineId.chem_pharma,
        name="药学与化学",
        short_name="药学化学",
        monogram="Rx",
        description="小分子药物设计、构效关系、3D 构象对接与催化合成",
        default_affiliation="药学院计算与合成实验室",
        cover_tagline="计算药物化学与精准合成工作台",
        default_palette_id="lancet",
        supports_molecules=True,
        recommended_origin_presets=[
            "nature_grouped_bar",
            "nature_horizontal_ranked",
            "kinetics_spline",
            "paired_gain_bar",
        ],
        recommended_mech_modes=[
            "molecular_3d_pathway",
            "pd_coupling_cycle",
            "dual_cycle",
            "roadmap_4stage",
        ],
        panel_labels={
            "lit_overview": "药物化学结构演进与构效关系",
            "mech_left": "关键药效团解析",
            "bg_mid": "02 分子设计与机理",
            "bg_tag_r": "核心药效骨架",
            "quad_right": "代表分子与定量指标",
            "quad_fallback_2": {"heading": "先导结构优化", "body": "精准调控药效团取代基与理化性质平衡。"},
            "tri_fallback_1": ("理性设计与构筑", "面向关键靶点口袋精确构建先导骨架。"),
            "major_label": "药物化学",
            "en_subs": [
                "Background & Evolution",
                "Conformation & Mechanism",
                "Quantitative & PK Data",
                "Research Outlook",
                "Methodology & Design",
                "Experimental Outcomes",
            ],
            "canonical_topics": [
                ("研究背景与立题痛点", "BACKGROUND & RATIONALE", "梳理领域关键科学瓶颈与临床/工艺痛点，明确立题依据。"),
                ("国内外研究进展与空白", "STATE OF ART & GAP", "对比既有文献体系边界，确立本课题核心突破方向。"),
                ("总体技术路线与实验设计", "RESEARCH ROADMAP", "构建多阶段递进式实验设计与表征验证闭环。"),
                ("分子设计与构效关系优化", "MOLECULAR DESIGN", "围绕靶点结合模式与成药性指标完成先导结构迭代。"),
                ("作用机理与表征互证", "MECHANISTIC INSIGHTS", "结合结构表征与动力学分析阐明核心反应与结合机制。"),
                ("定量性能与综合评价", "QUANTITATIVE PERFORMANCE", "系统汇总活性、选择性及稳定性定量对照数据。"),
                ("总结、创新点与未来展望", "SUMMARY & OUTLOOK", "凝练核心学术创新点并规划下一阶段深化验证路径。"),
            ],
        },
        sample_title="EGFR 抑制剂先导化合物研究汇报",
        sample_outline="""# EGFR C797S 变构抑制剂设计与成药性研究
## 1. 研究背景与耐药痛点
第三代共价抑制剂诱发 C797S 耐药突变，亟需新型非共价变构抑制剂。
SMILES: COc1cc(N(C)CCN(C)C)c(NC(=O)C=C)cc1Nc2nccc(n2)c3cn(C)c4ccccc34
## 2. 先导结构优化（2D 结构）
引入吗啉极性侧链优化脂水分配系数（cLogP = 3.1），满足 Lipinski 规则。
SMILES: COc1cc2ncnc(Nc3ccc(F)c(Cl)c3)c2cc1OCCCN4CCOCC4
## 3. 3D 构象与结合模式（3D 球棍）
吲哚核心与铰链区形成双齿氢键，吗啉尾链深入溶剂区。
SMILES: Cc1nc(Nc2ncc(s2)C(=O)Nc3c(C)cccc3Cl)cc(n1)N4CCN(CCO)CC4
## 4. 总结与展望
明确后续安全性筛选与成药优化方向。""",
        keywords=(
            "smiles", "ic50", "ec50", "clogp", "tpsa", "lipinski", "chemdraw", "pymol",
            "osimertinib", "artemisinin", "egfr", "c797s", "药物化学", "药效团", "先导化合物",
            "构效关系", "抑制剂", "受体拮抗", "分子对接", "成药性", "口服利用度", "抑瘤率",
            "合成路线", "交叉偶联", "催化环化", "对映选择性", "药学院",
        ),
        en_kicker="MEDICINAL CHEMISTRY · COMPUTATIONAL DRUG DESIGN",
        hero_title="分子结构与催化机理工作台",
        hero_subtitle="支持 ChemDraw 2D、PyMOL 3D 构象、Pd 催化循环与 SAR 定量图表，原生可编辑导出 PPTX。",
        capability_pillars=(
            {"num": "01", "title": "2D 药效团与 3D 构象", "desc": "固定键长 ACS/Nature 风格与五种 3D 球棍/棒状渲染"},
            {"num": "02", "title": "文献反应图分割", "desc": "自动裁切 PDF 多面板反应路线与表征谱图"},
            {"num": "03", "title": "定量构效与原生 PPTX", "desc": "600 DPI 活性谱学图与真 Excel 驱动可编辑组会汇报"},
        ),
        primary_engines=("chemdraw_2d", "cylview_3d", "origin_plot", "vector_mech"),
        figure_panel_categories=("2D 分子/合成路线", "3D 结合构象", "反应机理循环", "IC50/活性定量图", "谱学表征图", "动物药效对比"),
        layout_labels={"lit_overview_dual_card": "双分子结构对照", "mechanism_3col_flow": "三栏构象推导"},
        quick_compounds=(
            {"name": "Osimertinib", "smiles": "COc1cc(N(C)CCN(C)C)c(NC(=O)C=C)cc1Nc2nccc(n2)c3cn(C)c4ccccc34"},
            {"name": "青蒿素", "smiles": "C[C@@H]1CC[C@H]2[C@@H](C)C(=O)O[C@@H]3O[C@@]4(C)CC[C@@H]1[C@@]23OO4"},
            {"name": "青霉素 G", "smiles": "CC1(C)S[C@@H]2[C@H](NC(=O)Cc3ccccc3)C(=O)N2[C@H]1C(=O)O"},
            {"name": "伊马替尼", "smiles": "Cc1ccc(NC(=O)c2ccc(CN3CCN(C)CC3)cc2)cc1Nc4nccc(n4)c5cccnc5"},
        ),
    ),
    DisciplineId.bio_life.value: DisciplineProfile(
        id=DisciplineId.bio_life,
        name="生命科学与基础医学",
        short_name="生物医药",
        monogram="Bio",
        description="肿瘤免疫、单细胞组学、信号通路调控与 CRISPR 机制研究",
        default_affiliation="生命科学学院细胞与分子生物学实验室",
        cover_tagline="生命科学与肿瘤免疫可视化工作台",
        default_palette_id="immunology",
        supports_molecules=False,
        recommended_origin_presets=[
            "bio_volcano_plot",
            "nature_grouped_bar",
            "nature_horizontal_ranked",
            "kinetics_spline",
        ],
        recommended_mech_modes=[
            "bio_signaling_pathway",
            "sunburst_pathway",
            "gap_quadrant",
            "roadmap_4stage",
        ],
        panel_labels={
            "lit_overview": "细胞图谱演进与通路研究脉络",
            "mech_left": "信号转导通路核心节点",
            "bg_mid": "02 通路调控与验证",
            "bg_tag_r": "关键效应通路",
            "quad_right": "核心组学图表与定量指标",
            "quad_fallback_2": {"heading": "靶基因与通路富集", "body": "整合差异表达谱与染色质可及性筛选核心调控因子。"},
            "tri_fallback_1": ("表型锁定与敲除验证", "利用 CRISPR-Cas9 与流式分选明确细胞命运转归。"),
            "major_label": "生命科学",
            "en_subs": [
                "Biological Rationale",
                "Signaling Pathway",
                "Multi-Omics Profiling",
                "Translational Outlook",
                "Experimental Design",
                "Mechanistic Validation",
            ],
            "canonical_topics": [
                ("科学背景与微环境痛点", "BIOLOGICAL RATIONALE", "聚焦免疫微环境耗竭与关键信号轴失衡问题。"),
                ("多组学筛选与差异谱图", "MULTI-OMICS SCREENING", "联合转录组与单细胞测序锁定关键差异基因群。"),
                ("技术路线与动物验证体系", "EXPERIMENTAL DESIGN", "构建基因敲除模型、类器官及体内移植瘤验证闭环。"),
                ("细胞信号通路与调控机制", "SIGNALING MECHANISM", "揭示受体磷酸化级联与转录重编程因果链条。"),
                ("功能表型与定量互证", "QUANTITATIVE VALIDATION", "定量评估 CD8+ T 细胞浸润比例与效应因子分泌。"),
                ("研究创新与转化展望", "SUMMARY & OUTLOOK", "总结关键生物标志物并规划联合免疫干预方案。"),
            ],
        },
        sample_title="肿瘤微环境关键免疫检查点调控机制",
        sample_outline="""# 单细胞多组学解析 T 细胞耗竭与靶向重编程机制
## 1. 研究背景与科学痛点
实体瘤免疫微环境中效应 CD8+ T 细胞高度耗竭，PD-1 单抗应答率不足 25%。
## 2. 多组学筛选与差异基因火山图
单细胞 RNA-seq 与 ATAC-seq 联合分析发现靶基因 CXCL9 上调倍数达 Log2FC = 3.4，FDR < 0.001。
## 3. 信号转导通路与调控网络
膜受体激活下游 JAK-STAT 磷酸化级联，驱动转录因子入核并逆转耗竭表型。
## 4. 功能验证与转化展望
联合阻断策略使动物模型肿瘤体积抑制率提升至 78.4%，显著延长生存期。""",
        keywords=(
            "单细胞", "转录组", "rna-seq", "atac-seq", "crispr", "cas9", "信号通路",
            "细胞凋亡", "自噬", "铁死亡", "类器官", "小鼠模型", "免疫微环境", "cd8+",
            "pd-1", "pd-l1", "western blot", "qpcr", "流式细胞", "基因敲除", "染色质",
            "表观遗传", "线粒体", "外泌体", "差异表达", "log2fc", "fdr", "火山图",
            "肿瘤免疫", "分子生物学", "细胞生物学", "生命科学",
        ),
        en_kicker="LIFE SCIENCES · MULTI-OMICS & SIGNALING",
        hero_title="生命科学与多组学调控工作台",
        hero_subtitle="内置差异基因火山图、细胞膜-核信号通路矢量图及文献显微荧光自动拆图引擎。",
        capability_pillars=(
            {"num": "01", "title": "多组学差异火山图", "desc": "自定义上调/下调关键靶基因与 Log2FC-FDR 阈值"},
            {"num": "02", "title": "信号转导级联绘制", "desc": "膜受体-激酶级联-转录入核-T 字阻断可编辑图形"},
            {"num": "03", "title": "荧光/WB 自动拆图", "desc": "暗底荧光显微图与免疫印迹多面板智能切分插入"},
        ),
        primary_engines=("origin_plot", "vector_mech", "lit_split"),
        figure_panel_categories=("差异火山图", "信号通路机理", "显微荧光", "WB/流式分选", "动物表型对比", "定量图表"),
        layout_labels={"lit_overview_dual_card": "表型双栏对比", "mechanism_3col_flow": "三栏通路解析"},
    ),
    DisciplineId.clinical_med.value: DisciplineProfile(
        id=DisciplineId.clinical_med,
        name="临床医学与公共卫生",
        short_name="临床公卫",
        monogram="MD",
        description="随机对照临床试验、队列生存分析、亚组森林图与循证医学",
        default_affiliation="附属医院临床医学研究中心",
        cover_tagline="临床试验设计与循证可视化工作台",
        default_palette_id="nejm",
        supports_molecules=False,
        recommended_origin_presets=[
            "clinical_km_survival",
            "clinical_forest_plot",
            "nature_grouped_bar",
            "nature_step_drop_zoom",
        ],
        recommended_mech_modes=[
            "clinical_consort_flow",
            "roadmap_4stage",
            "gap_quadrant",
            "sunburst_pathway",
        ],
        panel_labels={
            "lit_overview": "既往临床指南演进与队列基线",
            "mech_left": "队列分组与终点评估体系",
            "bg_mid": "02 入排路径与干预终点",
            "bg_tag_r": "临床终点收益",
            "quad_right": "临床终点图表与核心疗效",
            "quad_fallback_2": {"heading": "规范化随访方案", "body": "依据 CONSORT 标准实施双盲分层随机与终点盲态裁定。"},
            "tri_fallback_1": ("多中心随机对照", "严格平衡基线协变量并控制失访偏倚至 3% 以内。"),
            "major_label": "临床医学",
            "en_subs": [
                "Clinical Burden & Gap",
                "CONSORT Trial Design",
                "Survival & Subgroup Data",
                "Guideline Implications",
                "Cohort Characteristics",
                "Safety & Endpoints",
            ],
            "canonical_topics": [
                ("临床未被满足需求与痛点", "CLINICAL BURDEN", "梳理现行标准诊疗方案预后瓶颈与复发风险。"),
                ("研究设计与 CONSORT 入排", "TRIAL DESIGN", "构建前瞻性多中心随机对照队列及终点定义。"),
                ("主要终点与生存获益分析", "SURVIVAL OUTCOMES", "通过 Kaplan-Meier 曲线评估 mPFS 与 mOS 显著获益。"),
                ("关键亚组森林图一致性检验", "SUBGROUP ANALYSIS", "多因素 Cox 回归验证各临床特征亚组 HR 一致性。"),
                ("安全性谱与真实世界推广", "SAFETY & OUTLOOK", "汇总不良事件发生率并提出临床路径优化建议。"),
            ],
        },
        sample_title="多中心前瞻性联合治疗临床队列研究",
        sample_outline="""# 免疫联合新辅助治疗局部晚期队列多中心 III 期临床研究
## 1. 临床背景与诊疗痛点
现行术后辅助化疗 3 年无病生存率仅 54.2%，亟需优化围手术期联合策略。
## 2. CONSORT 队列设计与入组流程
全国 12 家中心共筛查 560 例患者，随机按 1:1 纳入 420 例进入试验组与对照组。
## 3. 生存结局与 Kaplan-Meier 分析
试验组中位无进展生存期 mPFS 达 24.8 月，疾病进展风险显著降低（HR = 0.58，p < 0.001）。
## 4. 亚组森林图与临床结论
全年龄段与分期亚组均显示一致获益，3 级以上不良事件可控，具备指南推荐潜力。""",
        keywords=(
            "临床试验", "队列研究", "rct", "随机对照", "随访", "患者", "纳入排除", "consort",
            "生存分析", "kaplan-meier", "km", "无进展生存", "总生存", "pfs", "os", "mpfs", "mos",
            "风险比", "优势比", "log-rank", "亚组分析", "森林图", "流行病学", "患病率", "发病率",
            "循证医学", "不良事件", "医院", "多中心", "临床医学", "公共卫生", "诊断", "预后",
        ),
        en_kicker="CLINICAL MEDICINE · EVIDENCE-BASED TRIALS",
        hero_title="临床队列与循证医学汇报台",
        hero_subtitle="精准生成 Kaplan-Meier 生存曲线、亚组森林图与 CONSORT 入排流程图，严格循证排布。",
        capability_pillars=(
            {"num": "01", "title": "KM 生存与置信区间", "desc": "实时修改实验/对照组名称与 HR、Log-rank P 值标注"},
            {"num": "02", "title": "CONSORT 队列入排", "desc": "筛查-排除-随机分组-ITT 分析标准化临床流程图"},
            {"num": "03", "title": "亚组森林图与影像拆图", "desc": "多亚组 HR 置信区间及临床病理影像子图裁剪"},
        ),
        primary_engines=("origin_plot", "vector_mech", "lit_split"),
        figure_panel_categories=("KM 生存曲线", "亚组森林图", "CONSORT 流程", "病理/影像", "队列基线表", "疗效对比"),
        layout_labels={"lit_overview_dual_card": "双队列疗效对照", "mechanism_3col_flow": "三阶诊疗流程"},
    ),
    DisciplineId.materials_energy.value: DisciplineProfile(
        id=DisciplineId.materials_energy,
        name="材料、能源与化工",
        short_name="材料化工",
        monogram="Mat",
        description="电化学储能、多相催化反应、原位光谱表征与第一性原理计算",
        default_affiliation="材料科学与化学工程学院重点实验室",
        cover_tagline="先进能源材料与表界面催化工作台",
        default_palette_id="sci_nanoconfined_xps",
        supports_molecules=False,
        recommended_origin_presets=[
            "electrochem_suite",
            "xps_deconv",
            "dft_energy_profile",
            "dft_slab_bader_link",
        ],
        recommended_mech_modes=[
            "pd_coupling_cycle",
            "dual_cycle",
            "delta_g_concept",
            "roadmap_4stage",
        ],
        panel_labels={
            "lit_overview": "功能材料微纳结构演进脉络",
            "mech_left": "界面活性位点与电子调控",
            "bg_mid": "02 界面构筑与催化机理",
            "bg_tag_r": "关键性能指标",
            "quad_right": "原位表征图谱与器件性能",
            "quad_fallback_2": {"heading": "电子结构与晶格调控", "body": "通过异质结界面电荷重分布降低关键决速步反应能垒。"},
            "tri_fallback_1": ("多尺度微纳构筑", "精准调控孔道限域效应与单原子配位微环境。"),
            "major_label": "材料化工",
            "en_subs": [
                "Material Challenges",
                "Interface Engineering",
                "Spectroscopy & DFT",
                "Device Applications",
                "Synthesis Strategy",
                "Electrochemical Metrics",
            ],
            "canonical_topics": [
                ("能源转换与材料界面瓶颈", "MATERIAL CHALLENGES", "分析高电流密度下活性位点团聚与极化过电位痛点。"),
                ("界面构筑策略与制备路线", "SYNTHESIS & DESIGN", "构建多孔碳限域双原子催化剂并可控调控配位环境。"),
                ("谱学表征与电化学性能评价", "ELECTROCHEM & XPS", "联合 XPS 价态解析与 LSV/EIS 曲线定量评估催化活性。"),
                ("DFT 能垒与反应路径机理", "DFT MECHANISM", "揭示中间体吸附自由能优化及决速步能垒下降规律。"),
                ("长循环稳定性与产业化展望", "STABILITY & OUTLOOK", "验证千小时工况稳定性并评估放大工艺放大可行性。"),
            ],
        },
        sample_title="限域单原子双活性位点电催化二氧化碳还原",
        sample_outline="""# 氮掺杂多孔碳限域 Ni-Fe 双原子催化剂高效电还原 CO2 研究
## 1. 研究背景与催化痛点
传统过渡金属电极面临析氢副反应竞争严重及高过电位难题，法拉第效率受限。
## 2. 电化学性能综合评价
优化电极在 -0.7 V vs. RHE 下 CO 法拉第效率达 96.4%，Tafel 斜率降至 58 mV/dec，稳定运行 120 h。
## 3. 原位 XPS 与结构表征
高分辨 XPS 证实吡啶氮配位诱导电子离域，促进电荷向反应中间体快速转移。
## 4. DFT 自由能台阶与机理结论
第一性原理计算表明 *COOH 生成能垒由 1.18 eV 显著降至 0.42 eV，实现高选择性转化。""",
        keywords=(
            "催化剂", "电催化", "光催化", "电极", "电解水", "her", "oer", "orr", "co2rr",
            "锂离子电池", "钠离子", "钙钛矿", "固态电解质", "xps", "xrd", "tem", "sem", "xanes",
            "exafs", "dft", "第一性原理", "吸附能", "能带", "吉布斯自由能", "tafel", "过电位",
            "法拉第效率", "比容量", "循环伏安", "阻抗", "eis", "mof", "沸石", "纳米",
            "单原子", "合金", "膜分离", "材料科学", "化学工程",
        ),
        en_kicker="MATERIALS SCIENCE · CATALYSIS & SPECTROSCOPY",
        hero_title="先进材料表征与电化学工作台",
        hero_subtitle="专注 LSV/Tafel 电化学套图、XPS 分峰拟合、DFT 自由能台阶及电镜图谱多面板分割。",
        capability_pillars=(
            {"num": "01", "title": "电化学与 XPS 谱学", "desc": "原位分峰拟合、Tafel 斜率与法拉第效率 600 DPI 制图"},
            {"num": "02", "title": "DFT 能垒与晶体模型", "desc": "反应自由能垒台阶与高能态催化循环路径绘制"},
            {"num": "03", "title": "TEM/SEM 多面板切分", "desc": "智能拆解电镜形貌、Mapping 与 XRD 组合文献图"},
        ),
        primary_engines=("origin_plot", "vector_mech", "chemdraw_2d", "lit_split"),
        figure_panel_categories=("TEM/SEM 形貌", "XPS/XRD 谱学", "电化学曲线", "DFT 自由能图", "三维晶体界面", "反应机理循环"),
        layout_labels={"lit_overview_dual_card": "双体系表征对比", "mechanism_3col_flow": "三栏构效解析"},
        quick_compounds=(
            {"name": "吡啶氮配位单元", "smiles": "c1ccncc1"},
            {"name": "对苯二甲酸配体", "smiles": "O=C(O)c1ccc(C(=O)O)cc1"},
            {"name": "PEDOT 单体", "smiles": "c1csc2OCCOc12"},
        ),
    ),
    DisciplineId.cs_engineering.value: DisciplineProfile(
        id=DisciplineId.cs_engineering,
        name="计算机、AI 与工科",
        short_name="计算机AI",
        monogram="AI",
        description="大模型多模态架构、计算机视觉检测、消融实验与系统基准评测",
        default_affiliation="计算机科学与人工智能学院实验室",
        cover_tagline="智能算法架构与系统评测工作台",
        default_palette_id="science",
        supports_molecules=False,
        recommended_origin_presets=[
            "cs_ablation_bar",
            "cs_roc_curve",
            "cs_confusion_matrix",
            "benchmark_scatter",
        ],
        recommended_mech_modes=[
            "cs_system_architecture",
            "roadmap_4stage",
            "gap_quadrant",
            "sunburst_pathway",
        ],
        panel_labels={
            "lit_overview": "算法范式演进与 SOTA 基准对比",
            "mech_left": "核心模块与张量流交互设计",
            "bg_mid": "02 架构创新与算法机理",
            "bg_tag_r": "基准测试增益",
            "quad_right": "架构流程图与消融评测",
            "quad_fallback_2": {"heading": "跨模态特征对齐", "body": "设计轻量化交叉注意力融合模块降低长序列计算复杂度。"},
            "tri_fallback_1": ("端到端架构重构", "兼顾高表征精度与低显存占用的线性复杂度推理管线。"),
            "major_label": "人工智能",
            "en_subs": [
                "Problem & Bottleneck",
                "Model Architecture",
                "Ablation & Benchmarks",
                "Deployment & Future",
                "Methodology Pipeline",
                "System Evaluation",
            ],
            "canonical_topics": [
                ("任务背景与既有算法瓶颈", "PROBLEM & BOTTLENECK", "剖析现有多模态模型长尾泛化弱与推理延迟高的瓶颈。"),
                ("端到端网络架构与核心创新", "MODEL ARCHITECTURE", "提出跨模态对齐编码器与分层稀疏注意力融合框架。"),
                ("基准评测与模块消融实验", "ABLATION & BENCHMARK", "系统对比 SOTA 基线与各创新组件的渐进精度增益。"),
                ("判别鲁棒性与误差矩阵分析", "ROC & CONFUSION MATRIX", "评估长尾类别召回率、AUC 与真实场景推理吞吐。"),
                ("工程部署与开放场景展望", "DEPLOYMENT & OUTLOOK", "完成端侧量化加速验证并规划多源异构协同演进。"),
            ],
        },
        sample_title="面向长尾场景的多模态稀疏注意力感知架构",
        sample_outline="""# 基于跨模态稀疏注意力的工业多源感知与异常检测框架
## 1. 任务背景与现存瓶颈
传统 Transformer 全局注意力复杂度随序列呈平方增长，难以满足实时 60 FPS 边缘检测需求。
## 2. 端到端系统架构设计
采用双流特征编码与残差跨模态注意力融合模块，显存占用降低 48%，推理延迟降至 11.4 ms。
## 3. 消融实验与 SOTA 性能对比
公开基准测试中 Accuracy 达到 94.6%，F1-Score 达 92.8%，mAP 较最优基线提升 4.3 个百分点。
## 4. ROC 判别与混淆矩阵验证
多类别 AUROC 达到 0.962，关键缺陷召回显著改善，已在产线完成轻量化部署验证。""",
        keywords=(
            "深度学习", "机器学习", "人工智能", "大模型", "llm", "transformer", "attention",
            "注意力机制", "神经网络", "cnn", "gnn", "强化学习", "多模态", "目标检测", "图像分割",
            "知识图谱", "消融实验", "ablation", "baseline", "sota", "accuracy", "f1-score", "map",
            "auc", "auroc", "roc", "混淆矩阵", "准确率", "召回率", "吞吐量", "延迟", "fps",
            "flops", "显卡", "算力", "联邦学习", "边缘计算", "机器人", "控制系统", "计算机",
        ),
        en_kicker="COMPUTER SCIENCE · AI ARCHITECTURES & BENCHMARKS",
        hero_title="计算机与人工智能架构评测台",
        hero_subtitle="支持模块级系统架构图、渐进消融对比柱图、ROC/混淆矩阵及顶会论文组合图裁切。",
        capability_pillars=(
            {"num": "01", "title": "系统与网络架构图", "desc": "编码器-融合块-残差跳连-损失函数全矢量节点"},
            {"num": "02", "title": "消融与 ROC 混淆矩阵", "desc": "Baseline 至 Full 模型精度递进与 AUROC 对比"},
            {"num": "03", "title": "顶会定量图自动拆图", "desc": "一键拆切 CVPR/NeurIPS 多模型定性可视化对照图"},
        ),
        primary_engines=("origin_plot", "vector_mech", "lit_split"),
        figure_panel_categories=("模型架构图", "消融对比柱状图", "ROC/混淆矩阵", "实验指标", "架构对比", "定性可视化"),
        layout_labels={"lit_overview_dual_card": "架构与指标双栏", "mechanism_3col_flow": "三阶流水线设计"},
    ),
    DisciplineId.social_econ.value: DisciplineProfile(
        id=DisciplineId.social_econ,
        name="经管、人文社科与教育",
        short_name="经管社科",
        monogram="SS",
        description="双重差分准自然实验、结构方程模型(SEM)、中介调节效应与政策评估",
        default_affiliation="经济管理与公共政策学院研究中心",
        cover_tagline="实证研究框架与政策评估工作台",
        default_palette_id="cell",
        supports_molecules=False,
        recommended_origin_presets=[
            "social_coef_plot",
            "social_radar_profile",
            "nature_grouped_bar",
            "nature_step_drop_zoom",
        ],
        recommended_mech_modes=[
            "social_sem_framework",
            "gap_quadrant",
            "sunburst_pathway",
            "roadmap_4stage",
        ],
        panel_labels={
            "lit_overview": "理论演进脉络与实证研究边际贡献",
            "mech_left": "核心构念与假设传导路径",
            "bg_mid": "02 理论假说与识别策略",
            "bg_tag_r": "实证识别发现",
            "quad_right": "实证检验结果与核心弹性",
            "quad_fallback_2": {"heading": "因果识别与机制检验", "body": "采用双重差分与工具变量法剥离内生性偏误并检验中介路径。"},
            "tri_fallback_1": ("理论模型构建", "基于资源编排与制度理论提出三组可证伪竞争性假说。"),
            "major_label": "经管社科",
            "en_subs": [
                "Literature & Research Gap",
                "Theoretical Hypotheses",
                "Empirical Identification",
                "Policy Recommendations",
                "SEM & Mechanism Test",
                "Robustness Checks",
            ],
            "canonical_topics": [
                ("现实背景与理论研究缺口", "RESEARCH CONTEXT & GAP", "结合国家战略政策导向界定既有文献尚未解决的核心争论。"),
                ("理论框架与假设体系构建", "THEORETICAL FRAMEWORK", "构建自变量、中介变量与调节效应的多维结构方程模型。"),
                ("计量识别与平行趋势检验", "EMPIRICAL IDENTIFICATION", "利用 DID 事件研究法检验政策冲击前后的动态处理效应。"),
                ("异质性机制与维度雷达画像", "MECHANISM & HETEROGENEITY", "深入剖析区域禀赋、规模差异下的机制传导异质性。"),
                ("核心结论与公共政策启示", "POLICY IMPLICATIONS", "凝练边际学术贡献并提出分层精准施策建议。"),
            ],
        },
        sample_title="数字化转型对制造业全要素生产率的因果效应评估",
        sample_outline="""# 政策试点驱动下制造业数字化转型的全要素生产率因果识别
## 1. 现实背景与文献缺口
既有相关性研究难以解决选择性偏误，缺乏对中小制造企业动态传导路径的系统识别。
## 2. 理论假说与结构方程路径（SEM）
提出信息透明度提升（中介路径 H1）与制度环境保障（正向调节 H3）的双通道传导机制。
## 3. 双重差分与平行趋势动态检验
基于 2016-2025 年 1840 家上市公司面板数据，DID 回归系数显著为正（beta = 0.142，R2 = 0.684，p < 0.001）。
## 4. 异质性画像与政策启示
试点实施后创新产出与供应链韧性全面跃升，建议实施差异化算力补贴与分层治理。""",
        keywords=(
            "双重差分", "did", "倾向得分匹配", "psm", "工具变量", "面板数据", "回归系数",
            "结构方程", "sem", "中介效应", "调节效应", "问卷调查", "信度", "效度", "样本量",
            "全要素生产率", "tfp", "上市公司", "政策试点", "平行趋势", "稳健性检验", "异质性",
            "公共政策", "教育干预", "课堂实验", "经济学", "管理学", "社会学", "传播学", "法学",
            "心理学", "人文社科", "r2", "显著性",
        ),
        en_kicker="ECONOMICS & SOCIAL SCIENCES · EMPIRICAL CAUSALITY",
        hero_title="经管社科实证因果与模型汇报台",
        hero_subtitle="内置结构方程 SEM 路径模型、DID 动态事件研究系数图、多维雷达画像与文献图裁切。",
        capability_pillars=(
            {"num": "01", "title": "SEM 中介调节路径图", "desc": "实时编辑自变量 X、中介 M、调节 W 与固定效应脚注"},
            {"num": "02", "title": "DID 动态平行趋势图", "desc": "政策冲击前 95% 置信区间零检验与动态处理效应"},
            {"num": "03", "title": "多维异质性雷达画像", "desc": "原生可编辑雷达图展示分组治理成效与政策弹性"},
        ),
        primary_engines=("origin_plot", "vector_mech", "lit_split"),
        figure_panel_categories=("SEM 路径模型", "DID 系数分布图", "多维雷达画像", "理论框架图", "回归系数表", "定量图表"),
        layout_labels={"lit_overview_dual_card": "理论与实证双栏", "mechanism_3col_flow": "三阶传导机制"},
    ),
}


def get_discipline(discipline_id: Optional[str | DisciplineId]) -> DisciplineProfile:
    key = discipline_id.value if isinstance(discipline_id, DisciplineId) else str(discipline_id or "").strip().lower()
    return DISCIPLINES.get(key, DISCIPLINES[DisciplineId.chem_pharma.value])


def list_disciplines() -> List[Dict[str, Any]]:
    ordered = (
        DisciplineId.chem_pharma.value,
        DisciplineId.bio_life.value,
        DisciplineId.clinical_med.value,
        DisciplineId.materials_energy.value,
        DisciplineId.cs_engineering.value,
        DisciplineId.social_econ.value,
    )
    return [DISCIPLINES[k].to_dict() for k in ordered]


def detect_discipline(
    text: str,
    title: str = "",
    detected_smiles: Optional[Sequence[str]] = None,
) -> DisciplineId:
    """Heuristically score text against the 6 disciplines; defaults safely to chem_pharma on tie/empty."""
    hay = f"{title or ''}\n{text or ''}".lower()
    if not hay.strip() and not detected_smiles:
        return DisciplineId.chem_pharma

    scores: Dict[str, float] = {k: 0.0 for k in DISCIPLINES}
    if detected_smiles:
        scores[DisciplineId.chem_pharma.value] += 3.5 + min(len(detected_smiles), 3) * 1.5
    if "smiles:" in hay or "smiles：" in hay:
        scores[DisciplineId.chem_pharma.value] += 4.0

    for did, prof in DISCIPLINES.items():
        for kw in prof.keywords:
            if kw in hay:
                scores[did] += 2.0 if len(kw) >= 4 else 1.2

    best_id = DisciplineId.chem_pharma.value
    best_score = scores[best_id]
    for did, sc in scores.items():
        if sc > best_score:
            best_score = sc
            best_id = did
    return DisciplineId(best_id)


def resolve_discipline(
    requested: Optional[str | DisciplineId],
    text: str = "",
    title: str = "",
    detected_smiles: Optional[Sequence[str]] = None,
) -> DisciplineId:
    if isinstance(requested, DisciplineId):
        return requested
    raw = str(requested or "").strip().lower()
    if raw and raw != "auto" and raw in DISCIPLINES:
        return DisciplineId(raw)
    return detect_discipline(text=text, title=title, detected_smiles=detected_smiles)
