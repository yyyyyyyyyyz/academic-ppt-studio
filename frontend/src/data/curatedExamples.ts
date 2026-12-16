import type { CoverTemplateId, DesignStyle, TemplatePackId } from "../types/deckSpec";

export type GalleryCategory = "all" | "general" | "analytics" | "academic";

export const GALLERY_CATEGORY_TABS: Array<{ id: GalleryCategory; label: string }> = [
  { id: "all", label: "全部" },
  { id: "general", label: "通用汇报" },
  { id: "analytics", label: "数据分析" },
  { id: "academic", label: "学术答辩" },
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
    desc: "暖羊皮纸画布 · 植物三联画卷、香氛金字塔与四季博物画册",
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
    desc: "暖奶油活页打孔纸 · 海岸手绘水彩、胶带便签与慢游手账",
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
