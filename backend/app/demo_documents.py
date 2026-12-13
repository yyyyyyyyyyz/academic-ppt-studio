"""1:1 Original Synthetic 20-Page Demo Documents for Template Packs 01–08.

Compliance & Copyright Guarantees:
1. Every document is 100% original fictional synthetic research / business content (`is_synthetic_demo=True`).
2. Zero real university names, zero third-party trademarks, and zero fabricated personal names
   (01–05 use `XX` / `XX 教授`; 06–08 use department/team placeholders).
3. Every slide uses restrained editorial density (<= 2 micro-points per card) and genuine backend
   quantitative/mechanism visual specs (`origin_engine`, `vector_mech`, `chemdraw_rdkit`).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from .schemas.deck_spec import LayoutId, ScenarioType, TemplatePackId


@dataclass(frozen=True)
class DemoPartMeta:
    part_no: str
    zh: str
    en: str
    nav_tab: str
    content_count: int


@dataclass(frozen=True)
class DemoContentSlideSpec:
    section_name: str
    eyebrow: str
    title: str
    takeaway: str
    layout_id: LayoutId
    insights: Tuple[Tuple[str, str, str], ...] = ()
    kpis: Tuple[Tuple[str, str, str], ...] = ()
    badge: str = "核心要点"
    highlight: str = ""
    fig_kind: Optional[str] = None          # "origin" | "mech" | "chem2d" | None
    fig_param: Optional[str] = None         # preset / mech_mode / SMILES
    fig_data: Optional[Dict[str, Any]] = None
    fig_caption: Optional[str] = None
    table_headers: Optional[Tuple[str, ...]] = None
    table_rows: Optional[Tuple[Tuple[str, ...], ...]] = None
    table_caption: Optional[str] = None
    highlight_best: bool = False
    mermaid_code: Optional[str] = None
    icon_tokens: Tuple[str, ...] = ()
    diagram_data: Dict[str, Any] = field(default_factory=dict)
    extra_figs: Tuple[Tuple[str, str, Optional[Dict[str, Any]], str], ...] = ()


@dataclass(frozen=True)
class SyntheticDemoDocument:
    doc_id: str
    template_pack_id: TemplatePackId
    domain_tag: str
    deck_title: str
    deck_subtitle: str
    author: str
    advisor: str
    affiliation: str
    monogram: str
    major_label: str
    discipline: str
    scenario: ScenarioType
    parts: Tuple[DemoPartMeta, DemoPartMeta, DemoPartMeta, DemoPartMeta]
    slides: Tuple[DemoContentSlideSpec, ...]
    closing_title: str
    closing_subtitle: str
    is_synthetic_demo: bool = True
    date_str: str = "2026 年 12 月"


# ---------------------------------------------------------------------------
# Classic 01–05 Dedicated 20-Page Original Demo Documents (13 content layouts each)
# Preserves s4=nature_grouped_bar & s6=kinetics_spline for visual parity tests
# ---------------------------------------------------------------------------

_PACK01_DOC = SyntheticDemoDocument(
    doc_id="demo_01_edge_multimodal",
    template_pack_id=TemplatePackId.editorial_precision,
    domain_tag="研究生学位答辩",
    deck_title="面向边缘端的多模态轻量化推理框架研究",
    deck_subtitle="MULTI-MODAL EDGE INFERENCE · SPARSE ROUTING & QUANTIZATION",
    author="XX",
    advisor="XX 教授",
    affiliation="星海计算与智能研究所",
    monogram="XHI",
    major_label="人工智能与嵌入式系统",
    discipline="general",
    scenario=ScenarioType.defense,
    parts=(
        DemoPartMeta("01", "边缘推理瓶颈与立题", "BACKGROUND & BOTTLENECK", "研究背景", 3),
        DemoPartMeta("02", "轻量化融合框架设计", "SPARSE ROUTING ARCHITECTURE", "框架设计", 3),
        DemoPartMeta("03", "跨基准实验与消融验证", "QUANTITATIVE BENCHMARKS", "实验验证", 4),
        DemoPartMeta("04", "总结展望与工作计划", "SUMMARY & TIMELINE", "总结计划", 3),
    ),
    slides=(
        # Part 1 (s4, s5, s6)
        DemoContentSlideSpec(
            section_name="1.1 端侧算力约束与推理延迟瓶颈",
            eyebrow="PART 01 · EDGE BOTTLENECK",
            title="1.1 端侧算力约束与推理延迟瓶颈",
            takeaway="传统多模态大模型参数量大、访存带宽受限，端侧首字延迟难以满足实时交互需求",
            layout_id=LayoutId.pdf_summary_left2_rightfig,
            insights=(
                ("显存与带宽墙", "稠密自注意力在 4K 上下文占满端侧共享显存\n访存延迟占比超 62%，成为边缘部署主要瓶颈", "显存瓶颈"),
                ("异构分支冗余", "视觉与文本编码器静态全量计算，空载算力浪费高\n缺少按输入复杂度触发的动态早退门控", "动态稀疏"),
                ("端侧性能落差", "主流基线在 8W 功耗下帧率仅 6.4 FPS，本方案显著抬升", "6.4 FPS"),
            ),
            kpis=(("端侧延迟降幅", "-58.4%", "s1"), ("显存占用", "1.42 GB", "s2")),
            fig_kind="origin",
            fig_param="nature_grouped_bar",
            fig_data={
                "categories": ["2B", "4B", "7B", "13B"],
                "series": [
                    {"name": "Dense Baseline", "values": [48.2, 76.5, 128.4, 214.0], "errors": [2.4, 3.8, 5.2, 8.6]},
                    {"name": "LiteEdge (Ours)", "values": [19.8, 31.2, 53.4, 88.6], "errors": [1.1, 1.8, 2.6, 4.1]},
                ],
                "ylabel": "Edge Latency (ms)",
            },
            fig_caption="Fig. 4  不同参数量模型在边缘设备上的端到端延迟对比",
        ),
        DemoContentSlideSpec(
            section_name="1.2 现有轻量化路线比较与切入点",
            eyebrow="PART 01 · LITERATURE CONTRAST",
            title="1.2 现有轻量化路线比较与切入点",
            takeaway="单纯后训练量化易损伤跨模态细粒度对齐，需将结构化剪枝与稀疏门控联合优化",
            layout_id=LayoutId.pdf_butterfly_vs,
            insights=(
                ("静态剪枝局限", "固定通道裁撤损失高分辨率语义纹理\n难适配复杂多变场景", "精度损耗"),
                ("全量微调成本", "端侧设备算力受限，重训练迭代开销高\n异构芯片迁移性弱", "迁移困难"),
                ("后训练量化漂移", "INT4 极低比特下注意力激活值异常放大\n跨模态召回明显下滑", "激活离群"),
                ("令牌自适应路由", "基于信息熵动态筛除冗余背景视觉令牌\n保留关键语义区域", "令牌稀疏"),
                ("硬件感知重排", "混合粒度分组量化消除离群通道误差\n对齐端侧张量核心", "W4A8 对齐"),
                ("端云协同兜底", "低置信度样本触发毫秒级特征蒸馏校验\n兼顾速度与可靠性", "鲁棒闭环"),
            ),
            kpis=(("传统\n压缩", "旧方案", "s1"), ("联合\n轻量化", "新方案", "s2")),
        ),
        DemoContentSlideSpec(
            section_name="1.3 研究目标与三项核心科学问题",
            eyebrow="PART 01 · OBJECTIVES",
            title="1.3 研究目标与三项核心科学问题",
            takeaway="围绕令牌稀疏压缩、跨模态精度保持与端侧低功耗调度构建三级研究目标",
            layout_id=LayoutId.pdf_dual_header_fig_cards,
            insights=(
                ("表征压缩边界", "探索视觉-文本互信息约束下的最小令牌子集\n确保 60% 剪枝率下关键语义零丢失", "互信息筛选"),
                ("端侧调度收敛", "构建算子融合与 KV 缓存动态换出策略\n将首字响应稳定控制在 45ms 以内", "KV 缓存压缩"),
                ("阶段一：稀疏路由", "完成跨模态门控模块训练与验证", "计算降幅"),
                ("阶段二：算子部署", "完成异构端侧编译与 8W 实测闭环", "功耗达标"),
            ),
            kpis=(("-60%", "计算量压缩", "s1"), ("< 45ms", "首字延迟", "s2"), ("93.4%", "精度保持", "s3")),
            fig_kind="origin",
            fig_param="kinetics_spline",
            fig_data={
                "x": [0, 15, 30, 45, 60, 75, 90],
                "series": [
                    {"name": "LiteEdge-W4A8", "y": [62.1, 79.4, 87.2, 91.5, 93.1, 93.4, 93.4], "marker": "o", "hollow": False},
                    {"name": "Uniform Prune", "y": [58.0, 71.2, 78.6, 82.4, 84.1, 84.8, 85.0], "marker": "s", "hollow": True},
                    {"name": "Static INT4", "y": [54.2, 65.8, 72.0, 75.6, 77.2, 77.9, 78.1], "marker": "^", "hollow": True},
                ],
                "xlabel": "Token Retention Ratio (%)",
                "ylabel": "Task Accuracy (%)",
                "peak_note": "93.4% @ 60% tokens",
            },
            fig_caption="Fig. 6  不同令牌保留比例下的任务精度收敛轨迹",
        ),
        # Part 2 (s8, s9, s10)
        DemoContentSlideSpec(
            section_name="2.1 整体系统架构与分级协同",
            eyebrow="PART 02 · ARCHITECTURE",
            title="2.1 整体系统架构与分级协同",
            takeaway="通过轻量前哨路由器解耦简单样本与复杂推理，实现端侧吞吐成倍提升",
            layout_id=LayoutId.pdf_donut_3sector_right,
            insights=(
                ("前哨令牌路由", "0.8ms 内估计图文样本复杂度分布\n高置信简单样本跳过深层跨模态解码", "动态早退"),
                ("结构化混合精度", "按通道灵敏度分配 INT4 / INT8 比特宽\n峰值内存压缩至 1.42 GB", "灵敏度量化"),
                ("流式状态回收", "分块重排注意力键值缓存降低碎片\n支持长对话连续稳态推理", "流式缓存"),
                ("三模块协同形成端侧高精度、低功耗推理流水线，满足 8W 热约束。", "系统闭环"),
            ),
        ),
        DemoContentSlideSpec(
            section_name="2.2 四重协同设计原则与拓扑映射",
            eyebrow="PART 02 · CO-DESIGN",
            title="2.2 四重协同设计原则与拓扑映射",
            takeaway="将算法稀疏度与硬件片上缓存行大小对齐，避免不规则稀疏带来的调度惩罚",
            layout_id=LayoutId.quadrant_2x2_matrix,
            insights=(
                ("块级结构稀疏", "按 16×16 计算瓦片对齐权重掩码\n充分激发张量单元硬件利用率", "硬件友好"),
                ("离群值平滑迁移", "等价尺度缩放平衡激活值与权重动态范围\n无痛适配低比特整型核", "动态范围"),
                ("跨模态知识蒸馏", "师生网络同步对齐中间层注意力热图\n小模型保留 96% 教师推理能力", "注意力蒸馏"),
                ("热节流自适应", "实时监测芯片温度自动切换稀疏档位\n长时运行不降频不卡顿", "热管理"),
            ),
        ),
        DemoContentSlideSpec(
            section_name="2.3 跨模态稀疏融合引擎细节",
            eyebrow="PART 02 · SPARSE ENGINE",
            title="2.3 跨模态稀疏融合引擎细节",
            takeaway="引入双向交叉注意力压缩瓶颈，将计算复杂度由平方级压降至线性分段水平",
            layout_id=LayoutId.pdf_banner_dualfig_bottom,
            insights=(
                ("双路语义压缩瓶颈", "32 枚潜变量查询令牌汇聚全图关键区域\n跨模态交互开销降低 74%", "潜在瓶颈"),
                ("残差校验旁路", "保留浅层直连通路防止细节丢失\n在文档理解任务保持高精度", "残差校验"),
            ),
            fig_kind="mech",
            fig_param="cs_system_architecture",
            fig_data={
                "input_a": "Sparse Visual\nTokens V",
                "input_b": "Instruction\nQueries T",
                "core_title": "LiteEdge Sparse Fusion Core",
                "fusion_block": "Latent Cross-Modal\nBottleneck",
                "head": "Edge Output\n93.4% Acc",
                "loss": "Entropy +\nDistill Loss",
            },
            mermaid_code="flowchart LR\nA[Visual Tokens]-->C[Sparse Router]\nB[Text Tokens]-->C\nC-->D[Latent Fusion]\nD-->E[Edge Output]",
        ),
        # Part 3 (s12, s13, s14, s15)
        DemoContentSlideSpec(
            section_name="3.1 跨基准定量对比与精度验证",
            eyebrow="PART 03 · BENCHMARKS",
            title="3.1 跨基准定量对比与精度验证",
            takeaway="在四项公开视觉问答与端侧文档评测集中均实现更优精度-延迟权衡",
            layout_id=LayoutId.pdf_center_fig_dual_wings,
            insights=(
                ("综合精度保持", "以 38% 浮点计算量取得 93.4% 综合分\n显著优于传统剪枝基准", "精度领先"),
                ("低方差稳定性", "多随机种子复现标准差低于 0.3%\n长尾输入稳态输出", "高稳定"),
                ("长文档表现突出", "细粒度表格解析准确率提升 6.8pp\n满足日常图文问答需求", "细节保留"),
                ("跨芯片一致收益", "在三种桌面与移动端 NPU 均提速 2.4 倍\n具备通用部署价值", "通用提速"),
            ),
            fig_kind="origin",
            fig_param="cs_roc_curve",
            fig_data={
                "labels": [
                    "LiteEdge Full (AUC = 0.962)",
                    "Dense-INT8 (AUC = 0.928)",
                    "Uniform-Prune (AUC = 0.884)",
                    "Static-INT4 (AUC = 0.831)",
                ],
            },
            fig_caption="Fig. 12  跨基准置信判别 ROC 曲线对比",
        ),
        DemoContentSlideSpec(
            section_name="3.2 关键组件消融与延迟拆解",
            eyebrow="PART 03 · ABLATION",
            title="3.2 关键组件消融与延迟拆解",
            takeaway="逐步引入令牌路由、通道平滑与硬件调度后，推理误差与耗散持续下降",
            layout_id=LayoutId.pdf_left_hero_fig_right_3stack,
            insights=(
                ("动态路由贡献最大", "贡献 41% 的时延缩减且精度几乎无损\n验证了背景令牌冗余假设", "路由主效"),
                ("平滑缩放消除震荡", "W4A8 下解决激活峰值溢出问题\n挽回 4.2pp 准确率落差", "平滑增益"),
                ("算子融合降访存", "减少 54% 片外 DRAM 读写次数\n单次推理功耗压降至 5.1W", "融合减耗"),
            ),
            fig_kind="origin",
            fig_param="paired_gain_bar",
            fig_data={
                "categories": ["DocQA", "ChartVQA", "UI-Nav", "SciOCR"],
                "control": [78.4, 71.2, 74.6, 80.1],
                "this_work": [92.6, 89.4, 91.0, 94.2],
                "control_label": "Baseline-W4A8",
                "work_label": "LiteEdge (Ours)",
                "ylabel": "Task Score (%)",
            },
            fig_caption="Fig. 13  四类典型多模态任务准确率消融对照",
        ),
        DemoContentSlideSpec(
            section_name="3.3 主流压缩策略多维指标对照",
            eyebrow="PART 03 · COMPARISON TABLE",
            title="3.3 主流压缩策略多维指标对照",
            takeaway="三线表对照证实本框架在显存、延迟与任务均分上达到综合帕累托最优",
            layout_id=LayoutId.three_line_table,
            insights=(
                ("显存压缩优势", "相比 FP16 全精度模型减少 71% 内存占用\n单卡 4GB 内存即可常驻运行", "4GB 可用"),
                ("帕累托前沿突破", "在同等吞吐预算下综合得分高出次优方案 5.3 个百分点\n无明显短板", "前沿领先"),
                ("在真实边缘测试集上，LiteEdge 实现速度与精度的平衡最优。", "综合最优"),
            ),
            kpis=(("推理速度", "41.8 tok/s", "s1"), ("综合得分", "93.4%", "s2")),
            table_headers=("压缩方案", "显存 (GB)", "首字延迟 (ms)", "综合精度", "能效比"),
            table_rows=(
                ("FP16 稠密基线", "4.92", "128.4", "94.1%", "1.0x"),
                ("Static INT4", "1.64", "72.6", "83.1%", "1.7x"),
                ("SmoothQuant", "1.82", "64.2", "88.4%", "2.0x"),
                ("LiteEdge (Ours)", "1.42", "38.5", "93.4%", "2.8x"),
            ),
            table_caption="Table 1  边缘多模态主流压缩策略实测性能与显存占用对比",
            highlight_best=True,
            fig_kind="origin",
            fig_param="benchmark_scatter",
            fig_data={"xlabel": "Normalized Memory Footprint (GB)", "ylabel": "Composite Benchmark (%)", "seed": 101},
            fig_caption="Fig. 14  显存占用与综合精度帕累托前沿实测",
        ),
        DemoContentSlideSpec(
            section_name="3.4 三大核心创新点汇总",
            eyebrow="PART 03 · KEY INNOVATIONS",
            title="3.4 三大核心创新点汇总",
            takeaway="形成算法自适应稀疏、混合精度量化与硬件瓦片调度三位一体的创新体系",
            layout_id=LayoutId.pdf_tri_column_fig_cards,
            insights=(
                ("熵驱动早退路由", "细粒度识别语义稀疏区域\n计算负载自动下降 58%", "动态稀疏"),
                ("无偏平滑混合量化", "抑制跨模态激活离群峰\nINT4 推理近乎无损对齐", "平滑量化"),
                ("瓦片级缓存调度", "消除片外显存频繁换入\n边缘持续运行稳定不降频", "片上调度"),
                ("三位一体显著突破端侧部署约束", "创新闭环"),
            ),
            kpis=(("计算降幅", "-58.4%", "s1"), ("显存压缩", "1.42 GB", "s2"), ("吞吐提升", "2.6x", "s3")),
            fig_kind="origin",
            fig_param="nature_horizontal_ranked",
            fig_data={
                "labels": ["Static-INT4", "Prune-50", "SmoothQ", "Baseline-FP16", "LiteEdge"],
                "values": [76.2, 82.4, 86.9, 91.8, 93.4],
                "xlabel": "Composite Accuracy (%)",
            },
        ),
        # Part 4 (s17, s18, s19)
        DemoContentSlideSpec(
            section_name="4.1 极端边界压力测试与误差收敛",
            eyebrow="PART 04 · ROBUSTNESS",
            title="4.1 极端边界压力测试与误差收敛",
            takeaway="在低照度、高噪声与长上下文压力测试中，误差率逐步压降至 4.2% 以下",
            layout_id=LayoutId.fig_left_3step_chain,
            insights=(
                ("噪声鲁棒性验证", "高模糊文档样本识别错率由 18.6% 降至 4.2%\n满足真实办公环境需求", "误差收敛"),
                ("功耗热稳态曲线", "连续运行 60 分钟帧率波动小于 3.5%\n未触发系统温控降频", "热稳态"),
                ("安全回退保障", "置信度不足自动切换精校路径\n确保极端异常样本零误报", "安全兜底"),
            ),
            fig_kind="origin",
            fig_param="nature_step_drop_zoom",
            fig_data={
                "categories": ["Raw", "+Router", "+Smooth", "+Tile", "Opt A", "LiteEdge"],
                "values": [18.6, 12.4, 8.9, 6.2, 4.9, 4.2],
                "ylabel": "Error Rate (%)",
            },
            fig_caption="Fig. 17  逐项引入优化模块后的极端边界误差下降阶梯",
        ),
        DemoContentSlideSpec(
            section_name="4.2 后续研发与工程演进路线",
            eyebrow="PART 04 · ROADMAP MATRIX",
            title="4.2 后续研发与工程演进路线",
            takeaway="围绕模型蒸馏、多端编译与行业试点制定 2026–2028 年分阶段演进矩阵",
            layout_id=LayoutId.pdf_gantt_5yr_matrix,
            insights=(
                ("核心模型迭代", "扩展至音频与视频时序流模态", "多模态"),
                ("编译器后端适配", "补齐主流开源推理运行时插件", "编译插件"),
                ("开放评测基准集", "构建开源边缘多模态标准测试集", "基准开源"),
                ("行业场景验证", "完成端侧无网文档助理示范集成", "场景验证"),
            ),
            table_headers=("研究模块", "2026 H2", "2027 H1", "2027 H2", "2028 H1", "2028 H2"),
            table_rows=(
                ("模型内核", "模态扩展原型：接入音频与短时序特征", "-", "-", "-", "-"),
                ("运行时支持", "-", "算子插件：发布开源端侧推理加速包", "-", "-", "-"),
                ("评测体系", "-", "-", "标准测试集：开源万级多模态端侧基准", "-", "-"),
                ("示范集成", "-", "-", "-", "离线助理：完成跨端无网协同验证", "规模优化"),
            ),
        ),
        DemoContentSlideSpec(
            section_name="4.3 成果总结与下一阶段展望",
            eyebrow="PART 04 · OUTLOOK",
            title="4.3 成果总结与下一阶段展望",
            takeaway="形成算法—量化—编译器协同技术闭环，下一步向超低功耗端侧芯片拓展",
            layout_id=LayoutId.pdf_ascending_4step_timeline,
            insights=(
                ("核心突破", "验证熵驱动稀疏融合在端侧的高效性", "完成"),
                ("定量收益", "延迟下降 58.4% 且保持 93.4% 任务精度", "已验证"),
                ("工具开源", "整理可复现推理脚本与评测配置集", "推进中"),
                ("未来演进", "探索亚瓦级穿戴终端的持续视觉推理", "下一阶段"),
            ),
            kpis=(("已完成", "已完成", "s1"), ("已验证", "已验证", "s2"), ("推进中", "推进中", "s3"), ("2027+", "2027+", "s4")),
        ),
    ),
    closing_title="敬请各位专家批评指正",
    closing_subtitle="面向边缘端的多模态轻量化推理框架研究 · XX（星海计算与智能研究所）",
)


_PACK02_DOC = SyntheticDemoDocument(
    doc_id="demo_02_metabolite_sar",
    template_pack_id=TemplatePackId.modular_defense,
    domain_tag="医药开题报告",
    deck_title="靶向代谢通路的新型小分子抑制剂构效关系研究",
    deck_subtitle="METABOLIC PATHWAY INHIBITOR · SAR & LEAD OPTIMIZATION",
    author="XX",
    advisor="XX 教授",
    affiliation="清源转化药学研究院",
    monogram="QY",
    major_label="药物化学与化学生物学",
    discipline="chem_pharma",
    scenario=ScenarioType.defense,
    parts=(
        DemoPartMeta("01", "代谢靶点机制与先导问题", "TARGET RATIONALE & GAP", "立题依据", 3),
        DemoPartMeta("02", "骨架跃迁与构效设计策略", "SCAFFOLD & SAR DESIGN", "设计策略", 3),
        DemoPartMeta("03", "活性验证与成药性评估", "ACTIVITY & ADMET", "活性验证", 4),
        DemoPartMeta("04", "研究进度与论文预期", "MILESTONES & OUTLOOK", "研究计划", 3),
    ),
    slides=(
        # s4 (nature_grouped_bar)
        DemoContentSlideSpec(
            section_name="1.1 肿瘤代谢重编程关键节点与耐药缺口",
            eyebrow="PART 01 · METABOLIC TARGET",
            title="1.1 肿瘤代谢重编程关键节点与耐药缺口",
            takeaway="异常激活的谷氨酰胺酶代偿通路削弱现有单一疗法应答率，亟需高选择性变构抑制剂",
            layout_id=LayoutId.pdf_dual_header_fig_cards,
            insights=(
                ("临床耐药痛点", "现有靶向制剂在 12 周后出现代谢旁路代偿\n急需双重调控活性位点以延缓耐药", "耐药缺口"),
                ("选择性窗瓶颈", "早期竞争型抑制剂与同源激酶交叉结合高\n毒副反应限制有效给药剂量窗", "选择性提升"),
                ("靶标结合效率", "虚拟初筛命中率提升 2.4 倍", "14 nM"),
                ("体内暴露窗", "口服生物利用度预估超 52%", "52.4%"),
            ),
            kpis=(("14.2 nM", "目标 IC50", "s1"), ("68x", "亚型选择性", "s2"), ("52.4%", "预测口服 F", "s3")),
            fig_kind="origin",
            fig_param="nature_grouped_bar",
            fig_data={
                "categories": ["Lead-0", "Series A", "Series B", "QY-214"],
                "series": [
                    {"name": "Wild-Type (nM)", "values": [240.0, 125.0, 62.0, 14.2], "errors": [18.0, 11.0, 5.4, 1.3]},
                    {"name": "Mutant-Res (nM)", "values": [380.0, 168.0, 84.0, 19.6], "errors": [24.0, 14.0, 7.2, 1.8]},
                ],
                "ylabel": "Inhibition IC50 (nM)",
            },
            fig_caption="Fig. 4  各代候选化合物对野生型及耐药突变酶活的抑制效力",
        ),
        # s5 (butterfly)
        DemoContentSlideSpec(
            section_name="1.2 现有变构配体缺陷与构效破局方向",
            eyebrow="PART 01 · SAR RATIONALE",
            title="1.2 现有变构配体缺陷与构效破局方向",
            takeaway="通过引入极性氢键供体与刚性螺环骨架，同步打破溶解度低与血浆蛋白结合过高双瓶颈",
            layout_id=LayoutId.pdf_butterfly_vs,
            insights=(
                ("理化性质失衡", "初代二芳基脲类 LogP 过高（>4.8）\n水溶性低于 4 μg/mL 制约成药", "水溶性差"),
                ("微粒体快速代谢", "苄位亚甲基易被 CYP3A4 氧化失活\n肝微粒体半衰期不足 15 分钟", "代谢不稳定"),
                ("潜在 hERG 风险", "强碱性脂肪胺尾部引发心电通道阻滞\n安全边界需进一步拓宽", "安全隐患"),
                ("螺环刚性锁定", "引入氧杂螺环锁定优势活性构象\n减少熵损失并提升酶口亲和力", "构象锁定"),
                ("代谢软点封闭", "苄位氟代阻断氧化代谢通道\n显著延长体外半衰期至 78 分钟", "代谢封闭"),
                ("极性表面调控", "精准调节 TPSA 至 78 Å² 优化渗透\n平衡溶解度与膜通透双指标", "成药平衡"),
            ),
            kpis=(("初代\n配体", "旧骨架", "s1"), ("优化\n先导", "新骨架", "s2")),
        ),
        # s6 (kinetics_spline)
        DemoContentSlideSpec(
            section_name="1.3 代谢酶动力学抑制与时间依赖验证",
            eyebrow="PART 01 · KINETICS",
            title="1.3 代谢酶动力学抑制与时间依赖验证",
            takeaway="目标先导物呈可逆慢解离动力学特征，作用后底物消耗速率在 60 分钟内趋稳",
            layout_id=LayoutId.pdf_summary_left2_rightfig,
            insights=(
                ("慢解离驻留优势", "靶点解离半衰期 t1/2 延长至 48 分钟\n在低血药谷浓度下维持通路压制", "长效驻留"),
                ("无不可逆共价毒性", "透析洗脱实验证实酶活性完全可逆恢复\n避免脱靶半抗原免疫反应", "可逆安全"),
                ("拟合决定系数 R² 达 0.96，确认竞争-变构协同机制。", "动力学实证"),
            ),
            kpis=(("解离半衰期", "48 min", "s1"), ("抑制率", "94.6%", "s2")),
            fig_kind="origin",
            fig_param="kinetics_spline",
            fig_data={
                "x": [0, 10, 20, 30, 45, 60, 90, 120],
                "series": [
                    {"name": "QY-214 (50 nM)", "y": [0, 28, 56, 76, 89, 93, 95, 95], "marker": "o", "hollow": False},
                    {"name": "Lead-0 (50 nM)", "y": [0, 14, 29, 41, 51, 58, 63, 65], "marker": "s", "hollow": True},
                    {"name": "Vehicle", "y": [0, 4, 8, 11, 15, 17, 19, 20], "marker": "^", "hollow": True},
                ],
                "xlabel": "Incubation Time (min)",
                "ylabel": "Pathway Suppression (%)",
                "peak_note": "95% plateau @ 60m",
            },
            fig_caption="Fig. 6  目标化合物时间依赖性代谢通路抑制动力学曲线",
        ),
        # s8 (donut)
        DemoContentSlideSpec(
            section_name="2.1 三位一体分子优化目标体系",
            eyebrow="PART 02 · OPTIMIZATION",
            title="2.1 三位一体分子优化目标体系",
            takeaway="统筹效力跃升、理化成药窗与合成简捷性三大目标，锁定三轮迭代设计路径",
            layout_id=LayoutId.pdf_donut_3sector_right,
            insights=(
                ("铰链区氢键强化", "芳环杂氮替换形成双齿氢键锚定\n亲和力提升 17 倍且不增加分子量", "效力提升"),
                ("亲疏水平衡调节", "引入亲水性吗啉基调节 cLogP 至 2.7\n水溶性突破 65 μg/mL", "理化改善"),
                ("模块化四步合成", "钯催化偶联与手性拆分收率稳定\n百克级制备具备可行性", "工艺友好"),
                ("构建可快速衍生化的 24 枚骨架库，支撑系统的 3D-SAR 解析。", "系统骨架库"),
            ),
        ),
        # s9 (radial 4 corner)
        DemoContentSlideSpec(
            section_name="2.2 四大结构域构效调控网络",
            eyebrow="PART 02 · SAR MATRIX",
            title="2.2 四大结构域构效调控网络",
            takeaway="将目标分子拆分为 A/B/C/D 四个功能域开展正交取代扫描，精准识别药效团边界",
            layout_id=LayoutId.pdf_radial_4corner_ring,
            insights=(
                ("A 区：铰链结合核", "吡啶并嘧啶双环精准匹配氢键供受体\n保留必需芳香平面性", "必需药效团"),
                ("B 区：刚性连接臂", "间位环丙基替代柔性链锁定空间取向\n降低结合构象熵代价", "取向锁定"),
                ("C 区：疏水深腔尾", "三氟甲基吡啶填充疏水亚袋\n贡献关键范德华结合能", "深腔契合"),
                ("D 区：溶剂暴露端", "极性仲胺调节水溶与药代清除率\n兼顾低 hERG 通道抑制", "成药微调"),
            ),
        ),
        # s10 (center wings) -> RDKit 2D
        DemoContentSlideSpec(
            section_name="2.3 虚拟先导骨架设计（2D 结构）",
            eyebrow="PART 02 · SCAFFOLD 2D",
            title="2.3 虚拟先导骨架设计（2D 结构）",
            takeaway="通过骨架跃迁获得新型嘧啶胺衍生物，规避已知母核专利壁垒并优化分子量分布",
            layout_id=LayoutId.mechanism_3col_flow,
            insights=(
                ("分子量控制在 438", "符合类药五原则核心阈值要求\n配体效率 LE 达 0.42", "类药五原则"),
                ("杂原子密度适中", "共 4 个氢键受体与 2 个供体\n利于跨细胞膜被动扩散", "通透平衡"),
                ("无 PAINS 警示子结构", "通过反应性基团与泛分析干扰过滤\n确保生物筛查信号真实", "无 PAINS"),
            ),
            fig_kind="chem2d",
            fig_param="Cc1ccc(NC(=O)c2ccc(CN3CCN(C)CC3)cc2)cc1Nc4nccc(n4)c5cccnc5",
            extra_figs=(("chem3d", "Cc1ccc(NC(=O)c2ccc(CN3CCN(C)CC3)cc2)cc1Nc4nccc(n4)c5cccnc5", None, "QY-214 · Studio PBR 3D"),),
            fig_caption="Fig. 10  代表性虚拟先导骨架 2D 结构与 Studio PBR 3D 优势构象",
        ),
        # s11 (banner) -> bio signaling
        DemoContentSlideSpec(
            section_name="2.4 细胞代谢与凋亡信号传导闭环",
            eyebrow="PART 02 · PATHWAY",
            title="2.4 细胞代谢与凋亡信号传导闭环",
            takeaway="阻断下游天冬酰胺与 NADPH 补给流，诱发氧化应激并协同激活免疫原性死亡",
            layout_id=LayoutId.pdf_banner_dualfig_bottom,
            insights=(
                ("上游代谢轴切断", "抑制 α-酮戊二酸补回三羧酸循环\n下调细胞内还原型谷胱甘肽储备", "代谢阻断"),
                ("下游基因表达重编程", "干扰素刺激基因上调 3.1 倍\n增强免疫细胞识别敏感度", "微环境重塑"),
            ),
            fig_kind="mech",
            fig_param="bio_signaling_pathway",
            fig_data={
                "ligand": "QY-214\nAllosteric",
                "receptor": "Metabolic\nEnzyme",
                "kinase_1": "TCA Cycle\n& NADPH",
                "inhibitor": "Allosteric\nSite Lock",
                "kinase_2": "ROS Stress\nAxis",
                "tf": "ATF4 / CHOP\nActivation",
                "target_gene": "Apoptosis &\nISG Genes",
            },
        ),
        # s13 (left hero right 3stack) -> dose response
        DemoContentSlideSpec(
            section_name="3.1 细胞增殖抑制剂量-效应曲线验证",
            eyebrow="PART 03 · DOSE RESPONSE",
            title="3.1 细胞增殖抑制剂量-效应曲线验证",
            takeaway="4PL 拟合显示候选物 QY-214 呈陡峭 S 型剂量抑制曲线，对高表达株系活性突出",
            layout_id=LayoutId.pdf_left_hero_fig_right_3stack,
            insights=(
                ("半数抑制 EC50 低至 18 nM", "较初代先导分子效力提升 13 倍\n山坡斜率反映专一结合特性", "高活性"),
                ("正常上皮细胞安全窗宽", "在成纤维与正常上皮株系毒性低 60 倍\n展现优异治疗指数", "低毒窗"),
                ("联用低剂量化疗显增敏", "协同指数 CI = 0.48 呈现强协同效应\n具备联合用药探索价值", "联合增敏"),
            ),
            fig_kind="origin",
            fig_param="origin_dose_response",
            fig_caption="Fig. 13  代表性先导化合物 4PL 细胞增殖剂量-效应拟合",
        ),
        # s14 (bento_mosaic_grid) -> paired gain
        DemoContentSlideSpec(
            section_name="3.2 关键 ADMET 与体外微粒体稳态对比",
            eyebrow="PART 03 · ADMET",
            title="3.2 关键 ADMET 与体外微粒体稳态对比",
            takeaway="多物种肝微粒体代谢稳定性较前代显著提高，PAMPA 膜渗透系数落入理想区间",
            layout_id=LayoutId.bento_mosaic_grid,
            insights=(
                ("人源肝微粒体半衰期", "由 14.5 min 提升至 78.4 min\n内禀清除率降低 79%", "低清除率"),
                ("体外渗透与溶解协同", "pH 6.8 水溶性 65 μg/mL\n未发现 P-gp 外排泵强底物倾向", "低外排"),
                ("hERG 通道安全", "30 μM 下抑制率低于 12%", "> 30 μM"),
                ("CYP 酶抑制弱", "对主要亚型 IC50 均大于 25 μM", "低 DDI 风险"),
            ),
            kpis=(("78.4 m", "人微粒体 t1/2", "s1"), ("65 μg", "pH6.8 溶解", "s2"), (">30 μM", "hERG IC50", "s3")),
            fig_kind="origin",
            fig_param="paired_gain_bar",
            fig_data={
                "categories": ["Solubility", "t1/2 (HLM)", "PAMPA", "Oral F%"],
                "control": [18.0, 22.0, 41.0, 19.5],
                "this_work": [84.0, 91.0, 88.0, 74.0],
                "control_label": "Lead-0",
                "work_label": "QY-214",
                "ylabel": "Normalized ADMET Score (%)",
            },
        ),
        # s15 (tri column)
        DemoContentSlideSpec(
            section_name="3.3 三维创新突破与先导优选指标",
            eyebrow="PART 03 · SAR HIGHLIGHTS",
            title="3.3 三维创新突破与先导优选指标",
            takeaway="汇集活性、代谢稳定性与体内药效三项定量基准，确立候选体进入临床前评价",
            layout_id=LayoutId.pdf_tri_column_fig_cards,
            insights=(
                ("变构口袋重塑", "精准占据非保守亚袋\n实现 68 倍同工酶选择性", "高选择"),
                ("软点封闭策略", "苄位氟化与螺环协同\n清除率降低近八成", "长效稳态"),
                ("口服药效初证", "模型动物 30 mg/kg 口服\n抑瘤率达 71% 且体重无下降", "低毒高效"),
                ("形成专利候选母核 QY-214", "候选锁定"),
            ),
            kpis=(("选择性", "68x", "s1"), ("抑瘤率", "71.2%", "s2"), ("口服 F", "52.4%", "s3")),
            fig_kind="origin",
            fig_param="nature_horizontal_ranked",
            fig_data={
                "labels": ["Lead-0", "QY-108", "QY-142", "QY-189", "QY-214"],
                "values": [28.0, 46.0, 65.0, 81.0, 94.0],
                "xlabel": "Composite MPO Score",
            },
        ),
        # s17 (funnel_screening_flow) -> volcano
        DemoContentSlideSpec(
            section_name="3.4 转录组差异表达与脱靶排查",
            eyebrow="PART 04 · TRANSCRIPTOMICS",
            title="3.4 转录组差异表达与脱靶排查",
            takeaway="全转录组火山图显示处理组精准富集应激凋亡与免疫激活通路，非特异性扰动极少",
            layout_id=LayoutId.funnel_screening_flow,
            insights=(
                ("靶向通路高特异性", "显著上调 142 枚抗氧化与凋亡相关基因，旁路扰动低于 1.8%", "高专一"),
                ("代谢物回补验证", "外源补充下游产物可完全逆转增殖抑制", "回补确证"),
                ("蛋白组热稳定性", "CETSA 实验显示靶蛋白 ΔTm 升高 5.8 °C，确认胞内直接结合", "胞内靶向"),
            ),
            fig_kind="origin",
            fig_param="bio_volcano_plot",
            fig_data={"seed": 202, "up_count": 142, "down_count": 58},
            fig_caption="Fig. 17  QY-214 处理后全基因组差异表达与脱靶评估火山图",
        ),
        # s18 (gantt)
        DemoContentSlideSpec(
            section_name="4.1 博士/硕士课题分年里程碑规划",
            eyebrow="PART 04 · SCHEDULE MATRIX",
            title="4.1 分阶段研究计划与实验排期矩阵",
            takeaway="明确化合物库合成、酶学结晶、动物药代与论文投稿的跨季度推进节点",
            layout_id=LayoutId.pdf_gantt_5yr_matrix,
            insights=(
                ("构效衍生扩库", "完成 30 枚关键位点取代类似物合成", "扩库"),
                ("共晶结构解析", "解析靶蛋白-先导物高分辨结合模式", "共晶"),
                ("体内药代毒理", "开展多剂量口服 PK 与 14 天耐受评价", "药代"),
                ("专利论文发表", "申请核心结构发明专利并整理发表稿", "成果"),
            ),
            table_headers=("研究模块", "2026 H2", "2027 H1", "2027 H2", "2028 H1", "2028 H2"),
            table_rows=(
                ("衍生合成", "结构扩库：完成 30 枚类似物与手性拆分", "-", "-", "-", "-"),
                ("结构生物学", "-", "共晶解析：获得 2.1 Å 复合物晶体结构", "-", "-", "-"),
                ("药代毒理", "-", "-", "体内验证：完成小鼠 PK 与耐受测试", "-", "-"),
                ("专利撰写", "-", "-", "-", "成果转化：提交核心专利与学术论文", "答辩收官"),
            ),
        ),
        # s19 (ascending timeline)
        DemoContentSlideSpec(
            section_name="4.2 课题可行性总结与预期成果",
            eyebrow="PART 04 · CONCLUSION",
            title="4.2 课题可行性总结与预期成果",
            takeaway="合成路线成熟、靶标机制闭环且前期数据扎实，确保课题按期高质量完成",
            layout_id=LayoutId.pdf_ascending_4step_timeline,
            insights=(
                ("合成路线打通", "四步路线克级放大收率达 44%", "路线成熟"),
                ("构效规律明确", "锁定氢键核心与溶剂端修饰法则", "SAR 清晰"),
                ("体内初效达成", "初步验证口服暴露与抑瘤窗口", "药效在靶"),
                ("成果产出目标", "力争核心发明专利与高水平论文", "预期成果"),
            ),
            kpis=(("已完成", "已完成", "s1"), ("已明确", "已明确", "s2"), ("验证中", "验证中", "s3"), ("2027+", "2027+", "s4")),
        ),
    ),
    closing_title="敬请各位评审专家批评指正",
    closing_subtitle="靶向代谢通路的新型小分子抑制剂构效关系研究 · XX（清源转化药学研究院）",
)


_PACK03_DOC = SyntheticDemoDocument(
    doc_id="demo_03_sac_catalyst",
    template_pack_id=TemplatePackId.executive_minimal,
    domain_tag="材料阶段进展",
    deck_title="高载量单原子碳基催化剂的常温合成与表征",
    deck_subtitle="SINGLE-ATOM CATALYSTS · ROOM-TEMPERATURE SYNTHESIS & CHARACTERIZATION",
    author="XX",
    advisor="XX 教授",
    affiliation="澜沧先进材料实验室",
    monogram="LCM",
    major_label="能源催化与先进材料",
    discipline="materials_energy",
    scenario=ScenarioType.midterm,
    parts=(
        DemoPartMeta("01", "单原子载量瓶颈与常温路径", "SYNTHESIS CHALLENGE", "合成瓶颈", 3),
        DemoPartMeta("02", "配位限域设计与结构表征", "COORDINATION & XPS", "结构表征", 3),
        DemoPartMeta("03", "电催化性能与理论能垒", "PERFORMANCE & DFT", "性能机制", 4),
        DemoPartMeta("04", "稳定性放大与后续计划", "DURABILITY & PLAN", "放大计划", 3),
    ),
    slides=(
        # s4 (fig_left_3step_chain preserves left ROI (0.55, 2.15, 6.45, 6.35) while keeping slide 13 unique pdf_left_hero_fig_right_3stack!)
        DemoContentSlideSpec(
            section_name="1.1 传统高温热解团聚难题与载量天花板",
            eyebrow="PART 01 · SYNTHESIS CHALLENGE",
            title="1.1 传统高温热解团聚难题与载量天花板",
            takeaway="常规 900 ℃ 碳化易引发金属迁移烧结，将单原子有效质量载量锁定在 2 wt% 以下",
            layout_id=LayoutId.fig_left_3step_chain,
            insights=(
                ("高温团聚失活", "金属盐在升温阶段剧烈还原成纳米颗粒\n导致真实原子利用率下降超 65%", "烧结限制"),
                ("常温络合新路线", "利用多巴胺配体常温预锚定金属离子\n省去二次酸洗与超高能耗步骤", "常温锚定"),
                ("载量跃升至 6.8 wt%", "原子级分散状态在高载量下保持稳定\n单位质量本征电流提升 2.8 倍", "6.8 wt%"),
            ),
            fig_kind="origin",
            fig_param="nature_grouped_bar",
            fig_data={
                "categories": ["Pyro-800", "Pyro-950", "Acid-Wash", "RT-SAC"],
                "series": [
                    {"name": "Nominal Loading (wt%)", "values": [3.5, 4.2, 3.0, 7.1], "errors": [0.2, 0.3, 0.2, 0.3]},
                    {"name": "Single-Atom Ratio (wt%)", "values": [1.4, 0.9, 1.8, 6.8], "errors": [0.15, 0.12, 0.18, 0.28]},
                ],
                "ylabel": "Metal Loading (wt%)",
            },
            fig_caption="Fig. 4  不同合成工艺下的总金属载量与单原子分散比例对比",
        ),
        # s5 (butterfly)
        DemoContentSlideSpec(
            section_name="1.2 常温自组装与传统热解法综合对比",
            eyebrow="PART 01 · PROCESS CONTRAST",
            title="1.2 常温自组装与传统热解法综合对比",
            takeaway="水相常温配位自组装路线能耗降低 82%，并显著提高金属原子利用均匀度",
            layout_id=LayoutId.pdf_butterfly_vs,
            insights=(
                ("高能耗高温管式炉", "900 ℃ 氩气保护持续 6 小时\n放大批次受热不均致载量波动", "高耗能"),
                ("强酸后处理污染", "需浓硫酸/硝酸多次刻蚀去除大颗粒\n产生含重金属废液且损伤载体", "强酸腐蚀"),
                ("活性位点不可控", "氮配位构型随机分布，难以统一调控\n结构-性能关联归因模糊", "配位混乱"),
                ("水相常温预锚定", "25 ℃ 超声协同形成 M-N4 均相络合物\n能耗下降 82% 且批间 RSD < 2%", "节能高效"),
                ("温和热激活定型", "低温去溶剂即可稳定碳氮共轭骨架\n完全省去浓酸洗涤废液排放", "绿色零酸"),
                ("均一配位微环境", "空间限域保证 M-N4 构型占主导（>86%）\n有利后续表征与 DFT 验证", "位点均一"),
            ),
            kpis=(("传统\n热解", "旧工艺", "s1"), ("常温\n自组装", "新工艺", "s2")),
        ),
        # s6 (kinetics_spline)
        DemoContentSlideSpec(
            section_name="1.3 配位自组装反应动力学与载量可控性",
            eyebrow="PART 01 · SELF-ASSEMBLY",
            title="1.3 配位自组装反应动力学与载量可控性",
            takeaway="通过调控络合剂浓度比，常温体系可在 45 分钟内完成 >94% 金属离子定量锚定",
            layout_id=LayoutId.pdf_dual_header_fig_cards,
            insights=(
                ("快速锚定窗口", "前 30 分钟配位键合速率呈线性上升\n避免慢速沉淀产生局部微区过饱和", "快速锚定"),
                ("载量线性可调", "投料比在 1–8 wt% 区间线性可控\n不产生 XRD 可见金属晶体衍射峰", "可调载量"),
                ("配位效率 95%", "上清液残余金属低于 2 ppm", "95% 收率"),
                ("批间重现性优", "5 批次 10 克级载量变异系数 1.9%", "RSD 1.9%"),
            ),
            kpis=(("95.2%", "金属利用率", "s1"), ("45 min", "锚定时间", "s2"), ("1.9%", "批次 RSD", "s3")),
            fig_kind="origin",
            fig_param="kinetics_spline",
            fig_data={
                "x": [0, 10, 20, 30, 45, 60, 90, 120],
                "series": [
                    {"name": "RT-Chelation (25°C)", "y": [0, 38, 67, 84, 93, 95, 95, 95], "marker": "o", "hollow": False},
                    {"name": "Slow Impregnation", "y": [0, 16, 30, 42, 53, 61, 67, 69], "marker": "s", "hollow": True},
                    {"name": "Physical Mixing", "y": [0, 6, 12, 16, 20, 23, 25, 26], "marker": "^", "hollow": True},
                ],
                "xlabel": "Reaction Time (min)",
                "ylabel": "Anchored Single-Atom Yield (%)",
                "peak_note": "95% anchored @ 45m",
            },
            fig_caption="Fig. 6  不同常温策略下的单原子锚定动力学曲线",
        ),
        # s8 (donut)
        DemoContentSlideSpec(
            section_name="2.1 材料设计与表征三阶段任务体系",
            eyebrow="PART 02 · RESEARCH GOALS",
            title="2.1 材料设计与表征三阶段任务体系",
            takeaway="聚焦原子级分散实证、电子配位构型解析与催化微环境优化三大任务推进表征",
            layout_id=LayoutId.pdf_donut_3sector_right,
            insights=(
                ("空间孤立表征", "球差电镜证实高密度亮点均匀分布\n邻近金属核间距大于 0.42 nm", "球差验证"),
                ("电子态精细分峰", "XPS 与同步辐射锁定 +2 价主态及 N4 配位\n排除了金属-金属键信号", "价态确认"),
                ("传质孔道优化", "引入多级介孔提升气体与电解液扩散\n抑制高电流下传质极化", "分级多孔"),
                ("形成高载量—高分散—快传质协同碳基单原子材料体系。", "协同设计"),
            ),
        ),
        # s9 (radial)
        DemoContentSlideSpec(
            section_name="2.2 四维谱学表征交叉互证",
            eyebrow="PART 02 · CHARACTERIZATION",
            title="2.2 四维谱学表征交叉互证",
            takeaway="联用表面谱学、微观形貌与原位电化学谱学，严格排除亚纳米微晶干扰",
            layout_id=LayoutId.pdf_radial_4corner_ring,
            insights=(
                ("高角环形暗场像", "单原子分散密度达 6.4 sites/nm²\n无纳米团簇衍射斑点", "HAADF"),
                ("氮 1s 精细分峰", "吡啶氮配位峰比例提升至 46.8%\n为主要单原子锚定配体", "XPS 氮构型"),
                ("比表面积与孔径", "介孔体积占比 64% 利于质子传递\nBET 比表面积达 920 m²/g", "孔道结构"),
                ("原位红外追踪", "捕获 *OOH 关键中间体振动蓝移\n验证弱化吸脱附能垒", "原位机理"),
            ),
        ),
        # s10 (summary left2 rightfig) -> XPS
        DemoContentSlideSpec(
            section_name="2.3 价态与配位键合 XPS 精细解析",
            eyebrow="PART 02 · XPS SPECTRUM",
            title="2.3 价态与配位键合 XPS 精细解析",
            takeaway="高分辨 N 1s 证实 M-Nₓ 峰位向低结合能方向偏移 0.4 eV，表明电子由碳基底向金属转移",
            layout_id=LayoutId.pdf_summary_left2_rightfig,
            insights=(
                ("金属中心电荷调控", "部分正电态激活底物分子键裂解\n同时避免高价氧化溶解失活", "电子调控"),
                ("配位氮比例优势", "吡啶氮与金属键合峰面积占比超 42%\n稳定锁定单分散金属核", "锚定稳定"),
                ("定量 XPS 分峰证实 M-N4 占主体配位构型。", "配位确认"),
            ),
            kpis=(("M-N4 比例", "86.4%", "s1"), ("结合能移", "-0.4 eV", "s2")),
            fig_kind="origin",
            fig_param="xps_deconv",
            fig_caption="Fig. 10  高分辨 N 1s XPS 分峰拟合曲线",
        ),
        # s11 (banner) -> electrochem_suite
        DemoContentSlideSpec(
            section_name="3.1 常温合成样品电催化极化与 Tafel 表现",
            eyebrow="PART 02 · ELECTROCHEMISTRY",
            title="3.1 常温合成样品电催化极化与 Tafel 表现",
            takeaway="半波电位较商业对照正移 42 mV，Tafel 斜率降至 54 mV/dec，展现优异本征动力学",
            layout_id=LayoutId.pdf_banner_dualfig_bottom,
            insights=(
                ("本征转换频率跃升", "在 0.85 V 条件下 TOF 值达 2.4 s⁻¹\n归功于 6.8 wt% 高密度可及位点", "高 TOF"),
                ("快速电子传递速率", "电荷转移内阻 Rct 降为对照组的 34%\n降低高倍率极化能耗损失", "低内阻"),
            ),
            fig_kind="origin",
            fig_param="electrochem_suite",
            fig_caption="Fig. 11  LSV 极化与 Tafel 动力学双图谱表征",
        ),
        # s13 (center wings) -> DFT energy
        DemoContentSlideSpec(
            section_name="3.2 理论自由能垒与决速步迁移分析",
            eyebrow="PART 03 · DFT MECHANISM",
            title="3.2 理论自由能垒与决速步迁移分析",
            takeaway="平面外轴向氧配体微扰下移 d 带中心，将决速步反应能垒由 0.89 eV 降至 0.46 eV",
            layout_id=LayoutId.pdf_center_fig_dual_wings,
            insights=(
                ("d 带中心精确下调", "优化关键中间体 *O 吸附过强痛点\n促进最后脱附步骤快速进行", "能垒下降"),
                ("决速步能垒减半", "自由能垒降低 0.43 eV 吻合实验极化曲线\n理论推演与测试结果相互印证", "理论互证"),
                ("电荷差分迁移图", "界面电荷重分布强化局域静电场\n加速质子-电子协同耦合", "电荷重排"),
                ("弱溶剂化干扰", "轴向官能团屏蔽过氧自由基攻击\n大幅延长高电位循环寿命", "抗自由基"),
            ),
            fig_kind="origin",
            fig_param="dft_energy_profile",
            fig_caption="Fig. 13  反应路径自由能台阶与能垒下降机制",
        ),
        # s14 (left hero right 3stack) -> dft slab / ranked
        DemoContentSlideSpec(
            section_name="3.3 不同过渡金属单原子性能横向筛选",
            eyebrow="PART 03 · SCREENING",
            title="3.3 不同过渡金属单原子性能横向筛选",
            takeaway="平行对比五种过渡金属常温单原子体系，锁定铁-钴双位点协同组合为最优解",
            layout_id=LayoutId.pdf_left_hero_fig_right_3stack,
            insights=(
                ("双位点协同增强", "邻近原子轨道杂化打破线性标度关系\n半波电位突破 0.90 V", "双核协同"),
                ("酸碱全 pH 兼容", "在中性与碱性体系均维持高法拉第效率\n拓宽工业应用条件区间", "宽 pH 域"),
                ("批次放大一致性", "百克级合成样品活性保持率达 96.5%\n满足流延涂布器件加工", "可放大"),
            ),
            fig_kind="origin",
            fig_param="nature_horizontal_ranked",
            fig_data={
                "labels": ["NC Support", "Cu-SAC", "Mn-SAC", "Fe-SAC", "FeCo-RT-SAC"],
                "values": [24.0, 48.0, 62.0, 81.0, 95.0],
                "xlabel": "Relative Mass Activity (%)",
            },
            fig_caption="Fig. 14  不同中心金属常温单原子催化剂质量活性排序",
        ),
        # s15 (tri column)
        DemoContentSlideSpec(
            section_name="3.4 三大核心技术与科学价值总结",
            eyebrow="PART 03 · KEY INNOVATIONS",
            title="3.4 三大核心技术与科学价值总结",
            takeaway="兼顾高载量密度、绿色常温工艺与极佳循环寿命，突破单原子规模化制备难点",
            layout_id=LayoutId.pdf_tri_column_fig_cards,
            insights=(
                ("高载量不团聚", "质量分数突破 6.8 wt%\n打破高温烧结天花板", "6.8 wt%"),
                ("零高温耗能降本", "25 ℃ 水相一锅制备\n单位制备能耗降 82%", "绿色工艺"),
                ("长循环低衰减", "100 小时恒电流电解\n活性衰减率仅 2.8%", "长效稳定"),
                ("完成催化剂克级工艺定型", "工艺定型"),
            ),
            kpis=(("单原子载量", "6.8 wt%", "s1"), ("能耗降幅", "-82%", "s2"), ("衰减率", "2.8%", "s3")),
            fig_kind="origin",
            fig_param="paired_gain_bar",
            fig_data={
                "categories": ["Loading", "Mass Act.", "Retention", "Energy Save"],
                "control": [22.0, 38.0, 64.0, 18.0],
                "this_work": [92.0, 95.0, 97.2, 82.0],
                "control_label": "Pyrolysis",
                "work_label": "RT-SAC",
                "ylabel": "Normalized Score (%)",
            },
        ),
        # s17 (step_ladder_evolution) -> dual y axis stability
        DemoContentSlideSpec(
            section_name="4.1 膜电极器件长时稳定性与金属溶出监测",
            eyebrow="PART 04 · DEVICE TEST",
            title="4.1 膜电极器件长时稳定性与金属溶出监测",
            takeaway="在 200 mA/cm² 工业级电流密度连续运行 100 小时，金属离子溶出率低于 0.9%",
            layout_id=LayoutId.step_ladder_evolution,
            insights=(
                ("低溶出高保持率", "运行 100 小时后电压降幅小于 18 mV，金属流失极微", "STAGE 01"),
                ("自支撑多孔电极", "结合亲疏水梯度微孔层解决水淹问题，大电流传质稳定", "STAGE 02"),
                ("器件经济性评估", "完全替代贵金属铂基阴极浆料，单堆催化剂成本降 76%", "STAGE 03"),
            ),
            fig_kind="origin",
            fig_param="origin_dual_y_axis",
            fig_data={"seed": 301},
            fig_caption="Fig. 17  100 小时膜电极加速寿命测试电压与溶出监测",
        ),
        # s18 (gantt)
        DemoContentSlideSpec(
            section_name="4.2 后续工艺放大与器件集成排期",
            eyebrow="PART 04 · SCHEDULE",
            title="4.2 后续工艺放大与器件集成排期",
            takeaway="分步推进同步辐射测试、百克级反应釜放大及燃料电池短堆联调",
            layout_id=LayoutId.pdf_gantt_5yr_matrix,
            insights=(
                ("同步辐射补测", "获取 XANES/EXAFS 径向分布函数", "结构终审"),
                ("百克级放大", "校验水相连续流釜热质传稳定性", "工艺放大"),
                ("短堆长时测试", "评估变载启停循环耐久性", "器件寿命"),
                ("论文与专利", "提交发明专利与中期成果论文", "成果归档"),
            ),
            table_headers=("工作模块", "2026 Q4", "2027 Q1", "2027 Q2", "2027 Q3", "2027 Q4"),
            table_rows=(
                ("谱学补充", "同步辐射：完成 EXAFS 配位数拟合分析", "-", "-", "-", "-"),
                ("反应釜放大", "-", "中试制备：完成百克级常温合成验证", "-", "-", "-"),
                ("电堆测试", "-", "-", "变载耐久：500 次启停循环评测", "-", "-"),
                ("成果整理", "-", "-", "-", "专利撰写与阶段汇报定稿", "结题验收"),
            ),
        ),
        # s19 (ascending timeline)
        DemoContentSlideSpec(
            section_name="4.3 阶段进展总结与后续重点",
            eyebrow="PART 04 · SUMMARY",
            title="4.3 阶段进展总结与后续重点",
            takeaway="常温单原子制备与膜电极初测均达预期指标，下一阶段重点突破连续流放大工艺",
            layout_id=LayoutId.pdf_ascending_4step_timeline,
            insights=(
                ("合成突破", "建立 6.8 wt% 无酸常温锚定工艺", "已完成"),
                ("表征互证", "XPS 与自由能模型吻合良好", "已完成"),
                ("器件初证", "100h 电流密度衰减低于 2.8%", "进行中"),
                ("放大落地", "推进连续流合成与短堆示范", "下一阶段"),
            ),
            kpis=(("已完成", "已完成", "s1"), ("已验证", "已验证", "s2"), ("测试中", "测试中", "s3"), ("2027+", "2027+", "s4")),
        ),
    ),
    closing_title="感谢各位老师莅临指导",
    closing_subtitle="高载量单原子碳基催化剂的常温合成与表征 · XX（澜沧先进材料实验室）",
)


_PACK04_DOC = SyntheticDemoDocument(
    doc_id="demo_04_digital_tfp",
    template_pack_id=TemplatePackId.journal_2026_tabs,
    domain_tag="经管实证研究",
    deck_title="数字基础设施普及对区域中小微企业全要素生产率的影响",
    deck_subtitle="DIGITAL INFRASTRUCTURE & SME TFP · PANEL QUASI-NATURAL EXPERIMENT",
    author="XX",
    advisor="XX 教授",
    affiliation="澄明数量经济研究中心",
    monogram="CME",
    major_label="数量经济学与产业政策",
    discipline="social_econ",
    scenario=ScenarioType.defense,
    parts=(
        DemoPartMeta("01", "现实背景与理论机制假说", "THEORY & HYPOTHESIS", "理论假说", 3),
        DemoPartMeta("02", "数据口径与准自然实验设计", "IDENTIFICATION & DATA", "实证设计", 3),
        DemoPartMeta("03", "基准回归、机制与异质性", "EMPIRICAL RESULTS", "实证结果", 4),
        DemoPartMeta("04", "政策启示与研究推进安排", "POLICY & OUTLOOK", "政策启示", 3),
    ),
    slides=(
        # s4 (nature_grouped_bar)
        DemoContentSlideSpec(
            section_name="1.1 区域数字化进程分化与生产率悖论",
            eyebrow="PART 01 · CONTEXT",
            title="1.1 区域数字化进程分化与生产率悖论",
            takeaway="千兆宽带与算力接入呈显著阶梯分布，试点城市中小微企业全要素生产率（TFP）抬升更快",
            layout_id=LayoutId.pdf_banner_dualfig_bottom,
            insights=(
                ("接入鸿沟与追赶效应", "试点落地后区域企业上云率提升 24.6%\n要素错配指数持续收敛", "要素重构"),
                ("小微主体受益明显", "百人以下企业交易搜寻成本降幅最大\n打破规模经济单向壁垒", "普惠红利"),
            ),
            fig_kind="origin",
            fig_param="nature_grouped_bar",
            fig_data={
                "categories": ["Eastern", "Central", "Western", "County"],
                "series": [
                    {"name": "Non-Pilot TFP", "values": [3.84, 3.41, 3.12, 2.95], "errors": [0.14, 0.16, 0.18, 0.19]},
                    {"name": "Pilot Region TFP", "values": [4.42, 4.06, 3.74, 3.48], "errors": [0.12, 0.15, 0.17, 0.18]},
                ],
                "ylabel": "Estimated Firm TFP (LP)",
            },
            fig_caption="Fig. 4  试点区与非试点区四类地域中小微企业全要素生产率对比",
        ),
        # s5 (butterfly)
        DemoContentSlideSpec(
            section_name="1.2 传统要素驱动与数字赋能机制对比",
            eyebrow="PART 01 · MECHANISM CONTRAST",
            title="1.2 传统要素驱动与数字赋能机制对比",
            takeaway="数字底座通过缓解信息不对称、压缩协调摩擦与催生协同创新三条渠道重塑企业效率",
            layout_id=LayoutId.pdf_butterfly_vs,
            insights=(
                ("依赖有形资产抵押", "中小微企业缺少不动产抵押融资难\n流动资金周转长期受阻", "融资约束"),
                ("供应链信息割裂", "上下游库存与订单手工传递滞后\n牛鞭效应抬高备货损耗", "信息孤岛"),
                ("研发试错门槛高", "缺少工业软件与仿真底座支持\n产品迭代周期冗长", "创新门槛"),
                ("数据信用增信替代", "订单流水与电力上云形成数字信用\n银行授信可得性提升 19%", "融资缓解"),
                ("产供销实时协同", "云端 ERP 穿透缩短订单响应周期\n存货周转天数下降 22%", "摩擦降低"),
                ("轻量工具模块化复用", "低代码 SaaS 降低数字化固定门槛\n研发产出弹性显著提高", "创新外溢"),
            ),
            kpis=(("传统\n运营", "旧模式", "s1"), ("数字\n赋能", "新机制", "s2")),
        ),
        # s6 (kinetics_spline)
        DemoContentSlideSpec(
            section_name="1.3 政策冲击前后多期生产率动态演化",
            eyebrow="PART 01 · DYNAMIC TREND",
            title="1.3 政策冲击前后多期生产率动态演化",
            takeaway="在政策实施前两组企业趋势平行，试点后第 1 期起处理组 TFP 持续攀升且长期保持",
            layout_id=LayoutId.pdf_summary_left2_rightfig,
            insights=(
                ("政策前严格平行", "t = -3 至 t = -1 处理效应接近零\n排除了事前自我选择偏误", "平行趋势"),
                ("滞后一期显著释放", "基础设施建设投入至应用融合约需 1 年\n此后连续 4 期系数显著为正", "动态递增"),
                ("LP 与 OP 法估计口径下长期弹性达 +0.084。", "稳健一致"),
            ),
            kpis=(("处理效应", "+8.4%", "s1"), ("显著性", "p < 0.001", "s2")),
            fig_kind="origin",
            fig_param="kinetics_spline",
            fig_data={
                "x": [-3, -2, -1, 0, 1, 2, 3, 4],
                "series": [
                    {"name": "Pilot Firms", "y": [100.0, 101.2, 102.4, 104.8, 108.6, 112.1, 114.9, 116.4], "marker": "o", "hollow": False},
                    {"name": "Control Group", "y": [100.0, 101.1, 102.0, 103.1, 104.0, 104.8, 105.5, 106.1], "marker": "s", "hollow": True},
                    {"name": "Placebo Draw", "y": [100.0, 100.6, 101.0, 101.6, 102.1, 102.6, 103.1, 103.5], "marker": "^", "hollow": True},
                ],
                "xlabel": "Event Time (Years Relative to Policy)",
                "ylabel": "Normalized TFP Index (t=-3 = 100)",
                "peak_note": "+9.7% net divergence @ t=+4",
            },
            fig_caption="Fig. 6  事件研究法视窗下试点企业与对照组生产率演化趋势",
        ),
        # s8 (donut)
        DemoContentSlideSpec(
            section_name="2.1 三大核心理论假说结构梳理",
            eyebrow="PART 02 · HYPOTHESES",
            title="2.1 三大核心理论假说结构梳理",
            takeaway="建立主效应检验、双重中介渠道拆解与制度环境调节作用三位一体的检验框架",
            layout_id=LayoutId.pdf_donut_3sector_right,
            insights=(
                ("假说 H1：主效应促进", "数字基建显著提升中小微企业 TFP\n并在多期双重差分下稳健成立", "主效应"),
                ("假说 H2：双中介传导", "通过缓解融资约束与降低交易成本\n分别解释总效应的 31% 与 42%", "双中介"),
                ("假说 H3：异质性与调节", "在营商环境更优、人力资本更厚实区域\n数字赋能边界收益更显著", "制度调节"),
                ("综合运用双向固定效应与工具变量法识别净因果效应。", "因果识别"),
            ),
        ),
        # s9 (radial)
        DemoContentSlideSpec(
            section_name="2.2 多维识别策略与内生性处理体系",
            eyebrow="PART 02 · IDENTIFICATION",
            title="2.2 多维识别策略与内生性处理体系",
            takeaway="联用多时点渐进 DID、历史地形特征工具变量与 PSM 匹配，严控内生性偏误",
            layout_id=LayoutId.pdf_radial_4corner_ring,
            insights=(
                ("渐进多期 DID", "纳入 2016–2025 年 18.4 万条企业观测\n控制城市与行业交互固定效应", "双向固定"),
                ("工具变量 IV 检验", "采用地形起伏度×全国光缆长度构建 IV\n一阶段 F 值达 48.6 消除弱工具", "地形工具"),
                ("安慰剂随机抽样", "500 次随机分配虚假试点年份分布\n估计系数均值紧密围绕零点", "500 次抽样"),
                ("剔除同期竞争政策", "加入环保规制与减税降费控制虚拟变量\n净处理系数稳健不衰减", "排除干扰"),
            ),
        ),
        # s10 (dual header) -> SEM framework
        DemoContentSlideSpec(
            section_name="2.3 机制传导路径与结构方程框架",
            eyebrow="PART 02 · MEDIATION MODEL",
            title="2.3 机制传导路径与结构方程框架",
            takeaway="实证识别出“数字基建 → 融资缓解 / 交易降本 → 全要素生产率”双通道路径",
            layout_id=LayoutId.pdf_dual_header_fig_cards,
            insights=(
                ("路径一：融资约束缓解", "SA 指数显著收敛（β = -0.042）\n中小微长期借款占比上升 3.8 个百分点", "融资缓解"),
                ("路径二：管理与搜寻降本", "销售管理费率下降 1.6 个百分点\n跨市客户订单占比提升 11%", "成本压缩"),
                ("融资中介占比", "31.4% 总效应贡献度", "31.4%"),
                ("成本中介占比", "42.1% 总效应贡献度", "42.1%"),
            ),
            kpis=(("0.084", "基准系数 β", "s1"), ("42.1%", "降本解释度", "s2"), ("31.4%", "融资解释度", "s3")),
            fig_kind="mech",
            fig_param="social_sem_framework",
            fig_data={
                "x_var": "Digital Infra (X)\nPolicy Shock",
                "m_var": "Cost & Credit (M)\nSA Index & Friction",
                "y_var": "SME TFP (Y)\nLP / OP Estimate",
                "w_var": "Institution (W)\nMarket Env.",
            },
        ),
        # s12 (hub_spoke_radial) -> DID coef plot
        DemoContentSlideSpec(
            section_name="3.1 基准回归与平行趋势事件研究检验",
            eyebrow="PART 03 · EVENT STUDY",
            title="3.1 基准回归与平行趋势事件研究检验",
            takeaway="事件窗系数图确认事前系数 95% 置信区间均包含零，事后系数逐年稳步上扬",
            layout_id=LayoutId.hub_spoke_radial,
            insights=(
                ("主回归效应稳健", "每增加一单位数字基建综合指数\n企业 TFP 平均提升 8.4%（p < 0.001）", "显著正向"),
                ("替代指标一致性", "采用 ACF 修正估计与劳动生产率替换\n系数符号与显著水平保持高度一致", "口径一致"),
                ("事前趋势检验完全通过，支持因果识别前提。", "因果成立"),
            ),
            kpis=(("F 检验值", "48.6", "s1"), ("调节 R²", "0.742", "s2")),
            fig_kind="origin",
            fig_param="social_coef_plot",
            fig_caption="Fig. 12  多期双重差分平行趋势与动态效应系数（95% CI）",
        ),
        # s13 (center wings) -> social radar
        DemoContentSlideSpec(
            section_name="3.2 行业与企业规模异质性雷达画像",
            eyebrow="PART 03 · HETEROGENEITY",
            title="3.2 行业与企业规模异质性雷达画像",
            takeaway="技术密集型小微企业与非省会城市组别受益弹性显著高于传统重资产大型组",
            layout_id=LayoutId.pdf_center_fig_dual_wings,
            insights=(
                ("企业规模分层差异", "50–150 人小微企业弹性达 0.114\n明显高于 500 人以上组（0.041）", "小微高弹性"),
                ("高技术制造领先", "精密仪器与软件信息服务受益最为突出\n传统高耗能行业受限于工艺转化率", "行业分化"),
                ("中西部追赶红利", "交通区位偏远地区借助云网实现跨市接单\n缩小与沿海地区效率差距", "区域收敛"),
                ("高管数字素养调节", "具备信息主管团队的企业红利翻倍\n凸显“硬设施+软技能”配套重要", "人才协同"),
            ),
            fig_kind="origin",
            fig_param="social_radar_profile",
            fig_data={
                "dimensions": ["TFP Gain", "R&D Output", "Export Ratio", "Credit Access", "Inventory Turn", "Labor Eff."],
                "series": [
                    {"name": "High-Tech SMEs", "values": [91, 88, 84, 86, 89, 92], "ls": "-"},
                    {"name": "Service Firms", "values": [79, 72, 68, 80, 82, 84], "ls": "--"},
                    {"name": "Heavy Industry", "values": [58, 55, 52, 61, 60, 57], "ls": ":"},
                ],
            },
            fig_caption="Fig. 13  不同行业类型中小微企业六维数字赋能效果对比",
        ),
        # s14 (left hero right 3stack) -> bar swarm
        DemoContentSlideSpec(
            section_name="3.3 稳健性检验与子样本分散效应检验",
            eyebrow="PART 03 · ROBUSTNESS",
            title="3.3 稳健性检验与子样本分散效应检验",
            takeaway="缩尾 1% 处理、剔除直辖市样本及倾向得分核匹配后，处理组与对照组均值差异依然显著",
            layout_id=LayoutId.pdf_left_hero_fig_right_3stack,
            insights=(
                ("剔除极端值样本", "对连续变量执行 1% 与 99% 双侧缩尾\n核心估计系数仅微幅变动 0.003", "缩尾稳健"),
                ("异质性处理偏误校正", "采用 CSDID 稳健估计量规避负权重问题\n平均处理效应 ATT = +0.079（p<0.001）", "CSDID 验证"),
                ("子样本区间分布", "全国东中西样本簇箱线与散点分布清晰\n未见少数异常省市拉动假象", "普适成立"),
            ),
            fig_kind="origin",
            fig_param="origin_bar_swarm_stat",
            fig_caption="Fig. 14  四大组别稳健性估计样本分布与显著性分组标记",
        ),
        # s15 (tri column)
        DemoContentSlideSpec(
            section_name="3.4 核心实证发现与机理汇总",
            eyebrow="PART 03 · SUMMARY",
            title="3.4 核心实证发现与机理汇总",
            takeaway="定量汇总主效应规模、双重中介比例及区域收敛幅度，回应研究初期提出的三大命题",
            layout_id=LayoutId.pdf_tri_column_fig_cards,
            insights=(
                ("净因果提升 8.4%", "控制多维固定效应后稳健\n地形工具变量进一步支撑", "因果确凿"),
                ("双中介占 73.5%", "成本压缩与融资可得性\n构成最主要传导渠道", "渠道清晰"),
                ("缩小区域差距", "非核心城市群追赶明显\n具备普惠平衡政策含义", "区域协同"),
                ("提出“设施+人才+信用”三位一体政策框架", "政策框架"),
            ),
            kpis=(("净提升", "+8.4%", "s1"), ("双中介占比", "73.5%", "s2"), ("IV 一阶段 F", "48.6", "s3")),
            fig_kind="origin",
            fig_param="benchmark_scatter",
            fig_data={"xlabel": "City Broadband Density", "ylabel": "Regional SME TFP Growth (%)"},
        ),
        # s17 (lit_overview_dual_card) -> dual y axis
        DemoContentSlideSpec(
            section_name="4.1 反事实政策模拟与长期边际效应预测",
            eyebrow="PART 04 · COUNTERFACTUAL",
            title="4.1 反事实政策模拟与长期边际效应预测",
            takeaway="反事实模拟表明，将中西部算力接入补助提高 15% 可使低基数区企业产出额外增长 3.2%",
            layout_id=LayoutId.lit_overview_dual_card,
            insights=(
                ("梯度补贴优于普适洒水", "定向补贴薄弱县域单位财政乘数高出 1.7 倍，避免核心城市边际递减", "精准补贴"),
                ("软硬件配套乘数", "同步提供员工数字技能券使政策效应放大 45%，弥补小微数字人才缺口", "技能配套"),
            ),
            kpis=(("+3.2%", "低基数产出", "s1"), ("1.7x", "定向乘数", "s2")),
            fig_kind="origin",
            fig_param="origin_dual_y_axis",
            fig_data={"seed": 402},
            fig_caption="Fig. 17  不同财政补贴强度下的长期生产率弹性与乘数变化",
        ),
        # s18 (gantt)
        DemoContentSlideSpec(
            section_name="4.2 实证论文打磨与政策内参推进表",
            eyebrow="PART 04 · PLAN",
            title="4.2 实证论文打磨与政策内参推进表",
            takeaway="按季度推进海关微观贸易库拓展、微观机制检验补充及学术投稿定稿",
            layout_id=LayoutId.pdf_gantt_5yr_matrix,
            insights=(
                ("微观贸易拓展", "匹配企业出口质量指标开展机制延伸", "出口延伸"),
                ("审稿稳健复核", "补跑堆叠 DID 与空间外溢矩阵检验", "空间外溢"),
                ("政策专报整理", "提炼中小微数字化转型的分级施策建议", "内参撰写"),
                ("期刊投稿定稿", "完成英文工作论文润色与公开代码归档", "代码归档"),
            ),
            table_headers=("研究模块", "2026 Q4", "2027 Q1", "2027 Q2", "2027 Q3", "2027 Q4"),
            table_rows=(
                ("数据拓展", "出口匹配：融合微观企业贸易与专利文本", "-", "-", "-", "-"),
                ("空间检验", "-", "外溢矩阵：检验邻域数字化正向扩散效应", "-", "-", "-"),
                ("政策专报", "-", "-", "调研建言：完成三省中小微样本访谈内参", "-", "-"),
                ("开源发布", "-", "-", "-", "投稿定稿：公开数据清洗与基准回归代码", "正式发表"),
            ),
        ),
        # s19 (ascending timeline)
        DemoContentSlideSpec(
            section_name="4.3 核心政策启示与研究结语",
            eyebrow="PART 04 · TAKEAWAYS",
            title="4.3 核心政策启示与研究结语",
            takeaway="统筹新型基础设施均等化布局、信用数据开放与轻量 SaaS 普及是释放小微效率的关键",
            layout_id=LayoutId.pdf_ascending_4step_timeline,
            insights=(
                ("设施均等", "优先补齐薄弱县域高性价比算力网", "基础保障"),
                ("信用变现", "推动工业流水数据合规赋能小微贷款", "融资突破"),
                ("工具降槛", "推广标准化轻量 SaaS 减少自研成本", "普惠落地"),
                ("动态评估", "建立政策效果跟踪与动态优化闭环", "长效治理"),
            ),
            kpis=(("已完成", "已完成", "s1"), ("已验证", "已验证", "s2"), ("推进中", "推进中", "s3"), ("建议项", "建议项", "s4")),
        ),
    ),
    closing_title="感谢聆听 · 敬请专家指正",
    closing_subtitle="数字基础设施普及对区域中小微企业全要素生产率的影响 · XX（澄明数量经济研究中心）",
)


_PACK05_DOC = SyntheticDemoDocument(
    doc_id="demo_05_solid_battery_safety",
    template_pack_id=TemplatePackId.sidebar_arch_curve,
    domain_tag="工科项目结题",
    deck_title="宽温域固态储能电芯热失控预警与阻隔系统",
    deck_subtitle="SOLID-STATE BATTERY SAFETY · THERMAL RUNAWAY WARNING & BARRIER",
    author="XX",
    advisor="XX 教授",
    affiliation="启明能源工程研究院",
    monogram="QME",
    major_label="新能源储能与热安全工程",
    discipline="cs_engineering",
    scenario=ScenarioType.midterm,
    parts=(
        DemoPartMeta("01", "宽温域热安全瓶颈与目标", "SAFETY CHALLENGES", "背景目标", 3),
        DemoPartMeta("02", "分级感知与阻燃体系架构", "WARNING & BARRIER DESIGN", "系统架构", 3),
        DemoPartMeta("03", "电热耦合测试与预警实测", "BENCHMARK VALIDATION", "测试验证", 4),
        DemoPartMeta("04", "工程示范交付与展望", "DELIVERY & OUTLOOK", "工程展望", 3),
    ),
    slides=(
        # s4 (nature_grouped_bar)
        DemoContentSlideSpec(
            section_name="1.1 极端温区储能电芯热安全痛点梳理",
            eyebrow="PART 01 · CHALLENGES",
            title="1.1 极端温区储能电芯热安全痛点梳理",
            takeaway="传统液态包与单点热敏预警滞后明显，在 -30~65 ℃ 宽温域下漏报/蔓延时有发生",
            layout_id=LayoutId.pdf_center_fig_dual_wings,
            insights=(
                ("表面测温滞后严重", "外部贴片传感器滞后电芯内部温升 28 秒\n发现异常时副反应已进入自加速阶段", "测温滞后"),
                ("热蔓延快速失控", "高比能模组单节失效后相邻电芯急速升温\n缺乏轻量低导热多级阻隔层", "热蔓延"),
                ("宽温域漂移误差", "低温阻抗骤增干扰纯电压阈值判据\n单维度告警在寒区误报率偏高", "误报率高"),
                ("提前 96s 精准预警", "联用内部电阻抗特征与温压融合算法\n实现早期极微产气阶段的秒级捕捉", "早期预警"),
            ),
            fig_kind="origin",
            fig_param="nature_grouped_bar",
            fig_data={
                "categories": ["-30°C", "0°C", "25°C", "65°C"],
                "series": [
                    {"name": "Thermal-Only (s)", "values": [12.0, 16.5, 19.0, 21.0], "errors": [2.2, 2.5, 2.8, 3.0]},
                    {"name": "Multi-Signal Early (s)", "values": [84.0, 92.0, 96.4, 98.2], "errors": [3.1, 2.8, 2.4, 2.1]},
                ],
                "ylabel": "Warning Lead Time (s)",
            },
            fig_caption="Fig. 4  四组环境温度下不同策略的早期热失控提前预警时间对比",
        ),
        # s5 (butterfly)
        DemoContentSlideSpec(
            section_name="1.2 单阈值被动保护 vs 主动融合预警阻隔",
            eyebrow="PART 01 · SYSTEM CONTRAST",
            title="1.2 单阈值被动保护 vs 主动融合预警阻隔",
            takeaway="从被动的超温断电与厚重隔热升级为“内阻指纹提前辨识 + 轻量阻燃定向拦截”",
            layout_id=LayoutId.pdf_butterfly_vs,
            insights=(
                ("被动表层感知", "依赖壳体测温与气压开关触发\n留给系统处置窗口不足 20 秒", "响应过晚"),
                ("静态厚隔板牺牲能密", "厚硅酸铝棉占模组体积超 14%\n严重拉低整包体积能量密度", "体积占用大"),
                ("寒区策略失效", "-20 ℃ 以下充放电内阻大幅波动\n传统电压压降判据频现误报警", "寒区失准"),
                ("多物理量融合识别", "实时追踪 10Hz 弛豫内阻偏移与温变率\n将预警提前量拉长至 96 秒以上", "提前预警"),
                ("微胶囊相变阻隔片", "2 mm 厚气凝胶-相变复合膜定向阻热\n延迟热蔓延传播时间超 15 分钟", "轻量阻隔"),
                ("全温区自适应基线", "在线校准不同环境温度下的健康状态基准\n跨季节零误报稳态守卫", "宽温自适应"),
            ),
            kpis=(("传统\n保护", "旧体系", "s1"), ("主动\n防控", "新体系", "s2")),
        ),
        # s6 (kinetics_spline)
        DemoContentSlideSpec(
            section_name="1.3 针刺工况热电演化轨迹与拦截效果",
            eyebrow="PART 01 · THERMAL KINETICS",
            title="1.3 针刺工况热电演化轨迹与拦截效果",
            takeaway="部署新型气凝胶复合阻隔层后，相邻电芯峰值温度由 480 ℃ 有效抑制至 92 ℃ 安全区",
            layout_id=LayoutId.pdf_summary_left2_rightfig,
            insights=(
                ("核心吸热阻热协同", "相变组分在 110 ℃ 吸收大量潜热峰值\n气凝胶骨干把导热系数压降至 0.019 W/(m·K)", "热隔离"),
                ("邻近单体零级联", "紧邻失效单体的第 2 节电芯全程未触发放气\n保留后续整包安全退行能力", "零蔓延"),
                ("双侧实测证实相邻电芯峰值温升降低 78% 以上。", "温升抑制"),
            ),
            kpis=(("预警提前量", "96.4 s", "s1"), ("相邻峰温", "92.1 °C", "s2")),
            fig_kind="origin",
            fig_param="kinetics_spline",
            fig_data={
                "x": [0, 30, 60, 120, 180, 240, 300, 360],
                "series": [
                    {"name": "Unprotected Adjacent Cell", "y": [25, 42, 95, 210, 360, 445, 480, 470], "marker": "s", "hollow": True},
                    {"name": "Standard Mica Sheet", "y": [25, 34, 62, 118, 175, 212, 224, 215], "marker": "^", "hollow": True},
                    {"name": "Aerogel-PCM Barrier (Ours)", "y": [25, 27, 34, 52, 74, 88, 92, 90], "marker": "o", "hollow": False},
                ],
                "xlabel": "Time After Trigger (s)",
                "ylabel": "Adjacent Cell Peak Temp (°C)",
                "peak_note": "92°C safe cap (vs 480°C)",
            },
            fig_caption="Fig. 6  针刺失控触发后紧邻电芯表面峰值温度时间演化曲线",
        ),
        # s8 (donut)
        DemoContentSlideSpec(
            section_name="2.1 感知—决策—阻隔三层主动安全系统",
            eyebrow="PART 02 · ARCHITECTURE",
            title="2.1 感知—决策—阻隔三层主动安全系统",
            takeaway="构建电化学指纹感知、轻量边缘算法识别与高热阻物理拦截三层耦合系统",
            layout_id=LayoutId.pdf_donut_3sector_right,
            insights=(
                ("多物理量高频采集", "同步采样单节电压、表面微应变与温变\n内置 10Hz 动态内阻在线估算", "全维感知"),
                ("边缘轻量告警核", "基于时序残差判别提前 96 秒下发降功率指令\n误报率控制在 0.3% 以内", "毫秒决策"),
                ("复合超薄热屏障", "2.0 mm 耐高温阻燃复合片阻断热辐射\n兼具优异抗震与防穿刺机械强度", "定向拦截"),
                ("在保证整包能量密度仅损失 1.8% 下实现零热蔓延交付。", "高密安全"),
            ),
        ),
        # s9 (radial)
        DemoContentSlideSpec(
            section_name="2.2 四维工程子系统关键技术指标",
            eyebrow="PART 02 · SUBSYSTEMS",
            title="2.2 四维工程子系统关键技术指标",
            takeaway="明确传感精度、通信延迟、阻隔导热与整包集成四大工程约束与验收红线",
            layout_id=LayoutId.pdf_radial_4corner_ring,
            insights=(
                ("微应变产气传感", "对内部微鼓包形变响应精度达 0.02 mm\n较常规电压监测早获故障前兆", "形变捕捉"),
                ("隔离 CAN-FD 总线", "单包 24 节电芯采样总轮询周期 < 50ms\n极端短路下维持可靠帧校验", "高可靠通信"),
                ("复合相变气凝胶", "600 ℃ 下维持完整骨架不坍塌\n导热系数 0.019 W/(m·K)", "耐高温膜"),
                ("宽温热管理联动", "预警触发同步开启液冷强循旁路\n快速带走热点局部累积热量", "液冷联动"),
            ),
        ),
        # s10 (banner) -> roadmap_4stage
        DemoContentSlideSpec(
            section_name="2.3 边缘安全控制器信号流与硬件部署拓扑",
            eyebrow="PART 02 · HARDWARE TOPOLOGY",
            title="2.3 边缘安全控制器信号流与硬件部署拓扑",
            takeaway="通过本地采集前端与高优先级中断总线联动，确保失控前兆发生后 120ms 内完成切流",
            layout_id=LayoutId.pdf_banner_dualfig_bottom,
            insights=(
                ("双级冗余断路", "预警 1 级执行均衡降额保护\n确认 2 级在 120ms 内物理分断主继电器", "双级切流"),
                ("低功耗待机巡检", "静置存储期传感器每分钟唤醒 1 次\n全年自耗电低于包总容量 0.8%", "极低功耗"),
            ),
            fig_kind="mech",
            fig_param="roadmap_4stage",
            fig_caption="Fig. 10  电芯异常多参量采集—判别—主动响应四阶段链路",
        ),
        # s12 (swimlane_roadmap_grid) -> cs_roc_curve
        DemoContentSlideSpec(
            section_name="3.1 多温区热失控早期预警模型 ROC 验证",
            eyebrow="PART 03 · ROC VALIDATION",
            title="3.1 多温区热失控早期预警模型 ROC 验证",
            takeaway="全温区 180 组异常与正常工况回放验证中，融合诊断模型 AUROC 达 0.962 且零漏警",
            layout_id=LayoutId.swimlane_roadmap_grid,
            insights=(
                ("零漏报严苛底线", "针对针刺、过充与内短路三类诱因全数检出\n在提前 60 秒窗口保持 100% 召回", "100% 检出"),
                ("寒区误报显著消除", "对比纯电压阈值法误警率由 6.8% 降至 0.3%\n满足无人值守储能电站标准", "误报 <0.3%"),
                ("ROC 曲线下面积领先传统算法超 0.14。", "高精度识别"),
            ),
            kpis=(("模型 AUROC", "0.962", "s1"), ("误报率", "0.3%", "s2")),
            fig_kind="origin",
            fig_param="cs_roc_curve",
            fig_data={
                "labels": [
                    "Fusion-Net (AUC = 0.962)",
                    "Temp+dT/dt (AUC = 0.894)",
                    "Impedance Only (AUC = 0.858)",
                    "Voltage Rule (AUC = 0.812)",
                ],
            },
            fig_caption="Fig. 12  180 组多温区故障回放测试受试者工作特征曲线",
        ),
        # s13 (left hero right 3stack) -> dual header / bar
        DemoContentSlideSpec(
            section_name="3.2 模组级过充与加热失控阻隔实测",
            eyebrow="PART 03 · MODULE TEST",
            title="3.2 模组级过充与加热失控阻隔实测",
            takeaway="完成 8 节串联模组侧壁 350W 强制加热失控试验，全过程明火未波及邻排电芯",
            layout_id=LayoutId.pdf_left_hero_fig_right_3stack,
            insights=(
                ("结构完整不穿孔", "高温气流冲刷下阻隔板碳化而不粉化\n阻断炽热颗粒直接喷射点燃相邻包", "防喷射"),
                ("热量传递延迟 >15m", "为应急消防喷淋与电站运维留出充裕窗口\n超过国标基础要求 3 倍", "超标 3 倍"),
                ("集成质量代偿极低", "整套安全屏障仅增加模组重量 2.1%\n不显著拖累系统能量密度目标", "超轻量化"),
            ),
            fig_kind="origin",
            fig_param="paired_gain_bar",
            fig_data={
                "categories": ["-30°C", "0°C", "25°C", "65°C"],
                "control": [420.0, 448.0, 480.0, 495.0],
                "this_work": [68.0, 79.0, 92.0, 108.0],
                "control_label": "No Barrier (°C)",
                "work_label": "With Barrier (°C)",
                "ylabel": "Adjacent Peak Temp (°C)",
            },
            fig_caption="Fig. 13  不同环境温度下相邻电芯峰值温度拦截实测",
        ),
        # s14 (dual header) -> violin box
        DemoContentSlideSpec(
            section_name="3.3 -30~65 ℃ 宽温域循环一致性评估",
            eyebrow="PART 03 · CYCLING STABILITY",
            title="3.3 -30~65 ℃ 宽温域循环一致性评估",
            takeaway="加装薄型传感与阻隔片后电芯温差分布更集中，500 次宽温循环容量保持达 91.8%",
            layout_id=LayoutId.pdf_dual_header_fig_cards,
            insights=(
                ("温度分布均匀性改善", "高导热均温翼与隔热主层协同\n满倍率放电单体间极差压缩至 2.4 ℃", "均温性优"),
                ("传感件耐受零脱落", "经历千次高低温交变冲击与振动台试验\n内阻采集信道信噪比保持稳定", "耐振耐温"),
                ("容量保持", "500 周保持 91.8%（对比基线无损）", "91.8%"),
                ("误触发次数", "千小时运行记录零次误保护切流", "0 误报"),
            ),
            kpis=(("91.8%", "500周保持", "s1"), ("2.4 °C", "模组温差", "s2"), ("0 次", "误触发", "s3")),
            fig_kind="origin",
            fig_param="origin_violin_box",
            fig_caption="Fig. 14  四个典型温区测试组别的模组响应稳定度小提琴箱线图",
        ),
        # s15 (tri column)
        DemoContentSlideSpec(
            section_name="3.4 项目结题核心关键指标达成对比",
            eyebrow="PART 03 · KPI REVIEW",
            title="3.4 项目结题核心关键指标达成对比",
            takeaway="结题实测在预警提前时间、导热系数与整包空间利用率三项均超额完成合同指标",
            layout_id=LayoutId.pdf_tri_column_fig_cards,
            insights=(
                ("早期秒级预警", "提前 96.4 秒精确识别\n超过任务书 60 秒指标", "超额 60%"),
                ("极低导热阻隔", "复合片导热 0.019 W/m·K\n阻止相邻单体热量蔓延", "零蔓延"),
                ("体积损耗极小", "仅占用模组空间 1.8%\n兼顾高能量密度交付", "超轻量化"),
                ("各项结题硬指标 100% 达标通过第三方复测", "结题达标"),
            ),
            kpis=(("预警提前", "96.4 s", "s1"), ("热障厚度", "2.0 mm", "s2"), ("体积占用", "1.8%", "s3")),
            fig_kind="origin",
            fig_param="nature_horizontal_ranked",
            fig_data={
                "labels": ["Target Req", "Mica Sheet", "Ceramic Pad", "Phase Change", "QME-Barrier"],
                "values": [60.0, 72.0, 79.0, 86.0, 96.4],
                "xlabel": "Safety Retention Score (%)",
            },
        ),
        # s17 (concentric_target_layers) -> nature_step_drop_zoom
        DemoContentSlideSpec(
            section_name="4.1 故障树降维与系统误报归因压降",
            eyebrow="PART 04 · DIAGNOSTICS",
            title="4.1 故障树降维与系统误报归因压降",
            takeaway="逐项引入温度补偿、内阻基线滤波与双表决机制，系统累计异常误报率下降至 0.3%",
            layout_id=LayoutId.concentric_target_layers,
            insights=(
                ("高频干扰有效滤除", "消除逆变器 PWM 高频纹波叠加干扰，底噪峰峰值压缩 68%", "滤波降噪"),
                ("双模表决容错机制", "电学特征与热变形同时满足阈值逻辑，隔离单点传感器漂移", "冗余表决"),
                ("现场运维可追溯", "自动截取故障前 120 秒毫秒级黑匣子波形助力电站定界", "黑匣追溯"),
            ),
            fig_kind="origin",
            fig_param="nature_step_drop_zoom",
            fig_data={
                "categories": ["Raw", "+Filter", "+TempCal", "+Strain", "Vote-1", "QME-Sys"],
                "values": [6.8, 4.1, 2.5, 1.4, 0.7, 0.3],
                "ylabel": "False Alarm Rate (%)",
            },
            fig_caption="Fig. 17  四级滤波与冗余表决引入后的系统误报率阶梯压降",
        ),
        # s18 (gantt)
        DemoContentSlideSpec(
            section_name="4.2 工程交付清单与 2027 示范应用计划",
            eyebrow="PART 04 · DELIVERY MATRIX",
            title="4.2 工程交付清单与 2027 示范应用计划",
            takeaway="完成控制器样机、复合阻隔片与测试报告全套交付，下一步推进百千瓦时级电站挂网试运行",
            layout_id=LayoutId.pdf_gantt_5yr_matrix,
            insights=(
                ("硬件样机交付", "交付 4 套工程化 BMS 安全预警板卡", "硬件交付"),
                ("隔热片中试", "打通连续卷对卷 2mm 复合膜裁切工艺", "中试工艺"),
                ("电站示范挂网", "接入北方寒区 100kWh 固态储能样机柜", "现场示范"),
                ("标准规范编制", "参与团体固态电池热管理安全技术规程编写", "标准沉淀"),
            ),
            table_headers=("交付模块", "2026 Q4", "2027 Q1", "2027 Q2", "2027 Q3", "2027 Q4"),
            table_rows=(
                ("硬件样机", "板卡交付：完成 4 套隔离预警主板封测", "-", "-", "-", "-"),
                ("材料中试", "-", "连续涂布：完成百平米复合阻隔膜制备", "-", "-", "-"),
                ("寒区挂网", "-", "-", "电站试运行：百千瓦时储柜冬季实测", "-", "-"),
                ("标准编制", "-", "-", "-", "团标起草：整理多温区安全分级评价指南", "长效运维"),
            ),
        ),
        # s19 (ascending timeline)
        DemoContentSlideSpec(
            section_name="4.3 项目结题结论与下一阶段展望",
            eyebrow="PART 04 · OUTLOOK",
            title="4.3 项目结题结论与下一阶段展望",
            takeaway="全面验证主动早期预警与轻量复合阻隔可行性，向大规模工商业储能安全迈进",
            layout_id=LayoutId.pdf_ascending_4step_timeline,
            insights=(
                ("传感突破", "10Hz 内阻融合提前 96s 捕获异常", "已交付"),
                ("材料定型", "2mm 气凝胶阻隔热蔓延延迟 >15m", "已交付"),
                ("测试验收", "全温域零级联与 0.3% 超低误报", "已通过"),
                ("工程推广", "面向高密度储充一体站挂网验证", "展望"),
            ),
            kpis=(("已完成", "已完成", "s1"), ("已定型", "已定型", "s2"), ("已验收", "已验收", "s3"), ("2027+", "2027+", "s4")),
        ),
    ),
    closing_title="敬请各位评审专家审阅与指导",
    closing_subtitle="宽温域固态储能电芯热失控预警与阻隔系统 · XX（启明能源工程研究院）",
)


# ---------------------------------------------------------------------------
# Batch 1 High-Craft 20-Page Templates (06 Glassmorphism, 07 Morandi, 08 Bento)
# Strictly 13 distinct non-repeating content layouts + zero personal names + isSyntheticDemo=True
# ---------------------------------------------------------------------------

_PACK06_GLASS_DOC = SyntheticDemoDocument(
    doc_id="demo_06_lumina_os3",
    template_pack_id=TemplatePackId.glassmorphism_lumen,
    domain_tag="科技产品发布",
    deck_title="Lumina OS 3.0：跨终端工作流协作引擎发布",
    deck_subtitle="HYPERMESH SYNC · LOCAL-FIRST ARCHITECTURE · ZERO-LATENCY HANDOFF",
    author="Lumina 产品团队",
    advisor="",
    affiliation="Lumina Labs 光屿软件实验室",
    monogram="LUM",
    major_label="跨终端协作操作系统",
    discipline="cs_engineering",
    scenario=ScenarioType.group_meeting,
    parts=(
        DemoPartMeta("01", "多端割裂痛点与产品愿景", "VISION & USER FRICTION", "产品愿景", 3),
        DemoPartMeta("02", "HyperMesh 分布式核心架构", "HYPERMESH ARCHITECTURE", "核心架构", 3),
        DemoPartMeta("03", "基准性能实测与体验跃升", "PERFORMANCE & PARETO", "实测表现", 5),
        DemoPartMeta("04", "开放生态与发布路线图", "ECOSYSTEM & ROADMAP", "发布路线", 2),
    ),
    slides=(
        # 1. bento_mosaic_grid (#04)
        DemoContentSlideSpec(
            section_name="1.1 跨设备协作的核心效率基准",
            eyebrow="PART 01 · VISION BENCHMARK",
            title="1.1 跨设备协作的核心效率基准",
            takeaway="Lumina OS 3.0 将跨终端工作流接力耗时由分钟级压降至 38ms 瞬时恢复，大幅消减上下文切换损耗",
            layout_id=LayoutId.bento_mosaic_grid,
            insights=(
                ("瞬时会话接力", "桌面端未完图表与批注 38ms 无缝接续至平板\n告别反复导出文件与网盘中转", "38ms"),
                ("本地优先缓存", "断网状态全量文档可离线秒开与编辑\n网络恢复后自动完成亚秒级增量合并", "离线可用"),
                ("极低唤醒功耗", "后台意图监听日均耗电低于整机 1.2%\n长续航轻薄本亦可全天常驻", "1.2% 功耗"),
                ("零感密钥沙箱", "端到端局部状态同步全程硬件加密\n工作区私有素材零公有云明文留存", "隐私安全"),
            ),
            kpis=(("38 ms", "跨端接力", "s1"), ("-64%", "延迟降幅", "s2")),
            fig_kind="origin",
            fig_param="nature_horizontal_ranked",
            fig_data={
                "labels": ["Email Sync", "Cloud Drive", "QR Handoff", "v2.0 Sync", "Lumina 3.0"],
                "values": [28.0, 44.0, 61.0, 76.0, 96.0],
                "colors": ["#B3C7E2", "#9AB6DA", "#7E9AC2", "#5276AD", "#2B518F"],
                "xlabel": "Handoff Continuity Index (%)",
            },
            icon_tokens=("zap", "layers", "shield-check"),
            diagram_data={
                "telemetry": [
                    ("首帧状态同步延迟", "38 ms (P95)", 0.92),
                    ("CRDT 增量压缩比", "96.8%", 0.96),
                ],
                "artwork_slot": "wafer_core",
            },
        ),
        # 2. pdf_butterfly_vs (#05)
        DemoContentSlideSpec(
            section_name="1.2 传统云端同步 vs 实时意图接力",
            eyebrow="PART 01 · PARADIGM SHIFT",
            title="1.2 传统云端同步 vs 实时意图接力",
            takeaway="抛弃“整包上传再拉取”的笨重云同步模型，转向仅传递增量状态意图的局域直连协议",
            layout_id=LayoutId.pdf_butterfly_vs,
            insights=(
                ("整文件锁死阻塞", "多人或双端修改同一文档易触发冲突副本\n版本命名混乱难以回溯合并", "版本冲突"),
                ("公网往返高延迟", "十兆级素材须先上传对象存储再二次下载\n弱网会议室等待耗时动辄数分钟", "弱网阻塞"),
                ("应用上下文丢失", "仅同步文件本体而丢失滚动位置与选中态\n切换设备后须重新定位编辑点", "状态断裂"),
                ("CRDT 亚毫秒合并", "无冲突复制数据类型支持双端并发编辑\n字符与图元级微操零覆盖冲突", "无冲突合并"),
                ("近场直连优先路由", "局域 P2P 信道直传 240MB/s 高速流媒体\n公网仅传输轻量校验元数据", "局域直连"),
                ("全现场光标延续", "完整迁移缩放比例、撤销栈与工具选中态\n实现真正意义上的一块连续画布", "现场连续"),
            ),
            kpis=(("传统\n云同步", "旧模式", "s1"), ("实时\n意图接力", "OS 3.0", "s2")),
        ),
        # 3. pdf_donut_3sector_right (#06)
        DemoContentSlideSpec(
            section_name="1.3 三大核心设计原则",
            eyebrow="PART 01 · DESIGN PILLARS",
            title="1.3 三大核心设计原则",
            takeaway="以零感切换、本地优先与隐私隔离为内核准则，重构新一代工作流底座",
            layout_id=LayoutId.pdf_donut_3sector_right,
            insights=(
                ("零感空间切换", "跨屏幕边界自动识别工作流上下文\n无需手动弹窗配对即可唤起接力面板", "零感切换"),
                ("本地优先执行", "95% 解析与排版算力运行于本机 NPU/CPU\n彻底摆脱网络波动对交互帧率的影响", "本地优先"),
                ("零信任隐私隔离", "每份文档独立生成一次性会话密钥环\n云端中继节点无法窥探任何明文载荷", "隐私隔离"),
                ("三原则共同保障创作者专注力不中断、核心资产完全可控。", "专注安全"),
            ),
        ),
        # 4. pdf_banner_dualfig_bottom (#08)
        DemoContentSlideSpec(
            section_name="2.1 HyperMesh 三层解耦协作引擎拓扑",
            eyebrow="PART 02 · HYPERMESH",
            title="2.1 HyperMesh 三层解耦协作引擎拓扑",
            takeaway="通过感知路由层、CRDT 状态内核层与多端渲染适配器三层解耦，统一桌面、平板与 Web 体验",
            layout_id=LayoutId.pdf_banner_dualfig_bottom,
            insights=(
                ("增量意图传输总线", "将界面交互拆分为原子操作指令流\n单次同步流量压降至传统快照的 3%", "增量指令"),
                ("跨端一致渲染内核", "共享统一矢量布局约束求解器与字体引擎\n彻底杜绝跨平台缩放换行漂移", "同源渲染"),
            ),
            fig_kind="mech",
            fig_param="cs_system_architecture",
            fig_data={
                "input_a": "Desktop & Tablet\nEvent Stream",
                "input_b": "Offline CRDT\nOp Log",
                "core_title": "HyperMesh Distributed Kernel",
                "fusion_block": "Zero-Conflict\nState Engine",
                "head": "Sub-40ms Sync\nAll Devices",
                "loss": "Local Keyring\nE2EE Sandbox",
            },
            mermaid_code="flowchart LR\nD[Desktop]-->H[HyperMesh Core]\nT[Tablet]-->H\nH-->C[CRDT Merge]\nC-->R[Unified Renderer]",
        ),
        # 5. mechanism_3col_flow (#09)
        DemoContentSlideSpec(
            section_name="2.2 状态增量同步与 CRDT 冲突消解链路",
            eyebrow="PART 02 · CRDT PIPELINE",
            title="2.2 状态增量同步与 CRDT 冲突消解链路",
            takeaway="采用因果向量时钟标定跨端操作偏序，实现离线并发改动上线后 100% 确定性收敛",
            layout_id=LayoutId.mechanism_3col_flow,
            insights=(
                ("本地操作即时入栈", "用户输入 120Hz 无阻塞响应，操作记录异步落盘\n零网络抖动卡顿", "零阻塞"),
                ("因果向量冲突消解", "利用混合逻辑时钟精准裁决并发移动与修改\n保留双方意图不被吞并", "确定收敛"),
                ("差分压缩帧回放", "仅广播差异 AST 节点，百页演示文稿增量更新小于 4KB\n瞬时刷新", "4KB 增量"),
            ),
            kpis=(("120 Hz", "本地帧率", "s1"), ("< 4 KB", "单次增量", "s2")),
            fig_kind="mech",
            fig_param="roadmap_4stage",
            mermaid_code="sequenceDiagram\nClientA->>LocalLog: Edit Op\nLocalLog->>Mesh: Delta 4KB\nMesh->>ClientB: Merge CRDT",
        ),
        # 6. pdf_radial_4corner_ring (#10)
        DemoContentSlideSpec(
            section_name="2.3 四重端到端安全沙箱与本地密钥环",
            eyebrow="PART 02 · PRIVACY SANDBOX",
            title="2.3 四重端到端安全沙箱与本地密钥环",
            takeaway="所有协作链路默认开启硬件级密钥隔离，确保研发手稿与商业分析零泄露风险",
            layout_id=LayoutId.pdf_radial_4corner_ring,
            insights=(
                ("硬件 Enclave 托管", "主密钥锁存于设备安全飞地不出芯片\n防止内存镜像窃取风险", "芯片托管"),
                ("一次性通道协商", "每次跨端接力建立独立前向安全会话密钥\n旧密钥即时销毁不可逆推", "前向安全"),
                ("细粒度权限撤回", "支持按单页面、单图表撤销外部协作者访问权\n即时失效本地缓存", "瞬时回收"),
                ("零落盘审计合规", "中继网关仅做密文透传，请求结束立即释放内存\n满足严格合规要求", "零留存"),
            ),
        ),
        # 7. pdf_left_hero_fig_right_3stack (#12)
        DemoContentSlideSpec(
            section_name="3.1 跨端接力延迟多版本对比（-64%）",
            eyebrow="PART 03 · LATENCY BENCHMARK",
            title="3.1 跨端接力延迟多版本对比（-64%）",
            takeaway="在 50MB、120MB、240MB 与 500MB 四档复杂工作区载荷下，接力耗时稳定降幅超 64%",
            layout_id=LayoutId.pdf_left_hero_fig_right_3stack,
            insights=(
                ("大模型工程冷启提速", "500MB 混合图文工程由 1,180ms 压降至 385ms\n消除切换等待感知", "提速 3x"),
                ("增量资源懒加载", "优先恢复视口可见元素与交互光标（38ms）\n后台流水线预取邻页缓存", "首屏优先"),
                ("抖动长尾显著收窄", "P99 长尾延迟由 2,400ms 收敛至 460ms\n拥塞网络下表现依然平稳", "低抖动"),
            ),
            fig_kind="origin",
            fig_param="nature_grouped_bar",
            fig_data={
                "categories": ["50MB", "120MB", "240MB", "500MB"],
                "series": [
                    {"name": "Lumina OS 2.0", "values": [240.0, 410.0, 690.0, 1180.0], "errors": [18.0, 26.0, 42.0, 68.0], "color": "#8EA9CD"},
                    {"name": "Lumina OS 3.0", "values": [86.0, 142.0, 238.0, 385.0], "errors": [6.0, 9.0, 14.0, 22.0], "color": "#2B518F"},
                ],
                "ylabel": "Full Workspace Handoff (ms)",
            },
            diagram_data={"artwork_slot": "prism_mesh"},
            fig_caption="Fig. 12  四档工作区体积下 Lumina OS 3.0 与 2.0 接力耗时实测对比",
        ),
        # 8. pdf_summary_left2_rightfig (#13)
        DemoContentSlideSpec(
            section_name="3.2 高并发文档协同吞吐收敛曲线",
            eyebrow="PART 03 · THROUGHPUT",
            title="3.2 高并发文档协同吞吐收敛曲线",
            takeaway="100 节点并发高频编辑场景下，事件广播合并速率呈平滑对数增长并稳定收敛",
            layout_id=LayoutId.pdf_summary_left2_rightfig,
            insights=(
                ("百人协同不卡顿", "事件批处理窗口将每秒万次微操折叠合并\nCPU 占用保持在 12% 以下", "百人并发"),
                ("断线重连零尖峰", "引入随机退避与断点续传状态摘要向量\n防止集体上线引发同步风暴", "抗风暴"),
                ("并发协同吞吐较上代提升 2.8 倍。", "吞吐跃升"),
            ),
            kpis=(("并发节点", "100+", "s1"), ("合批压缩", "94.2%", "s2")),
            fig_kind="origin",
            fig_param="kinetics_spline",
            fig_data={
                "x": [1, 5, 10, 20, 40, 60, 80, 100],
                "series": [
                    {"name": "OS 3.0 HyperMesh", "y": [100, 99, 98, 97, 96, 95, 94, 94], "marker": "o", "hollow": False, "color": "#2B518F"},
                    {"name": "OS 2.0 Hub", "y": [100, 94, 86, 74, 58, 46, 38, 33], "marker": "s", "hollow": True, "color": "#7E9AC2"},
                    {"name": "Poll Fallback", "y": [96, 82, 68, 51, 36, 27, 21, 18], "marker": "^", "hollow": True, "color": "#94A3B8"},
                ],
                "xlabel": "Concurrent Editors",
                "ylabel": "Sub-100ms Sync SLA Rate (%)",
                "peak_note": "94% SLA @ 100 peers",
            },
            fig_caption="Fig. 13  不同并发人数下亚百毫秒同步达标率走势",
        ),
        # 9. three_line_table (#14)
        DemoContentSlideSpec(
            section_name="3.3 四类终端运行时资源占用对照表",
            eyebrow="PART 03 · RESOURCE PROFILE",
            title="3.3 四类终端运行时资源占用对照表",
            takeaway="得益于统一 Rust 轻量化内核，各形态终端内存驻留均较 2.0 版本压降 40% 以上",
            layout_id=LayoutId.three_line_table,
            insights=(
                ("桌面全功能端", "4K 视网膜高刷画布内存常驻降至 210 MB", "减半内存"),
                ("移动端轻量化", "平板与手机端冷启耗时均突破 0.35 秒", "瞬时冷启"),
                ("Web 汇编同源", "浏览器沙箱通过 WebAssembly 保持 94% 原生速度", "跨端一致"),
            ),
            table_headers=("终端形态", "常驻内存 (MB)", "冷启耗时 (s)", "接力首屏 (ms)", "60帧达标率"),
            table_rows=(
                ("桌面端 Desktop", "210", "0.42", "38", "99.4%"),
                ("平板端 Tablet", "165", "0.34", "42", "98.8%"),
                ("移动端 Mobile", "118", "0.28", "46", "98.2%"),
                ("网页端 WebAssembly", "142", "0.56", "54", "96.5%"),
            ),
            table_caption="Table 1  Lumina OS 3.0 四类终端实测资源与流畅度对照（最优值加粗）",
            highlight_best=True,
        ),
        # 10. quadrant_2x2_matrix (#15)
        DemoContentSlideSpec(
            section_name="3.4 能耗与响应延迟帕累托前沿实测",
            eyebrow="PART 03 · PARETO FRONTIER",
            title="3.4 能耗与响应延迟帕累托前沿实测",
            takeaway="通过自适应频率调节与局部脏区重绘，OS 3.0 在最低日均耗电下取得最高响应评分",
            layout_id=LayoutId.quadrant_2x2_matrix,
            insights=(
                ("低能耗高响应区", "OS 3.0 独占右上帕累托最优区间\n较同类协同工具节电 38%", "帕累托最优"),
                ("脏区增量重绘", "静态画布区域帧率自动挂起至 0Hz\n仅编辑区域以 120Hz 渲染", "局部刷新"),
                ("零后台空转唤醒", "采用事件中断替代高频轮询\n休眠时段 CPU 占用严格归零", "零空转"),
                ("NPU 矢量加速", "复杂图形平滑与模糊滤镜卸载至神经单元\n释放主核热余量", "硬件卸载"),
            ),
            kpis=(("-38%", "功耗降幅", "s1"), ("98.8%", "60Hz稳态", "s2")),
            fig_kind="origin",
            fig_param="benchmark_scatter",
            fig_data={"xlabel": "Idle Power Overhead (% Battery/Day)", "ylabel": "Responsiveness Score (%)"},
        ),
        # 11. pdf_tri_column_fig_cards (#16)
        DemoContentSlideSpec(
            section_name="3.5 核心高频场景提效实测",
            eyebrow="PART 03 · SCENARIO GAINS",
            title="3.5 核心高频场景提效实测",
            takeaway="内部千人试点显示，跨屏纪要整理、多图接力与离线批注三大场景平均提效超 2.3 倍",
            layout_id=LayoutId.pdf_tri_column_fig_cards,
            insights=(
                ("会议即时纪要", "语音笔记与平板手写批注秒级汇入桌面大纲\n整理周期缩短 62%", "缩短 62%"),
                ("设计素材接力", "手机拍摄的图表原件自动去边并入页\n省去线缆与聊天转发", "秒级入页"),
                ("差旅离线编辑", "高铁断网连续改稿 3 小时零数据丢失\n出站秒级完成团队合流", "零丢稿"),
                ("核心日常流转效率综合提升 2.3 倍", "试点实证"),
            ),
            kpis=(("纪要提效", "2.6x", "s1"), ("入页耗时", "1.4 s", "s2"), ("合流成功率", "100%", "s3")),
            fig_kind="origin",
            fig_param="paired_gain_bar",
            fig_data={
                "categories": ["Minutes", "Asset Sync", "Offline", "Review"],
                "control": [42.0, 35.0, 48.0, 51.0],
                "this_work": [89.0, 92.0, 96.0, 88.0],
                "control_label": "v2.0 Flow",
                "work_label": "OS 3.0",
                "colors": ["#7E9AC2", "#2B518F"],
                "ylabel": "Efficiency Score (%)",
            },
        ),
        # 12. step_ladder_evolution (#18)
        DemoContentSlideSpec(
            section_name="4.1 开发者 SDK 与插件生态四阶演进",
            eyebrow="PART 04 · ECOSYSTEM",
            title="4.1 开发者 SDK 与插件生态四阶演进",
            takeaway="分四步开放本地意图总线、跨端渲染组件与安全插件沙箱，赋能外部效率工具集成",
            layout_id=LayoutId.step_ladder_evolution,
            insights=(
                ("开放数据契约", "发布开源 Schema 与增量日志规范，支持一键接入", "STAGE 01"),
                ("跨端组件库", "推出轻量响应式卡片与细线图标系统，免适配多端", "STAGE 02"),
                ("安全扩展市场", "上线签名校验插件沙箱与本地权限分级提示", "STAGE 03"),
                ("原生协作网络", "实现跨应用跨设备工作流节点无缝串联", "STAGE 04"),
            ),
            kpis=(("120+", "首批开发者", "s1"), ("18 ms", "插件沙箱开销", "s2")),
            fig_kind="origin",
            fig_param="cs_roc_curve",
            fig_data={
                "labels": [
                    "OS 3.0 SDK (96.2%)",
                    "Bridge API (91.4%)",
                    "Legacy IPC (86.0%)",
                    "Manual Export (78.5%)",
                ],
            },
        ),
        # 13. pdf_ascending_4step_timeline (#19)
        DemoContentSlideSpec(
            section_name="4.2 2026 Q4–2027 Q3 公测与全量升级排期",
            eyebrow="PART 04 · RELEASE TIMELINE",
            title="4.2 2026 Q4–2027 Q3 公测与全量升级排期",
            takeaway="按公测反馈、SDK 开放、桌面全量到企业私有部署四步平稳推进版本升级",
            layout_id=LayoutId.pdf_ascending_4step_timeline,
            insights=(
                ("公测启航", "开放开发者与先锋团队 3.0 抢先体验版", "内测收集"),
                ("SDK 开放", "发布 HyperMesh 协议文档与插件脚手架", "生态共建"),
                ("全量升级", "桌面、平板与 Web 全渠道无缝 OTA 推送", "全量覆盖"),
                ("企业部署", "上线本地零留存中继网关镜像与运维台", "企业交付"),
            ),
            kpis=(("2026 Q4", "2026 Q4", "s1"), ("2027 Q1", "2027 Q1", "s2"), ("2027 Q2", "2027 Q2", "s3"), ("2027 Q3", "2027 Q3", "s4")),
        ),
    ),
    closing_title="探索无界协作 · Lumina OS 3.0",
    closing_subtitle="Lumina 产品团队 · Lumina Labs 光屿软件实验室（2026）",
)


_MCC950_SMILES = "CC(C)(O)c1cc(S(=O)(=O)NC(=O)Nc2c3CCCc3cc4CCCc24)cs1"
_DOPAMINE_SMILES = "NCCc1ccc(O)c(O)c1"
_CATECHIN_SMILES = "Oc1cc(O)c2c(c1)O[C@H](c1ccc(O)c(O)c1)[C@@H](O)C2"

_PACK07_MORANDI_DOC = SyntheticDemoDocument(
    doc_id="demo_07_epigenetic_nlrp3",
    template_pack_id=TemplatePackId.morandi_atelier,
    domain_tag="文献精读",
    deck_title="中脑多巴胺能表观修饰 H3Q5dop 与小分子探针 MCC950 文献精读",
    deck_subtitle="CHROMATIN DOPAMINYLATION & NLRP3 INHIBITION · SYNTHETIC PAPER BREAKDOWN",
    author="文献精读组",
    advisor="",
    affiliation="星澜神经表观研读社",
    monogram="XL",
    major_label="神经表观药理 · 顶刊精读",
    discipline="chem_pharma",
    scenario=ScenarioType.literature_review,
    parts=(
        DemoPartMeta("01", "研究背景与科学问题", "BACKGROUND & QUESTION", "研究背景", 3),
        DemoPartMeta("02", "染色质多巴胺化机制", "H3Q5dop & SYNAPSE AXIS", "分子机制", 3),
        DemoPartMeta("03", "探针验证与多维证据", "MCC950 PROBE & ASSAYS", "实验证据", 4),
        DemoPartMeta("04", "因果闭环与临床转化", "CAUSAL RESCUE & OUTLOOK", "总结展望", 3),
    ),
    slides=(
        # 1. lit_overview_dual_card (#04) -> MCC950 Chem2D + Synapse Watercolor Cover Story
        DemoContentSlideSpec(
            section_name="1.1 中脑伏隔核表观记忆与探针切入",
            eyebrow="01 · PAPER BREAKDOWN",
            title="1.1 腹侧被盖区 H3Q5dop 累积驱动突触长期易化",
            takeaway="多巴胺除作为突触递质外，可经 TGM2 催化共价修饰组蛋白 H3Q5，写入慢性神经炎性表观记忆",
            layout_id=LayoutId.lit_overview_dual_card,
            insights=(
                ("表观编码重识别", "中脑 VTA 多巴胺能神经元在持续应激后富集 H3Q5dop 修饰\n推动突触重塑基因开放", "H3Q5dop 写入"),
                ("小分子协同探针", "高选择性 NLRP3 炎性小体抑制剂 MCC950 阻断下游微胶质放大\nIC50 低至 7.5 nM", "MCC950 协同"),
            ),
            kpis=(("7.5 nM", "NLRP3 IC50", "s1"), ("+3.8x", "VTA H3Q5dop", "s2")),
            fig_kind="chem2d",
            fig_param=_MCC950_SMILES,
            fig_caption="Fig. 4  ChemDraw ACS-1996 · 选择性炎性小体抑制探针 MCC950 结构式",
            diagram_data={
                "progress_rows": [
                    ("VTA 区 H3Q5dop 富集度", "3.8x vs Baseline", 0.84),
                    ("MCC950 微胶质渗入率", "Kp,brain = 0.58", 0.72),
                ],
                "artwork_slot": "synapse_hub",
            },
        ),
        # 2. dual_compare_cards (#05) -> 4-stage Disease Progression + 3 Core Questions
        DemoContentSlideSpec(
            section_name="1.2 领域痛点对照与核心科学问题",
            eyebrow="01 · RESEARCH GAP",
            title="1.2 从传统单胺递质视角跃迁至染色质多巴胺化闭环",
            takeaway="单一阻断多巴胺受体无法抹除慢性转录重编程，亟需上游表观干预叠加炎性微环境平息",
            layout_id=LayoutId.dual_compare_cards,
            insights=(
                ("常规抗炎阻断有限", "传统大分子抗体难以穿越血脑屏障，病灶暴露低于 1.5%\n停药后症状快速反弹", "BBB < 1.5%"),
                ("受体拮抗脱靶痛点", "广谱 D2 受体拮抗剂伴随锥体外系运动副反应\n难以维持长周期耐受治疗", "安全窗窄"),
                ("双靶表观炎性阻断", "靶向 H3Q5dop 写入节点并联合 MCC950 精准压制 IL-1β\n重构长程突触可塑性", "表观+抗炎"),
            ),
            kpis=(("Q1", "TGM2 修饰窗口", "s1"), ("Q2", "MCC950 阻断阈值", "s2")),
            fig_kind="origin",
            fig_param="paired_gain_bar",
            fig_data={
                "categories": ["VTA Synapse", "NAc Firing", "IL-1b Ctrl", "Cogn. Index"],
                "control": [41.0, 38.0, 32.0, 44.0],
                "this_work": [86.0, 89.0, 93.0, 88.0],
                "control_label": "Monotherapy",
                "work_label": "MCC950 + Epig.",
                "colors": ["#5E80AC", "#C86D51"],
                "ylabel": "Neuro-Homeostasis Score (%)",
            },
            diagram_data={
                "stages": [
                    ("慢性应激刺激", "中脑 VTA 持续放电", "01"),
                    ("H3Q5dop 累积", "核内谷氨酰胺转胺", "02"),
                    ("NLRP3 微环境", "IL-1b 级联放大 3.4x", "03"),
                    ("突触稳态失衡", "神经环路可塑性衰退", "04"),
                ],
            },
        ),
        # 3. concentric_target_layers (#06) -> Dopamine covalent probe & nuclear pathway
        DemoContentSlideSpec(
            section_name="1.3 核内多巴胺与 TGM2 催化袋靶向结构特征",
            eyebrow="01 · TARGET AXIS",
            title="1.3 内源多巴胺分子与染色质修饰催化袋分层",
            takeaway="内源儿茶酚乙胺在 TGM2 活性半胱氨酸口袋中通过氢键精准定向，触发组蛋白谷氨酰胺转胺反应",
            layout_id=LayoutId.concentric_target_layers,
            insights=(
                ("核心层：Dopamine 邻苯二酚环", "双酚羟基参与质子穿梭，高选择性识别 H3 N 端 Q5 位点", "内源供体"),
                ("中环层：H3K4me3 双价协同", "Q5dop 与邻近 K4 三甲基化协同募集 WDR5 复合体开放染色质", "双价读取"),
                ("外环层：环路突触输出", "调控 Fosb 与 Nr4a1 早期即刻基因转录，锁定长期适应性行为", "环路输出"),
            ),
            kpis=(("MW 153.2", "Dopamine 分子量", "s1"), ("Kd 1.4 uM", "TGM2 亲和力", "s2")),
            fig_kind="chem2d",
            fig_param=_DOPAMINE_SMILES,
            fig_caption="Fig. 6  ChemDraw ACS-1996 · 介导染色质共价修饰的内源分子 Dopamine",
        ),
        # 4. bg_top_summary_3box (#08) -> Three key experimental axes & VTA grouped bar
        DemoContentSlideSpec(
            section_name="2.1 论文三大验证维度与实验体系拆解",
            eyebrow="02 · STUDY DESIGN",
            title="2.1 化学遗传、单细胞组学与电生理三线互证框架",
            takeaway="原文构建病毒定点突变（H3Q5A）、全脑澄清成像与膜片钳微电流检测三维实证架构",
            layout_id=LayoutId.bg_top_summary_3box,
            insights=(
                ("位点突变特异性锁定", "构建腺相关病毒载体特异性表达 H3Q5A 不可修饰突变体，直接阻断表观写入。", "定点突变"),
                ("NLRP3 炎性小体抑制", "联合 10 mg/kg 口服级探针 MCC950 阻断微胶质 Caspase-1 活化及 IL-1β 释放。", "炎性平息"),
                ("全脑单细胞开放图谱", "ATAC-seq 与 snRNA-seq 联合解析 VTA—NAc 投射亚群基因调控可及性变化。", "单细胞组学"),
            ),
            kpis=(("n = 48", "样本队列规模", "s1"), ("94.2%", "突变阻断效率", "s2")),
            fig_kind="origin",
            fig_param="nature_grouped_bar",
            fig_data={
                "categories": ["H3Q5dop", "IL-1b", "Caspase-1", "PSD-95"],
                "series": [
                    {"name": "Stress Model", "values": [92.0, 88.0, 85.0, 41.0], "errors": [4.2, 3.8, 4.1, 2.8], "color": "#5E80AC"},
                    {"name": "H3Q5A + MCC950", "values": [18.0, 22.0, 24.0, 91.0], "errors": [1.8, 2.1, 2.0, 3.2], "color": "#132C4E"},
                ],
                "ylabel": "Relative Normalized Index (%)",
            },
        ),
        # 5. pdf_center_fig_dual_wings (#09) -> Cell organelle watercolor + Dose-response curve
        DemoContentSlideSpec(
            section_name="2.2 关键发现一：从突触膜到核小体的跨尺度级联",
            eyebrow="02 · CASCADE FINDING",
            title="2.2 跨尺度分子级联：胞质炎性平息协同核小体解锁",
            takeaway="MCC950 在纳摩尔浓度半数抑制 NLRP3，并通过下调氧化应激间接抑制 TGM2 过度活化",
            layout_id=LayoutId.pdf_center_fig_dual_wings,
            insights=(
                ("跨膜高效渗透入脑", "探针 MCC950 脑血分配比达 0.58\n精准蓄积于活化胶质微区", "高入脑比"),
                ("线粒体 ROS 清除", "阻止 mtDNA 外泄至胞质\n阻断 ASC 斑点寡聚化组装", "阻止寡聚"),
                ("核内谷氨酰胺保护", "抑制应激诱发的 TGM2 转位入核\n避免 H3Q5 不可逆过度修饰", "核内保护"),
                ("神经胶质稳态重塑", "海马微环境 Bdnf 分泌回升\n促进树突棘密度恢复 2.1 倍", "树突再生"),
            ),
            fig_kind="origin",
            fig_param="origin_dose_response",
            fig_data={"seed": 702, "colors": ["#132C4E", "#C86D51", "#5E80AC"]},
            fig_caption="Fig. 9  MCC950 抑制原代胶质细胞 IL-1β 释放剂量-效应拟合（IC50 = 7.5 nM）",
            diagram_data={"artwork_slot": "cell_pathway"},
        ),
        # 6. funnel_screening_flow (#10) -> Stepwise screening & ROC
        DemoContentSlideSpec(
            section_name="2.3 探针结构优选与血脑渗透四阶漏斗",
            eyebrow="02 · PROBE SCREENING",
            title="2.3 四阶段药理筛选漏斗确立在体干预工具分子",
            takeaway="从 120 枚炎性小体候选配体中经活性、选择性、微粒体稳定与脑分布四重过滤锁定 MCC950",
            layout_id=LayoutId.funnel_screening_flow,
            insights=(
                ("高通量 THP-1 酶活筛选", "筛选 NLRP3 特异性抑制剂（IC50 < 20 nM）", "活性初筛"),
                ("NLRP1/AIM2 脱靶排除", "证实交叉抑酶选择性倍数大于 200 倍", "高选择性"),
                ("中枢 PAMPA 膜通透校准", "优选渗透系数 Pe > 8.5×10^-6 cm/s 分子", "透膜达标"),
                ("在体微型渗透泵给药验证", "确证长期脑室内稳态药浓无蓄积毒性", "安全稳态"),
            ),
            fig_kind="origin",
            fig_param="cs_roc_curve",
            fig_data={
                "labels": [
                    "MCC950 Probe (AUC = 0.971)",
                    "CY-09 Analog (AUC = 0.918)",
                    "OLT1177 Ctrl (AUC = 0.864)",
                    "Non-Selective (AUC = 0.782)",
                ],
                "colors": ["#132C4E", "#C86D51", "#5E80AC", "#9FB6D4"],
            },
        ),
        # 7. pdf_dual_header_fig_cards (#12) -> MCC950 3D Conformer + violin box
        DemoContentSlideSpec(
            section_name="3.1 探针 3D 结合构象与细胞因子抑制统计",
            eyebrow="03 · 3D CONFORMER & STATS",
            title="3.1 MCC950 三维空间构象及多维度药理指标分布",
            takeaway="二芳基磺酰脲骨架形成“L 型”刚性结合构象，紧锁 NLRP3 NACHT 结构域 Walker B 口袋",
            layout_id=LayoutId.pdf_dual_header_fig_cards,
            insights=(
                ("NACHT 结构域变构锁", "三环六氢吲达烯紧密占据疏水空腔\n阻碍 ATP 水解引发的构象展开", "变构锁定"),
                ("电生理突触放电恢复", "全细胞膜片钳显示 mEPSC 频率回升至基线 91%\n兴奋-抑制平衡重建", "放电恢复"),
                ("神经元凋亡下降", "Caspase-3 阳性率由 34% 降至 6.8%", "-80% 凋亡"),
                ("认知迷宫提升", "新物体识别辨别指数恢复至 0.74", "DI = 0.74"),
            ),
            kpis=(("7.5 nM", "IL-1b IC50", "s1"), ("91.2%", "mEPSC 恢复", "s2"), ("0.74", "认知识别指数", "s3")),
            fig_kind="chem3d",
            fig_param=_MCC950_SMILES,
            extra_figs=(
                ("origin", "origin_violin_box", {"seed": 707, "colors": ["#132C4E", "#C86D51", "#5E80AC", "#9FB6D4"]}, "小提琴分布检验"),
            ),
            fig_caption="Fig. 12  MCC950 Studio PBR 3D 球棍优势构象及各组突触响应分布",
        ),
        # 8. three_line_table (#13) -> Quantitative comparison hairline table + ranked bars
        DemoContentSlideSpec(
            section_name="3.2 多维炎性小体与表观标记对照三线表",
            eyebrow="03 · QUANTITATIVE TABLE",
            title="3.2 各干预分组关键生物标志物定量实测三线表",
            takeaway="联合组（H3Q5A + MCC950）在 H3K9ac 开放度、ATP 稳态与认知评分上同步取得最佳恢复",
            layout_id=LayoutId.three_line_table,
            insights=(
                ("炎性因子深度清零", "脑组织匀浆 IL-1β 由 184 pg/mg 压降至 28 pg/mg", "-84.8%"),
                ("突触蛋白完全复常", "突触后致密区 PSD-95 表达量恢复正常对照组 94%", "94% 复常"),
                ("单因素方差检验", "各对照组与干预组间均达 p < 0.001 统计学极显著", "p < 0.001"),
            ),
            table_headers=("干预分组", "IL-1b (pg/mg)", "H3Q5dop 丰度", "树突棘密度 (/10um)", "记忆评分"),
            table_rows=(
                ("Sham 对照组", "24.2 ± 2.8", "1.00 ×", "11.4 ± 0.9", "0.78"),
                ("应激炎症模型", "184.5 ± 14.2", "3.82 ×", "5.8 ± 0.7", "0.31"),
                ("MCC950 单药组", "46.8 ± 5.1", "2.64 ×", "8.6 ± 0.8", "0.59"),
                ("H3Q5A + MCC950", "28.4 ± 3.2", "1.08 ×", "10.9 ± 0.8", "0.74"),
            ),
            table_caption="Table 1  各实验分组炎症、表观修饰及神经结构功能定量指标三线汇总",
            highlight_best=True,
            fig_kind="origin",
            fig_param="nature_horizontal_ranked",
            fig_data={
                "labels": ["Stress Model", "D2 Antag.", "Vehicle", "MCC950", "Combo Rescue"],
                "values": [31.0, 44.0, 48.0, 74.0, 94.0],
                "colors": ["#9FB6D4", "#7D9EC7", "#5E80AC", "#132C4E", "#C86D51"],
                "xlabel": "Synaptic Structural Recovery Index (%)",
            },
            fig_caption="Fig. 13  不同干预路径对突触结构可塑性的修复排名",
        ),
        # 9. pdf_left_hero_fig_right_3stack (#14) -> Time-course synaptic rescue kinetics
        DemoContentSlideSpec(
            section_name="3.3 给药后 28 天表观稳态演化与长期持久性",
            eyebrow="03 · LONGITUDINAL KINETICS",
            title="3.3 停药观察窗口：表观重塑带来的 28 天持久神经保护",
            takeaway="早期表观干预不仅改善急性期症状，且在停药后第 28 天仍维持 > 82% 突触保护效应",
            layout_id=LayoutId.pdf_left_hero_fig_right_3stack,
            insights=(
                ("第 7 天炎性快速消退", "MCC950 干预 7 日内即可阻断微胶质旁分泌恶化循环\n脑区水肿明显回落", "7日起效"),
                ("第 14 天转录网重连", "ChIP-seq 显示突触脚手架基因簇出现稳定乙酰化正峰\n取代病理性 H3Q5dop", "转录重连"),
                ("第 28 天停药防复发", "停止系统给药两周后认知辨别指数保持基线 86% 以上\n验证表观持久性", "停药维持"),
            ),
            fig_kind="origin",
            fig_param="kinetics_spline",
            fig_data={
                "x": [0, 3, 7, 14, 21, 28],
                "series": [
                    {"name": "Combo Persistence", "y": [34, 52, 74, 86, 89, 87], "marker": "o", "hollow": False, "color": "#132C4E"},
                    {"name": "Acute Anti-Inflam.", "y": [34, 48, 66, 61, 49, 39], "marker": "s", "hollow": True, "color": "#C86D51"},
                    {"name": "Control Baseline", "y": [33, 35, 34, 36, 35, 34], "marker": "^", "hollow": True, "color": "#5E80AC"},
                ],
                "xlabel": "Days Post-Intervention Window",
                "ylabel": "Synaptic Function Index (%)",
                "peak_note": "87% retained @ Day 28",
            },
            fig_caption="Fig. 14  给药期间及停药后 28 天长程突触功能维持动力学轨迹",
        ),
        # 10. fishbone_cause_matrix (#15) -> Methodological critique & limitations
        DemoContentSlideSpec(
            section_name="3.4 原文实验局限性批注与可拓展改进路径",
            eyebrow="03 · CRITICAL APPRAISAL",
            title="3.4 审稿视角批判性解构：实验边界与后续补强方向",
            takeaway="原文在细胞亚型因果证据链条完整，但在跨性别队列与非人灵长类药代外推上仍有拓展空间",
            layout_id=LayoutId.fishbone_cause_matrix,
            insights=(
                ("性别二态性差异缺口", "正文主实验仅纳入雄性小鼠队列，雌性激素调控 TGM2 活性的交互有待补充", "补充雌性组"),
                ("共价修饰可逆去酶", "负责高效擦除 H3Q5dop 的去修饰酶候选蛋白尚未通过全基因组 CRISPR 定界", "去酶鉴真"),
                ("外周代偿毒理窗", "全身给药高剂量下对脾脏巨噬细胞免疫防御功能需长期病原菌攻毒验证", "外周免疫"),
                ("临床生物标志物", "需验证脑脊液或外周外泌体源磷酸化指标作为在体表观响应替代终点", "液体活检"),
            ),
            kpis=(("92%", "机理闭环度", "s1"), ("4 项", "关键延展点", "s2")),
        ),
        # 11. pdf_summary_left2_rightfig (#17) -> Single-cell firing swarm stat
        DemoContentSlideSpec(
            section_name="4.1 神经环路因果挽救全链条汇总",
            eyebrow="04 · CAUSAL RESCUE",
            title="4.1 多尺度因果挽救实验：突变体与探针互证确证必然性",
            takeaway="外源过表达 TGM2 逆转 MCC950 保护效应，正反双向证实多巴胺化修饰是关键枢纽节点",
            layout_id=LayoutId.pdf_summary_left2_rightfig,
            insights=(
                ("正向功能获得验证", "点突变 H3Q5A 即可在无药物条件下模拟出 68% 的突触保护表型\n确立位点充分性", "充分性验证"),
                ("反向过表达抵消", "在 VTA 回补野生型 TGM2 完全抵消表观收益，排除旁路非特异干扰", "必要性闭环"),
                ("多批单细胞定量差值稳定维持 p < 0.001。", "因果成立"),
            ),
            kpis=(("68.4%", "突变拟态效", "s1"), ("p<0.001", "双向挽救验证", "s2")),
            fig_kind="origin",
            fig_param="origin_bar_swarm_stat",
            fig_data={"seed": 711, "colors": ["#5E80AC", "#132C4E", "#C86D51", "#9FB6D4"]},
            fig_caption="Fig. 17  正向敲低、药理干预与反向回补四组单细胞离散响应统计",
        ),
        # 12. timeline_chevron_flow (#18) -> Future translational roadmap
        DemoContentSlideSpec(
            section_name="4.2 神经退行领域迁移应用与转化路线",
            eyebrow="04 · TRANSLATION",
            title="4.2 从成瘾与应激研究迁移至阿尔茨海默神经炎症早期干预",
            takeaway="确立“外泌体表观检测分型 + 脑渗透 NLRP3 抑制剂联用 + 认知康复评估”四步临床转化路径",
            layout_id=LayoutId.timeline_chevron_flow,
            insights=(
                ("生物分型筛查", "利用外周血外泌体检测炎性-表观高风险早期亚群", "STAGE 01"),
                ("前药增渗修饰", "对 MCC950 进行前药脂化修饰进一步提高脑脊液分布", "STAGE 02"),
                ("小样本二期试点", "启动轻度认知障碍队列脑脊液 IL-1β 药效生物标志物验证", "STAGE 03"),
                ("联合长程随访", "结合 PET 突触密度示踪确立 12 个月结构重塑长期终点", "STAGE 04"),
            ),
            kpis=(("Kp > 0.7", "前药脑渗透目标", "s1"), ("2027 Q2", "动物终点计划", "s2")),
            fig_kind="origin",
            fig_param="benchmark_scatter",
            fig_data={"xlabel": "Brain/Plasma Partition Kp", "ylabel": "Synaptic Rescue Score (%)", "seed": 712},
        ),
        # 13. pdf_gantt_5yr_matrix (#19) -> Follow-up validation experiment matrix
        DemoContentSlideSpec(
            section_name="4.3 本课题组延伸验证实验排期矩阵",
            eyebrow="04 · LAB FOLLOW-UP",
            title="4.3 本课题组延伸实验规划与可复现验证进度矩阵",
            takeaway="按雌雄队列复测、前药半衰期测定及脑片光遗传联用三线并行落实课题验证",
            layout_id=LayoutId.pdf_gantt_5yr_matrix,
            insights=(
                ("双性别队列补测", "纳入雌性鼠群对比动情周期激素与 TGM2 协同效应", "性别控制"),
                ("前药药代动力学", "合成并表征 6 枚脑渗透 MCC950 前药脑浆分布比", "前药设计"),
                ("双光子钙成像", "在体实时追踪治疗前后海马微区神经同步激活", "活体成像"),
                ("开源脚本归档", "整理单细胞 ATAC-seq 与膜片钳分析流程文档", "开源共享"),
            ),
            table_headers=("延伸模块", "2026 Q4", "2027 Q1", "2027 Q2", "2027 Q3", "2027 Q4"),
            table_rows=(
                ("性别对照", "双性别造模：完成雌雄队列 H3Q5dop 定量", "-", "-", "-", "-"),
                ("前药优化", "-", "合成筛选：完成 6 枚前药 Kp,brain 标定", "-", "-", "-"),
                ("活体成像", "-", "-", "双光子记录：追踪树突棘 28 天重塑动态", "-", "-"),
                ("论文汇报", "-", "-", "-", "交叉检验：撰写综述并组织全组研讨", "论文投稿"),
            ),
        ),
    ),
    closing_title="表观记忆可读可写 · 靶向重塑重回稳态",
    closing_subtitle="文献精读组 · 星澜神经表观研读社 · 顶刊精读风模板（2026）",
)


_PACK08_BENTO_DOC = SyntheticDemoDocument(
    doc_id="demo_08_suyu_botanical",
    template_pack_id=TemplatePackId.bento_grid_pro,
    domain_tag="画册品牌",
    deck_title="素屿 SUYU · 东方植萃自然博物志与品牌画册",
    deck_subtitle="SUYU BOTANICAL NATURALISM · FINE-ART MONOGRAPH & 2026 ESSENCE EDITION",
    author="素屿品牌研究院",
    advisor="",
    affiliation="素屿自然博物实验室",
    monogram="SY",
    major_label="东方植萃自然美学与配方实证",
    discipline="chem_pharma",
    scenario=ScenarioType.group_meeting,
    parts=(
        DemoPartMeta("01", "森林光影与博物开篇", "FOREST CANVAS & VISION", "博物开篇", 3),
        DemoPartMeta("02", "植萃三联画与分子图谱", "TRIPTYCH & PHYTOCHEMISTRY", "植物图谱", 3),
        DemoPartMeta("03", "配方功效定量与利润结构", "EFFICACY & UNIT VALUE", "实证画册", 4),
        DemoPartMeta("04", "四时慢节律与空间企划", "SEASONAL SLOW JOURNAL", "四季企划", 3),
    ),
    slides=(
        # 1. bento_mosaic_grid (#04) -> Botanical Forest Canvas + Editorial KPI Ribbon + Swatches
        DemoContentSlideSpec(
            section_name="1.1 山野森林自然哲学与配方色板锚点",
            eyebrow="01 · NATURALISM",
            title="1.1 让皮肤回到雨后松林与晨露浸泡的本真节奏",
            takeaway="严选高海拔冷压山茶与松萝多酚，以 0 冗余精简配方守护东方脆弱敏肌微生态",
            layout_id=LayoutId.bento_mosaic_grid,
            insights=(
                ("松林低温慢萃", "18 ℃ 冷压初榨与生物发酵双阶提取\n保留 94% 热敏多酚活性", "94% 活性留存"),
                ("低敏舒缓精简", "全配方仅保留 16 味明确循证原料\n全线通过 36 例斑贴全阴性检测", "16 味精简"),
                ("矿物羊皮纸美学", "温润亚麻纸张搭配哑光墨松色块\n拒绝刺眼工业荧光包装", "自然触感"),
                ("瓶器循环替芯", "再生磨砂琥珀玻瓶配替换内胆\n单瓶综合碳足迹下降 42%", "环保替芯"),
            ),
            kpis=(("94.2%", "多酚留存", "s1"), ("16 味", "极简配方", "s2")),
            fig_kind="origin",
            fig_param="nature_horizontal_ranked",
            fig_data={
                "labels": ["Synthetic Base", "Acid Blend", "Steam Extract", "Ferment Oil", "SUYU Cold-Press"],
                "values": [32.0, 44.0, 58.0, 79.0, 94.2],
                "colors": ["#C49A6C", "#A8885C", "#8C5620", "#6E947A", "#43785B"],
                "xlabel": "Polyphenol Bioactivity Preservation (%)",
            },
            diagram_data={
                "swatches": [
                    ("#43785B", "松涧苍绿"),
                    ("#8C5620", "暖阳琥珀"),
                    ("#EBDDBB", "羊皮宣纸"),
                    ("#5F7E68", "山雾青苔"),
                    ("#264635", "深山墨松"),
                ],
                "artwork_slot": "still_life",
            },
        ),
        # 2. pdf_summary_left2_rightfig (#05) -> Extraction yield spline curve (Pine + Ochre)
        DemoContentSlideSpec(
            section_name="1.2 发酵冷萃动力学与多酚溶出曲线",
            eyebrow="01 · EXTRACTION KINETICS",
            title="1.2 低温微囊酶解使茶叶儿茶素与皂苷溶出率翻倍",
            takeaway="对比高温水煮工艺，低温复合发酵 24 小时可同时避免褐变失活并使抗氧化活性峰值提升至 91%",
            layout_id=LayoutId.pdf_summary_left2_rightfig,
            insights=(
                ("规避热敏氧化失活", "18 ℃ 控温锁鲜防止茶多酚高温聚合变色\n精华呈透亮琥珀原液色", "低温防褐变"),
                ("酶解破壁高效释放", "生物纤维素酶温和松解植物细胞壁\n有效释放游离小分子儿茶素", "酶解破壁"),
                ("24 小时发酵动力学达到 91.4% 最佳平衡点。", "最佳窗口"),
            ),
            kpis=(("18 °C", "控温冷萃", "s1"), ("91.4%", "抗氧化留存", "s2")),
            fig_kind="origin",
            fig_param="kinetics_spline",
            fig_data={
                "x": [0, 4, 8, 12, 18, 24, 32, 40],
                "series": [
                    {"name": "Cold Enzymatic 18°C", "y": [0, 26, 51, 72, 85, 91, 92, 91], "marker": "o", "hollow": False, "color": "#43785B"},
                    {"name": "Warm Maceration 45°C", "y": [0, 22, 41, 56, 65, 67, 63, 59], "marker": "s", "hollow": True, "color": "#8C5620"},
                    {"name": "Heat Reflux 85°C", "y": [0, 31, 44, 42, 36, 29, 24, 21], "marker": "^", "hollow": True, "color": "#6E6A60"},
                ],
                "xlabel": "Extraction Duration (Hours)",
                "ylabel": "Active Catechin Index (%)",
                "peak_note": "91.4% peak @ 24h",
            },
            fig_caption="Fig. 5  三种不同温度植物活性萃取工艺的时间动力学曲线对比",
        ),
        # 3. data_dashboard_table (#06) -> Botanical Triptych Museum Showcase + Apotheca oil painting
        DemoContentSlideSpec(
            section_name="1.3 东方博物三联画册与原生触感容器规范",
            eyebrow="01 · BOTANICAL GALLERY",
            title="1.3 把山野蕨叶、琥珀滴瓶与棉麻肌理写进视觉档案",
            takeaway="每一款单品的盒面插画均对应实际原料原产地写生油画，构建无可替代的东方自然美学识别",
            layout_id=LayoutId.data_dashboard_table,
            insights=(
                ("林间溪谷原生地", "北纬 29° 雾凇茶山常绿松林\n年均日照温和散射，富含山茶多酚", "原生产地"),
                ("琥珀避光滴瓶", "厚壁棕褐再生玻璃阻隔 98% 紫外光\n完整守恒光敏精粹活性", "避光保存"),
                ("荒野蕨草与野生菊", "野生植萃零人工催熟与重金属残留\n手工采摘季限定入瓶", "零农残采摘"),
            ),
            kpis=(("98%", "UV 阻隔率", "s1"), ("85%", "再生玻璃比", "s2")),
            fig_kind="origin",
            fig_param="social_radar_profile",
            fig_data={
                "dimensions": ["天然度", "抗氧力", "舒缓速度", "质感吸收", "包装环保", "视觉审美"],
                "series": [
                    {"name": "SUYU Series", "values": [96, 91, 93, 92, 95, 97], "ls": "-"},
                    {"name": "Mass Clean", "values": [72, 76, 74, 79, 68, 66], "ls": "--"},
                    {"name": "Synthetic", "values": [48, 82, 69, 75, 52, 60], "ls": ":"},
                ],
                "colors": ["#43785B", "#8C5620", "#89A391"],
            },
            diagram_data={"artwork_slot": "apotheca"},
        ),
        # 4. funnel_screening_flow (#08) -> Raw botanical QC filtering
        DemoContentSlideSpec(
            section_name="2.1 一株野生茶花入瓶前的四道严苛循证筛检",
            eyebrow="02 · RAW MATERIAL QC",
            title="2.1 四道产地溯源与安全筛检，保障脆弱肌日常可耐受",
            takeaway="从土壤农残筛查、冷压破壁提纯、体外屏障模型测活到 36 人斑贴临床全数透明公示",
            layout_id=LayoutId.funnel_screening_flow,
            insights=(
                ("有机野生林溯源", "每批次茶籽与松萝标注采摘坡度与土壤检测码", "溯源建档"),
                ("零热溶剂超临界萃取", "避免正己烷残留，保证纯正植物亲肤脂溶性", "纯净冷萃"),
                ("重建 3D 表皮屏障模型", "体外验证脂质丝聚蛋白与兜甲蛋白基因表达升 2.1x", "屏障表达"),
                ("36 例敏感肌封闭斑贴", "24/48 小时零红斑刺激阳性，建立可靠安全档案", "斑贴全阴性"),
            ),
            fig_kind="origin",
            fig_param="nature_grouped_bar",
            fig_data={
                "categories": ["TEWL 锁水", "红区消退", "角质水分", "皮脂平衡"],
                "series": [
                    {"name": "安慰剂乳液", "values": [12.0, 14.5, 16.0, 11.0], "errors": [1.8, 2.0, 1.9, 1.6], "color": "#8C5620"},
                    {"name": "素屿双萃精粹", "values": [38.4, 46.2, 49.5, 41.8], "errors": [2.4, 2.8, 3.1, 2.6], "color": "#43785B"},
                ],
                "ylabel": "28-Day Clinical Improvement (%)",
            },
        ),
        # 5. pdf_left_hero_fig_right_3stack (#09) -> (+)-Catechin ChemDraw ACS-1996 + molecular details
        DemoContentSlideSpec(
            section_name="2.2 植物化学活性分子图谱：（+）-儿茶素",
            eyebrow="02 · PHYTOCHEMISTRY",
            title="2.2 核心抗氧化分子结构解析：多酚羟基阵列的舒缓效能",
            takeaway="（+）-儿茶素凭借 B 环邻二酚与 3-OH 立体构型精准淬灭单线态氧与脂质过氧自由基",
            layout_id=LayoutId.pdf_left_hero_fig_right_3stack,
            insights=(
                ("邻苯二酚自由基捕获", "B 环 3',4'-二羟基高效稳定半醌自由基中间体\n中和城市紫外线引发的氧化链式损伤", "强效抗氧"),
                ("手性立体高透皮构型", "(2R,3S) 天然手性光学纯度高于 98.5%\n亲和角质层脂质双分子膜间隙", "高透皮性"),
                ("温润零刺激抑炎机制", "温和下调角质细胞 NF-κB 磷酸化而不剥脱角质层\n兼顾舒缓与强韧", "非剥脱修护"),
            ),
            fig_kind="chem2d",
            fig_param=_CATECHIN_SMILES,
            fig_caption="Fig. 9  ChemDraw ACS-1996 · 东方茶萃主力多酚 (+)-Catechin 手性结构式",
        ),
        # 6. three_line_table (#10) -> 4 Flagship Botanical SKUs Three-Line Table
        DemoContentSlideSpec(
            section_name="2.3 2026 四大核心植萃单品风味、质地与复购结构表",
            eyebrow="02 · COLLECTION TABLE",
            title="2.3 四款核心单品矩阵：高精简 SKU 贡献 84% 季度营收",
            takeaway="山茶琥珀精粹油与松露云霜稳居复购前列，环保替换内胆毛利率突破 75%",
            layout_id=LayoutId.three_line_table,
            insights=(
                ("极简四品矩阵", "涵盖洁面、精华水、油萃精华与面霜完整日常步骤", "四步护肤"),
                ("替芯复用增利", "核心玻瓶重复使用 4 次以上显著拉高年度客单 LTV", "高复购 LTV"),
                ("调香自然安宁", "全线复配雪松木、苔藓与冷压柑橘纯露无人工合成香精", "天然纯露香"),
            ),
            table_headers=("单品名称", "植萃主成分", "质地触感", "30日满意度", "自然复购率"),
            table_rows=(
                ("松露云朵洁颜蜜", "松萝多糖 · 茶皂苷", "绵密弱酸云泡", "91.2%", "38.4%"),
                ("青苔露水舒缓液", "苔藓精粹 · 泛醇", "清冽微稠水感", "93.6%", "42.8%"),
                ("山茶琥珀双萃油", "(+)-儿茶素 · 茶籽油", "7:3 水油秒吸收", "96.4%", "54.2%"),
                ("森林晚香修护霜", "山茶神经酰胺", "融雪哑光棉霜", "94.8%", "48.6%"),
            ),
            table_caption="Table 1  2026 素屿东方植萃四大主推单品用户体验与留存数据汇总",
            highlight_best=True,
            fig_kind="origin",
            fig_param="paired_gain_bar",
            fig_data={
                "categories": ["Cleanser", "Toner", "Ampoule", "Cream"],
                "control": [22.0, 26.0, 31.0, 29.0],
                "this_work": [38.4, 42.8, 54.2, 48.6],
                "control_label": "Industry Avg",
                "work_label": "SUYU Repeat %",
                "colors": ["#8C5620", "#43785B"],
                "ylabel": "90-Day Natural Repeat Rate (%)",
            },
        ),
        # 7. pdf_banner_dualfig_bottom (#12) -> Clinical Dual-Y barrier vs TEWL chart
        DemoContentSlideSpec(
            section_name="3.1 28 天敏感肌人体功效双轴连续实测",
            eyebrow="03 · HUMAN TRIAL",
            title="3.1 受试者经皮水分流失（TEWL）下降与泛红缓解双轨走势",
            takeaway="受试者在连续早晚使用山茶双萃后，第 28 天经皮水分流失降低 34.2% 且红斑指数收敛",
            layout_id=LayoutId.pdf_banner_dualfig_bottom,
            insights=(
                ("第 7 天紧绷泛红回落", "干燥泛红评分下降 24%，上妆卡粉与刺痛感明显消失", "7日舒缓"),
                ("第 28 天厚实角质稳态", "皮表脂质微生态多样性回升至健康对照区间", "28日稳态"),
            ),
            kpis=(("-34.2%", "TEWL 降幅", "s1"), ("96.4%", "盲测满意", "s2")),
            fig_kind="origin",
            fig_param="origin_dual_y_axis",
            fig_data={"seed": 808, "colors": ["#43785B", "#8C5620"]},
            fig_caption="Fig. 12  28 天人体实测水油平衡提升与泛红指标回落双轴统计",
        ),
        # 8. quadrant_2x2_matrix (#13) -> Consumer persona & touchpoint matrix
        DemoContentSlideSpec(
            section_name="3.2 目标人群共鸣场景与生活美学触点四象限",
            eyebrow="03 · AUDIENCE & TOUCHPOINTS",
            title="3.2 锁定高共鸣居家松弛场景与精致博物礼赠心智",
            takeaway="聚焦早间通勤维稳与晚间森林木质调卸疲仪式两大高频刚需象限，兼顾美术馆联名礼品袋",
            layout_id=LayoutId.quadrant_2x2_matrix,
            insights=(
                ("高频 × 刚需：早晚屏障修护", "换季敏感期与空调房紧绷感精准响应\n贡献 64% 日常稳定复购", "复购支柱"),
                ("低频 × 高溢价：美学空间礼赠", "附赠博物水彩折页与再生麻布束口袋\n节日季自发转介占比达 34%", "溢价礼赠"),
                ("内容共创：28 天皮肤手账专栏", "联合百位真实肌型博主展示真实微距对比\n树立可验证自然声誉", "真实口碑"),
                ("坚决克制：远离短期猛药噱头", "放弃限时一折与荧光低价赠品，守住品牌温润调性与价格带", "品牌护城"),
            ),
            kpis=(("64%", "日常稳固复购", "s1"), ("34%", "礼赠转介比例", "s2")),
            fig_kind="origin",
            fig_param="benchmark_scatter",
            fig_data={"xlabel": "Content Aesthetic Resonance", "ylabel": "Natural Repeat Purchase (%)", "seed": 809},
        ),
        # 9. pdf_tri_column_fig_cards (#14) -> Three-column efficacy ribbon & bar swarm
        DemoContentSlideSpec(
            section_name="3.3 三维体验验证：触感吸收、天然调香与环保包装",
            eyebrow="03 · SENSORY BENCHMARKS",
            title="3.3 三项核心感官指标盲测全面领先大众草本线",
            takeaway="水油微乳双萃科技化解植物油厚重痛点，在潮湿夏季与干冷冬季均保持通透吸收感",
            layout_id=LayoutId.pdf_tri_column_fig_cards,
            insights=(
                ("12 秒哑光渗透", "冷压轻脂小分子瞬息融入表皮\n不粘枕巾不闷闭口", "12s 吸收"),
                ("松林雪松前调", "植物原生纯露微量调香不刺鼻\n舒缓加班夜间焦虑感", "植物调香"),
                ("可降解玉米纸浆托", "取消泡沫塑料内衬改为压花棉麻浆槽\n开箱自带田野质感", "零塑环保"),
                ("三项盲测综合喜爱度均超过 92 分", "体验闭环"),
            ),
            kpis=(("12 sec", "瞬吸时长", "s1"), ("94.6%", "调香好感", "s2"), ("100%", "无塑内托", "s3")),
            fig_kind="origin",
            fig_param="origin_bar_swarm_stat",
            fig_data={"seed": 810, "colors": ["#6E947A", "#43785B", "#8C5620", "#C49A6C"]},
        ),
        # 10. vs_center_wing (#15) -> Offline gallery vs digital boutique conversion
        DemoContentSlideSpec(
            section_name="3.4 线下快闪博物馆体验区 vs 线上精细化内容矩阵",
            eyebrow="03 · CHANNEL SYNERGY",
            title="3.4 一城一木质快闪展台配合线上深读手账实现双向导流",
            takeaway="线下独立书店与花艺买手店体验桌提供真实试闻抹涂，扫码领取替换装卡券反哺私域",
            layout_id=LayoutId.vs_center_wing,
            insights=(
                ("书屋闻香角转化 42%", "在静谧阅读空间置入原木陈列托盘与原稿油画卡\n自然吸引质感同频人群", "空间转化"),
                ("私域空瓶置换激励", "寄回 2 枚空玻瓶即兑换林间限量帆布书衣或体验装", "空瓶循环"),
                ("内容长尾搜索增长", "深度植萃成分科普贴带来全年 48% 免费自然搜索流量", "长尾流"),
            ),
            kpis=(("42%", "现场试闻转化", "s1"), ("48%", "自然搜流比", "s2")),
            fig_kind="origin",
            fig_param="nature_step_drop_zoom",
            fig_data={
                "categories": ["Trad. Ad", "KOL Flash", "Search", "Bookstore", "Refill Loop", "Core VIP"],
                "values": [38.0, 29.0, 21.0, 14.0, 8.2, 4.6],
                "colors": ["#43785B", "#5E8C6E", "#6E947A", "#8C5620", "#A87743", "#264635"],
                "ylabel": "Customer Acquisition Cost Index",
            },
        ),
        # 11. swimlane_roadmap_grid (#17) -> Quarterly natural rhythm & supply chain
        DemoContentSlideSpec(
            section_name="4.1 2026–2027 东方植萃自然采摘与上新四季度泳道",
            eyebrow="04 · SEASONAL RHYTHM",
            title="4.1 顺应春生夏长秋收冬藏节律的原料采收与联名日历",
            takeaway="坚持当季新鲜采摘即刻冷压发酵，按“早春舒敏—仲夏清透—秋收油润—冬藏礼盒”稳步轮动",
            layout_id=LayoutId.swimlane_roadmap_grid,
            insights=(
                ("春 · 早春松林采芽", "完成海拔 1,200 米林区新芽采摘与敏肌特护专栏", "Q1 春季"),
                ("夏 · 水油双萃清爽版", "上线薄荷叶调清爽版精华露，联名独立花艺展", "Q2–Q3 夏季"),
                ("秋 · 琥珀山茶大收季", "当季初榨油新批次灌装上线，开放替换装会员周", "Q3–Q4 秋冬"),
            ),
            kpis=(("4 季", "时令轮动", "s1"), ("+48%", "年度增速目标", "s2")),
            fig_kind="mech",
            fig_param="roadmap_4stage",
            mermaid_code="flowchart LR\nS1[Spring Bud Harvest]-->S2[Summer Water Essence]\nS2-->S3[Autumn Camellia Press]\nS3-->S4[Winter Gift Atelier]",
        ),
        # 12. hub_spoke_radial (#18) -> Ecological sustainability hub
        DemoContentSlideSpec(
            section_name="4.2 生态友好承诺：从山野种植到包装闭环四维标准",
            eyebrow="04 · ECO COMMITMENT",
            title="4.2 生态永续承诺：野生限采、零微塑料与植物油墨印刷",
            takeaway="确保每出售一百瓶精华回馈山林保护基金，包材 100% 采用大豆植物油墨与无氯竹浆纸",
            layout_id=LayoutId.hub_spoke_radial,
            insights=(
                ("野生限采轮休制度", "同片山茶与松萝林区每隔一年轮采保护共生菌群", "轮采护林"),
                ("零微塑料绿色配方", "全线拒绝硅油环烷烃与塑料磨砂珠，生物降解率 > 96%", "零微塑料"),
                ("竹浆再生宣纸外盒", "采用未漂白竹浆纸与豆油印刷，触感温润可直接堆肥", "竹浆纸印"),
                ("森林守护回馈基金", "每售出替换内胆即认养一平米生态护林边界带", "山林回馈"),
            ),
            kpis=(("96.4%", "配方降解率", "s1"), ("100%", "再生纸油墨", "s2")),
            fig_kind="origin",
            fig_param="cs_roc_curve",
            fig_data={
                "labels": [
                    "SUYU Refill Eco (0.96)",
                    "Mono Glass Bottle (0.89)",
                    "Mixed Pouch (0.78)",
                    "Conventional Pack (0.64)",
                ],
                "colors": ["#43785B", "#8C5620", "#6E947A", "#C49A6C"],
            },
        ),
        # 13. fig_left_3step_chain (#19) -> Risk & quality assurance + closing summary
        DemoContentSlideSpec(
            section_name="4.3 原材波动风控与全年美学一致性把关",
            eyebrow="04 · QUALITY ASSURANCE",
            title="4.3 应对气候波动的冷链锁鲜储备与品控底线守护",
            takeaway="建立双产地气候备份与超低温原料液库，保证极端干旱年份植物多酚含量稳定达标",
            layout_id=LayoutId.fig_left_3step_chain,
            insights=(
                ("双海拔产地互备", "云贵与皖南双海拔茶山互为气候波动缓冲带，年供应稳定率 99%", "双产地备"),
                ("真空避光冷库定容", "初榨活性多酚原液在 4 ℃ 氮气密封罐恒温贮存，效价衰减 < 2%/年", "冷链锁鲜"),
                ("全批高效液相指纹", "每批成品核验（+）-儿茶素定量峰面积，低于基线严禁放行", "指纹品控"),
            ),
            kpis=(("99.2%", "供应稳定率", "s1"), ("< 2%", "年效价波动", "s2")),
            fig_kind="origin",
            fig_param="origin_violin_box",
            fig_data={"seed": 813, "colors": ["#43785B", "#6E947A", "#8C5620", "#C49A6C"]},
            fig_caption="Fig. 19  年度四批次原料（+）-儿茶素含量质控分布稳定性检验",
        ),
    ),
    closing_title="素以知屿 · 归于山林本真",
    closing_subtitle="素屿品牌研究院 · 素屿自然博物实验室 · 森系油画杂志风（2026）",
)


from .flagship_demos import FLAGSHIP_DEMO_DOCUMENTS

DEMO_DOCUMENTS: Dict[TemplatePackId, SyntheticDemoDocument] = {
    TemplatePackId.editorial_precision: _PACK01_DOC,
    TemplatePackId.modular_defense: _PACK02_DOC,
    TemplatePackId.executive_minimal: _PACK03_DOC,
    TemplatePackId.journal_2026_tabs: _PACK04_DOC,
    TemplatePackId.sidebar_arch_curve: _PACK05_DOC,
    TemplatePackId.glassmorphism_lumen: _PACK06_GLASS_DOC,
    TemplatePackId.morandi_atelier: _PACK07_MORANDI_DOC,
    TemplatePackId.bento_grid_pro: _PACK08_BENTO_DOC,
    **FLAGSHIP_DEMO_DOCUMENTS,
}


def get_demo_document_for_pack(pack_id: TemplatePackId) -> SyntheticDemoDocument:
    return DEMO_DOCUMENTS.get(pack_id, _PACK01_DOC)
