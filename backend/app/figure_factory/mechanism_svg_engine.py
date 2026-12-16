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
from .chem_grounding import canonicalize_smiles, extract_compounds_from_text, resolve_compound_smiles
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

    named_smiles = re.findall(
        r"([A-Za-z0-9\-\(\)\u4e00-\u9fff]{2,20})\s*[（(]\s*SMILES[:：]\s*([A-Za-z0-9@+\-\[\]\(\)=#$./\\]+)\s*[）)]",
        text or "",
        flags=re.IGNORECASE,
    )
    compounds: List[Tuple[str, str]] = []
    seen_s: set[str] = set()
    for nm, sm in named_smiles:
        canon = canonicalize_smiles(sm)
        if canon and canon not in seen_s:
            seen_s.add(canon)
            clean_nm = re.sub(r"^(?:同时|以及|其中|采用|使用|并|与|在|将)\s*", "", nm.strip()) or nm.strip()
            compounds.append((clean_nm, canon))

    for nm, sm in extract_compounds_from_text(text):
        canon = canonicalize_smiles(sm)
        if canon and canon not in seen_s:
            seen_s.add(canon)
            compounds.append((nm, canon))

    # Also allow pure standalone SMILES or reaction scheme pasted directly (e.g. `COc1ccc(Br)cc1.C1COCCN1>>COc1ccc(N2CCOCC2)cc1`)
    if not compounds:
        for tok in re.split(r"(?:>>|->|[\s,;，；\n\.]+)", (text or "").strip()):
            tok = tok.strip()
            if not tok or not any(ch in tok for ch in ("c", "C", "N", "O", "S", "P", "F", "Cl", "Br", "I", "(", "=")):
                continue
            canon = canonicalize_smiles(tok)
            if canon and canon not in seen_s:
                seen_s.add(canon)
                compounds.append((f"Molecule {len(compounds) + 1}", canon))

    if not compounds:
        raise ValueError(
            "NO_COMPOUNDS_FOUND: 未在输入中识别到药物名称（如 Sotorasib / Osimertinib / 吗啉）或有效 SMILES 字符串，请补充后生成。"
        )

    compounds = compounds[:3]
    sprites: List[Tuple[str, str, Path]] = []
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
        if idx == 0 and res.cdxml_path and res.cdxml_path.is_file():
            cdxml_path = res.cdxml_path

    w_in, h_in = (13.333, 6.4) if canvas_aspect == "16:9" else (11.2, 6.8)
    png_path = out_dir / f"chemdraw_{v_tag}.png"
    svg_path = out_dir / f"chemdraw_{v_tag}.svg"
    pdf_path = out_dir / f"chemdraw_{v_tag}.pdf"
    pptx_path = out_dir / f"chemdraw_{v_tag}.pptx"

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

        n_c = len(sprites)
        xs = [w_in * 0.5] if n_c == 1 else list(np.linspace(2.2, w_in - 2.2, n_c))
        box_w = min(4.8, (w_in - 1.6) / max(1, n_c) * 0.80)
        box_h = min(3.8, h_in - 1.8)
        cy = (h_in - 0.8) * 0.50 + 0.15

        # Extract condition hints like temperature, light wavelength, or yield if present
        cond_match = re.findall(r"(450\s*nm|蓝光|Ni\([0IV]+\)|Pd\([0IV]+\)|r\.t\.|室温|\d+\s*°C|\d+%)", text or "", flags=re.I)
        cond_top = " / ".join(dict.fromkeys(cond_match[:2])) if cond_match else "Cat. / Reagents"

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
            sc = min((box_w * 0.84) / max(1, iw), (box_h * 0.64) / max(1, ih))
            dw, dh = iw * sc, ih * sc
            ax.imshow(arr, extent=(cx - dw * 0.5, cx + dw * 0.5, (cy + 0.22) - dh * 0.5, (cy + 0.22) + dh * 0.5), aspect="equal", zorder=5)

            ax.text(cx, cy - box_h * 0.34, nm[:24], ha="center", va="center", fontsize=11.0, fontweight="bold", color=pal.ink, zorder=6)
            ax.text(cx, cy - box_h * 0.43, smi[:34] + ("..." if len(smi) > 34 else ""), ha="center", va="center", fontsize=8.0, color=pal.muted, zorder=6)

            if idx < n_c - 1:
                nx = xs[idx + 1]
                ax.annotate(
                    "",
                    xy=(nx - box_w * 0.5 - 0.14, cy + 0.1),
                    xytext=(cx + box_w * 0.5 + 0.14, cy + 0.1),
                    arrowprops=dict(arrowstyle="-|>,head_width=0.28,head_length=0.40", lw=2.2, color=pal.s1),
                    zorder=6,
                )
                ax.text((cx + nx) * 0.5, cy + 0.30, cond_top, ha="center", va="bottom", fontsize=9.0, fontweight="bold", color=pal.s1, zorder=7)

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
        "critic_score": None,
        "repaired": False,
        "created_at": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
    }
