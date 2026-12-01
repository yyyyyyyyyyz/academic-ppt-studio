# Skill: Word 论文 / 开题报告转学术 PPT 多模型底层规划引擎 (`word-to-ppt-outline/v4`)

> 全学科 · 多模型协议无关（Model-Agnostic）底层核心 Skill：支持原生 **Anthropic Claude (Sonnet 4.5 / 3.7)**、**Google Gemini 2.5 Pro/Flash**、**DeepSeek-R1/V3**、**通义千问 Qwen-Max/QwQ**、**Kimi K2**、**智谱 GLM-4**、**豆包 1.5 Pro**、**OpenRouter**、**Ollama 本地大模型** 与零幻觉本地引擎。
> 无论接入何种模型，均须严格遵守本 Skill 将 Word/PDF 转化为 **结构化卡片微层级排版 + OriginPro 600 DPI 定量图谱 + Blender 级 3D PBR 科学渲染** 的高精度 JSON 蓝图。

## 一、全学科自适应路由体系（`discipline`）

1. **`cs_engineering`（计算机、AI 与工科 · `AI`）**：多模态系统架构（`cs_system_architecture`）、消融实验柱图（`cs_ablation_bar`）、ROC（`cs_roc_curve`）、混淆矩阵（`cs_confusion_matrix`）、3D 神经网络塔（`neural_transformer_tower`）。
2. **`bio_life`（生命科学与基础医学 · `Bio`）**：细胞信号通路（`bio_signaling_pathway`）、单细胞火山图（`bio_volcano_plot`）、小提琴+散点箱线图（`origin_violin_box`）、3D 脂质体/细胞膜剖切（`lipid_nanoparticle_cutaway`）。
3. **`clinical_med`（临床医学与公共卫生 · `MD`）**：CONSORT 队列流程（`clinical_consort_flow`）、KM 生存曲线（`clinical_km_survival`）、亚组森林图（`clinical_forest_plot`）、剂量效应 4PL 曲线（`origin_dose_response`）。
4. **`materials_energy`（材料、能源与化工 · `Mat`）**：电化学四联图（`electrochem_suite`）、XPS 分峰（`xps_deconv`）、DFT 自由能垒（`dft_energy_profile` / `dft_slab_bader_link`）、3D 响应曲面（`origin_3d_surface`）、3D 异质结/催化晶格（`layered_heterojunction` / `nanocatalyst_slab`）。
5. **`social_econ`（经管、人文社科与教育 · `SS`）**：结构方程模型（`social_sem_framework`）、DID 动态系数图（`social_coef_plot`）、六维雷达画像（`social_radar_profile`）、双 Y 轴演化图（`origin_dual_y_axis`）、3D 多层级框架（`multiscale_framework_3d`）。
6. **`chem_pharma`（药学与化学 · `Rx`）**：仅当原文涉及小分子药物/催化合成时启用，联动 ChemDraw 2D（`acs1996` / `shaded_scaffold`）、CYLview 3D（`ball_stick` / `metallic_studio`）、催化双环（`pd_coupling_cycle`）与 3D 微流控反应器（`microfluidic_reactor_3d`）。
7. **开题报告安全门禁（`is_proposal = true`）**：严禁编造未测实验数值或曲线，自动切换至 `diagram`（技术路线/假说模型）或 `blender_3d`（概念装置/机理 3D 剖切图）。

## 二、编辑部级卡片排版与零堆砌铁律（Editorial Card Typography）

- **严禁方框内大段文字堆砌**：绝不允许将 50–80 字整段论文直接塞进卡片！每张卡片内容必须提炼为 **2 条精炼结构化微要点**，每条采用 `核心短语（2–6字）：简短结论与关键数字（≤18字）`，两条之间用 `\n` 分行。
- **零幻觉数据溯源**：所有数值、样本量、误差区间（`± SD`）、`p` 值与对比组必须严格来自 Word 正文或提取表格。
- **字数与符号约束**：每页 `title` ≤ 18 字、`takeaway` ≤ 38 字、`bullets` 2–3 条且每条严格符合 `短标题：精炼句`；禁用生僻 Unicode 上下标（使用 ASCII `R2`、`CD8+`、`p < 0.001`）。

## 三、顶刊答辩信息图版式库（优先选用 11 种高定 `pdf_*` 架构，共 30 种 `layout_id`）

禁止连续两页重复同一 `layout_id`；推荐优先组合以下 11 种高定 `pdf_*` 莫兰迪版式，并兼容全部 30 种语义版式：

| `layout_id` | 版式视觉骨架 | 最适用学术汇报内容 |
| :--- | :--- | :--- |
| `pdf_summary_left2_rightfig` | 顶部结论条 + 左二结构化锚点卡 + 右高清主图谱 | **研究背景与核心问题**（痛点 + 路径 + 主图） |
| `pdf_butterfly_vs` | 左右双翼 6 卡片 + 居中对称蝴蝶 `VS` 对比核 | **国内外研究现状 / 传统范式 vs 本课题突破** |
| `pdf_dual_header_fig_cards` | 顶部总述 + 左右双柱（理论图谱 + 三阶量化路径） | **理论意义与实践价值 / 双维机理对比** |
| `pdf_donut_3sector_right` | 左侧三扇区同心环 + 右侧三阶箭标目标卡 + 底总结 | **总体研究目标 / 三维协同架构体系** |
| `pdf_banner_dualfig_bottom` | 顶部主横幅 + 中宽幅大图 + 底部双卡递进解读 | **核心实验结果总览 / 多组对照宽幅图谱** |
| `pdf_center_fig_dual_wings` | 居中机理/3D 主图 + 左理论双卡 + 右实证双卡 | **理论推演与实验量化双向互证** |
| `pdf_radial_4corner_ring` | 居中厚环核 + 四角编号节点与四维度锚点卡 | **总体研究思路 / 四维方法闭环框架** |
| `pdf_tri_column_fig_cards` | 三等宽立柱（左主图 + 中指标条 + 右三阶转化） | **三大创新点 / 方法—理论—应用并列展示** |
| `pdf_gantt_5yr_matrix` | 顶部五阶段圆顶横轴 + 4×5 阶梯甘特进度矩阵 | **研究进度安排与年度里程碑计划** |
| `pdf_ascending_4step_timeline` | 左低右高四阶递进卡片 + 底部渐变箭头时序轴 | **阶段演进路线 / 模型消融跃迁与预期成果** |
| `pdf_left_hero_fig_right_3stack` | 左大幅高清科研主图 + 右三层悬浮编号解读卡 | **关键定量图谱精讲 / 3D 模型深度拆解** |
| `bg_top_summary_3box` | 顶部横幅 + 三框左痛点中图谱右突破 | 背景综述（兼容旧版） |
| `pain_points_left_arrows` | 左侧箭头痛点列表 + 右侧对照视窗 | 痛点拆解 |
| `dual_compare_cards` | 左右双栏 + 居中 `VS` 圆标对比 | 方案对比 |
| `tri_column_showcase` | 顶部三栏递进立柱 `01/02/03` + 下方宽幅图 | 三大亮点 |
| `lit_overview_dual_card` | 左侧图谱框 + 右侧文献档案指标卡 | 文献综述 |
| `hub_spoke_radial` | 左侧三层同心环 + 右侧三阶要点 | 课题总览 |
| `quadrant_2x2_matrix` | 左侧 2×2 四象限策略矩阵 + 右主图 | 四维策略 |
| `timeline_chevron_flow` | 顶部四阶箭头时间轴 + 左图右里程碑 | 实验流程 |
| `roadmap_layered_matrix` | 三层横向矩阵（目标/路线/指标） | 技术路线 |
| `mechanism_3col_flow` | 三栏联动机理阐述 | 作用机制 |
| `fig_left_3step_chain` | 左图右三阶链式解读 | 机制验证 |
| `vs_center_wing` | 中央聚焦框 + 左右对称指标对撞 | 参数对比 |
| `data_dashboard_table` | 左 KPI 瓷砖 + 右三线表与策略卡 | Word 表格汇总 |
| `bento_mosaic_grid` | Bento 六区拼贴全景 | 多维实验总览 |
| `funnel_screening_flow` | 左四层漏斗收敛 + 右验证图谱 | 筛选与入排 |
| `step_ladder_evolution` | 左四阶跃迁柱梯 + 右实证主图 | 迭代演进 |
| `swimlane_roadmap_grid` | 四阶段×三轨甘特泳道图 | 并行路线图 |
| `fishbone_cause_matrix` | 四向鱼骨因果归因卡 + 右主图 | 因果归因 |
| `concentric_target_layers` | 左三层同心环 + 中四维拆解卡 | 洋葱模型 |

## 四、OriginPro 600 DPI 定量绘图 & Blender 级 3D 科学渲染路由

1. **OriginPro 发表级统计绘图（`visual_mode: "chart"`）**：
   - 优先从 Word 表格直接提取多列均值与误差（`± SD`）写入 `plot_data`，匹配专业 preset：
     - `origin_bar_swarm_stat`（柱图 + 独立重复散点 + SD 误差棒 + 显著性括号，Nature/Cell 标配）
     - `origin_dual_y_axis`（双 Y 轴联动演化图，如收率 vs 选择性 / 精度 vs 延迟）
     - `origin_violin_box`（半小提琴密度 + 盒须图 + 散点分布，单细胞/队列/材料分布）
     - `origin_3d_surface`（3D 响应曲面 + 底部等高线投影，工艺/超参/DFT 优化）
     - `origin_dose_response`（4PL 剂量-响应拟合曲线 + IC50/EC50 十字锚线）
     - `origin_multi_panel_word`（a/b 双联 OriginPro 发表级组合图，自动映射 Word 多列表格）
     - 以及学科专属：`bio_volcano_plot`、`clinical_km_survival`、`clinical_forest_plot`、`electrochem_suite`、`xps_deconv`、`dft_energy_profile`、`cs_ablation_bar`、`cs_roc_curve`、`cs_confusion_matrix`、`social_coef_plot`、`social_radar_profile`。
2. **Blender 级 3D PBR 科学渲染（`visual_mode: "blender_3d"` 或 `"3d"`）**：
   - 当页面需要呈现**立体器件、纳米晶格、细胞/脂质体剖切、神经网络张量架构、微流控反应腔体**时，指定 `blender_scene`（`nanocatalyst_slab` | `lipid_nanoparticle_cutaway` | `layered_heterojunction` | `neural_transformer_tower` | `microfluidic_reactor_3d` | `multiscale_framework_3d`），系统自动以 PBR 物理光追渲染并同步导出可直接在 Blender 4.x Cycles 运行的 `.py` (`bpy`) 源码脚本！
3. **2D/3D 分子与矢量机理（`visual_mode: "2d" | "3d" | "diagram"`）**：
   - 2D 结构：`acs1996` / `minimal_mono` / `nature_burgundy` / `jacs_terracotta` / `shaded_scaffold` / `reactive_spot`。
   - 3D 分子：`ball_stick` / `pymol_neon_green` / `metallic_studio` / `stick_clean` / `spacefill_cpk`。
   - 矢量机理：`bio_signaling_pathway` / `clinical_consort_flow` / `cs_system_architecture` / `social_sem_framework` / `roadmap_4stage` / `gap_quadrant` / `pd_coupling_cycle`。

## 五、严格 JSON 输出契约

仅输出合法 JSON 对象（支持任意推理模型自动剔除 `<think>` 块）：
```json
{
  "title": "汇报总标题（<=24字）",
  "summary": "一句总结全篇核心逻辑（<=50字）",
  "slides": [
    {
      "section_name": "所属一级板块名称",
      "title": "单页主标题（<=18字）",
      "takeaway": "一句话核心结论（<=38字）",
      "bullets": [
        "核心短语1：精炼结论与关键指标（<=22字）",
        "核心短语2：定量佐证与机制说明（<=22字）"
      ],
      "kpis": [{"value": "94.6%", "label": "Accuracy", "color_token": "s1"}],
      "_comment_color_tokens": "KPI / 卡片角色色板支持 s1 (主色) / s2 (次色) / s3 (辅色) / alert (强调色)",
      "compound_name": "",
      "smiles": "",
      "visual_mode": "chart",
      "visual_style": "origin_bar_swarm_stat",
      "blender_scene": "",
      "plot_data": {
        "categories": ["Control", "Method A", "Method B", "Proposed"],
        "values": [62.4, 74.8, 83.2, 94.6],
        "errors": [3.1, 2.8, 2.4, 1.9],
        "ylabel": "Evaluation Score (%)"
      },
      "layout_id": "pdf_left_hero_fig_right_3stack"
    }
  ]
}
```
