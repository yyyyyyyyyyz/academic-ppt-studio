"""Document Parser — Extracts structured scientific sections, tables, embedded images, SMILES, and metrics."""

from __future__ import annotations

from dataclasses import dataclass, field
from io import BytesIO
from pathlib import Path
import re
from typing import Any, Dict, List, Optional, Tuple

from ..figure_factory.chem_grounding import extract_compounds_from_text


@dataclass
class ParsedTable:
    headers: List[str]
    rows: List[List[str]]


@dataclass
class ParsedSection:
    heading: str
    content: str
    keywords: List[str] = field(default_factory=list)
    paragraphs: List[str] = field(default_factory=list)
    tables: List[ParsedTable] = field(default_factory=list)
    image_paths: List[str] = field(default_factory=list)
    smiles: List[str] = field(default_factory=list)
    metrics: List[Tuple[str, str]] = field(default_factory=list)


@dataclass
class ParsedDocument:
    title: str
    raw_text: str
    sections: List[ParsedSection]
    detected_smiles: List[str] = field(default_factory=list)
    is_proposal_hint: bool = False


_PROPOSAL_HINTS = ("开题", "拟开展", "研究方案", "技术路线", "可行性分析", "proposal", "work plan")
_HEADING_PAT = re.compile(r"^(#{1,3}\s+|[一二三四五六七八九十]+[、.]|\d+[.、]\s+|第[一二三四五六七八九十\d]+[章节部分])")
_SMILES_EXTRACT_PAT = re.compile(r"SMILES[:：]\s*([A-Za-z0-9@+\-\[\]\(\)=#$./\\]+)", flags=re.IGNORECASE)
_SMILES_STRIP_PAT = re.compile(
    r"(?:\(|（)?[^()（）\n]{0,16}SMILES[:：]\s*[A-Za-z0-9@+\-\[\]\(\)=#$./\\]+\s*(?:\)|）)?",
    flags=re.IGNORECASE,
)

_NAMED_METRIC_PAT = re.compile(
    r"(?<![A-Za-z0-9])(IC50|EC50|Ki|Kd|t1/2|cLogP|LogP|TPSA|ΔG(?:_bind)?|AUC(?:\([^)]+\))?|AUROC|TGI|PMI|HPLC|F"
    r"|Accuracy|F1-Score|F1|mAP(?:@50)?|BLEU|ROUGE|FPS|FLOPs|Latency|Log2FC|FDR|mPFS|mOS|ORR|HR|OR|Tafel|FE|TOF|R2|R\^2|beta)"
    r"\s*[=≈:：为达<>]\s*(-?\d+(?:\.\d+)?(?:\s*(?:nM|μM|uM|mM|pM|kcal/mol|kJ/mol|eV|ng·h/mL|%|h|min|月|ms|FPS|mV/dec|Å²|mg/kg|mol%|ppm|倍))?)",
    flags=re.IGNORECASE,
)
_CN_METRIC_PAT = re.compile(
    r"(选择性(?:倍数|高达)?|抑瘤率|分离收率|收率|口服生物利用度|半衰期|相对分子量|分子量|结合自由能|纯度|降低|提升|下降|增长|缩短|节省|压缩|成本|延迟|耗时|金属残留"
    r"|准确率|召回率|覆盖率|满意度|转化率|完成率|通过率|推理延迟|显存占用|中位无进展生存期|总生存期|法拉第效率|过电位|比容量|回归系数|中介效应|样本量)"
    r"[^，。；\n]{0,10}?(?:达|为|至|约|高达|降至|升至|=|:|：|<|>)?\s*(-?\d+(?:\.\d+)?\s*(?:%|个百分点|倍|mol%|ppm|h|min|ms|s|FPS|mV/dec|mAh/g|eV|nm|nM|kcal/mol|元/次|万元|亿元|元|万|亿|条|次|天|周|月|例|家|GB|MB|TB))",
)

_MD_TABLE_SEP_PAT = re.compile(r"^\s*\|?(?:\s*:?-{2,}:?\s*\|)+\s*:?-{2,}:?\s*\|?\s*$")
_LEADING_BULLET_PAT = re.compile(r"^(?:[-*•▪▸►]\s+|>\s+)")
_LEADING_INDEX_PAT = re.compile(
    r"^(?:#{1,6}\s*)*(?:\d+(?:\.\d+)*\s*[.、:：)\]]\s*|[（(]\d+[)）]\s*|[一二三四五六七八九十]+\s*[、.．:：]\s*|第[一二三四五六七八九十\d]+[章节部分节]\s*)"
)


def strip_markdown_markup(text: str) -> str:
    """Remove raw Markdown syntax (#, -, *, **, __, backticks) without disturbing math/numbers."""
    s = (text or "").strip()
    s = re.sub(r"^#{1,6}\s+", "", s)
    s = _LEADING_BULLET_PAT.sub("", s)
    s = re.sub(r"\*\*([^*\n]+)\*\*", r"\1", s)
    s = re.sub(r"__([^_\n]+)__", r"\1", s)
    s = re.sub(r"`([^`\n]+)`", r"\1", s)
    s = re.sub(r"\s{2,}", " ", s)
    return s.strip()


def strip_leading_section_index(heading: str) -> str:
    """Clean heading text so TOC/dividers never produce '01 . 项目背景' or '聚焦1. 项目背景'."""
    s = strip_markdown_markup(heading)
    s = _LEADING_INDEX_PAT.sub("", s).strip()
    return s or strip_markdown_markup(heading)


def _split_md_table_row(line: str) -> List[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [strip_markdown_markup(c.strip()) for c in stripped.split("|")]


def clean_prose_without_smiles(text: str) -> str:
    """Remove inline SMILES annotations & raw Markdown bullet/heading markers while keeping readable prose."""
    cleaned = _SMILES_STRIP_PAT.sub("", text or "")
    lines = [strip_markdown_markup(ln) for ln in cleaned.splitlines() if ln.strip()]
    cleaned = "\n".join(ln for ln in lines if ln)
    cleaned = re.sub(r"\(\s*\)|（\s*）", "", cleaned)
    return cleaned.strip()


def extract_section_metrics(text: str, limit: int = 4) -> List[Tuple[str, str]]:
    """Extract deterministic quantitative metrics (value, label) directly from scientific text."""
    cleaned = clean_prose_without_smiles(text)
    results: List[Tuple[str, str]] = []
    seen_values = set()

    def _add(val: str, lbl: str) -> None:
        v = re.sub(r"\s+", " ", val.strip())
        l = lbl.strip()
        if not v or v in seen_values:
            return
        seen_values.add(v)
        results.append((v[:14], l[:14]))

    for m in _NAMED_METRIC_PAT.finditer(cleaned):
        key = m.group(1).strip()
        val = m.group(2).strip()
        start = max(0, m.start() - 18)
        prefix = cleaned[start : m.start()]
        label_map = {
            "ic50": "IC50 活性",
            "ec50": "EC50 活性",
            "t1/2": "半衰期 t1/2",
            "f": "口服利用度 F",
            "tgi": "抑瘤率 TGI",
            "clogp": "脂水分配 cLogP",
            "logp": "脂水分配 LogP",
            "tpsa": "极性面积 TPSA",
            "pmi": "过程质量 PMI",
            "auc": "暴露量 AUC",
            "auroc": "AUROC",
            "accuracy": "Accuracy",
            "f1-score": "F1-Score",
            "f1": "F1-Score",
            "map": "mAP",
            "latency": "推理延迟",
            "fps": "推理帧率",
            "log2fc": "Log2FC",
            "fdr": "FDR 显著性",
            "mpfs": "mPFS",
            "mos": "mOS",
            "hr": "风险比 HR",
            "tafel": "Tafel 斜率",
            "fe": "法拉第效率",
            "r2": "拟合度 R2",
            "r^2": "拟合度 R2",
            "beta": "回归系数 beta",
        }
        norm_key = key.lower().split("(")[0]
        label = label_map.get(norm_key, key)
        if norm_key == "ic50" and ("wt" in prefix.lower() or "野生" in prefix):
            label = "WT-EGFR IC50"
        elif norm_key == "ic50" and ("c797s" in prefix.lower() or "突变" in prefix):
            label = "突变体 IC50"
        _add(val, label)
        if len(results) >= limit:
            return results

    for m in _CN_METRIC_PAT.finditer(cleaned):
        lbl = m.group(1).strip()
        val = m.group(2).strip()
        _add(val, lbl)
        if len(results) >= limit:
            return results

    return results


def _finalize_section(sec: ParsedSection) -> ParsedSection:
    joined = "\n".join(sec.paragraphs) if sec.paragraphs else sec.content
    sec.content = joined.strip()
    explicit_smiles = _SMILES_EXTRACT_PAT.findall(sec.content)
    grounded_pairs = extract_compounds_from_text(f"{sec.heading}\n{sec.content}")
    ordered_smiles: List[str] = []
    for smi in explicit_smiles + [s for _, s in grounded_pairs]:
        if smi and smi not in ordered_smiles:
            ordered_smiles.append(smi)
    sec.smiles = ordered_smiles
    sec.metrics = extract_section_metrics(sec.content)
    return sec


def extract_chart_data_from_table(table: ParsedTable, heading: str = "") -> Optional[Dict[str, Any]]:
    """Extract numeric series from a real Word ParsedTable into Nature/Origin grouped-bar plot_data."""
    if not table.headers or not table.rows or len(table.headers) < 2:
        return None
    categories: List[str] = [str(r[0])[:16] for r in table.rows if r and r[0].strip()]
    if len(categories) < 2:
        return None

    num_pat = re.compile(r"(-?\d+(?:\.\d+)?)")
    series: List[Dict[str, Any]] = []
    unit_hint = ""
    for col_idx in range(1, min(len(table.headers), 5)):
        col_vals: List[float] = []
        valid_nums = 0
        for r in table.rows[: len(categories)]:
            cell = r[col_idx] if col_idx < len(r) else ""
            m = num_pat.search(cell)
            if m:
                col_vals.append(float(m.group(1)))
                valid_nums += 1
                if not unit_hint:
                    u_m = re.search(r"(nM|μM|%|h|ms|s|FPS|eV|mV/dec|倍|mg/kg|kcal/mol|元/次|万元|元|月|GB|MB)", cell)
                    if u_m:
                        unit_hint = u_m.group(1)
            else:
                col_vals.append(0.0)
        if valid_nums >= max(2, len(categories) // 2):
            series.append({"name": str(table.headers[col_idx])[:18], "values": col_vals})

    if not series:
        return None

    ylabel = f"{series[0]['name']} ({unit_hint})" if len(series) == 1 and unit_hint else (heading[:20] or f"Measured Value ({unit_hint or 'unit'})")
    return {
        "categories": categories,
        "series": series,
        "ylabel": ylabel,
        "panel_label": "a",
    }


def parse_file_to_text(file_path: Path | str) -> str:
    p = Path(file_path)
    ext = p.suffix.lower()
    if ext == ".docx":
        from docx import Document

        doc = Document(str(p))
        parts: List[str] = []
        for para in doc.paragraphs:
            t = para.text.strip()
            if t:
                parts.append(t)
        return "\n".join(parts)
    if ext == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(str(p))
        pages = [pg.extract_text() or "" for pg in reader.pages]
        return "\n".join(pages)
    return p.read_text(encoding="utf-8", errors="ignore")


def parse_docx_structured(
    file_path: Path | str,
    image_output_dir: Optional[Path | str] = None,
    default_title: str = "学术研究工作汇报",
) -> ParsedDocument:
    """Parse a Word (.docx) document preserving sections, tables, embedded figures, SMILES, and metrics."""
    from docx import Document
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    p = Path(file_path)
    doc = Document(str(p))
    out_img_dir = Path(image_output_dir) if image_output_dir is not None else None
    if out_img_dir is not None:
        out_img_dir.mkdir(parents=True, exist_ok=True)

    title = default_title
    title_resolved = False
    sections: List[ParsedSection] = []
    cur_sec: Optional[ParsedSection] = None
    raw_lines: List[str] = []
    img_counter = 0

    def _ensure_section(default_heading: str = "研究背景与科学问题") -> ParsedSection:
        nonlocal cur_sec
        if cur_sec is None:
            cur_sec = ParsedSection(heading=default_heading, content="")
        return cur_sec

    def _flush_section() -> None:
        nonlocal cur_sec
        if cur_sec is not None and (cur_sec.paragraphs or cur_sec.tables or cur_sec.image_paths):
            sections.append(_finalize_section(cur_sec))
        cur_sec = None

    blip_ns = "{http://schemas.openxmlformats.org/officeDocument/2006/main}"
    _ = blip_ns
    rel_attr = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed"

    for child in doc.element.body:
        tag = child.tag.split("}")[-1]
        if tag == "p":
            para = Paragraph(child, doc)
            txt = para.text.strip()
            style_name = (para.style.name if para.style and para.style.name else "").lower()

            # Extract embedded figures bound to this paragraph's section
            extracted_imgs: List[str] = []
            if out_img_dir is not None:
                for blip in child.iter():
                    if not blip.tag.endswith("}blip"):
                        continue
                    rid = blip.attrib.get(rel_attr)
                    if not rid or rid not in doc.part.related_parts:
                        continue
                    rel_part = doc.part.related_parts[rid]
                    blob = getattr(rel_part, "blob", b"")
                    if not blob or len(blob) < 512:
                        continue
                    img_counter += 1
                    target_png = out_img_dir / f"word_fig_{img_counter:02d}.png"
                    try:
                        from PIL import Image

                        with Image.open(BytesIO(blob)) as im:
                            im.convert("RGBA").save(str(target_png), format="PNG")
                        extracted_imgs.append(str(target_png))
                    except Exception:
                        continue

            if not txt:
                if extracted_imgs:
                    _ensure_section().image_paths.extend(extracted_imgs)
                continue

            raw_lines.append(txt)
            is_heading_style = ("heading" in style_name or "标题" in style_name) and "title" not in style_name
            is_title_style = "title" in style_name and not is_heading_style

            if not title_resolved and not _HEADING_PAT.match(txt) and not is_heading_style and (is_title_style or len(txt) <= 48):
                title = txt.lstrip("# ").strip() or title
                title_resolved = True
                if extracted_imgs:
                    _ensure_section().image_paths.extend(extracted_imgs)
                continue

            title_resolved = True
            if (is_heading_style or _HEADING_PAT.match(txt)) and len(txt) <= 68:
                _flush_section()
                cur_sec = ParsedSection(heading=txt.lstrip("# ").strip(), content="")
                if extracted_imgs:
                    cur_sec.image_paths.extend(extracted_imgs)
            else:
                sec = _ensure_section()
                sec.paragraphs.append(txt)
                if extracted_imgs:
                    sec.image_paths.extend(extracted_imgs)

        elif tag == "tbl":
            tbl = Table(child, doc)
            matrix: List[List[str]] = []
            for row in tbl.rows:
                vals = [re.sub(r"\s+", " ", cell.text.strip()) for cell in row.cells]
                if any(vals):
                    matrix.append(vals)
            if len(matrix) >= 2 and len(matrix[0]) >= 2:
                sec = _ensure_section()
                sec.tables.append(ParsedTable(headers=matrix[0], rows=matrix[1:]))
                raw_lines.append(" | ".join(matrix[0]))

    _flush_section()
    raw_text = "\n".join(raw_lines).strip()
    if not sections:
        return parse_scientific_text(raw_text, default_title=title)

    all_smiles: List[str] = []
    for sec in sections:
        for s in sec.smiles:
            if s not in all_smiles:
                all_smiles.append(s)

    is_prop = any(h in raw_text.lower() for h in _PROPOSAL_HINTS)
    return ParsedDocument(
        title=title,
        raw_text=raw_text,
        sections=sections,
        detected_smiles=all_smiles,
        is_proposal_hint=is_prop,
    )


def parse_document_file(
    file_path: Path | str,
    image_output_dir: Optional[Path | str] = None,
    default_title: str = "学术研究工作汇报",
) -> ParsedDocument:
    """Unified entry point for .docx (structured with tables/images), .pdf, .md, and .txt files."""
    p = Path(file_path)
    ext = p.suffix.lower()
    if ext == ".docx":
        return parse_docx_structured(p, image_output_dir=image_output_dir, default_title=default_title)
    if ext == ".pdf" and image_output_dir is not None:
        from ..figure_factory.literature_splitter import extract_figures_from_pdf, segment_composite_figure

        raw_dir = Path(image_output_dir)
        text, raw_figs = extract_figures_from_pdf(p, raw_dir)
        if not text:
            text = parse_file_to_text(p)
        parsed = parse_scientific_text(text, default_title=default_title)
        panel_paths: List[str] = []
        for rf in raw_figs[:10]:
            try:
                panels = segment_composite_figure(
                    rf["orig_path"],
                    raw_dir / "split_panels" / rf["figure_id"],
                    mode="auto",
                    sensitivity=0.5,
                    caption=rf.get("caption", ""),
                    file_prefix=rf["figure_id"],
                )
                for sp in panels[:4]:
                    panel_paths.append(sp.png_path)
            except Exception:
                panel_paths.append(rf["orig_path"])
        if parsed.sections and panel_paths:
            for idx, img_p in enumerate(panel_paths):
                target_sec = parsed.sections[idx % len(parsed.sections)]
                if len(target_sec.image_paths) < 2:
                    target_sec.image_paths.append(img_p)
        return parsed

    text = parse_file_to_text(p)
    return parse_scientific_text(text, default_title=default_title)


def parse_scientific_text(text: str, default_title: str = "工作汇报") -> ParsedDocument:
    raw = (text or "").strip()
    if not raw:
        raw = (
            f"# {default_title}\n"
            "## 1. 背景与目标\n梳理当前核心业务与研究痛点，明确本阶段关键交付目标与评估指标。\n"
            "## 2. 方案与推进\n按优先级拆解核心模块，推进关键节点验证与跨团队协作。\n"
            "## 3. 核心进展与数据\n汇总阶段性实测结果与基线对比，定位主要收益来源。\n"
            "## 4. 总结与下一步计划\n总结阶段性经验，明确下阶段里程碑与资源安排。"
        )

    lines = [ln.rstrip() for ln in raw.splitlines() if ln.strip()]
    title = strip_markdown_markup(default_title) or "工作汇报"
    sections: List[ParsedSection] = []
    cur_heading = "核心内容"
    cur_paras: List[str] = []
    cur_tables: List[ParsedTable] = []

    def _flush() -> None:
        nonlocal cur_paras, cur_tables
        if cur_paras or cur_tables:
            sec = ParsedSection(
                heading=cur_heading,
                content="\n".join(cur_paras),
                paragraphs=list(cur_paras),
                tables=list(cur_tables),
            )
            sections.append(_finalize_section(sec))
            cur_paras = []
            cur_tables = []

    n_lines = len(lines)
    idx = 0
    while idx < n_lines:
        ln = lines[idx].strip()
        if idx == 0 and (ln.startswith("# ") or (not _HEADING_PAT.match(ln) and "|" not in ln and len(ln) <= 52)):
            clean_t = strip_markdown_markup(ln)
            if clean_t:
                title = clean_t
            idx += 1
            continue

        # Detect Markdown pipe table block: header row + separator row (|---|---|) + data rows
        if "|" in ln and idx + 1 < n_lines and _MD_TABLE_SEP_PAT.match(lines[idx + 1].strip()):
            hdrs = _split_md_table_row(ln)
            idx += 2  # skip header + separator
            t_rows: List[List[str]] = []
            while idx < n_lines:
                cand = lines[idx].strip()
                if "|" not in cand or _HEADING_PAT.match(cand):
                    break
                if _MD_TABLE_SEP_PAT.match(cand):
                    idx += 1
                    continue
                row_cells = _split_md_table_row(cand)
                if any(c.strip() for c in row_cells):
                    # Normalize cell count to header count
                    if len(row_cells) < len(hdrs):
                        row_cells.extend([""] * (len(hdrs) - len(row_cells)))
                    t_rows.append(row_cells[: len(hdrs)])
                idx += 1
            if len(hdrs) >= 2 and t_rows:
                cur_tables.append(ParsedTable(headers=hdrs, rows=t_rows))
            continue

        if _HEADING_PAT.match(ln) and len(ln) <= 72 and "|" not in ln:
            _flush()
            cleaned_h = strip_leading_section_index(ln)
            cur_heading = cleaned_h or strip_markdown_markup(ln)
            idx += 1
            continue

        cleaned_line = strip_markdown_markup(ln)
        if cleaned_line:
            cur_paras.append(cleaned_line)
        idx += 1

    _flush()

    if not sections:
        paras = [strip_markdown_markup(p) for p in re.split(r"\n{2,}", raw) if strip_markdown_markup(p)]
        if len(paras) >= 2:
            for i, ch in enumerate(paras[:8]):
                sections.append(_finalize_section(ParsedSection(heading=f"要点 {i + 1}", content=ch, paragraphs=[ch])))
        else:
            chunks = [raw[i : i + 260] for i in range(0, len(raw), 260)]
            for i, ch in enumerate(chunks[:6]):
                sections.append(_finalize_section(ParsedSection(heading=f"第 {i + 1} 部分", content=strip_markdown_markup(ch), paragraphs=[strip_markdown_markup(ch)])))

    smiles_matches: List[str] = []
    for sec in sections:
        for s in sec.smiles:
            if s not in smiles_matches:
                smiles_matches.append(s)
    lower_raw = raw.lower()
    is_prop = any(h in lower_raw for h in _PROPOSAL_HINTS)

    return ParsedDocument(
        title=title,
        raw_text=raw,
        sections=sections,
        detected_smiles=smiles_matches,
        is_proposal_hint=is_prop,
    )
