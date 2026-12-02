"""Backend engines package for Academic Studio v6.0."""
from .chart_recommender import CHART_CATALOG_V6, CHART_IDS_V6, PURPOSE_GROUPS, inspect_table_schema, recommend_charts_for_table
from .chart_reconstructor import reconstruct_chart_data
from .figure_washer_pro import detect_colorbar_region, detect_scalebar_region, wash_figure_pro
from .paradigm_components import render_paradigm_component_png
from .plot_engine import ACADEMIC_RC, export_single_slide_chart_pptx, place_significance_brackets, render_chart_v6
from .stats_engine import analyze_table_stats, detect_outliers, fit_4pl_dose_response, fit_ols_with_ci, p_to_stars

__all__ = [
    "ACADEMIC_RC",
    "CHART_CATALOG_V6",
    "CHART_IDS_V6",
    "PURPOSE_GROUPS",
    "analyze_table_stats",
    "detect_colorbar_region",
    "detect_outliers",
    "detect_scalebar_region",
    "export_single_slide_chart_pptx",
    "fit_4pl_dose_response",
    "fit_ols_with_ci",
    "p_to_stars",
    "place_significance_brackets",
    "recommend_charts_for_table",
    "reconstruct_chart_data",
    "render_chart_v6",
    "render_paradigm_component_png",
    "wash_figure_pro",
]
