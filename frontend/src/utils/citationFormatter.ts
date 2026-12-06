/**
 * Lightweight frontend literature citation formatter & deck-level reference slide aggregator.
 * Supports DOI, BibTeX entries, or plain "Author, Journal, Year" strings with zero network calls.
 */

import type { DeckSpec, SlideSpec } from "../types/deckSpec";

const DOI_RE = /\b(10\.\d{4,9}\/[-._;()/:A-Za-z0-9]+)\b/;
const REF_SLIDE_RE = /(?:参考文献|主要文献|references?|bibliography)/i;

function extractBibField(raw: string, field: string): string {
  const re = new RegExp(`\\b${field}\\s*=\\s*(?:\\{([^{}]*(?:\\{[^{}]*\\}[^{}]*)*)\\}|"([^"]*)"|(\\d+))`, "i");
  const m = raw.match(re);
  if (!m) return "";
  return (m[1] || m[2] || m[3] || "").replace(/[{}]/g, "").replace(/\s+/g, " ").trim();
}

function formatFirstAuthor(authorField: string): string {
  const clean = (authorField || "").trim();
  if (!clean) return "";
  const authors = clean.split(/\s+and\s+|;/i).map((a) => a.trim()).filter(Boolean);
  if (authors.length === 0) return "";
  const first = authors[0];
  let surname = first;
  if (first.includes(",")) {
    surname = first.split(",")[0].trim();
  } else if (/^[\u4e00-\u9fff]{2,4}$/.test(first)) {
    surname = first;
  } else {
    const toks = first.split(/\s+/).filter(Boolean);
    surname = toks[toks.length - 1] || first;
  }
  const isCjk = /[\u4e00-\u9fff]/.test(surname);
  if (authors.length >= 2) {
    return isCjk ? `${surname}等` : `${surname} et al.`;
  }
  return surname;
}

/**
 * Format raw BibTeX, DOI, or "Author, Journal, Year" into a concise slide footnote citation
 * (e.g. "Zhang et al., Nat. Chem., 2025").
 */
export function formatCompactCitation(raw: string): string {
  const txt = (raw || "").trim();
  if (!txt) return "";

  // 1. BibTeX entry
  if (/^@\w+\s*\{/.test(txt)) {
    const auth = formatFirstAuthor(extractBibField(txt, "author"));
    const journal =
      extractBibField(txt, "journal") ||
      extractBibField(txt, "booktitle") ||
      extractBibField(txt, "publisher");
    const year = extractBibField(txt, "year");
    const doi = extractBibField(txt, "doi");
    const parts = [auth, journal, year].filter(Boolean);
    if (parts.length >= 2) return parts.join(", ");
    if (doi) return `DOI: ${doi}`;
  }

  // 2. Pure DOI or https://doi.org/... link
  const strippedUrl = txt.replace(/^https?:\/\/(?:dx\.)?doi\.org\//i, "").trim();
  const doiMatch = strippedUrl.match(DOI_RE);
  if (doiMatch && strippedUrl.length <= doiMatch[1].length + 12) {
    return `DOI: ${doiMatch[1].replace(/[.,;)]+$/, "")}`;
  }

  // 3. Comma-separated "Author, Journal, Year"
  const parts = txt
    .split(/[,，]/)
    .map((p) => p.trim())
    .filter(Boolean);
  if (parts.length >= 3 && /^(?:19|20)\d{2}[a-z]?$/i.test(parts[parts.length - 1])) {
    const year = parts[parts.length - 1];
    const journal = parts[parts.length - 2];
    const authRaw = parts.slice(0, parts.length - 2).join(", ");
    const hasEtAl = /et\s+al\.?|等/i.test(authRaw);
    const isCjk = /[\u4e00-\u9fff]/.test(authRaw);
    const authFmt = hasEtAl
      ? authRaw
      : authRaw.split(/\s+/).length === 1 && !isCjk
        ? `${authRaw} et al.`
        : authRaw;
    return `${authFmt}, ${journal}, ${year}`;
  }

  return txt.replace(/\s+/g, " ").slice(0, 120);
}

/** Collect unique non-empty slide citations in slide order. */
export function collectUniqueCitations(deck: DeckSpec): string[] {
  const out: string[] = [];
  const seen = new Set<string>();
  for (const sl of deck.slides) {
    const c = (sl.citation || "").trim();
    if (!c) continue;
    const key = c.replace(/\s+/g, " ").toLowerCase();
    if (!seen.has(key)) {
      seen.add(key);
      out.push(c);
    }
  }
  return out;
}

export function findReferenceSlide(deck: DeckSpec): SlideSpec | undefined {
  return deck.slides.find(
    (s) => REF_SLIDE_RE.test(s.title || "") || REF_SLIDE_RE.test(s.section_name || ""),
  );
}

/**
 * If the deck includes a References slide (参考文献 / References), automatically
 * synchronize deduplicated per-slide citations into its insight rows.
 */
export function syncDeckReferenceSlide(deck: DeckSpec): { deck: DeckSpec; refSlideNo: number | null } {
  const refSlide = findReferenceSlide(deck);
  if (!refSlide) return { deck, refSlideNo: null };
  const cits = collectUniqueCitations(deck);
  if (cits.length === 0) return { deck, refSlideNo: null };

  const updatedRef: SlideSpec = {
    ...refSlide,
    insights: cits.slice(0, 12).map((c, idx) => ({
      index: String(idx + 1).padStart(2, "0"),
      heading: `[${idx + 1}]`,
      body: c,
    })),
    table_data:
      refSlide.layout_id === "three_line_table"
        ? {
            ...(refSlide.table_data || {}),
            headers: ["编号", "引用文献"],
            rows: cits.slice(0, 16).map((c, idx) => [`[${idx + 1}]`, c]),
            caption: "自动汇总自各页页底引文角标",
          }
        : refSlide.table_data,
    takeaway: `共汇总本汇报引用文献 ${cits.length} 篇（自动去重同步）`,
  };
  return {
    deck: {
      ...deck,
      slides: deck.slides.map((s) => (s.slide_no === refSlide.slide_no ? updatedRef : s)),
    },
    refSlideNo: refSlide.slide_no,
  };
}
