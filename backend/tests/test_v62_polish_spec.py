"""Academic Studio v6.2 Polish Spec Full Regression Suite.

Covers all 5 sections of Antigravity+V62+Polish+Spec:
1. Nature / Science slender typography & proportions in plot_engine.py (zero excess bold)
2. Per-chart free recoloring (7 academic presets + custom per-group/series hex swatches)
3. 3 deterministic significance annotation modes (stars / CLD a,b,ab,bc,c / exact italic P)
4. Lightweight 600 DPI scientific multi-panel collage composer (1x2 / 2x1 / 2x2, PNG/Transparent/PDF)
5. Template gallery 1+3 & 20-page (05-20) non-blank static thumbnails + unified v6.2 versioning
"""

from __future__ import annotations

import io
import time
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image
import numpy as np

from app import main as app_main
from engines.plot_engine import ACADEMIC_RC, CHART_COLOR_PRESETS
from engines.stats_engine import compute_cld_letters


client = TestClient(app_main.app)


def test_v62_slender_typography_and_no_excess_bold() -> None:
    assert ACADEMIC_RC["axes.labelsize"] == 10.5
    assert ACADEMIC_RC["xtick.labelsize"] == 9.5
    assert ACADEMIC_RC["ytick.labelsize"] == 9.5
    assert ACADEMIC_RC["legend.fontsize"] == 9.0
    assert ACADEMIC_RC["axes.linewidth"] == 0.75
    assert ACADEMIC_RC["legend.frameon"] is False
    assert ACADEMIC_RC["legend.handlelength"] == 1.1
    assert ACADEMIC_RC["legend.handleheight"] == 0.7
    assert ACADEMIC_RC["legend.columnspacing"] == 1.0
    assert ACADEMIC_RC["font.weight"] == "normal"

    plot_src = (Path(__file__).resolve().parents[1] / "engines" / "plot_engine.py").read_text(encoding="utf-8")
    assert 'fontweight="bold"' not in plot_src
    assert "fontweight='bold'" not in plot_src


def test_v62_cld_algorithm_and_3_sig_modes_plus_free_recoloring() -> None:
    # 1. Exact Piepho CLD mathematical invariants
    p_all_sig = [
        [1.0, 0.001, 0.0001, 0.0001],
        [0.001, 1.0, 0.002, 0.0001],
        [0.0001, 0.002, 1.0, 0.001],
        [0.0001, 0.0001, 0.001, 1.0],
    ]
    assert compute_cld_letters([40.0, 62.0, 78.0, 95.0], p_all_sig) == ["d", "c", "b", "a"]

    p_overlap3 = [
        [1.0, 0.12, 0.002],
        [0.12, 1.0, 0.09],
        [0.002, 0.09, 1.0],
    ]
    assert compute_cld_letters([90.0, 82.0, 50.0], p_overlap3) == ["a", "ab", "b"]

    p_chain4 = [
        [1.0, 0.15, 0.01, 0.001],
        [0.15, 1.0, 0.12, 0.004],
        [0.01, 0.12, 1.0, 0.18],
        [0.001, 0.004, 0.18, 1.0],
    ]
    assert compute_cld_letters([92.0, 85.0, 76.0, 68.0], p_chain4) == ["a", "ab", "bc", "c"]

    # 2. Per-chart recoloring (Nature preset + custom hex overrides) & all 3 sig modes
    headers = ["Group", "Response (%)"]
    rows = [
        ["Ctrl", "24.5 ± 3.1"],
        ["Low", "48.2 ± 3.5"],
        ["Mid", "69.4 ± 2.8"],
        ["High", "91.8 ± 2.1"],
    ]

    r_nature = client.post(
        "/api/v6/charts/render",
        json={
            "chart_type": "bar_swarm_sig",
            "headers": headers,
            "rows": rows,
            "palette_id": "custom_2E475D_7D96A8",
            "color_preset": "nature",
            "sig_mode": "stars",
            "dpi": 200,
        },
    )
    assert r_nature.status_code == 200
    d_nat = r_nature.json()
    assert d_nat["color_preset"] == "nature"
    assert d_nat["sig_mode"] == "stars"
    assert d_nat["active_colors"][:4] == CHART_COLOR_PRESETS["nature"][:4]
    assert len(d_nat["stats"]["cld_letters"]) == 4
    assert d_nat["stats"]["cld_letters"][3] == "a"
    for fmt in ("png", "png_transparent", "svg", "pdf", "pptx", "csv"):
        assert client.get(d_nat["urls"][fmt]).status_code == 200

    custom_hex = ["#D92D20", "#1570EF", "#039855", "#7A5AF8"]
    t0 = time.perf_counter()
    r_custom = client.post(
        "/api/v6/charts/render",
        json={
            "chart_type": "bar_swarm_sig",
            "headers": headers,
            "rows": rows,
            "palette_id": "custom_2E475D_7D96A8",
            "color_preset": "global",
            "custom_colors": custom_hex,
            "sig_mode": "cld",
            "dpi": 200,
        },
    )
    elapsed_custom = time.perf_counter() - t0
    assert r_custom.status_code == 200
    d_cust = r_custom.json()
    assert d_cust["active_colors"] == custom_hex
    assert d_cust["sig_mode"] == "cld"
    assert elapsed_custom < 5.0

    r_exact = client.post(
        "/api/v6/charts/render",
        json={
            "chart_type": "bar_swarm_sig",
            "headers": headers,
            "rows": rows,
            "palette_id": "custom_2E475D_7D96A8",
            "color_preset": "blue_red",
            "sig_mode": "exact_p",
            "dpi": 200,
        },
    )
    assert r_exact.status_code == 200
    d_exact = r_exact.json()
    assert d_exact["sig_mode"] == "exact_p"

    # Verify the 3 rendered PNGs differ visually (stars vs cld vs exact_p / custom colors)
    img_stars = client.get(d_nat["urls"]["png"]).content
    img_cld = client.get(d_cust["urls"]["png"]).content
    img_exact = client.get(d_exact["urls"]["png"]).content
    assert img_stars != img_cld and img_cld != img_exact and img_stars != img_exact


def test_v62_scientific_collage_1x2_2x1_2x2_600dpi_and_exports() -> None:
    headers = ["Group", "Yield (%)"]
    rows = [["Ctrl", "38.2 ± 2.4"], ["L1", "68.5 ± 2.1"], ["L2", "94.5 ± 1.3"]]
    c1 = client.post(
        "/api/v6/charts/render",
        json={"chart_type": "bar_swarm_sig", "headers": headers, "rows": rows, "color_preset": "nature", "sig_mode": "cld", "dpi": 200},
    ).json()
    c2 = client.post(
        "/api/v6/charts/render",
        json={"chart_type": "raincloud_plot", "headers": headers, "rows": rows, "color_preset": "morandi_blue", "sig_mode": "exact_p", "dpi": 200},
    ).json()

    for lay, style, show_lbl, slots in (
        ("1x2", "plain", True, [c1["png_rel_path"], c2["png_rel_path"]]),
        ("2x1", "plain", False, [c1["png_rel_path"], c2["png_rel_path"]]),
        ("2x2", "paren", True, [c1["png_rel_path"], c2["png_rel_path"], c1["png_rel_path"], c2["png_rel_path"]]),
    ):
        resp = client.post(
            "/api/v6/collage/compose",
            json={
                "layout": lay,
                "slots": slots,
                "show_labels": show_lbl,
                "label_style": style,
                "dpi": 600,
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["layout"] == lay
        assert data["dpi"] == 600
        assert data["filled_count"] == len(slots)

        png_resp = client.get(data["urls"]["png"])
        assert png_resp.status_code == 200
        with Image.open(io.BytesIO(png_resp.content)) as im_white:
            dpi_x, dpi_y = im_white.info.get("dpi", (0, 0))
            assert round(dpi_x) == 600 and round(dpi_y) == 600
            assert float(np.std(np.asarray(im_white))) > 8.0

        trans_resp = client.get(data["urls"]["png_transparent"])
        assert trans_resp.status_code == 200
        with Image.open(io.BytesIO(trans_resp.content)) as im_tr:
            assert im_tr.mode == "RGBA"
            assert im_tr.getpixel((0, 0))[3] == 0

        pdf_resp = client.get(data["urls"]["pdf"])
        assert pdf_resp.status_code == 200
        assert pdf_resp.content[:5] == b"%PDF-"


def test_v62_template_thumbnails_non_blank_all_20_pages_and_version_sync() -> None:
    # 1. Unified v6.3.0 version strings
    health = client.get("/api/health").json()
    assert health["version"] == "6.3.0"

    meta = client.get("/api/v6/paradigms").json()
    assert meta["version"] == "6.3.0"
    preset_ids = {p["id"] for p in meta["chart_color_presets"]}
    assert {"nature_editorial", "global", "nature", "science", "lancet", "cell", "morandi_blue", "morandi_warm", "blue_red"} <= preset_ids

    showcase = client.get("/api/v6/showcase/paradigms").json()
    assert showcase["version"] == "v6_3_0_paradigms_r1"
    assert len(showcase["plates"]) == 4

    # 2. All 5 template overview cards (1+3 mosaic) return lightweight non-blank static thumbnails
    grid = client.get("/api/templates/showcase-grid?discipline=general").json()
    assert len(grid["packs"]) == 5
    for pk in grid["packs"]:
        cov = pk["cover_slide"]
        assert cov and cov.get("thumb_url")
        assert len(pk["mini_slides"]) == 3
        for item in [cov, *pk["mini_slides"]]:
            r_img = client.get(item["thumb_url"])
            assert r_img.status_code == 200
            with Image.open(io.BytesIO(r_img.content)) as im:
                assert im.width <= 480
                assert float(np.std(np.asarray(im.convert("RGB")))) > 5.0

    # 3. 20-page carousel filmstrip (especially pages 05-20) all have valid non-blank thumbnails
    pack_id = grid["packs"][0]["id"]
    prev_pack = client.post(
        "/api/templates/preview-pack",
        json={"template_pack_id": pack_id, "discipline": "general"},
    )
    assert prev_pack.status_code == 200
    pages = prev_pack.json()["pages"]
    assert len(pages) == 20
    for pg in pages:
        assert pg.get("thumb_url") and pg.get("preview_url")
        r_th = client.get(pg["thumb_url"])
        assert r_th.status_code == 200
        with Image.open(io.BytesIO(r_th.content)) as im:
            assert im.width <= 480
            assert float(np.std(np.asarray(im.convert("RGB")))) > 4.0
