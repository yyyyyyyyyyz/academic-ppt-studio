"""1:1 Native Editable python-pptx Content Builders for V8.2 Suites (Packs 06 / 07 / 08 / 10)."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from lxml import etree
from PIL import Image
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

from ..assets.artwork_registry import get_pack_artwork
from ..schemas.deck_spec import LayoutId, SlideSpec, TableData
from .academic_extras import apply_three_line_table_borders, detect_best_cell_indices
from .v5_layouts import _rgb, add_box_text, add_line, add_rect, add_rounded_box
from .xml_utils import configure_zero_fill_textbox, populate_paragraph


def _clean_text(raw: str) -> str:
    return "；".join(p.strip() for p in (raw or "").split("|") if p.strip())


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


def _crop_frac(focus: str) -> Tuple[float, float, float, float]:
    f = (focus or "center").lower()
    if f == "left":
        return (0.0, 0.0, 0.56, 1.0)
    if f == "right":
        return (0.44, 0.0, 1.0, 1.0)
    if f == "top":
        return (0.0, 0.0, 1.0, 0.65)
    return (0.0, 0.0, 1.0, 1.0)


def _set_shape_alpha(shape, fill_hex: str, alpha_val: int = 84000) -> None:
    shape.fill.solid()
    shape.fill.fore_color.rgb = _rgb(fill_hex)
    sp_pr = shape._element.spPr
    sf = sp_pr.find(qn("a:solidFill"))
    if sf is None:
        return
    srgb = sf.find(qn("a:srgbClr"))
    if srgb is None:
        return
    for old in srgb.findall(qn("a:alpha")):
        srgb.remove(old)
    etree.SubElement(srgb, qn("a:alpha"), val=str(int(alpha_val)))


def _add_card(
    slide,
    tok: Any,
    x: float,
    y: float,
    w: float,
    h: float,
    *,
    fill: Optional[str] = None,
    border: Optional[str] = None,
    radius: float = 0.08,
    name: str = "L2_v8_card",
) -> None:
    col = fill or tok.card
    b_col = border if border is not None else tok.rule
    if tok.theme == "glassmorphism" and col.upper() == "#FFFFFF":
        shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        if radius > 0:
            shp.adjustments[0] = min(0.5, max(0.02, radius))
        _set_shape_alpha(shp, "#FFFFFF", alpha_val=84000)
        shp.line.color.rgb = _rgb("#FFFFFF")
        shp.line.width = Pt(1.0)
        shp.name = name
    else:
        add_rounded_box(slide, x, y, w, h, fill_hex=col, border_hex=b_col, border_pt=0.8 if b_col else 0.0, radius=radius, name=name)


def _add_pic_fit(slide, img_path: Path, x: float, y: float, w: float, h: float, *, name: str = "L1_v8_fig") -> None:
    if not img_path.is_file() or w <= 0.05 or h <= 0.05:
        return
    with Image.open(img_path) as im:
        iw, ih = im.size
    ar = iw / max(1, ih)
    if (w / h) >= ar:
        dh = h
        dw = h * ar
    else:
        dw = w
        dh = w / ar
    slide_area = 13.333 * 7.5
    if (dw * dh) / slide_area > 0.78:
        sc = (0.78 * slide_area / (dw * dh)) ** 0.5
        dw *= sc
        dh *= sc
    pic = slide.shapes.add_picture(str(img_path), Inches(x + 0.5 * (w - dw)), Inches(y + 0.5 * (h - dh)), width=Inches(dw), height=Inches(dh))
    pic.name = name


def _add_cropped_pic(
    slide,
    img_path: Path,
    x: float,
    y: float,
    w: float,
    h: float,
    *,
    crop_box_frac: Tuple[float, float, float, float] = (0.0, 0.0, 1.0, 1.0),
    name: str = "L1_v8_art",
) -> None:
    if not img_path.is_file() or w <= 0.05 or h <= 0.05:
        return
    with Image.open(img_path) as im:
        src = im.convert("RGB")
        sw, sh = src.size
        fx0, fy0, fx1, fy1 = crop_box_frac
        cx0, cy0 = max(0, int(sw * fx0)), max(0, int(sh * fy0))
        cx1, cy1 = max(cx0 + 4, int(sw * fx1)), max(cy0 + 4, int(sh * fy1))
        src = src.crop((cx0, cy0, cx1, cy1))
        cw, ch = src.size
        src_ar = cw / max(1, ch)
        dst_ar = w / max(0.01, h)
        if src_ar > dst_ar:
            nw = max(4, int(ch * dst_ar))
            off = max(0, (cw - nw) // 2)
            src = src.crop((off, 0, off + nw, ch))
        elif src_ar < dst_ar:
            nh = max(4, int(cw / dst_ar))
            off = max(0, (ch - nh) // 2)
            src = src.crop((0, off, cw, off + nh))
        buf = io.BytesIO()
        src.save(buf, format="PNG")
        buf.seek(0)
        pic = slide.shapes.add_picture(buf, Inches(x), Inches(y), width=Inches(w), height=Inches(h))
        pic.name = name


def _add_washi(slide, cx: float, cy: float, w: float, h: float, hex_col: str, rot_deg: float = -4.0, name: str = "L2_washi") -> None:
    tp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(cx - w * 0.5), Inches(cy - h * 0.5), Inches(w), Inches(h))
    _set_shape_alpha(tp, hex_col, alpha_val=76000)
    tp.line.fill.background()
    tp.rotation = rot_deg
    tp.name = name


def _add_swatches(slide, x: float, y: float, swatches, *, gap: float = 1.0, name_pref: str = "sw", ea_f: str = "Noto Sans SC", lat_f: str = "Inter") -> None:
    for idx, (col_hex, lbl) in enumerate(swatches[:4]):
        cx = x + idx * gap
        ov = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(cx), Inches(y), Inches(0.24), Inches(0.24))
        ov.fill.solid()
        ov.fill.fore_color.rgb = _rgb(col_hex)
        ov.line.color.rgb = _rgb("#CFC5B0")
        ov.line.width = Pt(0.75)
        ov.name = f"L2_{name_pref}_{idx}"
        add_box_text(slide, max(0.0, cx - 0.30), y + 0.27, 0.84, 0.22, lbl, size_pt=8.5, bold=True, color_hex="#5F5B50", align=PP_ALIGN.CENTER, name=f"L3_meta_sw_{idx}", ea_font=ea_f, latin_font=lat_f)


def _add_trapezoid(slide, cx: float, y: float, bot_w: float, h: float, fill_hex: str, border_hex: Optional[str] = None, name: str = "L2_trap") -> None:
    shp = slide.shapes.add_shape(MSO_SHAPE.TRAPEZOID, Inches(cx - bot_w * 0.5), Inches(y), Inches(bot_w), Inches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = _rgb(fill_hex)
    if border_hex:
        shp.line.color.rgb = _rgb(border_hex)
        shp.line.width = Pt(1.2)
    else:
        shp.line.fill.background()
    shp.name = name


def _add_table(slide, td: TableData, x: float, y: float, w: float, h: float, tok: Any, ea_f: str, head_ea: str, mono_f: str) -> None:
    if not td.headers or not td.rows:
        return
    rows_n = 1 + min(6, len(td.rows))
    cols_n = len(td.headers)
    shp = slide.shapes.add_table(rows_n, cols_n, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.name = "L1_v8_table"
    tbl = shp.table
    best = detect_best_cell_indices(td.headers, td.rows[:6], best_mode=td.best_mode) if td.highlight_best else set()
    for ci, hd in enumerate(td.headers):
        cell = tbl.cell(0, ci)
        cell.fill.solid()
        cell.fill.fore_color.rgb = _rgb(tok.card_soft)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf = cell.text_frame
        tf.word_wrap = True
        populate_paragraph(tf.paragraphs[0], str(hd), size_pt=9.5, bold=True, color_hex=tok.primary, align=PP_ALIGN.LEFT if ci == 0 else PP_ALIGN.RIGHT, ea_font=head_ea, latin_font=mono_f)
    for ri, row in enumerate(td.rows[:6], start=1):
        for ci in range(cols_n):
            cell = tbl.cell(ri, ci)
            cell.fill.solid()
            cell.fill.fore_color.rgb = _rgb("#FFFFFF")
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            is_best = (ri - 1, ci) in best or ci == cols_n - 1
            tf = cell.text_frame
            tf.word_wrap = True
            populate_paragraph(tf.paragraphs[0], str(row[ci]) if ci < len(row) else "", size_pt=9.2, bold=(ci == 0 or is_best), color_hex=tok.accent if is_best and tok.theme == "morandi_editorial" else (tok.primary if is_best else tok.ink), align=PP_ALIGN.LEFT if ci == 0 else PP_ALIGN.RIGHT, ea_font=ea_f, latin_font=mono_f)
    apply_three_line_table_borders(tbl, line_hex=tok.primary)


def _add_prog_row(slide, x: float, y: float, w: float, lbl: str, val: str, frac: float, bar_c: str, tok: Any, name_p: str, ea_f: str, mono_f: str) -> None:
    add_box_text(slide, x, y, w * 0.62, 0.24, lbl, size_pt=9.0, bold=True, color_hex=tok.ink, name=f"L3_meta_{name_p}_l", ea_font=ea_f, latin_font=mono_f)
    add_box_text(slide, x + w * 0.62, y, w * 0.38, 0.24, val, size_pt=9.0, bold=True, color_hex=bar_c, align=PP_ALIGN.RIGHT, name=f"L3_meta_{name_p}_v", ea_font=ea_f, latin_font=mono_f)
    add_rounded_box(slide, x, y + 0.26, w, 0.12, fill_hex="#DCE6F5", border_hex=None, radius=0.5, name=f"L2_{name_p}_tk")
    add_rounded_box(slide, x, y + 0.26, max(0.16, w * min(1.0, max(0.05, frac))), 0.12, fill_hex=bar_c, border_hex=None, radius=0.5, name=f"L2_{name_p}_br")


# ===========================================================================
# 06: Glassmorphism Keynote Builder
# ===========================================================================

def build_content_06_keynote(slide, spec: SlideSpec, tok: Any, *, ea_f: str, head_ea: str, lat_f: str, mono_f: str, head_lat: Optional[str] = None) -> None:
    _hl = head_lat or lat_f
    dd = _safe_dd(spec)
    assets = _fig_assets(spec)
    insights = list(spec.insights or [])
    kpis = list(spec.kpis or [])
    art_slot = str(dd.get("artwork_slot") or "").strip()
    art_p = get_pack_artwork(tok.pack_key, art_slot) if art_slot else None
    rx0, y0, rw, y_bot = 0.56, 1.66, 12.21, 6.88
    bh = y_bot - y0
    lid = spec.layout_id

    if lid == LayoutId.bento_mosaic_grid:
        lw, r_w = 7.08, 4.89
        rx_r = rx0 + lw + 0.24
        cw, ch = (lw - 0.18) * 0.5, 1.82
        for idx, ins in enumerate(insights[:4]):
            ci, ri = idx % 2, idx // 2
            cx, cy = rx0 + ci * (cw + 0.18), y0 + ri * (ch + 0.16)
            _add_card(slide, tok, cx, cy, cw, ch, radius=0.14, name=f"L2_k06_c_{idx}")
            add_box_text(slide, cx + 0.18, cy + 0.14, cw - 1.25, 0.30, ins.heading, size_pt=11.5, bold=True, color_hex=tok.primary, name=f"L3_k06_h_{idx}", ea_font=head_ea, latin_font=lat_f)
            if ins.highlight:
                add_rounded_box(slide, cx + cw - 1.05, cy + 0.14, 0.90, 0.25, fill_hex=tok.tint, border_hex=None, radius=0.45, name=f"L2_k06_p_{idx}")
                add_box_text(slide, cx + cw - 1.03, cy + 0.14, 0.86, 0.25, ins.highlight, size_pt=8.5, bold=True, color_hex=tok.primary, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_badge_k06_{idx}", ea_font=ea_f, latin_font=mono_f)
            add_box_text(slide, cx + 0.18, cy + 0.54, cw - 0.36, ch - 0.66, _clean_text(ins.body), size_pt=9.5, color_hex=tok.ink, name=f"L3_k06_b_{idx}", ea_font=ea_f, latin_font=lat_f)
        tel_y, tel_h = y0 + 2 * (ch + 0.16), y_bot - (y0 + 2 * (ch + 0.16))
        _add_card(slide, tok, rx0, tel_y, lw, tel_h, radius=0.14, name="L2_k06_tel")
        tels = list(dd.get("telemetry") or [("首帧状态同步延迟", "38 ms (P95)", 0.92), ("CRDT 增量压缩比", "96.8%", 0.96)])[:2]
        tw = (lw - 0.56) * 0.5
        for ti, t in enumerate(tels):
            _add_prog_row(slide, rx0 + 0.20 + ti * (tw + 0.20), tel_y + 0.28, tw, t[0], t[1], float(t[2]), tok.primary, tok, f"tel_{ti}", ea_f, mono_f)
        top_rh = 2.38
        if art_p:
            _add_card(slide, tok, rx_r, y0, r_w, top_rh, radius=0.14, name="L2_k06_art")
            _add_pic_fit(slide, art_p, rx_r + 0.16, y0 + 0.10, r_w - 0.32, top_rh - 0.20, name="L1_k06_wafer")
        fig_y = y0 + top_rh + 0.18
        if assets:
            _add_card(slide, tok, rx_r, fig_y, r_w, y_bot - fig_y, radius=0.14, name="L2_k06_fig")
            _add_pic_fit(slide, Path(assets[0][0]), rx_r + 0.10, fig_y + 0.08, r_w - 0.20, y_bot - fig_y - 0.42, name="L1_k06_fig")
            add_box_text(slide, rx_r + 0.14, y_bot - 0.30, r_w - 0.28, 0.24, assets[0][1] or "连续工作流指数", size_pt=8.5, bold=True, color_hex=tok.primary, name="L3_meta_cap06", ea_font=ea_f, latin_font=mono_f)
        return

    if lid == LayoutId.pdf_butterfly_vs:
        kw, kh = (rw - 0.40) / 3.0, 1.78
        for ki, (kl, kv, ks) in enumerate([
            ("跨端首帧恢复时延", "38 ms", "较传统云拉取提速 14.2 倍"),
            ("网络数据包冗余度", "-64%", "增量 DAG 压缩消除全量重写"),
            ("近场局域信道带宽", "240 MB/s", "CRDT 数学保证最终一致"),
        ]):
            kx = rx0 + ki * (kw + 0.20)
            _add_card(slide, tok, kx, y0, kw, kh, radius=0.14, name=f"L2_k06_h_{ki}")
            add_box_text(slide, kx + 0.20, y0 + 0.16, kw - 0.40, 0.24, kl, size_pt=9.2, color_hex=tok.muted, name=f"L3_meta_hl_{ki}", ea_font=ea_f, latin_font=lat_f)
            add_box_text(slide, kx + 0.20, y0 + 0.48, kw - 0.40, 0.56, kv, size_pt=24.0, bold=True, color_hex=tok.primary, name=f"L3_k06_hv_{ki}", ea_font=ea_f, latin_font=mono_f)
            add_box_text(slide, kx + 0.20, y0 + 1.22, kw - 0.40, 0.30, ks, size_pt=9.0, color_hex=tok.ink, name=f"L3_k06_hs_{ki}", ea_font=ea_f, latin_font=lat_f)
        cy, ch = y0 + kh + 0.20, y_bot - (y0 + kh + 0.20)
        col_w = (rw - 0.24) * 0.5
        for ci, (hdr_t, bar_c, pts, b_data) in enumerate([
            ("传统中心化云同步瓶颈", "#64748B", insights[:2], [("端到端首帧耗时", "540 ms", 0.92), ("全量包序列化冗余", "100%", 1.0)]),
            ("Lumina 3.0 HyperMesh 新范式", tok.primary, insights[3:5] or insights[1:3], [("端到端首帧耗时", "38 ms (-93%)", 0.14), ("增量包冗余占用", "36% (-64%)", 0.36)]),
        ]):
            cx = rx0 + ci * (col_w + 0.24)
            _add_card(slide, tok, cx, cy, col_w, ch, radius=0.14, name=f"L2_k06_vs_{ci}")
            add_rect(slide, cx + 0.22, cy + 0.20, 0.06, 0.30, fill_hex=bar_c, border_hex=None, border_pt=0.0, name=f"L2_k06_vb_{ci}")
            add_box_text(slide, cx + 0.38, cy + 0.18, col_w - 0.58, 0.34, hdr_t, size_pt=12.5, bold=True, color_hex=tok.ink, name=f"L3_k06_vh_{ci}", ea_font=head_ea, latin_font=lat_f)
            add_box_text(slide, cx + 0.22, cy + 0.62, col_w - 0.44, 1.10, "\n".join(f"• {ins.heading}：{_clean_text(ins.body).splitlines()[0]}" for ins in pts[:2]), size_pt=9.2, color_hex=tok.ink, name=f"L3_k06_vbd_{ci}", ea_font=ea_f, latin_font=lat_f)
            for bi, (bl, bv, bf) in enumerate(b_data):
                _add_prog_row(slide, cx + 0.22, cy + 1.88 + bi * 0.46, col_w - 0.44, bl, bv, bf, bar_c, tok, f"vs_{ci}_{bi}", ea_f, mono_f)
        return

    if lid == LayoutId.pdf_banner_dualfig_bottom:
        lw, r_w = 5.95, 6.02
        rx_r = rx0 + lw + 0.24
        card_h, gap_y = 1.54, 0.28
        lat_badges = ["38 ms LATENCY", "0-LOCK CRDT", "AES-256 TEE"]
        steps_3 = list(insights[:3])
        if len(steps_3) < 3:
            from ..schemas.deck_spec import InsightItem as _InsItem
            steps_3.append(_InsItem(index="03", heading="零感知隐私沙箱", body="硬件级飞地密钥隔离｜工作区私有资产零明文留存云端", highlight="TEE 加密"))
        steps_3 = steps_3[:3]
        for si, ins in enumerate(steps_3):
            sy = y0 + si * (card_h + gap_y)
            _add_card(slide, tok, rx0, sy, lw, card_h, radius=0.14, name=f"L2_k06_ar_{si}")
            add_box_text(slide, rx0 + 0.22, sy + 0.16, lw - 1.75, 0.32, ins.heading, size_pt=11.5, bold=True, color_hex=tok.ink, name=f"L3_k06_ah_{si}", ea_font=head_ea, latin_font=lat_f)
            add_rounded_box(slide, rx0 + lw - 1.45, sy + 0.16, 1.28, 0.26, fill_hex=tok.tint, border_hex=None, radius=0.45, name=f"L2_k06_ap_{si}")
            add_box_text(slide, rx0 + lw - 1.43, sy + 0.16, 1.24, 0.26, ins.highlight or lat_badges[si], size_pt=8.5, bold=True, color_hex=tok.primary, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_badge_a_{si}", ea_font=ea_f, latin_font=mono_f)
            add_box_text(slide, rx0 + 0.22, sy + 0.62, lw - 0.44, card_h - 0.72, _clean_text(ins.body), size_pt=9.2, color_hex=tok.ink, name=f"L3_k06_ab_{si}", ea_font=ea_f, latin_font=lat_f)
        diag_h = 3.56
        if assets:
            _add_card(slide, tok, rx_r, y0, r_w, diag_h, radius=0.14, name="L2_k06_diag")
            _add_pic_fit(slide, Path(assets[0][0]), rx_r + 0.10, y0 + 0.10, r_w - 0.20, diag_h - 0.44, name="L1_k06_diag")
            add_box_text(slide, rx_r + 0.14, y0 + diag_h - 0.30, r_w - 0.28, 0.24, assets[0][1] or "HyperMesh 分布式内核", size_pt=8.5, bold=True, color_hex=tok.primary, name="L3_meta_dcap", ea_font=ea_f, latin_font=mono_f)
        bot_y, bot_h = y0 + diag_h + 0.18, y_bot - (y0 + diag_h + 0.18)
        kw2 = (r_w - 0.18) * 0.5
        for ki, (kl, kv, pf) in enumerate([("丢包重连吞吐", "99.94%", 0.96), ("后台功耗控制", "< 1.2%", 0.14)]):
            kx = rx_r + ki * (kw2 + 0.18)
            _add_card(slide, tok, kx, bot_y, kw2, bot_h, radius=0.14, name=f"L2_k06_bt_{ki}")
            _add_prog_row(slide, kx + 0.18, bot_y + 0.42, kw2 - 0.36, kl, kv, pf, tok.primary, tok, f"bt_{ki}", ea_f, mono_f)
        return

    if lid == LayoutId.three_line_table and spec.table_data:
        tbl_h = 3.42
        _add_card(slide, tok, rx0, y0, rw, tbl_h, radius=0.14, name="L2_k06_tbl")
        _add_table(slide, spec.table_data, rx0 + 0.24, y0 + 0.20, rw - 0.48, tbl_h - 0.48, tok, ea_f, head_ea, mono_f)
        bot_y, bot_h = y0 + tbl_h + 0.20, y_bot - (y0 + tbl_h + 0.20)
        cw3 = (rw - 0.36) / 3.0
        for idx, ins in enumerate(insights[:3]):
            cx = rx0 + idx * (cw3 + 0.18)
            _add_card(slide, tok, cx, bot_y, cw3, bot_h, radius=0.14, name=f"L2_k06_tb_{idx}")
            add_box_text(slide, cx + 0.22, bot_y + 0.16, cw3 - 0.44, 0.30, ins.heading, size_pt=11.0, bold=True, color_hex=tok.primary, name=f"L3_k06_th_{idx}", ea_font=head_ea, latin_font=lat_f)
            add_box_text(slide, cx + 0.22, bot_y + 0.52, cw3 - 0.44, bot_h - 0.62, _clean_text(ins.body), size_pt=9.0, color_hex=tok.ink, name=f"L3_k06_tbd_{idx}", ea_font=ea_f, latin_font=lat_f)
        return

    if lid in (LayoutId.mechanism_3col_flow, LayoutId.step_ladder_evolution, LayoutId.pdf_ascending_4step_timeline):
        n_s = min(4, len(insights))
        top_h = 2.04 if assets else 3.80
        cws = (rw - 0.18 * max(0, n_s - 1)) / max(1, n_s)
        for si, ins in enumerate(insights[:n_s]):
            sx = rx0 + si * (cws + 0.18)
            _add_card(slide, tok, sx, y0, cws, top_h, radius=0.14, name=f"L2_k06_st_{si}")
            add_box_text(slide, sx + 0.16, y0 + 0.18, cws - 0.32, 0.28, ins.highlight or f"PHASE 0{si+1}", size_pt=9.0, bold=True, color_hex=tok.primary, name=f"L3_pill_st_{si}", ea_font=ea_f, latin_font=mono_f)
            add_box_text(slide, sx + 0.16, y0 + 0.52, cws - 0.32, 0.34, ins.heading, size_pt=11.5, bold=True, color_hex=tok.ink, name=f"L3_k06_sth_{si}", ea_font=head_ea, latin_font=lat_f)
            add_box_text(slide, sx + 0.16, y0 + 0.92, cws - 0.32, top_h - 1.04, _clean_text(ins.body), size_pt=9.0, color_hex=tok.muted, name=f"L3_k06_stb_{si}", ea_font=ea_f, latin_font=lat_f)
        by, bt_h = y0 + top_h + 0.18, y_bot - (y0 + top_h + 0.18)
        if assets:
            _add_card(slide, tok, rx0, by, rw * 0.68, bt_h, radius=0.14, name="L2_k06_sfig")
            _add_pic_fit(slide, Path(assets[0][0]), rx0 + 0.10, by + 0.08, rw * 0.68 - 0.20, bt_h - 0.38, name="L1_k06_sfig")
            kw_r, kx_r = rw - rw * 0.68 - 0.20, rx0 + rw * 0.68 + 0.20
            for ki, kp in enumerate(kpis[:2]):
                kv, kl = _kpi_pair(kp)
                kh_r = (bt_h - 0.16) * 0.5
                ky_r = by + ki * (kh_r + 0.16)
                _add_card(slide, tok, kx_r, ky_r, kw_r, kh_r, radius=0.14, name=f"L2_k06_sk_{ki}")
                add_box_text(slide, kx_r + 0.20, ky_r + 0.18, kw_r - 0.40, 0.48, kv, size_pt=22.0, bold=True, color_hex=tok.primary, name=f"L3_k06_skv_{ki}", ea_font=ea_f, latin_font=mono_f)
                add_box_text(slide, kx_r + 0.20, ky_r + 0.72, kw_r - 0.40, 0.34, kl, size_pt=9.5, color_hex=tok.muted, name=f"L3_k06_skl_{ki}", ea_font=ea_f, latin_font=lat_f)
        else:
            _add_card(slide, tok, rx0, by, rw, bt_h, radius=0.14, name="L2_k06_sb")
            _add_prog_row(slide, rx0 + 0.24, by + 0.32, rw - 0.48, "Lumina OS 3.0 跨终端内核稳定度里程碑（OTA 全渠道灰度进度）", "94.8% Ready", 0.948, tok.primary, tok, "ota", ea_f, mono_f)
        return

    # Fallback: Split Chart / Donut Metrics + Tight Frosted Insight Cards
    fig_w = 7.05
    if assets:
        _add_card(slide, tok, rx0, y0, fig_w, bh, radius=0.14, name="L2_k06_lfig")
        _add_pic_fit(slide, Path(assets[0][0]), rx0 + 0.10, y0 + 0.10, fig_w - 0.20, bh - 0.44, name="L1_k06_lfig")
    else:
        _add_card(slide, tok, rx0, y0, fig_w, bh, radius=0.14, name="L2_k06_lm")
        for gi, (gv, gl) in enumerate([("100%", "端侧硬件沙箱"), ("99.4%", "CRDT 确定收敛"), ("< 4 KB", "单次差分增量")]):
            gy = y0 + 0.36 + gi * 1.62
            add_box_text(slide, rx0 + 0.36, gy, 1.80, 0.50, gv, size_pt=22.0, bold=True, color_hex=tok.primary, name=f"L3_k06_mv_{gi}", ea_font=ea_f, latin_font=mono_f)
            add_box_text(slide, rx0 + 2.30, gy + 0.08, fig_w - 2.60, 0.38, gl, size_pt=12.0, bold=True, color_hex=tok.ink, name=f"L3_k06_ml_{gi}", ea_font=head_ea, latin_font=lat_f)
    rx_s, sw_s = rx0 + fig_w + 0.22, rw - fig_w - 0.22
    pts_r = insights[:4]
    gap_s = 0.14
    card_s_h = (bh - gap_s * max(0, len(pts_r) - 1)) / max(1, len(pts_r))
    for idx, ins in enumerate(pts_r):
        cy = y0 + idx * (card_s_h + gap_s)
        _add_card(slide, tok, rx_s, cy, sw_s, card_s_h, radius=0.14, name=f"L2_k06_rs_{idx}")
        add_box_text(slide, rx_s + 0.20, cy + 0.14, sw_s - 0.40, 0.30, ins.heading, size_pt=11.0, bold=True, color_hex=tok.primary, name=f"L3_k06_rsh_{idx}", ea_font=head_ea, latin_font=lat_f)
        add_box_text(slide, rx_s + 0.20, cy + 0.50, sw_s - 0.40, card_s_h - 0.60, _clean_text(ins.body), size_pt=9.2, color_hex=tok.ink, name=f"L3_k06_rsb_{idx}", ea_font=ea_f, latin_font=lat_f)


# ===========================================================================
# 07: Journal Paper Study Builder
# ===========================================================================

def build_content_07_journal(slide, spec: SlideSpec, tok: Any, *, ea_f: str, head_ea: str, lat_f: str, mono_f: str, head_lat: Optional[str] = None) -> None:
    _hl = head_lat or lat_f
    dd = _safe_dd(spec)
    assets = _fig_assets(spec)
    insights = list(spec.insights or [])
    kpis = list(spec.kpis or [])
    art_slot = str(dd.get("artwork_slot") or "").strip()
    art_p = get_pack_artwork(tok.pack_key, art_slot) if art_slot else None
    rx0, y0, rw, y_bot = 1.24, 1.26, 11.50, 6.88
    bh = y_bot - y0
    lid = spec.layout_id

    if lid == LayoutId.lit_overview_dual_card:
        top_h = 2.66
        _add_card(slide, tok, rx0, y0, rw, top_h, fill="#FFFFFF", radius=0.08, name="L2_j07_top")
        if art_p:
            _add_pic_fit(slide, art_p, rx0 + 0.16, y0 + 0.12, 6.75, top_h - 0.24, name="L1_j07_syn")
        rx_p, pw_r = rx0 + 7.12, rw - 7.34
        add_box_text(slide, rx_p, y0 + 0.18, pw_r, 0.28, "表观机制与探针协同节点", size_pt=11.0, bold=True, color_hex=tok.primary, name="L3_j07_prh", ea_font=head_ea, latin_font=lat_f)
        prows = list(dd.get("progress_rows") or [("VTA 区 H3Q5dop 富集度", "3.8x vs Baseline", 0.84), ("MCC950 微胶质渗入率", "Kp,brain = 0.58", 0.72)])[:2]
        for pi, pr in enumerate(prows):
            _add_prog_row(slide, rx_p, y0 + 0.62 + pi * 0.54, pw_r, pr[0], pr[1], float(pr[2]), tok.accent if pi == 1 else tok.primary, tok, f"j07_{pi}", ea_f, mono_f)
        by, bot_h = y0 + top_h + 0.18, y_bot - (y0 + top_h + 0.18)
        lw_b = 5.65
        if assets:
            _add_card(slide, tok, rx0, by, lw_b, bot_h, fill="#FFFFFF", radius=0.08, name="L2_j07_chem")
            _add_pic_fit(slide, Path(assets[0][0]), rx0 + 0.10, by + 0.10, lw_b - 0.20, bot_h - 0.42, name="L1_j07_chem")
            add_box_text(slide, rx0 + 0.14, y_bot - 0.30, lw_b - 0.28, 0.24, assets[0][1] or "ChemDraw ACS-1996", size_pt=8.5, bold=True, color_hex=tok.primary, name="L3_meta_ch7", ea_font=ea_f, latin_font=mono_f)
        rx_b, bw_b = rx0 + lw_b + 0.22, rw - lw_b - 0.22
        _add_card(slide, tok, rx_b, by, bw_b, bot_h, fill="#FFFFFF", radius=0.08, name="L2_j07_ins")
        for ii, ins in enumerate(insights[:2]):
            iy = by + 0.22 + ii * 1.18
            add_box_text(slide, rx_b + 0.22, iy, bw_b - 0.44, 0.28, f"0{ii+1}  {ins.heading}", size_pt=11.0, bold=True, color_hex=tok.accent if ii == 1 else tok.primary, name=f"L3_j07_ih_{ii}", ea_font=head_ea, latin_font=mono_f)
            add_box_text(slide, rx_b + 0.22, iy + 0.34, bw_b - 0.44, 0.72, _clean_text(ins.body), size_pt=9.2, color_hex=tok.ink, name=f"L3_j07_ib_{ii}", ea_font=ea_f, latin_font=lat_f)
        return

    if lid == LayoutId.bg_top_summary_3box:
        cw3, top_h = (rw - 0.36) / 3.0, 1.64
        for idx, ins in enumerate(insights[:3]):
            cx = rx0 + idx * (cw3 + 0.18)
            _add_card(slide, tok, cx, y0, cw3, top_h, fill="#FFFFFF", radius=0.08, name=f"L2_j07_bg_{idx}")
            add_rounded_box(slide, cx + 0.18, y0 + 0.16, 0.38, 0.30, fill_hex=tok.accent if idx == 1 else tok.primary, border_hex=None, radius=0.14, name=f"L2_j07_bn_{idx}")
            add_box_text(slide, cx + 0.18, y0 + 0.16, 0.38, 0.30, f"0{idx+1}", size_pt=9.2, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_badge_j_{idx}", ea_font=ea_f, latin_font=mono_f)
            add_box_text(slide, cx + 0.64, y0 + 0.16, cw3 - 0.80, 0.32, ins.heading, size_pt=11.0, bold=True, color_hex=tok.primary, name=f"L3_j07_bh_{idx}", ea_font=head_ea, latin_font=lat_f)
            add_box_text(slide, cx + 0.18, y0 + 0.56, cw3 - 0.36, top_h - 0.66, _clean_text(ins.body), size_pt=9.2, color_hex=tok.ink, name=f"L3_j07_bb_{idx}", ea_font=ea_f, latin_font=lat_f)
        by, bot_h = y0 + top_h + 0.18, y_bot - (y0 + top_h + 0.18)
        lw_c = rw * 0.62
        if assets:
            _add_card(slide, tok, rx0, by, lw_c, bot_h, fill="#FFFFFF", radius=0.08, name="L2_j07_bfig")
            _add_pic_fit(slide, Path(assets[0][0]), rx0 + 0.10, by + 0.10, lw_c - 0.20, bot_h - 0.42, name="L1_j07_bfig")
            add_box_text(slide, rx0 + 0.14, y_bot - 0.28, lw_c - 0.28, 0.22, assets[0][1] or (spec.figure_spec.caption if spec.figure_spec else ""), size_pt=8.5, bold=True, color_hex=tok.primary, name="L3_meta_bc", ea_font=ea_f, latin_font=mono_f)
        rx_d, rw_d = rx0 + lw_c + 0.22, rw - lw_c - 0.22
        _add_card(slide, tok, rx_d, by, rw_d, bot_h - 0.96, fill=tok.primary, border=None, radius=0.08, name="L2_j07_syn")
        add_box_text(slide, rx_d + 0.24, by + 0.22, rw_d - 0.48, 0.28, "CAUSAL SYNTHESIS · 核心结论", size_pt=9.0, bold=True, color_hex="#F3C1AE", name="L3_j07_syh", ea_font=ea_f, latin_font=mono_f)
        for ki, kp in enumerate(kpis[:2]):
            kv, kl = _kpi_pair(kp)
            add_box_text(slide, rx_d + 0.24, by + 0.62 + ki * 0.96, rw_d - 0.48, 0.42, kv, size_pt=20.0, bold=True, color_hex="#FFFFFF", name=f"L3_j07_kv_{ki}", ea_font=ea_f, latin_font=mono_f)
            add_box_text(slide, rx_d + 0.24, by + 1.06 + ki * 0.96, rw_d - 0.48, 0.28, kl, size_pt=9.0, color_hex="#DCE6F3", name=f"L3_j07_kl_{ki}", ea_font=ea_f, latin_font=lat_f)
        _add_card(slide, tok, rx_d, by + bot_h - 0.82, rw_d, 0.82, fill=tok.tint, border=tok.accent, radius=0.08, name="L2_j07_synb")
        add_box_text(slide, rx_d + 0.18, by + bot_h - 0.72, rw_d - 0.36, 0.62, "三线互证共同证明 H3Q5dop—NLRP3 轴构成神经免疫正反馈。", size_pt=9.2, bold=True, color_hex=tok.accent, anchor=MSO_ANCHOR.MIDDLE, name="L3_j07_synt", ea_font=ea_f, latin_font=lat_f)
        return

    if lid in (LayoutId.three_line_table, LayoutId.pdf_gantt_5yr_matrix) and spec.table_data:
        has_fig = bool(assets)
        tbl_w, tbl_h = (rw * 0.56 if has_fig else rw), bh * 0.64
        _add_card(slide, tok, rx0, y0, tbl_w, tbl_h, fill="#FFFFFF", radius=0.08, name="L2_j07_tbl")
        _add_table(slide, spec.table_data, rx0 + 0.22, y0 + 0.20, tbl_w - 0.44, tbl_h - 0.44, tok, ea_f, head_ea, mono_f)
        by, bot_h = y0 + tbl_h + 0.18, bh - tbl_h - 0.18
        n_i = max(1, min(4, len(insights)))
        cw_b = (tbl_w - 0.16 * (n_i - 1)) / n_i
        for ii, ins in enumerate(insights[:n_i]):
            ix = rx0 + ii * (cw_b + 0.16)
            _add_card(slide, tok, ix, by, cw_b, bot_h, fill=tok.card_soft if ii == 0 else "#FFFFFF", radius=0.08, name=f"L2_j07_ti_{ii}")
            add_box_text(slide, ix + 0.14, by + 0.12, cw_b - 0.28, 0.28, ins.heading, size_pt=10.0, bold=True, color_hex=tok.primary, name=f"L3_j07_tih_{ii}", ea_font=head_ea, latin_font=lat_f)
            add_box_text(slide, ix + 0.14, by + 0.44, cw_b - 0.28, bot_h - 0.54, _clean_text(ins.body), size_pt=9.0, color_hex=tok.ink, name=f"L3_j07_tib_{ii}", ea_font=ea_f, latin_font=lat_f)
        if has_fig:
            fx = rx0 + tbl_w + 0.22
            _add_card(slide, tok, fx, y0, rw - tbl_w - 0.22, bh, fill="#FFFFFF", radius=0.08, name="L2_j07_tf")
            _add_pic_fit(slide, Path(assets[0][0]), fx + 0.10, y0 + 0.10, rw - tbl_w - 0.42, bh - 0.44, name="L1_j07_tf")
        return

    if lid in (LayoutId.dual_compare_cards, LayoutId.pdf_dual_header_fig_cards) and assets:
        col_w, panel_h = (rw - 0.24) * 0.5, bh - 0.78
        for ci, (t_txt, f_bg, c_txt) in enumerate([(f"A  {insights[0].heading if insights else '机制'}", tok.card_soft, tok.primary), (f"B  {insights[-1].heading if insights else '互证'}", tok.tint, tok.accent)]):
            cx = rx0 + ci * (col_w + 0.24)
            _add_card(slide, tok, cx, y0, col_w, panel_h, fill="#FFFFFF", radius=0.08, name=f"L2_j07_ab_{ci}")
            add_rounded_box(slide, cx + 0.18, y0 + 0.16, col_w - 0.36, 0.38, fill_hex=f_bg, border_hex=None, radius=0.08, name=f"L2_j07_abh_{ci}")
            add_box_text(slide, cx + 0.28, y0 + 0.16, col_w - 0.56, 0.38, t_txt, size_pt=10.5, bold=True, color_hex=c_txt, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_j07_abt_{ci}", ea_font=head_ea, latin_font=lat_f)
        _add_pic_fit(slide, Path(assets[0][0]), rx0 + 0.20, y0 + 0.64, col_w - 0.40, 2.38, name="L1_j07_a")
        add_box_text(slide, rx0 + 0.22, y0 + 3.22, col_w - 0.44, panel_h - 3.36, "\n".join(f"• {ins.heading}：{_clean_text(ins.body)}" for ins in insights[:2]), size_pt=9.2, color_hex=tok.ink, name="L3_j07_ab_b0", ea_font=ea_f, latin_font=lat_f)
        rx_p2 = rx0 + col_w + 0.24
        if len(assets) >= 2:
            _add_pic_fit(slide, Path(assets[1][0]), rx_p2 + 0.20, y0 + 0.64, col_w - 0.40, 2.38, name="L1_j07_b")
            rem_y = y0 + 3.22
        else:
            rem_y = y0 + 0.74
        add_box_text(slide, rx_p2 + 0.24, rem_y, col_w - 0.48, y0 + panel_h - rem_y - 0.14, "\n".join(f"• {ins.heading}：{_clean_text(ins.body)}" for ins in insights[-2:]), size_pt=9.5, color_hex=tok.ink, name="L3_j07_ab_b1", ea_font=ea_f, latin_font=lat_f)
        sy_b = y0 + panel_h + 0.16
        _add_card(slide, tok, rx0, sy_b, rw, 0.58, fill=tok.primary, border=None, radius=0.08, name="L2_j07_ab_s")
        add_box_text(slide, rx0 + 0.24, sy_b + 0.08, rw - 0.48, 0.42, spec.takeaway or "综合结论：建立严格因果互证闭环", size_pt=10.5, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_j07_ab_st", ea_font=ea_f, latin_font=lat_f)
        return

    if not assets and not art_p:
        cw2, ch2 = (rw - 0.22) * 0.5, (bh - 0.96) * 0.5
        for idx, ins in enumerate(insights[:4]):
            ci, ri = idx % 2, idx // 2
            cx, cy = rx0 + ci * (cw2 + 0.22), y0 + ri * (ch2 + 0.18)
            _add_card(slide, tok, cx, cy, cw2, ch2, fill="#FFFFFF", radius=0.08, name=f"L2_j07_fb_{idx}")
            add_rect(slide, cx + 0.20, cy + 0.22, 0.06, 0.34, fill_hex=tok.accent if idx % 2 == 1 else tok.primary, border_hex=None, border_pt=0.0, name=f"L2_j07_fbr_{idx}")
            add_box_text(slide, cx + 0.38, cy + 0.22, cw2 - 0.58, 0.34, f"0{idx+1} · {ins.heading}", size_pt=11.5, bold=True, color_hex=tok.primary, name=f"L3_j07_fbh_{idx}", ea_font=head_ea, latin_font=lat_f)
            add_box_text(slide, cx + 0.38, cy + 0.64, cw2 - 0.58, ch2 - 0.78, _clean_text(ins.body), size_pt=9.5, color_hex=tok.ink, name=f"L3_j07_fbb_{idx}", ea_font=ea_f, latin_font=lat_f)
        sy_b = y_bot - 0.62
        _add_card(slide, tok, rx0, sy_b, rw, 0.62, fill=tok.primary, border=None, radius=0.08, name="L2_j07_fbs")
        add_box_text(slide, rx0 + 0.24, sy_b + 0.08, rw - 0.48, 0.46, spec.takeaway, size_pt=10.2, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_j07_fbst", ea_font=ea_f, latin_font=lat_f)
        return

    fig_w = rw * 0.58
    _add_card(slide, tok, rx0, y0, fig_w, bh, fill="#FFFFFF", radius=0.08, name="L2_j07_sp")
    if assets:
        _add_pic_fit(slide, Path(assets[0][0]), rx0 + 0.10, y0 + 0.10, fig_w - 0.20, bh - 0.44, name="L1_j07_sp")
        add_box_text(slide, rx0 + 0.14, y_bot - 0.30, fig_w - 0.28, 0.24, assets[0][1] or (spec.figure_spec.caption if spec.figure_spec else ""), size_pt=8.5, bold=True, color_hex=tok.primary, name="L3_meta_sp7", ea_font=ea_f, latin_font=mono_f)
    elif art_p:
        _add_pic_fit(slide, art_p, rx0 + 0.14, y0 + 0.14, fig_w - 0.28, bh - 0.28, name="L1_j07_spa")
    rx_s, sw_s = rx0 + fig_w + 0.28, rw - fig_w - 0.28
    row_h = (bh - 0.72) / max(1, len(insights))
    for idx, ins in enumerate(insights):
        ry = y0 + 0.04 + idx * row_h
        if idx > 0:
            add_line(slide, rx_s, ry - 0.08, rx_s + sw_s, ry - 0.08, color_hex=tok.rule, width_pt=0.75)
        add_box_text(slide, rx_s, ry, sw_s - 0.10, 0.32, f"0{idx+1} · {ins.heading}", size_pt=11.5, bold=True, color_hex=tok.accent if idx == 1 else tok.primary, name=f"L3_j07_sph_{idx}", ea_font=head_ea, latin_font=lat_f)
        add_box_text(slide, rx_s, ry + 0.34, sw_s - 0.10, max(0.38, row_h - 0.44), _clean_text(ins.body), size_pt=9.4, color_hex=tok.ink, name=f"L3_j07_spb_{idx}", ea_font=ea_f, latin_font=lat_f)
    if kpis:
        ky_b = y_bot - 0.56
        _add_card(slide, tok, rx_s, ky_b, sw_s, 0.56, fill=tok.card_soft, radius=0.08, name="L2_j07_sk")
        add_box_text(slide, rx_s + 0.16, ky_b + 0.10, sw_s - 0.32, 0.36, "   |   ".join(f"{_kpi_pair(k)[1]}: {_kpi_pair(k)[0]}" for k in kpis[:2]), size_pt=9.5, bold=True, color_hex=tok.primary, anchor=MSO_ANCHOR.MIDDLE, name="L3_j07_skt", ea_font=ea_f, latin_font=mono_f)


# ===========================================================================
# 08: Pure Botanical Oil-Painting Lookbook Builder (Zero Tables/OriginPro!)
# ===========================================================================

def build_content_08_lookbook(slide, spec: SlideSpec, tok: Any, *, ea_f: str, head_ea: str, lat_f: str, mono_f: str, head_lat: Optional[str] = None) -> None:
    _hl = head_lat or lat_f
    dd = _safe_dd(spec)
    insights = list(spec.insights or [])
    mode = str(dd.get("spread_mode") or "editorial_bleed_essay")
    rx0, y0, rw, y_bot = 0.62, 0.46, 12.09, 6.88

    if mode == "triptych_gallery":
        lw = 4.08
        add_box_text(slide, rx0, 0.64, lw, 1.24, str(dd.get("heading_two_line") or spec.title), size_pt=24.0, bold=True, color_hex=tok.dark_anchor, name="L3_o08_t", ea_font=head_ea, latin_font=_hl)
        add_line(slide, rx0, 2.04, rx0 + lw, 2.04, color_hex=tok.rule, width_pt=0.75)
        add_box_text(slide, rx0, 2.22, lw, 1.38, "\n".join(f"▸ {ins.heading}：{_clean_text(ins.body)}" for ins in insights[:3]), size_pt=9.5, color_hex=tok.ink, name="L3_o08_bl", ea_font=ea_f, latin_font=lat_f)
        add_rect(slide, rx0, 3.86, 0.06, 0.82, fill_hex=tok.accent, border_hex=None, border_pt=0.0, name="L2_o08_qb")
        add_box_text(slide, rx0 + 0.22, 3.84, lw - 0.24, 0.96, str(dd.get("pull_quote") or f"“{spec.takeaway}”"), size_pt=10.5, color_hex=tok.ink, name="L3_o08_q", ea_font=head_ea, latin_font=_hl)
        _add_swatches(slide, rx0 + 0.08, 5.42, list(dd.get("swatches") or tok.swatches), gap=0.98, name_pref="o08sw", ea_f=ea_f, lat_f=lat_f)
        trips = list(dd.get("triptych") or [("still_life", "FIG. 01", "left"), ("still_life", "FIG. 02", "right"), ("cover", "FIG. 03", "center")])[:3]
        x_t0, sw_t, gap_t = 5.06, 2.38, 0.25
        y_tops, hs_t = [1.44, 0.72, 1.24], [4.18, 4.30, 4.10]
        for ti, (slot, cap, focus) in enumerate(trips):
            tx, ty, th = x_t0 + ti * (sw_t + gap_t), y_tops[ti], hs_t[ti]
            ap = get_pack_artwork(tok.pack_key, slot)
            if ap:
                _add_cropped_pic(slide, ap, tx, ty, sw_t, th, crop_box_frac=_crop_frac(focus), name=f"L1_o08_tr_{ti}")
            add_box_text(slide, tx, ty + th + 0.12, sw_t, 0.24, cap, size_pt=8.8, bold=True, color_hex=tok.ink, align=PP_ALIGN.CENTER, name=f"L3_meta_tr_{ti}", ea_font=ea_f, latin_font=mono_f)
        _add_card(slide, tok, 10.02, 6.18, 2.68, 0.46, fill=tok.accent, border=None, radius=0.04, name="L2_o08_ed")
        add_box_text(slide, 10.06, 6.22, 2.60, 0.38, str(dd.get("edition_badge") or f"BOTANICAL EDITION · {spec.slide_no:02d}/20"), size_pt=8.5, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_badge_ed", ea_font=ea_f, latin_font=mono_f)
        return

    if mode == "editorial_bleed_essay":
        ap = get_pack_artwork(tok.pack_key, str(dd.get("artwork_slot") or "apotheca"))
        if ap:
            _add_cropped_pic(slide, ap, 0.86, 0.92, 3.88, 5.18, name="L1_o08_bleed")
        _add_card(slide, tok, 0.62, 0.62, 3.04, 0.92, fill=tok.primary, border=None, radius=0.04, name="L2_o08_bt")
        add_box_text(slide, 0.78, 0.70, 2.72, 0.76, str(dd.get("badge_title") or "Naturalism\n植萃志"), size_pt=13.0, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_o08_bt", ea_font=head_ea, latin_font=_hl)
        _add_card(slide, tok, 3.12, 6.28, 1.62, 0.38, fill=tok.accent, border=None, radius=0.04, name="L2_o08_at")
        add_box_text(slide, 3.16, 6.30, 1.54, 0.34, str(dd.get("archive_tag") or "ARCHIVE"), size_pt=8.5, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_badge_at", ea_font=ea_f, latin_font=mono_f)
        rx_r, rw_r = 5.26, 7.45
        add_box_text(slide, rx_r, 0.64, rw_r, 0.56, spec.title, size_pt=20.0, bold=True, color_hex=tok.dark_anchor, name="L3_title", ea_font=head_ea, latin_font=_hl)
        highs = list(dd.get("highlights") or [("18 °C", "低温冷榨"), ("24 H", "陶罐醇熟"), ("16 味", "草本精粹")])[:3]
        hw = rw_r / max(1, len(highs))
        for hi, (hv, hl) in enumerate(highs):
            hx = rx_r + hi * hw
            add_box_text(slide, hx, 1.38, hw - 0.16, 0.52, hv, size_pt=24.0, bold=True, color_hex=tok.accent if hi == 1 else tok.primary, name=f"L3_o08_hv_{hi}", ea_font=head_ea, latin_font=_hl)
            add_box_text(slide, hx, 1.94, hw - 0.16, 0.28, hl, size_pt=9.2, color_hex=tok.muted, name=f"L3_o08_hl_{hi}", ea_font=ea_f, latin_font=lat_f)
        add_line(slide, rx_r, 2.44, rx_r + rw_r, 2.44, color_hex=tok.rule, width_pt=0.75)
        notes = list(dd.get("editorial_notes") or [(ins.heading, _clean_text(ins.body)) for ins in insights[:2]])[:2]
        for ni, (nh, nb) in enumerate(notes):
            ny = 2.72 + ni * 1.48
            add_rect(slide, rx_r, ny + 0.06, 0.06, 0.98, fill_hex=tok.accent if ni == 1 else tok.primary, border_hex=None, border_pt=0.0, name=f"L2_o08_nb_{ni}")
            add_box_text(slide, rx_r + 0.22, ny, rw_r - 0.26, 0.34, nh, size_pt=13.0, bold=True, color_hex=tok.dark_anchor, name=f"L3_o08_nh_{ni}", ea_font=head_ea, latin_font=lat_f)
            add_box_text(slide, rx_r + 0.22, ny + 0.42, rw_r - 0.26, 0.88, nb, size_pt=10.0, color_hex=tok.ink, name=f"L3_o08_nb_{ni}", ea_font=ea_f, latin_font=lat_f)
        return

    if mode == "dual_spread_contrast":
        ap = get_pack_artwork(tok.pack_key, str(dd.get("artwork_slot") or "still_life"))
        lw, rw_c = 5.72, 6.08
        add_box_text(slide, rx0, 0.56, lw, 0.24, str(dd.get("left_theme") or "BOTANICAL MONOGRAPH"), size_pt=9.0, bold=True, color_hex=tok.accent, name="L3_badge_lt", ea_font=ea_f, latin_font=mono_f)
        add_box_text(slide, rx0, 0.84, lw, 0.78, spec.title, size_pt=18.0, bold=True, color_hex=tok.dark_anchor, name="L3_title", ea_font=head_ea, latin_font=_hl)
        add_rect(slide, rx0, 1.86, 0.06, 0.92, fill_hex=tok.accent, border_hex=None, border_pt=0.0, name="L2_o08_dq")
        add_box_text(slide, rx0 + 0.22, 1.84, lw - 0.24, 1.00, str(dd.get("left_quote") or spec.takeaway), size_pt=10.5, color_hex=tok.ink, name="L3_o08_dq", ea_font=head_ea, latin_font=_hl)
        if ap:
            _add_cropped_pic(slide, ap, rx0, 3.16, lw, 3.52, name="L1_o08_ds")
        rx_d = rx0 + lw + 0.29
        _add_card(slide, tok, rx_d, 0.68, rw_c, 6.00, fill=tok.dark_anchor, border=None, radius=0.08, name="L2_o08_dr")
        add_box_text(slide, rx_d + 0.44, 1.06, rw_c - 0.88, 0.92, str(dd.get("right_title") or "视觉法则"), size_pt=20.0, bold=True, color_hex="#F9F4E6", name="L3_o08_drt", ea_font=head_ea, latin_font=_hl)
        for ri, (rh, rb) in enumerate(list(dd.get("right_items") or [])[:3]):
            ry = 2.48 + ri * 1.32
            add_box_text(slide, rx_d + 0.44, ry, rw_c - 0.88, 0.34, f"0{ri+1}  {rh}", size_pt=12.0, bold=True, color_hex="#E9D6A9", name=f"L3_o08_drh_{ri}", ea_font=head_ea, latin_font=mono_f)
            add_box_text(slide, rx_d + 0.44, ry + 0.40, rw_c - 0.88, 0.72, rb, size_pt=9.8, color_hex="#DCE7DF", name=f"L3_o08_drb_{ri}", ea_font=ea_f, latin_font=lat_f)
        return

    if mode == "fragrance_pyramid_art":
        add_box_text(slide, rx0, 0.56, rw - 1.2, 0.54, spec.title, size_pt=19.0, bold=True, color_hex=tok.dark_anchor, name="L3_title", ea_font=head_ea, latin_font=_hl)
        add_box_text(slide, rx0, 1.12, rw, 0.28, spec.takeaway, size_pt=10.0, color_hex=tok.muted, name="L3_sub", ea_font=ea_f, latin_font=lat_f)
        cx_p = rx0 + 3.25
        tiers = list(dd.get("pyramid_tiers") or [])[:3]
        for ti, (ty, tw_bot, th_i, tw_txt) in enumerate([(1.62, 3.45, 1.18, 2.35), (3.00, 5.05, 1.22, 3.60), (4.58, 6.45, 1.26, 4.90)]):
            if ti < len(tiers):
                th, tb, tcol = tiers[ti]
                _add_trapezoid(slide, cx_p, ty, tw_bot, th_i, tcol, border_hex="#F9F4E6", name=f"L2_o08_tr_{ti}")
                add_box_text(slide, cx_p - tw_txt * 0.5, ty + 0.12, tw_txt, th_i - 0.20, f"{th}\n{tb}", size_pt=9.4, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_o08_tr_{ti}", ea_font=ea_f, latin_font=mono_f)
        ap = get_pack_artwork(tok.pack_key, str(dd.get("artwork_slot") or "apotheca"))
        if ap:
            _add_cropped_pic(slide, ap, 7.36, 1.62, 5.35, 4.62, name="L1_o08_pyr")
        add_box_text(slide, 7.36, 6.32, 5.35, 0.26, str(dd.get("caption") or "BOTANICAL NOTES"), size_pt=8.5, bold=True, color_hex=tok.accent, align=PP_ALIGN.CENTER, name="L3_meta_pyrc", ea_font=ea_f, latin_font=mono_f)
        return

    if mode == "craft_4step_atelier":
        add_box_text(slide, rx0, 0.56, rw - 1.2, 0.52, spec.title, size_pt=19.0, bold=True, color_hex=tok.dark_anchor, name="L3_title", ea_font=head_ea, latin_font=_hl)
        add_box_text(slide, rx0, 1.08, rw, 0.28, spec.takeaway, size_pt=10.0, color_hex=tok.muted, name="L3_sub", ea_font=ea_f, latin_font=lat_f)
        add_line(slide, rx0, 1.50, rx0 + rw, 1.50, color_hex=tok.rule, width_pt=0.75)
        cw4 = rw / 4.0
        for idx, ins in enumerate(insights[:4]):
            cx = rx0 + idx * cw4
            if idx > 0:
                add_line(slide, cx, 1.66, cx, 3.68, color_hex=tok.rule, width_pt=0.75)
            add_box_text(slide, cx + 0.16, 1.66, cw4 - 0.32, 0.44, f"0{idx+1}", size_pt=22.0, bold=True, color_hex=tok.accent if idx % 2 == 1 else tok.primary, name=f"L3_o08_cn_{idx}", ea_font=head_ea, latin_font=mono_f)
            add_box_text(slide, cx + 0.16, 2.18, cw4 - 0.32, 0.32, ins.heading, size_pt=12.0, bold=True, color_hex=tok.dark_anchor, name=f"L3_o08_ch_{idx}", ea_font=head_ea, latin_font=lat_f)
            add_box_text(slide, cx + 0.16, 2.56, cw4 - 0.32, 1.08, _clean_text(ins.body), size_pt=9.4, color_hex=tok.ink, name=f"L3_o08_cb_{idx}", ea_font=ea_f, latin_font=lat_f)
        ap = get_pack_artwork(tok.pack_key, str(dd.get("artwork_slot") or "cover"))
        if ap:
            _add_cropped_pic(slide, ap, rx0, 3.92, 7.65, 2.86, name="L1_o08_at")
        _add_card(slide, tok, 8.50, 3.92, 4.21, 2.86, fill=tok.card_soft, radius=0.06, name="L2_o08_atb")
        add_box_text(slide, 8.76, 4.18, 3.70, 0.26, "ATELIER FIELD RECORD", size_pt=8.5, bold=True, color_hex=tok.accent, name="L3_meta_atf", ea_font=ea_f, latin_font=mono_f)
        add_box_text(slide, 8.76, 4.54, 3.70, 1.15, str(dd.get("vista_caption") or spec.takeaway), size_pt=10.2, color_hex=tok.dark_anchor, name="L3_o08_atv", ea_font=head_ea, latin_font=lat_f)
        _add_swatches(slide, 8.80, 5.92, list(dd.get("swatches") or tok.swatches)[:3], gap=1.18, name_pref="at08sw", ea_f=ea_f, lat_f=lat_f)
        return

    if mode == "moodboard_4sense":
        lw = 4.65
        ap = get_pack_artwork(tok.pack_key, str(dd.get("artwork_slot") or "still_life"))
        if ap:
            _add_cropped_pic(slide, ap, rx0, 0.62, lw, 4.38, name="L1_o08_mb")
        add_rect(slide, rx0, 5.24, 0.06, 0.90, fill_hex=tok.primary, border_hex=None, border_pt=0.0, name="L2_o08_mbq")
        add_box_text(slide, rx0 + 0.22, 5.22, lw - 0.24, 0.96, str(dd.get("quote") or spec.takeaway), size_pt=10.2, color_hex=tok.ink, name="L3_o08_mbq", ea_font=head_ea, latin_font=lat_f)
        _add_swatches(slide, rx0 + 0.08, 6.32, list(dd.get("swatches") or tok.swatches), gap=1.12, name_pref="mb08sw", ea_f=ea_f, lat_f=lat_f)
        rx_r, rw_r = rx0 + lw + 0.42, rw - lw - 0.42
        add_box_text(slide, rx_r, 0.58, rw_r, 0.68, spec.title, size_pt=18.5, bold=True, color_hex=tok.dark_anchor, name="L3_title", ea_font=head_ea, latin_font=_hl)
        gx0, gy0, gw, gh = rx_r, 1.56, rw_r, 5.10
        cw2, ch2 = gw * 0.5, gh * 0.5
        add_line(slide, gx0 + cw2, gy0 + 0.12, gx0 + cw2, gy0 + gh - 0.12, color_hex=tok.rule, width_pt=0.75)
        add_line(slide, gx0 + 0.10, gy0 + ch2, gx0 + gw - 0.10, gy0 + ch2, color_hex=tok.rule, width_pt=0.75)
        for idx, ins in enumerate(insights[:4]):
            ci, ri = idx % 2, idx // 2
            cx, cy = gx0 + ci * cw2 + 0.22, gy0 + ri * ch2 + 0.22
            add_box_text(slide, cx, cy, cw2 - 0.44, 0.26, ins.highlight or f"0{idx+1}", size_pt=8.5, bold=True, color_hex=tok.accent if idx % 2 == 1 else tok.primary, name=f"L3_pill_m08_{idx}", ea_font=ea_f, latin_font=mono_f)
            add_box_text(slide, cx, cy + 0.34, cw2 - 0.44, 0.32, ins.heading, size_pt=12.0, bold=True, color_hex=tok.dark_anchor, name=f"L3_o08_mh_{idx}", ea_font=head_ea, latin_font=lat_f)
            add_box_text(slide, cx, cy + 0.74, cw2 - 0.44, ch2 - 1.04, _clean_text(ins.body), size_pt=9.5, color_hex=tok.ink, name=f"L3_o08_mb_{idx}", ea_font=ea_f, latin_font=lat_f)
        return

    if mode == "dual_gallery_panels":
        add_box_text(slide, rx0, 0.56, rw - 1.2, 0.54, spec.title, size_pt=19.0, bold=True, color_hex=tok.dark_anchor, name="L3_title", ea_font=head_ea, latin_font=_hl)
        add_box_text(slide, rx0, 1.12, rw, 0.28, spec.takeaway, size_pt=10.0, color_hex=tok.muted, name="L3_sub", ea_font=ea_f, latin_font=lat_f)
        lp, rp = dd.get("left_painting") or ("cover", "PLATE A"), dd.get("right_painting") or ("apotheca", "PLATE B")
        pw2 = (rw - 0.30) * 0.5
        for pi, (pslot, pcap) in enumerate((lp, rp)):
            px_i = rx0 + pi * (pw2 + 0.30)
            ap = get_pack_artwork(tok.pack_key, pslot)
            if ap:
                _add_cropped_pic(slide, ap, px_i, 1.56, pw2, 3.88, name=f"L1_o08_dg_{pi}")
            add_rect(slide, px_i, 5.68, 0.06, 0.90, fill_hex=tok.accent if pi == 1 else tok.primary, border_hex=None, border_pt=0.0, name=f"L2_o08_dgb_{pi}")
            ins_p = insights[pi] if pi < len(insights) else None
            add_box_text(slide, px_i + 0.20, 5.66, pw2 - 0.24, 0.28, pcap, size_pt=10.2, bold=True, color_hex=tok.primary if pi == 0 else tok.accent, name=f"L3_o08_dgc_{pi}", ea_font=ea_f, latin_font=mono_f)
            if ins_p:
                add_box_text(slide, px_i + 0.20, 6.00, pw2 - 0.24, 0.68, f"{ins_p.heading}：{_clean_text(ins_p.body)}", size_pt=9.4, color_hex=tok.ink, name=f"L3_o08_dgt_{pi}", ea_font=ea_f, latin_font=lat_f)
        return

    # exhibition_calendar_lookbook
    add_box_text(slide, rx0, 0.56, rw - 1.2, 0.54, spec.title, size_pt=19.0, bold=True, color_hex=tok.dark_anchor, name="L3_title", ea_font=head_ea, latin_font=_hl)
    add_box_text(slide, rx0, 1.12, rw, 0.28, spec.takeaway, size_pt=10.0, color_hex=tok.muted, name="L3_sub", ea_font=ea_f, latin_font=lat_f)
    cw4 = (rw - 0.54) / 4.0
    season_fills = ["#FFFCF5", "#F2EBD7", "#F5E9D6", tok.dark_anchor]
    for idx, ins in enumerate(insights[:4]):
        cx, cy, ch = rx0 + idx * (cw4 + 0.18), 1.62 + (0.18 if idx % 2 == 1 else 0.0), 3.68
        is_dark = idx == 3
        _add_card(slide, tok, cx, cy, cw4, ch, fill=season_fills[idx], border=None if is_dark else tok.rule, radius=0.08, name=f"L2_o08_sc_{idx}")
        add_box_text(slide, cx + 0.20, cy + 0.26, cw4 - 0.40, 0.28, ins.highlight or f"S0{idx+1}", size_pt=8.5, bold=True, color_hex="#E9D6A9" if is_dark else tok.accent, name=f"L3_pill_s08_{idx}", ea_font=ea_f, latin_font=mono_f)
        add_box_text(slide, cx + 0.20, cy + 0.68, cw4 - 0.40, 0.36, ins.heading, size_pt=13.0, bold=True, color_hex="#F9F4E6" if is_dark else tok.dark_anchor, name=f"L3_o08_sh_{idx}", ea_font=head_ea, latin_font=lat_f)
        add_box_text(slide, cx + 0.20, cy + 1.18, cw4 - 0.40, ch - 1.38, _clean_text(ins.body), size_pt=9.6, color_hex="#DCE7DF" if is_dark else tok.ink, name=f"L3_o08_sb_{idx}", ea_font=ea_f, latin_font=lat_f)
    _add_card(slide, tok, rx0, 5.76, rw, 0.90, fill=tok.card_soft, radius=0.08, name="L2_o08_rib")
    add_box_text(slide, rx0 + 0.32, 5.88, rw - 0.64, 0.66, str(dd.get("ribbon_text") or spec.takeaway), size_pt=10.5, bold=True, color_hex=tok.dark_anchor, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_o08_ribt", ea_font=head_ea, latin_font=lat_f)


# ===========================================================================
# 10: Pure Coastal Watercolor Sketchbook Builder (Zero Tables/OriginPro!)
# ===========================================================================

def build_content_10_journal(slide, spec: SlideSpec, tok: Any, *, ea_f: str, head_ea: str, lat_f: str, mono_f: str, head_lat: Optional[str] = None, accent_lat: Optional[str] = None) -> None:
    _hl = head_lat or lat_f
    _al = accent_lat or _hl
    dd = _safe_dd(spec)
    insights = list(spec.insights or [])
    mode = str(dd.get("spread_mode") or "window_sticky_spread")
    rx0, y0, rw, y_bot = 0.92, 0.48, 11.82, 6.86

    if mode == "window_sticky_spread":
        lw = 4.18
        add_box_text(slide, rx0, 0.62, lw, 1.18, str(dd.get("heading_two_line") or spec.title), size_pt=21.5, bold=True, color_hex=tok.primary, name="L3_title", ea_font=head_ea, latin_font=_hl)
        add_box_text(slide, rx0, 1.94, lw, 1.85, "\n".join(f"▸ {ins.heading}：{_clean_text(ins.body)}" for ins in insights[:3]), size_pt=9.5, color_hex=tok.ink, name="L3_j10_bl", ea_font=ea_f, latin_font=lat_f)
        ap = get_pack_artwork(tok.pack_key, str(dd.get("artwork_slot") or "window"))
        ix, iy, iw, ih = 5.36, 0.86, 7.18, 4.74
        _add_card(slide, tok, ix - 0.14, iy - 0.14, iw + 0.28, ih + 0.28, fill="#FFFFFF", border="#E2D8C0", radius=0.04, name="L2_j10_frm")
        if ap:
            _add_cropped_pic(slide, ap, ix, iy, iw, ih, name="L1_j10_win")
        _add_washi(slide, ix + 0.34, iy - 0.10, 1.18, 0.28, "#DFC797", -18.0, "L2_j10_wt1")
        _add_washi(slide, ix + iw - 0.34, iy - 0.10, 1.18, 0.28, "#DFC797", 18.0, "L2_j10_wt2")
        lx, ly, lw_l, lh_l = 0.96, 4.02, 2.74, 2.58
        _add_card(slide, tok, lx, ly, lw_l, lh_l, fill="#FFFFFF", border="#E2D8C0", radius=0.06, name="L2_j10_log")
        add_box_text(slide, lx + 0.18, ly + 0.16, lw_l - 0.36, 0.26, str(dd.get("log_title") or "FIELD LOG"), size_pt=9.0, bold=True, color_hex=tok.primary, name="L3_j10_lgh", ea_font=ea_f, latin_font=mono_f)
        add_box_text(slide, lx + 0.18, ly + 0.52, lw_l - 0.36, 1.55, "\n".join(f"• {dt}  {db}" for dt, db in list(dd.get("field_log") or [])[:3]), size_pt=9.0, color_hex=tok.ink, name="L3_j10_lgb", ea_font=ea_f, latin_font=mono_f)
        sx, sy, sw_s, sh_s = 3.92, 4.38, 3.68, 2.22
        _add_card(slide, tok, sx, sy, sw_s, sh_s, fill="#F3DC9B", border="#DEC27A", radius=0.04, name="L2_j10_st")
        _add_washi(slide, sx + sw_s * 0.5, sy - 0.02, 1.08, 0.26, "#A8CBE3", -2.0, "L2_j10_wts")
        add_box_text(slide, sx + 0.24, sy + 0.24, sw_s - 0.48, 0.28, str(dd.get("sticky_title") or "手账批注"), size_pt=9.2, bold=True, color_hex=tok.primary, name="L3_j10_sth", ea_font=head_ea, latin_font=_al)
        add_box_text(slide, sx + 0.24, sy + 0.66, sw_s - 0.48, 1.12, str(dd.get("sticky_body") or spec.takeaway), size_pt=9.4, color_hex=tok.ink, name="L3_j10_stb", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, sx + 0.24, sy + sh_s - 0.34, sw_s - 0.48, 0.24, str(dd.get("sticky_badge") or "COASTAL"), size_pt=8.5, bold=True, color_hex=tok.primary, align=PP_ALIGN.RIGHT, name="L3_badge_stb", ea_font=ea_f, latin_font=mono_f)
        return

    if mode == "day_itinerary_journal":
        add_box_text(slide, rx0, 0.54, rw, 0.48, spec.title, size_pt=19.0, bold=True, color_hex=tok.primary, name="L3_title", ea_font=head_ea, latin_font=_hl)
        add_box_text(slide, rx0, 1.04, rw, 0.28, spec.takeaway, size_pt=10.0, color_hex=tok.muted, name="L3_sub", ea_font=ea_f, latin_font=lat_f)
        items = list(dd.get("itinerary") or [])[:5]
        cw5 = (rw - 0.64) / max(1, len(items))
        for ii, (tm, hd, bd) in enumerate(items):
            cx = rx0 + ii * (cw5 + 0.16)
            is_hi = ii % 2 == 1
            add_rounded_box(slide, cx + cw5 * 0.5 - 0.36, 1.50, 0.72, 0.32, fill_hex=tok.accent if is_hi else tok.primary, border_hex=None, radius=0.45, name=f"L2_j10_tn_{ii}")
            add_box_text(slide, cx + cw5 * 0.5 - 0.34, 1.50, 0.68, 0.32, tm, size_pt=8.5, bold=True, color_hex="#FFFFFF", align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_pill_t_{ii}", ea_font=ea_f, latin_font=mono_f)
            _add_card(slide, tok, cx, 2.02, cw5, 1.92, fill="#FFF7DF" if is_hi else "#FFFFFF", border="#E4D2A4" if is_hi else "#DCE6F0", radius=0.06, name=f"L2_j10_it_{ii}")
            add_box_text(slide, cx + 0.14, 2.16, cw5 - 0.28, 0.30, hd, size_pt=11.0, bold=True, color_hex=tok.accent if is_hi else tok.primary, name=f"L3_j10_ih_{ii}", ea_font=head_ea, latin_font=lat_f)
            add_box_text(slide, cx + 0.14, 2.52, cw5 - 0.28, 1.28, bd, size_pt=9.0, color_hex=tok.ink, name=f"L3_j10_ib_{ii}", ea_font=ea_f, latin_font=lat_f)
        ap = get_pack_artwork(tok.pack_key, str(dd.get("artwork_slot") or "cover"))
        _add_card(slide, tok, rx0, 4.18, 6.90, 2.56, fill="#FFFFFF", border="#DFD5BF", radius=0.06, name="L2_j10_ip")
        if ap:
            _add_cropped_pic(slide, ap, rx0 + 0.12, 4.30, 6.66, 2.32, name="L1_j10_ip")
        _add_card(slide, tok, 8.10, 4.30, 4.64, 2.34, fill="#F6E1A4", border="#DEC27A", radius=0.04, name="L2_j10_im")
        _add_washi(slide, rx0 + 3.45, 4.14, 1.15, 0.26, "#B8D6EC", -3.0, "L2_j10_iw1")
        _add_washi(slide, 10.42, 4.26, 1.05, 0.24, "#DFC797", 3.0, "L2_j10_iw2")
        add_box_text(slide, 8.38, 4.56, 4.08, 0.28, "FIELD NOTE · 手账贴士", size_pt=9.2, bold=True, color_hex=tok.primary, name="L3_j10_imh", ea_font=head_ea, latin_font=_al)
        add_box_text(slide, 8.38, 4.96, 4.08, 1.48, str(dd.get("memo") or spec.takeaway), size_pt=10.0, color_hex=tok.ink, name="L3_j10_imb", ea_font=ea_f, latin_font=lat_f)
        return

    if mode == "postcard_gallery_4spot":
        add_box_text(slide, rx0, 0.54, 8.80, 0.48, spec.title, size_pt=19.0, bold=True, color_hex=tok.primary, name="L3_title", ea_font=head_ea, latin_font=_hl)
        add_box_text(slide, rx0, 1.04, rw, 0.28, spec.takeaway, size_pt=10.0, color_hex=tok.muted, name="L3_sub", ea_font=ea_f, latin_font=lat_f)
        posts = list(dd.get("postcards") or [])[:4]
        pw4 = (rw - 0.54) / 4.0
        for pi, (pslot, ptitle, pdesc, pbadge) in enumerate(posts):
            px_i, py_i, ph_i = rx0 + pi * (pw4 + 0.18), 1.54 + (0.14 if pi % 2 == 1 else 0.0), 5.06
            ap = get_pack_artwork(tok.pack_key, pslot)
            _add_card(slide, tok, px_i, py_i, pw4, ph_i, fill="#FFFFFF", border="#E2D6BA", radius=0.06, name=f"L2_j10_pc_{pi}")
            if ap:
                _add_cropped_pic(slide, ap, px_i + 0.14, py_i + 0.18, pw4 - 0.28, 3.12, name=f"L1_j10_pc_{pi}")
            _add_washi(slide, px_i + pw4 * 0.5, py_i - 0.04, 0.96, 0.24, "#B8D6EC" if pi % 2 == 0 else "#DFC797", -4.0 if pi % 2 == 0 else 4.0, f"L2_j10_pw_{pi}")
            add_box_text(slide, px_i + 0.16, py_i + 3.44, pw4 - 0.32, 0.24, pbadge, size_pt=8.5, bold=True, color_hex=tok.accent if pi % 2 == 1 else tok.primary, name=f"L3_pill_pc_{pi}", ea_font=ea_f, latin_font=mono_f)
            add_box_text(slide, px_i + 0.16, py_i + 3.74, pw4 - 0.32, 0.32, ptitle, size_pt=11.0, bold=True, color_hex=tok.ink, name=f"L3_j10_pt_{pi}", ea_font=head_ea, latin_font=lat_f)
            add_box_text(slide, px_i + 0.16, py_i + 4.12, pw4 - 0.32, 0.78, pdesc, size_pt=9.2, color_hex=tok.muted, name=f"L3_j10_pd_{pi}", ea_font=ea_f, latin_font=lat_f)
        return

    if mode == "four_seasons_notes":
        add_box_text(slide, rx0, 0.54, rw, 0.48, spec.title, size_pt=19.0, bold=True, color_hex=tok.primary, name="L3_title", ea_font=head_ea, latin_font=_hl)
        add_box_text(slide, rx0, 1.04, rw, 0.28, spec.takeaway, size_pt=10.0, color_hex=tok.muted, name="L3_sub", ea_font=ea_f, latin_font=lat_f)
        lw = 7.05
        cw2, ch2 = (lw - 0.20) * 0.5, 2.48
        for si, (st_t, st_b, st_bg, st_fg) in enumerate(list(dd.get("seasons") or [])[:4]):
            ci, ri = si % 2, si // 2
            cx, cy = rx0 + ci * (cw2 + 0.20), 1.54 + ri * (ch2 + 0.18)
            _add_card(slide, tok, cx, cy, cw2, ch2, fill=st_bg, border="#DFD2B6", radius=0.06, name=f"L2_j10_sn_{si}")
            _add_washi(slide, cx + cw2 - 0.55, cy + 0.04, 0.78, 0.20, "#DFC797", 12.0, f"L2_j10_sw_{si}")
            add_box_text(slide, cx + 0.22, cy + 0.24, cw2 - 0.44, 0.34, st_t, size_pt=12.5, bold=True, color_hex=st_fg, name=f"L3_j10_snh_{si}", ea_font=head_ea, latin_font=lat_f)
            add_box_text(slide, cx + 0.22, cy + 0.68, cw2 - 0.44, ch2 - 0.84, st_b, size_pt=9.6, color_hex=tok.ink, name=f"L3_j10_snb_{si}", ea_font=ea_f, latin_font=lat_f)
        rx_r, rw_r = rx0 + lw + 0.26, rw - lw - 0.26
        ap = get_pack_artwork(tok.pack_key, str(dd.get("artwork_slot") or "window"))
        _add_card(slide, tok, rx_r, 1.54, rw_r, 3.62, fill="#FFFFFF", border="#DFD2B6", radius=0.06, name="L2_j10_sf")
        if ap:
            _add_cropped_pic(slide, ap, rx_r + 0.12, 1.66, rw_r - 0.24, 3.38, name="L1_j10_sf")
        _add_card(slide, tok, rx_r, 5.34, rw_r, 1.36, fill="#F6E1A4", border="#DEC27A", radius=0.04, name="L2_j10_ss")
        _add_washi(slide, rx_r + rw_r * 0.5, 1.50, 1.02, 0.24, "#B8D6EC", -3.0, "L2_j10_w1")
        _add_washi(slide, rx_r + rw_r * 0.5, 5.30, 0.96, 0.22, "#B8D6EC", 2.0, "L2_j10_w2")
        add_box_text(slide, rx_r + 0.20, 5.52, rw_r - 0.40, 1.04, str(dd.get("sticky_note") or spec.takeaway), size_pt=9.6, bold=True, color_hex=tok.ink, anchor=MSO_ANCHOR.MIDDLE, name="L3_j10_sst", ea_font=ea_f, latin_font=_al)
        return

    if mode == "gear_collage_spread":
        ap = get_pack_artwork(tok.pack_key, str(dd.get("artwork_slot") or "sketchbook"))
        lw = 5.18
        _add_card(slide, tok, rx0, 0.72, lw, 5.92, fill="#FFFFFF", border="#DFD2B6", radius=0.06, name="L2_j10_gf")
        if ap:
            _add_cropped_pic(slide, ap, rx0 + 0.16, 0.88, lw - 0.32, 4.92, name="L1_j10_gf")
        _add_washi(slide, rx0 + 0.45, 0.68, 1.05, 0.26, "#B8D6EC", -15.0, "L2_j10_gw1")
        _add_washi(slide, rx0 + lw - 0.45, 0.68, 1.05, 0.26, "#DFC797", 15.0, "L2_j10_gw2")
        add_box_text(slide, rx0 + 0.20, 5.98, lw - 0.40, 0.50, "SKETCHBOOK ESSENTIALS · 轻装水彩工具包实景", size_pt=9.2, bold=True, color_hex=tok.primary, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_meta_gfc", ea_font=ea_f, latin_font=mono_f)
        rx_r, rw_r = rx0 + lw + 0.34, rw - lw - 0.34
        add_box_text(slide, rx_r, 0.62, rw_r, 0.50, spec.title, size_pt=18.0, bold=True, color_hex=tok.primary, name="L3_title", ea_font=head_ea, latin_font=_hl)
        add_box_text(slide, rx_r, 1.14, rw_r, 0.30, spec.takeaway, size_pt=9.5, color_hex=tok.muted, name="L3_sub", ea_font=ea_f, latin_font=lat_f)
        for gi, (gh, gb) in enumerate(list(dd.get("gear_items") or [])[:5]):
            gy = 1.66 + gi * 1.02
            _add_card(slide, tok, rx_r, gy, rw_r, 0.88, fill="#FFF6DC" if gi % 2 == 1 else "#FFFFFF", border="#E2D4B4", radius=0.06, name=f"L2_j10_gi_{gi}")
            add_box_text(slide, rx_r + 0.22, gy + 0.14, rw_r - 0.44, 0.28, f"0{gi+1} · {gh}", size_pt=11.0, bold=True, color_hex=tok.accent if gi % 2 == 1 else tok.primary, name=f"L3_j10_gh_{gi}", ea_font=head_ea, latin_font=mono_f)
            add_box_text(slide, rx_r + 0.22, gy + 0.44, rw_r - 0.44, 0.34, gb, size_pt=9.0, color_hex=tok.ink, name=f"L3_j10_gb_{gi}", ea_font=ea_f, latin_font=lat_f)
        return

    if mode == "coastal_pyramid_pledge":
        add_box_text(slide, rx0, 0.54, rw, 0.48, spec.title, size_pt=19.0, bold=True, color_hex=tok.primary, name="L3_title", ea_font=head_ea, latin_font=_hl)
        add_box_text(slide, rx0, 1.04, rw, 0.28, spec.takeaway, size_pt=10.0, color_hex=tok.muted, name="L3_sub", ea_font=ea_f, latin_font=lat_f)
        cx_p = rx0 + rw * 0.5
        tiers = list(dd.get("pledge_tiers") or [])[:3]
        for ti, (ty, tw_bot, th_i, tw_txt) in enumerate([(1.58, 4.80, 1.10, 3.10), (2.78, 7.60, 1.16, 5.20), (4.04, 10.40, 1.16, 7.50)]):
            if ti < len(tiers):
                th, tb, tbg, tfg = tiers[ti]
                _add_trapezoid(slide, cx_p, ty, tw_bot, th_i, tbg, border_hex="#D6C7A3", name=f"L2_j10_py_{ti}")
                add_box_text(slide, cx_p - tw_txt * 0.5, ty + 0.12, tw_txt, th_i - 0.20, f"{th}\n{tb}", size_pt=9.4, bold=True, color_hex=tfg, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_j10_py_{ti}", ea_font=ea_f, latin_font=lat_f)
        bdgs = list(dd.get("badges") or [])[:3]
        bw3 = (rw - 0.40) / max(1, len(bdgs))
        for bi, bt in enumerate(bdgs):
            bx = rx0 + bi * (bw3 + 0.20)
            _add_card(slide, tok, bx, 5.56, bw3, 1.06, fill="#FFF6DB" if bi == 1 else "#FFFFFF", border="#DEC27A" if bi == 1 else "#DCE6F0", radius=0.06, name=f"L2_j10_pb_{bi}")
            _add_washi(slide, bx + bw3 * 0.5, 5.52, 0.96, 0.22, "#B8D6EC", -3.0 if bi % 2 == 0 else 3.0, f"L2_j10_pw_{bi}")
            add_box_text(slide, bx + 0.20, 5.72, bw3 - 0.40, 0.72, bt, size_pt=11.5, bold=True, color_hex=tok.primary, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name=f"L3_j10_pbt_{bi}", ea_font=head_ea, latin_font=lat_f)
        return

    if mode == "journal_two_ways":
        add_box_text(slide, rx0, 0.54, rw, 0.48, spec.title, size_pt=19.0, bold=True, color_hex=tok.primary, name="L3_title", ea_font=head_ea, latin_font=_hl)
        add_box_text(slide, rx0, 1.04, rw, 0.28, spec.takeaway, size_pt=10.0, color_hex=tok.muted, name="L3_sub", ea_font=ea_f, latin_font=lat_f)
        col_w = (rw - 0.36) * 0.5
        for ci, (hdr_t, pts, bg_c, acc_c, tape_c) in enumerate([
            (str(dd.get("left_head") or "独行漫步"), insights[:2], "#FFFFFF", tok.primary, "#B8D6EC"),
            (str(dd.get("right_head") or "双人同行"), insights[2:4], "#FFF6DB", tok.accent, "#DFC797"),
        ]):
            cx = rx0 + ci * (col_w + 0.36)
            _add_card(slide, tok, cx, 1.56, col_w, 5.10, fill=bg_c, border="#DFD2B6", radius=0.08, name=f"L2_j10_tw_{ci}")
            _add_washi(slide, cx + col_w * 0.5, 1.52, 1.25, 0.26, tape_c, -2.0 if ci == 0 else 2.0, f"L2_j10_tww_{ci}")
            add_box_text(slide, cx + 0.30, 1.88, col_w - 0.60, 0.38, hdr_t, size_pt=13.5, bold=True, color_hex=acc_c, name=f"L3_j10_twh_{ci}", ea_font=head_ea, latin_font=lat_f)
            for ri, ins in enumerate(pts):
                ry = 2.52 + ri * 1.92
                add_box_text(slide, cx + 0.30, ry, col_w - 0.60, 0.34, ins.heading, size_pt=12.0, bold=True, color_hex=tok.ink, name=f"L3_j10_tih_{ci}_{ri}", ea_font=head_ea, latin_font=lat_f)
                add_box_text(slide, cx + 0.30, ry + 0.42, col_w - 0.60, 1.18, _clean_text(ins.body), size_pt=10.0, color_hex=tok.muted, name=f"L3_j10_tib_{ci}_{ri}", ea_font=ea_f, latin_font=lat_f)
        return

    if mode == "next_trip_checklist":
        add_box_text(slide, rx0, 0.54, rw, 0.48, spec.title, size_pt=19.0, bold=True, color_hex=tok.primary, name="L3_title", ea_font=head_ea, latin_font=_hl)
        add_box_text(slide, rx0, 1.04, rw, 0.28, spec.takeaway, size_pt=10.0, color_hex=tok.muted, name="L3_sub", ea_font=ea_f, latin_font=lat_f)
        lw = 7.75
        cw2, ch2 = (lw - 0.18) * 0.5, 1.58
        for idx, (ch_h, ch_b) in enumerate(list(dd.get("checklist") or [])[:6]):
            ci, ri = idx % 2, idx // 2
            cx, cy = rx0 + ci * (cw2 + 0.18), 1.54 + ri * (ch2 + 0.16)
            _add_card(slide, tok, cx, cy, cw2, ch2, fill="#FFF6DB" if idx % 3 == 1 else "#FFFFFF", border="#DFD2B6", radius=0.06, name=f"L2_j10_ck_{idx}")
            add_box_text(slide, cx + 0.18, cy + 0.18, cw2 - 0.36, 0.32, ch_h, size_pt=11.0, bold=True, color_hex=tok.primary if idx % 2 == 0 else tok.accent, name=f"L3_j10_ckh_{idx}", ea_font=head_ea, latin_font=mono_f)
            add_box_text(slide, cx + 0.18, cy + 0.56, cw2 - 0.36, ch2 - 0.68, ch_b, size_pt=9.2, color_hex=tok.ink, name=f"L3_j10_ckb_{idx}", ea_font=ea_f, latin_font=lat_f)
        ap = get_pack_artwork(tok.pack_key, str(dd.get("artwork_slot") or "sketchbook"))
        rx_r, rw_r = rx0 + lw + 0.24, rw - lw - 0.24
        _add_card(slide, tok, rx_r, 1.54, rw_r, 5.06, fill="#FFFFFF", border="#DFD2B6", radius=0.06, name="L2_j10_ckf")
        if ap:
            _add_cropped_pic(slide, ap, rx_r + 0.14, 1.72, rw_r - 0.28, 3.86, name="L1_j10_ckf")
        _add_washi(slide, rx_r + rw_r * 0.5, 1.50, 1.05, 0.24, "#B8D6EC", -3.0, "L2_j10_ckw")
        add_box_text(slide, rx_r + 0.18, 5.76, rw_r - 0.36, 0.68, "2027 东岸南延线 · 待盖纪念邮戳", size_pt=9.5, bold=True, color_hex=tok.primary, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_meta_cks", ea_font=ea_f, latin_font=mono_f)
        return

    # memo_pairs_and_checklist
    add_box_text(slide, rx0, 0.54, rw, 0.48, spec.title, size_pt=19.0, bold=True, color_hex=tok.primary, name="L3_title", ea_font=head_ea, latin_font=_hl)
    add_box_text(slide, rx0, 1.04, rw, 0.28, spec.takeaway, size_pt=10.0, color_hex=tok.muted, name="L3_sub", ea_font=ea_f, latin_font=lat_f)
    lw = 8.02
    for pi, p in enumerate(list(dd.get("pairs") or [])[:3]):
        py = 1.56 + pi * 1.72
        _add_card(slide, tok, rx0, py, 3.66, 1.52, fill="#FFFFFF", border="#DCE6F0", radius=0.06, name=f"L2_j10_ml_{pi}")
        _add_card(slide, tok, rx0 + 4.02, py, 4.00, 1.52, fill="#FFF6DC", border="#DEC27A", radius=0.06, name=f"L2_j10_mr_{pi}")
        _add_washi(slide, rx0 + 6.02, py - 0.04, 0.88, 0.20, "#B8D6EC", 3.0 if pi % 2 == 0 else -3.0, f"L2_j10_mw_{pi}")
        add_box_text(slide, rx0 + 0.18, py + 0.18, 3.30, 0.28, str(p[0]), size_pt=11.0, bold=True, color_hex=tok.primary, name=f"L3_j10_mlh_{pi}", ea_font=head_ea, latin_font=lat_f)
        add_box_text(slide, rx0 + 0.18, py + 0.52, 3.30, 0.86, str(p[1]), size_pt=9.0, color_hex=tok.ink, name=f"L3_j10_mlb_{pi}", ea_font=ea_f, latin_font=lat_f)
        add_box_text(slide, rx0 + 4.18, py + 0.16, 3.60, 0.26, str(p[2]), size_pt=8.5, bold=True, color_hex=tok.accent, name=f"L3_pill_mr_{pi}", ea_font=ea_f, latin_font=mono_f)
        add_box_text(slide, rx0 + 4.18, py + 0.50, 3.64, 0.88, str(p[3]), size_pt=9.2, color_hex=tok.ink, name=f"L3_j10_mrb_{pi}", ea_font=ea_f, latin_font=lat_f)
    ap = get_pack_artwork(tok.pack_key, str(dd.get("artwork_slot") or "window"))
    rx_r, rw_r = rx0 + lw + 0.26, rw - lw - 0.26
    _add_card(slide, tok, rx_r, 1.56, rw_r, 4.98, fill="#FFFFFF", border="#DFD2B6", radius=0.06, name="L2_j10_mpf")
    if ap:
        _add_cropped_pic(slide, ap, rx_r + 0.14, 1.74, rw_r - 0.28, 3.82, name="L1_j10_mpf")
    _add_washi(slide, rx_r + rw_r * 0.5, 1.52, 1.02, 0.24, "#DFC797", -4.0, "L2_j10_mpw")
    add_box_text(slide, rx_r + 0.18, 5.74, rw_r - 0.36, 0.64, "东岸实景写生留存", size_pt=9.5, bold=True, color_hex=tok.primary, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="L3_meta_mpfs", ea_font=ea_f, latin_font=mono_f)
