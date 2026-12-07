/**
 * Academic Studio v6.0 Frontend API Client (4 Paradigms, SSE Adversarial Planning,
 * 24-Chart Multi-Morphology Studio, Deep Figure Washer Pro, Chart Reconstructor & Indie Pricing).
 */

import { buildAiHeaders, loadAiConfig } from "../types/aiConfig";
import type { DeckSpec } from "../types/deckSpec";
import type { ParadigmId } from "../utils/draftStorage";

export interface V6ParadigmInfo {
  id: ParadigmId;
  name: string;
  short_name: string;
  monogram: string;
  tagline: string;
  default_palette_id: string;
  default_template_id: string;
  exclusive_component: string;
  exclusive_component_label: string;
  preferred_charts: string[];
  reviewer_focus: string[];
  legacy_discipline_id: string;
}

export interface V6SceneInfo {
  id: "proposal" | "group_meeting" | "defense" | "paper_reading";
  name: string;
  en: string;
  desc: string;
  target_slides: string;
}

export interface V6ParadigmPlate {
  paradigm_id: ParadigmId;
  name: string;
  short_name: string;
  monogram: string;
  tagline: string;
  palette_id: string;
  template_id: string;
  exclusive_component_label: string;
  caption: string;
  preview_url: string;
}

export interface V6ChartPurpose {
  id: string;
  name: string;
  desc: string;
}

export interface V6ChartCatalogItem {
  id: string;
  name: string;
  purpose: string;
  tag: string;
  min_cols: number;
  min_rows: number;
  supports_native: boolean;
  valid?: boolean;
  recommended?: boolean;
  reason?: string;
}

export type V6SigMode = "stars" | "cld" | "exact_p";
export type V6CollageLayout = "1x2" | "2x1" | "2x2";
export type V6CollageLabelStyle = "plain" | "paren";

export interface V6StatsReport {
  mode: string;
  categories: string[];
  means: number[];
  sds: number[];
  omnibus_test: string;
  omnibus_p: number;
  normality_passed?: boolean;
  pairwise_brackets: Array<[number, number, string]>;
  pairwise_pvalues?: Array<{ i: number; j: number; p: number; stars: string; p_text: string }>;
  cld_letters?: string[];
  outliers: Array<{ group: string; index: number; value: number; method: string }>;
  bound_metrics: {
    best_group?: string;
    best_value?: number;
    ctrl_group?: string;
    ctrl_value?: number;
    gain_pct?: string;
    p_value?: number;
    p_label?: string;
    stars?: string;
    test_method?: string;
    metric_name?: string;
    outlier_count?: number;
  };
  summary_text: string;
}

export interface V6ChartRenderResult {
  run_id: string;
  chart_type: string;
  palette_id: string;
  color_preset?: string;
  sig_mode?: V6SigMode;
  active_colors?: string[];
  color_labels?: string[];
  png_rel_path: string;
  urls: {
    png: string;
    png_transparent: string;
    svg: string;
    pdf: string;
    pptx: string;
    csv: string;
  };
  stats: V6StatsReport;
  recommendation: {
    default_chart: string;
    purposes: V6ChartPurpose[];
    charts: V6ChartCatalogItem[];
  };
}

export interface V6CollageComposeResult {
  run_id: string;
  collage_rel_path: string;
  layout: V6CollageLayout;
  width_px: number;
  height_px: number;
  dpi: number;
  filled_count: number;
  show_labels: boolean;
  label_style: V6CollageLabelStyle;
  urls: {
    preview: string;
    png: string;
    png_transparent: string;
    pdf: string;
  };
}

export interface V6OverlayTextbox {
  x_rel: number;
  y_rel: number;
  w_rel: number;
  h_rel: number;
  text_zh: string;
  text_en: string;
  font_pt: number;
}

export interface V6WasherResult {
  run_id: string;
  before_url: string;
  after_url: string;
  washed_rel_path: string;
  orig_w_px: number;
  orig_h_px: number;
  washed_w_px: number;
  washed_h_px: number;
  is_dark_microscopy: boolean;
  scalebar_detected: boolean;
  scalebar_protected: boolean;
  colorbar_protected: boolean;
  external_upscale_used: boolean;
  overlay_textboxes: V6OverlayTextbox[];
}

export interface V6IndiePricingPlan {
  id: "free" | "single_pack" | "pass_30d";
  name: string;
  price: string;
  price_label: string;
  badge: string;
  recommended: boolean;
  features: string[];
}

export interface V6IndiePricingConfig {
  currency: string;
  shop_url: string;
  shop_qr_url: string;
  shop_note: string;
  coffee_tip_text: string;
  coffee_tip_qr_url: string;
  daily_limits: { full_deck: number; deep_wash: number };
  plans: V6IndiePricingPlan[];
}

export interface V6PlanDonePayload {
  session_id: string;
  deck_v6: Record<string, unknown>;
  deck_spec: DeckSpec;
  artifact_urls: Record<string, string>;
  pptx_url: string;
  audit: { passed: boolean; total_slides: number; min_font_pt: number; violations: Array<Record<string, unknown>> };
  heal_history: Array<{ round: number; passed: boolean; violation_count: number; patches: string[] }>;
}

async function v6Json<T>(url: string, init?: RequestInit & { timeoutMs?: number }): Promise<T> {
  const timeoutMs = init?.timeoutMs ?? 25000;
  const controller = new AbortController();
  const extSig = init?.signal;
  const onExtAbort = () => controller.abort();
  if (extSig) {
    if (extSig.aborted) controller.abort();
    else extSig.addEventListener("abort", onExtAbort, { once: true });
  }
  const timer = window.setTimeout(() => controller.abort(), timeoutMs);
  try {
    const res = await fetch(url, {
      ...init,
      signal: controller.signal,
      headers: {
        "Content-Type": "application/json",
        ...buildAiHeaders(loadAiConfig()),
        ...(init?.headers || {}),
      },
    });
    if (!res.ok) {
      const txt = await res.text();
      try {
        const parsed = JSON.parse(txt) as { detail?: string };
        if (parsed.detail) throw new Error(parsed.detail);
      } catch {
        // fallback
      }
      throw new Error(`API ${res.status}: ${txt}`);
    }
    return res.json() as Promise<T>;
  } finally {
    window.clearTimeout(timer);
    if (extSig) extSig.removeEventListener("abort", onExtAbort);
  }
}

export async function fetchV6Paradigms(): Promise<{
  version: string;
  paradigms: V6ParadigmInfo[];
  scenes: V6SceneInfo[];
  chart_purposes: V6ChartPurpose[];
  chart_catalog: V6ChartCatalogItem[];
  pricing: V6IndiePricingConfig;
}> {
  return v6Json("/api/v6/paradigms");
}

export async function fetchV6ParadigmShowcase(): Promise<V6ParadigmPlate[]> {
  const res = await v6Json<{ plates: V6ParadigmPlate[] }>("/api/v6/showcase/paradigms");
  return res.plates || [];
}

export async function fetchV6BillingPlans(): Promise<V6IndiePricingConfig> {
  return v6Json("/api/v6/billing/plans");
}

export function trackFunnelEvent(
  event: "home_visit" | "open_studio_or_import" | "click_export" | "click_get_code",
): void {
  try {
    fetch("/api/v6/funnel/event", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ event }),
      keepalive: true,
    }).catch(() => {});
  } catch {
    // non-blocking telemetry
  }
}

export function getAnonymousDeviceFingerprint(): string {
  const key = "academic_studio_device_fp_v1";
  try {
    const existing = window.localStorage.getItem(key);
    if (existing && existing.length >= 12) return existing;
    const raw = [
      navigator.userAgent.slice(0, 64),
      `${window.screen?.width || 0}x${window.screen?.height || 0}`,
      Intl.DateTimeFormat().resolvedOptions().timeZone || "",
      Math.random().toString(36).slice(2, 10),
    ].join("|");
    let h = 2166136261;
    for (let i = 0; i < raw.length; i++) {
      h ^= raw.charCodeAt(i);
      h = Math.imul(h, 16777619);
    }
    const fp = `fp_${(h >>> 0).toString(36)}_${Date.now().toString(36).slice(-4)}`;
    window.localStorage.setItem(key, fp);
    return fp;
  } catch {
    return "fp_ephemeral";
  }
}

export async function fetchGuestTrialStatus(): Promise<{
  remaining: number;
  limit: number;
  max_slides: number;
}> {
  return v6Json("/api/v6/trial/status", {
    headers: { "X-Device-Fingerprint": getAnonymousDeviceFingerprint() },
  });
}

export async function downloadSingleFigureExport(params: {
  rel_path: string;
  format: "png_600" | "pptx";
  title?: string;
  caption?: string;
  overlays?: Array<{ text_zh?: string; text_en?: string; font_pt?: number; x_norm?: number; y_norm?: number }>;
}): Promise<void> {
  const res = await fetch("/api/v6/figures/export-single", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(params),
  });
  if (!res.ok) {
    const txt = await res.text();
    throw new Error(txt || `导出失败 (${res.status})`);
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  const stem = (params.title || "figure").replace(/[\\/:*?"<>|]/g, "_").slice(0, 42) || "figure";
  a.href = url;
  a.download = params.format === "png_600" ? `${stem}_600dpi.png` : `${stem}_slide.pptx`;
  a.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1200);
}

export async function planDeckV6Stream(
  formData: FormData,
  onProgress: (stage: string, message: string, percent: number) => void,
  signal?: AbortSignal,
): Promise<V6PlanDonePayload> {
  const res = await fetch("/api/v6/plan/stream", {
    method: "POST",
    headers: {
      ...buildAiHeaders(loadAiConfig()),
      "X-Device-Fingerprint": getAnonymousDeviceFingerprint(),
    },
    body: formData,
    signal,
  });
  if (!res.ok || !res.body) {
    const txt = await res.text();
    let detail = "";
    try {
      const parsed = JSON.parse(txt) as { detail?: string };
      detail = parsed.detail || "";
    } catch {
      detail = "";
    }
    throw new Error(detail || txt || `规划接口异常 (${res.status})`);
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buf = "";
  let donePayload: V6PlanDonePayload | null = null;

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buf += decoder.decode(value, { stream: true });
    const chunks = buf.split("\n\n");
    buf = chunks.pop() || "";

    for (const chunk of chunks) {
      let evName = "message";
      let dataStr = "";
      for (const line of chunk.split("\n")) {
        if (line.startsWith("event:")) evName = line.slice(6).trim();
        else if (line.startsWith("data:")) dataStr += line.slice(5).trim();
      }
      if (!dataStr) continue;
      try {
        const parsed = JSON.parse(dataStr);
        if (evName === "progress") {
          onProgress(parsed.stage || "", parsed.message || "", Number(parsed.percent || 0));
        } else if (evName === "done") {
          donePayload = parsed as V6PlanDonePayload;
        }
      } catch {
        // ignore malformed chunk
      }
    }
  }

  if (!donePayload) {
    throw new Error("服务端流式规划提前中断，请重试。");
  }
  return donePayload;
}

export async function parseTableV6(formData: FormData): Promise<{
  table: { headers: string[]; rows: string[][]; title: string };
  recommendation: { default_chart: string; purposes: V6ChartPurpose[]; charts: V6ChartCatalogItem[] };
  stats: V6StatsReport;
}> {
  const res = await fetch("/api/v6/charts/parse-table", {
    method: "POST",
    headers: buildAiHeaders(loadAiConfig()),
    body: formData,
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function renderChartV6(
  payload: {
    chart_type: string;
    headers: string[];
    rows: string[][];
    palette_id: string;
    color_preset?: string;
    custom_colors?: string[];
    sig_mode?: V6SigMode;
    title?: string;
    ylabel?: string;
    width_in?: number;
    height_in?: number;
    native_chart_mode?: boolean;
    dpi?: number;
  },
  signal?: AbortSignal,
): Promise<V6ChartRenderResult> {
  return v6Json("/api/v6/charts/render", {
    method: "POST",
    body: JSON.stringify(payload),
    signal,
    timeoutMs: 22000,
  });
}

export async function uploadCollageImageV6(file: File): Promise<{
  rel_path: string;
  url: string;
  name: string;
}> {
  const fd = new FormData();
  fd.append("file", file);
  const res = await fetch("/api/v6/collage/upload", {
    method: "POST",
    headers: buildAiHeaders(loadAiConfig()),
    body: fd,
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function composeCollageV6(payload: {
  layout: V6CollageLayout;
  slots: Array<string | null>;
  show_labels: boolean;
  label_style: V6CollageLabelStyle;
  dpi?: number;
}): Promise<V6CollageComposeResult> {
  return v6Json("/api/v6/collage/compose", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function washFigureProV6(formData: FormData): Promise<V6WasherResult> {
  const res = await fetch("/api/v6/washer/process", {
    method: "POST",
    headers: buildAiHeaders(loadAiConfig()),
    body: formData,
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function reconstructChartV6(formData: FormData): Promise<{
  headers: string[];
  rows: string[][];
  suggested_chart: string;
  channel_used: string;
  recommendation: { default_chart: string; purposes: V6ChartPurpose[]; charts: V6ChartCatalogItem[] };
  stats: V6StatsReport;
}> {
  const res = await fetch("/api/v6/washer/reconstruct", {
    method: "POST",
    headers: buildAiHeaders(loadAiConfig()),
    body: formData,
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function compileDeckV6(payload: {
  deck_v6: Record<string, unknown>;
  palette_id?: string;
  paradigm?: ParadigmId;
  lang?: string;
}): Promise<{
  deck_v6: Record<string, unknown>;
  pptx_url: string;
  artifact_urls: Record<string, string>;
  audit: { passed: boolean; total_slides: number; min_font_pt: number };
}> {
  return v6Json("/api/v6/deck/compile", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
