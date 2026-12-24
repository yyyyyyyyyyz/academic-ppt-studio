"""Universal Cross-Disciplinary LLM Native Scientific SVG Engine + VLM Critic Self-Repair + Deterministic ChemDraw Engine.

Architecture:
1. `generate_universal_svg_mechanism`: Any scientific text in ANY discipline -> active LLM plans & emits
   publication-grade native SVG using journal color tokens -> strict XML sanitization & coordinate/overlap lint ->
   `rsvg-convert` rasterization (PNG + PDF) -> optional 1-round VLM visual critique & auto-repair -> single-slide PPTX.
   Strictly requires an active text LLM (`provider.active_text_backend() != "local"`). Never fakes local templates.
2. `refine_universal_svg_mechanism`: Natural-language iterative modification of an existing SVG (`v1 -> v2 -> ...`).
3. `render_chemdraw_deterministic_bundle`: 100% model-free RDKit ACS 1996 molecule & reaction-scheme renderer
   producing crisp PNG, SVG, PDF, editable ChemDraw `.cdxml`, and single-slide PPTX.
"""

from __future__ import annotations

from ..config import bootstrap_matplotlib_env

bootstrap_matplotlib_env()

import datetime as _dt
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as patches
import matplotlib.pyplot as plt
import numpy as np
from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

from ..mpl_lock import MPL_LOCK
from ..providers.llm_image_provider import ModelProvider
from ..qa.font_resolver import configure_matplotlib_cjk_fonts
from .chem_grounding import (
    canonicalize_smiles,
    compute_mol_properties,
    extract_compounds_from_text,
    resolve_compound_smiles,
)
from .chemdraw_engine import render_molecule
from .palettes import get_palette


_ASPECT_VIEWBOX: Dict[str, Tuple[int, int]] = {
    "16:9": (1440, 810),
    "4:3": (1280, 960),
    "1:1": (1080, 1080),
    "3:4": (960, 1280),
}

_THINK_RE = re.compile(r"<think>[\s\S]*?</think>", flags=re.IGNORECASE)
_SVG_BLOCK_RE = re.compile(r"<svg\b[\s\S]*?</svg>", flags=re.IGNORECASE)
_LEGEND_ZH_RE = re.compile(r"<!--\s*LEGEND_ZH:\s*(.*?)\s*-->", flags=re.DOTALL | re.IGNORECASE)
_LEGEND_EN_RE = re.compile(r"<!--\s*LEGEND_EN:\s*(.*?)\s*-->", flags=re.DOTALL | re.IGNORECASE)

_DANGEROUS_TAGS = {"script", "foreignobject", "iframe", "object", "embed", "audio", "video"}


def svg_rasterizer_name() -> str:
    return "rsvg-convert" if shutil.which("rsvg-convert") else "none"


def extract_svg_and_legends(raw_text: str) -> Tuple[str, str, str]:
    cleaned = _THINK_RE.sub("", str(raw_text or "")).strip()
    legend_zh = ""
    legend_en = ""
    m_zh = _LEGEND_ZH_RE.search(cleaned)
    if m_zh:
        legend_zh = re.sub(r"\s+", " ", m_zh.group(1)).strip()
    m_en = _LEGEND_EN_RE.search(cleaned)
    if m_en:
        legend_en = re.sub(r"\s+", " ", m_en.group(1)).strip()

    m_svg = _SVG_BLOCK_RE.search(cleaned)
    if not m_svg:
        raise ValueError("模型未返回合法的 <svg>...</svg> 图形代码，请重试或切换更强的模型。")
    return m_svg.group(0).strip(), legend_zh, legend_en


def sanitize_and_validate_svg(
    raw_svg: str,
    canvas_aspect: str = "16:9",
) -> Tuple[str, List[str]]:
    """Strip unsafe tags/attrs, enforce clean white background & viewBox, and lint text/geometry."""
    vw, vh = _ASPECT_VIEWBOX.get(canvas_aspect, (1440, 810))
    svg_snippet, _, _ = extract_svg_and_legends(raw_svg) if "<svg" in raw_svg.lower() else ("", "", "")
    if not svg_snippet:
        raise ValueError("SVG 内容为空。")

    parser = etree.XMLParser(resolve_entities=False, no_network=True, recover=True, remove_comments=False)
    root = etree.fromstring(svg_snippet.encode("utf-8"), parser=parser)
    if root is None or etree.QName(root).localname.lower() != "svg":
        raise ValueError("SVG 根节点解析失败。")

    diagnostics: List[str] = []

    # Strip dangerous elements and inline event handlers
    for elem in list(root.iter()):
        local = etree.QName(elem).localname.lower()
        if local in _DANGEROUS_TAGS:
            parent = elem.getparent()
            if parent is not None:
                parent.remove(elem)
            continue
        for attr in list(elem.attrib.keys()):
            alow = attr.lower()
            aval = str(elem.attrib.get(attr) or "")
            if alow.startswith("on") or "javascript:" in aval.lower():
                del elem.attrib[attr]

    # Enforce viewBox & aspect sizing
    if not root.get("viewBox"):
        root.set("viewBox", f"0 0 {vw} {vh}")
    else:
        parts = re.split(r"[\s,]+", str(root.get("viewBox")).strip())
        if len(parts) == 4:
            try:
                vw = int(round(float(parts[2])))
                vh = int(round(float(parts[3])))
            except Exception:
                root.set("viewBox", f"0 0 {vw} {vh}")
        else:
            root.set("viewBox", f"0 0 {vw} {vh}")

    root.set("width", str(vw))
    root.set("height", str(vh))
    root.set("xmlns", "http://www.w3.org/2000/svg")
    if not root.get("style"):
        root.set("style", 'font-family:"HarmonyOS Sans SC","Noto Sans CJK SC","Inter",sans-serif;background:#FFFFFF;')

    # Ensure explicit white background rect is the first drawable element
    has_bg = False
    for child in root[:3]:
        if etree.QName(child).localname.lower() == "rect" and child.get("id") == "studio_bg":
            has_bg = True
            break
    if not has_bg:
        bg_rect = etree.Element(
            "{http://www.w3.org/2000/svg}rect",
            id="studio_bg",
            x="0",
            y="0",
            width="100%",
            height="100%",
            fill="#FFFFFF",
        )
        # Insert after <defs> if defs is first, otherwise at index 0
        insert_idx = 1 if (len(root) > 0 and etree.QName(root[0]).localname.lower() == "defs") else 0
        root.insert(insert_idx, bg_rect)

    # Lint drawable complexity and text overflow heuristics
    shape_count = 0
    long_text_count = 0
    oob_text_count = 0
    for elem in root.iter():
        local = etree.QName(elem).localname.lower()
        if local in {"path", "rect", "circle", "ellipse", "polygon", "polyline", "line"} and elem.get("id") != "studio_bg":
            shape_count += 1
        elif local == "text":
            txt = "".join(elem.itertext()).strip()
            if len(txt) > 40:
                long_text_count += 1
            try:
                tx = float(re.sub(r"[^\d.\-]", "", str(elem.get("x") or "0")) or "0")
                ty = float(re.sub(r"[^\d.\-]", "", str(elem.get("y") or "0")) or "0")
                if tx < -20 or tx > vw + 20 or ty < -20 or ty > vh + 20:
                    oob_text_count += 1
            except Exception:
                pass

    if shape_count < 3:
        diagnostics.append(f"SVG 图形元素过少（仅 {shape_count} 个），需丰富机理视觉结构。")
    if long_text_count > 0:
        diagnostics.append(f"检测到 {long_text_count} 处过长单行文字（>40字），建议拆短或折行防止压盖。")
    if oob_text_count > 0:
        diagnostics.append(f"检测到 {oob_text_count} 处文字坐标超出画布 viewBox ({vw}×{vh})。")

    clean_xml = etree.tostring(root, encoding="unicode", pretty_print=True)
    return clean_xml, diagnostics


def rasterize_svg_to_png_and_pdf(
    svg_path: Path,
    png_path: Path,
    pdf_path: Path,
    width_px: int = 2400,
) -> Tuple[bool, bool]:
    """Convert SVG cleanly to high-DPI PNG + vector PDF using librsvg (`rsvg-convert`) when present."""
    rsvg = shutil.which("rsvg-convert")
    if not rsvg or not svg_path.is_file():
        return False, False

    png_ok = False
    pdf_ok = False
    try:
        subprocess.run(
            [rsvg, "-w", str(width_px), "-b", "white", "-f", "png", "-o", str(png_path), str(svg_path)],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=25,
        )
        png_ok = png_path.is_file() and png_path.stat().st_size > 200
    except Exception:
        png_ok = False

    try:
        subprocess.run(
            [rsvg, "-f", "pdf", "-o", str(pdf_path), str(svg_path)],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=25,
        )
        pdf_ok = pdf_path.is_file() and pdf_path.stat().st_size > 200
    except Exception:
        pdf_ok = False

    return png_ok, pdf_ok


def export_single_slide_pptx(
    *,
    image_path: Path,
    output_pptx: Path,
    title: str,
    legend_zh: str,
    legend_en: str,
) -> Optional[Path]:
    """Create a crisp 16:9 PowerPoint slide with bilingual Figure Legend in Speaker Notes."""
    if not image_path.is_file():
        return None
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    slide = prs.slides.add_slide(prs.slide_layouts[6])

    tb = slide.shapes.add_textbox(Inches(0.55), Inches(0.28), Inches(12.2), Inches(0.5))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = (title or "Scientific Mechanism Schematic")[:68]
    p.font.size = Pt(18)
    p.font.bold = True
    p.font.color.rgb = RGBColor(17, 24, 39)

    with Image.open(image_path) as im:
        iw, ih = im.size
    max_w, max_h = 12.2, 5.85
    scale = min(max_w / max(1, iw), max_h / max(1, ih))
    dw, dh = iw * scale, ih * scale
    left_in = (13.333 - dw) * 0.5
    top_in = 0.88 + (max_h - dh) * 0.5
    slide.shapes.add_picture(str(image_path), Inches(left_in), Inches(top_in), width=Inches(dw), height=Inches(dh))

    if legend_zh:
        cap = slide.shapes.add_textbox(Inches(0.55), Inches(6.88), Inches(12.2), Inches(0.42))
        ctf = cap.text_frame
        ctf.word_wrap = True
        cp = ctf.paragraphs[0]
        cp.text = legend_zh[:150]
        cp.alignment = PP_ALIGN.LEFT
        cp.font.size = Pt(10.5)
        cp.font.color.rgb = RGBColor(71, 85, 105)

    notes_slide = slide.notes_slide
    notes_slide.notes_text_frame.text = f"{legend_zh}\n\n{legend_en}".strip()

    output_pptx.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(output_pptx))
    return output_pptx


def _build_universal_svg_system_prompt(palette_id: str, canvas_aspect: str, label_mode: str) -> str:
    pal = get_palette(palette_id)
    vw, vh = _ASPECT_VIEWBOX.get(canvas_aspect, (1440, 810))
    text_policy = (
        "6. 无字底图模式（UNLABELED BASEMAP）：绝对不要输出任何 <text> 元素（连标题和英文字母都不要放），"
        "只绘制高精度矢量生物/材料/化学/系统器件结构与箭头路径，留给用户后续自行加字。"
        if label_mode == "unlabeled_overlay"
        else (
            "6. 文字铁律（ZERO OVERLAP）：所有短标签严格 1–4 个词（中文 <= 10 字，英文 <= 20 字符），严禁把整段长句塞进框里！\n"
            "   - 文字必须严格位于所属卡片/容器安全内边距内，或独立空白处加白色描边/白底背景。\n"
            "   - 使用 font-family='HarmonyOS Sans SC, Noto Sans CJK SC, Inter, sans-serif'；正文字号 14–16px，标题 24–28px，分区标 16px。"
        )
    )
    return (
        "你是 Nature / Science / Cell Reviews 级别的跨学科科研绘图总监兼原生 SVG 架构师。\n"
        "你的任务是：无论用户传入什么学科（药物化学、分子生物、免疫微环境、钙钛矿/电池材料、催化表界面、Transformer/AI 架构、临床试验、经济学传导等），"
        "直接从零编写一个**语义完全贴合该学科**的高定原生 `<svg>`，禁止千篇一律套“细胞膜三栏模板”！\n\n"
        f"画布与规范：\n"
        f"1. 严格输出 `<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 {vw} {vh}\">...</svg>`，纯白背景 `<rect id=\"studio_bg\" x=\"0\" y=\"0\" width=\"100%\" height=\"100%\" fill=\"#FFFFFF\"/>`。\n"
        f"2. 配色严格锁定在期刊色板 {pal.name}：\n"
        f"   - 主色 `s1={pal.s1}`、辅色 `s2={pal.s2}`、辅助 `s3={pal.s3}`、浅底 `s5={pal.s5}`、警示/抑制红 `alert={pal.alert}`、正文墨色 `ink={pal.ink}`、次要灰 `muted={pal.muted}`、分割线 `line={pal.line}`。\n"
        f"3. 必须根据学科定制专属矢量图形符号（用 `<path>`, `<circle>`, `<ellipse>`, `<polygon>`, `<rect rx=...>` 精绘）：\n"
        f"   - 生医/药化：双层磷脂分子膜、跨膜受体、核糖体/双螺旋、纳米载体剖面、激酶 `P` 徽章；\n"
        f"   - 材料/能源：层状晶格/异质结能带、钙钛矿八面体、电子/空穴迁移发光箭头、反应界面吸附物种；\n"
        f"   - 计算机/AI：Token 流、稀疏 MoE 门控路由连线、多头注意力矩阵方块、层级张量塔；\n"
        f"   - 临床/社科：清晰流程分组、对照面板 a/b、中介调节路径与统计效应方向。\n"
        f"4. 必须在 `<defs>` 中定义可复用箭头与抑制末端：\n"
        f"   - `#arrow-act`（激活实心三角箭头 `fill=\"{pal.s1}\"`）\n"
        f"   - `#arrow-inh`（抑制平端 T 棒，竖线 `stroke=\"{pal.alert}\"`）\n"
        f"   - `#arrow-dash`（虚线间接/反馈箭头）\n"
        f"   连接线段端点必须精确停在目标卡片边界外 `8px` 处，箭头绝对不许穿入文字！\n"
        f"5. 留白与构图：四周留白 `>= 48px`，各模块间距 `>= 28px`，保持 Top-Down 或 Left-to-Right 清晰阅读流。\n"
        f"{text_policy}\n"
        f"7. 安全铁律：严禁 `<script>`、`<foreignObject>` 或任何事件属性。\n\n"
        "输出格式：\n"
        "先输出完整的 `<svg>...</svg>`，并在末尾紧跟两条 HTML 注释写明双语图注：\n"
        "<!-- LEGEND_ZH: 一句精炼准确的中文机制图注（60字内） -->\n"
        "<!-- LEGEND_EN: Concise Nature-style English figure legend (within 40 words). -->"
    )


def generate_universal_svg_mechanism(
    *,
    output_dir: Path,
    version_no: int,
    text: str,
    title: str = "",
    canvas_aspect: str = "16:9",
    palette_id: str = "editorial_cool",
    label_mode: str = "short_labels",
    custom_instruction: str = "",
    provider: ModelProvider,
) -> Dict[str, Any]:
    """Generate arbitrary cross-disciplinary mechanism SVG via LLM + VLM critic auto-repair."""
    if provider.active_text_backend() == "local":
        raise ValueError("NEEDS_TEXT_MODEL: 全学科智能机制图需要配置可用的文本/多模态大模型 API Key。")

    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    v_tag = f"v{version_no:02d}"
    vw, vh = _ASPECT_VIEWBOX.get(canvas_aspect, (1440, 810))

    sys_prompt = _build_universal_svg_system_prompt(palette_id, canvas_aspect, label_mode)
    usr_prompt = (
        f"机制图题目参考：{title or '请根据正文自动提炼一句精炼标题'}\n"
        f"额外绘图约束：{custom_instruction or '无'}\n"
        f"机制正文描述：\n{text[:6000]}\n\n"
        "请直接编写完整的 publication-grade SVG 代码："
    )

    raw_reply = provider.generate_text(sys_prompt, usr_prompt, max_tokens=8192, temperature=0.25, timeout=90.0)
    if not raw_reply:
        raise RuntimeError(f"模型（{provider.active_text_model_name()}）返回为空或请求超时，请检查模型配置与网络。")

    raw_svg, legend_zh, legend_en = extract_svg_and_legends(raw_reply)
    clean_svg, lint_diags = sanitize_and_validate_svg(raw_svg, canvas_aspect=canvas_aspect)

    svg_path = out_dir / f"mechanism_{v_tag}.svg"
    png_path = out_dir / f"mechanism_{v_tag}.png"
    pdf_path = out_dir / f"mechanism_{v_tag}.pdf"
    pptx_path = out_dir / f"mechanism_{v_tag}.pptx"

    svg_path.write_text(clean_svg, encoding="utf-8")
    png_ok, pdf_ok = rasterize_svg_to_png_and_pdf(svg_path, png_path, pdf_path, width_px=max(1800, vw))

    # Optional VLM visual critic + 1 silent auto-repair loop if warnings or low score
    repaired = False
    critic_score: Optional[float] = None
    qa_notes: List[str] = []

    repair_reasons = list(lint_diags)
    if png_ok and provider.supports_vision_critique():
        rubric = (
            "你是一位严格顶刊审稿人。请审查这张科研机制图，判断是否存在问题：\n"
            "1. 是否有文字重叠、截断、超出方框边界？\n"
            "2. 视觉元素是否真正匹配文案主题学科（无错位套用无关元素）？\n"
            "3. 箭头方向与抑制/激活关系是否清晰无穿字？\n"
            '仅输出严格 JSON：{"aesthetic_score": 1-10小数, "has_text_issue": bool, "fix_instructions": "若小于8.5分或有文字问题，给出具体坐标或布局修改建议"}'
        )
        crit = provider.critique_image(png_path, rubric, timeout=35.0)
        if isinstance(crit, dict):
            try:
                critic_score = float(crit.get("aesthetic_score", 8.5))
            except Exception:
                critic_score = None
            fix_inst = str(crit.get("fix_instructions") or "").strip()
            if crit.get("has_text_issue") or (critic_score is not None and critic_score < 8.5):
                repair_reasons.append(fix_inst or "视觉评审发现构图间距或文字对齐可进一步优化。")

    if repair_reasons:
        repair_usr = (
            f"请对下面这张 SVG 做一轮精修修补（保持机制科学内容不变，严格解决这些问题）：\n"
            + "\n".join(f"- {r}" for r in repair_reasons)
            + f"\n\n原 SVG：\n{clean_svg}"
        )
        repaired_reply = provider.generate_text(sys_prompt, repair_usr, max_tokens=8192, temperature=0.18, timeout=90.0)
        if repaired_reply and "<svg" in repaired_reply.lower():
            try:
                r_svg, r_zh, r_en = extract_svg_and_legends(repaired_reply)
                r_clean, _ = sanitize_and_validate_svg(r_svg, canvas_aspect=canvas_aspect)
                svg_path.write_text(r_clean, encoding="utf-8")
                clean_svg = r_clean
                if r_zh:
                    legend_zh = r_zh
                if r_en:
                    legend_en = r_en
                repaired = True
                png_ok, pdf_ok = rasterize_svg_to_png_and_pdf(svg_path, png_path, pdf_path, width_px=max(1800, vw))
                qa_notes.append(f"视觉/结构自查发现优化项，已自动完成 1 轮 SVG 重绘修补。")
            except Exception:
                pass

    if not legend_zh:
        legend_zh = f"图注：{title or '全学科科研机制示意'}（由 {provider.active_text_model_name()} 原生 SVG 生成）。"
    if not legend_en:
        legend_en = f"Figure Legend. Scientific schematic illustrating {title or 'proposed mechanism'}."

    if critic_score is not None:
        qa_notes.insert(0, f"多模态视觉自评 {critic_score:.1f}/10")
    if not qa_notes:
        qa_notes.append(f"已由 {provider.active_text_model_name()} 生成原生矢量 SVG。")

    sources: Dict[str, str] = {"svg": str(svg_path)}
    if pdf_ok and pdf_path.is_file():
        sources["pdf"] = str(pdf_path)

    w_px, h_px = vw, vh
    if png_ok and png_path.is_file():
        sources["png"] = str(png_path)
        with Image.open(png_path) as im:
            w_px, h_px = im.size
        pptx_written = export_single_slide_pptx(
            image_path=png_path,
            output_pptx=pptx_path,
            title=title or "全学科机制示意图",
            legend_zh=legend_zh,
            legend_en=legend_en,
        )
        if pptx_written and pptx_written.is_file():
            sources["pptx"] = str(pptx_written)

    return {
        "version_id": v_tag,
        "version_no": version_no,
        "mode": "svg_llm",
        "title": title or "全学科机制示意图",
        "svg_path": str(svg_path),
        "svg_code": clean_svg,
        "png_path": str(png_path) if png_ok else "",
        "width": w_px,
        "height": h_px,
        "engine": f"LLM 原生 SVG ({provider.active_text_model_name()})",
        "sources": sources,
        "compiled_prompt": sys_prompt[:1200],
        "legend_zh": legend_zh,
        "legend_en": legend_en,
        "qa_notes": qa_notes,
        "critic_score": critic_score,
        "repaired": repaired,
        "created_at": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
    }


def refine_universal_svg_mechanism(
    *,
    output_dir: Path,
    version_no: int,
    base_svg: str,
    feedback: str,
    title: str = "",
    canvas_aspect: str = "16:9",
    palette_id: str = "editorial_cool",
    label_mode: str = "short_labels",
    provider: ModelProvider,
) -> Dict[str, Any]:
    """Modify an existing SVG per user natural-language feedback and re-rasterize."""
    if provider.active_text_backend() == "local":
        raise ValueError("NEEDS_TEXT_MODEL: 多轮修改原生 SVG 需要配置可用的 AI 文本模型。")

    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    v_tag = f"v{version_no:02d}"
    vw, vh = _ASPECT_VIEWBOX.get(canvas_aspect, (1440, 810))

    sys_prompt = _build_universal_svg_system_prompt(palette_id, canvas_aspect, label_mode)
    usr_prompt = (
        f"请严格保留机制整体准确性，根据用户最新修改要求直接改写下方的 SVG：\n"
        f"用户要求：{feedback}\n\n"
        f"当前 SVG：\n{base_svg}"
    )

    raw_reply = provider.generate_text(sys_prompt, usr_prompt, max_tokens=8192, temperature=0.20, timeout=90.0)
    if not raw_reply:
        raise RuntimeError("模型微调返回为空，请稍后重试。")

    raw_svg, legend_zh, legend_en = extract_svg_and_legends(raw_reply)
    clean_svg, _ = sanitize_and_validate_svg(raw_svg, canvas_aspect=canvas_aspect)

    svg_path = out_dir / f"mechanism_{v_tag}.svg"
    png_path = out_dir / f"mechanism_{v_tag}.png"
    pdf_path = out_dir / f"mechanism_{v_tag}.pdf"
    pptx_path = out_dir / f"mechanism_{v_tag}.pptx"

    svg_path.write_text(clean_svg, encoding="utf-8")
    png_ok, pdf_ok = rasterize_svg_to_png_and_pdf(svg_path, png_path, pdf_path, width_px=max(1800, vw))

    sources: Dict[str, str] = {"svg": str(svg_path)}
    if pdf_ok and pdf_path.is_file():
        sources["pdf"] = str(pdf_path)

    w_px, h_px = vw, vh
    if png_ok and png_path.is_file():
        sources["png"] = str(png_path)
        with Image.open(png_path) as im:
            w_px, h_px = im.size
        pptx_written = export_single_slide_pptx(
            image_path=png_path,
            output_pptx=pptx_path,
            title=title or "全学科机制示意图",
            legend_zh=legend_zh or f"图注：{title or '机制示意图'}（基于指令「{feedback[:30]}」迭代更新）。",
            legend_en=legend_en or "Figure Legend. Iteratively refined scientific schematic.",
        )
        if pptx_written and pptx_written.is_file():
            sources["pptx"] = str(pptx_written)

    return {
        "version_id": v_tag,
        "version_no": version_no,
        "mode": "svg_llm",
        "title": title or "全学科机制示意图",
        "svg_path": str(svg_path),
        "svg_code": clean_svg,
        "png_path": str(png_path) if png_ok else "",
        "width": w_px,
        "height": h_px,
        "engine": f"LLM 原生 SVG 迭代 ({provider.active_text_model_name()})",
        "sources": sources,
        "compiled_prompt": feedback,
        "legend_zh": legend_zh or f"图注：{title or '机制示意图'}（已按「{feedback[:28]}」迭代更新）。",
        "legend_en": legend_en or "Figure Legend. Iteratively refined scientific schematic.",
        "qa_notes": [f"已按指令「{feedback[:26]}」完成 {v_tag.upper()} 矢量重构。"],
        "critic_score": None,
        "repaired": False,
        "created_at": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
    }


_CATALYST_TOKEN_RE = re.compile(
    r"(?:(?:Fe|Co|Ni|Cu|Mn|Zn|Pt|Pd|Ru|Rh|Ir)-N-C"
    r"|(?:Pd|Pt|Ru|Rh|Ni)/(?:C|Al2O3|SiO2)"
    r"|(?:Pd|Ni|Cu|Ir|Ru)\s*\([^()\s]{1,24}\)(?:Cl2|OAc|acac)?"
    r"|Cu[A-Z][A-Za-z0-9]*(?:\s*\([^()\s]{1,16}\))?"
    r"|\b\d{3}\s*nm\b|蓝光|可见光|光敏剂|机械球磨|球磨"
    r"|K2CO3|Cs2CO3|t-BuONa|NaOtBu|KOtBu|DIPEA|Et3N|DMF|DMSO|THF|MeCN|toluene)",
    flags=re.IGNORECASE,
)
_PARAM_TOKEN_RE = re.compile(
    r"(?:\b\d+(?:\.\d+)?\s*(?:Hz|kHz|min|h|hr|hrs|°C|K|MPa)\b|\d+(?:\.\d+)?\s*(?:小时|分钟)|r\.t\.|室温)",
    flags=re.IGNORECASE,
)
_YIELD_EXPLICIT_RE = re.compile(r"(?:收率|产率|yield)\s*[:：约~]?\s*(\d+(?:\.\d+)?\s*%)", flags=re.IGNORECASE)
_YIELD_BARE_RE = re.compile(r"(\d+(?:\.\d+)?\s*%)")
_LABEL_DELIM_RE = re.compile(r"[，,。；;：:\n+＋→➔➡=<>、与和及]")
_LEADING_VERB_RE = re.compile(
    r"^(?:高效合成|转化为|氧化加成|发生配位|反应中|合成|生成|得到|制得|采用|使用|同时|以及|其中|将|把|并|与|和|及|在|经|由)\s*"
)


def _extract_label_before(text: str, start_idx: int, fallback_idx: int) -> str:
    """Extract clean CJK/IUPAC compound label immediately preceding an annotation or bare SMILES."""
    window = text[max(0, start_idx - 38) : start_idx].rstrip(" \t")
    if not window:
        return f"Molecule {fallback_idx}"
    # Cut at hard punctuation or reaction operators first
    seg = _LABEL_DELIM_RE.split(window)[-1].strip()
    # If preceded by spaces + Chinese/English narrative prefix (e.g. '反应中，氯苯' or '90 min 机械球磨 氯苯' or 'with chlorobenzene')
    if " " in seg:
        parts = [p.strip() for p in seg.split() if p.strip()]
        if parts:
            # Keep compact trailing chemical name tokens
            candidate = parts[-1]
            if len(candidate) <= 2 and len(parts) >= 2 and re.match(r"^[A-Za-z0-9\-]+$", parts[-2]):
                candidate = f"{parts[-2]} {candidate}"
            seg = candidate
    for _ in range(3):
        cleaned = _LEADING_VERB_RE.sub("", seg).strip()
        if cleaned == seg:
            break
        seg = cleaned
    if not seg or len(seg) > 28:
        return f"Molecule {fallback_idx}"
    return seg


def _span_overlaps(span: Tuple[int, int], occupied: List[Tuple[int, int]]) -> bool:
    s, e = span
    return any(not (e <= os or s >= oe) for os, oe in occupied)


def extract_reaction_conditions(text: str) -> Tuple[str, str]:
    """Extract authentic catalysts, operating params, and yield from reaction text without fabrication."""
    raw = text or ""
    cats: List[str] = []
    for m in _CATALYST_TOKEN_RE.finditer(raw):
        tok = re.sub(r"\s+", " ", m.group(0)).strip()
        if tok.lower() not in {c.lower() for c in cats}:
            cats.append(tok)

    params: List[str] = []
    for m in _PARAM_TOKEN_RE.finditer(raw):
        tok = re.sub(r"\s+", " ", m.group(0)).strip()
        if tok.lower() not in {p.lower() for p in params}:
            params.append(tok)

    top_lines: List[str] = []
    if cats:
        top_lines.append(" · ".join(cats[:2]))
    if params:
        top_lines.append(", ".join(params[:3]))
    top_cond = "\n".join(top_lines)

    bottom_cond = ""
    ym = _YIELD_EXPLICIT_RE.search(raw) or _YIELD_BARE_RE.search(raw)
    if ym:
        y_val = re.sub(r"\s+", "", ym.group(1))
        has_zh = bool(re.search(r"[\u4e00-\u9fff]", raw))
        bottom_cond = f"收率 {y_val}" if has_zh else f"Yield: {y_val}"
    return top_cond, bottom_cond


def extract_reaction_compounds(text: str) -> List[Tuple[str, str, int]]:
    """Extract ordered (label, canonical_smiles, char_pos) from CJK/ASCII parens, SMILES:, drugs, and bare chunks."""
    raw = text or ""
    entries: List[Tuple[str, str, int]] = []
    seen_smiles: set[str] = set()
    occupied_spans: List[Tuple[int, int]] = []

    def _add_candidate(raw_smi: str, label: str, pos: int, span: Optional[Tuple[int, int]] = None) -> None:
        cand = re.sub(r"^(?:SMILES\s*[:：]\s*)", "", raw_smi.strip(), flags=re.IGNORECASE)
        cand = cand.strip(" \t\r\n.;,。；，")
        if not cand or not cand.isascii():
            return
        canon = canonicalize_smiles(cand)
        if not canon or canon in seen_smiles:
            return
        seen_smiles.add(canon)
        entries.append((label or f"Molecule {len(entries) + 1}", canon, pos))
        if span:
            occupied_spans.append(span)

    # Pass 1: Full-width Chinese parentheses `（...）` — inner half-width SMILES parens never collide
    for m in re.finditer(r"（([^（）]{2,400})）", raw):
        inner = m.group(1)
        clean_inner = re.sub(r"^(?:SMILES\s*[:：]\s*)", "", inner.strip(), flags=re.IGNORECASE).strip(" .;。；,，")
        if canonicalize_smiles(clean_inner):
            lbl = _extract_label_before(raw, m.start(), len(entries) + 1)
            _add_candidate(clean_inner, lbl, m.start(), (m.start(), m.end()))

    # Pass 2: Balanced half-width parentheses `(...)` preserving nested SMILES rings/branches
    depth = 0
    open_idx = -1
    in_fullwidth = False
    for idx, ch in enumerate(raw):
        if ch == "（":
            in_fullwidth = True
        elif ch == "）":
            in_fullwidth = False
        elif not in_fullwidth:
            if ch == "(":
                if depth == 0:
                    open_idx = idx
                depth += 1
            elif ch == ")" and depth > 0:
                depth -= 1
                if depth == 0 and open_idx >= 0:
                    span = (open_idx, idx + 1)
                    if not _span_overlaps(span, occupied_spans):
                        inner = raw[open_idx + 1 : idx]
                        clean_inner = re.sub(r"^(?:SMILES\s*[:：]\s*)", "", inner.strip(), flags=re.IGNORECASE).strip(" .;。；,，")
                        if canonicalize_smiles(clean_inner):
                            lbl = _extract_label_before(raw, open_idx, len(entries) + 1)
                            _add_candidate(clean_inner, lbl, open_idx, span)
                    open_idx = -1

    # Pass 3: Bare/Chinese-adjacent SMILES tokens and reaction equations (`>>`, `.`) outside matched spans
    for m in re.finditer(r"[A-Za-z0-9@+\-\[\]\(\)=#$./\\]{3,320}", raw):
        if _span_overlaps((m.start(), m.end()), occupied_spans):
            continue
        chunk = m.group(0)
        # Split reaction equations or mixtures cleanly into components
        sub_offset = 0
        for part in re.split(r"(?:>>|->|\.)", chunk):
            p_clean = part.strip(" .;,:+-")
            p_pos = m.start() + max(0, chunk.find(part, sub_offset))
            sub_offset += len(part)
            if len(p_clean) < 3:
                continue
            # Require structural SMILES syntax so words/catalysts like `Fe-N-C`, `Hz`, `min`, `CN` aren't parsed as SMILES
            if not re.search(r"(?:[1-9]|[=#\[\]\(\)]|[cnos])", p_clean):
                continue
            if re.fullmatch(r"(?:Fe|Co|Ni|Cu|Mn|Zn|Pd|Pt|Ir|Ru)-[A-Za-z0-9\-]+", p_clean, flags=re.IGNORECASE):
                continue
            canon = canonicalize_smiles(p_clean)
            if canon and canon not in seen_smiles:
                mol = None
                try:
                    from rdkit import Chem

                    mol = Chem.MolFromSmiles(canon)
                except Exception:
                    mol = None
                if mol is not None and mol.GetNumAtoms() >= 3:
                    lbl = _extract_label_before(raw, p_pos, len(entries) + 1)
                    _add_candidate(canon, lbl, p_pos, (p_pos, p_pos + len(part)))

    # Pass 4: Known Chinese/English drug names (if no explicit SMILES already added that structure)
    lowered = raw.lower()
    for nm, smi in extract_compounds_from_text(raw):
        canon = canonicalize_smiles(smi)
        if canon and canon not in seen_smiles:
            pos = lowered.find(nm.lower())
            entries.append((nm, canon, pos if pos >= 0 else len(raw) + len(entries)))

    entries.sort(key=lambda item: item[2])
    # Fallback: try PubChem lookup only for plausible standalone chemical names (never arbitrary English prose)
    if not entries:
        prose_stops = {
            "smiles", "yield", "with", "from", "catalyst", "reaction", "solvent",
            "hour", "hours", "pure", "prose", "without", "string", "text", "none", "test",
            "this", "that", "have", "into", "over", "under", "about", "after", "before",
            "using", "used", "only", "sample", "data", "figure", "scheme", "model",
        }
        chem_morph_re = re.compile(
            r"(?:^\d+-|-(?:yl|ol|one|ane|ene|yne|ate|ide|ine|ic)$|"
            r"(?:inib|statin|pril|sartan|olol|caine|cycline|mycin|zole|prazole|fenac|profen|"
            r"tidine|dine|pine|quin|benzene|toluene|phenol|aniline|amine|amide|boronic|nitrile|"
            r"furan|indole|pyrrole|morpholine|piperazine|piperidine|pyridine|pyrimidine|coumarin|"
            r"acid|chloride|bromide|iodide|fluoride|oxide|vir|mab|xaban|gliptin|gliflozin)$)",
            re.IGNORECASE,
        )
        segs = [s.strip() for s in re.split(r"(?:\+|->|→|>>|,|，|;|；|\n)+", raw) if s.strip()]
        is_name_list = bool(segs) and all(len(s.split()) <= 2 for s in segs) and len(raw.split()) <= 4
        pubchem_calls = 0
        for tok in re.findall(r"\b[A-Za-z][A-Za-z0-9\-]{3,36}\b", raw):
            low_tok = tok.lower()
            if low_tok in prose_stops:
                continue
            looks_chemical = bool(chem_morph_re.search(tok))
            if not looks_chemical and not (is_name_list and len(tok) >= 5):
                continue
            if pubchem_calls >= 3:
                break
            pubchem_calls += 1
            pub_smi = resolve_compound_smiles(tok, allow_pubchem=True, timeout=2.5)
            if pub_smi and pub_smi not in seen_smiles:
                seen_smiles.add(pub_smi)
                entries.append((tok, pub_smi, raw.lower().find(low_tok)))
                if len(entries) >= 3:
                    break
    return entries


def render_chemdraw_deterministic_bundle(
    *,
    output_dir: Path,
    version_no: int,
    text: str,
    title: str = "",
    palette_id: str = "editorial_cool",
    canvas_aspect: str = "16:9",
) -> Dict[str, Any]:
    """Deterministic model-free RDKit ACS 1996 chemical structure & reaction-scheme renderer."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    v_tag = f"v{version_no:02d}"
    pal = get_palette(palette_id)

    extracted = extract_reaction_compounds(text)
    if not extracted:
        raise ValueError(
            "NO_COMPOUNDS_FOUND: 未在输入中识别到有效 SMILES（支持中文全角括号 `名称（SMILES）`、半角括号或反应式 `>>`）或已知药物名称，请补充后生成。"
        )

    extracted = extracted[:4]
    compounds = [(nm, smi) for nm, smi, _ in extracted]
    positions = [pos for _, _, pos in extracted]

    sprites: List[Tuple[str, str, Path]] = []
    molecules: List[Dict[str, Any]] = []
    cdxml_path: Optional[Path] = None
    for idx, (nm, smi) in enumerate(compounds):
        sp_png = out_dir / f"{v_tag}_mol_{idx}.png"
        sp_svg = out_dir / f"{v_tag}_mol_{idx}.svg" if idx == 0 else None
        res = render_molecule(
            smiles=smi,
            output_png=sp_png,
            output_svg=sp_svg,
            palette_id=palette_id,
            fixed_bond_length_px=28,
            chem_style="acs1996",
            supersample=2,
        )
        sprites.append((nm, smi, res.png_path))
        props = compute_mol_properties(smi) or {"smiles": smi}
        molecules.append({"name": nm, **props})
        if idx == 0 and res.cdxml_path and res.cdxml_path.is_file():
            cdxml_path = res.cdxml_path

    w_in, h_in = (13.333, 6.4) if canvas_aspect == "16:9" else (11.2, 6.8)
    png_path = out_dir / f"chemdraw_{v_tag}.png"
    svg_path = out_dir / f"chemdraw_{v_tag}.svg"
    pdf_path = out_dir / f"chemdraw_{v_tag}.pdf"
    pptx_path = out_dir / f"chemdraw_{v_tag}.pptx"

    top_cond, bottom_cond = extract_reaction_conditions(text)
    n_c = len(sprites)

    # Detect canonical A + B -> C reaction flow
    is_abc_coupling = False
    if n_c == 3:
        seg01 = (text or "")[positions[0] : positions[1]] if positions[0] < positions[1] else ""
        seg12 = (text or "")[positions[1] : positions[2]] if positions[1] < positions[2] else ""
        has_plus_01 = bool(re.search(r"[+＋与和.]", seg01))
        has_arrow_12 = bool(re.search(r"(?:→|->|>>|生成|合成|得到|转化)", seg12))
        is_abc_coupling = has_plus_01 or has_arrow_12

    with MPL_LOCK:
        configure_matplotlib_cjk_fonts("Inter", "Noto Sans SC")
        fig, ax = plt.subplots(figsize=(w_in, h_in), dpi=300)
        fig.patch.set_facecolor("#FFFFFF")
        ax.set_facecolor("#FFFFFF")
        ax.set_xlim(0, w_in)
        ax.set_ylim(0, h_in)
        ax.set_aspect("equal")
        ax.axis("off")

        disp_title = (title or "ChemDraw ACS 1996 化学结构与反应式").strip()[:48]
        ax.text(0.5, h_in - 0.42, disp_title, ha="left", va="center", fontsize=15.0, fontweight="bold", color=pal.ink)
        ax.plot([0.5, w_in - 0.5], [h_in - 0.72, h_in - 0.72], color=pal.line, lw=1.0)

        cy = (h_in - 0.8) * 0.50 + 0.15
        if n_c == 1:
            xs = [w_in * 0.5]
            box_w = min(4.8, w_in * 0.5)
        elif n_c == 2:
            xs = [w_in * 0.27, w_in * 0.73]
            box_w = min(4.1, w_in * 0.31)
        elif is_abc_coupling and canvas_aspect == "16:9":
            xs = [2.15, 5.95, 11.10]
            box_w = 3.25
        else:
            xs = list(np.linspace(1.85, w_in - 1.85, n_c))
            box_w = min(3.4, (w_in - 1.6) / max(1, n_c) * 0.74)
        box_h = min(3.8, h_in - 1.8)

        for idx, ((nm, smi, sp_p), cx) in enumerate(zip(sprites, xs)):
            card = patches.FancyBboxPatch(
                (cx - box_w * 0.5, cy - box_h * 0.5),
                box_w,
                box_h,
                boxstyle="round,pad=0.02,rounding_size=0.16",
                facecolor="#FFFFFF",
                edgecolor=pal.s1 if (n_c > 1 and idx == n_c - 1) else pal.line,
                lw=1.6 if (n_c > 1 and idx == n_c - 1) else 1.1,
                zorder=2,
            )
            ax.add_patch(card)

            with Image.open(sp_p) as im:
                rgba = im.convert("RGBA")
                iw, ih = rgba.size
                arr = np.asarray(rgba)
            sc = min((box_w * 0.84) / max(1, iw), (box_h * 0.62) / max(1, ih))
            dw, dh = iw * sc, ih * sc
            ax.imshow(arr, extent=(cx - dw * 0.5, cx + dw * 0.5, (cy + 0.24) - dh * 0.5, (cy + 0.24) + dh * 0.5), aspect="equal", zorder=5)

            ax.text(cx, cy - box_h * 0.34, nm[:24], ha="center", va="center", fontsize=11.0, fontweight="bold", color=pal.ink, zorder=6)
            mol_meta = molecules[idx] if idx < len(molecules) else {}
            if mol_meta.get("mw") is not None and mol_meta.get("clogp") is not None:
                prop_line = f"{mol_meta.get('formula', '')} · MW {mol_meta['mw']:.1f} · cLogP {mol_meta['clogp']:.2f}"
                ax.text(cx, cy - box_h * 0.43, prop_line, ha="center", va="center", fontsize=7.6, color=pal.muted, zorder=6)
            else:
                ax.text(cx, cy - box_h * 0.43, smi[:34] + ("..." if len(smi) > 34 else ""), ha="center", va="center", fontsize=8.0, color=pal.muted, zorder=6)

            if idx < n_c - 1:
                nx = xs[idx + 1]
                mid_x = (cx + nx) * 0.5
                if is_abc_coupling and idx == 0:
                    ax.text(mid_x, cy + 0.10, "+", ha="center", va="center", fontsize=22.0, fontweight="bold", color=pal.ink, zorder=7)
                else:
                    ax.annotate(
                        "",
                        xy=(nx - box_w * 0.5 - 0.16, cy + 0.10),
                        xytext=(cx + box_w * 0.5 + 0.16, cy + 0.10),
                        arrowprops=dict(arrowstyle="-|>,head_width=0.28,head_length=0.40", lw=2.2, color=pal.s1),
                        zorder=6,
                    )
                    if idx == n_c - 2:
                        if top_cond:
                            ax.text(mid_x, cy + 0.30, top_cond, ha="center", va="bottom", fontsize=9.2, fontweight="bold", color=pal.s1, linespacing=1.35, zorder=7)
                        if bottom_cond:
                            ax.text(mid_x, cy - 0.14, bottom_cond, ha="center", va="top", fontsize=8.8, fontweight="bold", color=pal.ink, zorder=7)

        fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
        fig.savefig(str(png_path), dpi=300, facecolor="#FFFFFF")
        fig.savefig(str(svg_path), facecolor="#FFFFFF")
        fig.savefig(str(pdf_path), facecolor="#FFFFFF")
        plt.close(fig)

    legend_zh = f"图注：{disp_title}（基于 RDKit ACS 1996 固定键长构筑，含原生 .cdxml 结构工程）。"
    legend_en = f"Figure Legend. ACS 1996 chemical structures generated via RDKit ({', '.join(nm for nm, _, _ in sprites)})."

    sources: Dict[str, str] = {"svg": str(svg_path), "png": str(png_path), "pdf": str(pdf_path)}
    if cdxml_path and cdxml_path.is_file():
        sources["cdxml"] = str(cdxml_path)
    pptx_written = export_single_slide_pptx(
        image_path=png_path,
        output_pptx=pptx_path,
        title=disp_title,
        legend_zh=legend_zh,
        legend_en=legend_en,
    )
    if pptx_written and pptx_written.is_file():
        sources["pptx"] = str(pptx_written)

    with Image.open(png_path) as im:
        w_px, h_px = im.size

    return {
        "version_id": v_tag,
        "version_no": version_no,
        "mode": "chemdraw_local",
        "title": disp_title,
        "svg_path": str(svg_path),
        "png_path": str(png_path),
        "width": w_px,
        "height": h_px,
        "engine": "RDKit ChemDraw ACS 1996 (免模型离线精准输出)",
        "sources": sources,
        "compiled_prompt": "",
        "legend_zh": legend_zh,
        "legend_en": legend_en,
        "qa_notes": [f"已精准识别 {len(sprites)} 个化合物并生成原生 SVG / PDF / CDXML / PPTX。"],
        "molecules": molecules,
        "critic_score": None,
        "repaired": False,
        "created_at": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
    }
