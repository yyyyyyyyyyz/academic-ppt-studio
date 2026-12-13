"""Planner Agent — Parses Documents into DeckSpec v4.0 with Free Slide Count, Notes Offloading & Faithfull Zero-LLM Mode."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

from ..disciplines import get_discipline, resolve_discipline
from ..figure_factory.chem_grounding import extract_compounds_from_text, resolve_compound_smiles
from ..providers.llm_image_provider import ModelProvider
from ..schemas.deck_spec import (
    CoverTemplateId,
    DeckMeta,
    DeckSpec,
    DesignStyle,
    DisciplineId,
    InsightItem,
    KpiItem,
    LayoutId,
    ScenarioType,
    SlideSpec,
    SlideType,
    TableData,
    TemplatePackId,
)
from .art_director_agent import ArtDirectorAgent
from .doc_parser import (
    ParsedDocument,
    ParsedSection,
    clean_prose_without_smiles,
    extract_chart_data_from_table,
    parse_scientific_text,
    strip_leading_section_index,
    strip_markdown_markup,
)


_CANONICAL_TOPICS = [
    ("背景与目标", "BACKGROUND", "梳理当前核心背景与待解决问题，明确目标与评估口径。"),
    ("现状与分析", "ANALYSIS", "对比既有方案优缺点，定位主要瓶颈与改进空间。"),
    ("核心方案", "APPROACH", "拆解关键执行步骤、模块分工与验证路径。"),
    ("进展与数据", "RESULTS", "汇总阶段性关键指标与量化对照结果。"),
    ("风险与对策", "MITIGATION", "识别潜在风险边界并制定应对预案。"),
    ("总结与计划", "NEXT STEPS", "总结核心产出并明确下阶段里程碑。"),
]

_LEAD_FILLER_PAT = re.compile(r"^(?:因此|进一步|随后|此外|同时|相较(?:于)?|基于此|研究表明|结果表明|实验显示)[，,\s]*")
_HEADING_BREAK_PAT = re.compile(r"[：:，,]|\s*(?:表明|显示|采用|建立|实现|达到|证实|提出|发现|揭示|保持|诱导)\s*")


def _split_clean_sentences(sec: ParsedSection) -> List[str]:
    """Split a ParsedSection into clean, SMILES-stripped informative sentences."""
    raw_paras = sec.paragraphs if sec.paragraphs else sec.content.splitlines()
    sentences: List[str] = []
    for para in raw_paras:
        cleaned = clean_prose_without_smiles(para)
        if not cleaned:
            continue
        parts = re.split(r"[。！？；;\n]+", cleaned)
        for part in parts:
            s = part.strip(" ，,;；:：")
            if len(s) >= 8:
                sentences.append(s)
    return sentences


_NUM_UNIT_TOKEN_PAT = re.compile(
    r"-?\d+(?:\.\d+)?(?:\s*(?:%|‰|个百分点|倍|x|X|ms|s|min|h|FPS|GB|MB|KB|TB|元/次|万元|亿元|元|万|亿|条|次|天|周|月|年|例|家|nM|μM|uM|eV|nm|mol%|ppm|mg/kg|kcal/mol))?"
)


def _derive_heading_from_sentence(sentence: str, fallback_idx: int) -> str:
    """Extract a concise heading without ever slicing a number+unit or English word in half."""
    stripped = strip_markdown_markup(_LEAD_FILLER_PAT.sub("", sentence.strip()))
    chunks = _HEADING_BREAK_PAT.split(stripped, maxsplit=1)
    head = chunks[0].strip() if chunks else stripped
    if len(head) > 16:
        head = _truncate_clean(head, 16, ellipsis=False)
    head = head.rstrip("的与和及 ")
    if len(head) < 2:
        head = f"要点 {fallback_idx:02d}"
    return head


def _clean_nav_tab_label(heading: str, idx: int) -> str:
    """Produce a short top-nav label that fits comfortably without mid-word English truncation."""
    raw = (heading or "").strip()
    raw = re.sub(r"^(?:\d+[.、\s]+|[一二三四五六七八九十]+[、.\s]+|第[一二三四五六七八九十\d]+[章节部分]\s*)", "", raw).strip()
    if not raw:
        return f"章节 {idx + 1}"
    if "·" in raw:
        raw = raw.split("·", 1)[0].strip()
    if "：" in raw:
        raw = raw.split("：", 1)[0].strip()
    # Clean connectors like "与" when shortened
    tokens = [t for t in re.split(r"(?:\s+|与|及)", raw) if t]
    if len(tokens) >= 2 and any(t.isascii() for t in tokens):
        # Preserve intact English technical token (e.g. CONSORT, XPS, DFT, ROC, SEM, DID)
        if tokens[0].isascii() and len(tokens[0]) <= 10:
            second = tokens[1][:2] if not tokens[1].isascii() else ""
            cand = f"{tokens[0]} {second}".strip() if second else tokens[0]
            if len(cand) <= 10:
                return cand
        if len(tokens[0]) <= 4 and tokens[1].isascii() and len(tokens[1]) <= 8:
            return f"{tokens[0]} {tokens[1]}"

    budget = 0.0
    out_chars: List[str] = []
    i = 0
    while i < len(raw):
        ch = raw[i]
        if ch.isascii() and ch.isalnum():
            j = i
            while j < len(raw) and raw[j].isascii() and (raw[j].isalnum() or raw[j] in "-/+"):
                j += 1
            word = raw[i:j]
            w_cost = len(word) * 0.56
            if out_chars and budget + w_cost > 7.2:
                break
            out_chars.append(word)
            budget += w_cost
            i = j
        else:
            c_cost = 0.45 if ch.isspace() else 1.0
            if budget + c_cost > 6.5:
                break
            out_chars.append(ch)
            budget += c_cost
            i += 1
    res = "".join(out_chars).strip(" 的与和及·：-")
    return res or raw[:6]


def _derive_highlight_from_sentence(sentence: str, metrics: List[Tuple[str, str]]) -> Optional[str]:
    """Pick a high-signal numeric metric directly present in the sentence without chopping units."""
    for val, _ in metrics:
        if val and val in sentence:
            return val[:18]
    m_num = re.search(
        r"(-?\d+(?:\.\d+)?\s*(?:%|个百分点|倍|x|nM|μM|uM|h|mol%|ppm|kcal/mol|mg/kg|ms|s|FPS|元/次|万元|亿元|元|万|亿|月|天|周|例|次|GB|MB))",
        sentence,
    )
    if m_num:
        return m_num.group(1).strip()[:18]
    return None


def _truncate_clean(text: str, max_len: int, *, ellipsis: bool = True) -> str:
    """Truncate cleanly while NEVER splitting inside a number+unit (42%, 800ms, 0.08元) or ASCII word."""
    s = (text or "").strip()
    if len(s) <= max_len:
        return s

    cut_pos = max_len
    # If cut_pos lands inside any numeric+unit token, extend past it (within +8 chars) or back off before it
    for m in _NUM_UNIT_TOKEN_PAT.finditer(s):
        if m.start() < cut_pos < m.end():
            if m.end() <= max_len + 8:
                cut_pos = m.end()
            elif m.start() >= max(4, max_len // 2):
                cut_pos = m.start()
            break

    # Do not split inside an ASCII alphanumeric word
    while cut_pos < min(len(s), max_len + 10) and cut_pos > 0 and s[cut_pos - 1].isascii() and s[cut_pos - 1].isalnum() and s[cut_pos].isascii() and s[cut_pos].isalnum():
        cut_pos += 1

    if cut_pos >= len(s):
        return s

    cut = s[:cut_pos]
    for sep in ("。", "；", "，", "、", "：", ",", ";", " "):
        pos = cut.rfind(sep)
        if pos >= int(max_len * 0.58):
            out = cut[:pos].rstrip("，、：,; ")
            return out + ("。" if ellipsis and sep in ("。", "；", "，") else ("…" if ellipsis else ""))
    out = cut.rstrip("，、：,; ")
    return out + ("…" if ellipsis else "")


def _build_deterministic_slide_fields(
    sec: ParsedSection,
    c_idx: int,
) -> Tuple[str, List[KpiItem], List[InsightItem], Optional[TableData]]:
    """Build faithful slide takeaway, real KPIs, real insights, and Word table with zero hardcoded fake data."""
    sentences = _split_clean_sentences(sec)
    metrics = sec.metrics

    # 1. Takeaway: prefer sentence containing numeric evidence or conclusion verbs
    best_sent = sentences[0] if sentences else clean_prose_without_smiles(sec.heading)
    for sent in sentences:
        if any(k in sent for k in ("表明", "实现", "达到", "降低", "提升", "发现", "亟需", "IC50", "%", "倍")):
            best_sent = sent
            break
    takeaway = _truncate_clean(best_sent, 72)
    if takeaway and not takeaway.endswith(("。", "…", ".", "!", "？", "?")):
        takeaway += "。"

    # 2. KPIs strictly from extracted numbers in this section (deduplicated, never fabricate)
    kpis: List[KpiItem] = []
    seen_kpi: set[Tuple[str, str]] = set()
    kpi_tokens = ("s1", "s2", "alert")
    for idx, (val, lbl) in enumerate(metrics):
        sig = (val.strip(), lbl.strip())
        if sig in seen_kpi:
            continue
        seen_kpi.add(sig)
        kpis.append(KpiItem(value=val, label=lbl, color_token=kpi_tokens[len(kpis) % len(kpi_tokens)]))
        if len(kpis) >= 3:
            break

    # 3. Insights strictly from real sentences of this section (preserve intact numbers & up to 4 items)
    insights: List[InsightItem] = []
    source_sents = list(sentences[:4])
    if len(source_sents) == 1 and ("，" in source_sents[0] or "；" in source_sents[0]):
        clauses = [c.strip(" ，；。") for c in re.split(r"[，；]+", source_sents[0]) if len(c.strip()) >= 6]
        if len(clauses) >= 2:
            source_sents = clauses[:4]

    for i, sent in enumerate(source_sents):
        clean_sent = strip_markdown_markup(sent)
        heading = _derive_heading_from_sentence(clean_sent, i + 1)
        body = _truncate_clean(clean_sent, 82)
        if body and not body.endswith(("。", "…", ".", "!", "？", "?")):
            body += "。"
        insights.append(
            InsightItem(
                index=f"0{i + 1}",
                heading=heading,
                body=body,
                highlight=_derive_highlight_from_sentence(clean_sent, metrics),
            )
        )
    if not insights and not sec.tables:
        clean_title = strip_leading_section_index(sec.heading)
        insights.append(
            InsightItem(
                index="01",
                heading=_truncate_clean(clean_title, 16, ellipsis=False) or f"板块 {c_idx + 1:02d}",
                body=clean_prose_without_smiles(sec.content) or clean_title,
                highlight=metrics[0][0] if metrics else None,
            )
        )

    # 4. Real Word / Markdown table if attached to this section (preserve full numbers/cells!)
    table_data: Optional[TableData] = None
    if sec.tables:
        tbl = sec.tables[0]
        table_data = TableData(
            headers=[strip_markdown_markup(str(h))[:28] for h in tbl.headers[:8]],
            rows=[[strip_markdown_markup(str(c))[:36] for c in r[:8]] for r in tbl.rows[:12]],
        )

    return takeaway, kpis, insights, table_data


_CONT_SUFFIX_PAT = re.compile(r"\s*[（(]续(?:\s*\d+)?[)）]\s*$")


def _expand_sections_to_count(sections: List[ParsedSection], target_count: int) -> List[ParsedSection]:
    """Sub-split only genuinely multi-sentence sections when explicitly asked; NEVER create '(续) (续)' or duplicate tables."""
    expanded = list(sections)
    if not expanded or len(expanded) >= target_count:
        return expanded

    cont_counts: Dict[str, int] = {}
    while len(expanded) < target_count:
        best_idx = -1
        best_len = 0
        for i, sec in enumerate(expanded):
            sents = _split_clean_sentences(sec)
            if len(sents) >= 4 and len(sec.content) > best_len:
                best_len = len(sec.content)
                best_idx = i
        if best_idx < 0:
            break
        src = expanded[best_idx]
        base_head = _CONT_SUFFIX_PAT.sub("", strip_leading_section_index(src.heading)).strip() or src.heading
        cont_counts[base_head] = cont_counts.get(base_head, 1) + 1
        part_no = cont_counts[base_head]
        sents = _split_clean_sentences(src)
        mid = max(2, len(sents) // 2)
        first_sents = sents[:mid]
        second_sents = sents[mid:]
        sec_a = ParsedSection(
            heading=src.heading,
            content="。".join(first_sents) + "。",
            paragraphs=first_sents,
            tables=list(src.tables),
            image_paths=list(src.image_paths[:1]),
            smiles=list(src.smiles[:1]),
            metrics=src.metrics[:2],
        )
        sec_b = ParsedSection(
            heading=f"{base_head}（续{part_no}）" if part_no > 2 else f"{base_head}（续）",
            content="。".join(second_sents) + "。",
            paragraphs=second_sents,
            tables=[],
            image_paths=list(src.image_paths[1:] if len(src.image_paths) > 1 else []),
            smiles=list(src.smiles[1:] if len(src.smiles) > 1 else []),
            metrics=src.metrics[2:],
        )
        expanded[best_idx : best_idx + 1] = [sec_a, sec_b]
    return expanded


class PlannerAgent:
    """Transforms any scientific document or prompt into a complete DeckSpec v4.0."""

    def __init__(self, provider: Optional[ModelProvider] = None) -> None:
        self.provider = provider or ModelProvider()
        self.art_director = ArtDirectorAgent(provider=self.provider)

    def _compute_structure_plan(
        self,
        target_slide_count: int,
        include_toc: bool = True,
        include_dividers: Optional[bool] = None,
    ) -> List[str]:
        """Determine exact sequence of slide types including Cover, TOC, Part Dividers, Content, and Closing."""
        n = max(3, min(40, int(target_slide_count)))
        if n <= 3:
            return ["cover"] + ["content"] * (n - 2) + ["closing"]

        use_dividers = include_dividers if include_dividers is not None else (n >= 10)
        if not use_dividers:
            if include_toc:
                return ["cover", "toc"] + ["content"] * (n - 3) + ["closing"]
            return ["cover"] + ["content"] * (n - 2) + ["closing"]

        if n == 4:
            return ["cover", "toc", "content", "closing"] if include_toc else ["cover", "part_1", "content", "closing"]
        if n == 5:
            return ["cover", "toc", "part_1", "content", "closing"]

        part_count = 2 if n < 13 else (3 if n < 24 else 4)
        overhead = 3 if include_toc else 2  # cover + (toc) + closing
        remaining_content = n - overhead - part_count
        if remaining_content < part_count:
            part_count = max(1, remaining_content)
            remaining_content = n - overhead - part_count
        seq = ["cover", "toc"] if include_toc else ["cover"]
        per_part = max(1, remaining_content // part_count)
        extra = remaining_content - per_part * part_count
        for p in range(part_count):
            seq.append(f"part_{p + 1}")
            c_cnt = per_part + (1 if p < extra else 0)
            seq.extend(["content"] * c_cnt)
        seq.append("closing")
        return seq[:n]

    def _try_llm_content_outline(
        self,
        doc: ParsedDocument,
        num_content: int,
        scenario: ScenarioType,
        is_proposal: bool,
        discipline: DisciplineId = DisciplineId.chem_pharma,
    ) -> Optional[List[Dict[str, Any]]]:
        if self.provider.active_text_backend() == "local":
            return None

        disc_prof = get_discipline(discipline)
        table_summaries: List[str] = []
        for idx, sec in enumerate(doc.sections):
            for tbl in sec.tables[:2]:
                rows_txt = "; ".join([" | ".join(r[:5]) for r in ([tbl.headers] + tbl.rows[:4])])
                table_summaries.append(f"[Sec {idx + 1} Table]: {rows_txt}")
        compound_list = extract_compounds_from_text(doc.raw_text)[:12]
        compound_summary = ", ".join(f"{lbl}={smi}" for lbl, smi in compound_list) if compound_list else "None detected"

        from ..schemas.deck_spec import V5_LAYOUT_IDS
        from .outline_agent import load_word_outline_skill

        skill_guidance = load_word_outline_skill()
        layout_enum_str = "|".join(f'"{lid.value}"' for lid in sorted(V5_LAYOUT_IDS, key=lambda x: x.value))
        presets_str = "|".join(disc_prof.recommended_origin_presets or ["nature_grouped_bar"])
        mechs_str = "|".join(disc_prof.recommended_mech_modes or ["roadmap_4stage"])
        sys_p = (
            f"{skill_guidance}\n\n"
            f"Active Discipline: {disc_prof.name} ({disc_prof.id.value}) — {disc_prof.description}.\n"
            "Now map the manuscript into strict SlideSpec JSON with layout choice AND visual drawing instructions per slide:\n"
            '{"slides": [{"section_name": str, "eyebrow": str, '
            f'"layout_id": {layout_enum_str}, '
            '"title": str (<=22 chars), "takeaway": str (<=40 chars, 1 sentence), '
            '"kpis": [{"value": str, "label": str, "color_token": "s1"|"s2"|"s3"|"alert"}], '
            '"insights": [{"index": "01", "heading": str, "body": str (2 concise lines "短标题：结论\\n短标题：指标", <=64 chars), "highlight": str (2-10 chars)}], '
            '"visual_plan": {"mode": "origin_real_data"|"vector_mech"|"chemdraw_2d"|"pymol_3d"|"chemdraw_and_3d"|"multi_panel_chem_origin"|"mechanism_3d_pathway"|"blender_3d_ai", '
            f'"origin_preset": "{presets_str}|origin_bar_swarm_stat|origin_dual_y_axis|origin_violin_box|origin_3d_surface|origin_dose_response|origin_multi_panel_word", "mech_mode": "{mechs_str}", '
            '"blender_scene": "nanocatalyst_slab"|"lipid_nanoparticle_cutaway"|"layered_heterojunction"|"neural_transformer_tower"|"microfluidic_reactor_3d"|"multiscale_framework_3d", '
            '"compound_name": str, "smiles": str, "chem_style": "nature_burgundy"|"shaded_scaffold"|"jacs_terracotta"|"reactive_spot"|"minimal_mono"|"acs1996", '
            '"chart_data": {"categories": [str], "series": [{"name": str, "values": [float]}], "ylabel": str, "p_value": str}, '
            '"pathway_spec": {"title_top": str, "blocked_label": str, "sub_box_label": str, "nodes": [{"smiles": str, "label": str}], "step_labels": [str]}, '
            '"scene_description": str}, '
            '"speaker_notes": str}]}\n'
            f"Produce EXACTLY {num_content} items in slides. Vary layout_id cleanly across adjacent slides. "
            "Never invent numbers in chart_data—only extract real measurements from text/tables. "
            "Keep slide body text ultra-concise and put experimental details in speaker_notes. "
            + ("This is a research PROPOSAL: do NOT fabricate experimental yields or curves." if is_proposal else "")
        )
        extra_context = ""
        if table_summaries:
            extra_context += "\n\nExtracted Word Tables:\n" + "\n".join(table_summaries[:6])
        extra_context += f"\n\nDetected Compounds/SMILES:\n{compound_summary}"
        usr_p = f"Title: {doc.title}\nScenario: {scenario.value}\nDocument:\n{doc.raw_text[:14000]}{extra_context}"
        res = self.provider.generate_json(sys_p, usr_p, timeout=55.0)
        if isinstance(res, dict) and isinstance(res.get("slides"), list) and len(res["slides"]) >= 1:
            from rdkit import Chem
            for item in res["slides"]:
                if isinstance(item, dict) and isinstance(item.get("visual_plan"), dict):
                    vp = item["visual_plan"]
                    raw_smi = str(vp.get("smiles") or vp.get("compound_name") or "").strip()
                    if raw_smi:
                        resolved = resolve_compound_smiles(raw_smi, allow_pubchem=True)
                        if resolved and Chem.MolFromSmiles(resolved) is not None:
                            vp["smiles"] = resolved
                        else:
                            vp.pop("smiles", None)
                            vp["smiles_warning"] = f"Invalid SMILES filtered: {raw_smi}"
            return res["slides"]
        return None

    def plan_deck(
        self,
        source_text: str,
        deck_title: Optional[str] = None,
        author: str = "Researcher",
        affiliation: str = "School of Pharmaceutical Sciences",
        scenario: ScenarioType = ScenarioType.defense,
        target_slide_count: int = 10,
        palette_id: str = "lancet",
        is_proposal: Optional[bool] = None,
        deck_id: str = "deck_active",
        design_style: DesignStyle = DesignStyle.defense_modular,
        cover_template: Optional[CoverTemplateId] = None,
        advisor: str = "",
        date_str: str = "",
        parsed_doc: Optional[ParsedDocument] = None,
        include_dividers: Optional[bool] = None,
        discipline: str = "auto",
        template_pack_id: Optional[TemplatePackId] = None,
    ) -> DeckSpec:
        resolved_pack_id: Optional[TemplatePackId] = template_pack_id
        if template_pack_id is not None:
            from ..templates import get_template_pack
            _pack = get_template_pack(template_pack_id)
            resolved_pack_id = _pack.id
            if design_style != DesignStyle.zero_fill_frameless:
                design_style = _pack.design_style
            if cover_template is None:
                cover_template = _pack.cover_template
        doc = parsed_doc or parse_scientific_text(source_text, default_title=deck_title or "工作汇报")
        final_title = strip_markdown_markup(deck_title) if deck_title and deck_title.strip() else doc.title
        proposal_flag = doc.is_proposal_hint if is_proposal is None else is_proposal
        resolved_disc = resolve_discipline(discipline, text=doc.raw_text, title=final_title, detected_smiles=doc.detected_smiles)
        disc_prof = get_discipline(resolved_disc)
        canon_topics = _CANONICAL_TOPICS
        raw_author = (author or "").strip()
        final_author = "" if raw_author in ("Researcher", "汇报人") else raw_author
        final_affiliation = (affiliation or "").strip()
        if final_affiliation in ("School of Pharmaceutical Sciences", "药学院计算与合成实验室", "科研实验课题组"):
            final_affiliation = ""
        final_advisor = (advisor or "").strip()

        # Auto-match content slides by default (target_slide_count <= 0) AND never drop real sections or force-pad with fake slides!
        raw_section_count = len(doc.sections)
        auto_mode = int(target_slide_count or 0) <= 0
        if auto_mode:
            include_toc = raw_section_count >= 3
            use_div = bool(include_dividers) and raw_section_count >= 8
            planned_count = raw_section_count
            part_count = (2 if planned_count < 12 else 3) if use_div else 0
            seq = ["cover"] + (["toc"] if include_toc else [])
            if part_count > 0:
                per_p = max(1, planned_count // part_count)
                extra_p = planned_count - per_p * part_count
                for pi in range(part_count):
                    seq.append(f"part_{pi + 1}")
                    seq.extend(["content"] * (per_p + (1 if pi < extra_p else 0)))
            else:
                seq.extend(["content"] * planned_count)
            seq.append("closing")
        else:
            include_toc = (design_style != DesignStyle.zero_fill_frameless and raw_section_count >= 2) or (target_slide_count >= 11)
            eff_div = False if raw_section_count <= 5 else include_dividers
            seq = self._compute_structure_plan(
                target_slide_count,
                include_toc=include_toc,
                include_dividers=eff_div,
            )
            num_content_req = sum(1 for item in seq if item == "content")
            if raw_section_count > num_content_req:
                # Never silently drop trailing user sections (e.g. section 4 '下一步计划')!
                seq = ["cover"] + (["toc"] if include_toc else []) + ["content"] * raw_section_count + ["closing"]

        num_content = sum(1 for item in seq if item == "content")
        llm_slides = self._try_llm_content_outline(doc, num_content, scenario, proposal_flag, discipline=resolved_disc)
        if llm_slides:
            planned_sections = doc.sections
        else:
            # Never force-pad with fake placeholder topics when user text only has N real sections
            planned_sections = _expand_sections_to_count(doc.sections, num_content)
            if len(planned_sections) < num_content:
                trimmed_seq: List[str] = []
                kept_c = 0
                for item in seq:
                    if item == "content":
                        if kept_c < len(planned_sections):
                            trimmed_seq.append(item)
                            kept_c += 1
                    else:
                        trimmed_seq.append(item)
                # Drop trailing part divider that has no following content slide
                cleaned_seq: List[str] = []
                for idx_s, it in enumerate(trimmed_seq):
                    if it.startswith("part_"):
                        has_next_c = any(x == "content" for x in trimmed_seq[idx_s + 1 :])
                        next_is_part = idx_s + 1 < len(trimmed_seq) and trimmed_seq[idx_s + 1].startswith("part_")
                        if not has_next_c or next_is_part:
                            continue
                    cleaned_seq.append(it)
                seq = cleaned_seq
                num_content = kept_c

        slides: List[SlideSpec] = []
        content_cursor = 0
        toc_titles: List[str] = [strip_leading_section_index(sec.heading) for sec in doc.sections[:8]]

        for s_no, slot in enumerate(seq, start=1):
            if slot == "cover":
                cover_spec = SlideSpec(
                    slide_no=s_no,
                    slide_type=SlideType.cover,
                    layout_id=LayoutId.cover,
                    eyebrow="",
                    title=final_title,
                    takeaway="",
                    speaker_notes=f"开场介绍：{final_title}。",
                )
                slides.append(
                    self.art_director.direct_slide(
                        cover_spec,
                        palette_id=palette_id,
                        is_proposal=proposal_flag,
                        detected_smiles=doc.detected_smiles,
                        design_style=design_style,
                    )
                )
            elif slot == "toc":
                slides.append(
                    SlideSpec(
                        slide_no=s_no,
                        slide_type=SlideType.toc,
                        layout_id=LayoutId.toc,
                        eyebrow="CONTENTS",
                        title="目录",
                        takeaway="",
                        toc_items=toc_titles,
                        speaker_notes="概览本次汇报的核心章节。",
                    )
                )
            elif slot.startswith("part_"):
                p_idx = int(slot.split("_")[1]) - 1
                # Always take title from the actual first content slide following this divider (prevents reversed order!)
                next_sec = planned_sections[content_cursor] if content_cursor < len(planned_sections) else None
                p_title = strip_leading_section_index(next_sec.heading) if next_sec else f"第 {p_idx + 1} 部分"
                p_title = _CONT_SUFFIX_PAT.sub("", p_title).strip() or p_title
                upcoming = [
                    _CONT_SUFFIX_PAT.sub("", strip_leading_section_index(ps.heading)).strip()
                    for ps in planned_sections[content_cursor : content_cursor + 3]
                ]
                upcoming_dedup = list(dict.fromkeys(u for u in upcoming if u))
                slides.append(
                    SlideSpec(
                        slide_no=s_no,
                        slide_type=SlideType.part_divider,
                        layout_id=LayoutId.part_divider,
                        eyebrow=f"PART 0{p_idx + 1}",
                        title=p_title,
                        takeaway="",
                        figure_chips=upcoming_dedup[:3],
                    )
                )
            elif slot == "closing":
                closing_meta = " · ".join(x for x in (final_author, final_affiliation) if x)
                slides.append(
                    SlideSpec(
                        slide_no=s_no,
                        slide_type=SlideType.closing,
                        layout_id=LayoutId.closing,
                        eyebrow="THANK YOU",
                        title="感谢聆听",
                        takeaway=closing_meta or "Q & A",
                        speaker_notes="感谢聆听，欢迎提问交流。",
                    )
                )
            else:
                c_idx = content_cursor
                content_cursor += 1
                sec = planned_sections[c_idx] if c_idx < len(planned_sections) else None
                sec_table: Optional[TableData] = None
                sec_smiles = sec.smiles if sec else None
                sec_images = sec.image_paths if sec else None
                visual_plan: Optional[Dict[str, Any]] = None
                table_chart_data: Optional[Dict[str, Any]] = None
                if sec and sec.tables and not proposal_flag:
                    table_chart_data = extract_chart_data_from_table(sec.tables[0], heading=sec.heading)

                if llm_slides and c_idx < len(llm_slides):
                    raw_s = llm_slides[c_idx]
                    sec_name = strip_leading_section_index(raw_s.get("section_name", sec.heading if sec else f"章节 {c_idx + 1}"))
                    eyebrow = raw_s.get("eyebrow", f"SECTION {c_idx + 1:02d}")
                    title = _truncate_clean(strip_leading_section_index(raw_s.get("title", sec_name)), 34, ellipsis=False)
                    takeaway = _truncate_clean(strip_markdown_markup(raw_s.get("takeaway", "")), 72)
                    if isinstance(raw_s.get("visual_plan"), dict):
                        visual_plan = dict(raw_s["visual_plan"])
                        if raw_s.get("layout_id"):
                            visual_plan["layout_id"] = raw_s["layout_id"]
                    elif raw_s.get("layout_id"):
                        visual_plan = {"layout_id": raw_s["layout_id"]}
                    kpis = [
                        KpiItem(
                            value=str(k.get("value", "—")),
                            label=str(k.get("label", "核心指标")),
                            color_token="s1" if i == 0 else "alert",
                        )
                        for i, k in enumerate(raw_s.get("kpis", [])[:3])
                    ]
                    insights = [
                        InsightItem(
                            index=ins.get("index", f"0{i + 1}"),
                            heading=_truncate_clean(strip_markdown_markup(ins.get("heading", "要点")), 18, ellipsis=False),
                            body=_truncate_clean(strip_markdown_markup(ins.get("body", "")), 86),
                            highlight=ins.get("highlight"),
                        )
                        for i, ins in enumerate(raw_s.get("insights", [])[:4])
                    ]
                    notes = raw_s.get("speaker_notes", "")
                    if sec and sec.tables:
                        tbl = sec.tables[0]
                        sec_table = TableData(
                            headers=[strip_markdown_markup(str(h))[:28] for h in tbl.headers[:8]],
                            rows=[[strip_markdown_markup(str(c))[:36] for c in r[:8]] for r in tbl.rows[:12]],
                        )
                elif sec is not None:
                    sec_name = strip_leading_section_index(sec.heading)
                    eyebrow = f"SECTION {c_idx + 1:02d}"
                    title = _truncate_clean(sec_name, 34, ellipsis=False)
                    takeaway, kpis, insights, sec_table = _build_deterministic_slide_fields(sec, c_idx)
                    notes = clean_prose_without_smiles(sec.content) or f"讲解：{title}。"
                else:
                    canon_title, canon_eye, canon_take = canon_topics[c_idx % len(canon_topics)]
                    sec_name = canon_title
                    eyebrow = f"SECTION {c_idx + 1:02d} · {canon_eye}"
                    title = canon_title
                    takeaway = canon_take
                    kpis = []
                    insights = [
                        InsightItem(index="01", heading=canon_title, body=canon_take, highlight=None),
                    ]
                    notes = f"讲解：{title}。"

                slide = SlideSpec(
                    slide_no=s_no,
                    slide_type=SlideType.content,
                    layout_id=LayoutId.three_line_table if sec_table is not None else LayoutId.frameless_63_37,
                    section_name=sec_name,
                    eyebrow=eyebrow,
                    title=title,
                    takeaway=takeaway,
                    kpis=kpis,
                    insights=insights,
                    table_data=sec_table,
                    footer_left=_truncate_clean(final_title, 32, ellipsis=False),
                    speaker_notes=notes,
                )
                slides.append(
                    self.art_director.direct_slide(
                        slide,
                        palette_id=palette_id,
                        is_proposal=proposal_flag,
                        detected_smiles=doc.detected_smiles,
                        content_index=c_idx,
                        design_style=design_style,
                        section_smiles=sec_smiles,
                        section_images=sec_images,
                        visual_plan=visual_plan,
                        table_chart_data=table_chart_data,
                        discipline=resolved_disc,
                        template_pack_id=resolved_pack_id,
                    )
                )

        # Deduplicated clean top-level section pills (never repeat truncated duplicates or '（续）'!)
        content_slides = [sl for sl in slides if sl.slide_type == SlideType.content]
        if content_slides:
            unique_nav_labels: List[str] = []
            nav_idx_for_slide: List[int] = []
            for idx_c, sl in enumerate(content_slides):
                base_sec = _CONT_SUFFIX_PAT.sub("", strip_leading_section_index(sl.section_name)).strip()
                pill_lbl = _clean_nav_tab_label(base_sec, idx_c)
                if pill_lbl in unique_nav_labels:
                    nav_idx_for_slide.append(unique_nav_labels.index(pill_lbl))
                elif len(unique_nav_labels) < 6:
                    unique_nav_labels.append(pill_lbl)
                    nav_idx_for_slide.append(len(unique_nav_labels) - 1)
                else:
                    nav_idx_for_slide.append(len(unique_nav_labels) - 1)
            nav_tabs = [f"{lbl}|" for lbl in unique_nav_labels]
            for c_pos, sl in enumerate(content_slides):
                sl.nav_sections = nav_tabs
                sl.active_nav_idx = nav_idx_for_slide[c_pos]
            # Clean deduplicated TOC items using original clean top-level section headings
            toc_clean = list(
                dict.fromkeys(
                    _CONT_SUFFIX_PAT.sub("", strip_leading_section_index(csl.section_name)).strip()
                    for csl in content_slides
                )
            )
            for sl in slides:
                if sl.slide_type == SlideType.toc:
                    sl.toc_items = [t[:28] for t in toc_clean[:8]]

        resolved_cover = cover_template
        if resolved_cover is None and design_style != DesignStyle.zero_fill_frameless:
            resolved_cover = CoverTemplateId.hero_band_bottom_bar

        return DeckSpec(
            meta=DeckMeta(
                deck_id=deck_id,
                deck_title=final_title,
                deck_subtitle="",
                author=final_author,
                affiliation=final_affiliation,
                advisor=final_advisor,
                date_str=(date_str or "").strip(),
                scenario=scenario,
                target_slide_count=len(slides),
                palette_id=palette_id,
                discipline=resolved_disc,
                is_proposal=proposal_flag,
                design_style=design_style,
                cover_template=resolved_cover,
                template_pack_id=resolved_pack_id or TemplatePackId.editorial_precision,
            ),
            slides=slides,
        )
