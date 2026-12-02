"""Feature Entitlements, Free vs. Pro Tiering & Growth Redeem-Code Prefixes."""

from __future__ import annotations

from typing import Any, Dict, List

FEATURE_TIERS: List[Dict[str, Any]] = [
    {
        "id": "outline_planner",
        "name": "5 套莫兰迪模板、15 套顶刊配色与原生 PPTX 导出",
        "tier": "free",
        "badge": "免费开放",
        "desc": "免费基础引擎支持手动大纲套用 5 套莫兰迪模板、15 套顶刊配色与全原生可编辑 PPTX 导出。",
    },
    {
        "id": "literature_splitter",
        "name": "文献 PDF 智能拆图与交互式裁切",
        "tier": "free",
        "badge": "免费开放",
        "desc": "自动识别论文组合图并切分 (a)(b)(c) 子图，一键高清插页或进入深度洗图重标。",
    },
    {
        "id": "chem_origin_local",
        "name": "24 种顶刊多形态图表在线转换与下载",
        "tier": "free",
        "badge": "免费开放",
        "desc": "确定性统计学检验与 600 DPI 图表输出，附带 .svg / .pdf / .pptx / .csv 免费下载。",
    },
    {
        "id": "cloud_llm_deep_read",
        "name": "Word / PDF 长文自主策划与结构重构",
        "tier": "pro",
        "badge": "Pro / 自带 Key 解锁",
        "desc": "调用大模型深层解析复杂论文与多表格实验数据，自动规划多页结论与审稿人追问防御。",
    },
    {
        "id": "paper_to_figure_ai",
        "name": "科研绘图工坊 + 深度洗图重标 Pro",
        "tier": "pro",
        "badge": "Pro / 福利码体验",
        "desc": "一键生成 Nature/Origin 级统计图、3D 图形摘要及荧光/文献原图高清重标。",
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
