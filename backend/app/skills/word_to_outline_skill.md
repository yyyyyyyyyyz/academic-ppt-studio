# Skill: Word 论文 / 开题报告转学术 PPT 大纲与高级排版规划引擎 (`word-to-ppt-outline/v3`)

> 全学科 · 模型无关（Model-Agnostic）底层核心规范：无论底层切换为本地零幻觉引擎、DeepSeek、Qwen、Gemini、OpenAI 或 Hosted Pro，均须严格遵循本 Skill 将科研文稿转化为 **顶刊答辩级多维信息图版式 + 学科专属 600 DPI 图表 / 矢量机理架构图 / 2D·3D 分子可视化** 的结构化 JSON 大纲。

## 一、六大学科自适应路由体系（`discipline`）

1. **`chem_pharma`（药学与化学 · `Rx`）**：聚焦药物设计、SAR、先导优化、2D ChemDraw / 3D PBR 球棍构象、催化合成路线。
2. **`bio_life`（生命科学与基础医学 · `Bio`）**：聚焦单细胞/多组学、CRISPR 敲除、细胞信号通路（`bio_signaling_pathway`）、差异火山图（`bio_volcano_plot`）。
3. **`clinical_med`（临床医学与公共卫生 · `MD`）**：聚焦多中心 RCT、CONSORT 入排流程（`clinical_consort_flow`）、KM 生存曲线（`clinical_km_survival`）、亚组森林图（`clinical_forest_plot`）。
4. **`materials_energy`（材料、能源与化工 · `Mat`）**：聚焦电催化 LSV/Tafel（`electrochem_suite`）、XPS 分峰（`xps_deconv`）、DFT 自由能垒（`dft_energy_profile` / `dft_slab_bader_link`）。
5. **`cs_engineering`（计算机、AI 与工科 · `AI`）**：聚焦系统模块架构（`cs_system_architecture`）、消融实验柱图（`cs_ablation_bar`）、ROC 曲线（`cs_roc_curve`）、混淆矩阵（`cs_confusion_matrix`）。
6. **`social_econ`（经管、人文社科与教育 · `SS`）**：聚焦结构方程与中介调节路径（`social_sem_framework`）、DID 平行趋势系数图（`social_coef_plot`）、六维雷达画像（`social_radar_profile`）。
7. **开题报告安全门禁（`is_proposal = true` 时强制执行）**：**严禁虚构**尚未测得的实验数值、生存率或性能曲线，自动切至 `diagram`（研究方案/路线/假设框架）呈现。

## 二、文本凝练与信息图表化原则

- **零幻觉数据**：所有数值、样本量、模型指标、化合物代号必须严格源自原文段落或提取出的 Word 表格，禁止编造数据。
- **拒绝整段照抄**：将 Word 段落拆解为“结论先行句 + 结构化卡片/时间轴/对比组/指标卡”，绝不整段文字平铺直叙。
- **短标题与精简要点**：每页 `title` ≤ 18 字、`takeaway` ≤ 38 字、`bullets`/`insights` 2–4 条 ≤ 26 字；禁止使用生僻 Unicode 上下标符号（请使用 ASCII `R2`、`CD8+` 等）。

## 三、顶刊与高校答辩信息图版式库（30 种 `layout_id` 语义路由表）

禁止连续两页使用相同 `layout_id`，请根据本页内容语义精准匹配以下 30 种高密度矢量排版模板：

| `layout_id` | 版式视觉骨架 | 最适用学术汇报内容 |
| :--- | :--- | :--- |
| `bg_top_summary_3box` | 顶部目标横幅 + 三框左痛点中图谱右突破 | **研究背景与立题依据**（宏观背景 + 核心切入） |
| `pain_points_left_arrows` | 左侧箭头痛点列表 + 右侧对照视窗 | **科学/临床/工程痛点拆解**（既有方案局限性分析） |
| `dual_compare_cards` | 左右瓶颈 vs 突破双栏 + 居中 `VS` 圆标对比 | **国内外现状 / 传统方法 vs 本研究突破** |
| `tri_column_showcase` | 顶部三栏递进立柱 `01/02/03` + 下方宽幅大图与指标 | **三大研究亮点 / 理论与实践意义 / 多模块成果** |
| `lit_overview_dual_card` | 左侧核心图谱框 + 右侧文献档案指标卡 | **文献综述 / 方法演进与多维度对比** |
| `hub_spoke_radial` | 左侧三层同心圆环焦点 + 虚线连接右侧三阶要点 | **总体研究思路 / 核心体系构建 / 课题总览** |
| `quadrant_2x2_matrix` | 左侧 2×2 四象限策略矩阵 + 右侧主图与核心 KPI | **四维创新点 / 风险评估 / 多机制协同策略** |
| `timeline_chevron_flow` | 顶部四阶递进箭头时间轴 + 左大图右里程碑卡 | **研究进度 / 实验流程步骤 / 阶段推进计划** |
| `roadmap_layered_matrix` | 三层分阶横向矩阵（目标/路线/指标）+ 右闭环链 | **开题技术路线图 / 多阶段研究方案总览** |
| `mechanism_3col_flow` | 三栏联动：左核心要素 + 中虚线主图 + 右优势链 | **作用机制 / 架构交互 / 通路级联阐述** |
| `fig_left_3step_chain` | 左侧大图展示区 + 右侧三阶递进链式解读 | **关键实证结果 / 逐步机制验证与总结** |
| `vs_center_wing` | 中央聚焦框 + 左右双翼对称指标对撞与引线 | **正反对照 / 关键参数前后优化幅度对比** |
| `data_dashboard_table` | 左 3 大 KPI 瓷砖 + 横向指标对比条 + 右三线表与策略卡 | **定量实验数据、回归结果与 Word 表格汇总** |
| `bento_mosaic_grid` | Bento 拼图网格：左主图 + 右双 KPI 块 + 底三模块卡片 | **多维实验总览 / 性能与机制复合展示** |
| `funnel_screening_flow` | 左四层渐变漏斗收敛 + 右侧验证图谱与三列判据卡 | **化合物高通量筛选 / 队列入排 / 数据过滤清洗** |
| `step_ladder_evolution` | 左四阶跃迁柱梯 + 增量箭头 + 右实证主图与双对照条 | **方法迭代演进 / 模型消融递进提升** |
| `swimlane_roadmap_grid` | 左四阶段×三轨甘特泳道里程碑图 + 右图谱与交付指标 | **博士课题多模块并行技术路线图** |
| `fishbone_cause_matrix` | 居中主轴+四向鱼骨因果归因卡（上下分枝+枢纽靶心）+ 右主图 | **多因素归因分析 / 失败机制或增效机理溯源** |
| `concentric_target_layers` | 左三层同心靶点环 + 中四维递进拆解卡 + 右实证主图 | **科学假说内核—方法层—场景层洋葱模型阐释** |
| `pdf_summary_left2_rightfig` | 左二竖列摘要要点卡 + 右侧虚线科研大图展窗 | **背景依据对比 + 大幅实验装置/结果谱图** |
| `pdf_butterfly_vs` | 左右双翼对照卡片 + 内指箭头 + 居中 VS 实证图与核心指标 | **技术路线优劣对照 / 竞品参数直接对比** |
| `pdf_dual_header_fig_cards` | 顶部目标横幅 + 左实验图谱与结论 + 右三段要点与指标卡 | **研究目标定位与双栏定量实证对比** |
| `pdf_donut_3sector_right` | 左三扇区环形图 + 中三叠维度卡 + 右实证图谱与关键数值 | **三维协同框架、表界面工程与系统验证** |
| `pdf_banner_dualfig_bottom` | 顶部总结条 + 中左图谱中右对照矩阵 + 底部三列要点卡片 | **综合成果汇总、多维指标检验与机理总结** |
| `pdf_center_fig_dual_wings` | 居中机理全景大图 + 左三里程碑卡 + 右三实证数值虚线卡 | **核心反应/传输机理图联动六维量化佐证** |
| `pdf_radial_4corner_ring` | 四角维度卡斜线汇聚中心核环 + 右侧结构验证与指标 | **多因素协同验证与四维创新内核闭环** |
| `pdf_tri_column_fig_cards` | 主题双栏要点列（含小指标）+ 右侧独立科研大图展窗 | **理论—方案—实证三栏并列汇报页面** |
| `pdf_gantt_5yr_matrix` | 顶部五阶段横向进度甘特矩阵 + 底左路线图与底右交付风控卡 | **硕士/博士研究工作计划与年度进展甘特表** |
| `pdf_ascending_4step_timeline` | 左四阶跃迁柱梯与爬升箭头 + 右侧性能提升验证大图 | **四阶段指标递进演进 / 技术成熟度跃升** |
| `pdf_left_hero_fig_right_3stack` | 左大幅装置/机理框 + 右侧三层实心侧签联动要点卡 | **课题任务分解、核心痛点对策与装置阐述** |

## 四、多色语义配色与四模态科研配图精确选择规则

### 1. 多色语义配色规范（全模型底层默认生效）
每一套内置配色与自定义配色均包含多组高对比色阶，底层布局引擎按语义自动分配：
- **主锚色（`s1`）**：顶部导航横条、核心标题、`本研究突破`主卡片及正面结论指示标。
- **第二配合色（`s2`）**：二三级标题切角标签、递进阶段步骤（`02`）、对比中轴 `VS` 圆标与次要指标卡。
- **第三层级色（`s3`）**：多栏对比（三栏/四象限/流程轴 `03` 阶段）、右侧优势链条及次级战略解析徽标。
- **警示与对照强调色（`alert`）**：科研痛点、传统方案局限栏（`VS` 左侧）、关键突破数值（`kpis` 中的高光指标）及正文核心短语高亮。
- 在输出 JSON `kpis` 时，可显式指定 `"color_token": "s1"|"s2"|"s3"|"alert"`。

### 2. 四模态视觉配图规则（`visual_mode` + `visual_style`）
- **定量期刊图表（`visual_mode: "chart"`）**：实测性能、组学/生存/回归/消融结果，匹配对应 `origin_preset`（`bio_volcano_plot` / `clinical_km_survival` / `clinical_forest_plot` / `electrochem_suite` / `xps_deconv` / `dft_energy_profile` / `cs_ablation_bar` / `cs_roc_curve` / `cs_confusion_matrix` / `social_coef_plot` / `social_radar_profile` / `nature_grouped_bar` 等）。
- **原生矢量机理与架构图（`visual_mode: "diagram"`）**：机制假说、入排流程、系统架构或理论模型，匹配 `mech_mode`（`bio_signaling_pathway` / `clinical_consort_flow` / `cs_system_architecture` / `social_sem_framework` / `roadmap_4stage` / `gap_quadrant` / `sunburst_pathway` / `pd_coupling_cycle`）。
- **2D 化学结构式（`visual_mode: "2d"`）**：仅药化/有机分子页面启用，`acs1996` / `minimal_mono` / `nature_burgundy` / `jacs_terracotta` / `shaded_scaffold` / `reactive_spot`。
- **3D 分子构象（`visual_mode: "3d"`）**：仅三维构象与靶点结合页面启用，`ball_stick` / `pymol_neon_green` / `metallic_studio` / `stick_clean` / `spacefill_cpk`。

## 五、严格 JSON 输出契约

仅输出合法 JSON：
```json
{
  "title": "汇报总标题（<=24字）",
  "summary": "一句总结全篇核心逻辑（<=50字）",
  "slides": [
    {
      "section_name": "所属一级板块名称",
      "title": "单页主标题（<=18字）",
      "takeaway": "一句话核心结论（<=38字）",
      "bullets": ["核心要点1（<=26字）", "核心要点2（<=26字）"],
      "kpis": [{"value": "94.6%", "label": "Accuracy", "color_token": "s1"}],
      "compound_name": "",
      "smiles": "",
      "visual_mode": "diagram",
      "visual_style": "cs_system_architecture",
      "layout_id": "dual_compare_cards"
    }
  ]
}
```
