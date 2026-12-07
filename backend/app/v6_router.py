"""Academic Studio v6.0 FastAPI Router — 4 Paradigms, SSE Adversarial Planning, 24-Chart Studio,
Deep Washer Pro, Dual-Channel Chart Reconstructor, 3-Round Self-Heal & Indie Monetization."""

from __future__ import annotations

import io
import json
import os
import re
import shutil
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import StreamingResponse
from PIL import Image
from pydantic import BaseModel, Field

from app.analytics import FunnelTracker, VALID_FUNNEL_EVENTS
from app.billing import BillingError, BillingStore, default_billing_db_path
from app.builder.ppt_core import compile_deck_to_pptx
from app.builder.v5_layouts import get_v5_figure_box
from app.config import get_settings
from app.providers.llm_image_provider import ModelProvider, settings_from_request_headers
from app.qa.slide_renderer import render_slide_preview_png
from app.templates import get_template_pack
from app.schemas.deck_spec import (
    ArchetypeId,
    AssetQAResult,
    CoverTemplateId,
    DeckMeta,
    DeckSpec,
    DesignStyle,
    DisciplineId,
    EngineType,
    FigureAsset,
    FigureBoxIn,
    FigureSpec,
    InsightItem,
    KpiItem,
    LayoutId,
    ScenarioType,
    SlideSpec,
    SlideType,
    TableData,
    TemplatePackId,
)
from billing.redeem_codes import RedeemCodeManager, get_indie_pricing_config
from engines.chart_recommender import CHART_CATALOG_V6, PURPOSE_GROUPS, recommend_charts_for_table
from engines.chart_reconstructor import reconstruct_chart_data
from engines.collage_composer import compose_scientific_collage
from engines.figure_washer_pro import wash_figure_pro
from engines.paradigm_components import render_paradigm_component_png
from engines.plot_engine import CHART_COLOR_PRESET_CATALOG, export_single_slide_chart_pptx, render_chart_v6
from engines.stats_engine import analyze_table_stats
from parsers.docx_extractor import (
    extract_from_docx,
    extract_from_pdf,
    extract_from_plain_text,
    parse_tabular_file,
)
from planner.multi_agent_planner import DeckSpecV6, FigureAssetV6, KpiAnchorV6, SlideV6, SpeakerNotesV6, TablePayloadV6, build_theme_v6, plan_deck_v6
from planner.paradigm_detector import PARADIGM_IDS, PARADIGM_PROFILES, SCENE_CATALOG, get_paradigm, list_paradigms_payload
from qa.visual_self_heal import run_visual_self_heal
from renderer.pptx_compiler import compile_deck_v6_to_pptx, render_slide_v6_preview


v6_router = APIRouter(prefix="/api/v6", tags=["v6"])

PARADIGM_SHOWCASE_VERSION = "v6_4_1_paradigms_r1"

MAX_DOC_UPLOAD_BYTES = 20 * 1024 * 1024   # Word / PDF <= 20 MB
MAX_IMAGE_UPLOAD_BYTES = 10 * 1024 * 1024  # Image <= 10 MB
MAX_TABLE_UPLOAD_BYTES = 5 * 1024 * 1024   # CSV / XLSX <= 5 MB
SIZE_LIMIT_FRIENDLY_MSG = "文件较大，建议截取核心章节或直接上传关键页截图。"
SCANNED_PDF_FRIENDLY_MSG = "检测到扫描版 PDF（无可选文本层），建议直接截图上传至「文献拆图」或「深度洗图重标」处理。"


def _funnel_tracker() -> FunnelTracker:
    st = _settings()
    return FunnelTracker(st.repo_root / "data" / "funnel_stats.json")


def _check_bytes_limit(data: Optional[bytes], max_bytes: int, label: str) -> None:
    if data is not None and len(data) > max_bytes:
        mb = max(1, max_bytes // (1024 * 1024))
        raise HTTPException(
            status_code=413,
            detail=f"{label}超过 {mb} MB 上限：{SIZE_LIMIT_FRIENDLY_MSG}",
        )


def _settings():
    return get_settings(ensure_dirs=True)


def _billing_mgr() -> RedeemCodeManager:
    st = _settings()
    return RedeemCodeManager(BillingStore(default_billing_db_path(st.repo_root)))


def _artifact_url(abs_path: Path | str, bust: str = "") -> str:
    st = _settings()
    p = Path(abs_path).resolve()
    root = st.artifacts_root.resolve()
    try:
        rel = p.relative_to(root).as_posix()
    except ValueError:
        return ""
    u = f"/api/artifacts/{rel}"
    return f"{u}?v={bust}" if bust else u


def _resolve_rel(rel_path: str) -> Path:
    st = _settings()
    clean = (rel_path or "").strip().split("?", 1)[0].lstrip("/")
    if clean.startswith("api/artifacts/"):
        clean = clean[len("api/artifacts/") :]
    target = (st.artifacts_root / clean).resolve()
    root = st.artifacts_root.resolve()
    if root not in target.parents and target != root:
        raise HTTPException(status_code=403, detail="Invalid artifact path")
    if not target.is_file():
        raise HTTPException(status_code=404, detail="Artifact image not found")
    return target


def _provider_from_request(request: Request) -> ModelProvider:
    base = _settings()
    hdrs = dict(request.headers)
    req_settings = settings_from_request_headers(base, hdrs)
    return ModelProvider(req_settings)


# ---------------------------------------------------------------------------
# 4 Unmistakable High-Craft Paradigm Showcase Plates (Homepage v6.0)
# ---------------------------------------------------------------------------

def ensure_paradigm_showcase_plates(artifacts_root: Optional[Path] = None, force: bool = False) -> List[Dict[str, Any]]:
    """Build 4 unmistakably distinct high-craft v6.0 showcase plates — one per scientific paradigm."""
    root = Path(artifacts_root) if artifacts_root else _settings().artifacts_root
    out_dir = root / "decks" / "paradigm_showcase_v6"
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = out_dir / ".version"
    stale = force or (not stamp.is_file()) or (stamp.read_text(encoding="utf-8").strip() != PARADIGM_SHOWCASE_VERSION)

    specs_meta = {
        "life_med": {
            "title": "肿瘤微环境 CD8+ T 细胞重编程使抑瘤应答率提升 2.3 倍",
            "caption": "暗底荧光高清增强（严保 20 µm 比例尺）+ 雨云显著性检验",
            "kpi": ("+128%", "效应 T 细胞浸润 (p < 0.001)"),
            "bullets": [
                "暗底荧光自动去雾并严保 20 µm 比例尺",
                "正态与方差齐性预检自动匹配非参数检验",
                "审稿人视角：自动核查样本量 n 与阴阳性对照",
            ],
            "layout_id": "dual_figure_compare",
            "chart_type": "raincloud_plot",
            "headers": ["Group", "CD8+ T Cell (%)"],
            "rows": [["Ctrl", "24.5 ± 3.1"], ["PD-1", "46.2 ± 4.2"], ["Combo", "82.6 ± 3.5"]],
        },
        "chem_mat": {
            "title": "双功能配体 L2 催化常压偶联产率达 94.5%（选择性 > 99%）",
            "caption": "ChemDraw 原生可拆反应式 + 条件筛选最优工况高亮",
            "kpi": ("94.5%", "最优工况收率 (TOF +28.4%)"),
            "bullets": [
                "分子、反应箭头与催化条件全独立可拖动",
                "条件筛选三线表高亮最优工况与空白对照",
                "电镜/表征比例尺严保与动力学误差带闭环",
            ],
            "layout_id": "dual_figure_compare",
            "chart_type": "bar_swarm_sig",
            "headers": ["Condition", "Yield (%)"],
            "rows": [["Blank", "4.2 ± 0.8"], ["L1 (80°C)", "64.2 ± 2.4"], ["L2 (60°C)", "94.5 ± 1.3"]],
        },
        "cs_eng": {
            "title": "稀疏跨模态门控架构使推理延迟降低 56.8%，精度达 94.6%",
            "caption": "ELK 原生矢量架构图 + SOTA 帕累托精度/延迟对标",
            "kpi": ("94.6%", "Top-1 Acc · 延迟 18.4 ms"),
            "bullets": [
                "节点与连接线全原生可改，支持一键换色",
                "SOTA 对标表自动最优加粗、次优下划线",
                "审稿人追问：消融充分性、显存开销与 OOD 边界",
            ],
            "layout_id": "dual_figure_compare",
            "chart_type": "pareto_scatter",
            "headers": ["Model", "Accuracy (%)", "Latency (ms)"],
            "rows": [["Baseline", "81.2", "42.6"], ["Dense-SOTA", "89.4", "36.2"], ["Ours (Sparse)", "94.6", "18.4"]],
        },
        "econ_soc": {
            "title": "数字基建冲击使企业 TFP 净增 +8.6%（融资约束中介占比 46%）",
            "caption": "原生中介/调节路径图 + DID 平行趋势实证曲线",
            "kpi": ("+8.6%", "政策净效应 (p < 0.001 ***)"),
            "bullets": [
                "自动规范括号标准误、星号显著性与 FE 行",
                "中介与调节路径系数全原生矢量可编辑",
                "审稿人追问：内生性识别（IV/DID）与异质性检验",
            ],
            "layout_id": "dual_figure_compare",
            "chart_type": "parallel_trends",
            "headers": ["Event Time", "Beta"],
            "rows": [["t-3", "0.004 ± 0.015"], ["t-2", "-0.006 ± 0.014"], ["t-1", "0.002 ± 0.013"], ["t+1", "0.052 ± 0.016"], ["t+2", "0.074 ± 0.017"], ["t+3", "0.086 ± 0.018"]],
        },
    }

    plates: List[Dict[str, Any]] = []
    for pid in PARADIGM_IDS:
        prof = PARADIGM_PROFILES[pid]
        cfg = specs_meta[pid]
        plate_png = out_dir / f"{pid}.png"

        if stale or not plate_png.is_file() or plate_png.stat().st_size < 10_000:
            sub_dir = out_dir / f"_assets_{pid}"
            sub_dir.mkdir(parents=True, exist_ok=True)
            comp_png = sub_dir / "comp.png"
            chart_png = sub_dir / "chart.png"
            render_paradigm_component_png(pid, comp_png, palette_id=prof.default_palette_id)
            render_chart_v6(
                cfg["chart_type"],
                cfg["headers"],
                cfg["rows"],
                output_png=chart_png,
                palette_id=prof.default_palette_id,
                width_in=5.85,
                height_in=3.65,
                dpi=220,
            )
            with Image.open(comp_png) as im1:
                w1, h1 = im1.size
            with Image.open(chart_png) as im2:
                w2, h2 = im2.size
            slide = SlideV6(
                slide_id=f"SHOW_{pid}",
                layout_id="dual_figure_compare",
                action_title=cfg["title"][:42],
                kpi_anchor=KpiAnchorV6(value=cfg["kpi"][0], label=cfg["kpi"][1]),
                bullets=cfg["bullets"][:3],
                footer_note=f"Academic Studio v6.4 · {prof.name} · {prof.exclusive_component_label}",
                figure_assets=[
                    FigureAssetV6(asset_id=f"c_{pid}", image_path=str(comp_png), img_w_px=w1, img_h_px=h1, caption=prof.exclusive_component_label[:26]),
                    FigureAssetV6(asset_id=f"d_{pid}", image_path=str(chart_png), img_w_px=w2, img_h_px=h2, caption=f"确定性统计绘图 · {cfg['kpi'][0]}"),
                ],
                speaker_notes=SpeakerNotesV6(oral_script=cfg["caption"], reviewer_qa=[]),
            )
            deck_show = DeckSpecV6(
                deck_id=f"show_{pid}",
                title=cfg["title"],
                scene="defense",
                paradigm=pid,  # type: ignore[arg-type]
                theme=build_theme_v6(prof.default_palette_id, prof.default_template_id),
                slides=[slide],
            )
            render_slide_v6_preview(deck_show, slide, 1, plate_png)

        plates.append(
            {
                "paradigm_id": pid,
                "name": prof.name,
                "short_name": prof.short_name,
                "monogram": prof.monogram,
                "tagline": prof.tagline,
                "palette_id": prof.default_palette_id,
                "template_id": prof.default_template_id,
                "exclusive_component_label": prof.exclusive_component_label,
                "caption": cfg["caption"],
                "preview_url": _artifact_url(plate_png, bust=PARADIGM_SHOWCASE_VERSION),
            }
        )

    if stale:
        stamp.write_text(PARADIGM_SHOWCASE_VERSION, encoding="utf-8")
    return plates


# ---------------------------------------------------------------------------
# Bridge DeckSpecV6 -> Existing Studio DeckSpec (100% Backward Compatible)
# ---------------------------------------------------------------------------

def deck_v6_to_studio_deck(deck_v6: DeckSpecV6) -> DeckSpec:
    """Bridge DeckSpecV6 into the existing 3-column Studio DeckSpec so all 5 Morandi templates,
    live slide editing, palette broadcasting, and PPTX export work seamlessly together."""
    prof = get_paradigm(deck_v6.paradigm)
    scene_map = {
        "proposal": ScenarioType.midterm,
        "group_meeting": ScenarioType.group_meeting,
        "defense": ScenarioType.defense,
        "paper_reading": ScenarioType.literature_review,
    }
    layout_map = {
        "asymmetric_63_37": LayoutId.pdf_left_hero_fig_right_3stack,
        "dual_figure_compare": LayoutId.pdf_dual_header_fig_cards,
        "multi_panel_grid": LayoutId.pdf_banner_dualfig_bottom,
        "horizontal_pipeline": LayoutId.pdf_ascending_4step_timeline,
        "academic_three_line_table": LayoutId.three_line_table,
        "versus_split": LayoutId.pdf_butterfly_vs,
    }
    tpl_id = TemplatePackId(deck_v6.theme.template_id) if deck_v6.theme.template_id in {t.value for t in TemplatePackId} else TemplatePackId.editorial_precision
    pack = get_template_pack(tpl_id)
    slides_out: List[SlideSpec] = []

    nav_tabs = ["背景问题|Problem", "方法架构|Methods", "核心证据|Evidence", "对照验证|Benchmarks", "机制互证|Mechanism", "总结展望|Outlook"]
    for idx, sp in enumerate(deck_v6.slides, start=1):
        qa_str = "\n".join(f"[评委高危追问 {qi+1}] {qa.question}\n[防御话术] {qa.defense_answer}" for qi, qa in enumerate(sp.speaker_notes.reviewer_qa))
        notes_full = "\n\n".join(x for x in (sp.speaker_notes.oral_script, sp.speaker_notes.method_details, qa_str) if x)
        insights = [
            InsightItem(index=f"0{bi + 1}", heading=f"要点 0{bi + 1}", body=b, highlight="")
            for bi, b in enumerate(sp.bullets[:3])
        ]
        if not insights:
            insights = [InsightItem(index="01", heading="核心结论", body=sp.action_title[:32], highlight="")]
        kpis = []
        if sp.kpi_anchor and sp.kpi_anchor.value:
            kpis.append(KpiItem(value=sp.kpi_anchor.value, label=sp.kpi_anchor.label or "核心指标", color_token="s1"))

        bound_chart_type = sp.data_binding.chart_type if sp.data_binding else None
        assets = []
        for ai, fa in enumerate(sp.figure_assets):
            assets.append(
                FigureAsset(
                    asset_id=fa.asset_id,
                    engine=EngineType.uploaded_image,
                    label=fa.caption[:24],
                    preset=bound_chart_type if ai == 0 else None,
                    png_path=fa.image_path,
                    qa_result=AssetQAResult(vlm_aesthetic_score=9.5, passed=True),
                )
            )
        lid = layout_map.get(sp.layout_id, LayoutId.pdf_left_hero_fig_right_3stack)
        fig_box = get_v5_figure_box(lid, pack.header_variant)
        fig_spec = None
        if assets:
            fig_spec = FigureSpec(
                figure_id=f"fig_v6_{idx:02d}",
                archetype=ArchetypeId.A06,
                visual_story_scale="v6_native",
                box_in=fig_box,
                assets=assets,
                caption=sp.figure_assets[0].caption[:68],
                overall_qa_score=9.5,
                qa_passed=True,
            )
        td = None
        if sp.table_data and sp.table_data.headers:
            td = TableData(headers=sp.table_data.headers, rows=sp.table_data.rows, caption=sp.table_data.footnote)
        elif sp.data_binding and sp.data_binding.table_headers and sp.data_binding.table_rows:
            td = TableData(headers=sp.data_binding.table_headers, rows=sp.data_binding.table_rows, caption=sp.action_title[:48])

        slides_out.append(
            SlideSpec(
                slide_no=idx,
                slide_type=SlideType.content,
                layout_id=lid,
                header_variant=pack.header_variant,
                section_name=nav_tabs[min(idx - 1, len(nav_tabs) - 1)].split("|")[0],
                eyebrow=f"{prof.short_name} · {sp.layout_id}",
                title=sp.action_title,
                takeaway=sp.bullets[0] if sp.bullets else sp.action_title,
                nav_sections=nav_tabs,
                active_nav_idx=min(idx - 1, len(nav_tabs) - 1),
                insights=insights,
                kpis=kpis,
                table_data=td,
                figure_spec=fig_spec,
                speaker_notes=notes_full,
            )
        )

    return DeckSpec(
        meta=DeckMeta(
            deck_id=deck_v6.deck_id,
            deck_title=deck_v6.title,
            author="Academic Studio v6.4",
            affiliation=f"{prof.name} · {deck_v6.scene}",
            scenario=scene_map.get(deck_v6.scene, ScenarioType.defense),
            target_slide_count=len(slides_out),
            palette_id=deck_v6.theme.palette_id,
            discipline=DisciplineId(prof.legacy_discipline_id),
            design_style=pack.design_style,
            cover_template=pack.cover_template,
            template_pack_id=pack.id,
            monogram=prof.monogram,
            major_label=prof.short_name,
            is_proposal=(deck_v6.scene == "proposal"),
        ),
        slides=slides_out,
    )


def _render_studio_template_outputs(studio_deck: DeckSpec, work_dir: Path, bust: str) -> Tuple[Dict[str, str], Path]:
    """Render template-faithful 1920x1080 previews + native .pptx honoring user-selected 01-05 template."""
    previews_dir = work_dir / "studio_previews"
    previews_dir.mkdir(parents=True, exist_ok=True)
    preview_map: Dict[str, str] = {}
    for sl in studio_deck.slides:
        p_out = previews_dir / f"slide_{sl.slide_no:02d}.png"
        render_slide_preview_png(sl, studio_deck, p_out)
        preview_map[f"slide_{sl.slide_no:02d}"] = _artifact_url(p_out, bust=bust)
    pptx_out = work_dir / f"{studio_deck.meta.deck_id}.pptx"
    compile_deck_to_pptx(studio_deck, pptx_out)
    return preview_map, pptx_out


# ---------------------------------------------------------------------------
# API Endpoints
# ---------------------------------------------------------------------------

@v6_router.get("/paradigms")
def api_v6_paradigms() -> Dict[str, Any]:
    return {
        "version": "6.3.0",
        "paradigms": list_paradigms_payload(),
        "scenes": SCENE_CATALOG,
        "chart_purposes": PURPOSE_GROUPS,
        "chart_catalog": CHART_CATALOG_V6,
        "chart_color_presets": CHART_COLOR_PRESET_CATALOG,
        "pricing": get_indie_pricing_config(),
    }


@v6_router.get("/showcase/paradigms")
def api_v6_showcase_paradigms() -> Dict[str, Any]:
    plates = ensure_paradigm_showcase_plates()
    return {"plates": plates, "version": PARADIGM_SHOWCASE_VERSION}


@v6_router.post("/plan")
async def api_v6_plan(
    request: Request,
    scene: str = Form(default="defense"),
    raw_text: str = Form(default=""),
    title: str = Form(default=""),
    paradigm_override: str = Form(default=""),
    palette_id: str = Form(default=""),
    template_id: str = Form(default=""),
    file: Optional[UploadFile] = File(default=None),
) -> Dict[str, Any]:
    """Run full v6.0 pipeline (Multi-signal extract -> 4-Paradigm -> Atomize/Mine -> Adversarial Plan -> 3-Round Self-Heal)."""
    st = _settings()
    provider = _provider_from_request(request)
    session_id = f"v6_{uuid.uuid4().hex[:10]}"
    work_dir = st.decks_root / session_id
    work_dir.mkdir(parents=True, exist_ok=True)

    doc = await _extract_request_document(file=file, raw_text=raw_text, title=title, img_dir=work_dir / "doc_imgs")
    deck_v6 = plan_deck_v6(
        doc,
        scene=scene,
        paradigm_override=paradigm_override or None,
        palette_id=palette_id or None,
        template_id=template_id or None,
        provider=provider,
    )
    deck_v6.deck_id = session_id
    heal_res = run_visual_self_heal(deck_v6, work_dir, max_rounds=3, provider=provider)
    (work_dir / "deck_v6.json").write_text(deck_v6.model_dump_json(indent=2), encoding="utf-8")

    bust = uuid.uuid4().hex[:6]
    studio_deck = deck_v6_to_studio_deck(deck_v6)
    (work_dir / "deck_spec.json").write_text(studio_deck.model_dump_json(by_alias=True, indent=2), encoding="utf-8")
    preview_map, studio_pptx = _render_studio_template_outputs(studio_deck, work_dir, bust=bust)
    return {
        "session_id": session_id,
        "deck_v6": deck_v6.model_dump(),
        "deck_spec": studio_deck.model_dump(by_alias=True),
        "artifact_urls": preview_map,
        "pptx_url": _artifact_url(studio_pptx, bust=bust),
        "audit": heal_res["audit"],
        "heal_history": heal_res["heal_history"],
        "paradigm_info": list_paradigms_payload(),
    }


@v6_router.post("/plan/stream")
async def api_v6_plan_stream(
    request: Request,
    scene: str = Form(default="defense"),
    raw_text: str = Form(default=""),
    title: str = Form(default=""),
    paradigm_override: str = Form(default=""),
    palette_id: str = Form(default=""),
    template_id: str = Form(default=""),
    use_free_trial: bool = Form(default=False),
    file: Optional[UploadFile] = File(default=None),
):
    """SSE real-time 6-stage progress streaming for v6.0 creation flow (plus 1-time capped guest trial)."""
    st = _settings()
    provider = _provider_from_request(request)
    trial_max_slides: Optional[int] = None
    trial_remaining_after: Optional[int] = None
    if use_free_trial:
        client_ip = _client_ip_from_request(request)
        fp = (request.headers.get("X-Device-Fingerprint") or "").strip()[:128]
        store = BillingStore(default_billing_db_path(st.repo_root))
        if not store.consume_guest_trial(client_ip, fp, detail=f"stream:{(file.filename if file else 'text')[:60]}", limit=1):
            raise HTTPException(
                status_code=402,
                detail="免费试跑额度已用完（限 1 次）。请在「模型」中填写自有 API Key（免费）或激活 Pro 兑换码继续使用。",
            )
        trial_max_slides = 6
        trial_remaining_after = 0

    session_id = f"v6_{uuid.uuid4().hex[:10]}"
    work_dir = st.decks_root / session_id
    work_dir.mkdir(parents=True, exist_ok=True)
    file_bytes = await file.read() if file else None
    file_name = (file.filename or "") if file else ""
    _check_bytes_limit(file_bytes, MAX_DOC_UPLOAD_BYTES, "上传文档")

    def _sse(event: str, data: Dict[str, Any]) -> str:
        return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"

    def _gen():
        events_buf: List[Tuple[str, str, int]] = []

        def _cb(stage: str, msg: str, pct: int) -> None:
            events_buf.append((stage, msg, pct))

        yield _sse("progress", {"stage": "extract", "message": "正在解析文稿结构、表格与插图上下文...", "percent": 15})
        doc = _extract_bytes_document(file_bytes=file_bytes, file_name=file_name, raw_text=raw_text, title=title, img_dir=work_dir / "doc_imgs")
        yield _sse("progress", {"stage": "plan", "message": "正在规划章节与学术版式...", "percent": 42})
        deck_v6 = plan_deck_v6(
            doc,
            scene=scene,
            paradigm_override=paradigm_override or None,
            palette_id=palette_id or None,
            template_id=template_id or None,
            provider=provider,
            progress_cb=_cb,
        )
        if trial_max_slides is not None and len(deck_v6.slides) > trial_max_slides:
            deck_v6.slides = deck_v6.slides[:trial_max_slides]
        deck_v6.deck_id = session_id
        for stg, msg, pct in events_buf:
            yield _sse("progress", {"stage": stg, "message": msg, "percent": pct})
        events_buf.clear()

        yield _sse("progress", {"stage": "plot", "message": "正在渲染高分辨率统计图表与页面预览...", "percent": 75})
        heal_res = run_visual_self_heal(deck_v6, work_dir, max_rounds=1 if trial_max_slides else 3, provider=provider, progress_cb=_cb)
        for stg, msg, pct in events_buf:
            yield _sse("progress", {"stage": stg, "message": msg, "percent": pct})

        (work_dir / "deck_v6.json").write_text(deck_v6.model_dump_json(indent=2), encoding="utf-8")
        studio_deck = deck_v6_to_studio_deck(deck_v6)
        (work_dir / "deck_spec.json").write_text(studio_deck.model_dump_json(by_alias=True, indent=2), encoding="utf-8")
        bust = uuid.uuid4().hex[:6]
        preview_map, studio_pptx = _render_studio_template_outputs(studio_deck, work_dir, bust=bust)
        yield _sse("progress", {"stage": "done", "message": "全部页面编译完成", "percent": 100})
        yield _sse(
            "done",
            {
                "session_id": session_id,
                "deck_v6": deck_v6.model_dump(),
                "deck_spec": studio_deck.model_dump(by_alias=True),
                "artifact_urls": preview_map,
                "pptx_url": _artifact_url(studio_pptx, bust=bust),
                "audit": heal_res["audit"],
                "heal_history": heal_res["heal_history"],
                "trial_used": bool(use_free_trial),
                "trial_remaining": trial_remaining_after,
            },
        )

    return StreamingResponse(_gen(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


def _extract_bytes_document(
    *,
    file_bytes: Optional[bytes],
    file_name: str,
    raw_text: str,
    title: str,
    img_dir: Path,
):
    _check_bytes_limit(file_bytes, MAX_DOC_UPLOAD_BYTES, "上传文档")
    ext = Path(file_name or "").suffix.lower()
    if file_bytes and ext == ".docx":
        return extract_from_docx(file_bytes, image_out_dir=img_dir, title_hint=title or Path(file_name).stem)
    if file_bytes and ext == ".pdf":
        doc = extract_from_pdf(file_bytes, title_hint=title or Path(file_name).stem)
        if len((doc.raw_text or "").strip()) < 30 and not raw_text.strip():
            raise HTTPException(status_code=422, detail=SCANNED_PDF_FRIENDLY_MSG)
        return doc
    if file_bytes and not raw_text.strip():
        decoded = file_bytes.decode("utf-8", errors="ignore")
        return extract_from_plain_text(decoded, title_hint=title or Path(file_name).stem)
    return extract_from_plain_text(raw_text, title_hint=title)


async def _extract_request_document(*, file: Optional[UploadFile], raw_text: str, title: str, img_dir: Path):
    fbytes = await file.read() if file else None
    fname = (file.filename or "") if file else ""
    return _extract_bytes_document(file_bytes=fbytes, file_name=fname, raw_text=raw_text, title=title, img_dir=img_dir)


# ---------------------------------------------------------------------------
# Engine 2: 24-Chart Multi-Morphology Studio Endpoints
# ---------------------------------------------------------------------------

class ChartRecommendReq(BaseModel):
    headers: List[str]
    rows: List[List[str]]


class ChartRenderReq(BaseModel):
    chart_type: str = "bar_swarm_sig"
    headers: List[str]
    rows: List[List[str]]
    palette_id: str = "custom_2E475D_7D96A8"
    color_preset: str = "nature_editorial"
    custom_colors: Optional[List[str]] = None
    sig_mode: str = "cld"
    title: str = ""
    ylabel: str = ""
    width_in: float = 6.4
    height_in: float = 3.8
    transparent: bool = False
    native_chart_mode: bool = False
    dpi: int = 300


@v6_router.post("/charts/parse-table")
async def api_v6_parse_table(
    pasted_text: str = Form(default=""),
    file: Optional[UploadFile] = File(default=None),
) -> Dict[str, Any]:
    fbytes = await file.read() if file else None
    _check_bytes_limit(fbytes, MAX_TABLE_UPLOAD_BYTES, "数据表格")
    fname = (file.filename or "") if file else ""
    tbl = parse_tabular_file(filename=fname, file_bytes=fbytes, pasted_text=pasted_text)
    rec = recommend_charts_for_table(tbl.headers, tbl.rows)
    stats = analyze_table_stats(tbl.headers, tbl.rows)
    return {
        "table": tbl.to_dict(),
        "recommendation": rec,
        "stats": stats,
    }


@v6_router.post("/charts/recommend")
def api_v6_chart_recommend(req: ChartRecommendReq) -> Dict[str, Any]:
    return {
        "recommendation": recommend_charts_for_table(req.headers, req.rows),
        "stats": analyze_table_stats(req.headers, req.rows),
    }


@v6_router.post("/charts/render")
def api_v6_chart_render(req: ChartRenderReq) -> Dict[str, Any]:
    import hashlib

    st = _settings()
    eff_dpi = max(150, min(600, req.dpi))
    cache_payload = json.dumps(
        {
            "v": 2,
            "chart_type": req.chart_type,
            "headers": req.headers,
            "rows": req.rows,
            "palette_id": req.palette_id,
            "color_preset": req.color_preset,
            "custom_colors": req.custom_colors or [],
            "sig_mode": req.sig_mode,
            "title": req.title or "",
            "ylabel": req.ylabel or "",
            "width_in": round(float(req.width_in), 2),
            "height_in": round(float(req.height_in), 2),
            "dpi": eff_dpi,
            "native_chart_mode": bool(req.native_chart_mode),
        },
        ensure_ascii=False,
        sort_keys=True,
    )
    cache_hash = hashlib.sha256(cache_payload.encode("utf-8")).hexdigest()[:16]
    run_id = f"cache_{cache_hash}"
    out_dir = st.artifacts_root / "v6_charts" / run_id
    out_dir.mkdir(parents=True, exist_ok=True)

    png_p = out_dir / f"{req.chart_type}.png"
    png_trans_p = out_dir / f"{req.chart_type}_transparent.png"
    svg_p = out_dir / f"{req.chart_type}.svg"
    pdf_p = out_dir / f"{req.chart_type}.pdf"
    csv_p = out_dir / f"{req.chart_type}.csv"
    pptx_p = out_dir / f"{req.chart_type}.pptx"
    meta_p = out_dir / "meta.json"

    if meta_p.is_file() and png_p.is_file() and svg_p.is_file() and png_p.stat().st_size > 400 and svg_p.stat().st_size > 150:
        try:
            return json.loads(meta_p.read_text(encoding="utf-8"))
        except Exception:
            pass

    res = render_chart_v6(
        req.chart_type,
        req.headers,
        req.rows,
        output_png=png_p,
        palette_id=req.palette_id,
        color_preset=req.color_preset,
        custom_colors=req.custom_colors,
        sig_mode=req.sig_mode,
        title=req.title,
        ylabel=req.ylabel,
        width_in=req.width_in,
        height_in=req.height_in,
        dpi=eff_dpi,
        transparent=False,
        output_png_transparent=png_trans_p,
        output_svg=svg_p,
        output_pdf=pdf_p,
        output_csv=csv_p,
    )
    export_single_slide_chart_pptx(
        req.chart_type,
        req.headers,
        req.rows,
        output_pptx=pptx_p,
        palette_id=req.palette_id,
        color_preset=req.color_preset,
        custom_colors=req.custom_colors,
        sig_mode=req.sig_mode,
        title=req.title or "Quantitative Research Figure",
        native_chart_mode=req.native_chart_mode,
        png_path=png_p,
    )

    bust = cache_hash[:6]
    rel_png = png_p.resolve().relative_to(st.artifacts_root.resolve()).as_posix()
    payload_out = {
        "run_id": run_id,
        "chart_type": req.chart_type,
        "palette_id": req.palette_id,
        "color_preset": res["color_preset"],
        "sig_mode": res["sig_mode"],
        "active_colors": res["active_colors"],
        "color_labels": res["color_labels"],
        "png_rel_path": rel_png,
        "urls": {
            "png": _artifact_url(png_p, bust=bust),
            "png_transparent": _artifact_url(png_trans_p, bust=bust),
            "svg": _artifact_url(svg_p, bust=bust),
            "pdf": _artifact_url(pdf_p, bust=bust),
            "pptx": _artifact_url(pptx_p, bust=bust),
            "csv": _artifact_url(csv_p, bust=bust),
        },
        "stats": res["stats"],
        "recommendation": recommend_charts_for_table(req.headers, req.rows),
    }
    try:
        tmp_meta = out_dir / f".meta_{uuid.uuid4().hex[:6]}.json"
        tmp_meta.write_text(json.dumps(payload_out, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp_meta, meta_p)
    except Exception:
        pass
    return payload_out


# ---------------------------------------------------------------------------
# Engine 2B: Lightweight Scientific Multi-Panel Collage Composer (1x2 / 2x1 / 2x2)
# ---------------------------------------------------------------------------

class CollageComposeReq(BaseModel):
    layout: str = "1x2"  # 1x2 | 2x1 | 2x2
    slots: List[Optional[str]] = Field(default_factory=list)
    show_labels: bool = True
    label_style: str = "plain"  # plain (a,b,c,d) | paren ((a),(b),(c),(d))
    dpi: int = 600


@v6_router.post("/collage/upload")
async def api_v6_collage_upload(file: UploadFile = File(...)) -> Dict[str, Any]:
    """Upload a local scientific image (<=10MB) into the collage tray for multi-panel assembly."""
    st = _settings()
    raw_bytes = await file.read()
    _check_bytes_limit(raw_bytes, MAX_IMAGE_UPLOAD_BYTES, "上传图片")
    run_id = f"slot_{uuid.uuid4().hex[:10]}"
    out_dir = st.artifacts_root / "v6_collages" / "uploads"
    out_dir.mkdir(parents=True, exist_ok=True)
    dst_p = out_dir / f"{run_id}.png"
    try:
        with Image.open(io.BytesIO(raw_bytes)) as im:
            im.convert("RGBA").save(dst_p, "PNG")
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"无法解析图片文件：{exc}") from exc
    rel = dst_p.resolve().relative_to(st.artifacts_root.resolve()).as_posix()
    return {
        "rel_path": rel,
        "url": _artifact_url(dst_p, bust=run_id[-6:]),
        "name": Path(file.filename or "figure.png").stem[:28],
    }


@v6_router.post("/collage/compose")
def api_v6_collage_compose(req: CollageComposeReq) -> Dict[str, Any]:
    """Compose 2 or 4 figures into an aligned 600 DPI multi-panel plate (PNG / Transparent PNG / PDF)."""
    st = _settings()
    resolved_paths: List[Optional[Path]] = []
    valid_count = 0
    for item in req.slots[:4]:
        if item and str(item).strip():
            resolved_paths.append(_resolve_rel(str(item)))
            valid_count += 1
        else:
            resolved_paths.append(None)

    if valid_count == 0:
        raise HTTPException(status_code=400, detail="请至少在拼板格位中放入 1 张图表或子图。")

    run_id = f"col_{uuid.uuid4().hex[:10]}"
    out_dir = st.artifacts_root / "v6_collages" / run_id
    out_dir.mkdir(parents=True, exist_ok=True)

    png_p = out_dir / f"collage_{req.layout}_600dpi.png"
    trans_p = out_dir / f"collage_{req.layout}_transparent.png"
    pdf_p = out_dir / f"collage_{req.layout}_600dpi.pdf"
    prev_p = out_dir / f"collage_{req.layout}_preview.png"

    meta = compose_scientific_collage(
        resolved_paths,
        layout=req.layout,
        output_png=png_p,
        output_png_transparent=trans_p,
        output_pdf=pdf_p,
        output_preview_png=prev_p,
        show_labels=req.show_labels,
        label_style=req.label_style,
        dpi=max(150, min(600, req.dpi)),
    )
    bust = uuid.uuid4().hex[:6]
    rel_png = png_p.resolve().relative_to(st.artifacts_root.resolve()).as_posix()
    return {
        "run_id": run_id,
        "collage_rel_path": rel_png,
        "layout": meta["layout"],
        "width_px": meta["width_px"],
        "height_px": meta["height_px"],
        "dpi": meta["dpi"],
        "filled_count": meta["filled_count"],
        "show_labels": meta["show_labels"],
        "label_style": meta["label_style"],
        "urls": {
            "preview": _artifact_url(prev_p, bust=bust),
            "png": _artifact_url(png_p, bust=bust),
            "png_transparent": _artifact_url(trans_p, bust=bust),
            "pdf": _artifact_url(pdf_p, bust=bust),
        },
    }


# ---------------------------------------------------------------------------
# Engine 3: Deep Figure Washer Pro & Chart Reconstructor
# ---------------------------------------------------------------------------

@v6_router.post("/washer/process")
async def api_v6_washer_process(
    paradigm: str = Form(default="life_med"),
    scalebar_label: str = Form(default=""),
    protect_scalebar: bool = Form(default=True),
    fluorescence_enhance: bool = Form(default=False),
    bleach_white_bg: bool = Form(default=True),
    upscale_factor: int = Form(default=2),
    source_rel_path: str = Form(default=""),
    erase_boxes_json: str = Form(default="[]"),
    overlays_json: str = Form(default="[]"),
    file: Optional[UploadFile] = File(default=None),
) -> Dict[str, Any]:
    st = _settings()
    run_id = f"wash_{uuid.uuid4().hex[:10]}"
    out_dir = st.artifacts_root / "v6_washer" / run_id
    out_dir.mkdir(parents=True, exist_ok=True)
    before_p = out_dir / "before.png"
    after_p = out_dir / "after.png"

    if file is not None:
        raw_bytes = await file.read()
        _check_bytes_limit(raw_bytes, MAX_IMAGE_UPLOAD_BYTES, "上传图片")
        with Image.open(io.BytesIO(raw_bytes)) as im:
            im.convert("RGB").save(before_p, "PNG")
    elif source_rel_path.strip():
        src_p = _resolve_rel(source_rel_path)
        shutil.copy2(src_p, before_p)
    else:
        raise HTTPException(status_code=400, detail="请上传图片或提供已有文献子图路径")

    try:
        erase_boxes = json.loads(erase_boxes_json) if erase_boxes_json.strip() else []
    except Exception:
        erase_boxes = []
    try:
        custom_overlays = json.loads(overlays_json) if overlays_json.strip() else []
    except Exception:
        custom_overlays = []

    res = wash_figure_pro(
        before_p,
        after_p,
        paradigm=paradigm,
        scalebar_label=scalebar_label,
        protect_scalebar=protect_scalebar,
        fluorescence_enhance=fluorescence_enhance,
        bleach_white_bg=bleach_white_bg,
        upscale_factor=upscale_factor,
        erase_boxes_rel=erase_boxes if isinstance(erase_boxes, list) else [],
        custom_overlays=custom_overlays if isinstance(custom_overlays, list) and custom_overlays else None,
    )
    bust = uuid.uuid4().hex[:6]
    rel_after = after_p.resolve().relative_to(st.artifacts_root.resolve()).as_posix()
    return {
        "run_id": run_id,
        "before_url": _artifact_url(before_p, bust=bust),
        "after_url": _artifact_url(after_p, bust=bust),
        "washed_rel_path": rel_after,
        **res,
    }


@v6_router.post("/washer/reconstruct")
async def api_v6_washer_reconstruct(
    request: Request,
    y_min: float = Form(default=0.0),
    y_max: float = Form(default=100.0),
    source_rel_path: str = Form(default=""),
    file: Optional[UploadFile] = File(default=None),
) -> Dict[str, Any]:
    st = _settings()
    run_id = f"recon_{uuid.uuid4().hex[:10]}"
    out_dir = st.artifacts_root / "v6_washer" / run_id
    out_dir.mkdir(parents=True, exist_ok=True)
    img_p = out_dir / "source_plot.png"

    if file is not None:
        raw_bytes = await file.read()
        _check_bytes_limit(raw_bytes, MAX_IMAGE_UPLOAD_BYTES, "上传图片")
        with Image.open(io.BytesIO(raw_bytes)) as im:
            im.convert("RGB").save(img_p, "PNG")
    elif source_rel_path.strip():
        shutil.copy2(_resolve_rel(source_rel_path), img_p)
    else:
        raise HTTPException(status_code=400, detail="请上传待反演的文献图表")

    provider = _provider_from_request(request)
    recon = reconstruct_chart_data(img_p, y_min=y_min, y_max=y_max, provider=provider)
    return {
        **recon,
        "recommendation": recommend_charts_for_table(recon["headers"], recon["rows"]),
        "stats": analyze_table_stats(recon["headers"], recon["rows"]),
    }


# ---------------------------------------------------------------------------
# Engine 4: Global Recolor & Compile + Indie Monetization Endpoints
# ---------------------------------------------------------------------------

class DeckV6CompileReq(BaseModel):
    deck_v6: DeckSpecV6
    palette_id: Optional[str] = None
    paradigm: Optional[str] = None
    lang: str = "zh"


@v6_router.post("/deck/compile")
def api_v6_deck_compile(req: DeckV6CompileReq) -> Dict[str, Any]:
    st = _settings()
    deck = req.deck_v6
    if req.palette_id and req.palette_id.strip():
        deck.theme = build_theme_v6(req.palette_id.strip(), deck.theme.template_id)
        # Clear cached chart PNG paths so all charts re-render synchronously in the new palette!
        for sp in deck.slides:
            sp.figure_assets = [a for a in sp.figure_assets if not (a.asset_id.startswith("CHART_") or a.asset_id.startswith("PARADIGM_"))]
    if req.paradigm and req.paradigm in PARADIGM_IDS:
        deck.paradigm = req.paradigm  # type: ignore[assignment]

    work_dir = st.decks_root / (deck.deck_id or f"v6_{uuid.uuid4().hex[:8]}")
    heal_res = run_visual_self_heal(deck, work_dir, max_rounds=3)
    bust = uuid.uuid4().hex[:6]
    return {
        "deck_v6": deck.model_dump(),
        "pptx_url": _artifact_url(heal_res["pptx_path"], bust=bust),
        "artifact_urls": {f"slide_{i + 1:02d}": _artifact_url(p, bust=bust) for i, p in enumerate(heal_res["preview_paths"])},
        "audit": heal_res["audit"],
        "heal_history": heal_res["heal_history"],
    }


def _client_ip_from_request(request: Request) -> str:
    xff = (request.headers.get("X-Forwarded-For") or "").strip()
    if xff:
        return xff.split(",")[0].strip()
    xri = (request.headers.get("X-Real-IP") or "").strip()
    if xri:
        return xri
    return (request.client.host if request.client else "") or "127.0.0.1"


@v6_router.get("/trial/status")
def api_v6_trial_status(request: Request) -> Dict[str, Any]:
    """Return lightweight 1-time guest free trial availability (IP + optional fingerprint hash)."""
    st = _settings()
    store = BillingStore(default_billing_db_path(st.repo_root))
    ip = _client_ip_from_request(request)
    fp = (request.headers.get("X-Device-Fingerprint") or "").strip()[:128]
    rem = store.get_guest_trial_remaining(ip, fp, limit=1)
    return {"remaining": rem, "limit": 1, "max_slides": 6}


class SingleFigureExportReq(BaseModel):
    rel_path: str
    format: str = "pptx"  # "pptx" | "png_600"
    title: str = ""
    caption: str = ""
    overlays: Optional[List[Dict[str, Any]]] = None


@v6_router.post("/figures/export-single")
def api_v6_export_single_figure(req: SingleFigureExportReq):
    """Export a standalone split/washed figure directly to 600 DPI PNG or 1-slide editable PPTX (in-memory)."""
    src = _resolve_rel(req.rel_path)
    fmt = (req.format or "pptx").strip().lower()
    safe_stem = re.sub(r"[^A-Za-z0-9_-]+", "_", (req.title or src.stem).strip())[:48] or "figure"

    if fmt in ("png", "png_600"):
        with Image.open(src) as im_raw:
            rgba = im_raw.convert("RGBA")
            # Gently upscale small cropped panels so 600 DPI physical print stays crisp (<= 3600px long edge)
            long_edge = max(rgba.width, rgba.height)
            if long_edge < 1800:
                scale = min(2.5, 1800.0 / max(1, long_edge))
                rgba = rgba.resize(
                    (int(round(rgba.width * scale)), int(round(rgba.height * scale))),
                    Image.Resampling.LANCZOS,
                )
            buf = io.BytesIO()
            rgba.save(buf, format="PNG", dpi=(600, 600))
            buf.seek(0)
        return StreamingResponse(
            buf,
            media_type="image/png",
            headers={
                "Content-Disposition": f'attachment; filename="{safe_stem}_600dpi.png"',
                "Cache-Control": "no-store",
            },
        )

    from lxml import etree as _etree
    from pptx import Presentation as _Pres
    from pptx.enum.text import MSO_ANCHOR as _ANCHOR, PP_ALIGN as _ALIGN
    from pptx.oxml.ns import qn as _qn
    from pptx.util import Inches as _In
    from app.builder.xml_utils import configure_zero_fill_textbox as _cfg_tb, populate_paragraph as _pop_p

    prs = _Pres()
    prs.slide_width = _In(13.333)
    prs.slide_height = _In(7.5)
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    fill = slide.background.fill
    fill.solid()
    from pptx.dml.color import RGBColor as _RGB
    fill.fore_color.rgb = _RGB(255, 255, 255)

    has_title = bool((req.title or "").strip())
    if has_title:
        tb_t = slide.shapes.add_textbox(_In(0.60), _In(0.36), _In(12.13), _In(0.54))
        tb_t.name = "L3_title"
        _cfg_tb(tb_t, word_wrap=True, anchor=_ANCHOR.MIDDLE)
        _pop_p(tb_t.text_frame.paragraphs[0], req.title.strip()[:80], size_pt=22.0, bold=True, color_hex="#1E293B", align=_ALIGN.LEFT)

    box_l, box_t = 0.65, 1.05 if has_title else 0.52
    box_w, box_h = 12.03, 5.75 if has_title else 6.26
    with Image.open(src) as im_sz:
        iw, ih = max(1, im_sz.width), max(1, im_sz.height)
    aspect = iw / float(ih)
    if box_w / box_h >= aspect:
        ph = box_h
        pw = ph * aspect
    else:
        pw = box_w
        ph = pw / aspect
    pl = box_l + (box_w - pw) * 0.5
    pt = box_t + (box_h - ph) * 0.5

    img_bio = io.BytesIO(src.read_bytes())
    pic = slide.shapes.add_picture(img_bio, _In(pl), _In(pt), height=_In(ph))
    pic.name = "L1_standalone_figure"
    try:
        nv = pic._element.find(_qn("p:nvPicPr"))
        cnv = nv.find(_qn("p:cNvPicPr")) if nv is not None else None
        if cnv is not None:
            locks = cnv.find(_qn("a:picLocks"))
            if locks is None:
                locks = _etree.SubElement(cnv, _qn("a:picLocks"))
            locks.set("noChangeAspect", "1")
    except Exception:
        pass

    # Optional editable overlay textboxes from washer relabeling
    if req.overlays:
        for oi, ov in enumerate(req.overlays[:12]):
            txt = (str(ov.get("text_zh") or "") or str(ov.get("text_en") or "")).strip()
            if not txt:
                continue
            rx = max(0.0, min(0.92, float(ov.get("x_norm", 0.04))))
            ry = max(0.0, min(0.92, float(ov.get("y_norm", 0.04 + oi * 0.08))))
            fpt = max(14.0, min(28.0, float(ov.get("font_pt", 15.0))))
            otb = slide.shapes.add_textbox(_In(pl + rx * pw), _In(pt + ry * ph), _In(2.6), _In(0.38))
            otb.name = f"L3_overlay_{oi}"
            _cfg_tb(otb, word_wrap=True, anchor=_ANCHOR.MIDDLE)
            _pop_p(otb.text_frame.paragraphs[0], txt[:48], size_pt=fpt, bold=True, color_hex="#1E293B")

    if (req.caption or "").strip():
        tb_c = slide.shapes.add_textbox(_In(0.65), _In(6.92), _In(12.03), _In(0.38))
        tb_c.name = "L3_caption"
        _cfg_tb(tb_c, word_wrap=True, anchor=_ANCHOR.MIDDLE)
        _pop_p(tb_c.text_frame.paragraphs[0], req.caption.strip()[:120], size_pt=14.0, color_hex="#64748B", align=_ALIGN.CENTER)

    out_buf = io.BytesIO()
    prs.save(out_buf)
    out_buf.seek(0)
    return StreamingResponse(
        out_buf,
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        headers={
            "Content-Disposition": f'attachment; filename="{safe_stem}_slide.pptx"',
            "Cache-Control": "no-store",
        },
    )


@v6_router.get("/billing/plans")
def api_v6_billing_plans() -> Dict[str, Any]:
    return get_indie_pricing_config()


class BatchTierReq(BaseModel):
    tier_id: str = "single_pack"
    count: int = Field(default=5, ge=1, le=100)
    label: str = ""


@v6_router.post("/billing/admin/batch-tier")
def api_v6_admin_batch_tier(request: Request, req: BatchTierReq) -> Dict[str, Any]:
    expected = os.environ.get("ADMIN_SECRET", "").strip()
    provided = (request.headers.get("X-Admin-Secret") or "").strip()
    if not expected or provided != expected:
        raise HTTPException(status_code=403, detail="管理员密钥无效")
    codes = _billing_mgr().batch_generate_for_tier(req.tier_id, count=req.count, label=req.label)
    return {"tier_id": req.tier_id, "codes": codes}


class FunnelEventReq(BaseModel):
    event: str


@v6_router.post("/funnel/event")
def api_v6_funnel_event(req: FunnelEventReq) -> Dict[str, Any]:
    ev = (req.event or "").strip()
    if ev not in VALID_FUNNEL_EVENTS:
        return {"ok": False, "ignored": True}
    bucket = _funnel_tracker().record(ev)
    return {"ok": True, "event": ev, "today": bucket}


import io  # noqa: E402
