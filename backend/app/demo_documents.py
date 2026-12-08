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
            layout_id=LayoutId.pdf_radial_4corner_ring,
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
            layout_id=LayoutId.pdf_summary_left2_rightfig,
            insights=(
                ("显存压缩优势", "相比 FP16 全精度模型减少 71% 内存占用\n单卡 4GB 内存即可常驻运行", "4GB 可用"),
                ("帕累托前沿突破", "在同等吞吐预算下综合得分高出次优方案 5.3 个百分点\n无明显短板", "前沿领先"),
                ("在真实边缘测试集上，LiteEdge 实现速度与精度的平衡最优。", "综合最优"),
            ),
            kpis=(("推理速度", "41.8 tok/s", "s1"), ("综合得分", "93.4%", "s2")),
            fig_kind="origin",
            fig_param="benchmark_scatter",
            fig_data={"xlabel": "Normalized Memory Footprint (GB)", "ylabel": "Composite Benchmark (%)"},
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
            layout_id=LayoutId.pdf_left_hero_fig_right_3stack,
            insights=(
                ("噪声鲁棒性验证", "高模糊文档样本识别错率由 18.6% 降至 4.2%\n满足真实办公环境需求", "误差收敛"),
                ("功耗热稳态曲线", "连续运行 60 分钟帧率波动小于 3.5%\n未触发系统温控降频", "热稳态"),
                ("安全回退保障", "置信度不足自动切换精校路径\n确保极端异常样本零误报", "安全兜底"),
            ),
            fig_kind="origin",
            fig_param="nature_step_drop_zoom",
            fig_data={
                "categories": ["Raw", "+Router", "+Smooth", "+Tile", "Opt A", "LiteEdge"],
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
            layout_id=LayoutId.pdf_center_fig_dual_wings,
            insights=(
                ("分子量控制在 438", "符合类药五原则核心阈值要求\n配体效率 LE 达 0.42", "类药五原则"),
                ("杂原子密度适中", "共 4 个氢键受体与 2 个供体\n利于跨细胞膜被动扩散", "通透平衡"),
                ("无 PAINS 警示子结构", "通过反应性基团与泛分析干扰过滤\n确保生物筛查信号真实", "无 PAINS"),
                ("关键立体中心明确", "单手性中心构型由动力学拆分确立\n对映体纯度 ee > 99%", "单一对映体"),
            ),
            fig_kind="chem2d",
            fig_param="Cc1ccc(NC(=O)c2ccc(CN3CCN(C)CC3)cc2)cc1Nc4nccc(n4)c5cccnc5",
            fig_caption="Fig. 10  代表性虚拟先导骨架结构及其氢键活性域标注",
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
        # s14 (dual header) -> paired gain
        DemoContentSlideSpec(
            section_name="3.2 关键 ADMET 与体外微粒体稳态对比",
            eyebrow="PART 03 · ADMET",
            title="3.2 关键 ADMET 与体外微粒体稳态对比",
            takeaway="多物种肝微粒体代谢稳定性较前代显著提高，PAMPA 膜渗透系数落入理想区间",
            layout_id=LayoutId.pdf_dual_header_fig_cards,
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
        # s17 (left hero) -> volcano
        DemoContentSlideSpec(
            section_name="3.4 转录组差异表达与脱靶排查",
            eyebrow="PART 04 · TRANSCRIPTOMICS",
            title="3.4 转录组差异表达与脱靶排查",
            takeaway="全转录组火山图显示处理组精准富集应激凋亡与免疫激活通路，非特异性扰动极少",
            layout_id=LayoutId.pdf_left_hero_fig_right_3stack,
            insights=(
                ("靶向通路高特异性", "显著上调 142 枚抗氧化与凋亡相关基因\n旁路基因扰动低于 1.8%", "高专一"),
                ("代谢物回补验证", "外源补充下游产物可完全逆转增殖抑制\n直接证实作用靶点在靶效应", "回补确证"),
                ("蛋白组热稳定性", "CETSA 实验显示靶蛋白 ΔTm 升高 5.8 °C\n确认胞内直接结合", "胞内靶向"),
            ),
            fig_kind="origin",
            fig_param="bio_volcano_plot",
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
        # s4 (nature_grouped_bar)
        DemoContentSlideSpec(
            section_name="1.1 传统高温热解团聚难题与载量天花板",
            eyebrow="PART 01 · SYNTHESIS CHALLENGE",
            title="1.1 传统高温热解团聚难题与载量天花板",
            takeaway="常规 900 ℃ 碳化易引发金属迁移烧结，将单原子有效质量载量锁定在 2 wt% 以下",
            layout_id=LayoutId.pdf_left_hero_fig_right_3stack,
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
        # s17 (left hero) -> dual y axis stability
        DemoContentSlideSpec(
            section_name="4.1 膜电极器件长时稳定性与金属溶出监测",
            eyebrow="PART 04 · DEVICE TEST",
            title="4.1 膜电极器件长时稳定性与金属溶出监测",
            takeaway="在 200 mA/cm² 工业级电流密度连续运行 100 小时，金属离子溶出率低于 0.9%",
            layout_id=LayoutId.pdf_left_hero_fig_right_3stack,
            insights=(
                ("低溶出高保持率", "运行 100 小时后电压降幅小于 18 mV\n溶液 ICP 测得金属流失极微", "低溶出"),
                ("自支撑多孔电极", "结合亲疏水梯度微孔层解决水淹问题\n大电流区间传质稳定", "抗水淹"),
                ("器件经济性评估", "完全替代贵金属铂基阴极浆料\n单堆催化剂成本下降 76%", "降本 76%"),
            ),
            fig_kind="origin",
            fig_param="origin_dual_y_axis",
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
        # s12 (summary left2 rightfig) -> DID coef plot
        DemoContentSlideSpec(
            section_name="3.1 基准回归与平行趋势事件研究检验",
            eyebrow="PART 03 · EVENT STUDY",
            title="3.1 基准回归与平行趋势事件研究检验",
            takeaway="事件窗系数图确认事前系数 95% 置信区间均包含零，事后系数逐年稳步上扬",
            layout_id=LayoutId.pdf_summary_left2_rightfig,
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
        # s17 (left hero) -> dual y axis
        DemoContentSlideSpec(
            section_name="4.1 反事实政策模拟与长期边际效应预测",
            eyebrow="PART 04 · COUNTERFACTUAL",
            title="4.1 反事实政策模拟与长期边际效应预测",
            takeaway="反事实模拟表明，将中西部算力接入补助提高 15% 可使低基数区企业产出额外增长 3.2%",
            layout_id=LayoutId.pdf_left_hero_fig_right_3stack,
            insights=(
                ("梯度补贴优于普适洒水", "定向补贴薄弱县域单位财政乘数高出 1.7 倍\n避免核心城市边际递减", "精准补贴"),
                ("软硬件配套乘数", "同步提供员工数字技能券使政策效应放大 45%\n弥补小微数字人才缺口", "技能配套"),
                ("边际风险防范", "警惕算法平台抽佣挤出部分小微利润空间\n需辅以数据互通合规指引", "生态规范"),
            ),
            fig_kind="origin",
            fig_param="origin_dual_y_axis",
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
        # s12 (summary left2 rightfig) -> cs_roc_curve
        DemoContentSlideSpec(
            section_name="3.1 多温区热失控早期预警模型 ROC 验证",
            eyebrow="PART 03 · ROC VALIDATION",
            title="3.1 多温区热失控早期预警模型 ROC 验证",
            takeaway="全温区 180 组异常与正常工况回放验证中，融合诊断模型 AUROC 达 0.962 且零漏警",
            layout_id=LayoutId.pdf_summary_left2_rightfig,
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
        # s17 (left hero) -> nature_step_drop_zoom
        DemoContentSlideSpec(
            section_name="4.1 故障树降维与系统误报归因压降",
            eyebrow="PART 04 · DIAGNOSTICS",
            title="4.1 故障树降维与系统误报归因压降",
            takeaway="逐项引入温度补偿、内阻基线滤波与双表决机制，系统累计异常误报率下降至 0.3%",
            layout_id=LayoutId.pdf_left_hero_fig_right_3stack,
            insights=(
                ("高频干扰有效滤除", "消除逆变器 PWM 高频纹波叠加干扰\n采集底噪峰峰值压缩 68%", "滤波降噪"),
                ("双模表决容错机制", "电学特征与热变形必须同时满足阈值逻辑\n彻底隔离单点传感器漂移故障", "冗余表决"),
                ("现场运维可追溯", "自动截取故障前 120 秒毫秒级黑匣子波形\n助力电站定界与责任分析", "黑匣追溯"),
            ),
            fig_kind="origin",
            fig_param="nature_step_drop_zoom",
            fig_data={
                "categories": ["Raw", "+Filter", "+TempCal", "+Strain", "Vote-1", "QME-Sys"],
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
                "xlabel": "Handoff Continuity Index (%)",
            },
            icon_tokens=("zap", "layers", "shield-check"),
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
                    {"name": "Lumina OS 2.0", "values": [240.0, 410.0, 690.0, 1180.0], "errors": [18.0, 26.0, 42.0, 68.0]},
                    {"name": "Lumina OS 3.0", "values": [86.0, 142.0, 238.0, 385.0], "errors": [6.0, 9.0, 14.0, 22.0]},
                ],
                "ylabel": "Full Workspace Handoff (ms)",
            },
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
                    {"name": "OS 3.0 HyperMesh", "y": [100, 99, 98, 97, 96, 95, 94, 94], "marker": "o", "hollow": False},
                    {"name": "OS 2.0 Hub", "y": [100, 94, 86, 74, 58, 46, 38, 33], "marker": "s", "hollow": True},
                    {"name": "Poll Fallback", "y": [96, 82, 68, 51, 36, 27, 21, 18], "marker": "^", "hollow": True},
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


_PACK07_MORANDI_DOC = SyntheticDemoDocument(
    doc_id="demo_07_suyu_brand2026",
    template_pack_id=TemplatePackId.morandi_atelier,
    domain_tag="新消费品牌提案",
    deck_title="素屿（SUYU）东方植物护肤线 2026 年度品牌策略",
    deck_subtitle="SUYU BOTANICAL SKINCARE · 2026 BRAND ARCHITECTURE & GROWTH",
    author="SUYU 品牌策划组",
    advisor="",
    affiliation="素屿品牌策划事务所",
    monogram="SUY",
    major_label="东方植萃品牌策略",
    discipline="social_econ",
    scenario=ScenarioType.group_meeting,
    parts=(
        DemoPartMeta("01", "市场语境与情绪洞察", "MARKET & CONSUMER INSIGHT", "市场洞察", 3),
        DemoPartMeta("02", "品牌美学主张与视觉识别", "BRAND AESTHETICS & IDENTITY", "美学主张", 3),
        DemoPartMeta("03", "核心产品矩阵与功效实证", "PRODUCT MATRIX & EFFICACY", "产品实证", 4),
        DemoPartMeta("04", "全渠道传播与年度节奏", "OMNICHANNEL CAMPAIGN PLAN", "传播节奏", 3),
    ),
    slides=(
        # 1. lit_overview_dual_card (#04)
        DemoContentSlideSpec(
            section_name="1.1 2022–2026 温和植萃赛道渗透率演进",
            eyebrow="01 · MARKET EVOLUTION",
            title="1.1 2022–2026 温和植萃赛道渗透率演进",
            takeaway="敏感肌修护需求年均复合增长 19.4%，高浓度猛药褪潮后“温和有效 + 情绪舒缓”成为核心增量",
            layout_id=LayoutId.lit_overview_dual_card,
            insights=(
                ("精简护肤消费迁移", "三步以内精简流程选购比例从 31% 升至 56%\n消费者拒绝冗余叠加，注重屏障维稳", "精简护肤"),
                ("东方植萃认知升级", "超 64% 靶向人群青睐科学实证背书的东方草本成分\n从概念讲述转向定量功效论证", "循证植萃"),
            ),
            kpis=(("19.4%", "赛道 CAGR", "s1"), ("56.2%", "精简占比", "s2")),
            fig_kind="origin",
            fig_param="kinetics_spline",
            fig_data={
                "x": [2022, 2023, 2024, 2025, 2026],
                "series": [
                    {"name": "Gentle Botanical", "y": [24.0, 31.5, 40.2, 49.8, 58.6], "marker": "o", "hollow": False},
                    {"name": "High-Dose Acid", "y": [38.0, 36.2, 32.8, 29.4, 26.5], "marker": "s", "hollow": True},
                    {"name": "Basic Hydration", "y": [28.0, 27.6, 26.9, 26.0, 25.2], "marker": "^", "hollow": True},
                ],
                "xlabel": "Year",
                "ylabel": "Target Segment Preference (%)",
                "peak_note": "58.6% in 2026",
            },
            fig_caption="Fig. 4  2022–2026 年三类核心护肤心智赛道人群偏好渗透走势",
        ),
        # 2. dual_compare_cards (#05)
        DemoContentSlideSpec(
            section_name="1.2 成分内卷 vs 情绪疗愈消费心智对照",
            eyebrow="01 · MINDSET SHIFT",
            title="1.2 成分内卷 vs 情绪疗愈消费心智对照",
            takeaway="跳出单一浓度百分比军备竞赛，确立“东方植萃温和力 × 居家松弛仪式感”差异化锚点",
            layout_id=LayoutId.dual_compare_cards,
            insights=(
                ("单一猛药叠加疲态", "高浓度刷酸引发泛红与脱皮反噬，复购周期缩短", "低留存"),
                ("同质化白底标签", "冰冷化学参数模板难以传递审美温度与信任感", "缺乏辨识"),
                ("循证温和修护体系", "复配发酵山茶精粹与神经酰胺，28 天舒缓泛红", "高复购"),
            ),
            kpis=(("+42%", "温和心智溢价", "s1"), ("68%", "情绪体验权重", "s2")),
            fig_kind="origin",
            fig_param="paired_gain_bar",
            fig_data={
                "categories": ["Barrier", "Soothing", "Aroma", "Repurchase"],
                "control": [54.0, 48.0, 39.0, 44.0],
                "this_work": [88.0, 91.0, 86.0, 82.0],
                "control_label": "Formula-Only",
                "work_label": "SUYU Method",
                "ylabel": "Consumer Satisfaction (%)",
            },
        ),
        # 3. concentric_target_layers (#06)
        DemoContentSlideSpec(
            section_name="1.3 核心客群分层与生活图景画像",
            eyebrow="01 · AUDIENCE SEGMENTS",
            title="1.3 核心客群分层与生活图景画像",
            takeaway="锚定 25–35 岁都会轻熟肌核心圈层，辐射换季脆弱肌与极简主义护肤人群",
            layout_id=LayoutId.concentric_target_layers,
            insights=(
                ("内核圈层：都会敏感白领", "熬夜高压兼顾通勤审美，愿为安全稳定质地与克制调香复购", "高净值"),
                ("中环圈层：成分理性跃迁者", "注重第三方斑贴测试与透明成分表，信赖可验证实验数据", "理性决策"),
                ("外延圈层：礼赠与空间体验派", "被素雅容器与东方留白美学吸引，通过香氛礼盒首次入坑", "口碑传播"),
            ),
            kpis=(("25–35岁", "核心主力层", "s1"), ("2.8 次", "年均复购率", "s2")),
            fig_kind="origin",
            fig_param="nature_horizontal_ranked",
            fig_data={
                "labels": ["Gift Seekers", "Minimalists", "Dry-Sensitive", "Urban Pros"],
                "values": [42.0, 64.0, 78.0, 92.0],
                "xlabel": "Brand Affinity Score (%)",
            },
        ),
        # 4. bg_top_summary_3box (#08)
        DemoContentSlideSpec(
            section_name="2.1 「留白·润物·自洽」三大品牌价值支柱",
            eyebrow="02 · BRAND PILLARS",
            title="2.1 「留白·润物·自洽」三大品牌价值支柱",
            takeaway="以适度克制的配方哲思、润物细无声的透皮体验与人与自然自洽美学定义品牌灵魂",
            layout_id=LayoutId.bg_top_summary_3box,
            insights=(
                ("配方留白", "剔除 12 类争议防腐与多余香精，精简至 18 味高协同活性物，让肌肤呼吸回归本真。", "精简纯净"),
                ("长效润物", "微囊缓释承载冷压山茶油与积雪草提取，连续 12 小时平稳补水，润而不腻。", "缓释润护"),
                ("生活自洽", "以低饱和鼠尾草绿与哑光磨砂容器融于日常洗漱台，营造每天 5 分钟安宁仪式。", "视觉自洽"),
            ),
            kpis=(("18 味", "精简配方", "s1"), ("12 小时", "长效保湿", "s2")),
            fig_kind="origin",
            fig_param="nature_grouped_bar",
            fig_data={
                "categories": ["Purity", "Hydration", "Soothing", "Texture"],
                "series": [
                    {"name": "Category Avg", "values": [64.0, 68.0, 61.0, 66.0], "errors": [3.2, 2.8, 3.4, 2.9]},
                    {"name": "SUYU Standard", "values": [94.0, 91.0, 89.0, 93.0], "errors": [1.8, 2.1, 2.0, 1.9]},
                ],
                "ylabel": "Evaluation Score (%)",
            },
        ),
        # 5. pdf_center_fig_dual_wings (#09)
        DemoContentSlideSpec(
            section_name="2.2 东方草本色板、容器触感与包装规范",
            eyebrow="02 · VISUAL SYSTEM",
            title="2.2 东方草本色板、容器触感与包装规范",
            takeaway="全系采用再生玻璃瓶配暖燕麦特种纸盒与 0.5pt 极细刊线，实现远观辨识与近触温润统一",
            layout_id=LayoutId.pdf_center_fig_dual_wings,
            insights=(
                ("低饱和色彩系统", "鼠尾草绿、烟熏灰粉与暖燕麦三主色\n避免高纯荧光色破坏货架高级质感", "莫兰迪色板"),
                ("纸塑触感工艺", "85% 可回收磨砂玻瓶搭配棉感纹理纸盒\n传递环保克制与东方工艺温度", "材质触感"),
                ("衬线字体秩序", "主刊题采用 Noto Serif SC 居中/左对齐\n搭配微距等宽数字呈现专业实证", "出版级排印"),
                ("货架识别力对比", "盲测辨识度及礼品好感度均位列前三\n降低新品牌线上获客沟通成本", "高辨识度"),
            ),
            fig_kind="origin",
            fig_param="social_radar_profile",
            fig_data={
                "dimensions": ["Warmth", "Purity", "Trust", "Shelf Pop", "Eco Feel", "Giftability"],
                "series": [
                    {"name": "SUYU Palette", "values": [93, 94, 91, 88, 92, 95], "ls": "-"},
                    {"name": "Mass Clinical", "values": [58, 84, 86, 68, 62, 60], "ls": "--"},
                    {"name": "Trend Floral", "values": [76, 62, 64, 79, 66, 82], "ls": ":"},
                ],
            },
            fig_caption="Fig. 9  新包装视觉系统六维消费者感官评测雷达图",
        ),
        # 6. funnel_screening_flow (#10)
        DemoContentSlideSpec(
            section_name="2.3 首次触达到忠实复购的感官体验漏斗",
            eyebrow="02 · EXPERIENCE FUNNEL",
            title="2.3 首次触达到忠实复购的感官体验漏斗",
            takeaway="通过审美种草—温和首试—28 天肤质改善—季节回购四阶设计，打通高粘性消费闭环",
            layout_id=LayoutId.funnel_screening_flow,
            insights=(
                ("审美初遇", "100% 视觉第一眼心动：燕麦画报感视觉锚定心智", "视觉吸引"),
                ("5日随身试用", "28% 试用转正装率：零刺激微囊体验消除敏肌顾虑", "试用转化"),
                ("28天周期改善", "64% 周期体感显著：修护泛红与水油平衡达成", "功效建立"),
                ("季度空瓶回购", "41% 90日自然复购：替芯环保装巩固长期留存", "忠实复购"),
            ),
            fig_kind="origin",
            fig_param="cs_roc_curve",
            fig_data={
                "labels": [
                    "With Refill Loop (AUC = 0.94)",
                    "Sample Funnel (AUC = 0.88)",
                    "Direct Promo (AUC = 0.79)",
                    "Cold Ad (AUC = 0.71)",
                ],
            },
        ),
        # 7. pdf_dual_header_fig_cards (#12)
        DemoContentSlideSpec(
            section_name="3.1 明星单品「山茶修护精华」28 天功效实证",
            eyebrow="03 · CLINICAL TEST",
            title="3.1 明星单品「山茶修护精华」28 天功效实证",
            takeaway="36 例敏感肌受试者 28 天双盲实测显示，经皮失水率（TEWL）下降 31.4%，泛红面积缩减 44%",
            layout_id=LayoutId.pdf_dual_header_fig_cards,
            insights=(
                ("屏障锁水显著提升", "使用第 14 天与第 28 天角质层含水量上升 42%\n经皮水分流失量稳步收敛", "锁水修护"),
                ("零刺激高耐受通过", "36 例受试者 48 小时封闭斑贴全员阴性\n适用刷酸后与换季受损期修护", "斑贴阴性"),
                ("微囊发酵精粹", "低温发酵小分子吸收速率提升 1.9x", "高渗吸收"),
                ("长效舒缓验证", "红区面积平均下降 44.2%（p<0.001）", "舒缓退红"),
            ),
            kpis=(("-31.4%", "失水率降", "s1"), ("+42.1%", "含水量升", "s2"), ("100%", "斑贴通过", "s3")),
            fig_kind="origin",
            fig_param="origin_violin_box",
            fig_caption="Fig. 12  第 0/7/14/28 天受试者皮肤水分屏障恢复分布",
        ),
        # 8. three_line_table (#13)
        DemoContentSlideSpec(
            section_name="3.2 四大核心 SKU 价格带、规格与毛利结构",
            eyebrow="03 · PRODUCT MATRIX",
            title="3.2 四大核心 SKU 价格带、规格与毛利结构",
            takeaway="聚焦 260–420 元中高端主流价格带，以精简 4 个核心单品矩阵实现 71% 综合毛利锚点",
            layout_id=LayoutId.three_line_table,
            insights=(
                ("流量引流主力", "洁颜蜜与润肤水承担新客低门槛首单转化", "拉新主力"),
                ("利润核心引擎", "山茶修护精华与云朵面霜贡献 68% 全店利润", "核心高毛利"),
                ("替换装复购增效", "面霜提供减塑替换内胆，次季复购成本降 18%", "替芯环保"),
            ),
            table_headers=("SKU 名称", "核心规格", "零售定价 (元)", "综合毛利率", "季度目标占比"),
            table_rows=(
                ("山茶柔润洁颜蜜", "120 mL", "228", "66.5%", "22%"),
                ("素屿精粹修护水", "150 mL", "278", "69.8%", "24%"),
                ("山茶双萃修护精华", "30 mL", "398", "74.6%", "34%"),
                ("云朵舒缓修护面霜", "50 g", "358", "72.4%", "20%"),
            ),
            table_caption="Table 1  2026 年度素屿四大核心 SKU 定价与利润结构表",
            highlight_best=True,
        ),
        # 9. pdf_left_hero_fig_right_3stack (#14)
        DemoContentSlideSpec(
            section_name="3.3 盲测满意度与复购意愿对照组表现",
            eyebrow="03 · BLIND TRIAL",
            title="3.3 盲测满意度与复购意愿对照组表现",
            takeaway="120 人盲测对照证实，素屿在肤感吸收、调香舒适度与退红体感三项得分显著领先竞品基准",
            layout_id=LayoutId.pdf_left_hero_fig_right_3stack,
            insights=(
                ("零黏腻高水润肤感", "油敏与混合肌组肤感认可度达 92.4%\n避免传统修护霜厚重闷痘痛点", "轻盈水润"),
                ("天然木质草本调香", "微量雪松与白茶纯露替代人工香精\n盲测好感度高出对照组 26 个百分点", "情绪舒缓"),
                ("正装转化意愿强烈", "试用装 7 日后主动询问购入正装比例达 64%\n验证产品力可脱离高补贴", "高转化力"),
            ),
            fig_kind="origin",
            fig_param="origin_bar_swarm_stat",
            fig_caption="Fig. 14  120 例多肌型受试者盲测满意度统计（p < 0.001）",
        ),
        # 10. fishbone_cause_matrix (#15)
        DemoContentSlideSpec(
            section_name="3.4 敏感肌口碑复购的四维驱动拆解",
            eyebrow="03 · RETENTION DRIVERS",
            title="3.4 敏感肌口碑复购的四维驱动拆解",
            takeaway="自传播复购由“即时舒缓体感 + 无风险售后 + 替芯划算度 + 视觉审美分享欲”四轮驱动",
            layout_id=LayoutId.fishbone_cause_matrix,
            insights=(
                ("即时体感验证", "15 分钟退红测试可视化打卡对比，强化功效直观认知", "体感可见"),
                ("低门槛试用保障", "正装附带 5 mL 同款体验装，不耐受未拆封无忧退", "零风险尝试"),
                ("替芯循环激励", "空瓶寄回积换替芯优惠券，增强用户长期粘性与环保认同", "环保激励"),
                ("空间画报感分享", "极简莫兰迪瓶身自带桌面装饰属性，自然撬动小红书等晒图传播", "自然晒单"),
            ),
            kpis=(("92.4%", "口碑净推荐", "s1"), ("38%", "内容自来水", "s2")),
        ),
        # 11. pdf_summary_left2_rightfig (#17)
        DemoContentSlideSpec(
            section_name="4.1 线上种草与线下快闪空间预算配比",
            eyebrow="04 · BUDGET ALLOCATION",
            title="4.1 线上种草与线下快闪空间预算配比",
            takeaway="告别纯流量采买，将 60% 预算集中于垂类皮肤护理内容共创与“城市静谧书屋”联名体验",
            layout_id=LayoutId.pdf_summary_left2_rightfig,
            insights=(
                ("内容种草提纯", "聚焦 200 位真实敏肌博主 28 天实测跟拍\n替代一次性铺量硬广", "真实实测"),
                ("空间质感外延", "一二线城市联合独立书店/美学买手店开设试用角\n打造低成本高体验转化场", "空间联名"),
                ("综合新客 ROI 目标稳步提升至 3.8 倍。", "健康增长"),
            ),
            kpis=(("内容共创", "60%", "s1"), ("空间快闪", "25%", "s2")),
            fig_kind="origin",
            fig_param="nature_horizontal_ranked",
            fig_data={
                "labels": ["Display Ads", "Live Flash", "Offline Pop-up", "Dermatologist", "Real User Vlog"],
                "values": [1.8, 2.4, 3.1, 3.6, 4.4],
                "xlabel": "Projected Channel ROI (x)",
            },
            fig_caption="Fig. 17  各传播渠道预期投放产出比（ROI）测算排序",
        ),
        # 12. timeline_chevron_flow (#18)
        DemoContentSlideSpec(
            section_name="4.2 四时节气与东方护肤内容日历",
            eyebrow="04 · SEASONAL CALENDAR",
            title="4.2 四时节气与东方护肤内容日历",
            takeaway="顺应春夏秋冬四季皮肤屏障节律波动，定制贴合节气气候的精准内容沟通主线",
            layout_id=LayoutId.timeline_chevron_flow,
            insights=(
                ("春 · 舒敏", "换季花粉风燥期：主推 28 天泛红修护挑战", "Q1–Q2"),
                ("夏 · 沁润", "空调与晒后维稳：轻盈水感精华叠涂指南", "Q2–Q3"),
                ("秋 · 蓄水", "昼夜温差骤降期：油水双萃深度锁水企划", "Q3–Q4"),
                ("冬 · 筑障", "干冷暖气肌护礼：年末替芯环保礼盒季", "Q4 收官"),
            ),
            kpis=(("4 季", "节奏节点", "s1"), ("+48%", "季节共振热度", "s2")),
            fig_kind="origin",
            fig_param="benchmark_scatter",
            fig_data={"xlabel": "Content Resonance Index", "ylabel": "Organic Search Lift (%)"},
        ),
        # 13. pdf_gantt_5yr_matrix (#19)
        DemoContentSlideSpec(
            section_name="4.3 重点大促与新品上市协同甘特矩阵",
            eyebrow="04 · CAMPAIGN GANTT",
            title="4.3 重点大促与新品上市协同甘特矩阵",
            takeaway="前置 6 周蓄水与小样派发，避免大促当天临时降价内卷，稳固品牌中高端价格锚点",
            layout_id=LayoutId.pdf_gantt_5yr_matrix,
            insights=(
                ("产品供应备货", "山茶修护精华与洁颜蜜完成首批双检入库", "供应"),
                ("内容口碑蓄水", "上线敏感肌 28 天实测专栏与质感物料包", "种草"),
                ("美学空间快闪", "四城独立买手店开设素屿香氛体验展台", "快闪"),
                ("会员复购礼遇", "上线环保替芯积分兑换与季度空瓶计划", "复购"),
            ),
            table_headers=("营销模块", "2026 Q1", "2026 Q2", "2026 Q3", "2026 Q4", "2027 Q1"),
            table_rows=(
                ("产品备货", "主力品：精华/面霜首批合规备案与入仓", "-", "-", "-", "-"),
                ("内容蓄水", "-", "实测专栏：200 份 28 天斑贴与肤感日志", "-", "-", "-"),
                ("空间快闪", "-", "-", "四城联名：线下买手店视觉展台落地", "-", "-"),
                ("复购会员", "-", "-", "-", "环保礼盒：替芯上线与私域周年庆回馈", "春季焕新"),
            ),
        ),
    ),
    closing_title="以素为始 · 久润成屿",
    closing_subtitle="SUYU 品牌策划组 · 素屿品牌策划事务所（2026）",
)


_PACK08_BENTO_DOC = SyntheticDemoDocument(
    doc_id="demo_08_yunfan_q4review",
    template_pack_id=TemplatePackId.bento_grid_pro,
    domain_tag="季度经营复盘",
    deck_title="云帆协作 SaaS 2026 Q4 经营与增长复盘",
    deck_subtitle="YUNFAN CLOUD · 2026 Q4 OPERATING REVIEW & 2027 Q1 PLAN",
    author="云帆经营分析部",
    advisor="",
    affiliation="云帆科技 YunFan Cloud",
    monogram="YFC",
    major_label="SaaS 经营与增长分析",
    discipline="social_econ",
    scenario=ScenarioType.group_meeting,
    parts=(
        DemoPartMeta("01", "Q4 核心经营仪表盘", "EXECUTIVE DASHBOARD", "经营总览", 3),
        DemoPartMeta("02", "获客效率与渠道转化漏斗", "ACQUISITION & FUNNEL", "获客转化", 3),
        DemoPartMeta("03", "产品留存、效能与成本归因", "RETENTION & UNIT COST", "留存效能", 4),
        DemoPartMeta("04", "2027 Q1 行动项与资源排期", "2027 Q1 ACTION PLAN", "下季规划", 3),
    ),
    slides=(
        # 1. bento_mosaic_grid (#04)
        DemoContentSlideSpec(
            section_name="1.1 季度核心营收 KPI 总览",
            eyebrow="Q4 · EXECUTIVE KPI",
            title="1.1 季度核心营收 KPI 总览",
            takeaway="Q4 净新增 ARR 达 1,680 万元（+22.4% QoQ），净收入留存（NDR）攀升至 116.8%",
            layout_id=LayoutId.bento_mosaic_grid,
            insights=(
                ("总 ARR 稳步突破", "年度经常性收入达 8,420 万元，达成季度目标 108%", "ON TRACK"),
                ("大客增购驱动 NDR", "百人以上企业座席增购与模块升级贡献 62% 净增量", "NDR 116.8%"),
                ("毛利率突破新高", "推理资源与对象存储降本带动综合毛利抬升 4.2pp", "78.4% GM"),
                ("现金流健康稳健", "经营性净现金流连续 3 个季度保持正值且余额充裕", "现金流 +"),
            ),
            kpis=(("¥1,680万", "Q4 净新增 ARR", "s1"), ("116.8%", "净收入留存 NDR", "s2")),
            fig_kind="origin",
            fig_param="nature_horizontal_ranked",
            fig_data={
                "labels": ["Q4 Target", "Q1 Actual", "Q2 Actual", "Q3 Actual", "Q4 Actual"],
                "values": [78.0, 62.0, 70.0, 81.0, 96.0],
                "xlabel": "ARR Goal Attainment Index (%)",
            },
        ),
        # 2. pdf_summary_left2_rightfig (#05)
        DemoContentSlideSpec(
            section_name="1.2 Q1–Q4 净新增 ARR 与达成率走势",
            eyebrow="Q4 · ARR TRAJECTORY",
            title="1.2 Q1–Q4 净新增 ARR 与达成率走势",
            takeaway="全年季度净新增收入呈加速度跃升，Q4 提前两周撞线完成年度 8,000 万目标",
            layout_id=LayoutId.pdf_summary_left2_rightfig,
            insights=(
                ("产品驱动增购起量", "协作模板库与团队权限包上线后，老客自然扩展席位加速\n销售周期缩短 9 天", "PLG 增速"),
                ("客单价结构上移", "年付费占比由 Q1 的 54% 提升至 Q4 的 73%\n显著平滑季节回款波动", "年付占比 73%"),
                ("双轴趋势证实营收增长与毛利改善同步兑现。", "双指标上行"),
            ),
            kpis=(("全年 ARR", "¥8,420万", "s1"), ("环比增速", "+22.4%", "s2")),
            fig_kind="origin",
            fig_param="origin_dual_y_axis",
            fig_caption="Fig. 5  2026 Q1–Q4 季度净新增收入与毛利率同步改善走势",
        ),
        # 3. data_dashboard_table (#06)
        DemoContentSlideSpec(
            section_name="1.3 分客群（SMB / 中型 / 企业版）收入结构",
            eyebrow="Q4 · SEGMENT MIX",
            title="1.3 分客群（SMB / 中型 / 企业版）收入结构",
            takeaway="中型团队与企业版合计贡献 74% ARR，其中企业版年度续费率高达 95.4%",
            layout_id=LayoutId.data_dashboard_table,
            insights=(
                ("企业版增速领跑", "Q4 新增 34 家千人级私有部署与专有集群客户\n单客年费中位数 24 万元", "企业版 +41%"),
                ("小微团队保持广度", "自助注册月活维持健康基数，持续向中型团队自然孵化升级", "健康漏斗"),
            ),
            kpis=(("74.2%", "中大型贡献", "s1"), ("95.4%", "企业续费", "s2")),
            fig_kind="origin",
            fig_param="nature_grouped_bar",
            fig_data={
                "categories": ["SMB", "Mid-Market", "Enterprise", "Edu-Gov"],
                "series": [
                    {"name": "2026 Q3 (M)", "values": [19.4, 24.8, 22.6, 5.2], "errors": [0.8, 1.1, 1.3, 0.4]},
                    {"name": "2026 Q4 (M)", "values": [21.7, 29.2, 31.8, 6.5], "errors": [0.9, 1.2, 1.6, 0.5]},
                ],
                "ylabel": "Segment ARR (Million RMB)",
            },
            table_headers=("客群分层", "Q4 ARR (万)", "环比变化", "年度续费率"),
            table_rows=(
                ("小微 SMB", "2,170", "+11.8%", "78.2%"),
                ("中型团队 Mid", "2,920", "+17.7%", "89.6%"),
                ("企业版 Enterprise", "3,180", "+40.7%", "95.4%"),
            ),
        ),
        # 4. funnel_screening_flow (#08)
        DemoContentSlideSpec(
            section_name="2.1 注册 → 激活 → 试用 → 付费全链路漏斗",
            eyebrow="Q4 · CONVERSION FUNNEL",
            title="2.1 注册 → 激活 → 试用 → 付费全链路漏斗",
            takeaway="优化新用户前 3 分钟一键导入模板路径后，首日激活率提升 11.4pp 至 68.2%",
            layout_id=LayoutId.funnel_screening_flow,
            insights=(
                ("注册线索稳步扩容", "Q4 自然注册与演示预约共 48,200 团队（+16% QoQ）", "48.2K 注册"),
                ("首日成功导出激活", "68.2% 在首日完成首次导出或协同创建（+11.4pp）", "68.2% 激活"),
                ("14日深度团队试用", "24.6% 邀请 >=3 名成员共同协作进入深度试用", "24.6% 团队试"),
                ("付费转化撞线达标", "7.4% 最终升级年付席位（环比 +1.1pp）", "7.4% 转化"),
            ),
            fig_kind="origin",
            fig_param="cs_roc_curve",
            fig_data={
                "labels": [
                    "Q4 Funnel Model (AUC = 0.942)",
                    "Q3 Funnel Model (AUC = 0.896)",
                    "Lead Score Only (AUC = 0.841)",
                    "Baseline Rule (AUC = 0.785)",
                ],
            },
        ),
        # 5. pdf_left_hero_fig_right_3stack (#09)
        DemoContentSlideSpec(
            section_name="2.2 四大获客渠道 CAC 与 LTV/CAC 对比",
            eyebrow="Q4 · CHANNEL EFFICIENCY",
            title="2.2 四大获客渠道 CAC 与 LTV/CAC 对比",
            takeaway="内容检索与老客转介的 LTV/CAC 分别达到 5.8x 与 6.4x，明显优于纯付费信息流广告",
            layout_id=LayoutId.pdf_left_hero_fig_right_3stack,
            insights=(
                ("转介裂变成本最低", "导出页自然品牌水印与团队邀请贡献 28% 高质量新客\n单客获客成本仅 640 元", "6.4x LTV/CAC"),
                ("场景指南搜索稳健", "行业白皮书与模板文档带来精准高意图自然流量\n首月付费周期短于 9 天", "5.8x LTV/CAC"),
                ("信息流 ROI 边际趋缓", "竞价词单次点击成本同比上涨 24%\nQ1 拟主动缩减泛流量投放预算 30%", "缩减低效"),
            ),
            fig_kind="origin",
            fig_param="paired_gain_bar",
            fig_data={
                "categories": ["Referral", "Organic SEO", "Co-Partner", "Paid Feed"],
                "control": [4.9, 4.4, 3.1, 2.3],
                "this_work": [6.4, 5.8, 3.9, 2.4],
                "control_label": "2026 Q3",
                "work_label": "2026 Q4",
                "ylabel": "Channel LTV / CAC Ratio (x)",
            },
            fig_caption="Fig. 9  Q4 与 Q3 四大主要获客渠道 LTV/CAC 效率对比",
        ),
        # 6. three_line_table (#10)
        DemoContentSlideSpec(
            section_name="2.3 Q4 市场投放预算、线索与 ROI 明细",
            eyebrow="Q4 · SPEND & ROI TABLE",
            title="2.3 Q4 市场投放预算、线索与 ROI 明细",
            takeaway="总营销投入 560 万元撬动 2,420 万元首年合同额，整体市场 ROI 提升至 4.32 倍",
            layout_id=LayoutId.three_line_table,
            insights=(
                ("整体 ROI 达 4.32x", "较上季度 3.74x 提升 15.5%，结构调优效果显现", "效率抬升"),
                ("高意向线索聚焦", "高意图搜索与生态联名线索成单率高出均值 2.1 倍", "精准线索"),
                ("回本周期压缩", "全渠道平均 CAC 回本周期由 10.4 月降至 8.2 月", "8.2 月回本"),
            ),
            table_headers=("获客渠道", "季度投入 (万)", "有效线索", "付费转化率", "首年 ROI"),
            table_rows=(
                ("老客转介与裂变", "65", "4,120", "11.2%", "6.4x"),
                ("搜索与内容矩阵", "160", "8,640", "8.1%", "5.8x"),
                ("行业生态联名", "115", "3,850", "6.4%", "3.9x"),
                ("竞价信息流投放", "220", "6,480", "3.8%", "2.4x"),
            ),
            table_caption="Table 1  2026 Q4 市场分渠道预算消耗与首年产出对照表",
            highlight_best=True,
        ),
        # 7. pdf_banner_dualfig_bottom (#12)
        DemoContentSlideSpec(
            section_name="3.1 2026 各季度队列 30/90/180 日留存曲线",
            eyebrow="Q4 · COHORT RETENTION",
            title="3.1 2026 各季度队列 30/90/180 日留存曲线",
            takeaway="Q3 与 Q4 队列 30 日留存分别升至 72.4% 与 76.8%，留存曲线尾部出现显著平滑走平信号",
            layout_id=LayoutId.pdf_banner_dualfig_bottom,
            insights=(
                ("首周里程碑拉动显著", "首周搭建 >=2 个共享协作空间的团队\n90 日留存高达 79%，是未搭建组的 2.5 倍", "79% 高留存"),
                ("长尾流失收敛 3.2pp", "智能权限模板与自动周报推送上线后\n第 3 个月活跃衰减明显收窄", "尾部走平"),
            ),
            fig_kind="origin",
            fig_param="kinetics_spline",
            fig_data={
                "x": [1, 7, 14, 30, 60, 90, 120, 180],
                "series": [
                    {"name": "2026 Q4 Cohort", "y": [100, 88, 82, 77, 74, 72, 71, 70], "marker": "o", "hollow": False},
                    {"name": "2026 Q2 Cohort", "y": [100, 82, 74, 67, 62, 59, 57, 56], "marker": "s", "hollow": True},
                    {"name": "2025 Baseline", "y": [100, 76, 65, 56, 49, 45, 42, 40], "marker": "^", "hollow": True},
                ],
                "xlabel": "Days Since Team Creation",
                "ylabel": "Active Team Retention (%)",
                "peak_note": "+17pp vs 2025 baseline",
            },
            fig_caption="Fig. 12  2026 各季度注册团队长期留存率走平验证",
        ),
        # 8. quadrant_2x2_matrix (#13)
        DemoContentSlideSpec(
            section_name="3.2 核心功能使用频次与续费相关性四象限",
            eyebrow="Q4 · FEATURE MATRIX",
            title="3.2 核心功能使用频次与续费相关性四象限",
            takeaway="“多人批注审阅”与“模板库复用”落在高频高续费黄金象限，是决定续约的核心杠杆",
            layout_id=LayoutId.quadrant_2x2_matrix,
            insights=(
                ("高频 × 高续费（核心区）", "共享空间、多人批注、公式/图表联动续约贡献度 r > 0.71", "加码打磨"),
                ("低频 × 高续费（高潜区）", "权限审计与版本对比强绑定企业续费，需提升入口可见度", "加强引导"),
                ("高频 × 低粘性（基础区）", "单机格式导入是流量入口，须引导用户走向团队协作流", "承接转化"),
                ("低频 × 低粘性（精简区）", "冗杂换肤小部件使用不足 3%，下季度暂停投入转向核心性能", "果断收敛"),
            ),
            kpis=(("r = 0.74", "批注相关", "s1"), ("2.5x", "协作粘性", "s2")),
            fig_kind="origin",
            fig_param="benchmark_scatter",
            fig_data={"xlabel": "Weekly Active Team Penetration (%)", "ylabel": "Annual Renewal Lift (%)"},
        ),
        # 9. pdf_tri_column_fig_cards (#14)
        DemoContentSlideSpec(
            section_name="3.3 云资源与推理单位成本优化（-34%）",
            eyebrow="Q4 · UNIT COST DROP",
            title="3.3 云资源与推理单位成本优化（-34%）",
            takeaway="通过静态预览内容哈希缓存、分级计算调度与对象存储生命周期归档，单位租户月均成本降 34%",
            layout_id=LayoutId.pdf_tri_column_fig_cards,
            insights=(
                ("内容哈希零重算", "高频模板与统计图表命中缓存率达 78%\n消减重复计算开销 42%", "省 42% 算力"),
                ("混部弹性缩容", "闲时批处理任务调度至竞价实例\n计算资源利用率抬升至 74%", "利用率 74%"),
                ("冷热存储分层", "90 天未访中间态缓存自动归档瘦身\n存储费用同比压缩 31%", "存储 -31%"),
                ("支撑综合毛利率攀升至 78.4%", "毛利提升"),
            ),
            kpis=(("单位成本", "-34.2%", "s1"), ("缓存命中", "78.4%", "s2"), ("毛利贡献", "+4.2pp", "s3")),
            fig_kind="origin",
            fig_param="nature_step_drop_zoom",
            fig_data={
                "categories": ["Q1", "+Cache", "+Prebuild", "+Spot", "+Tiered", "Q4-End"],
                "ylabel": "Relative Infra Cost (%)",
            },
        ),
        # 10. vs_center_wing (#15)
        DemoContentSlideSpec(
            section_name="3.4 流失客户访谈归因与高危预警信号",
            eyebrow="Q4 · CHURN ANALYSIS",
            title="3.4 流失客户访谈归因与高危预警信号",
            takeaway="82 份已流失账户回访显示，“历史资产迁移断层”与“内部推不动全员协作”占流失原因 64%",
            layout_id=LayoutId.vs_center_wing,
            insights=(
                ("历史文档导入障碍", "旧版复杂排版文件迁移失真导致早期弃用，占比 36%", "36% 首因"),
                ("成员激活人数 < 2", "购买 14 天后仅采购者本人登录的高危账号流失率超 68%", "孤岛预警"),
                ("部署专属过渡引导", "客户成功团队提前第 7 天介入导入首批模板，挽回率达 54%", "54% 挽回"),
            ),
            kpis=(("36%", "迁移失真", "s1"), ("28%", "孤岛未活", "s2")),
            fig_kind="origin",
            fig_param="nature_horizontal_ranked",
            fig_data={
                "labels": ["Price Sensitive", "Feature Gap", "Admin Turn", "Solo Usage", "Migration Fail"],
                "values": [11.0, 14.0, 19.0, 28.0, 36.0],
                "xlabel": "Share of Churned Accounts (%)",
            },
        ),
        # 11. swimlane_roadmap_grid (#17)
        DemoContentSlideSpec(
            section_name="4.1 2027 Q1 跨部门重点交付并行泳道图",
            eyebrow="Q1 · PARALLEL SWIMLANES",
            title="4.1 2027 Q1 跨部门重点交付并行泳道图",
            takeaway="产研、增长与客户成功三大职能条线围绕“激活率 75% + 私有版交付”同步推进",
            layout_id=LayoutId.swimlane_roadmap_grid,
            insights=(
                ("产研核心线", "发布高还原文档迁移器 + 权限审计 v2，缩短企业版部署至 1 小时", "M1–M2 交付"),
                ("增长市场线", "压降信息流 30% 倾斜至搜索与生态合作，推出行业白皮书合辑", "ROI 4.8x"),
                ("客户成功线", "上线流失健康度雷达，第 7 天主动干预未达双人协作的新租户", "流失率 < 4%"),
            ),
            kpis=(("3 条线", "并行交付", "s1"), ("75%", "Q1 激活目标", "s2")),
            fig_kind="mech",
            fig_param="roadmap_4stage",
            mermaid_code="flowchart LR\nP1[Doc Migrator]-->M[Q1 Release]\nP2[SEO & Referral]-->M\nP3[Health Radar]-->M",
        ),
        # 12. hub_spoke_radial (#18)
        DemoContentSlideSpec(
            section_name="4.2 2027 Q1 北极星指标与关键结果树",
            eyebrow="Q1 · OKR TREE",
            title="4.2 2027 Q1 北极星指标与关键结果树",
            takeaway="锚定“百人月活协作团队净增量”为唯一北极星，倒逼获客、产品与留存同频共振",
            layout_id=LayoutId.hub_spoke_radial,
            insights=(
                ("KR1 营收增长稳步", "净新增 ARR 冲击 2,100 万元，年度 ARR 跨越 1 亿元门槛", "KR1 ARR"),
                ("KR2 激活路径提纯", "首日导出激活率由 68.2% 抬升至 75%，团队试用转化达 28%", "KR2 激活"),
                ("KR3 长期留存巩固", "NDR 守住 118%+ 标杆线，14 日孤岛账户挽回率提升至 65%", "KR3 留存"),
                ("KR4 单位经济健康", "整体市场 ROI 提升至 4.8x，单租户毛利率稳守 79%", "KR4 效率"),
            ),
            kpis=(("¥1.05 亿", "Q1 目标 ARR", "s1"), ("118%", "目标 NDR", "s2")),
            fig_kind="origin",
            fig_param="social_radar_profile",
            fig_data={
                "dimensions": ["ARR Growth", "Activation", "Team Retention", "NDR", "Channel ROI", "Gross Margin"],
                "series": [
                    {"name": "2027 Q1 Target", "values": [95, 88, 86, 94, 90, 92], "ls": "-"},
                    {"name": "2026 Q4 Actual", "values": [84, 79, 77, 88, 81, 86], "ls": "--"},
                    {"name": "2026 Q2 Base", "values": [66, 61, 63, 72, 65, 74], "ls": ":"},
                ],
            },
        ),
        # 13. fig_left_3step_chain (#19)
        DemoContentSlideSpec(
            section_name="4.3 关键经营风险清单与熔断预案",
            eyebrow="Q1 · RISK GUARDRAILS",
            title="4.3 关键经营风险清单与熔断预案",
            takeaway="针对价格竞争加剧、算力峰谷波动与企业长周期回款设立三道自动化风控阈值",
            layout_id=LayoutId.fig_left_3step_chain,
            insights=(
                ("禁止基础版恶性降价", "守住标准席位底线，通过行业模板增值包替代现金折让", "价格守卫"),
                ("算力弹性水位预警", "推理集群利用率触及 82% 自动扩容，保障高峰时段 SLA", "容量阈值"),
                ("应收账款分级催收", "企业版合同按交付里程碑分段确认，90 天以上逾期自动预警", "回款控制"),
            ),
            kpis=(("99.95%", "SLA 底线", "s1"), ("< 1.8%", "坏账红线", "s2")),
            fig_kind="origin",
            fig_param="origin_bar_swarm_stat",
            fig_caption="Fig. 19  四项季度风控压力测试指标分布与安全边界对比",
        ),
    ),
    closing_title="稳健增长 · 聚焦留存",
    closing_subtitle="云帆经营分析部 · 云帆科技 YunFan Cloud（2026 Q4）",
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
