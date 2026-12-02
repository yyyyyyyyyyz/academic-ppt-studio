"""Paradigm-Exclusive Native Editable Components (Academic Studio v6.0).

Generates distinct, paradigm-specialized scientific visuals (both 600 DPI preview PNGs AND
native editable `python-pptx` AutoShapes / Connectors / Molecular Groups):
1. `chem_mat`: ChemDraw ACS 1996 Native Separated Reaction Scheme (draggable reactant, reaction arrow + conditions, product)
2. `cs_eng`:   ELK-style Native Editable Vector System Architecture Diagram (layered modules + connectors)
3. `econ_soc`: Native Editable Mediation / Moderation Empirical Path Diagram (X -> M -> Y + W with beta & stars)
4. `life_med`: High-contrast Dark-Field Biomarker / Fluorescence Signal Schematic with Crisp Scale Bar
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as patches
import matplotlib.pyplot as plt
from PIL import Image, ImageDraw
import numpy as np

from app.figure_factory.chemdraw_engine import render_molecule
from app.figure_factory.palettes import ScientificPalette, blend_with_white, get_palette, hex_to_rgb
from app.mpl_lock import MPL_LOCK
from app.qa.font_resolver import resolve_pil_font


def render_paradigm_component_png(
    paradigm: str,
    output_png: Path | str,
    *,
    palette_id: str = "custom_2E475D_7D96A8",
    smiles_list: Optional[List[str]] = None,
    labels: Optional[List[str]] = None,
    width_in: float = 7.5,
    height_in: float = 4.6,
) -> Dict[str, Any]:
    """Render high-DPI visual for the paradigm's exclusive component (also mirrored natively in PPTX!)."""
    pal = get_palette(palette_id)
    roles = pal.slide_roles()
    c1, c2, alert = roles["c1"], roles["c2"], roles["alert"]
    out_p = Path(output_png)
    out_p.parent.mkdir(parents=True, exist_ok=True)

    with MPL_LOCK:
        if paradigm == "chem_mat":
            return _render_chemdraw_reaction_png(out_p, pal, smiles_list=smiles_list)
        if paradigm == "cs_eng":
            return _render_elk_architecture_png(out_p, pal, labels=labels)
        if paradigm == "econ_soc":
            return _render_econ_mediation_path_png(out_p, pal, labels=labels)
        return _render_life_fluorescence_plate_png(out_p, pal)


def _render_chemdraw_reaction_png(
    out_p: Path,
    pal: ScientificPalette,
    smiles_list: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """ChemDraw ACS 1996 reaction scheme: Reactant -> [Catalyst / Conditions] -> Product."""
    roles = pal.slide_roles()
    c1, alert = roles["c1"], roles["alert"]
    sm_react = (smiles_list[0] if smiles_list else "c1ccc(Br)cc1")
    sm_prod = (smiles_list[1] if smiles_list and len(smiles_list) > 1 else "c1ccc(-c2ccc(NC(=O)C)cc2)cc1")

    tmp_dir = out_p.parent / "_chem_parts"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    r_png = tmp_dir / "reactant.png"
    p_png = tmp_dir / "product.png"
    render_molecule(smiles=sm_react, output_png=r_png, palette_id=pal.id, fixed_bond_length_px=28, chem_style="acs1996")
    render_molecule(smiles=sm_prod, output_png=p_png, palette_id=pal.id, fixed_bond_length_px=28, chem_style="acs1996")

    W, H = 1500, 840
    canvas = Image.new("RGB", (W, H), (255, 255, 255))
    draw = ImageDraw.Draw(canvas)

    # Paste Reactant (left) and Product (right) cleanly with exact aspect fit
    for img_p, box in ((r_png, (50, 140, 500, 660)), (p_png, (960, 120, 1450, 680))):
        if img_p.exists():
            im = Image.open(img_p).convert("RGBA")
            bw, bh = box[2] - box[0], box[3] - box[1]
            sc = min(bw / max(im.width, 1), bh / max(im.height, 1))
            nw, nh = max(1, int(im.width * sc)), max(1, int(im.height * sc))
            res = im.resize((nw, nh), Image.Resampling.LANCZOS)
            ox = box[0] + (bw - nw) // 2
            oy = box[1] + (bh - nh) // 2
            canvas.paste(res, (ox, oy), res)

    # Crisp ACS 1996 reaction arrow in center
    ay = 410
    ax0, ax1 = 540, 920
    c1_rgb = hex_to_rgb(c1)
    al_rgb = hex_to_rgb(alert)
    draw.line([(ax0, ay), (ax1 - 24, ay)], fill=c1_rgb, width=6)
    draw.polygon([(ax1, ay), (ax1 - 30, ay - 14), (ax1 - 22, ay), (ax1 - 30, ay + 14)], fill=c1_rgb)

    f_bold = resolve_pil_font(28, is_cjk=True, bold=True)
    f_med = resolve_pil_font(24, is_cjk=False, bold=True)
    f_sub = resolve_pil_font(22, is_cjk=True, bold=False)

    draw.text((730, ay - 62), "Cat. 2 mol% / Ligand L2", fill=c1_rgb, font=f_med, anchor="mm")
    draw.text((730, ay - 26), "K2CO3, EtOH/H2O, 60 °C, 4 h", fill=(70, 80, 92), font=f_sub, anchor="mm")
    draw.text((730, ay + 36), "Yield: 94.5%  |  Selectivity > 99%", fill=al_rgb, font=f_med, anchor="mm")

    draw.text((275, 725), "底物前驱体 (Substrate)", fill=(34, 34, 34), font=f_bold, anchor="mm")
    draw.text((1205, 725), "目标产物 (Target Product)", fill=c1_rgb, font=f_bold, anchor="mm")
    draw.text((750, 58), "ACS 1996 原生可拆反应式（分子、箭头与条件均独立可编辑）", fill=(90, 100, 112), font=f_sub, anchor="mm")

    canvas.save(str(out_p), "PNG")
    return {
        "component": "chemdraw_acs1996_reaction",
        "png_path": str(out_p),
        "reactant_png": str(r_png),
        "product_png": str(p_png),
        "reactant_smiles": sm_react,
        "product_smiles": sm_prod,
    }


def _render_elk_architecture_png(
    out_p: Path,
    pal: ScientificPalette,
    labels: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """ELK-style layered hierarchical system architecture diagram (also built as native AutoShapes in PPTX)."""
    roles = pal.slide_roles()
    c1, c2, alert = roles["c1"], roles["c2"], roles["alert"]
    fig, ax = plt.subplots(figsize=(8.8, 5.0), dpi=300)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(-0.1, 10.3)
    ax.set_ylim(0, 5.8)
    ax.axis("off")

    nodes = [
        # (x, y, w, h, title, sub, fill, edge, text_col)
        (0.20, 3.55, 2.45, 1.30, "Multi-Modal\nInput Stream", "Text / Tabular / Image", blend_with_white(c2, 0.85), c2, "#222222"),
        (0.20, 1.35, 2.45, 1.30, "Structured\nKnowledge Prior", "Domain Constraints", blend_with_white(c2, 0.85), c2, "#222222"),
        (3.55, 2.25, 2.70, 1.80, "Sparse Cross-Modal\nGated Encoder", "Top-k Routing  ·  -48% VRAM", c1, c1, "#FFFFFF"),
        (7.15, 3.55, 2.85, 1.25, "Task Reasoning\nHead", "Accuracy 94.6%", blend_with_white(c1, 0.88), c1, "#222222"),
        (7.15, 1.40, 2.85, 1.25, "Uncertainty &\nLatency Guard", "18.4 ms / 2.1× Speed", blend_with_white(alert, 0.84), alert, "#222222"),
    ]
    for x, y, w, h, t, sub, fill, edge, tc in nodes:
        rect = patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.06,rounding_size=0.14", facecolor=fill, edgecolor=edge, linewidth=1.6, zorder=3)
        ax.add_patch(rect)
        ax.text(x + w * 0.5, y + h * 0.64, t, ha="center", va="center", fontsize=10.5, fontweight="bold", color=tc, zorder=4)
        ax.text(x + w * 0.5, y + h * 0.21, sub, ha="center", va="center", fontsize=8.6, color="#E2E8F0" if tc == "#FFFFFF" else "#595959", zorder=4)

    edges = [
        ((2.73, 4.20), (3.47, 3.45)),
        ((2.73, 2.00), (3.47, 2.85)),
        ((6.33, 3.45), (7.07, 4.15)),
        ((6.33, 2.85), (7.07, 2.02)),
    ]
    for (x0, y0), (x1, y1) in edges:
        ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops={"arrowstyle": "-|>", "color": c1, "lw": 1.8, "mutation_scale": 15}, zorder=2)

    ax.text(5.1, 5.40, "ELK Layered Architecture (All Nodes & Connectors Native Editable in PPTX)", ha="center", va="center", fontsize=10.8, fontweight="bold", color="#595959")
    fig.savefig(str(out_p), dpi=300, bbox_inches="tight", pad_inches=0.08)
    plt.close(fig)
    return {"component": "elk_native_architecture", "png_path": str(out_p), "nodes": len(nodes)}


def _render_econ_mediation_path_png(
    out_p: Path,
    pal: ScientificPalette,
    labels: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Empirical Mediation / Moderation SEM Path Diagram (X -> M -> Y with Moderator W, betas & stars)."""
    roles = pal.slide_roles()
    c1, c2, alert = roles["c1"], roles["c2"], roles["alert"]
    fig, ax = plt.subplots(figsize=(8.8, 5.0), dpi=300)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(-0.1, 10.3)
    ax.set_ylim(0, 5.8)
    ax.axis("off")

    boxes = [
        (0.25, 1.50, 2.60, 1.18, "X: Policy Shock\n(Core Treatment)", blend_with_white(c1, 0.88), c1, "#222222"),
        (3.80, 3.55, 2.65, 1.18, "M: Financing Relief\n(Mediator)", c1, c1, "#FFFFFF"),
        (7.40, 1.50, 2.60, 1.18, "Y: Firm TFP\n(Outcome)", blend_with_white(c1, 0.88), c1, "#222222"),
        (3.80, 0.22, 2.65, 0.94, "W: Regional Market\n(Moderator)", blend_with_white(alert, 0.84), alert, "#222222"),
    ]
    for x, y, w, h, lbl, fill, edge, tc in boxes:
        ax.add_patch(patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05,rounding_size=0.12", facecolor=fill, edgecolor=edge, lw=1.6, zorder=3))
        ax.text(x + w * 0.5, y + h * 0.5, lbl, ha="center", va="center", fontsize=10.2, fontweight="bold", color=tc, zorder=4)

    # Paths a, b, c' and moderation arrow
    ax.annotate("", xy=(3.73, 4.10), xytext=(1.55, 2.74), arrowprops={"arrowstyle": "-|>", "color": c1, "lw": 2.0, "mutation_scale": 16})
    ax.text(2.12, 3.72, "a = 0.214***\n(0.031)", ha="center", va="center", fontsize=10.0, fontweight="bold", color=c1)

    ax.annotate("", xy=(8.70, 2.74), xytext=(6.52, 4.10), arrowprops={"arrowstyle": "-|>", "color": c1, "lw": 2.0, "mutation_scale": 16})
    ax.text(8.08, 3.72, "b = 0.186***\n(0.027)", ha="center", va="center", fontsize=10.0, fontweight="bold", color=c1)

    ax.annotate("", xy=(7.33, 2.09), xytext=(2.92, 2.09), arrowprops={"arrowstyle": "-|>", "color": "#595959", "lw": 1.6, "ls": "--", "mutation_scale": 15})
    ax.text(5.12, 2.38, "Direct c' = 0.046**  (SE = 0.019)", ha="center", va="center", fontsize=10.0, fontweight="bold", color="#222222")

    ax.annotate("", xy=(5.12, 2.02), xytext=(5.12, 1.22), arrowprops={"arrowstyle": "-|>", "color": alert, "lw": 1.8, "mutation_scale": 15})
    ax.text(6.18, 1.54, "Interaction +0.038*", ha="center", va="center", fontsize=9.0, fontweight="bold", color=alert)

    ax.text(5.12, 5.28, "Empirical Mediation & Moderation Path Model (Bootstrap 1000×, Sobel p < 0.001)", ha="center", va="center", fontsize=10.4, fontweight="bold", color="#595959")
    fig.savefig(str(out_p), dpi=300, bbox_inches="tight", pad_inches=0.08)
    plt.close(fig)
    return {"component": "empirical_regression_and_path", "png_path": str(out_p)}


def _render_life_fluorescence_plate_png(out_p: Path, pal: ScientificPalette) -> Dict[str, Any]:
    """Synthetic confocal dark-field fluorescence microscopy specimen with crisp Scale bar (for showcase & testing)."""
    W, H = 960, 640
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    img = np.zeros((H, W, 3), dtype=np.float32)
    img[:, :, 0] = 8.0
    img[:, :, 1] = 12.0
    img[:, :, 2] = 18.0

    rng = np.random.default_rng(77)
    # DAPI nuclei (cool cyan-blue) + GFP/CD8+ membrane rings (emerald) + mCherry target puncta (coral)
    centers = [(210, 190), (420, 250), (680, 210), (310, 440), (580, 410), (770, 390), (190, 390), (500, 150)]
    for cx, cy in centers:
        r2 = (xx - cx) ** 2 + (yy - cy) ** 2
        # Nucleus (blue-cyan)
        nuc = np.exp(-r2 / (2.0 * 36.0 ** 2))
        img[:, :, 2] += 195.0 * nuc
        img[:, :, 1] += 70.0 * nuc
        # Cytoplasm / membrane ring (emerald green)
        ring = np.exp(-((np.sqrt(r2) - 56.0) ** 2) / (2.0 * 14.0 ** 2))
        img[:, :, 1] += 185.0 * ring
        img[:, :, 0] += 35.0 * ring
        # Puncta (warm crimson/coral)
        for _ in range(3):
            px = cx + float(rng.uniform(-44, 44))
            py = cy + float(rng.uniform(-44, 44))
            pr2 = (xx - px) ** 2 + (yy - py) ** 2
            dot = np.exp(-pr2 / (2.0 * 8.5 ** 2))
            img[:, :, 0] += 210.0 * dot
            img[:, :, 1] += 55.0 * dot

    pil_im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), mode="RGB")
    draw = ImageDraw.Draw(pil_im)
    # Crisp 20 um Scale bar in bottom-right corner
    draw.rectangle([W - 180, H - 46, W - 40, H - 36], fill=(255, 255, 255))
    fnt = resolve_pil_font(24, is_cjk=False, bold=True)
    draw.text((W - 110, H - 56), "20 µm", fill=(255, 255, 255), font=fnt, anchor="mb")
    draw.text((28, 24), "DAPI / CD8+ / Granzyme B", fill=(225, 240, 236), font=resolve_pil_font(22, is_cjk=False, bold=True))
    pil_im.save(str(out_p), "PNG")
    return {"component": "fluorescence_scalebar_washer", "png_path": str(out_p)}
