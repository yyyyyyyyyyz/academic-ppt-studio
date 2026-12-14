"""Art-Directed Theme-Native Content Slide Renderers for Packs 06 / 07 / 08 / 10 (V8.2).

Zero 6-box-bucket compromises:
- 06 (`glassmorphism`): Clean tech keynote frosted glass cards, sparkline KPIs, layered HyperMesh stacks (zero **** stars)
- 07 (`morandi_editorial`): Authentic top-journal neuroscience/pharmacology paper breakdowns (cascade + A/B + tables)
- 08 (`bento_grid`): 100% pure Botanical Oil-Painting Lookbook & Brand Monograph (zero tables, zero OriginPro plots)
- 10 (`consulting_watermark`): 100% pure Coastal Watercolor Travel/Field Sketchbook (zero tables, zero OriginPro, zero consulting)
"""

from __future__ import annotations

from pathlib import Path
import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

from PIL import Image, ImageDraw

from ..assets.artwork_registry import get_pack_artwork
from ..schemas.deck_spec import LayoutId, SlideSpec
from .typo_engine import (
    draw_arrow_connector,
    draw_bullet_list,
    draw_color_swatches,
    draw_conclusion_strip,
    draw_dashed_line,
    draw_donut_gauge,
    draw_engine_frame,
    draw_glass_card,
    draw_gradient_rect,
    draw_lucide_icon,
    draw_mini_bars,
    draw_mini_sparkline,
    draw_mini_table,
    draw_progress_bar_row,
    draw_rich_text,
    draw_soft_card,
    draw_tag_pills,
    draw_tag_value_row,
    draw_trapezoid_tier,
    draw_washi_tape,
    paste_cover_crop,
    paste_fit_rgba,
    paste_soft_white_blend,
    px,
    rgba,
)


_METRIC_BOLD_RE = re.compile(
    r"(?<![A-Za-z0-9*])("
    r"p\s*[<≤>≥=]\s*0?\.\d+|"
    r"[+-]?\d[\d,]*(?:\.\d+)?\s*(?:%|wt%|°C|°F|mg/kg|pg/mg|MB/s|ms|MB|GB|KB|nM|uM|μM|μm|mm|h|s|g|x|×|倍|天|秒|小时|味|页|颗)"
    r")(?![A-Za-z0-9*])"
)


def _auto_bold_metrics(text: str) -> str:
    s = str(text or "")
    if "**" in s or not s:
        return s
    return _METRIC_BOLD_RE.sub(r"**\1**", s)


def _clean_text(raw: str) -> str:
    return _auto_bold_metrics("；".join(p.strip() for p in (raw or "").split("|") if p.strip()))


def _safe_dd(spec: SlideSpec) -> Dict[str, Any]:
    return spec.diagram_data if isinstance(spec.diagram_data, dict) else {}


def _fig_assets(spec: SlideSpec) -> List[Tuple[str, str]]:
    if not spec.figure_spec or not spec.figure_spec.assets:
        return []
    return [(a.png_path, a.label or "") for a in spec.figure_spec.assets if a.png_path and Path(a.png_path).is_file()]


def _kpi_pair(kp: Any) -> Tuple[str, str]:
    if hasattr(kp, "value"):
        return str(kp.value), str(kp.label)
    if isinstance(kp, (list, tuple)) and len(kp) >= 2:
        return str(kp[0]), str(kp[1])
    return str(kp), ""


def _short_badge_tag(raw: str, fallback: str = "要点") -> str:
    s = re.sub(r"[·•：:\s]+", "", str(raw or "").strip())
    if not s:
        return fallback[:4]
    return s[:4]


def _extract_tag_rows(pts: Sequence[Any], limit: int = 3) -> List[Tuple[str, str]]:
    """Expand 2-3 InsightItems into structured 3-row (tag, clause) pairs for zero-whitespace cards."""
    rows: List[Tuple[str, str]] = []
    for ins in pts:
        hl = (getattr(ins, "highlight", "") or "").strip()
        hd = (getattr(ins, "heading", "") or "").strip()
        bd = str(getattr(ins, "body", "") or "").strip()
        parts = [p.strip() for p in re.split(r"[|\n；;]+", bd) if p.strip()]
        for pi, part in enumerate(parts):
            m = re.match(r"^([^：:]{2,10})[：:]\s*(.+)$", part)
            if m:
                tag = _short_badge_tag(m.group(1), hd[:4])
                clause = _auto_bold_metrics(m.group(2).strip())
            else:
                tag = _short_badge_tag(hl if pi == 0 and hl else hd, f"核心0{len(rows)+1}")
                clause = _auto_bold_metrics(part)
            rows.append((tag, clause))
            if len(rows) >= limit:
                return rows
        if not parts and hd:
            rows.append((_short_badge_tag(hl or hd), _auto_bold_metrics(bd or hd)))
            if len(rows) >= limit:
                return rows
    return rows[:limit]


def _crop_frac(focus: str) -> Tuple[float, float, float, float]:
    f = (focus or "center").lower()
    if f == "left":
        return (0.0, 0.0, 0.56, 1.0)
    if f == "right":
        return (0.44, 0.0, 1.0, 1.0)
    if f == "top":
        return (0.0, 0.0, 1.0, 0.65)
    return (0.0, 0.0, 1.0, 1.0)


# ===========================================================================
# 06: 冰瓷磨砂玻璃 · 极光发布风 (Keynote Product Launch — No **** Stars)
# ===========================================================================

def render_content_06_keynote(
    cv: Image.Image,
    draw: ImageDraw.ImageDraw,
    spec: SlideSpec,
    tok: Any,
    *,
    show_l1: bool,
    show_l2: bool,
    show_l3: bool,
) -> None:
    dd = _safe_dd(spec)
    assets = _fig_assets(spec)
    insights = list(spec.insights or [])
    kpis = list(spec.kpis or [])
    art_slot = str(dd.get("artwork_slot") or "").strip()
    art_p = get_pack_artwork(tok.pack_key, art_slot) if art_slot else None
    rx0, y0, rw, y_bot = 0.56, 1.60, 12.21, 7.04
    bh = y_bot - y0
    lid = spec.layout_id

    # 1) bento_mosaic_grid -> 2x2 high-density cards + telemetry bar + conclusion strip
    if lid == LayoutId.bento_mosaic_grid:
        lw, r_w = 7.12, 4.85
        rx_r = rx0 + lw + 0.24
        cw, ch = (lw - 0.18) * 0.5, 1.92
        for idx, ins in enumerate(insights[:4]):
            ci, ri = idx % 2, idx // 2
            cx, cy = rx0 + ci * (cw + 0.18), y0 + ri * (ch + 0.14)
            if show_l2:
                draw = draw_glass_card(cv, cx, cy, cw, ch, fill_hex="#FFFFFF", fill_alpha=222, border_hex="#FFFFFF", border_alpha=248, radius_in=0.14, shadow=True, shadow_alpha=10)
                draw = ImageDraw.Draw(cv)
            if show_l3:
                draw_rich_text(draw, cx + 0.18, cy + 0.16, cw - 1.24, 0.34, ins.heading, pt=13.5, bold=True, role="heading", color=tok.primary)
                if ins.highlight:
                    draw = draw_tag_pills(cv, cx + cw - 1.12, cy + 0.15, 0.98, [ins.highlight], pt=9.5, fill_hex=tok.tint, text_hex=tok.primary, pill_h_in=0.28)
                    draw = ImageDraw.Draw(cv)
                draw_rich_text(draw, cx + 0.18, cy + 0.58, cw - 0.36, ch - 0.72, _clean_text(ins.body), pt=12.0, role="body", color="#374151", bold_color=tok.primary, line_spacing=1.34, auto_fit=True)
        # Bottom left telemetry bar
        tel_y, tel_h = y0 + 2 * (ch + 0.14), y_bot - (y0 + 2 * (ch + 0.14))
        if show_l2:
            draw = draw_glass_card(cv, rx0, tel_y, lw, tel_h, fill_hex="#FFFFFF", fill_alpha=218, border_hex="#FFFFFF", radius_in=0.14, shadow=True, shadow_alpha=8)
            draw = ImageDraw.Draw(cv)
        tels = list(dd.get("telemetry") or [("首帧状态同步延迟", "38 ms (P95)", 0.92), ("CRDT 增量压缩比", "96.8%", 0.96)])[:2]
        if show_l3:
            tw = (lw - 0.56) * 0.5
            for ti, t in enumerate(tels):
                draw_progress_bar_row(draw, rx0 + 0.20 + ti * (tw + 0.20), tel_y + (tel_h - 0.54) * 0.5, tw, t[0], t[1], float(t[2]), bar_hex=tok.primary, track_hex="#DCE6F5", label_hex="#374151", val_hex=tok.primary, pt=10.8)
        # Right column: 3D wafer + OriginPro chart
        top_rh = 2.28
        if art_p:
            if show_l2:
                draw = draw_glass_card(cv, rx_r, y0, r_w, top_rh, fill_hex="#FFFFFF", fill_alpha=214, border_hex="#FFFFFF", radius_in=0.14, shadow=True, shadow_alpha=10)
            if show_l1:
                paste_soft_white_blend(cv, art_p, rx_r + 0.20, y0 + 0.08, r_w - 0.40, top_rh - 0.16, white_thresh=246)
                draw = ImageDraw.Draw(cv)
        fig_y = y0 + top_rh + 0.16
        if assets:
            draw_engine_frame(cv, rx_r, fig_y, r_w, y_bot - fig_y, assets[0][0] if show_l1 else None, (assets[0][1] or "连续工作流指数") if show_l3 else "", fill="#FFFFFF", border="#DCE6F5", cap_color=tok.primary, dot_dark=tok.primary, dot_soft="#DCE6F5", radius_in=0.14)
        return

    # 2) pdf_butterfly_vs -> KPI Hero Trio + Dual Structured Tag-Row Comparison Cards + Bottom Conclusion Strip
    if lid == LayoutId.pdf_butterfly_vs:
        kw = (rw - 0.36) / 3.0
        kh = 1.26
        sub_notes = list(dd.get("kpi_notes") or ["核心指标显著跃升", "全量冗余显著压降", "系统数学收敛保证"])
        gtypes = ("spark", "bars", "donut")
        hero_items = []
        for ki in range(3):
            if ki < len(kpis):
                kv, kl = _kpi_pair(kpis[ki])
            else:
                kv, kl = ("94%+", f"核心维度 0{ki+1}")
            ks = str(dd.get(f"kpi_sub_{ki}") or (sub_notes[ki] if ki < len(sub_notes) else kl))
            kl_clean = re.sub(r"(?<=[\u4e00-\u9fff])\s*\n\s*(?=[\u4e00-\u9fff])", "", str(kl or "")).replace("\n", " ").strip()
            hero_items.append((kl_clean, kv, ks, gtypes[ki]))
        if not kpis:
            hero_items = [
                ("跨端首帧恢复时延", "38 ms", "较传统云拉取提速 14.2 倍", "spark"),
                ("网络数据包冗余度", "-64%", "增量 DAG 压缩消除全量重写", "bars"),
                ("近场局域信道带宽", "240 MB/s", "CRDT 数学保证最终一致", "donut"),
            ]
        for ki, (kl, kv, ks, gtype) in enumerate(hero_items):
            kx = rx0 + ki * (kw + 0.18)
            if show_l2:
                draw = draw_glass_card(cv, kx, y0, kw, kh, fill_hex="#FFFFFF", fill_alpha=224, border_hex="#FFFFFF", radius_in=0.14, shadow=True, shadow_alpha=10)
                draw = ImageDraw.Draw(cv)
            if show_l3:
                draw_rich_text(draw, kx + 0.20, y0 + 0.10, kw - 0.40, 0.26, kl, pt=11.8, bold=True, role="body", color="#4B5563", auto_fit=True)
                draw_rich_text(draw, kx + 0.20, y0 + 0.36, kw - 1.48, 0.48, kv, pt=24.0, bold=True, role="display", color=tok.primary, auto_fit=True)
                draw_rich_text(draw, kx + 0.20, y0 + 0.88, kw - 1.38, 0.28, ks, pt=11.0, role="body", color="#374151", auto_fit=True)
            if show_l2 or show_l1:
                gx = kx + kw - 1.24
                if gtype == "spark":
                    draw_mini_sparkline(cv, gx, y0 + 0.36, 1.04, 0.62, [0.95, 0.72, 0.48, 0.25, 0.12], line_hex=tok.primary, fill_hex=tok.primary, fill_alpha=45)
                elif gtype == "bars":
                    draw_mini_bars(draw, gx, y0 + 0.36, 1.04, 0.62, [1.0, 0.75, 0.52, 0.32], bar_hex="#CEDBF0", active_hex=tok.primary)
                else:
                    draw_donut_gauge(draw, gx + 0.52, y0 + 0.68, 0.34, 0.09, 0.90, track_hex="#DCE6F5", fill_hex=tok.primary)
                draw = ImageDraw.Draw(cv)

        cy = y0 + kh + 0.14
        ch = 3.40
        col_w = (rw - 0.24) * 0.5
        left_pts = insights[:3]
        right_pts = insights[3:6] or insights[1:4]
        l_hdr = str(dd.get("left_title") or (insights[0].heading if insights else "传统方案瓶颈"))
        r_hdr = str(dd.get("right_title") or "新架构协同范式")
        if any("Lumina" in str(spec.title) or "HyperMesh" in str(spec.takeaway) or "云同步" in str(spec.title) for _ in [1]):
            l_hdr = "传统中心化云同步瓶颈"
            r_hdr = "Lumina 3.0 HyperMesh 新范式"
        bars_l = list(dd.get("left_bars") or [("端到端首帧耗时", "540 ms", 0.90), ("全量包序列化冗余", "100%", 0.98)])[:2]
        bars_r = list(dd.get("right_bars") or [("端到端首帧耗时", "38 ms (-93%)", 0.14), ("增量包冗余占用", "36% (-64%)", 0.36)])[:2]

        for ci, (hdr_t, bar_c, pts, b_data, tfill, ttext) in enumerate([
            (l_hdr, "#475569", left_pts, bars_l, "#E2E8F0", "#334155"),
            (r_hdr, tok.primary, right_pts, bars_r, "#DCE9FC", tok.primary),
        ]):
            cx = rx0 + ci * (col_w + 0.24)
            if show_l2:
                draw = draw_glass_card(cv, cx, cy, col_w, ch, fill_hex="#FFFFFF", fill_alpha=226, border_hex=tok.primary if ci == 1 else "#FFFFFF", border_alpha=180 if ci == 1 else 248, radius_in=0.14, shadow=True, shadow_alpha=10)
                draw = ImageDraw.Draw(cv)
                draw.rectangle([px(cx + 0.20), px(cy + 0.16), px(cx + 0.27), px(cy + 0.44)], fill=rgba(bar_c))
                draw.line([px(cx + 0.20), px(cy + 0.54), px(cx + col_w - 0.20), px(cy + 0.54)], fill=rgba("#E2E8F0"), width=1)
            if show_l3:
                draw_rich_text(draw, cx + 0.38, cy + 0.14, col_w - 0.60, 0.34, hdr_t, pt=15.0, bold=True, role="heading", color=bar_c if ci == 1 else "#111827", auto_fit=True)
                tag_rows = _extract_tag_rows(pts, limit=3)
                for ri, (rt, rb) in enumerate(tag_rows):
                    ry = cy + 0.62 + ri * 0.58
                    if ri > 0 and show_l2:
                        draw.line([px(cx + 0.20), px(ry - 0.04), px(cx + col_w - 0.20), px(ry - 0.04)], fill=rgba("#F1F5F9"), width=1)
                    draw = draw_tag_value_row(
                        cv, draw, cx + 0.20, ry, 1.02, col_w - 0.40, 0.50,
                        rt, rb, tag_fill=tfill, tag_text=ttext,
                        body_color="#374151", bold_color=tok.primary if ci == 1 else "#111827",
                        tag_pt=11.0, body_pt=12.6,
                    )
                if show_l2:
                    draw.line([px(cx + 0.20), px(cy + 2.38), px(cx + col_w - 0.20), px(cy + 2.38)], fill=rgba("#E2E8F0"), width=2)
                for bi, (bl, bv, bf) in enumerate(b_data):
                    draw_progress_bar_row(draw, cx + 0.20, cy + 2.48 + bi * 0.44, col_w - 0.40, bl, bv, bf, bar_hex=bar_c, track_hex="#E2E9F5", label_hex="#374151", val_hex=bar_c, pt=10.8)

        # Bottom Full-Width Conclusion Strip
        if show_l2 or show_l3:
            concl = str(dd.get("bottom_takeaway") or spec.takeaway or f"{r_hdr}：实现跨维度性能与稳健性双突破。")
            draw_conclusion_strip(
                cv, draw, rx0, y0 + kh + 0.14 + ch + 0.14, rw, 0.50,
                str(dd.get("conclusion_badge") or "架构跃升"), concl,
                badge_fill=tok.primary, bar_fill="#EFF5FD", bar_border="#B7CEE8", text_color="#111827",
                badge_pt=12.2, text_pt=13.0,
            )
        return

    # 3) pdf_banner_dualfig_bottom -> Stacked 3 HyperMesh Architecture Cards + Diagram Frame + 2 Metrics
    if lid == LayoutId.pdf_banner_dualfig_bottom:
        lw, r_w = 5.95, 6.02
        rx_r = rx0 + lw + 0.24
        card_h = 1.62
        gap_y = 0.26
        icons = ["zap", "layers", "shield"]
        lat_badges = ["CORE 01", "CORE 02", "CORE 03"]
        flow_lbls = ["Zero-Copy IPC", "Enclave Sync"]
        steps_3 = list(insights[:3])
        if len(steps_3) < 3:
            from ..schemas.deck_spec import InsightItem as _InsItem
            steps_3.append(_InsItem(index="03", heading="底层安全隔离闭环", body="全链路签名校验与分级权限隔离｜保障关键资产稳定运行", highlight="安全隔离"))
        steps_3 = steps_3[:3]
        for si, ins in enumerate(steps_3):
            sy = y0 + si * (card_h + gap_y)
            if show_l2:
                draw = draw_glass_card(cv, rx0, sy, lw, card_h, fill_hex="#FFFFFF", fill_alpha=222, border_hex="#FFFFFF", radius_in=0.14, shadow=True, shadow_alpha=10)
                draw = ImageDraw.Draw(cv)
                draw.rounded_rectangle([px(rx0 + 0.18), px(sy + 0.16), px(rx0 + 0.56), px(sy + 0.54)], radius=px(0.08), fill=rgba(tok.primary))
                draw_lucide_icon(draw, rx0 + 0.37, sy + 0.35, icons[si % len(icons)], r_in=0.12, color="#FFFFFF")
                if si < 2:
                    draw_arrow_connector(draw, rx0 + lw * 0.42, sy + card_h + 0.02, rx0 + lw * 0.42, sy + card_h + gap_y - 0.02, color=tok.primary, width_pt=1.0)
                    draw_rich_text(draw, rx0 + lw * 0.42 + 0.12, sy + card_h + 0.01, 2.00, 0.22, flow_lbls[si], pt=9.5, bold=True, role="mono", tracking=0.03, color=tok.primary, valign="middle", auto_fit=False)
            if show_l3:
                draw_rich_text(draw, rx0 + 0.68, sy + 0.16, lw - 2.18, 0.34, ins.heading, pt=13.8, bold=True, role="heading", color="#111827", valign="middle")
                draw = draw_tag_pills(cv, rx0 + lw - 1.48, sy + 0.16, 1.34, [ins.highlight or lat_badges[si]], pt=9.6, fill_hex=tok.tint, text_hex=tok.primary, pill_h_in=0.28)
                draw = ImageDraw.Draw(cv)
                draw_rich_text(draw, rx0 + 0.20, sy + 0.62, lw - 0.40, card_h - 0.72, _clean_text(ins.body), pt=12.0, role="body", color="#374151", bold_color=tok.primary, line_spacing=1.36, auto_fit=True)
        # Right column: architecture diagram + 2 telemetry mini glass cards
        diag_h = 3.68
        if assets:
            draw_engine_frame(cv, rx_r, y0, r_w, diag_h, assets[0][0] if show_l1 else None, (assets[0][1] or "系统核心架构") if show_l3 else "", fill="#FFFFFF", border="#DCE6F5", cap_color=tok.primary, dot_dark=tok.primary, dot_soft="#DCE6F5", radius_in=0.14)
        bot_y, bot_h = y0 + diag_h + 0.18, y_bot - (y0 + diag_h + 0.18)
        kw2 = (r_w - 0.18) * 0.5
        t_items = []
        for ki in range(2):
            if ki < len(kpis):
                kv, kl = _kpi_pair(kpis[ki])
                t_items.append((kl, kv, 0.88 if ki == 0 else 0.76))
            else:
                t_items.append(("通道可靠性" if ki == 0 else "资源占用控制", "99.9%" if ki == 0 else "< 1.5%", 0.94 if ki == 0 else 0.16))
        for ki, (kl, kv, pf) in enumerate(t_items):
            kx = rx_r + ki * (kw2 + 0.18)
            if show_l2:
                draw = draw_glass_card(cv, kx, bot_y, kw2, bot_h, fill_hex="#FFFFFF", fill_alpha=220, border_hex="#FFFFFF", radius_in=0.14, shadow=True, shadow_alpha=8)
                draw = ImageDraw.Draw(cv)
            if show_l3:
                draw_progress_bar_row(draw, kx + 0.18, bot_y + 0.48, kw2 - 0.36, kl, kv, pf, bar_hex=tok.primary, track_hex="#DCE6F5", label_hex="#374151", val_hex=tok.primary, pt=11.0)
        return

    # 4) pdf_donut_3sector_right & pdf_radial_4corner_ring -> Left Donut Hub + Right Tight Frosted Cards
    if lid in (LayoutId.pdf_donut_3sector_right, LayoutId.pdf_radial_4corner_ring):
        lw, r_w = 4.30, 7.67
        rx_r = rx0 + lw + 0.24
        if show_l2:
            draw = draw_glass_card(cv, rx0, y0, lw, bh, fill_hex="#FFFFFF", fill_alpha=222, border_hex="#FFFFFF", radius_in=0.16, shadow=True, shadow_alpha=10)
            draw = ImageDraw.Draw(cv)
        gauges = [(_kpi_pair(kp)[0], _kpi_pair(kp)[1], 0.92 - i * 0.08) for i, kp in enumerate(kpis[:3])] if len(kpis) >= 3 else [("100%", "端侧隔离闭环", 1.0), ("99.4%", "状态确定收敛", 0.99), ("< 4 KB", "单次差分增量", 0.92)]
        row_gh = (bh - 0.36) / 3.0
        for gi, (gv, gl, gf) in enumerate(gauges):
            gy = y0 + 0.20 + gi * row_gh
            draw_donut_gauge(draw, rx0 + 0.95, gy + row_gh * 0.45, 0.42, 0.10, gf, track_hex="#E2EBF8", fill_hex=tok.primary)
            draw = ImageDraw.Draw(cv)
            if show_l3:
                draw_rich_text(draw, rx0 + 1.56, gy + 0.20, lw - 1.72, 0.44, gv, pt=22.0, bold=True, role="display", color=tok.primary)
                draw_rich_text(draw, rx0 + 1.56, gy + 0.68, lw - 1.72, 0.36, gl, pt=12.0, bold=True, role="heading", color="#374151")
            if gi < 2 and show_l2:
                draw_dashed_line(draw, rx0 + 0.24, gy + row_gh - 0.04, rx0 + lw - 0.24, gy + row_gh - 0.04, color=tok.rule, width_pt=0.8)
        n_r = len(insights)
        if n_r <= 3:
            ch = (bh - 0.18 * max(0, n_r - 1)) / max(1, n_r)
            for idx, ins in enumerate(insights):
                cy = y0 + idx * (ch + 0.18)
                if show_l2:
                    draw = draw_glass_card(cv, rx_r, cy, r_w, ch, fill_hex="#FFFFFF", fill_alpha=222, border_hex="#FFFFFF", radius_in=0.14, shadow=True, shadow_alpha=10)
                    draw = ImageDraw.Draw(cv)
                if show_l3:
                    draw_rich_text(draw, rx_r + 0.22, cy + 0.20, r_w - 1.60, 0.36, f"0{idx + 1}  {ins.heading}", pt=14.2, bold=True, role="heading", color=tok.primary)
                    if ins.highlight:
                        draw = draw_tag_pills(cv, rx_r + r_w - 1.38, cy + 0.18, 1.22, [ins.highlight], pt=9.8, fill_hex=tok.tint, text_hex=tok.primary, pill_h_in=0.28)
                        draw = ImageDraw.Draw(cv)
                    draw_rich_text(draw, rx_r + 0.22, cy + 0.64, r_w - 0.44, ch - 0.78, _clean_text(ins.body), pt=12.4, role="body", color="#374151", bold_color=tok.primary, line_spacing=1.38, auto_fit=True)
        else:
            cw2 = (r_w - 0.18) * 0.5
            ch2 = (bh - 0.18) * 0.5
            for idx, ins in enumerate(insights[:4]):
                ci, ri = idx % 2, idx // 2
                cx, cy = rx_r + ci * (cw2 + 0.18), y0 + ri * (ch2 + 0.18)
                if show_l2:
                    draw = draw_glass_card(cv, cx, cy, cw2, ch2, fill_hex="#FFFFFF", fill_alpha=222, border_hex="#FFFFFF", radius_in=0.14, shadow=True, shadow_alpha=10)
                    draw = ImageDraw.Draw(cv)
                if show_l3:
                    draw = draw_tag_pills(cv, cx + 0.18, cy + 0.16, cw2 - 0.36, [ins.highlight or f"LAYER 0{idx+1}"], pt=9.6, fill_hex=tok.tint, text_hex=tok.primary, pill_h_in=0.28)
                    draw = ImageDraw.Draw(cv)
                    draw_rich_text(draw, cx + 0.18, cy + 0.52, cw2 - 0.36, 0.34, ins.heading, pt=13.8, bold=True, color="#111827")
                    draw_rich_text(draw, cx + 0.18, cy + 0.90, cw2 - 0.36, ch2 - 1.02, _clean_text(ins.body), pt=12.0, color="#374151", bold_color=tok.primary, line_spacing=1.36, auto_fit=True)
        return

    # 5) three_line_table -> Full-Width Clean Tech Spec Table + 3 High-Density Runtime Cards
    if lid == LayoutId.three_line_table and spec.table_data:
        td = spec.table_data
        tbl_h = 3.58
        if show_l2:
            draw = draw_glass_card(cv, rx0, y0, rw, tbl_h, fill_hex="#FFFFFF", fill_alpha=226, border_hex="#FFFFFF", radius_in=0.16, shadow=True, shadow_alpha=10)
            draw = ImageDraw.Draw(cv)
        if show_l3 and td.headers and td.rows:
            n_c = len(td.headers)
            draw_mini_table(draw, rx0 + 0.28, y0 + 0.20, rw - 0.56, [1.65] + [1.0] * max(1, n_c - 1), td.headers, td.rows[:5], head_bg=tok.tint, head_fg=tok.primary, rule_hex="#DCE6F5", ink_hex="#1F2937", muted_hex=tok.muted, accent_col=n_c - 1, accent_hex=tok.primary, row_h_in=0.54, pt=11.2)
            if td.caption:
                draw_rich_text(draw, rx0 + 0.28, y0 + tbl_h - 0.36, rw - 0.56, 0.26, td.caption, pt=10.2, color="#4B5563")
        bot_y, bot_h = y0 + tbl_h + 0.18, y_bot - (y0 + tbl_h + 0.18)
        cw3 = (rw - 0.36) / 3.0
        for idx, ins in enumerate(insights[:3]):
            cx = rx0 + idx * (cw3 + 0.18)
            if show_l2:
                draw = draw_glass_card(cv, cx, bot_y, cw3, bot_h, fill_hex="#FFFFFF", fill_alpha=220, border_hex="#FFFFFF", radius_in=0.14, shadow=True, shadow_alpha=8)
                draw = ImageDraw.Draw(cv)
                draw.rectangle([px(cx + 0.16), px(bot_y + 0.18), px(cx + 0.22), px(bot_y + bot_h - 0.18)], fill=rgba(tok.primary))
            if show_l3:
                draw_rich_text(draw, cx + 0.34, bot_y + 0.16, cw3 - 1.32, 0.34, ins.heading, pt=13.5, bold=True, color=tok.primary)
                if ins.highlight:
                    draw = draw_tag_pills(cv, cx + cw3 - 1.12, bot_y + 0.16, 0.98, [ins.highlight], pt=9.2, fill_hex=tok.tint, text_hex=tok.primary, pill_h_in=0.26)
                    draw = ImageDraw.Draw(cv)
                draw_rich_text(draw, cx + 0.34, bot_y + 0.58, cw3 - 0.48, bot_h - 0.70, _clean_text(ins.body), pt=12.0, color="#374151", bold_color=tok.primary, line_spacing=1.36, auto_fit=True)
        return

    # 6) pdf_ascending_4step_timeline -> Staggered 4-Step Ascending Glass Roadmap + Launch Readiness Bar
    if lid == LayoutId.pdf_ascending_4step_timeline:
        cw4 = (rw - 0.54) / 4.0
        base_b = 5.80
        for idx, ins in enumerate(insights[:4]):
            cx = rx0 + idx * (cw4 + 0.18)
            cy = y0 + 0.66 - idx * 0.22
            ch = base_b - cy
            q_lbl = _kpi_pair(kpis[idx])[0] if idx < len(kpis) else f"PHASE 0{idx+1}"
            if show_l2:
                draw = draw_glass_card(cv, cx, cy, cw4, ch, fill_hex="#FFFFFF", fill_alpha=226 if idx == 3 else 214, border_hex=tok.primary if idx == 3 else "#FFFFFF", radius_in=0.14, shadow=True, shadow_alpha=10)
                draw = ImageDraw.Draw(cv)
                if idx < 3:
                    draw_arrow_connector(draw, cx + cw4 + 0.02, cy + 0.60, cx + cw4 + 0.16, cy + 0.60, color=tok.primary, width_pt=1.0)
            if show_l3:
                draw = draw_tag_pills(cv, cx + 0.18, cy + 0.18, cw4 - 0.36, [q_lbl], pt=9.8, fill_hex=tok.primary if idx == 3 else tok.tint, text_hex="#FFFFFF" if idx == 3 else tok.primary, pill_h_in=0.30)
                draw = ImageDraw.Draw(cv)
                draw_rich_text(draw, cx + 0.18, cy + 0.58, cw4 - 0.36, 0.36, ins.heading, pt=14.0, bold=True, color="#111827")
                draw_rich_text(draw, cx + 0.18, cy + 1.00, cw4 - 0.36, ch - 1.14, _clean_text(ins.body), pt=11.8, color="#374151", bold_color=tok.primary, line_spacing=1.34, auto_fit=True)
        fy, fh = base_b + 0.20, y_bot - (base_b + 0.20)
        if show_l2:
            draw = draw_glass_card(cv, rx0, fy, rw, fh, fill_hex="#FFFFFF", fill_alpha=222, border_hex="#FFFFFF", radius_in=0.14, shadow=True, shadow_alpha=8)
            draw = ImageDraw.Draw(cv)
        if show_l3:
            prog_lbl = str(dd.get("milestone_label") or spec.takeaway or "跨终端协同系统全栈灰度与稳定度校验里程碑")
            draw_progress_bar_row(draw, rx0 + 0.24, fy + 0.24, rw - 0.48, prog_lbl, "94.8% Ready", 0.948, bar_hex=tok.primary, track_hex="#DCE6F5", label_hex="#1F2937", val_hex=tok.primary, pt=11.2)
        return

    # 7) All remaining 06 layouts -> Asymmetric 58:42 Split Chart / 2-Row Stage Flow
    if lid in (LayoutId.mechanism_3col_flow, LayoutId.step_ladder_evolution):
        n_s = min(4, len(insights))
        top_h = 2.04
        cws = (rw - 0.18 * max(0, n_s - 1)) / max(1, n_s)
        for si, ins in enumerate(insights[:n_s]):
            sx = rx0 + si * (cws + 0.18)
            if show_l2:
                draw = draw_glass_card(cv, sx, y0, cws, top_h, fill_hex="#FFFFFF", fill_alpha=224, border_hex="#FFFFFF", radius_in=0.14, shadow=True, shadow_alpha=10)
                draw = ImageDraw.Draw(cv)
                if si < n_s - 1:
                    draw_arrow_connector(draw, sx + cws + 0.02, y0 + top_h * 0.5, sx + cws + 0.16, y0 + top_h * 0.5, color=tok.primary, width_pt=1.0)
            if show_l3:
                draw = draw_tag_pills(cv, sx + 0.16, y0 + 0.14, cws - 0.32, [ins.highlight or f"STAGE 0{si+1}"], pt=9.6, fill_hex=tok.tint, text_hex=tok.primary, pill_h_in=0.28)
                draw = ImageDraw.Draw(cv)
                draw_rich_text(draw, sx + 0.16, y0 + 0.50, cws - 0.32, 0.34, ins.heading, pt=13.5, bold=True, color="#111827")
                draw_rich_text(draw, sx + 0.16, y0 + 0.88, cws - 0.32, top_h - 0.98, _clean_text(ins.body), pt=11.6, color="#374151", bold_color=tok.primary, line_spacing=1.32, auto_fit=True)
        by, bt_h = y0 + top_h + 0.16, y_bot - (y0 + top_h + 0.16)
        if assets:
            draw_engine_frame(cv, rx0, by, rw * 0.68, bt_h, assets[0][0] if show_l1 else None, (assets[0][1] or spec.figure_spec.caption) if show_l3 else "", fill="#FFFFFF", border="#DCE6F5", cap_color=tok.primary, dot_dark=tok.primary, dot_soft="#DCE6F5", radius_in=0.14)
        kw_r = rw - rw * 0.68 - 0.20
        kx_r = rx0 + rw * 0.68 + 0.20
        for ki, kp in enumerate(kpis[:2]):
            kv, kl = _kpi_pair(kp)
            kh_r = (bt_h - 0.16) * 0.5
            ky_r = by + ki * (kh_r + 0.16)
            if show_l2:
                draw = draw_glass_card(cv, kx_r, ky_r, kw_r, kh_r, fill_hex="#FFFFFF", fill_alpha=222, border_hex="#FFFFFF", radius_in=0.14, shadow=True, shadow_alpha=8)
                draw = ImageDraw.Draw(cv)
            if show_l3:
                draw_rich_text(draw, kx_r + 0.24, ky_r + 0.20, kw_r - 0.48, 0.52, kv, pt=25.0, bold=True, mono_latin=True, color=tok.primary)
                draw_rich_text(draw, kx_r + 0.24, ky_r + 0.80, kw_r - 0.48, 0.38, kl, pt=12.0, bold=True, color="#4B5563")
        return

    # Asymmetric Chart Left + Stacked Tight Frosted Cards Right
    fig_w = 7.05
    if assets:
        draw_engine_frame(cv, rx0, y0, fig_w, bh, assets[0][0] if show_l1 else None, (assets[0][1] or spec.figure_spec.caption) if show_l3 else "", fill="#FFFFFF", border="#DCE6F5", cap_color=tok.primary, dot_dark=tok.primary, dot_soft="#DCE6F5", radius_in=0.14)
    rx_s, sw_s = rx0 + fig_w + 0.22, rw - fig_w - 0.22
    pts_r = insights[:3] if len(insights) >= 3 else insights
    if len(pts_r) <= 4:
        gap_s = 0.14
        card_s_h = (bh - gap_s * max(0, len(pts_r) - 1)) / max(1, len(pts_r))
        for idx, ins in enumerate(pts_r):
            cy = y0 + idx * (card_s_h + gap_s)
            if show_l2:
                draw = draw_glass_card(cv, rx_s, cy, sw_s, card_s_h, fill_hex="#FFFFFF", fill_alpha=222, border_hex="#FFFFFF", radius_in=0.14, shadow=True, shadow_alpha=10)
                draw = ImageDraw.Draw(cv)
            if show_l3:
                draw_rich_text(draw, rx_s + 0.20, cy + 0.16, sw_s - 1.38, 0.34, ins.heading, pt=13.8, bold=True, color=tok.primary)
                if ins.highlight:
                    draw = draw_tag_pills(cv, rx_s + sw_s - 1.24, cy + 0.15, 1.10, [ins.highlight], pt=9.5, fill_hex=tok.tint, text_hex=tok.primary, pill_h_in=0.28)
                    draw = ImageDraw.Draw(cv)
                draw_rich_text(draw, rx_s + 0.20, cy + 0.56, sw_s - 0.40, card_s_h - 0.68, _clean_text(ins.body), pt=12.0, color="#374151", bold_color=tok.primary, line_spacing=1.36, auto_fit=True)


# ===========================================================================
# 07: 顶刊论文精读 · 脊柱导览风 (Journal Paper Study — Matches 07_03 & 07_04)
# ===========================================================================

def render_content_07_journal(
    cv: Image.Image,
    draw: ImageDraw.ImageDraw,
    spec: SlideSpec,
    tok: Any,
    *,
    show_l1: bool,
    show_l2: bool,
    show_l3: bool,
) -> None:
    dd = _safe_dd(spec)
    assets = _fig_assets(spec)
    insights = list(spec.insights or [])
    kpis = list(spec.kpis or [])
    art_slot = str(dd.get("artwork_slot") or "").strip()
    art_p = get_pack_artwork(tok.pack_key, art_slot) if art_slot else None
    rx0, y0, rw, y_bot = 1.14, 1.28, 11.70, 7.12
    bh = y_bot - y0
    lid = spec.layout_id

    # 1) lit_overview_dual_card -> Top Cascade Artwork + Progress Bars; Bottom Left ChemDraw + Right Insights
    if lid == LayoutId.lit_overview_dual_card:
        top_h = 2.74
        if show_l2:
            draw = draw_soft_card(cv, rx0, y0, rw, top_h, fill="#FFFFFF", border=tok.rule, radius_in=0.10, shadow=True, shadow_alpha=10)
            draw = ImageDraw.Draw(cv)
        if show_l1 and art_p:
            paste_soft_white_blend(cv, art_p, rx0 + 0.16, y0 + 0.12, 6.80, top_h - 0.24, white_thresh=244)
            draw = ImageDraw.Draw(cv)
        rx_prog = rx0 + 7.16
        pw_r = rw - 7.38
        if show_l3:
            prog_title = str(dd.get("progress_title") or "核心机制与定量指标节点")
            draw_rich_text(draw, rx_prog, y0 + 0.18, pw_r, 0.34, prog_title, pt=13.5, bold=True, serif=True, color=tok.primary)
            prows = list(dd.get("progress_rows") or [(f"{_kpi_pair(k)[1]}", f"{_kpi_pair(k)[0]}", 0.84 - i * 0.12) for i, k in enumerate(kpis[:2])])[:2]
            if not prows:
                prows = [("主效指标响应幅", "+38.4%", 0.84), ("机制通路覆盖率", "91.2%", 0.76)]
            for pi, pr in enumerate(prows):
                draw_progress_bar_row(draw, rx_prog, y0 + 0.66 + pi * 0.58, pw_r, pr[0], pr[1], float(pr[2]), bar_hex=tok.accent if pi == 1 else tok.primary, track_hex="#E7EEF6", label_hex="#374151", val_hex=tok.accent if pi == 1 else tok.primary, pt=11.0)
            pills_07 = [ins.highlight for ins in insights if ins.highlight][:3] or [f"{_kpi_pair(k)[0]}" for k in kpis[:3]] or ["机制解析", "靶向验证", "p < 0.001"]
            draw = draw_tag_pills(cv, rx_prog, y0 + 1.98, pw_r, pills_07, pt=9.8, fill_hex=tok.card_soft, text_hex=tok.primary, pill_h_in=0.30)
            draw = ImageDraw.Draw(cv)

        by, bot_h = y0 + top_h + 0.18, y_bot - (y0 + top_h + 0.18)
        lw_b = 5.65
        if assets:
            draw_engine_frame(cv, rx0, by, lw_b, bot_h, assets[0][0] if show_l1 else None, (assets[0][1] or "ChemDraw ACS-1996") if show_l3 else "", fill="#FFFFFF", border=tok.rule, cap_color=tok.primary, dot_dark=tok.primary, dot_soft=tok.rule, radius_in=0.10)
        rx_b, bw_b = rx0 + lw_b + 0.22, rw - lw_b - 0.22
        if show_l2:
            draw = draw_soft_card(cv, rx_b, by, bw_b, bot_h, fill="#FFFFFF", border=tok.rule, radius_in=0.10, shadow=True, shadow_alpha=10)
            draw = ImageDraw.Draw(cv)
        if show_l3:
            for ii, ins in enumerate(insights[:2]):
                iy = by + 0.20 + ii * 1.28
                if ii > 0 and show_l2:
                    draw.line([px(rx_b + 0.22), px(iy - 0.10), px(rx_b + bw_b - 0.22), px(iy - 0.10)], fill=rgba(tok.rule), width=1)
                draw_rich_text(draw, rx_b + 0.22, iy, bw_b - 0.44, 0.32, f"0{ii+1}  {ins.heading}", pt=13.8, bold=True, serif=True, color=tok.accent if ii == 1 else tok.primary)
                draw_rich_text(draw, rx_b + 0.22, iy + 0.38, bw_b - 0.44, 0.78, _clean_text(ins.body), pt=11.8, color="#374151", bold_color="#111827", line_spacing=1.34, auto_fit=True)
        return

    # 2) bg_top_summary_3box -> High-Density Top 3 Cards + Evidence Split + Dense Navy Panel + Bottom Conclusion Bar
    if lid == LayoutId.bg_top_summary_3box:
        cw3 = (rw - 0.28) / 3.0
        top_h = 1.48
        for idx, ins in enumerate(insights[:3]):
            cx = rx0 + idx * (cw3 + 0.14)
            ac_c = tok.accent if idx == 1 else tok.primary
            soft_c = "#FBF0EC" if idx == 1 else "#EAF0F8"
            if show_l2:
                draw = draw_soft_card(cv, cx, y0, cw3, top_h, fill="#FFFFFF", border=tok.rule, radius_in=0.08, shadow=True, shadow_alpha=8)
                draw = draw_soft_card(cv, cx + 0.14, y0 + 0.12, 0.42, 0.28, fill=ac_c, border=None, radius_in=0.05, shadow=False)
                draw = draw_soft_card(cv, cx + 0.14, y0 + top_h - 0.34, cw3 - 0.28, 0.26, fill=soft_c, border=None, radius_in=0.05, shadow=False)
                draw = ImageDraw.Draw(cv)
            if show_l3:
                draw_rich_text(draw, cx + 0.14, y0 + 0.12, 0.42, 0.28, f"0{idx+1}", pt=11.0, bold=True, color="#FFFFFF", align="center", valign="middle", auto_fit=False)
                draw_rich_text(draw, cx + 0.64, y0 + 0.11, cw3 - 0.78, 0.30, ins.heading, pt=14.0, bold=True, serif=True, color=ac_c, valign="middle", auto_fit=True)
                draw_rich_text(draw, cx + 0.14, y0 + 0.45, cw3 - 0.28, 0.64, _clean_text(ins.body), pt=12.0, color="#374151", bold_color="#111827", line_spacing=1.30, auto_fit=True)
                ftag = ins.highlight or (f"{_kpi_pair(kpis[idx])[1]}：{_kpi_pair(kpis[idx])[0]}" if idx < len(kpis) else f"关键维度 0{idx+1}")
                draw_rich_text(draw, cx + 0.20, y0 + top_h - 0.34, cw3 - 0.40, 0.26, ftag, pt=11.0, bold=True, role="body", color=ac_c, align="center", valign="middle", auto_fit=True)

        mid_y = y0 + top_h + 0.14
        mid_h = 3.54
        lw_c = rw * 0.60
        rx_d = rx0 + lw_c + 0.18
        rw_d = rw - lw_c - 0.18

        if assets:
            draw_engine_frame(cv, rx0, mid_y, lw_c, mid_h, assets[0][0] if show_l1 else None, (assets[0][1] or spec.figure_spec.caption) if show_l3 else "", fill="#FFFFFF", border=tok.rule, cap_color=tok.primary, dot_dark=tok.primary, dot_soft=tok.rule, radius_in=0.08)

        if show_l2:
            draw = draw_soft_card(cv, rx_d, mid_y, rw_d, mid_h, fill=tok.primary, border=None, radius_in=0.09, shadow=True, shadow_alpha=12)
            tile_w = (rw_d - 0.52) * 0.5
            draw = draw_soft_card(cv, rx_d + 0.20, mid_y + 0.44, tile_w, 0.90, fill="#1B3A63", border="#335887", border_pt=0.8, radius_in=0.07, shadow=False)
            draw = draw_soft_card(cv, rx_d + 0.32 + tile_w, mid_y + 0.44, tile_w, 0.90, fill="#1B3A63", border="#335887", border_pt=0.8, radius_in=0.07, shadow=False)
            draw = ImageDraw.Draw(cv)
        if show_l3:
            draw_rich_text(draw, rx_d + 0.20, mid_y + 0.14, rw_d - 0.40, 0.24, "CAUSAL SYNTHESIS  ·  定量互证汇总", pt=9.6, bold=True, role="mono", tracking=0.05, color="#F0A88E")
            tile_w = (rw_d - 0.52) * 0.5
            for ki in range(2):
                kv, kl = _kpi_pair(kpis[ki]) if ki < len(kpis) else ("94.2%", f"核心指标 0{ki+1}")
                tx = rx_d + 0.24 + ki * (tile_w + 0.12)
                draw_rich_text(draw, tx, mid_y + 0.48, tile_w - 0.08, 0.48, kv, pt=22.0, bold=True, role="display", color="#F59E8B" if ki == 1 else "#FFFFFF", align="center", valign="middle", auto_fit=True)
                draw_rich_text(draw, tx, mid_y + 0.98, tile_w - 0.08, 0.28, kl, pt=11.5, role="body", color="#CBD5E1", align="center", valign="middle", auto_fit=True)
            if show_l2:
                draw.line([px(rx_d + 0.20), px(mid_y + 1.48), px(rx_d + rw_d - 0.20), px(mid_y + 1.48)], fill=rgba("#355682"), width=2)
            syn_rows = _extract_tag_rows(insights[:3], limit=3)
            for si, (st, sb) in enumerate(syn_rows):
                ry = mid_y + 1.60 + si * 0.60
                if si > 0 and show_l2:
                    draw.line([px(rx_d + 0.20), px(ry - 0.05), px(rx_d + rw_d - 0.20), px(ry - 0.05)], fill=rgba("#28466E"), width=1)
                draw = draw_tag_value_row(
                    cv, draw, rx_d + 0.20, ry, 0.96, rw_d - 0.40, 0.52,
                    st, sb, tag_fill=tok.accent if si == 1 else "#2D4F7C", tag_text="#FFFFFF",
                    body_color="#E2E8F0", bold_color="#FCD34D", tag_pt=10.6, body_pt=11.8,
                )

        concl = str(dd.get("bottom_takeaway") or dd.get("synthesis_note") or spec.takeaway or (insights[-1].body if insights else "三维度实证互证达成高水平一致性。"))
        if show_l2 or show_l3:
            draw_conclusion_strip(
                cv, draw, rx0, mid_y + mid_h + 0.14, rw, 0.54,
                str(dd.get("conclusion_badge") or "核心结论"), _clean_text(concl),
                badge_fill=tok.accent, bar_fill="#FCF4F1", bar_border="#E8B8A6", text_color="#111827",
                badge_pt=12.6, text_pt=13.4,
            )
        return

    # 3) three_line_table & pdf_gantt_5yr_matrix -> Publication 3-Line Table + High-Density Summary Cards
    if lid in (LayoutId.three_line_table, LayoutId.pdf_gantt_5yr_matrix) and spec.table_data:
        td = spec.table_data
        has_fig = bool(assets)
        tbl_w = rw * 0.56 if has_fig else rw
        tbl_h = bh * 0.64 if has_fig else bh * 0.62
        if show_l2:
            draw = draw_soft_card(cv, rx0, y0, tbl_w, tbl_h, fill="#FFFFFF", border=tok.rule, radius_in=0.10, shadow=True, shadow_alpha=8)
            draw = ImageDraw.Draw(cv)
        if show_l3 and td.headers and td.rows:
            n_c = len(td.headers)
            c_fracs = [1.46, 1.08, 1.04, 1.48, 0.84] if n_c == 5 else ([1.55] + [1.0] * max(1, n_c - 1))
            draw_mini_table(draw, rx0 + 0.22, y0 + 0.18, tbl_w - 0.44, c_fracs, td.headers, td.rows[:6], head_bg=tok.card_soft, head_fg=tok.primary, rule_hex=tok.rule, ink_hex="#1F2937", muted_hex=tok.muted, accent_col=n_c - 1, accent_hex=tok.accent, row_h_in=0.52, pt=10.0)
            if td.caption:
                draw_rich_text(draw, rx0 + 0.22, y0 + tbl_h - 0.36, tbl_w - 0.44, 0.26, td.caption, pt=10.2, color="#4B5563")
        by, bot_h = y0 + tbl_h + 0.16, bh - tbl_h - 0.16
        n_i = max(1, min(4, len(insights)))
        cw_b = (tbl_w - 0.14 * (n_i - 1)) / n_i
        for ii, ins in enumerate(insights[:n_i]):
            ix = rx0 + ii * (cw_b + 0.14)
            if show_l2:
                draw = draw_soft_card(cv, ix, by, cw_b, bot_h, fill=tok.card_soft if ii == 0 else "#FFFFFF", border=tok.rule, radius_in=0.08)
                draw = ImageDraw.Draw(cv)
                draw.rectangle([px(ix), px(by), px(ix + cw_b), px(by + 0.06)], fill=rgba(tok.accent if ii == 1 else tok.primary))
            if show_l3:
                draw_rich_text(draw, ix + 0.14, by + 0.16, cw_b - 0.28, 0.34, ins.heading, pt=13.2, bold=True, serif=True, color=tok.primary, auto_fit=True)
                draw_rich_text(draw, ix + 0.14, by + 0.56, cw_b - 0.28, bot_h - 0.98, _clean_text(ins.body), pt=11.8, color="#374151", bold_color="#111827", line_spacing=1.32, auto_fit=True)
                if ins.highlight:
                    draw = draw_tag_pills(cv, ix + 0.14, by + bot_h - 0.36, cw_b - 0.28, [ins.highlight], pt=10.0, fill_hex="#FFFFFF", text_hex=tok.accent if ii == 1 else tok.primary, pill_h_in=0.28)
                    draw = ImageDraw.Draw(cv)
        if has_fig:
            fx = rx0 + tbl_w + 0.20
            draw_engine_frame(cv, fx, y0, rw - tbl_w - 0.20, bh, assets[0][0] if show_l1 else None, (assets[0][1] or spec.figure_spec.caption) if show_l3 else "", fill="#FFFFFF", border=tok.rule, cap_color=tok.primary, dot_dark=tok.primary, dot_soft=tok.rule, radius_in=0.10)
        return

    # 4) dual_compare_cards & pdf_dual_header_fig_cards -> Dual A/B Panel + Bottom Conclusion Strip
    if lid in (LayoutId.dual_compare_cards, LayoutId.pdf_dual_header_fig_cards) and assets:
        col_w = (rw - 0.24) * 0.5
        panel_h = bh - 0.72
        if show_l2:
            draw = draw_soft_card(cv, rx0, y0, col_w, panel_h, fill="#FFFFFF", border=tok.rule, radius_in=0.10, shadow=True, shadow_alpha=10)
            draw = draw_soft_card(cv, rx0 + col_w + 0.24, y0, col_w, panel_h, fill="#FFFFFF", border=tok.rule, radius_in=0.10, shadow=True, shadow_alpha=10)
            draw = ImageDraw.Draw(cv)
            draw.rounded_rectangle([px(rx0 + 0.18), px(y0 + 0.14), px(rx0 + col_w - 0.18), px(y0 + 0.52)], radius=px(0.06), fill=rgba(tok.card_soft))
            draw.rounded_rectangle([px(rx0 + col_w + 0.42), px(y0 + 0.14), px(rx0 + rw - 0.18), px(y0 + 0.52)], radius=px(0.06), fill=rgba(tok.tint))
        if show_l3:
            draw_rich_text(draw, rx0 + 0.30, y0 + 0.14, col_w - 0.60, 0.38, f"A  {insights[0].heading if insights else '结构特征与核心机理'}", pt=13.2, bold=True, serif=True, color=tok.primary, valign="middle")
            draw_rich_text(draw, rx0 + col_w + 0.54, y0 + 0.14, col_w - 0.60, 0.38, f"B  {insights[-1].heading if insights else '定量验证对比'}", pt=13.2, bold=True, serif=True, color=tok.accent, valign="middle")
        if show_l1:
            paste_fit_rgba(cv, assets[0][0], rx0 + 0.20, y0 + 0.60, col_w - 0.40, 2.32, pad_in=0.04)
            draw = ImageDraw.Draw(cv)
        if show_l3:
            kp_tags = [f"{_kpi_pair(k)[1]} {_kpi_pair(k)[0]}" for k in kpis[:3]]
            draw = draw_tag_pills(cv, rx0 + 0.20, y0 + 3.00, col_w - 0.40, kp_tags, pt=9.8, fill_hex=tok.card_soft, text_hex=tok.primary, pill_h_in=0.30)
            draw = ImageDraw.Draw(cv)
            draw_bullet_list(draw, rx0 + 0.22, y0 + 3.44, col_w - 0.44, panel_h - 3.54, [f"**{ins.heading}**：{_clean_text(ins.body)}" for ins in insights[:2]], pt=11.4, color="#374151", bold_color=tok.primary, marker_color=tok.primary, item_gap_in=0.08, line_spacing=1.34)
        rx_p2 = rx0 + col_w + 0.24
        if len(assets) >= 2 and show_l1:
            paste_fit_rgba(cv, assets[1][0], rx_p2 + 0.20, y0 + 0.60, col_w - 0.40, 2.32, pad_in=0.04)
            draw = ImageDraw.Draw(cv)
            rem_y = y0 + 3.08
        else:
            rem_y = y0 + 0.72
        if show_l3:
            pts_r = insights[1:4] if len(insights) >= 3 else insights
            draw_bullet_list(draw, rx_p2 + 0.24, rem_y, col_w - 0.48, y0 + panel_h - rem_y - 0.14, [f"**{ins.heading}**：{_clean_text(ins.body)}" for ins in pts_r], pt=11.8, color="#374151", bold_color=tok.accent, marker_color=tok.accent, item_gap_in=0.10, line_spacing=1.36)
        sy_b = y0 + panel_h + 0.16
        if show_l2 or show_l3:
            draw_conclusion_strip(
                cv, draw, rx0, sy_b, rw, 0.54,
                "综合结论", _clean_text(spec.takeaway or "建立严格分子—表观—炎性互证闭环"),
                badge_fill=tok.primary, bar_fill="#EFF5FD", bar_border=tok.rule, text_color="#111827",
                badge_pt=12.4, text_pt=13.0,
            )
        return

    # 5) Remaining 07 layouts (wide 58:42 figure split + structured insight cards, OR 2x2 critique grid)
    if not assets and not art_p:
        cw2, ch2 = (rw - 0.22) * 0.5, (bh - 0.90) * 0.5
        for idx, ins in enumerate(insights[:4]):
            ci, ri = idx % 2, idx // 2
            cx, cy = rx0 + ci * (cw2 + 0.22), y0 + ri * (ch2 + 0.18)
            ac_c = tok.accent if idx % 2 == 1 else tok.primary
            if show_l2:
                draw = draw_soft_card(cv, cx, cy, cw2, ch2, fill="#FFFFFF", border=tok.rule, radius_in=0.10, shadow=True, shadow_alpha=8)
                draw = ImageDraw.Draw(cv)
                draw.rectangle([px(cx + 0.20), px(cy + 0.20), px(cx + 0.26), px(cy + 0.54)], fill=rgba(ac_c))
            if show_l3:
                draw_rich_text(draw, cx + 0.38, cy + 0.20, cw2 - 1.50, 0.36, f"0{idx+1} · {ins.heading}", pt=14.2, bold=True, serif=True, color=ac_c)
                if ins.highlight:
                    draw = draw_tag_pills(cv, cx + cw2 - 1.28, cy + 0.20, 1.12, [ins.highlight], pt=9.5, fill_hex=tok.card_soft, text_hex=ac_c, pill_h_in=0.28)
                    draw = ImageDraw.Draw(cv)
                draw_rich_text(draw, cx + 0.38, cy + 0.68, cw2 - 0.58, ch2 - 0.82, _clean_text(ins.body), pt=12.4, color="#374151", bold_color="#111827", line_spacing=1.38, auto_fit=True)
        sy_b = y_bot - 0.56
        kp_s = "  ·  ".join(f"{_kpi_pair(k)[1]}: {_kpi_pair(k)[0]}" for k in kpis[:2])
        concl_2x2 = f"{kp_s}  |  {spec.takeaway}" if kp_s else spec.takeaway
        draw_conclusion_strip(
            cv, draw, rx0, sy_b, rw, 0.56,
            "体系归纳", _clean_text(concl_2x2),
            badge_fill=tok.primary, bar_fill="#EFF5FD", bar_border=tok.rule, text_color="#111827",
            badge_pt=12.4, text_pt=13.0,
        )
        return

    fig_w = rw * 0.57
    if assets:
        draw_engine_frame(cv, rx0, y0, fig_w, bh, assets[0][0] if show_l1 else None, (assets[0][1] or spec.figure_spec.caption) if show_l3 else "", fill="#FFFFFF", border=tok.rule, cap_color=tok.primary, dot_dark=tok.primary, dot_soft=tok.rule, radius_in=0.10)
    elif art_p:
        if show_l2:
            draw = draw_soft_card(cv, rx0, y0, fig_w, bh, fill="#FFFFFF", border=tok.rule, radius_in=0.10)
        if show_l1:
            paste_soft_white_blend(cv, art_p, rx0 + 0.16, y0 + 0.16, fig_w - 0.32, bh - 0.32, white_thresh=244)
    rx_s, sw_s = rx0 + fig_w + 0.24, rw - fig_w - 0.24
    row_h = (bh - 0.72) / max(1, len(insights))
    if show_l3:
        draw = ImageDraw.Draw(cv)
        for idx, ins in enumerate(insights):
            ry = y0 + 0.02 + idx * row_h
            if show_l2:
                draw = draw_soft_card(cv, rx_s, ry, sw_s, max(0.85, row_h - 0.12), fill="#FFFFFF", border=tok.rule, radius_in=0.08, shadow=True, shadow_alpha=6)
                draw = ImageDraw.Draw(cv)
                draw.rectangle([px(rx_s), px(ry + 0.16), px(rx_s + 0.06), px(ry + max(0.55, row_h - 0.28))], fill=rgba(tok.accent if idx == 1 else tok.primary))
            draw_rich_text(draw, rx_s + 0.20, ry + 0.14, sw_s - 0.36, 0.34, f"0{idx+1} · {ins.heading}", pt=13.6, bold=True, serif=True, color=tok.accent if idx == 1 else tok.primary)
            draw_rich_text(draw, rx_s + 0.20, ry + 0.52, sw_s - 0.36, max(0.40, row_h - 0.72), _clean_text(ins.body), pt=11.8, color="#374151", bold_color="#111827", line_spacing=1.34, auto_fit=True)
    if kpis:
        ky_b = y_bot - 0.56
        if show_l2:
            draw = draw_soft_card(cv, rx_s, ky_b, sw_s, 0.56, fill=tok.card_soft, border=tok.rule, radius_in=0.08)
            draw = ImageDraw.Draw(cv)
        if show_l3:
            draw = draw_tag_pills(cv, rx_s + 0.14, ky_b + 0.12, sw_s - 0.28, [f"{_kpi_pair(k)[1]} {_kpi_pair(k)[0]}" for k in kpis[:2]], pt=10.2, fill_hex="#FFFFFF", text_hex=tok.primary, pill_h_in=0.32)


# ===========================================================================
# 08: 森系油画画册 · 博物杂志风 (100% Pure Lookbook — Matches 08_03_triptych)
# ===========================================================================

def render_content_08_lookbook(
    cv: Image.Image,
    draw: ImageDraw.ImageDraw,
    spec: SlideSpec,
    tok: Any,
    *,
    show_l1: bool,
    show_l2: bool,
    show_l3: bool,
) -> None:
    dd = _safe_dd(spec)
    insights = list(spec.insights or [])
    mode = str(dd.get("spread_mode") or "editorial_bleed_essay")
    rx0, y0, rw, y_bot = 0.62, 0.46, 12.09, 6.88

    # 1) triptych_gallery -> High-Density Left Parchment Cards + Framed Quote + Swatches + Right 3 Paintings
    if mode == "triptych_gallery":
        lw = 4.64
        if show_l3:
            h2 = str(dd.get("heading_two_line") or spec.title).replace("\n", " ")
            draw_rich_text(draw, rx0, 0.44, lw, 0.96, h2, pt=24.0, bold=True, role="display", color=tok.dark_anchor, line_spacing=1.22, auto_fit=True)
        for pi, ins in enumerate(insights[:2]):
            py = 1.54 + pi * 1.32
            pc = tok.primary if pi == 0 else tok.accent
            if show_l2:
                draw = draw_soft_card(cv, rx0, py, lw, 1.18, fill="#FFFDF8", border="#DCD3BC", border_pt=0.9, radius_in=0.08, shadow=True, shadow_alpha=6)
                draw = ImageDraw.Draw(cv)
                draw.rectangle([px(rx0 + 0.16), px(py + 0.16), px(rx0 + 0.22), px(py + 0.42)], fill=rgba(pc))
            if show_l3:
                draw_rich_text(draw, rx0 + 0.32, py + 0.14, lw - 0.48, 0.30, f"0{pi+1}  {ins.heading}", pt=14.0, bold=True, role="heading", color=pc, auto_fit=True)
                draw_rich_text(draw, rx0 + 0.18, py + 0.48, lw - 0.36, 0.62, _clean_text(ins.body), pt=12.4, role="body", color="#3E3A33", bold_color=tok.dark_anchor, line_spacing=1.34, auto_fit=True)
        qy = 4.22
        if show_l2:
            draw = draw_soft_card(cv, rx0, qy, lw, 1.02, fill="#F3ECDA", border="#DCD3BC", border_pt=0.85, radius_in=0.08, shadow=False)
            draw = ImageDraw.Draw(cv)
            draw.rectangle([px(rx0 + 0.16), px(qy + 0.18), px(rx0 + 0.23), px(qy + 0.84)], fill=rgba(tok.accent))
        if show_l3:
            pq = str(dd.get("pull_quote") or f"“{spec.takeaway}”")
            draw_rich_text(draw, rx0 + 0.34, qy + 0.14, lw - 0.50, 0.74, pq, pt=13.0, role="quote", color="#2B3D30", line_spacing=1.38, valign="middle", auto_fit=True)
            draw_rich_text(draw, rx0, 5.42, lw, 0.24, "BOTANICAL PALETTE  ·  自然色标", pt=9.8, bold=True, role="mono", tracking=0.05, color=tok.muted)
        sws = list(dd.get("swatches") or tok.swatches)[:4]
        if show_l2 or show_l3:
            draw_color_swatches(draw, rx0 + 0.12, 5.78, sws, r_in=0.14, gap_in=1.14, text_hex="#3E3A33")
        tags = list(dd.get("tags") or ["森系画册", "光影层次", "可持续质感"])[:3]
        if show_l3:
            draw = draw_tag_pills(cv, rx0, 6.44, lw, tags, pt=10.4, fill_hex="#FFFDF8", text_hex=tok.primary, border_hex="#DCD3BC", pill_h_in=0.32, gap_in=0.10)
            draw = ImageDraw.Draw(cv)
        trips = list(dd.get("triptych") or [("still_life", "FIG. 01 · 晨露蕨影", "left"), ("still_life", "FIG. 02 · 林间野蕊", "right"), ("cover", "FIG. 03 · 溪畔微光", "center")])[:3]
        x_t0 = 5.66
        sw_t, gap_t = 2.18, 0.20
        y_tops = [1.04, 0.56, 0.96]
        hs_t = [4.16, 4.18, 4.02]
        for ti, (slot, cap, focus) in enumerate(trips):
            tx = x_t0 + ti * (sw_t + gap_t)
            ty, th = y_tops[ti], hs_t[ti]
            ap = get_pack_artwork(tok.pack_key, slot)
            if show_l1 and ap:
                paste_cover_crop(cv, ap, tx, ty, sw_t, th, radius_in=0.04, crop_box_frac=_crop_frac(focus), border_hex=tok.rule, border_pt=0.9)
                draw = ImageDraw.Draw(cv)
            if show_l3:
                draw_rich_text(draw, tx, ty + th + 0.10, sw_t, 0.26, cap, pt=10.6, bold=True, role="mono", tracking=0.03, color="#3E3A33", align="center", auto_fit=True)
        if show_l2:
            draw = draw_soft_card(cv, 9.90, 6.18, 2.80, 0.48, fill=tok.accent, border=None, radius_in=0.06)
            draw = ImageDraw.Draw(cv)
        if show_l3:
            draw_rich_text(draw, 9.94, 6.20, 2.72, 0.44, str(dd.get("edition_badge") or f"BOTANICAL EDITION · {spec.slide_no:02d}/20"), pt=10.0, bold=True, role="mono", tracking=0.04, color="#FFFFFF", align="center", valign="middle", auto_fit=True)
        return

    # 2) editorial_bleed_essay -> Large Left Painting + Overlapping Green Title Box + Right Big Callouts & Hairlines
    if mode == "editorial_bleed_essay":
        ap = get_pack_artwork(tok.pack_key, str(dd.get("artwork_slot") or "apotheca"))
        if show_l1 and ap:
            paste_cover_crop(cv, ap, 0.86, 0.92, 3.88, 5.18, radius_in=0.04, border_hex=tok.rule, border_pt=0.9)
            draw = ImageDraw.Draw(cv)
        if show_l2:
            draw = draw_soft_card(cv, 0.62, 0.62, 3.04, 0.92, fill=tok.primary, border=None, radius_in=0.04)
            draw = draw_soft_card(cv, 3.12, 6.28, 1.62, 0.38, fill=tok.accent, border=None, radius_in=0.04)
            draw = ImageDraw.Draw(cv)
        if show_l3:
            draw_rich_text(draw, 0.78, 0.70, 2.72, 0.76, str(dd.get("badge_title") or "Naturalism\n植萃工艺志"), pt=14.0, bold=True, role="display", color="#FFFFFF", align="center", valign="middle", line_spacing=1.22, auto_fit=True)
            draw_rich_text(draw, 0.86, 6.32, 2.15, 0.28, str(dd.get("plate_label") or f"PLATE {spec.slide_no:02d} · ARCHIVE"), pt=8.0, bold=True, role="mono", tracking=0.06, color=tok.muted, valign="middle")
            draw_rich_text(draw, 3.16, 6.30, 1.54, 0.34, str(dd.get("archive_tag") or "ESSENCE ARCHIVE"), pt=7.8, bold=True, role="mono", tracking=0.06, color="#FFFFFF", align="center", valign="middle", auto_fit=False)

            rx_r, rw_r = 5.26, 7.45
            draw_rich_text(draw, rx_r, 0.64, rw_r, 0.56, spec.title, pt=22.0, bold=True, role="display", color=tok.dark_anchor, auto_fit=True)
            highs = list(dd.get("highlights") or [("18 °C", "低温静置冷榨"), ("24 H", "陶罐避光醇熟"), ("16 味", "东方草本精粹")])[:3]
            hw = rw_r / max(1, len(highs))
            for hi, (hv, hl) in enumerate(highs):
                hx = rx_r + hi * hw
                draw_rich_text(draw, hx, 1.38, hw - 0.16, 0.52, hv, pt=26.0, bold=True, role="display", color=tok.accent if hi == 1 else tok.primary)
                draw_rich_text(draw, hx, 1.94, hw - 0.16, 0.28, hl, pt=11.8, role="body", color="#4B5563")
                if hi > 0 and show_l2:
                    draw.line([px(hx - 0.14), px(1.42), px(hx - 0.14), px(2.22)], fill=rgba(tok.rule), width=2)
            if show_l2:
                draw.line([px(rx_r), px(2.44), px(rx_r + rw_r), px(2.44)], fill=rgba(tok.rule), width=2)
            notes = list(dd.get("editorial_notes") or [(ins.heading, _clean_text(ins.body)) for ins in insights[:2]])[:2]
            for ni, (nh, nb) in enumerate(notes):
                ny = 2.68 + ni * 1.48
                if show_l2:
                    draw = draw_soft_card(cv, rx_r, ny, rw_r, 1.32, fill="#FFFDF8", border="#DCD3BC", border_pt=0.85, radius_in=0.08, shadow=False)
                    draw = ImageDraw.Draw(cv)
                    draw.rectangle([px(rx_r + 0.16), px(ny + 0.18), px(rx_r + 0.22), px(ny + 1.12)], fill=rgba(tok.accent if ni == 1 else tok.primary))
                draw_rich_text(draw, rx_r + 0.34, ny + 0.16, rw_r - 0.52, 0.34, nh, pt=14.5, bold=True, role="heading", color=tok.dark_anchor)
                draw_rich_text(draw, rx_r + 0.34, ny + 0.54, rw_r - 0.52, 0.68, _auto_bold_metrics(nb), pt=12.4, role="body", color="#3E3A33", bold_color=tok.dark_anchor, line_spacing=1.38, auto_fit=True)
            draw_rich_text(draw, rx_r, 5.76, rw_r, 0.88, f"“{spec.takeaway}”", pt=13.0, role="quote", color=tok.primary, line_spacing=1.40)
        return

    # 3) dual_spread_contrast -> Open-Book Left Light Editorial + Inset vs Right Dark Forest Pine Monograph
    if mode == "dual_spread_contrast":
        ap = get_pack_artwork(tok.pack_key, str(dd.get("artwork_slot") or "still_life"))
        lw, rw_c = 5.72, 6.08
        if show_l3:
            draw_rich_text(draw, rx0, 0.56, lw, 0.24, str(dd.get("left_theme") or "BOTANICAL MONOGRAPH"), pt=8.4, bold=True, role="mono", tracking=0.09, color=tok.accent)
            draw_rich_text(draw, rx0, 0.84, lw, 0.78, spec.title, pt=19.0, bold=True, role="display", color=tok.dark_anchor, auto_fit=True)
        if show_l3:
            end_y = draw_rich_text(draw, rx0 + 0.22, 1.82, lw - 0.24, 1.04, str(dd.get("left_quote") or spec.takeaway), pt=12.8, role="quote", color="#3E3A33", line_spacing=1.42, auto_fit=True)
            if show_l2:
                bar_end = max(1.86 + 0.34, min(2.96, end_y + 0.03))
                draw.rectangle([px(rx0), px(1.86), px(rx0 + 0.06), px(bar_end)], fill=rgba(tok.accent))
        if show_l1 and ap:
            paste_cover_crop(cv, ap, rx0, 3.16, lw, 3.52, radius_in=0.06, border_hex=tok.rule, border_pt=0.9)
            draw = ImageDraw.Draw(cv)
        rx_d = rx0 + lw + 0.29
        if show_l2:
            draw = draw_soft_card(cv, rx_d, 0.68, rw_c, 6.00, fill=tok.dark_anchor, border=None, radius_in=0.08)
            draw = ImageDraw.Draw(cv)
            draw.line([px(rx_d + 0.44), px(2.14), px(rx_d + 1.48), px(2.14)], fill=rgba("#D9AA68"), width=3)
        if show_l3:
            draw_rich_text(draw, rx_d + 0.44, 1.02, rw_c - 0.88, 0.96, str(dd.get("right_title") or "器物与山野\n视觉法则"), pt=21.0, bold=True, serif=True, color="#F9F4E6", line_spacing=1.24, auto_fit=True)
            ritems = list(dd.get("right_items") or [(ins.heading, _clean_text(ins.body)) for ins in insights[:3]])[:3]
            for ri, (rh, rb) in enumerate(ritems):
                ry = 2.42 + ri * 1.36
                if ri > 0 and show_l2:
                    draw.line([px(rx_d + 0.44), px(ry - 0.16), px(rx_d + rw_c - 0.44), px(ry - 0.16)], fill=rgba("#3B614B"), width=1)
                draw_rich_text(draw, rx_d + 0.44, ry, rw_c - 0.88, 0.36, f"0{ri+1}  {rh}", pt=14.0, bold=True, serif=True, color="#E9D6A9")
                draw_rich_text(draw, rx_d + 0.44, ry + 0.40, rw_c - 0.88, 0.78, rb, pt=12.0, color="#DCE7DF", line_spacing=1.34, auto_fit=True)
        return

    # 4) fragrance_pyramid_art -> REAL 3-Tier Centered Stepped Trapezoid Pyramid + Right Botanical Plate
    if mode == "fragrance_pyramid_art":
        if show_l3:
            draw_rich_text(draw, rx0, 0.56, rw - 1.2, 0.54, spec.title, pt=19.5, bold=True, serif=True, color=tok.dark_anchor, auto_fit=True)
            draw_rich_text(draw, rx0, 1.12, rw, 0.28, spec.takeaway, pt=10.0, color=tok.muted)
        cx_p = rx0 + 3.25
        tiers = list(dd.get("pyramid_tiers") or [
            ("TOP · 前调", "晨露绿橘  ·  冷冽山雾蕨叶  ·  初醒清风", "#6D967B"),
            ("HEART · 中调", "白山茶瓣  ·  高山冷杉松针  ·  乌龙茶韵", "#43785B"),
            ("BASE · 尾韵", "古木雪松  ·  温润焦糖琥珀  ·  岩兰草根", "#264635"),
        ])[:3]
        tier_geom = [(1.62, 1.85, 3.45, 1.18), (3.00, 3.60, 5.05, 1.22), (4.58, 5.20, 6.45, 1.26)]
        for ti, (th, tb, tcol) in enumerate(tiers):
            ty, tw_top, tw_bot, th_i = tier_geom[ti]
            mid_w = (tw_top * 0.42 + tw_bot * 0.58) * 0.86
            if show_l2:
                draw_trapezoid_tier(draw, cx_p, ty, tw_top, tw_bot, th_i, tcol, border_hex="#F9F4E6", border_pt=1.5)
            if show_l3:
                draw_rich_text(draw, cx_p - tw_top * 0.44, ty + 0.14, tw_top * 0.88, 0.30, th, pt=11.0, bold=True, mono_latin=True, color="#F3E6C6", align="center", auto_fit=False)
                draw_rich_text(draw, cx_p - mid_w * 0.5, ty + 0.48, mid_w, th_i - 0.56, tb, pt=11.0, bold=True, color="#FFFFFF", align="center", valign="middle", auto_fit=True)
        if show_l3:
            draw = draw_tag_pills(cv, rx0, 6.18, 6.45, list(dd.get("note_pills") or ["冷压纯露", "木质松林调", "零合成香精"]), pt=10.2, fill_hex=tok.card_soft, text_hex=tok.dark_anchor, border_hex=tok.rule, pill_h_in=0.34)
            draw = ImageDraw.Draw(cv)
        ap = get_pack_artwork(tok.pack_key, str(dd.get("artwork_slot") or "apotheca"))
        if show_l1 and ap:
            paste_cover_crop(cv, ap, 7.36, 1.62, 5.35, 4.62, radius_in=0.06, border_hex=tok.rule, border_pt=0.9)
            draw = ImageDraw.Draw(cv)
        if show_l3:
            draw_rich_text(draw, 7.36, 6.32, 5.35, 0.28, str(dd.get("caption") or "BOTANICAL SCENT PYRAMID"), pt=10.2, bold=True, mono_latin=True, color=tok.accent, align="center")
        return

    # 5) craft_4step_atelier -> 4 Framed Atelier Cards + Bottom Wide Panoramic Artwork + Swatches
    if mode == "craft_4step_atelier":
        if show_l3:
            draw_rich_text(draw, rx0, 0.52, rw - 1.2, 0.52, spec.title, pt=21.0, bold=True, serif=True, color=tok.dark_anchor, auto_fit=True)
            draw_rich_text(draw, rx0, 1.06, rw, 0.30, spec.takeaway, pt=12.6, bold=True, color="#4B5563")
        cw4 = (rw - 0.42) / 4.0
        for idx, ins in enumerate(insights[:4]):
            cx = rx0 + idx * (cw4 + 0.14)
            if show_l2:
                draw = draw_soft_card(cv, cx, 1.48, cw4, 2.26, fill="#FFFDF8", border="#DCD3BC", border_pt=0.85, radius_in=0.08, shadow=False)
                draw = ImageDraw.Draw(cv)
            if show_l3:
                draw_rich_text(draw, cx + 0.16, 1.58, cw4 - 0.32, 0.42, f"0{idx+1}", pt=22.0, bold=True, serif=True, color=tok.accent if idx % 2 == 1 else tok.primary)
                draw_rich_text(draw, cx + 0.16, 2.06, cw4 - 0.32, 0.34, ins.heading, pt=13.8, bold=True, serif=True, color=tok.dark_anchor)
                draw_rich_text(draw, cx + 0.16, 2.46, cw4 - 0.32, 1.18, _clean_text(ins.body), pt=11.8, color="#3E3A33", bold_color=tok.dark_anchor, line_spacing=1.34, auto_fit=True)
        ap = get_pack_artwork(tok.pack_key, str(dd.get("artwork_slot") or "cover"))
        if show_l1 and ap:
            paste_cover_crop(cv, ap, rx0, 3.92, 7.65, 2.86, radius_in=0.06, border_hex=tok.rule, border_pt=0.9)
            draw = ImageDraw.Draw(cv)
        if show_l2:
            draw = draw_soft_card(cv, 8.50, 3.92, 4.21, 2.86, fill=tok.card_soft, border=tok.rule, radius_in=0.06)
            draw = ImageDraw.Draw(cv)
        if show_l3:
            draw_rich_text(draw, 8.76, 4.14, 3.70, 0.28, "ATELIER FIELD RECORD", pt=10.2, bold=True, mono_latin=True, color=tok.accent)
            draw_rich_text(draw, 8.76, 4.48, 3.70, 1.24, str(dd.get("vista_caption") or spec.takeaway), pt=12.4, role="body", color=tok.dark_anchor, line_spacing=1.38, auto_fit=True)
            draw_color_swatches(draw, 8.80, 5.92, list(dd.get("swatches") or tok.swatches)[:3], r_in=0.12, gap_in=1.18, text_hex="#3E3A33")
        return

    # 6) moodboard_4sense -> Left Artwork + Archive Quote | Right 2x2 Frameless Cross-Hairline Grid
    if mode == "moodboard_4sense":
        lw = 4.65
        ap = get_pack_artwork(tok.pack_key, str(dd.get("artwork_slot") or "still_life"))
        if show_l1 and ap:
            paste_cover_crop(cv, ap, rx0, 0.62, lw, 4.38, radius_in=0.06, border_hex=tok.rule, border_pt=0.9)
            draw = ImageDraw.Draw(cv)
        if show_l3:
            end_y = draw_rich_text(draw, rx0 + 0.22, 5.20, lw - 0.24, 1.00, str(dd.get("quote") or spec.takeaway), pt=12.2, role="quote", color="#3E3A33", line_spacing=1.38, auto_fit=True)
            if show_l2:
                bar_end = max(5.24 + 0.34, min(6.18, end_y + 0.03))
                draw.rectangle([px(rx0), px(5.24), px(rx0 + 0.06), px(bar_end)], fill=rgba(tok.primary))
            draw_color_swatches(draw, rx0 + 0.08, 6.32, list(dd.get("swatches") or tok.swatches)[:4], r_in=0.11, gap_in=1.12, text_hex="#3E3A33")

        rx_r, rw_r = rx0 + lw + 0.42, rw - lw - 0.42
        if show_l3:
            draw_rich_text(draw, rx_r, 0.56, rw_r, 0.70, spec.title, pt=20.0, bold=True, serif=True, color=tok.dark_anchor, auto_fit=True)
        gx0, gy0, gw, gh = rx_r, 1.50, rw_r, 5.16
        cw2, ch2 = gw * 0.5, gh * 0.5
        if show_l2:
            draw.line([px(gx0 + cw2), px(gy0 + 0.12), px(gx0 + cw2), px(gy0 + gh - 0.12)], fill=rgba(tok.rule), width=2)
            draw.line([px(gx0 + 0.10), px(gy0 + ch2), px(gx0 + gw - 0.10), px(gy0 + ch2)], fill=rgba(tok.rule), width=2)
        for idx, ins in enumerate(insights[:4]):
            ci, ri = idx % 2, idx // 2
            cx, cy = gx0 + ci * cw2 + 0.20, gy0 + ri * ch2 + 0.20
            if show_l3:
                draw = draw_tag_pills(cv, cx, cy, cw2 - 0.40, [ins.highlight or f"0{idx+1}"], pt=9.8, fill_hex=tok.tint if idx % 2 == 1 else "#E6EFE9", text_hex=tok.accent if idx % 2 == 1 else tok.primary, pill_h_in=0.28)
                draw = ImageDraw.Draw(cv)
                draw_rich_text(draw, cx, cy + 0.44, cw2 - 0.40, 0.36, ins.heading, pt=13.8, bold=True, serif=True, color=tok.dark_anchor)
                draw_rich_text(draw, cx, cy + 0.88, cw2 - 0.40, ch2 - 1.12, _clean_text(ins.body), pt=12.0, color="#3E3A33", bold_color=tok.dark_anchor, line_spacing=1.38, auto_fit=True)
        return

    # 7) dual_gallery_panels & exhibition_calendar_lookbook
    if mode == "dual_gallery_panels":
        if show_l3:
            draw_rich_text(draw, rx0, 0.52, rw - 1.2, 0.54, spec.title, pt=21.0, bold=True, serif=True, color=tok.dark_anchor, auto_fit=True)
            draw_rich_text(draw, rx0, 1.08, rw, 0.30, spec.takeaway, pt=12.6, bold=True, color="#4B5563")
        lp = dd.get("left_painting") or ("cover", "PLATE A · 深山溪流")
        rp = dd.get("right_painting") or ("apotheca", "PLATE B · 琥珀药柜")
        pw2 = (rw - 0.30) * 0.5
        for pi, (pslot, pcap) in enumerate((lp, rp)):
            px_i = rx0 + pi * (pw2 + 0.30)
            ap = get_pack_artwork(tok.pack_key, pslot)
            if show_l1 and ap:
                paste_cover_crop(cv, ap, px_i, 1.54, pw2, 3.84, radius_in=0.06, border_hex=tok.rule, border_pt=1.0)
                draw = ImageDraw.Draw(cv)
            if show_l2:
                draw.rectangle([px(px_i), px(5.60), px(px_i + 0.06), px(6.62)], fill=rgba(tok.accent if pi == 1 else tok.primary))
            if show_l3:
                ins_p = insights[pi] if pi < len(insights) else None
                draw_rich_text(draw, px_i + 0.20, 5.56, pw2 - 0.24, 0.30, pcap, pt=12.2, bold=True, mono_latin=True, color=tok.primary if pi == 0 else tok.accent)
                if ins_p:
                    draw_rich_text(draw, px_i + 0.20, 5.92, pw2 - 0.24, 0.78, f"**{ins_p.heading}**：{_clean_text(ins_p.body)}", pt=11.8, color="#3E3A33", bold_color=tok.dark_anchor, line_spacing=1.34, auto_fit=True)
        return

    # exhibition_calendar_lookbook (4 Seasonal Editorial Cards + Bottom Ribbon)
    if show_l3:
        draw_rich_text(draw, rx0, 0.52, rw - 1.2, 0.54, spec.title, pt=21.0, bold=True, serif=True, color=tok.dark_anchor, auto_fit=True)
        draw_rich_text(draw, rx0, 1.08, rw, 0.30, spec.takeaway, pt=12.6, bold=True, color="#4B5563")
    cw4 = (rw - 0.54) / 4.0
    season_fills = ["#FFFCF5", "#F2EBD7", "#F5E9D6", tok.dark_anchor]
    season_tops = [tok.primary, tok.secondary, tok.accent, "#D9AA68"]
    for idx, ins in enumerate(insights[:4]):
        cx = rx0 + idx * (cw4 + 0.18)
        cy = 1.56 + (0.16 if idx % 2 == 1 else 0.0)
        ch = 3.82
        is_dark = idx == 3
        if show_l2:
            draw = draw_soft_card(cv, cx, cy, cw4, ch, fill=season_fills[idx], border=None if is_dark else tok.rule, radius_in=0.08, shadow=True, shadow_alpha=8)
            draw = ImageDraw.Draw(cv)
            draw.rectangle([px(cx), px(cy), px(cx + cw4), px(cy + 0.10)], fill=rgba(season_tops[idx]))
        if show_l3:
            draw = draw_tag_pills(cv, cx + 0.20, cy + 0.26, cw4 - 0.40, [ins.highlight or f"S0{idx+1}"], pt=9.8, fill_hex="#375A46" if is_dark else "#FFFFFF", text_hex="#E9D6A9" if is_dark else season_tops[idx], pill_h_in=0.28)
            draw = ImageDraw.Draw(cv)
            draw_rich_text(draw, cx + 0.20, cy + 0.70, cw4 - 0.40, 0.38, ins.heading, pt=14.2, bold=True, serif=True, color="#F9F4E6" if is_dark else tok.dark_anchor)
            draw_rich_text(draw, cx + 0.20, cy + 1.20, cw4 - 0.40, ch - 1.38, _clean_text(ins.body), pt=12.0, color="#DCE7DF" if is_dark else "#3E3A33", line_spacing=1.38, auto_fit=True)
    if show_l2:
        draw = draw_soft_card(cv, rx0, 5.80, rw, 0.88, fill=tok.card_soft, border=tok.rule, radius_in=0.08)
        draw = ImageDraw.Draw(cv)
    if show_l3:
        draw_rich_text(draw, rx0 + 0.32, 5.92, rw - 0.64, 0.64, str(dd.get("ribbon_text") or spec.takeaway), pt=12.8, bold=True, serif=True, color=tok.dark_anchor, align="center", valign="middle")


# ===========================================================================
# 10: 清新插画手账 · 纪实笔记风 (100% Pure Journal — Matches 10_03_window_notes)
# ===========================================================================

def render_content_10_journal(
    cv: Image.Image,
    draw: ImageDraw.ImageDraw,
    spec: SlideSpec,
    tok: Any,
    *,
    show_l1: bool,
    show_l2: bool,
    show_l3: bool,
) -> None:
    dd = _safe_dd(spec)
    insights = list(spec.insights or [])
    mode = str(dd.get("spread_mode") or "window_sticky_spread")
    rx0, y0, rw, y_bot = 0.92, 0.48, 11.82, 6.86

    # 1) window_sticky_spread -> Sky Heading + Big Taped Watercolor Right + Field Log + Overlapping Sticky Note (10_03!)
    if mode == "window_sticky_spread":
        lw = 4.18
        if show_l3:
            h2 = str(dd.get("heading_two_line") or spec.title)
            draw_rich_text(draw, rx0, 0.56, lw, 1.18, h2, pt=21.5, bold=True, role="display", color=tok.primary, line_spacing=1.18, auto_fit=True)
            draw_bullet_list(draw, rx0, 1.84, lw, 2.02, [f"**{ins.heading}**：{_clean_text(ins.body)}" for ins in insights[:3]], pt=11.8, role="body", color="#3E3A33", bold_color=tok.ink, marker_color=tok.primary, item_gap_in=0.08, line_spacing=1.34)
        ap = get_pack_artwork(tok.pack_key, str(dd.get("artwork_slot") or "window"))
        ix, iy, iw, ih = 5.36, 0.86, 7.18, 4.74
        if show_l2:
            draw = draw_soft_card(cv, ix - 0.14, iy - 0.14, iw + 0.28, ih + 0.28, fill="#FFFFFF", border="#E2D8C0", border_pt=0.9, radius_in=0.06, shadow=True, shadow_alpha=18)
            draw = ImageDraw.Draw(cv)
        if show_l1 and ap:
            paste_cover_crop(cv, ap, ix, iy, iw, ih, radius_in=0.04)
            draw = ImageDraw.Draw(cv)
        if show_l2:
            draw = draw_washi_tape(cv, ix + 0.34, iy - 0.10, 1.18, 0.28, angle_deg=-18.0, fill_hex="#DFC797", alpha=190)
            draw = draw_washi_tape(cv, ix + iw - 0.34, iy - 0.10, 1.18, 0.28, angle_deg=18.0, fill_hex="#DFC797", alpha=190)
            draw = ImageDraw.Draw(cv)
            # Corner L-bracket at bottom right
            draw.line([px(ix + iw + 0.24), px(iy + ih - 0.22), px(ix + iw + 0.24), px(iy + ih + 0.26), px(ix + iw - 0.24), px(iy + ih + 0.26)], fill=rgba(tok.primary), width=3)

        # Bottom-left compact FIELD LOG card
        lx, ly, lw_l, lh_l = 0.96, 3.98, 2.86, 2.66
        if show_l2:
            draw = draw_soft_card(cv, lx, ly, lw_l, lh_l, fill="#FFFFFF", border="#E2D8C0", border_pt=0.85, radius_in=0.08, shadow=True, shadow_alpha=12)
            draw = ImageDraw.Draw(cv)
        if show_l3:
            draw_rich_text(draw, lx + 0.16, ly + 0.14, lw_l - 0.32, 0.28, str(dd.get("log_title") or "FIELD LOG · 追踪节奏"), pt=12.2, bold=True, role="accent", color=tok.primary)
            for li, (d_tag, d_txt) in enumerate(list(dd.get("field_log") or [])[:3]):
                dy = ly + 0.50 + li * 0.54
                if show_l2:
                    r = px(0.055)
                    draw.ellipse([px(lx + 0.22) - r, px(dy + 0.12) - r, px(lx + 0.22) + r, px(dy + 0.12) + r], fill=rgba(tok.primary))
                draw_rich_text(draw, lx + 0.34, dy, 0.78, 0.28, d_tag, pt=11.4, bold=True, role="accent", color=tok.ink)
                draw_rich_text(draw, lx + 1.12, dy, lw_l - 1.24, 0.44, d_txt, pt=11.2, role="body", color="#3E3A33", line_spacing=1.28, auto_fit=True)
            draw = draw_tag_pills(cv, lx + 0.16, ly + lh_l - 0.42, lw_l - 0.32, list(dd.get("log_pills") or [])[:2], pt=9.8, role="heading", fill_hex="#E4F0FA", text_hex=tok.primary, pill_h_in=0.28)
            draw = ImageDraw.Draw(cv)

        # Overlapping ruled butterscotch sticky note at center
        sx, sy, sw_s, sh_s = 3.96, 4.32, 3.74, 2.32
        if show_l2:
            draw = draw_soft_card(cv, sx, sy, sw_s, sh_s, fill="#F3DC9B", border="#DEC27A", border_pt=0.9, radius_in=0.04, shadow=True, shadow_alpha=22)
            draw = ImageDraw.Draw(cv)
            for rl in range(3):
                ry = sy + 0.64 + rl * 0.44
                draw.line([px(sx + 0.22), px(ry), px(sx + sw_s - 0.22), px(ry)], fill=rgba("#E5CB88"), width=1)
            draw = draw_washi_tape(cv, sx + sw_s * 0.5, sy - 0.02, 1.08, 0.26, angle_deg=-2.0, fill_hex="#A8CBE3", alpha=185)
            draw = ImageDraw.Draw(cv)
        if show_l3:
            draw_rich_text(draw, sx + 0.22, sy + 0.22, sw_s - 0.44, 0.30, str(dd.get("sticky_title") or "手账批注"), pt=12.8, bold=True, role="accent", color=tok.primary)
            draw_rich_text(draw, sx + 0.22, sy + 0.62, sw_s - 0.44, 1.24, str(dd.get("sticky_body") or spec.takeaway), pt=12.0, role="body", color="#2B2620", line_spacing=1.34, auto_fit=True)
            draw_rich_text(draw, sx + 0.22, sy + sh_s - 0.34, sw_s - 0.44, 0.26, str(dd.get("sticky_badge") or "COASTAL NOTE"), pt=11.4, bold=True, role="accent", color=tok.primary, align="right")
        return

    # 2) day_itinerary_journal -> Horizontal Dotted Path with 5 Time Nodes + Bottom Taped Panorama + Structured Memo
    if mode == "day_itinerary_journal":
        if show_l3:
            draw_rich_text(draw, rx0, 0.50, rw, 0.46, spec.title, pt=19.5, bold=True, role="display", color=tok.primary, auto_fit=True)
            draw_rich_text(draw, rx0, 0.98, rw, 0.32, spec.takeaway, pt=12.4, bold=True, role="body", color="#2B3D52", auto_fit=True)
        items = list(dd.get("itinerary") or [])[:5]
        cw5 = (rw - 0.64) / max(1, len(items))
        node_y = 1.62
        if show_l2 and len(items) > 1:
            draw_dashed_line(draw, rx0 + cw5 * 0.5, node_y, rx0 + rw - cw5 * 0.5, node_y, color=tok.primary, width_pt=1.4)
        for ii, (tm, hd, bd) in enumerate(items):
            cx = rx0 + ii * (cw5 + 0.16)
            mx = cx + cw5 * 0.5
            is_hi = ii % 2 == 1
            if show_l2:
                r_n = px(0.20)
                draw.ellipse([px(mx) - r_n, px(node_y) - r_n, px(mx) + r_n, px(node_y) + r_n], fill=rgba(tok.accent if is_hi else tok.primary))
                draw = draw_soft_card(cv, cx, 1.92, cw5, 1.84, fill="#FFF7DF" if is_hi else "#FFFFFF", border="#E4D2A4" if is_hi else "#DCE6F0", radius_in=0.08, shadow=True, shadow_alpha=10)
                draw = ImageDraw.Draw(cv)
            if show_l3:
                draw_rich_text(draw, mx - 0.42, node_y - 0.15, 0.84, 0.30, tm, pt=9.8, bold=True, mono_latin=True, color="#FFFFFF", align="center", valign="middle", auto_fit=True)
                draw_rich_text(draw, cx + 0.14, 2.04, cw5 - 0.28, 0.34, hd, pt=13.0, bold=True, role="heading", color=tok.accent if is_hi else tok.primary)
                draw_rich_text(draw, cx + 0.14, 2.44, cw5 - 0.28, 1.22, bd, pt=12.0, role="body", color="#3E3A33", line_spacing=1.32, auto_fit=True)
        # Bottom wide taped painting + yellow sticky memo with structured tag rows
        ap = get_pack_artwork(tok.pack_key, str(dd.get("artwork_slot") or "cover"))
        if show_l2:
            draw = draw_soft_card(cv, rx0, 3.94, 6.76, 2.74, fill="#FFFFFF", border="#DFD5BF", radius_in=0.06, shadow=True, shadow_alpha=12)
            draw = draw_soft_card(cv, 7.96, 3.94, 4.78, 2.74, fill="#F6E1A4", border="#DEC27A", radius_in=0.04, shadow=True, shadow_alpha=16)
            draw = ImageDraw.Draw(cv)
        if show_l1 and ap:
            paste_cover_crop(cv, ap, rx0 + 0.12, 4.06, 6.52, 2.50, radius_in=0.04)
            draw = ImageDraw.Draw(cv)
        if show_l2:
            draw = draw_washi_tape(cv, rx0 + 3.38, 3.90, 1.15, 0.26, angle_deg=-3.0, fill_hex="#B8D6EC", alpha=190)
            draw = draw_washi_tape(cv, 10.35, 3.90, 1.05, 0.24, angle_deg=3.0, fill_hex="#DFC797", alpha=195)
            draw = ImageDraw.Draw(cv)
        if show_l3:
            draw_rich_text(draw, 8.20, 4.18, 4.30, 0.30, "FIELD NOTE · 手账贴士", pt=12.6, bold=True, role="accent", color=tok.primary)
            memo_txt = re.sub(r"^(?:贴心提示|手账贴士|提示)[：:]\s*", "", str(dd.get("memo") or "").strip())
            memo_rows = _extract_tag_rows(insights, limit=2)
            if memo_txt:
                memo_rows = [("手账贴士", _auto_bold_metrics(memo_txt))] + memo_rows[:1]
            if not memo_rows and spec.takeaway:
                memo_rows = [("行程要点", _auto_bold_metrics(spec.takeaway))]
            if len(memo_rows) < 2 and spec.takeaway and spec.takeaway not in memo_rows[0][1]:
                memo_rows.append(("核心结论", _auto_bold_metrics(spec.takeaway)))
            for ri, (m_tag, m_body) in enumerate(memo_rows):
                draw = draw_tag_value_row(
                    cv, draw, 8.20, 4.62 + ri * 0.98, 0.88, 4.30, 0.86,
                    m_tag, m_body,
                    tag_fill="#D9B775" if ri == 0 else tok.primary,
                    tag_text="#2B2620" if ri == 0 else "#FFFFFF",
                    body_color="#2B2620",
                    tag_pt=10.8,
                    body_pt=12.0,
                    line_spacing=1.30,
                )
        return

    # 3) postcard_gallery_4spot -> 4 Taped Watercolor Polaroid Postcards
    if mode == "postcard_gallery_4spot":
        if show_l3:
            draw_rich_text(draw, rx0, 0.50, 8.70, 0.46, spec.title, pt=19.5, bold=True, role="display", color=tok.primary, auto_fit=True)
            draw_rich_text(draw, rx0, 0.98, rw, 0.32, spec.takeaway, pt=12.4, role="body", color="#3E3A33", auto_fit=True)
            draw = draw_tag_pills(cv, 9.25, 0.52, 3.50, list(dd.get("tags") or [])[:2], pt=10.0, role="heading", fill_hex="#E2F0FA", text_hex=tok.primary, pill_h_in=0.30)
            draw = ImageDraw.Draw(cv)
        posts = list(dd.get("postcards") or [])[:4]
        pw4 = (rw - 0.54) / 4.0
        for pi, (pslot, ptitle, pdesc, pbadge) in enumerate(posts):
            px_i = rx0 + pi * (pw4 + 0.18)
            py_i = 1.48 + (0.12 if pi % 2 == 1 else 0.0)
            ph_i = 5.14
            ap = get_pack_artwork(tok.pack_key, pslot)
            if show_l2:
                draw = draw_soft_card(cv, px_i, py_i, pw4, ph_i, fill="#FFFFFF", border="#E2D6BA", border_pt=0.9, radius_in=0.06, shadow=True, shadow_alpha=14)
                draw = ImageDraw.Draw(cv)
            if show_l1 and ap:
                paste_cover_crop(cv, ap, px_i + 0.14, py_i + 0.16, pw4 - 0.28, 2.90, radius_in=0.04)
                draw = ImageDraw.Draw(cv)
            if show_l2:
                draw = draw_washi_tape(cv, px_i + pw4 * 0.5, py_i - 0.04, 0.96, 0.24, angle_deg=-4.0 if pi % 2 == 0 else 4.0, fill_hex="#B8D6EC" if pi % 2 == 0 else "#DFC797", alpha=190)
                draw = ImageDraw.Draw(cv)
            if show_l3:
                draw = draw_tag_pills(cv, px_i + 0.14, py_i + 3.18, pw4 - 0.28, [pbadge], pt=10.2, role="accent", fill_hex="#FFF4D9" if pi % 2 == 1 else "#E2F0FA", text_hex=tok.accent if pi % 2 == 1 else tok.primary, pill_h_in=0.28)
                draw = ImageDraw.Draw(cv)
                draw_rich_text(draw, px_i + 0.14, py_i + 3.54, pw4 - 0.28, 0.34, ptitle, pt=13.0, bold=True, role="heading", color=tok.ink)
                draw_rich_text(draw, px_i + 0.14, py_i + 3.92, pw4 - 0.28, 1.08, pdesc, pt=11.6, role="body", color="#3E3A33", line_spacing=1.32, auto_fit=True)
        return

    # 4) four_seasons_notes -> 2x2 Pastel Seasonal Notes Grid + Right Taped Watercolor & Sticky Note
    if mode == "four_seasons_notes":
        if show_l3:
            draw_rich_text(draw, rx0, 0.50, rw, 0.46, spec.title, pt=19.5, bold=True, role="display", color=tok.primary, auto_fit=True)
            draw_rich_text(draw, rx0, 0.98, rw, 0.32, spec.takeaway, pt=12.4, role="body", color="#3E3A33", auto_fit=True)
        lw = 7.05
        cw2, ch2 = (lw - 0.20) * 0.5, 2.52
        for si, (st_t, st_b, st_bg, st_fg) in enumerate(list(dd.get("seasons") or [])[:4]):
            ci, ri = si % 2, si // 2
            cx, cy = rx0 + ci * (cw2 + 0.20), 1.48 + ri * (ch2 + 0.18)
            if show_l2:
                draw = draw_soft_card(cv, cx, cy, cw2, ch2, fill=st_bg, border="#DFD2B6", radius_in=0.08, shadow=True, shadow_alpha=10)
                draw = draw_washi_tape(cv, cx + cw2 - 0.55, cy + 0.04, 0.78, 0.20, angle_deg=12.0, fill_hex="#DFC797", alpha=170)
                draw = ImageDraw.Draw(cv)
            if show_l3:
                draw_rich_text(draw, cx + 0.20, cy + 0.22, cw2 - 0.40, 0.36, st_t, pt=14.0, bold=True, role="heading", color=st_fg)
                draw_rich_text(draw, cx + 0.20, cy + 0.66, cw2 - 0.40, ch2 - 0.80, st_b, pt=12.2, role="body", color="#3E3A33", line_spacing=1.34, auto_fit=True)
        rx_r, rw_r = rx0 + lw + 0.26, rw - lw - 0.26
        ap = get_pack_artwork(tok.pack_key, str(dd.get("artwork_slot") or "window"))
        if show_l2:
            draw = draw_soft_card(cv, rx_r, 1.48, rw_r, 3.58, fill="#FFFFFF", border="#DFD2B6", radius_in=0.06, shadow=True, shadow_alpha=14)
            draw = draw_soft_card(cv, rx_r, 5.22, rw_r, 1.46, fill="#F6E1A4", border="#DEC27A", radius_in=0.04, shadow=True, shadow_alpha=16)
            draw = ImageDraw.Draw(cv)
        if show_l1 and ap:
            paste_cover_crop(cv, ap, rx_r + 0.12, 1.60, rw_r - 0.24, 3.34, radius_in=0.04)
            draw = ImageDraw.Draw(cv)
        if show_l2:
            draw = draw_washi_tape(cv, rx_r + rw_r * 0.5, 1.44, 1.02, 0.24, angle_deg=-3.0, fill_hex="#B8D6EC", alpha=190)
            draw = draw_washi_tape(cv, rx_r + rw_r * 0.5, 5.18, 0.96, 0.22, angle_deg=2.0, fill_hex="#B8D6EC", alpha=185)
            draw = ImageDraw.Draw(cv)
        if show_l3:
            draw_rich_text(draw, rx_r + 0.20, 5.38, rw_r - 0.40, 1.16, str(dd.get("sticky_note") or spec.takeaway), pt=12.0, bold=False, color="#2B2620", line_spacing=1.34, valign="middle", auto_fit=True)
        return

    # 5) gear_collage_spread -> Left Taped Sketchbook Polaroid + Right 5 Compact Ruled Kit Strips
    if mode == "gear_collage_spread":
        ap = get_pack_artwork(tok.pack_key, str(dd.get("artwork_slot") or "sketchbook"))
        lw = 5.18
        if show_l2:
            draw = draw_soft_card(cv, rx0, 0.68, lw, 6.00, fill="#FFFFFF", border="#DFD2B6", radius_in=0.08, shadow=True, shadow_alpha=14)
            draw = ImageDraw.Draw(cv)
        if show_l1 and ap:
            paste_cover_crop(cv, ap, rx0 + 0.16, 0.84, lw - 0.32, 4.98, radius_in=0.04)
            draw = ImageDraw.Draw(cv)
        if show_l2:
            draw = draw_washi_tape(cv, rx0 + 0.45, 0.64, 1.05, 0.26, angle_deg=-15.0, fill_hex="#B8D6EC", alpha=190)
            draw = draw_washi_tape(cv, rx0 + lw - 0.45, 0.64, 1.05, 0.26, angle_deg=15.0, fill_hex="#DFC797", alpha=190)
            draw = ImageDraw.Draw(cv)
        if show_l3:
            kit_cap = str(dd.get("photo_caption") or f"{getattr(spec, 'kicker', '') or 'FIELD KIT'} · 实景手账切片")
            draw_rich_text(draw, rx0 + 0.18, 5.96, lw - 0.36, 0.56, kit_cap, pt=11.6, bold=True, role="accent", color=tok.primary, align="center", valign="middle", auto_fit=True)
            rx_r, rw_r = rx0 + lw + 0.34, rw - lw - 0.34
            draw_rich_text(draw, rx_r, 0.56, rw_r, 0.48, spec.title, pt=19.5, bold=True, role="display", color=tok.primary, auto_fit=True)
            draw_rich_text(draw, rx_r, 1.08, rw_r, 0.34, spec.takeaway, pt=12.0, role="body", color="#3E3A33", auto_fit=True)
        items = list(dd.get("gear_items") or [])[:5]
        for gi, (gh, gb) in enumerate(items):
            gy = 1.56 + gi * 1.04
            if show_l2:
                draw = draw_soft_card(cv, rx0 + lw + 0.34, gy, rw - lw - 0.34, 0.94, fill="#FFF6DC" if gi % 2 == 1 else "#FFFFFF", border="#E2D4B4", radius_in=0.08, shadow=True, shadow_alpha=8)
                draw = ImageDraw.Draw(cv)
                r_c = px(0.16)
                draw.ellipse([px(rx0 + lw + 0.64) - r_c, px(gy + 0.47) - r_c, px(rx0 + lw + 0.64) + r_c, px(gy + 0.47) + r_c], fill=rgba(tok.accent if gi % 2 == 1 else tok.primary))
            if show_l3:
                draw_rich_text(draw, rx0 + lw + 0.48, gy + 0.30, 0.32, 0.34, f"{gi+1}", pt=11.2, bold=True, color="#FFFFFF", align="center", valign="middle", auto_fit=False)
                draw_rich_text(draw, rx0 + lw + 0.94, gy + 0.12, rw - lw - 1.08, 0.30, gh, pt=12.8, bold=True, role="heading", color=tok.ink)
                draw_rich_text(draw, rx0 + lw + 0.94, gy + 0.46, rw - lw - 1.08, 0.40, gb, pt=11.8, role="body", color="#3E3A33", line_spacing=1.24, auto_fit=True)
        return

    # 6) coastal_pyramid_pledge -> REAL 3-Tier Centered Stepped Trapezoid Pyramid + 3 Taped Ribbon Badges
    if mode == "coastal_pyramid_pledge":
        if show_l3:
            draw_rich_text(draw, rx0, 0.50, rw, 0.46, spec.title, pt=19.5, bold=True, role="display", color=tok.primary, auto_fit=True)
            draw_rich_text(draw, rx0, 0.98, rw, 0.32, spec.takeaway, pt=12.4, role="body", color="#3E3A33", auto_fit=True)
        cx_p = rx0 + rw * 0.5
        tiers = list(dd.get("pledge_tiers") or [])[:3]
        geom = [(1.48, 2.90, 5.20, 1.18), (2.74, 5.40, 8.00, 1.20), (4.02, 8.20, 10.90, 1.20)]
        for ti, (th, tb, tbg, tfg) in enumerate(tiers):
            ty, tw_top, tw_bot, th_i = geom[ti]
            mid_w = (tw_top * 0.42 + tw_bot * 0.58) * 0.86
            if show_l2:
                draw_trapezoid_tier(draw, cx_p, ty, tw_top, tw_bot, th_i, tbg, border_hex="#D6C7A3", border_pt=1.2)
            if show_l3:
                draw_rich_text(draw, cx_p - tw_top * 0.46, ty + 0.12, tw_top * 0.92, 0.30, th, pt=11.4, bold=True, color=tfg, align="center", auto_fit=True)
                draw_rich_text(draw, cx_p - mid_w * 0.5, ty + 0.44, mid_w, th_i - 0.50, tb, pt=11.6, bold=True, color=tfg, align="center", valign="middle", line_spacing=1.24, auto_fit=True)
        bdgs = list(dd.get("badges") or [])[:3]
        bw3 = (rw - 0.40) / max(1, len(bdgs))
        for bi, bt in enumerate(bdgs):
            bx = rx0 + bi * (bw3 + 0.20)
            if show_l2:
                draw = draw_soft_card(cv, bx, 5.46, bw3, 1.20, fill="#FFF6DB" if bi == 1 else "#FFFFFF", border="#DEC27A" if bi == 1 else "#DCE6F0", radius_in=0.06, shadow=True, shadow_alpha=10)
                draw = draw_washi_tape(cv, bx + bw3 * 0.5, 5.42, 0.96, 0.22, angle_deg=-3.0 if bi % 2 == 0 else 3.0, fill_hex="#B8D6EC", alpha=185)
                draw = ImageDraw.Draw(cv)
            if show_l3:
                draw_rich_text(draw, bx + 0.18, 5.66, bw3 - 0.36, 0.82, bt, pt=13.0, bold=True, role="heading", color=tok.primary, align="center", valign="middle", auto_fit=True)
        return

    # 7) journal_two_ways / memo_pairs_and_checklist / next_trip_checklist
    if mode == "journal_two_ways":
        if show_l3:
            draw_rich_text(draw, rx0, 0.50, rw, 0.46, spec.title, pt=19.5, bold=True, role="display", color=tok.primary, auto_fit=True)
            draw_rich_text(draw, rx0, 0.98, rw, 0.32, spec.takeaway, pt=12.4, role="body", color="#3E3A33", auto_fit=True)
        col_w = (rw - 0.32) * 0.5
        lh = str(dd.get("left_head") or (insights[0].heading if insights else "方案 A"))
        rh = str(dd.get("right_head") or (insights[2].heading if len(insights) > 2 else "方案 B"))
        for ci, (hdr_t, pts, bg_c, sub_bg, acc_c, tape_c) in enumerate([
            (lh, insights[:2], "#FFFFFF", "#F8FBFE", tok.primary, "#B8D6EC"),
            (rh, insights[2:4], "#FFF6DB", "#FFFDF7", tok.accent, "#DFC797"),
        ]):
            cx = rx0 + ci * (col_w + 0.32)
            if show_l2:
                draw = draw_soft_card(cv, cx, 1.50, col_w, 4.44, fill=bg_c, border="#DFD2B6", radius_in=0.08, shadow=True, shadow_alpha=12)
                draw = draw_washi_tape(cv, cx + col_w * 0.5, 1.46, 1.25, 0.26, angle_deg=-2.0 if ci == 0 else 2.0, fill_hex=tape_c, alpha=190)
                draw = ImageDraw.Draw(cv)
            if show_l3:
                draw_rich_text(draw, cx + 0.26, 1.76, col_w - 0.52, 0.38, hdr_t, pt=15.0, bold=True, role="display", color=acc_c)
            for ri, ins in enumerate(pts):
                ry = 2.24 + ri * 1.76
                if show_l2:
                    draw = draw_soft_card(cv, cx + 0.24, ry, col_w - 0.48, 1.60, fill=sub_bg, border="#E6DAC0", radius_in=0.06, shadow=False)
                    draw = ImageDraw.Draw(cv)
                    draw.rectangle([px(cx + 0.24), px(ry + 0.14), px(cx + 0.24 + 0.055), px(ry + 1.46)], fill=rgba(acc_c))
                if show_l3:
                    draw_rich_text(draw, cx + 0.40, ry + 0.14, col_w - 0.78, 0.34, ins.heading, pt=13.2, bold=True, role="heading", color=tok.ink)
                    draw_rich_text(draw, cx + 0.40, ry + 0.52, col_w - 0.78, 0.98, _clean_text(ins.body), pt=12.0, role="body", color="#3E3A33", bold_color=tok.primary, line_spacing=1.34, auto_fit=True)
        if show_l2 or show_l3:
            draw = draw_conclusion_strip(
                cv, draw, rx0, 6.10, rw, 0.60,
                str(dd.get("conclusion_badge") or "手账小结"),
                spec.takeaway,
                badge_fill=tok.primary,
                bar_fill="#FFF7DF",
                bar_border="#DFD2B6",
                text_color="#1A2736",
                badge_pt=12.0,
                text_pt=12.8,
            )
        return

    if mode == "next_trip_checklist":
        if show_l3:
            draw_rich_text(draw, rx0, 0.50, rw, 0.46, spec.title, pt=19.5, bold=True, role="display", color=tok.primary, auto_fit=True)
            draw_rich_text(draw, rx0, 0.98, rw, 0.32, spec.takeaway, pt=12.4, role="body", color="#3E3A33", auto_fit=True)
        items = list(dd.get("checklist") or [])[:6]
        lw = 7.75
        cw2, ch2 = (lw - 0.18) * 0.5, 1.62
        for idx, (ch_h, ch_b) in enumerate(items):
            ci, ri = idx % 2, idx // 2
            cx, cy = rx0 + ci * (cw2 + 0.18), 1.48 + ri * (ch2 + 0.14)
            if show_l2:
                draw = draw_soft_card(cv, cx, cy, cw2, ch2, fill="#FFF6DB" if idx % 3 == 1 else "#FFFFFF", border="#DFD2B6", radius_in=0.08, shadow=True, shadow_alpha=8)
                draw = ImageDraw.Draw(cv)
            if show_l3:
                draw_rich_text(draw, cx + 0.16, cy + 0.14, cw2 - 0.32, 0.34, ch_h, pt=12.8, bold=True, color=tok.primary if idx % 2 == 0 else tok.accent)
                draw_rich_text(draw, cx + 0.16, cy + 0.54, cw2 - 0.32, ch2 - 0.64, ch_b, pt=11.8, color="#3E3A33", line_spacing=1.32, auto_fit=True)
        ap = get_pack_artwork(tok.pack_key, str(dd.get("artwork_slot") or "sketchbook"))
        rx_r, rw_r = rx0 + lw + 0.24, rw - lw - 0.24
        if show_l2:
            draw = draw_soft_card(cv, rx_r, 1.48, rw_r, 5.14, fill="#FFFFFF", border="#DFD2B6", radius_in=0.06, shadow=True, shadow_alpha=14)
            draw = ImageDraw.Draw(cv)
        if show_l1 and ap:
            paste_cover_crop(cv, ap, rx_r + 0.14, 1.66, rw_r - 0.28, 3.92, radius_in=0.04)
            draw = ImageDraw.Draw(cv)
        if show_l2:
            draw = draw_washi_tape(cv, rx_r + rw_r * 0.5, 1.44, 1.05, 0.24, angle_deg=-3.0, fill_hex="#B8D6EC", alpha=190)
            draw = ImageDraw.Draw(cv)
        if show_l3:
            cap_nt = str(dd.get("photo_caption") or f"{getattr(spec, 'kicker', '') or '待盖纪念邮戳'} · 手账留白")
            draw_rich_text(draw, rx_r + 0.16, 5.74, rw_r - 0.32, 0.72, cap_nt, pt=11.8, bold=True, role="accent", color=tok.primary, align="center", valign="middle", auto_fit=True)
        return

    # memo_pairs_and_checklist -> Left 3 Paired Reminder Cards + Right Taped Polaroid
    if show_l3:
        draw_rich_text(draw, rx0, 0.50, rw, 0.46, spec.title, pt=19.5, bold=True, color=tok.primary, auto_fit=True)
        draw_rich_text(draw, rx0, 0.98, rw, 0.32, spec.takeaway, pt=12.2, color="#3E3A33", auto_fit=True)
    pairs = list(dd.get("pairs") or [])[:3]
    lw = 8.02
    for pi, p in enumerate(pairs):
        py = 1.50 + pi * 1.74
        if show_l2:
            draw = draw_soft_card(cv, rx0, py, 3.66, 1.56, fill="#FFFFFF", border="#DCE6F0", radius_in=0.08, shadow=True, shadow_alpha=8)
            draw = draw_soft_card(cv, rx0 + 4.02, py, 4.00, 1.56, fill="#FFF6DC", border="#DEC27A", radius_in=0.06, shadow=True, shadow_alpha=10)
            draw = ImageDraw.Draw(cv)
            draw_arrow_connector(draw, rx0 + 3.70, py + 0.78, rx0 + 3.98, py + 0.78, color=tok.primary, width_pt=1.2)
            draw = draw_washi_tape(cv, rx0 + 6.02, py - 0.04, 0.88, 0.20, angle_deg=3.0 if pi % 2 == 0 else -3.0, fill_hex="#B8D6EC", alpha=185)
            draw = ImageDraw.Draw(cv)
        if show_l3:
            draw_rich_text(draw, rx0 + 0.16, py + 0.14, 3.34, 0.32, str(p[0]), pt=12.6, bold=True, color=tok.primary)
            draw_rich_text(draw, rx0 + 0.16, py + 0.50, 3.34, 0.96, str(p[1]), pt=11.6, color="#3E3A33", line_spacing=1.28, auto_fit=True)
            draw = draw_tag_pills(cv, rx0 + 4.16, py + 0.14, 3.66, [str(p[2])], pt=10.0, fill_hex="#FFFFFF", text_hex=tok.accent, pill_h_in=0.28)
            draw = ImageDraw.Draw(cv)
            draw_rich_text(draw, rx0 + 4.16, py + 0.48, 3.68, 0.98, str(p[3]), pt=11.6, color="#3E3A33", line_spacing=1.28, auto_fit=True)
    ap = get_pack_artwork(tok.pack_key, str(dd.get("artwork_slot") or "window"))
    rx_r, rw_r = rx0 + lw + 0.26, rw - lw - 0.26
    if show_l2:
        draw = draw_soft_card(cv, rx_r, 1.50, rw_r, 5.12, fill="#FFFFFF", border="#DFD2B6", radius_in=0.06, shadow=True, shadow_alpha=14)
        draw = ImageDraw.Draw(cv)
    if show_l1 and ap:
        paste_cover_crop(cv, ap, rx_r + 0.14, 1.68, rw_r - 0.28, 3.92, radius_in=0.04)
        draw = ImageDraw.Draw(cv)
    if show_l2:
        draw = draw_washi_tape(cv, rx_r + rw_r * 0.5, 1.46, 1.02, 0.24, angle_deg=-4.0, fill_hex="#DFC797", alpha=190)
        draw = ImageDraw.Draw(cv)
    if show_l3:
        cap_mp = str(dd.get("photo_caption") or f"{getattr(spec, 'kicker', '') or 'FIELD ARCHIVE'} · 实景留存")
        draw_rich_text(draw, rx_r + 0.16, 5.76, rw_r - 0.32, 0.72, cap_mp, pt=11.8, bold=True, role="accent", color=tok.primary, align="center", valign="middle", auto_fit=True)
