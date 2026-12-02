"""Multi-signal Document & Tabular Extractor (Academic Studio v6.0).

Supports:
1. Explicit Word Heading styles (`Heading 1/2/3`)
2. Visual / numbered pseudo-headings (bold short paragraphs, `一、`, `1.1`, `Chapter 1`, `Abstract`, `Methods`, etc.)
3. Headingless raw long text (`Flat-Text Mode`) — cleanly segments narrative blocks without dropping a single sentence
4. Embedded Word tables (`TBL`) with exact header/row preservation
5. Embedded Word/PDF figures (`FIG`) paired with ±200-char surrounding context (works even without explicit captions)
6. Direct tabular import from `.csv`, `.tsv`, pasted text, and `.xlsx` (openpyxl if installed, else zero-dep XML reader)
"""

from __future__ import annotations

import csv
import io
import re
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class ExtractedTableV6:
    table_id: str
    title: str
    headers: List[str]
    rows: List[List[str]]
    source_kind: str = "TBL"  # "TBL" | "VIRTUAL_TBL" | "UPLOAD_TBL"
    context_snippet: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "table_id": self.table_id,
            "title": self.title,
            "headers": self.headers,
            "rows": self.rows,
            "source_kind": self.source_kind,
            "context_snippet": self.context_snippet,
        }


@dataclass
class ExtractedFigureV6:
    fig_id: str
    image_path: str
    caption: str = ""
    context_before: str = ""
    context_after: str = ""
    width_px: int = 0
    height_px: int = 0

    def combined_context(self) -> str:
        parts = [p.strip() for p in (self.caption, self.context_before, self.context_after) if p and p.strip()]
        return " | ".join(parts)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "fig_id": self.fig_id,
            "image_path": self.image_path,
            "caption": self.caption,
            "context_before": self.context_before,
            "context_after": self.context_after,
            "width_px": self.width_px,
            "height_px": self.height_px,
        }


@dataclass
class ExtractedBlockV6:
    heading: str
    text: str
    is_pseudo_heading: bool = False
    tables: List[ExtractedTableV6] = field(default_factory=list)
    figures: List[ExtractedFigureV6] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "heading": self.heading,
            "text": self.text,
            "is_pseudo_heading": self.is_pseudo_heading,
            "tables": [t.to_dict() for t in self.tables],
            "figures": [f.to_dict() for f in self.figures],
        }


@dataclass
class ExtractedDocumentV6:
    title: str
    raw_text: str
    flat_text_mode: bool
    blocks: List[ExtractedBlockV6] = field(default_factory=list)
    tables: List[ExtractedTableV6] = field(default_factory=list)
    figures: List[ExtractedFigureV6] = field(default_factory=list)
    detected_smiles: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "title": self.title,
            "raw_text": self.raw_text,
            "flat_text_mode": self.flat_text_mode,
            "blocks": [b.to_dict() for b in self.blocks],
            "tables": [t.to_dict() for t in self.tables],
            "figures": [f.to_dict() for f in self.figures],
            "detected_smiles": self.detected_smiles,
        }


_PSEUDO_HEADING_RE = re.compile(
    r"^(?:"
    r"#{1,4}\s+.+|"
    r"[一二三四五六七八九十]+[、.．]\s*.+|"
    r"第[一二三四五六七八九十\d]+[章节部分节]\s*.*|"
    r"\d+(?:\.\d+){0,2}[、.．\s]+.{2,36}|"
    r"(?:Abstract|Introduction|Background|Methods?|Materials?\s+and\s+Methods?|Results?|Discussion|Conclusion|References|摘要|引言|研究背景|实验方法|材料与方法|结果与分析|结果与讨论|结论|研究计划|创新点)\s*[:：]?$"
    r")",
    flags=re.IGNORECASE,
)

_CAPTION_RE = re.compile(r"^(?:Fig(?:ure)?\.?\s*\d+|图\s*\d+|Scheme\s*\d+|Table\s*\d+|表\s*\d+)", flags=re.IGNORECASE)
_SMILES_RE = re.compile(r"SMILES[:：]\s*([A-Za-z0-9@+\-\[\]\(\)=#$./\\]+)", flags=re.IGNORECASE)


def _is_pseudo_heading(text: str, is_bold_para: bool = False, font_pt: Optional[float] = None) -> bool:
    s = (text or "").strip()
    if not s or len(s) > 46:
        return False
    if _CAPTION_RE.match(s):
        return False
    if s.endswith(("。", ".", "；", ";", "，", ",")):
        return False
    if _PSEUDO_HEADING_RE.match(s):
        return True
    if is_bold_para and 3 <= len(s) <= 32 and (font_pt is None or font_pt >= 12.0):
        return True
    if font_pt is not None and font_pt >= 14.5 and 3 <= len(s) <= 38:
        return True
    return False


def _extract_smiles(text: str) -> List[str]:
    out: List[str] = []
    for m in _SMILES_RE.finditer(text or ""):
        sm = m.group(1).strip()
        if sm and sm not in out:
            out.append(sm)
    return out


def extract_from_plain_text(raw_text: str, title_hint: str = "") -> ExtractedDocumentV6:
    """Parse structured Markdown/outline text OR completely headingless flat long text."""
    text = (raw_text or "").replace("\r\n", "\n").strip()
    lines = [ln.strip() for ln in text.split("\n") if ln.strip()]

    title = (title_hint or "").strip()
    blocks: List[ExtractedBlockV6] = []
    heading_hits = 0

    cur_heading = ""
    cur_lines: List[str] = []

    for idx, ln in enumerate(lines):
        if idx == 0 and not title and len(ln) <= 48 and not ln.endswith(("。", ".")):
            title = re.sub(r"^#+\s*", "", ln).strip()
            continue
        if _is_pseudo_heading(ln):
            heading_hits += 1
            if cur_lines:
                blocks.append(ExtractedBlockV6(heading=cur_heading or f"部分 {len(blocks) + 1}", text="\n".join(cur_lines), is_pseudo_heading=bool(cur_heading)))
                cur_lines = []
            cur_heading = re.sub(r"^#+\s*", "", ln).strip()
        else:
            cur_lines.append(ln)

    if cur_lines:
        blocks.append(ExtractedBlockV6(heading=cur_heading or "正文记录", text="\n".join(cur_lines), is_pseudo_heading=bool(cur_heading)))

    flat_mode = heading_hits == 0
    if not title:
        first_sent = re.split(r"[。！？.!?;\n]", text)[0].strip() if text else "学术汇报研究方案"
        title = first_sent[:36] if first_sent else "学术汇报研究方案"

    # Also detect markdown pipe tables inside plain text
    tables = _extract_markdown_tables(text)
    if tables and blocks:
        blocks[0].tables.extend(tables)

    return ExtractedDocumentV6(
        title=title,
        raw_text=text,
        flat_text_mode=flat_mode,
        blocks=blocks or [ExtractedBlockV6(heading="正文记录", text=text)],
        tables=tables,
        figures=[],
        detected_smiles=_extract_smiles(text),
    )


def _extract_markdown_tables(text: str) -> List[ExtractedTableV6]:
    tables: List[ExtractedTableV6] = []
    lines = (text or "").splitlines()
    i = 0
    while i < len(lines):
        ln = lines[i].strip()
        if "|" in ln and i + 1 < len(lines) and re.match(r"^\|?[\s:|-]+\|[\s:|-]*$", lines[i + 1].strip()):
            headers = [c.strip() for c in ln.strip("|").split("|")]
            i += 2
            rows: List[List[str]] = []
            while i < len(lines) and "|" in lines[i]:
                row = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if any(row):
                    rows.append(row[: len(headers)] + [""] * max(0, len(headers) - len(row)))
                i += 1
            if headers and rows:
                tables.append(
                    ExtractedTableV6(
                        table_id=f"TBL_{len(tables) + 1}",
                        title=f"Table {len(tables) + 1}",
                        headers=headers,
                        rows=rows,
                        source_kind="TBL",
                    )
                )
            continue
        i += 1
    return tables


def extract_from_docx(
    docx_bytes: bytes,
    *,
    image_out_dir: Optional[Path] = None,
    title_hint: str = "",
) -> ExtractedDocumentV6:
    """Multi-signal Word (.docx) extractor: explicit headings, bold/large pseudo-headings,
    headingless Flat-Text Mode, exact tables (TBL), and embedded images (FIG) with ±200-char context."""
    from docx import Document
    from PIL import Image

    doc = Document(io.BytesIO(docx_bytes))
    ns = {
        "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
        "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
        "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
        "pic": "http://schemas.openxmlformats.org/drawingml/2006/picture",
    }

    # Build linear stream of paragraphs, tables, and embedded image markers in exact document order
    body_elems = list(doc.element.body.iterchildren())
    para_map = {p._element: p for p in doc.paragraphs}
    table_map = {t._element: t for t in doc.tables}

    timeline: List[Tuple[str, Any]] = []  # ("para", dict) | ("table", ExtractedTableV6) | ("fig", ExtractedFigureV6)
    all_text_parts: List[str] = []
    extracted_tables: List[ExtractedTableV6] = []
    extracted_figures: List[ExtractedFigureV6] = []
    title = (title_hint or "").strip()
    heading_hits = 0

    if image_out_dir is not None:
        image_out_dir.mkdir(parents=True, exist_ok=True)

    for el in body_elems:
        tag = el.tag.split("}")[-1]
        if tag == "p" and el in para_map:
            p = para_map[el]
            txt = (p.text or "").strip()
            style_name = (p.style.name if p.style else "") or ""
            is_explicit_h = style_name.lower().startswith("heading") or "标题" in style_name
            runs = [r for r in p.runs if (r.text or "").strip()]
            is_bold_para = bool(runs) and all(bool(r.bold) for r in runs)
            max_pt = max((r.font.size.pt for r in runs if r.font.size is not None), default=None)

            # Extract any embedded images inside this paragraph
            blips = el.findall(".//a:blip", namespaces=ns)
            for blip in blips:
                rid = blip.get(f"{{{ns['r']}}}embed")
                if not rid or rid not in doc.part.related_parts:
                    continue
                img_part = doc.part.related_parts[rid]
                blob = img_part.blob
                if not blob or len(blob) < 256:
                    continue
                fig_idx = len(extracted_figures) + 1
                fig_path_str = ""
                w_px, h_px = 0, 0
                try:
                    with Image.open(io.BytesIO(blob)) as im:
                        w_px, h_px = im.size
                        if image_out_dir is not None:
                            out_p = image_out_dir / f"doc_fig_{fig_idx:02d}.png"
                            im.convert("RGBA").save(out_p, "PNG")
                            fig_path_str = str(out_p)
                except Exception:
                    continue
                fig = ExtractedFigureV6(
                    fig_id=f"FIG_{fig_idx}",
                    image_path=fig_path_str,
                    caption=txt if _CAPTION_RE.match(txt) else "",
                    width_px=w_px,
                    height_px=h_px,
                )
                extracted_figures.append(fig)
                timeline.append(("fig", fig))

            if txt:
                if not title and (style_name.lower() == "title" or (not timeline and len(txt) <= 48 and not txt.endswith(("。", ".")))):
                    title = txt
                is_h = is_explicit_h or _is_pseudo_heading(txt, is_bold_para=is_bold_para, font_pt=max_pt)
                if is_h:
                    heading_hits += 1
                all_text_parts.append(txt)
                timeline.append(("para", {"text": txt, "is_heading": is_h, "is_explicit": is_explicit_h}))

        elif tag == "tbl" and el in table_map:
            t = table_map[el]
            raw_rows: List[List[str]] = []
            for row in t.rows:
                vals = [re.sub(r"\s+", " ", (c.text or "").strip()) for c in row.cells]
                if any(vals):
                    raw_rows.append(vals)
            if len(raw_rows) >= 2:
                headers = raw_rows[0]
                rows = raw_rows[1:]
                prev_txt = all_text_parts[-1] if all_text_parts else ""
                tbl_title = prev_txt[:48] if _CAPTION_RE.match(prev_txt) else f"Table {len(extracted_tables) + 1}"
                et = ExtractedTableV6(
                    table_id=f"TBL_{len(extracted_tables) + 1}",
                    title=tbl_title,
                    headers=headers,
                    rows=rows,
                    source_kind="TBL",
                    context_snippet=prev_txt[-200:],
                )
                extracted_tables.append(et)
                timeline.append(("table", et))

    # Populate ±200-char context around every extracted figure (works even with ZERO captions!)
    for idx, (kind, payload) in enumerate(timeline):
        if kind != "fig":
            continue
        fig: ExtractedFigureV6 = payload
        before_chunks: List[str] = []
        for j in range(idx - 1, -1, -1):
            if timeline[j][0] == "para":
                before_chunks.insert(0, timeline[j][1]["text"])
                if sum(len(c) for c in before_chunks) >= 200:
                    break
        after_chunks: List[str] = []
        for j in range(idx + 1, len(timeline)):
            if timeline[j][0] == "para":
                t_after = timeline[j][1]["text"]
                if not fig.caption and _CAPTION_RE.match(t_after):
                    fig.caption = t_after[:120]
                after_chunks.append(t_after)
                if sum(len(c) for c in after_chunks) >= 200:
                    break
        fig.context_before = " ".join(before_chunks)[-200:]
        fig.context_after = " ".join(after_chunks)[:200]

    # Assemble blocks
    blocks: List[ExtractedBlockV6] = []
    cur_h = ""
    cur_pseudo = False
    cur_txts: List[str] = []
    cur_tbls: List[ExtractedTableV6] = []
    cur_figs: List[ExtractedFigureV6] = []

    def _flush() -> None:
        nonlocal cur_h, cur_pseudo, cur_txts, cur_tbls, cur_figs
        if cur_txts or cur_tbls or cur_figs:
            blocks.append(
                ExtractedBlockV6(
                    heading=cur_h or f"研究板块 {len(blocks) + 1}",
                    text="\n".join(cur_txts),
                    is_pseudo_heading=cur_pseudo,
                    tables=list(cur_tbls),
                    figures=list(cur_figs),
                )
            )
        cur_txts, cur_tbls, cur_figs = [], [], []

    for kind, payload in timeline:
        if kind == "para":
            if payload["is_heading"]:
                _flush()
                cur_h = payload["text"]
                cur_pseudo = not payload["is_explicit"]
            else:
                cur_txts.append(payload["text"])
        elif kind == "table":
            cur_tbls.append(payload)
        elif kind == "fig":
            cur_figs.append(payload)
    _flush()

    raw_text = "\n".join(all_text_parts).strip()
    if not title:
        first_sent = re.split(r"[。！？.!?;\n]", raw_text)[0].strip() if raw_text else "学术研究汇报"
        title = first_sent[:36] if first_sent else "学术研究汇报"

    return ExtractedDocumentV6(
        title=title,
        raw_text=raw_text,
        flat_text_mode=(heading_hits == 0),
        blocks=blocks or [ExtractedBlockV6(heading="正文记录", text=raw_text, tables=extracted_tables, figures=extracted_figures)],
        tables=extracted_tables,
        figures=extracted_figures,
        detected_smiles=_extract_smiles(raw_text),
    )


def extract_from_pdf(
    pdf_bytes: bytes,
    *,
    title_hint: str = "",
) -> ExtractedDocumentV6:
    """Extract structured/flat text from PDF via pypdf."""
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(pdf_bytes))
    pages_txt = []
    for p in reader.pages[:40]:
        try:
            t = (p.extract_text() or "").strip()
            if t:
                pages_txt.append(t)
        except Exception:
            continue
    return extract_from_plain_text("\n".join(pages_txt), title_hint=title_hint)


def parse_tabular_file(
    *,
    filename: str = "",
    file_bytes: Optional[bytes] = None,
    pasted_text: str = "",
) -> ExtractedTableV6:
    """Parse `.csv`, `.tsv`, `.xlsx` (zero-dep XML fallback + openpyxl support), or pasted TSV/CSV text."""
    ext = Path(filename or "").suffix.lower()
    if file_bytes and ext == ".xlsx":
        headers, rows = _read_xlsx_bytes(file_bytes)
        return ExtractedTableV6(
            table_id="UPLOAD_TBL_1",
            title=Path(filename).stem or "Uploaded Data",
            headers=headers,
            rows=rows,
            source_kind="UPLOAD_TBL",
        )

    raw_str = pasted_text.strip()
    if file_bytes and not raw_str:
        for enc in ("utf-8-sig", "utf-8", "gb18030", "latin-1"):
            try:
                raw_str = file_bytes.decode(enc).strip()
                break
            except Exception:
                continue

    if not raw_str:
        return ExtractedTableV6(table_id="UPLOAD_TBL_1", title="Empty", headers=[], rows=[], source_kind="UPLOAD_TBL")

    # Auto-detect delimiter (tab, comma, semicolon, pipe)
    first_ln = raw_str.splitlines()[0]
    if "\t" in first_ln:
        delim = "\t"
    elif "," in first_ln:
        delim = ","
    elif ";" in first_ln:
        delim = ";"
    else:
        delim = ","

    parsed_rows: List[List[str]] = []
    reader = csv.reader(io.StringIO(raw_str), delimiter=delim)
    for row in reader:
        cleaned = [c.strip() for c in row]
        if any(cleaned):
            parsed_rows.append(cleaned)

    if len(parsed_rows) < 2:
        # Fallback whitespace-delimited columns
        parsed_rows = [re.split(r"\s{2,}|\t", ln.strip()) for ln in raw_str.splitlines() if ln.strip()]

    headers = parsed_rows[0] if parsed_rows else []
    n_cols = len(headers)
    rows = [r[:n_cols] + [""] * max(0, n_cols - len(r)) for r in parsed_rows[1:]]
    return ExtractedTableV6(
        table_id="UPLOAD_TBL_1",
        title=Path(filename).stem if filename else "Custom Dataset",
        headers=headers,
        rows=rows,
        source_kind="UPLOAD_TBL",
    )


def _read_xlsx_bytes(xlsx_bytes: bytes) -> Tuple[List[str], List[List[str]]]:
    """Read first worksheet from .xlsx using openpyxl if installed, else stdlib zipfile + XML."""
    try:
        import openpyxl  # type: ignore

        wb = openpyxl.load_workbook(io.BytesIO(xlsx_bytes), data_only=True, read_only=True)
        ws = wb.active
        all_rows: List[List[str]] = []
        for row in ws.iter_rows(values_only=True):
            vals = ["" if v is None else str(v).strip() for v in row]
            if any(vals):
                all_rows.append(vals)
        wb.close()
        if not all_rows:
            return [], []
        n = len(all_rows[0])
        return all_rows[0], [r[:n] + [""] * max(0, n - len(r)) for r in all_rows[1:]]
    except ImportError:
        pass

    # Pure stdlib OOXML spreadsheet parser (zero extra dependencies)
    with zipfile.ZipFile(io.BytesIO(xlsx_bytes)) as zf:
        shared_strings: List[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            root_ss = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in root_ss.findall(".//{*}si"):
                txt = "".join(t.text or "" for t in si.findall(".//{*}t"))
                shared_strings.append(txt.strip())

        sheet_name = next((n for n in sorted(zf.namelist()) if n.startswith("xl/worksheets/sheet") and n.endswith(".xml")), None)
        if not sheet_name:
            return [], []

        root_sh = ET.fromstring(zf.read(sheet_name))
        all_rows = []
        for row_el in root_sh.findall(".//{*}sheetData/{*}row"):
            cells: Dict[int, str] = {}
            max_ci = -1
            for c_el in row_el.findall("{*}c"):
                ref = c_el.get("r", "")
                col_letters = "".join(ch for ch in ref if ch.isalpha())
                ci = 0
                for ch in col_letters:
                    ci = ci * 26 + (ord(ch.upper()) - ord("A") + 1)
                ci = max(0, ci - 1) if col_letters else (max_ci + 1)
                max_ci = max(max_ci, ci)
                ctype = c_el.get("t", "")
                val_el = c_el.find("{*}v")
                if ctype == "s" and val_el is not None and val_el.text is not None:
                    idx = int(val_el.text)
                    val = shared_strings[idx] if 0 <= idx < len(shared_strings) else ""
                elif ctype == "inlineStr":
                    val = "".join(t.text or "" for t in c_el.findall(".//{*}t")).strip()
                else:
                    val = (val_el.text or "").strip() if val_el is not None else ""
                cells[ci] = val
            if max_ci >= 0:
                row_vals = [cells.get(k, "") for k in range(max_ci + 1)]
                if any(row_vals):
                    all_rows.append(row_vals)

    if not all_rows:
        return [], []
    n = max(len(r) for r in all_rows)
    norm = [r + [""] * (n - len(r)) for r in all_rows]
    return norm[0], norm[1:]
