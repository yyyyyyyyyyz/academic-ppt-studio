"""Four-Paradigm Scientific Detector & Exclusive Component Router (Academic Studio v6.0).

Maps any research manuscript or headingless raw draft to one of 4 underlying scientific paradigms:
1. `life_med`  — 生命科学与医学 (dark fluorescence washer + scale bar preservation, violin/raincloud/4PL/ROC)
2. `chem_mat`  — 化学、药学与材料 (ChemDraw ACS 1996 native separated reaction scheme + condition-screening optimal-row table + EM scale bar)
3. `cs_eng`    — 计算、AI 与工程 (ELK/Graphviz native editable architecture diagram + SOTA bold/underline table)
4. `econ_soc`  — 经管与社科 (Empirical regression three-line table with (SE), stars, R²/FE + native mediation/moderation path diagram)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


PARADIGM_IDS = ("life_med", "chem_mat", "cs_eng", "econ_soc")
SCENE_IDS = ("proposal", "group_meeting", "defense", "paper_reading")

SCENE_CATALOG: List[Dict[str, str]] = [
    {
        "id": "proposal",
        "name": "开题报告",
        "en": "Thesis Proposal",
        "desc": "突出研究空白、科学假说、技术路线与阶段预期，严控非实测数据防线",
        "target_slides": "8",
    },
    {
        "id": "group_meeting",
        "name": "组会汇报",
        "en": "Lab Group Meeting",
        "desc": "聚焦本周实验进展、异常数据排查、对照组验证与下步优化计划",
        "target_slides": "6",
    },
    {
        "id": "defense",
        "name": "毕业答辩",
        "en": "Thesis Defense",
        "desc": "全流程证据链闭环、创新点量化锚定与答辩评委高危追问防御",
        "target_slides": "10",
    },
    {
        "id": "paper_reading",
        "name": "论文精读",
        "en": "Literature Seminar",
        "desc": "顶刊论文核心发现拆解、方法论亮点对比、原图高清洗图与批判启发",
        "target_slides": "7",
    },
]


@dataclass(frozen=True)
class ParadigmProfile:
    id: str
    name: str
    short_name: str
    monogram: str
    tagline: str
    default_palette_id: str
    default_template_id: str
    exclusive_component: str
    exclusive_component_label: str
    preferred_charts: Tuple[str, ...]
    reviewer_focus: Tuple[str, ...]
    reviewer_qa_templates: Tuple[Tuple[str, str], ...]
    legacy_discipline_id: str
    keywords: Tuple[str, ...]


PARADIGM_PROFILES: Dict[str, ParadigmProfile] = {
    "life_med": ParadigmProfile(
        id="life_med",
        name="生命科学与医学",
        short_name="生医范式",
        monogram="Bio",
        tagline="暗底荧光洗图保比例尺 · 显著性散点 / 雨云 / 4PL 剂量效应",
        default_palette_id="custom_3A5B56_7E9E97",
        default_template_id="modular_defense",
        exclusive_component="fluorescence_scalebar_washer",
        exclusive_component_label="暗底荧光增强 & Scale bar 严保通道",
        preferred_charts=("bar_swarm_sig", "raincloud_plot", "violin_box", "dose_response_4pl", "heatmap_corr", "roc_auc"),
        reviewer_focus=("样本量 n 与生物学重复", "阴/阳性对照设置", "统计检验正态性与方差齐性前提", "体内外生理及临床转化意义"),
        reviewer_qa_templates=(
            (
                "本实验各分组的生物学重复样本量 n 与阴/阳性对照是否满足统计功效要求？是否预先检验了正态性与方差齐性？",
                "本研究所报告指标均基于独立生物学重复（n ≥ 3），在进入差异检验前由系统自动执行正态性与 Levene 方差齐性预检，按检验结果自动匹配 Welch t / ANOVA 或 Mann-Whitney / Kruskal-Wallis 非参数检验，并同步标注原始散点分布与效应量。",
            ),
            (
                "细胞或动物水平观察到的表型差异，如何排除脱靶效应并验证其生理/临床相关性？",
                "我们同时设置了空白溶剂对照、阳性参照与基因敲降/回补验证，并结合剂量-效应 4PL 曲线（IC50/EC50）及亚组一致性验证锁定主导通路，具体实验批次与病理切片细节已附于演讲备注与补充材料。",
            ),
        ),
        legacy_discipline_id="bio_life",
        keywords=(
            "细胞", "蛋白", "基因", "转录组", "单细胞", "rna", "dna", "pcr", "western", "免疫", "肿瘤", "小鼠",
            "患者", "临床", "队列", "生存", "kaplan", "荧光", "共聚焦", "切片", "病理", "通路", "凋亡", "自噬",
            "ic50", "ec50", "elisa", "流式", "抗体", "微环境", "肠道菌群", "cell", "gene", "protein", "tumor",
            "patient", "clinical", "cohort", "survival", "fluorescence", "microscopy", "assay", "in vivo", "in vitro",
            "cd8", "pd-1", "crispr", "mrna", "biomarker", "pfs", "os", "hazard ratio", "roc", "auc",
        ),
    ),
    "chem_mat": ParadigmProfile(
        id="chem_mat",
        name="化学、药学与材料",
        short_name="化材范式",
        monogram="Chem",
        tagline="ChemDraw ACS 1996 原生可拆反应式 · 条件筛选三线表 · 电镜比例尺严保",
        default_palette_id="custom_2E475D_7D96A8",
        default_template_id="editorial_precision",
        exclusive_component="chemdraw_acs1996_reaction",
        exclusive_component_label="ChemDraw ACS 1996 原生分子与反应式引擎",
        preferred_charts=("line_error_band", "dual_y_axis", "bar_swarm_sig", "grouped_bar", "heatmap_corr", "pareto_scatter"),
        reviewer_focus=("空白对照与催化剂负载量", "底物普适性与官能团耐受性", "循环稳定性与失活机理", "多维表征证据闭环（XPS/TEM/DFT）"),
        reviewer_qa_templates=(
            (
                "最优反应或合成条件下，是否进行了无催化剂/无配体空白对照？体系在放大或循环测试后的稳定性如何？",
                "条件筛选三线表已明确列出空白对照与单因素剥离对照组，证实关键活性位点不可或缺；长循环稳定性与反应后回收表征证实结构与活性保持率均达到预期阈值，具体表征谱图见备份页。",
            ),
            (
                "所提出的催化/构效机理是否有原位表征或理论计算（如 DFT / KIE）的直接证据闭环支撑？",
                "我们综合动力学曲线误差带、控制实验捕获中间体及界面表征数据构建了完整证据链，排除了纯热效应或均相浸出假象，并在反应式与备注中标明了关键决速步能量变化。",
            ),
        ),
        legacy_discipline_id="chem_pharma",
        keywords=(
            "催化", "配体", "底物", "产率", "选择性", "收率", "溶剂", "偶联", "反应", "分子", "药物", "抑制剂",
            "先导化合物", "构效关系", "药代", "生物利用度", "晶体", "晶格", "异质结", "电极", "电池", "容量",
            "过电位", "法拉第效率", "纳米", "介孔", "吸附", "表征", "sem", "tem", "xrd", "xps", "dft", "nmr",
            "hplc", "ms", "smiles", "catalyst", "ligand", "yield", "selectivity", "substrate", "reaction",
            "heterojunction", "electrode", "battery", "nanoparticle", "synthesis", "compound", "adsorption", "faradaic",
        ),
    ),
    "cs_eng": ParadigmProfile(
        id="cs_eng",
        name="计算、AI 与工程",
        short_name="算工范式",
        monogram="AI",
        tagline="ELK/Graphviz 原生矢量架构图 · SOTA 顶会加粗下划线对标表 · 消融与帕累托前沿",
        default_palette_id="custom_465169_8F97AD",
        default_template_id="journal_2026_tabs",
        exclusive_component="elk_native_architecture",
        exclusive_component_label="ELK 原生可编辑矢量系统架构图编译器",
        preferred_charts=("grouped_bar", "pareto_scatter", "confusion_matrix", "roc_auc", "line_error_band", "radar_chart"),
        reviewer_focus=("消融实验充分性", "计算量 FLOPs 与显存/延迟开销", "跨数据集与长尾分布泛化能力", "失效边界与超参数敏感性"),
        reviewer_qa_templates=(
            (
                "相比现有 SOTA 基线，所提模块带来的精度增益是否以显著增加参数量、FLOPs 或推理延迟为代价？",
                "我们在 SOTA 对标表与帕累托前沿图中同步汇报了主指标与延迟/显存开销；在同预算约束下本方法仍保持显著优势，且关键加速来源于稀疏门控与结构重参数化，而非单纯堆叠参数。",
            ),
            (
                "各子模块的消融实验是否覆盖了相互作用项？在分布外（OOD）或低资源场景下的失效边界是什么？",
                "消融对照已逐项剥离核心组件并给出显著性验证，同时在跨基准零样本迁移测试中验证了稳健性；针对极端噪声与长尾输入场景的失效案例分析及改进方案已整理在备注中。",
            ),
        ),
        legacy_discipline_id="cs_engineering",
        keywords=(
            "模型", "算法", "神经网络", "深度学习", "大模型", "transformer", "llm", "注意力", "消融", "基线",
            "sota", "精度", "准确率", "召回率", "f1", "map", "延迟", "吞吐", "显存", "参数量", "flops",
            "推理", "训练", "微调", "多模态", "图网络", "强化学习", "控制器", "仿真", "传感器", "芯片",
            "benchmark", "ablation", "accuracy", "latency", "throughput", "gpu", "neural", "architecture",
            "dataset", "token", "embedding", "attention", "diffusion", "retrieval", "agent", "robotics",
        ),
    ),
    "econ_soc": ParadigmProfile(
        id="econ_soc",
        name="经管与社科",
        short_name="社科范式",
        monogram="Soc",
        tagline="实证回归三线表 (SE/星号/R²/FE) · 原生中介/调节路径图 · 系数森林与平行趋势",
        default_palette_id="custom_7A4A48_B08A7E",
        default_template_id="executive_minimal",
        exclusive_component="empirical_regression_and_path",
        exclusive_component_label="实证回归三线表 & 原生中介/调节路径图引擎",
        preferred_charts=("coef_forest", "parallel_trends", "heatmap_corr", "dumbbell_plot", "lollipop_plot", "regression_ci"),
        reviewer_focus=("内生性与因果识别策略（IV/DID/RDD）", "样本选择偏差与测量误差", "稳健性检验与安慰剂测试", "机制检验与群体异质性"),
        reviewer_qa_templates=(
            (
                "核心回归结果是否存在遗漏变量或双向因果导致的内生性偏误？工具变量或准自然实验的排他性约束如何论证？",
                "我们采用了多期双重差分结合事前平行趋势检验，并辅以安慰剂随机抽样、工具变量两阶段估计（2SLS）与倾向得分匹配（PSM-DID）进行多重稳健性交叉验证，主效应符号与显著性保持高度一致。",
            ),
            (
                "样本覆盖周期与口径是否存在选择偏差？政策/管理冲击在不同规模或区域样本中的异质性传导机制是什么？",
                "实证表已控制个体、时间与行业多维固定效应及聚类稳健标准误；中介与调节路径图进一步拆解了主导传导渠道与分组异质性，排除单一子样本驱动结果的可能。",
            ),
        ),
        legacy_discipline_id="social_econ",
        keywords=(
            "回归", "实证", "面板数据", "双重差分", "did", "固定效应", "工具变量", "内生性", "稳健性", "安慰剂",
            "异质性", "中介效应", "调节效应", "结构方程", "sem", "问卷", "量表", "企业", "政策", "全要素生产率",
            "tfp", "经济增长", "金融", "治理", "社会", "教育", "消费者", "供应链", "标准误", "显著性",
            "regression", "panel", "fixed effects", "endogeneity", "instrumental", "mediation", "moderation",
            "policy", "firm", "productivity", "survey", "econometric", "difference-in-differences", "heterogeneity",
        ),
    ),
}


def get_paradigm(paradigm_id: Optional[str]) -> ParadigmProfile:
    key = (paradigm_id or "").strip().lower()
    if key in PARADIGM_PROFILES:
        return PARADIGM_PROFILES[key]
    # Seamless mapping from legacy 6-discipline IDs
    legacy_map = {
        "bio_life": "life_med",
        "clinical_med": "life_med",
        "chem_pharma": "chem_mat",
        "materials_energy": "chem_mat",
        "cs_engineering": "cs_eng",
        "social_econ": "econ_soc",
    }
    return PARADIGM_PROFILES[legacy_map.get(key, "cs_eng")]


def normalize_scene(scene: Optional[str]) -> str:
    raw = (scene or "").strip().lower()
    if raw in SCENE_IDS:
        return raw
    alias = {
        "midterm": "group_meeting",
        "literature_review": "paper_reading",
        "开题报告": "proposal",
        "组会汇报": "group_meeting",
        "毕业答辩": "defense",
        "论文精读": "paper_reading",
    }
    return alias.get(raw, "defense")


def detect_paradigm(
    text: str,
    *,
    title: str = "",
    detected_smiles: Optional[List[str]] = None,
    table_headers: Optional[List[str]] = None,
    override: Optional[str] = None,
) -> Tuple[ParadigmProfile, Dict[str, float]]:
    """Auto-detect scientific paradigm from manuscript text, title, SMILES & table headers."""
    if override and override.strip().lower() in PARADIGM_PROFILES:
        prof = PARADIGM_PROFILES[override.strip().lower()]
        return prof, {pid: (1.0 if pid == prof.id else 0.0) for pid in PARADIGM_IDS}

    haystack = " ".join([title or "", text or "", " ".join(table_headers or [])]).lower()
    scores: Dict[str, float] = {pid: 0.0 for pid in PARADIGM_IDS}

    for pid, prof in PARADIGM_PROFILES.items():
        for kw in prof.keywords:
            if kw in haystack:
                weight = 2.2 if kw in (title or "").lower() else 1.0
                scores[pid] += weight

    if detected_smiles:
        scores["chem_mat"] += 6.0 * min(len(detected_smiles), 3)

    best_id = max(PARADIGM_IDS, key=lambda pid: scores[pid])
    if scores[best_id] <= 0.0:
        best_id = "cs_eng"

    total = sum(scores.values()) or 1.0
    confidence = {pid: round(scores[pid] / total, 3) for pid in PARADIGM_IDS}
    return PARADIGM_PROFILES[best_id], confidence


def list_paradigms_payload() -> List[Dict[str, object]]:
    out: List[Dict[str, object]] = []
    for pid in PARADIGM_IDS:
        p = PARADIGM_PROFILES[pid]
        out.append(
            {
                "id": p.id,
                "name": p.name,
                "short_name": p.short_name,
                "monogram": p.monogram,
                "tagline": p.tagline,
                "default_palette_id": p.default_palette_id,
                "default_template_id": p.default_template_id,
                "exclusive_component": p.exclusive_component,
                "exclusive_component_label": p.exclusive_component_label,
                "preferred_charts": list(p.preferred_charts),
                "reviewer_focus": list(p.reviewer_focus),
                "legacy_discipline_id": p.legacy_discipline_id,
            }
        )
    return out
