import React, { useEffect, useMemo, useState } from "react";
import { createPortal } from "react-dom";
import { ArrowLeft, Check, ChevronLeft, ChevronRight, Eye, Loader2, Sparkles, X } from "lucide-react";
import type {
  AssetUrlBundle,
  DeckSpec,
  PaletteInfo,
  TemplatePackId,
  TemplatePreviewPage,
} from "../types/deckSpec";
import {
  applyTemplatePack,
  loadTemplateSkeleton,
  previewTemplatePack,
  type TemplateShowcaseGridItem,
} from "../api/client";
import {
  GALLERY_CATEGORY_TABS,
  NATURE_TEMPLATES_10,
  type GalleryCategory,
  type NatureTemplateItem,
} from "../data/curatedExamples";
import { TemplateVectorThumbnail } from "./SlideVectorThumbnail";
import { SmoothSlideImage } from "./SmoothSlideImage";

interface TemplateGalleryModalProps {
  open: boolean;
  onClose: () => void;
  palettes: PaletteInfo[];
  activeDeck: DeckSpec | null;
  activeSlideNo?: number;
  activeTemplateVariant?: string;
  hasUserEditedDeck?: boolean;
  currentPaletteId: string;
  discipline: string;
  showcasePacks?: TemplateShowcaseGridItem[];
  initialPreviewTpl?: NatureTemplateItem | null;
  onSelectForHero?: (tpl: NatureTemplateItem) => void;
  onTemplateSelected?: (packId: TemplatePackId, paletteId: string, tpl?: NatureTemplateItem) => void;
  onSkeletonLoaded: (
    res: {
      deck_spec: DeckSpec;
      artifact_urls: Record<string, string>;
      asset_urls: Record<string, AssetUrlBundle>;
    },
    tpl?: NatureTemplateItem,
  ) => void;
  onPackApplied: (
    res: {
      deck_spec: DeckSpec;
      artifact_urls: Record<string, string>;
      asset_urls: Record<string, AssetUrlBundle>;
      pending_slides?: number[];
    },
    tpl?: NatureTemplateItem,
  ) => void;
}

const SLIDE_KIND_ZH: Record<string, string> = {
  cover: "封面首页",
  toc: "目录总览",
  part_divider: "章节过渡页",
  closing: "致谢尾页",
  content: "正文与图表页",
};

const PAGES_CACHE = new Map<string, TemplatePreviewPage[]>();

function resolvePalettePair(paletteId: string, palettes: PaletteInfo[]): { primary: string; secondary: string } {
  const m = /^custom_([0-9a-fA-F]{6})_([0-9a-fA-F]{6})$/.exec((paletteId || "").trim());
  if (m) {
    return { primary: `#${m[1].toUpperCase()}`, secondary: `#${m[2].toUpperCase()}` };
  }
  const found = palettes.find((p) => p.id === paletteId);
  if (found) {
    const primary = found.series?.[0] || found.tokens?.s1 || "#3C5488";
    const secondary = found.tokens?.alert || found.series?.[1] || found.tokens?.s2 || "#E64B35";
    return { primary, secondary };
  }
  return { primary: "#3C5488", secondary: "#E64B35" };
}

export const TemplateGalleryModal: React.FC<TemplateGalleryModalProps> = ({
  open,
  onClose,
  palettes,
  activeDeck,
  activeSlideNo = 1,
  activeTemplateVariant,
  hasUserEditedDeck = false,
  currentPaletteId,
  discipline,
  showcasePacks = [],
  initialPreviewTpl = null,
  onSelectForHero,
  onTemplateSelected,
  onSkeletonLoaded,
  onPackApplied,
}) => {
  const [category, setCategory] = useState<GalleryCategory>("all");
  const [followCurrentPalette, setFollowCurrentPalette] = useState(false);
  const [applyingId, setApplyingId] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const [carouselTpl, setCarouselTpl] = useState<NatureTemplateItem | null>(null);
  const [carouselPages, setCarouselPages] = useState<TemplatePreviewPage[]>([]);
  const [carouselIdx, setCarouselIdx] = useState(0);
  const [loadingCarousel, setLoadingCarousel] = useState(false);
  const [brokenThumbs, setBrokenThumbs] = useState<Record<string, boolean>>({});
  const [heroSavedToast, setHeroSavedToast] = useState(false);

  const showcaseByPackId = useMemo(() => {
    const map: Record<string, TemplateShowcaseGridItem> = {};
    for (const p of showcasePacks) {
      map[p.id] = p;
    }
    return map;
  }, [showcasePacks]);

  const activePair = useMemo(
    () => resolvePalettePair(currentPaletteId, palettes),
    [currentPaletteId, palettes],
  );

  const categoryCounts = useMemo(() => {
    const counts: Record<GalleryCategory, number> = {
      all: NATURE_TEMPLATES_10.length,
      general: 0,
      analytics: 0,
      academic: 0,
    };
    for (const t of NATURE_TEMPLATES_10) {
      counts[t.category] += 1;
    }
    return counts;
  }, []);

  const filteredTemplates = useMemo(
    () =>
      category === "all"
        ? NATURE_TEMPLATES_10
        : NATURE_TEMPLATES_10.filter((t) => t.category === category),
    [category],
  );

  const flagshipTemplates = useMemo(
    () => filteredTemplates.filter((t) => t.code >= "06"),
    [filteredTemplates],
  );
  const classicTemplates = useMemo(
    () => filteredTemplates.filter((t) => t.code <= "05"),
    [filteredTemplates],
  );

  const getEffectivePaletteId = (tpl: NatureTemplateItem): string =>
    followCurrentPalette && currentPaletteId ? currentPaletteId : tpl.paletteId;

  const openCarousel = async (tpl: NatureTemplateItem) => {
    const palId = getEffectivePaletteId(tpl);
    const discKey = discipline || "general";
    setCarouselTpl(tpl);
    setHeroSavedToast(false);
    setErrorMsg(null);
    const cacheKey = `${tpl.templateVariant || tpl.backendPackId}::${palId}::${discKey}`;
    const cached = PAGES_CACHE.get(cacheKey);
    if (cached && cached.length > 0) {
      setCarouselPages(cached);
      setCarouselIdx(0);
      setLoadingCarousel(false);
      return;
    }
    const preloaded = !followCurrentPalette ? showcaseByPackId[tpl.backendPackId] : undefined;
    if (preloaded && preloaded.all_pages && preloaded.all_pages.length >= 20) {
      PAGES_CACHE.set(cacheKey, preloaded.all_pages);
      setCarouselPages(preloaded.all_pages);
      setCarouselIdx(0);
      setLoadingCarousel(false);
      return;
    }
    setLoadingCarousel(true);
    setCarouselPages([]);
    setCarouselIdx(0);
    try {
      const res = await previewTemplatePack(
        tpl.backendPackId,
        palId,
        discKey,
        tpl.templateVariant,
      );
      const pages = res.pages || [];
      PAGES_CACHE.set(cacheKey, pages);
      setCarouselPages(pages);
      setCarouselIdx(0);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : String(err));
    } finally {
      setLoadingCarousel(false);
    }
  };

  useEffect(() => {
    if (!open) {
      setCarouselTpl(null);
      setErrorMsg(null);
      setHeroSavedToast(false);
      return;
    }
    if (initialPreviewTpl) {
      void openCarousel(initialPreviewTpl);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, initialPreviewTpl]);

  useEffect(() => {
    if (!open) return;
    const onKey = (ev: KeyboardEvent) => {
      if (ev.key === "Escape") {
        if (carouselTpl && !initialPreviewTpl) setCarouselTpl(null);
        else onClose();
      } else if (carouselTpl && carouselPages.length > 0) {
        if (ev.key === "ArrowLeft") {
          setCarouselIdx((idx) => (idx > 0 ? idx - 1 : carouselPages.length - 1));
        } else if (ev.key === "ArrowRight") {
          setCarouselIdx((idx) => (idx < carouselPages.length - 1 ? idx + 1 : 0));
        }
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, carouselTpl, carouselPages.length, initialPreviewTpl, onClose]);

  useEffect(() => {
    if (!carouselTpl || carouselPages.length === 0) return;
    const neighbors = [carouselIdx - 1, carouselIdx + 1, carouselIdx + 2];
    for (const ni of neighbors) {
      const url = carouselPages[ni]?.preview_url;
      if (url) {
        const im = new Image();
        im.src = url;
      }
    }
  }, [carouselTpl, carouselPages, carouselIdx]);

  if (!open) return null;

  const isUserOwnedDeck = Boolean(
    activeDeck && (activeDeck.meta?.content_source !== "template_demo" || hasUserEditedDeck),
  );

  const handleApplyOrLoad = async (tpl: NatureTemplateItem, forceSkeleton = false) => {
    if (applyingId) return;
    const palId = getEffectivePaletteId(tpl);
    setApplyingId(tpl.id);
    setErrorMsg(null);
    try {
      onTemplateSelected?.(tpl.backendPackId, palId, tpl);
      const shouldLoadDemo = forceSkeleton || !isUserOwnedDeck;
      if (!shouldLoadDemo && activeDeck) {
        const res = await applyTemplatePack(
          activeDeck,
          tpl.backendPackId,
          palId,
          false,
          tpl.designStyle,
          tpl.coverTemplate,
          {
            activeSlideNo,
            fastPreview: true,
            templateVariant: tpl.templateVariant,
            timeoutMs: 25000,
          },
        );
        onPackApplied(res, tpl);
      } else {
        const res = await loadTemplateSkeleton(
          tpl.backendPackId,
          palId,
          discipline || "general",
          45000,
          tpl.templateVariant,
        );
        onSkeletonLoaded(res, tpl);
      }
      setCarouselTpl(null);
      onClose();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : String(err));
    } finally {
      setApplyingId(null);
    }
  };

  const currentCarouselPage = carouselPages[carouselIdx];

  const renderCard = (tpl: NatureTemplateItem) => {
    const isActive = activeTemplateVariant
      ? tpl.templateVariant === activeTemplateVariant
      : Boolean(
          activeDeck &&
            activeDeck.meta.template_pack_id === tpl.backendPackId &&
            activeDeck.meta.design_style === tpl.designStyle &&
            activeDeck.meta.cover_template === tpl.coverTemplate &&
            (!tpl.templateVariant || activeDeck.meta.design_style === "zero_fill_frameless"),
        );
    const isBusy = applyingId === tpl.id;
    const disabled = applyingId !== null;
    const packMeta = showcaseByPackId[tpl.backendPackId];
    const realThumbUrl = !followCurrentPalette
      ? packMeta?.cover_slide?.thumb_url || packMeta?.cover_slide?.preview_url
      : undefined;
    const useRealImage = Boolean(realThumbUrl) && !brokenThumbs[tpl.id];

    return (
      <div
        key={tpl.id}
        className={`template-overview-card ${isActive ? "is-selected" : ""}`}
        style={{ cursor: "default" }}
      >
        <button
          type="button"
          disabled={disabled}
          onClick={() => void openCarousel(tpl)}
          title={`点击放大细看 ${tpl.code} ${tpl.name} 全部 ${tpl.pageCount} 页`}
          style={{
            border: "none",
            borderBottom: "1px solid rgba(15, 23, 42, 0.06)",
            padding: 0,
            background: "#F1F5F9",
            aspectRatio: "16 / 9",
            width: "100%",
            cursor: isBusy ? "wait" : "pointer",
            position: "relative",
            overflow: "hidden",
            display: "block",
          }}
        >
          {useRealImage ? (
            <img
              src={realThumbUrl}
              alt={`${tpl.code} ${tpl.name}`}
              loading="lazy"
              onError={() => setBrokenThumbs((prev) => ({ ...prev, [tpl.id]: true }))}
              style={{ width: "100%", height: "100%", objectFit: "cover", display: "block" }}
            />
          ) : (
            <TemplateVectorThumbnail
              tpl={tpl}
              overridePrimary={followCurrentPalette ? activePair.primary : undefined}
              overrideSecondary={followCurrentPalette ? activePair.secondary : undefined}
            />
          )}

          <span
            className="template-card-hover-pill"
            style={{
              position: "absolute",
              right: 8,
              bottom: 8,
              padding: "3px 9px",
              borderRadius: 999,
              background: "rgba(17, 24, 39, 0.84)",
              backdropFilter: "blur(6px)",
              color: "#FFFFFF",
              fontSize: 10.5,
              fontWeight: 600,
              display: "inline-flex",
              alignItems: "center",
              gap: 4,
            }}
          >
            <Eye size={11} /> 细看 20 页
          </span>
        </button>

        <div style={{ padding: "10px 11px 11px", display: "flex", flexDirection: "column", gap: 5, flex: 1 }}>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 4 }}>
            <span
              style={{
                fontSize: 12,
                fontWeight: 600,
                color: "#0F172A",
                overflow: "hidden",
                textOverflow: "ellipsis",
                whiteSpace: "nowrap",
              }}
              title={tpl.name}
            >
              <span className="font-mono" style={{ color: "#64748B", fontWeight: 600, marginRight: 5, fontSize: 10.5 }}>
                {tpl.code}
              </span>
              {tpl.name}
            </span>
            {isActive && <Check size={13} style={{ color: "#111827", flexShrink: 0 }} />}
          </div>

          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 6 }}>
            <span style={{ display: "inline-flex", alignItems: "center", gap: 4 }}>
              <span style={{ width: 7, height: 7, borderRadius: 99, background: followCurrentPalette ? activePair.primary : tpl.primary }} />
              <span style={{ width: 7, height: 7, borderRadius: 99, background: followCurrentPalette ? activePair.secondary : tpl.secondary }} />
              <span style={{ width: 7, height: 7, borderRadius: 99, background: followCurrentPalette ? "#CBD5E1" : tpl.tertiary, border: "1px solid rgba(15,23,42,0.12)" }} />
            </span>
            <span className="font-mono" style={{ fontSize: 10, color: "#94A3B8" }}>
              {tpl.categoryLabel} · {tpl.pageCount}P
            </span>
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: 5, marginTop: "auto", paddingTop: 6 }}>
            <button
              type="button"
              disabled={disabled}
              className={isActive ? "studio-btn-dark" : "studio-btn-ghost"}
              style={{ flex: 1, height: 28, fontSize: 11.5, padding: "0 8px", borderRadius: 8, justifyContent: "center" }}
              onClick={() => void handleApplyOrLoad(tpl)}
            >
              {isBusy ? <Loader2 size={12} className="spin" /> : isUserOwnedDeck ? "套用到文稿" : "载入示范"}
            </button>
            <button
              type="button"
              disabled={disabled}
              className="nav-ghost-btn"
              style={{ height: 28, padding: "0 7px", fontSize: 11, borderRadius: 8 }}
              onClick={() => void openCarousel(tpl)}
              title={`点击预览全部 ${tpl.pageCount} 页`}
            >
              <Eye size={12} /> 细看
            </button>
          </div>
        </div>
      </div>
    );
  };

  return createPortal(
    <div className="studio-modal-backdrop" style={{ zIndex: 1000 }} onClick={onClose}>
      <div
        className="studio-modal-shell"
        style={{
          maxWidth: carouselTpl ? 1120 : 1060,
          maxHeight: "min(840px, 92vh)",
          background: "#FFFFFF",
          backgroundColor: "#FFFFFF",
          opacity: 1,
        }}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="studio-modal-header template-gallery-header">
          <div style={{ display: "flex", alignItems: "center", gap: 12, minWidth: 0 }}>
            {carouselTpl && (
              <button
                type="button"
                className="studio-btn-ghost"
                style={{ height: 32, padding: "0 12px", fontSize: 12, borderRadius: 9, gap: 5 }}
                onClick={() => setCarouselTpl(null)}
              >
                <ArrowLeft size={13} /> 全部模板
              </button>
            )}
            <div style={{ minWidth: 0 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                {carouselTpl && (
                  <span className="studio-chip font-mono" style={{ fontSize: 10.5, background: "#111827", color: "#FFFFFF" }}>
                    {carouselTpl.code}
                  </span>
                )}
                <span style={{ fontSize: 15.5, fontWeight: 700, color: "#0F172A", letterSpacing: "-0.015em", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                  {carouselTpl
                    ? `${carouselTpl.name} · ${carouselTpl.pageCount} 页细节导览`
                    : "V9.0 旗舰模板画廊（10 套）"}
                </span>
              </div>
              <div className="mobile-hide" style={{ fontSize: 11.5, color: "#64748B", marginTop: 2 }}>
                {carouselTpl
                  ? `${carouselTpl.desc} · 点击下方任意缩略图或按键盘 ← / → 切换查看`
                  : "高定视觉旗舰系列（06–10）+ 经典学术答辩系列（01–05），点击任意简略图可放大细看全套 20 页"}
              </div>
            </div>
          </div>

          <div className="mobile-wrap-bar" style={{ display: "flex", alignItems: "center", gap: 10, flexShrink: 0 }}>
            {carouselTpl ? (
              <>
                {!activeDeck && onSelectForHero && (
                  <button
                    type="button"
                    className="studio-btn-ghost"
                    style={{ height: 34, padding: "0 12px", fontSize: 12, gap: 5 }}
                    onClick={() => {
                      onSelectForHero(carouselTpl);
                      setHeroSavedToast(true);
                      window.setTimeout(() => setHeroSavedToast(false), 2000);
                    }}
                  >
                    {heroSavedToast ? <Check size={13} /> : <Sparkles size={13} />}
                    {heroSavedToast ? "已设为生成模板" : "设为首页生成模板"}
                  </button>
                )}
                <button
                  type="button"
                  className="studio-btn-dark"
                  disabled={applyingId !== null}
                  style={{ height: 34, padding: "0 16px", fontSize: 12.5, gap: 6 }}
                  onClick={() => void handleApplyOrLoad(carouselTpl)}
                >
                  {applyingId === carouselTpl.id && <Loader2 size={13} className="spin" />}
                  {isUserOwnedDeck ? "套用到当前文稿" : "载入此套 20 页示范"}
                </button>
              </>
            ) : (
              <label
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  gap: 8,
                  cursor: "pointer",
                  fontSize: 12.5,
                  color: "#475569",
                  userSelect: "none",
                }}
                title="开启后缩略图与导出沿用当前工作区配色"
              >
                <button
                  type="button"
                  role="switch"
                  aria-checked={followCurrentPalette}
                  onClick={() => setFollowCurrentPalette((v) => !v)}
                  style={{
                    width: 34,
                    height: 19,
                    borderRadius: 999,
                    border: "none",
                    background: followCurrentPalette ? "#111827" : "#CBD5E1",
                    position: "relative",
                    cursor: "pointer",
                    transition: "background-color 150ms ease",
                    padding: 0,
                    flexShrink: 0,
                  }}
                >
                  <span
                    style={{
                      position: "absolute",
                      top: 2.5,
                      left: followCurrentPalette ? 17.5 : 2.5,
                      width: 14,
                      height: 14,
                      borderRadius: 999,
                      background: "#FFFFFF",
                      boxShadow: "0 1px 3px rgba(15,23,42,0.2)",
                      transition: "left 150ms ease",
                    }}
                  />
                </button>
                <span style={{ whiteSpace: "nowrap" }}>同步当前配色</span>
              </label>
            )}

            <button
              type="button"
              onClick={onClose}
              className="studio-icon-btn"
              title="关闭"
              aria-label="关闭模板库"
            >
              <X size={16} />
            </button>
          </div>
        </div>

        {!carouselTpl && (
          <div
            className="mobile-wrap-bar"
            style={{
              padding: "10px 24px",
              borderBottom: "1px solid rgba(15, 23, 42, 0.06)",
              background: "#FAFBFD",
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              gap: 12,
              flexShrink: 0,
            }}
          >
            <div style={{ display: "inline-flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
              {GALLERY_CATEGORY_TABS.map((tab) => {
                const active = category === tab.id;
                return (
                  <button
                    key={tab.id}
                    type="button"
                    onClick={() => setCategory(tab.id)}
                    style={{
                      height: 30,
                      padding: "0 13px",
                      borderRadius: 999,
                      border: active ? "1px solid #111827" : "1px solid rgba(15, 23, 42, 0.10)",
                      background: active ? "#111827" : "#FFFFFF",
                      color: active ? "#FFFFFF" : "#475569",
                      fontSize: 12,
                      fontWeight: active ? 600 : 500,
                      cursor: "pointer",
                      fontVariantNumeric: "tabular-nums",
                      transition: "all 140ms ease",
                    }}
                  >
                    {tab.label} ({categoryCounts[tab.id]})
                  </button>
                );
              })}
            </div>
            {followCurrentPalette && (
              <span className="font-mono" style={{ display: "inline-flex", alignItems: "center", gap: 6, fontSize: 11, color: "#475569", whiteSpace: "nowrap" }}>
                <span style={{ width: 8, height: 8, borderRadius: 99, background: activePair.primary }} />
                <span style={{ width: 8, height: 8, borderRadius: 99, background: activePair.secondary }} />
                已同步 {activePair.primary}
              </span>
            )}
          </div>
        )}

        {errorMsg && (
          <div
            className="mobile-wrap-bar"
            style={{
              padding: "10px 24px",
              background: "#FEF2F2",
              borderBottom: "1px solid #FECACA",
              color: "#B91C1C",
              fontSize: 12.5,
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              gap: 8,
            }}
          >
            <span>{errorMsg}</span>
            <button type="button" onClick={() => setErrorMsg(null)} style={{ border: "none", background: "transparent", color: "#B91C1C", cursor: "pointer", fontSize: 15 }}>
              ×
            </button>
          </div>
        )}

        {!carouselTpl ? (
          <div style={{ flex: 1, minHeight: 0, overflowY: "auto", padding: "20px 24px 24px", background: "#F7F8FA", display: "flex", flexDirection: "column", gap: 22 }}>
            {flagshipTemplates.length > 0 && (
              <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                <div style={{ display: "flex", alignItems: "baseline", justifyContent: "space-between" }}>
                  <span style={{ fontSize: 13.5, fontWeight: 700, color: "#0F172A", display: "inline-flex", alignItems: "center", gap: 8 }}>
                    <span>高定旗舰系列</span>
                    <span className="studio-chip font-mono" style={{ fontSize: 10 }}>06–10</span>
                  </span>
                  <span style={{ fontSize: 11.5, color: "#64748B" }}>
                    极光磨砂 · 顶刊脊柱 · 森系油画 · 开题蓝白 · 插画手账
                  </span>
                </div>
                <div className="template-gallery-5col">
                  {flagshipTemplates.map(renderCard)}
                </div>
              </div>
            )}

            {classicTemplates.length > 0 && (
              <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                <div style={{ display: "flex", alignItems: "baseline", justifyContent: "space-between" }}>
                  <span style={{ fontSize: 13.5, fontWeight: 700, color: "#0F172A", display: "inline-flex", alignItems: "center", gap: 8 }}>
                    <span>经典学术答辩系列</span>
                    <span className="studio-chip font-mono" style={{ fontSize: 10 }}>01–05</span>
                  </span>
                  <span style={{ fontSize: 11.5, color: "#64748B" }}>
                    纯白高密 14pt 排版 · 完整 20 页原生结构
                  </span>
                </div>
                <div className="template-gallery-5col">
                  {classicTemplates.map(renderCard)}
                </div>
              </div>
            )}
          </div>
        ) : (
          /* Click-to-Inspect Detail View: Large Stage + 10x2 Zero-Scroll 20-Page Matrix */
          <div style={{ flex: 1, minHeight: 0, display: "flex", flexDirection: "column", background: "#EEF1F6" }}>
            <div className="template-detail-stage" style={{ flex: 1, minHeight: 0, display: "flex", alignItems: "center", justifyContent: "center", padding: "18px 64px", position: "relative", overflow: "hidden" }}>
              {loadingCarousel ? (
                <div style={{ display: "inline-flex", alignItems: "center", gap: 10, padding: "12px 20px", borderRadius: 12, background: "rgba(255,255,255,0.92)", boxShadow: "var(--shadow-sm)", fontSize: 13, color: "#475569" }}>
                  <Loader2 size={16} className="spin" />
                  <span>正在载入 {carouselTpl.pageCount} 页高清版式…</span>
                </div>
              ) : currentCarouselPage ? (
                <>
                  <button
                    type="button"
                    onClick={() => setCarouselIdx((i) => (i > 0 ? i - 1 : carouselPages.length - 1))}
                    aria-label="上一页"
                    style={{
                      position: "absolute",
                      left: 16,
                      zIndex: 4,
                      width: 38,
                      height: 38,
                      borderRadius: 999,
                      border: "1px solid rgba(15, 23, 42, 0.10)",
                      background: "rgba(255, 255, 255, 0.94)",
                      boxShadow: "0 6px 18px rgba(15, 23, 42, 0.12)",
                      color: "#0F172A",
                      display: "inline-flex",
                      alignItems: "center",
                      justifyContent: "center",
                      cursor: "pointer",
                    }}
                  >
                    <ChevronLeft size={18} />
                  </button>
                  <div
                    style={{
                      width: "100%",
                      height: "100%",
                      minHeight: 0,
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                    }}
                  >
                    <SmoothSlideImage
                      slideKey={`carousel_${carouselTpl.id}_${currentCarouselPage.slide_no}`}
                      src={currentCarouselPage.preview_url}
                      previewThumbSrc={currentCarouselPage.thumb_url}
                      alt={currentCarouselPage.title || `第 ${currentCarouselPage.slide_no} 页`}
                      style={{
                        width: "auto",
                        height: "auto",
                        maxWidth: "min(860px, 100%)",
                        maxHeight: "100%",
                        aspectRatio: "16 / 9",
                        objectFit: "contain",
                        background: "#FFFFFF",
                        border: "1px solid rgba(15, 23, 42, 0.08)",
                        borderRadius: 12,
                        boxShadow: "0 20px 50px -14px rgba(15, 23, 42, 0.22)",
                      }}
                    />
                  </div>
                  <button
                    type="button"
                    onClick={() => setCarouselIdx((i) => (i < carouselPages.length - 1 ? i + 1 : 0))}
                    aria-label="下一页"
                    style={{
                      position: "absolute",
                      right: 16,
                      zIndex: 4,
                      width: 38,
                      height: 38,
                      borderRadius: 999,
                      border: "1px solid rgba(15, 23, 42, 0.10)",
                      background: "rgba(255, 255, 255, 0.94)",
                      boxShadow: "0 6px 18px rgba(15, 23, 42, 0.12)",
                      color: "#0F172A",
                      display: "inline-flex",
                      alignItems: "center",
                      justifyContent: "center",
                      cursor: "pointer",
                    }}
                  >
                    <ChevronRight size={18} />
                  </button>
                </>
              ) : (
                <div style={{ fontSize: 13, color: "#64748B" }}>暂无可预览页面</div>
              )}
            </div>

            {carouselPages.length > 0 && (
              <div
                style={{
                  borderTop: "1px solid rgba(15, 23, 42, 0.08)",
                  background: "#FFFFFF",
                  padding: "12px 20px 14px",
                  display: "flex",
                  flexDirection: "column",
                  gap: 10,
                  flexShrink: 0,
                }}
              >
                <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", fontSize: 12.5, color: "#475569" }}>
                  <span style={{ fontWeight: 600, color: "#0F172A", display: "inline-flex", alignItems: "center", gap: 8 }}>
                    <span className="font-mono" style={{ fontSize: 11, padding: "2px 7px", borderRadius: 6, background: "#F1F5F9", color: "#0F172A" }}>
                      P.{String(currentCarouselPage?.slide_no || 1).padStart(2, "0")}
                    </span>
                    <span>{currentCarouselPage?.title || ""}</span>
                  </span>
                  <span style={{ fontSize: 11.5, color: "#64748B" }}>
                    {SLIDE_KIND_ZH[currentCarouselPage?.slide_type || "content"] || "正文页"} · {carouselIdx + 1} / {carouselPages.length}
                  </span>
                </div>

                {/* 10x2 Full Overview Matrix — Zero Horizontal Scroll */}
                <div className="detail-20-grid">
                  {carouselPages.map((pg, idx) => {
                    const active = idx === carouselIdx;
                    return (
                      <button
                        key={pg.slide_no}
                        type="button"
                        onClick={() => setCarouselIdx(idx)}
                        style={{
                          position: "relative",
                          width: "100%",
                          aspectRatio: "16 / 9",
                          padding: 0,
                          borderRadius: 6,
                          border: active ? "2px solid #111827" : "1px solid rgba(15, 23, 42, 0.12)",
                          boxShadow: active ? "0 0 0 2px rgba(17, 24, 39, 0.14)" : "none",
                          overflow: "hidden",
                          background: "#FFFFFF",
                          cursor: "pointer",
                          transition: "border-color 120ms ease, transform 120ms ease",
                        }}
                        title={`第 ${pg.slide_no} 页：${pg.title || ""}`}
                      >
                        <img
                          src={pg.thumb_url || pg.preview_url}
                          alt={`P${pg.slide_no}`}
                          loading="lazy"
                          style={{ width: "100%", height: "100%", objectFit: "cover", display: "block", background: "#FFFFFF" }}
                        />
                        <span
                          className="font-mono"
                          style={{
                            position: "absolute",
                            left: 3,
                            bottom: 2,
                            padding: "0 4px",
                            borderRadius: 4,
                            fontSize: 9,
                            fontWeight: 700,
                            background: active ? "#111827" : "rgba(255, 255, 255, 0.88)",
                            color: active ? "#FFFFFF" : "#334155",
                            lineHeight: "14px",
                          }}
                        >
                          {String(pg.slide_no).padStart(2, "0")}
                        </span>
                      </button>
                    );
                  })}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>,
    document.body,
  );
};
