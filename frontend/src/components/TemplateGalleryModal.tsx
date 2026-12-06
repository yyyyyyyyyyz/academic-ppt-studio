import React, { useEffect, useMemo, useState } from "react";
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
  currentPaletteId: string;
  discipline: string;
  onTemplateSelected?: (packId: TemplatePackId, paletteId: string) => void;
  onSkeletonLoaded: (res: {
    deck_spec: DeckSpec;
    artifact_urls: Record<string, string>;
    asset_urls: Record<string, AssetUrlBundle>;
  }) => void;
  onPackApplied: (res: {
    deck_spec: DeckSpec;
    artifact_urls: Record<string, string>;
    asset_urls: Record<string, AssetUrlBundle>;
  }) => void;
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

  // Optional 20-page HD carousel view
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

  const handleApplyOrLoad = async (tpl: NatureTemplateItem) => {
    if (applyingId) return;
    const palId = getEffectivePaletteId(tpl);
    setApplyingId(tpl.id);
    setErrorMsg(null);
    try {
      onTemplateSelected?.(tpl.backendPackId, palId);
      if (activeDeck) {
        const deckWithStyle: DeckSpec = {
          ...activeDeck,
          meta: {
            ...activeDeck.meta,
            cover_template: tpl.coverTemplate,
            design_style: tpl.designStyle,
          },
        };
        const res = await applyTemplatePack(deckWithStyle, tpl.backendPackId, palId, false);
        onPackApplied(res);
      } else {
        const res = await loadTemplateSkeleton(tpl.backendPackId, palId, discipline || "general");
        onSkeletonLoaded(res);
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
    const cacheKey = `${tpl.backendPackId}::${palId}::${discKey}`;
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
      const res = await previewTemplatePack(tpl.backendPackId, palId, discKey);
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

  return (
    <div
      onClick={onClose}
      style={{
        position: "fixed",
        inset: 0,
        zIndex: 90,
        background: "rgba(15, 23, 42, 0.28)",
        backdropFilter: "blur(4px)",
        WebkitBackdropFilter: "blur(4px)",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        padding: 20,
        animation: "modalBackdropIn 160ms ease-out",
      }}
    >
      <div
        onClick={(e) => e.stopPropagation()}
        style={{
          width: "min(960px, 96vw)",
          maxHeight: "min(740px, 90vh)",
          background: "#FFFFFF",
          border: "1px solid #E5E7EB",
          borderRadius: 12,
          boxShadow: "0 24px 64px -16px rgba(15, 23, 42, 0.22)",
          display: "flex",
          flexDirection: "column",
          overflow: "hidden",
          animation: "modalShellIn 160ms ease-out",
        }}
      >
        {/* Header (strictly white + 1px hairline, zero colored top bar) */}
        <div
          style={{
            padding: "16px 20px",
            borderBottom: "1px solid #E5E7EB",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            gap: 12,
            flexShrink: 0,
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: 10, minWidth: 0 }}>
            {carouselTpl && (
              <button
                type="button"
                className="studio-btn-ghost"
                style={{ height: 30, padding: "0 10px", fontSize: 12, gap: 5 }}
                onClick={() => setCarouselTpl(null)}
              >
                <ArrowLeft size={13} /> 返回全部
              </button>
            )}
            <div style={{ minWidth: 0 }}>
              <div style={{ fontSize: 15, fontWeight: 600, color: "#111827", letterSpacing: "-0.015em", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                {carouselTpl ? `${carouselTpl.code} ${carouselTpl.name} · 20 页预览` : "模板库"}
              </div>
              <div style={{ fontSize: 12, color: "#6B7280", marginTop: 1 }}>
                {carouselTpl
                  ? "支持键盘 ← / → 翻页浏览全部版式"
                  : "10 套纯白无框 Nature 风格 · 16:9 原生可编辑"}
              </div>
            </div>
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: 12, flexShrink: 0 }}>
            {carouselTpl ? (
              <button
                type="button"
                className="studio-btn-dark"
                disabled={applyingId !== null}
                style={{ height: 32, padding: "0 14px", fontSize: 12, gap: 6 }}
                onClick={() => void handleApplyOrLoad(carouselTpl)}
              >
                {applyingId === carouselTpl.id && <Loader2 size={13} className="spin" />}
                {activeDeck ? "应用此模板" : "使用此模板"}
              </button>
            ) : (
              <label
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  gap: 8,
                  cursor: "pointer",
                  fontSize: 12,
                  color: "#4B5563",
                  userSelect: "none",
                }}
                title="开启后所有模板缩略图与导出均沿用当前全局配色"
              >
                <button
                  type="button"
                  role="switch"
                  aria-checked={followCurrentPalette}
                  onClick={() => setFollowCurrentPalette((v) => !v)}
                  style={{
                    width: 32,
                    height: 18,
                    borderRadius: 999,
                    border: "none",
                    background: followCurrentPalette ? "#18181B" : "#D1D5DB",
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
                      top: 2,
                      left: followCurrentPalette ? 16 : 2,
                      width: 14,
                      height: 14,
                      borderRadius: 999,
                      background: "#FFFFFF",
                      boxShadow: "0 1px 2px rgba(0,0,0,0.16)",
                      transition: "left 150ms ease",
                    }}
                  />
                </button>
                <span style={{ whiteSpace: "nowrap" }}>跟随当前配色</span>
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

        {/* Category Filter Strip (Overview Mode Only) */}
        {!carouselTpl && (
          <div
            style={{
              padding: "10px 20px",
              borderBottom: "1px solid #F3F4F6",
              background: "#FAFAFA",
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
                      height: 28,
                      padding: "0 11px",
                      borderRadius: 999,
                      border: active ? "1px solid #18181B" : "1px solid #E5E7EB",
                      background: active ? "#18181B" : "#FFFFFF",
                      color: active ? "#FFFFFF" : "#4B5563",
                      fontSize: 12,
                      fontWeight: 500,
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
              <span style={{ display: "inline-flex", alignItems: "center", gap: 6, fontSize: 11.5, color: "#6B7280", whiteSpace: "nowrap" }}>
                <span style={{ width: 8, height: 8, borderRadius: 99, background: activePair.primary }} />
                <span style={{ width: 8, height: 8, borderRadius: 99, background: activePair.secondary }} />
                已同步当前配色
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
            <button
              type="button"
              onClick={() => setErrorMsg(null)}
              style={{ border: "none", background: "transparent", color: "#B91C1C", cursor: "pointer", fontSize: 14 }}
            >
              ×
            </button>
          </div>
        )}

        {/* Body */}
        {!carouselTpl ? (
          <div style={{ flex: 1, minHeight: 0, overflowY: "auto", padding: 20, background: "#FFFFFF" }}>
            <div
              style={{
                display: "grid",
                gridTemplateColumns:
                  filteredTemplates.length >= 5
                    ? "repeat(5, minmax(0, 1fr))"
                    : "repeat(auto-fill, minmax(195px, 1fr))",
                columnGap: 14,
                rowGap: 18,
              }}
            >
              {filteredTemplates.map((tpl) => {
                const isActive =
                  activeDeck?.meta.template_pack_id === tpl.backendPackId &&
                  activeDeck?.meta.cover_template === tpl.coverTemplate;
                const isBusy = applyingId === tpl.id;
                const disabled = applyingId !== null;
                return (
                  <div
                    key={tpl.id}
                    style={{
                      display: "flex",
                      flexDirection: "column",
                      border: isActive ? "1.5px solid #18181B" : "1px solid #E5E7EB",
                      borderRadius: 10,
                      background: "#FFFFFF",
                      overflow: "hidden",
                      transition: "border-color 150ms ease, box-shadow 150ms ease",
                    }}
                  >
                    {/* Pure-white 16:9 instant static SVG preview */}
                    <button
                      type="button"
                      disabled={disabled}
                      onClick={() => void handleApplyOrLoad(tpl)}
                      title={`点击${activeDeck ? "应用" : "使用"} ${tpl.name}`}
                      style={{
                        border: "none",
                        borderBottom: "1px solid #F3F4F6",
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

                    <div style={{ padding: "10px 10px 9px", display: "flex", flexDirection: "column", gap: 4, flex: 1 }}>
                      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 4 }}>
                        <span
                          style={{
                            fontSize: 12,
                            fontWeight: 600,
                            color: "#111827",
                            overflow: "hidden",
                            textOverflow: "ellipsis",
                            whiteSpace: "nowrap",
                          }}
                          title={tpl.name}
                        >
                          <span style={{ color: "#9CA3AF", fontWeight: 500, marginRight: 4, fontVariantNumeric: "tabular-nums" }}>
                            {tpl.code}
                          </span>
                          {tpl.name}
                        </span>
                        {isActive && <Check size={12} style={{ color: "#18181B", flexShrink: 0 }} />}
                      </div>

                      <div
                        style={{
                          fontSize: 10.5,
                          color: "#6B7280",
                          lineHeight: 1.4,
                          overflow: "hidden",
                          textOverflow: "ellipsis",
                          whiteSpace: "nowrap",
                        }}
                        title={tpl.desc}
                      >
                        {tpl.desc}
                      </div>

                      {/* Tiny palette swatch dots + category */}
                      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginTop: 2 }}>
                        <span style={{ display: "inline-flex", alignItems: "center", gap: 4 }}>
                          <span style={{ width: 7, height: 7, borderRadius: 99, background: followCurrentPalette ? activePair.primary : tpl.primary }} />
                          <span style={{ width: 7, height: 7, borderRadius: 99, background: followCurrentPalette ? activePair.secondary : tpl.secondary }} />
                          <span style={{ width: 7, height: 7, borderRadius: 99, background: followCurrentPalette ? "#D1D5DB" : tpl.tertiary }} />
                        </span>
                        <span style={{ fontSize: 10, color: "#9CA3AF" }}>{tpl.categoryLabel}</span>
                      </div>

                      {/* Action bar */}
                      <div style={{ display: "flex", alignItems: "center", gap: 6, marginTop: "auto", paddingTop: 6 }}>
                        <button
                          type="button"
                          disabled={disabled}
                          className={isActive ? "studio-btn-dark" : "studio-btn-ghost"}
                          style={{ flex: 1, height: 26, fontSize: 11, padding: "0 8px", justifyContent: "center" }}
                          onClick={() => void handleApplyOrLoad(tpl)}
                        >
                          {isBusy ? <Loader2 size={11} className="spin" /> : activeDeck ? "应用" : "使用"}
                        </button>
                        <button
                          type="button"
                          disabled={disabled}
                          className="nav-ghost-btn"
                          style={{ height: 26, padding: "0 6px", fontSize: 10.5, color: "#6B7280", gap: 3 }}
                          onClick={() => void openCarousel(tpl)}
                          title="预览 20 页高清版式"
                        >
                          <Eye size={11} /> 预览
                        </button>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        ) : (
          /* 20-Page HD Carousel */
          <div style={{ flex: 1, minHeight: 0, display: "flex", flexDirection: "column", background: "#F7F8FA" }}>
            <div style={{ flex: 1, minHeight: 0, display: "flex", alignItems: "center", justifyContent: "center", padding: "16px 24px", position: "relative" }}>
              {loadingCarousel ? (
                <div style={{ display: "inline-flex", alignItems: "center", gap: 8, fontSize: 13, color: "#6B7280" }}>
                  <Loader2 size={16} className="spin" />
                  <span>正在生成 20 页高清预览…</span>
                </div>
              ) : currentCarouselPage ? (
                <>
                  <button
                    type="button"
                    className="studio-btn-ghost"
                    style={{ position: "absolute", left: 16, width: 34, height: 34, padding: 0, borderRadius: 999, justifyContent: "center" }}
                    onClick={() => setCarouselIdx((i) => (i > 0 ? i - 1 : carouselPages.length - 1))}
                    aria-label="上一页"
                  >
                    <ChevronLeft size={16} />
                  </button>
                  <div
                    style={{
                      width: "min(760px, 84%)",
                      aspectRatio: "16 / 9",
                      background: "#FFFFFF",
                      border: "1px solid #E5E7EB",
                      borderRadius: 8,
                      overflow: "hidden",
                      boxShadow: "0 8px 28px rgba(15, 23, 42, 0.08)",
                    }}
                  >
                    <SmoothSlideImage
                      src={currentCarouselPage.preview_url}
                      alt={currentCarouselPage.title || `第 ${currentCarouselPage.slide_no} 页`}
                    />
                  </div>
                  <button
                    type="button"
                    className="studio-btn-ghost"
                    style={{ position: "absolute", right: 16, width: 34, height: 34, padding: 0, borderRadius: 999, justifyContent: "center" }}
                    onClick={() => setCarouselIdx((i) => (i < carouselPages.length - 1 ? i + 1 : 0))}
                    aria-label="下一页"
                  >
                    <ChevronRight size={16} />
                  </button>
                </>
              ) : (
                <div style={{ fontSize: 13, color: "#6B7280" }}>暂无可预览页面</div>
              )}
            </div>

            {carouselPages.length > 0 && (
              <div
                style={{
                  borderTop: "1px solid #E5E7EB",
                  background: "#FFFFFF",
                  padding: "10px 16px",
                  display: "flex",
                  flexDirection: "column",
                  gap: 8,
                  flexShrink: 0,
                }}
              >
                <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", fontSize: 12, color: "#4B5563" }}>
                  <span style={{ fontWeight: 500, color: "#111827" }}>
                    #{String(currentCarouselPage?.slide_no || 1).padStart(2, "0")} {currentCarouselPage?.title || ""}
                  </span>
                  <span style={{ color: "#6B7280", fontVariantNumeric: "tabular-nums" }}>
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
                          borderRadius: 5,
                          border: active ? "2px solid #18181B" : "1px solid #E5E7EB",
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
                          style={{ width: "100%", height: "100%", objectFit: "cover", display: "block" }}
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
    </div>
  );
};
