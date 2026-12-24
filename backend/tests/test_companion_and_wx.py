"""Tests for Research Companion (emotional value) & Personal WeChat Mini Program APIs."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.main import app


client = TestClient(app)


def test_companion_daily_greeting_and_fortune() -> None:
    r_night = client.get("/api/companion/daily?hour=2&redraw=0")
    assert r_night.status_code == 200
    d_night = r_night.json()
    assert d_night["is_late_night"] is True
    assert "深夜" in d_night["greeting"]
    assert d_night["fortune"]["title"]
    assert len(d_night["fortune"]["suitable"]) >= 1
    assert len(d_night["fortune"]["avoid"]) >= 1

    r_morning = client.get("/api/companion/daily?hour=9&redraw=1")
    assert r_morning.status_code == 200
    d_morning = r_morning.json()
    assert d_morning["is_late_night"] is False


def test_translate_review_deterministic() -> None:
    empty = client.post("/api/companion/translate-review", json={"text": "x"})
    assert empty.status_code == 400

    resp = client.post(
        "/api/companion/translate-review",
        json={
            "text": (
                "The manuscript lacks proper control groups, sample size and statistical tests are unclear, "
                "and Figure 3 labels are too small to read."
            )
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["engine"] == "deterministic"
    assert len(data["core_points"]) >= 2
    assert "Dear Reviewer" in data["reply_en"]
    assert data["comfort_summary"]


def test_wx_login_milestone_and_badges() -> None:
    login = client.post("/api/wx/login", json={"code": "", "uid": "test_wx_user_001"})
    assert login.status_code == 200
    body = login.json()
    assert body["ok"] is True
    uid = body["uid"]
    assert uid == "test_wx_user_001"

    m1 = client.post("/api/wx/milestone", json={"uid": uid, "action": "chemdraw", "title": "C-N Coupling"})
    assert m1.status_code == 200
    assert m1.json()["saved_delta"] == 15

    m2 = client.post("/api/wx/milestone", json={"uid": uid, "action": "chemdraw", "title": "Suzuki Coupling"})
    assert m2.status_code == 200
    prof = m2.json()["profile"]
    assert prof["chemdraw_cnt"] >= 2
    badges = {b["id"]: b["unlocked"] for b in prof["badges"]}
    assert badges["first_step"] is True
    assert badges["chemdraw_fast"] is True

    get_prof = client.get(f"/api/wx/profile?uid={uid}")
    assert get_prof.status_code == 200
    assert get_prof.json()["profile"]["saved_minutes"] >= 30


def test_wx_quick_pptx_generation() -> None:
    outline = (
        "# 课题组周会实验进展汇报\n"
        "## 1. 研究背景与目标\n"
        "- 探索无溶剂球磨催化芳基 C–N 偶联绿色合成路径。\n"
        "## 2. 本周核心实验结果\n"
        "- 氯苯与哌啶在 Fe-N-C 催化下收率达到 91.4%。\n"
        "## 3. 下周计划\n"
        "- 扩展杂环底物并补充表征数据。\n"
    )
    resp = client.post(
        "/api/wx/quick-pptx",
        data={
            "text": outline,
            "deck_title": "课题组周会汇报",
            "template_pack_id": "editorial_precision",
            "palette_id": "lancet",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["slide_count"] >= 3
    assert data["pptx_url"].endswith(".pptx")
    dl_pptx = client.get(data["pptx_url"])
    assert dl_pptx.status_code == 200
    assert len(dl_pptx.content) > 5000
    if data.get("cover_preview_url"):
        dl_cov = client.get(data["cover_preview_url"])
        assert dl_cov.status_code == 200
        assert dl_cov.content[:4] == b"\x89PNG"
    assert isinstance(data.get("slide_preview_urls"), list)
    assert len(data["slide_preview_urls"]) >= 2


def test_wx_history_crud() -> None:
    uid = "test_wx_history_001"
    add = client.post(
        "/api/wx/history",
        json={
            "uid": uid,
            "kind": "chemdraw",
            "title": "塞来昔布成药性评估",
            "preview_url": "/api/artifacts/demo.png",
            "file_url": "/api/artifacts/demo.png",
            "filename": "celecoxib.png",
        },
    )
    assert add.status_code == 200
    assert add.json()["ok"] is True
    assert len(add.json()["items"]) >= 1

    lst = client.get(f"/api/wx/history?uid={uid}")
    assert lst.status_code == 200
    items = lst.json()["items"]
    assert any(it["title"] == "塞来昔布成药性评估" for it in items)


def test_known_compounds_and_chemdraw_properties() -> None:
    from rdkit import Chem

    from app.figure_factory.chem_grounding import _KNOWN_COMPOUNDS, compute_mol_properties

    assert len(_KNOWN_COMPOUNDS) >= 30
    for name, smi in _KNOWN_COMPOUNDS.items():
        mol = Chem.MolFromSmiles(smi)
        assert mol is not None, f"Invalid SMILES for {name}: {smi}"

    cele = compute_mol_properties(_KNOWN_COMPOUNDS["celecoxib"])
    assert cele is not None
    assert 375.0 <= cele["mw"] <= 390.0
    assert cele["lipinski_pass"] is True

    cb = compute_mol_properties(_KNOWN_COMPOUNDS["chlorobenzene"])
    assert cb is not None
    assert cb["formula"] == "C6H5Cl"

    resp = client.post(
        "/api/mechanism/generate",
        data={
            "mode": "chemdraw_local",
            "text": "氯苯（c1ccccc1Cl） + 哌啶（C1CCNCC1） → 1-苯基哌啶（c1ccc(N2CCCCC2)cc1），Fe-N-C，30 Hz, 90 min，91.4%",
            "style_preset": "chemdraw_acs",
        },
    )
    assert resp.status_code == 200
    ver = resp.json()["version"]
    mols = ver.get("molecules") or []
    assert len(mols) == 3
    assert all("formula" in m and "mw" in m and "qed" in m and "lipinski_pass" in m for m in mols)
