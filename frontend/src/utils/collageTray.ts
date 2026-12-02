/**
 * Shared in-session Figure Tray for Academic Studio v6.2 Multi-Panel Collage Composer.
 * Collects generated charts, washed figures, split literature panels, and local uploads
 * so users can drag or click any asset into 1x2 / 2x1 / 2x2 publication grids seamlessly.
 */

export interface CollageTrayAsset {
  id: string;
  label: string;
  relPath: string;
  url: string;
  fallbackUrl?: string;
  source: "chart" | "washer" | "literature" | "upload";
  addedAt: number;
}

type Listener = (items: CollageTrayAsset[]) => void;

const MAX_TRAY_ITEMS = 16;
let trayItems: CollageTrayAsset[] = [];
const listeners = new Set<Listener>();

function emit(): void {
  const snapshot = [...trayItems];
  listeners.forEach((fn) => fn(snapshot));
}

export function getCollageTray(): CollageTrayAsset[] {
  return [...trayItems];
}

export function addToCollageTray(item: Omit<CollageTrayAsset, "id" | "addedAt">): void {
  const cleanRel = (item.relPath || "").trim();
  if (!cleanRel || !item.url) return;
  const existingIdx = trayItems.findIndex((x) => x.relPath === cleanRel);
  const nextEntry: CollageTrayAsset = {
    ...item,
    relPath: cleanRel,
    id: existingIdx >= 0 ? trayItems[existingIdx].id : `tray_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`,
    addedAt: Date.now(),
  };
  if (existingIdx >= 0) {
    trayItems = [nextEntry, ...trayItems.filter((_, i) => i !== existingIdx)];
  } else {
    trayItems = [nextEntry, ...trayItems].slice(0, MAX_TRAY_ITEMS);
  }
  emit();
}

export function removeFromCollageTray(id: string): void {
  trayItems = trayItems.filter((x) => x.id !== id);
  emit();
}

export function subscribeCollageTray(fn: Listener): () => void {
  listeners.add(fn);
  fn([...trayItems]);
  return () => {
    listeners.delete(fn);
  };
}
