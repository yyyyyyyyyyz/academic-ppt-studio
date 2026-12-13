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
  muted: "#4A4A46",
  line: "#E5E7EB",
} as const;

export const HERO_NPG_SWATCHES: Array<{
  id: string;
  label: string;
  primary: string;
  secondary: string;
  paletteId: string;
}> = [
  { id: "red", label: "珊瑚红", primary: "#E64B35", secondary: "#3C5488", paletteId: "custom_E64B35_3C5488" },
  { id: "navy", label: "深海蓝", primary: "#3C5488", secondary: "#E64B35", paletteId: "custom_3C5488_E64B35" },
  { id: "teal", label: "翡翠青", primary: "#00A087", secondary: "#3C5488", paletteId: "custom_00A087_3C5488" },
  { id: "sky", label: "晴空蓝", primary: "#4DBBD5", secondary: "#3C5488", paletteId: "custom_4DBBD5_3C5488" },
];

export interface QuickFillPrompt {
  id: string;
  label: string;
  text: string;
}

export const QUICK_FILL_PROMPTS: QuickFillPrompt[] = [
  {
    id: "q4_brief",
    label: "季度汇报",
    text: `# 智能客服系统 2026 H2 季度项目汇报

## 1. 季度核心目标与 KPI 达成
- 自动解决率较上季度提升 42%，高峰时段工单排队时长下降 64%。
- 平均首次响应延迟从 800ms 降至 240ms，单次调用成本压降至 0.08元。
- 端到端客户满意度达到 90%，连续 6 周无 P1 级线上事故。

## 2. 重点模块迭代进度
- 意图分层路由上线，覆盖售前咨询、订单查询与退换货 3 类高频场景。
- 知识库增量索引改造，文档更新生效延迟从 2 小时缩短至 3 分钟。

## 3. 核心版本性能对比
| 版本阶段 | 自动解决率 | 平均延迟 | 单次成本 | 满意度 |
| --- | --- | --- | --- | --- |
| 旧版规则引擎 | 48% | 800ms | 0.21元 | 72% |
| 检索增强 v1 | 69% | 460ms | 0.12元 | 83% |
| 分层路由 v2 | 90% | 240ms | 0.08元 | 90% |

## 4. 下季度推进计划
- 完成全渠道工单 100% 放量，接入移动端与企业微信实时会话。
- 上线低置信度会话抽检看板，建立周度标注与回归评测闭环。`,
  },
  {
    id: "biz_data",
    label: "数据复盘",
    text: `# 订阅业务 2026 H2 增长与留存复盘

## 1. 核心营收概览
- 季度净新增 ARR 达 1,420 万元，环比增长 18.6%，付费转化率提升至 6.8%。
- 30 日核心留存率由 61.2% 提升至 74.5%，净收入留存（NDR）达 114%。

## 2. 渠道 ROI 对比（定量图表）
| 获客渠道 | 投放成本(万) | 新增付费 | 转化率 | 渠道 ROI |
| --- | --- | --- | --- | --- |
| 内容搜索 | 180 | 1,420 | 7.8% | 4.6x |
| 社群转介 | 65 | 860 | 9.4% | 5.8x |
| 信息流广告 | 240 | 980 | 4.1% | 2.4x |
| 行业联名 | 90 | 510 | 6.2% | 3.5x |

## 3. 留存关键驱动因素
- 首日完成模板导出用户 30 日留存达 82%，显著高于未导出用户的 31%。
- 团队协作席位上线后，次月流失率由 8.4% 降至 5.1%。

## 4. 下阶段预算调整
- 缩减低效信息流预算 30%，向内容搜索与社群推荐倾斜。
- 优化新用户前 3 分钟引导路径，缩短首次导出耗时。`,
  },
  {
    id: "chem_outline",
    label: "实验答辩",
    text: `# 电催化 CO2 还原催化剂筛选进展

## 1. 研究背景与目标
- 面向常温常压电催化 CO2 还原体系，降低副产物析氢（H2）竞争。
- 目标在 -0.8 V vs RHE 条件下实现 CO 法拉第效率 > 92% 与 100 h 稳定运行。

## 2. 催化剂性能对照（定量图表）
| 样品编号 | CO 选择性 | 电流密度 | 过电位 | 稳定时长 |
| --- | --- | --- | --- | --- |
| 空白碳载体 | 38.4% | 12.1 | 0.92V | 14h |
| 单金属 Ni-NC | 78.6% | 28.5 | 0.74V | 48h |
| 双位点 NiFe-NC | 94.6% | 46.2 | 0.61V | 120h |

## 3. 表征与稳定性结果
- 120 h 恒电位电解后电流衰减低于 3.2%，活性位点配位环境保持稳定。
- 原位红外显示 CO* 中间体脱附能垒显著降低。

## 4. 下一步实验安排
- 补充同位素标记与流动池大电流（200 mA）放大测试。
- 整理三线表与误差棒柱图，准备中期答辩稿。`,
  },
];

export interface CuratedExampleItem {
  id:
    | "quarterly_report"
    | "business_review"
    | "tech_architecture"
    | "lab_meeting"
    | "thesis_defense"
    | "literature_reading";
  panelLetter: "a" | "b" | "c" | "d" | "e" | "f";
  pageCount: number;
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
  sourceMarkdown: string;
}

export const CURATED_EXAMPLES: CuratedExampleItem[] = [
  {
    id: "quarterly_report",
    panelLetter: "a",
    pageCount: 12,
    title: "项目季度汇报",
    category: "general",
    categoryLabel: "通用汇报",
    subtitle: "KPI 锚点 · 进度甘特 · 版本对比三线表",
    deckTitle: "智能客服系统 Q4 季度项目汇报",
    author: "产品工程组",
    affiliation: "平台研发中心",
    dateStr: "2026.12",
    scenario: "group_meeting",
    discipline: "cs_engineering",
    paradigm: "cs_eng",
    templatePackId: "editorial_precision",
    coverTemplate: "hero_band_bottom_bar",
    designStyle: "zero_fill_frameless",
    paletteId: "custom_3C5488_E64B35",
    primaryColor: "#3C5488",
    secondaryColor: "#E64B35",
    sourceMarkdown: `# 智能客服系统 Q4 季度项目汇报

## 1. 季度执行摘要与核心目标
- 本季度围绕自动解决率、首次响应延迟与单次调用成本三项核心指标推进改造。
- 自动解决率由 48% 提升至 90%（+42%），高峰时段工单排队时长下降 64%。
- 平均首次响应延迟从 800ms 降至 240ms，连续 6 周无 P1 级线上故障。

## 2. 业务痛点与改造背景
- 旧版规则树维护成本高，新增业务政策需人工编写 200+ 条正则分支。
- 跨渠道知识库同步滞后约 2 小时，大促期间错答率一度达到 19.4%。
- 高并发时段人工坐席溢出率达 34%，夜间与周末等待时长超 6 分钟。

## 3. 系统分层架构改造
- 接入层统一汇聚 App、Web、小程序与企业微信会话流，实施限流与会话粘性路由。
- 路由层按置信度执行三级分流：高频标准问直出、检索增强推理、复杂诉求转人工。
- 知识层拆分商品参数、售后规则与订单状态实时接口，避免静态文档过期。

## 4. 重点模块迭代进度
- 第一阶段（10 月）：完成意图分层路由上线，覆盖售前咨询、订单查询与退换货。
- 第二阶段（11 月）：上线知识库增量索引，文档更新生效延迟缩短至 3 分钟。
- 第三阶段（12 月）：完善灰度发布与 30 秒自动回滚机制，通过双十二 3 倍压测。

## 5. 核心版本性能对比（定量图表）
| 版本阶段 | 自动解决率 | 平均延迟 | 单次成本 | 满意度 |
| --- | --- | --- | --- | --- |
| 旧版规则引擎 | 48% | 800ms | 0.21元 | 72% |
| 检索增强 v1 | 69% | 460ms | 0.12元 | 83% |
| 缓存优化 v1.5 | 79% | 340ms | 0.10元 | 86% |
| 分层路由 v2 | 90% | 240ms | 0.08元 | 90% |

## 6. 渠道覆盖与坐席减负效果（定量图表）
| 服务渠道 | 日均会话量 | 自动闭环率 | 平均处理时长 | 人工转接降幅 |
| --- | --- | --- | --- | --- |
| App 客服 | 18,400 | 91.2% | 42s | -58% |
| 小程序端 | 11,200 | 89.6% | 48s | -52% |
| 网页帮助 | 6,800 | 92.4% | 36s | -61% |
| 企业微信 | 4,300 | 84.5% | 55s | -41% |

## 7. 成本结构与算力优化
- 热点问题语义缓存命中率达 44%，直接削减重复推理开销 38%。
- 简单查单意图切换轻量分类模型，单次平均 Token 消耗降低 56%。
- 季度综合推理费用由预算 48 万元压降至 29.5 万元，节省 38.5%。

## 8. 线上风险识别与应对
- 识别长尾售后条款冲突 17 处，已建立法务与运营双人审核上线流程。
- 针对情绪激动会话新增实时情感预警，触发阈值后 3 秒内优先转接资深坐席。
- 低置信度回答强制展示政策出处链接并开启人工抽检复核。

## 9. 2026 H2 推进计划与里程碑
- Q1：完成全渠道工单 100% 放量，打通逆向物流实时状态查询。
- Q2：上线低置信度会话周度抽检看板，建立标注与提示词回归测试集。
- 2026 H2：启动语音客服流式转写试点，目标首字响应控制在 350ms 内。`,
  },
  {
    id: "business_review",
    panelLetter: "b",
    pageCount: 14,
    title: "业务数据复盘",
    category: "analytics",
    categoryLabel: "数据分析",
    subtitle: "NPG 趋势折线 · 留存归因 · 渠道 ROI 三线表",
    deckTitle: "年度订阅业务增长与留存数据复盘",
    author: "商业分析组",
    affiliation: "增长运营中心",
    dateStr: "2026.12",
    scenario: "group_meeting",
    discipline: "social_econ",
    paradigm: "econ_soc",
    templatePackId: "modular_defense",
    coverTemplate: "floating_rounded_hero_card",
    designStyle: "zero_fill_frameless",
    paletteId: "custom_E64B35_3C5488",
    primaryColor: "#E64B35",
    secondaryColor: "#3C5488",
    sourceMarkdown: `# 年度订阅业务增长与留存数据复盘

## 1. 全年核心经营指标概览
- 全年净新增 ARR 达 5,280 万元，同比增长 31.4%，Q4 单季贡献 1,640 万元。
- 综合付费转化率由 4.9% 提升至 6.8%（+1.9pp），客单价稳定在 298 元/年。
- 30 日活跃留存达 74.5%，净收入留存率（NDR）维持在 114% 健康区间。

## 2. 季度营收与增速走势（定量图表）
| 季度 | 新增 ARR(万) | 续费 ARR(万) | 付费用户数 | 环比增速 |
| --- | --- | --- | --- | --- |
| 2026 Q1 | 980 | 2,140 | 12,400 | 8.2% |
| 2026 Q2 | 1,210 | 2,420 | 15,100 | 14.5% |
| 2026 Q3 | 1,450 | 2,790 | 18,200 | 16.8% |
| 2026 Q4 | 1,640 | 3,180 | 21,600 | 13.7% |

## 3. 新客漏斗各环节转化拆解
- 首页访问至打开编辑器转化率达 46.2%，较改版前提升 11.4 个百分点。
- 首次成功导出文件比例达 62.8%，其中 78% 在 5 分钟内完成首份作品。
- 导出后 7 日内触发升级弹窗的付费转化率为 8.6%，为最高效触点。

## 4. 获客渠道成本与 ROI 对比（定量图表）
| 获客渠道 | 投放成本(万) | 新增付费 | 转化率 | 渠道 ROI |
| --- | --- | --- | --- | --- |
| 内容搜索 | 180 | 1,420 | 7.8% | 4.6x |
| 社群转介 | 65 | 860 | 9.4% | 5.8x |
| 行业联名 | 90 | 510 | 6.2% | 3.5x |
| 信息流广告 | 240 | 980 | 4.1% | 2.4x |

## 5. 细分人群付费画像分析
- 高校研究生与科研团队占比 54%，在开题、中期与答辩季呈现强周期峰值。
- 企业产品/咨询/工程汇报占比 31%，年付比例与续费稳定性最高（83%）。
- 教研课件与培训机构占比 15%，对模板批量复用与团队共享需求明确。

## 6. 用户队列留存趋势（定量图表）
| 注册队列 | 第 7 日留存 | 第 30 日留存 | 第 90 日留存 | 年化续费率 |
| --- | --- | --- | --- | --- |
| Q1 队列 | 68.4% | 61.2% | 48.6% | 71.2% |
| Q2 队列 | 72.1% | 66.8% | 53.4% | 75.8% |
| Q3 队列 | 75.6% | 70.9% | 57.9% | 79.4% |
| Q4 队列 | 79.2% | 74.5% | 61.8% | 82.1% |

## 7. 留存关键行为归因
- 首日完成模板导出用户 30 日留存达 82.0%，未导出用户仅为 31.4%。
- 使用过「数据画图」或「表格直转」的用户续费意愿高出纯文字用户 1.7 倍。
- 绑定机构署名与本地工程文件的用户 90 日回访频次均值达 9.4 次。

## 8. 流失原因与退款工单分析
- 调研 640 份流失问卷：低频阶段性使用占 46%（如答辩结束）。
- 导出后局部二次排版耗时占 27%，主要集中在表格与图表配色不统一。
- 价格敏感占 16%，推出 4.9 元单次省心包后试用转付费提升 2.3 倍。

## 9. 定价档位贡献结构
- 单次省心包贡献 52% 首次付费订单，有效降低新客决策门槛。
- 30 天畅用码贡献 38% 总营收，集中用于答辩与汇报冲刺期。
- 年度专业版与团队席位客单价高，贡献 44% 稳定续费现金流。

## 10. 典型增长实验复盘
- 实验 A：首页去噪并直出输入框，首屏发起生成率提升 24.6%。
- 实验 B：免费提供 Word/PDF 本地解析，次日回访率提升 19.2%。
- 实验 C：推出推荐好友双方获赠额度，自然裂变占比升至 22%。

## 11. 2026 H2 预算重分配与行动项
- 缩减低效信息流投放预算 30%，增量预算转向自然搜索与社群口碑。
- 上线高校答辩季专题页与模板预览分享卡片，提升自然传播效率。
- 围绕导出后零二次排版目标，持续打磨三线表、甘特与路径图细节。`,
  },
  {
    id: "tech_architecture",
    panelLetter: "c",
    pageCount: 11,
    title: "技术方案评审",
    category: "general",
    categoryLabel: "通用汇报",
    subtitle: "无框架构流水线 · 压测基准 · 灰度回滚",
    deckTitle: "高并发文档解析与渲染引擎架构评审",
    author: "基础架构组",
    affiliation: "核心平台工程部",
    dateStr: "2026.12",
    scenario: "midterm",
    discipline: "cs_engineering",
    paradigm: "cs_eng",
    templatePackId: "sidebar_arch_curve",
    coverTemplate: "chevron_v_cut_banner",
    designStyle: "zero_fill_frameless",
    paletteId: "custom_1E293B_4DBBD5",
    primaryColor: "#1E293B",
    secondaryColor: "#4DBBD5",
    sourceMarkdown: `# 高并发文档解析与渲染引擎架构评审

## 1. 评审背景与性能瓶颈
- 现有同步渲染链路在 20 页全图导出场景下 P99 耗时达 18.4s，高峰期偶发超时。
- Matplotlib 全局状态锁竞争导致多核 CPU 利用率长期停留在 32% 以下。
- 模板缓存缺乏版本隔离，升级版式后易出现旧图残留。

## 2. 架构设计目标与约束
- 核心 SLA：单页预览 P95 < 450ms，15 页完整 PPTX 编译 P95 < 4.5s。
- 隐私红线：用户上传校徽与私有文档零落盘，单次请求内存流式处理并即刻释放。
- 兼容性：100% 兼容现有 DeckSpec JSON 协议与 PowerPoint / WPS 原生编辑。

## 3. 总体处理流水线架构
- 入口层：FastAPI 异步网关负责校验、限流、内存流解析与任务分发。
- 解析层：确定性 python-docx / PDF / Markdown 解析器提取标题树、段落与表格。
- 渲染层：图表子进程池 + Pillow 1080p 矢量合成 + python-pptx XML 原生编译。

## 4. 并发隔离与缓存键策略
- 模板预览缓存引入构建版本号前缀（如 v660_），升级即自动失效无脏读。
- 图表渲染按内容哈希（类型 + 表头 + 数值 + 色板）做 LRU 内存复用。
- 单请求隔离临时工作目录，导出完成后 finally 块强制清理。

## 5. 压测基准与方案对比（定量图表）
| 架构方案 | 单页 P95 | 15页编译 P95 | 峰值 QPS | 内存峰值 |
| --- | --- | --- | --- | --- |
| 旧版单进程 | 1,420ms | 18.4s | 6.2 | 1.8GB |
| 线程池 + 锁 | 890ms | 11.2s | 11.5 | 1.6GB |
| 哈希缓存版 | 510ms | 6.4s | 21.0 | 1.4GB |
| 进程池流水线 | 310ms | 3.8s | 38.4 | 1.3GB |

## 6. 存储安全与隐私合规设计
- 校徽 PNG 仅存用户浏览器 IndexedDB，编译时经 Base64 随内存传入并立即释放。
- 导出接口返回 BytesIO 流式响应，服务端磁盘不留存任何用户上传原图。
- 异常日志自动脱敏 API Key、兑换码与正文段落，仅保留耗时与状态码。

## 7. 灰度发布与故障回滚预案
- 灰度节奏：5% 内部流量 → 20% 非高峰流量 → 100% 全量切换，观察 24 小时。
- 熔断策略：子进程渲染错误率 > 1% 或 P99 > 8s 时自动降级回主进程队列。
- 一键回滚：保留上一镜像标签与独立配置开关，故障 60 秒内完成切回。

## 8. 排期分工与遗留确认项
- W1–W2：完成缓存版本隔离、上下标 XML 规范化与无锁图表渲染改造。
- W3：执行 50 并发持续 2 小时压测，验证内存无泄漏与零僵尸进程。
- 待确认项：确认容器内存上限配置与 CDN 静态资源缓存策略。`,
  },
  {
    id: "lab_meeting",
    panelLetter: "d",
    pageCount: 10,
    title: "组会进展汇报",
    category: "academic",
    categoryLabel: "学术答辩",
    subtitle: "误差棒柱图 · 显著性标注 · 下周实验计划",
    deckTitle: "电催化 CO2 还原双位点催化剂阶段进展",
    author: "课题组汇报人",
    affiliation: "应用化学实验室",
    dateStr: "2026.12",
    scenario: "group_meeting",
    discipline: "chem_pharma",
    paradigm: "chem_mat",
    templatePackId: "journal_2026_tabs",
    coverTemplate: "left_aligned_rounded_panel",
    designStyle: "zero_fill_frameless",
    paletteId: "custom_00A087_3C5488",
    primaryColor: "#00A087",
    secondaryColor: "#3C5488",
    sourceMarkdown: `# 电催化 CO2 还原双位点催化剂阶段进展

## 1. 上周遗留问题与本周目标
- 上周单金属 Ni-NC 在高电位下析氢（H2）副反应加剧，CO 选择性跌至 78%。
- 本周围绕 Fe 次级位点引入比例优化（Ni:Fe = 4:1、2:1、1:1）开展对照实验。
- 同步完成 120 h 恒电位稳定性测试与电解后形貌复查。

## 2. 催化剂合成与配比设计
- 采用限域热解策略制备氮掺杂多孔碳负载 Ni-Fe 双原子催化剂。
- 控制焙烧温度 850 °C（Ar 气氛 2 h），避免金属颗粒团聚。
- ICP-OES 实测金属总负载量稳定在 1.82 ± 0.08 wt%。

## 3. 电化学活性与选择性对比（定量图表）
| 样品编号 | CO 选择性 | 电流密度 | 过电位 | 稳定时长 |
| --- | --- | --- | --- | --- |
| 空白 NC | 34.2% | 8.4 | 0.96V | 12h |
| Ni-NC | 78.6% | 26.5 | 0.74V | 48h |
| Ni4Fe1-NC | 88.4% | 37.8 | 0.67V | 84h |
| Ni2Fe1-NC | 94.6% | 46.2 | 0.61V | 120h |

## 4. 重复性与误差统计分析
- 每组样品完成 3 次独立批次制备与 5 次平行极化测试。
- Ni2Fe1-NC 在 -0.8 V 条件下 CO 法拉第效率均值 94.6% ± 1.4%，显著高于 Ni-NC（p < 0.001）。
- 批次间电流密度相对标准偏差控制在 2.8% 以内。

## 5. 原位光谱与机理线索
- 原位 ATR-SEIRAS 在 1915 cm⁻¹ 处观测到桥式吸附 CO* 特征峰增强。
- Fe 位点调控邻近 Ni 中心电子云密度，降低 *COOH 形成能垒并抑制 *H 吸附。
- 结合 DFT 自由能台阶图，决速步能垒由 0.89 eV 降至 0.54 eV。

## 6. 长周期稳定性与异常排查
- 120 h 连续电解后电流保持率 96.8%，CO 选择性维持在 92.4% 以上。
- 第 72 h 出现一次微小波动，排查为气相色谱进样阀密封圈老化，已更换复测。

## 7. 下周实验安排与资源需求
- 周一至周三：补充流动池 200 mA 大电流工况测试与碳纸疏水层对比。
- 周四：预约球差电镜（AC-STEM）复测反应后双位点分散度。
- 周五：汇总原位红外谱图与统计三线表，更新论文初稿 Figure 3。`,
  },
  {
    id: "thesis_defense",
    panelLetter: "e",
    pageCount: 18,
    title: "毕业与开题答辩",
    category: "academic",
    categoryLabel: "学术答辩",
    subtitle: "纯白极简封面 · 完整四章脉络 · 研究路线与三线表",
    deckTitle: "面向复杂工况的多模态时序预测方法研究",
    author: "示例研究生",
    affiliation: "示例大学 · 信息工程学院",
    advisor: "示例导师 教授",
    dateStr: "2026 年 12 月",
    scenario: "defense",
    discipline: "cs_engineering",
    paradigm: "cs_eng",
    templatePackId: "editorial_precision",
    coverTemplate: "hero_band_bottom_bar",
    designStyle: "defense_modular",
    paletteId: "custom_3C5488_E64B35",
    primaryColor: "#3C5488",
    secondaryColor: "#E64B35",
    sourceMarkdown: `# 面向复杂工况的多模态时序预测方法研究

## 1. 研究背景与实际需求
- 工业监测、能源调度与临床监护产生大量异步多模态高频时序数据。
- 传感器偶发缺失、采样率异构与非平稳漂移导致传统预测模型精度骤降。
- 亟需在可控算力下构建兼具长程依赖建模与抗噪稳健性的预测框架。

## 2. 国内外研究现状梳理
- 统计模型（ARIMA/VAR）解释性强，但难以刻画高维非线性跨变量耦合。
- 循环与卷积网络在短窗口有效，长序列下梯度衰减与感受野受限明显。
- Transformer 架构擅长全局建模，但二次复杂度限制了边缘端部署。

## 3. 现有方法三大核心瓶颈
- 瓶颈一：多源异构采样直接插值会引入伪影，掩盖突发异常拐点。
- 瓶颈二：全连接注意力对周期噪声敏感，小样本迁移场景易过拟合。
- 瓶颈三：缺少不确定性区间输出，难以直接支撑高风险工程决策。

## 4. 论文研究目标与科学问题
- 问题一：如何在不丢失原始时间戳信息前提下统一对齐异构模态？
- 问题二：如何在降低计算复杂度的同时保持跨变量长程关联精度？
- 问题三：如何构建校准良好的置信区间以量化分布外风险？

## 5. 总体技术路线与章节安排
- 第二章：异步时间戳连续编码与稀疏缺失掩码预处理方法。
- 第三章：分层稀疏交叉注意力与频域趋势解耦主干网络。
- 第四章：基于共形预测的分布外不确定性校准模块与基准评测。

## 6. 核心方法一：异构模态对齐
- 引入连续时间傅里叶位置编码，直接对不规则采样点建模。
- 构造可学习缺失门控，区分「正常低频未采」与「传感器掉线故障」。
- 跨模态投影后将特征维度统一至 256，推理阶段无需离线重采样。

## 7. 核心方法二：趋势与周期解耦
- 利用轻量移动平均核将原始信号拆分为慢变趋势项与高频周期项。
- 频域门控模块筛选前 k 个主频分量，抑制随机白噪声干扰。
- 双分支残差融合输出，显著提升多步长预测曲线平滑度。

## 8. 核心方法三：分层稀疏注意力
- 将全序列注意力替换为「局部滑窗 + 周期跨步 + 全局锚点」三路稀疏连接。
- 理论计算复杂度由 O(L²) 降至 O(L log L)，显存占用减少 58%。
- 支持最长 4,096 步上下文窗口单卡实时推理。

## 9. 核心方法四：不确定性校准
- 引入分位数回归头联合输出点预测与 90% 预测区间上下界。
- 利用验证集非一致性得分执行自适应共形校准，覆盖率误差 < 1.2%。
- 当工况发生突变时区间自动展宽，为运维人员提供预警缓冲。

## 10. 实验数据集与评测基准
- 覆盖电力负荷（ETT）、交通流量（PeMS）、气象观测与设备振动 4 类公开基准。
- 严格按时间顺序划分训练/验证/测试集（70% / 15% / 15%），杜绝未来信息泄漏。
- 统一报告 MSE、MAE、单步推理延迟与显存峰值四项指标。

## 11. 主实验基准性能对比（定量图表）
| 对比模型 | MSE | MAE | 推理延迟 | 显存占用 |
| --- | --- | --- | --- | --- |
| DLinear | 0.342 | 0.378 | 14ms | 1.1GB |
| Informer | 0.318 | 0.362 | 48ms | 3.4GB |
| PatchTST | 0.276 | 0.329 | 31ms | 2.6GB |
| 本文方法 | 0.231 | 0.294 | 19ms | 1.4GB |

## 12. 模块消融实验分析（定量图表）
| 模型变体 | MSE | MAE | 相对误差变化 | 延迟 |
| --- | --- | --- | --- | --- |
| 完整模型 | 0.231 | 0.294 | 基准 | 19ms |
| 去除缺失门控 | 0.258 | 0.315 | +11.7% | 17ms |
| 去除频域解耦 | 0.264 | 0.319 | +14.3% | 18ms |
| 替换全注意力 | 0.236 | 0.298 | +2.2% | 44ms |

## 13. 鲁棒性与缺失率压力测试
- 在 10%、30%、50% 随机通道缺失设定下，本文方法 MSE 增幅均低于基线 40%。
- 面对突发阶跃漂移，共形校准模块在 12 个采样步内恢复 89.4% 区间覆盖率。
- 跨季节零样本迁移测试 MAE 较次优模型降低 9.8%。

## 14. 论文主要创新点总结
- 提出无插值连续时间缺失门控机制，减少异构采样伪影误差。
- 设计频域解耦 + 分层稀疏注意力架构，实现精度与效率协同提升。
- 结合自适应共形校准输出可靠预测区间，增强工程可用性。

## 15. 工作进度与预期成果
- 已完成 4 组公开数据集全量实验与代码整理，形成开源复现仓库。
- 已投稿核心期刊论文 2 篇（1 篇在审、1 篇修回），申请发明专利 1 项。
- 后续计划在真实微电网试点平台开展 30 天在线验证并完成学位论文定稿。`,
  },
  {
    id: "literature_reading",
    panelLetter: "f",
    pageCount: 10,
    title: "文献精读与拆图",
    category: "academic",
    categoryLabel: "学术答辩",
    subtitle: "多面板拆图解读 · 实验对照表 · 课题启发",
    deckTitle: "文献精读：肿瘤微环境代谢重编程协同免疫治疗",
    author: "生医文献组",
    affiliation: "转化医学研究中心",
    dateStr: "2026.12",
    scenario: "literature_review",
    discipline: "bio_life",
    paradigm: "life_med",
    templatePackId: "modular_defense",
    coverTemplate: "floating_rounded_hero_card",
    designStyle: "zero_fill_frameless",
    paletteId: "custom_00A087_E64B35",
    primaryColor: "#00A087",
    secondaryColor: "#E64B35",
    sourceMarkdown: `# 文献精读：肿瘤微环境代谢重编程协同免疫治疗

## 1. 文献基本信息与核心问题
- 研究聚焦实体瘤免疫检查点阻断（ICB）响应率不足 25% 的临床难题。
- 提出乳酸堆积与精氨酸耗竭是诱导 CD8+ T 细胞耗竭的关键代谢障碍。
- 验证靶向代谢抑制剂联合抗 PD-1 抗体在多模型中的协同增效机制。

## 2. 实验设计与样本队列概览
- 体外体系：构建高乳酸低糖共培养模型，评估效应 T 细胞增殖与杀伤活性。
- 动物模型：覆盖 B16F10 黑色素瘤与 MC38 结肠癌双模型（每组 n = 12）。
- 临床队列：回顾分析 2 组公开单细胞 RNA 测序队列（共 118 例患者）。

## 3. Fig. 1a-b 拆图解读：免疫浸润重编程
- 联合给药组肿瘤内 CD8+ T 细胞浸润密度较对照组提升 128%（p < 0.001）。
- 效应因子 GZMB 与 IFN-γ 阳性比例同步上调，耗竭标志物 TIM-3 显著下降。
- 单药组仅出现轻度浸润改善，提示代谢干预与解除抑制存在协同放大。

## 4. Fig. 1c-d 拆图解读：生存获益与标志物
- B16F10 模型联合组中位生存期达 78 天，对照组 28 天，单药 PD-1 组 41 天。
- 单细胞聚类锁定 CXCL9+ 巨噬细胞亚群为关键应答预测特征。
- 该特征在外部独立队列中预测 AUC 达 0.86，具备跨瘤种复现性。

## 5. 各实验组核心指标汇总（定量图表）
| 实验分组 | 样本量 | 抑瘤率 | CD8+ 增幅 | 中位生存期 |
| --- | --- | --- | --- | --- |
| 溶媒对照 | 12 | 0% | 基准 | 28天 |
| 代谢单药 | 12 | 41% | +36% | 39天 |
| 抗 PD-1 单药 | 12 | 48% | +44% | 41天 |
| 联合治疗组 | 12 | 84% | +128% | 78天 |

## 6. 论文方法亮点与局限评估
- 亮点：将原位代谢成像与单细胞转录组空间映射结合，因果链条完整。
- 局限：动物给药窗口集中在成瘤早期，晚期大体积实体瘤渗透性未充分验证。
- 安全性：联合组轻度体重波动在第 14 天恢复，长期肝肾毒性仍需随访。

## 7. 对本课题的借鉴与复现思路
- 可直接复用其高乳酸共培养表型筛选流程，评估本组候选小分子活性。
- 在拆图工具中导出 (a)–(d) 单面板高清图后，统一替换中文坐标标注用于组会讨论。
- 建议补充代谢流同位素示踪实验以排除脱靶效应。`,
  },
];

export type TemplateThumbVariant =
  | "classic_editorial"
  | "classic_modular"
  | "classic_executive"
  | "classic_journal_2026"
  | "classic_sidebar_arch"
  | "glassmorphism_lumen"
  | "morandi_atelier"
  | "bento_grid_pro"
  | "journal_spine_editorial"
  | "consulting_mental_models"
  | "tech_paper"
  | "three_line_focus";

export interface NatureTemplateItem {
  id: string;
  code: string;
  name: string;
  shortTag: string;
  category: Exclude<GalleryCategory, "all">;
  categoryLabel: string;
  pageCount: number;
  isClassicPack: boolean;
  isSyntheticDemo?: boolean;
  desc: string;
  backendPackId: TemplatePackId;
  /** Non-empty for incremental templates 09–10 so backend loads their own blueprint */
  templateVariant?: string;
  coverTemplate: CoverTemplateId;
  designStyle: DesignStyle;
  paletteId: string;
  primary: string;
  secondary: string;
  tertiary: string;
  thumbVariant: TemplateThumbVariant;
}

/**
 * 10 Complete Templates:
 * - 01–05: 5 classic 20-page academic templates paired 1:1 with dedicated synthetic demo docs.
 * - 06–08: Batch 1 bespoke 20-page visual styles (Glassmorphism, Morandi, Bento) paired 1:1 with original demos.
 * - 09–10: Frameless technical/table templates (scheduled for Batch 2 upgrade).
 */
export const NATURE_TEMPLATES_10: NatureTemplateItem[] = [
  // ---- 01–05: Original 5 Complete 20-Page Classic Packs (Restored Intact) ----
  {
    id: "classic_editorial",
    code: "01",
    name: "典藏蓝",
    shortTag: "原版 20 页",
    category: "academic",
    categoryLabel: "学术答辩",
    pageCount: 20,
    isClassicPack: true,
    isSyntheticDemo: true,
    desc: "雾岚深蓝 · 边缘端多模态推理框架答辩 · 顶部 4 章标尺导航",
    backendPackId: "editorial_precision",
    coverTemplate: "hero_band_bottom_bar",
    designStyle: "defense_modular",
    paletteId: "custom_2E475D_7D96A8",
    primary: "#2E475D",
    secondary: "#7D96A8",
    tertiary: "#B5C5D1",
    thumbVariant: "classic_editorial",
  },
  {
    id: "classic_modular",
    code: "02",
    name: "菱徽极简白",
    shortTag: "原版 20 页",
    category: "academic",
    categoryLabel: "学术答辩",
    pageCount: 20,
    isClassicPack: true,
    isSyntheticDemo: true,
    desc: "暮紫灰岚 · 小分子抑制剂构效关系开题 · 节点导轨顶栏",
    backendPackId: "modular_defense",
    coverTemplate: "floating_rounded_hero_card",
    designStyle: "defense_modular",
    paletteId: "custom_5B4E6E_9E93B0",
    primary: "#5B4E6E",
    secondary: "#9E93B0",
    tertiary: "#CBC5D6",
    thumbVariant: "classic_modular",
  },
  {
    id: "classic_executive",
    code: "03",
    name: "倒梯形顶栏",
    shortTag: "原版 20 页",
    category: "academic",
    categoryLabel: "学术答辩",
    pageCount: 20,
    isClassicPack: true,
    isSyntheticDemo: true,
    desc: "檀棕绛灰 · 单原子催化剂合成与表征进展 · 斜切徽章顶栏",
    backendPackId: "executive_minimal",
    coverTemplate: "top_bottom_bands_framed",
    designStyle: "consulting_editorial",
    paletteId: "custom_7A4A48_B08A7E",
    primary: "#7A4A48",
    secondary: "#B08A7E",
    tertiary: "#D6BEB6",
    thumbVariant: "classic_executive",
  },
  {
    id: "classic_journal_2026",
    code: "04",
    name: "胶囊页签",
    shortTag: "原版 20 页",
    category: "academic",
    categoryLabel: "学术答辩",
    pageCount: 20,
    isClassicPack: true,
    isSyntheticDemo: true,
    desc: "苍松雾绿 · 区域中小微企业全要素生产率实证 · 胶囊页签",
    backendPackId: "journal_2026_tabs",
    coverTemplate: "left_aligned_rounded_panel",
    designStyle: "defense_modular",
    paletteId: "custom_3A5B56_7E9E97",
    primary: "#3A5B56",
    secondary: "#7E9E97",
    tertiary: "#B8CCC7",
    thumbVariant: "classic_journal_2026",
  },
  {
    id: "classic_sidebar_arch",
    code: "05",
    name: "拱顶侧栏",
    shortTag: "原版 20 页",
    category: "academic",
    categoryLabel: "学术答辩",
    pageCount: 20,
    isClassicPack: true,
    isSyntheticDemo: true,
    desc: "暖岩砂金 · 固态储能热失控预警系统结题 · 左侧全高导航",
    backendPackId: "sidebar_arch_curve",
    coverTemplate: "chevron_v_cut_banner",
    designStyle: "defense_modular",
    paletteId: "custom_6E5B43_B49D7E",
    primary: "#6E5B43",
    secondary: "#B49D7E",
    tertiary: "#D4C6B2",
    thumbVariant: "classic_sidebar_arch",
  },

  // ---- 06–08: Batch 1 High-Craft 20-Page Bespoke Suites + 09–10 Technical/Table Variants ----
  {
    id: "glassmorphism_lumen",
    code: "06",
    name: "冰瓷磨砂玻璃 · 极光发布风",
    shortTag: "高定 · 20 页",
    category: "general",
    categoryLabel: "科技发布",
    pageCount: 20,
    isClassicPack: true,
    isSyntheticDemo: true,
    desc: "浅色冰瓷基底 · 3D 磨砂水晶雕塑 · 84% 磨砂透叠卡片 · 冰川钴蓝定色",
    backendPackId: "glassmorphism_lumen",
    coverTemplate: "cover_glass_aurora",
    designStyle: "defense_modular",
    paletteId: "custom_2B518F_7E9AC2",
    primary: "#2B518F",
    secondary: "#7E9AC2",
    tertiary: "#E7EFF9",
    thumbVariant: "glassmorphism_lumen",
  },
  {
    id: "morandi_atelier",
    code: "07",
    name: "顶刊论文精读 · 脊柱导览风",
    shortTag: "高定 · 20 页",
    category: "academic",
    categoryLabel: "文献精读",
    pageCount: 20,
    isClassicPack: true,
    isSyntheticDemo: true,
    desc: "深海藏青竖排脊柱 · 水彩脑环路与细胞图谱 · 陶土珊瑚焦点 · 极细三线表",
    backendPackId: "morandi_atelier",
    coverTemplate: "cover_morandi_editorial",
    designStyle: "consulting_editorial",
    paletteId: "custom_132C4E_C86D51",
    primary: "#132C4E",
    secondary: "#C86D51",
    tertiary: "#7E9AC2",
    thumbVariant: "morandi_atelier",
  },
  {
    id: "bento_grid_pro",
    code: "08",
    name: "森系油画画册 · 博物杂志风",
    shortTag: "高定 · 20 页",
    category: "general",
    categoryLabel: "画册品牌",
    pageCount: 20,
    isClassicPack: true,
    isSyntheticDemo: true,
    desc: "暖羊皮纸画布 · 哑光松绿×烤赭色 · 原创植物油画长卷 · 博物色卡丝带",
    backendPackId: "bento_grid_pro",
    coverTemplate: "cover_bento_mosaic",
    designStyle: "defense_modular",
    paletteId: "custom_43785B_8C5620",
    primary: "#43785B",
    secondary: "#8C5620",
    tertiary: "#F5F1E8",
    thumbVariant: "bento_grid_pro",
  },
  {
    id: "journal_spine_editorial",
    code: "09",
    name: "硕士开题答辩 · 蓝白学术风",
    shortTag: "高定 · 20 页",
    category: "academic",
    categoryLabel: "开题答辩",
    pageCount: 20,
    isClassicPack: true,
    isSyntheticDemo: true,
    desc: "深蓝学术导航顶栏 · 渐进六阶段泳道 · ChemDraw + 3D PBR + OriginPro 实景图谱",
    backendPackId: "journal_spine_editorial",
    coverTemplate: "cover_journal_spine",
    designStyle: "defense_modular",
    paletteId: "custom_173459_5B7FAE",
    primary: "#173459",
    secondary: "#5B7FAE",
    tertiary: "#D5E2F1",
    thumbVariant: "journal_spine_editorial",
  },
  {
    id: "consulting_mental_models",
    code: "10",
    name: "清新插画手账 · 纪实笔记风",
    shortTag: "高定 · 20 页",
    category: "general",
    categoryLabel: "手账纪实",
    pageCount: 20,
    isClassicPack: true,
    isSyntheticDemo: true,
    desc: "暖奶油活页打孔纸 · 晴空天蓝×黄油便签 · 透叠和纸胶带 · 海岸手绘水彩",
    backendPackId: "consulting_mental_models",
    coverTemplate: "cover_consulting_model",
    designStyle: "consulting_editorial",
    paletteId: "custom_1E7CB8_D8A84E",
    primary: "#1E7CB8",
    secondary: "#D8A84E",
    tertiary: "#FCF9F2",
    thumbVariant: "consulting_mental_models",
  },
];
