import type { CoverTemplateId, DesignStyle, DisciplineId, ScenarioType, TemplatePackId } from "../types/deckSpec";
import type { ParadigmId } from "../utils/draftStorage";

export type GalleryCategory = "all" | "general" | "analytics" | "academic";

export const GALLERY_CATEGORY_TABS: Array<{ id: GalleryCategory; label: string }> = [
  { id: "all", label: "全部" },
  { id: "general", label: "通用汇报" },
  { id: "analytics", label: "数据分析" },
  { id: "academic", label: "学术答辩" },
];

export const NPG_COLORS = {
  red: "#E64B35",
  navy: "#3C5488",
  teal: "#00A087",
  sky: "#4DBBD5",
  salmon: "#F39B7F",
  control: "#D1D5DB",
  ink: "#111111",
  muted: "#4B5563",
  line: "#E5E7EB",
} as const;

export interface CuratedExampleItem {
  id:
    | "quarterly_report"
    | "business_review"
    | "tech_architecture"
    | "lab_meeting"
    | "thesis_defense"
    | "literature_reading";
  title: string;
  category: Exclude<GalleryCategory, "all">;
  categoryLabel: string;
  subtitle: string;
  deckTitle: string;
  author: string;
  affiliation: string;
  advisor?: string;
  dateStr: string;
  scenario: ScenarioType;
  discipline: DisciplineId;
  paradigm: ParadigmId;
  templatePackId: TemplatePackId;
  coverTemplate: CoverTemplateId;
  designStyle: DesignStyle;
  paletteId: string;
  primaryColor: string;
  secondaryColor: string;
  /** Optional direct action for literature reading example (opens real splitter or builds real deck) */
  openLiteratureDeck?: boolean;
  sourceMarkdown: string;
}

export const CURATED_EXAMPLES: CuratedExampleItem[] = [
  {
    id: "quarterly_report",
    title: "项目季度汇报",
    category: "general",
    categoryLabel: "通用汇报",
    subtitle: "KPI 数字锚点 · 进度甘特 · 版本对比表",
    deckTitle: "智能客服系统 Q4 季度项目汇报",
    author: "产品工程组",
    affiliation: "平台研发中心",
    dateStr: "2026.12",
    scenario: "defense",
    discipline: "cs_engineering",
    paradigm: "cs_eng",
    templatePackId: "editorial_precision",
    coverTemplate: "hero_band_bottom_bar",
    designStyle: "defense_modular",
    paletteId: "custom_3C5488_E64B35",
    primaryColor: "#3C5488",
    secondaryColor: "#E64B35",
    sourceMarkdown: `# 智能客服系统 Q4 季度项目汇报

## 1. 季度核心目标与 KPI 达成
- 自动解决率较上季度提升 42%，峰值高峰工单排队时长下降 64%。
- 平均首次响应延迟从 800ms 降至 240ms，单次调用成本压降至 0.08元。
- 端到端客户满意度达到 90%，连续 6 周无 P1 级线上事故。

## 2. 重点模块迭代进度
- 阶段一：意图分层路由上线，覆盖售前咨询、订单查询与退换货 3 类高频场景。
- 阶段二：知识库增量索引改造，文档更新生效延迟从 2 小时缩短至 3 分钟。
- 阶段三：灰度发布与自动回滚机制完善，异常波动 30 秒内自动切流。

## 3. 核心版本性能对比
| 版本阶段 | 自动解决率 | 平均延迟 | 单次成本 | 满意度 |
| --- | --- | --- | --- | --- |
| 旧版规则引擎 | 48% | 800ms | 0.21元 | 72% |
| 检索增强 v1 | 69% | 460ms | 0.12元 | 83% |
| 分层路由 v2 | 90% | 240ms | 0.08元 | 90% |

## 4. 下季度推进计划
- 阶段一：完成全渠道工单 100% 放量，接入企业微信与 App 端实时会话。
- 阶段二：上线低置信度会话抽检看板，建立周度标注与提示词回归闭环。
- 阶段三：启动语音客服流式转写试点，控制端到端首字延迟在 350ms 内。`,
  },
  {
    id: "business_review",
    title: "业务数据复盘",
    category: "analytics",
    categoryLabel: "数据分析",
    subtitle: "NPG 多组统计对比 · 渠道漏斗 · 归因结论",
    deckTitle: "2026 H2 用户增长与留存数据复盘",
    author: "商业分析组",
    affiliation: "增长运营部",
    dateStr: "2026.12",
    scenario: "group_meeting",
    discipline: "social_econ",
    paradigm: "econ_soc",
    templatePackId: "journal_2026_tabs",
    coverTemplate: "left_aligned_rounded_panel",
    designStyle: "defense_modular",
    paletteId: "nature",
    primaryColor: "#E64B35",
    secondaryColor: "#4DBBD5",
    sourceMarkdown: `# 2026 H2 用户增长与留存数据复盘

## 1. 核心增长指标总览
- 下半年新增有效注册用户 18.4 万，较 H1 同比增长 31.6%。
- 30 日核心功能留存率提升至 46.8%（+8.6pp），付费转化率达 5.4%。
- 综合获客成本（CAC）下降 19.2%，首月投入产出比提升至 1.84x。

## 2. 分渠道转化与留存对比
| 获客渠道 | 新增占比 | 次日留存 | 30日留存 | 付费转化 |
| --- | --- | --- | --- | --- |
| 内容搜索 SEO | 36% | 64.2% | 51.4% | 6.8% |
| 社区口碑推荐 | 28% | 68.5% | 54.0% | 7.2% |
| 短视频信息流 | 24% | 49.1% | 34.6% | 3.1% |
| 合作活动引流 | 12% | 57.8% | 42.3% | 4.5% |

## 3. 留存提升关键归因（定量图表）
- 首日完成「首次导入并导出」动作的用户，30 日留存高出未完成组 2.7 倍。
- 新手引导由 5 步精简至 1 步直出后，首屏跳出率下降 22.4%。
- 模板预加载优化使交互等待缩短 58%，显著降低移动端中途流失。

## 4. 2027 Q1 增长策略
- 扩大高留存 SEO 与口碑渠道预算占比至 70%，收缩低效泛流量投放。
- 针对首日未导出用户增加轻量模板推荐，目标将次日激活率提升至 72%。
- 完善团队协作套餐定价测试，提升复购率与年度续费占比。`,
  },
  {
    id: "tech_architecture",
    title: "技术方案评审",
    category: "general",
    categoryLabel: "通用汇报",
    subtitle: "无框架构流程 · 容灾设计 · 性能基准表",
    deckTitle: "高并发文档实时渲染引擎架构评审",
    author: "基础架构组",
    affiliation: "核心技术部",
    dateStr: "2026.12",
    scenario: "midterm",
    discipline: "cs_engineering",
    paradigm: "cs_eng",
    templatePackId: "executive_minimal",
    coverTemplate: "top_bottom_bands_framed",
    designStyle: "consulting_editorial",
    paletteId: "custom_18181B_3C5488",
    primaryColor: "#18181B",
    secondaryColor: "#3C5488",
    sourceMarkdown: `# 高并发文档实时渲染引擎架构评审

## 1. 背景痛点与容量瓶颈
- 现网单机同步编译在高并发场景下 P99 延迟突破 4.8s，内存峰值达 3.6GB。
- 字体加载与大图重采样重复执行，导致 CPU 利用率长期高于 85%。
- 缺乏隔离沙箱与超时熔断，单个异常文档可能阻塞整个工作进程。

## 2. 新版无状态分层架构（机理路线）
- 接入层统一做文件大小校验、MIME 检测与 SHA-256 内容去重缓存。
- 解析层与渲染层解耦，支持按页增量重绘与预渲染热点缩略图。
- 编译任务纯内存流式输出，用户上传资源零落盘，任务结束立即释放。

## 3. 压测性能基准对比
| 压测指标 | 现网单机 v1 | 分层缓存 v2 | 异步隔离 v3 | 收益幅度 |
| --- | --- | --- | --- | --- |
| P50 响应耗时 | 1420ms | 510ms | 280ms | -80.3% |
| P99 响应耗时 | 4850ms | 1620ms | 740ms | -84.7% |
| 单机最大 QPS | 18 | 62 | 135 | +6.5x |
| 内存峰值占用 | 3.6GB | 1.8GB | 1.1GB | -69.4% |

## 4. 风险评估与灰度上线方案
- 字体一致性：容器预置开源中英双字体并锁定行距映射表，避免跨端漂移。
- 熔断降级：单页渲染超过 8s 自动返回矢量降级视图，整体导出 45s 兜底。
- 灰度节奏：先切 10% 只读预览流量观察 48 小时，无错误升高再全量切换。`,
  },
  {
    id: "lab_meeting",
    title: "组会进展汇报",
    category: "academic",
    categoryLabel: "学术答辩",
    subtitle: "实验条件筛选 · 统计显著性 · 下周计划",
    deckTitle: "电催化 CO2 还原双功能配体阶段进展",
    author: "陈思远",
    affiliation: "示例大学 · 化学与材料学院",
    dateStr: "2026.12",
    scenario: "group_meeting",
    discipline: "chem_pharma",
    paradigm: "chem_mat",
    templatePackId: "modular_defense",
    coverTemplate: "floating_rounded_hero_card",
    designStyle: "defense_modular",
    paletteId: "custom_00A087_3C5488",
    primaryColor: "#00A087",
    secondaryColor: "#3C5488",
    sourceMarkdown: `# 电催化 CO₂ 还原双功能配体阶段进展

## 1. 本周实验目标与设计思路
- 针对常规单齿配体在低过电位下法拉第效率（FE）衰减的问题，引入给电子吡啶-咪唑双齿骨架 L2。
- 在 0.5 M KHCO₃ 中性电解液中系统考察电位窗口（-0.6 V 至 -1.1 V vs. RHE）与稳定性。
- 目标实现目标产物选择性 >95%，连续电解 24 小时衰减小于 5%。

## 2. 配体条件筛选对照表
| 催化剂体系 | 过电位 (V) | 产率 (%) | 选择性 (%) | 电流密度 (mA/cm²) |
| --- | --- | --- | --- | --- |
| 空白对照 | -0.85 | 4.2 ± 0.8 | 52.0 | 6.4 |
| 配体 L1 | -0.85 | 64.2 ± 2.4 | 86.5 | 48.2 |
| 配体 L2 | -0.85 | 81.6 ± 1.9 | 94.2 | 76.5 |
| L2 优化条件 | -0.78 | 94.5 ± 1.3 | 99.1 | 112.8 |

## 3. 活性提升统计与稳定性验证（定量图表）
- L2 优化组在 -0.78 V 下法拉第效率达 99.1%，较 L1 净增 +12.6%（p < 0.001）。
- 原位拉曼监测证实 Fe³⁺/Fe²⁺ 价态可逆循环，关键中间体吸附能垒由 1.42 eV 降至 0.68 eV。
- 连续 24 小时恒电位测试后电流保持率为 96.3%，电极形貌无明显团聚。

## 4. 存在问题与下周安排
- 补充同位素 ¹³CO₂ 标记 GC-MS 实验，排除碳基底分解干扰。
- 扩大流动池电极面积至 4 cm²，验证工业级电流密度下的传质稳定性。
- 整理 XPS 高分辨谱图与 DFT 自由能台阶数据，准备中期汇报初稿。`,
  },
  {
    id: "thesis_defense",
    title: "毕业与开题答辩",
    category: "academic",
    categoryLabel: "学术答辩",
    subtitle: "极简封面目录 · 三线表 · 研究路线规划",
    deckTitle: "稀疏跨模态注意力在长序列医学影像中的研究",
    author: "林清禾",
    affiliation: "示例大学 · 智能医学研究院",
    advisor: "周明远 教授",
    dateStr: "2026.12",
    scenario: "defense",
    discipline: "bio_life",
    paradigm: "life_med",
    templatePackId: "editorial_precision",
    coverTemplate: "hero_band_bottom_bar",
    designStyle: "defense_modular",
    paletteId: "custom_3C5488_00A087",
    primaryColor: "#3C5488",
    secondaryColor: "#00A087",
    sourceMarkdown: `# 稀疏跨模态注意力在长序列医学影像中的研究

## 1. 研究背景与临床痛点
- 全切片病理影像与多期相 CT 序列长度常超 32K tokens，传统稠密注意力显存呈平方级增长。
- 跨模态病灶区域分布高度稀疏，无关背景噪声易导致早期微小结节漏检。
- 临床部署要求单卡推理延迟低于 500ms，并具备可追溯的视觉注意力依据。

## 2. 总体方法框架与创新点（机理路线）
- 提出分层窗口-全局门控机制，动态筛选 Top-15% 高信息量病灶 token 参与跨模态交互。
- 构建影像-报告双向对比对齐损失，在小样本标注队列下显著增强泛化稳健性。
- 设计轻量可解释热图解码头，直接输出符合病理分期共识的关键区域证据。

## 3. 消融实验与外部队列对比
| 模型配置 | 准确率 (%) | F1-Score | AUROC | 显存峰值 (GB) |
| --- | --- | --- | --- | --- |
| Dense Baseline | 81.2 | 79.5 | 0.864 | 22.8 |
| + 稀疏门控 | 86.8 | 85.1 | 0.908 | 14.2 |
| + 跨模态对齐 | 90.4 | 88.9 | 0.935 | 13.4 |
| 完整方案 (Ours) | 94.6 | 92.8 | 0.962 | 11.8 |

## 4. 论文成果与后续展望
- 在 3 家合作中心 1,840 例外部验证队列中，敏感度达 93.4%，推理延迟降低 56.8%。
- 32K 长上下文显存峰值压缩 48.2%，支持单张消费级显卡完成微调与推理。
- 后续将扩展至前瞻性多中心随访队列，并开源预处理与评估脚本。`,
  },
  {
    id: "literature_reading",
    title: "文献精读与拆图",
    category: "academic",
    categoryLabel: "学术答辩",
    subtitle: "多面板原图拆解 · 核心发现 · 方法评述",
    deckTitle: "联合免疫干预逆转 T 细胞耗竭表型文献精读",
    author: "王致远",
    affiliation: "示例大学 · 生命科学学院",
    dateStr: "2026.12",
    scenario: "literature_review",
    discipline: "bio_life",
    paradigm: "life_med",
    templatePackId: "sidebar_arch_curve",
    coverTemplate: "chevron_v_cut_banner",
    designStyle: "defense_modular",
    paletteId: "custom_00A087_E64B35",
    primaryColor: "#00A087",
    secondaryColor: "#E64B35",
    openLiteratureDeck: true,
    sourceMarkdown: `# 联合免疫干预逆转 T 细胞耗竭表型文献精读

## 1. 文献概览与核心科学问题
- 精读来源：Nature Medicine (2025) 多中心单细胞转录组与空间免疫图谱研究。
- 核心问题：实体瘤微环境中 CD8⁺ T 细胞为何对单药 PD-1 阻断产生原发耐药。
- 研究假设：联合表观遗传重塑剂可重编程耗竭前体亚群，恢复杀伤持久性。

## 2. 队列分组与关键定量结果
| 干预分组 | 样本量 (n) | CD8⁺ 浸润 (%) | 肿瘤抑制率 (%) | 中位生存期 (天) |
| --- | --- | --- | --- | --- |
| 对照组 Control | 12 | 24.5 ± 3.1 | 0.0 | 28 |
| 低剂量 Low | 12 | 46.8 ± 3.6 | 38.4 | 41 |
| 高剂量 High | 12 | 69.4 ± 2.9 | 61.2 | 56 |
| 联合组 Combo | 12 | 84.6 ± 2.4 | 82.7 | 78 |

## 3. 多面板关键图表拆解（定量图表）
- Fig. 1a 柱状分布显示联合组 CD8⁺ T 细胞浸润较对照净增 +128%（p < 0.001）。
- Fig. 1b 小提琴分布证实效应因子 GZMB 与 IFN-γ 转录水平同步上调。
- Fig. 1c 生存曲线与 Fig. 1d 相关性热图交叉验证了 CXCL9⁺ 巨噬细胞的预测价值。

## 4. 方法亮点、局限与课题启发
- 亮点：单细胞测序与空间荧光成像互证，且在独立临床队列中复现了生物标志物。
- 局限：动物模型随访周期为 90 天，尚缺长期免疫相关不良反应定量追踪。
- 启发：可在「拆图」工具中直接切分本篇 2×2 组合图并保留原比例尺入页。`,
  },
];

export interface NatureTemplateItem {
  id: string;
  code: string;
  name: string;
  category: Exclude<GalleryCategory, "all">;
  categoryLabel: string;
  desc: string;
  backendPackId: TemplatePackId;
  coverTemplate: CoverTemplateId;
  designStyle: DesignStyle;
  paletteId: string;
  primary: string;
  secondary: string;
  tertiary: string;
  thumbVariant:
    | "nature_mono"
    | "npg_data"
    | "deep_navy"
    | "emerald_teal"
    | "warm_slate"
    | "project_brief"
    | "tech_paper"
    | "thesis_classic"
    | "lit_multipanel"
    | "three_line_focus";
}

export const NATURE_TEMPLATES_10: NatureTemplateItem[] = [
  {
    id: "nature_mono",
    code: "01",
    name: "Nature 极简黑白",
    category: "academic",
    categoryLabel: "学术答辩",
    desc: "纯白底 · 0.75pt 黑线 · 高对比无框排版",
    backendPackId: "editorial_precision",
    coverTemplate: "hero_band_bottom_bar",
    designStyle: "zero_fill_frameless",
    paletteId: "custom_111111_E64B35",
    primary: "#111111",
    secondary: "#E64B35",
    tertiary: "#4B5563",
    thumbVariant: "nature_mono",
  },
  {
    id: "npg_data",
    code: "02",
    name: "NPG 经典数据",
    category: "analytics",
    categoryLabel: "数据分析",
    desc: "珊瑚红 × 深海蓝 × 翡翠青 · 统计图优先",
    backendPackId: "journal_2026_tabs",
    coverTemplate: "left_aligned_rounded_panel",
    designStyle: "defense_modular",
    paletteId: "nature",
    primary: "#E64B35",
    secondary: "#3C5488",
    tertiary: "#00A087",
    thumbVariant: "npg_data",
  },
  {
    id: "deep_navy",
    code: "03",
    name: "深海蓝刊",
    category: "academic",
    categoryLabel: "学术答辩",
    desc: "NPG 深海蓝细线标尺 · 稳重期刊风",
    backendPackId: "editorial_precision",
    coverTemplate: "hero_band_bottom_bar",
    designStyle: "defense_modular",
    paletteId: "custom_3C5488_4DBBD5",
    primary: "#3C5488",
    secondary: "#4DBBD5",
    tertiary: "#E64B35",
    thumbVariant: "deep_navy",
  },
  {
    id: "emerald_teal",
    code: "04",
    name: "翡翠青析",
    category: "analytics",
    categoryLabel: "数据分析",
    desc: "翡翠青数据主色 · 清晰生医与定量对比",
    backendPackId: "modular_defense",
    coverTemplate: "floating_rounded_hero_card",
    designStyle: "defense_modular",
    paletteId: "custom_00A087_3C5488",
    primary: "#00A087",
    secondary: "#3C5488",
    tertiary: "#4DBBD5",
    thumbVariant: "emerald_teal",
  },
  {
    id: "warm_slate",
    code: "05",
    name: "暖灰极简商务",
    category: "general",
    categoryLabel: "通用汇报",
    desc: "石板炭灰 × 暖鲑橘 · 克制汇报质感",
    backendPackId: "executive_minimal",
    coverTemplate: "top_bottom_bands_framed",
    designStyle: "consulting_editorial",
    paletteId: "custom_374151_F39B7F",
    primary: "#374151",
    secondary: "#F39B7F",
    tertiary: "#9CA3AF",
    thumbVariant: "warm_slate",
  },
  {
    id: "project_brief",
    code: "06",
    name: "项目复盘简报",
    category: "general",
    categoryLabel: "通用汇报",
    desc: "数字锚点 + 里程碑甘特 + 双栏结论",
    backendPackId: "journal_2026_tabs",
    coverTemplate: "left_aligned_rounded_panel",
    designStyle: "defense_modular",
    paletteId: "custom_18181B_00A087",
    primary: "#18181B",
    secondary: "#00A087",
    tertiary: "#4DBBD5",
    thumbVariant: "project_brief",
  },
  {
    id: "tech_paper",
    code: "07",
    name: "技术白皮书",
    category: "general",
    categoryLabel: "通用汇报",
    desc: "左对齐目录导轨 · 架构与压测基准",
    backendPackId: "sidebar_arch_curve",
    coverTemplate: "chevron_v_cut_banner",
    designStyle: "consulting_editorial",
    paletteId: "custom_1E293B_4DBBD5",
    primary: "#1E293B",
    secondary: "#4DBBD5",
    tertiary: "#3C5488",
    thumbVariant: "tech_paper",
  },
  {
    id: "thesis_classic",
    code: "08",
    name: "毕业答辩典藏",
    category: "academic",
    categoryLabel: "学术答辩",
    desc: "极简封面 · 清晰目录 · 章节进度线",
    backendPackId: "editorial_precision",
    coverTemplate: "hero_band_bottom_bar",
    designStyle: "defense_modular",
    paletteId: "custom_3C5488_E64B35",
    primary: "#3C5488",
    secondary: "#E64B35",
    tertiary: "#00A087",
    thumbVariant: "thesis_classic",
  },
  {
    id: "lit_multipanel",
    code: "09",
    name: "文献精读多图",
    category: "academic",
    categoryLabel: "学术答辩",
    desc: "宽幅多面板插图区 · 角标引文联动",
    backendPackId: "modular_defense",
    coverTemplate: "floating_rounded_hero_card",
    designStyle: "defense_modular",
    paletteId: "custom_00A087_E64B35",
    primary: "#00A087",
    secondary: "#E64B35",
    tertiary: "#3C5488",
    thumbVariant: "lit_multipanel",
  },
  {
    id: "three_line_focus",
    code: "10",
    name: "极简三线表专题",
    category: "analytics",
    categoryLabel: "数据分析",
    desc: "无竖线出版级三线表 · 最优值高亮",
    backendPackId: "executive_minimal",
    coverTemplate: "top_bottom_bands_framed",
    designStyle: "zero_fill_frameless",
    paletteId: "custom_111827_3C5488",
    primary: "#111827",
    secondary: "#3C5488",
    tertiary: "#E64B35",
    thumbVariant: "three_line_focus",
  },
];
