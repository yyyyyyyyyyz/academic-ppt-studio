"""Tests for Dec 2026 Mechanism Studio v2: capability gating, ChemDraw local, prompt compiler, universal SVG engine, VLM repair, and live /api/models/list."""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path
from typing import Any, List

from fastapi.testclient import TestClient
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.figure_factory import mechanism_svg_engine as mse
from app.figure_factory.mechanism_svg_engine import (
    generate_universal_svg_mechanism,
    refine_universal_svg_mechanism,
    sanitize_and_validate_svg,
)
from app import main as app_main
from app.main import app, settings


client = TestClient(app)


def test_mechanism_presets_and_capabilities_honesty(monkeypatch) -> None:
    clean_settings = replace(
        settings,
        openai_api_key="",
        gemini_api_key="",
        anthropic_api_key="",
        figure_api_key="",
        llm_provider_mode="local",
        figure_provider_mode="local",
    )
    monkeypatch.setattr(app_main, "settings", clean_settings)

    presets_resp = client.get("/api/mechanism/presets")
    assert presets_resp.status_code == 200
    pdata = presets_resp.json()
    assert len(pdata["style_presets"]) == 4
    assert len(pdata["quick_examples"]) == 4

    caps_resp = client.get("/api/mechanism/capabilities")
    assert caps_resp.status_code == 200
    caps = caps_resp.json()
    assert caps["text_model_ready"] is False
    assert caps["image_model_ready"] is False
    assert caps["chemdraw_ready"] is True


def test_strict_gating_rejects_unconfigured_ai_modes(monkeypatch) -> None:
    clean_settings = replace(
        settings,
        openai_api_key="",
        gemini_api_key="",
        anthropic_api_key="",
        figure_api_key="",
        llm_provider_mode="local",
        figure_provider_mode="local",
    )
    monkeypatch.setattr(app_main, "settings", clean_settings)

    svg_resp = client.post(
        "/api/mechanism/generate",
        headers={"x-llm-provider": "local", "x-figure-provider": "local"},
        data={"mode": "svg_llm", "text": "Perovskite grain boundary passivation diagram"},
    )
    assert svg_resp.status_code == 400
    assert "DeepSeek、Qwen、Gemini、Claude 或 GPT" in svg_resp.json()["detail"]

    img_resp = client.post(
        "/api/mechanism/generate",
        headers={"x-llm-provider": "local", "x-figure-provider": "local"},
        data={"mode": "ai_image", "text": "BioRender EGFR dimerization signaling pathway"},
    )
    assert img_resp.status_code == 400


def test_chemdraw_local_reaction_and_empty_error() -> None:
    empty_resp = client.post(
        "/api/mechanism/generate",
        data={"mode": "chemdraw_local", "text": "Pure prose without any SMILES string"},
    )
    assert empty_resp.status_code == 400

    ok_resp = client.post(
        "/api/mechanism/generate",
        data={
            "mode": "chemdraw_local",
            "title": "Buchwald-Hartwig Amination",
            "text": "COc1ccc(Br)cc1.C1COCCN1>>COc1ccc(N2CCOCC2)cc1",
        },
    )
    assert ok_resp.status_code == 200
    body = ok_resp.json()
    assert body["mode"] == "chemdraw_local"
    ver = body["version"]
    assert ver["svg_url"]
    assert ver["png_url"]
    assert {"svg", "png", "pdf", "cdxml", "pptx"}.issubset(set(ver["source_urls"].keys()))
    for url in ver["source_urls"].values():
        dl = client.get(url)
        assert dl.status_code == 200


def test_prompt_only_mode_compiles_without_api_key() -> None:
    resp = client.post(
        "/api/mechanism/generate",
        data={
            "mode": "prompt_only",
            "title": "KRAS G12C Covalent Blockade",
            "text": "Sotorasib binds the Switch-II pocket of KRAS G12C, blocking SOS1 and MAPK phosphorylation.",
            "style_preset": "biorender_clean",
            "canvas_aspect": "16:9",
            "label_mode": "unlabeled_overlay",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["mode"] == "prompt_only"
    assert len(data["compiled_prompt"]) > 80


def test_sanitize_svg_strips_unsafe_elements() -> None:
    dirty = """```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1440 810">
  <script>alert(1)</script>
  <rect x="20" y="20" width="200" height="80" fill="#ffffff" onclick="steal()" />
  <circle cx="300" cy="100" r="30" fill="#2563EB" />
  <path d="M 220 60 L 270 100" stroke="#0F172A" />
  <text x="60" y="65" font-size="20" fill="#0F172A">Perovskite Film</text>
</svg>
```"""
    clean, diags = sanitize_and_validate_svg(dirty, canvas_aspect="16:9")
    assert "<script" not in clean.lower()
    assert "onclick" not in clean.lower()
    assert "Perovskite Film" in clean
    assert isinstance(diags, list)


def test_universal_svg_vlm_repair_and_refine(tmp_path: Path, monkeypatch) -> None:
    calls: List[str] = []

    class FakeProvider:
        def active_text_backend(self) -> str:
            return "gemini"

        def active_text_model_name(self) -> str:
            return "gemini-4-neon"

        def supports_vision_critique(self) -> bool:
            return True

        def critique_image(self, image_path: Path, rubric: str, timeout: float = 35.0) -> dict:
            return {
                "aesthetic_score": 7.0,
                "has_text_issue": True,
                "fix_instructions": "Increase spacing cleanly",
            }

        def generate_text(self, system_prompt: str, user_prompt: str, **kwargs: Any) -> str:
            calls.append(user_prompt)
            if "精修" in user_prompt or "amber" in user_prompt.lower() or "Spacing" in user_prompt or "spacing" in user_prompt:
                return (
                    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1440 810">'
                    '<rect id="studio_bg" x="0" y="0" width="100%" height="100%" fill="#FFFFFF"/>'
                    '<rect x="120" y="120" width="360" height="140" rx="16" fill="#F59E0B"/>'
                    '<circle cx="620" cy="200" r="40" fill="#2563EB"/>'
                    '<path d="M 480 190 L 580 190" stroke="#0F172A"/>'
                    '<text x="300" y="200" text-anchor="middle" font-size="22" fill="#0F172A">Updated Defect Node</text>'
                    '</svg>'
                    "<!-- LEGEND_ZH: 钙钛矿界面钝化机理图 -->"
                    "<!-- LEGEND_EN: Perovskite interface passivation schematic. -->"
                )
            return (
                '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1440 810">'
                '<rect id="studio_bg" x="0" y="0" width="100%" height="100%" fill="#FFFFFF"/>'
                '<rect x="100" y="100" width="320" height="140" rx="14" fill="#EFF6FF"/>'
                '<circle cx="520" cy="170" r="35" fill="#2563EB"/>'
                '<path d="M 420 170 L 485 170" stroke="#0F172A"/>'
                '<text x="260" y="180" text-anchor="middle" font-size="22" fill="#0F172A">CsPbI2Br Surface</text>'
                '</svg>'
                "<!-- LEGEND_ZH: 钙钛矿界面钝化机理图 -->"
                "<!-- LEGEND_EN: Perovskite interface passivation schematic. -->"
            )

    def _fake_rasterize(svg_path: Path, png_path: Path, pdf_path: Path, width_px: int = 1800) -> tuple[bool, bool]:
        Image.new("RGB", (640, 360), (255, 255, 255)).save(png_path)
        return True, False

    monkeypatch.setattr(mse, "rasterize_svg_to_png_and_pdf", _fake_rasterize)

    fp = FakeProvider()
    v1 = generate_universal_svg_mechanism(
        output_dir=tmp_path,
        version_no=1,
        text="Passivation molecule coordinates Pb2+ defects on perovskite grain boundaries.",
        title="Perovskite Interface Passivation",
        canvas_aspect="16:9",
        palette_id="editorial_cool",
        label_mode="short_labels",
        custom_instruction="",
        provider=fp,
    )
    assert Path(v1["svg_path"]).is_file()
    assert "svg" in v1["sources"]
    assert "png" in v1["sources"]
    assert "pptx" in v1["sources"] and Path(v1["sources"]["pptx"]).is_file()
    assert v1["repaired"] is True
    assert v1["legend_zh"] == "钙钛矿界面钝化机理图"

    v2 = refine_universal_svg_mechanism(
        output_dir=tmp_path,
        version_no=2,
        base_svg=Path(v1["svg_path"]).read_text(encoding="utf-8"),
        feedback="Change defect block to amber",
        title="Perovskite Interface Passivation",
        canvas_aspect="16:9",
        palette_id="editorial_cool",
        label_mode="short_labels",
        provider=fp,
    )
    assert Path(v2["svg_path"]).is_file()
    assert "Updated Defect Node" in Path(v2["svg_path"]).read_text(encoding="utf-8")


def test_models_list_endpoint_with_mock(monkeypatch) -> None:
    monkeypatch.setattr(
        "app.providers.llm_image_provider.ModelProvider.list_available_models",
        lambda self, for_figure=False: {
            "ok": True,
            "provider": "gemini",
            "models": ["gemini-4-carbon", "gemini-4-neon", "gemini-nano-banana-3"],
            "message": "ok",
        },
    )
    resp = client.post(
        "/api/models/list",
        json={"provider": "gemini", "api_key": "fake-key", "for_figure": False},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    assert "gemini-4-carbon" in data["models"]


def test_chemdraw_chinese_parens_nested_smiles_and_real_conditions() -> None:
    sample = (
        "在 Fe-N-C 催化下，30 Hz, 90 min 机械球磨反应中，"
        "氯苯（c1ccccc1Cl）+ 哌啶（C1CCNCC1）→ 1-苯基哌啶（c1ccc(N2CCCCC2)cc1），收率 91.4%。"
    )
    resp = client.post(
        "/api/mechanism/generate",
        data={
            "mode": "chemdraw_local",
            "title": "Fe-N-C 机械球磨 C-N 偶联反应",
            "text": sample,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    ver = body["version"]
    assert "已精准识别 3 个化合物" in ver["qa_notes"][0]
    assert {"svg", "png", "pdf", "cdxml", "pptx"}.issubset(set(ver["source_urls"].keys()))

    svg_dl = client.get(ver["source_urls"]["svg"])
    assert svg_dl.status_code == 200
    svg_text = svg_dl.text
    for expected in ("氯苯", "哌啶", "1-苯基哌啶", "Fe-N-C", "30 Hz", "90 min", "91.4%"):
        assert expected in svg_text, f"Missing {expected!r} in ChemDraw SVG"
    assert "Ni Cat" not in svg_text
    assert "hν" not in svg_text

    # Also test ASCII balanced nested parens and Chinese-adjacent bare SMILES
    nested = mse.extract_reaction_compounds(
        "chlorobenzene (c1ccccc1Cl) + piperidine (C1CCNCC1) -> 1-phenylpiperidine (c1ccc(N2CCCCC2)cc1)"
    )
    assert [(nm, smi) for nm, smi, _ in nested] == [
        ("chlorobenzene", "Clc1ccccc1"),
        ("piperidine", "C1CCNCC1"),
        ("1-phenylpiperidine", "c1ccc(N2CCCCC2)cc1"),
    ]

    adj = mse.extract_reaction_compounds("氯苯c1ccccc1Cl与哌啶C1CCNCC1反应")
    assert [(nm, smi) for nm, smi, _ in adj] == [
        ("氯苯", "Clc1ccccc1"),
        ("哌啶", "C1CCNCC1"),
    ]
