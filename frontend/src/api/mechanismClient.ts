import { buildAiHeaders, loadAiConfig } from "../types/aiConfig";

export type MechanismRenderMode = "svg_llm" | "ai_image" | "chemdraw_local" | "prompt_only";

export interface MechanismPreset {
  id: string;
  name: string;
  tag: string;
  desc: string;
}

export interface MechanismQuickExample {
  id: string;
  label: string;
  title: string;
  figure_type?: string;
  style_preset: string;
  canvas_aspect?: string;
  text: string;
}

export interface MechanismCapabilities {
  text_model_ready: boolean;
  text_backend: string;
  text_model: string;
  vision_critic_ready: boolean;
  image_model_ready: boolean;
  image_backend: string;
  image_model: string;
  svg_rasterizer: string;
  chemdraw_ready: boolean;
}

export interface ChemMoleculeProperty {
  name: string;
  smiles: string;
  formula?: string;
  mw?: number;
  clogp?: number;
  tpsa?: number;
  hbd?: number;
  hba?: number;
  rot_bonds?: number;
  qed?: number;
  lipinski_violations?: number;
  lipinski_pass?: boolean;
}

export interface MechanismVersion {
  version_id: string;
  version_no: number;
  mode: string;
  title: string;
  rel_path: string;
  svg_rel_path?: string;
  png_url?: string | null;
  svg_url?: string | null;
  preview_url?: string | null;
  width?: number;
  height?: number;
  engine: string;
  source_urls: Record<string, string>;
  compiled_prompt: string;
  legend_zh?: string;
  legend_en?: string;
  qa_notes: string[];
  molecules?: ChemMoleculeProperty[];
  critic_score?: number | null;
  repaired: boolean;
  created_at: string;
}

export interface MechanismGenerateResponse {
  session_id: string;
  mode: MechanismRenderMode;
  compiled_prompt?: string;
  legend_zh?: string;
  legend_en?: string;
  version?: MechanismVersion;
  versions?: MechanismVersion[];
  billing?: { remaining?: number | null; cost?: number | null } | null;
}

export interface MechanismRefineResponse {
  session_id: string;
  mode: MechanismRenderMode;
  version: MechanismVersion;
  versions: MechanismVersion[];
  billing?: { remaining?: number | null; cost?: number | null } | null;
}

function parseErr(status: number, bodyText: string): string {
  try {
    const parsed = JSON.parse(bodyText);
    if (typeof parsed?.detail === "string" && parsed.detail.trim()) {
      return parsed.detail.trim();
    }
    if (typeof parsed?.message === "string" && parsed.message.trim()) {
      return parsed.message.trim();
    }
  } catch {
    // raw text
  }
  return `HTTP ${status}: ${bodyText.slice(0, 260) || "请求失败"}`;
}

export async function fetchMechanismPresets(): Promise<{
  style_presets: MechanismPreset[];
  quick_examples: MechanismQuickExample[];
}> {
  const res = await fetch("/api/mechanism/presets");
  if (!res.ok) throw new Error(parseErr(res.status, await res.text()));
  return res.json();
}

export async function fetchMechanismCapabilities(): Promise<MechanismCapabilities> {
  const res = await fetch("/api/mechanism/capabilities", {
    headers: buildAiHeaders(loadAiConfig()),
  });
  if (!res.ok) throw new Error(parseErr(res.status, await res.text()));
  return res.json();
}

export async function generateMechanismStudio(
  formData: FormData,
): Promise<MechanismGenerateResponse> {
  const res = await fetch("/api/mechanism/generate", {
    method: "POST",
    headers: buildAiHeaders(loadAiConfig()),
    body: formData,
  });
  if (!res.ok) throw new Error(parseErr(res.status, await res.text()));
  return res.json();
}

export async function refineMechanismStudio(payload: {
  session_id: string;
  mode: "svg_llm" | "ai_image";
  feedback: string;
  base_version_rel_path?: string;
  base_svg_rel_path?: string;
  title?: string;
  canvas_aspect?: string;
  palette_id?: string;
  style_preset?: string;
  label_mode?: string;
  transparent_bg?: boolean;
}): Promise<MechanismRefineResponse> {
  const res = await fetch("/api/mechanism/refine", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...buildAiHeaders(loadAiConfig()),
    },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(parseErr(res.status, await res.text()));
  return res.json();
}
