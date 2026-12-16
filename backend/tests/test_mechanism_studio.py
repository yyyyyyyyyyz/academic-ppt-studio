"""Tests for Text-to-Mechanism Blueprint Extraction, Dynamic Rendering, Multi-Format Export & Refinement."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.agents.mechanism_agent import MECHANISM_QUICK_EXAMPLES, MechanismAgent
from app.main import app


client = TestClient(app)


def test_mechanism_presets_endpoint() -> None:
    resp = client.get("/api/mechanism/presets")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["figure_types"]) == 5
    assert len(data["style_presets"]) == 4
    assert len(data["canvas_options"]) == 4
    assert len(data["quick_examples"]) == 4


def test_blueprint_extraction_for_all_quick_examples() -> None:
    for ex in MECHANISM_QUICK_EXAMPLES:
        resp = client.post(
            "/api/mechanism/blueprint",
            data={
                "text": ex["text"],
                "title": ex["title"],
                "figure_type": ex["figure_type"],
                "style_preset": ex["style_preset"],
                "canvas_aspect": ex["canvas_aspect"],
                "palette_id": "editorial_cool",
                "label_mode": "short_labels",
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        bp = body["blueprint"]
        assert body["session_id"].startswith("mech_")
        assert len(bp["zones"]) >= 2
        assert len(bp["nodes"]) >= 3
        assert len(bp["edges"]) >= 1
        assert len(bp["steps"]) >= 3
        assert bp["legend_zh"] and bp["legend_en"]
        assert "print-ready" in bp["compiled_prompt"]

        if ex["id"] in ("kras_sotorasib", "cn_coupling_chemdraw"):
            assert len(bp["compounds"]) >= 1


def test_render_all_five_mechanism_figure_types() -> None:
    cases = [
        ("pathway_mechanism", "biorender_clean", MECHANISM_QUICK_EXAMPLES[0]["text"], "16:9", ["svg", "pdf", "pptx", "cdxml"]),
        ("blender_delivery", "blender_3d", MECHANISM_QUICK_EXAMPLES[1]["text"], "16:9", ["svg", "pdf", "pptx", "blender_py"]),
        ("chemdraw_reaction", "chemdraw_acs", MECHANISM_QUICK_EXAMPLES[2]["text"], "16:9", ["svg", "pdf", "pptx", "cdxml"]),
        ("review_multipanel", "nature_hybrid", MECHANISM_QUICK_EXAMPLES[3]["text"], "4:3", ["svg", "pdf", "pptx"]),
        ("experimental_workflow", "biorender_clean", "构建模型 -> 药物处理 -> 流式细胞术与蛋白免疫印迹 -> 统计定量验证", "1:1", ["svg", "pdf", "pptx"]),
    ]
    for ftype, style, text, aspect, expected_exts in cases:
        bp_resp = client.post(
            "/api/mechanism/blueprint",
            data={
                "text": text,
                "figure_type": ftype,
                "style_preset": style,
                "canvas_aspect": aspect,
                "palette_id": "editorial_cool",
            },
        )
        assert bp_resp.status_code == 200
        bp_data = bp_resp.json()

        r_resp = client.post(
            "/api/mechanism/render",
            json={
                "session_id": bp_data["session_id"],
                "blueprint": bp_data["blueprint"],
                "palette_id": "editorial_cool",
                "render_engine": "vector_hybrid",
            },
        )
        assert r_resp.status_code == 200
        ver = r_resp.json()["version"]
        assert ver["version_no"] == 1
        assert ver["png_url"]

        png_http = client.get(ver["png_url"])
        assert png_http.status_code == 200
        assert len(png_http.content) > 5000

        for ext in expected_exts:
            assert ext in ver["source_urls"], f"Missing {ext} for {ftype}"
            src_http = client.get(ver["source_urls"][ext])
            assert src_http.status_code == 200
            assert len(src_http.content) > 100


def test_iterative_refinement_preserves_history_and_updates_blueprint() -> None:
    ex = MECHANISM_QUICK_EXAMPLES[0]
    bp_resp = client.post(
        "/api/mechanism/blueprint",
        data={
            "text": ex["text"],
            "title": ex["title"],
            "figure_type": ex["figure_type"],
            "style_preset": ex["style_preset"],
        },
    )
    sess_id = bp_resp.json()["session_id"]
    bp = bp_resp.json()["blueprint"]
    init_count = len(bp["nodes"])

    v1 = client.post(
        "/api/mechanism/render",
        json={"session_id": sess_id, "blueprint": bp, "render_engine": "vector_hybrid"},
    ).json()
    assert v1["version"]["version_no"] == 1

    # Round 2 refinement: add Caspase-3 node + switch to unlabeled overlay
    v2_resp = client.post(
        "/api/mechanism/refine",
        json={
            "session_id": sess_id,
            "blueprint": v1["blueprint"],
            "feedback": "新增 Caspase-3 凋亡节点，并转为无字底图方便后期排版",
            "base_version_rel_path": v1["version"]["rel_path"],
            "render_engine": "vector_hybrid",
        },
    )
    assert v2_resp.status_code == 200
    v2 = v2_resp.json()
    assert v2["version"]["version_no"] == 2
    assert len(v2["versions"]) == 2
    assert v2["blueprint"]["label_mode"] == "unlabeled_overlay"
    assert len(v2["blueprint"]["nodes"]) == init_count + 1
    assert "STRICTLY ZERO TEXT" in v2["blueprint"]["compiled_prompt"]


def test_mechanism_agent_deterministic_fallback_handles_empty_custom_text() -> None:
    agent = MechanismAgent()
    bp, eng = agent.extract_blueprint(
        text="药物干预靶点蛋白促进线粒体自噬",
        figure_type="pathway_mechanism",
        style_preset="biorender_clean",
    )
    assert eng == "local_mechanism"
    assert any(n["icon_type"] == "mitochondria" for n in bp["nodes"])
