/**
 * Local-only Institution Identity & Logo Persistence (IndexedDB: `academic_studio_profile`).
 * Compliance: User logos NEVER leave the browser except inside an ephemeral single-request
 * PPTX compile payload that the backend discards from memory without writing to disk.
 */

import type { ScenarioType } from "../types/deckSpec";
import type { LogoRenderMode } from "./logoProcessor";

export type CoverLogoPosition = "top_left" | "top_right";
export type ContentLogoPosition = "header_right" | "footer_left";

export interface InstitutionProfile {
  universityId: string;
  universityZh: string;
  universityEn: string;
  department: string;
  author: string;
  advisor: string;
  dateStr: string;
  scenario: ScenarioType;
  primaryColor: string;
  accentColor: string;
  syncSchoolColor: boolean;
  morandiAdapt: boolean;
  previousPaletteId?: string | null;

  // Local-only transparent logo assets (<= 600px PNG DataURL)
  rawLogoDataUrl: string;
  logoOriginalDataUrl: string;
  logoMonoDataUrl: string;
  logoWhiteDataUrl: string;
  logoMonoColor: string;
  logoWidth: number;
  logoHeight: number;

  // Preprocessing & display options
  removeWhiteBg: boolean;
  whiteTolerance: number;
  autoCrop: boolean;
  renderMode: LogoRenderMode;
  showOnCover: boolean;
  showOnContentSlides: boolean;
  showOnClosing: boolean;
  coverPosition: CoverLogoPosition;
  contentPosition: ContentLogoPosition;
  updatedAt: number;
}

export interface InstitutionBrandingPayload {
  logo_base64?: string | null;
  logo_white_base64?: string | null;
  show_on_cover: boolean;
  show_on_content_slides: boolean;
  show_on_closing: boolean;
  cover_position: CoverLogoPosition;
  content_position: ContentLogoPosition;
  university_zh: string;
  university_en: string;
  department: string;
  author: string;
  advisor: string;
  date_str: string;
}

export const DEFAULT_INSTITUTION_PROFILE: InstitutionProfile = {
  universityId: "",
  universityZh: "",
  universityEn: "",
  department: "",
  author: "",
  advisor: "",
  dateStr: "2026 年 12 月",
  scenario: "defense",
  primaryColor: "",
  accentColor: "",
  syncSchoolColor: true,
  morandiAdapt: true,
  previousPaletteId: null,
  rawLogoDataUrl: "",
  logoOriginalDataUrl: "",
  logoMonoDataUrl: "",
  logoWhiteDataUrl: "",
  logoMonoColor: "",
  logoWidth: 0,
  logoHeight: 0,
  removeWhiteBg: true,
  whiteTolerance: 18,
  autoCrop: true,
  renderMode: "original",
  showOnCover: true,
  showOnContentSlides: true,
  showOnClosing: true,
  coverPosition: "top_left",
  contentPosition: "header_right",
  updatedAt: 0,
};

const IDB_NAME = "academic_studio_profile";
const IDB_STORE = "profile";
const IDB_KEY = "default_profile";
const LS_FALLBACK_KEY = "academic_studio_profile_fallback";

function openProfileDb(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    if (typeof window === "undefined" || !("indexedDB" in window)) {
      reject(new Error("IndexedDB unavailable"));
      return;
    }
    const req = window.indexedDB.open(IDB_NAME, 1);
    req.onupgradeneeded = () => {
      const db = req.result;
      if (!db.objectStoreNames.contains(IDB_STORE)) {
        db.createObjectStore(IDB_STORE);
      }
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error || new Error("Profile IDB open failed"));
  });
}

export async function saveInstitutionProfile(profile: InstitutionProfile): Promise<void> {
  const clean: InstitutionProfile = { ...profile, updatedAt: Date.now() };
  try {
    const db = await openProfileDb();
    await new Promise<void>((resolve, reject) => {
      const tx = db.transaction(IDB_STORE, "readwrite");
      tx.objectStore(IDB_STORE).put(clean, IDB_KEY);
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error);
    });
    db.close();
  } catch {
    try {
      window.localStorage.setItem(LS_FALLBACK_KEY, JSON.stringify(clean));
    } catch {
      // Ignore quota exceeded
    }
  }
}

export async function loadInstitutionProfile(): Promise<InstitutionProfile> {
  try {
    const db = await openProfileDb();
    const res = await new Promise<Partial<InstitutionProfile> | null>((resolve, reject) => {
      const tx = db.transaction(IDB_STORE, "readonly");
      const req = tx.objectStore(IDB_STORE).get(IDB_KEY);
      req.onsuccess = () => resolve((req.result as Partial<InstitutionProfile>) || null);
      req.onerror = () => reject(req.error);
    });
    db.close();
    if (res) {
      return { ...DEFAULT_INSTITUTION_PROFILE, ...res };
    }
  } catch {
    // Fallback to localStorage
  }
  try {
    const raw = window.localStorage.getItem(LS_FALLBACK_KEY);
    if (raw) {
      const parsed = JSON.parse(raw) as Partial<InstitutionProfile>;
      return { ...DEFAULT_INSTITUTION_PROFILE, ...parsed };
    }
  } catch {
    // ignore
  }
  return { ...DEFAULT_INSTITUTION_PROFILE };
}

export function hasCustomLogo(profile?: InstitutionProfile | null): boolean {
  return Boolean(profile && (profile.logoOriginalDataUrl || profile.logoWhiteDataUrl || profile.logoMonoDataUrl));
}

export function getLightBgLogoUrl(profile?: InstitutionProfile | null): string {
  if (!profile) return "";
  if (profile.renderMode === "monochrome" && profile.logoMonoDataUrl) return profile.logoMonoDataUrl;
  if (profile.renderMode === "white" && profile.logoWhiteDataUrl) return profile.logoWhiteDataUrl;
  return profile.logoOriginalDataUrl || profile.logoMonoDataUrl || profile.logoWhiteDataUrl || "";
}

export function getDarkBgLogoUrl(profile?: InstitutionProfile | null): string {
  if (!profile) return "";
  // On dark covers/sidebars, automatically prefer pure white inverted version for crisp academic contrast
  return profile.logoWhiteDataUrl || profile.logoOriginalDataUrl || "";
}

export function formatAffiliationDisplay(profile: Pick<InstitutionProfile, "universityZh" | "department">): string {
  const u = (profile.universityZh || "").trim();
  const d = (profile.department || "").trim();
  if (u && d) {
    if (d.startsWith(u)) return d;
    return `${u} · ${d}`;
  }
  return u || d;
}

export function buildInstitutionBrandingPayload(
  profile?: InstitutionProfile | null,
): InstitutionBrandingPayload | undefined {
  if (!profile) return undefined;
  const hasAnyText = Boolean(
    profile.universityZh.trim() ||
      profile.universityEn.trim() ||
      profile.department.trim() ||
      profile.author.trim() ||
      profile.advisor.trim(),
  );
  const hasLogo = hasCustomLogo(profile);
  if (!hasLogo && !hasAnyText) return undefined;

  return {
    logo_base64: hasLogo ? getLightBgLogoUrl(profile) : null,
    logo_white_base64: hasLogo ? getDarkBgLogoUrl(profile) : null,
    show_on_cover: profile.showOnCover,
    show_on_content_slides: profile.showOnContentSlides,
    show_on_closing: profile.showOnClosing,
    cover_position: profile.coverPosition,
    content_position: profile.contentPosition,
    university_zh: profile.universityZh.trim(),
    university_en: profile.universityEn.trim(),
    department: profile.department.trim(),
    author: profile.author.trim(),
    advisor: profile.advisor.trim(),
    date_str: profile.dateStr.trim(),
  };
}
