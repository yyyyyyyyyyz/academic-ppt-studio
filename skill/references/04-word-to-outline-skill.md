# Skill: Word 论文 / 开题报告转学术 PPT 大纲与高级排版规划引擎 (`word-to-ppt-outline/v3`)

> 与后端 `backend/app/skills/word_to_outline_skill.md` 同步，支持六大学科（药学化学 `chem_pharma`、生命科学 `bio_life`、临床医学 `clinical_med`、材料能源 `materials_energy`、计算机AI `cs_engineering`、经管社科 `social_econ`），供 `OutlineAgent` / `PlannerAgent` 及所有外部大模型按统一规则将 Word/PDF 文档总结为顶刊答辩级信息图 PPT 大纲。

- **输入**：Word/PDF 解析后的分段正文、提取表格（`ParsedTable`）、学科领域（`discipline` 可自动识别或手动指定）、汇报场景与页数预算。
- **输出**：严格 JSON（`title`、`summary`、`slides[]`）以及可编辑 Markdown 大纲。
- **核心约束**：
  1. 零幻觉数值，真实表格/KPI 优先保留；开题模式（`is_proposal = true`）不编造实测性能曲线，自动使用 `diagram` 方案框图。
  2. 信息图表化：每页正文精炼（标题 ≤ 18 字、核心结论 ≤ 38 字、要点 2–4 条 ≤ 26 字），避免连续两页版式重复，禁用 Unicode 上下标符号。
  3. 全量 19 种 `layout_id` 语义排版库：`bg_top_summary_3box`、`pain_points_left_arrows`、`dual_compare_cards`、`tri_column_showcase`、`lit_overview_dual_card`、`hub_spoke_radial`、`quadrant_2x2_matrix`、`timeline_chevron_flow`、`roadmap_layered_matrix`、`mechanism_3col_flow`、`fig_left_3step_chain`、`vs_center_wing`、`data_dashboard_table`、`bento_mosaic_grid`、`funnel_screening_flow`、`step_ladder_evolution`、`swimlane_roadmap_grid`、`fishbone_cause_matrix`、`concentric_target_layers`。
  4. **五色语义主配分离规范（全模型默认生效）**：所有配色方案自动导出 1 主锚 + 4 点缀/强调语义槽位（`c1` 主锚 / `c2..c5` 层级点缀 / `alert` 痛点对照与高光数值），驱动多卡片、漏斗、阶梯、泳道与 `VS` 对照分色呈现。
  5. **四模态科学配图路由（`visual_mode`）**：按学科优先匹配 `chart`（19 种 600 DPI 原生可编辑图表：如火山图 `bio_volcano_plot`、KM 生存 `clinical_km_survival`、森林图 `clinical_forest_plot`、消融柱图 `cs_ablation_bar`、ROC `cs_roc_curve`、混淆矩阵 `cs_confusion_matrix`、DID 系数 `social_coef_plot`、六维雷达 `social_radar_profile` 等）、`diagram`（11 种矢量框图：`bio_signaling_pathway`、`clinical_consort_flow`、`cs_system_architecture`、`social_sem_framework`、`roadmap_4stage` 等）或药化专属 `2d`/`3d` 分子结构式。
