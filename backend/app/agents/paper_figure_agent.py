"""Paper-to-Figure Agent — Skill-driven Publication Figure Generator from Papers & Manuscripts."""

from __future__ import annotations

from dataclasses import replace
import json
import re
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image

from ..disciplines import get_discipline, resolve_discipline
from ..figure_factory.chemdraw_engine import render_molecule
from ..figure_factory.chem_grounding import extract_compounds_from_text
from ..figure_factory.cylview3d_engine import render_cylview3d
from ..figure_factory.origin_engine import export_plot_data_csv, render_origin_plot
from ..figure_factory.palettes import get_palette
from ..figure_factory.sci3d_art_engine import compile_sci3d_prompt, generate_sci3d_candidates
from ..figure_factory.vector_mech import render_vector_mechanism
from ..providers.llm_image_provider import ModelProvider
from .doc_parser import ParsedDocument

_SKILL_PATH = Path(__file__).resolve().parents[1] / "skills" / "paper_to_figure_skill.md"

PAPER_FIGURE_PRESETS: List[Dict[str, str]] = [
    {
        "id": "mechanism_cycle",
        "name": "协同催化 / 信号通路机理图",
        "tag": "Nature / BioRender 矢量风",
        "desc": "根据论文反应过程或生物通路自动构筑双环机理/通路节点与核心中间体图。",
    },
    {
        "id": "dual_metric_chart",
        "name": "600 DPI 定量对照 / 双联统计图",
        "tag": "OriginPro 发表级",
        "desc": "提炼论文表格与关键数据生成 600 DPI 双栏/对照图，附带 .csv 可编辑工程数据。",
    },
    {
        "id": "energy_kinetics",
        "name": "能垒台阶与动力学演化曲线",
        "tag": "DFT / KIE 曲线",
        "desc": "自动抽取 ΔG、反应时间与转化率数据，绘制平滑样条曲线与活化能台阶对比。",
    },
    {
        "id": "gap_positioning",
        "name": "研究空白与四象限靶心定位图",
        "tag": "开题 / 文献综述利器",
        "desc": "对照前人文献策略与本课题差异优势，清晰锚定未解决科学空白点。",
    },
    {
        "id": "tech_roadmap",
        "name": "四阶段研究技术路线全图",
        "tag": "开题 / 标书首选",
        "desc": "梳理背景立项、关键筛选、机理表征与工程放大四步递进技术闭环。",
    },
    {
        "id": "graphical_abstract_ai",
        "name": "顶刊 3D / Graphical Abstract 摘要图",
        "tag": "C4D Octane / AI 生图",
        "desc": "结合论文体系编译顶刊 3D 剖切/微界面图形摘要，接入云端生图模型直出高清素材。",
    },
]

_PRESET_IDS = {p["id"] for p in PAPER_FIGURE_PRESETS}


def load_paper_to_figure_skill() -> str:
    """Load the Skill Markdown guiding Paper -> Publication Figure synthesis."""
    try:
        if _SKILL_PATH.is_file():
            txt = _SKILL_PATH.read_text(encoding="utf-8").strip()
            if txt:
                return txt
    except OSError:
        pass
    return (
        "你是顶刊科研论文插图架构师。请严格忠实于上传论文与文本中的科学机制与真实定量数据，"
        "结合用户选定的期刊配色在纯白 #FFFFFF 画布生成发表级科研素材图。"
    )


def _extract_numeric_series_from_text(text: str, parsed_doc: Optional[ParsedDocument] = None) -> Optional[Dict[str, Any]]:
    """Extract genuine numeric table or label-value pairs from a paper without fabricating data."""
    if parsed_doc:
        for sec in parsed_doc.sections:
            for tbl in sec.tables:
                if len(tbl.headers) >= 2 and len(tbl.rows) >= 2:
                    cats: List[str] = []
                    vals: List[float] = []
                    for r in tbl.rows[:6]:
                        if len(r) < 2:
                            continue
                        m = re.search(r"(-?\d+(?:\.\d+)?)", str(r[1]))
                        if m:
                            cats.append(str(r[0]).strip()[:16])
                            vals.append(float(m.group(1)))
                    if len(vals) >= 2:
                        return {
                            "categories": cats,
                            "labels": cats,
                            "values": vals,
                            "ylabel": str(tbl.headers[1]).strip()[:24] or "Measured Value",
                            "xlabel": str(tbl.headers[1]).strip()[:24] or "Measured Value",
                            "title": f"{tbl.headers[0]} vs. {tbl.headers[1]}"[:36],
                        }

    # Parse key=value / key:value metrics cleanly without capturing preceding prose fragments
    matches = re.findall(
        r"(?:^|[,;\n:]\s*)([A-Za-z][A-Za-z0-9\-_/+]{1,18}|[\u4e00-\u9fff]{2,8})\s*[:：=≈]\s*(-?\d+(?:\.\d+)?)\s*(%|h-1|h|min|nM|μM|kcal/mol|g/g)?",
        text or "",
        flags=re.MULTILINE,
    )
    if len(matches) < 2:
        matches = re.findall(
            r"([A-Za-z][A-Za-z0-9\-_/+]{1,16}|[\u4e00-\u9fff]{2,8})[:：\s=≈]+(-?\d+(?:\.\d+)?)\s*(%|h-1|h|min|nM|μM|kcal/mol|g/g)?",
            text or "",
        )
    seen: set[str] = set()
    cats2: List[str] = []
    vals2: List[float] = []
    unit_lbl = "Value (%)"
    for raw_k, raw_v, unit in matches:
        k = re.sub(r"\s+", " ", raw_k).strip(" ·,:;()[]")
        if not k or k.lower() in seen or len(k) < 2:
            continue
        try:
            fv = float(raw_v)
        except ValueError:
            continue
        seen.add(k.lower())
        cats2.append(k[:14])
        vals2.append(fv)
        if unit and unit_lbl == "Value (%)":
            unit_lbl = f"Metric ({unit})"
        if len(cats2) >= 6:
            break
    if len(cats2) >= 2:
        return {"categories": cats2, "labels": cats2, "values": vals2, "ylabel": unit_lbl, "xlabel": unit_lbl}
    return None


def _build_external_prompt_blueprint(
    *,
    paper_title: str,
    figure_type: str,
    palette_id: str,
    discipline: str,
    summary_text: str,
    steps: List[str],
    custom_instruction: str = "",
) -> str:
    pal = get_palette(palette_id)
    disc_prof = get_discipline(discipline)
    preset_info = next((p for p in PAPER_FIGURE_PRESETS if p["id"] == figure_type), PAPER_FIGURE_PRESETS[0])
    step_str = " -> ".join(steps[:5]) if steps else "Substrate Activation -> Intermediate Transition -> Target Product"
    return (
        f"Create a publication-grade {disc_prof.name} scientific schematic for top-tier journal submission "
        f"(style: Nature / Science / Cell Press / BioRender-inspired crisp vector-3D hybrid, ZERO watermark).\n"
        f"Figure Type: {preset_info['name']} ({figure_type})\n"
        f"Topic: {paper_title}\n"
        f"Scientific Context: {summary_text[:240]}\n"
        f"Causal Flow / Structure: {step_str}\n"
        f"Canvas & Palette: Pure solid #FFFFFF white background; locked strictly to {pal.name} ({pal.s1}, {pal.s2}, {pal.s3}, accent {pal.alert}); "
        f"materials: {pal.material_prompt_terms}.\n"
        f"Typography & Clarity: ultra-high-resolution, crisp uniform strokes, generous whitespace, legible >=14pt sans-serif styling"
        + (f"\nUser Custom Refinement: {custom_instruction.strip()}" if custom_instruction.strip() else "")
        + "\nNegative: cluttered text boxes, muddy dark drop shadows, low-res blur, photorealistic stock photo look, fake tiny unreadable glyphs."
    )


class PaperFigureAgent:
    """Extracts structured figure blueprints from papers & renders publication-grade PNG + source bundles."""

    def __init__(self, provider: Optional[ModelProvider] = None) -> None:
        self.provider = provider or ModelProvider()

    def _llm_analyze_paper(
        self,
        text: str,
        paper_title: str,
        figure_type: str,
        palette_id: str,
        discipline: str,
        custom_instruction: str,
    ) -> Optional[Dict[str, Any]]:
        if self.provider.active_text_backend() == "local":
            return None
        skill_doc = load_paper_to_figure_skill()
        pal = get_palette(palette_id)
        sys_prompt = (
            f"{skill_doc}\n\n"
            f"锁定配色：{pal.name} ({pal.s1}, {pal.s2}, {pal.s3}, alert={pal.alert})。\n"
            f"用户首选生图类型：{figure_type}；学科：{discipline}。\n"
            "请严格输出合法 JSON，包含 paper_title, detected_discipline, figure_title, caption, "
            "smiles_list, quantitative_data, mechanism_steps, ai_visual_prompt。"
        )
        usr_prompt = (
            f"论文标题：{paper_title}\n"
            f"附加定制要求：{custom_instruction or '无'}\n"
            f"论文文本摘录：\n{(text or '')[:6000]}"
        )
        return self.provider.generate_json(sys_prompt, usr_prompt, timeout=45.0)

    def generate_from_paper(
        self,
        *,
        output_dir: Path,
        paper_title: str = "",
        raw_text: str = "",
        parsed_doc: Optional[ParsedDocument] = None,
        figure_type: str = "mechanism_cycle",
        palette_id: str = "lancet",
        discipline: str = "auto",
        custom_instruction: str = "",
        use_ai_image: bool = False,
    ) -> Dict[str, Any]:
        out_dir = Path(output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

        full_text = (raw_text or "").strip()
        if parsed_doc and parsed_doc.raw_text:
            full_text = f"{parsed_doc.raw_text}\n{full_text}".strip()
        inferred_title = (paper_title or (parsed_doc.title if parsed_doc else "") or "Scientific Mechanism & Quantitative Analysis").strip()

        resolved_disc = resolve_discipline(discipline, text=full_text, title=inferred_title).value
        disc_prof = get_discipline(resolved_disc)
        req_type = figure_type if figure_type in _PRESET_IDS else "mechanism_cycle"

        llm_plan = self._llm_analyze_paper(full_text, inferred_title, req_type, palette_id, resolved_disc, custom_instruction)
        engine_used = "local_paper_figure" if llm_plan is None else f"llm_{self.provider.active_text_backend()}"

        quant_data = _extract_numeric_series_from_text(full_text, parsed_doc)
        if llm_plan and isinstance(llm_plan.get("quantitative_data"), dict):
            qd = llm_plan["quantitative_data"]
            if isinstance(qd.get("categories"), list) and len(qd.get("categories", [])) >= 2:
                quant_data = qd

        compounds = extract_compounds_from_text(full_text)[:4]
        if llm_plan and isinstance(llm_plan.get("smiles_list"), list):
            for sm in llm_plan["smiles_list"]:
                if isinstance(sm, str) and sm.strip():
                    compounds.insert(0, ("Target Molecule", sm.strip()))

        raw_steps: List[str] = []
        if llm_plan and isinstance(llm_plan.get("mechanism_steps"), list):
            raw_steps = [str(s).strip()[:28] for s in llm_plan["mechanism_steps"] if str(s).strip()][:5]
        if not raw_steps and parsed_doc:
            raw_steps = [sec.heading.strip()[:24] for sec in parsed_doc.sections if sec.heading.strip()][:4]
        if not raw_steps:
            raw_steps = ["前驱体与底物活化", "中间体协同演化", "目标产物构筑", "多维表征与闭环"]

        summary_snippet = (
            str(llm_plan.get("caption") or "").strip()
            if llm_plan
            else re.sub(r"\s+", " ", full_text)[:220] or inferred_title
        )
        ai_prompt_blueprint = (
            str(llm_plan.get("ai_visual_prompt") or "").strip()
            if (llm_plan and llm_plan.get("ai_visual_prompt"))
            else _build_external_prompt_blueprint(
                paper_title=inferred_title,
                figure_type=req_type,
                palette_id=palette_id,
                discipline=resolved_disc,
                summary_text=summary_snippet,
                steps=raw_steps,
                custom_instruction=custom_instruction,
            )
        )

        generated: List[Dict[str, Any]] = []

        def _register_fig(
            *,
            fig_id: str,
            preset_id: str,
            title: str,
            caption: str,
            png_p: Path,
            engine_lbl: str,
            sources: Optional[Dict[str, str]] = None,
            prompt_text: Optional[str] = None,
        ) -> None:
            w, h = 1200, 720
            if png_p.is_file():
                with Image.open(png_p) as im:
                    w, h = im.size
            generated.append(
                {
                    "figure_id": fig_id,
                    "figure_type": preset_id,
                    "title": title,
                    "caption": caption,
                    "engine": engine_lbl,
                    "png_path": str(png_p),
                    "width": w,
                    "height": h,
                    "sources": sources or {},
                    "prompt_blueprint": prompt_text or ai_prompt_blueprint,
                }
            )

        # Figure 1: Primary Requested Publication Figure
        fig1_png = out_dir / "fig_01_primary.png"
        if req_type in ("dual_metric_chart", "energy_kinetics"):
            preset_name = (
                "dft_energy_profile"
                if (req_type == "energy_kinetics" and resolved_disc in ("chem_pharma", "materials_energy"))
                else ("kinetics_spline" if req_type == "energy_kinetics" else (disc_prof.recommended_origin_presets[0] if disc_prof.recommended_origin_presets else "nature_grouped_bar"))
            )
            plot_payload = dict(quant_data or {})
            if req_type == "dual_metric_chart" and quant_data:
                preset_name = "nature_horizontal_ranked"
            render_origin_plot(
                preset=preset_name,
                output_png=fig1_png,
                palette_id=palette_id,
                box_width_in=7.6,
                box_height_in=4.6,
                plot_data=plot_payload,
                dpi=600,
            )
            csv_p = export_plot_data_csv(plot_payload, fig1_png.with_suffix(".csv"))
            _register_fig(
                fig_id="fig_01",
                preset_id=req_type,
                title=f"Fig. 1  {llm_plan.get('figure_title') if llm_plan else inferred_title[:28]}",
                caption=summary_snippet[:90],
                png_p=fig1_png,
                engine_lbl="OriginPro 600 DPI",
                sources={"csv": str(csv_p)} if csv_p else {},
            )
        elif req_type == "graphical_abstract_ai":
            img_provider = self.provider if use_ai_image else ModelProvider(replace(self.provider.settings, figure_provider_mode="local"))
            arch = "A07" if resolved_disc == "materials_energy" else ("A08" if resolved_disc == "cs_engineering" else "A01")
            compiled_prompt, pairs = generate_sci3d_candidates(
                archetype=arch,
                render_mode="c4d_octane_cutaway",
                palette_id=palette_id,
                output_dir=out_dir / "sci3d",
                asset_id="ga_hero",
                scene_description=summary_snippet[:240] + (f". {custom_instruction}" if custom_instruction else ""),
                best_of_n=1,
                alpha_matting=True,
                provider=img_provider,
            )
            if pairs:
                fig1_png.write_bytes(Path(pairs[0][0]).read_bytes())
            _register_fig(
                fig_id="fig_01",
                preset_id="graphical_abstract_ai",
                title=f"Fig. 1  Graphical Abstract · {inferred_title[:24]}",
                caption=summary_snippet[:90],
                png_p=fig1_png,
                engine_lbl=f"AI 3D ({img_provider.active_image_backend()})" if img_provider.active_image_backend() != "local" else "C4D Studio 3D",
                prompt_text=f"{compiled_prompt}\n\n---\n{ai_prompt_blueprint}",
            )
        else:
            # mechanism_cycle | gap_positioning | tech_roadmap
            if req_type == "gap_positioning":
                mech_mode = "gap_quadrant"
            elif req_type == "tech_roadmap":
                mech_mode = "roadmap_4stage"
            else:
                mech_mode = disc_prof.recommended_mech_modes[0] if disc_prof.recommended_mech_modes else "dual_cycle"
            mech_payload = {
                "center_title": inferred_title[:22],
                "steps": raw_steps,
                "smiles": compounds[0][1] if compounds else "",
            }
            render_vector_mechanism(
                mech_mode=mech_mode,
                output_png=fig1_png,
                palette_id=palette_id,
                mech_data=mech_payload,
                box_width_in=7.8,
                box_height_in=4.7,
                dpi=300,
            )
            _register_fig(
                fig_id="fig_01",
                preset_id=req_type,
                title=f"Fig. 1  {(llm_plan or {}).get('figure_title') or inferred_title[:26]}",
                caption=summary_snippet[:90],
                png_p=fig1_png,
                engine_lbl="Vector Mechanism 300 DPI",
            )

        # Figure 2: Companion High-Value Asset (Quantitative 600 DPI Data Plot OR Gap/Roadmap)
        fig2_png = out_dir / "fig_02_companion.png"
        if req_type not in ("dual_metric_chart", "energy_kinetics") and (quant_data or len(full_text) > 40):
            comp_preset = disc_prof.recommended_origin_presets[0] if disc_prof.recommended_origin_presets else "nature_grouped_bar"
            comp_payload = dict(quant_data or {})
            if quant_data:
                comp_preset = "nature_horizontal_ranked"
            render_origin_plot(
                preset=comp_preset,
                output_png=fig2_png,
                palette_id=palette_id,
                box_width_in=7.4,
                box_height_in=4.5,
                plot_data=comp_payload,
                dpi=600,
            )
            csv_p2 = export_plot_data_csv(comp_payload, fig2_png.with_suffix(".csv"))
            _register_fig(
                fig_id="fig_02",
                preset_id="dual_metric_chart",
                title="Fig. 2  定量实证与关键性能对标图",
                caption="基于原文实验数据自动绘制的 600 DPI 出版级定量统计图。",
                png_p=fig2_png,
                engine_lbl="OriginPro 600 DPI",
                sources={"csv": str(csv_p2)} if csv_p2 else {},
            )
        else:
            comp_mode = "gap_quadrant" if req_type != "gap_positioning" else "roadmap_4stage"
            render_vector_mechanism(
                mech_mode=comp_mode,
                output_png=fig2_png,
                palette_id=palette_id,
                mech_data={"steps": raw_steps, "center_title": inferred_title[:20]},
                box_width_in=7.6,
                box_height_in=4.6,
                dpi=300,
            )
            _register_fig(
                fig_id="fig_02",
                preset_id="gap_positioning" if comp_mode == "gap_quadrant" else "tech_roadmap",
                title="Fig. 2  研究空白定位与技术闭环图",
                caption="结合前人对照边界与本课题创新维度生成的可视化战略示意图。",
                png_p=fig2_png,
                engine_lbl="Vector Mechanism 300 DPI",
            )

        # Figure 3 (When Chemistry/Pharma & molecule detected or chem_pharma): 2D ChemDraw + 3D CYLview PBR
        if compounds and disc_prof.supports_molecules:
            mol_name, mol_smi = compounds[0]
            fig3_png = out_dir / "fig_03_mol2d.png"
            mol_res = render_molecule(
                smiles=mol_smi,
                output_png=fig3_png,
                output_svg=out_dir / "fig_03_mol2d.svg",
                palette_id=palette_id,
                fixed_bond_length_px=28,
                chem_style="shaded_scaffold",
            )
            _register_fig(
                fig_id="fig_03",
                preset_id="mechanism_cycle",
                title=f"Fig. 3  核心分子二维结构 · {mol_name}",
                caption=f"SMILES: {mol_smi} · 附带可编辑 SVG 与 ChemDraw CDXML 工程源码。",
                png_p=fig3_png,
                engine_lbl="ChemDraw Vector",
                sources={k: str(v) for k, v in (("svg", mol_res.svg_path), ("cdxml", mol_res.cdxml_path)) if v},
            )

            fig4_png = out_dir / "fig_04_mol3d.png"
            res3d = render_cylview3d(
                smiles=mol_smi,
                output_png=fig4_png,
                palette_id=palette_id,
                style_3d="ball_stick",
            )
            _register_fig(
                fig_id="fig_04",
                preset_id="graphical_abstract_ai",
                title=f"Fig. 4  核心分子 3D PBR 立体构象 · {mol_name}",
                caption="3D PBR 光照球棍构象渲染（附带标准 SDF 三维坐标文件）。",
                png_p=fig4_png,
                engine_lbl="CYLview 3D PBR",
                sources={"sdf": str(res3d.sdf_path)} if res3d.sdf_path else {},
            )

        manifest = {
            "session_id": out_dir.name,
            "paper_title": inferred_title,
            "detected_discipline": resolved_disc,
            "discipline_name": disc_prof.name,
            "palette_id": palette_id,
            "figure_type": req_type,
            "engine_used": engine_used,
            "prompt_blueprint": ai_prompt_blueprint,
            "figures": generated,
        }
        (out_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        return manifest
