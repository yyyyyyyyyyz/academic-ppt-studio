"""Run-Level Word Sync — Preserves Original XML Font/Color Formatting While Offloading Overflow."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn as docx_qn
from docx.shared import Inches as DocxInches, Pt as DocxPt, RGBColor as DocxRGB
from pptx import Presentation

from ..schemas.deck_spec import DeckSpec, SlideType
from .xml_utils import normalize_scientific_markup, parse_markup_segments


def extract_docx_sections(docx_path: Path | str) -> Dict[str, str]:
    """Extract heading -> body paragraph text mapping from a Word (.docx) document."""
    doc = Document(str(docx_path))
    sections: Dict[str, List[str]] = {}
    current_heading = "Overview"
    sections[current_heading] = []

    for para in doc.paragraphs:
        txt = para.text.strip()
        if not txt:
            continue
        style_name = (para.style.name or "").lower() if para.style else ""
        if "heading" in style_name or txt.startswith(("1.", "2.", "3.", "4.", "一、", "二、", "三、", "四、")):
            current_heading = txt
            sections.setdefault(current_heading, [])
        else:
            sections[current_heading].append(txt)

    return {k: "\n".join(v).strip() for k, v in sections.items() if v}


def _replace_paragraph_runs_preserving_style(paragraph, new_text: str) -> None:
    """Replace text inside existing XML runs without calling shape.text = ... (preserves fonts & colors)."""
    clean_text = normalize_scientific_markup(new_text).replace("_{", "").replace("^{", "").replace("}", "")
    if not paragraph.runs:
        r = paragraph.add_run()
        r.text = clean_text
        return
    paragraph.runs[0].text = clean_text
    for r in paragraph.runs[1:]:
        r.text = ""


def sync_word_into_pptx(
    docx_path: Union[Path, str, BytesIO],
    input_pptx: Union[Path, str, BytesIO],
    output_pptx: Union[Path, str, BytesIO],
    max_slide_chars: int = 70,
) -> Dict[str, object]:
    """Synchronize updated Word prose into an existing .pptx while preserving run styles and offloading excess to notes."""
    if isinstance(docx_path, BytesIO):
        docx_path.seek(0)
        sections = _extract_docx_sections_from_doc(Document(docx_path))
    else:
        sections = extract_docx_sections(docx_path)
    if isinstance(input_pptx, BytesIO):
        input_pptx.seek(0)
        prs = Presentation(input_pptx)
    else:
        prs = Presentation(str(input_pptx))
    updated_slides: List[int] = []

    section_items = list(sections.items())
    for s_idx, slide in enumerate(prs.slides, start=1):
        # Match by slide title substring or fallback sequential section
        title_shape = None
        takeaway_shape = None
        for shp in slide.shapes:
            if not shp.has_text_frame:
                continue
            if getattr(shp, "name", "") == "L3_title":
                title_shape = shp
            elif getattr(shp, "name", "") == "L3_takeaway":
                takeaway_shape = shp

        matched_text: Optional[str] = None
        slide_title = title_shape.text_frame.text.strip() if title_shape else ""
        for heading, body in section_items:
            if slide_title and (slide_title[:4] in heading or heading[:4] in slide_title):
                matched_text = body
                break

        if not matched_text and section_items and takeaway_shape is not None:
            matched_text = section_items[min(s_idx - 1, len(section_items) - 1)][1]

        if matched_text and takeaway_shape is not None and takeaway_shape.text_frame.paragraphs:
            short_takeaway = matched_text.splitlines()[0][:max_slide_chars]
            if len(matched_text.splitlines()[0]) > max_slide_chars:
                short_takeaway = short_takeaway.rstrip("，。.; ") + "。"
            _replace_paragraph_runs_preserving_style(takeaway_shape.text_frame.paragraphs[0], short_takeaway)

            # Offload full detail cleanly to speaker notes
            notes_tf = slide.notes_slide.notes_text_frame
            existing_notes = notes_tf.text.strip()
            sync_block = f"\n[Word Sync Update]\n{matched_text}"
            notes_tf.text = (existing_notes + sync_block).strip()
            updated_slides.append(s_idx)

    if isinstance(output_pptx, BytesIO):
        prs.save(output_pptx)
        output_pptx.seek(0)
        return {
            "updated_slides": updated_slides,
            "sections_parsed": len(sections),
            "output_pptx": None,
        }

    out_p = Path(output_pptx)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out_p))
    return {
        "updated_slides": updated_slides,
        "sections_parsed": len(sections),
        "output_pptx": str(out_p),
    }


def _extract_docx_sections_from_doc(doc: Document) -> Dict[str, str]:
    sections: Dict[str, List[str]] = {}
    current_heading = "Overview"
    sections[current_heading] = []
    for para in doc.paragraphs:
        txt = para.text.strip()
        if not txt:
            continue
        style_name = (para.style.name or "").lower() if para.style else ""
        if "heading" in style_name or txt.startswith(("1.", "2.", "3.", "4.", "一、", "二、", "三、", "四、")):
            current_heading = txt
            sections.setdefault(current_heading, [])
        else:
            sections[current_heading].append(txt)
    return {k: "\n".join(v).strip() for k, v in sections.items() if v}


def _add_markup_runs_docx(para, text: str, *, size_pt: float = 10.5, bold: bool = False, color_rgb: Optional[Tuple[int, int, int]] = None) -> None:
    for seg_txt, base_kind in parse_markup_segments(text or ""):
        if not seg_txt:
            continue
        r = para.add_run(seg_txt)
        r.font.size = DocxPt(size_pt)
        r.font.bold = bold
        if color_rgb:
            r.font.color.rgb = DocxRGB(*color_rgb)
        if base_kind == "sub":
            r.font.subscript = True
        elif base_kind == "sup":
            r.font.superscript = True


def _apply_docx_three_line_borders(table) -> None:
    tblPr = table._tbl.tblPr
    for old in list(tblPr.findall(docx_qn("w:tblBorders"))):
        tblPr.remove(old)
    borders = OxmlElement("w:tblBorders")
    for edge, val, sz in (
        ("top", "single", "12"),       # 1.5 pt
        ("bottom", "single", "12"),    # 1.5 pt
        ("left", "none", "0"),
        ("right", "none", "0"),
        ("insideV", "none", "0"),
        ("insideH", "none", "0"),
    ):
        el = OxmlElement(f"w:{edge}")
        el.set(docx_qn("w:val"), val)
        if sz != "0":
            el.set(docx_qn("w:sz"), sz)
            el.set(docx_qn("w:space"), "0")
            el.set(docx_qn("w:color"), "162032")
        borders.append(el)
    tblPr.append(borders)
    if table.rows:
        for cell in table.rows[0].cells:
            tcPr = cell._tc.get_or_add_tcPr()
            for old in list(tcPr.findall(docx_qn("w:tcBorders"))):
                tcPr.remove(old)
            tcB = OxmlElement("w:tcBorders")
            b_el = OxmlElement("w:bottom")
            b_el.set(docx_qn("w:val"), "single")
            b_el.set(docx_qn("w:sz"), "6")  # 0.75 pt
            b_el.set(docx_qn("w:space"), "0")
            b_el.set(docx_qn("w:color"), "162032")
            tcB.append(b_el)
            tcPr.append(tcB)


def export_deck_to_word_outline(deck: DeckSpec) -> BytesIO:
    """Export structured chapter outline, takeaways, three-line tables, notes & unique citations as an editable .docx."""
    doc = Document()
    for sec in doc.sections:
        sec.top_margin = DocxInches(0.85)
        sec.bottom_margin = DocxInches(0.85)
        sec.left_margin = DocxInches(0.95)
        sec.right_margin = DocxInches(0.95)

    p_title = doc.add_heading(level=0)
    _add_markup_runs_docx(p_title, deck.meta.deck_title or "学术汇报大纲", size_pt=18.0, bold=True, color_rgb=(30, 41, 59))

    meta_parts = [x for x in (deck.meta.author, deck.meta.affiliation, deck.meta.advisor and f"导师：{deck.meta.advisor}", deck.meta.date_str) if x]
    if meta_parts:
        pm = doc.add_paragraph()
        _add_markup_runs_docx(pm, "  |  ".join(meta_parts), size_pt=10.0, color_rgb=(100, 116, 139))

    seen_cits = set()
    citations: List[str] = []

    for sl in deck.slides:
        if sl.slide_type == SlideType.cover:
            continue
        if sl.slide_type == SlideType.part_divider:
            ph = doc.add_heading(level=1)
            _add_markup_runs_docx(ph, f"{sl.eyebrow}  {sl.title}".strip(), size_pt=14.0, bold=True, color_rgb=(46, 71, 93))
            if sl.takeaway:
                pt = doc.add_paragraph()
                _add_markup_runs_docx(pt, sl.takeaway, size_pt=10.5, color_rgb=(71, 85, 105))
            continue

        ph = doc.add_heading(level=2)
        _add_markup_runs_docx(ph, f"P{sl.slide_no:02d}  {sl.title}", size_pt=12.5, bold=True, color_rgb=(30, 41, 59))

        if sl.takeaway:
            pt = doc.add_paragraph()
            _add_markup_runs_docx(pt, "核心结论：", size_pt=10.5, bold=True, color_rgb=(46, 71, 93))
            _add_markup_runs_docx(pt, sl.takeaway, size_pt=10.5, color_rgb=(30, 41, 59))

        for ins in sl.insights:
            pi = doc.add_paragraph(style="List Bullet")
            if ins.heading:
                _add_markup_runs_docx(pi, f"{ins.heading}：", size_pt=10.0, bold=True, color_rgb=(30, 41, 59))
            _add_markup_runs_docx(pi, ins.body, size_pt=10.0, color_rgb=(51, 65, 85))

        if sl.table_data and sl.table_data.headers:
            td = sl.table_data
            if td.caption:
                pc = doc.add_paragraph()
                _add_markup_runs_docx(pc, td.caption, size_pt=9.5, bold=True, color_rgb=(71, 85, 105))
            tbl = doc.add_table(rows=len(td.rows) + 1, cols=len(td.headers))
            _apply_docx_three_line_borders(tbl)
            for ci, htxt in enumerate(td.headers):
                cell_p = tbl.cell(0, ci).paragraphs[0]
                _add_markup_runs_docx(cell_p, str(htxt), size_pt=9.5, bold=True, color_rgb=(46, 71, 93))
            for ri, row in enumerate(td.rows):
                for ci in range(len(td.headers)):
                    val = str(row[ci] if ci < len(row) else "")
                    cell_p = tbl.cell(ri + 1, ci).paragraphs[0]
                    _add_markup_runs_docx(cell_p, val, size_pt=9.5, color_rgb=(30, 41, 59))
            doc.add_paragraph()

        cit = (sl.citation or "").strip()
        if cit:
            pr = doc.add_paragraph()
            _add_markup_runs_docx(pr, f"引文：{cit}", size_pt=9.0, color_rgb=(100, 116, 139))
            ck = cit.lower()
            if ck not in seen_cits:
                seen_cits.add(ck)
                citations.append(cit)

        if sl.speaker_notes and sl.speaker_notes.strip():
            pn = doc.add_paragraph()
            _add_markup_runs_docx(pn, "演讲备注：", size_pt=9.0, bold=True, color_rgb=(100, 116, 139))
            _add_markup_runs_docx(pn, sl.speaker_notes.strip(), size_pt=9.0, color_rgb=(100, 116, 139))

    if citations:
        prh = doc.add_heading(level=1)
        _add_markup_runs_docx(prh, "参考文献汇总", size_pt=13.5, bold=True, color_rgb=(46, 71, 93))
        for idx, c in enumerate(citations, start=1):
            p = doc.add_paragraph()
            _add_markup_runs_docx(p, f"[{idx}] {c}", size_pt=9.5, color_rgb=(51, 65, 85))

    buf = BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf
