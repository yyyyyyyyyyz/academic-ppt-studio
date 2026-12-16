import { buildAiHeaders, loadAiConfig } from "../types/aiConfig";
import type { BillingReceipt } from "./client";

export interface MechanismZone {
  id: string;
  title: string;
  zone_kind: string;
}

export type MechanismIconType =
  | "small_molecule"
  | "receptor"
  | "protein"
  | "cell"
  | "nanoparticle"
  | "mitochondria"
  | "dna_rna"
  | "catalyst"
  | "antibody"
  | "assay"
  | "outcome";

export type MechanismEmphasis = "normal" | "primary" | "inhibitor" | "alert";
export type MechanismEdgeKind = "activation" | "inhibition" | "transport" | "indirect";

export interface MechanismNode {
  id: string;
  label: string;
  sublabel: string;
  zone_id: string;
  icon_type: MechanismIconType;
  emphasis: MechanismEmphasis;
  smiles?: string;
}

export interface MechanismEdge {
  source: string;
  target: string;
  kind: MechanismEdgeKind;
  label: string;
}

export interface MechanismCompound {
  name: string;
  smiles: string;
  role: string;
}

export interface MechanismBlueprint {
  title: string;
  subtitle: string;
  figure_type: string;
  style_preset: string;
  canvas_aspect: string;
  audience: string;
  palette_id: string;
  label_mode: "short_labels" | "unlabeled_overlay";
  zones: MechanismZone[];
  nodes: MechanismNode[];
  edges: MechanismEdge[];
  steps: string[];
  compounds: MechanismCompound[];
  exact_labels: string[];
  legend_zh: string;
  legend_en: string;
  blender_scene: string;
  refinement_notes: string[];
  compiled_prompt: string;
}

export interface MechanismRenderedVersion {
  version_id: string;
  version_no: number;
  title: string;
  rel_path: string;
  png_url: string | null;
  width: number;
  height: number;
  engine: string;
  source_urls: Record<string, string>;
  compiled_prompt: string;
  qa_notes: string[];
  created_at: string;
}

export interface MechanismPresetOption {
  id: string;
  name: string;
  tag?: string;
  desc: string;
}

export interface MechanismQuickExample {
  id: string;
  label: string;
  title: string;
  figure_type: string;
  style_preset: string;
  canvas_aspect: string;
  text: string;
}

export interface MechanismPresetsPayload {
  figure_types: MechanismPresetOption[];
  style_presets: MechanismPresetOption[];
  canvas_options: MechanismPresetOption[];
  quick_examples: MechanismQuickExample[];
}

async function parseError(res: Response): Promise<string> {
  const txt = await res.text();
  try {
    const parsed = JSON.parse(txt) as { detail?: string };
    if (parsed?.detail) return parsed.detail;
  } catch {
    // ignore
  }
  return `请求失败 (${res.status})：${txt.slice(0, 180)}`;
}

export async function fetchMechanismPresets(): Promise<MechanismPresetsPayload> {
  const res = await fetch("/api/mechanism/presets");
  if (!res.ok) throw new Error(await parseError(res));
  return res.json() as Promise<MechanismPresetsPayload>;
}

export async function extractMechanismBlueprint(formData: FormData): Promise<{
  session_id: string;
  blueprint: MechanismBlueprint;
  engine_used: string;
  billing?: BillingReceipt | null;
}> {
  const res = await fetch("/api/mechanism/blueprint", {
    method: "POST",
    headers: buildAiHeaders(loadAiConfig()),
    body: formData,
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function renderMechanismFigure(payload: {
  session_id?: string | null;
  blueprint: MechanismBlueprint;
  palette_id?: string;
  render_engine?: "vector_hybrid" | "ai_cloud";
  label_mode?: "short_labels" | "unlabeled_overlay";
}): Promise<{
  session_id: string;
  blueprint: MechanismBlueprint;
  version: MechanismRenderedVersion;
  versions: MechanismRenderedVersion[];
  billing?: BillingReceipt | null;
}> {
  const res = await fetch("/api/mechanism/render", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...buildAiHeaders(loadAiConfig()),
    },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function refineMechanismFigure(payload: {
  session_id: string;
  blueprint: MechanismBlueprint;
  feedback: string;
  base_version_rel_path?: string | null;
  palette_id?: string;
  render_engine?: "vector_hybrid" | "ai_cloud";
  label_mode?: "short_labels" | "unlabeled_overlay";
}): Promise<{
  session_id: string;
  blueprint: MechanismBlueprint;
  refine_engine: string;
  version: MechanismRenderedVersion;
  versions: MechanismRenderedVersion[];
  billing?: BillingReceipt | null;
}> {
  const res = await fetch("/api/mechanism/refine", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...buildAiHeaders(loadAiConfig()),
    },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}
