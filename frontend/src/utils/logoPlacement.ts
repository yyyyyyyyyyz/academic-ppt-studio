/**
 * Shared 1:1 Logo Slot Geometry Resolver (13.333 x 7.5 in canvas).
 * Mirrors `backend/app/builder/branding.py` verbatim so the client-side live overlay
 * matches the compiled native python-pptx picture coordinates without ever uploading
 * the user's logo to the server during editing/previewing.
 */

import type { CoverTemplateId, DeckSpec, SlideSpec } from "../types/deckSpec";
import type { ContentLogoPosition, CoverLogoPosition } from "./profileStorage";

export const SLIDE_W_IN = 13.333;
export const SLIDE_H_IN = 7.5;

export interface LogoSlotIn {
  leftIn: number;
  topIn: number;
  maxWIn: number;
  targetHIn: number;
  align: "left" | "center" | "right";
  isDarkBg: boolean;
  /** Optional subtle mask behind live preview overlay to cover the unbranded generic AC crest */
  maskRectIn?: {
    leftIn: number;
    topIn: number;
    widthIn: number;
    heightIn: number;
    color: "white" | "alabaster" | "primary";
    rounded?: boolean;
  };
  /** Optional secondary mask (e.g. hide centered generic AC crest on dark covers) */
  extraMaskIn?: {
    leftIn: number;
    topIn: number;
    widthIn: number;
    heightIn: number;
    color: "white" | "alabaster" | "primary";
    rounded?: boolean;
  };
}

export function resolveSlideLogoSlot(
  slide: SlideSpec,
  deck: DeckSpec,
  opts: {
    showOnCover: boolean;
    showOnContentSlides: boolean;
    showOnClosing: boolean;
    coverPosition: CoverLogoPosition;
    contentPosition: ContentLogoPosition;
  },
): LogoSlotIn | null {
  const coverTpl: CoverTemplateId = deck.meta.cover_template || "hero_band_bottom_bar";
  const headerVariant = slide.header_variant || "nav_tabs";
  const isPdf = String(slide.layout_id || "").startsWith("pdf_");

  // 1. Cover Slide (Slide 1): height 0.58–0.60 in (spec: 0.55–0.65 in)
  if (slide.slide_type === "cover" || slide.layout_id === "cover") {
    if (!opts.showOnCover) return null;
    const isRight = opts.coverPosition === "top_right";

    if (coverTpl === "top_bottom_bands_framed") {
      // Suite 03: dark solid hero band top (pal.s1) -> auto pure-white inverted logo
      return {
        leftIn: isRight ? 10.12 : 0.72,
        topIn: 0.52,
        maxWIn: 2.50,
        targetHIn: 0.60,
        align: isRight ? "right" : "left",
        isDarkBg: true,
        extraMaskIn: { leftIn: 6.14, topIn: 0.56, widthIn: 1.06, heightIn: 1.00, color: "primary", rounded: true },
      };
    }

    if (coverTpl === "chevron_v_cut_banner") {
      // Suite 05: dark curved arch dome top (pal.s1) -> auto pure-white inverted logo
      return {
        leftIn: isRight ? 10.18 : 0.64,
        topIn: 0.44,
        maxWIn: 2.50,
        targetHIn: 0.60,
        align: isRight ? "right" : "left",
        isDarkBg: true,
        extraMaskIn: { leftIn: 6.14, topIn: 0.44, widthIn: 1.06, heightIn: 1.00, color: "primary", rounded: true },
      };
    }

    if (coverTpl === "left_aligned_rounded_panel") {
      // Suite 04: white top header strip (0..0.96 in)
      return isRight
        ? {
            leftIn: 7.20,
            topIn: 0.19,
            maxWIn: 2.28,
            targetHIn: 0.58,
            align: "right",
            isDarkBg: false,
            maskRectIn: { leftIn: 8.96, topIn: 0.18, widthIn: 0.58, heightIn: 0.60, color: "white" },
          }
        : {
            leftIn: 0.56,
            topIn: 0.19,
            maxWIn: 2.50,
            targetHIn: 0.58,
            align: "left",
            isDarkBg: false,
          };
    }

    if (coverTpl === "floating_rounded_hero_card") {
      // Suite 02: pure white rounded top stage
      return isRight
        ? {
            leftIn: 7.20,
            topIn: 0.27,
            maxWIn: 2.28,
            targetHIn: 0.58,
            align: "right",
            isDarkBg: false,
            maskRectIn: { leftIn: 8.96, topIn: 0.26, widthIn: 0.58, heightIn: 0.60, color: "white" },
          }
        : {
            leftIn: 0.46,
            topIn: 0.30,
            maxWIn: 2.50,
            targetHIn: 0.58,
            align: "left",
            isDarkBg: false,
            maskRectIn: { leftIn: 0.38, topIn: 0.36, widthIn: 0.36, heightIn: 0.30, color: "white" },
          };
    }

    // Suite 01 (`hero_band_bottom_bar`): pure white inset arch frame
    return isRight
      ? {
          leftIn: 7.20,
          topIn: 0.31,
          maxWIn: 2.28,
          targetHIn: 0.58,
          align: "right",
          isDarkBg: false,
          maskRectIn: { leftIn: 8.96, topIn: 0.30, widthIn: 0.58, heightIn: 0.60, color: "white" },
        }
      : {
          leftIn: 0.60,
          topIn: 0.36,
          maxWIn: 2.50,
          targetHIn: 0.58,
          align: "left",
          isDarkBg: false,
          maskRectIn: { leftIn: 0.56, topIn: 0.42, widthIn: 0.38, heightIn: 0.30, color: "white" },
        };
  }

  // 2. Closing Slide (Slide 20): height 0.58–0.60 in
  if (slide.slide_type === "closing" || slide.layout_id === "closing") {
    if (!opts.showOnClosing) return null;
    const isRight = opts.coverPosition === "top_right";

    if (coverTpl === "top_bottom_bands_framed") {
      return {
        leftIn: isRight ? 10.12 : 0.72,
        topIn: 0.46,
        maxWIn: 2.50,
        targetHIn: 0.60,
        align: isRight ? "right" : "left",
        isDarkBg: true,
        extraMaskIn: { leftIn: 6.10, topIn: 0.42, widthIn: 1.14, heightIn: 1.08, color: "primary", rounded: true },
      };
    }

    if (coverTpl === "chevron_v_cut_banner") {
      return {
        leftIn: isRight ? 10.18 : 0.64,
        topIn: 0.42,
        maxWIn: 2.50,
        targetHIn: 0.60,
        align: isRight ? "right" : "left",
        isDarkBg: true,
        extraMaskIn: { leftIn: 6.12, topIn: 0.40, widthIn: 1.10, heightIn: 1.04, color: "primary", rounded: true },
      };
    }

    if (coverTpl === "left_aligned_rounded_panel") {
      return isRight
        ? {
            leftIn: 7.36,
            topIn: 0.19,
            maxWIn: 2.28,
            targetHIn: 0.58,
            align: "right",
            isDarkBg: false,
            maskRectIn: { leftIn: 9.10, topIn: 0.18, widthIn: 0.60, heightIn: 0.60, color: "white" },
          }
        : {
            leftIn: 0.56,
            topIn: 0.19,
            maxWIn: 2.50,
            targetHIn: 0.58,
            align: "left",
            isDarkBg: false,
          };
    }

    // Suite 01 & Suite 02 white closing stage
    return isRight
      ? {
          leftIn: 7.36,
          topIn: 0.27,
          maxWIn: 2.28,
          targetHIn: 0.58,
          align: "right",
          isDarkBg: false,
          maskRectIn: { leftIn: 9.10, topIn: 0.26, widthIn: 0.60, heightIn: 0.60, color: "white" },
        }
      : {
          leftIn: 0.46,
          topIn: 0.30,
          maxWIn: 2.50,
          targetHIn: 0.58,
          align: "left",
          isDarkBg: false,
          maskRectIn: { leftIn: 0.34, topIn: 0.34, widthIn: 0.38, heightIn: 0.32, color: "white" },
        };
  }

  // 3. TOC & Part Divider & Content Slides (Slides 2–19): height 0.28–0.32 in
  if (!opts.showOnContentSlides) return null;

  if (slide.slide_type === "toc" || slide.layout_id === "toc") {
    const pack = deck.meta.template_pack_id || "editorial_precision";
    const crestRight = pack === "editorial_precision" ? 9.64 : 9.88;
    return {
      leftIn: crestRight - 1.50,
      topIn: 0.38,
      maxWIn: 1.50,
      targetHIn: 0.32,
      align: "right",
      isDarkBg: false,
      maskRectIn: {
        leftIn: crestRight - 0.52,
        topIn: 0.26,
        widthIn: 0.56,
        heightIn: 0.56,
        color: "white",
      },
    };
  }

  if (slide.slide_type === "part_divider" || slide.layout_id === "part_divider") {
    return {
      leftIn: 8.12,
      topIn: 0.40,
      maxWIn: 1.52,
      targetHIn: 0.32,
      align: "right",
      isDarkBg: false,
      maskRectIn: { leftIn: 9.10, topIn: 0.28, widthIn: 0.60, heightIn: 0.58, color: "white" },
    };
  }

  // Content slides
  if (opts.contentPosition === "footer_left") {
    const x0 = headerVariant === "left_sidebar" ? 1.62 : 0.46;
    return {
      leftIn: x0,
      topIn: 7.13,
      maxWIn: 1.45,
      targetHIn: 0.29,
      align: "left",
      isDarkBg: false,
    };
  }

  // Default: header_right (or Suite 05 dark left arch sidebar!)
  if (headerVariant === "left_sidebar") {
    return {
      leftIn: 0.16,
      topIn: 0.46,
      maxWIn: 1.03,
      targetHIn: 0.32,
      align: "center",
      isDarkBg: true,
      maskRectIn: { leftIn: 0.20, topIn: 0.24, widthIn: 0.95, heightIn: 0.80, color: "primary", rounded: true },
    };
  }

  if (headerVariant === "solid_bar") {
    return {
      leftIn: 0.40,
      topIn: 0.14,
      maxWIn: 0.90,
      targetHIn: 0.30,
      align: "left",
      isDarkBg: true,
      maskRectIn: { leftIn: 0.38, topIn: 0.09, widthIn: 0.92, heightIn: 0.40, color: "primary", rounded: true },
    };
  }

  if (headerVariant === "editorial") {
    return {
      leftIn: 10.30,
      topIn: 0.32,
      maxWIn: 1.24,
      targetHIn: 0.30,
      align: "right",
      isDarkBg: false,
    };
  }

  // Suites 01–04 (`nav_tabs`, `diamond_minimal`, `trapezoid_hang`, `top_tab_cards`)
  if (!isPdf && headerVariant === "nav_tabs") {
    return {
      leftIn: 12.12,
      topIn: 0.14,
      maxWIn: 0.75,
      targetHIn: 0.30,
      align: "right",
      isDarkBg: false,
      maskRectIn: { leftIn: 12.22, topIn: 0.11, widthIn: 0.68, heightIn: 0.38, color: "white" },
    };
  }

  // Clean pure-white right side of Row 2 title strip (zero overlap with nav bar or L3_title 0.46..11.26)
  return {
    leftIn: 11.44,
    topIn: 0.75,
    maxWIn: 1.43,
    targetHIn: 0.30,
    align: "right",
    isDarkBg: false,
  };
}
