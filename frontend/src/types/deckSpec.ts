export type ScenarioType = "defense" | "midterm" | "group_meeting" | "literature_review";
export type DisciplineId =
  | "chem_pharma"
  | "bio_life"
  | "clinical_med"
  | "materials_energy"
  | "cs_engineering"
  | "social_econ";
export type DisciplineOptionId = "auto" | DisciplineId;

export interface DisciplinePillar {
  num: string;
  title: string;
  desc: string;
}

export interface QuickCompound {
  name: string;
  smiles: string;
}

export interface DisciplineInfo {
  id: DisciplineId;
  name: string;
  short_name: string;
  monogram: string;
  description: string;
  default_affiliation: string;
  cover_tagline: string;
  default_palette_id: string;
  supports_molecules: boolean;
  recommended_origin_presets: string[];
  recommended_mech_modes: string[];
  sample_title: string;
  sample_outline: string;
  en_kicker?: string;
  hero_title?: string;
  hero_subtitle?: string;
  capability_pillars?: DisciplinePillar[];
  primary_engines?: string[];
  figure_panel_categories?: string[];
  layout_labels?: Record<string, string>;
  quick_compounds?: QuickCompound[];
}

export interface HealthInfo {
  status: string;
  version: string;
  build_sha?: string;
  hosted_ai_enabled?: boolean;
}

export interface ShowcasePlate {
  discipline_id: DisciplineId;
  name: string;
  short_name: string;
  monogram: string;
  palette_id: string;
  caption: string;
  preview_url?: string | null;
}

export interface LiteraturePanel {
  panel_id: string;
  label: string;
  bbox_px: number[];
  bbox_norm: number[];
  width: number;
  height: number;
  png_path: string;
  rel_path: string;
  png_url?: string | null;
  panel_tag: string;
}

export interface LiteratureFigure {
  figure_id: string;
  page_no: number;
  caption: string;
  orig_path: string;
  orig_rel_path: string;
  orig_url?: string | null;
  width: number;
  height: number;
  is_composite: boolean;
  split_mode: string;
  panels: LiteraturePanel[];
}

export interface LiteratureExtractResult {
  session_id: string;
  title: string;
  detected_discipline: DisciplineId;
  raw_text_preview: string;
  figures: LiteratureFigure[];
}

export interface OriginPresetInfo {
  id: string;
  label: string;
  discipline: DisciplineId;
  group: string;
}

export interface MechModeInfo {
  id: string;
  label: string;
  discipline: DisciplineId;
  group: string;
}
export type DesignStyle = "defense_modular" | "consulting_editorial" | "zero_fill_frameless";
export type TemplatePackId =
  | "editorial_precision"
  | "modular_defense"
  | "executive_minimal"
  | "journal_2026_tabs"
  | "sidebar_arch_curve"
  | "glassmorphism_lumen"
  | "morandi_atelier"
  | "bento_grid_pro"
  | "journal_spine_editorial"
  | "consulting_mental_models";

export interface TemplatePackPageMeta {
  slide_no: number;
  kind: string;
  title: string;
  section_name: string;
  layout_id?: LayoutId | null;
}

export interface TemplatePackInfo {
  id: TemplatePackId;
  name: string;
  short_title: string;
  subtitle: string;
  description: string;
  cover_template: CoverTemplateId;
  header_variant:
    | "nav_tabs"
    | "diamond_minimal"
    | "trapezoid_hang"
    | "top_tab_cards"
    | "left_sidebar"
    | "solid_bar"
    | "editorial"
    | "glass_capsule"
    | "morandi_journal"
    | "bento_pills"
    | "journal_spine"
    | "consulting_watermark";
  design_style: DesignStyle;
  recommended_palette_id: string;
  signature_colors?: string[];
  theme_tags: string[];
  page_count: number;
  content_layouts: LayoutId[];
  pages: TemplatePackPageMeta[];
}

export interface TemplatePreviewPage {
  slide_no: number;
  slide_type: SlideType;
  layout_id: LayoutId;
  title: string;
  section_name: string;
  preview_url: string;
  thumb_url?: string;
}

export interface TemplatePosterResult {
  template_pack_id: TemplatePackId;
  palette_id: string;
  page_count: number;
  left_thumbs: TemplatePreviewPage[];
  hero_slides: TemplatePreviewPage[];
}
export type CoverTemplateId =
  | "hero_band_bottom_bar"
  | "top_bottom_bands_framed"
  | "floating_rounded_hero_card"
  | "left_aligned_rounded_panel"
  | "chevron_v_cut_banner"
  | "cover_glass_aurora"
  | "cover_morandi_editorial"
  | "cover_bento_mosaic"
  | "cover_journal_spine"
  | "cover_consulting_model";

export const COVER_TEMPLATE_OPTIONS: Array<{ id: CoverTemplateId; name: string; desc: string }> = [
  { id: "hero_band_bottom_bar", name: "01 · 白框底栏", desc: "白底内框 + 底部信息带" },
  { id: "floating_rounded_hero_card", name: "02 · 菱徽圆角白卡", desc: "菱形徽标 + 圆角白卡 + 双列底栏" },
  { id: "top_bottom_bands_framed", name: "03 · 双框主屏", desc: "上幅双线色块 + 底部白条" },
  { id: "left_aligned_rounded_panel", name: "04 · 刊印年份色带", desc: "居中色带 + 2026 水印" },
  { id: "chevron_v_cut_banner", name: "05 · 圆弧穹顶", desc: "对称拱顶弧线 + 白底排印" },
  { id: "cover_glass_aurora", name: "06 · 玻璃拟态极光", desc: "弥散柔光底图 + 84% 磨砂主卡" },
  { id: "cover_morandi_editorial", name: "07 · 莫兰迪杂志切割", desc: "鼠尾草与灰粉切割 + 衬线标题" },
  { id: "cover_bento_mosaic", name: "08 · Bento 数据拼装", desc: "深墨主指标砖 + 精密圆角网格" },
  { id: "cover_journal_spine", name: "09 · 蓝白学术开题风", desc: "蓝白斜切学术封面 + 渐变主标框 + 科研徽章" },
  { id: "cover_consulting_model", name: "10 · 咨询战略思维模型", desc: "极简封面框架 + 水印编号 + 钴蓝砖红对比" },
];
export type SlideType = "cover" | "toc" | "part_divider" | "content" | "closing";
export type LayoutId =
  | "cover"
  | "toc"
  | "part_divider"
  | "frameless_63_37"
  | "split_50_50"
  | "flow_30_46_20"
  | "dual_wing_28_38_28"
  | "full_roadmap"
  | "three_line_table"
  | "lit_overview_dual_card"
  | "mechanism_3col_flow"
  | "data_dashboard_table"
  | "bg_top_summary_3box"
  | "pain_points_left_arrows"
  | "fig_left_3step_chain"
  | "vs_center_wing"
  | "roadmap_layered_matrix"
  | "timeline_chevron_flow"
  | "quadrant_2x2_matrix"
  | "hub_spoke_radial"
  | "dual_compare_cards"
  | "tri_column_showcase"
  | "bento_mosaic_grid"
  | "funnel_screening_flow"
  | "step_ladder_evolution"
  | "swimlane_roadmap_grid"
  | "fishbone_cause_matrix"
  | "concentric_target_layers"
  | "pdf_summary_left2_rightfig"
  | "pdf_butterfly_vs"
  | "pdf_dual_header_fig_cards"
  | "pdf_donut_3sector_right"
  | "pdf_banner_dualfig_bottom"
  | "pdf_center_fig_dual_wings"
  | "pdf_radial_4corner_ring"
  | "pdf_tri_column_fig_cards"
  | "pdf_gantt_5yr_matrix"
  | "pdf_ascending_4step_timeline"
  | "pdf_left_hero_fig_right_3stack"
  | "fg_spine_research_roadmap"
  | "fg_academic_venn_wings"
  | "fg_radial_6method_hub"
  | "fg_swimlane_6stage_exp"
  | "fg_dual_branch_tree"
  | "fg_semicircle_3sector"
  | "fg_spine_multi_panel_data"
  | "fg_dual_result_compare"
  | "fg_mechanism_4step_strip"
  | "fg_spine_three_line_table"
  | "fg_quadrant_cross_4box"
  | "fg_z_zigzag_route"
  | "fg_spine_synthesis_card"
  | "fg_value_creation_matrix"
  | "fg_first_principles_5step"
  | "fg_formula_fraction_card"
  | "fg_swot_windmill_4box"
  | "fg_porter_5forces_pentagon"
  | "fg_u_shape_thinking"
  | "fg_kpi_ring_4col"
  | "fg_lever_table_savings"
  | "fg_butterfly_vs_bars"
  | "fg_funnel_aarrr_metrics"
  | "fg_pyramid_3d_layers"
  | "fg_risk_response_pills"
  | "fg_6step_chevron_flow"
  | "closing";

export type ArchetypeId =
  | "A01_cutaway_reactor_zoom"
  | "A02_dispersion_contrast"
  | "A03_editorial_vector"
  | "A04_cylview_3d"
  | "A05_chemdraw_halo"
  | "A06_origin_suite"
  | "A07_vesta_split"
  | "A08_multiscale_line"
  | "A09_sunburst_pathway"
  | "A10_vector_cycle";

export type EngineType =
  | "chemdraw_rdkit"
  | "cylview_3d"
  | "origin_plot"
  | "sci3d_art"
  | "vector_mech"
  | "uploaded_image";

export interface PaletteTokens {
  s1: string;
  s2: string;
  s3: string;
  s4: string;
  s5: string;
  s6: string;
  ink: string;
  muted: string;
  line: string;
  alert: string;
}

export interface PaletteInfo {
  id: string;
  name: string;
  category: string;
  description: string;
  series: string[];
  tokens: PaletteTokens;
  material_prompt_terms: string;
}

export interface ArchetypeInfo {
  id: ArchetypeId;
  name: string;
  engines: EngineType[];
}

export interface AssetCandidate {
  candidate_id: string;
  png_path: string;
  raw_png_path?: string | null;
  ocr_text_count: number;
  vlm_aesthetic_score: number;
  passed: boolean;
  prompt_used?: string | null;
  critique_notes: string[];
}

export interface AssetQAResult {
  ocr_text_count: number;
  vlm_aesthetic_score: number;
  scientific_accuracy_ok: boolean;
  alpha_cleanliness_score: number;
  palette_harmony_score: number;
  passed: boolean;
  diagnostics: string[];
  rounds_run: number;
}

export interface FigureAsset {
  asset_id: string;
  engine: EngineType;
  label?: string | null;
  sublabel?: string | null;
  norm_box: number[];
  physical_width_in?: number | null;
  physical_height_in?: number | null;
  smiles?: string | null;
  fixed_bond_length_px: number;
  highlight_atoms: number[];
  highlight_bonds: number[];
  highlight_rings: boolean;
  highlight_halo_token: string;
  heteroatom_theme_sync: boolean;
  drug_burgundy: boolean;
  chem_style?: string;
  style_3d?: string;
  show_nonpolar_h?: boolean | null;
  rotation_deg: number[];
  outline_stroke: string;
  preset?: string | null;
  plot_data: Record<string, unknown>;
  data_verified: boolean;
  render_mode: string;
  scene_description?: string | null;
  prompt_compiled?: string | null;
  refinement_note?: string | null;
  alpha_matting: boolean;
  best_of_n: number;
  mech_mode?: string | null;
  mech_data: Record<string, unknown>;
  candidates: AssetCandidate[];
  selected_candidate_idx: number;
  qa_result: AssetQAResult;
  png_path?: string | null;
  svg_path?: string | null;
  cdxml_path?: string | null;
  sdf_path?: string | null;
  csv_path?: string | null;
}

export interface NativeOverlay {
  type:
    | "zoom_lens_frame"
    | "arrow"
    | "dashed_connector"
    | "reaction_arrow"
    | "badge_label"
    | "plus_sign"
    | "contrast_check"
    | "divider";
  source_circle_in?: number[] | null;
  target_circle_in?: number[] | null;
  from?: number[] | null;
  to?: number[] | null;
  pos_in?: number[] | null;
  style: string;
  label?: string | null;
  color_token: string;
  status?: "pass" | "fail" | null;
}

export interface FigureSpec {
  figure_id: string;
  required: boolean;
  archetype: ArchetypeId;
  visual_story_scale: string;
  palette_sync: boolean;
  box_in: { left: number; top: number; width: number; height: number };
  assets: FigureAsset[];
  native_overlays: NativeOverlay[];
  caption: string;
  overall_qa_score: number;
  qa_passed: boolean;
}

export interface KpiItem {
  value: string;
  label: string;
  color_token: string;
}

export interface InsightItem {
  index: string;
  heading: string;
  body: string;
  highlight?: string | null;
}

export interface TableDataSpec {
  headers: string[];
  rows: string[][];
  caption?: string;
  highlight_best?: boolean;
  best_mode?: "auto" | "max" | "min";
  align_significance?: boolean;
}

export type ColumnRatioPreset = "50:50" | "60:40" | "65:35";

export interface SlideSpec {
  slide_no: number;
  slide_type: SlideType;
  layout_id: LayoutId;
  section_name: string;
  eyebrow: string;
  title: string;
  takeaway: string;
  figure_spec?: FigureSpec | null;
  kpis: KpiItem[];
  insights: InsightItem[];
  table_data?: TableDataSpec | null;
  toc_items: string[];
  footer_left: string;
  speaker_notes: string;
  citation?: string | null;
  column_ratio?: ColumnRatioPreset | null;
  figure_scale?: number;
  body_font_pt?: number | null;
  header_variant?:
    | "nav_tabs"
    | "diamond_minimal"
    | "trapezoid_hang"
    | "top_tab_cards"
    | "left_sidebar"
    | "solid_bar"
    | "editorial"
    | "glass_capsule"
    | "morandi_journal"
    | "bento_pills"
    | "journal_spine"
    | "consulting_watermark";
  takeaway_badge?: string | null;
  bottom_banner?: Record<string, unknown> | null;
  mermaid_code?: string | null;
  icon_tokens?: string[];
  diagram_data?: Record<string, unknown>;
}

export interface DeckMeta {
  deck_id: string;
  deck_title: string;
  deck_subtitle: string;
  author: string;
  affiliation: string;
  advisor?: string;
  date_str?: string;
  university_zh?: string;
  university_en?: string;
  department?: string;
  scenario: ScenarioType;
  target_slide_count: number;
  palette_id: string;
  discipline?: DisciplineId;
  monogram?: string | null;
  major_label?: string | null;
  is_proposal: boolean;
  design_style?: DesignStyle;
  cover_template?: CoverTemplateId;
  template_pack_id?: TemplatePackId;
  content_source?: string;
  is_synthetic_demo?: boolean;
  demo_doc_id?: string | null;
  visual_theme?: string;
}

export interface LockedStandards {
  fonts?: { ea: string; latin: string; heading_ea?: string; mono?: string };
  min_pt?: { body: number; chart_caption: number };
}

export interface DeckSpec {
  schema: string;
  meta: DeckMeta;
  locked_standards?: LockedStandards;
  slides: SlideSpec[];
}

export interface AuditViolation {
  slide_no: number;
  rule: string;
  severity: "error" | "warning";
  message: string;
}

export interface AuditReport {
  passed: boolean;
  pptx_path?: string | null;
  total_slides: number;
  content_slides: number;
  filled_body_boxes: number;
  min_body_pt_observed: number;
  min_any_pt_observed: number;
  unicode_sub_sup_count: number;
  auto_fixed_sub_sup_count?: number;
  missing_xml_font_runs: number;
  slides_missing_figure: number[];
  slides_below_qa_score: number[];
  full_slide_baked_images: number[];
  overlap_count: number;
  out_of_bounds_count: number;
  violations: AuditViolation[];
}

export interface AssetUrlBundle {
  png_url?: string | null;
  svg_url?: string | null;
  cdxml_url?: string | null;
  sdf_url?: string | null;
  csv_url?: string | null;
  candidates?: Array<{
    candidate_id: string;
    png_url?: string | null;
    ocr_text_count: number;
    vlm_aesthetic_score: number;
    passed: boolean;
  }>;
}

export interface MorandiPreset {
  id: string;
  name: string;
  shortName: string;
  primary: string;
  accent: string;
  desc: string;
  swatches: string[];
}

export const MORANDI_EDITORIAL_PRESETS: MorandiPreset[] = [
  {
    id: "custom_2E475D_7D96A8",
    name: "雾岚深蓝",
    shortName: "雾岚深蓝",
    primary: "#2E475D",
    accent: "#7D96A8",
    desc: "低饱和雾蓝 · 理性答辩",
    swatches: ["#2E475D", "#4E687E", "#7D96A8", "#B5C5D1", "#E7EDF2"],
  },
  {
    id: "custom_5B4E6E_9E93B0",
    name: "暮紫灰岚",
    shortName: "暮紫灰岚",
    primary: "#5B4E6E",
    accent: "#9E93B0",
    desc: "烟紫灰岚 · 极简叙事",
    swatches: ["#5B4E6E", "#76698A", "#9E93B0", "#CBC5D6", "#F0EEF4"],
  },
  {
    id: "custom_7A4A48_B08A7E",
    name: "檀棕绛灰",
    shortName: "檀棕绛灰",
    primary: "#7A4A48",
    accent: "#B08A7E",
    desc: "温润檀棕 · 临床与人文",
    swatches: ["#7A4A48", "#966964", "#B08A7E", "#D6BEB6", "#F4ECE9"],
  },
  {
    id: "custom_3A5B56_7E9E97",
    name: "苍松雾绿",
    shortName: "苍松雾绿",
    primary: "#3A5B56",
    accent: "#7E9E97",
    desc: "松烟青绿 · 生医与顶刊",
    swatches: ["#3A5B56", "#597A74", "#7E9E97", "#B8CCC7", "#EAF1EF"],
  },
  {
    id: "custom_6E5B43_B49D7E",
    name: "暖岩砂金",
    shortName: "暖岩砂金",
    primary: "#6E5B43",
    accent: "#B49D7E",
    desc: "暖岩砂金 · 工程与博士",
    swatches: ["#6E5B43", "#8B765B", "#B49D7E", "#D7C8B5", "#F4EFE9"],
  },
];

const LEGACY_MORANDI_NAMES: Record<string, string> = {
  custom_465169_8f97ad: "烟岚黛青",
  custom_364654_8d7b68: "石墨砂金",
};

export const DISCIPLINE_SPECIMEN_PACK_MAP: Record<
  DisciplineId,
  { packId: TemplatePackId; paletteId: string }
> = {
  cs_engineering: { packId: "journal_2026_tabs", paletteId: "custom_5B4E6E_9E93B0" },
  bio_life: { packId: "modular_defense", paletteId: "custom_3A5B56_7E9E97" },
  clinical_med: { packId: "executive_minimal", paletteId: "custom_7A4A48_B08A7E" },
  materials_energy: { packId: "sidebar_arch_curve", paletteId: "custom_6E5B43_B49D7E" },
  social_econ: { packId: "executive_minimal", paletteId: "custom_7A4A48_B08A7E" },
  chem_pharma: { packId: "editorial_precision", paletteId: "custom_2E475D_7D96A8" },
};

function normalizeHex6(raw: string, fallback = "2E475D"): string {
  const clean = (raw || "").trim().replace(/^#/, "");
  return /^[0-9A-Fa-f]{6}$/.test(clean) ? clean.toUpperCase() : fallback;
}

function mixWithWhite(hexStr: string, factor: number): string {
  const h = normalizeHex6(hexStr);
  const r = parseInt(h.slice(0, 2), 16);
  const g = parseInt(h.slice(2, 4), 16);
  const b = parseInt(h.slice(4, 6), 16);
  const nr = Math.round(r + (255 - r) * factor);
  const ng = Math.round(g + (255 - g) * factor);
  const nb = Math.round(b + (255 - b) * factor);
  return `#${nr.toString(16).padStart(2, "0").toUpperCase()}${ng.toString(16).padStart(2, "0").toUpperCase()}${nb.toString(16).padStart(2, "0").toUpperCase()}`;
}

export function parsePaletteIdMeta(paletteId: string): {
  baseId: string;
  primaryIdx: number;
  customPrimary?: string;
  customAlert?: string;
} {
  const raw = (paletteId || "custom_2E475D_7D96A8").trim();
  if (raw.toLowerCase().startsWith("custom_")) {
    const parts = raw.slice(7).split("_").filter(Boolean);
    const pHex = parts[0] && /^[0-9A-Fa-f]{6}$/.test(parts[0]) ? `#${parts[0].toUpperCase()}` : "#2E475D";
    const aHex = parts[1] && /^[0-9A-Fa-f]{6}$/.test(parts[1]) ? `#${parts[1].toUpperCase()}` : undefined;
    return { baseId: raw, primaryIdx: 0, customPrimary: pHex, customAlert: aHex };
  }
  const m = raw.match(/^(.*)__p([0-4])$/);
  if (m) {
    return { baseId: m[1], primaryIdx: Number(m[2]) };
  }
  return { baseId: raw, primaryIdx: 0 };
}

export function buildCustomHexRamp(hex: string, alertHex?: string): string[] {
  const h = normalizeHex6(hex);
  const base = `#${h}`;
  const r = parseInt(h.slice(0, 2), 16);
  const g = parseInt(h.slice(2, 4), 16);
  const b = parseInt(h.slice(4, 6), 16);
  const luma = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0;
  const s1 = luma > 0.72
    ? `#${Math.round(r * 0.75).toString(16).padStart(2, "0")}${Math.round(g * 0.75).toString(16).padStart(2, "0")}${Math.round(b * 0.75).toString(16).padStart(2, "0")}`.toUpperCase()
    : base;
  const s6 = alertHex && /^[0-9A-Fa-f]{6}$/.test(alertHex.replace(/^#/, ""))
    ? `#${normalizeHex6(alertHex)}`
    : mixWithWhite(s1, 0.86);
  return [
    s1,
    mixWithWhite(s1, 0.22),
    mixWithWhite(s1, 0.44),
    mixWithWhite(s1, 0.68),
    s6,
  ];
}

export function resolvePaletteAccent(paletteId: string, palettes: PaletteInfo[]): string {
  const meta = parsePaletteIdMeta(paletteId);
  if (meta.customPrimary) {
    return buildCustomHexRamp(meta.customPrimary, meta.customAlert)[0];
  }
  const found = palettes.find((p) => p.id === meta.baseId);
  if (!found) return "#2E475D";
  const seq = found.series?.length ? found.series : [found.tokens?.s1 || "#2E475D"];
  return seq[meta.primaryIdx % seq.length] || found.tokens?.s1 || "#2E475D";
}

export function resolvePaletteTint(paletteId: string, palettes: PaletteInfo[]): string {
  const meta = parsePaletteIdMeta(paletteId);
  if (meta.customPrimary) {
    return buildCustomHexRamp(meta.customPrimary, meta.customAlert)[3];
  }
  const found = palettes.find((p) => p.id === meta.baseId);
  return found?.tokens?.s4 || "#9DB2C2";
}

export function formatPaletteLabel(paletteId: string, palettes: PaletteInfo[]): string {
  const normalized = (paletteId || "").trim();
  const morandi = MORANDI_EDITORIAL_PRESETS.find((m) => m.id.toLowerCase() === normalized.toLowerCase());
  if (morandi) return morandi.name;
  const legacyName = LEGACY_MORANDI_NAMES[normalized.toLowerCase()];
  if (legacyName) return legacyName;
  const meta = parsePaletteIdMeta(normalized);
  if (meta.customPrimary) {
    return meta.customAlert ? `${meta.customPrimary} + ${meta.customAlert}` : meta.customPrimary;
  }
  const found = palettes.find((p) => p.id === meta.baseId);
  if (!found) return paletteId;
  return meta.primaryIdx > 0 ? `${found.name} · 主色#${meta.primaryIdx + 1}` : found.name;
}

export interface PaperFigurePresetInfo {
  id: string;
  name: string;
  tag: string;
  desc: string;
}

export interface GeneratedPaperFigure {
  figure_id: string;
  figure_type: string;
  title: string;
  caption: string;
  engine: string;
  width: number;
  height: number;
  rel_path: string;
  png_url?: string | null;
  source_urls: Record<string, string>;
  prompt_blueprint: string;
}

export interface PaperFigureGenerateResult {
  session_id: string;
  paper_title: string;
  detected_discipline: DisciplineId;
  discipline_name: string;
  palette_id: string;
  figure_type: string;
  engine_used: string;
  prompt_blueprint: string;
  figures: GeneratedPaperFigure[];
}
