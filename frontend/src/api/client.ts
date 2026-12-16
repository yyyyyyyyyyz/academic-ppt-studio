import type {
  ArchetypeId,
  ArchetypeInfo,
  AssetUrlBundle,
  AuditReport,
  CoverTemplateId,
  DeckSpec,
  DesignStyle,
  DisciplineInfo,
  FigureSpec,
  HealthInfo,
  LiteratureExtractResult,
  LiteratureFigure,
  MechModeInfo,
  OriginPresetInfo,
  PaletteInfo,
  PaperFigureGenerateResult,
  PaperFigurePresetInfo,
  ScenarioType,
  ShowcasePlate,
  TemplatePackId,
  TemplatePackInfo,
  TemplatePreviewPage,
} from "../types/deckSpec";

import { buildAiHeaders, loadAiConfig } from "../types/aiConfig";
import type { AiConfig } from "../types/aiConfig";

function extractApiError(status: number, text: string): string {
  try {
    const parsed = JSON.parse(text) as { detail?: string };
    if (parsed && typeof parsed.detail === "string" && parsed.detail.trim()) {
      return parsed.detail.trim();
    }
  } catch {
    // plain text fallback
  }
  if (status === 401 || status === 403) {
    return "API Key 无效或额度不足，请前往「AI 模型」检查 Key 格式与余额。";
  }
  if (status === 413) {
    return "文件较大，建议截取核心章节或直接上传关键页截图。";
  }
  if (status === 504 || status === 502) {
    return "云端模型响应超时，请稍后重试或切换模型线路。";
  }
  return `请求失败 (${status})：${text.slice(0, 180)}`;
}

export function formatFriendlyError(err: unknown): string {
  if (err instanceof DOMException && err.name === "AbortError") {
    return "请求超过 45 秒未响应，已自动中止。请重试或先保存 .astudio.json 工程文件。";
  }
  const msg = err instanceof Error ? err.message : String(err);
  if (/aborted|timeout/i.test(msg)) {
    return "请求超时（>45 秒），请检查网络或重试。";
  }
  if (/incorrect api key|invalid_api_key|authentication|401/i.test(msg)) {
    return "API Key 格式有误或已失效，请在「AI 模型 → 高级设置」重新核对。";
  }
  if (/insufficient_quota|rate_limit|429|quota/i.test(msg)) {
    return "当前 API Key 额度不足或触发限流，请切换其他 Key 或使用官方 Pro 兑换码。";
  }
  return msg.replace(/^Error:\s*/i, "");
}

export interface FeatureTierInfo {
  id: string;
  name: string;
  tier: "free" | "pro";
  badge: string;
  desc: string;
}

export interface CodePrefixPreset {
  prefix: string;
  label: string;
  channel: string;
}

export interface BillingStatus {
  hosted_ai_enabled: boolean;
  hosted_backend: string;
  model_label: string;
  purchase_note: string;
  plan_cost: number;
  require_code_for_hosted: boolean;
  feature_tiers?: FeatureTierInfo[];
  code_prefixes?: CodePrefixPreset[];
}

export interface RedeemCheckResult {
  valid: boolean;
  code: string;
  credits_left: number;
  credits_total: number;
  active: boolean;
  expired: boolean;
  label: string;
  expires_at: number | null;
  message: string;
}

export interface BillingReceipt {
  mode: string;
  code: string;
  cost: number;
  credits_left: number;
  credits_total: number;
}

export interface AdminCodeItem {
  code: string;
  label: string;
  credits_total: number;
  credits_left: number;
  active: boolean;
  expired: boolean;
  valid: boolean;
  created_at: number;
  expires_at: number | null;
  last_used_at: number | null;
}

async function jsonReq<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...buildAiHeaders(loadAiConfig()),
      ...(options?.headers || {}),
    },
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(extractApiError(res.status, text));
  }
  return res.json() as Promise<T>;
}

export async function fetchBillingStatus(): Promise<BillingStatus> {
  return jsonReq("/api/billing/status");
}

export async function checkAccessCode(code: string): Promise<RedeemCheckResult> {
  return jsonReq("/api/billing/redeem-check", {
    method: "POST",
    body: JSON.stringify({ code }),
  });
}

export async function adminGenerateCodes(
  adminSecret: string,
  payload: { count: number; credits: number; prefix?: string; label?: string; valid_days?: number | null },
): Promise<{ codes: AdminCodeItem[] }> {
  return jsonReq("/api/admin/codes/generate", {
    method: "POST",
    headers: { "X-Admin-Secret": adminSecret },
    body: JSON.stringify(payload),
  });
}

export async function adminListCodes(adminSecret: string): Promise<{ codes: AdminCodeItem[]; total: number }> {
  return jsonReq("/api/admin/codes", {
    headers: { "X-Admin-Secret": adminSecret },
  });
}

export async function adminSetCodeActive(
  adminSecret: string,
  code: string,
  active: boolean,
): Promise<{ ok: boolean; code: string; active: boolean }> {
  return jsonReq("/api/admin/codes/revoke", {
    method: "POST",
    headers: { "X-Admin-Secret": adminSecret },
    body: JSON.stringify({ code, active }),
  });
}

export interface FunnelDailyRow {
  date: string;
  home_visit: number;
  open_studio_or_import: number;
  click_export: number;
  click_get_code: number;
}

export async function fetchAdminFunnel(
  adminSecret: string,
  days = 14,
): Promise<{
  totals: { home_visit: number; open_studio_or_import: number; click_export: number; click_get_code: number };
  daily: FunnelDailyRow[];
}> {
  return jsonReq(`/api/admin/funnel?days=${days}`, {
    headers: { "X-Admin-Secret": adminSecret },
  });
}

export async function loadLiteratureSample(discipline = "general"): Promise<LiteratureExtractResult> {
  return jsonReq(`/api/literature/sample?discipline=${encodeURIComponent(discipline)}`, {
    method: "POST",
  });
}

export async function testAiConnection(cfg: AiConfig): Promise<{
  ok: boolean;
  backend: string;
  model: string;
  latency_ms: number;
  message: string;
  credits_left?: number;
  credits_total?: number;
}> {
  return jsonReq("/api/llm/test", {
    method: "POST",
    headers: buildAiHeaders(cfg),
  });
}

export async function fetchPalettes(): Promise<PaletteInfo[]> {
  const data = await jsonReq<{ palettes: PaletteInfo[] }>("/api/palettes");
  return data.palettes;
}

export async function fetchArchetypes(): Promise<ArchetypeInfo[]> {
  const data = await jsonReq<{ archetypes: ArchetypeInfo[] }>("/api/archetypes");
  return data.archetypes;
}

export async function fetchHealth(): Promise<HealthInfo> {
  return jsonReq("/api/health", { cache: "no-store" });
}

export async function fetchShowcasePlates(): Promise<ShowcasePlate[]> {
  const data = await jsonReq<{ plates: ShowcasePlate[] }>("/api/showcase/plates");
  return data.plates;
}

export async function fetchDisciplines(): Promise<{
  disciplines: DisciplineInfo[];
  origin_presets: OriginPresetInfo[];
  mech_modes: MechModeInfo[];
}> {
  return jsonReq("/api/disciplines");
}

export interface OutlineSlideItem {
  section_name: string;
  title: string;
  takeaway: string;
  bullets: string[];
  kpis: Array<{ value: string; label: string }>;
  compound_name?: string;
  smiles?: string;
  visual_mode: "2d" | "3d" | "chart" | "diagram";
  visual_style: string;
  layout_id: string;
}

export interface WordOutlineResult {
  title: string;
  summary: string;
  discipline?: string;
  discipline_name?: string;
  engine_used: string;
  skill_name: string;
  slide_count: number;
  content_slide_count: number;
  detected_compounds: Array<{ name: string; smiles: string }>;
  table_count: number;
  image_count: number;
  slides: OutlineSlideItem[];
  outline_markdown: string;
}

export async function summarizeOutlineFromFile(formData: FormData): Promise<WordOutlineResult> {
  const res = await fetch("/api/outline/from-file", {
    method: "POST",
    headers: buildAiHeaders(loadAiConfig()),
    body: formData,
  });
  if (!res.ok) {
    throw new Error(extractApiError(res.status, await res.text()));
  }
  return res.json();
}

export async function fetchWordOutlineSkill(): Promise<{
  name: string;
  version: string;
  content: string;
}> {
  return jsonReq("/api/skills/word-outline");
}

export async function planDeck(
  payload: {
    source_text: string;
    deck_title?: string;
    author: string;
    affiliation: string;
    advisor?: string;
    date_str?: string;
    scenario: ScenarioType;
    target_slide_count: number;
    palette_id: string;
    discipline?: string;
    is_proposal: boolean;
    design_style?: DesignStyle;
    cover_template?: CoverTemplateId;
    template_pack_id?: TemplatePackId;
    include_dividers?: boolean;
  },
  signal?: AbortSignal,
): Promise<{
  deck_spec: DeckSpec;
  artifact_urls: Record<string, string>;
  asset_urls: Record<string, AssetUrlBundle>;
  billing?: BillingReceipt | null;
}> {
  return jsonReq("/api/plan", { method: "POST", body: JSON.stringify(payload), signal });
}

export async function planDeckFromFile(
  formData: FormData,
  signal?: AbortSignal,
): Promise<{
  deck_spec: DeckSpec;
  artifact_urls: Record<string, string>;
  asset_urls: Record<string, AssetUrlBundle>;
  billing?: BillingReceipt | null;
}> {
  const res = await fetch("/api/plan/upload", {
    method: "POST",
    headers: buildAiHeaders(loadAiConfig()),
    body: formData,
    signal,
  });
  if (!res.ok) {
    throw new Error(extractApiError(res.status, await res.text()));
  }
  return res.json();
}

export async function regenerateFigure(payload: {
  deck_id: string;
  slide_no: number;
  palette_id: string;
  scenario: ScenarioType;
  is_proposal: boolean;
  figure_spec: FigureSpec;
  best_of_n?: number;
}): Promise<{ figure_spec: FigureSpec; asset_urls: Record<string, AssetUrlBundle> }> {
  return jsonReq("/api/figures/generate", { method: "POST", body: JSON.stringify(payload) });
}

export async function selectOrRefineFigure(payload: {
  deck_id: string;
  slide_no: number;
  palette_id: string;
  figure_spec: FigureSpec;
  asset_id?: string;
  selected_candidate_idx?: number;
  refinement_instruction?: string;
  archetype_override?: ArchetypeId;
  smiles_override?: string;
  fixed_bond_length_px?: number;
  highlight_atoms?: number[];
  origin_preset?: string;
  render_mode?: string;
  mech_mode_override?: string;
  chem_style_override?: string;
  style_3d_override?: string;
  rotation_deg_override?: number[];
  show_nonpolar_h_override?: boolean;
  plot_data_override?: Record<string, unknown>;
  mech_data_override?: Record<string, unknown>;
}): Promise<{ figure_spec: FigureSpec; asset_urls: Record<string, AssetUrlBundle> }> {
  return jsonReq("/api/figures/select-or-refine", { method: "POST", body: JSON.stringify(payload) });
}

export async function extractLiterature(formData: FormData): Promise<LiteratureExtractResult> {
  const res = await fetch("/api/literature/extract", { method: "POST", body: formData });
  if (!res.ok) {
    throw new Error(extractApiError(res.status, await res.text()));
  }
  return res.json();
}

export async function resplitLiteratureFigure(payload: {
  session_id: string;
  figure_id: string;
  mode: string;
  sensitivity?: number;
  custom_boxes?: number[][];
  discipline?: string;
}): Promise<{ figure: LiteratureFigure }> {
  return jsonReq("/api/literature/resplit", { method: "POST", body: JSON.stringify(payload) });
}

export async function applyLiteraturePanel(payload: {
  deck_id: string;
  slide_no: number;
  asset_id?: string;
  panel_rel_path: string;
  label?: string;
  sublabel?: string;
}): Promise<{ asset: Record<string, unknown>; png_url: string }> {
  return jsonReq("/api/literature/apply-panel", { method: "POST", body: JSON.stringify(payload) });
}

export async function buildDeckFromLiterature(payload: {
  session_id: string;
  selected_panels: Array<{ panel_rel_path: string; caption?: string; tag?: string }>;
  deck_title?: string;
  author?: string;
  affiliation?: string;
  advisor?: string;
  date_str?: string;
  scenario?: ScenarioType;
  target_slide_count?: number;
  palette_id?: string;
  discipline?: string;
  is_proposal?: boolean;
  design_style?: DesignStyle;
  cover_template?: CoverTemplateId;
  template_pack_id?: TemplatePackId;
  include_dividers?: boolean;
}): Promise<{
  deck_spec: DeckSpec;
  artifact_urls: Record<string, string>;
  asset_urls: Record<string, AssetUrlBundle>;
  billing?: BillingReceipt | null;
}> {
  return jsonReq("/api/literature/build-deck", { method: "POST", body: JSON.stringify(payload) });
}

export async function uploadCustomFigure(
  file: File,
  deckId: string,
  slideNo: number,
  assetId: string,
): Promise<{ asset: Record<string, unknown>; png_url: string }> {
  const fd = new FormData();
  fd.append("file", file);
  fd.append("deck_id", deckId);
  fd.append("slide_no", String(slideNo));
  fd.append("asset_id", assetId);
  const res = await fetch("/api/figures/upload", { method: "POST", body: fd });
  if (!res.ok) {
    throw new Error(`Upload figure failed: ${await res.text()}`);
  }
  return res.json();
}

export async function applyPaletteToDeck(
  deck_spec: DeckSpec,
  palette_id: string,
  rerender_figures = true,
): Promise<{
  deck_spec: DeckSpec;
  artifact_urls: Record<string, string>;
  asset_urls: Record<string, AssetUrlBundle>;
}> {
  return jsonReq("/api/palettes/apply", {
    method: "POST",
    body: JSON.stringify({ deck_spec, palette_id, rerender_figures }),
  });
}

export async function renderSlideLayersPreview(
  deck_spec: DeckSpec,
  slide_no: number,
  layers: string[],
  signal?: AbortSignal,
): Promise<{ preview_url: string }> {
  return jsonReq("/api/preview/slide", {
    method: "POST",
    body: JSON.stringify({ deck_spec, slide_no, layers }),
    signal,
  });
}

export async function buildPptx(
  deck_spec: DeckSpec,
  run_qa_loop = false,
  timeoutMs = 45000,
  institution_branding?: import("../utils/profileStorage").InstitutionBrandingPayload,
): Promise<{
  pptx_url: string;
  pptx_filename?: string;
  is_memory_blob?: boolean;
  deck_spec_url: string;
  preview_urls: string[];
  audit_report: AuditReport;
}> {
  const controller = new AbortController();
  const timer = window.setTimeout(() => controller.abort(), timeoutMs);
  try {
    const raw = await jsonReq<{
      pptx_url?: string | null;
      pptx_base64?: string | null;
      pptx_filename?: string | null;
      deck_spec_url: string;
      preview_urls: string[];
      audit_report: AuditReport;
    }>("/api/build/pptx", {
      method: "POST",
      body: JSON.stringify({
        deck_spec,
        run_qa_loop,
        ...(institution_branding ? { institution_branding } : {}),
      }),
      signal: controller.signal,
    });
    if (raw.pptx_base64) {
      const bin = window.atob(raw.pptx_base64);
      const bytes = new Uint8Array(bin.length);
      for (let i = 0; i < bin.length; i++) {
        bytes[i] = bin.charCodeAt(i);
      }
      const blob = new Blob([bytes], {
        type: "application/vnd.openxmlformats-officedocument.presentationml.presentation",
      });
      const blobUrl = URL.createObjectURL(blob);
      return {
        pptx_url: blobUrl,
        pptx_filename: raw.pptx_filename || `${deck_spec.meta.deck_id}.pptx`,
        is_memory_blob: true,
        deck_spec_url: raw.deck_spec_url,
        preview_urls: raw.preview_urls || [],
        audit_report: raw.audit_report,
      };
    }
    return {
      pptx_url: raw.pptx_url || "",
      pptx_filename: raw.pptx_filename || `${deck_spec.meta.deck_id}.pptx`,
      is_memory_blob: false,
      deck_spec_url: raw.deck_spec_url,
      preview_urls: raw.preview_urls || [],
      audit_report: raw.audit_report,
    };
  } finally {
    window.clearTimeout(timer);
  }
}

export interface TemplateShowcaseGridItem {
  id: TemplatePackId;
  name: string;
  short_title: string;
  subtitle: string;
  recommended_palette_id: string;
  active_palette_id: string;
  signature_colors: string[];
  page_count: number;
  cover_slide: TemplatePreviewPage | null;
  mini_slides: TemplatePreviewPage[];
  all_pages: TemplatePreviewPage[];
}

export async function fetchTemplateShowcaseGrid(
  discipline = "general",
  palette_id?: string,
): Promise<{ discipline: string; packs: TemplateShowcaseGridItem[] }> {
  const qs = new URLSearchParams({ discipline });
  if (palette_id) qs.set("palette_id", palette_id);
  return jsonReq(`/api/templates/showcase-grid?${qs.toString()}`);
}

export async function syncWordToPptx(
  file: File,
  deckId: string,
  opts?: {
    deckSpec?: DeckSpec;
    institutionBranding?: Record<string, unknown> | null;
  },
): Promise<{
  updated_slides: number[];
  synced_pptx_url: string;
  pptx_filename?: string;
  is_memory_blob?: boolean;
}> {
  const fd = new FormData();
  fd.append("docx_file", file);
  fd.append("deck_id", deckId);
  if (opts?.deckSpec) {
    fd.append("deck_spec_json", JSON.stringify(opts.deckSpec));
  }
  if (opts?.institutionBranding) {
    fd.append("institution_branding_json", JSON.stringify(opts.institutionBranding));
  }
  const res = await fetch("/api/sync/word", { method: "POST", body: fd });
  if (!res.ok) {
    throw new Error(extractApiError(res.status, await res.text()));
  }
  const raw = (await res.json()) as {
    updated_slides: number[];
    synced_pptx_url?: string | null;
    synced_pptx_base64?: string | null;
    pptx_filename?: string;
  };
  if (raw.synced_pptx_base64) {
    const bin = window.atob(raw.synced_pptx_base64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    const blob = new Blob([bytes], {
      type: "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    });
    return {
      updated_slides: raw.updated_slides || [],
      synced_pptx_url: URL.createObjectURL(blob),
      pptx_filename: raw.pptx_filename || `${deckId}_synced.pptx`,
      is_memory_blob: true,
    };
  }
  return {
    updated_slides: raw.updated_slides || [],
    synced_pptx_url: raw.synced_pptx_url || "",
    pptx_filename: raw.pptx_filename || `${deckId}_synced.pptx`,
    is_memory_blob: false,
  };
}

export async function exportDeckWordOutline(deck: DeckSpec): Promise<void> {
  const res = await fetch("/api/export/word-outline", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ deck_spec: deck }),
  });
  if (!res.ok) {
    throw new Error(extractApiError(res.status, await res.text()));
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  const stem = (deck.meta.deck_title || deck.meta.deck_id || "academic_outline")
    .replace(/[\\/:*?"<>|]/g, "_")
    .slice(0, 42);
  a.href = url;
  a.download = `${stem}_outline.docx`;
  a.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1200);
}

export async function fetchTemplatePacks(): Promise<TemplatePackInfo[]> {
  const res = await jsonReq<{ templates: TemplatePackInfo[] }>("/api/templates");
  return res.templates;
}

export async function fetchTemplatePoster(
  template_pack_id: TemplatePackId,
  palette_id?: string,
  discipline = "chem_pharma",
): Promise<{
  template_pack_id: TemplatePackId;
  palette_id: string;
  page_count: number;
  left_thumbs: TemplatePreviewPage[];
  hero_slides: TemplatePreviewPage[];
}> {
  return jsonReq("/api/templates/poster", {
    method: "POST",
    body: JSON.stringify({ template_pack_id, palette_id, discipline }),
  });
}

export async function previewTemplatePack(
  template_pack_id: TemplatePackId,
  palette_id?: string,
  discipline = "chem_pharma",
  template_variant?: string,
): Promise<{
  template_pack_id: TemplatePackId;
  palette_id: string;
  page_count: number;
  deck_spec: DeckSpec;
  artifact_urls: Record<string, string>;
  pages: TemplatePreviewPage[];
}> {
  return jsonReq("/api/templates/preview-pack", {
    method: "POST",
    body: JSON.stringify({
      template_pack_id,
      palette_id,
      discipline,
      ...(template_variant ? { template_variant } : {}),
    }),
  });
}

export async function loadTemplateSkeleton(
  template_pack_id: TemplatePackId,
  palette_id?: string,
  discipline = "chem_pharma",
  timeoutMs = 45000,
  template_variant?: string,
): Promise<{
  deck_spec: DeckSpec;
  artifact_urls: Record<string, string>;
  asset_urls: Record<string, AssetUrlBundle>;
}> {
  const controller = new AbortController();
  const timer = window.setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await jsonReq("/api/templates/skeleton", {
      method: "POST",
      body: JSON.stringify({
        template_pack_id,
        palette_id,
        discipline,
        ...(template_variant ? { template_variant } : {}),
      }),
      signal: controller.signal,
    });
  } finally {
    window.clearTimeout(timer);
  }
}

export async function applyTemplatePack(
  deck_spec: DeckSpec,
  template_pack_id: TemplatePackId,
  palette_id?: string,
  rerender_figures = false,
  design_style?: DesignStyle,
  cover_template?: CoverTemplateId,
  opts?: {
    activeSlideNo?: number;
    fastPreview?: boolean;
    templateVariant?: string;
    timeoutMs?: number;
  },
): Promise<{
  deck_spec: DeckSpec;
  artifact_urls: Record<string, string>;
  asset_urls: Record<string, AssetUrlBundle>;
  pending_slides?: number[];
}> {
  const controller = new AbortController();
  const timeoutMs = opts?.timeoutMs ?? 25000;
  const timer = window.setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await jsonReq("/api/templates/apply", {
      method: "POST",
      body: JSON.stringify({
        deck_spec,
        template_pack_id,
        palette_id,
        rerender_figures,
        ...(design_style ? { design_style } : {}),
        ...(cover_template ? { cover_template } : {}),
        ...(opts?.activeSlideNo ? { active_slide_no: opts.activeSlideNo } : {}),
        ...(opts?.fastPreview ? { fast_preview: true } : {}),
        ...(opts?.templateVariant ? { template_variant: opts.templateVariant } : {}),
      }),
      signal: controller.signal,
    });
  } finally {
    window.clearTimeout(timer);
  }
}

export async function fetchPaperFigureSkill(): Promise<{
  name: string;
  version: string;
  content: string;
  presets: PaperFigurePresetInfo[];
}> {
  return jsonReq("/api/skills/paper-to-figure");
}

export async function generatePaperFigures(
  formData: FormData,
): Promise<PaperFigureGenerateResult & { billing?: BillingReceipt | null }> {
  const res = await fetch("/api/paper-figure/generate", {
    method: "POST",
    headers: buildAiHeaders(loadAiConfig()),
    body: formData,
  });
  if (!res.ok) {
    throw new Error(extractApiError(res.status, await res.text()));
  }
  return res.json();
}

export async function applyPaperFigureToSlide(payload: {
  deck_id: string;
  slide_no: number;
  asset_id?: string;
  figure_rel_path: string;
  label?: string;
  sublabel?: string;
}): Promise<{ asset: Record<string, unknown>; png_url: string }> {
  return jsonReq("/api/paper-figure/apply", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function fetchProviderModels(
  cfg: AiConfig,
  forFigure = false,
): Promise<{ ok: boolean; provider: string; models: string[]; message: string }> {
  const provider = forFigure ? cfg.figureProvider : cfg.provider;
  const apiKey = forFigure
    ? cfg.figureApiKey.trim() || (cfg.provider === cfg.figureProvider ? cfg.apiKey.trim() : "")
    : cfg.apiKey.trim();
  const baseUrl = forFigure ? cfg.figureBaseUrl.trim() : cfg.baseUrl.trim();
  const res = await fetch("/api/models/list", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...buildAiHeaders(cfg),
    },
    body: JSON.stringify({
      provider,
      api_key: apiKey,
      base_url: baseUrl,
      for_figure: forFigure,
    }),
  });
  if (!res.ok) {
    throw new Error(extractApiError(res.status, await res.text()));
  }
  return res.json();
}
