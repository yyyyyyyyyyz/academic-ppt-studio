"""Backend renderer package for Academic Studio v6.0."""
from .pptx_compiler import (
    CANVAS_H,
    CANVAS_W,
    MARGIN_X,
    NET_W,
    apply_academic_font,
    compile_deck_v6_to_pptx,
    compute_fitted_image_rect,
    compute_overlay_emu_rect,
    ensure_v6_slide_assets,
    render_slide_v6_preview,
)

__all__ = [
    "CANVAS_H",
    "CANVAS_W",
    "MARGIN_X",
    "NET_W",
    "apply_academic_font",
    "compile_deck_v6_to_pptx",
    "compute_fitted_image_rect",
    "compute_overlay_emu_rect",
    "ensure_v6_slide_assets",
    "render_slide_v6_preview",
]
