/**
 * Pure Frontend Canvas Logo Preprocessing Engine (Zero Server Computation / Zero Disk Storage).
 * - Clamps long edge to <= 600 px (PNG DataURL)
 * - BFS edge-connected flood-fill white background removal (protects enclosed white text/rings)
 * - Gentle 1-2 px edge anti-alias feathering & white-matte de-fringing
 * - Auto tight-crop around non-transparent bounding box
 * - Generates Original, Theme Monochrome, and Pure White Inverted transparent PNG DataURLs
 */

export type LogoRenderMode = "original" | "monochrome" | "white";

export interface ProcessedLogoBundle {
  rawDataUrl: string;
  originalDataUrl: string;
  monoDataUrl: string;
  whiteDataUrl: string;
  monoColor: string;
  width: number;
  height: number;
}

const MAX_LONG_EDGE_PX = 600;

function parseHexRgb(hex: string): [number, number, number] {
  const clean = (hex || "#2E475D").trim().replace(/^#/, "");
  const h6 = /^[0-9A-Fa-f]{6}$/.test(clean) ? clean : "2E475D";
  return [
    parseInt(h6.slice(0, 2), 16),
    parseInt(h6.slice(2, 4), 16),
    parseInt(h6.slice(4, 6), 16),
  ];
}

function loadImage(src: string): Promise<HTMLImageElement> {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.crossOrigin = "anonymous";
    img.onload = () => resolve(img);
    img.onerror = () => reject(new Error("无法解析该图片文件，请尝试 PNG / JPG / WebP / SVG 格式。"));
    img.src = src;
  });
}

function fileToDataUrl(blob: Blob): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result || ""));
    reader.onerror = () => reject(new Error("读取图片文件失败。"));
    reader.readAsDataURL(blob);
  });
}

/**
 * Normalize an uploaded/pasted File or Blob (including SVG) into a <= 600px PNG DataURL.
 */
export async function normalizeLogoSource(file: Blob): Promise<string> {
  const rawUrl = await fileToDataUrl(file);
  const img = await loadImage(rawUrl);

  let nw = img.naturalWidth || img.width || 512;
  let nh = img.naturalHeight || img.height || 512;
  const isSvg = (file.type || "").toLowerCase().includes("svg") || rawUrl.startsWith("data:image/svg+xml");

  if (isSvg) {
    // Rasterize SVG sharply up to MAX_LONG_EDGE_PX
    const ratio = nw / Math.max(1, nh);
    if (ratio >= 1) {
      nw = MAX_LONG_EDGE_PX;
      nh = Math.max(1, Math.round(MAX_LONG_EDGE_PX / ratio));
    } else {
      nh = MAX_LONG_EDGE_PX;
      nw = Math.max(1, Math.round(MAX_LONG_EDGE_PX * ratio));
    }
  } else {
    const longEdge = Math.max(nw, nh);
    if (longEdge > MAX_LONG_EDGE_PX) {
      const scale = MAX_LONG_EDGE_PX / longEdge;
      nw = Math.max(1, Math.round(nw * scale));
      nh = Math.max(1, Math.round(nh * scale));
    }
  }

  const canvas = document.createElement("canvas");
  canvas.width = nw;
  canvas.height = nh;
  const ctx = canvas.getContext("2d");
  if (!ctx) throw new Error("浏览器 Canvas 上下文不可用。");
  ctx.clearRect(0, 0, nw, nh);
  ctx.imageSmoothingEnabled = true;
  ctx.imageSmoothingQuality = "high";
  ctx.drawImage(img, 0, 0, nw, nh);
  return canvas.toDataURL("image/png");
}

function isNearWhite(r: number, g: number, b: number, a: number, tolerance: number): boolean {
  if (a < 18) return true;
  const thresh = Math.max(150, 255 - tolerance);
  const maxC = Math.max(r, g, b);
  const minC = Math.min(r, g, b);
  const chroma = maxC - minC;
  const maxChroma = Math.max(14, Math.round(tolerance * 0.72));
  return r >= thresh && g >= thresh && b >= thresh && chroma <= maxChroma;
}

/**
 * Apply BFS edge-connected white background removal + soft edge feathering + tight crop.
 */
export async function processLogoFromSource(
  rawDataUrl: string,
  opts: {
    removeWhiteBg: boolean;
    tolerance: number;
    autoCrop: boolean;
    monoHex: string;
  },
): Promise<ProcessedLogoBundle> {
  const img = await loadImage(rawDataUrl);
  let w = img.naturalWidth || img.width;
  let h = img.naturalHeight || img.height;
  const longEdge = Math.max(w, h);
  if (longEdge > MAX_LONG_EDGE_PX) {
    const sc = MAX_LONG_EDGE_PX / longEdge;
    w = Math.max(1, Math.round(w * sc));
    h = Math.max(1, Math.round(h * sc));
  }

  const srcCanvas = document.createElement("canvas");
  srcCanvas.width = w;
  srcCanvas.height = h;
  const ctx = srcCanvas.getContext("2d", { willReadFrequently: true });
  if (!ctx) throw new Error("浏览器 Canvas 上下文不可用。");
  ctx.drawImage(img, 0, 0, w, h);

  const imgData = ctx.getImageData(0, 0, w, h);
  const d = imgData.data;
  const total = w * h;

  if (opts.removeWhiteBg && total > 0) {
    const tol = Math.max(0, Math.min(85, Math.round(opts.tolerance)));
    const visited = new Uint8Array(total);
    const isBg = new Uint8Array(total);
    const queue = new Int32Array(total);
    let head = 0;
    let tail = 0;

    const trySeed = (idx: number) => {
      if (visited[idx]) return;
      const p = idx * 4;
      if (isNearWhite(d[p], d[p + 1], d[p + 2], d[p + 3], tol)) {
        visited[idx] = 1;
        isBg[idx] = 1;
        queue[tail++] = idx;
      }
    };

    // Seed from all 4 outer edges only (preserves internal white areas inside emblem!)
    for (let x = 0; x < w; x++) {
      trySeed(x);
      trySeed((h - 1) * w + x);
    }
    for (let y = 1; y < h - 1; y++) {
      trySeed(y * w);
      trySeed(y * w + (w - 1));
    }

    while (head < tail) {
      const cur = queue[head++];
      const cx = cur % w;
      const cy = (cur - cx) / w;
      if (cx > 0) trySeed(cur - 1);
      if (cx + 1 < w) trySeed(cur + 1);
      if (cy > 0) trySeed(cur - w);
      if (cy + 1 < h) trySeed(cur + w);
    }

    // Clear exterior background pixels
    for (let i = 0; i < total; i++) {
      if (isBg[i]) {
        d[i * 4 + 3] = 0;
      }
    }

    // Gentle 2-ring anti-alias feathering & white-matte de-fringing along removed background border
    const featherThresh = Math.max(120, 255 - Math.min(95, tol + 34));
    const ring1 = new Uint8Array(total);
    for (let y = 0; y < h; y++) {
      for (let x = 0; x < w; x++) {
        const i = y * w + x;
        if (isBg[i] || d[i * 4 + 3] === 0) continue;
        let bgNeighbors = 0;
        for (let dy = -1; dy <= 1; dy++) {
          const ny = y + dy;
          if (ny < 0 || ny >= h) continue;
          for (let dx = -1; dx <= 1; dx++) {
            const nx = x + dx;
            if (nx < 0 || nx >= w || (dx === 0 && dy === 0)) continue;
            if (isBg[ny * w + nx]) bgNeighbors++;
          }
        }
        if (bgNeighbors > 0) {
          ring1[i] = bgNeighbors;
        }
      }
    }

    for (let i = 0; i < total; i++) {
      if (!ring1[i]) continue;
      const p = i * 4;
      const r = d[p];
      const g = d[p + 1];
      const b = d[p + 2];
      const a = d[p + 3];
      const lum = 0.299 * r + 0.587 * g + 0.114 * b;
      const minC = Math.min(r, g, b);
      if (minC >= featherThresh) {
        // Compute color-distance alpha ramp to eliminate white fringe
        const distFromWhite = Math.sqrt(
          (255 - r) * (255 - r) + (255 - g) * (255 - g) + (255 - b) * (255 - b),
        );
        const softRange = Math.max(24, (255 - featherThresh) * 1.45);
        const factor = Math.max(0.0, Math.min(1.0, distFromWhite / softRange));
        const newA = Math.round(a * factor * (ring1[i] >= 5 ? 0.65 : 0.88));
        d[p + 3] = newA;
        // Subtle white-matte un-premultiply de-fringing
        if (newA > 16 && factor > 0.12 && factor < 0.95 && lum > 170) {
          d[p] = Math.max(0, Math.min(255, Math.round((r - 255 * (1 - factor)) / factor)));
          d[p + 1] = Math.max(0, Math.min(255, Math.round((g - 255 * (1 - factor)) / factor)));
          d[p + 2] = Math.max(0, Math.min(255, Math.round((b - 255 * (1 - factor)) / factor)));
        }
      } else if (ring1[i] >= 4) {
        // Slight AA softening on dark crisp corners touching removed white
        d[p + 3] = Math.round(a * 0.88);
      }
    }
  }

  ctx.putImageData(imgData, 0, 0);

  // Auto tight-crop around non-transparent pixels
  let minX = 0;
  let minY = 0;
  let maxX = w - 1;
  let maxY = h - 1;
  if (opts.autoCrop) {
    let found = false;
    let bx0 = w;
    let by0 = h;
    let bx1 = 0;
    let by1 = 0;
    for (let y = 0; y < h; y++) {
      for (let x = 0; x < w; x++) {
        if (d[(y * w + x) * 4 + 3] > 12) {
          found = true;
          if (x < bx0) bx0 = x;
          if (x > bx1) bx1 = x;
          if (y < by0) by0 = y;
          if (y > by1) by1 = y;
        }
      }
    }
    if (found) {
      const pad = 2;
      minX = Math.max(0, bx0 - pad);
      minY = Math.max(0, by0 - pad);
      maxX = Math.min(w - 1, bx1 + pad);
      maxY = Math.min(h - 1, by1 + pad);
    }
  }

  const cw = Math.max(1, maxX - minX + 1);
  const ch = Math.max(1, maxY - minY + 1);

  const outCanvas = document.createElement("canvas");
  outCanvas.width = cw;
  outCanvas.height = ch;
  const outCtx = outCanvas.getContext("2d", { willReadFrequently: true });
  if (!outCtx) throw new Error("浏览器 Canvas 上下文不可用。");
  outCtx.drawImage(srcCanvas, minX, minY, cw, ch, 0, 0, cw, ch);
  const originalDataUrl = outCanvas.toDataURL("image/png");

  const croppedData = outCtx.getImageData(0, 0, cw, ch);
  const monoDataUrl = tintImageDataToDataUrl(croppedData, opts.monoHex);
  const whiteDataUrl = tintImageDataToDataUrl(croppedData, "#FFFFFF");

  return {
    rawDataUrl,
    originalDataUrl,
    monoDataUrl,
    whiteDataUrl,
    monoColor: opts.monoHex.toUpperCase(),
    width: cw,
    height: ch,
  };
}

/**
 * Recolor non-transparent pixels while preserving internal white relief details
 * (e.g. an emblem with white lettering inside a solid colored badge stays readable!).
 */
function tintImageDataToDataUrl(base: ImageData, hex: string): string {
  const [tr, tg, tb] = parseHexRgb(hex);
  const w = base.width;
  const h = base.height;
  const src = base.data;

  // Detect whether interior pixels contain near-white strokes/letters on a colored badge
  let opaqueCount = 0;
  let internalWhiteCount = 0;
  let coloredCount = 0;
  for (let i = 0; i < src.length; i += 4) {
    const a = src[i + 3];
    if (a < 40) continue;
    opaqueCount++;
    const r = src[i];
    const g = src[i + 1];
    const b = src[i + 2];
    const lum = 0.299 * r + 0.587 * g + 0.114 * b;
    if (lum > 235) internalWhiteCount++;
    else if (lum < 210) coloredCount++;
  }
  const hasInternalRelief =
    opaqueCount > 0 &&
    coloredCount / opaqueCount > 0.12 &&
    internalWhiteCount / opaqueCount > 0.04 &&
    internalWhiteCount / opaqueCount < 0.85;

  const out = new Uint8ClampedArray(src.length);
  for (let i = 0; i < src.length; i += 4) {
    const a = src[i + 3];
    if (a === 0) continue;
    const lum = 0.299 * src[i] + 0.587 * src[i + 1] + 0.114 * src[i + 2];
    let finalAlpha = a;
    if (hasInternalRelief && lum > 220) {
      // Knock out enclosed pure-white relief lines smoothly so monochrome/white emblems keep internal details
      const keep = Math.max(0, Math.min(1, (248 - lum) / 28));
      finalAlpha = Math.round(a * keep);
    }
    out[i] = tr;
    out[i + 1] = tg;
    out[i + 2] = tb;
    out[i + 3] = finalAlpha;
  }

  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  const ctx = c.getContext("2d");
  if (!ctx) return "";
  ctx.putImageData(new ImageData(out, w, h), 0, 0);
  return c.toDataURL("image/png");
}

/**
 * Re-tint an already-processed transparent original PNG DataURL to a new theme primary hex.
 */
export async function recolorProcessedLogo(originalDataUrl: string, targetHex: string): Promise<string> {
  if (!originalDataUrl) return "";
  const img = await loadImage(originalDataUrl);
  const w = img.naturalWidth || img.width;
  const h = img.naturalHeight || img.height;
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  const ctx = c.getContext("2d", { willReadFrequently: true });
  if (!ctx) return originalDataUrl;
  ctx.drawImage(img, 0, 0, w, h);
  return tintImageDataToDataUrl(ctx.getImageData(0, 0, w, h), targetHex);
}
