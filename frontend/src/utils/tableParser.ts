/**
 * Pure frontend Excel / TSV / CSV parser & academic three-line table helpers.
 * Mirrors backend `detect_best_cell_indices` and `split_significance_cell` for instant live preview.
 */

export interface ParsedTableResult {
  headers: string[];
  rows: string[][];
}

const LOWER_BETTER_RE =
  /(?:loss|err(?:or)?|rmse|mse|mae|mape|latency|delay|time|runtime|cost|ic50|ec50|ki\b|kd\b|p[-_\s]?val|rsd|flops|param|mem|perp|ppl|fid|wer|cer|误差|损失|延迟|耗时|时间|成本|偏差|残留|↓)/i;

const SKIP_COL_RE = /^(?:n|id|#|no\.?|year|年份|序号|样本量)$/i;

function splitCsvLine(line: string, delim: string): string[] {
  if (delim === "\t") {
    return line.split("\t").map((c) => c.trim());
  }
  const out: string[] = [];
  let cur = "";
  let inQuotes = false;
  for (let i = 0; i < line.length; i++) {
    const ch = line[i];
    if (ch === '"') {
      if (inQuotes && line[i + 1] === '"') {
        cur += '"';
        i++;
      } else {
        inQuotes = !inQuotes;
      }
    } else if (ch === delim && !inQuotes) {
      out.push(cur.trim());
      cur = "";
    } else {
      cur += ch;
    }
  }
  out.push(cur.trim());
  return out;
}

/**
 * Parse pasted Excel (TSV), CSV, semicolon-separated, or Markdown pipe table text.
 */
export function parsePastedTabularText(raw: string): ParsedTableResult | null {
  const cleaned = (raw || "")
    .replace(/\r\n/g, "\n")
    .replace(/\r/g, "\n")
    .trim();
  if (!cleaned) return null;

  let lines = cleaned
    .split("\n")
    .map((l) => l.trimEnd())
    .filter((l) => l.trim().length > 0);
  if (lines.length === 0) return null;

  // Support Markdown pipe tables cleanly
  const isPipe = lines.every((l) => l.includes("|"));
  let grid: string[][];
  if (isPipe) {
    lines = lines.filter((l) => !/^\|?\s*[:\-]+(?:\s*\|\s*[:\-]+)+\s*\|?$/.test(l.trim()));
    grid = lines.map((l) =>
      l
        .trim()
        .replace(/^\|/, "")
        .replace(/\|$/, "")
        .split("|")
        .map((c) => c.trim()),
    );
  } else {
    const tabScore = lines.reduce((acc, l) => acc + (l.match(/\t/g)?.length || 0), 0);
    const commaScore = lines.reduce((acc, l) => acc + (l.match(/,/g)?.length || 0), 0);
    const semiScore = lines.reduce((acc, l) => acc + (l.match(/;/g)?.length || 0), 0);
    const delim =
      tabScore >= lines.length - 1 && tabScore > 0
        ? "\t"
        : commaScore >= semiScore && commaScore > 0
          ? ","
          : semiScore > 0
            ? ";"
            : "\t";
    grid = lines.map((l) => {
      if (delim === "\t" && !l.includes("\t") && /\s{2,}/.test(l.trim())) {
        return l.trim().split(/\s{2,}/);
      }
      return splitCsvLine(l, delim);
    });
  }

  const maxCols = Math.max(...grid.map((r) => r.length), 0);
  if (maxCols < 2) return null;

  const norm = grid.map((r) => {
    const copy = r.slice(0, 10);
    while (copy.length < Math.min(maxCols, 10)) copy.push("");
    return copy;
  });

  const headers = norm[0].map((h, i) => h || `Col ${i + 1}`);
  const rows = norm.slice(1, 21);
  return { headers, rows };
}

export function extractPrimaryNumber(raw: string): number | null {
  const s = (raw || "").trim();
  if (!s || ["-", "—", "–", "N/A", "NA", "nan"].includes(s)) return null;
  if (s.startsWith("(") && s.endsWith(")")) return null;
  const clean = s.replace(/^[~≈<>≤≥$¥€\s]+/, "");
  const m = clean.match(/^([+-]?\d+(?:,\d{3})*(?:\.\d+)?)/);
  if (!m) return null;
  const val = Number(m[1].replace(/,/g, ""));
  return Number.isFinite(val) ? val : null;
}

export function detectBestCellKeys(
  headers: string[],
  rows: string[][],
  bestMode: "auto" | "max" | "min" = "auto",
): Set<string> {
  const out = new Set<string>();
  if (!headers.length || !rows.length) return out;
  for (let c = 1; c < headers.length; c++) {
    const hdr = headers[c] || "";
    if (SKIP_COL_RE.test(hdr.trim())) continue;
    const vals: Array<{ r: number; v: number }> = [];
    for (let r = 0; r < rows.length; r++) {
      const num = extractPrimaryNumber(rows[r]?.[c] ?? "");
      if (num !== null) vals.push({ r, v: num });
    }
    if (vals.length < 2) continue;
    const wantMin = bestMode === "min" || (bestMode === "auto" && LOWER_BETTER_RE.test(hdr));
    const target = wantMin ? Math.min(...vals.map((x) => x.v)) : Math.max(...vals.map((x) => x.v));
    if (vals.every((x) => Math.abs(x.v - target) < 1e-12)) continue;
    for (const x of vals) {
      if (Math.abs(x.v - target) < 1e-12) out.add(`${x.r}:${c}`);
    }
  }
  return out;
}

export function serializeTableToTsv(headers: string[], rows: string[][]): string {
  return [headers.join("\t"), ...rows.map((r) => r.join("\t"))].join("\n");
}

export const SAMPLE_THREE_LINE_TABLES = {
  sota: {
    label: "SOTA 对比",
    headers: ["Method", "Top-1 (%)", "F1-Score", "Latency (ms) ↓"],
    rows: [
      ["Baseline-A", "81.2 ± 1.4", "0.794", "46.8"],
      ["ResAttn-v2", "88.5 ± 1.1", "0.871", "31.2"],
      ["Ours (Full)", "94.6 ± 0.6", "0.938", "18.4"],
    ],
    caption: "Table 1  Benchmark comparison (mean ± SD, n = 5).",
    highlight_best: true,
    best_mode: "auto" as const,
    align_significance: false,
  },
  econ: {
    label: "回归显著性",
    headers: ["Variable", "Model (1)", "Model (2)", "Model (3)"],
    rows: [
      ["Policy × Post", "0.312** (0.118)", "0.384*** (0.095)", "0.428*** (0.082)"],
      ["Firm Size", "0.145* (0.074)", "0.132* (0.068)", "0.129* (0.066)"],
      ["Controls / FE", "No", "Yes", "Yes"],
      ["R^2", "0.241", "0.418", "0.512"],
    ],
    caption: "Notes: * p < 0.1, ** p < 0.05, *** p < 0.01; robust SE in parentheses.",
    highlight_best: false,
    best_mode: "auto" as const,
    align_significance: true,
  },
};
