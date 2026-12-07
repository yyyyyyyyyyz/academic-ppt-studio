import React, { useEffect, useMemo, useState } from "react";
import { createPortal } from "react-dom";
import { ArrowLeft, Check, ChevronLeft, ChevronRight, Eye, Loader2, X } from "lucide-react";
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

  const classicTemplates = useMemo(
    () => filteredTemplates.filter((t) => t.code <= "05"),
    [filteredTemplates],
  );
  const newTemplates = useMemo(
    () => filteredTemplates.filter((t) => t.code >= "06"),
    [filteredTemplates],
  );

  useEffect(() => {
    if (!open) {
      setCarouselTpl(null);
      setErrorMsg(null);
      return;
    }
    const onKey = (ev: KeyboardEvent) => {
      if (ev.key === "Escape") {
        if (carouselTpl) setCarouselTpl(null);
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
  }, [open, carouselTpl, carouselPages.length, onClose]);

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

  const getEffectivePaletteId = (tpl: NatureTemplateItem): string =>
    followCurrentPalette && currentPaletteId ? currentPaletteId : tpl.paletteId;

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

  const openCarousel = async (tpl: NatureTemplateItem) => {
    const palId = getEffectivePaletteId(tpl);
    const discKey = discipline || "general";
    setCarouselTpl(tpl);
    setErrorMsg(null);
    const cacheKey = `${tpl.templateVariant || tpl.backendPackId}::${palId}::${discKey}`;
    const cached = PAGES_CACHE.get(cacheKey);
    if (cached && cached.length > 0) {
      setCarouselPages(cached);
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
    return (
      <div
        key={tpl.id}
        style={{
          display: "flex",
          flexDirection: "column",
          border: isActive ? "1.5px solid #0F0F0F" : "1px solid rgba(15, 15, 15, 0.16)",
          borderRadius: 2,
          background: "#FFFFFF",
          overflow: "hidden",
          transition: "border-color 140ms ease, box-shadow 140ms ease",
          boxShadow: isActive ? "2px 2px 0 rgba(15, 15, 15, 0.12)" : "none",
        }}
      >
        {/* Pure-white 16:9 instant static SVG preview (zero crop, zero network stall) */}
        <button
          type="button"
          disabled={disabled}
          onClick={() => void handleApplyOrLoad(tpl)}
          title={`点击${activeDeck ? "应用" : "使用"} ${tpl.name}`}
          style={{
            border: "none",
            borderBottom: "1px solid rgba(15, 15, 15, 0.10)",
            padding: 0,
            background: "#FFFFFF",
            aspectRatio: "16 / 9",
            width: "100%",
            cursor: isBusy ? "wait" : "pointer",
            position: "relative",
            overflow: "hidden",
            display: "block",
          }}
        >
          <TemplateVectorThumbnail
            tpl={tpl}
            overridePrimary={followCurrentPalette ? activePair.primary : undefined}
            overrideSecondary={followCurrentPalette ? activePair.secondary : undefined}
          />
        </button>

        <div style={{ padding: "8px 9px 8px", display: "flex", flexDirection: "column", gap: 4, flex: 1 }}>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 4 }}>
            <span
              style={{
                fontSize: 11.5,
                fontWeight: 600,
                color: "#0F0F0F",
                overflow: "hidden",
                textOverflow: "ellipsis",
                whiteSpace: "nowrap",
              }}
              title={tpl.name}
            >
              <span className="font-mono" style={{ color: "#C4161C", fontWeight: 700, marginRight: 4, fontSize: 10 }}>
                {tpl.code}
              </span>
              {tpl.name}
            </span>
            {isActive && <Check size={12} style={{ color: "#0F0F0F", flexShrink: 0 }} />}
          </div>

          <div
            style={{
              fontSize: 10.5,
              color: "#4A4A46",
              lineHeight: 1.38,
              overflow: "hidden",
              textOverflow: "ellipsis",
              whiteSpace: "nowrap",
            }}
            title={tpl.desc}
          >
            {tpl.desc}
          </div>

          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginTop: 2 }}>
            <span style={{ display: "inline-flex", alignItems: "center", gap: 3 }}>
              <span style={{ width: 7, height: 7, background: followCurrentPalette ? activePair.primary : tpl.primary }} />
              <span style={{ width: 7, height: 7, background: followCurrentPalette ? activePair.secondary : tpl.secondary }} />
              <span style={{ width: 7, height: 7, background: followCurrentPalette ? "#D1D5DB" : tpl.tertiary }} />
            </span>
            <span className="font-mono" style={{ fontSize: 9.5, color: "#85857F" }}>
              {tpl.pageCount}P
            </span>
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: 4, marginTop: "auto", paddingTop: 6 }}>
            <button
              type="button"
              disabled={disabled}
              className={isActive ? "studio-btn-dark" : "studio-btn-ghost"}
              style={{ flex: 1, height: 25, fontSize: 11, padding: "0 6px", justifyContent: "center" }}
              onClick={() => void handleApplyOrLoad(tpl)}
            >
              {isBusy ? <Loader2 size={11} className="spin" /> : isUserOwnedDeck ? "应用" : "使用"}
            </button>
            {isUserOwnedDeck && (
              <button
                type="button"
                disabled={disabled}
                className="nav-ghost-btn"
                style={{ height: 25, padding: "0 5px", fontSize: 10.5, color: "#4A4A46" }}
                onClick={() => void handleApplyOrLoad(tpl, true)}
                title={`载入 ${tpl.name} 专属 ${tpl.pageCount} 页原创示范`}
              >
                示例
              </button>
            )}
            <button
              type="button"
              disabled={disabled}
              className="nav-ghost-btn"
              style={{ height: 25, padding: "0 5px", fontSize: 10.5, color: "#4A4A46", gap: 3 }}
              onClick={() => void openCarousel(tpl)}
              title={`预览全部 ${tpl.pageCount} 页高清版式`}
            >
              <Eye size={11} /> 预览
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
        style={{ maxWidth: 960, maxHeight: "min(760px, 90vh)", background: "#FFFFFF", backgroundColor: "#FFFFFF", opacity: 1 }}
        onClick={(e) => e.stopPropagation()}
      >
        {/* Clean Header — ZERO colored top bar */}
        <div className="studio-modal-header">
          <div style={{ display: "flex", alignItems: "center", gap: 10, minWidth: 0 }}>
            {carouselTpl && (
              <button
                type="button"
                className="studio-btn-ghost"
                style={{ height: 28, padding: "0 9px", fontSize: 11.5, gap: 4 }}
                onClick={() => setCarouselTpl(null)}
              >
                <ArrowLeft size={12.5} /> 返回全部
              </button>
            )}
            <div style={{ minWidth: 0 }}>
              <div style={{ fontSize: 15, fontWeight: 700, color: "#0F0F0F", letterSpacing: "-0.015em", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                {carouselTpl
                  ? `${carouselTpl.code} ${carouselTpl.name} · ${carouselTpl.pageCount} 页预览`
                  : "模板库（10 套）"}
              </div>
              <div style={{ fontSize: 11.5, color: "#85857F", marginTop: 1 }}>
                {carouselTpl
                  ? "支持键盘 ← / → 翻页浏览 · 原生可编辑版式与图表"
                  : "01–05 经典学术模板 + 06–08 首批高定风格（20 页专属原创示范）+ 09–10 专题模板"}
              </div>
            </div>
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: 12, flexShrink: 0 }}>
            {carouselTpl ? (
              <button
                type="button"
                className="studio-btn-dark"
                disabled={applyingId !== null}
                style={{ height: 30, padding: "0 14px", fontSize: 12, gap: 6 }}
                onClick={() => void handleApplyOrLoad(carouselTpl)}
              >
                {applyingId === carouselTpl.id && <Loader2 size={12} className="spin" />}
                {isUserOwnedDeck ? "应用到当前文稿" : "载入此套示范"}
              </button>
            ) : (
              <label
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  gap: 7,
                  cursor: "pointer",
                  fontSize: 12,
                  color: "#4A4A46",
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
                    width: 30,
                    height: 16,
                    borderRadius: 2,
                    border: "1px solid #0F0F0F",
                    background: followCurrentPalette ? "#0F0F0F" : "#ECECE8",
                    position: "relative",
                    cursor: "pointer",
                    transition: "background-color 140ms ease",
                    padding: 0,
                    flexShrink: 0,
                  }}
                >
                  <span
                    style={{
                      position: "absolute",
                      top: 1.5,
                      left: followCurrentPalette ? 14 : 1.5,
                      width: 11,
                      height: 11,
                      borderRadius: 1,
                      background: "#FFFFFF",
                      transition: "left 140ms ease",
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
              <X size={15} />
            </button>
          </div>
        </div>

        {/* Category Filter Bar */}
        {!carouselTpl && (
          <div
            style={{
              padding: "9px 20px",
              borderBottom: "1px solid rgba(15, 15, 15, 0.10)",
              background: "#F6F6F3",
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              gap: 12,
              flexShrink: 0,
            }}
          >
            <div style={{ display: "inline-flex", alignItems: "center", gap: 5, flexWrap: "wrap" }}>
              {GALLERY_CATEGORY_TABS.map((tab) => {
                const active = category === tab.id;
                return (
                  <button
                    key={tab.id}
                    type="button"
                    onClick={() => setCategory(tab.id)}
                    style={{
                      height: 26,
                      padding: "0 10px",
                      borderRadius: 2,
                      border: active ? "1px solid #0F0F0F" : "1px solid rgba(15, 15, 15, 0.16)",
                      background: active ? "#0F0F0F" : "#FFFFFF",
                      color: active ? "#FFFFFF" : "#4A4A46",
                      fontSize: 11.5,
                      fontWeight: 500,
                      cursor: "pointer",
                      fontVariantNumeric: "tabular-nums",
                    }}
                  >
                    {tab.label} ({categoryCounts[tab.id]})
                  </button>
                );
              })}
            </div>
            {followCurrentPalette && (
              <span className="font-mono" style={{ display: "inline-flex", alignItems: "center", gap: 6, fontSize: 10.5, color: "#4A4A46", whiteSpace: "nowrap" }}>
                <span style={{ width: 8, height: 8, background: activePair.primary }} />
                <span style={{ width: 8, height: 8, background: activePair.secondary }} />
                已同步 {activePair.primary}
              </span>
            )}
          </div>
        )}

        {errorMsg && (
          <div
            style={{
              padding: "8px 20px",
              background: "#FEF2F2",
              borderBottom: "1px solid #FECACA",
              color: "#B91C1C",
              fontSize: 12,
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              gap: 8,
            }}
          >
            <span>{errorMsg}</span>
            <button type="button" onClick={() => setErrorMsg(null)} style={{ border: "none", background: "transparent", color: "#B91C1C", cursor: "pointer", fontSize: 14 }}>
              ×
            </button>
          </div>
        )}

        {/* Body */}
        {!carouselTpl ? (
          <div style={{ flex: 1, minHeight: 0, overflowY: "auto", padding: "16px 20px 20px", background: "#FFFFFF", display: "flex", flexDirection: "column", gap: 18 }}>
            {classicTemplates.length > 0 && (
              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                <div style={{ display: "flex", alignItems: "baseline", justifyContent: "space-between", borderBottom: "1px solid rgba(15, 15, 15, 0.12)", paddingBottom: 5 }}>
                  <span style={{ fontSize: 12, fontWeight: 700, color: "#0F0F0F", display: "inline-flex", alignItems: "center", gap: 6 }}>
                    <span className="font-mono" style={{ fontSize: 10, color: "#C4161C" }}>01–05</span>
                    原版经典模板 · 完整 20 页结构（纯白画布）
                  </span>
                  <span className="font-mono" style={{ fontSize: 10, color: "#85857F" }}>CLASSIC SUITES</span>
                </div>
                <div className="template-gallery-5col">
                  {classicTemplates.map(renderCard)}
                </div>
              </div>
            )}

            {newTemplates.length > 0 && (
              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                <div style={{ display: "flex", alignItems: "baseline", justifyContent: "space-between", borderBottom: "1px solid rgba(15, 15, 15, 0.12)", paddingBottom: 5 }}>
                  <span style={{ fontSize: 12, fontWeight: 700, color: "#0F0F0F", display: "inline-flex", alignItems: "center", gap: 6 }}>
                    <span className="font-mono" style={{ fontSize: 10, color: "#C4161C" }}>06–10</span>
                    高定视觉模板（06–08 全新 20 页）+ 专题白皮书（09–10）
                  </span>
                  <span className="font-mono" style={{ fontSize: 10, color: "#85857F" }}>ATELIER & DATA SUITES</span>
                </div>
                <div
                  style={{
                    display: "grid",
                    gridTemplateColumns:
                      newTemplates.length >= 5
                        ? "repeat(5, minmax(0, 1fr))"
                        : "repeat(auto-fill, minmax(175px, 1fr))",
                    gap: 12,
                    alignItems: "start",
                  }}
                >
                  {newTemplates.map(renderCard)}
                </div>
              </div>
            )}
          </div>
        ) : (
          /* Full Multi-Page HD Carousel */
          <div style={{ flex: 1, minHeight: 0, display: "flex", flexDirection: "column", background: "#ECECE8" }}>
            <div style={{ flex: 1, minHeight: 0, display: "flex", alignItems: "center", justifyContent: "center", padding: "14px 56px", position: "relative", overflow: "hidden" }}>
              {loadingCarousel ? (
                <div style={{ display: "inline-flex", alignItems: "center", gap: 8, fontSize: 12.5, color: "#4A4A46" }}>
                  <Loader2 size={15} className="spin" />
                  <span>正在生成 {carouselTpl.pageCount} 页实景预览…</span>
                </div>
              ) : currentCarouselPage ? (
                <>
                  <button
                    type="button"
                    className="studio-btn-ghost"
                    style={{ position: "absolute", left: 14, zIndex: 4, width: 32, height: 32, padding: 0, justifyContent: "center", background: "#FFFFFF" }}
                    onClick={() => setCarouselIdx((i) => (i > 0 ? i - 1 : carouselPages.length - 1))}
                    aria-label="上一页"
                  >
                    <ChevronLeft size={16} />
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
                        maxWidth: "min(760px, 100%)",
                        maxHeight: "100%",
                        aspectRatio: "16 / 9",
                        objectFit: "contain",
                        background: "#FFFFFF",
                        border: "1px solid rgba(15, 15, 15, 0.2)",
                        borderRadius: 2,
                        boxShadow: "0 12px 32px -12px rgba(15, 15, 15, 0.24)",
                      }}
                    />
                  </div>
                  <button
                    type="button"
                    className="studio-btn-ghost"
                    style={{ position: "absolute", right: 14, zIndex: 4, width: 32, height: 32, padding: 0, justifyContent: "center", background: "#FFFFFF" }}
                    onClick={() => setCarouselIdx((i) => (i < carouselPages.length - 1 ? i + 1 : 0))}
                    aria-label="下一页"
                  >
                    <ChevronRight size={16} />
                  </button>
                </>
              ) : (
                <div style={{ fontSize: 13, color: "#4A4A46" }}>暂无可预览页面</div>
              )}
            </div>

            {carouselPages.length > 0 && (
              <div
                style={{
                  borderTop: "1px solid rgba(15, 15, 15, 0.14)",
                  background: "#FFFFFF",
                  padding: "10px 16px",
                  display: "flex",
                  flexDirection: "column",
                  gap: 8,
                  flexShrink: 0,
                }}
              >
                <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", fontSize: 12, color: "#4A4A46" }}>
                  <span style={{ fontWeight: 600, color: "#0F0F0F" }}>
                    <span className="font-mono" style={{ color: "#C4161C", marginRight: 6 }}>
                      #{String(currentCarouselPage?.slide_no || 1).padStart(2, "0")}
                    </span>
                    {currentCarouselPage?.title || ""}
                  </span>
                  <span className="font-mono" style={{ fontSize: 11, color: "#85857F" }}>
                    {SLIDE_KIND_ZH[currentCarouselPage?.slide_type || "content"] || "正文页"} · {carouselIdx + 1} / {carouselPages.length}
                  </span>
                </div>
                <div style={{ display: "flex", gap: 6, overflowX: "auto", paddingBottom: 2 }}>
                  {carouselPages.map((pg, idx) => {
                    const active = idx === carouselIdx;
                    return (
                      <button
                        key={pg.slide_no}
                        type="button"
                        onClick={() => setCarouselIdx(idx)}
                        style={{
                          width: 72,
                          aspectRatio: "16 / 9",
                          flexShrink: 0,
                          padding: 0,
                          borderRadius: 2,
                          border: active ? "2px solid #C4161C" : "1px solid rgba(15, 15, 15, 0.16)",
                          overflow: "hidden",
                          background: "#FFFFFF",
                          cursor: "pointer",
                        }}
                        title={`#${pg.slide_no} ${pg.title || ""}`}
                      >
                        <img
                          src={pg.thumb_url || pg.preview_url}
                          alt={`P${pg.slide_no}`}
                          loading="lazy"
                          style={{ width: "100%", height: "100%", objectFit: "contain", display: "block", background: "#FFFFFF" }}
                        />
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
