/**
 * Academic Studio v6.2 — 4-Tab Live-Linked Data Studio (24 Charts + Free Recolor + 3 Sig Modes)
 * + Deep Figure Washer Pro + Multi-Panel Scientific Collage (1x2 / 2x1 / 2x2) + Multi-Format Export.
 */

import React, { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { Download, Loader2, Maximize2, Plus, RefreshCw, RotateCcw, ShieldCheck, Sparkles, Table, Trash2, Upload, Wand2, X } from "lucide-react";
import { StudioSelect } from "./StudioSelect";
import {
  downloadSingleFigureExport,
  parseTableV6,
  reconstructChartV6,
  renderChartV6,
  washFigureProV6,
} from "../api/v6Client";
import type {
  V6ChartCatalogItem,
  V6ChartPurpose,
  V6ChartRenderResult,
  V6OverlayTextbox,
  V6SigMode,
  V6StatsReport,
  V6WasherResult,
} from "../api/v6Client";
import type { ParadigmId } from "../utils/draftStorage";
import { addToCollageTray } from "../utils/collageTray";
import { recordResearchMilestone } from "../utils/researchCompanion";
import { V6CollagePanel } from "./V6CollagePanel";
import type { V6CollageApplyPayload } from "./V6CollagePanel";

export type { V6CollageApplyPayload };

export interface V6DataSyncPayload {
  pngRelPath: string;
  pngUrl: string;
  chartType: string;
  headers: string[];
  rows: string[][];
  stats: V6StatsReport;
  nativeChartMode: boolean;
}

export interface V6WasherApplyPayload {
  washedRelPath: string;
  afterUrl: string;
  overlays: V6OverlayTextbox[];
  scalebarProtected: boolean;
}

interface V6DataAndWasherTabsProps {
  slideKey?: string;
  paletteId: string;
  accentColor: string;
  paradigm: ParadigmId;
  initialChartType?: string;
  initialHeaders?: string[];
  initialRows?: string[][];
  initialYLabel?: string;
  initialTab?: "charts" | "washer" | "collage" | "export";
  initialWasherRelPath?: string;
  hasActiveSlide: boolean;
  layout?: "compact" | "wide";
  hideInnerTabs?: boolean;
  onApplyChartToSlide?: (payload: V6DataSyncPayload) => Promise<void>;
  onApplyWashedToSlide?: (payload: V6WasherApplyPayload) => Promise<void>;
  onApplyCollageToSlide?: (payload: V6CollageApplyPayload) => Promise<void>;
}

const MAX_TABLE_BYTES = 5 * 1024 * 1024;
const MAX_IMAGE_BYTES = 10 * 1024 * 1024;
const CHART_PREVIEW_CACHE = new Map<string, V6ChartRenderResult>();

const QUICK_CHART_PALETTES: Array<{ id: string; label: string }> = [
  { id: "nature_editorial", label: "默认阶梯色" },
  { id: "global", label: "跟随模板色" },
  { id: "nature", label: "Nature" },
  { id: "science", label: "Science" },
  { id: "lancet", label: "Lancet" },
  { id: "cell", label: "Cell" },
  { id: "morandi_blue", label: "蓝灰阶" },
  { id: "morandi_warm", label: "暖棕阶" },
  { id: "blue_red", label: "蓝红对比" },
];

const SIG_MODE_OPTIONS: Array<{ id: V6SigMode; label: string; title: string }> = [
  { id: "cld", label: "字母 a/b", title: "柱顶紧凑字母标记 (CLD: a, b, c, d)" },
  { id: "stars", label: "星号 *", title: "经典星号括号模式 (*, **, ***)" },
  { id: "exact_p", label: "精确 P 值", title: "斜体精确 P 值标注 (P < 0.001 / P = 0.003)" },
];

function makeChartCacheKey(
  chartType: string,
  headers: string[],
  rows: string[][],
  paletteId: string,
  colorPreset: string,
  customColors: string[],
  sigMode: V6SigMode,
  title: string,
  ylabel: string,
  nativeChartMode: boolean,
): string {
  return JSON.stringify([chartType, headers, rows, paletteId, colorPreset, customColors, sigMode, title, ylabel, nativeChartMode]);
}

function stripStatsMethodPrefix(method: string, summary: string): string {
  let body = (summary || "").trim();
  const m = (method || "").trim();
  if (m && body.toLowerCase().startsWith(m.toLowerCase())) {
    body = body.slice(m.length).replace(/^[\s:：]+/, "").trim();
  }
  body = body.replace(/^(?:Welch's\s*t|Student's\s*t|One-way\s*ANOVA|Kruskal-Wallis|Mann-Whitney)[^:：]*[:：]\s*/i, "").trim();
  return body || summary;
}

const DEFAULT_HEADERS = ["Group", "Performance (%)"];
const DEFAULT_ROWS = [
  ["Control", "32.4 ± 3.8"],
  ["Method A", "54.6 ± 4.2"],
  ["Method B", "73.8 ± 3.5"],
  ["Ours", "91.5 ± 2.4"],
];

export const V6DataAndWasherTabs: React.FC<V6DataAndWasherTabsProps> = ({
  slideKey = "standalone",
  paletteId,
  accentColor,
  paradigm,
  initialChartType,
  initialHeaders,
  initialRows,
  initialYLabel = "",
  initialTab = "charts",
  initialWasherRelPath,
  hasActiveSlide,
  layout = "compact",
  hideInnerTabs = false,
  onApplyChartToSlide,
  onApplyWashedToSlide,
  onApplyCollageToSlide,
}) => {
  const [tab, setTab] = useState<"charts" | "washer" | "collage" | "export">(initialTab);

  // Tab 1: Data Studio & 24 Charts + v6.3 Stepped Nature Hierarchy + CLD Default + Crisp Wide SVG
  const [headers, setHeaders] = useState<string[]>(initialHeaders?.length ? initialHeaders : DEFAULT_HEADERS);
  const [rows, setRows] = useState<string[][]>(initialRows?.length ? initialRows : DEFAULT_ROWS);
  const [pasteBox, setPasteBox] = useState("");
  const [chartType, setChartType] = useState(initialChartType || "bar_swarm_sig");
  const [chartTitle, setChartTitle] = useState("");
  const [colorPreset, setColorPreset] = useState<string>(layout === "compact" ? "global" : "nature_editorial");
  const [customColors, setCustomColors] = useState<string[]>([]);
  const [sigMode, setSigMode] = useState<V6SigMode>("cld");
  const [nativeChartMode, setNativeChartMode] = useState(false);
  const [activePurpose, setActivePurpose] = useState("group_compare");
  const [purposes, setPurposes] = useState<V6ChartPurpose[]>([]);
  const [catalog, setCatalog] = useState<V6ChartCatalogItem[]>([]);
  const [chartRes, setChartRes] = useState<V6ChartRenderResult | null>(null);
  const [chartBusy, setChartBusy] = useState(false);
  const [chartErr, setChartErr] = useState<string | null>(null);
  const [wideTableOpen, setWideTableOpen] = useState(false);
  const tableFileRef = useRef<HTMLInputElement | null>(null);
  const colorDebounceRef = useRef<number | null>(null);
  const renderAbortRef = useRef<AbortController | null>(null);
  const renderReqIdRef = useRef<number>(0);

  // Tab 2: Deep Washer Pro & Reconstructor
  const [washFile, setWashFile] = useState<File | null>(null);
  const [washRelPath, setWashRelPath] = useState(initialWasherRelPath || "");
  const [scalebarLabel, setScalebarLabel] = useState("20 µm");
  const [protectScalebar, setProtectScalebar] = useState(true);
  const [fluorescenceEnhance, setFluorescenceEnhance] = useState(paradigm === "life_med");
  const [bleachWhiteBg, setBleachWhiteBg] = useState(paradigm !== "life_med");
  const [washRes, setWashRes] = useState<V6WasherResult | null>(null);
  const [overlays, setOverlays] = useState<V6OverlayTextbox[]>([]);
  const [sliderPct, setSliderPct] = useState(50);
  const [washBusy, setWashBusy] = useState(false);
  const [washErr, setWashErr] = useState<string | null>(null);
  const washFileRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    setTab(initialTab);
  }, [initialTab]);

  const initialDataSig = JSON.stringify([initialHeaders || null, initialRows || null]);

  // Sync slide-bound chart type, active purpose pill & table whenever user switches slides in workspace
  useEffect(() => {
    const nextH = initialHeaders?.length ? initialHeaders : DEFAULT_HEADERS;
    const nextR = initialRows?.length ? initialRows : DEFAULT_ROWS;
    const nextChart = initialChartType || "bar_swarm_sig";
    setHeaders(nextH);
    setRows(nextR);
    setChartType(nextChart);
    if (["line_error_band", "dual_y_axis", "dose_response_4pl", "regression_ci", "parallel_trends", "stacked_area"].includes(nextChart)) {
      setActivePurpose("trend_fit");
    } else if (["heatmap_corr", "bubble_matrix", "radar_chart", "pareto_scatter", "confusion_matrix", "roc_auc", "coef_forest"].includes(nextChart)) {
      setActivePurpose("multi_matrix");
    } else if (["ridgeline_plot", "histogram_kde", "donut_journal"].includes(nextChart)) {
      setActivePurpose("distribution");
    } else {
      setActivePurpose("group_compare");
    }
    void runRenderChart(nextChart, nextH, nextR, paletteId, false, false);
    return () => {
      renderAbortRef.current?.abort();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [slideKey, paletteId, initialChartType, initialYLabel, initialDataSig]);

  useEffect(() => {
    if (initialWasherRelPath) setWashRelPath(initialWasherRelPath);
  }, [initialWasherRelPath]);

  // Cached chart renderer: skips backend roundtrip when chart parameters are unchanged!
  const runRenderChart = async (
    nextChartType = chartType,
    nextHeaders = headers,
    nextRows = rows,
    nextPalette = paletteId,
    autoSyncSlide = false,
    forceRefresh = false,
    opts?: {
      colorPreset?: string;
      customColors?: string[];
      sigMode?: V6SigMode;
      dpi?: number;
    },
  ) => {
    const effPreset = opts?.colorPreset ?? colorPreset;
    const effCustom = opts?.customColors ?? customColors;
    const effSig = opts?.sigMode ?? sigMode;
    const effDpi = opts?.dpi ?? 180;
    const effYLabel = initialYLabel || "";

    const cacheKey = makeChartCacheKey(
      nextChartType,
      nextHeaders,
      nextRows,
      nextPalette,
      effPreset,
      effCustom,
      effSig,
      chartTitle,
      effYLabel,
      nativeChartMode,
    );
    if (!forceRefresh && CHART_PREVIEW_CACHE.has(cacheKey)) {
      const cached = CHART_PREVIEW_CACHE.get(cacheKey)!;
      setChartRes(cached);
      setPurposes(cached.recommendation.purposes || []);
      setCatalog(cached.recommendation.charts || []);
      setChartErr(null);
      setChartBusy(false);
      const cachedName =
        cached.recommendation.charts.find((c) => c.id === nextChartType)?.name || nextChartType;
      addToCollageTray({
        label: chartTitle.trim() || cachedName,
        relPath: cached.png_rel_path,
        url: cached.urls.svg || cached.urls.png,
        fallbackUrl: cached.urls.png,
        source: "chart",
      });
      if (autoSyncSlide && hasActiveSlide && onApplyChartToSlide) {
        await onApplyChartToSlide({
          pngRelPath: cached.png_rel_path,
          pngUrl: cached.urls.png,
          chartType: nextChartType,
          headers: nextHeaders,
          rows: nextRows,
          stats: cached.stats,
          nativeChartMode,
        });
      }
      return;
    }

    renderAbortRef.current?.abort();
    const ctrl = new AbortController();
    renderAbortRef.current = ctrl;
    const reqId = ++renderReqIdRef.current;

    setChartBusy(true);
    setChartErr(null);
    try {
      const res = await renderChartV6(
        {
          chart_type: nextChartType,
          headers: nextHeaders,
          rows: nextRows,
          palette_id: nextPalette,
          color_preset: effPreset,
          custom_colors: effCustom.length ? effCustom : undefined,
          sig_mode: effSig,
          title: chartTitle,
          ylabel: effYLabel,
          width_in: 6.4,
          height_in: 3.8,
          native_chart_mode: nativeChartMode,
          dpi: effDpi,
        },
        ctrl.signal,
      );
      if (ctrl.signal.aborted || reqId !== renderReqIdRef.current) return;
      if (CHART_PREVIEW_CACHE.size > 60) {
        const firstKey = CHART_PREVIEW_CACHE.keys().next().value;
        if (firstKey) CHART_PREVIEW_CACHE.delete(firstKey);
      }
      CHART_PREVIEW_CACHE.set(cacheKey, res);
      setChartRes(res);
      setPurposes(res.recommendation.purposes || []);
      setCatalog(res.recommendation.charts || []);
      const chartMetaName =
        res.recommendation.charts.find((c) => c.id === nextChartType)?.name || nextChartType;
      addToCollageTray({
        label: chartTitle.trim() || chartMetaName,
        relPath: res.png_rel_path,
        url: res.urls.svg || res.urls.png,
        fallbackUrl: res.urls.png,
        source: "chart",
      });
      if (autoSyncSlide && hasActiveSlide && onApplyChartToSlide) {
        await onApplyChartToSlide({
          pngRelPath: res.png_rel_path,
          pngUrl: res.urls.png,
          chartType: nextChartType,
          headers: nextHeaders,
          rows: nextRows,
          stats: res.stats,
          nativeChartMode,
        });
      }
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") {
        if (!ctrl.signal.aborted && reqId === renderReqIdRef.current) {
          setChartErr("绘图响应超时，请点击重试。");
        }
        return;
      }
      if (err instanceof Error && err.name === "AbortError") {
        if (!ctrl.signal.aborted && reqId === renderReqIdRef.current) {
          setChartErr("绘图响应超时，请点击重试。");
        }
        return;
      }
      if (reqId === renderReqIdRef.current) {
        setChartErr(err instanceof Error ? err.message : String(err));
      }
    } finally {
      if (reqId === renderReqIdRef.current) {
        setChartBusy(false);
      }
    }
  };

  const handleChangeColorPreset = (nextPreset: string) => {
    setColorPreset(nextPreset);
    setCustomColors([]);
    void runRenderChart(chartType, headers, rows, paletteId, false, false, {
      colorPreset: nextPreset,
      customColors: [],
      sigMode,
    });
  };

  const handlePickSwatchColor = (idx: number, hexVal: string) => {
    const baseColors =
      customColors.length > 0
        ? [...customColors]
        : [...(chartRes?.active_colors || [])];
    while (baseColors.length <= idx) {
      baseColors.push(hexVal);
    }
    baseColors[idx] = hexVal.toUpperCase();
    setCustomColors(baseColors);
    if (colorDebounceRef.current) window.clearTimeout(colorDebounceRef.current);
    colorDebounceRef.current = window.setTimeout(() => {
      void runRenderChart(chartType, headers, rows, paletteId, false, false, {
        colorPreset,
        customColors: baseColors,
        sigMode,
      });
    }, 180);
  };

  const handleResetCustomColors = () => {
    setCustomColors([]);
    void runRenderChart(chartType, headers, rows, paletteId, false, false, {
      colorPreset,
      customColors: [],
      sigMode,
    });
  };

  const handleChangeSigMode = (nextMode: V6SigMode) => {
    setSigMode(nextMode);
    void runRenderChart(chartType, headers, rows, paletteId, false, false, {
      colorPreset,
      customColors,
      sigMode: nextMode,
    });
  };

  const handleUploadTable = async (file: File) => {
    if (file.size > MAX_TABLE_BYTES) {
      setChartErr("数据表格超过 5 MB 上限：文件较大，建议截取核心实验数据表上传。");
      return;
    }
    setChartBusy(true);
    setChartErr(null);
    try {
      const fd = new FormData();
      fd.append("file", file);
      const parsed = await parseTableV6(fd);
      if (parsed.table.headers.length && parsed.table.rows.length) {
        setHeaders(parsed.table.headers);
        setRows(parsed.table.rows);
        const best = parsed.recommendation.default_chart || "bar_swarm_sig";
        setChartType(best);
        await runRenderChart(best, parsed.table.headers, parsed.table.rows, paletteId, false);
      }
    } catch (err) {
      setChartErr(String(err));
    } finally {
      setChartBusy(false);
    }
  };

  const handleParsePaste = async () => {
    if (!pasteBox.trim()) return;
    setChartBusy(true);
    setChartErr(null);
    try {
      const fd = new FormData();
      fd.append("pasted_text", pasteBox.trim());
      const parsed = await parseTableV6(fd);
      if (parsed.table.headers.length && parsed.table.rows.length) {
        setHeaders(parsed.table.headers);
        setRows(parsed.table.rows);
        setPasteBox("");
        const best = parsed.recommendation.default_chart || "bar_swarm_sig";
        setChartType(best);
        await runRenderChart(best, parsed.table.headers, parsed.table.rows, paletteId, false);
      }
    } catch (err) {
      setChartErr(String(err));
    } finally {
      setChartBusy(false);
    }
  };

  const handleCellChange = (rIdx: number, cIdx: number, val: string) => {
    setRows((prev) => prev.map((r, i) => (i === rIdx ? r.map((c, j) => (j === cIdx ? val : c)) : r)));
  };

  const handleRunWash = async () => {
    if (!washFile && !washRelPath) {
      setWashErr("请先上传待清洗的文献原图或电镜/荧光显微图。");
      return;
    }
    setWashBusy(true);
    setWashErr(null);
    try {
      const fd = new FormData();
      if (washFile) fd.append("file", washFile);
      if (washRelPath) fd.append("source_rel_path", washRelPath);
      fd.append("paradigm", paradigm);
      fd.append("scalebar_label", scalebarLabel);
      fd.append("protect_scalebar", String(protectScalebar));
      fd.append("fluorescence_enhance", String(fluorescenceEnhance));
      fd.append("bleach_white_bg", String(bleachWhiteBg));
      fd.append("upscale_factor", "2");
      if (overlays.length > 0) {
        fd.append("overlays_json", JSON.stringify(overlays));
      }
      const res = await washFigureProV6(fd);
      setWashRes(res);
      setOverlays(res.overlay_textboxes || []);
      recordResearchMilestone("wash", washFile ? washFile.name.slice(0, 18) : "暗底荧光洗图", {
        previewUrl: res.after_url || undefined,
        fileUrl: res.after_url || undefined,
      });
      addToCollageTray({
        label: washFile ? `洗图·${washFile.name.slice(0, 14)}` : "高清洗图结果",
        relPath: res.washed_rel_path,
        url: res.after_url,
        source: "washer",
      });
    } catch (err) {
      setWashErr(err instanceof Error ? err.message : String(err));
    } finally {
      setWashBusy(false);
    }
  };

  const handleReconstructToCharts = async () => {
    if (!washFile && !washRelPath) {
      setWashErr("请先上传需要反演数据的柱状/折线图表。");
      return;
    }
    setWashBusy(true);
    setWashErr(null);
    try {
      const fd = new FormData();
      if (washFile) fd.append("file", washFile);
      if (washRelPath) fd.append("source_rel_path", washRelPath);
      fd.append("y_min", "0");
      fd.append("y_max", "100");
      const rec = await reconstructChartV6(fd);
      setHeaders(rec.headers);
      setRows(rec.rows);
      const nextChart = rec.suggested_chart || "bar_swarm_sig";
      setChartType(nextChart);
      setTab("charts");
      await runRenderChart(nextChart, rec.headers, rec.rows, paletteId, false);
    } catch (err) {
      setWashErr(err instanceof Error ? err.message : String(err));
    } finally {
      setWashBusy(false);
    }
  };

  const filteredCatalog = catalog.filter((c) => c.purpose === activePurpose);
  const displaySwatches =
    customColors.length > 0 ? customColors : chartRes?.active_colors || [];
  const swatchLabels = chartRes?.color_labels || [];

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
      {/* 4-Tab Real-Time Switcher (hidden inside compact workspace drawer to avoid nested 2-layer tabs) */}
      {!hideInnerTabs && (
      <div
        className="mobile-2col-grid"
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(4, minmax(0, 1fr))",
          gap: 3,
          padding: 3,
          background: "var(--paper-bg)",
          border: "1px solid var(--rule-hairline)",
          borderRadius: 8,
        }}
      >
        {[
          { id: "charts" as const, label: "① 图表" },
          { id: "washer" as const, label: "② 洗图" },
          { id: "collage" as const, label: "③ 拼板" },
          { id: "export" as const, label: "④ 导出" },
        ].map((t) => {
          const active = tab === t.id;
          return (
            <button
              key={t.id}
              type="button"
              onClick={() => setTab(t.id)}
              style={{
                padding: "6px 3px",
                fontSize: 10.8,
                fontWeight: active ? 700 : 500,
                borderRadius: 6,
                border: active ? `1px solid ${accentColor}` : "1px solid transparent",
                background: active ? "#FFFFFF" : "transparent",
                color: active ? accentColor : "var(--ink-secondary)",
                cursor: "pointer",
                whiteSpace: "nowrap",
              }}
            >
              {t.label}
            </button>
          );
        })}
      </div>
      )}

      {/* TAB 1: Data Table & 24 Publication Chart Morphologies */}
      {tab === "charts" && (
        <div style={{ display: "flex", flexDirection: "column", gap: 9 }}>
          {/* Minimalist Per-Chart Free Recoloring Bar + 3-Mode Significance Switch */}
          <div
            style={{
              background: "#FFFFFF",
              border: "1px solid var(--rule-hairline)",
              borderRadius: 9,
              padding: "7px 9px",
              display: "flex",
              flexDirection: "column",
              gap: 6,
            }}
          >
            {/* Row 1: Quick Academic Palette Dropdown + Per-Group/Series Interactive Color Dots */}
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 6, flexWrap: "wrap" }}>
              <div style={{ display: "inline-flex", alignItems: "center", gap: 5 }}>
                <span style={{ fontSize: 10.5, fontWeight: 600, color: "var(--ink-muted)", whiteSpace: "nowrap" }}>
                  单图换色
                </span>
                <StudioSelect
                  value={colorPreset}
                  onChange={(val) => handleChangeColorPreset(val)}
                  options={QUICK_CHART_PALETTES.map((qp) => ({ value: qp.id, label: qp.label }))}
                  ariaLabel="快捷学术色板"
                  style={{ height: 26, fontSize: 11, minWidth: 112 }}
                />
              </div>

              <div style={{ display: "inline-flex", alignItems: "center", gap: 5, flexWrap: "wrap" }}>
                {displaySwatches.slice(0, 6).map((hex, idx) => (
                  <label
                    key={`${idx}-${swatchLabels[idx] || idx}`}
                    title={`点击修改「${swatchLabels[idx] || `分组 ${idx + 1}`}」颜色 (${hex})`}
                    style={{
                      width: 18,
                      height: 18,
                      borderRadius: "50%",
                      background: hex,
                      border: "1.5px solid rgba(15, 23, 42, 0.22)",
                      boxShadow: "inset 0 0 0 1.5px rgba(255,255,255,0.65)",
                      cursor: "pointer",
                      display: "inline-block",
                      position: "relative",
                      flexShrink: 0,
                    }}
                  >
                    <input
                      type="color"
                      value={/^#[0-9A-Fa-f]{6}$/.test(hex) ? hex : "#2E475D"}
                      onChange={(e) => handlePickSwatchColor(idx, e.target.value)}
                      style={{
                        position: "absolute",
                        inset: 0,
                        opacity: 0,
                        width: "100%",
                        height: "100%",
                        cursor: "pointer",
                        padding: 0,
                        border: "none",
                      }}
                    />
                  </label>
                ))}
                {customColors.length > 0 && (
                  <button
                    type="button"
                    onClick={handleResetCustomColors}
                    title="还原当前色板默认配色"
                    style={{
                      height: 20,
                      padding: "0 5px",
                      borderRadius: 5,
                      border: "1px solid var(--rule-hairline)",
                      background: "var(--paper-bg)",
                      color: "var(--ink-secondary)",
                      fontSize: 10,
                      cursor: "pointer",
                      display: "inline-flex",
                      alignItems: "center",
                      gap: 2,
                    }}
                  >
                    <RotateCcw size={10} /> 还原
                  </button>
                )}
              </div>
            </div>

            {/* Row 2: 3-Mode Top-Journal Statistical Significance Toggle */}
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 6, flexWrap: "wrap" }}>
              <span style={{ fontSize: 10.5, fontWeight: 600, color: "var(--ink-muted)", whiteSpace: "nowrap" }}>
                显著性标注
              </span>
              <div
                style={{
                  display: "grid",
                  gridTemplateColumns: "repeat(3, 1fr)",
                  gap: 2,
                  padding: 2,
                  borderRadius: 6,
                  background: "var(--paper-bg)",
                  border: "1px solid var(--rule-hairline)",
                  flex: layout === "compact" ? 1 : "0 0 auto",
                }}
              >
                {SIG_MODE_OPTIONS.map((opt) => {
                  const active = sigMode === opt.id;
                  return (
                    <button
                      key={opt.id}
                      type="button"
                      title={opt.title}
                      onClick={() => handleChangeSigMode(opt.id)}
                      style={{
                        padding: "3px 8px",
                        borderRadius: 4,
                        border: "none",
                        fontSize: 10.5,
                        fontWeight: active ? 700 : 500,
                        background: active ? "#FFFFFF" : "transparent",
                        color: active ? accentColor : "var(--ink-secondary)",
                        boxShadow: active ? "0 1px 2px rgba(15,23,42,0.06)" : "none",
                        cursor: "pointer",
                        whiteSpace: "nowrap",
                      }}
                    >
                      {opt.label}
                    </button>
                  );
                })}
              </div>
            </div>
          </div>

          {/* Live Chart Preview Card — Crisp Wide Vector Container with extra bottom breathing room */}
          <div style={{ background: "#FFFFFF", border: "1px solid var(--rule-hairline)", borderRadius: 10, padding: layout === "wide" ? "10px 14px 14px" : "8px 8px 12px" }}>
            <div
              style={{
                width: "100%",
                maxWidth: layout === "wide" ? 560 : 480,
                height: layout === "wide" ? 242 : 186,
                margin: "0 auto",
                padding: "4px 4px 6px",
                background: "#FFFFFF",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                position: "relative",
              }}
            >
              {chartRes?.urls?.svg || chartRes?.urls?.png ? (
                <>
                  <img
                    src={chartRes.urls.svg || chartRes.urls.png}
                    alt={chartType}
                    onError={(ev) => {
                      const img = ev.currentTarget;
                      if (chartRes.urls.png && img.src !== chartRes.urls.png && !img.dataset.retried) {
                        img.dataset.retried = "1";
                        img.src = chartRes.urls.png;
                      }
                    }}
                    style={{ width: "100%", height: "100%", objectFit: "contain", display: "block" }}
                  />
                  {chartBusy && (
                    <div
                      style={{
                        position: "absolute",
                        inset: 0,
                        background: "rgba(255,255,255,0.72)",
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "center",
                      }}
                    >
                      <span
                        style={{
                          display: "inline-flex",
                          alignItems: "center",
                          gap: 6,
                          padding: "5px 11px",
                          borderRadius: 999,
                          background: "#FFFFFF",
                          border: "1px solid #E5E7EB",
                          boxShadow: "0 2px 8px rgba(15,23,42,0.08)",
                          fontSize: 12,
                          color: "#111827",
                          fontWeight: 500,
                        }}
                      >
                        <Loader2 size={13} className="spin" color="#0F0F0F" />
                        <span>更新中…</span>
                      </span>
                    </div>
                  )}
                </>
              ) : chartBusy ? (
                <div style={{ display: "inline-flex", alignItems: "center", gap: 8, fontSize: 12.5, color: "#4A4A46" }}>
                  <Loader2 size={15} className="spin" color="#0F0F0F" />
                  <span>正在绘图…</span>
                </div>
              ) : chartErr ? (
                <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 8, padding: 12, textAlign: "center" }}>
                  <span style={{ fontSize: 12, color: "#B91C1C" }}>{chartErr}</span>
                  <button
                    type="button"
                    className="studio-btn-dark"
                    style={{ height: 28, padding: "0 12px", fontSize: 11.5 }}
                    onClick={() => void runRenderChart(chartType, headers, rows, paletteId, false, true)}
                  >
                    <RefreshCw size={11} /> 重试绘图
                  </button>
                </div>
              ) : (
                <button
                  type="button"
                  className="studio-btn-ghost"
                  style={{ height: 30, padding: "0 14px", fontSize: 12 }}
                  onClick={() => void runRenderChart(chartType, headers, rows, paletteId, false, true)}
                >
                  <RefreshCw size={12} /> 点击生成图表预览
                </button>
              )}
            </div>

            {chartRes?.stats && (() => {
              const summaryLine = stripStatsMethodPrefix(chartRes.stats.omnibus_test, chartRes.stats.summary_text);
              return (
                <div style={{ marginTop: 6, padding: "6px 9px", borderRadius: 6, background: "var(--paper-bg)", fontSize: 11.5, color: "var(--ink-secondary)", lineHeight: 1.45 }}>
                  <span>{summaryLine}</span>
                  {chartRes.stats.outliers?.length > 0 && (
                    <div style={{ color: "#B45309", marginTop: 3 }}>
                      检测到 {chartRes.stats.outliers.length} 个潜在离群点，请核查原始数据。
                    </div>
                  )}
                </div>
              );
            })()}
          </div>

          {/* Expressive Purpose Pills */}
          <div style={{ display: "flex", gap: 4, flexWrap: "wrap" }}>
            {(purposes.length
              ? purposes
              : [
                  { id: "group_compare", name: "分组对比", desc: "" },
                  { id: "trend_fit", name: "趋势拟合", desc: "" },
                  { id: "multi_matrix", name: "多维矩阵", desc: "" },
                  { id: "distribution", name: "分布构成", desc: "" },
                ]
            ).map((p) => {
              const active = activePurpose === p.id;
              return (
                <button
                  key={p.id}
                  type="button"
                  onClick={() => setActivePurpose(p.id)}
                  style={{
                    fontSize: 11,
                    padding: "4px 8px",
                    borderRadius: 99,
                    border: active ? `1px solid ${accentColor}` : "1px solid var(--rule-hairline)",
                    background: active ? accentColor : "#FFFFFF",
                    color: active ? "#FFFFFF" : "var(--ink-secondary)",
                    cursor: "pointer",
                    fontWeight: active ? 700 : 500,
                  }}
                >
                  {p.name}
                </button>
              );
            })}
          </div>

          {/* Valid-Only Lit Chart Morphology Cards */}
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 5 }}>
            {filteredCatalog.map((item) => {
              const selected = chartType === item.id;
              const disabled = item.valid === false;
              return (
                <button
                  key={item.id}
                  type="button"
                  disabled={disabled || chartBusy}
                  title={item.reason}
                  onClick={() => {
                    setChartType(item.id);
                    runRenderChart(item.id, headers, rows, paletteId, false);
                  }}
                  style={{
                    textAlign: "left",
                    padding: "6px 8px",
                    borderRadius: 7,
                    cursor: disabled ? "not-allowed" : "pointer",
                    opacity: disabled ? 0.42 : 1,
                    background: selected ? `${accentColor}12` : "#FFFFFF",
                    border: selected ? `1.5px solid ${accentColor}` : "1px solid var(--rule-hairline)",
                  }}
                >
                  <div style={{ fontSize: 11, fontWeight: 700, color: selected ? accentColor : "var(--ink-primary)", lineHeight: 1.25 }}>
                    {item.name}
                  </div>
                  <div style={{ fontSize: 9.5, color: "var(--ink-muted)", marginTop: 2 }}>
                    {disabled ? item.reason : item.tag}
                  </div>
                </button>
              );
            })}
          </div>

          {/* Data Editor: Compact summary + wide modal in narrow sidebar; full inline table in wide studio */}
          <div style={{ background: "#FFFFFF", border: "1px solid var(--rule-hairline)", borderRadius: 8, padding: 9, display: "flex", flexDirection: "column", gap: 7 }}>
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 6 }}>
              <span style={{ fontSize: 11.5, fontWeight: 700, color: "var(--ink-primary)", display: "inline-flex", alignItems: "center", gap: 4, whiteSpace: "nowrap", flexShrink: 0 }}>
                <Table size={12} /> 图表数据
                <span style={{ fontSize: 10.5, fontWeight: 500, color: "#64748B" }}>
                  ({rows.length}×{headers.length})
                </span>
              </span>
              <div style={{ display: "flex", gap: 4, flexShrink: 0 }}>
                <button type="button" className="studio-btn-ghost" style={{ height: 24, fontSize: 10.5, padding: "0 7px", whiteSpace: "nowrap" }} onClick={() => tableFileRef.current?.click()}>
                  <Upload size={10} /> 导入表
                </button>
                <button
                  type="button"
                  className="studio-btn-dark"
                  style={{ height: 24, fontSize: 10.5, padding: "0 8px", background: accentColor, whiteSpace: "nowrap" }}
                  disabled={chartBusy}
                  onClick={() => runRenderChart(chartType, headers, rows, paletteId, true)}
                >
                  <RefreshCw size={10} /> 重绘
                </button>
              </div>
              <input
                ref={tableFileRef}
                type="file"
                accept=".csv,.tsv,.xlsx,.txt"
                hidden
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  e.target.value = "";
                  if (f) handleUploadTable(f);
                }}
              />
            </div>

            {layout === "compact" ? (
              <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                <div style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
                  {headers.slice(0, 6).map((h, i) => (
                    <span
                      key={i}
                      style={{
                        fontSize: 10.5,
                        color: "#334155",
                        background: "#F8FAFC",
                        border: "1px solid #E2E8F0",
                        borderRadius: 5,
                        padding: "2px 6px",
                        maxWidth: 120,
                        overflow: "hidden",
                        textOverflow: "ellipsis",
                        whiteSpace: "nowrap",
                      }}
                      title={h}
                    >
                      {h || `列 ${i + 1}`}
                    </span>
                  ))}
                  {headers.length > 6 && (
                    <span style={{ fontSize: 10.5, color: "#64748B", padding: "2px 4px" }}>
                      +{headers.length - 6} 列
                    </span>
                  )}
                </div>
                <button
                  type="button"
                  className="studio-btn-ghost"
                  onClick={() => setWideTableOpen(true)}
                  style={{
                    width: "100%",
                    height: 32,
                    fontSize: 12,
                    fontWeight: 600,
                    color: accentColor,
                    borderColor: `${accentColor}44`,
                    background: "#F8FAFC",
                    gap: 6,
                    borderRadius: 8,
                  }}
                >
                  <Maximize2 size={12} /> 编辑数据（展开宽表）
                </button>
              </div>
            ) : (
              <>
                <div style={{ overflowX: "auto" }}>
                  <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 11.5 }}>
                    <thead>
                      <tr>
                        {headers.map((h, hi) => (
                          <th key={hi} style={{ padding: 2, minWidth: 84 }}>
                            <input
                              value={h}
                              onChange={(e) => setHeaders((prev) => prev.map((x, i) => (i === hi ? e.target.value : x)))}
                              style={{ width: "100%", fontSize: 11, fontWeight: 700, padding: "4px 6px", border: "1px solid #E2E8F0", borderRadius: 5, background: "#F8FAFC" }}
                            />
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {rows.map((r, ri) => (
                        <tr key={ri}>
                          {r.map((cell, ci) => (
                            <td key={ci} style={{ padding: 2, minWidth: 84 }}>
                              <input
                                value={cell}
                                onChange={(e) => handleCellChange(ri, ci, e.target.value)}
                                style={{ width: "100%", fontSize: 11, padding: "4px 6px", border: "1px solid #E2E8F0", borderRadius: 5 }}
                              />
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <div style={{ display: "flex", gap: 4 }}>
                  <input
                    className="editorial-input"
                    value={pasteBox}
                    onChange={(e) => setPasteBox(e.target.value)}
                    placeholder="或粘贴 Excel/CSV 多行数据后点解析..."
                    style={{ flex: 1, height: 28, fontSize: 11 }}
                  />
                  <button type="button" className="studio-btn-ghost" style={{ height: 28, fontSize: 11, padding: "0 9px" }} onClick={handleParsePaste}>
                    解析粘贴
                  </button>
                </div>
              </>
            )}
          </div>

          {/* Wide Table Editor Portal Modal (triggered from compact right sidebar) */}
          {wideTableOpen && typeof document !== "undefined" && createPortal(
            <div
              className="studio-modal-backdrop"
              style={{ zIndex: 120 }}
              onClick={() => setWideTableOpen(false)}
            >
              <div
                className="studio-modal-shell"
                style={{ maxWidth: 880, maxHeight: "86vh", background: "#FFFFFF" }}
                onClick={(ev) => ev.stopPropagation()}
              >
                <div className="studio-modal-header">
                  <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                    <Table size={15} style={{ color: accentColor }} />
                    <span style={{ fontSize: 14.5, fontWeight: 700, color: "#0F172A" }}>
                      编辑图表数据（{rows.length} 行 × {headers.length} 列）
                    </span>
                  </div>
                  <button type="button" className="studio-icon-btn" onClick={() => setWideTableOpen(false)} aria-label="关闭宽表">
                    <X size={16} />
                  </button>
                </div>

                <div style={{ flex: 1, overflowY: "auto", padding: 18, display: "flex", flexDirection: "column", gap: 14, background: "#F8FAFC" }}>
                  <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8, flexWrap: "wrap" }}>
                    <div style={{ display: "flex", gap: 6 }}>
                      <button
                        type="button"
                        className="studio-btn-ghost"
                        style={{ height: 30, fontSize: 12, padding: "0 10px", gap: 4 }}
                        onClick={() => setRows((prev) => [...prev, headers.map((_, ci) => (ci === 0 ? `组 ${prev.length + 1}` : "0"))])}
                      >
                        <Plus size={12} /> 添加行
                      </button>
                      <button
                        type="button"
                        className="studio-btn-ghost"
                        style={{ height: 30, fontSize: 12, padding: "0 10px", gap: 4 }}
                        onClick={() => {
                          setHeaders((prev) => [...prev, `指标 ${prev.length}`]);
                          setRows((prev) => prev.map((r) => [...r, "0"]));
                        }}
                      >
                        <Plus size={12} /> 添加列
                      </button>
                    </div>
                    <button
                      type="button"
                      className="studio-btn-ghost"
                      style={{ height: 30, fontSize: 12, padding: "0 10px", gap: 5 }}
                      onClick={() => tableFileRef.current?.click()}
                    >
                      <Upload size={12} /> 导入 CSV / Excel
                    </button>
                  </div>

                  <div style={{ overflowX: "auto", background: "#FFFFFF", border: "1px solid #E2E8F0", borderRadius: 10, padding: 8 }}>
                    <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 12.5 }}>
                      <thead>
                        <tr>
                          {headers.map((h, hi) => (
                            <th key={hi} style={{ padding: 4, minWidth: 118 }}>
                              <div style={{ display: "flex", alignItems: "center", gap: 3 }}>
                                <input
                                  value={h}
                                  onChange={(e) => setHeaders((prev) => prev.map((x, i) => (i === hi ? e.target.value : x)))}
                                  style={{ flex: 1, minWidth: 0, fontSize: 12, fontWeight: 700, padding: "6px 8px", border: "1px solid #CBD5E1", borderRadius: 6, background: "#F8FAFC", color: "#0F172A" }}
                                />
                                {headers.length > 2 && hi > 0 && (
                                  <button
                                    type="button"
                                    title="删除此列"
                                    onClick={() => {
                                      setHeaders((prev) => prev.filter((_, i) => i !== hi));
                                      setRows((prev) => prev.map((r) => r.filter((_, i) => i !== hi)));
                                    }}
                                    style={{ border: "none", background: "transparent", color: "#94A3B8", cursor: "pointer", padding: 2 }}
                                  >
                                    <Trash2 size={12} />
                                  </button>
                                )}
                              </div>
                            </th>
                          ))}
                          <th style={{ width: 32 }} />
                        </tr>
                      </thead>
                      <tbody>
                        {rows.map((r, ri) => (
                          <tr key={ri}>
                            {r.map((cell, ci) => (
                              <td key={ci} style={{ padding: 4, minWidth: 118 }}>
                                <input
                                  value={cell}
                                  onChange={(e) => handleCellChange(ri, ci, e.target.value)}
                                  style={{ width: "100%", fontSize: 12, padding: "6px 8px", border: "1px solid #E2E8F0", borderRadius: 6, color: "#0F172A", background: "#FFFFFF" }}
                                />
                              </td>
                            ))}
                            <td style={{ padding: 4, textAlign: "center" }}>
                              {rows.length > 2 && (
                                <button
                                  type="button"
                                  title="删除此行"
                                  onClick={() => setRows((prev) => prev.filter((_, i) => i !== ri))}
                                  style={{ border: "none", background: "transparent", color: "#94A3B8", cursor: "pointer", padding: 3 }}
                                >
                                  <Trash2 size={13} />
                                </button>
                              )}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>

                  <div style={{ display: "flex", flexDirection: "column", gap: 6, background: "#FFFFFF", border: "1px solid #E2E8F0", borderRadius: 10, padding: 10 }}>
                    <span style={{ fontSize: 11.5, fontWeight: 600, color: "#475569" }}>
                      或直接粘贴 Excel / TSV / CSV / Markdown 表格数据：
                    </span>
                    <div style={{ display: "flex", gap: 8 }}>
                      <textarea
                        rows={2}
                        className="editorial-textarea"
                        value={pasteBox}
                        onChange={(e) => setPasteBox(e.target.value)}
                        placeholder={"Metric\tBaseline\tOurs\nAccuracy\t81.2\t94.6"}
                        style={{ flex: 1, fontSize: 12, resize: "vertical", minHeight: 52 }}
                      />
                      <button
                        type="button"
                        className="studio-btn-ghost"
                        style={{ alignSelf: "flex-end", height: 32, padding: "0 12px", fontSize: 12, whiteSpace: "nowrap" }}
                        onClick={handleParsePaste}
                      >
                        解析替换
                      </button>
                    </div>
                  </div>
                </div>

                <div style={{ padding: "12px 18px", borderTop: "1px solid #E2E8F0", background: "#FFFFFF", display: "flex", justifyContent: "flex-end", gap: 8, flexShrink: 0 }}>
                  <button type="button" className="studio-btn-ghost" style={{ height: 34, padding: "0 14px", fontSize: 12.5 }} onClick={() => setWideTableOpen(false)}>
                    取消
                  </button>
                  <button
                    type="button"
                    className="studio-btn-dark"
                    style={{ height: 34, padding: "0 16px", fontSize: 12.5, background: accentColor, gap: 6 }}
                    disabled={chartBusy}
                    onClick={() => {
                      setWideTableOpen(false);
                      void runRenderChart(chartType, headers, rows, paletteId, true);
                    }}
                  >
                    <RefreshCw size={12} /> 保存并重绘图表
                  </button>
                </div>
              </div>
            </div>,
            document.body,
          )}

          {chartErr && <div style={{ fontSize: 11, color: "#B91C1C" }}>{chartErr}</div>}

          {hasActiveSlide && onApplyChartToSlide && chartRes && (
            <button
              type="button"
              disabled={chartBusy}
              className="studio-btn-dark"
              style={{ width: "100%", height: 34, background: accentColor, fontSize: 12 }}
              onClick={() =>
                onApplyChartToSlide({
                  pngRelPath: chartRes.png_rel_path,
                  pngUrl: chartRes.urls.png,
                  chartType,
                  headers,
                  rows,
                  stats: chartRes.stats,
                  nativeChartMode,
                })
              }
            >
              <Sparkles size={13} /> 写入当前页
            </button>
          )}
        </div>
      )}

      {/* TAB 2: Deep Figure Washer Pro — Compact 2-Column Split in Wide Modal Mode */}
      {tab === "washer" && (
        <div
          className="mobile-stack-grid"
          style={{
            display: "grid",
            gridTemplateColumns: layout === "wide" ? "minmax(290px, 0.92fr) minmax(360px, 1.25fr)" : "1fr",
            gap: 12,
            alignItems: "start",
          }}
        >
          {/* Left Pane: Upload + Protection & Enhancement Controls */}
          <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            <div
              onClick={() => washFileRef.current?.click()}
              style={{
                padding: "11px 12px",
                borderRadius: 8,
                border: `1.5px dashed ${washFile || washRelPath ? accentColor : "#CBD5E1"}`,
                background: "#FFFFFF",
                cursor: "pointer",
                display: "flex",
                alignItems: "center",
                gap: 8,
              }}
            >
              <Upload size={15} color={accentColor} />
              <div style={{ fontSize: 11.5, color: "var(--ink-primary)", fontWeight: 600 }}>
                {washFile ? washFile.name : washRelPath ? "已载入文献子图（点击可换图）" : "上传论文原图 / 荧光显微 / 电镜图（≤ 10 MB）"}
              </div>
              <input
                ref={washFileRef}
                type="file"
                accept="image/*"
                hidden
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  e.target.value = "";
                  if (f) {
                    if (f.size > MAX_IMAGE_BYTES) {
                      setWashErr("图片超过 10 MB 上限：文件较大，建议裁切核心子图或导出标准 PNG 后上传。");
                      return;
                    }
                    setWashErr(null);
                    setWashFile(f);
                    setWashRelPath("");
                  }
                }}
              />
            </div>

            <div style={{ background: "#FFFFFF", border: "1px solid var(--rule-hairline)", borderRadius: 8, padding: 10, display: "flex", flexDirection: "column", gap: 8, fontSize: 11.5 }}>
              <label style={{ display: "flex", alignItems: "center", gap: 6, cursor: "pointer" }}>
                <input type="checkbox" checked={protectScalebar} onChange={(e) => setProtectScalebar(e.target.checked)} style={{ accentColor }} />
                <span>严保并重绘高清比例尺 (Scale bar) & Colorbar</span>
              </label>
              <div style={{ display: "flex", gap: 6, alignItems: "center" }}>
                <span style={{ color: "var(--ink-muted)", fontSize: 11, whiteSpace: "nowrap" }}>比例尺标注：</span>
                <input
                  className="editorial-input"
                  value={scalebarLabel}
                  onChange={(e) => setScalebarLabel(e.target.value)}
                  placeholder="如 20 µm / 500 nm"
                  style={{ flex: 1, height: 26, fontSize: 11 }}
                />
              </div>
              <label style={{ display: "flex", alignItems: "center", gap: 6, cursor: "pointer" }}>
                <input type="checkbox" checked={fluorescenceEnhance} onChange={(e) => setFluorescenceEnhance(e.target.checked)} style={{ accentColor }} />
                <span>暗底荧光 / 显微通道增强（去雾保黑底）</span>
              </label>
              <label style={{ display: "flex", alignItems: "center", gap: 6, cursor: "pointer" }}>
                <input type="checkbox" checked={bleachWhiteBg} onChange={(e) => setBleachWhiteBg(e.target.checked)} style={{ accentColor }} />
                <span>白底学术图表漂白提纯 + 2× 锐化超分</span>
              </label>

              <div style={{ display: "flex", gap: 6, marginTop: 2 }}>
                <button
                  type="button"
                  disabled={washBusy}
                  className="studio-btn-dark"
                  style={{ flex: 1, height: 32, background: accentColor, fontSize: 11.5 }}
                  onClick={handleRunWash}
                >
                  {washBusy ? <Loader2 size={13} className="spin" /> : <Wand2 size={13} />} 深度洗图与大字重标
                </button>
                <button
                  type="button"
                  disabled={washBusy}
                  className="studio-btn-ghost"
                  style={{ height: 32, fontSize: 11, padding: "0 9px" }}
                  onClick={handleReconstructToCharts}
                  title="提取文献柱图/折线图数据并进入 24 种图表工坊重绘"
                >
                  反演进图表
                </button>
              </div>
            </div>

            {washErr && <div style={{ fontSize: 11, color: "#B91C1C" }}>{washErr}</div>}
          </div>

          {/* Right Pane: Interactive Before / After Slider + Editable Overlays */}
          {washRes ? (
            <div style={{ background: "#FFFFFF", border: "1px solid var(--rule-hairline)", borderRadius: 10, padding: 10, display: "flex", flexDirection: "column", gap: 8 }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", fontSize: 11 }}>
                <span style={{ fontWeight: 700, color: "var(--ink-primary)" }}>左右滑块对比：原图 vs 高清重标图</span>
                {washRes.scalebar_protected && (
                  <span style={{ display: "inline-flex", alignItems: "center", gap: 3, color: "#2F6B4E", fontWeight: 600 }}>
                    <ShieldCheck size={12} /> 比例尺已严保
                  </span>
                )}
              </div>

              <div style={{ position: "relative", aspectRatio: "16 / 10", overflow: "hidden", borderRadius: 6, border: "1px solid #E2E8F0", background: "#0F172A" }}>
                <img src={washRes.after_url} alt="After" style={{ width: "100%", height: "100%", objectFit: "contain", position: "absolute", inset: 0 }} />
                <div style={{ position: "absolute", inset: 0, clipPath: `inset(0 ${100 - sliderPct}% 0 0)` }}>
                  <img src={washRes.before_url} alt="Before" style={{ width: "100%", height: "100%", objectFit: "contain" }} />
                </div>
                <div style={{ position: "absolute", top: 0, bottom: 0, left: `${sliderPct}%`, width: 2, background: "#FFFFFF", boxShadow: "0 0 6px rgba(0,0,0,0.6)" }} />
                <span style={{ position: "absolute", top: 6, left: 6, fontSize: 10, padding: "2px 6px", borderRadius: 4, background: "rgba(15,23,42,0.75)", color: "#FFF" }}>原图</span>
                <span style={{ position: "absolute", top: 6, right: 6, fontSize: 10, padding: "2px 6px", borderRadius: 4, background: accentColor, color: "#FFF" }}>高清重标</span>
              </div>

              <input
                type="range"
                min={0}
                max={100}
                value={sliderPct}
                onChange={(e) => setSliderPct(Number(e.target.value))}
                style={{ width: "100%", accentColor }}
              />

              {overlays.length > 0 && (
                <div style={{ display: "flex", flexDirection: "column", gap: 5 }}>
                  <div style={{ fontSize: 11, fontWeight: 700, color: "var(--ink-secondary)" }}>
                    文字层可编辑中英标注（导出 PPTX 后可自由拖拽）
                  </div>
                  {overlays.map((ov, idx) => (
                    <div key={idx} style={{ display: "grid", gridTemplateColumns: "minmax(0, 1fr) minmax(0, 1fr) 54px", gap: 4 }}>
                      <input
                        className="editorial-input"
                        value={ov.text_zh}
                        onChange={(e) => setOverlays((prev) => prev.map((x, i) => (i === idx ? { ...x, text_zh: e.target.value } : x)))}
                        placeholder="中文标注"
                        style={{ height: 26, fontSize: 11 }}
                      />
                      <input
                        className="editorial-input"
                        value={ov.text_en}
                        onChange={(e) => setOverlays((prev) => prev.map((x, i) => (i === idx ? { ...x, text_en: e.target.value } : x)))}
                        placeholder="English label"
                        style={{ height: 26, fontSize: 11 }}
                      />
                      <input
                        className="editorial-input"
                        type="number"
                        min={14}
                        max={28}
                        value={ov.font_pt}
                        onChange={(e) => setOverlays((prev) => prev.map((x, i) => (i === idx ? { ...x, font_pt: Math.max(14, Number(e.target.value)) } : x)))}
                        style={{ height: 26, fontSize: 11 }}
                        title="字号 (≥14 pt)"
                      />
                    </div>
                  ))}
                </div>
              )}

              <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                <button
                  type="button"
                  className="studio-btn-ghost"
                  style={{ height: 30, fontSize: 11.5, padding: "0 10px" }}
                  onClick={() =>
                    void downloadSingleFigureExport({
                      rel_path: washRes.washed_rel_path,
                      format: "png_600",
                      title: `washed_${washRes.run_id}`,
                    })
                  }
                >
                  <Download size={12} /> 存 PNG
                </button>
                <button
                  type="button"
                  className="studio-btn-ghost"
                  style={{ height: 30, fontSize: 11.5, padding: "0 10px" }}
                  onClick={() =>
                    void downloadSingleFigureExport({
                      rel_path: washRes.washed_rel_path,
                      format: "pptx",
                      title: "高清重标文献图",
                      overlays: overlays.map((ov) => ({
                        text_zh: ov.text_zh,
                        text_en: ov.text_en,
                        font_pt: ov.font_pt,
                        x_norm: ov.x_rel,
                        y_norm: ov.y_rel,
                      })),
                    })
                  }
                >
                  单页 PPTX
                </button>
                <button
                  type="button"
                  className="studio-btn-ghost"
                  style={{ height: 30, fontSize: 11.5, padding: "0 10px" }}
                  onClick={() => {
                    addToCollageTray({
                      label: washFile ? `洗图·${washFile.name.slice(0, 12)}` : "洗图结果",
                      relPath: washRes.washed_rel_path,
                      url: washRes.after_url,
                      source: "washer",
                    });
                    setTab("collage");
                  }}
                >
                  拼板
                </button>
                {hasActiveSlide && onApplyWashedToSlide && (
                  <button
                    type="button"
                    className="studio-btn-dark"
                    style={{ flex: 1, height: 30, background: accentColor, fontSize: 11.5 }}
                    onClick={() =>
                      onApplyWashedToSlide({
                        washedRelPath: washRes.washed_rel_path,
                        afterUrl: washRes.after_url,
                        overlays,
                        scalebarProtected: washRes.scalebar_protected,
                      })
                    }
                  >
                    插入当前页
                  </button>
                )}
              </div>
            </div>
          ) : (
            <div
              style={{
                background: "#FFFFFF",
                border: "1px dashed var(--rule-hover)",
                borderRadius: 10,
                padding: "28px 18px",
                minHeight: layout === "wide" ? 245 : 130,
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                justifyContent: "center",
                textAlign: "center",
                color: "var(--ink-muted)",
                fontSize: 12,
                gap: 6,
              }}
            >
              <ShieldCheck size={22} color={accentColor} style={{ opacity: 0.7 }} />
              <div style={{ fontWeight: 600, color: "var(--ink-secondary)" }}>左右滑块高清对比预览区</div>
              <div style={{ fontSize: 11, maxWidth: 320, lineHeight: 1.55 }}>
                上传文献原图或荧光/电镜显微图后，点击左侧「深度洗图与大字重标」即可在此拖动对比清洗前后效果与修改 ≥14pt 双语标注。
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 3: Lightweight Scientific Multi-Panel Collage (1x2 / 2x1 / 2x2) */}
      {tab === "collage" && (
        <V6CollagePanel
          accentColor={accentColor}
          hasActiveSlide={hasActiveSlide}
          layoutMode={layout}
          onApplyCollageToSlide={onApplyCollageToSlide}
        />
      )}

      {/* TAB 4: Insert to PPT + Standalone Multi-Format Download */}
      {tab === "export" && (
        <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
          <div style={{ background: "#FFFFFF", border: "1px solid var(--rule-hairline)", borderRadius: 10, padding: 12, display: "flex", flexDirection: "column", gap: 8 }}>
            <div style={{ fontSize: 12, fontWeight: 700, color: "var(--ink-primary)" }}>
              图表导出设置与全格式独立下载
            </div>
            <label style={{ fontSize: 11.5 }}>
              <div style={{ color: "var(--ink-muted)", marginBottom: 3 }}>自定义图题（选填）</div>
              <input
                className="editorial-input"
                value={chartTitle}
                onChange={(e) => setChartTitle(e.target.value)}
                placeholder="如 Fig. 2 Quantitative Comparison"
                style={{ height: 28, fontSize: 11.5 }}
              />
            </label>
            <label style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 11.5, cursor: "pointer" }}>
              <input
                type="checkbox"
                checked={nativeChartMode}
                onChange={(e) => setNativeChartMode(e.target.checked)}
                style={{ accentColor }}
              />
              <span>单页 PPTX 导出为 PowerPoint 原生可编辑图表对象</span>
            </label>

            <button
              type="button"
              disabled={chartBusy}
              className="studio-btn-dark"
              style={{ height: 32, background: accentColor, fontSize: 12 }}
              onClick={() => runRenderChart(chartType, headers, rows, paletteId, false, true, { dpi: 600 })}
            >
              {chartBusy ? "正在生成 600 DPI 全套格式..." : "刷新 600 DPI 全格式导出包"}
            </button>

            {chartRes?.urls && (
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 6, marginTop: 4 }}>
                {[
                  { label: "600 DPI 白底 PNG", url: chartRes.urls.png, dl: `${chartType}_600dpi.png` },
                  { label: "600 DPI 透明 PNG", url: chartRes.urls.png_transparent, dl: `${chartType}_transparent.png` },
                  { label: "无限缩放矢量 .SVG", url: chartRes.urls.svg, dl: `${chartType}.svg` },
                  { label: "顶刊印刷矢量 .PDF", url: chartRes.urls.pdf, dl: `${chartType}.pdf` },
                  { label: "单页独立 .PPTX", url: chartRes.urls.pptx, dl: `${chartType}.pptx` },
                  { label: "统计原始数据 .CSV", url: chartRes.urls.csv, dl: `${chartType}.csv` },
                ].map((f) => (
                  <a
                    key={f.label}
                    href={f.url}
                    download={f.dl}
                    className="studio-btn-ghost"
                    style={{ height: 30, fontSize: 11, textDecoration: "none", justifyContent: "center" }}
                  >
                    <Download size={11} /> {f.label}
                  </a>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
