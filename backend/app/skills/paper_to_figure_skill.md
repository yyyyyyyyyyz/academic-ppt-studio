---
name: paper-to-figure
description: Convert scientific Word/PDF papers into OriginPro 600 DPI publication charts (+ SVG/CSV) and Blender Cycles 3D PBR visuals (+ runnable bpy script) strictly harmonized to low-saturation & top-journal palettes.
---

# 发表级科研生图引擎规范 · Paper-to-Figure Skill (v2.0 — Blender 3D + OriginPro 600 DPI)

## 1. 目标定位（Blender Cycles 3D + OriginPro Publication Standard）
本 Skill 指导多模态大语言模型（Claude / Gemini / DeepSeek / Qwen / GPT）与生图引擎，将上传论文（`.docx` / `.pdf`）直接提炼为 **OriginPro 600 DPI 统计发表图** 与 **Blender 级 3D PBR 科学立体图**，同步输出 `.svg` 矢量、`.csv` 工程数据表与可直接导入 Blender 4.x Cycles 运行的 `.py` (`bpy`) 源码脚本。

## 2. 四大发表级铁律
1. **低饱和主题 / 顶刊配色严格锁定**：纯白 `#FFFFFF` 透底画布，零廉价阴影与脏灰底纹，精准同步 5 套低饱和灰调与 15 套顶刊配色。
2. **Word 多列表格零幻觉解析**：完整解析 Word 表格中的多列对比数据与 `均值 ± SD` 误差区间，驱动 OriginPro 600 DPI 散点柱图、a/b 双联组合图、双 Y 轴置信带、3D 响应曲面与 4PL 剂量拟合曲线。
3. **Blender 级 3D PBR 光追与 `bpy` 源码同步**：内置 Cook-Torrance 物理材质（金属纳米颗粒、磨砂玻璃剖切壳层、陶瓷微球、柔和地面接触影）及 6 大全学科 3D 场景，并附带完整可运行 Blender 4.x Cycles 脚本。
4. **严格零文字底图与可编辑矢量叠加**：3D 渲染画面零乱码文字，数据图支持 `.svg` 矢量编辑与 `.csv` 工程复现。

## 3. 六大发表级生图预设（PAPER_FIGURE_PRESETS）
| Preset ID | 名称 | 核心视觉引擎与导出源码 |
| :--- | :--- | :--- |
| `dual_metric_chart` | **OriginPro 600 DPI 统计对照 / 散点组合图** | 自动识别 Word 多列表格 → 柱图+重复散点+显著性括号 / a/b 双联图（`.png` + `.svg` + `.csv`） |
| `graphical_abstract_ai` | **Blender 级 3D PBR 科学渲染 / 图形摘要** | 6 学科物理光追 3D 场景或云端 AI 3D 渲染（`.png` + 可运行 Blender Cycles `.py` 脚本） |
| `energy_kinetics` | **OriginPro 双 Y 轴 / 3D 曲面 / 能垒演化图** | 双 Y 轴置信带 / 3D 响应曲面投影 / 4PL IC50 曲线 / DFT 能垒台阶（`.png` + `.svg` + `.csv`） |
| `mechanism_cycle` | **Nature / BioRender 级矢量机理与通路图** | 信号通路、催化双环、系统模块架构与 CONSORT / SEM 框架图 |
| `gap_positioning` | **研究空白四象限靶心定位图** | 双维对照前人文献与本课题创新空白靶心 |
| `tech_roadmap` | **四阶段研究技术路线全图** | 立项—设计—表征—转化闭环路线图 |

## 4. 模型 JSON 抽取协议（LLM Output Schema）
```json
{
  "paper_title": "论文或课题核心标题",
  "detected_discipline": "cs_engineering | bio_life | clinical_med | materials_energy | social_econ | chem_pharma",
  "figure_title": "Fig. 1  简明学术图题",
  "caption": "20-45 字图注：说明机制、对照基准与定量结论",
  "preset_recommended": "dual_metric_chart | graphical_abstract_ai | energy_kinetics | mechanism_cycle | gap_positioning | tech_roadmap",
  "blender_scene": "nanocatalyst_slab | lipid_nanoparticle_cutaway | layered_heterojunction | neural_transformer_tower | microfluidic_reactor_3d | multiscale_framework_3d",
  "smiles_list": [],
  "quantitative_data": {
    "categories": ["Control", "Variant A", "Variant B", "Proposed"],
    "values": [42.5, 61.8, 76.4, 94.6],
    "errors": [2.8, 2.4, 2.1, 1.6],
    "ylabel": "Evaluation Metric (%)"
  },
  "mechanism_steps": ["Step 1", "Step 2", "Step 3", "Step 4"],
  "ai_visual_prompt": "Blender Cycles 4.2 studio 3D scientific render on pure solid #FFFFFF background..."
}
```
