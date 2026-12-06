/**
 * Local Anti-Loss Draft Persistence (IndexedDB `academic_studio_autosave` + localStorage fallback)
 * and `.astudio.json` Portable Project File Import/Export (including local institution logo & signature).
 */

import type { AssetUrlBundle, DeckSpec } from "../types/deckSpec";
import type { InstitutionProfile } from "./profileStorage";

export type ParadigmId = "life_med" | "chem_mat" | "cs_eng" | "econ_soc";

export interface StudioDraftPayload {
  schema_version: "6.0" | "6.4";
  savedAt: number;
  title: string;
  slideCount: number;
  paradigm: ParadigmId;
  scene: string;
  deck: DeckSpec;
  deckV6?: Record<string, unknown> | null;
  selectedSlideNo: number;
  previewUrls: Record<string, string>;
  assetUrls: Record<string, AssetUrlBundle>;
  institutionProfile?: InstitutionProfile | null;
  unexported?: boolean;
}

const IDB_NAME = "academic_studio_autosave";
const LEGACY_IDB_NAME = "academic_studio_v6_db";
const IDB_STORE = "drafts";
const IDB_KEY = "latest_draft";
const LS_FALLBACK_KEY = "academic_studio_autosave_fallback";

function openDb(name = IDB_NAME): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    if (typeof window === "undefined" || !("indexedDB" in window)) {
      reject(new Error("IndexedDB unavailable"));
      return;
    }
    const req = window.indexedDB.open(name, 1);
    req.onupgradeneeded = () => {
      const db = req.result;
      if (!db.objectStoreNames.contains(IDB_STORE)) {
        db.createObjectStore(IDB_STORE);
      }
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error || new Error("IDB open failed"));
  });
}

async function readFromIdb(name: string): Promise<StudioDraftPayload | null> {
  const db = await openDb(name);
  try {
    const res = await new Promise<StudioDraftPayload | null>((resolve, reject) => {
      if (!db.objectStoreNames.contains(IDB_STORE)) {
        resolve(null);
        return;
      }
      const tx = db.transaction(IDB_STORE, "readonly");
      const req = tx.objectStore(IDB_STORE).get(IDB_KEY);
      req.onsuccess = () => resolve((req.result as StudioDraftPayload) || null);
      req.onerror = () => reject(req.error);
    });
    return res && res.deck ? res : null;
  } finally {
    db.close();
  }
}

export async function saveDraftAuto(payload: StudioDraftPayload): Promise<void> {
  try {
    const db = await openDb(IDB_NAME);
    await new Promise<void>((resolve, reject) => {
      const tx = db.transaction(IDB_STORE, "readwrite");
      tx.objectStore(IDB_STORE).put(payload, IDB_KEY);
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error);
    });
    db.close();
  } catch {
    try {
      window.localStorage.setItem(LS_FALLBACK_KEY, JSON.stringify(payload));
    } catch {
      // Ignore quota exceeded
    }
  }
}

export async function loadLatestDraft(): Promise<StudioDraftPayload | null> {
  try {
    const cur = await readFromIdb(IDB_NAME);
    if (cur) return cur;
  } catch {
    // try legacy db below
  }
  try {
    const legacy = await readFromIdb(LEGACY_IDB_NAME);
    if (legacy) return legacy;
  } catch {
    // try localStorage fallback
  }
  try {
    const raw =
      window.localStorage.getItem(LS_FALLBACK_KEY) ||
      window.localStorage.getItem("academic_studio_v6_draft_fallback");
    if (!raw) return null;
    const parsed = JSON.parse(raw) as StudioDraftPayload;
    return parsed && parsed.deck ? parsed : null;
  } catch {
    return null;
  }
}

export async function markDraftExported(): Promise<void> {
  try {
    const existing = await loadLatestDraft();
    if (existing) {
      await saveDraftAuto({ ...existing, unexported: false });
    }
  } catch {
    // ignore
  }
}

export async function clearLatestDraft(): Promise<void> {
  for (const name of [IDB_NAME, LEGACY_IDB_NAME]) {
    try {
      const db = await openDb(name);
      await new Promise<void>((resolve) => {
        if (!db.objectStoreNames.contains(IDB_STORE)) {
          resolve();
          return;
        }
        const tx = db.transaction(IDB_STORE, "readwrite");
        tx.objectStore(IDB_STORE).delete(IDB_KEY);
        tx.oncomplete = () => resolve();
        tx.onerror = () => resolve();
      });
      db.close();
    } catch {
      // ignore
    }
  }
  try {
    window.localStorage.removeItem(LS_FALLBACK_KEY);
    window.localStorage.removeItem("academic_studio_v6_draft_fallback");
  } catch {
    // ignore
  }
}

export function downloadProjectFile(payload: StudioDraftPayload): void {
  const safeName = (payload.title || "academic_project")
    .replace(/[\\/:*?"<>|]+/g, "_")
    .slice(0, 42);
  const blob = new Blob([JSON.stringify({ ...payload, schema_version: "6.4" }, null, 2)], {
    type: "application/json;charset=utf-8",
  });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `${safeName}.astudio.json`;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export async function readProjectFile(file: File): Promise<StudioDraftPayload> {
  const text = await file.text();
  const parsed = JSON.parse(text) as Partial<StudioDraftPayload>;
  if (!parsed || !parsed.deck || !Array.isArray(parsed.deck.slides)) {
    throw new Error("无效的 .astudio.json 工程文件：缺少幻灯片文稿数据。");
  }
  return {
    schema_version: parsed.schema_version === "6.4" ? "6.4" : "6.0",
    savedAt: parsed.savedAt || Date.now(),
    title: parsed.title || parsed.deck.meta?.deck_title || file.name.replace(/\.astudio\.json$/i, ""),
    slideCount: parsed.deck.slides.length,
    paradigm: (parsed.paradigm as ParadigmId) || "cs_eng",
    scene: parsed.scene || "defense",
    deck: parsed.deck,
    deckV6: parsed.deckV6 || null,
    selectedSlideNo: parsed.selectedSlideNo || 1,
    previewUrls: parsed.previewUrls || {},
    assetUrls: parsed.assetUrls || {},
    institutionProfile: parsed.institutionProfile || null,
    unexported: false,
  };
}

export function formatSavedClock(ts: number): string {
  const d = new Date(ts);
  const hh = String(d.getHours()).padStart(2, "0");
  const mm = String(d.getMinutes()).padStart(2, "0");
  return `${hh}:${mm}`;
}
