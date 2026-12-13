"""LLM & Deterministic Scientific Figure Router -> ChemDraw 2D + Studio PBR 3D + OriginPro."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from rdkit import Chem

from ..figure_factory.palettes import get_palette
from ..figure_factory.chem_grounding import (
    extract_compounds_from_text,
    resolve_compound_smiles,
)
from ..figure_factory.chemdraw_engine import render_molecule
from ..figure_factory.cylview3d_engine import render_cylview3d
from ..figure_factory.origin_engine import render_origin_plot
from ..providers.llm_image_provider import ModelProvider

_VALID_CHEM_STYLES = frozenset(
    {"acs1996", "nature_burgundy", "shaded_scaffold", "jacs_terracotta", "reactive_spot", "minimal_mono"}
)
_VALID_3D_STYLES = frozenset(
    {"ball_stick", "stick_clean", "spacefill_cpk", "pymol_neon_green", "metallic_studio"}
)
_VALID_ORIGIN_PRESETS = frozenset(
    {
        "nature_grouped_bar",
        "paired_gain_bar",
        "kinetics_spline",
        "nature_step_drop_zoom",
        "nature_horizontal_ranked",
        "origin_bar_swarm_stat",
        "origin_dual_y_axis",
        "origin_violin_box",
        "origin_dose_response",
        "bio_volcano_plot",
        "cs_ablation_bar",
    }
)

_NUM_MEAS_RE = re.compile(
    r"([A-Za-z0-9\-\+\(\)]{2,24})\s*(?:[:=]|IC50|EC50|Ki)?\s*[:=]?\s*(\d+(?:\.\d+)?)\s*(nM|uM|μM|%|mg/kg|h|mV)?",
    re.IGNORECASE,
)


def _safe_slug(raw: str, idx: int) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_]+", "_", raw).strip("_").lower()
    return f"{idx:02d}_{cleaned[:24]}" if cleaned else f"{idx:02d}_item"


def _extract_deterministic_charts(text: str) -> List[Dict[str, Any]]:
    """Extract quantitative table or label=value measurements cleanly without inventing numbers."""
    lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
    # 1) Markdown / pipe-delimited or tab-delimited numeric table
    pipe_rows = [
        [c.strip() for c in ln.strip("|").split("|")]
        for ln in lines
        if "|" in ln and not set(ln.replace("|", "").replace("-", "").replace(":", "").strip()) == set()
    ]
    if len(pipe_rows) >= 2:
        headers = pipe_rows[0]
        body = pipe_rows[1:]
        num_cols: List[int] = []
        for ci in range(1, len(headers)):
            parsed_vals: List[float] = []
            for r in body:
                if ci < len(r):
                    m = re.search(r"-?\d+(?:\.\d+)?", r[ci])
                    if m:
                        parsed_vals.append(float(m.group(0)))
            if len(parsed_vals) == len(body) and parsed_vals:
                num_cols.append(ci)
        if num_cols:
            cats = [r[0][:18] for r in body[:8]]
            series = []
            for ci in num_cols[:4]:
                vals = []
                for r in body[:8]:
                    m = re.search(r"-?\d+(?:\.\d+)?", r[ci])
                    vals.append(float(m.group(0)) if m else 0.0)
                series.append({"name": headers[ci][:20], "values": vals})
            return [
                {
                    "title": f"{headers[0]} Quantitative Comparison"[:40],
                    "preset": "nature_grouped_bar",
                    "ylabel": headers[num_cols[0]][:20],
                    "categories": cats,
                    "series": series,
                    "p_value": "",
                }
            ]

    # 2) Key-value numeric pairs (e.g., "XS-14 IC50 = 18.4 nM", "Ctrl: 82.5%")
    cats_kv: List[str] = []
    vals_kv: List[float] = []
    unit_hint = "Value"
    for m in _NUM_MEAS_RE.finditer(text or ""):
        lbl, num_s, unit = m.group(1), m.group(2), m.group(3)
        if not unit and not any(k in lbl.lower() for k in ("ctrl", "wt", "ko", "xs", "cpd", "group", "ic50", "ec50", "ki")):
            continue
        if lbl.upper() in {"IC50", "EC50", "KM", "P", "PH", "ATP", "SCFA"} and not unit:
            continue
        try:
            v = float(num_s)
        except ValueError:
            continue
        if lbl not in cats_kv:
            cats_kv.append(lbl[:16])
            vals_kv.append(v)
            if unit:
                unit_hint = f"Activity ({unit})"
        if len(cats_kv) >= 6:
            break
    if len(cats_kv) >= 2:
        return [
            {
                "title": "Quantitative Assay Summary",
                "preset": "nature_grouped_bar",
                "ylabel": unit_hint,
                "categories": cats_kv,
                "series": [{"name": "Measured", "values": vals_kv}],
                "p_value": "",
            }
        ]
    return []


def _extract_plan_with_llm(provider: ModelProvider, text: str) -> Optional[Dict[str, Any]]:
    sys_prompt = (
        "You are a computational chemistry and scientific visualization router. "
        "Extract ONLY explicitly stated molecules (name or SMILES) and explicitly stated quantitative tables/data from the user text. "
        "Return strict JSON: "
        '{"molecules": [{"name": str, "smiles": str, "chem_style": "acs1996"|"nature_burgundy"|"shaded_scaffold", '
        '"render_3d": bool, "style_3d": "ball_stick"|"stick_clean"|"metallic_studio"}], '
        '"charts": [{"title": str, "preset": "nature_grouped_bar"|"paired_gain_bar"|"kinetics_spline"|"origin_dose_response"|"nature_horizontal_ranked", '
        '"ylabel": str, "categories": [str], "series": [{"name": str, "values": [float]}], "p_value": str}]}. '
        "NEVER fabricate numerical measurements that are not present in the input text."
    )
    return provider.generate_json(sys_prompt, f"Text:\n{(text or '')[:8000]}", timeout=35.0)


def route_scientific_figures_from_text(
    text: str,
    output_dir: Path | str,
    *,
    palette_id: str = "lancet",
    provider: Optional[ModelProvider] = None,
    theme_colors: Optional[Sequence[str]] = None,
    allow_pubchem: bool = False,
) -> Dict[str, Any]:
    """Route scientific text via LLM (with deterministic fallback) to ChemDraw 2D, CylView 3D, and OriginPro."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    pal = get_palette(palette_id)
    pal_roles = pal.slide_roles()
    locked_colors = [c for c in (theme_colors or pal_roles.get("accents") or []) if isinstance(c, str) and c.startswith("#")]

    used_llm = False
    backend = provider.active_text_backend() if provider is not None else "none"
    warnings: List[str] = []
    mol_candidates: List[Dict[str, Any]] = []
    chart_candidates: List[Dict[str, Any]] = []

    if provider is not None and backend != "none":
        llm_res = _extract_plan_with_llm(provider, text)
        if isinstance(llm_res, dict):
            used_llm = True
            if isinstance(llm_res.get("molecules"), list):
                mol_candidates.extend(m for m in llm_res["molecules"] if isinstance(m, dict))
            if isinstance(llm_res.get("charts"), list):
                chart_candidates.extend(c for c in llm_res["charts"] if isinstance(c, dict))

    # Deterministic fallback / merger for molecules & numeric tables
    seen_queries = {str(m.get("smiles") or m.get("name") or "").strip().lower() for m in mol_candidates}
    for label, smi in extract_compounds_from_text(text or ""):
        if smi.lower() not in seen_queries and label.lower() not in seen_queries:
            mol_candidates.append(
                {
                    "name": label,
                    "smiles": smi,
                    "chem_style": "acs1996",
                    "render_3d": len(mol_candidates) == 0,
                    "style_3d": "ball_stick",
                }
            )
            seen_queries.add(smi.lower())

    if not chart_candidates:
        chart_candidates = _extract_deterministic_charts(text or "")

    figures: List[Dict[str, Any]] = []
    seen_canon_smiles: set[str] = set()

    for idx, mc in enumerate(mol_candidates[:4], start=1):
        name = str(mc.get("name") or f"Compound_{idx}").strip()
        raw_smi = str(mc.get("smiles") or name).strip()
        resolved = resolve_compound_smiles(raw_smi, allow_pubchem=allow_pubchem) or (
            resolve_compound_smiles(name, allow_pubchem=allow_pubchem) if name != raw_smi else None
        )
        mol = Chem.MolFromSmiles(resolved) if resolved else None
        if not resolved or mol is None:
            warnings.append(f"Dropped invalid SMILES/compound candidate: {name or raw_smi}")
            continue
        canon = Chem.MolToSmiles(mol, isomericSmiles=True)
        if canon in seen_canon_smiles:
            continue
        seen_canon_smiles.add(canon)

        chem_style = str(mc.get("chem_style") or "acs1996").strip().lower()
        if chem_style not in _VALID_CHEM_STYLES:
            chem_style = "acs1996"
        slug = _safe_slug(name, idx)

        png_2d = out_dir / f"chemdraw_{slug}.png"
        svg_2d = out_dir / f"chemdraw_{slug}.svg"
        res_2d = render_molecule(
            canon,
            output_png=png_2d,
            output_svg=svg_2d,
            palette_id=palette_id,
            chem_style=chem_style,
            highlight_rings=True,
        )
        figures.append(
            {
                "kind": "chemdraw_2d",
                "label": f"{name} (ACS-1996 2D)",
                "smiles": canon,
                "preset": chem_style,
                "png_path": str(res_2d.png_path),
                "svg_path": str(res_2d.svg_path) if res_2d.svg_path else None,
                "cdxml_path": str(res_2d.cdxml_path) if res_2d.cdxml_path else None,
                "sdf_path": None,
                "validated": True,
            }
        )

        render_3d = mc.get("render_3d", len(seen_canon_smiles) == 1)
        if bool(render_3d):
            style_3d = str(mc.get("style_3d") or "ball_stick").strip().lower()
            if style_3d not in _VALID_3D_STYLES:
                style_3d = "ball_stick"
            png_3d = out_dir / f"cylview3d_{slug}.png"
            res_3d = render_cylview3d(
                canon,
                output_png=png_3d,
                palette_id=palette_id,
                style_3d=style_3d,
            )
            figures.append(
                {
                    "kind": "cylview_3d",
                    "label": f"{name} (Studio PBR 3D)",
                    "smiles": canon,
                    "preset": style_3d,
                    "png_path": str(res_3d.png_path),
                    "svg_path": None,
                    "cdxml_path": None,
                    "sdf_path": str(res_3d.sdf_path) if res_3d.sdf_path else None,
                    "validated": True,
                }
            )

    for c_idx, ch in enumerate(chart_candidates[:2], start=1):
        cats = [str(x) for x in (ch.get("categories") or []) if str(x).strip()]
        raw_ser = [s for s in (ch.get("series") or []) if isinstance(s, dict) and s.get("values")]
        if not cats or not raw_ser:
            warnings.append(f"Skipped incomplete chart candidate #{c_idx}")
            continue
        preset = str(ch.get("preset") or "nature_grouped_bar").strip()
        if preset not in _VALID_ORIGIN_PRESETS:
            preset = "nature_grouped_bar"
        if preset == "paired_gain_bar" and len(raw_ser) < 2 and "control" not in ch:
            preset = "nature_grouped_bar"
        plot_data: Dict[str, Any] = {
            "categories": cats,
            "series": raw_ser,
            "ylabel": str(ch.get("ylabel") or "Value"),
            "p_value": str(ch.get("p_value") or ""),
            "colors": locked_colors,
        }
        title = str(ch.get("title") or f"OriginPro Quantitative Figure {c_idx}")
        slug = _safe_slug(title, c_idx)
        png_p = out_dir / f"origin_{slug}.png"
        svg_p = out_dir / f"origin_{slug}.svg"
        render_origin_plot(
            preset=preset,
            output_png=png_p,
            output_svg=svg_p,
            palette_id=palette_id,
            plot_data=plot_data,
        )
        figures.append(
            {
                "kind": "origin_plot",
                "label": title,
                "smiles": None,
                "preset": preset,
                "png_path": str(png_p),
                "svg_path": str(svg_p),
                "cdxml_path": None,
                "sdf_path": None,
                "validated": True,
            }
        )

    return {
        "used_llm": used_llm,
        "backend": backend,
        "figures": figures,
        "warnings": warnings,
    }
