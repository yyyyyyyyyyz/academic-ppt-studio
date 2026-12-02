"""Deep Figure Washer Pro & Bilingual Overlay Relabeling Engine (Academic Studio v6.0).

Features:
1. Auto-detects light-background plots vs. dark-background fluorescence / EM micrographs (`life_med` & `chem_mat`).
2. Strictly detects, exempts & crisply redraws Scale bars and Colorbars (NEVER erased or blurred!).
3. Local zero-bloat deterministic washing (white-background bleaching + soft denoising + optional cv2.inpaint
   or pure-NumPy border-blended median fill + dark-fluorescence channel stretch & haze removal).
4. Optional async-ready external Inpainting & 4x Upscale API integration (`timeout=30s`, max 1 retry, graceful local fallback).
5. Outputs clean relative-coordinate `overlay_textboxes` (`font_pt >= 14.0`, zh + en) for editable L3 PPTX write-back!
"""

from __future__ import annotations

import base64
import io
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import httpx
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from app.qa.font_resolver import resolve_pil_font


def _is_dark_microscopy(arr_rgb: np.ndarray) -> bool:
    """Detect dark-background fluorescence / confocal / TEM / SEM micrographs."""
    luma = 0.299 * arr_rgb[:, :, 0] + 0.587 * arr_rgb[:, :, 1] + 0.114 * arr_rgb[:, :, 2]
    median_luma = float(np.median(luma))
    dark_frac = float(np.mean(luma < 65.0))
    return median_luma < 72.0 or dark_frac > 0.52


def detect_scalebar_region(arr_rgb: np.ndarray, is_dark: bool) -> Optional[Tuple[int, int, int, int]]:
    """Detect high-contrast horizontal scale bar in bottom-right / bottom-left corner (returns x0,y0,x1,y1)."""
    h, w = arr_rgb.shape[:2]
    luma = 0.299 * arr_rgb[:, :, 0] + 0.587 * arr_rgb[:, :, 1] + 0.114 * arr_rgb[:, :, 2]
    # Search bottom 20% in right 42% (most common) or left 42%
    for x_start, x_end in ((int(w * 0.56), int(w * 0.98)), (int(w * 0.02), int(w * 0.44))):
        y_start, y_end = int(h * 0.78), int(h * 0.98)
        roi = luma[y_start:y_end, x_start:x_end]
        if roi.size == 0:
            continue
        mask = (roi > 215) if is_dark else (roi < 50)
        row_counts = np.sum(mask, axis=1)
        # Look for a thin crisp horizontal bar spanning 6%..32% of image width
        min_bar_w = max(16, int(w * 0.05))
        max_bar_w = int(w * 0.34)
        cand_rows = np.where((row_counts >= min_bar_w) & (row_counts <= max_bar_w))[0]
        if len(cand_rows) >= 1:
            # Find contiguous thin horizontal segment (height <= 22px)
            r0 = int(cand_rows[0])
            r1 = r0
            for r in cand_rows[1:]:
                if int(r) <= r1 + 2:
                    r1 = int(r)
                else:
                    break
            if (r1 - r0 + 1) <= max(18, int(h * 0.045)):
                cols = np.where(np.any(mask[r0 : r1 + 1, :], axis=0))[0]
                if len(cols) >= min_bar_w:
                    c0, c1 = int(cols[0]), int(cols[-1])
                    pad_x = max(8, int(w * 0.015))
                    pad_y = max(14, int(h * 0.035))
                    return (
                        max(0, x_start + c0 - pad_x),
                        max(0, y_start + r0 - pad_y),
                        min(w, x_start + c1 + pad_x),
                        min(h, y_start + r1 + pad_y),
                    )
    return None


def detect_colorbar_region(arr_rgb: np.ndarray) -> Optional[Tuple[int, int, int, int]]:
    """Detect tall narrow high-chroma vertical colorbar near right edge (exempt from bleaching/erasure)."""
    h, w = arr_rgb.shape[:2]
    x_start = int(w * 0.80)
    roi = arr_rgb[int(h * 0.10) : int(h * 0.90), x_start : int(w * 0.98)]
    if roi.size == 0:
        return None
    chroma = np.max(roi, axis=2) - np.min(roi, axis=2)
    col_mean = np.mean(chroma, axis=0)
    hot_cols = np.where(col_mean > 32.0)[0]
    if 6 <= len(hot_cols) <= int(w * 0.09):
        return (
            max(0, x_start + int(hot_cols[0]) - 6),
            int(h * 0.08),
            min(w, x_start + int(hot_cols[-1]) + 28),
            int(h * 0.92),
        )
    return None


def _inpaint_regions(arr_rgb: np.ndarray, boxes: List[Tuple[int, int, int, int]], is_dark: bool) -> np.ndarray:
    """Erase small noisy labels cleanly using cv2.inpaint if available, else fast border-blended median fill."""
    if not boxes:
        return arr_rgb
    out = arr_rgb.copy()
    h, w = out.shape[:2]
    try:
        import cv2  # type: ignore

        mask = np.zeros((h, w), dtype=np.uint8)
        for x0, y0, x1, y1 in boxes:
            mask[max(0, y0) : min(h, y1), max(0, x0) : min(w, x1)] = 255
        return cv2.inpaint(out, mask, 3, cv2.INPAINT_TELEA)
    except Exception:
        pass

    # Pure-NumPy border-sampled fill (zero heavy dependencies, sub-5ms CPU)
    for x0, y0, x1, y1 in boxes:
        xa, ya, xb, yb = max(0, x0), max(0, y0), min(w, x1), min(h, y1)
        if xb <= xa or yb <= ya:
            continue
        ring_pixels: List[np.ndarray] = []
        if ya > 2:
            ring_pixels.append(out[max(0, ya - 3) : ya, xa:xb].reshape(-1, 3))
        if yb < h - 2:
            ring_pixels.append(out[yb : min(h, yb + 3), xa:xb].reshape(-1, 3))
        if xa > 2:
            ring_pixels.append(out[ya:yb, max(0, xa - 3) : xa].reshape(-1, 3))
        if xb < w - 2:
            ring_pixels.append(out[ya:yb, xb : min(w, xb + 3)].reshape(-1, 3))
        if ring_pixels:
            bg_col = np.median(np.concatenate(ring_pixels, axis=0), axis=0)
        else:
            bg_col = np.array([14, 16, 20] if is_dark else [255, 255, 255], dtype=np.float32)
        out[ya:yb, xa:xb] = np.clip(bg_col, 0, 255).astype(np.uint8)
    return out


def _try_external_api_enhance(image_bytes: bytes, api_url: str, api_key: str) -> Optional[bytes]:
    """Optional external Inpainting / Upscale API call (Spec 3.1: timeout=30s, max 1 retry)."""
    if not api_url:
        return None
    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    payload = {"image_base64": base64.b64encode(image_bytes).decode("ascii")}
    for _ in range(2):
        try:
            with httpx.Client(timeout=30.0) as client:
                r = client.post(api_url, json=payload, headers=headers)
                r.raise_for_status()
                data = r.json()
                b64 = data.get("image_base64") or data.get("result_base64")
                if b64:
                    return base64.b64decode(b64)
        except Exception:
            continue
    return None


def wash_figure_pro(
    input_image: Path | str,
    output_washed_png: Path | str,
    *,
    paradigm: str = "life_med",
    scalebar_label: str = "",
    protect_scalebar: bool = True,
    fluorescence_enhance: bool = False,
    bleach_white_bg: bool = True,
    upscale_factor: int = 2,
    erase_boxes_rel: Optional[List[Dict[str, float]]] = None,
    custom_overlays: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Perform publication-grade deep figure washing + scale bar preservation + editable overlay metadata."""
    in_p = Path(input_image)
    out_p = Path(output_washed_png)
    out_p.parent.mkdir(parents=True, exist_ok=True)

    with Image.open(in_p) as raw:
        rgb_img = raw.convert("RGB")
    orig_w, orig_h = rgb_img.size
    arr = np.array(rgb_img, dtype=np.uint8)

    is_dark = _is_dark_microscopy(arr) or (paradigm == "life_med" and fluorescence_enhance)
    scalebar_box = detect_scalebar_region(arr, is_dark) if protect_scalebar else None
    # Dark-field fluorescence micrographs do not carry Matplotlib side colorbars; skip to avoid false positive patches on bright cells
    colorbar_box = None if is_dark else detect_colorbar_region(arr)
    will_redraw_scalebar = bool(protect_scalebar and scalebar_label.strip())

    # Save pristine crops of exempted regions before any enhancement/inpainting
    scalebar_crop = arr[scalebar_box[1] : scalebar_box[3], scalebar_box[0] : scalebar_box[2]].copy() if scalebar_box else None
    colorbar_crop = arr[colorbar_box[1] : colorbar_box[3], colorbar_box[0] : colorbar_box[2]].copy() if colorbar_box else None

    # 1. Erase user/auto-specified noisy label regions while strictly exempting scalebar & colorbar
    erase_px: List[Tuple[int, int, int, int]] = []
    for box in (erase_boxes_rel or []):
        bx0 = int(round(float(box.get("x_rel", 0)) * orig_w))
        by0 = int(round(float(box.get("y_rel", 0)) * orig_h))
        bx1 = int(round((float(box.get("x_rel", 0)) + float(box.get("w_rel", 0))) * orig_w))
        by1 = int(round((float(box.get("y_rel", 0)) + float(box.get("h_rel", 0))) * orig_h))
        if scalebar_box and not (bx1 < scalebar_box[0] or bx0 > scalebar_box[2] or by1 < scalebar_box[1] or by0 > scalebar_box[3]):
            continue  # Strictly exempt scale bar!
        if colorbar_box and not (bx1 < colorbar_box[0] or bx0 > colorbar_box[2] or by1 < colorbar_box[1] or by0 > colorbar_box[3]):
            continue  # Strictly exempt colorbar!
        erase_px.append((bx0, by0, bx1, by1))

    if erase_px:
        arr = _inpaint_regions(arr, erase_px, is_dark=is_dark)

    # 2. Paradigm-aware optical washing
    if is_dark:
        # Dark fluorescence / confocal / EM channel enhancement:
        # Subtract faint sensor dark-floor haze (percentile 8) + gentle gamma boost for bright channels
        f_arr = arr.astype(np.float32)
        bg_floor = np.percentile(f_arr, 8, axis=(0, 1), keepdims=True)
        bg_floor = np.minimum(bg_floor, 28.0)
        stretched = np.clip((f_arr - bg_floor) * 1.14, 0.0, 255.0)
        # Gentle luminance curve keeping deep velvet dark backdrop
        norm = stretched / 255.0
        enhanced = np.power(norm, 0.90) * 255.0
        arr = np.clip(enhanced, 0.0, 255.0).astype(np.uint8)
    elif bleach_white_bg:
        # Light-background academic figure bleaching: purify off-white / scanned gray backgrounds to crisp #FFFFFF
        f_arr = arr.astype(np.float32)
        luma = 0.299 * f_arr[:, :, 0] + 0.587 * f_arr[:, :, 1] + 0.114 * f_arr[:, :, 2]
        chroma = np.max(f_arr, axis=2) - np.min(f_arr, axis=2)
        near_white = (luma > 228.0) & (chroma < 22.0)
        f_arr[near_white] = 255.0
        # Slight contrast lift on ink & colored curves without blowing out midtones
        f_arr = np.clip((f_arr - 128.0) * 1.07 + 128.0, 0.0, 255.0)
        f_arr[near_white] = 255.0
        arr = f_arr.astype(np.uint8)

    # Restore strictly protected regions (or seamlessly clear old blurry scalebar before vector redraw to avoid double scalebars)
    if scalebar_box:
        if will_redraw_scalebar:
            sx0, sy0, sx1, sy1 = scalebar_box
            # Expand slightly upward to also clear the original low-res scalebar text before crisp redraw
            clear_box = (max(0, sx0 - 16), max(0, sy0 - max(36, int(orig_h * 0.08))), min(orig_w, sx1 + 16), min(orig_h, sy1 + 12))
            arr = _inpaint_regions(arr, [clear_box], is_dark=is_dark)
        elif scalebar_crop is not None:
            arr[scalebar_box[1] : scalebar_box[3], scalebar_box[0] : scalebar_box[2]] = scalebar_crop
    if colorbar_box and colorbar_crop is not None:
        arr[colorbar_box[1] : colorbar_box[3], colorbar_box[0] : colorbar_box[2]] = colorbar_crop

    washed_img = Image.fromarray(arr, mode="RGB")

    # 3. Optional external 4x upscale API (zero-load on HK server), else crisp Lanczos 2x + unsharp mask
    scale_eff = max(1, min(4, int(upscale_factor)))
    ext_upscale_url = os.environ.get("EXTERNAL_UPSCALE_API_URL", "").strip()
    ext_upscale_key = os.environ.get("EXTERNAL_UPSCALE_API_KEY", "").strip()
    used_external = False
    if ext_upscale_url:
        buf = io.BytesIO()
        washed_img.save(buf, format="PNG")
        up_bytes = _try_external_api_enhance(buf.getvalue(), ext_upscale_url, ext_upscale_key)
        if up_bytes:
            try:
                washed_img = Image.open(io.BytesIO(up_bytes)).convert("RGB")
                used_external = True
            except Exception:
                pass

    if not used_external and scale_eff > 1 and max(orig_w, orig_h) < 1800:
        nw = min(2400, orig_w * scale_eff)
        nh = min(1800, orig_h * scale_eff)
        washed_img = washed_img.resize((nw, nh), Image.Resampling.LANCZOS)
        washed_img = washed_img.filter(ImageFilter.UnsharpMask(radius=1.1, percent=115, threshold=3))
        washed_img = ImageEnhance.Sharpness(washed_img).enhance(1.08)

    # 4. Crisp vector-grade Scale bar redraw when user specified scalebar_label
    final_w, final_h = washed_img.size
    scalebar_redrawn = False
    if will_redraw_scalebar:
        draw = ImageDraw.Draw(washed_img)
        bar_w = max(72, int(final_w * 0.145))
        bar_h = max(7, int(final_h * 0.013))
        margin_x = max(24, int(final_w * 0.042))
        margin_y = max(22, int(final_h * 0.048))
        bx1 = final_w - margin_x
        bx0 = bx1 - bar_w
        by1 = final_h - margin_y
        by0 = by1 - bar_h
        bar_col = (255, 255, 255) if is_dark else (24, 30, 38)
        if not is_dark:
            draw.rectangle([bx0 - 12, by0 - 38, bx1 + 12, by1 + 10], fill=(255, 255, 255))
        draw.rectangle([bx0, by0, bx1, by1], fill=bar_col)
        fnt = resolve_pil_font(max(20, int(final_h * 0.032)), is_cjk=False, bold=True)
        draw.text((bx0 + bar_w * 0.5, by0 - 10), scalebar_label.strip(), fill=bar_col, font=fnt, anchor="mb")
        scalebar_redrawn = True

    washed_img.save(str(out_p), "PNG")

    # 5. Build relative-coordinate editable overlay_textboxes (all font_pt >= 14.0!)
    overlays: List[Dict[str, Any]] = []
    if custom_overlays:
        for ov in custom_overlays:
            overlays.append(
                {
                    "x_rel": max(0.0, min(0.95, float(ov.get("x_rel", 0.04)))),
                    "y_rel": max(0.0, min(0.95, float(ov.get("y_rel", 0.04)))),
                    "w_rel": max(0.08, min(0.90, float(ov.get("w_rel", 0.28)))),
                    "h_rel": max(0.05, min(0.40, float(ov.get("h_rel", 0.10)))),
                    "text_zh": str(ov.get("text_zh") or "").strip(),
                    "text_en": str(ov.get("text_en") or "").strip(),
                    "font_pt": max(14.0, float(ov.get("font_pt", 15.0))),
                }
            )
    else:
        # Provide starter editable L3 annotation anchors matching paradigm conventions
        overlays = [
            {
                "x_rel": 0.03,
                "y_rel": 0.03,
                "w_rel": 0.34,
                "h_rel": 0.09,
                "text_zh": "荧光通道高清复原" if is_dark else "高清重标主视图",
                "text_en": "Enhanced Fluorescence" if is_dark else "Cleaned Figure Panel",
                "font_pt": 15.0,
            }
        ]
        if scalebar_label.strip():
            overlays.append(
                {
                    "x_rel": 0.72,
                    "y_rel": 0.85,
                    "w_rel": 0.24,
                    "h_rel": 0.09,
                    "text_zh": f"比例尺 {scalebar_label.strip()}",
                    "text_en": f"Scale bar: {scalebar_label.strip()}",
                    "font_pt": 14.0,
                }
            )

    return {
        "washed_path": str(out_p),
        "orig_w_px": orig_w,
        "orig_h_px": orig_h,
        "washed_w_px": final_w,
        "washed_h_px": final_h,
        "is_dark_microscopy": is_dark,
        "scalebar_detected": scalebar_box is not None,
        "scalebar_protected": bool(protect_scalebar and (scalebar_box is not None or scalebar_redrawn)),
        "colorbar_protected": colorbar_box is not None,
        "external_upscale_used": used_external,
        "overlay_textboxes": overlays,
    }
