/**
 * Pure-text Chinese university preset search & Morandi desaturation helpers.
 * Compliance: ZERO built-in university logo images or SVGs.
 */

import rawUniversities from "../data/universities.json";

export interface UniversityPreset {
  id: string;
  nameZh: string;
  nameEn: string;
  abbr: string[];
  primaryColor: string;
  accentColor: string;
}

export const UNIVERSITY_PRESETS: UniversityPreset[] = rawUniversities as UniversityPreset[];

export function searchUniversities(query: string, limit = 16): UniversityPreset[] {
  const q = (query || "").trim().toLowerCase();
  if (!q) {
    return UNIVERSITY_PRESETS.slice(0, limit);
  }
  const scored: Array<{ item: UniversityPreset; score: number }> = [];
  for (const u of UNIVERSITY_PRESETS) {
    const zh = u.nameZh.toLowerCase();
    const en = u.nameEn.toLowerCase();
    const id = u.id.toLowerCase();
    const abbrs = (u.abbr || []).map((a) => a.toLowerCase());

    let score = 0;
    if (zh === q || id === q || abbrs.includes(q)) {
      score = 100;
    } else if (zh.startsWith(q) || id.startsWith(q) || abbrs.some((a) => a.startsWith(q))) {
      score = 80;
    } else if (zh.includes(q) || abbrs.some((a) => a.includes(q))) {
      score = 60;
    } else if (en.includes(q)) {
      score = 45;
    } else {
      // Subsequence fuzzy match (e.g. "示大" -> "示例大学")
      let qi = 0;
      for (let i = 0; i < zh.length && qi < q.length; i++) {
        if (zh[i] === q[qi]) qi++;
      }
      if (qi === q.length && q.length >= 2) {
        score = 30;
      }
    }
    if (score > 0) {
      scored.push({ item: u, score });
    }
  }
  scored.sort((a, b) => b.score - a.score || a.item.nameZh.length - b.item.nameZh.length);
  return scored.slice(0, limit).map((s) => s.item);
}

function hexToHsl(hex: string): [number, number, number] {
  const clean = (hex || "#2E475D").trim().replace(/^#/, "");
  const h6 = /^[0-9A-Fa-f]{6}$/.test(clean) ? clean : "2E475D";
  const r = parseInt(h6.slice(0, 2), 16) / 255;
  const g = parseInt(h6.slice(2, 4), 16) / 255;
  const b = parseInt(h6.slice(4, 6), 16) / 255;
  const max = Math.max(r, g, b);
  const min = Math.min(r, g, b);
  const l = (max + min) / 2;
  let h = 0;
  let s = 0;
  if (max !== min) {
    const d = max - min;
    s = l > 0.5 ? d / (2 - max - min) : d / (max + min);
    switch (max) {
      case r:
        h = (g - b) / d + (g < b ? 6 : 0);
        break;
      case g:
        h = (b - r) / d + 2;
        break;
      default:
        h = (r - g) / d + 4;
        break;
    }
    h /= 6;
  }
  return [h, s, l];
}

function hslToHex(h: number, s: number, l: number): string {
  const hue2rgb = (p: number, q: number, t: number): number => {
    let tt = t;
    if (tt < 0) tt += 1;
    if (tt > 1) tt -= 1;
    if (tt < 1 / 6) return p + (q - p) * 6 * tt;
    if (tt < 1 / 2) return q;
    if (tt < 2 / 3) return p + (q - p) * (2 / 3 - tt) * 6;
    return p;
  };
  let r: number;
  let g: number;
  let b: number;
  if (s === 0) {
    r = g = b = l;
  } else {
    const q = l < 0.5 ? l * (1 + s) : l + s - l * s;
    const p = 2 * l - q;
    r = hue2rgb(p, q, h + 1 / 3);
    g = hue2rgb(p, q, h);
    b = hue2rgb(p, q, h - 1 / 3);
  }
  const to2 = (v: number) => Math.round(Math.max(0, Math.min(255, v * 255))).toString(16).padStart(2, "0").toUpperCase();
  return `#${to2(r)}${to2(g)}${to2(b)}`;
}

/**
 * Gently adapt vivid official school colors into calm low-saturation Morandi editorial tones
 * while preserving the university's recognizable hue family.
 */
export function adaptUniversityColorToMorandi(hex: string, role: "primary" | "accent"): string {
  const [h, s, l] = hexToHsl(hex);
  if (role === "primary") {
    const targetS = Math.min(s, 0.34);
    const targetL = Math.max(0.24, Math.min(0.39, l < 0.24 ? l * 0.5 + 0.16 : l));
    return hslToHex(h, targetS, targetL);
  }
  const targetS = Math.min(s, 0.28);
  const targetL = Math.max(0.50, Math.min(0.64, l < 0.45 ? 0.56 : l));
  return hslToHex(h, targetS, targetL);
}

export function buildUniversityPaletteId(
  primaryHex: string,
  accentHex: string,
  morandiAdapt: boolean,
): string {
  const p = (morandiAdapt ? adaptUniversityColorToMorandi(primaryHex, "primary") : primaryHex)
    .replace(/^#/, "")
    .toUpperCase();
  const a = (morandiAdapt ? adaptUniversityColorToMorandi(accentHex, "accent") : accentHex)
    .replace(/^#/, "")
    .toUpperCase();
  return `custom_${p}_${a}`;
}

const EN_STOP_WORDS = new Set(["of", "the", "and", "for", "in", "at", "on", "to", "a", "an"]);

/**
 * Derive a compact 2-4 char ASCII monogram (e.g. "清华大学" -> "THU") for circular cover crests
 * when no custom logo image is uploaded.
 */
export function deriveUniversityMonogram(universityZh?: string, universityEn?: string): string | null {
  const zh = (universityZh || "").trim();
  const en = (universityEn || "").trim();
  if (!zh && !en) return null;

  const matched = UNIVERSITY_PRESETS.find(
    (u) =>
      (zh && (u.nameZh === zh || zh.includes(u.nameZh))) ||
      (en && u.nameEn.toLowerCase() === en.toLowerCase()),
  );
  if (matched) {
    const asciiAbbr = (matched.abbr || []).find((a) => /^[A-Z0-9]{2,5}$/.test(a.trim()));
    if (asciiAbbr) return asciiAbbr.trim().slice(0, 4);
    const anyAscii = (matched.abbr || []).find((a) => /^[A-Za-z]{2,4}$/.test(a.trim()));
    if (anyAscii) return anyAscii.trim().toUpperCase().slice(0, 4);
  }

  if (en) {
    const words = (en.match(/[A-Za-z]+/g) || []).filter((w) => !EN_STOP_WORDS.has(w.toLowerCase()));
    if (words.length >= 2) {
      return words
        .slice(0, 4)
        .map((w) => w[0].toUpperCase())
        .join("");
    }
    if (words.length === 1 && words[0].length >= 2) {
      return words[0].slice(0, 3).toUpperCase();
    }
  }
  return null;
}
