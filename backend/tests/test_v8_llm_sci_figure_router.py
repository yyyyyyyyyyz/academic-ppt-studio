"""V8.1 Tests for LLM & Deterministic Scientific Figure Router + RDKit Grounding + Endpoint."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.agents.sci_figure_router import route_scientific_figures_from_text
from app.main import app


class _DummyProvider:
    def __init__(self, payload: Optional[Dict[str, Any]]) -> None:
        self._payload = payload

    def active_text_backend(self) -> str:
        return "mock_llm"

    def generate_json(self, system_prompt: str, user_prompt: str, timeout: float = 55.0) -> Optional[Dict[str, Any]]:
        return self._payload


def test_deterministic_router_renders_chemdraw_cylview_and_origin(tmp_path: Path) -> None:
    sample_text = (
        "Candidate MCC950 (SMILES: CC(C)c1ccc(NS(=O)(=O)NC(=O)Nc2c3c(cc4c2CCCC4)CCC3)cc1C(C)C) "
        "and reference Aspirin (CC(=O)Oc1ccccc1C(=O)O) were benchmarked.\n"
        "| Compound | IC50 (nM) | Selectivity |\n"
        "| MCC950 | 7.5 | 120 |\n"
        "| Analog-2 | 19.2 | 85 |\n"
        "| Control | 410.0 | 12 |\n"
    )
    res = route_scientific_figures_from_text(
        sample_text,
        tmp_path / "figs_det",
        palette_id="custom_2B518F_7E9AC2",
        provider=None,
    )
    assert res["used_llm"] is False
    kinds = [f["kind"] for f in res["figures"]]
    assert "chemdraw_2d" in kinds
    assert "cylview_3d" in kinds
    assert "origin_plot" in kinds
    for fig in res["figures"]:
        assert fig["validated"] is True
        assert Path(fig["png_path"]).is_file() and Path(fig["png_path"]).stat().st_size > 1000
        if fig["kind"] == "chemdraw_2d":
            assert fig["svg_path"] and Path(fig["svg_path"]).is_file()
        if fig["kind"] == "cylview_3d":
            assert fig["sdf_path"] and Path(fig["sdf_path"]).is_file()


def test_llm_router_filters_invalid_smiles_cleanly(tmp_path: Path) -> None:
    mock_provider = _DummyProvider(
        {
            "molecules": [
                {"name": "FakeBad", "smiles": "INVALID_XYZ_$$$", "chem_style": "acs1996", "render_3d": True},
                {"name": "Caffeine", "smiles": "Cn1cnc2c1c(=O)n(C)c(=O)n2C", "chem_style": "nature_burgundy", "render_3d": True, "style_3d": "metallic_studio"},
            ],
            "charts": [
                {
                    "title": "Potency Gain",
                    "preset": "paired_gain_bar",
                    "ylabel": "Inhibition (%)",
                    "categories": ["Vehicle", "1 uM", "10 uM"],
                    "series": [{"name": "Caffeine", "values": [5.0, 48.0, 89.0]}],
                    "p_value": "p < 0.001",
                }
            ],
        }
    )
    res = route_scientific_figures_from_text(
        "Caffeine activity evaluation",
        tmp_path / "figs_llm",
        palette_id="custom_132C4E_C86D51",
        provider=mock_provider,  # type: ignore[arg-type]
    )
    assert res["used_llm"] is True
    assert any("INVALID" in w or "FakeBad" in w for w in res["warnings"])
    labels = [f["label"] for f in res["figures"]]
    assert any("Caffeine" in lbl for lbl in labels)
    assert not any("FakeBad" in lbl for lbl in labels)
    assert any(f["kind"] == "origin_plot" and Path(f["png_path"]).is_file() for f in res["figures"])


def test_route_from_text_api_endpoint(tmp_path: Path) -> None:
    client = TestClient(app)
    resp = client.post(
        "/api/figures/route-from-text",
        json={
            "text": "Aspirin CC(=O)Oc1ccccc1C(=O)O\n| Group | Activity |\n| Ctrl | 12.0 |\n| Treated | 86.4 |",
            "palette_id": "custom_173459_5B7FAE",
            "deck_id": "test_route_ep_v8",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["figures"]) >= 2
    for fig in data["figures"]:
        assert fig.get("png_url", "").startswith("/api/artifacts/")
