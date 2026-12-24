"""Research Companion (Emotional Value) & Personal WeChat Mini Program API Router.

Provides:
- GET  /api/companion/daily            : Time-aware lab greeting + academic daily fortune slip + loading quips
- POST /api/companion/translate-review : Calm, actionable translation of harsh reviewer/advisor comments
- POST /api/wx/login                   : WeChat jscode2session (when WX_APPID/SECRET configured) or guest fallback
- GET  /api/wx/profile                 : Cumulative saved-time & unlocked academic badges
- POST /api/wx/milestone               : Record tool completion milestone & return warm encouragement
- POST /api/wx/quick-pptx              : One-tap deterministic local PPTX build + Slide 1 preview PNG for Mini Program
"""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import re
import sqlite3
import threading
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx
from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from pydantic import BaseModel

from .agents.doc_parser import parse_document_file
from .agents.planner_agent import PlannerAgent
from .builder.ppt_core import compile_deck_to_pptx
from .config import get_settings
from .figure_factory.factory import ScientificFigureFactory
from .providers.llm_image_provider import ModelProvider, settings_from_request_headers
from .qa.slide_renderer import render_slide_preview_png
from .schemas.deck_spec import ScenarioType, TemplatePackId
from .templates import ensure_slide_visual_ready


companion_router = APIRouter(tags=["companion_wx"])

_DB_LOCK = threading.Lock()
_MAX_UPLOAD_BYTES = int(os.environ.get("MAX_UPLOAD_MB", "20")) * 1024 * 1024

_ACTION_META: Dict[str, Dict[str, Any]] = {
    "pptx": {"col": "pptx_cnt", "minutes": 45, "label": "学术 PPT"},
    "mechanism": {"col": "mech_cnt", "minutes": 35, "label": "机制图"},
    "split": {"col": "split_cnt", "minutes": 20, "label": "组合图拆解"},
    "chemdraw": {"col": "chemdraw_cnt", "minutes": 15, "label": "ChemDraw 结构"},
    "wash": {"col": "wash_cnt", "minutes": 15, "label": "荧光洗图"},
}

_LOADING_QUIPS: List[str] = [
    "正在帮你的数据穿上顶刊西装…",
    "正在给分子寻找最优雅的键角…",
    "正在消除 Reviewer 2 可能挑刺的像素…",
    "正在整理页边距，强迫症看了都说稳…",
    "排版交给我，待会早点回宿舍休息…",
    "正在校准图注与字体层次，汇报气场拉满…",
]

_FORTUNE_SLIPS: List[Dict[str, Any]] = [
    {
        "id": "f01",
        "rank": "上上签",
        "title": "过柱一次纯",
        "suitable": ["跑 TLC 点板", "投递初稿", "组会先讲结论"],
        "avoid": ["不标比例尺", "把图命名为最终版_终极版"],
        "blessing": "你熬过的夜，都会变成色谱柱里那道干干净净的主峰。",
    },
    {
        "id": "f02",
        "rank": "大吉签",
        "title": "外审零大修",
        "suitable": ["整理三线表", "润色摘要", "复核对照组"],
        "avoid": ["熬夜硬改参考文献", "忽略误差棒定义"],
        "blessing": "审稿意见再尖锐，拆开看也就那几个补实验的小问题，稳住就能过。",
    },
    {
        "id": "f03",
        "rank": "稳过签",
        "title": "组会零卡壳",
        "suitable": ["先跑一版 PPT 框架", "检查 p 值星号", "喝杯温水"],
        "avoid": ["一页塞满 300 字", "临时才发现缺致谢页"],
        "blessing": "今天的汇报重点清晰、逻辑闭环，导师大概率点头说“继续往下做”。",
    },
    {
        "id": "f04",
        "rank": "灵感签",
        "title": "图表零噪点",
        "suitable": ["洗净暗底荧光图", "重绘机理箭头", "统一字体字号"],
        "avoid": ["截图拉伸变形", "用高饱和红绿撞色"],
        "blessing": "一张干净高级的主图，胜过三段费力解释的结果描述。",
    },
    {
        "id": "f05",
        "rank": "高产签",
        "title": "数据一次齐",
        "suitable": ["补齐生物学重复", "备份原始表格", "整理合成路线"],
        "avoid": ["不写实验条件单位", "忘了记录批号"],
        "blessing": "严谨的记录就是底气，今天推进的每一小步都算数。",
    },
    {
        "id": "f06",
        "rank": "顺遂签",
        "title": "反应高收率",
        "suitable": ["画 ChemDraw 路线", "核对核磁归属", "检查当量比"],
        "avoid": ["心急升温过头", "跳过干燥除水步骤"],
        "blessing": "条件调对以后，产物自然会来见你。祝今天收率飘红。",
    },
    {
        "id": "f07",
        "rank": "安心签",
        "title": "早睡不掉发",
        "suitable": ["把排版交给工具", "定好明早闹钟", "散步十分钟"],
        "avoid": ["凌晨三点改字号", "空腹灌第三杯冰美式"],
        "blessing": "科研是长跑不是冲刺，保存好工程文件，今晚允许自己准时关机。",
    },
    {
        "id": "f08",
        "rank": "破局签",
        "title": "机理一眼通",
        "suitable": ["梳理上下游因果", "精读一篇综述", "画一版草图"],
        "avoid": ["盲目堆叠缩写", "跳过对照讨论"],
        "blessing": "卡壳的时候换个角度看通路，往往就豁然开朗了。",
    },
    {
        "id": "f09",
        "rank": "好运签",
        "title": "仪器不排队",
        "suitable": ["预约表征机时", "批量导出高清图", "整理实验台"],
        "avoid": ["临开会才找 U 盘", "覆盖原始数据"],
        "blessing": "今天从预约到出谱都会比预期顺利一点点。",
    },
    {
        "id": "f10",
        "rank": "丰收签",
        "title": "阴性也有用",
        "suitable": ["排除无关变量", "修正研究假设", "和同门复盘"],
        "avoid": ["因为波动情绪内耗", "怀疑自己不行"],
        "blessing": "排除了错路，本身就是在给正确答案腾地方。",
    },
    {
        "id": "f11",
        "rank": "提速签",
        "title": "答辩超从容",
        "suitable": ["默念前三页开场", "准备 Q&A 要点", "统一配色体系"],
        "avoid": ["语速越讲越快", "背稿忘记看评委"],
        "blessing": "没人比你更懂自己的课题，自信站在台上就行。",
    },
    {
        "id": "f12",
        "rank": "聚焦签",
        "title": "只攻一件事",
        "suitable": ["拆完一篇主图", "写完一段 Methods", "关掉多余弹窗"],
        "avoid": ["同时开 40 个文献标签", "边做实验边刷消息"],
        "blessing": "今天只要完整收尾一件小事，就已经很棒了。",
    },
]

_REVIEW_RULES: List[Dict[str, Any]] = [
    {
        "tag": "实验对照",
        "keywords": ["control", "baseline", "ablation", "vehicle", "sham", "对照", "基线", "消融", "空白"],
        "gentle_decode": "审稿人不是否定你的正向结果，而是想确认效果确实来自你的核心变量。",
        "action_item": "补列阳性/阴性对照或简明消融表，在图注中写清各组处理条件。",
        "reply_en": "We thank the reviewer for emphasizing the importance of rigorous controls. We have added the requested control/baseline comparison and clarified the experimental conditions in the revised Methods and Figure Legend.",
    },
    {
        "tag": "统计检验",
        "keywords": ["statistic", "p-value", "p value", "sample size", "replicate", "significance", "error bar", "样本", "显著", "统计", "重复", "误差棒", "n="],
        "gentle_decode": "专家关注的是结论的稳健性，只要把重复次数、检验方法和误差棒口径写透，很容易加分。",
        "action_item": "明确标注生物学重复数 n、SD/SEM 定义及具体统计检验方法（如 t-test / ANOVA + 校正）。",
        "reply_en": "We appreciate this helpful suggestion. We have now specified the exact sample size (n), error bar definitions (mean ± SD/SEM), and statistical test methods with exact P values across all relevant figures and text.",
    },
    {
        "tag": "机理证据",
        "keywords": ["mechanism", "why", "causal", "pathway", "evidence", "validation", "in vivo", "机理", "机制", "因果", "验证", "通路", "深入"],
        "gentle_decode": "对方认可你的现象很有趣，只是希望故事线更完整，从“相关性”再往前推半步到“机制支撑”。",
        "action_item": "补充关键节点验证实验或引用文献支撑机制解释，并在讨论中适度收束因果表述。",
        "reply_en": "We agree that deeper mechanistic validation strengthens the manuscript. We have supplemented supporting evidence (or clarified the proposed mechanism with appropriate caution) and updated the schematic figure accordingly.",
    },
    {
        "tag": "图表规范",
        "keywords": ["figure", "unclear", "resolution", "label", "scale bar", "legend", "readable", "color", "图", "模糊", "比例尺", "字号", "标注", "配色", "清晰"],
        "gentle_decode": "好消息！这类意见最容易快速解决，修完会让审稿人第一眼感觉非常专业。",
        "action_item": "统一提高分辨率至 ≥300 DPI，放大坐标轴字号，核对比例尺与色盲友好配色并完善图注。",
        "reply_en": "Thank you for pointing this out. We have regenerated the figure at high resolution (≥300 DPI), enlarged axis labels, verified scale bars, and refined the figure legend for maximum readability.",
    },
    {
        "tag": "创新性表述",
        "keywords": ["novel", "incremental", "significance", "contribution", "compare", "prior work", "创新", "新颖", "意义", "区别", "已有工作"],
        "gentle_decode": "这往往不是你没创新，而是前言里把自己的独特突破藏得太深了。",
        "action_item": "用 1–2 句话定量对比前人代表性工作，直接亮出本工作的核心优势或适用边界。",
        "reply_en": "We thank the reviewer for raising this point. In the revised Introduction and Discussion, we explicitly contrast our approach with prior studies and highlight the key quantitative advantages and broader implications.",
    },
    {
        "tag": "可复现细节",
        "keywords": ["detail", "method", "protocol", "reproduc", "parameter", "concentration", "condition", "细节", "方法", "参数", "条件", "复现", "浓度", "时间"],
        "gentle_decode": "审稿人愿意问到实验参数细节，恰恰说明他认真看完了你的稿子并觉得值得复现。",
        "action_item": "逐项补齐试剂来源/纯度、反应温度时间、浓度梯度或代码超参数。",
        "reply_en": "We appreciate the reviewer's careful reading. All missing experimental parameters (reagent sources, concentrations, reaction conditions, and instrument settings) have been added to the Methods / Supporting Information.",
    },
    {
        "tag": "安全性与选择性",
        "keywords": ["toxic", "safety", "selectiv", "off-target", "side effect", "stability", "毒性", "安全", "选择性", "脱靶", "稳定"],
        "gentle_decode": "药化与生物方向很常见的严谨把关，不一定全要大做动物实验，先补充关键讨论或体外指标就能稳妥回应。",
        "action_item": "补充细胞毒性/选择性指数/稳定性数据，或在 Limitations 中客观说明后续体内评价计划。",
        "reply_en": "We agree that evaluating selectivity and safety is critical. We have provided the corresponding selectivity/stability assessment (and discussed translational safety considerations as a limitation for future in vivo follow-up).",
    },
    {
        "tag": "语言与结构",
        "keywords": ["writing", "grammar", "typo", "english", "verbose", "clarity", "structure", "逻辑", "表达", "语法", "润色", "冗长", "错别字"],
        "gentle_decode": "逻辑主体是被接受的，只是表达还可以更利落紧凑。",
        "action_item": "拆短长难句、统一全文专业术语缩写，检查标题结论句与图表一一对应。",
        "reply_en": "Thank you for the constructive comment. We have carefully proofread the entire manuscript, tightened verbose sentences, and standardized terminology throughout.",
    },
]


def _companion_db_path() -> Path:
    st = get_settings(ensure_dirs=True)
    db_root = Path(os.environ.get("BILLING_DB_PATH", str(st.artifacts_root / "wx_companion.db"))).parent
    db_root.mkdir(parents=True, exist_ok=True)
    return db_root / "wx_companion.db"


def _init_db() -> sqlite3.Connection:
    conn = sqlite3.connect(str(_companion_db_path()), timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS wx_profiles (
            uid TEXT PRIMARY KEY,
            pptx_cnt INTEGER NOT NULL DEFAULT 0,
            mech_cnt INTEGER NOT NULL DEFAULT 0,
            split_cnt INTEGER NOT NULL DEFAULT 0,
            chemdraw_cnt INTEGER NOT NULL DEFAULT 0,
            wash_cnt INTEGER NOT NULL DEFAULT 0,
            saved_minutes INTEGER NOT NULL DEFAULT 0,
            updated_at TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS wx_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            uid TEXT NOT NULL,
            kind TEXT NOT NULL,
            title TEXT NOT NULL,
            preview_url TEXT NOT NULL DEFAULT '',
            file_url TEXT NOT NULL DEFAULT '',
            filename TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL
        )
        """
    )
    conn.commit()
    return conn


def _compute_badges(row: Dict[str, int]) -> List[Dict[str, Any]]:
    badges = [
        {"id": "first_step", "name": "顺利开张", "desc": "完成任意 1 次科研操作", "unlocked": (row["pptx_cnt"] + row["mech_cnt"] + row["split_cnt"] + row["chemdraw_cnt"] + row["wash_cnt"]) >= 1},
        {"id": "chemdraw_fast", "name": "ChemDraw 极速手", "desc": "生成 ≥ 2 次结构/反应式", "unlocked": row["chemdraw_cnt"] >= 2},
        {"id": "washer_clean", "name": "荧光图洁癖", "desc": "洗图或拆图 ≥ 2 次", "unlocked": (row["wash_cnt"] + row["split_cnt"]) >= 2},
        {"id": "group_ready", "name": "组会稳过达人", "desc": "制作 ≥ 2 份汇报 PPT", "unlocked": row["pptx_cnt"] >= 2},
        {"id": "time_saver", "name": "科研效率大师", "desc": "累计省下 ≥ 120 分钟", "unlocked": row["saved_minutes"] >= 120},
    ]
    return badges


def _serialize_profile(row: Optional[sqlite3.Row], uid: str) -> Dict[str, Any]:
    data = {
        "uid": uid,
        "pptx_cnt": int(row["pptx_cnt"]) if row else 0,
        "mech_cnt": int(row["mech_cnt"]) if row else 0,
        "split_cnt": int(row["split_cnt"]) if row else 0,
        "chemdraw_cnt": int(row["chemdraw_cnt"]) if row else 0,
        "wash_cnt": int(row["wash_cnt"]) if row else 0,
        "saved_minutes": int(row["saved_minutes"]) if row else 0,
        "updated_at": str(row["updated_at"]) if row else "",
    }
    data["badges"] = _compute_badges(data)
    data["total_actions"] = (
        data["pptx_cnt"] + data["mech_cnt"] + data["split_cnt"] + data["chemdraw_cnt"] + data["wash_cnt"]
    )
    return data


def _time_greeting(hour: int) -> tuple[str, str, bool]:
    h = hour % 24
    if 0 <= h < 5:
        return "深夜实验台模式已开启", "先把排版交给我，早点回宿舍休息。", True
    if 5 <= h < 9:
        return "早安，科研人", "趁上午脑子清醒，先把今天最核心的一张图搞定。", False
    if 9 <= h < 12:
        return "上午好", "实验稳步推进中，图表和 PPT 随时交给我。", False
    if 12 <= h < 14:
        return "午间小憩一下", "吃顿好的再战，别让饥饿影响你判断 p 值。", False
    if 14 <= h < 18:
        return "下午好", "高效处理时间，把杂乱的图和表快速收拾干净。", False
    if 18 <= h < 23:
        return "晚上好，辛苦了", "收尾完这波排版就早点收工，明天的汇报稳的。", False
    return "夜深了，注意护眼", "繁琐格式交给工具处理，留点精力给自己。", True


@companion_router.get("/api/companion/daily")
def api_companion_daily(hour: int = -1, redraw: int = 0) -> Dict[str, Any]:
    now_cst = _dt.datetime.now(_dt.timezone(_dt.timedelta(hours=8)))
    use_hour = now_cst.hour if hour < 0 else hour
    greeting, sub_greeting, is_late = _time_greeting(use_hour)
    date_str = now_cst.strftime("%Y-%m-%d")
    seed_val = int(hashlib.sha256(f"{date_str}:{redraw}".encode("utf-8")).hexdigest()[:8], 16)
    fortune = _FORTUNE_SLIPS[seed_val % len(_FORTUNE_SLIPS)]
    return {
        "date": date_str,
        "greeting": greeting,
        "sub_greeting": sub_greeting,
        "is_late_night": is_late,
        "fortune": fortune,
        "loading_quips": _LOADING_QUIPS,
    }


class ReviewTranslateRequest(BaseModel):
    text: str
    tone: str = "warm"


def _deterministic_translate_review(text: str) -> Dict[str, Any]:
    low = text.lower()
    matched: List[Dict[str, str]] = []
    for rule in _REVIEW_RULES:
        hits = [kw for kw in rule["keywords"] if kw.lower() in low]
        if hits:
            matched.append(
                {
                    "tag": rule["tag"],
                    "raw_concern": f"提及关键词：{', '.join(hits[:3])}",
                    "gentle_decode": rule["gentle_decode"],
                    "action_item": rule["action_item"],
                    "_reply": rule["reply_en"],
                }
            )
    if not matched:
        matched.append(
            {
                "tag": "综合建议",
                "raw_concern": "一般性修改意见",
                "gentle_decode": "把情绪词先滤掉，对方其实只是希望表达更严谨、数据与结论更一一对应。",
                "action_item": "先逐条编号列出对方核心诉求，能补图的补图，不能补的在 Discussion 里客观说明局限性。",
                "_reply": "We thank the reviewer for the thoughtful feedback. We have carefully addressed each concern in the revised manuscript and highlighted all corresponding changes in the marked-up version.",
            }
        )

    matched = matched[:4]
    reply_lines = [
        "Dear Reviewer / Advisor,",
        "",
        "Thank you very much for your insightful and constructive comments, which have significantly helped us improve the rigor and clarity of this work.",
        "",
    ]
    for i, item in enumerate(matched, start=1):
        reply_lines.append(f"{i}. [{item['tag']}] {item['_reply']}")
    reply_lines.extend(["", "We hope these revisions satisfactorily address your concerns."])

    core_points = [{k: v for k, v in m.items() if k != "_reply"} for m in matched]
    return {
        "comfort_summary": (
            f"先深呼吸一下——这段意见听起来语气可能偏冲，但剥离情绪后其实只集中在 "
            f"{len(core_points)} 个具体可修点（{'、'.join(p['tag'] for p in core_points)}），完全不等于否定你的研究价值。"
        ),
        "core_points": core_points,
        "reply_en": "\n".join(reply_lines),
        "reply_zh_tip": "回复秘诀：先致谢再逐点给证据，不辩解情绪；能补的数据给页码/图号，暂无法补的坦诚写进 Limitations。",
        "engine": "deterministic",
    }


@companion_router.post("/api/companion/translate-review")
def api_translate_review(request: Request, req: ReviewTranslateRequest) -> Dict[str, Any]:
    raw = (req.text or "").strip()
    if len(raw) < 4:
        raise HTTPException(status_code=400, detail="请先粘贴导师评语或审稿意见（至少 4 个字符）。")

    det = _deterministic_translate_review(raw)

    # Optional BYOK LLM enhancement when caller provides a real text model key
    hdr_provider = request.headers.get("x-llm-provider", "").strip().lower()
    if hdr_provider and hdr_provider not in {"local", ""}:
        try:
            st = get_settings()
            req_s = settings_from_request_headers(st, request.headers)
            provider = ModelProvider(req_s)
            if provider.active_text_backend() != "local":
                sys_p = (
                    "你是一位温和、懂科研的学术写作导师。请把语气尖锐的导师评语或审稿意见翻译成："
                    "1) comfort_summary: 一句温和不油腻的安慰与去情绪化总结；"
                    "2) core_points: 1-4个数组元素，每项含 tag, raw_concern, gentle_decode, action_item；"
                    "3) reply_en: 专业得体礼貌的英文 point-by-point 回复模板；"
                    "4) reply_zh_tip: 一句中文沟通提醒。"
                    "严格输出 JSON 对象，不要 markdown 代码块。"
                )
                txt = provider.generate_text(sys_p, raw[:3000], max_tokens=1600, temperature=0.35, timeout=30.0)
                if txt:
                    m = re.search(r"\{[\s\S]*\}", txt)
                    if m:
                        parsed = json.loads(m.group(0))
                        if isinstance(parsed.get("core_points"), list) and parsed.get("comfort_summary"):
                            return {
                                "comfort_summary": str(parsed["comfort_summary"]),
                                "core_points": parsed["core_points"][:4],
                                "reply_en": str(parsed.get("reply_en") or det["reply_en"]),
                                "reply_zh_tip": str(parsed.get("reply_zh_tip") or det["reply_zh_tip"]),
                                "engine": f"llm:{provider.active_text_model_name()}",
                            }
        except Exception:
            pass

    return det


class WxLoginRequest(BaseModel):
    code: str = ""
    uid: str = ""


@companion_router.post("/api/wx/login")
def api_wx_login(req: WxLoginRequest) -> Dict[str, Any]:
    st = get_settings()
    uid = ""
    mode = "guest"
    if req.code and st.wx_appid and st.wx_appsecret:
        try:
            with httpx.Client(timeout=8.0) as client:
                r = client.get(
                    "https://api.weixin.qq.com/sns/jscode2session",
                    params={
                        "appid": st.wx_appid,
                        "secret": st.wx_appsecret,
                        "js_code": req.code,
                        "grant_type": "authorization_code",
                    },
                )
            data = r.json() if r.status_code == 200 else {}
            openid = str(data.get("openid") or "").strip()
            if openid:
                digest = hashlib.sha256(f"wx:{openid}".encode("utf-8")).hexdigest()[:16]
                uid = f"wx_{digest}"
                mode = "wechat"
        except Exception:
            pass

    if not uid:
        cleaned = re.sub(r"[^a-zA-Z0-9_\-]", "", (req.uid or "").strip())[:32]
        uid = cleaned if cleaned else f"guest_{uuid.uuid4().hex[:12]}"

    now_iso = _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")
    with _DB_LOCK:
        conn = _init_db()
        try:
            conn.execute(
                "INSERT OR IGNORE INTO wx_profiles (uid, updated_at) VALUES (?, ?)",
                (uid, now_iso),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM wx_profiles WHERE uid = ?", (uid,)).fetchone()
        finally:
            conn.close()
    return {"ok": True, "uid": uid, "mode": mode, "profile": _serialize_profile(row, uid)}


@companion_router.get("/api/wx/profile")
def api_wx_profile(uid: str = "") -> Dict[str, Any]:
    clean_uid = re.sub(r"[^a-zA-Z0-9_\-]", "", (uid or "").strip())[:32]
    if not clean_uid:
        return {"ok": True, "profile": _serialize_profile(None, "")}
    with _DB_LOCK:
        conn = _init_db()
        try:
            row = conn.execute("SELECT * FROM wx_profiles WHERE uid = ?", (clean_uid,)).fetchone()
        finally:
            conn.close()
    return {"ok": True, "profile": _serialize_profile(row, clean_uid)}


class WxMilestoneRequest(BaseModel):
    uid: str
    action: str
    title: str = ""


@companion_router.post("/api/wx/milestone")
def api_wx_milestone(req: WxMilestoneRequest) -> Dict[str, Any]:
    clean_uid = re.sub(r"[^a-zA-Z0-9_\-]", "", (req.uid or "").strip())[:32] or "guest_default"
    act = (req.action or "").strip().lower()
    meta = _ACTION_META.get(act)
    if not meta:
        raise HTTPException(status_code=400, detail=f"Unsupported action: {act}")

    col = meta["col"]
    delta = int(meta["minutes"])
    now_iso = _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")
    with _DB_LOCK:
        conn = _init_db()
        try:
            conn.execute(
                "INSERT OR IGNORE INTO wx_profiles (uid, updated_at) VALUES (?, ?)",
                (clean_uid, now_iso),
            )
            conn.execute(
                f"UPDATE wx_profiles SET {col} = {col} + 1, saved_minutes = saved_minutes + ?, updated_at = ? WHERE uid = ?",
                (delta, now_iso, clean_uid),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM wx_profiles WHERE uid = ?", (clean_uid,)).fetchone()
        finally:
            conn.close()

    prof = _serialize_profile(row, clean_uid)
    title_hint = f"「{req.title.strip()[:20]}」" if req.title.strip() else ""
    warm_note = f"{meta['label']}{title_hint}已就绪，本次约帮你省下 {delta} 分钟，累计省下 {prof['saved_minutes']} 分钟。"
    return {"ok": True, "saved_delta": delta, "warm_note": warm_note, "profile": prof}


class WxHistoryCreateRequest(BaseModel):
    uid: str
    kind: str = "other"
    title: str = ""
    preview_url: str = ""
    file_url: str = ""
    filename: str = ""


@companion_router.post("/api/wx/history")
def api_wx_history_add(req: WxHistoryCreateRequest) -> Dict[str, Any]:
    clean_uid = re.sub(r"[^a-zA-Z0-9_\-]", "", (req.uid or "").strip())[:32] or "guest_default"
    now_iso = _dt.datetime.now(_dt.timezone(_dt.timedelta(hours=8))).strftime("%Y-%m-%d %H:%M")
    with _DB_LOCK:
        conn = _init_db()
        try:
            conn.execute(
                """
                INSERT INTO wx_history (uid, kind, title, preview_url, file_url, filename, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    clean_uid,
                    (req.kind or "other")[:24],
                    (req.title or "科研成果")[:60],
                    (req.preview_url or "")[:400],
                    (req.file_url or "")[:400],
                    (req.filename or "")[:120],
                    now_iso,
                ),
            )
            conn.commit()
            rows = conn.execute(
                "SELECT id, kind, title, preview_url, file_url, filename, created_at FROM wx_history WHERE uid = ? ORDER BY id DESC LIMIT 20",
                (clean_uid,),
            ).fetchall()
        finally:
            conn.close()
    return {"ok": True, "items": [dict(r) for r in rows]}


@companion_router.get("/api/wx/history")
def api_wx_history_list(uid: str = "") -> Dict[str, Any]:
    clean_uid = re.sub(r"[^a-zA-Z0-9_\-]", "", (uid or "").strip())[:32]
    if not clean_uid:
        return {"ok": True, "items": []}
    with _DB_LOCK:
        conn = _init_db()
        try:
            rows = conn.execute(
                "SELECT id, kind, title, preview_url, file_url, filename, created_at FROM wx_history WHERE uid = ? ORDER BY id DESC LIMIT 20",
                (clean_uid,),
            ).fetchall()
        finally:
            conn.close()
    return {"ok": True, "items": [dict(r) for r in rows]}


@companion_router.post("/api/wx/quick-pptx")
async def api_wx_quick_pptx(
    file: Optional[UploadFile] = File(default=None),
    text: str = Form(default=""),
    deck_title: str = Form(default=""),
    template_pack_id: str = Form(default="editorial_precision"),
    palette_id: str = Form(default="lancet"),
    scenario: str = Form(default="group_meeting"),
    target_slide_count: int = Form(default=8),
    discipline: str = Form(default="auto"),
    author: str = Form(default=""),
    affiliation: str = Form(default=""),
) -> Dict[str, Any]:
    """One-tap deterministic local PPTX generator tailored for personal WeChat Mini Program."""
    if (file is None or not file.filename) and not text.strip():
        raise HTTPException(status_code=400, detail="请先从微信聊天选择 Word / PDF 文档，或粘贴简短汇报大纲。")

    st = get_settings(ensure_dirs=True)
    deck_id = f"wx_{uuid.uuid4().hex[:8]}"
    d_dir = (st.decks_root / deck_id).resolve()
    d_dir.mkdir(parents=True, exist_ok=True)

    source_text = text.strip()
    parsed_doc = None
    inferred_title = deck_title.strip()

    if file is not None and file.filename:
        raw_bytes = await file.read()
        if len(raw_bytes) > _MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="文件超过 20 MB 上限，请先精简后再上传。")
        up_p = d_dir / f"source_{Path(file.filename).name}"
        up_p.write_bytes(raw_bytes)
        parsed_doc = parse_document_file(
            up_p,
            image_output_dir=d_dir / "word_images",
            default_title=inferred_title or Path(file.filename).stem,
        )
        if up_p.suffix.lower() == ".pdf" and len((parsed_doc.raw_text or "").strip()) < 30:
            raise HTTPException(status_code=422, detail="检测到扫描版 PDF，建议切换到「洗图拆图」处理。")
        if not inferred_title and parsed_doc.title:
            inferred_title = parsed_doc.title
        source_text = parsed_doc.raw_text or source_text

    try:
        pack_enum = TemplatePackId(template_pack_id)
    except Exception:
        pack_enum = TemplatePackId.editorial_precision
    raw_scenario = (scenario or "").strip().lower()
    is_proposal_mode = raw_scenario == "proposal"
    if is_proposal_mode:
        scenario_enum = ScenarioType.defense
    elif raw_scenario == "journal_club":
        scenario_enum = ScenarioType.literature_review
    else:
        try:
            scenario_enum = ScenarioType(raw_scenario)
        except Exception:
            scenario_enum = ScenarioType.group_meeting
    clamped_pages = max(4, min(16, int(target_slide_count or 8)))

    local_cfg = get_settings()
    local_provider = ModelProvider(
        local_cfg.__class__(
            **{
                **local_cfg.__dict__,
                "llm_provider_mode": "local",
                "figure_provider_mode": "local",
            }
        )
    )
    planner = PlannerAgent(provider=local_provider)
    deck = planner.plan_deck(
        source_text=source_text,
        deck_title=inferred_title or "科研汇报文稿",
        author=author.strip() or "课题组汇报人",
        affiliation=affiliation.strip() or "Academic Studio",
        scenario=scenario_enum,
        target_slide_count=clamped_pages,
        palette_id=palette_id or "lancet",
        is_proposal=is_proposal_mode,
        deck_id=deck_id,
        parsed_doc=parsed_doc,
        discipline=discipline or "auto",
        template_pack_id=pack_enum,
    )

    factory = ScientificFigureFactory(settings=local_cfg, provider=local_provider)
    shared_cache = st.decks_root / "template_gallery" / "slot_cache_v900"
    shared_cache.mkdir(parents=True, exist_ok=True)
    for idx, sl in enumerate(deck.slides):
        if sl.figure_spec:
            factory.render_figure_spec(
                sl.figure_spec,
                output_dir=d_dir / "figures" / f"slide_{sl.slide_no:02d}",
                palette_id=deck.meta.palette_id,
                is_proposal=is_proposal_mode,
            )
        if sl.slide_type.value == "content":
            try:
                ensure_slide_visual_ready(sl, deck, shared_cache, allow_synthetic=False, slot_idx=idx)
            except Exception:
                pass
        if not getattr(sl, "speaker_notes", None):
            title_s = getattr(sl, "title", "") or f"第 {sl.slide_no} 页"
            takeaway_s = getattr(sl, "takeaway", "") or ""
            sl.speaker_notes = f"【讲解要点】{title_s}。{takeaway_s}".strip()

    previews_dir = d_dir / "previews"
    previews_dir.mkdir(parents=True, exist_ok=True)
    root = st.artifacts_root.resolve()
    slide_preview_urls: List[str] = []
    for sl in deck.slides[:6]:
        p_out = previews_dir / f"slide_{sl.slide_no:02d}.png"
        try:
            render_slide_preview_png(sl, deck, p_out)
            if p_out.is_file():
                rel = p_out.resolve().relative_to(root).as_posix()
                slide_preview_urls.append(f"/api/artifacts/{rel}")
        except Exception:
            pass

    pptx_path = d_dir / f"{deck_id}.pptx"
    compile_deck_to_pptx(deck, pptx_path)

    pptx_rel = pptx_path.resolve().relative_to(root).as_posix()
    safe_title = re.sub(r'[\\/:*?"<>|]+', "_", (deck.meta.deck_title or deck_id).strip())[:40] or deck_id

    return {
        "deck_id": deck_id,
        "title": deck.meta.deck_title,
        "slide_count": len(deck.slides),
        "pptx_url": f"/api/artifacts/{pptx_rel}",
        "pptx_filename": f"{safe_title}.pptx",
        "cover_preview_url": slide_preview_urls[0] if slide_preview_urls else None,
        "slide_preview_urls": slide_preview_urls,
        "saved_minutes": 45,
        "warm_note": f"已为你生成 {len(deck.slides)} 页带讲稿备注的可编辑 PPT，约省下 45 分钟手调，发到文件传输助手回电脑就能讲！",
    }
