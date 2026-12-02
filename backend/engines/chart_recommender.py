"""Expressive-Purpose Chart Recommender & 24-Morphology Catalog (Academic Studio v6.0).

De-disciplined classification by **Expressive Purpose (表达目的)**:
1. `group_compare` (分组对比 — 8 morphologies)
2. `trend_fit`     (趋势拟合 — 6 morphologies)
3. `multi_matrix`  (多维矩阵 — 7 morphologies)
4. `distribution`  (分布构成 — 3 morphologies)

Inspects actual table schema so ONLY statistically valid chart forms light up!
"""

from __future__ import annotations

from typing import Any, Dict, List

from engines.stats_engine import parse_cell_mean_sd


PURPOSE_GROUPS: List[Dict[str, str]] = [
    {"id": "group_compare", "name": "分组对比", "desc": "比较不同实验组/模型的均值、离散度与显著性"},
    {"id": "trend_fit", "name": "趋势拟合", "desc": "呈现随时间、剂量、周期或参数变化的演化曲线"},
    {"id": "multi_matrix", "name": "多维矩阵", "desc": "展示相关性矩阵、权衡前沿、分类评估与回归系数"},
    {"id": "distribution", "name": "分布构成", "desc": "刻画样本核密度、频数分布与整体比例构成"},
]


CHART_CATALOG_V6: List[Dict[str, Any]] = [
    # 1. Group Compare (8)
    {"id": "bar_swarm_sig", "name": "柱状 + 散点 + 显著性", "purpose": "group_compare", "tag": "Nature 首选", "min_cols": 1, "min_rows": 2, "supports_native": True},
    {"id": "grouped_bar", "name": "多指标分组柱状图", "purpose": "group_compare", "tag": "多维度对照", "min_cols": 2, "min_rows": 2, "supports_native": True},
    {"id": "stacked_bar", "name": "堆叠构成柱状图", "purpose": "group_compare", "tag": "占比叠加", "min_cols": 2, "min_rows": 2, "supports_native": True},
    {"id": "box_jitter", "name": "箱线图 + 散点分布", "purpose": "group_compare", "tag": "中位数/IQR", "min_cols": 1, "min_rows": 2, "supports_native": False},
    {"id": "violin_box", "name": "小提琴 + 内嵌箱线", "purpose": "group_compare", "tag": "核密度分布", "min_cols": 1, "min_rows": 2, "supports_native": False},
    {"id": "raincloud_plot", "name": "顶刊云雨图 (Raincloud)", "purpose": "group_compare", "tag": "半提琴+散点", "min_cols": 1, "min_rows": 2, "supports_native": False},
    {"id": "lollipop_plot", "name": "棒棒糖排序图", "purpose": "group_compare", "tag": "极简排序", "min_cols": 1, "min_rows": 2, "supports_native": False},
    {"id": "dumbbell_plot", "name": "前后增益哑铃图", "purpose": "group_compare", "tag": "差值跨度", "min_cols": 2, "min_rows": 2, "supports_native": False},
    # 2. Trend & Fit (6)
    {"id": "line_error_band", "name": "折线 + 误差置信带", "purpose": "trend_fit", "tag": "动力学/训练", "min_cols": 1, "min_rows": 3, "supports_native": True},
    {"id": "dual_y_axis", "name": "双 Y 轴协同曲线", "purpose": "trend_fit", "tag": "精度 vs 延迟", "min_cols": 2, "min_rows": 3, "supports_native": False},
    {"id": "dose_response_4pl", "name": "4PL 剂量效应 (IC50)", "purpose": "trend_fit", "tag": "S型非线性拟合", "min_cols": 1, "min_rows": 4, "supports_native": False},
    {"id": "regression_ci", "name": "线性回归 + 95% 置信带", "purpose": "trend_fit", "tag": "R² 与斜率检验", "min_cols": 2, "min_rows": 3, "supports_native": False},
    {"id": "parallel_trends", "name": "政策/事件平行趋势图", "purpose": "trend_fit", "tag": "DID 事前事后", "min_cols": 1, "min_rows": 4, "supports_native": False},
    {"id": "stacked_area", "name": "堆叠面积演化图", "purpose": "trend_fit", "tag": "份额随时间", "min_cols": 2, "min_rows": 3, "supports_native": False},
    # 3. Multi-Dimensional & Matrix (7)
    {"id": "heatmap_corr", "name": "相关性 / 聚类热图", "purpose": "multi_matrix", "tag": "矩阵色阶", "min_cols": 2, "min_rows": 2, "supports_native": False},
    {"id": "bubble_matrix", "name": "多维气泡矩阵图", "purpose": "multi_matrix", "tag": "三变量映射", "min_cols": 2, "min_rows": 2, "supports_native": False},
    {"id": "radar_chart", "name": "多维能力雷达图", "purpose": "multi_matrix", "tag": "综合画像", "min_cols": 2, "min_rows": 3, "supports_native": False},
    {"id": "pareto_scatter", "name": "帕累托前沿散点图", "purpose": "multi_matrix", "tag": "性能-成本权衡", "min_cols": 2, "min_rows": 3, "supports_native": False},
    {"id": "confusion_matrix", "name": "归一化混淆矩阵", "purpose": "multi_matrix", "tag": "分类评测", "min_cols": 2, "min_rows": 2, "supports_native": False},
    {"id": "roc_auc", "name": "多模型 ROC-AUC 曲线", "purpose": "multi_matrix", "tag": "灵敏度/特异度", "min_cols": 1, "min_rows": 2, "supports_native": False},
    {"id": "coef_forest", "name": "系数置信区间森林图", "purpose": "multi_matrix", "tag": "HR / Beta CI", "min_cols": 1, "min_rows": 2, "supports_native": False},
    # 4. Distribution & Composition (3)
    {"id": "ridgeline_plot", "name": "多组山脊核密度图", "purpose": "distribution", "tag": "分布漂移", "min_cols": 1, "min_rows": 2, "supports_native": False},
    {"id": "histogram_kde", "name": "直方图 + 核密度拟合", "purpose": "distribution", "tag": "频数分布", "min_cols": 1, "min_rows": 3, "supports_native": False},
    {"id": "donut_journal", "name": "顶刊极简环形占比图", "purpose": "distribution", "tag": "比例构成", "min_cols": 1, "min_rows": 2, "supports_native": False},
]

CHART_IDS_V6 = tuple(c["id"] for c in CHART_CATALOG_V6)


def inspect_table_schema(headers: List[str], rows: List[List[str]]) -> Dict[str, Any]:
    """Detect numeric columns, row count, replicate structure, positive-only values & X monotonicity."""
    n_rows = len(rows)
    n_cols = len(headers)
    numeric_cols: List[int] = []
    all_positive = True
    has_sd = False

    for ci in range(1, n_cols):
        valid_n = 0
        for r in rows:
            if ci < len(r):
                v, sd = parse_cell_mean_sd(r[ci])
                if v is not None:
                    valid_n += 1
                    if v < 0:
                        all_positive = False
                    if sd is not None:
                        has_sd = True
        if valid_n >= max(2, int(n_rows * 0.5)):
            numeric_cols.append(ci)

    # Check if col 0 is numeric (supports continuous regression / 4PL / dual-Y)
    x_numeric_vals: List[float] = []
    for r in rows:
        if r:
            v, _ = parse_cell_mean_sd(r[0])
            if v is not None:
                x_numeric_vals.append(v)
    x_is_numeric = len(x_numeric_vals) >= max(3, int(n_rows * 0.7))

    labels = [str(r[0]).strip() for r in rows if r and str(r[0]).strip()]
    unique_labels = len(set(labels))
    has_replicates = unique_labels >= 2 and n_rows >= unique_labels * 2
    n_groups = unique_labels if has_replicates else n_rows

    return {
        "n_rows": n_rows,
        "n_groups": n_groups,
        "n_numeric_cols": len(numeric_cols),
        "numeric_cols": numeric_cols,
        "x_is_numeric": x_is_numeric,
        "has_replicates": has_replicates,
        "has_sd": has_sd,
        "all_positive": all_positive,
        "is_square": len(numeric_cols) >= 2 and n_groups == len(numeric_cols),
    }


def recommend_charts_for_table(headers: List[str], rows: List[List[str]]) -> Dict[str, Any]:
    """Return full 24-chart catalog annotated with statistical legality (`valid`) & top recommendations."""
    schema = inspect_table_schema(headers, rows)
    n_num = schema["n_numeric_cols"]
    n_grp = schema["n_groups"]

    annotated: List[Dict[str, Any]] = []
    for item in CHART_CATALOG_V6:
        cid = item["id"]
        valid = n_num >= item["min_cols"] and n_grp >= item["min_rows"]
        reason = "符合当前数据结构"

        if not valid:
            if n_num < item["min_cols"]:
                reason = f"需要至少 {item['min_cols']} 列数值数据"
            else:
                reason = f"需要至少 {item['min_rows']} 行/分组数据"
        elif cid == "donut_journal" and (not schema["all_positive"] or n_grp > 7):
            valid = False
            reason = "环形占比图仅适用于 2–7 项非负构成数据"
        elif cid == "stacked_bar" and not schema["all_positive"]:
            valid = False
            reason = "堆叠柱状图要求各项数值非负"
        elif cid == "stacked_area" and not schema["all_positive"]:
            valid = False
            reason = "堆叠面积图要求各项数值非负"
        elif cid == "confusion_matrix" and (not schema["all_positive"] or n_num < 2):
            valid = False
            reason = "混淆矩阵需 2 列以上非负分类计数"

        # Smart priority scoring for top recommendations
        recommended = False
        if valid:
            if cid == "bar_swarm_sig" and n_num >= 1:
                recommended = True
            elif cid == "raincloud_plot" and (schema["has_replicates"] or schema["has_sd"]):
                recommended = True
            elif cid == "grouped_bar" and n_num >= 2:
                recommended = True
            elif cid == "dual_y_axis" and n_num >= 2 and n_grp >= 3:
                recommended = True
            elif cid == "heatmap_corr" and n_num >= 3 and n_grp >= 3:
                recommended = True
            elif cid == "line_error_band" and (schema["x_is_numeric"] or n_grp >= 4):
                recommended = True
            elif cid == "coef_forest" and not schema["all_positive"]:
                recommended = True

        annotated.append(
            {
                **item,
                "valid": valid,
                "recommended": recommended,
                "reason": reason,
            }
        )

    best = next((c["id"] for c in annotated if c["recommended"]), next((c["id"] for c in annotated if c["valid"]), "bar_swarm_sig"))
    return {
        "schema": schema,
        "purposes": PURPOSE_GROUPS,
        "default_chart": best,
        "charts": annotated,
    }
