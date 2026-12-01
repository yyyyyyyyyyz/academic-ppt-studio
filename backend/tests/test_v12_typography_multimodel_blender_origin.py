"""v12 Regression & Feature Tests:
1. Editorial Card Typography & CJK Kinsoku line-wrap protection
2. Multi-Model Provider (Anthropic Claude Messages API, DeepSeek <think> JSON, Ollama, independent X-Figure-Provider)
3. OriginPro 600 DPI 6 New Presets + Native SVG export + Word mean±SD multi-column table parsing
4. Blender-Grade 3D PBR Raytracer (6 scenes) + Runnable Blender 4.x Cycles `bpy` script export
"""

from __future__ import annotations

import ast
from pathlib import Path
from unittest.mock import MagicMock, patch

from PIL import Image, ImageDraw

from app.agents.doc_parser import ParsedDocument, ParsedSection, ParsedTable
from app.agents.paper_figure_agent import (
    PaperFigureAgent,
    _extract_numeric_series_from_text,
)
from app.builder.xml_utils import detect_highlight_metric, split_editorial_points
from app.config import Settings
from app.figure_factory.blender_3d_engine import (
    BLENDER_SCENE_CATALOG,
    render_blender_grade_scene,
)
from app.figure_factory.origin_engine import ORIGIN_PRESET_CATALOG, render_origin_plot
from app.providers.llm_image_provider import (
    ModelProvider,
    extract_json_object,
    settings_from_request_headers,
)
from app.qa.v5_renderer import _CJK_NO_LINE_START, _wrap_styled_spans


def test_editorial_card_splitting_and_metric_highlight():
    two_line = "基准对照：控制组均值为 78.2 ± 2.4%\n核心突破：新框架达 94.3%，相对提升 +16.1%"
    pts = split_editorial_points(two_line, max_points=2, max_chars=80)
    assert len(pts) == 2
    assert pts[0][0] == "基准对照"
    assert pts[1][0] == "核心突破"
    assert detect_highlight_metric(pts[1][1]) in ("94.3%", "+16.1%")
    assert detect_highlight_metric("显著优于对照（p < 0.001），吞吐加速 3.4×") in ("p < 0.001", "3.4×")


def test_cjk_kinsoku_prevents_leading_punctuation():
    img = Image.new("RGB", (400, 200), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    spans = [
        ("核心结论：", None, True, "#1A2029"),
        ("跨尺度特征融合在多组盲测实验中表现稳定，显著降低了系统误差、并提升了边界泛化鲁棒性。", None, False, "#242E3C"),
    ]
    lines = _wrap_styled_spans(draw, spans, 260, 14.0)
    assert len(lines) >= 2
    for line in lines[1:]:
        first_txt = "".join(seg[0] for seg in line).lstrip()
        if first_txt:
            assert first_txt[0] not in _CJK_NO_LINE_START, f"Kinsoku violation: line starts with {first_txt[0]!r}"


def test_extract_json_object_reasoning_and_fences():
    r1_out = """<think>
Let's plan 12 slides carefully. Make sure JSON is clean.
</think>
Here is the structured outline:
```json
{"title": "Multi-Scale Framework", "slides": [{"slide_no": 1, "layout_id": "pdf_p5_summary"}]}
```
Hope this helps!"""
    parsed = extract_json_object(r1_out)
    assert parsed is not None
    assert parsed["title"] == "Multi-Scale Framework"
    assert parsed["slides"][0]["layout_id"] == "pdf_p5_summary"


def test_multimodel_headers_anthropic_ollama_and_independent_figure_routing():
    base = Settings()

    # 1. Native Anthropic Claude for Word analysis + independent Gemini for figures
    s_claude_gemini = settings_from_request_headers(
        base,
        {
            "X-LLM-Provider": "anthropic",
            "X-LLM-Api-Key": "sk-ant-test-key",
            "X-LLM-Base-Url": "https://api.anthropic.com",
            "X-LLM-Model": "claude-sonnet-4-5",
            "X-Figure-Provider": "gemini",
            "X-Figure-Api-Key": "AIza-fig-key",
            "X-Figure-Model": "gemini-2.5-flash-image-preview",
        },
    )
    prov = ModelProvider(s_claude_gemini)
    assert prov.active_text_backend() == "anthropic"
    assert prov.active_image_backend() == "gemini"
    assert s_claude_gemini.anthropic_text_model == "claude-sonnet-4-5"
    assert s_claude_gemini.figure_model == "gemini-2.5-flash-image-preview"

    # 2. Local Ollama works without API key when localhost URL is provided
    s_ollama = settings_from_request_headers(
        base,
        {
            "X-LLM-Provider": "openai",
            "X-LLM-Base-Url": "http://127.0.0.1:11434/v1",
            "X-LLM-Model": "qwen2.5:14b",
        },
    )
    assert ModelProvider(s_ollama).active_text_backend() == "openai"

    # 3. Mock Anthropic Messages API JSON generation call
    mock_resp = MagicMock()
    mock_resp.raise_for_status.return_value = None
    mock_resp.json.return_value = {
        "content": [{"type": "text", "text": '```json\n{"status":"ok","engine":"claude"}\n```'}]
    }
    with patch("app.providers.llm_image_provider.httpx.Client") as mock_client_cls:
        mock_ctx = MagicMock()
        mock_ctx.post.return_value = mock_resp
        mock_client_cls.return_value.__enter__.return_value = mock_ctx

        out = prov.generate_json("Return JSON", "Analyze thesis")
        assert out == {"status": "ok", "engine": "claude"}
        call_kwargs = mock_ctx.post.call_args.kwargs
        assert call_kwargs["headers"]["x-api-key"] == "sk-ant-test-key"
        assert "anthropic-version" in call_kwargs["headers"]


def test_originpro_6_new_presets_and_svg_export(tmp_path: Path):
    new_presets = [
        "origin_bar_swarm_stat",
        "origin_dual_y_axis",
        "origin_violin_box",
        "origin_3d_surface",
        "origin_dose_response",
        "origin_multi_panel_word",
    ]
    catalog_ids = {item["id"] for item in ORIGIN_PRESET_CATALOG}
    for pid in new_presets:
        assert pid in catalog_ids
        png_p = tmp_path / f"{pid}.png"
        svg_p = tmp_path / f"{pid}.svg"
        render_origin_plot(pid, png_p, palette_id="custom_2E475D_7D96A8", dpi=150, output_svg=svg_p)
        assert png_p.exists() and png_p.stat().st_size > 8000
        assert svg_p.exists() and "<svg" in svg_p.read_text(encoding="utf-8", errors="ignore")[:500]


def test_word_multicolumn_mean_sd_table_extraction():
    tbl = ParsedTable(
        headers=["Method", "Accuracy (%)", "F1 Score (%)"],
        rows=[
            ["Baseline", "78.2 ± 2.4", "76.5 ± 2.1"],
            ["Ablation", "85.6 ± 1.8", "84.1 ± 1.6"],
            ["Ours", "94.3 ± 1.2", "93.8 ± 1.1"],
        ],
    )
    doc = ParsedDocument(
        title="Benchmark Study",
        raw_text="Experimental results p < 0.001",
        sections=[ParsedSection(heading="Results", content="Summary", tables=[tbl])],
    )
    extracted = _extract_numeric_series_from_text("Experimental results p < 0.001", doc)
    assert extracted["categories"] == ["Baseline", "Ablation", "Ours"]
    assert extracted["values"] == [78.2, 85.6, 94.3]
    assert extracted["errors"] == [2.4, 1.8, 1.2]
    assert len(extracted["series"]) == 2


def test_blender_3d_pbr_6_scenes_and_runnable_cycles_scripts(tmp_path: Path):
    assert len(BLENDER_SCENE_CATALOG) == 6
    for meta in BLENDER_SCENE_CATALOG:
        sid = meta["id"]
        png_p = tmp_path / f"{sid}.png"
        py_p = tmp_path / f"{sid}_blender.py"
        out_png, out_py = render_blender_grade_scene(
            sid,
            png_p,
            palette_id="custom_364654_8D7B68",
            width=480,
            height=300,
            export_bpy_path=py_p,
        )
        assert out_png.exists() and out_png.stat().st_size > 4000
        im = Image.open(out_png)
        assert im.mode == "RGBA"
        a_min, a_max = im.getchannel("A").getextrema()
        assert a_min == 0 and a_max > 180

        assert out_py is not None and out_py.exists()
        src = out_py.read_text(encoding="utf-8")
        ast.parse(src)
        assert "CYCLES" in src and "Principled BSDF" in src


def test_paper_figure_agent_blender_and_origin_svg_artifacts(tmp_path: Path):
    local_settings = Settings(llm_provider_mode="local", figure_provider_mode="local")
    agent = PaperFigureAgent(provider=ModelProvider(local_settings))

    res_3d = agent.generate_from_paper(
        paper_title="3D Layered Heterojunction Catalysts",
        raw_text="Layered 2D heterojunction with single-atom catalytic sites delivers 94.5% Faradaic efficiency.",
        parsed_doc=None,
        figure_type="graphical_abstract_ai",
        palette_id="custom_364654_8D7B68",
        discipline="materials_energy",
        output_dir=tmp_path / "fig3d",
        use_ai_image=False,
    )
    assert len(res_3d["figures"]) >= 1
    assert any("blender_py" in f.get("sources", {}) for f in res_3d["figures"])

    tbl = ParsedTable(
        headers=["Model", "Accuracy (%)", "Speedup"],
        rows=[
            ["Ctrl", "78.2 ± 2.4", "1.0 ± 0.1"],
            ["Base", "85.0 ± 1.7", "2.1 ± 0.2"],
            ["Ours", "94.3 ± 1.2", "3.6 ± 0.3"],
        ],
    )
    doc = ParsedDocument(
        title="Benchmark Comparison",
        raw_text="Model accuracy improved from 78.2 ± 2.4% to 94.3 ± 1.2% (p < 0.001).",
        sections=[ParsedSection(heading="Evaluation", content="Accuracy and Speedup", tables=[tbl])],
    )
    res_stat = agent.generate_from_paper(
        paper_title="Benchmark Comparison",
        raw_text="Model accuracy improved from 78.2 ± 2.4% to 94.3 ± 1.2% (p < 0.001).",
        parsed_doc=doc,
        figure_type="dual_metric_chart",
        palette_id="custom_2E475D_7D96A8",
        discipline="cs_engineering",
        output_dir=tmp_path / "figstat",
        use_ai_image=False,
    )
    assert len(res_stat["figures"]) >= 1
    first_sources = res_stat["figures"][0].get("sources", {})
    assert "csv" in first_sources and "svg" in first_sources
