"""Feature Entitlements, Free vs. Pro Tiering & Growth Redeem-Code Prefixes."""

from __future__ import annotations

from typing import Any, Dict, List

FEATURE_TIERS: List[Dict[str, Any]] = [
    {
        "id": "outline_planner",
        "name": "多学科 Word / PDF 提纲与整套 PPT 导出",
        "tier": "free",
        "badge": "免费开放",
        "desc": "本地确定性引擎 0 费用使用，支持全套 3 套顶刊模板、10 大期刊配色与全原生可编辑 PPTX 导出。",
    },
    {
        "id": "literature_splitter",
        "name": "文献 PDF 智能拆图与交互式裁切",
        "tier": "free",
        "badge": "免费开放",
        "desc": "自动识别论文组合图并切分 (a)(b)(c) 子图，一键高清插页或批量组装文献精读 PPT。",
    },
    {
        "id": "chem_origin_local",
        "name": "600 DPI Origin 绘图 & ChemDraw / 3D PBR",
        "tier": "free",
        "badge": "免费开放",
        "desc": "附带 .csv / .svg / .cdxml / .sdf 原生工程源码下载，支持自定义六维排版与真 Excel 图表。",
    },
    {
        "id": "cloud_llm_deep_read",
        "name": "论文深度 AI 精读总结 & 智能配图编排",
        "tier": "pro",
        "badge": "Pro / 自带 Key 解锁",
        "desc": "调用大模型深层解析复杂英文文献与多表格实验数据，自动规划多页递进结论与科研图谱。",
    },
    {
        "id": "paper_to_figure_ai",
        "name": "发表级「科研生图」引擎 + AI 3D 图形摘要",
        "tier": "pro",
        "badge": "Pro / 福利码体验",
        "desc": "依据论文内容一键生成 Nature/BioRender 级机理循环、能垒/双联定量图与 3D 图形摘要素材。",
    },
    {
        "id": "team_batch_license",
        "name": "课题组批量授权与专享期刊定制皮肤",
        "tier": "pro",
        "badge": "LAB 团购",
        "desc": "支持 LAB- 前缀课题组多人共享兑换码、专属校徽/院标与组内模板沉淀。",
    },
]

CODE_PREFIX_PRESETS: List[Dict[str, str]] = [
    {"prefix": "PRO", "label": "标准 Pro 体验码", "channel": "个人解锁"},
    {"prefix": "XHS", "label": "小红书推广福利码", "channel": "社媒引流（评论/私信领 3 次体验）"},
    {"prefix": "LAB", "label": "课题组团购授权码", "channel": "高校课题组拼团"},
]
