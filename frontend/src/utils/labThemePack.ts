/**
 * Research Group / Lab Theme Pack (.astudio-lab.json) import & export.
 * Strictly contains ONLY reusable style identity (institution, local processed logo DataURLs,
 * department/lab signature, theme palette & default font pair) — ZERO slide/PPT content or personal author notes.
 */

import type { LogoRenderMode } from "./logoProcessor";
import type {
  ContentLogoPosition,
  CoverLogoPosition,
  InstitutionProfile,
} from "./profileStorage";
import { DEFAULT_INSTITUTION_PROFILE } from "./profileStorage";

export interface LabThemePackFile {
  schema: "academic-studio/lab-pack/v1";
  exportedAt: number;
  packName: string;
  institution: {
    universityId: string;
    universityZh: string;
    universityEn: string;
    department: string;
    primaryColor: string;
    accentColor: string;
    syncSchoolColor: boolean;
    morandiAdapt: boolean;
  };
  logo: {
    logoOriginalDataUrl: string;
    logoMonoDataUrl: string;
    logoWhiteDataUrl: string;
    logoMonoColor: string;
    logoWidth: number;
    logoHeight: number;
    logoRenderMode: LogoRenderMode;
    removeWhiteBg: boolean;
    whiteTolerance: number;
    showOnCover: boolean;
    showOnContentSlides: boolean;
    showOnClosing: boolean;
    coverPosition: CoverLogoPosition;
    contentPosition: ContentLogoPosition;
  };
  theme: {
    paletteId: string;
    fonts: { ea: string; latin: string };
  };
}

const MAX_LAB_PACK_BYTES = 8 * 1024 * 1024;

function safeDataUrl(raw: unknown): string {
  if (typeof raw !== "string") return "";
  const s = raw.trim();
  if (!s) return "";
  if (/^data:image\/(?:png|jpeg|jpg|webp);base64,[A-Za-z0-9+/=]+$/.test(s)) {
    return s;
  }
  return "";
}

export function buildLabThemePack(
  profile: InstitutionProfile,
  paletteId: string,
  fonts?: { ea: string; latin: string },
): LabThemePackFile {
  const packName =
    [profile.universityZh.trim(), profile.department.trim()].filter(Boolean).join(" · ") ||
    "课题组主题包";
  return {
    schema: "academic-studio/lab-pack/v1",
    exportedAt: Date.now(),
    packName,
    institution: {
      universityId: profile.universityId || "",
      universityZh: profile.universityZh.trim(),
      universityEn: profile.universityEn.trim(),
      department: profile.department.trim(),
      primaryColor: profile.primaryColor || "",
      accentColor: profile.accentColor || "",
      syncSchoolColor: Boolean(profile.syncSchoolColor),
      morandiAdapt: Boolean(profile.morandiAdapt),
    },
    logo: {
      logoOriginalDataUrl: profile.logoOriginalDataUrl || "",
      logoMonoDataUrl: profile.logoMonoDataUrl || "",
      logoWhiteDataUrl: profile.logoWhiteDataUrl || "",
      logoMonoColor: profile.logoMonoColor || "",
      logoWidth: Number(profile.logoWidth || 0),
      logoHeight: Number(profile.logoHeight || 0),
      logoRenderMode: profile.renderMode || "original",
      removeWhiteBg: profile.removeWhiteBg !== false,
      whiteTolerance: Number(profile.whiteTolerance ?? 240),
      showOnCover: profile.showOnCover !== false,
      showOnContentSlides: profile.showOnContentSlides !== false,
      showOnClosing: profile.showOnClosing !== false,
      coverPosition: profile.coverPosition || "top_left",
      contentPosition: profile.contentPosition || "header_right",
    },
    theme: {
      paletteId: paletteId || "custom_2E475D_7D96A8",
      fonts: {
        ea: fonts?.ea || "Noto Sans SC",
        latin: fonts?.latin || "Inter",
      },
    },
  };
}

export function downloadLabThemePack(
  profile: InstitutionProfile,
  paletteId: string,
  fonts?: { ea: string; latin: string },
): void {
  const pack = buildLabThemePack(profile, paletteId, fonts);
  const stem =
    pack.packName
      .replace(/[\\/:*?"<>|]/g, "_")
      .replace(/\s+/g, "_")
      .slice(0, 40) || "lab_theme";
  const blob = new Blob([JSON.stringify(pack, null, 2)], { type: "application/json;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `${stem}.astudio-lab.json`;
  a.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export async function readLabThemePackFile(
  file: File,
  baseProfile: InstitutionProfile,
): Promise<{
  profile: InstitutionProfile;
  paletteId: string;
  fonts: { ea: string; latin: string };
  packName: string;
}> {
  if (file.size > MAX_LAB_PACK_BYTES) {
    throw new Error("课题组主题包超过 8 MB 上限");
  }
  const text = await file.text();
  let raw: Partial<LabThemePackFile>;
  try {
    raw = JSON.parse(text) as Partial<LabThemePackFile>;
  } catch {
    throw new Error("文件不是有效的 JSON 格式");
  }
  if (!raw || raw.schema !== "academic-studio/lab-pack/v1" || !raw.institution) {
    throw new Error("请上传有效的 .astudio-lab.json 课题组主题包");
  }
  const inst = raw.institution;
  const lg = raw.logo;
  const renderMode: LogoRenderMode =
    lg?.logoRenderMode === "monochrome" || lg?.logoRenderMode === "white" ? lg.logoRenderMode : "original";
  const coverPos: CoverLogoPosition = lg?.coverPosition === "top_right" ? "top_right" : "top_left";
  const contentPos: ContentLogoPosition =
    lg?.contentPosition === "footer_left" ? "footer_left" : "header_right";

  const merged: InstitutionProfile = {
    ...DEFAULT_INSTITUTION_PROFILE,
    ...baseProfile,
    // Keep current user's personal author / advisor / date untouched while applying group branding!
    universityId: typeof inst.universityId === "string" ? inst.universityId : "",
    universityZh: typeof inst.universityZh === "string" ? inst.universityZh : "",
    universityEn: typeof inst.universityEn === "string" ? inst.universityEn : "",
    department: typeof inst.department === "string" ? inst.department : "",
    primaryColor:
      typeof inst.primaryColor === "string" && /^#[0-9A-Fa-f]{6}$/.test(inst.primaryColor)
        ? inst.primaryColor.toUpperCase()
        : "",
    accentColor:
      typeof inst.accentColor === "string" && /^#[0-9A-Fa-f]{6}$/.test(inst.accentColor)
        ? inst.accentColor.toUpperCase()
        : "",
    syncSchoolColor: Boolean(inst.syncSchoolColor),
    morandiAdapt: inst.morandiAdapt !== false,
    logoOriginalDataUrl: safeDataUrl(lg?.logoOriginalDataUrl),
    logoMonoDataUrl: safeDataUrl(lg?.logoMonoDataUrl),
    logoWhiteDataUrl: safeDataUrl(lg?.logoWhiteDataUrl),
    logoMonoColor: typeof lg?.logoMonoColor === "string" ? lg.logoMonoColor : "",
    logoWidth: Math.max(0, Math.min(2000, Number(lg?.logoWidth || 0))),
    logoHeight: Math.max(0, Math.min(2000, Number(lg?.logoHeight || 0))),
    renderMode,
    removeWhiteBg: lg?.removeWhiteBg !== false,
    whiteTolerance: Math.max(180, Math.min(254, Number(lg?.whiteTolerance ?? 240))),
    showOnCover: lg?.showOnCover !== false,
    showOnContentSlides: lg?.showOnContentSlides !== false,
    showOnClosing: lg?.showOnClosing !== false,
    coverPosition: coverPos,
    contentPosition: contentPos,
    updatedAt: Date.now(),
  };

  return {
    profile: merged,
    paletteId: typeof raw.theme?.paletteId === "string" ? raw.theme.paletteId : "",
    fonts: {
      ea: typeof raw.theme?.fonts?.ea === "string" && raw.theme.fonts.ea ? raw.theme.fonts.ea : "Noto Sans SC",
      latin:
        typeof raw.theme?.fonts?.latin === "string" && raw.theme.fonts.latin
          ? raw.theme.fonts.latin
          : "Inter",
    },
    packName: typeof raw.packName === "string" && raw.packName ? raw.packName : "课题组主题包",
  };
}
