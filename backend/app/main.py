"""FastAPI Backend Server — Academic PPT Design Studio (v4.0).

Implements all endpoints in Spec Section 6.4:
- GET  /api/health
- GET  /api/palettes
- GET  /api/archetypes
- POST /api/plan
- POST /api/plan/upload
- POST /api/figures/generate
- POST /api/figures/select-or-refine
- POST /api/figures/upload
- POST /api/palettes/apply
- POST /api/build/pptx
- POST /api/preview/slide
- POST /api/sync/word
- GET  /api/artifacts/{file_path:path}
"""

from __future__ import annotations

import asyncio
import base64
from contextlib import asynccontextmanager
from dataclasses import replace
import hmac
import io
import json
import os
import re
import shutil
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

from .agents.art_director_agent import build_default_figure_spec
from .agents.doc_parser import ParsedDocument, ParsedSection, _finalize_section, parse_document_file, parse_scientific_text
from .agents.mechanism_agent import (
    MECHANISM_CANVAS_OPTIONS,
    MECHANISM_FIGURE_TYPES,
    MECHANISM_QUICK_EXAMPLES,
    MECHANISM_STYLE_PRESETS,
    MechanismAgent,
    build_mechanism_prompt,
    normalize_mechanism_blueprint,
)
from .agents.outline_agent import OutlineAgent, load_word_outline_skill
from .agents.paper_figure_agent import PAPER_FIGURE_PRESETS, PaperFigureAgent, load_paper_to_figure_skill
from .agents.planner_agent import PlannerAgent
from .agents.qa_agent import SlideVisualQAAgent
from .analytics import FunnelTracker
from .billing import BillingError, BillingStore, default_billing_db_path
from .builder.ppt_core import compile_deck_to_pptx
from .builder.word_sync import export_deck_to_word_outline, sync_word_into_pptx
from .config import Settings, get_settings
from .disciplines import DISCIPLINES, get_discipline, list_disciplines
from .entitlements import CODE_PREFIX_PRESETS, FEATURE_TIERS
from .figure_factory.chem_grounding import resolve_compound_smiles
from .figure_factory.factory import ScientificFigureFactory
from .figure_factory.literature_splitter import extract_literature_bundle, resplit_literature_figure
from .figure_factory.mechanism_studio_engine import render_mechanism_bundle
from .figure_factory.mechanism_svg_engine import (
    export_single_slide_pptx,
    generate_universal_svg_mechanism,
    refine_universal_svg_mechanism,
    render_chemdraw_deterministic_bundle,
    svg_rasterizer_name,
)
from .figure_factory.origin_engine import ORIGIN_PRESET_CATALOG
from .figure_factory.palettes import get_palette, list_palettes
from .figure_factory.vector_mech import MECH_MODE_CATALOG
from .providers.llm_image_provider import ModelProvider, settings_from_request_headers
from .qa.audit_pptx import audit_pptx
from .qa.slide_renderer import render_slide_preview_png
from .schemas.deck_spec import (
    ArchetypeId,
    BuildPptxRequest,
    CoverTemplateId,
    DeckSpec,
    DesignStyle,
    EngineType,
    FigureAsset,
    GenerateFigureRequest,
    PaletteApplyRequest,
    PlanRequest,
    ScenarioType,
    SelectOrRefineFigureRequest,
    SlideType,
    TemplatePackId,
)
from .templates import (
    apply_template_pack_to_deck,
    build_template_skeleton_deck,
    ensure_slide_visual_ready,
    get_template_pack,
    list_template_packs,
)
from .v6_router import v6_router


settings = get_settings(ensure_dirs=False)
billing_store = BillingStore(default_billing_db_path(settings.repo_root))
funnel_tracker = FunnelTracker(settings.repo_root / "data" / "funnel_stats.json")

_RAW_ORIGINS = os.environ.get("ALLOWED_ORIGINS", "*").strip()
_CORS_ORIGINS = ["*"] if not _RAW_ORIGINS or _RAW_ORIGINS == "*" else [o.strip() for o in _RAW_ORIGINS.split(",") if o.strip()]
MAX_UPLOAD_BYTES = max(1, int(os.environ.get("MAX_UPLOAD_MB", "20"))) * 1024 * 1024
MAX_IMAGE_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_TABLE_UPLOAD_BYTES = 5 * 1024 * 1024
DECK_TTL_HOURS = float(os.environ.get("DECK_TTL_HOURS", "24"))
_PROTECTED_DECK_IDS: Set[str] = {
    "nature_editorial_showcase",
    "science2021_nirmatrelvir",
    "discipline_showcase",
    "template_gallery",
    "paradigm_showcase_v6",
    "sample_2page_v61",
    "sample_lit_composite",
}
_last_cleanup_ts: float = 0.0


async def _hourly_cleanup_loop() -> None:
    while True:
        try:
            cleanup_old_temp_artifacts(settings.artifacts_root, ttl_hours=DECK_TTL_HOURS)
        except Exception:
            pass
        await asyncio.sleep(3600)


@asynccontextmanager
async def _app_lifespan(_app: FastAPI):
    task = asyncio.create_task(_hourly_cleanup_loop())
    try:
        yield
    finally:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass


app = FastAPI(title="Academic PPT Design Studio API", version="6.3.0", lifespan=_app_lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_CORS_ORIGINS,
    allow_credentials=_CORS_ORIGINS != ["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


ARCHETYPE_CATALOG = [
    {"id": ArchetypeId.A05.value, "name": "ChemDraw 2D · 高清分子结构式（6 种画风 + .cdxml）", "engines": ["chemdraw_rdkit"]},
    {"id": ArchetypeId.A04.value, "name": "PyMOL / CYLview 3D · 球棍构象（+ .sdf）", "engines": ["cylview_3d"]},
    {"id": ArchetypeId.A06.value, "name": "600 DPI 统计与谱学图（+ .csv）", "engines": ["origin_plot"]},
    {"id": ArchetypeId.A10.value, "name": "专业机理与路线 · 3D球棍机理 / 催化循环 / 技术路线", "engines": ["vector_mech"]},
    {"id": ArchetypeId.A09.value, "name": "综述分类图 · 同心圆环 Sunburst", "engines": ["vector_mech"]},
    {"id": ArchetypeId.A01.value, "name": "AI 3D 概念图 · 反应装置剖切与微界面（接生图模型更佳）", "engines": ["sci3d_art", "vector_mech"]},
    {"id": ArchetypeId.A02.value, "name": "AI 3D 概念图 · 团聚 vs 限域分散对比（接生图模型更佳）", "engines": ["sci3d_art"]},
    {"id": ArchetypeId.A03.value, "name": "AI 2D 概念图 · 物理场激活编辑插画（接生图模型更佳）", "engines": ["sci3d_art"]},
    {"id": ArchetypeId.A07.value, "name": "AI 晶体界面图 · VESTA 多面体双色分屏（接生图模型更佳）", "engines": ["sci3d_art"]},
    {"id": ArchetypeId.A08.value, "name": "AI 多尺度线稿 · 宏观-介观-微观三联（接生图模型更佳）", "engines": ["sci3d_art"]},
]

COVER_TEMPLATE_CATALOG = [
    {"id": CoverTemplateId.hero_band_bottom_bar.value, "name": "01 · 经典横幅底栏式", "short_desc": "上部主题满幅底色+居中徽标标题，下部纯白三栏圆标元数据"},
    {"id": CoverTemplateId.top_bottom_bands_framed.value, "name": "02 · 上下双带纯白夹心式", "short_desc": "上下主题色带对称呼应，中段纯白留白配淡彩徽标底纹与胶囊铭牌"},
    {"id": CoverTemplateId.floating_rounded_hero_card.value, "name": "03 · 悬浮圆角主色卡式", "short_desc": "白边环绕大圆角主色浮卡，左上场景标签+右下透光几何底纹"},
    {"id": CoverTemplateId.left_aligned_rounded_panel.value, "name": "04 · 精致留白圆角大板式", "short_desc": "主色圆角版面左对齐重磅排版+右侧大校徽水纹，底部双栏机构信息"},
    {"id": CoverTemplateId.chevron_v_cut_banner.value, "name": "05 · 顶部 V 型尖角裁切式", "short_desc": "大 V 型几何切角主题头图配白色胶囊标签，底部居中纯白承托院徽"},
]


def _to_artifact_url(path_str: Optional[str]) -> Optional[str]:
    if not path_str:
        return None
    p = Path(path_str).resolve()
    root = settings.artifacts_root.resolve()
    try:
        rel = p.relative_to(root).as_posix()
        return f"/api/artifacts/{rel}"
    except Exception:
        return None


def _attach_preview_urls(deck: DeckSpec) -> DeckSpec:
    for sl in deck.slides:
        if sl.figure_spec:
            for a in sl.figure_spec.assets:
                for cand in a.candidates:
                    if not cand.png_path.startswith("/api/"):
                        url = _to_artifact_url(cand.png_path)
                        if url:
                            cand.raw_png_path = cand.raw_png_path or url
    return deck


def cleanup_old_decks(
    decks_root: Path,
    ttl_hours: float = 24.0,
    keep_ids: Optional[Set[str]] = None,
) -> int:
    """Remove expired temporary deck directories while keeping curated showcase decks intact."""
    if not decks_root.exists() or ttl_hours <= 0:
        return 0
    protected = set(_PROTECTED_DECK_IDS)
    if keep_ids:
        protected.update(keep_ids)
    cutoff = time.time() - ttl_hours * 3600.0
    removed = 0
    for item in decks_root.iterdir():
        if not item.is_dir() or item.name in protected:
            continue
        try:
            if item.stat().st_mtime < cutoff:
                shutil.rmtree(item, ignore_errors=True)
                removed += 1
        except OSError:
            continue
    return removed


def cleanup_old_temp_artifacts(
    artifacts_root: Path,
    ttl_hours: float = 24.0,
    keep_ids: Optional[Set[str]] = None,
) -> int:
    """Hourly disk-safety sweep across decks/, v6_charts/, v6_washer/ (>24h TTL)."""
    removed = cleanup_old_decks(artifacts_root / "decks", ttl_hours=ttl_hours, keep_ids=keep_ids)
    if ttl_hours <= 0:
        return removed
    cutoff = time.time() - ttl_hours * 3600.0
    for sub in ("v6_charts", "v6_washer", "v6_collages", "tmp"):
        sub_dir = artifacts_root / sub
        if not sub_dir.is_dir():
            continue
        for item in sub_dir.iterdir():
            try:
                if item.stat().st_mtime < cutoff:
                    if item.is_dir():
                        shutil.rmtree(item, ignore_errors=True)
                    else:
                        item.unlink(missing_ok=True)
                    removed += 1
            except OSError:
                continue
    return removed


def _save_upload_limited(upload: UploadFile, target: Path, max_bytes: Optional[int] = None) -> None:
    limit = MAX_UPLOAD_BYTES if max_bytes is None else max_bytes
    written = 0
    try:
        upload.file.seek(0)
    except Exception:
        pass
    try:
        with target.open("wb") as f:
            while True:
                chunk = upload.file.read(65536)
                if not chunk:
                    break
                written += len(chunk)
                if written > limit:
                    mb = limit // (1024 * 1024) or 1
                    raise HTTPException(
                        status_code=413,
                        detail=f"文件超过 {mb} MB 上限：文件较大，建议截取核心章节或直接上传关键页截图。",
                    )
                f.write(chunk)
    except HTTPException:
        if target.exists():
            target.unlink(missing_ok=True)
        raise


def _deck_dir(deck_id: Optional[str]) -> Path:
    global _last_cleanup_ts
    now = time.time()
    if now - _last_cleanup_ts > 1800.0:
        _last_cleanup_ts = now
        cleanup_old_decks(settings.decks_root, ttl_hours=DECK_TTL_HOURS)
    did = deck_id or f"deck_{uuid.uuid4().hex[:8]}"
    d = settings.decks_root / did
    d.mkdir(parents=True, exist_ok=True)
    return d


def _frontend_dist_dir() -> Path:
    return settings.repo_root / "frontend" / "dist"


class RedeemCheckRequest(BaseModel):
    code: str = ""


class AdminGenerateCodesRequest(BaseModel):
    count: int = Field(default=5, ge=1, le=100)
    credits: int = Field(default=5, ge=1, le=10000)
    prefix: str = Field(default="PRO", max_length=12)
    label: str = Field(default="", max_length=80)
    valid_days: Optional[int] = Field(default=None, ge=1, le=3650)


class AdminRevokeCodeRequest(BaseModel):
    code: str
    active: bool = False


def _admin_secret() -> str:
    return os.environ.get("ADMIN_SECRET", "").strip()


def _require_code_for_hosted() -> bool:
    return os.environ.get("REQUIRE_CODE_FOR_HOSTED", "true").strip().lower() not in {"0", "false", "no"}


def _official_plan_cost() -> int:
    try:
        return max(1, int(os.environ.get("OFFICIAL_PLAN_COST", "1")))
    except ValueError:
        return 1


def _official_model_label() -> str:
    custom = os.environ.get("OFFICIAL_MODEL_LABEL", "").strip()
    if custom:
        return custom
    backend = ModelProvider(settings).active_text_backend()
    if backend == "gemini":
        return f"官方 Pro · {settings.gemini_text_model}"
    if backend == "openai":
        return f"官方 Pro · {settings.openai_text_model}"
    return "官方 Pro 学术精读模型"


def _official_purchase_note() -> str:
    return os.environ.get(
        "OFFICIAL_PURCHASE_NOTE",
        "联系站长获取官方 AI 次数兑换码；也可免费使用本地确定性引擎或自带 API Key。",
    ).strip()


def _verify_admin(request: Request) -> None:
    configured = _admin_secret()
    if not configured:
        raise HTTPException(
            status_code=503,
            detail="管理员密钥未配置：请在服务器 .env 中设置 ADMIN_SECRET 后再使用发码管理。",
        )
    supplied = request.headers.get("x-admin-secret", "").strip()
    if not supplied or not hmac.compare_digest(supplied, configured):
        raise HTTPException(status_code=403, detail="管理员密钥错误，无权操作卡密。")


def _resolve_request_provider(
    request: Request,
    *,
    consume_for_plan: bool = False,
    validate_hosted_code: bool = False,
) -> Tuple[Settings, ModelProvider, Optional[Dict[str, Any]]]:
    hdr_provider = request.headers.get("x-llm-provider", "").strip().lower()
    hdr_key = request.headers.get("x-llm-api-key", "").strip()
    hdr_code = request.headers.get("x-access-code", "").strip()
    hdr_fig_provider = request.headers.get("x-figure-provider", "").strip().lower()
    hdr_fig_key = request.headers.get("x-figure-api-key", "").strip()

    if hdr_provider == "hosted":
        server_backend = ModelProvider(settings).active_text_backend()
        if server_backend == "local":
            raise HTTPException(
                status_code=503,
                detail="站长尚未在服务器配置官方大模型 API，请先切回「本地确定性引擎」或使用自带 API Key。",
            )
        cost = _official_plan_cost()
        try:
            if consume_for_plan:
                info = billing_store.consume(hdr_code, amount=cost, action="plan_deck")
            elif validate_hosted_code:
                info = billing_store.validate_for_use(hdr_code, amount=cost)
            else:
                info = billing_store.validate_for_use(hdr_code, amount=1)
        except BillingError as exc:
            raise HTTPException(status_code=402, detail=exc.message) from exc

        has_server_fig = settings.figure_provider_mode != "local" and bool(
            settings.figure_api_key or settings.gemini_api_key or settings.openai_api_key
        )
        if hdr_fig_key and hdr_fig_provider in {"gemini", "openai", "auto", ""}:
            hosted_settings = settings_from_request_headers(
                settings,
                {k: v for k, v in request.headers.items() if k.lower().startswith("x-figure-")},
            )
        else:
            hosted_settings = settings if has_server_fig else replace(settings, figure_provider_mode="local")

        receipt = {
            "mode": "hosted",
            "code": info["code"],
            "cost": cost if consume_for_plan else 0,
            "credits_left": info["credits_left"],
            "credits_total": info["credits_total"],
        }
        return hosted_settings, ModelProvider(hosted_settings), receipt

    if hdr_key and hdr_provider in {"openai", "gemini", "anthropic", "auto", ""}:
        req_settings = settings_from_request_headers(settings, request.headers)
        return req_settings, ModelProvider(req_settings), None

    if hdr_fig_key and hdr_fig_provider in {"gemini", "openai", "auto", ""}:
        req_settings = settings_from_request_headers(settings, request.headers)
        return req_settings, ModelProvider(req_settings), None

    if _require_code_for_hosted():
        local_only = replace(settings, llm_provider_mode="local", figure_provider_mode="local")
        return local_only, ModelProvider(local_only), None

    req_settings = settings_from_request_headers(settings, request.headers)
    return req_settings, ModelProvider(req_settings), None


def _request_provider(request: Request) -> Tuple[Settings, ModelProvider]:
    req_settings, provider, _ = _resolve_request_provider(request, consume_for_plan=False)
    return req_settings, provider


@app.get("/api/health")
def health() -> JSONResponse:
    server_backend = ModelProvider(settings).active_text_backend()
    return JSONResponse(
        content={
            "status": "ok",
            "version": "6.3.0",
            "build_sha": os.environ.get("APP_BUILD_SHA", "local"),
            "artifacts_root": str(settings.artifacts_root),
            "server_llm_backend": server_backend,
            "hosted_ai_enabled": server_backend != "local",
            "frontend_bundled": (_frontend_dist_dir() / "index.html").exists(),
        },
        headers={"Cache-Control": "no-cache, no-store, must-revalidate", "Pragma": "no-cache"},
    )


@app.get("/api/billing/status")
def api_billing_status() -> Dict[str, object]:
    server_backend = ModelProvider(settings).active_text_backend()
    return {
        "hosted_ai_enabled": server_backend != "local",
        "hosted_backend": server_backend,
        "model_label": _official_model_label(),
        "purchase_note": _official_purchase_note(),
        "plan_cost": _official_plan_cost(),
        "require_code_for_hosted": _require_code_for_hosted(),
        "feature_tiers": FEATURE_TIERS,
        "code_prefixes": CODE_PREFIX_PRESETS,
    }


@app.post("/api/billing/redeem-check")
def api_billing_redeem_check(req: RedeemCheckRequest) -> Dict[str, object]:
    info = billing_store.get_code(req.code)
    if info is None:
        return {
            "valid": False,
            "code": req.code.strip().upper(),
            "credits_left": 0,
            "credits_total": 0,
            "active": False,
            "expired": False,
            "label": "",
            "expires_at": None,
            "message": "兑换码不存在，请核对输入是否完整。",
        }
    msg = "兑换码有效"
    if not info["active"]:
        msg = "该兑换码已被停用"
    elif info["expired"]:
        msg = "该兑换码已过期"
    elif info["credits_left"] <= 0:
        msg = "该兑换码次数已用完"
    else:
        msg = f"兑换码有效，剩余 {info['credits_left']} / {info['credits_total']} 次"
    return {**info, "message": msg}


@app.post("/api/admin/codes/generate")
def api_admin_generate_codes(req: AdminGenerateCodesRequest, request: Request) -> Dict[str, object]:
    _verify_admin(request)
    created = billing_store.create_codes(
        count=req.count,
        credits=req.credits,
        prefix=req.prefix,
        label=req.label,
        valid_days=req.valid_days,
    )
    return {"codes": created}


@app.get("/api/admin/codes")
def api_admin_list_codes(request: Request, limit: int = 100) -> Dict[str, object]:
    _verify_admin(request)
    codes = billing_store.list_codes(limit=limit)
    return {"codes": codes, "total": len(codes)}


@app.post("/api/admin/codes/revoke")
def api_admin_revoke_code(req: AdminRevokeCodeRequest, request: Request) -> Dict[str, object]:
    _verify_admin(request)
    ok = billing_store.set_active(req.code, req.active)
    if not ok:
        raise HTTPException(status_code=404, detail="兑换码不存在")
    return {"ok": True, "code": req.code.strip().upper(), "active": req.active}


@app.get("/api/admin/funnel")
def api_admin_funnel(request: Request, days: int = 14) -> Dict[str, object]:
    _verify_admin(request)
    return funnel_tracker.summary(days=days)


@app.post("/api/llm/test")
def api_llm_test(request: Request) -> Dict[str, object]:
    hdr_provider = request.headers.get("x-llm-provider", "").strip().lower()
    if hdr_provider == "hosted":
        _, provider, billing_info = _resolve_request_provider(request, validate_hosted_code=True)
        res = provider.test_connection()
        if billing_info:
            res["credits_left"] = billing_info["credits_left"]
            res["credits_total"] = billing_info["credits_total"]
            if res.get("ok"):
                res["message"] = f"{_official_model_label()} 连通成功，兑换码剩余 {billing_info['credits_left']} 次"
        return res
    _, provider, _ = _resolve_request_provider(request)
    return provider.test_connection()


@app.get("/api/palettes")
def api_palettes() -> Dict[str, object]:
    return {"palettes": list_palettes()}


@app.get("/api/archetypes")
def api_archetypes() -> Dict[str, object]:
    return {"archetypes": ARCHETYPE_CATALOG}


@app.get("/api/disciplines")
def api_disciplines() -> Dict[str, object]:
    return {
        "disciplines": list_disciplines(),
        "origin_presets": ORIGIN_PRESET_CATALOG,
        "mech_modes": MECH_MODE_CATALOG,
    }


@app.get("/api/showcase/plates")
def api_showcase_plates() -> Dict[str, object]:
    from docker_entrypoint import _DISCIPLINE_SPECIMENS, ensure_discipline_showcase_plates

    plate_map = ensure_discipline_showcase_plates(settings.artifacts_root)
    build_sha = os.environ.get("APP_BUILD_SHA", "local")
    plates: List[Dict[str, object]] = []
    for d in list_disciplines():
        did = str(d["id"])
        p = plate_map.get(did)
        spec_meta = _DISCIPLINE_SPECIMENS.get(did, {})
        url = _with_cache_bust(_to_artifact_url(str(p)), f"{build_sha}_v12") if p and p.is_file() else None
        plates.append(
            {
                "discipline_id": did,
                "name": d["name"],
                "short_name": d["short_name"],
                "monogram": d["monogram"],
                "palette_id": spec_meta.get("palette_id") or d["default_palette_id"],
                "caption": spec_meta.get("title") or d.get("sample_title") or d["description"],
                "preview_url": url,
            }
        )
    return {"plates": plates}


@app.get("/api/cover-templates")
def api_cover_templates() -> Dict[str, object]:
    return {"cover_templates": COVER_TEMPLATE_CATALOG}


@app.get("/api/skills/word-outline")
def api_get_word_outline_skill() -> Dict[str, object]:
    return {
        "name": "word-to-ppt-outline",
        "version": "1.0",
        "content": load_word_outline_skill(),
    }


@app.post("/api/outline/from-file")
async def api_outline_from_file(
    request: Request,
    file: UploadFile = File(...),
    target_slide_count: int = Form(default=0),
    scenario: ScenarioType = Form(default=ScenarioType.defense),
    discipline: str = Form(default="auto"),
    is_proposal: bool = Form(default=False),
) -> Dict[str, object]:
    outline_dir = _deck_dir(f"outline_{uuid.uuid4().hex[:8]}")
    upload_p = outline_dir / f"source_{Path(file.filename or 'input.docx').name}"
    _save_upload_limited(file, upload_p)
    fallback_title = Path(file.filename or "学术研究工作汇报").stem
    parsed_doc = parse_document_file(
        upload_p,
        image_output_dir=outline_dir / "word_images",
        default_title=fallback_title,
    )
    if upload_p.suffix.lower() == ".pdf" and len((parsed_doc.raw_text or "").strip()) < 30:
        raise HTTPException(
            status_code=422,
            detail="检测到扫描版 PDF（无可选文本层），建议直接截图上传至「文献拆图」或「深度洗图重标」处理。",
        )

    try:
        _, provider, _ = _resolve_request_provider(request, consume_for_plan=False)
    except HTTPException:
        local_cfg = replace(settings, llm_provider_mode="local", figure_provider_mode="local")
        provider = ModelProvider(local_cfg)

    agent = OutlineAgent(provider=provider)
    return agent.summarize_document_to_outline(
        parsed_doc,
        target_slide_count=target_slide_count,
        scenario=scenario,
        is_proposal=is_proposal,
        discipline=discipline,
    )


def _run_plan(
    req: PlanRequest,
    request: Request,
    *,
    parsed_doc: Optional[ParsedDocument] = None,
    deck_id: Optional[str] = None,
) -> Dict[str, object]:
    active_deck_id = deck_id or f"deck_{uuid.uuid4().hex[:8]}"
    d_dir = _deck_dir(active_deck_id)
    req_settings, provider, billing_info = _resolve_request_provider(request, consume_for_plan=True)
    try:
        planner = PlannerAgent(provider=provider)
        deck = planner.plan_deck(
            source_text=req.source_text,
            deck_title=req.deck_title,
            author=req.author,
            affiliation=req.affiliation,
            scenario=req.scenario,
            target_slide_count=req.target_slide_count,
            palette_id=req.palette_id,
            is_proposal=req.is_proposal,
            deck_id=active_deck_id,
            design_style=req.design_style,
            cover_template=req.cover_template,
            advisor=req.advisor,
            date_str=req.date_str,
            parsed_doc=parsed_doc,
            include_dividers=req.include_dividers,
            discipline=req.discipline,
            template_pack_id=req.template_pack_id,
        )

        factory = ScientificFigureFactory(settings=req_settings, provider=provider)
        for sl in deck.slides:
            if sl.figure_spec:
                factory.render_figure_spec(
                    sl.figure_spec,
                    output_dir=d_dir / "figures" / f"slide_{sl.slide_no:02d}",
                    palette_id=deck.meta.palette_id,
                    is_proposal=deck.meta.is_proposal,
                )
            preview_p = d_dir / "previews" / f"slide_{sl.slide_no:02d}.png"
            render_slide_preview_png(sl, deck, preview_p)

        spec_path = d_dir / "deck_spec.json"
        spec_path.write_text(deck.model_dump_json(by_alias=True, indent=2), encoding="utf-8")
    except Exception as exc:
        if billing_info and billing_info.get("cost", 0) > 0:
            billing_store.refund(
                billing_info["code"],
                amount=int(billing_info["cost"]),
                detail=f"error:{type(exc).__name__}",
            )
        raise

    return {
        "deck_spec": deck.model_dump(by_alias=True),
        "artifact_urls": {
            f"slide_{sl.slide_no:02d}": _to_artifact_url(str(d_dir / "previews" / f"slide_{sl.slide_no:02d}.png"))
            for sl in deck.slides
        },
        "asset_urls": _collect_asset_urls(deck),
        "billing": billing_info,
    }


@app.post("/api/plan")
def api_plan(req: PlanRequest, request: Request) -> Dict[str, object]:
    return _run_plan(req, request)


@app.post("/api/plan/upload")
async def api_plan_upload(
    request: Request,
    file: UploadFile = File(...),
    deck_title: Optional[str] = Form(default=None),
    author: str = Form(default=""),
    affiliation: str = Form(default=""),
    advisor: str = Form(default=""),
    date_str: str = Form(default=""),
    scenario: ScenarioType = Form(default=ScenarioType.defense),
    target_slide_count: int = Form(default=0),
    palette_id: str = Form(default="lancet"),
    discipline: str = Form(default="auto"),
    is_proposal: bool = Form(default=False),
    design_style: DesignStyle = Form(default=DesignStyle.defense_modular),
    cover_template: CoverTemplateId = Form(default=CoverTemplateId.hero_band_bottom_bar),
    template_pack_id: Optional[TemplatePackId] = Form(default=None),
    include_dividers: Optional[bool] = Form(default=None),
) -> Dict[str, object]:
    deck_id = f"deck_{uuid.uuid4().hex[:8]}"
    d_dir = _deck_dir(deck_id)
    upload_p = d_dir / f"source_{Path(file.filename or 'input.txt').name}"
    _save_upload_limited(file, upload_p)
    fallback_title = (deck_title or "").strip() or Path(file.filename or "学术研究工作汇报").stem
    parsed_doc = parse_document_file(
        upload_p,
        image_output_dir=d_dir / "word_images",
        default_title=fallback_title,
    )
    if upload_p.suffix.lower() == ".pdf" and len((parsed_doc.raw_text or "").strip()) < 30:
        raise HTTPException(
            status_code=422,
            detail="检测到扫描版 PDF（无可选文本层），建议直接截图上传至「文献拆图」或「深度洗图重标」处理。",
        )

    req = PlanRequest(
        source_text=parsed_doc.raw_text,
        deck_title=deck_title or parsed_doc.title,
        author=author,
        affiliation=affiliation,
        advisor=advisor,
        date_str=date_str,
        scenario=scenario,
        target_slide_count=target_slide_count,
        palette_id=palette_id,
        discipline=discipline,
        is_proposal=is_proposal,
        design_style=design_style,
        cover_template=cover_template,
        template_pack_id=template_pack_id,
        include_dividers=include_dividers,
    )
    return _run_plan(req, request, parsed_doc=parsed_doc, deck_id=deck_id)


def _with_cache_bust(url: Optional[str], tag: str) -> Optional[str]:
    if not url:
        return None
    sep = "&" if "?" in url else "?"
    return f"{url}{sep}v={tag}"


def _asset_url_entry(asset: FigureAsset, cache_tag: Optional[str] = None) -> Dict[str, object]:
    png_u = _to_artifact_url(asset.png_path)
    if cache_tag and png_u:
        png_u = _with_cache_bust(png_u, cache_tag)
    return {
        "png_url": png_u,
        "svg_url": _to_artifact_url(asset.svg_path),
        "cdxml_url": _to_artifact_url(asset.cdxml_path),
        "sdf_url": _to_artifact_url(asset.sdf_path),
        "csv_url": _to_artifact_url(asset.csv_path),
        "candidates": [
            {
                "candidate_id": c.candidate_id,
                "png_url": _with_cache_bust(_to_artifact_url(c.png_path), cache_tag) if cache_tag else _to_artifact_url(c.png_path),
                "ocr_text_count": c.ocr_text_count,
                "vlm_aesthetic_score": c.vlm_aesthetic_score,
                "passed": c.passed,
            }
            for c in asset.candidates
        ],
    }


def _collect_asset_urls(deck: DeckSpec, cache_tag: Optional[str] = None) -> Dict[str, object]:
    urls: Dict[str, object] = {}
    for sl in deck.slides:
        if not sl.figure_spec:
            continue
        for asset in sl.figure_spec.assets:
            urls[asset.asset_id] = _asset_url_entry(asset, cache_tag=cache_tag)
    return urls


@app.post("/api/figures/generate")
def api_figures_generate(req: GenerateFigureRequest, request: Request) -> Dict[str, object]:
    d_dir = _deck_dir(req.deck_id)
    bust = uuid.uuid4().hex[:6]
    out_dir = d_dir / "figures" / f"slide_{req.slide_no:02d}_{bust}"
    req_settings, provider = _request_provider(request)
    factory = ScientificFigureFactory(settings=req_settings, provider=provider)
    res_spec = factory.render_figure_spec(
        req.figure_spec,
        output_dir=out_dir,
        palette_id=req.palette_id,
        is_proposal=req.is_proposal,
        best_of_n=req.best_of_n,
    )
    return {
        "figure_spec": res_spec.model_dump(),
        "asset_urls": {a.asset_id: _asset_url_entry(a, cache_tag=bust) for a in res_spec.assets},
    }


@app.post("/api/figures/select-or-refine")
def api_figures_select_or_refine(req: SelectOrRefineFigureRequest, request: Request) -> Dict[str, object]:
    fspec = req.figure_spec
    resolved_smiles = (
        resolve_compound_smiles(req.smiles_override, allow_pubchem=True) or req.smiles_override
        if req.smiles_override
        else None
    )
    if req.archetype_override and req.archetype_override != fspec.archetype:
        base_smiles = resolved_smiles or next((a.smiles for a in fspec.assets if a.smiles), None)
        fspec = build_default_figure_spec(
            archetype=req.archetype_override,
            slide_no=req.slide_no,
            palette_id=req.palette_id,
            box_in=fspec.box_in,
            smiles=base_smiles,
            origin_preset=req.origin_preset,
        )

    for asset in fspec.assets:
        if req.asset_id and asset.asset_id != req.asset_id:
            continue
        if req.selected_candidate_idx is not None and 0 <= req.selected_candidate_idx < len(asset.candidates):
            asset.selected_candidate_idx = req.selected_candidate_idx
            cand = asset.candidates[req.selected_candidate_idx]
            asset.png_path = cand.png_path
            return {
                "figure_spec": fspec.model_dump(),
                "asset_urls": {asset.asset_id: _asset_url_entry(asset)},
            }

        if resolved_smiles:
            asset.smiles = resolved_smiles
        if req.fixed_bond_length_px is not None:
            asset.fixed_bond_length_px = req.fixed_bond_length_px
        if req.highlight_atoms is not None:
            asset.highlight_atoms = req.highlight_atoms
        if req.chem_style_override:
            asset.chem_style = req.chem_style_override
            asset.drug_burgundy = req.chem_style_override == "nature_burgundy"
        if req.style_3d_override:
            asset.style_3d = req.style_3d_override
        if req.rotation_deg_override is not None:
            asset.rotation_deg = [float(x) for x in req.rotation_deg_override[:3]]
        if req.show_nonpolar_h_override is not None:
            asset.show_nonpolar_h = req.show_nonpolar_h_override
        if req.origin_preset:
            asset.preset = req.origin_preset
        if req.render_mode:
            asset.render_mode = req.render_mode
        if req.mech_mode_override:
            asset.mech_mode = req.mech_mode_override
        if req.plot_data_override:
            asset.plot_data = {**(asset.plot_data or {}), **req.plot_data_override}
        if req.mech_data_override:
            asset.mech_data = {**(asset.mech_data or {}), **req.mech_data_override}
        if req.refinement_instruction:
            asset.refinement_note = req.refinement_instruction

    d_dir = _deck_dir(req.deck_id)
    req_settings, provider = _request_provider(request)
    factory = ScientificFigureFactory(settings=req_settings, provider=provider)
    bust = uuid.uuid4().hex[:6]
    updated = factory.render_figure_spec(
        fspec,
        output_dir=d_dir / "figures" / f"slide_{req.slide_no:02d}_refine_{bust}",
        palette_id=req.palette_id,
    )
    return {
        "figure_spec": updated.model_dump(),
        "asset_urls": {a.asset_id: _asset_url_entry(a, cache_tag=bust) for a in updated.assets},
    }


@app.post("/api/figures/upload")
async def api_figures_upload(
    file: UploadFile = File(...),
    deck_id: str = Form(default="deck_custom"),
    slide_no: int = Form(default=1),
    asset_id: str = Form(default="custom_upload"),
) -> Dict[str, object]:
    d_dir = _deck_dir(deck_id)
    up_dir = d_dir / "uploads"
    up_dir.mkdir(parents=True, exist_ok=True)
    suffix = Path(file.filename or "figure.png").suffix or ".png"
    target = up_dir / f"slide_{slide_no:02d}_{asset_id}_{uuid.uuid4().hex[:6]}{suffix}"
    _save_upload_limited(file, target, max_bytes=min(MAX_UPLOAD_BYTES, MAX_IMAGE_UPLOAD_BYTES))

    asset = FigureAsset(
        asset_id=asset_id,
        engine=EngineType.uploaded_image,
        png_path=str(target),
    )
    return {
        "asset": asset.model_dump(),
        "png_url": _to_artifact_url(str(target)),
    }


@app.post("/api/palettes/apply")
def api_palettes_apply(req: PaletteApplyRequest) -> Dict[str, object]:
    deck = req.deck_spec
    deck.meta.palette_id = req.palette_id
    d_dir = _deck_dir(deck.meta.deck_id)
    factory = ScientificFigureFactory(settings=settings)
    safe_pid = re.sub(r"[^A-Za-z0-9_-]", "_", req.palette_id)
    bust = f"{safe_pid}_{uuid.uuid4().hex[:6]}"

    for sl in deck.slides:
        if req.rerender_figures and sl.slide_type == SlideType.content and sl.figure_spec:
            factory.render_figure_spec(
                sl.figure_spec,
                output_dir=d_dir / "figures" / f"slide_{sl.slide_no:02d}_{safe_pid}",
                palette_id=req.palette_id,
                is_proposal=deck.meta.is_proposal,
            )
        render_slide_preview_png(sl, deck, d_dir / "previews" / f"slide_{sl.slide_no:02d}.png")

    return {
        "deck_spec": deck.model_dump(by_alias=True),
        "artifact_urls": {
            f"slide_{sl.slide_no:02d}": _with_cache_bust(
                _to_artifact_url(str(d_dir / "previews" / f"slide_{sl.slide_no:02d}.png")),
                bust,
            )
            for sl in deck.slides
        },
        "asset_urls": _collect_asset_urls(deck, cache_tag=bust),
    }


@app.post("/api/preview/slide")
def api_preview_slide(payload: Dict[str, object]) -> Dict[str, object]:
    deck = DeckSpec.model_validate(payload["deck_spec"])
    slide_no = int(payload.get("slide_no", 1))
    layers = payload.get("layers", ["L1", "L2", "L3"])
    sl = next((s for s in deck.slides if s.slide_no == slide_no), None)
    if sl is None:
        raise HTTPException(status_code=404, detail=f"Slide {slide_no} not found")
    ensure_slide_visual_ready(
        sl,
        deck,
        _deck_dir("template_gallery") / "slot_cache_v900",
        allow_synthetic=bool(deck.meta.is_synthetic_demo),
        slot_idx=slide_no,
    )
    d_dir = _deck_dir(deck.meta.deck_id)
    tag = "_".join(str(x) for x in layers)
    out_p = d_dir / "previews" / f"slide_{slide_no:02d}_{tag}.png"
    render_slide_preview_png(sl, deck, out_p, layers=list(layers))
    return {"preview_url": _with_cache_bust(_to_artifact_url(str(out_p)), uuid.uuid4().hex[:6])}


@app.post("/api/build/pptx")
def api_build_pptx(req: BuildPptxRequest) -> Dict[str, object]:
    deck = req.deck_spec
    branding = req.institution_branding
    has_ephemeral_logo = bool(branding and branding.has_logo_data())
    d_dir = _deck_dir(deck.meta.deck_id)

    def _ensure_missing_figures() -> None:
        factory = ScientificFigureFactory(settings=settings)
        figs_dir = d_dir / "figures"
        shared_cache = _deck_dir("template_gallery") / "slot_cache_v900"
        for idx, sl in enumerate(deck.slides):
            if sl.slide_type != SlideType.content:
                continue
            if (
                sl.figure_spec
                and any(not a.png_path or not Path(a.png_path).exists() for a in sl.figure_spec.assets)
            ):
                factory.render_figure_spec(
                    sl.figure_spec,
                    output_dir=figs_dir / f"slide_{sl.slide_no:02d}",
                    palette_id=deck.meta.palette_id,
                    is_proposal=deck.meta.is_proposal,
                    best_of_n=1 if not req.run_qa_loop else 2,
                    fonts=deck.locked_standards.fonts,
                )
            ensure_slide_visual_ready(
                sl,
                deck,
                shared_cache,
                allow_synthetic=bool(deck.meta.is_synthetic_demo),
                slot_idx=idx,
            )

    safe_title = re.sub(r'[\\/:*?"<>|]+', "_", (deck.meta.deck_title or deck.meta.deck_id).strip())[:48] or deck.meta.deck_id
    pptx_filename = f"{safe_title}.pptx"

    if has_ephemeral_logo:
        # Compliance red line: when a user logo is supplied, compile & audit strictly inside in-memory BytesIO
        # and immediately discard all memory streams after encoding — ZERO logo bytes ever touch server disk.
        _ensure_missing_figures()
        max_rounds = 2 if req.run_qa_loop else 1
        report = None
        pptx_b64 = ""
        buf: Optional[io.BytesIO] = None
        try:
            for _ in range(max_rounds):
                if buf is not None:
                    buf.close()
                buf = io.BytesIO()
                compile_deck_to_pptx(deck, buf, institution_branding=branding)
                report = audit_pptx(buf, deck_spec=deck)
                if report.passed or not req.run_qa_loop:
                    break
                for v in report.violations:
                    if v.slide_no <= len(deck.slides) and v.rule == "overlap":
                        sl = deck.slides[v.slide_no - 1]
                        sl.takeaway = sl.takeaway[:36]
                        sl.insights = sl.insights[:2]
            assert buf is not None and report is not None
            pptx_b64 = base64.b64encode(buf.getvalue()).decode("ascii")
        finally:
            if buf is not None:
                buf.close()
            if branding is not None:
                branding.logo_base64 = None
                branding.logo_white_base64 = None

        previews_dir = d_dir / "previews"
        previews = [
            previews_dir / f"slide_{sl.slide_no:02d}.png"
            for sl in deck.slides
            if (previews_dir / f"slide_{sl.slide_no:02d}.png").is_file()
        ]
        spec_p = d_dir / "deck_spec.json"
        spec_p.write_text(deck.model_dump_json(by_alias=True, indent=2), encoding="utf-8")
        return {
            "pptx_url": None,
            "pptx_base64": pptx_b64,
            "pptx_filename": pptx_filename,
            "deck_spec_url": _to_artifact_url(str(spec_p)),
            "preview_urls": [_to_artifact_url(str(p)) for p in previews],
            "audit_report": report.model_dump(),
        }

    if not req.run_qa_loop:
        # Fast direct python-pptx compilation (2-4s): reuses already-rendered PNG assets and skips 20-page Pillow re-render
        pptx_path = d_dir / f"{deck.meta.deck_id}.pptx"
        _ensure_missing_figures()
        compile_deck_to_pptx(deck, pptx_path, institution_branding=branding)
        report = audit_pptx(pptx_path, deck_spec=deck)
        previews_dir = d_dir / "previews"
        previews = [
            previews_dir / f"slide_{sl.slide_no:02d}.png"
            for sl in deck.slides
            if (previews_dir / f"slide_{sl.slide_no:02d}.png").is_file()
        ]
    else:
        qa_agent = SlideVisualQAAgent(factory=ScientificFigureFactory(settings=settings))
        pptx_path, report, previews = qa_agent.build_and_verify(deck, d_dir, max_rounds=2, institution_branding=branding)

    spec_p = d_dir / "deck_spec.json"
    spec_p.write_text(deck.model_dump_json(by_alias=True, indent=2), encoding="utf-8")

    return {
        "pptx_url": _to_artifact_url(str(pptx_path)),
        "pptx_filename": pptx_filename,
        "deck_spec_url": _to_artifact_url(str(spec_p)),
        "preview_urls": [_to_artifact_url(str(p)) for p in previews],
        "audit_report": report.model_dump(),
    }


@app.get("/api/sample/pptx")
def api_download_free_sample_pptx():
    """Serve pre-built static 2-page native editable sample PPTX (zero runtime CPU)."""
    from docker_entrypoint import ensure_free_2page_sample_pptx

    sample_p = ensure_free_2page_sample_pptx(settings.artifacts_root)
    return FileResponse(
        str(sample_p),
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        filename="Academic_Studio_2Page_Sample.pptx",
        headers={"Cache-Control": "public, max-age=86400"},
    )


@app.post("/api/sync/word")
async def api_sync_word(
    docx_file: UploadFile = File(...),
    deck_id: str = Form(default="deck"),
    deck_spec_json: Optional[str] = Form(default=None),
    institution_branding_json: Optional[str] = Form(default=None),
) -> Dict[str, object]:
    """Run-level Word sync into PPTX. Supports both disk deck_id and zero-disk pure-memory branded decks."""
    raw_docx = await docx_file.read()
    if len(raw_docx) > 20 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Word 文档超过 20 MB 上限")

    branding_obj: Optional[InstitutionBranding] = None
    if institution_branding_json and institution_branding_json.strip():
        try:
            branding_obj = InstitutionBranding.model_validate_json(institution_branding_json)
        except Exception:
            branding_obj = None

    has_mem_logo = bool(branding_obj and branding_obj.has_logo_data())
    if has_mem_logo or (deck_spec_json and deck_spec_json.strip() and not (_deck_dir(deck_id) / f"{deck_id}.pptx").exists()):
        if not deck_spec_json or not deck_spec_json.strip():
            raise HTTPException(status_code=400, detail="请先编译导出或传入 deck_spec_json。")
        spec_obj = DeckSpec.model_validate_json(deck_spec_json)
        base_buf = io.BytesIO()
        compile_deck_to_pptx(spec_obj, base_buf, institution_branding=branding_obj)
        out_buf = io.BytesIO()
        res = sync_word_into_pptx(io.BytesIO(raw_docx), base_buf, out_buf)
        b64 = base64.b64encode(out_buf.getvalue()).decode("ascii")
        base_buf.close()
        out_buf.close()
        return {
            **res,
            "synced_pptx_url": None,
            "synced_pptx_base64": b64,
            "pptx_filename": f"{spec_obj.meta.deck_id}_synced.pptx",
        }

    d_dir = _deck_dir(deck_id)
    input_pptx = d_dir / f"{deck_id}.pptx"
    if not input_pptx.exists():
        raise HTTPException(status_code=404, detail=f"Built PPTX not found for deck_id={deck_id}. Run /api/build/pptx first.")

    out_pptx = d_dir / f"{deck_id}_synced.pptx"
    res = sync_word_into_pptx(io.BytesIO(raw_docx), input_pptx, out_pptx)
    return {
        **res,
        "synced_pptx_url": _to_artifact_url(str(out_pptx)),
        "synced_pptx_base64": None,
    }


class ExportWordOutlineRequest(BaseModel):
    deck_spec: DeckSpec


@app.post("/api/export/word-outline")
def api_export_word_outline(req: ExportWordOutlineRequest):
    """Export current DeckSpec chapters, takeaways, three-line tables & unique citations as a clean .docx (in-memory)."""
    from fastapi.responses import StreamingResponse
    buf = export_deck_to_word_outline(req.deck_spec)
    safe_id = re.sub(r"[^A-Za-z0-9_-]+", "_", req.deck_spec.meta.deck_id or "academic_outline")[:48] or "academic_outline"
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={
            "Content-Disposition": f'attachment; filename="{safe_id}_outline.docx"',
            "Cache-Control": "no-store",
        },
    )


def _resolve_artifact_path(rel_or_url: str) -> Path:
    raw = (rel_or_url or "").strip()
    if raw.startswith("/api/artifacts/"):
        raw = raw[len("/api/artifacts/") :]
    raw = raw.split("?", 1)[0].lstrip("/")
    root = settings.artifacts_root.resolve()
    target = (root / raw).resolve()
    if root not in target.parents and target != root:
        raise HTTPException(status_code=403, detail="Forbidden artifact path")
    if not target.is_file():
        raise HTTPException(status_code=404, detail=f"Artifact not found: {raw}")
    return target


def _serialize_lit_figure(fig: Dict[str, Any], bust: Optional[str] = None) -> Dict[str, Any]:
    root = settings.artifacts_root.resolve()

    def _rel(p_str: str) -> str:
        return Path(p_str).resolve().relative_to(root).as_posix()

    panels_out = []
    for pan in fig.get("panels", []):
        rel_p = _rel(pan["png_path"])
        u = _to_artifact_url(pan["png_path"])
        if bust and u:
            u = _with_cache_bust(u, bust)
        panels_out.append({**pan, "rel_path": rel_p, "png_url": u})
    orig_u = _to_artifact_url(fig["orig_path"])
    if bust and orig_u:
        orig_u = _with_cache_bust(orig_u, bust)
    raw_cap = str(fig.get("caption") or "")
    if "source_sample_composite_2x2" in raw_cap:
        raw_cap = "2×2 组合图示例"
    return {**fig, "caption": raw_cap, "orig_rel_path": _rel(fig["orig_path"]), "orig_url": orig_u, "panels": panels_out}


class LiteratureResplitRequest(BaseModel):
    session_id: str
    figure_id: str
    mode: str = "auto"
    sensitivity: float = Field(default=0.5, ge=0.1, le=0.95)
    custom_boxes: Optional[List[List[float]]] = None
    discipline: str = "chem_pharma"


class LiteratureApplyPanelRequest(BaseModel):
    deck_id: str
    slide_no: int = 1
    asset_id: str = "lit_panel"
    panel_rel_path: str
    label: Optional[str] = None
    sublabel: Optional[str] = None


class SelectedLiteraturePanel(BaseModel):
    panel_rel_path: str
    caption: str = ""
    tag: str = ""


class LiteratureBuildDeckRequest(BaseModel):
    session_id: str
    selected_panels: List[SelectedLiteraturePanel] = Field(default_factory=list)
    deck_title: Optional[str] = None
    author: str = "Researcher"
    affiliation: str = ""
    advisor: str = ""
    date_str: str = ""
    scenario: ScenarioType = ScenarioType.literature_review
    target_slide_count: int = Field(default=8, ge=3, le=30)
    palette_id: str = "lancet"
    discipline: str = "auto"
    is_proposal: bool = False
    design_style: DesignStyle = DesignStyle.defense_modular
    cover_template: CoverTemplateId = CoverTemplateId.hero_band_bottom_bar
    template_pack_id: Optional[TemplatePackId] = None
    include_dividers: Optional[bool] = None


@app.post("/api/literature/sample")
def api_literature_sample(discipline: str = "general") -> Dict[str, object]:
    """Load a built-in pre-cached 2x2 top-journal composite figure for 1-click Literature Splitter trial."""
    from docker_entrypoint import ensure_sample_literature_composite

    sample_img = ensure_sample_literature_composite(settings.artifacts_root)
    session_id = f"lit_sample_{uuid.uuid4().hex[:8]}"
    lit_dir = _deck_dir(session_id)
    upload_p = lit_dir / "source_sample_composite_2x2.png"
    shutil.copy2(sample_img, upload_p)
    bundle = extract_literature_bundle(
        upload_p,
        lit_dir,
        discipline=discipline or "auto",
        auto_split=True,
        sensitivity=0.5,
    )
    return {
        "session_id": session_id,
        "title": "2×2 组合图内置示例",
        "detected_discipline": bundle["detected_discipline"],
        "raw_text_preview": bundle["raw_text_preview"],
        "figures": [_serialize_lit_figure(f) for f in bundle.get("figures", [])],
    }


@app.post("/api/literature/extract")
async def api_literature_extract(
    file: UploadFile = File(...),
    discipline: str = Form(default="auto"),
    auto_split: bool = Form(default=True),
    sensitivity: float = Form(default=0.5),
) -> Dict[str, object]:
    session_id = f"lit_{uuid.uuid4().hex[:8]}"
    lit_dir = _deck_dir(session_id)
    upload_p = lit_dir / f"source_{Path(file.filename or 'paper.pdf').name}"
    _save_upload_limited(file, upload_p)
    bundle = extract_literature_bundle(
        upload_p,
        lit_dir,
        discipline=discipline,
        auto_split=auto_split,
        sensitivity=sensitivity,
    )
    return {
        "session_id": session_id,
        "title": bundle["title"],
        "detected_discipline": bundle["detected_discipline"],
        "raw_text_preview": bundle["raw_text_preview"],
        "figures": [_serialize_lit_figure(f) for f in bundle.get("figures", [])],
    }


@app.post("/api/literature/resplit")
def api_literature_resplit(req: LiteratureResplitRequest) -> Dict[str, object]:
    decks_root = settings.decks_root.resolve()
    session_dir = (decks_root / req.session_id).resolve()
    if decks_root not in session_dir.parents or not session_dir.is_dir():
        raise HTTPException(status_code=404, detail="Literature session not found")
    try:
        updated_fig = resplit_literature_figure(
            session_dir,
            figure_id=req.figure_id,
            mode=req.mode,
            sensitivity=req.sensitivity,
            custom_boxes=req.custom_boxes,
            discipline=req.discipline,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"figure": _serialize_lit_figure(updated_fig, bust=uuid.uuid4().hex[:6])}


@app.post("/api/literature/apply-panel")
def api_literature_apply_panel(req: LiteratureApplyPanelRequest) -> Dict[str, object]:
    src = _resolve_artifact_path(req.panel_rel_path)
    d_dir = _deck_dir(req.deck_id)
    up_dir = d_dir / "uploads"
    up_dir.mkdir(parents=True, exist_ok=True)
    target = up_dir / f"slide_{req.slide_no:02d}_{req.asset_id}_{uuid.uuid4().hex[:6]}.png"
    shutil.copy2(src, target)
    asset = FigureAsset(
        asset_id=req.asset_id,
        engine=EngineType.uploaded_image,
        label=req.label,
        sublabel=req.sublabel,
        png_path=str(target),
    )
    return {
        "asset": asset.model_dump(),
        "png_url": _with_cache_bust(_to_artifact_url(str(target)), uuid.uuid4().hex[:6]),
    }


class ModelListRequest(BaseModel):
    provider: Optional[str] = None
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    for_figure: bool = False


@app.post("/api/models/list")
def api_models_list(request: Request, req: Optional[ModelListRequest] = None) -> Dict[str, object]:
    """Fetch available models dynamically from the user's or configured provider's /models endpoint."""
    if req and (req.provider or req.api_key or req.base_url):
        p_mode = (req.provider or "openai").strip().lower()
        key = (req.api_key or "").strip()
        burl = (req.base_url or "").strip().rstrip("/")
        if p_mode == "hosted":
            temp_provider = ModelProvider(settings)
            return temp_provider.list_available_models(for_figure=req.for_figure)
        updates: Dict[str, Any] = {}
        if req.for_figure:
            updates["figure_provider_mode"] = p_mode if p_mode in {"gemini", "openai", "auto", "local"} else "openai"
            if key:
                updates["figure_api_key"] = key
            if burl:
                updates["figure_base_url"] = burl
        else:
            updates["llm_provider_mode"] = p_mode if p_mode in {"openai", "gemini", "anthropic", "auto", "local"} else "openai"
            if p_mode == "gemini" and key:
                updates["gemini_api_key"] = key
            elif p_mode == "anthropic":
                if key:
                    updates["anthropic_api_key"] = key
                if burl:
                    updates["anthropic_base_url"] = burl
            else:
                if key:
                    updates["openai_api_key"] = key
                if burl:
                    updates["openai_base_url"] = burl
        temp_provider = ModelProvider(replace(settings, **updates))
        return temp_provider.list_available_models(for_figure=req.for_figure)

    try:
        _, provider, _ = _resolve_request_provider(request, consume_for_plan=False)
    except HTTPException:
        return {"ok": False, "provider": "local", "models": [], "message": "未配置有效模型或兑换码"}
    return provider.list_available_models(for_figure=bool(req and req.for_figure))


def _serialize_mechanism_version(ver: Dict[str, Any], bust: Optional[str] = None) -> Dict[str, Any]:
    root = settings.artifacts_root.resolve()
    png_p = str(ver.get("png_path") or "")
    svg_p = str(ver.get("svg_path") or "")
    rel_p = Path(png_p).resolve().relative_to(root).as_posix() if png_p and Path(png_p).is_file() else ""
    svg_rel_p = Path(svg_p).resolve().relative_to(root).as_posix() if svg_p and Path(svg_p).is_file() else ""

    png_u = _to_artifact_url(png_p) if png_p and Path(png_p).is_file() else None
    svg_u = _to_artifact_url(svg_p) if svg_p and Path(svg_p).is_file() else None
    if bust and png_u:
        png_u = _with_cache_bust(png_u, bust)
    if bust and svg_u:
        svg_u = _with_cache_bust(svg_u, bust)

    src_urls: Dict[str, str] = {}
    for ext_k, ext_p in (ver.get("sources") or {}).items():
        if ext_p and Path(ext_p).is_file():
            eu = _to_artifact_url(str(ext_p))
            if eu:
                src_urls[ext_k] = eu
    return {
        "version_id": ver.get("version_id"),
        "version_no": ver.get("version_no", 1),
        "mode": ver.get("mode") or "svg_llm",
        "title": ver.get("title") or "",
        "rel_path": rel_p,
        "svg_rel_path": svg_rel_p,
        "png_url": png_u,
        "svg_url": svg_u,
        "preview_url": png_u or svg_u,
        "width": ver.get("width", 1440),
        "height": ver.get("height", 810),
        "engine": ver.get("engine") or "",
        "source_urls": src_urls,
        "compiled_prompt": ver.get("compiled_prompt") or "",
        "legend_zh": ver.get("legend_zh") or "",
        "legend_en": ver.get("legend_en") or "",
        "qa_notes": ver.get("qa_notes") or [],
        "critic_score": ver.get("critic_score"),
        "repaired": bool(ver.get("repaired", False)),
        "created_at": ver.get("created_at") or "",
    }


def _load_mechanism_state(sess_dir: Path) -> Dict[str, Any]:
    state_p = sess_dir / "mechanism_state.json"
    if state_p.is_file():
        try:
            data = json.loads(state_p.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {"versions": []}


def _save_mechanism_state(sess_dir: Path, state: Dict[str, Any]) -> None:
    sess_dir.mkdir(parents=True, exist_ok=True)
    (sess_dir / "mechanism_state.json").write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


class MechanismRenderRequest(BaseModel):
    session_id: Optional[str] = None
    blueprint: Dict[str, Any]
    palette_id: Optional[str] = None
    render_engine: str = "vector_hybrid"  # vector_hybrid | ai_cloud
    label_mode: Optional[str] = None


class MechanismRefineRequest(BaseModel):
    session_id: str
    mode: str = "svg_llm"  # svg_llm | ai_image
    blueprint: Optional[Dict[str, Any]] = None
    feedback: str = ""
    base_version_rel_path: Optional[str] = None
    base_svg_rel_path: Optional[str] = None
    title: str = ""
    canvas_aspect: str = "16:9"
    palette_id: str = "editorial_cool"
    style_preset: str = "biorender_clean"
    label_mode: str = "short_labels"
    render_engine: Optional[str] = None
    transparent_bg: bool = False


@app.get("/api/mechanism/capabilities")
def api_mechanism_capabilities(request: Request) -> Dict[str, object]:
    """Report live active AI capabilities honestly so UI never exposes impossible actions."""
    try:
        _, provider, _ = _resolve_request_provider(request, consume_for_plan=False)
    except HTTPException:
        local_cfg = replace(settings, llm_provider_mode="local", figure_provider_mode="local")
        provider = ModelProvider(local_cfg)

    t_back = provider.active_text_backend()
    i_back = provider.active_image_backend()
    return {
        "text_model_ready": t_back != "local",
        "text_backend": t_back,
        "text_model": provider.active_text_model_name(),
        "vision_critic_ready": provider.supports_vision_critique(),
        "image_model_ready": i_back != "local",
        "image_backend": i_back,
        "image_model": provider.active_image_model_name(),
        "svg_rasterizer": svg_rasterizer_name(),
        "chemdraw_ready": True,
    }


@app.get("/api/mechanism/presets")
def api_mechanism_presets() -> Dict[str, object]:
    return {
        "figure_types": MECHANISM_FIGURE_TYPES,
        "style_presets": MECHANISM_STYLE_PRESETS,
        "canvas_options": MECHANISM_CANVAS_OPTIONS,
        "quick_examples": MECHANISM_QUICK_EXAMPLES,
    }


@app.post("/api/mechanism/generate")
async def api_mechanism_generate(
    request: Request,
    file: Optional[UploadFile] = File(default=None),
    mode: str = Form(default="svg_llm"),  # svg_llm | ai_image | chemdraw_local | prompt_only
    text: str = Form(default=""),
    title: str = Form(default=""),
    style_preset: str = Form(default="biorender_clean"),
    canvas_aspect: str = Form(default="16:9"),
    palette_id: str = Form(default="editorial_cool"),
    label_mode: str = Form(default="short_labels"),
    transparent_bg: bool = Form(default=False),
    custom_instruction: str = Form(default=""),
) -> Dict[str, object]:
    """Honest, strict capability-gated mechanism generator across 4 concrete modes."""
    if (file is None or not file.filename) and not text.strip():
        raise HTTPException(status_code=400, detail="请先输入科研文案（支持任意学科机制描述或药物/SMILES），或上传 PDF / Word。")

    session_id = f"mech_{uuid.uuid4().hex[:8]}"
    sess_dir = _deck_dir(session_id)
    combined_text = text.strip()
    inferred_title = title.strip()

    if file is not None and file.filename:
        up_p = sess_dir / f"source_{Path(file.filename).name}"
        _save_upload_limited(file, up_p)
        parsed = parse_document_file(
            up_p,
            image_output_dir=sess_dir / "extracted_images",
            default_title=inferred_title or Path(file.filename).stem,
        )
        if not inferred_title and parsed.title:
            inferred_title = parsed.title
        combined_text = f"{parsed.raw_text}\n{combined_text}".strip()

    req_mode = (mode or "svg_llm").strip().lower()
    bust = uuid.uuid4().hex[:6]

    if req_mode == "chemdraw_local":
        try:
            ver_raw = render_chemdraw_deterministic_bundle(
                output_dir=sess_dir,
                version_no=1,
                text=combined_text,
                title=inferred_title,
                palette_id=palette_id,
                canvas_aspect=canvas_aspect,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc).replace("NO_COMPOUNDS_FOUND:", "").strip()) from exc
        ser = _serialize_mechanism_version(ver_raw, bust=bust)
        _save_mechanism_state(sess_dir, {"versions": [ser], "text": combined_text, "title": inferred_title})
        return {"session_id": session_id, "mode": "chemdraw_local", "version": ser, "versions": [ser], "billing": None}

    if req_mode == "prompt_only":
        try:
            _, provider, billing_info = _resolve_request_provider(request, consume_for_plan=False)
        except HTTPException:
            local_cfg = replace(settings, llm_provider_mode="local", figure_provider_mode="local")
            provider = ModelProvider(local_cfg)
            billing_info = None
        agent = MechanismAgent(provider=provider)
        bp, _ = agent.extract_blueprint(
            text=combined_text,
            title=inferred_title,
            figure_type="pathway_mechanism",
            style_preset=style_preset,
            canvas_aspect=canvas_aspect,
            palette_id=palette_id,
            label_mode=label_mode,
            custom_instruction=custom_instruction,
        )
        return {
            "session_id": session_id,
            "mode": "prompt_only",
            "compiled_prompt": bp.get("compiled_prompt", ""),
            "legend_zh": bp.get("legend_zh", ""),
            "legend_en": bp.get("legend_en", ""),
            "billing": billing_info,
        }

    # AI-required modes (svg_llm / ai_image): strictly verify provider readiness
    try:
        _, provider, billing_info = _resolve_request_provider(request, consume_for_plan=True)
    except HTTPException:
        # Allow free pass check if user provided BYOK key directly, else re-raise clean error
        if request.headers.get("x-llm-api-key") or request.headers.get("x-figure-api-key"):
            req_s = settings_from_request_headers(settings, request.headers)
            provider = ModelProvider(req_s)
            billing_info = None
        else:
            raise

    if req_mode == "ai_image":
        if provider.active_image_backend() == "local":
            if billing_info and billing_info.get("cost"):
                billing_store.refund(billing_info["code"], amount=billing_info["cost"], detail="no_image_model")
            raise HTTPException(
                status_code=400,
                detail="未配置云端生图模型：请在「设置 → 独立生图通道」接入火山方舟 Seedream 5.5、Gemini Nano Banana 3 或 OpenAI GPT-Image 2.6 后使用。",
            )
        agent = MechanismAgent(provider=provider)
        bp, _ = agent.extract_blueprint(
            text=combined_text,
            title=inferred_title,
            figure_type="blender_delivery" if style_preset == "blender_3d" else "pathway_mechanism",
            style_preset=style_preset,
            canvas_aspect=canvas_aspect,
            palette_id=palette_id,
            label_mode=label_mode,
            custom_instruction=custom_instruction,
        )
        prompt_str = str(bp.get("compiled_prompt") or "")
        out_png = sess_dir / "mechanism_v01.png"
        ok = provider.generate_image(
            prompt_str,
            out_png,
            timeout=85.0,
            aspect_ratio=canvas_aspect,
            transparent_bg=transparent_bg,
        )
        if not ok or not out_png.is_file():
            if billing_info and billing_info.get("cost"):
                billing_store.refund(billing_info["code"], amount=billing_info["cost"], detail="ai_image_failed")
            raise HTTPException(status_code=502, detail=f"云端生图（{provider.active_image_model_name()}）调用失败，请核对生图模型 ID 与 Key 余额。")

        pdf_p = sess_dir / "mechanism_v01.pdf"
        with Image.open(out_png) as im:
            w_px, h_px = im.size
            im.convert("RGB").save(str(pdf_p), format="PDF", resolution=300.0)
        pptx_p = export_single_slide_pptx(
            image_path=out_png,
            output_pptx=sess_dir / "mechanism_v01.pptx",
            title=bp.get("title") or inferred_title or "AI 机制底图",
            legend_zh=bp.get("legend_zh", ""),
            legend_en=bp.get("legend_en", ""),
        )
        ver_raw = {
            "version_id": "v01",
            "version_no": 1,
            "mode": "ai_image",
            "title": bp.get("title") or inferred_title or "AI 科研机制图",
            "png_path": str(out_png),
            "width": w_px,
            "height": h_px,
            "engine": f"AI Image ({provider.active_image_model_name()})",
            "sources": {k: str(v) for k, v in (("png", out_png), ("pdf", pdf_p), ("pptx", pptx_p)) if v and Path(v).is_file()},
            "compiled_prompt": prompt_str,
            "legend_zh": bp.get("legend_zh", ""),
            "legend_en": bp.get("legend_en", ""),
            "qa_notes": [f"已调用 {provider.active_image_model_name()} 生成高精度机制底图，支持继续对话局部微调。"],
        }
        ser = _serialize_mechanism_version(ver_raw, bust=bust)
        _save_mechanism_state(sess_dir, {"versions": [ser], "text": combined_text, "title": ver_raw["title"], "compiled_prompt": prompt_str})
        return {"session_id": session_id, "mode": "ai_image", "version": ser, "versions": [ser], "billing": billing_info}

    # Default mode == "svg_llm": Universal Cross-Disciplinary LLM Native Scientific SVG + VLM Critic
    if provider.active_text_backend() == "local":
        if billing_info and billing_info.get("cost"):
            billing_store.refund(billing_info["code"], amount=billing_info["cost"], detail="no_text_model")
        raise HTTPException(
            status_code=400,
            detail="未配置 AI 大模型：全学科任意文案生成原生矢量机制图需先在「设置」中接入文本/多模态模型（如 Gemini 4、Claude 5.5、GPT-6、DeepSeek V4 或 Qwen 3.8）。",
        )

    try:
        ver_raw = generate_universal_svg_mechanism(
            output_dir=sess_dir,
            version_no=1,
            text=combined_text,
            title=inferred_title,
            canvas_aspect=canvas_aspect,
            palette_id=palette_id,
            label_mode=label_mode,
            custom_instruction=custom_instruction,
            provider=provider,
        )
    except Exception as exc:
        if billing_info and billing_info.get("cost"):
            billing_store.refund(billing_info["code"], amount=billing_info["cost"], detail="svg_llm_failed")
        raise HTTPException(status_code=502, detail=str(exc)[:220]) from exc

    ser = _serialize_mechanism_version(ver_raw, bust=bust)
    _save_mechanism_state(sess_dir, {"versions": [ser], "text": combined_text, "title": ver_raw["title"]})
    return {"session_id": session_id, "mode": "svg_llm", "version": ser, "versions": [ser], "billing": billing_info}


@app.post("/api/mechanism/blueprint")
async def api_mechanism_blueprint(
    request: Request,
    file: Optional[UploadFile] = File(default=None),
    text: str = Form(default=""),
    title: str = Form(default=""),
    figure_type: str = Form(default="pathway_mechanism"),
    style_preset: str = Form(default="biorender_clean"),
    canvas_aspect: str = Form(default="16:9"),
    palette_id: str = Form(default="editorial_cool"),
    audience: str = Form(default="journal review / academic defense"),
    label_mode: str = Form(default="short_labels"),
    custom_instruction: str = Form(default=""),
) -> Dict[str, object]:
    if (file is None or not file.filename) and not text.strip():
        raise HTTPException(status_code=400, detail="请先输入科研机制文案，或上传 PDF / Word 文献。")

    session_id = f"mech_{uuid.uuid4().hex[:8]}"
    sess_dir = _deck_dir(session_id)
    combined_text = text.strip()
    inferred_title = title.strip()
    if file is not None and file.filename:
        up_p = sess_dir / f"source_{Path(file.filename).name}"
        _save_upload_limited(file, up_p)
        parsed = parse_document_file(
            up_p,
            image_output_dir=sess_dir / "extracted_images",
            default_title=inferred_title or Path(file.filename).stem,
        )
        if not inferred_title and parsed.title:
            inferred_title = parsed.title
        combined_text = f"{parsed.raw_text}\n{combined_text}".strip()

    try:
        _, provider, billing_info = _resolve_request_provider(request, consume_for_plan=False)
    except HTTPException:
        local_cfg = replace(settings, llm_provider_mode="local", figure_provider_mode="local")
        provider = ModelProvider(local_cfg)
        billing_info = None

    agent = MechanismAgent(provider=provider)
    blueprint, engine_used = agent.extract_blueprint(
        text=combined_text,
        title=inferred_title,
        figure_type=figure_type,
        style_preset=style_preset,
        canvas_aspect=canvas_aspect,
        palette_id=palette_id,
        audience=audience,
        label_mode=label_mode,
        custom_instruction=custom_instruction,
    )
    _save_mechanism_state(sess_dir, {"blueprint": blueprint, "versions": []})
    return {
        "session_id": session_id,
        "blueprint": blueprint,
        "engine_used": engine_used,
        "billing": billing_info,
    }


@app.post("/api/mechanism/render")
def api_mechanism_render(request: Request, req: MechanismRenderRequest) -> Dict[str, object]:
    session_id = (req.session_id or "").strip() or f"mech_{uuid.uuid4().hex[:8]}"
    sess_dir = _deck_dir(session_id)
    state = _load_mechanism_state(sess_dir)
    prior_versions = list(state.get("versions") or [])
    next_ver_no = len(prior_versions) + 1

    bp = normalize_mechanism_blueprint(
        req.blueprint,
        palette_id=req.palette_id or req.blueprint.get("palette_id"),
        label_mode=req.label_mode or req.blueprint.get("label_mode"),
    )

    charge_hosted = req.render_engine == "ai_cloud"
    billing_info: Optional[Dict[str, Any]] = None
    if charge_hosted:
        _, provider, billing_info = _resolve_request_provider(request, consume_for_plan=True)
    else:
        try:
            _, provider, _ = _resolve_request_provider(request, consume_for_plan=False)
        except HTTPException:
            local_cfg = replace(settings, llm_provider_mode="local", figure_provider_mode="local")
            provider = ModelProvider(local_cfg)

    bust = uuid.uuid4().hex[:6]
    try:
        ver_raw = render_mechanism_bundle(
            output_dir=sess_dir,
            version_no=next_ver_no,
            blueprint=bp,
            render_engine=req.render_engine,
            provider=provider,
        )
    except Exception:
        if billing_info and billing_info.get("cost"):
            billing_store.refund(billing_info["code"], amount=billing_info["cost"], detail="mechanism_render_failed")
        raise

    ser = _serialize_mechanism_version(ver_raw, bust=bust)
    prior_versions.append(ser)
    state["blueprint"] = bp
    state["versions"] = prior_versions
    _save_mechanism_state(sess_dir, state)

    return {
        "session_id": session_id,
        "blueprint": bp,
        "version": ser,
        "versions": prior_versions,
        "billing": billing_info,
    }


@app.post("/api/mechanism/refine")
def api_mechanism_refine(request: Request, req: MechanismRefineRequest) -> Dict[str, object]:
    if not (req.feedback or "").strip():
        raise HTTPException(status_code=400, detail="请输入自然语言修改要求（例如：拉大节点间距、把阻断线改成红色 T 棒、增加反馈回路）。")
    sess_dir = _deck_dir(req.session_id)
    state = _load_mechanism_state(sess_dir)
    prior_versions = list(state.get("versions") or [])
    next_ver_no = len(prior_versions) + 1
    bust = uuid.uuid4().hex[:6]

    try:
        _, provider, billing_info = _resolve_request_provider(request, consume_for_plan=True)
    except HTTPException:
        if request.headers.get("x-llm-api-key") or request.headers.get("x-figure-api-key"):
            req_s = settings_from_request_headers(settings, request.headers)
            provider = ModelProvider(req_s)
            billing_info = None
        else:
            raise

    # New mode-based refinement for Universal SVG LLM & Cloud AI Image
    if req.mode == "svg_llm" or (req.base_svg_rel_path and req.mode != "ai_image"):
        if provider.active_text_backend() == "local":
            if billing_info and billing_info.get("cost"):
                billing_store.refund(billing_info["code"], amount=billing_info["cost"], detail="no_text_model")
            raise HTTPException(status_code=400, detail="多轮修改原生 SVG 需先配置可用文本大模型。")
        base_svg_path = _resolve_artifact_path(req.base_svg_rel_path) if req.base_svg_rel_path else (sess_dir / f"mechanism_v{max(1, next_ver_no - 1):02d}.svg")
        if not base_svg_path.is_file():
            raise HTTPException(status_code=404, detail="未找到上一版 SVG 文件，请重新生成机制图。")
        try:
            ver_raw = refine_universal_svg_mechanism(
                output_dir=sess_dir,
                version_no=next_ver_no,
                base_svg=base_svg_path.read_text(encoding="utf-8"),
                feedback=req.feedback,
                title=req.title or str(state.get("title") or ""),
                canvas_aspect=req.canvas_aspect,
                palette_id=req.palette_id,
                label_mode=req.label_mode,
                provider=provider,
            )
        except Exception as exc:
            if billing_info and billing_info.get("cost"):
                billing_store.refund(billing_info["code"], amount=billing_info["cost"], detail="svg_refine_failed")
            raise HTTPException(status_code=502, detail=str(exc)[:220]) from exc

        ser = _serialize_mechanism_version(ver_raw, bust=bust)
        prior_versions.append(ser)
        state["versions"] = prior_versions
        _save_mechanism_state(sess_dir, state)
        return {"session_id": req.session_id, "mode": "svg_llm", "version": ser, "versions": prior_versions, "billing": billing_info}

    if req.mode == "ai_image":
        if provider.active_image_backend() == "local":
            if billing_info and billing_info.get("cost"):
                billing_store.refund(billing_info["code"], amount=billing_info["cost"], detail="no_image_model")
            raise HTTPException(status_code=400, detail="多轮修图需配置云端生图模型。")
        ref_p = _resolve_artifact_path(req.base_version_rel_path) if req.base_version_rel_path else None
        base_prompt = str(state.get("compiled_prompt") or req.title or "Scientific mechanism illustration")
        edit_prompt = f"{base_prompt}\nRefinement Instruction: {req.feedback.strip()}"
        out_png = sess_dir / f"mechanism_v{next_ver_no:02d}.png"
        ok = provider.generate_image(
            edit_prompt,
            out_png,
            timeout=85.0,
            aspect_ratio=req.canvas_aspect,
            reference_image_path=ref_p,
            transparent_bg=req.transparent_bg,
        )
        if not ok or not out_png.is_file():
            if billing_info and billing_info.get("cost"):
                billing_store.refund(billing_info["code"], amount=billing_info["cost"], detail="ai_image_refine_failed")
            raise HTTPException(status_code=502, detail="云端生图多轮编辑失败，请重试。")
        pdf_p = sess_dir / f"mechanism_v{next_ver_no:02d}.pdf"
        with Image.open(out_png) as im:
            w_px, h_px = im.size
            im.convert("RGB").save(str(pdf_p), format="PDF", resolution=300.0)
        pptx_p = export_single_slide_pptx(
            image_path=out_png,
            output_pptx=sess_dir / f"mechanism_v{next_ver_no:02d}.pptx",
            title=req.title or str(state.get("title") or "AI 机制图"),
            legend_zh=f"图注：基于修改意见「{req.feedback[:40]}」生成。",
            legend_en="Figure Legend. Iteratively edited scientific figure.",
        )
        ver_raw = {
            "version_id": f"v{next_ver_no:02d}",
            "version_no": next_ver_no,
            "mode": "ai_image",
            "title": req.title or str(state.get("title") or "AI 机制图"),
            "png_path": str(out_png),
            "width": w_px,
            "height": h_px,
            "engine": f"AI Image Edit ({provider.active_image_model_name()})",
            "sources": {k: str(v) for k, v in (("png", out_png), ("pdf", pdf_p), ("pptx", pptx_p)) if v and Path(v).is_file()},
            "compiled_prompt": edit_prompt,
            "qa_notes": [f"已按意见「{req.feedback[:26]}」完成 {next_ver_no} 轮图生图精修。"],
        }
        ser = _serialize_mechanism_version(ver_raw, bust=bust)
        prior_versions.append(ser)
        state["versions"] = prior_versions
        state["compiled_prompt"] = edit_prompt
        _save_mechanism_state(sess_dir, state)
        return {"session_id": req.session_id, "mode": "ai_image", "version": ser, "versions": prior_versions, "billing": billing_info}

    # Legacy blueprint fallback if explicitly called with blueprint
    if not req.blueprint:
        raise HTTPException(status_code=400, detail="缺少机制图基础内容。")
    ref_img_path: Optional[Path] = None
    if req.base_version_rel_path:
        try:
            ref_img_path = _resolve_artifact_path(req.base_version_rel_path)
        except HTTPException:
            ref_img_path = None
    agent = MechanismAgent(provider=provider)
    updated_bp, refine_engine = agent.apply_refinement_to_blueprint(
        req.blueprint,
        req.feedback,
        palette_id=req.palette_id,
        label_mode=req.label_mode,
    )
    ver_raw = render_mechanism_bundle(
        output_dir=sess_dir,
        version_no=next_ver_no,
        blueprint=updated_bp,
        render_engine=req.render_engine or "vector_hybrid",
        provider=provider,
        reference_image_path=ref_img_path,
    )
    ser = _serialize_mechanism_version(ver_raw, bust=bust)
    prior_versions.append(ser)
    state["blueprint"] = updated_bp
    state["versions"] = prior_versions
    _save_mechanism_state(sess_dir, state)
    return {
        "session_id": req.session_id,
        "blueprint": updated_bp,
        "refine_engine": refine_engine,
        "version": ser,
        "versions": prior_versions,
        "billing": billing_info,
    }


@app.post("/api/literature/build-deck")
def api_literature_build_deck(req: LiteratureBuildDeckRequest, request: Request) -> Dict[str, object]:
    decks_root = settings.decks_root.resolve()
    session_dir = (decks_root / req.session_id).resolve()
    manifest_p = session_dir / "manifest.json"
    if decks_root not in session_dir.parents or not manifest_p.is_file():
        raise HTTPException(status_code=404, detail="Literature session not found")
    manifest = json.loads(manifest_p.read_text(encoding="utf-8"))

    raw_text = str(manifest.get("raw_text") or "").strip()
    title = (req.deck_title or "").strip() or str(manifest.get("title") or "文献精读与核心图表汇报")
    disc_id = req.discipline if req.discipline and req.discipline != "auto" else str(manifest.get("detected_discipline") or "chem_pharma")
    prof = get_discipline(disc_id)
    parsed = parse_scientific_text(raw_text, default_title=title)

    deck_id = f"deck_{uuid.uuid4().hex[:8]}"
    d_dir = _deck_dir(deck_id)
    up_dir = d_dir / "uploads"
    up_dir.mkdir(parents=True, exist_ok=True)

    panel_paths: List[Tuple[str, str]] = []
    for idx, sel in enumerate(req.selected_panels):
        src = _resolve_artifact_path(sel.panel_rel_path)
        dst = up_dir / f"lit_{idx + 1:02d}_{uuid.uuid4().hex[:5]}.png"
        shutil.copy2(src, dst)
        panel_paths.append((str(dst), sel.caption or sel.tag or f"文献子图 {idx + 1}"))

    if panel_paths:
        while len(parsed.sections) < min(len(panel_paths), max(2, req.target_slide_count - 2)):
            idx = len(parsed.sections)
            cap = panel_paths[idx][1]
            parsed.sections.append(
                _finalize_section(
                    ParsedSection(
                        heading=f"文献核心图解 {idx + 1}",
                        content=cap,
                        paragraphs=[cap],
                    )
                )
            )
        for idx, (img_p, cap) in enumerate(panel_paths):
            sec = parsed.sections[idx % len(parsed.sections)]
            sec.image_paths.append(img_p)
            if cap and cap not in sec.content:
                sec.paragraphs.append(cap)
                sec.content = "\n".join(sec.paragraphs)

    plan_req = PlanRequest(
        source_text=parsed.raw_text,
        deck_title=title,
        author=req.author,
        affiliation=req.affiliation.strip() or prof.default_affiliation,
        advisor=req.advisor,
        date_str=req.date_str,
        scenario=req.scenario,
        target_slide_count=req.target_slide_count,
        palette_id=req.palette_id or prof.default_palette_id,
        discipline=disc_id,
        is_proposal=req.is_proposal,
        design_style=req.design_style,
        cover_template=req.cover_template,
        template_pack_id=req.template_pack_id,
        include_dividers=req.include_dividers,
    )
    return _run_plan(plan_req, request, parsed_doc=parsed, deck_id=deck_id)


class TemplatePreviewRequest(BaseModel):
    template_pack_id: TemplatePackId = TemplatePackId.editorial_precision
    palette_id: Optional[str] = None
    discipline: str = "general"
    template_variant: Optional[str] = None


class TemplateApplyRequest(BaseModel):
    deck_spec: DeckSpec
    template_pack_id: TemplatePackId = TemplatePackId.editorial_precision
    palette_id: Optional[str] = None
    rerender_figures: bool = False
    design_style: Optional[DesignStyle] = None
    cover_template: Optional[CoverTemplateId] = None
    active_slide_no: int = 1
    fast_preview: bool = False
    template_variant: Optional[str] = None


@app.get("/api/templates")
def api_list_templates() -> Dict[str, object]:
    packs_out = []
    for p in list_template_packs():
        pages_meta = [
            {
                "slide_no": idx + 1,
                "kind": slot.kind,
                "title": slot.title,
                "section_name": slot.section_name,
                "layout_id": slot.layout_id.value if slot.layout_id else None,
            }
            for idx, slot in enumerate(p.blueprint)
        ]
        packs_out.append(
            {
                "id": p.id.value,
                "name": p.name,
                "short_title": p.short_title,
                "subtitle": p.subtitle,
                "description": p.description,
                "cover_template": p.cover_template.value,
                "header_variant": p.header_variant,
                "design_style": p.design_style.value,
                "recommended_palette_id": p.recommended_palette_id,
                "signature_colors": get_palette(p.recommended_palette_id).slide_roles()["accents"],
                "theme_tags": p.theme_tags,
                "visual_theme": p.visual_theme,
                "fonts": p.fonts,
                "domain_tag": p.domain_tag,
                "is_synthetic_demo": True,
                "page_count": len(p.blueprint),
                "content_layouts": [lid.value for lid in p.content_layouts],
                "pages": pages_meta,
            }
        )
    return {"templates": packs_out}


def _load_or_build_gallery_deck(req: TemplatePreviewRequest, *, only_mosaic: bool = False):
    from .templates import INCREMENTAL_TEMPLATE_VARIANTS, build_incremental_template_deck

    pack = get_template_pack(req.template_pack_id)
    variant_key = (req.template_variant or "").strip()
    is_variant = variant_key in INCREMENTAL_TEMPLATE_VARIANTS
    pal_id = (req.palette_id or "").strip() or (
        str(INCREMENTAL_TEMPLATE_VARIANTS[variant_key]["palette_id"]) if is_variant else pack.recommended_palette_id
    )
    safe_pal = re.sub(r"[^A-Za-z0-9_-]", "_", pal_id)[:40]
    cache_tag = f"var_{variant_key}" if is_variant else pack.id.value
    cache_dir = _deck_dir("template_gallery") / f"v900_{cache_tag}__{safe_pal}__{req.discipline}"
    cache_dir.mkdir(parents=True, exist_ok=True)
    deck_json = cache_dir / "deck_spec.json"
    mosaic_json = cache_dir / "mosaic_spec.json"

    if deck_json.is_file():
        deck = DeckSpec.model_validate_json(deck_json.read_text(encoding="utf-8"))
    elif is_variant:
        deck = build_incremental_template_deck(
            variant_key,
            palette_id=pal_id,
            deck_id="template_gallery",
            figures_dir=cache_dir / "figures",
        )
        deck_json.write_text(deck.model_dump_json(by_alias=True, indent=2), encoding="utf-8")
    elif only_mosaic and mosaic_json.is_file():
        deck = DeckSpec.model_validate_json(mosaic_json.read_text(encoding="utf-8"))
    elif only_mosaic:
        deck = build_template_skeleton_deck(
            pack.id,
            palette_id=pal_id,
            discipline=req.discipline,
            deck_id="template_gallery",
            render_placeholders_dir=_deck_dir("template_gallery") / "slot_cache_v900",
            render_slide_nos={1, 2, 3, 4},
        )
        mosaic_json.write_text(deck.model_dump_json(by_alias=True), encoding="utf-8")
    else:
        deck = build_template_skeleton_deck(
            pack.id,
            palette_id=pal_id,
            discipline=req.discipline,
            deck_id="template_gallery",
            render_placeholders_dir=_deck_dir("template_gallery") / "slot_cache_v900",
        )
        deck_json.write_text(deck.model_dump_json(by_alias=True, indent=2), encoding="utf-8")
    return pack, pal_id, cache_dir, deck


GALLERY_THUMB_VERSION = "v900_tpl"


def _ensure_gallery_thumbnail(preview_p: Path) -> Path:
    """Create a crisp lightweight 480x270 JPEG thumbnail beside a Full-HD slide PNG (atomic write)."""
    from PIL import Image

    thumb_p = preview_p.with_name(preview_p.stem.replace("slide_", "thumb_") + ".jpg")
    if thumb_p.is_file() and thumb_p.stat().st_size > 1500 and thumb_p.stat().st_mtime >= preview_p.stat().st_mtime:
        return thumb_p
    tmp_thumb = thumb_p.with_name(f".{thumb_p.name}.{uuid.uuid4().hex[:6]}.tmp")
    with Image.open(preview_p) as im:
        rgb = im.convert("RGB")
        rgb.thumbnail((480, 270), Image.Resampling.LANCZOS)
        rgb.save(str(tmp_thumb), format="JPEG", quality=84, optimize=True)
    os.replace(tmp_thumb, thumb_p)
    return thumb_p


def _render_gallery_page_entry(sl, deck: DeckSpec, cache_dir: Path) -> Dict[str, object]:
    previews_dir = cache_dir / "previews"
    previews_dir.mkdir(parents=True, exist_ok=True)
    preview_p = previews_dir / f"slide_{sl.slide_no:02d}.png"
    if not preview_p.is_file() or preview_p.stat().st_size < 4000:
        ensure_slide_visual_ready(
            sl,
            deck,
            _deck_dir("template_gallery") / "slot_cache_v900",
            allow_synthetic=bool(deck.meta.is_synthetic_demo),
            slot_idx=sl.slide_no,
        )
        tmp_png = previews_dir / f".slide_{sl.slide_no:02d}.{uuid.uuid4().hex[:6]}.png"
        render_slide_preview_png(sl, deck, tmp_png)
        os.replace(tmp_png, preview_p)
    thumb_p = _ensure_gallery_thumbnail(preview_p)
    u = _with_cache_bust(_to_artifact_url(str(preview_p)) or "", GALLERY_THUMB_VERSION)
    tu = _with_cache_bust(_to_artifact_url(str(thumb_p)) or "", GALLERY_THUMB_VERSION)
    return {
        "slide_no": sl.slide_no,
        "slide_type": sl.slide_type.value,
        "layout_id": sl.layout_id.value,
        "title": sl.title,
        "section_name": sl.section_name,
        "preview_url": u,
        "thumb_url": tu,
    }


@app.get("/api/templates/showcase-grid")
def api_templates_showcase_grid(
    discipline: str = "general",
    palette_id: Optional[str] = None,
) -> Dict[str, object]:
    """Single fast batch call returning all 5 template packs with 1+3 mosaic (Cover + 3 inner pages) & 20-page URLs."""
    items: List[Dict[str, object]] = []
    for pack in list_template_packs():
        eff_pal = (palette_id or "").strip() or pack.recommended_palette_id
        req = TemplatePreviewRequest(template_pack_id=pack.id, palette_id=eff_pal, discipline=discipline or "general")
        _, pal_id, cache_dir, deck = _load_or_build_gallery_deck(req, only_mosaic=True)
        by_no = {sl.slide_no: sl for sl in deck.slides}
        # 1+3 Mosaic: right large cover (slide 1) + left 3 mini inner pages (TOC 2, Divider 3, Content/Chart 4)
        cover_entry = _render_gallery_page_entry(by_no[1], deck, cache_dir) if 1 in by_no else None
        mini_nums = [n for n in (2, 3, 4) if n in by_no]
        mini_entries = [_render_gallery_page_entry(by_no[n], deck, cache_dir) for n in mini_nums]
        # Include all 20 preview URLs immediately if already cached on disk (0ms 20-page carousel!)
        all_cached = all(
            (cache_dir / "previews" / f"slide_{sl.slide_no:02d}.png").is_file()
            and (cache_dir / "previews" / f"slide_{sl.slide_no:02d}.png").stat().st_size >= 4000
            for sl in deck.slides
        )
        all_pages = [_render_gallery_page_entry(sl, deck, cache_dir) for sl in deck.slides] if all_cached else []
        items.append(
            {
                "id": pack.id.value,
                "name": pack.name,
                "short_title": pack.short_title,
                "subtitle": pack.subtitle,
                "recommended_palette_id": pack.recommended_palette_id,
                "active_palette_id": pal_id,
                "signature_colors": get_palette(pal_id).slide_roles()["accents"],
                "page_count": len(deck.slides),
                "cover_slide": cover_entry,
                "mini_slides": mini_entries,
                "all_pages": all_pages,
            }
        )
    return {"discipline": discipline, "packs": items}


@app.post("/api/templates/poster")
def api_templates_poster(req: TemplatePreviewRequest) -> Dict[str, object]:
    """Render the poster showcase slice (8 left thumbnails + 3 large hero slides) on demand."""
    pack, pal_id, cache_dir, deck = _load_or_build_gallery_deck(req)
    by_no = {sl.slide_no: sl for sl in deck.slides}
    left_nums = [2, 3, 5, 6, 8, 12, 16, 20]
    hero_nums = [1, 4, 9]
    left_thumbs = [_render_gallery_page_entry(by_no[n], deck, cache_dir) for n in left_nums if n in by_no]
    hero_slides = [_render_gallery_page_entry(by_no[n], deck, cache_dir) for n in hero_nums if n in by_no]
    return {
        "template_pack_id": pack.id.value,
        "palette_id": pal_id,
        "page_count": len(deck.slides),
        "left_thumbs": left_thumbs,
        "hero_slides": hero_slides,
    }


@app.post("/api/templates/preview-pack")
def api_templates_preview_pack(req: TemplatePreviewRequest) -> Dict[str, object]:
    pack, pal_id, cache_dir, deck = _load_or_build_gallery_deck(req)
    artifact_urls: Dict[str, str] = {}
    pages_out: List[Dict[str, object]] = []
    for sl in deck.slides:
        entry = _render_gallery_page_entry(sl, deck, cache_dir)
        artifact_urls[f"slide_{sl.slide_no:02d}"] = str(entry["preview_url"])
        pages_out.append(entry)

    return {
        "template_pack_id": pack.id.value,
        "palette_id": pal_id,
        "page_count": len(deck.slides),
        "deck_spec": deck.model_dump(by_alias=True),
        "artifact_urls": artifact_urls,
        "pages": pages_out,
    }


@app.post("/api/templates/skeleton")
def api_templates_skeleton(req: TemplatePreviewRequest) -> Dict[str, object]:
    from .templates import INCREMENTAL_TEMPLATE_VARIANTS, build_incremental_template_deck

    pack = get_template_pack(req.template_pack_id)
    variant_key = (req.template_variant or "").strip()
    is_variant = variant_key in INCREMENTAL_TEMPLATE_VARIANTS
    pal_id = (req.palette_id or "").strip() or (
        str(INCREMENTAL_TEMPLATE_VARIANTS[variant_key]["palette_id"]) if is_variant else pack.recommended_palette_id
    )
    deck_id = f"deck_tpl_{uuid.uuid4().hex[:8]}"
    d_dir = _deck_dir(deck_id)
    safe_pal = re.sub(r"[^A-Za-z0-9_-]", "_", pal_id)[:40]
    cache_tag = f"var_{variant_key}" if is_variant else pack.id.value
    gallery_cache = _deck_dir("template_gallery") / f"v900_{cache_tag}__{safe_pal}__{req.discipline}"
    shared_slots = _deck_dir("template_gallery") / "slot_cache_v900"

    if is_variant:
        deck = build_incremental_template_deck(
            variant_key,
            palette_id=pal_id,
            deck_id=deck_id,
            figures_dir=d_dir / "figures",
        )
    else:
        deck = build_template_skeleton_deck(
            pack.id,
            palette_id=pal_id,
            discipline=req.discipline,
            deck_id=deck_id,
            render_placeholders_dir=shared_slots,
        )
    bust = uuid.uuid4().hex[:6]
    previews_dir = d_dir / "previews"
    previews_dir.mkdir(parents=True, exist_ok=True)
    cache_prev_dir = gallery_cache / "previews"
    cache_prev_dir.mkdir(parents=True, exist_ok=True)
    for sl in deck.slides:
        dst_png = previews_dir / f"slide_{sl.slide_no:02d}.png"
        cached_png = cache_prev_dir / f"slide_{sl.slide_no:02d}.png"
        if cached_png.is_file() and cached_png.stat().st_size > 4000:
            shutil.copy2(cached_png, dst_png)
        else:
            render_slide_preview_png(sl, deck, dst_png)
            try:
                tmp_c = cache_prev_dir / f".slide_{sl.slide_no:02d}.{uuid.uuid4().hex[:6]}.png"
                shutil.copy2(dst_png, tmp_c)
                os.replace(tmp_c, cached_png)
            except Exception:
                pass
    (d_dir / "deck_spec.json").write_text(deck.model_dump_json(by_alias=True, indent=2), encoding="utf-8")
    return {
        "deck_spec": deck.model_dump(by_alias=True),
        "artifact_urls": {
            f"slide_{sl.slide_no:02d}": _with_cache_bust(
                _to_artifact_url(str(d_dir / "previews" / f"slide_{sl.slide_no:02d}.png")),
                bust,
            )
            for sl in deck.slides
        },
        "asset_urls": _collect_asset_urls(deck, cache_tag=bust),
    }


@app.post("/api/templates/apply")
def api_templates_apply(req: TemplateApplyRequest) -> Dict[str, object]:
    import threading

    deck = req.deck_spec
    apply_template_pack_to_deck(
        deck,
        req.template_pack_id,
        design_style_override=req.design_style,
        cover_template_override=req.cover_template,
        template_variant=req.template_variant,
    )
    if req.palette_id and req.palette_id.strip():
        deck.meta.palette_id = req.palette_id.strip()

    d_dir = _deck_dir(deck.meta.deck_id)
    prev_dir = d_dir / "previews"
    prev_dir.mkdir(parents=True, exist_ok=True)
    factory = ScientificFigureFactory(settings=settings) if req.rerender_figures else None
    bust = f"{deck.meta.template_pack_id.value if deck.meta.template_pack_id else 'tpl'}_{uuid.uuid4().hex[:6]}"
    safe_pid = re.sub(r"[^A-Za-z0-9_-]", "_", deck.meta.palette_id)

    shared_slots = _deck_dir("template_gallery") / "slot_cache_v900"
    allow_syn = bool(deck.meta.is_synthetic_demo)

    if req.fast_preview and not req.rerender_figures:
        priority_set = {1, int(req.active_slide_no or 1)}
        sync_slides = [sl for sl in deck.slides if sl.slide_no in priority_set]
        if not sync_slides and deck.slides:
            sync_slides = [deck.slides[0]]
        sync_nos = {sl.slide_no for sl in sync_slides}
        bg_slides_nos = [sl.slide_no for sl in deck.slides if sl.slide_no not in sync_nos]

        for sl in sync_slides:
            ensure_slide_visual_ready(sl, deck, shared_slots, allow_synthetic=allow_syn, slot_idx=sl.slide_no)
            render_slide_preview_png(sl, deck, prev_dir / f"slide_{sl.slide_no:02d}.png")

        (d_dir / "deck_spec.json").write_text(deck.model_dump_json(by_alias=True, indent=2), encoding="utf-8")

        if bg_slides_nos:
            deck_copy = deck.model_copy(deep=True)

            def _bg_render() -> None:
                for bsl in deck_copy.slides:
                    if bsl.slide_no not in sync_nos:
                        target_png = prev_dir / f"slide_{bsl.slide_no:02d}.png"
                        tmp_png = prev_dir / f".tmp_slide_{bsl.slide_no:02d}_{uuid.uuid4().hex[:6]}.png"
                        try:
                            ensure_slide_visual_ready(bsl, deck_copy, shared_slots, allow_synthetic=allow_syn, slot_idx=bsl.slide_no)
                            render_slide_preview_png(bsl, deck_copy, tmp_png)
                            if tmp_png.is_file():
                                os.replace(tmp_png, target_png)
                        except Exception:
                            if tmp_png.is_file():
                                tmp_png.unlink(missing_ok=True)

            threading.Thread(target=_bg_render, daemon=True).start()

        return {
            "deck_spec": deck.model_dump(by_alias=True),
            "artifact_urls": {
                f"slide_{sl.slide_no:02d}": _with_cache_bust(
                    _to_artifact_url(str(prev_dir / f"slide_{sl.slide_no:02d}.png")),
                    bust,
                )
                for sl in sync_slides
            },
            "asset_urls": _collect_asset_urls(deck, cache_tag=bust),
            "pending_slides": bg_slides_nos,
        }

    for sl in deck.slides:
        if factory is not None and sl.slide_type == SlideType.content and sl.figure_spec:
            factory.render_figure_spec(
                sl.figure_spec,
                output_dir=d_dir / "figures" / f"slide_{sl.slide_no:02d}_{safe_pid}",
                palette_id=deck.meta.palette_id,
                is_proposal=deck.meta.is_proposal,
            )
        ensure_slide_visual_ready(sl, deck, shared_slots, allow_synthetic=allow_syn, slot_idx=sl.slide_no)
        render_slide_preview_png(sl, deck, prev_dir / f"slide_{sl.slide_no:02d}.png")

    (d_dir / "deck_spec.json").write_text(deck.model_dump_json(by_alias=True, indent=2), encoding="utf-8")
    return {
        "deck_spec": deck.model_dump(by_alias=True),
        "artifact_urls": {
            f"slide_{sl.slide_no:02d}": _with_cache_bust(
                _to_artifact_url(str(prev_dir / f"slide_{sl.slide_no:02d}.png")),
                bust,
            )
            for sl in deck.slides
        },
        "asset_urls": _collect_asset_urls(deck, cache_tag=bust),
    }


def _serialize_paper_figure_entry(fig: Dict[str, Any], bust: Optional[str] = None) -> Dict[str, Any]:
    root = settings.artifacts_root.resolve()
    png_p = str(fig.get("png_path") or "")
    rel_p = Path(png_p).resolve().relative_to(root).as_posix() if png_p and Path(png_p).is_file() else ""
    u = _to_artifact_url(png_p)
    if bust and u:
        u = _with_cache_bust(u, bust)
    src_urls: Dict[str, str] = {}
    for ext_k, ext_p in (fig.get("sources") or {}).items():
        if ext_p and Path(ext_p).is_file():
            eu = _to_artifact_url(str(ext_p))
            if eu:
                src_urls[ext_k] = eu
    return {
        "figure_id": fig.get("figure_id"),
        "figure_type": fig.get("figure_type"),
        "title": fig.get("title"),
        "caption": fig.get("caption"),
        "engine": fig.get("engine"),
        "width": fig.get("width", 1200),
        "height": fig.get("height", 720),
        "rel_path": rel_p,
        "png_url": u,
        "source_urls": src_urls,
        "prompt_blueprint": fig.get("prompt_blueprint", ""),
    }


class PaperFigureApplyRequest(BaseModel):
    deck_id: str
    slide_no: int = 1
    asset_id: str = "paper_fig"
    figure_rel_path: str
    label: Optional[str] = None
    sublabel: Optional[str] = None


@app.get("/api/skills/paper-to-figure")
def api_get_paper_to_figure_skill() -> Dict[str, object]:
    return {
        "name": "paper-to-figure",
        "version": "1.0",
        "content": load_paper_to_figure_skill(),
        "presets": PAPER_FIGURE_PRESETS,
    }


@app.post("/api/paper-figure/generate")
async def api_paper_figure_generate(
    request: Request,
    file: Optional[UploadFile] = File(default=None),
    paper_text: str = Form(default=""),
    paper_title: str = Form(default=""),
    figure_type: str = Form(default="mechanism_cycle"),
    palette_id: str = Form(default="lancet"),
    discipline: str = Form(default="auto"),
    custom_instruction: str = Form(default=""),
    use_ai_image: bool = Form(default=False),
) -> Dict[str, object]:
    if (file is None or not file.filename) and not paper_text.strip():
        raise HTTPException(status_code=400, detail="请上传论文文件（.pdf/.docx/.txt）或输入论文摘要/方法文本。")

    session_id = f"pfig_{uuid.uuid4().hex[:8]}"
    fig_dir = _deck_dir(session_id)
    parsed_doc: Optional[ParsedDocument] = None
    if file is not None and file.filename:
        up_p = fig_dir / f"source_{Path(file.filename).name}"
        _save_upload_limited(file, up_p)
        parsed_doc = parse_document_file(
            up_p,
            image_output_dir=fig_dir / "extracted_images",
            default_title=paper_title.strip() or Path(file.filename).stem,
        )

    req_settings, provider, billing_info = _resolve_request_provider(request, consume_for_plan=True)
    bust = uuid.uuid4().hex[:6]
    try:
        agent = PaperFigureAgent(provider=provider)
        manifest = agent.generate_from_paper(
            output_dir=fig_dir,
            paper_title=paper_title.strip(),
            raw_text=paper_text,
            parsed_doc=parsed_doc,
            figure_type=figure_type,
            palette_id=palette_id,
            discipline=discipline,
            custom_instruction=custom_instruction,
            use_ai_image=use_ai_image,
        )
    except Exception:
        if billing_info and billing_info.get("cost"):
            billing_store.refund(billing_info["code"], amount=billing_info["cost"], detail="paper_figure_failed")
        raise

    return {
        "session_id": session_id,
        "paper_title": manifest["paper_title"],
        "detected_discipline": manifest["detected_discipline"],
        "discipline_name": manifest["discipline_name"],
        "palette_id": manifest["palette_id"],
        "figure_type": manifest["figure_type"],
        "engine_used": manifest["engine_used"],
        "prompt_blueprint": manifest["prompt_blueprint"],
        "figures": [_serialize_paper_figure_entry(f, bust=bust) for f in manifest.get("figures", [])],
        "billing": billing_info,
    }


@app.post("/api/paper-figure/apply")
def api_paper_figure_apply(req: PaperFigureApplyRequest) -> Dict[str, object]:
    src = _resolve_artifact_path(req.figure_rel_path)
    d_dir = _deck_dir(req.deck_id)
    up_dir = d_dir / "uploads"
    up_dir.mkdir(parents=True, exist_ok=True)
    target = up_dir / f"slide_{req.slide_no:02d}_{req.asset_id}_{uuid.uuid4().hex[:6]}.png"
    shutil.copy2(src, target)
    asset = FigureAsset(
        asset_id=req.asset_id,
        engine=EngineType.uploaded_image,
        label=req.label,
        sublabel=req.sublabel,
        png_path=str(target),
    )
    return {
        "asset": asset.model_dump(),
        "png_url": _with_cache_bust(_to_artifact_url(str(target)), uuid.uuid4().hex[:6]),
    }

class RouteScientificFiguresRequest(BaseModel):
    text: str
    palette_id: str = "lancet"
    deck_id: Optional[str] = None
    allow_pubchem: bool = False


@app.post("/api/figures/route-from-text")
def api_route_scientific_figures(request: Request, req: RouteScientificFiguresRequest) -> Dict[str, object]:
    if not (req.text or "").strip():
        raise HTTPException(status_code=400, detail="输入文本不能为空。")
    from .agents.sci_figure_router import route_scientific_figures_from_text

    _, provider, _ = _resolve_request_provider(request, consume_for_plan=False)
    out_dir = _deck_dir(req.deck_id or f"sci_fig_{uuid.uuid4().hex[:8]}") / "routed_figures"
    res = route_scientific_figures_from_text(
        req.text,
        out_dir,
        palette_id=req.palette_id,
        provider=provider,
        allow_pubchem=req.allow_pubchem,
    )
    bust = uuid.uuid4().hex[:6]
    enriched_figs: List[Dict[str, object]] = []
    for fig in res.get("figures", []):
        item = dict(fig)
        if item.get("png_path"):
            item["png_url"] = _with_cache_bust(_to_artifact_url(str(item["png_path"])) or "", bust)
        if item.get("svg_path"):
            item["svg_url"] = _with_cache_bust(_to_artifact_url(str(item["svg_path"])) or "", bust)
        enriched_figs.append(item)
    return {**res, "figures": enriched_figs}


app.include_router(v6_router)


@app.get("/api/artifacts/{file_path:path}")
def api_get_artifact(file_path: str):
    target = (settings.artifacts_root / file_path).resolve()
    root = settings.artifacts_root.resolve()
    if root not in target.parents and target != root:
        raise HTTPException(status_code=403, detail="Forbidden artifact path")
    if not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail="Artifact not found")
    is_static_cache = any(
        seg in file_path
        for seg in ("template_gallery/", "paradigm_showcase_v6/", "discipline_showcase/", "sample_2page_v61/", "sample_lit_composite/")
    )
    cc = "public, max-age=86400" if is_static_cache else "no-cache"
    return FileResponse(str(target), headers={"Cache-Control": cc})


@app.get("/{full_path:path}")
def serve_frontend_spa(full_path: str):
    """Serve bundled Vite production SPA on the same port when frontend/dist is built."""
    if full_path == "api" or full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="API route not found")
    dist = _frontend_dist_dir().resolve()
    index_file = dist / "index.html"
    if not index_file.exists():
        return {
            "status": "backend_only",
            "message": "Frontend not built yet. Run npm run build in frontend/.",
        }
    if full_path:
        candidate = (dist / full_path).resolve()
        if dist in candidate.parents and candidate.is_file():
            cache_hdr = (
                "public, max-age=31536000, immutable"
                if full_path.startswith("assets/")
                else "no-cache, must-revalidate"
            )
            return FileResponse(str(candidate), headers={"Cache-Control": cache_hdr})
    return FileResponse(
        str(index_file),
        headers={"Cache-Control": "no-cache, no-store, must-revalidate", "Pragma": "no-cache", "Expires": "0"},
    )
