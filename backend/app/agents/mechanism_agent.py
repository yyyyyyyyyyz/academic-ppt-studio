"""Text-to-Mechanism Blueprint Extractor, Prompt Compiler & Iterative Refiner.

Transforms natural-language scientific descriptions or parsed papers into a structured,
editable mechanism blueprint (zones, nodes, edges, RDKit-verified compounds, causal steps,
bilingual figure legends) plus a publication-grade prompt tailored for BioRender-style vectors,
Blender 3D cutaways, or ChemDraw ACS 1996 reaction schemes.
"""

from __future__ import annotations

import copy
import re
from typing import Any, Dict, List, Optional, Tuple

from ..figure_factory.blender_3d_engine import select_blender_scene_for_context
from ..figure_factory.chem_grounding import canonicalize_smiles, extract_compounds_from_text, resolve_compound_smiles
from ..figure_factory.palettes import get_palette
from ..providers.llm_image_provider import ModelProvider


MECHANISM_FIGURE_TYPES: List[Dict[str, str]] = [
    {
        "id": "pathway_mechanism",
        "name": "信号通路与机制图",
        "tag": "分区 · 箭头",
        "desc": "胞外给药 → 膜受体 → 胞质级联 → 核内转录/表型结局，自动区分激活箭头与抑制 T 棒。",
    },
    {
        "id": "chemdraw_reaction",
        "name": "ChemDraw 反应机理",
        "tag": "ACS 1996 · CDXML",
        "desc": "基于 RDKit 固定键长构筑底物/试剂/产物分子式与条件箭头，附带可编辑 .cdxml。",
    },
    {
        "id": "blender_delivery",
        "name": "Blender 3D 载体与催化",
        "tag": "PBR 剖切 · .py",
        "desc": "物理渲染 3D 纳米载体/催化晶格主图 + 清晰引线标注，附可运行 Blender .py 脚本。",
    },
    {
        "id": "review_multipanel",
        "name": "多面板机制对比 (a vs b)",
        "tag": "对照 vs 干预",
        "desc": "左右双面板清晰对比病理基线（a）与药物/靶向干预后逆转机制（b）。",
    },
    {
        "id": "experimental_workflow",
        "name": "实验与表征技术路线",
        "tag": "样本 → 测定",
        "desc": "样本建模 → 关键处理 → 多维检测（WB/流式/测序）→ 定量验证标准流程图。",
    },
]

MECHANISM_STYLE_PRESETS: List[Dict[str, str]] = [
    {
        "id": "biorender_clean",
        "name": "BioRender 极简矢量",
        "tag": "期刊首选",
        "desc": "柔和低饱和医学配色、平滑细胞膜与分子图标、统一线宽与大留白。",
    },
    {
        "id": "blender_3d",
        "name": "Blender 3D 剖切",
        "tag": "Cycles 光照",
        "desc": "高硼硅磨砂玻璃、金属催化微球与三点柔光棚拍立体质感。",
    },
    {
        "id": "chemdraw_acs",
        "name": "ChemDraw ACS 1996",
        "tag": "有机/药化",
        "desc": "标准固定键长化学结构式、杂原子高亮、反应式条件与 CDXML 导出。",
    },
    {
        "id": "nature_hybrid",
        "name": "Nature Reviews 混合",
        "tag": "深蓝细线",
        "desc": "深海蓝细描边、双面板结构对照与发表级中英双语图注规范。",
    },
]

MECHANISM_CANVAS_OPTIONS: List[Dict[str, str]] = [
    {"id": "16:9", "name": "16:9 横版", "desc": "PPT 汇报 / 综述跨栏"},
    {"id": "4:3", "name": "4:3 标准", "desc": "期刊正文 / 双栏主图"},
    {"id": "1:1", "name": "1:1 方图", "desc": "Graphical Abstract"},
    {"id": "3:4", "name": "3:4 竖版", "desc": "纵向级联 / 封面插图"},
]

MECHANISM_QUICK_EXAMPLES: List[Dict[str, str]] = [
    {
        "id": "kras_sotorasib",
        "label": "药化 · KRAS 通路",
        "title": "Sotorasib 共价抑制 KRAS G12C 阻断 MAPK 增殖信号",
        "figure_type": "pathway_mechanism",
        "style_preset": "biorender_clean",
        "canvas_aspect": "16:9",
        "text": (
            "小分子抑制剂 Sotorasib 穿透肿瘤细胞膜并共价结合突变体 KRAS G12C 开关-II 口袋，将其锁定于非活性 GDP 结合态，"
            "抑制 RAF 二聚化及下游 MEK1/2 → ERK1/2 磷酸化级联，阻断核内转录因子 MYC 与 Cyclin D1 激活，"
            "最终导致 G1 期细胞周期阻滞并诱导肿瘤细胞凋亡。"
        ),
    },
    {
        "id": "perovskite_passivation",
        "label": "材料 · 钙钛矿钝化",
        "title": "自组装分子单层钝化钙钛矿晶界缺陷与能带对齐传输机理",
        "figure_type": "blender_delivery",
        "style_preset": "blender_3d",
        "canvas_aspect": "16:9",
        "text": (
            "双亲性膦酸锚定分子（SAM）化学键合于 NiOx 空穴传输层表面并桥联钙钛矿活性层底部未配位 Pb2+ 空位，"
            "形成双向界面偶极子场，将价带顶向上拉平与钙钛矿能级对齐，显著抑制界面非辐射复合损失并加速空穴高效提取，"
            "使反式钙钛矿电池光电转换效率（PCE）从 22.4% 提升至 25.8%。"
        ),
    },
    {
        "id": "multimodal_moe_arch",
        "label": "AI · 多模态 MoE",
        "title": "跨模态稀疏门控混合专家（Sparse MoE）动态路由推理架构",
        "figure_type": "experimental_workflow",
        "style_preset": "nature_hybrid",
        "canvas_aspect": "16:9",
        "text": (
            "视觉编码器（ViT）与文本词嵌入（Text Tokenizer）分别抽取 Patch Token 与语义 Token 后送入共享门控路由器（Top-2 Gating），"
            "按复杂度自适应分发至专精推理专家（Expert 1 视觉定位 / Expert 2 逻辑推演 / Expert 3 代码合成 / Shared 通用层），"
            "通过负载均衡辅助损失与跨注意力残差融合输出多模态结构化决策。"
        ),
    },
    {
        "id": "cn_coupling_chemdraw",
        "label": "化学 · ChemDraw 偶联",
        "title": "可见光 / 镍双催化芳基溴与吗啉 C–N 交叉偶联反应机理",
        "figure_type": "chemdraw_reaction",
        "style_preset": "chemdraw_acs",
        "canvas_aspect": "16:9",
        "text": (
            "在可见光（450 nm 蓝光）照射与 Ni(II)/光敏剂双催化体系下，4-溴苯甲醚（SMILES: COc1ccc(Br)cc1）氧化加成至 Ni(0) 中心，"
            "吗啉（SMILES: C1COCCN1）发生配位与单电子转移（SET）促进还原消除，"
            "高效合成 4-(4-甲氧基苯基)吗啉（SMILES: COc1ccc(N2CCOCC2)cc1），收率 92%。"
        ),
    },
]

_VALID_TYPES = {item["id"] for item in MECHANISM_FIGURE_TYPES}
_VALID_STYLES = {item["id"] for item in MECHANISM_STYLE_PRESETS}
_VALID_CANVAS = {item["id"] for item in MECHANISM_CANVAS_OPTIONS}
_VALID_ICON_TYPES = {
    "small_molecule",
    "receptor",
    "protein",
    "cell",
    "nanoparticle",
    "mitochondria",
    "dna_rna",
    "catalyst",
    "antibody",
    "assay",
    "outcome",
}
_VALID_EMPHASIS = {"normal", "primary", "inhibitor", "alert"}
_VALID_EDGE_KINDS = {"activation", "inhibition", "transport", "indirect"}

_GENE_ENTITY_PAT = re.compile(
    r"\b("
    r"KRAS(?:\s*G12C)?|EGFR|HER2|BRAF|MEK1/2|MEK|ERK1/2|ERK|RAF|PI3K|AKT|mTOR|"
    r"HIF-1[αa]|VEGF|TGF-[βb]|NF-[κk]B|STAT3|JAK2|MYC|Cyclin\s*D1|MDR1|"
    r"PD-1|PD-L1|CTLA-4|CD8\+?|M1|M2|TAM|NK|CAR-T|CCL2|CSF1|"
    r"siRNA|mRNA|shRNA|CRISPR|Cas9|LNP|MOF|COF|ROS|ATP|NADPH|GDP|GTP|SET|RISC|"
    r"p53|Caspase-3|Bcl-2|Bax|NLRP3|IL-6|TNF-[αa]|IFN-[γg]|Granzyme\s*B|"
    r"Ni\(0\)|Ni\(II\)|Ni\(III\)|Ir\(III\)|Ru\(II\)|C\(sp2\)–N|C-N"
    r")\b",
    flags=re.IGNORECASE,
)


def _clamp_text(val: Any, max_len: int) -> str:
    txt = re.sub(r"\s+", " ", str(val or "").strip())
    if len(txt) <= max_len:
        return txt
    return txt[: max(1, max_len - 1)].rstrip() + "…"


def _infer_icon_type(label: str, sublabel: str, smiles: str = "", zone_kind: str = "") -> str:
    if smiles:
        return "small_molecule"
    low = f"{label} {sublabel}".lower()
    if any(k in low for k in ("抑制剂", "inhibitor", "drug", "药物", "小分子", "sotorasib", "osimertinib", "doxorubicin", "底物", "产物")):
        return "small_molecule"
    if any(k in low for k in ("抗体", "anti-", "pd-1", "pd-l1", "igg", "mab")):
        return "antibody"
    if any(k in low for k in ("纳米", "lnp", "liposome", "脂质", "载体", "颗粒", "mof", "cage")):
        return "nanoparticle"
    if any(k in low for k in ("线粒体", "mitochond", "ros", "atp")):
        return "mitochondria"
    if any(k in low for k in ("dna", "rna", "sirna", "mrna", "基因", "转录", "myc", "cyclin", "nucleus", "核")):
        return "dna_rna"
    if any(k in low for k in ("受体", "receptor", "egfr", "membrane", "通道", "跨膜")):
        return "receptor"
    if any(k in low for k in ("催化", "catalyst", "ni(", "pd(", "光敏", "中间体", "set", "晶格")):
        return "catalyst"
    if any(k in low for k in ("凋亡", "阻滞", "死亡", "杀伤", "敏感", "逆转", "表型", "outcome", "收率")):
        return "outcome"
    if any(k in low for k in ("测序", "流式", "wb", "表征", "样本", "建模", "检测", "assay")):
        return "assay"
    if any(k in low for k in ("细胞", "巨噬", "t细胞", "cell", "tumor", "肿瘤", "微环境")):
        return "cell"
    if zone_kind == "nucleus":
        return "dna_rna"
    if zone_kind == "membrane":
        return "receptor"
    return "protein"


def build_mechanism_prompt(blueprint: Dict[str, Any]) -> str:
    """Compile a structured BioRender / Blender / ChemDraw publication-ready figure prompt."""
    title = str(blueprint.get("title") or "Scientific Mechanism").strip()
    fig_type = str(blueprint.get("figure_type") or "pathway_mechanism")
    style = str(blueprint.get("style_preset") or "biorender_clean")
    canvas = str(blueprint.get("canvas_aspect") or "16:9")
    audience = str(blueprint.get("audience") or "journal review article")
    palette_id = str(blueprint.get("palette_id") or "editorial_cool")
    label_mode = str(blueprint.get("label_mode") or "short_labels")
    refinement_notes = [str(x).strip() for x in (blueprint.get("refinement_notes") or []) if str(x).strip()]

    pal = get_palette(palette_id)
    canvas_desc = {
        "16:9": "landscape 16:9 widescreen",
        "4:3": "landscape 4:3 standard",
        "1:1": "square 1:1 graphical abstract",
        "3:4": "portrait 3:4 vertical",
    }.get(canvas, "landscape 16:9 widescreen")

    style_directives = {
        "biorender_clean": (
            "BioRender-inspired original publication schematic, crisp vector-like flat shapes with subtle soft shadows, "
            "clean rounded biological compartments, smooth phospholipid bilayer membrane, consistent uniform stroke weight, "
            "high legibility."
        ),
        "blender_3d": (
            "Blender 4.x Cycles studio 3D scientific illustration, top-left 45-degree softbox studio lighting, "
            "translucent borosilicate glass cutaway vessel/carrier, matte ceramic & satin metallic nanospheres, "
            "soft ambient occlusion on pure solid white #FFFFFF background."
        ),
        "chemdraw_acs": (
            "ChemDraw ACS 1996 chemical reaction and catalytic cycle scheme, crisp fixed-length bond geometry, "
            "highlighted reactive centers with soft pastel halo, clean reaction arrows with balanced reagent stoichiometry."
        ),
        "nature_hybrid": (
            "Nature Reviews Cell Press editorial scientific illustration, crisp deep-navy outlines (#1E3A5F), "
            "harmonized low-saturation pastel fills, clear visual hierarchy separating primary causal path from modulators."
        ),
    }.get(style, "Crisp vector-like biomedical mechanism illustration on pure white background.")

    zones = blueprint.get("zones") or []
    zone_names = [str(z.get("title") or "").strip() for z in zones if str(z.get("title") or "").strip()]
    nodes = blueprint.get("nodes") or []
    elem_parts: List[str] = []
    for n in nodes[:9]:
        lbl = str(n.get("label") or "").strip()
        ic = str(n.get("icon_type") or "protein")
        if lbl:
            elem_parts.append(f"{lbl} ({ic})")

    steps = [str(s).strip() for s in (blueprint.get("steps") or []) if str(s).strip()]
    numbered_flow = "\n".join(f"{i}. {s}" for i, s in enumerate(steps[:5], start=1))

    edges = blueprint.get("edges") or []
    inhib_edges = [e for e in edges if e.get("kind") == "inhibition"]
    inhib_note = (
        f"Show blunt-ended T-bar inhibition arrows cleanly for {len(inhib_edges)} inhibitory link(s) in {pal.alert}."
        if inhib_edges
        else "Use clean directional activation arrows and dashed lines for indirect modulators."
    )

    if label_mode == "unlabeled_overlay":
        label_section = (
            "Text policy: STRICTLY ZERO TEXT / UNLABELED BASEMAP. Do NOT render letters, numbers, words, or fake glyphs "
            "inside the artwork so typography can be overlaid cleanly in vector SVG / PowerPoint."
        )
        avoid_extra = "ANY baked text, letters, numbers, fake chemical labels, tiny illegible annotations"
    else:
        exact_labels = [str(x).strip() for x in (blueprint.get("exact_labels") or []) if str(x).strip()]
        if not exact_labels:
            exact_labels = [str(n.get("label") or "").strip() for n in nodes[:7] if str(n.get("label") or "").strip()]
        label_section = "Exact short labels to preserve (1-4 words each):\n" + "\n".join(f"- {x}" for x in exact_labels[:8])
        avoid_extra = "paragraph-length callouts, overlapping labels, crooked fake axis text"

    refine_block = ""
    if refinement_notes:
        refine_block = "\nRefinement instructions:\n" + "\n".join(f"- {note}" for note in refinement_notes[-4:])

    return (
        f"Create a publication-ready scientific schematic ({fig_type}), original journal quality.\n\n"
        f"Topic: {title}\n"
        f"Audience/Context: {audience}\n"
        f"Canvas: {canvas_desc}, pure solid #FFFFFF background, generous whitespace.\n"
        f"Compartments / Layout: {' -> '.join(zone_names) if zone_names else 'Left-to-right causal flow'}.\n\n"
        f"Visual Elements:\n" + ("\n".join(f"- {el}" for el in elem_parts) or "- Central biological & molecular actors") + "\n\n"
        f"Mechanism Flow:\n{numbered_flow or '1. Show clear causal sequence from input to biological outcome.'}\n"
        f"{inhib_note}\n\n"
        f"{label_section}\n\n"
        f"Color Palette: Locked strictly to {pal.name} ({pal.s1}, {pal.s2}, {pal.s3}, alert {pal.alert}); materials: {pal.material_prompt_terms}.\n"
        f"Style & Output Target: {style_directives} Ultra-high-resolution, print-ready, sharp edges, "
        f"SVG/PDF-ready clarity suitable for 300-600 DPI publication."
        f"{refine_block}\n\n"
        f"Avoid: {avoid_extra}, photorealistic stock look, muddy dark backgrounds, brand logos, watermarks, "
        f"copied BioRender icons, overlapping arrows, cluttered borders."
    )


def normalize_mechanism_blueprint(
    raw: Dict[str, Any],
    *,
    figure_type: Optional[str] = None,
    style_preset: Optional[str] = None,
    canvas_aspect: Optional[str] = None,
    palette_id: Optional[str] = None,
    audience: Optional[str] = None,
    label_mode: Optional[str] = None,
    refinement_notes: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Ensure every blueprint field has clean types, IDs, bounded strings, and compiled prompt."""
    bp = copy.deepcopy(raw or {})
    ftype = figure_type if figure_type in _VALID_TYPES else str(bp.get("figure_type") or "pathway_mechanism")
    if ftype not in _VALID_TYPES:
        ftype = "pathway_mechanism"

    style = style_preset if style_preset in _VALID_STYLES else str(bp.get("style_preset") or "biorender_clean")
    if style not in _VALID_STYLES:
        style = "biorender_clean"

    aspect = canvas_aspect if canvas_aspect in _VALID_CANVAS else str(bp.get("canvas_aspect") or "16:9")
    if aspect not in _VALID_CANVAS:
        aspect = "16:9"

    pal_id = str(palette_id or bp.get("palette_id") or "editorial_cool")
    aud = str(audience or bp.get("audience") or "journal review / academic defense")
    lmode = str(label_mode or bp.get("label_mode") or "short_labels")
    if lmode not in {"short_labels", "unlabeled_overlay"}:
        lmode = "short_labels"

    title = _clamp_text(bp.get("title") or "靶向调控与协同分子机制示意", 48)
    subtitle = _clamp_text(bp.get("subtitle") or "Mechanism Blueprint · Publication Quality", 64)

    raw_zones = bp.get("zones") if isinstance(bp.get("zones"), list) else []
    zones: List[Dict[str, str]] = []
    zone_ids: set[str] = set()
    for idx, z in enumerate(raw_zones[:4]):
        if not isinstance(z, dict):
            continue
        zid = str(z.get("id") or f"z{idx + 1}").strip()[:16] or f"z{idx + 1}"
        if zid in zone_ids:
            zid = f"{zid}_{idx + 1}"
        zone_ids.add(zid)
        zkind = str(z.get("zone_kind") or "cytoplasm").strip()
        zones.append(
            {
                "id": zid,
                "title": _clamp_text(z.get("title") or f"Zone {idx + 1}", 22),
                "zone_kind": zkind,
            }
        )
    if len(zones) < 2:
        if ftype == "review_multipanel":
            zones = [
                {"id": "panel_a", "title": "a  对照 / 病理机制", "zone_kind": "panel_a"},
                {"id": "panel_b", "title": "b  靶向干预重塑", "zone_kind": "panel_b"},
            ]
        elif ftype == "chemdraw_reaction":
            zones = [
                {"id": "sub", "title": "底物与催化剂", "zone_kind": "stage"},
                {"id": "cat", "title": "关键催化转化", "zone_kind": "stage"},
                {"id": "prod", "title": "目标产物构筑", "zone_kind": "stage"},
            ]
        else:
            zones = [
                {"id": "z1", "title": "胞外与给药微环境", "zone_kind": "extracellular"},
                {"id": "z2", "title": "膜受体与胞质级联", "zone_kind": "cytoplasm"},
                {"id": "z3", "title": "核内转录与表型结局", "zone_kind": "nucleus"},
            ]
        zone_ids = {z["id"] for z in zones}

    raw_nodes = bp.get("nodes") if isinstance(bp.get("nodes"), list) else []
    nodes: List[Dict[str, str]] = []
    node_ids: set[str] = set()
    for idx, n in enumerate(raw_nodes[:9]):
        if not isinstance(n, dict):
            continue
        nid = str(n.get("id") or f"n{idx + 1}").strip()[:16] or f"n{idx + 1}"
        if nid in node_ids:
            nid = f"n{idx + 1}"
        node_ids.add(nid)
        zid = str(n.get("zone_id") or zones[min(idx, len(zones) - 1)]["id"])
        if zid not in zone_ids:
            zid = zones[min(idx * len(zones) // max(1, len(raw_nodes)), len(zones) - 1)]["id"]
        smi = str(n.get("smiles") or "").strip()
        if smi:
            smi = canonicalize_smiles(smi) or ""
        lbl = _clamp_text(n.get("label") or f"Node {idx + 1}", 18)
        sub = _clamp_text(n.get("sublabel") or "", 24)
        z_match = next((z for z in zones if z["id"] == zid), zones[0])
        ic = str(n.get("icon_type") or "")
        if ic not in _VALID_ICON_TYPES:
            ic = _infer_icon_type(lbl, sub, smi, z_match.get("zone_kind", ""))
        emp = str(n.get("emphasis") or "normal")
        if emp not in _VALID_EMPHASIS:
            emp = "normal"
        nodes.append(
            {
                "id": nid,
                "label": lbl,
                "sublabel": sub,
                "zone_id": zid,
                "icon_type": ic,
                "emphasis": emp,
                "smiles": smi,
            }
        )

    if len(nodes) < 3:
        nodes = [
            {
                "id": "n1",
                "label": "活性前药 / 分子",
                "sublabel": "胞外靶向识别",
                "zone_id": zones[0]["id"],
                "icon_type": "small_molecule",
                "emphasis": "primary",
                "smiles": "",
            },
            {
                "id": "n2",
                "label": "核心靶点通路",
                "sublabel": "磷酸化级联抑制",
                "zone_id": zones[min(1, len(zones) - 1)]["id"],
                "icon_type": "protein",
                "emphasis": "inhibitor",
                "smiles": "",
            },
            {
                "id": "n3",
                "label": "下游转录调控",
                "sublabel": "周期阻滞与凋亡",
                "zone_id": zones[-1]["id"],
                "icon_type": "outcome",
                "emphasis": "alert",
                "smiles": "",
            },
        ]
        node_ids = {n["id"] for n in nodes}

    raw_edges = bp.get("edges") if isinstance(bp.get("edges"), list) else []
    edges: List[Dict[str, str]] = []
    for e in raw_edges[:12]:
        if not isinstance(e, dict):
            continue
        src = str(e.get("source") or "").strip()
        dst = str(e.get("target") or "").strip()
        if src not in node_ids or dst not in node_ids or src == dst:
            continue
        kind = str(e.get("kind") or "activation")
        if kind not in _VALID_EDGE_KINDS:
            kind = "activation"
        edges.append(
            {
                "source": src,
                "target": dst,
                "kind": kind,
                "label": _clamp_text(e.get("label") or "", 16),
            }
        )
    if not edges and len(nodes) >= 2:
        for i in range(len(nodes) - 1):
            is_inh = nodes[i].get("emphasis") == "inhibitor" or "抑" in nodes[i].get("sublabel", "")
            edges.append(
                {
                    "source": nodes[i]["id"],
                    "target": nodes[i + 1]["id"],
                    "kind": "inhibition" if is_inh else "activation",
                    "label": "抑制" if is_inh else "激活",
                }
            )

    raw_steps = bp.get("steps") if isinstance(bp.get("steps"), list) else []
    steps = [_clamp_text(s, 34) for s in raw_steps if str(s).strip()][:5]
    if not steps:
        steps = [f"{n['label']}{'（' + n['sublabel'] + '）' if n['sublabel'] else ''}" for n in nodes[:4]]

    raw_compounds = bp.get("compounds") if isinstance(bp.get("compounds"), list) else []
    compounds: List[Dict[str, str]] = []
    seen_smi: set[str] = set()
    for c in raw_compounds[:5]:
        if not isinstance(c, dict):
            continue
        smi = canonicalize_smiles(str(c.get("smiles") or ""))
        if not smi or smi in seen_smi:
            continue
        seen_smi.add(smi)
        compounds.append(
            {
                "name": _clamp_text(c.get("name") or f"Compound {len(compounds) + 1}", 24),
                "smiles": smi,
                "role": str(c.get("role") or "drug"),
            }
        )
    # Sync first compound SMILES onto small_molecule node if missing
    if compounds:
        sm_nodes = [n for n in nodes if n["icon_type"] == "small_molecule" and not n["smiles"]]
        if sm_nodes:
            sm_nodes[0]["smiles"] = compounds[0]["smiles"]

    exact_labels = [_clamp_text(x, 22) for x in (bp.get("exact_labels") or []) if str(x).strip()][:8]
    if not exact_labels:
        exact_labels = [n["label"] for n in nodes[:6]]

    notes = refinement_notes if refinement_notes is not None else [
        str(x).strip() for x in (bp.get("refinement_notes") or []) if str(x).strip()
    ]
    blender_scene = str(bp.get("blender_scene") or "").strip()
    if not blender_scene:
        blender_scene = select_blender_scene_for_context(
            "bio_life" if ftype in {"pathway_mechanism", "review_multipanel"} else "chem_pharma",
            text_hint=f"{title} {' '.join(steps)}",
        )

    legend_zh = str(bp.get("legend_zh") or "").strip()
    if not legend_zh:
        legend_zh = f"图注：{title}。机制按 {' → '.join(steps[:4])} 递进（激活箭头 → 表示促进，平端 ⊣ 表示抑制）。"
    legend_en = str(bp.get("legend_en") or "").strip()
    if not legend_en:
        legend_en = (
            f"Figure Legend. Schematic illustration of {title}. Arrows denote activation or transport; "
            f"blunt-ended T-bars indicate pathway inhibition."
        )

    normalized: Dict[str, Any] = {
        "title": title,
        "subtitle": subtitle,
        "figure_type": ftype,
        "style_preset": style,
        "canvas_aspect": aspect,
        "audience": aud,
        "palette_id": pal_id,
        "label_mode": lmode,
        "zones": zones,
        "nodes": nodes,
        "edges": edges,
        "steps": steps,
        "compounds": compounds,
        "exact_labels": exact_labels,
        "legend_zh": legend_zh,
        "legend_en": legend_en,
        "blender_scene": blender_scene,
        "refinement_notes": notes,
    }
    normalized["compiled_prompt"] = build_mechanism_prompt(normalized)
    return normalized


class MechanismAgent:
    """Extracts structured mechanism blueprints from prose/papers and iterates with feedback."""

    def __init__(self, provider: Optional[ModelProvider] = None) -> None:
        self.provider = provider or ModelProvider()

    def _deterministic_extract(
        self,
        *,
        text: str,
        title: str,
        figure_type: str,
        style_preset: str,
        canvas_aspect: str,
        palette_id: str,
        audience: str,
        label_mode: str,
        custom_instruction: str,
    ) -> Dict[str, Any]:
        full = re.sub(r"\s+", " ", f"{title} {text} {custom_instruction}".strip())
        # 1. Extract molecules / SMILES
        comp_pairs = extract_compounds_from_text(full)
        # Also detect inline `名称（SMILES: ...）` or `名称 (SMILES: ...)`
        named_smiles = re.findall(
            r"([A-Za-z0-9\-\(\)\u4e00-\u9fff]{2,20})\s*[（(]\s*SMILES[:：]\s*([A-Za-z0-9@+\-\[\]\(\)=#$./\\]+)\s*[）)]",
            full,
            flags=re.IGNORECASE,
        )
        compounds: List[Dict[str, str]] = []
        seen_s: set[str] = set()
        for nm, sm in named_smiles:
            canon = canonicalize_smiles(sm)
            if canon and canon not in seen_s:
                seen_s.add(canon)
                clean_nm = re.sub(r"^(?:同时|以及|其中|采用|使用|并|与|在|将)\s*", "", nm.strip())
                role = "product" if any(k in clean_nm for k in ("产物", "合成")) else "substrate"
                compounds.append({"name": _clamp_text(clean_nm or nm, 20), "smiles": canon, "role": role})
        for nm, sm in comp_pairs:
            canon = canonicalize_smiles(sm)
            if canon and canon not in seen_s:
                seen_s.add(canon)
                compounds.append({"name": _clamp_text(nm, 20), "smiles": canon, "role": "drug"})

        # Check explicit known molecule names mentioned directly in prose
        for kw in ("sotorasib", "索托拉西布", "osimertinib", "奥希替尼", "ibrutinib", "伊布替尼", "doxorubicin", "阿霉素", "morpholine", "吗啉", "curcumin", "姜黄素"):
            if kw in full.lower():
                canon = resolve_compound_smiles(kw, allow_pubchem=False)
                if canon and canon not in seen_s:
                    seen_s.add(canon)
                    compounds.append({"name": kw.title() if kw.isascii() else kw, "smiles": canon, "role": "drug"})

        # 2. Extract exact scientific labels
        exact_labels: List[str] = []
        seen_l: set[str] = set()
        for m in _GENE_ENTITY_PAT.finditer(full):
            tok = re.sub(r"\s+", " ", m.group(1)).strip()
            if tok.lower() not in seen_l:
                seen_l.add(tok.lower())
                exact_labels.append(tok)
        for c in compounds:
            if c["name"].lower() not in seen_l:
                seen_l.add(c["name"].lower())
                exact_labels.insert(0, c["name"])

        # 3. Parse prose clauses into crisp causal steps
        cleaned_prose = re.sub(
            r"对比(?:两组|两套)机制[：:\s]*",
            "",
            text or title,
        )
        cleaned_prose = re.sub(
            r"[abAB]\s*组\s*[（(]([^（）()]{2,20})[）)]\s*中?[，,：:\s]*",
            r"\1：",
            cleaned_prose,
        )
        raw_clauses = [
            re.sub(r"^[0-9]+[.、)\s]+", "", s).strip()
            for s in re.split(r"[。；;\n]+|->|→", cleaned_prose)
            if len(s.strip()) >= 3
        ]
        if len(raw_clauses) < 4:
            expanded: List[str] = []
            for cl in raw_clauses:
                parts = [p.strip() for p in re.split(r"[，,]+", cl) if len(p.strip()) >= 3]
                expanded.extend(parts or [cl])
            if len(expanded) >= len(raw_clauses):
                raw_clauses = expanded
        if len(raw_clauses) < 2:
            expanded_v: List[str] = []
            for cl in raw_clauses:
                parts = [p.strip() for p in re.split(r"(?=促进|抑制|阻断|激活|诱导|释放|降解|逆转|锁定)", cl) if len(p.strip()) >= 3]
                expanded_v.extend(parts or [cl])
            raw_clauses = expanded_v

        if not raw_clauses:
            raw_clauses = [title or "底物或信号输入", "核心途径协同转换", "下游生物学效应结局"]

        steps = [_clamp_text(cl, 32) for cl in raw_clauses[:5]]
        if len(steps) < 3:
            if len(steps) == 1:
                steps.append("级联信号转导与分子互作")
            steps.append("表型功能调控与定量效应")

        # Construct figure_type-specific zones, nodes, and edges
        zones: List[Dict[str, str]]
        nodes: List[Dict[str, str]] = []
        edges: List[Dict[str, str]] = []

        if figure_type == "review_multipanel":
            zones = [
                {"id": "panel_a", "title": "a  对照 / 病理机制组", "zone_kind": "panel_a"},
                {"id": "panel_b", "title": "b  联合干预 / 重塑组", "zone_kind": "panel_b"},
            ]
            # Split clauses around "b 组" / "对照组" / "相比" / midpoint
            part_a_clauses: List[str] = []
            part_b_clauses: List[str] = []
            in_b = False
            for idx, cl in enumerate(raw_clauses[:6]):
                if re.search(r"b\s*组|干预|治疗|联合|给药组|重塑|恢复", cl, flags=re.IGNORECASE):
                    in_b = True
                if not in_b and (idx < max(2, len(raw_clauses) // 2) or re.search(r"a\s*组|对照|缺氧|病理|耗竭", cl, flags=re.IGNORECASE)):
                    part_a_clauses.append(cl)
                else:
                    part_b_clauses.append(cl)
            if not part_a_clauses:
                part_a_clauses = raw_clauses[:2]
            if not part_b_clauses:
                part_b_clauses = raw_clauses[1:3] or ["靶向干预阻断通路", "表型逆转与协同增效"]

            for idx, cl in enumerate(part_a_clauses[:3]):
                cl_body = re.sub(r"^[^：:]{2,12}[：:]\s*", "", cl).strip() or cl
                nid = f"a{idx + 1}"
                lbl = _extract_short_actor(cl_body, fallback_entities=exact_labels, idx=idx)
                nodes.append(
                    {
                        "id": nid,
                        "label": lbl,
                        "sublabel": _clamp_text(cl_body, 18),
                        "zone_id": "panel_a",
                        "icon_type": _infer_icon_type(lbl, cl_body, "", "panel_a"),
                        "emphasis": "alert" if ("耗竭" in cl_body or "耐药" in cl_body or "缺氧" in cl_body) else "normal",
                        "smiles": "",
                    }
                )
            for idx, cl in enumerate(part_b_clauses[:3]):
                cl_body = re.sub(r"^[^：:]{2,12}[：:]\s*", "", cl).strip() or cl
                nid = f"b{idx + 1}"
                lbl = _extract_short_actor(cl_body, fallback_entities=exact_labels, idx=idx + 2)
                smi = compounds[0]["smiles"] if (idx == 0 and compounds) else ""
                nodes.append(
                    {
                        "id": nid,
                        "label": lbl,
                        "sublabel": _clamp_text(cl_body, 18),
                        "zone_id": "panel_b",
                        "icon_type": _infer_icon_type(lbl, cl_body, smi, "panel_b"),
                        "emphasis": "inhibitor" if ("抑制" in cl_body or "抗" in cl_body or "阻断" in cl_body) else ("primary" if idx == len(part_b_clauses[:3]) - 1 else "normal"),
                        "smiles": smi,
                    }
                )
            a_nodes = [n for n in nodes if n["zone_id"] == "panel_a"]
            b_nodes = [n for n in nodes if n["zone_id"] == "panel_b"]
            for i in range(len(a_nodes) - 1):
                is_inh = any(k in a_nodes[i]["sublabel"] + a_nodes[i + 1]["sublabel"] for k in ("抑制", "耗竭", "阻断"))
                edges.append({"source": a_nodes[i]["id"], "target": a_nodes[i + 1]["id"], "kind": "inhibition" if is_inh else "activation", "label": "抑制" if is_inh else "诱导"})
            for i in range(len(b_nodes) - 1):
                is_inh = any(k in b_nodes[i]["sublabel"] for k in ("抑制", "阻断", "抗"))
                edges.append({"source": b_nodes[i]["id"], "target": b_nodes[i + 1]["id"], "kind": "inhibition" if is_inh else "activation", "label": "阻断/重塑" if is_inh else "恢复"})

        elif figure_type == "chemdraw_reaction":
            zones = [
                {"id": "sub", "title": "起始底物 / 配体", "zone_kind": "stage"},
                {"id": "cat", "title": "催化循环转化", "zone_kind": "stage"},
                {"id": "prod", "title": "目标分子产物", "zone_kind": "stage"},
            ]
            if len(compounds) >= 2:
                for idx, comp in enumerate(compounds[:3]):
                    zid = zones[min(idx, 2)]["id"]
                    if idx == len(compounds[:3]) - 1 and len(compounds) >= 2:
                        zid = "prod"
                    nodes.append(
                        {
                            "id": f"c{idx + 1}",
                            "label": comp["name"],
                            "sublabel": "目标合成产物" if zid == "prod" else "反应底物 / 试剂",
                            "zone_id": zid,
                            "icon_type": "small_molecule",
                            "emphasis": "primary" if zid == "prod" else "normal",
                            "smiles": comp["smiles"],
                        }
                    )
                if len(nodes) == 2:
                    nodes.insert(
                        1,
                        {
                            "id": "cat_mid",
                            "label": "催化中间体 [M-Ln]",
                            "sublabel": "氧化加成 / 还原消除",
                            "zone_id": "cat",
                            "icon_type": "catalyst",
                            "emphasis": "primary",
                            "smiles": "",
                        },
                    )
            else:
                for idx, cl in enumerate(raw_clauses[:3]):
                    zid = zones[min(idx, 2)]["id"]
                    smi = compounds[0]["smiles"] if (idx == 0 and compounds) else ""
                    lbl = _extract_short_actor(cl, fallback_entities=exact_labels, idx=idx)
                    nodes.append(
                        {
                            "id": f"r{idx + 1}",
                            "label": lbl,
                            "sublabel": _clamp_text(cl, 20),
                            "zone_id": zid,
                            "icon_type": "small_molecule" if smi else ("catalyst" if idx == 1 else "outcome"),
                            "emphasis": "primary" if idx == 2 else "normal",
                            "smiles": smi,
                        }
                    )
            for i in range(len(nodes) - 1):
                edges.append({"source": nodes[i]["id"], "target": nodes[i + 1]["id"], "kind": "activation", "label": "条件催化" if i == 0 else "高收率转化"})

        elif figure_type == "experimental_workflow":
            stage_titles = ["01 样本与建模", "02 干预与制备", "03 多维表征", "04 定量验证"]
            zones = [{"id": f"st{i + 1}", "title": t, "zone_kind": "stage"} for i, t in enumerate(stage_titles[: max(3, min(4, len(raw_clauses)))])]
            for idx, cl in enumerate(raw_clauses[:4]):
                zid = zones[min(idx, len(zones) - 1)]["id"]
                lbl = _extract_short_actor(cl, fallback_entities=exact_labels, idx=idx)
                nodes.append(
                    {
                        "id": f"w{idx + 1}",
                        "label": lbl,
                        "sublabel": _clamp_text(cl, 22),
                        "zone_id": zid,
                        "icon_type": _infer_icon_type(lbl, cl, compounds[0]["smiles"] if idx == 0 and compounds else "", "stage"),
                        "emphasis": "primary" if idx == len(raw_clauses[:4]) - 1 else "normal",
                        "smiles": compounds[0]["smiles"] if idx == 0 and compounds else "",
                    }
                )
            for i in range(len(nodes) - 1):
                edges.append({"source": nodes[i]["id"], "target": nodes[i + 1]["id"], "kind": "activation", "label": "流程递进"})

        else:
            # pathway_mechanism or blender_delivery
            zones = [
                {"id": "ext", "title": "胞外给药 / 微环境" if figure_type == "pathway_mechanism" else "结构设计 / 外泌靶向", "zone_kind": "extracellular"},
                {"id": "cyt", "title": "跨膜 / 胞质信号级联" if figure_type == "pathway_mechanism" else "微腔释药 / 催化界面", "zone_kind": "cytoplasm"},
                {"id": "nuc", "title": "核内转录与表型结局", "zone_kind": "nucleus"},
            ]
            # Build 4-6 crisp nodes distributed across zones
            clauses = raw_clauses[:5]
            if len(clauses) < 3:
                clauses = clauses + ["级联信号调控", "最终生物学效应"][: 3 - len(clauses)]
            for idx, cl in enumerate(clauses):
                if idx == 0:
                    zid = "ext"
                elif idx == len(clauses) - 1:
                    zid = "nuc"
                else:
                    zid = "cyt"
                smi = compounds[0]["smiles"] if (idx == 0 and compounds) else ""
                lbl = _extract_short_actor(cl, fallback_entities=exact_labels, idx=idx)
                is_inh = any(k in cl for k in ("抑制", "阻断", "锁定", "降解", "逆转"))
                is_end = idx == len(clauses) - 1
                nodes.append(
                    {
                        "id": f"p{idx + 1}",
                        "label": lbl,
                        "sublabel": _clamp_text(cl, 20),
                        "zone_id": zid,
                        "icon_type": _infer_icon_type(lbl, cl, smi, zones[[z["id"] for z in zones].index(zid)]["zone_kind"]),
                        "emphasis": "inhibitor" if is_inh else ("alert" if is_end else ("primary" if idx == 0 else "normal")),
                        "smiles": smi,
                    }
                )
            for i in range(len(nodes) - 1):
                src_n, dst_n = nodes[i], nodes[i + 1]
                is_inh = src_n["emphasis"] == "inhibitor" or any(k in src_n["sublabel"] for k in ("抑制", "阻断", "锁定", "降解"))
                kind = "inhibition" if is_inh else ("transport" if src_n["zone_id"] != dst_n["zone_id"] and i == 0 else "activation")
                edges.append(
                    {
                        "source": src_n["id"],
                        "target": dst_n["id"],
                        "kind": kind,
                        "label": "共价抑制" if (kind == "inhibition" and compounds) else ("抑制" if kind == "inhibition" else ("跨膜递送" if kind == "transport" else "级联激活")),
                    }
                )

        inferred_title = title.strip() if title.strip() else _clamp_text(raw_clauses[0], 34)
        legend_zh = f"图注：{inferred_title}。流程包括：{'；'.join(steps[:4])}（→ 表示促进/转运，⊣ 表示抑制）。"
        legend_en = (
            f"Figure Legend. Mechanistic schematic showing {inferred_title}. "
            f"Solid arrows indicate activation or transport; blunt-ended T-bars denote pathway inhibition."
        )
        return normalize_mechanism_blueprint(
            {
                "title": inferred_title,
                "subtitle": f"{figure_type} · {style_preset}",
                "zones": zones,
                "nodes": nodes,
                "edges": edges,
                "steps": steps,
                "compounds": compounds,
                "exact_labels": exact_labels,
                "legend_zh": legend_zh,
                "legend_en": legend_en,
                "refinement_notes": [custom_instruction.strip()] if custom_instruction.strip() else [],
            },
            figure_type=figure_type,
            style_preset=style_preset,
            canvas_aspect=canvas_aspect,
            palette_id=palette_id,
            audience=audience,
            label_mode=label_mode,
        )

    def extract_blueprint(
        self,
        *,
        text: str,
        title: str = "",
        figure_type: str = "pathway_mechanism",
        style_preset: str = "biorender_clean",
        canvas_aspect: str = "16:9",
        palette_id: str = "editorial_cool",
        audience: str = "journal review / academic defense",
        label_mode: str = "short_labels",
        custom_instruction: str = "",
    ) -> Tuple[Dict[str, Any], str]:
        """Extract normalized mechanism blueprint + engine label (`llm_*` or `local_mechanism`)."""
        backend = self.provider.active_text_backend()
        if backend != "local":
            sys_prompt = (
                "你是顶级生物医药与化学机制图架构师（熟谙 BioRender、Nature Reviews、Blender 3D 与 ChemDraw ACS 1996 规范）。\n"
                "请将科研文案拆解为严格 JSON：\n"
                "{\n"
                '  "title": "精炼中文图题(<=28字)",\n'
                '  "subtitle": "英文副题或关键词(<=40字符)",\n'
                '  "zones": [{"id":"ext","title":"胞外与给药","zone_kind":"extracellular|membrane|cytoplasm|nucleus|panel_a|panel_b|stage"}],\n'
                '  "nodes": [{"id":"n1","label":"<=12字短名称","sublabel":"<=14字说明","zone_id":"ext","icon_type":"small_molecule|receptor|protein|cell|nanoparticle|mitochondria|dna_rna|catalyst|antibody|assay|outcome","emphasis":"normal|primary|inhibitor|alert","smiles":"可选SMILES"}],\n'
                '  "edges": [{"source":"n1","target":"n2","kind":"activation|inhibition|transport|indirect","label":"<=8字标注"}],\n'
                '  "steps": ["精炼步骤1","步骤2","步骤3","步骤4"],\n'
                '  "compounds": [{"name":"分子名","smiles":"合法SMILES","role":"drug|substrate|reagent|product"}],\n'
                '  "exact_labels": ["KRAS G12C","Sotorasib"],\n'
                '  "legend_zh": "顶刊中文Figure Legend（80字内）",\n'
                '  "legend_en": "Concise Nature-style English Figure Legend"\n'
                "}\n"
                "严格保留用户原文中的基因、蛋白、药物与靶点英文缩写；每个节点 label 保持 1-4 个词。"
            )
            usr_prompt = (
                f"figure_type: {figure_type}\n"
                f"style_preset: {style_preset}\n"
                f"图题参考: {title or '自动概括'}\n"
                f"额外要求: {custom_instruction or '无'}\n"
                f"正文内容:\n{(text or '')[:5000]}"
            )
            llm_res = self.provider.generate_json(sys_prompt, usr_prompt, timeout=45.0)
            if isinstance(llm_res, dict) and isinstance(llm_res.get("nodes"), list) and len(llm_res["nodes"]) >= 2:
                # Merge deterministic SMILES grounding onto LLM output so known drugs get exact RDKit structures
                det = self._deterministic_extract(
                    text=text,
                    title=title,
                    figure_type=figure_type,
                    style_preset=style_preset,
                    canvas_aspect=canvas_aspect,
                    palette_id=palette_id,
                    audience=audience,
                    label_mode=label_mode,
                    custom_instruction=custom_instruction,
                )
                if not llm_res.get("compounds") and det.get("compounds"):
                    llm_res["compounds"] = det["compounds"]
                notes = [custom_instruction.strip()] if custom_instruction.strip() else []
                return (
                    normalize_mechanism_blueprint(
                        llm_res,
                        figure_type=figure_type,
                        style_preset=style_preset,
                        canvas_aspect=canvas_aspect,
                        palette_id=palette_id,
                        audience=audience,
                        label_mode=label_mode,
                        refinement_notes=notes,
                    ),
                    f"llm_{backend}",
                )

        det = self._deterministic_extract(
            text=text,
            title=title,
            figure_type=figure_type,
            style_preset=style_preset,
            canvas_aspect=canvas_aspect,
            palette_id=palette_id,
            audience=audience,
            label_mode=label_mode,
            custom_instruction=custom_instruction,
        )
        return det, "local_mechanism"

    def apply_refinement_to_blueprint(
        self,
        blueprint: Dict[str, Any],
        feedback: str,
        *,
        palette_id: Optional[str] = None,
        label_mode: Optional[str] = None,
    ) -> Tuple[Dict[str, Any], str]:
        """Iteratively refine nodes, edges, style, or labels based on user feedback."""
        fb = (feedback or "").strip()
        if not fb:
            return normalize_mechanism_blueprint(blueprint, palette_id=palette_id, label_mode=label_mode), "no_change"

        backend = self.provider.active_text_backend()
        if backend != "local":
            sys_prompt = (
                "你是顶刊机制图迭代精修编辑。根据用户修改意见更新结构化蓝图 JSON。\n"
                "保留相同 schema 字段：title, subtitle, figure_type, style_preset, canvas_aspect, zones, nodes, edges, steps, "
                "compounds, exact_labels, legend_zh, legend_en。只输出合法 JSON。"
            )
            import json
            usr_prompt = f"当前蓝图 JSON:\n{json.dumps(blueprint, ensure_ascii=False)[:5500]}\n\n用户修改意见：{fb}"
            llm_res = self.provider.generate_json(sys_prompt, usr_prompt, timeout=45.0)
            if isinstance(llm_res, dict) and isinstance(llm_res.get("nodes"), list):
                notes = list(blueprint.get("refinement_notes") or []) + [fb]
                return (
                    normalize_mechanism_blueprint(
                        llm_res,
                        palette_id=palette_id or blueprint.get("palette_id"),
                        label_mode=label_mode or llm_res.get("label_mode") or blueprint.get("label_mode"),
                        refinement_notes=notes,
                    ),
                    f"llm_{backend}",
                )

        # Deterministic rule-based blueprint updater (works fast offline / without LLM key)
        updated = copy.deepcopy(blueprint)
        low = fb.lower()

        if any(k in low for k in ("无字", "unlabeled", "去文字", "留白底图", "只留图形")):
            updated["label_mode"] = "unlabeled_overlay"
        elif any(k in low for k in ("恢复文字", "加标签", "显示标签")):
            updated["label_mode"] = "short_labels"

        if any(k in low for k in ("双面板", "对比", "multipanel", "a vs b", "对照组")):
            updated["figure_type"] = "review_multipanel"
        elif "blender" in low or "3d" in low or "立体" in low:
            updated["style_preset"] = "blender_3d"
            if updated.get("figure_type") == "pathway_mechanism":
                updated["figure_type"] = "blender_delivery"
        elif "chemdraw" in low or "反应式" in low:
            updated["style_preset"] = "chemdraw_acs"
            updated["figure_type"] = "chemdraw_reaction"
        elif "流程图" in low or "路线" in low or "workflow" in low:
            updated["figure_type"] = "experimental_workflow"

        if any(k in low for k in ("精简", "太长", "太挤", "短一点", "simplify")):
            for n in updated.get("nodes") or []:
                n["label"] = _clamp_text(n.get("label", ""), 10)
                n["sublabel"] = ""
            for e in updated.get("edges") or []:
                e["label"] = _clamp_text(e.get("label", ""), 6)

        if any(k in low for k in ("红", "抑制", "t棒", "t-bar", "阻断", "inhibit")):
            for e in updated.get("edges") or []:
                if any(k in (e.get("label") or "") for k in ("抑", "阻", "抑", "降")) or e.get("kind") == "inhibition":
                    e["kind"] = "inhibition"
            # Also upgrade any node mentioning inhibitor/block to inhibitor emphasis
            for n in updated.get("nodes") or []:
                txt_n = f"{n.get('label', '')} {n.get('sublabel', '')}"
                if any(k in txt_n for k in ("抑制", "阻断", "抗")):
                    n["emphasis"] = "inhibitor"

        # Add a node if user asks to add a pathway/outcome/molecule
        add_m = re.search(r"(?:新增|添加|加入|补充)\s*([A-Za-z0-9\-\u4e00-\u9fff/]+)", fb)
        if add_m:
            new_lbl = _clamp_text(add_m.group(1), 16)
            nodes_list = list(updated.get("nodes") or [])
            zones_list = list(updated.get("zones") or [])
            if new_lbl and len(nodes_list) < 8 and zones_list:
                new_id = f"n_ref_{len(nodes_list) + 1}"
                target_zone = zones_list[-1]["id"]
                smi_new = resolve_compound_smiles(new_lbl, allow_pubchem=False) or ""
                nodes_list.append(
                    {
                        "id": new_id,
                        "label": new_lbl,
                        "sublabel": "新增调控节点",
                        "zone_id": target_zone,
                        "icon_type": _infer_icon_type(new_lbl, fb, smi_new, zones_list[-1].get("zone_kind", "")),
                        "emphasis": "alert" if any(k in new_lbl for k in ("凋亡", "阻滞", "死亡", "ROS")) else "primary",
                        "smiles": smi_new,
                    }
                )
                updated["nodes"] = nodes_list
                if len(nodes_list) >= 2:
                    edges_list = list(updated.get("edges") or [])
                    edges_list.append(
                        {
                            "source": nodes_list[-2]["id"],
                            "target": new_id,
                            "kind": "inhibition" if any(k in fb for k in ("抑制", "阻断")) else "activation",
                            "label": "调控",
                        }
                    )
                    updated["edges"] = edges_list

        notes = list(updated.get("refinement_notes") or []) + [fb]
        return (
            normalize_mechanism_blueprint(
                updated,
                palette_id=palette_id or updated.get("palette_id"),
                label_mode=label_mode or updated.get("label_mode"),
                refinement_notes=notes,
            ),
            "local_refine",
        )


def _extract_short_actor(clause: str, *, fallback_entities: List[str], idx: int) -> str:
    """Extract a crisp 1-4 word biological or chemical entity label from a prose clause."""
    low = clause.lower()
    if "sotorasib" in low:
        return "Sotorasib"
    if "osimertinib" in low:
        return "Osimertinib"
    if "颗粒酶" in clause or "杀伤" in clause:
        return "恢复 T 细胞杀伤"
    if "酸性" in clause or "质子化" in clause:
        return "pH 触发膜融合"

    m = _GENE_ENTITY_PAT.search(clause)
    if m:
        ent = re.sub(r"\s+", " ", m.group(1)).strip()
        if "二聚" in clause:
            return _clamp_text(f"{ent} 二聚化", 14)
        if "磷酸" in clause:
            return _clamp_text(f"p-{ent}", 14)
        if "抑制剂" in clause or "阻断" in clause:
            return _clamp_text(f"{ent} 靶点", 14)
        if "极化" in clause:
            return _clamp_text(f"{ent} 极化", 14)
        return _clamp_text(ent, 14)

    for kw, short_lbl in (
        ("脂质纳米粒", "pH 响应 LNP"),
        ("缺氧", "缺氧肿瘤微环境"),
        ("单核细胞", "单核细胞招募"),
        ("T细胞", "效应 T 细胞"),
        ("周期阻滞", "细胞周期阻滞"),
        ("细胞凋亡", "凋亡与抑瘤"),
        ("化疗敏感", "逆转耐药增敏"),
        ("内涵体", "内涵体逃逸"),
        ("吗啉", "吗啉配体"),
        ("偶联", "C–N 交叉偶联"),
    ):
        if kw.lower() in low:
            return short_lbl

    clean = re.sub(r"^(?:在|通过|经|由|将|并|同时|最终|导致|实现|诱导)\s*", "", clause.strip())
    clean = re.split(r"[，,、]", clean)[0].strip()
    if clean:
        return _clamp_text(clean, 12)
    if idx < len(fallback_entities):
        return _clamp_text(fallback_entities[idx], 12)
    return f"核心节点 {idx + 1}"
