---
name: paper-to-figure
description: Convert scientific papers (PDF/Word/text) into publication-grade, journal-palette-locked figures (600 DPI Origin charts, reaction/pathway mechanisms, dual-cycle loops, 2D/3D molecules, research gap matrices, and 3D graphical abstracts) ready for PPT insertion or manuscript submission.
---

# 论文生图引擎规范 · Paper-to-Figure Skill (v1.0)

## 1. 目标定位（Publication-Grade Scientific Visuals）
本 Skill 指导大语言模型（LLM）与生图模型（Image Gen）将上传论文（`.pdf` / `.docx`）或实验文本直接提炼为**发表论文级别（Nature / Science / Lancet / NEJM / Angew. Chem.）**的高清科研素材图，用作学术 PPT 核心视觉或论文 Graphical Abstract。

## 2. 铁律约束（Non-Negotiable Rules）
1. **纯白画布与顶刊配色锁定**：
   - 背景强制 `#FFFFFF` 纯白透明底（zero clutter, zero noisy boxes, zero dark mud）。
   - 严格遵循用户所选的 **10 大顶刊经典配色**（Lancet / Cell / Nature / Science / NEJM / Wong / Viridis / RdBu / Editorial Gray / Immunology），同色系主从阶梯 + 单语义强调色。
2. **零幻觉数值铁律（Zero-Hallucination Quantitative Grounding）**：
   - 定量图必须优先从原文表格、百分比、产量、TOF/TON、p 值、IC50、能垒 (ΔG) 与时间轴提取**真实数值**；若原文未给出数值，切换概念框架图（技术路线/四象限空白/机理循环）而非编造虚构实验曲线。
3. **字体与可读性铁律（≥ 14 pt + 原生上下标）**：
   - 所有坐标轴刻度、曲线标注与节点文本必须清晰锐利；化学式、同位素与统计指标使用正确 Mathtext（`H$_2$O`, `$\Delta G$`, `ZrO$_2$`），禁止错位遮挡。
4. **结构式与三维构象精度**：
   - 识别论文核心反应底物、中间体（`IM1`、`[Ni]-H`、`IM3`）或药物活性分子 SMILES/化学名，联动 ChemDraw 2D 矢量与 CYLview PBR 3D 渲染生成高清透底构象，随附 `.svg`/`.cdxml`/`.sdf`/`.csv` 源码下载。

## 3. 六大发表级生图预设（PAPER_FIGURE_PRESETS）
| Preset ID | 名称 | 核心视觉结构与论文场景 |
| :--- | :--- | :--- |
| `mechanism_cycle` | **协同催化/信号机理图** | 双环耦合借氢/Pd偶联/BioRender信号通路 + 中间体结构 + 辅源标注 |
| `dual_metric_chart` | **双联定量对照图** | 左柱右降对比 (Atom Economy vs. Waste)、消融对比、KM/森林图 |
| `energy_kinetics` | **能垒与动力学演化图** | DFT 自由能台阶图（ΔG‡ 虚线对比）或 600 DPI 反应动力学样条曲线 |
| `gap_positioning` | **研究空白四象限图** | 双维坐标精准锚定前人工作边界与本课题“空白靶心”定位 |
| `tech_roadmap` | **四阶段实验技术路线图** | 背景立项 → 变量筛选 → 谱学机理 → 绿色工艺放大全流程框图 |
| `graphical_abstract_ai` | **顶刊 3D / 图形摘要** | BioRender / C4D Octane 级微界面剖切或纳米限域协同立体示意图（纯白零文字底图 + Prompt 蓝图） |

## 4. 模型 JSON 抽取协议（LLM Output Schema）
当 LLM 读取论文原文与表格后，输出如下标准 JSON：
```json
{
  "paper_title": "论文或课题核心标题",
  "detected_discipline": "chem_pharma | bio_life | clinical_med | materials_energy | cs_engineering | social_econ",
  "figure_title": "Fig. X  简明英文或双语学术图题",
  "caption": "20-45 字图注：说明核心机制、对照基准与定量结论",
  "preset_recommended": "mechanism_cycle | dual_metric_chart | energy_kinetics | gap_positioning | tech_roadmap | graphical_abstract_ai",
  "smiles_list": ["c1ccccc1CO", "c1ccccc1N"],
  "quantitative_data": {
    "categories": ["Ctrl", "Method A", "Method B", "Ours"],
    "values": [40.8, 45.5, 51.2, 91.0],
    "ylabel": "Atom Economy (%)"
  },
  "mechanism_steps": ["Step 1", "Step 2", "Step 3", "Step 4"],
  "ai_visual_prompt": "Nature / Cell Press publication graphical abstract on pure solid #FFFFFF background..."
}
```
