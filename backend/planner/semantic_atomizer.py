"""Semantic Atomizer & Implicit Data Miner (Academic Studio v6.0).

Turns raw headingless manuscripts or lab logs (`Flat-Text Mode`) into structured semantic atoms:
- `PROBLEM`      — Research pain points, bottlenecks, prior limitations
- `HYPOTHESIS`   — Scientific hypothesis, core mechanism proposition, research goal
- `METHOD`       — Architecture, synthesis route, protocol, pipeline stages
- `DATA_INLINE`  — Quantitative comparisons embedded in prose -> mined into `VIRTUAL_TBL`
- `FINDING`      — Verified experimental findings, statistical gains, ablation outcomes
- `ISSUE_PLAN`   — Failure cases, limitations, next-step milestones & work plans
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from parsers.docx_extractor import ExtractedDocumentV6, ExtractedTableV6


ATOM_TYPES = ("PROBLEM", "HYPOTHESIS", "METHOD", "DATA_INLINE", "FINDING", "ISSUE_PLAN")


@dataclass
class SemanticAtom:
    atom_id: str
    atom_type: str
    text: str
    source_heading: str = ""
    metrics: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, object]:
        return {
            "atom_id": self.atom_id,
            "atom_type": self.atom_type,
            "text": self.text,
            "source_heading": self.source_heading,
            "metrics": self.metrics,
        }


@dataclass
class AtomizationResult:
    atoms: List[SemanticAtom]
    virtual_tables: List[ExtractedTableV6]
    grouped_atoms: Dict[str, List[SemanticAtom]]

    def to_dict(self) -> Dict[str, object]:
        return {
            "atoms": [a.to_dict() for a in self.atoms],
            "virtual_tables": [t.to_dict() for t in self.virtual_tables],
            "counts": {k: len(v) for k, v in self.grouped_atoms.items()},
        }


_PATTERNS: Dict[str, Tuple[str, ...]] = {
    "PROBLEM": ("瓶颈", "局限", "不足", "缺陷", "挑战", "痛点", "传统方法", "现有", "难以", "亟待", "however", "limitation", "bottleneck", "challenge", "drawback"),
    "HYPOTHESIS": ("假设", "假说", "提出", "猜想", "针对上述", "为了解决", "旨在", "预期", "hypothesis", "we propose", "we hypothesize", "aim to", "mechanism"),
    "METHOD": ("方法", "采用", "构建", "合成", "步骤", "流程", "架构", "模块", "框架", "实验设计", "制备", "模型包含", "pipeline", "protocol", "framework", "architecture", "method", "synthesized"),
    "FINDING": ("结果表明", "证实", "显著提升", "达到", "优于", "降低", "提高", "保持率", "准确", "产率", "结论", "显示", "outperforms", "achieves", "improves", "demonstrates", "significant", "p <", "p<"),
    "ISSUE_PLAN": ("下一步", "未来", "计划", "后续", "展望", "尚存", "失败", "误差", "优化方向", "拟开展", "进度", "future work", "next step", "limitation", "plan", "milestone"),
}

_METRIC_RE = re.compile(
    r"(?:p\s*[<≤=]\s*0\.\d+|[+-]?\d+(?:\.\d+)?\s*(?:±\s*\d+(?:\.\d+)?)?\s*(?:%|倍|×|x|nM|μM|mM|eV|mV|ms|s|h|小时|次|小时|mA/cm2|mA/cm\^2|mAh/g|dB|K))",
    flags=re.IGNORECASE,
)

# Inline named numeric pairs in Chinese/English prose:
# e.g., "对照组 42.5 ± 3.1%，处理组 A 68.4 ± 2.8%，处理组 B 91.2 ± 1.9%"
# or "基线方法 Baseline 准确率为 78.4 ± 1.9%，完整模型 Ours 准确率达到 94.6 ± 1.1%"
# or "Baseline: 78.2%, Ablation: 85.4%, Ours: 94.3%"
_INLINE_PAIR_RE = re.compile(
    r"([A-Za-z\u4e00-\u9fff][A-Za-z0-9\u4e00-\u9fff\-_/()（）]*(?:\s+[A-Za-z][A-Za-z0-9\-_]{0,12})?)"
    r"\s*(?:准确率|收率|产率|精度|得分|效率|保持率|抑制率|响应率|均值|水平)?"
    r"\s*(?:为|达到|达|约为|约|是|降至|升至|提升至|提高至|:|：|=|\s)\s*"
    r"(-?\d+(?:\.\d+)?)"
    r"(?:\s*(?:±|\+/-)\s*(\d+(?:\.\d+)?))?"
    r"\s*(%|倍|×|nM|μM|mM|eV|ms|h|mAh/g)?",
    flags=re.IGNORECASE,
)

_STOP_LABELS = {
    "达到", "提升", "降低", "相比", "其中", "实验", "结果", "表", "图", "约", "共计", "总计",
    "第", "样本", "时间", "周期", "阶段", "温度", "压力", "浓度", "误差", "标准差",
    "推理延迟", "延迟", "耗时", "显存", "参数量", "加速比",
    "fig", "figure", "table", "p", "n", "r", "r2", "ci", "sd", "sem",
}

_TRAILING_METRIC_RE = re.compile(
    r"(?:准确率|收率|产率|精度|得分|效率|保持率|抑制率|响应率|均值|水平|降低|下降|提升|提高|增加|减少|达到|约为|约|为)+$"
)
_LEADING_ROLE_RE = re.compile(
    r"^[\u4e00-\u9fff]{2,14}\s*([A-Za-z][A-Za-z0-9\-_()+/]{1,14})$"
)


def _split_sentences(text: str) -> List[str]:
    if not text:
        return []
    chunks = re.split(r"(?<=[。！？!?;\n])|(?<=\.)\s+(?=[A-Z\u4e00-\u9fff])", text)
    out: List[str] = []
    for c in chunks:
        s = re.sub(r"\s+", " ", c).strip()
        if len(s) >= 6:
            out.append(s)
    return out


def _classify_sentence(sent: str, heading: str = "") -> str:
    low = f"{heading} {sent}".lower()
    metrics = _METRIC_RE.findall(sent)

    scores: Dict[str, float] = {k: 0.0 for k in ATOM_TYPES}
    for atype, kws in _PATTERNS.items():
        for kw in kws:
            if kw in low:
                scores[atype] += 1.5 if kw in sent.lower() else 0.7

    if len(metrics) >= 2:
        scores["DATA_INLINE"] += 2.6
    elif len(metrics) == 1:
        scores["FINDING"] += 1.2

    best = max(ATOM_TYPES, key=lambda k: scores[k])
    if scores[best] <= 0.0:
        return "FINDING" if metrics else "METHOD"
    return best


def mine_virtual_tables_from_text(text: str, existing_count: int = 0) -> List[ExtractedTableV6]:
    """Mine inline prose comparisons into structured `VIRTUAL_TBL` tables for direct plotting."""
    virtual_tables: List[ExtractedTableV6] = []
    sentences = _split_sentences(text)

    # Also test sliding windows of 2 adjacent sentences for multi-group prose narratives
    candidates: List[str] = list(sentences)
    for i in range(len(sentences) - 1):
        candidates.append(f"{sentences[i]} {sentences[i + 1]}")

    seen_signatures = set()
    for seg in candidates:
        pairs: List[Tuple[str, str, str]] = []  # (label, val_str, unit)
        used_labels = set()
        for m in _INLINE_PAIR_RE.finditer(seg):
            raw_lbl = re.sub(
                r"^(?:而|但|其中|显示|测得|分别|较|相比|与|及|以及|且|并|同时|对于|在|当|若|实测显示|结果表明|相比之下)",
                "",
                m.group(1).strip(),
            ).strip("，。；、:：()（） ")
            # Skip relative delta statements like "推理延迟降低 56.8%"
            if re.search(r"(?:降低|下降|减少|缩短|耗时|延迟|显存)$", raw_lbl):
                continue
            raw_lbl = _TRAILING_METRIC_RE.sub("", raw_lbl).strip("，。；、:：()（） ")
            role_m = _LEADING_ROLE_RE.match(raw_lbl)
            if role_m:
                raw_lbl = role_m.group(1).strip()
            val_num = m.group(2)
            sd_num = m.group(3)
            unit = (m.group(4) or "").strip()

            if not raw_lbl or len(raw_lbl) < 2 or len(raw_lbl) > 16:
                continue
            if raw_lbl.lower() in _STOP_LABELS:
                continue
            if re.fullmatch(r"[\d.\-+]+", raw_lbl):
                continue
            if raw_lbl in used_labels:
                continue
            used_labels.add(raw_lbl)
            val_fmt = f"{val_num} ± {sd_num}" if sd_num else val_num
            pairs.append((raw_lbl, val_fmt, unit))

        if len(pairs) >= 3:
            sig = tuple((p[0], p[1]) for p in pairs[:6])
            if sig in seen_signatures:
                continue
            seen_signatures.add(sig)
            unit_hdr = next((p[2] for p in pairs if p[2]), "")
            metric_col = f"Measured Value ({unit_hdr})" if unit_hdr else "Measured Value"
            vt = ExtractedTableV6(
                table_id=f"VIRTUAL_TBL_{existing_count + len(virtual_tables) + 1}",
                title=f"正文挖掘对照数据 {len(virtual_tables) + 1}",
                headers=["Group / Condition", metric_col],
                rows=[[lbl, val] for lbl, val, _ in pairs[:6]],
                source_kind="VIRTUAL_TBL",
                context_snippet=seg[:180],
            )
            virtual_tables.append(vt)
            if len(virtual_tables) >= 3:
                break

    return virtual_tables


def atomize_document(doc: ExtractedDocumentV6) -> AtomizationResult:
    """Atomize any ExtractedDocumentV6 (structured OR headingless Flat-Text) and mine VIRTUAL_TBLs."""
    atoms: List[SemanticAtom] = []
    grouped: Dict[str, List[SemanticAtom]] = {k: [] for k in ATOM_TYPES}

    for blk in doc.blocks:
        for sent in _split_sentences(blk.text):
            atype = _classify_sentence(sent, blk.heading)
            mets = _METRIC_RE.findall(sent)
            atom = SemanticAtom(
                atom_id=f"ATOM_{len(atoms) + 1:03d}",
                atom_type=atype,
                text=sent,
                source_heading=blk.heading,
                metrics=mets[:4],
            )
            atoms.append(atom)
            grouped[atype].append(atom)

    virtual_tables = mine_virtual_tables_from_text(doc.raw_text, existing_count=len(doc.tables))
    return AtomizationResult(atoms=atoms, virtual_tables=virtual_tables, grouped_atoms=grouped)
