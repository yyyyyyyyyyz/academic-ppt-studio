import React, { useEffect, useRef, useState } from "react";
import { FlaskConical, RefreshCw, Scissors, Upload, X } from "lucide-react";
import { ThreeLineTableEditor } from "./ThreeLineTableEditor";
import { V6DataAndWasherTabs } from "./V6DataAndWasherTabs";
import type { V6CollageApplyPayload, V6DataSyncPayload, V6WasherApplyPayload } from "./V6DataAndWasherTabs";
import type { ParadigmId } from "../utils/draftStorage";
import type {
  ArchetypeId,
  ArchetypeInfo,
  AssetUrlBundle,
  ColumnRatioPreset,
  DisciplineId,
  FigureSpec,
  MechModeInfo,
  OriginPresetInfo,
  SlideSpec,
} from "../types/deckSpec";

interface FigureWorkbenchProps {
  deckId: string;
  paletteId: string;
  paradigm?: ParadigmId;
  discipline?: DisciplineId;
  disciplineInfo?: import("../types/deckSpec").DisciplineInfo;
  accentColor?: string;
  slide: SlideSpec;
  archetypes: ArchetypeInfo[];
  originPresets: OriginPresetInfo[];
  mechModes: MechModeInfo[];
  assetUrls: Record<string, AssetUrlBundle>;
  busy: boolean;
  onRegenerate: () => Promise<void>;
  onOpenLiteratureSplitter?: () => void;
  onOpenPaperFigure?: () => void;
  onApplyV6ChartToSlide?: (payload: V6DataSyncPayload) => Promise<void>;
  onApplyV6WashedToSlide?: (payload: V6WasherApplyPayload) => Promise<void>;
  onApplyV6CollageToSlide?: (payload: V6CollageApplyPayload) => Promise<void>;
  onRefineOrSwitch: (params: {
    asset_id?: string;
    selected_candidate_idx?: number;
    refinement_instruction?: string;
    archetype_override?: ArchetypeId;
    smiles_override?: string;
    fixed_bond_length_px?: number;
    origin_preset?: string;
    render_mode?: string;
    mech_mode_override?: string;
    chem_style_override?: string;
    style_3d_override?: string;
    rotation_deg_override?: number[];
    show_nonpolar_h_override?: boolean;
    plot_data_override?: Record<string, unknown>;
    mech_data_override?: Record<string, unknown>;
  }) => Promise<void>;
  onUploadReplacement: (file: File, assetId: string) => Promise<void>;
  onUpdateSlide?: (updated: SlideSpec) => void;
  requestedTab?: { tab: "v6studio" | "style" | "params" | "replace"; seq: number } | null;
  onCloseDrawer?: () => void;
}

interface StyleCardOption {
  id: string;
  group: string;
  label: string;
  swatchA: string;
  swatchB: string;
}

const CHEM_STYLES_2D: StyleCardOption[] = [
  { id: "acs1996", group: "标准线稿", label: "杂原子着色", swatchA: "#1E293B", swatchB: "#00468B" },
  { id: "minimal_mono", group: "标准线稿", label: "纯黑极简", swatchA: "#111827", swatchB: "#6B7280" },
  { id: "nature_burgundy", group: "期刊单色", label: "绛红手绘", swatchA: "#7C1D35", swatchB: "#B91C1C" },
  { id: "jacs_terracotta", group: "期刊单色", label: "砖红印刷", swatchA: "#9A3412", swatchB: "#C2410C" },
  { id: "shaded_scaffold", group: "重点标注", label: "环骨架填色", swatchA: "#1E293B", swatchB: "#93C5FD" },
  { id: "reactive_spot", group: "重点标注", label: "反应位点高亮", swatchA: "#1E293B", swatchB: "#E64B35" },
];

const STYLES_3D: StyleCardOption[] = [
  { id: "ball_stick", group: "球棍建模", label: "经典灰碳", swatchA: "#687482", swatchB: "#D42430" },
  { id: "pymol_neon_green", group: "球棍建模", label: "PyMOL 亮绿", swatchA: "#3AE048", swatchB: "#446CFF" },
  { id: "metallic_studio", group: "球棍建模", label: "高光金属", swatchA: "#A4ACB8", swatchB: "#1E3A8A" },
  { id: "stick_clean", group: "棒状模型", label: "纯化学键", swatchA: "#5292A6", swatchB: "#D42430" },
  { id: "spacefill_cpk", group: "空间填充", label: "范德华球", swatchA: "#5C6068", swatchB: "#305CD4" },
];

const VIEW_PRESETS_3D: Array<{ label: string; deg: number[] }> = [
  { label: "正面", deg: [0, 0, 0] },
  { label: "俯视", deg: [35, 0, 0] },
  { label: "侧视", deg: [10, 55, 0] },
  { label: "翻转", deg: [0, 90, 0] },
];

type InspectorTab = "v6studio" | "washer" | "style" | "params" | "replace";

const ORIGIN_TO_V6_CHART_MAP: Record<string, string> = {
  nature_grouped_bar: "grouped_bar",
  kinetics_spline: "line_error_band",
  paired_gain_bar: "dumbbell_plot",
  nature_horizontal_ranked: "lollipop_plot",
  cs_roc_curve: "roc_auc",
  benchmark_scatter: "pareto_scatter",
  social_radar_profile: "radar_chart",
  nature_step_drop_zoom: "bar_swarm_sig",
  bio_volcano_plot: "pareto_scatter",
  clinical_km_survival: "line_error_band",
  clinical_forest_plot: "coef_forest",
  social_coef_plot: "coef_forest",
  cs_ablation_bar: "grouped_bar",
  cs_confusion_matrix: "confusion_matrix",
  ml_parity_kde: "regression_ci",
  electrochem_suite: "line_error_band",
  xps_deconv: "line_error_band",
  dft_energy_profile: "line_error_band",
};

const VALID_V6_CHART_IDS = new Set([
  "bar_swarm_sig",
  "grouped_bar",
  "stacked_bar",
  "box_jitter",
  "violin_box",
  "raincloud_plot",
  "lollipop_plot",
  "dumbbell_plot",
  "line_error_band",
  "dual_y_axis",
  "dose_response_4pl",
  "regression_ci",
  "parallel_trends",
  "stacked_area",
  "heatmap_corr",
  "bubble_matrix",
  "radar_chart",
  "pareto_scatter",
  "confusion_matrix",
  "roc_auc",
  "coef_forest",
  "ridgeline_plot",
  "histogram_kde",
  "donut_journal",
]);

function deriveSlideChartContext(
  slide: SlideSpec,
  discipline: DisciplineId,
  paradigm: ParadigmId,
): { chartType: string; headers: string[]; rows: string[][]; ylabel?: string } {
  const asset = slide.figure_spec?.assets?.[0];
  const rawPreset = (asset?.preset || asset?.label || "").trim();
  const mappedChart = VALID_V6_CHART_IDS.has(rawPreset)
    ? rawPreset
    : ORIGIN_TO_V6_CHART_MAP[rawPreset] || "";

  // 1. Exact bound slide table_data (highest priority)
  if (slide.table_data?.headers?.length && slide.table_data?.rows?.length) {
    const cleanRows = slide.table_data.rows.map((r) => r.map((c) => String(c ?? "")));
    const hasNumeric = cleanRows.some((r) => r.slice(1).some((c) => /\d/.test(c)));
    if (hasNumeric) {
      const hdrs = slide.table_data.headers.map(String);
      return {
        chartType: mappedChart || (hdrs.length >= 3 ? "grouped_bar" : "bar_swarm_sig"),
        headers: hdrs,
        rows: cleanRows,
        ylabel: hdrs.length >= 3 ? "Performance Index" : hdrs[1],
      };
    }
  }

  // 2. Real plot_data embedded in primary figure asset (handles all Origin engine schemas!)
  const pd = asset?.plot_data as
    | {
        categories?: unknown[];
        dimensions?: unknown[];
        labels?: unknown[];
        values?: unknown[];
        x?: unknown[];
        control?: unknown[];
        this_work?: unknown[];
        control_label?: string;
        work_label?: string;
        xlabel?: string;
        ylabel?: string;
        series?: Array<{ name?: string; values?: unknown[]; errors?: unknown[]; y?: unknown[] }>;
      }
    | undefined;

  if (pd) {
    // 2a. Kinetics / time-series spline: x + series[{ name, y }]
    if (Array.isArray(pd.x) && pd.x.length >= 3 && Array.isArray(pd.series) && pd.series.length >= 1) {
      const headers = [pd.xlabel || "Time / Step", ...pd.series.map((s, idx) => String(s.name || `Series ${idx + 1}`))];
      const rows = pd.x.map((xv, ri) => [
        String(xv),
        ...pd.series!.map((s) => {
          const arr = Array.isArray(s.y) ? s.y : Array.isArray(s.values) ? s.values : [];
          const val = arr[ri];
          return val !== undefined && val !== null ? String(val) : "0";
        }),
      ]);
      return { chartType: mappedChart || "line_error_band", headers, rows, ylabel: pd.ylabel || "Response (%)" };
    }

    // 2b. Grouped bar: categories + series[{ name, values, errors? }]
    if (Array.isArray(pd.categories) && pd.categories.length >= 2 && Array.isArray(pd.series) && pd.series.length >= 1) {
      const headers = ["Stage / Group", ...pd.series.map((s, idx) => String(s.name || `Metric ${idx + 1}`))];
      const rows = pd.categories.map((cat, ri) => [
        String(cat),
        ...pd.series!.map((s) => {
          const val = Array.isArray(s.values) ? s.values[ri] : "";
          const err = Array.isArray(s.errors) ? s.errors[ri] : undefined;
          if (val === undefined || val === null || val === "") return "0";
          return err !== undefined && err !== null && err !== "" ? `${val} ± ${err}` : String(val);
        }),
      ]);
      return {
        chartType: mappedChart || (pd.series.length >= 2 ? "grouped_bar" : "bar_swarm_sig"),
        headers,
        rows,
        ylabel: pd.ylabel || "Performance Index",
      };
    }

    // 2c. Paired gain bar: categories + control + this_work
    if (Array.isArray(pd.categories) && pd.categories.length >= 2 && Array.isArray(pd.control) && Array.isArray(pd.this_work)) {
      const headers = ["Group", pd.control_label || "Baseline", pd.work_label || "Proposed"];
      const rows = pd.categories.map((cat, ri) => [
        String(cat),
        String(pd.control?.[ri] ?? "0"),
        String(pd.this_work?.[ri] ?? "0"),
      ]);
      return { chartType: mappedChart || "dumbbell_plot", headers, rows, ylabel: pd.ylabel || "Performance Index" };
    }

    // 2d. Radar profile: dimensions + series[{ name, values }]
    if (Array.isArray(pd.dimensions) && pd.dimensions.length >= 3 && Array.isArray(pd.series) && pd.series.length >= 1) {
      const headers = ["Dimension", ...pd.series.map((s, idx) => String(s.name || `Model ${idx + 1}`))];
      const rows = pd.dimensions.map((dim, ri) => [
        String(dim),
        ...pd.series!.map((s) => String((Array.isArray(s.values) ? s.values[ri] : undefined) ?? "0")),
      ]);
      return { chartType: mappedChart || "radar_chart", headers, rows, ylabel: pd.ylabel || "Score (%)" };
    }

    // 2e. Horizontal ranked bar: labels + values
    if (Array.isArray(pd.labels) && pd.labels.length >= 2 && Array.isArray(pd.values) && pd.values.length >= 2) {
      const headers = ["Method", pd.xlabel || "Score (%)"];
      const rows = pd.labels.map((lbl, ri) => [String(lbl), String(pd.values?.[ri] ?? "0")]);
      return { chartType: mappedChart || "lollipop_plot", headers, rows, ylabel: pd.xlabel || "Score (%)" };
    }

    // 2f. ROC curve labels with embedded AUC numbers
    if (rawPreset === "cs_roc_curve" && Array.isArray(pd.labels) && pd.labels.length >= 2) {
      const headers = ["Model", "AUC (%)"];
      const rows = pd.labels.map((lbl) => {
        const s = String(lbl);
        const m = s.match(/AUC\s*=\s*([0-9.]+)/i);
        const aucPct = m ? (parseFloat(m[1]) <= 1.0 ? (parseFloat(m[1]) * 100).toFixed(1) : m[1]) : "88.0";
        const cleanName = s.replace(/\s*\(AUC.*?\)/i, "").trim() || s;
        return [cleanName, aucPct];
      });
      return { chartType: "roc_auc", headers, rows, ylabel: "AUC (%)" };
    }
  }

  // 3. Preset-specific exact 1:1 fallback matching origin_engine.py defaults
  if (rawPreset === "cs_ablation_bar") {
    return {
      chartType: "grouped_bar",
      headers: ["Metric", "Baseline", "+Sparse Attn", "+Cross-Modal", "Ours (Full)"],
      rows: [
        ["Accuracy", "81.2", "86.8", "90.4", "94.6"],
        ["F1-Score", "79.5", "85.1", "88.9", "92.8"],
        ["mAP@50", "76.4", "82.9", "87.2", "91.5"],
      ],
      ylabel: "Benchmark Score (%)",
    };
  }
  if (rawPreset === "nature_grouped_bar") {
    return {
      chartType: "grouped_bar",
      headers: ["Stage", "Baseline", "Proposed"],
      rows: [
        ["Stage I", "2.1 ± 0.22", "2.6 ± 0.24"],
        ["Stage II", "2.8 ± 0.26", "4.7 ± 0.38"],
        ["Stage III", "3.5 ± 0.30", "7.1 ± 0.45"],
        ["Stage IV", "4.1 ± 0.34", "9.2 ± 0.52"],
      ],
      ylabel: "Performance Index",
    };
  }
  if (rawPreset === "paired_gain_bar") {
    return {
      chartType: "dumbbell_plot",
      headers: ["Group", "Baseline", "Proposed"],
      rows: [
        ["Group A", "44.0", "88.4"],
        ["Group B", "61.5", "92.1"],
        ["Group C", "49.2", "86.5"],
        ["Group D", "52.8", "85.2"],
      ],
      ylabel: "Evaluation Metric (%)",
    };
  }
  if (rawPreset === "nature_horizontal_ranked") {
    return {
      chartType: "lollipop_plot",
      headers: ["Method", "Normalized Efficiency (%)"],
      rows: [
        ["Baseline", "18.0"],
        ["Method A", "36.0"],
        ["Method B", "54.0"],
        ["Method C", "74.0"],
        ["Proposed", "94.0"],
      ],
      ylabel: "Normalized Efficiency (%)",
    };
  }
  if (rawPreset === "cs_confusion_matrix") {
    return {
      chartType: "confusion_matrix",
      headers: ["Class", "Class A", "Class B", "Class C", "Class D"],
      rows: [
        ["Class A", "0.94", "0.03", "0.02", "0.01"],
        ["Class B", "0.02", "0.92", "0.04", "0.02"],
        ["Class C", "0.01", "0.03", "0.93", "0.03"],
        ["Class D", "0.01", "0.02", "0.02", "0.95"],
      ],
      ylabel: "Normalized Rate",
    };
  }
  if (rawPreset === "ml_parity_kde") {
    return {
      chartType: "regression_ci",
      headers: ["Observed", "Predicted"],
      rows: [
        ["1.2", "1.26"],
        ["2.4", "2.34"],
        ["3.6", "3.68"],
        ["4.8", "4.75"],
        ["6.0", "6.04"],
        ["7.2", "7.18"],
      ],
      ylabel: "Predicted Value",
    };
  }
  if (rawPreset === "clinical_km_survival") {
    return {
      chartType: "line_error_band",
      headers: ["Month", "Control (%)", "Experimental (%)"],
      rows: [
        ["0", "100", "100"],
        ["6", "88", "94"],
        ["12", "74", "88"],
        ["18", "62", "82"],
        ["24", "55", "78"],
        ["36", "51.3", "74.8"],
      ],
      ylabel: "PFS Rate (%)",
    };
  }
  if (rawPreset === "clinical_forest_plot" || rawPreset === "social_coef_plot") {
    return {
      chartType: "coef_forest",
      headers: ["Subgroup / Period", "Estimate ± SE"],
      rows: [
        ["t-2", "0.01 ± 0.02"],
        ["t-1", "-0.01 ± 0.02"],
        ["t+1", "0.05 ± 0.02"],
        ["t+2", "0.07 ± 0.02"],
        ["t+3", "0.09 ± 0.02"],
      ],
      ylabel: "Effect Size",
    };
  }
  if (rawPreset === "bio_volcano_plot") {
    return {
      chartType: "bar_swarm_sig",
      headers: ["Gene", "log2 Fold Change"],
      rows: [
        ["Control", "0.2 ± 0.1"],
        ["PDCD1", "1.8 ± 0.3"],
        ["GZMB", "2.9 ± 0.4"],
        ["CXCL9", "3.6 ± 0.3"],
      ],
      ylabel: "log2(FC)",
    };
  }
  if (rawPreset === "dft_energy_profile" || rawPreset === "electrochem_suite" || rawPreset === "xps_deconv") {
    return {
      chartType: "line_error_band",
      headers: ["Step", "Baseline (eV)", "Catalyst (eV)"],
      rows: [
        ["IS", "0.00", "0.00"],
        ["*IM1", "0.58", "0.24"],
        ["TS1", "1.42", "0.68"],
        ["*IM2", "0.45", "0.12"],
        ["FS", "-0.32", "-0.56"],
      ],
      ylabel: "Free Energy (eV)",
    };
  }
  if (rawPreset === "kinetics_spline") {
    return {
      chartType: "line_error_band",
      headers: ["Time (min)", "Proposed (%)", "Baseline (%)"],
      rows: [
        ["0", "0", "0"],
        ["15", "45 ± 2.4", "22 ± 2.1"],
        ["30", "78 ± 2.2", "43 ± 2.5"],
        ["45", "90 ± 1.8", "54 ± 2.3"],
        ["60", "94 ± 1.5", "61 ± 2.1"],
        ["90", "96 ± 1.2", "67 ± 2.0"],
      ],
    };
  }
  if (rawPreset === "cs_roc_curve") {
    return {
      chartType: "roc_auc",
      headers: ["Model", "AUC (%)"],
      rows: [
        ["Proposed", "96.2"],
        ["Model B", "91.4"],
        ["Model A", "87.8"],
        ["Linear", "82.1"],
      ],
    };
  }
  if (rawPreset === "benchmark_scatter") {
    return {
      chartType: "pareto_scatter",
      headers: ["Model", "Accuracy (%)", "Complexity (ms)"],
      rows: [
        ["Baseline", "81.2", "42.6"],
        ["Dense-SOTA", "89.4", "36.2"],
        ["Ablation", "91.1", "26.5"],
        ["Ours (Sparse)", "94.6", "18.4"],
      ],
    };
  }
  if (rawPreset === "social_radar_profile") {
    return {
      chartType: "radar_chart",
      headers: ["Dimension", "Proposed", "Benchmark"],
      rows: [
        ["Accuracy", "92", "76"],
        ["Robustness", "90", "74"],
        ["Efficiency", "88", "72"],
        ["Scalability", "91", "75"],
        ["Generalization", "93", "73"],
      ],
    };
  }

  // 4. Slide KPIs fallback (for pure-vector slides with numeric KPI anchors)
  if (slide.kpis && slide.kpis.length >= 2) {
    const kpiRows = slide.kpis
      .map((k) => {
        const m = String(k.value || "").match(/-?\d+(?:\.\d+)?/);
        return m ? [String(k.label || "指标"), m[0]] : null;
      })
      .filter((x): x is string[] => Boolean(x));
    if (kpiRows.length >= 2) {
      return { chartType: mappedChart || "lollipop_plot", headers: ["指标维度", "量化值"], rows: kpiRows };
    }
  }

  // 5. Discipline / Paradigm-aware quantitative preset matching active slide context
  const textHint = `${slide.title || ""} ${slide.takeaway || ""} ${slide.section_name || ""}`.toLowerCase();
  if (discipline === "social_econ" || paradigm === "econ_soc" || /tfp|政策|回归|did|中介|社科|经济|企业/.test(textHint)) {
    return {
      chartType: mappedChart || "parallel_trends",
      headers: ["Event Time", "Beta (TFP %)", "Std. Error"],
      rows: [
        ["t-3", "0.4 ± 1.5", "1.5"],
        ["t-2", "-0.6 ± 1.4", "1.4"],
        ["t-1", "0.2 ± 1.3", "1.3"],
        ["t+1", "5.2 ± 1.6", "1.6"],
        ["t+2", "7.4 ± 1.7", "1.7"],
        ["t+3", "8.6 ± 1.8", "1.8"],
      ],
    };
  }
  if (discipline === "bio_life" || discipline === "clinical_med" || paradigm === "life_med" || /细胞|蛋白|肿瘤|临床|生存|pfs|队列|免疫/.test(textHint)) {
    return {
      chartType: mappedChart || "raincloud_plot",
      headers: ["Cohort / Group", "Response (%)", "CD8+ Fold"],
      rows: [
        ["Control", "24.5 ± 3.1", "1.0 ± 0.1"],
        ["Low Dose", "46.8 ± 3.6", "1.9 ± 0.2"],
        ["High Dose", "69.4 ± 2.9", "2.8 ± 0.2"],
        ["Combo (Opt.)", "84.6 ± 2.4", "3.6 ± 0.3"],
      ],
    };
  }
  if (discipline === "chem_pharma" || discipline === "materials_energy" || paradigm === "chem_mat" || /催化|配体|产率|收率|能垒|过电位|电池|化合物|ic50/.test(textHint)) {
    return {
      chartType: mappedChart || "bar_swarm_sig",
      headers: ["Condition", "Yield (%)", "Selectivity (%)"],
      rows: [
        ["Blank", "4.2 ± 0.8", "52.0 ± 2.5"],
        ["Ligand L1", "64.2 ± 2.4", "86.5 ± 1.8"],
        ["Ligand L2", "81.6 ± 1.9", "94.2 ± 1.1"],
        ["L2 (Opt.)", "94.5 ± 1.3", "99.1 ± 0.4"],
      ],
    };
  }

  return {
    chartType: mappedChart || "grouped_bar",
    headers: ["Stage", "Baseline", "Proposed"],
    rows: [
      ["Stage I", "2.1 ± 0.2", "2.6 ± 0.2"],
      ["Stage II", "2.8 ± 0.3", "4.7 ± 0.4"],
      ["Stage III", "3.5 ± 0.3", "7.1 ± 0.4"],
      ["Stage IV", "4.1 ± 0.3", "9.2 ± 0.5"],
    ],
    ylabel: "Performance Index",
  };
}

export const FigureWorkbench: React.FC<FigureWorkbenchProps> = ({
  paletteId,
  paradigm = "cs_eng",
  discipline = "cs_engineering",
  accentColor = "#2E475D",
  slide,
  originPresets,
  mechModes,
  assetUrls,
  busy,
  onRegenerate,
  onOpenLiteratureSplitter,
  onOpenPaperFigure,
  onApplyV6ChartToSlide,
  onApplyV6WashedToSlide,
  onApplyV6CollageToSlide,
  onRefineOrSwitch,
  onUploadReplacement,
  onUpdateSlide,
  requestedTab,
  onCloseDrawer,
}) => {
  const fig: FigureSpec | null | undefined = slide.figure_spec;
  const [activeTab, setActiveTab] = useState<InspectorTab>("v6studio");
  const [smilesInput, setSmilesInput] = useState("");
  const [bondLen, setBondLen] = useState<number>(28);
  const [paramDraft, setParamDraft] = useState<Record<string, string>>({});
  const uploadRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    if (requestedTab?.tab) {
      setActiveTab(requestedTab.tab);
    }
  }, [requestedTab?.seq, requestedTab?.tab]);

  useEffect(() => {
    setSmilesInput("");
    setParamDraft({});
    const bLen = slide.figure_spec?.assets?.[0]?.fixed_bond_length_px;
    if (typeof bLen === "number" && bLen >= 20 && bLen <= 42) {
      setBondLen(bLen);
    }
  }, [slide.slide_no, fig?.figure_id]);

  if (slide.slide_type !== "content") {
    return (
      <aside
        className="figure-workbench-aside"
        style={{
          width: 302,
          background: "#FFFFFF",
          borderLeft: "1px solid #E2E8F0",
          padding: 20,
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
          alignItems: "center",
          color: "#94A3B8",
          textAlign: "center",
          flexShrink: 0,
          fontSize: 12,
          lineHeight: 1.6,
        }}
      >
        当前为结构导航页（封面 / 目录 / 过渡 / 尾页）
        <br />
        点击左侧内容排版页即可编辑图谱与参数
      </aside>
    );
  }

  const primaryAsset = fig?.assets?.[0];
  const bundle = primaryAsset ? assetUrls[primaryAsset.asset_id] : undefined;
  const activeUrl = bundle?.png_url;
  const is2D = primaryAsset?.engine === "chemdraw_rdkit";
  const is3D = primaryAsset?.engine === "cylview_3d";
  const isChart = primaryAsset?.engine === "origin_plot";
  const isMech = primaryAsset?.engine === "vector_mech";
  const curRot = primaryAsset?.rotation_deg || [0, 0, 0];
  const cur2DStyle = primaryAsset?.chem_style || "acs1996";
  const cur3DStyle = primaryAsset?.style_3d || "ball_stick";
  const curPreset = primaryAsset?.preset || originPresets.find((p) => p.discipline === discipline)?.id || "nature_grouped_bar";
  const curMechMode = primaryAsset?.mech_mode || mechModes.find((m) => m.discipline === discipline)?.id || "roadmap_4stage";

  const activeOrigin = originPresets.filter((op) => op.discipline === discipline);
  const otherOrigin = originPresets.filter((op) => op.discipline !== discipline);
  const activeMech = mechModes.filter((mm) => mm.discipline === discipline);
  const otherMech = mechModes.filter((mm) => mm.discipline !== discipline);

  const supportsMolecules = discipline === "chem_pharma" || discipline === "materials_energy";
  const mechTabLabel =
    discipline === "bio_life"
      ? "信号通路"
      : discipline === "clinical_med"
        ? "CONSORT"
        : discipline === "cs_engineering"
          ? "系统架构"
          : discipline === "social_econ"
            ? "SEM 路径"
            : discipline === "materials_energy"
              ? "能垒/机理"
              : "机理路线";

  const modeTabs: Array<{ id: ArchetypeId; label: string; active: boolean; extra?: Record<string, string> }> =
    discipline === "chem_pharma"
      ? [
          { id: "A05_chemdraw_halo", label: "2D 结构", active: is2D },
          { id: "A04_cylview_3d", label: "3D 构象", active: is3D },
          { id: "A06_origin_suite", label: "定量图表", active: isChart, extra: { origin_preset: curPreset } },
          { id: "A10_vector_cycle", label: mechTabLabel, active: isMech, extra: { mech_mode_override: curMechMode } },
        ]
      : supportsMolecules
        ? [
            { id: "A06_origin_suite", label: "定量图表", active: isChart, extra: { origin_preset: curPreset } },
            { id: "A10_vector_cycle", label: mechTabLabel, active: isMech, extra: { mech_mode_override: curMechMode } },
            { id: "A05_chemdraw_halo", label: "2D 配体", active: is2D },
            { id: "A04_cylview_3d", label: "3D 配体", active: is3D },
          ]
        : [
            { id: "A06_origin_suite", label: "定量图表", active: isChart, extra: { origin_preset: curPreset } },
            { id: "A10_vector_cycle", label: mechTabLabel, active: isMech, extra: { mech_mode_override: curMechMode } },
          ];

  const paramFields: Array<{ key: string; label: string; placeholder: string; target: "plot" | "mech" }> = (() => {
    if (isChart && curPreset === "bio_volcano_plot") {
      return [{ key: "gene_names", label: "标注基因（逗号分隔）", placeholder: "CXCL9, GZMB, PDCD1, TOX", target: "plot" }];
    }
    if (isChart && curPreset === "clinical_km_survival") {
      return [
        { key: "exp_label", label: "实验组名称", placeholder: "Experimental Arm", target: "plot" },
        { key: "ctl_label", label: "对照组名称", placeholder: "Standard Control", target: "plot" },
        { key: "hr_text", label: "HR 与 P 值标注", placeholder: "HR = 0.58 (0.44-0.76) p < 0.001", target: "plot" },
      ];
    }
    if (isChart) {
      return [
        { key: "xlabel", label: "横轴标题", placeholder: "输入 X 轴指标名称", target: "plot" },
        { key: "ylabel", label: "纵轴标题", placeholder: "输入 Y 轴指标名称", target: "plot" },
      ];
    }
    if (isMech && curMechMode === "bio_signaling_pathway") {
      return [
        { key: "receptor", label: "膜受体节点", placeholder: "RTK / Receptor", target: "mech" },
        { key: "kinase_1", label: "上游激酶", placeholder: "JAK / RAS Phospho.", target: "mech" },
        { key: "target_gene", label: "核内效应基因", placeholder: "CXCL9 / GZMB", target: "mech" },
      ];
    }
    if (isMech && curMechMode === "clinical_consort_flow") {
      return [
        { key: "assessed", label: "筛查纳入", placeholder: "Assessed (n = 560)", target: "mech" },
        { key: "excluded", label: "排除说明", placeholder: "Excluded (n = 140)", target: "mech" },
        { key: "randomized", label: "随机分组", placeholder: "Randomized 1:1 (n = 420)", target: "mech" },
      ];
    }
    if (isMech && curMechMode === "cs_system_architecture") {
      return [
        { key: "input_a", label: "输入流 A", placeholder: "Visual / Spatial Stream X", target: "mech" },
        { key: "core_title", label: "核心架构标题", placeholder: "Core Sparse Attention", target: "mech" },
        { key: "fusion_block", label: "融合模块", placeholder: "Cross-Modal Sparse Fusion", target: "mech" },
        { key: "head", label: "输出头与指标", placeholder: "AUROC 0.962", target: "mech" },
      ];
    }
    if (isMech && curMechMode === "social_sem_framework") {
      return [
        { key: "x_var", label: "自变量 (X)", placeholder: "Independent (X)", target: "mech" },
        { key: "m_var", label: "中介变量 (M)", placeholder: "Mediator (M)", target: "mech" },
        { key: "y_var", label: "因变量 (Y)", placeholder: "Outcome (Y)", target: "mech" },
        { key: "w_var", label: "调节变量 (W)", placeholder: "Moderator (W)", target: "mech" },
      ];
    }
    return [];
  })();

  const applyParamDraft = async () => {
    if (!primaryAsset || paramFields.length === 0) return;
    const plotPatch: Record<string, unknown> = {};
    const mechPatch: Record<string, unknown> = {};
    for (const f of paramFields) {
      const val = (paramDraft[f.key] ?? "").trim();
      if (!val) continue;
      if (f.target === "plot") plotPatch[f.key] = val;
      else mechPatch[f.key] = val;
    }
    if (Object.keys(plotPatch).length === 0 && Object.keys(mechPatch).length === 0) return;
    await onRefineOrSwitch({
      asset_id: primaryAsset.asset_id,
      plot_data_override: Object.keys(plotPatch).length > 0 ? plotPatch : undefined,
      mech_data_override: Object.keys(mechPatch).length > 0 ? mechPatch : undefined,
    });
  };

  return (
    <aside
      className="figure-workbench-aside"
      style={{
        width: 302,
        background: "#FFFFFF",
        borderLeft: "1px solid #E5E7EB",
        display: "flex",
        flexDirection: "column",
        height: "100%",
        flexShrink: 0,
      }}
    >
      {/* Inspector Header + 4-Tab Switch */}
      <div style={{ padding: "10px 12px 9px", borderBottom: "1px solid #E2E8F0", display: "flex", flexDirection: "column", gap: 8, flexShrink: 0 }}>
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
          <div style={{ display: "flex", alignItems: "center", gap: 7 }}>
            <span style={{ width: 8, height: 8, borderRadius: 99, backgroundColor: accentColor }} />
            <span style={{ fontSize: 12.5, fontWeight: 700, color: "#0F172A" }}>
              {fig ? "图表微调" : "页面微调"}
            </span>
          </div>
          <div style={{ display: "inline-flex", alignItems: "center", gap: 5 }}>
            {fig && (
              <button
                type="button"
                disabled={busy}
                onClick={onRegenerate}
                className="studio-btn-dark"
                style={{ height: 26, padding: "0 9px", fontSize: 11, backgroundColor: accentColor }}
              >
                <RefreshCw size={11} /> 重绘
              </button>
            )}
            {onCloseDrawer && (
              <button
                type="button"
                onClick={onCloseDrawer}
                title="收起右侧微调抽屉"
                aria-label="收起抽屉"
                style={{
                  width: 26,
                  height: 26,
                  borderRadius: 6,
                  border: "1px solid var(--rule-hairline)",
                  background: "#FFFFFF",
                  color: "var(--ink-secondary)",
                  display: "inline-flex",
                  alignItems: "center",
                  justifyContent: "center",
                  cursor: "pointer",
                  padding: 0,
                }}
              >
                <X size={13} />
              </button>
            )}
          </div>
        </div>

        <div className="studio-tab-bar" style={{ gridTemplateColumns: "repeat(5, minmax(0, 1fr))" }}>
          {[
            { id: "v6studio" as const, label: "图表" },
            { id: "washer" as const, label: "洗图" },
            { id: "style" as const, label: "样式" },
            { id: "params" as const, label: "微调" },
            { id: "replace" as const, label: "换图" },
          ].map((tb) => (
            <button
              key={tb.id}
              type="button"
              onClick={() => setActiveTab(tb.id)}
              className={`studio-tab-btn ${activeTab === tb.id ? "active" : ""}`}
              style={{ whiteSpace: "nowrap", fontSize: 11, padding: "0 3px" }}
            >
              {tb.label}
            </button>
          ))}
        </div>
      </div>

      {/* Tab Body */}
      <div style={{ flex: 1, overflowY: "auto", padding: 12, display: "flex", flexDirection: "column", gap: 12 }}>
        {/* Academic Three-Line Table Direct Paste Editor (auto-visible on three_line_table layout) */}
        {slide.layout_id === "three_line_table" && onUpdateSlide && activeTab !== "params" && (
          <ThreeLineTableEditor
            tableData={slide.table_data}
            accentColor={accentColor}
            onChange={(nextTd) => onUpdateSlide({ ...slide, table_data: nextTd })}
          />
        )}

        {(activeTab === "v6studio" || activeTab === "washer") ? (() => {
          const derived = deriveSlideChartContext(slide, discipline, paradigm);
          if (activeTab === "v6studio" && slide.layout_id === "three_line_table" && !fig) {
            return null;
          }
          return (
            <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
              <V6DataAndWasherTabs
                slideKey={`${slide.slide_no}_${fig?.figure_id || "vector"}_${primaryAsset?.preset || ""}_${discipline}_${paradigm}`}
                paletteId={paletteId}
                accentColor={accentColor}
                paradigm={paradigm}
                initialTab={activeTab === "washer" ? "washer" : "charts"}
                hideInnerTabs
                initialChartType={derived.chartType}
                initialHeaders={derived.headers}
                initialRows={derived.rows}
                initialYLabel={derived.ylabel}
                hasActiveSlide={Boolean(fig)}
                layout="compact"
                onApplyChartToSlide={onApplyV6ChartToSlide}
                onApplyWashedToSlide={onApplyV6WashedToSlide}
                onApplyCollageToSlide={onApplyV6CollageToSlide}
              />
              {onOpenPaperFigure && (
                <button
                  type="button"
                  onClick={onOpenPaperFigure}
                  style={{
                    border: "none",
                    background: "transparent",
                    color: "#64748B",
                    fontSize: 11,
                    cursor: "pointer",
                    textAlign: "center",
                    padding: "4px 0 2px",
                  }}
                >
                  打开全屏绘图工坊（拼板 / 多格式导出）→
                </button>
              )}
            </div>
          );
        })() : activeTab === "params" ? (
          <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
            {/* Universal Safe Layout Tuning Knobs (Unlocked for ALL content slides incl. split figures & vector slides) */}
            {slide.slide_type === "content" && onUpdateSlide && (
              <div
                style={{
                  display: "flex",
                  flexDirection: "column",
                  gap: 11,
                  padding: 11,
                  borderRadius: 10,
                  background: "var(--paper-bg)",
                  border: "1px solid var(--rule-hairline)",
                }}
              >
                <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
                  <span style={{ fontSize: 12, fontWeight: 700, color: "var(--ink-primary)" }}>
                    安全微调
                  </span>
                  {(slide.column_ratio || (slide.figure_scale && Math.abs(slide.figure_scale - 1.0) > 0.005) || slide.body_font_pt) && (
                    <button
                      type="button"
                      onClick={() =>
                        onUpdateSlide({
                          ...slide,
                          column_ratio: null,
                          figure_scale: 1.0,
                          body_font_pt: null,
                        })
                      }
                      style={{
                        border: "none",
                        background: "transparent",
                        color: accentColor,
                        fontSize: 11,
                        fontWeight: 600,
                        cursor: "pointer",
                        padding: 0,
                      }}
                    >
                      重置默认
                    </button>
                  )}
                </div>

                {/* 1. Column Width Ratio (50:50 / 60:40 / 65:35) */}
                <div style={{ display: "flex", flexDirection: "column", gap: 5 }}>
                  <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11.5, fontWeight: 600, color: "var(--ink-secondary)" }}>
                    <span>栏宽比例</span>
                    <span className="font-mono" style={{ fontSize: 10.5, color: "var(--ink-muted)" }}>
                      {slide.column_ratio || "默认"}
                    </span>
                  </div>
                  <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 5 }}>
                    {(["50:50", "60:40", "65:35"] as ColumnRatioPreset[]).map((ratio) => {
                      const selected = slide.column_ratio === ratio;
                      return (
                        <button
                          key={ratio}
                          type="button"
                          onClick={() =>
                            onUpdateSlide({
                              ...slide,
                              column_ratio: selected ? null : ratio,
                            })
                          }
                          className="font-mono"
                          style={{
                            height: 29,
                            borderRadius: 6,
                            border: selected ? `1px solid ${accentColor}` : "1px solid var(--rule-hairline)",
                            background: selected ? accentColor : "#FFFFFF",
                            color: selected ? "#FFFFFF" : "var(--ink-primary)",
                            fontSize: 11.5,
                            fontWeight: 600,
                            cursor: "pointer",
                          }}
                        >
                          {ratio}
                        </button>
                      );
                    })}
                  </div>
                </div>

                {/* 2. Hero Figure Scale (85% - 115%) */}
                <label style={{ display: "flex", flexDirection: "column", gap: 4 }}>
                  <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11.5, fontWeight: 600, color: "var(--ink-secondary)" }}>
                    <span>主图缩放</span>
                    <span className="font-mono" style={{ color: accentColor }}>
                      {Math.round((slide.figure_scale ?? 1.0) * 100)}%
                    </span>
                  </div>
                  <input
                    type="range"
                    min={85}
                    max={115}
                    step={5}
                    value={Math.round((slide.figure_scale ?? 1.0) * 100)}
                    onChange={(e) => {
                      const pct = Math.max(85, Math.min(115, Number(e.target.value)));
                      onUpdateSlide({ ...slide, figure_scale: Number((pct / 100).toFixed(2)) });
                    }}
                    style={{ width: "100%", accentColor }}
                  />
                </label>

                {/* 3. Body Font Size (18 - 22 pt, hard floor 18 pt for audit_pptx gate) */}
                <label style={{ display: "flex", flexDirection: "column", gap: 4 }}>
                  <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11.5, fontWeight: 600, color: "var(--ink-secondary)" }}>
                    <span>正文字号</span>
                    <span className="font-mono" style={{ color: accentColor }}>
                      {slide.body_font_pt ? `${slide.body_font_pt} pt` : "默认"}
                    </span>
                  </div>
                  <input
                    type="range"
                    min={18}
                    max={22}
                    step={0.5}
                    value={slide.body_font_pt ?? 18}
                    onChange={(e) => {
                      const pt = Math.max(18, Math.min(22, Number(e.target.value)));
                      onUpdateSlide({ ...slide, body_font_pt: pt });
                    }}
                    style={{ width: "100%", accentColor }}
                  />
                  <div style={{ display: "flex", justifyContent: "space-between", fontSize: 10, color: "var(--ink-muted)" }}>
                    <span>18 pt（门禁下限）</span>
                    <span>22 pt</span>
                  </div>
                </label>
              </div>
            )}

            {slide.layout_id === "three_line_table" && onUpdateSlide && (
              <ThreeLineTableEditor
                tableData={slide.table_data}
                accentColor={accentColor}
                onChange={(nextTd) => onUpdateSlide({ ...slide, table_data: nextTd })}
              />
            )}

            {fig && (is2D || is3D) && (
              <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                <div style={{ fontSize: 11.5, fontWeight: 700, color: "#475569" }}>化合物名称或 SMILES</div>
                <div style={{ display: "flex", gap: 6 }}>
                  <input
                    type="text"
                    placeholder="如 阿司匹林 / 奈玛特韦 / SMILES"
                    value={smilesInput}
                    onChange={(e) => setSmilesInput(e.target.value)}
                    style={{ flex: 1, height: 32, padding: "0 10px", borderRadius: 8, border: "1px solid #CBD5E1", fontSize: 12 }}
                  />
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() =>
                      onRefineOrSwitch({
                        asset_id: primaryAsset?.asset_id,
                        smiles_override: smilesInput || primaryAsset?.smiles || undefined,
                        fixed_bond_length_px: is2D ? bondLen : undefined,
                      })
                    }
                    className="studio-btn-dark"
                  >
                    生成
                  </button>
                </div>
              </div>
            )}

            {fig && primaryAsset && is2D && (
              <label style={{ display: "flex", flexDirection: "column", gap: 4 }}>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11.5, fontWeight: 700, color: "#475569" }}>
                  <span>化学键长</span>
                  <span className="font-mono">{bondLen} px</span>
                </div>
                <input
                  type="range"
                  min={20}
                  max={42}
                  value={bondLen}
                  onChange={(e) => setBondLen(Number(e.target.value))}
                  onMouseUp={() => onRefineOrSwitch({ asset_id: primaryAsset.asset_id, fixed_bond_length_px: bondLen })}
                  style={{ width: "100%", accentColor }}
                />
              </label>
            )}

            {fig && primaryAsset && is3D && (
              <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                <div style={{ fontSize: 11.5, fontWeight: 700, color: "#475569" }}>3D 构象视角预设</div>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 6 }}>
                  {VIEW_PRESETS_3D.map((vp) => {
                    const activeView = curRot[0] === vp.deg[0] && curRot[1] === vp.deg[1];
                    return (
                      <button
                        key={vp.label}
                        type="button"
                        disabled={busy}
                        onClick={() => onRefineOrSwitch({ asset_id: primaryAsset.asset_id, rotation_deg_override: vp.deg })}
                        style={{
                          height: 30,
                          borderRadius: 7,
                          border: activeView ? "1px solid #0F172A" : "1px solid #CBD5E1",
                          background: activeView ? "#0F172A" : "#FFFFFF",
                          color: activeView ? "#FFFFFF" : "#334155",
                          fontSize: 11.5,
                          fontWeight: 600,
                          cursor: "pointer",
                        }}
                      >
                        {vp.label}
                      </button>
                    );
                  })}
                </div>
              </div>
            )}

            {fig && paramFields.length > 0 && (
              <div style={{ display: "flex", flexDirection: "column", gap: 10, paddingTop: 10, borderTop: "1px solid #F1F5F9" }}>
                <div style={{ fontSize: 11.5, fontWeight: 700, color: "#475569" }}>图表 / 节点文本参数</div>
                {paramFields.map((pf) => (
                  <label key={pf.key} style={{ display: "flex", flexDirection: "column", gap: 4 }}>
                    <span style={{ fontSize: 11, color: "#64748B" }}>{pf.label}</span>
                    <input
                      type="text"
                      value={paramDraft[pf.key] ?? ""}
                      onChange={(e) => setParamDraft((prev) => ({ ...prev, [pf.key]: e.target.value }))}
                      placeholder={pf.placeholder}
                      style={{ width: "100%", height: 30, padding: "0 10px", borderRadius: 8, border: "1px solid #CBD5E1", fontSize: 12 }}
                    />
                  </label>
                ))}
                <button
                  type="button"
                  disabled={busy}
                  onClick={applyParamDraft}
                  className="studio-btn-dark"
                  style={{ width: "100%", backgroundColor: accentColor }}
                >
                  更新参数并重绘
                </button>
              </div>
            )}

            {slide.slide_type !== "content" && (
              <div style={{ fontSize: 12, color: "var(--ink-muted)", textAlign: "center", padding: "18px 8px" }}>
                安全微调适用于正文页；封面与章节页请在画布顶部切换版式。
              </div>
            )}
          </div>
        ) : !fig ? (
          <div
            style={{
              padding: "16px 14px",
              borderRadius: 10,
              background: "var(--paper-bg)",
              border: "1px solid var(--rule-hairline)",
              fontSize: 12,
              lineHeight: 1.6,
              color: "var(--ink-secondary)",
            }}
          >
            <div style={{ fontWeight: 700, color: "var(--ink-primary)", marginBottom: 6 }}>
              当前为{slide.layout_id === "three_line_table" ? "原生学术三线表页" : `矢量正文页（${slide.layout_id}）`}
            </div>
            可切换至「微调」调节栏宽与字号，或在「图表/洗图」中绘制并导出图表。
          </div>
        ) : (
        <>
        {/* Live Preview Box (solid white stage prevents checkerboard flash when switching tabs) */}
        <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
          <div
            style={{
              width: "100%",
              height: 158,
              borderRadius: 10,
              background: "#FFFFFF",
              border: "1px solid #E2E8F0",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              overflow: "hidden",
              padding: 8,
            }}
          >
            {activeUrl ? (
              <img key={activeUrl} src={activeUrl} alt="Figure preview" style={{ maxWidth: "100%", maxHeight: "100%", objectFit: "contain" }} />
            ) : (
              <span style={{ fontSize: 12, color: "#94A3B8" }}>暂无配图预览</span>
            )}
          </div>
          {(bundle?.cdxml_url || bundle?.svg_url || bundle?.sdf_url || bundle?.csv_url) && (
            <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
              {bundle.csv_url && <a className="studio-chip font-mono" style={{ textDecoration: "none" }} href={bundle.csv_url} download>.csv</a>}
              {bundle.cdxml_url && <a className="studio-chip font-mono" style={{ textDecoration: "none" }} href={bundle.cdxml_url} download>.cdxml</a>}
              {bundle.svg_url && <a className="studio-chip font-mono" style={{ textDecoration: "none" }} href={bundle.svg_url} download>.svg</a>}
              {bundle.sdf_url && <a className="studio-chip font-mono" style={{ textDecoration: "none" }} href={bundle.sdf_url} download>.sdf</a>}
            </div>
          )}
        </div>

        {/* TAB 1: Style & Engine */}
        {activeTab === "style" && (
          <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
            <div>
              <div style={{ fontSize: 11.5, fontWeight: 700, color: "#475569", marginBottom: 6 }}>配图引擎</div>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 6 }}>
                {modeTabs.map((tab) => (
                  <button
                    key={tab.id}
                    type="button"
                    disabled={busy}
                    onClick={() =>
                      onRefineOrSwitch({
                        archetype_override: tab.id,
                        smiles_override:
                          tab.id === "A05_chemdraw_halo" || tab.id === "A04_cylview_3d"
                            ? smilesInput || primaryAsset?.smiles || undefined
                            : undefined,
                        ...tab.extra,
                      })
                    }
                    style={{
                      height: 32,
                      padding: "0 10px",
                      borderRadius: 8,
                      border: "none",
                      fontSize: 12,
                      fontWeight: 600,
                      cursor: "pointer",
                      background: tab.active ? accentColor : "#F1F5F9",
                      color: tab.active ? "#FFFFFF" : "#334155",
                    }}
                  >
                    {tab.label}
                  </button>
                ))}
              </div>
            </div>

            {primaryAsset && is2D && (
              <div>
                <div style={{ fontSize: 11.5, fontWeight: 700, color: "#475569", marginBottom: 6 }}>2D 结构绘制风格</div>
                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 6 }}>
                  {CHEM_STYLES_2D.map((cs) => {
                    const selected = cur2DStyle === cs.id;
                    return (
                      <button
                        key={cs.id}
                        type="button"
                        disabled={busy}
                        onClick={() => onRefineOrSwitch({ asset_id: primaryAsset.asset_id, chem_style_override: cs.id })}
                        className={`studio-card ${selected ? "active" : ""}`}
                        style={{ padding: "8px 9px", textAlign: "left", display: "flex", alignItems: "center", gap: 8, cursor: "pointer" }}
                      >
                        <span
                          style={{
                            width: 14,
                            height: 22,
                            borderRadius: 4,
                            flexShrink: 0,
                            border: "1px solid rgba(0,0,0,0.08)",
                            background: `linear-gradient(135deg, ${cs.swatchA} 50%, ${cs.swatchB} 50%)`,
                          }}
                        />
                        <span style={{ minWidth: 0 }}>
                          <div style={{ fontSize: 10, color: "#94A3B8", lineHeight: 1.1 }}>{cs.group}</div>
                          <div style={{ fontSize: 11.5, fontWeight: 700, color: "#0F172A", marginTop: 2 }}>{cs.label}</div>
                        </span>
                      </button>
                    );
                  })}
                </div>
              </div>
            )}

            {primaryAsset && is3D && (
              <div>
                <div style={{ fontSize: 11.5, fontWeight: 700, color: "#475569", marginBottom: 6 }}>3D 建模材质风格</div>
                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 6 }}>
                  {STYLES_3D.map((st) => {
                    const selected = cur3DStyle === st.id;
                    return (
                      <button
                        key={st.id}
                        type="button"
                        disabled={busy}
                        onClick={() => onRefineOrSwitch({ asset_id: primaryAsset.asset_id, style_3d_override: st.id })}
                        className={`studio-card ${selected ? "active" : ""}`}
                        style={{ padding: "8px 9px", textAlign: "left", display: "flex", alignItems: "center", gap: 8, cursor: "pointer" }}
                      >
                        <span
                          style={{
                            width: 16,
                            height: 16,
                            borderRadius: 99,
                            flexShrink: 0,
                            border: "1px solid rgba(0,0,0,0.1)",
                            background: `radial-gradient(circle at 30% 30%, ${st.swatchA}, ${st.swatchB})`,
                          }}
                        />
                        <span style={{ minWidth: 0 }}>
                          <div style={{ fontSize: 10, color: "#94A3B8", lineHeight: 1.1 }}>{st.group}</div>
                          <div style={{ fontSize: 11.5, fontWeight: 700, color: "#0F172A", marginTop: 2 }}>{st.label}</div>
                        </span>
                      </button>
                    );
                  })}
                </div>
              </div>
            )}

            {primaryAsset && isChart && (
              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                <div style={{ fontSize: 11.5, fontWeight: 700, color: "#475569" }}>当前学科定量模板</div>
                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 6 }}>
                  {(activeOrigin.length ? activeOrigin : originPresets).map((op) => {
                    const selected = curPreset === op.id;
                    return (
                      <button
                        key={op.id}
                        type="button"
                        disabled={busy}
                        onClick={() => onRefineOrSwitch({ asset_id: primaryAsset.asset_id, origin_preset: op.id })}
                        className={`studio-card ${selected ? "active" : ""}`}
                        style={{ padding: "8px 9px", textAlign: "left", cursor: "pointer" }}
                      >
                        <div style={{ fontSize: 10, color: "#94A3B8" }}>{op.group}</div>
                        <div style={{ fontSize: 11.5, fontWeight: 700, color: "#0F172A", marginTop: 2 }}>{op.label}</div>
                      </button>
                    );
                  })}
                </div>
                {otherOrigin.length > 0 && (
                  <details style={{ borderRadius: 8, border: "1px solid #E2E8F0", background: "#F8FAFC", padding: "7px 10px" }}>
                    <summary style={{ fontSize: 11, fontWeight: 600, color: "#475569", cursor: "pointer" }}>
                      展开其他学科定量图 ({otherOrigin.length})
                    </summary>
                    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 6, marginTop: 8 }}>
                      {otherOrigin.map((op) => (
                        <button
                          key={op.id}
                          type="button"
                          disabled={busy}
                          onClick={() => onRefineOrSwitch({ asset_id: primaryAsset.asset_id, origin_preset: op.id })}
                          className={`studio-card ${curPreset === op.id ? "active" : ""}`}
                          style={{ padding: "6px 8px", textAlign: "left", fontSize: 11, fontWeight: 600, color: "#1E293B", cursor: "pointer" }}
                        >
                          {op.label}
                        </button>
                      ))}
                    </div>
                  </details>
                )}
              </div>
            )}

            {primaryAsset && isMech && (
              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                <div style={{ fontSize: 11.5, fontWeight: 700, color: "#475569" }}>当前学科机制 / 路线模板</div>
                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 6 }}>
                  {(activeMech.length ? activeMech : mechModes).map((mm) => {
                    const selected = curMechMode === mm.id;
                    return (
                      <button
                        key={mm.id}
                        type="button"
                        disabled={busy}
                        onClick={() => onRefineOrSwitch({ asset_id: primaryAsset.asset_id, mech_mode_override: mm.id })}
                        className={`studio-card ${selected ? "active" : ""}`}
                        style={{ padding: "8px 9px", textAlign: "left", cursor: "pointer" }}
                      >
                        <div style={{ fontSize: 10, color: "#94A3B8" }}>{mm.group}</div>
                        <div style={{ fontSize: 11.5, fontWeight: 700, color: "#0F172A", marginTop: 2 }}>{mm.label}</div>
                      </button>
                    );
                  })}
                </div>
                {otherMech.length > 0 && (
                  <details style={{ borderRadius: 8, border: "1px solid #E2E8F0", background: "#F8FAFC", padding: "7px 10px" }}>
                    <summary style={{ fontSize: 11, fontWeight: 600, color: "#475569", cursor: "pointer" }}>
                      展开其他学科路线模板 ({otherMech.length})
                    </summary>
                    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 6, marginTop: 8 }}>
                      {otherMech.map((mm) => (
                        <button
                          key={mm.id}
                          type="button"
                          disabled={busy}
                          onClick={() => onRefineOrSwitch({ asset_id: primaryAsset.asset_id, mech_mode_override: mm.id })}
                          className={`studio-card ${curMechMode === mm.id ? "active" : ""}`}
                          style={{ padding: "6px 8px", textAlign: "left", fontSize: 11, fontWeight: 600, color: "#1E293B", cursor: "pointer" }}
                        >
                          {mm.label}
                        </button>
                      ))}
                    </div>
                  </details>
                )}
              </div>
            )}
          </div>
        )}

        {/* TAB 3: Replace Image & Literature Splitter */}
        {activeTab === "replace" && (
          <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            <input
              ref={uploadRef}
              type="file"
              accept="image/*"
              style={{ display: "none" }}
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f && primaryAsset) onUploadReplacement(f, primaryAsset.asset_id);
                e.currentTarget.value = "";
              }}
            />

            <button
              type="button"
              disabled={busy || !primaryAsset}
              onClick={() => uploadRef.current?.click()}
              style={{
                width: "100%",
                padding: 12,
                borderRadius: 10,
                border: "1px dashed #CBD5E1",
                background: "#F8FAFC",
                textAlign: "left",
                display: "flex",
                alignItems: "center",
                gap: 12,
                cursor: "pointer",
              }}
            >
              <div
                style={{
                  width: 34,
                  height: 34,
                  borderRadius: 8,
                  background: "#FFFFFF",
                  border: "1px solid #E2E8F0",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  flexShrink: 0,
                }}
              >
                <Upload size={16} color="#334155" />
              </div>
              <div>
                <div style={{ fontSize: 12, fontWeight: 700, color: "#0F172A" }}>上传替换本页高清图片</div>
                <div style={{ fontSize: 11, color: "#64748B", marginTop: 2 }}>支持 PNG / JPG，直接嵌入可编辑 PPTX 图框</div>
              </div>
            </button>

            {onOpenLiteratureSplitter && (
              <button
                type="button"
                disabled={busy}
                onClick={onOpenLiteratureSplitter}
                className="studio-card"
                style={{ width: "100%", padding: 12, textAlign: "left", display: "flex", alignItems: "center", gap: 12, cursor: "pointer" }}
              >
                <div
                  style={{
                    width: 34,
                    height: 34,
                    borderRadius: 8,
                    background: "#0F172A",
                    color: "#FFFFFF",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    flexShrink: 0,
                  }}
                >
                  <Scissors size={16} />
                </div>
                  <div>
                    <div style={{ fontSize: 12, fontWeight: 700, color: "#0F172A" }}>从论文 PDF / 原图拆分子图</div>
                    <div style={{ fontSize: 11, color: "#64748B", marginTop: 2 }}>智能切分多 Panel 文献图并填充至当前插槽</div>
                  </div>
                </button>
              )}

              {onOpenPaperFigure && (
                <button
                  type="button"
                  disabled={busy}
                  onClick={onOpenPaperFigure}
                  className="studio-card"
                  style={{ width: "100%", padding: 12, textAlign: "left", display: "flex", alignItems: "center", gap: 12, cursor: "pointer", borderColor: `${accentColor}40` }}
                >
                  <div
                    style={{
                      width: 34,
                      height: 34,
                      borderRadius: 8,
                      background: accentColor,
                      color: "#FFFFFF",
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                      flexShrink: 0,
                    }}
                  >
                    <FlaskConical size={16} />
                  </div>
                  <div>
                    <div style={{ fontSize: 12, fontWeight: 700, color: "#0F172A" }}>根据论文生成发表级配图 (Pro)</div>
                    <div style={{ fontSize: 11, color: "#64748B", marginTop: 2 }}>生成机理图 / 600 DPI 统计图 / 3D 图形摘要并插页</div>
                  </div>
                </button>
              )}
          </div>
        )}
        </>
        )}
      </div>
    </aside>
  );
};
