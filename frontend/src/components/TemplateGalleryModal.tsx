import React, { useEffect, useState } from "react";
import { ArrowLeft, Check, ChevronLeft, ChevronRight, LayoutGrid, Loader2, Sparkles, X } from "lucide-react";
import type {
  AssetUrlBundle,
  DeckSpec,
  PaletteInfo,
  TemplatePackId,
  TemplatePreviewPage,
} from "../types/deckSpec";
import { MORANDI_EDITORIAL_PRESETS } from "../types/deckSpec";
import {
  applyTemplatePack,
  fetchTemplateShowcaseGrid,
  loadTemplateSkeleton,
  previewTemplatePack,
} from "../api/client";
import type { TemplateShowcaseGridItem } from "../api/client";
import { SmoothSlideImage } from "./SmoothSlideImage";
import { StudioSelect } from "./StudioSelect";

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

const COMPACT_PACK_LABELS: Record<TemplatePackId, { code: string; name: string; tag: string }> = {
  editorial_precision: { code: "01", name: "典藏蓝", tag: "经典标尺线" },
  modular_defense: { code: "02", name: "菱徽极简白", tag: "节点导轨" },
  executive_minimal: { code: "03", name: "倒梯形顶栏", tag: "斜切徽章" },
  journal_2026_tabs: { code: "04", name: "胶囊页签", tag: "悬浮药丸" },
  sidebar_arch_curve: { code: "05", name: "拱顶侧栏", tag: "拱顶侧栏" },
};

const GALLERY_DISCIPLINE_TABS: Array<{ id: string; label: string }> = [
  { id: "general", label: "全学科通用" },
  { id: "cs_engineering", label: "计算 AI" },
  { id: "bio_life", label: "生命科学" },
  { id: "clinical_med", label: "临床医学" },
  { id: "materials_energy", label: "材料能源" },
  { id: "social_econ", label: "经管社科" },
  { id: "chem_pharma", label: "化学药学" },
];

const SLIDE_KIND_ZH: Record<string, string> = {
  cover: "封面首页",
  toc: "目录总览",
  part_divider: "章节过渡页",
  closing: "致谢尾页",
  content: "正文与图表页",
};

const STATIC_FALLBACK_PACKS: TemplateShowcaseGridItem[] = [
  {
    id: "editorial_precision",
    name: "开题答辩 · 典藏蓝",
    short_title: "典藏蓝",
    subtitle: "雾岚深蓝 · 顶部章节导航",
    recommended_palette_id: "custom_2E475D_7D96A8",
    active_palette_id: "custom_2E475D_7D96A8",
    signature_colors: ["#2E475D", "#7D96A8", "#B5C5D1"],
    page_count: 20,
    cover_slide: null,
    mini_slides: [],
    all_pages: [],
  },
  {
    id: "modular_defense",
    name: "硕博答辩 · 菱徽极简白",
    short_title: "菱徽极简白",
    subtitle: "暮紫灰岚 · 菱形节点导轨",
    recommended_palette_id: "custom_5B4E6E_9E93B0",
    active_palette_id: "custom_5B4E6E_9E93B0",
    signature_colors: ["#5B4E6E", "#9E93B0", "#CBC5D6"],
    page_count: 20,
    cover_slide: null,
    mini_slides: [],
    all_pages: [],
  },
  {
    id: "executive_minimal",
    name: "课题汇报 · 倒梯形顶栏",
    short_title: "倒梯形顶栏",
    subtitle: "檀棕绛灰 · 悬垂倒梯形",
    recommended_palette_id: "custom_7A4A48_B08A7E",
    active_palette_id: "custom_7A4A48_B08A7E",
    signature_colors: ["#7A4A48", "#B08A7E", "#D6BEB6"],
    page_count: 20,
    cover_slide: null,
    mini_slides: [],
    all_pages: [],
  },
  {
    id: "journal_2026_tabs",
    name: "顶刊 2026 · 胶囊页签",
    short_title: "胶囊页签",
    subtitle: "苍松雾绿 · 悬浮圆角页签",
    recommended_palette_id: "custom_3A5B56_7E9E97",
    active_palette_id: "custom_3A5B56_7E9E97",
    signature_colors: ["#3A5B56", "#7E9E97", "#B8CCC7"],
    page_count: 20,
    cover_slide: null,
    mini_slides: [],
    all_pages: [],
  },
  {
    id: "sidebar_arch_curve",
    name: "学位终辩 · 拱顶侧栏",
    short_title: "拱顶侧栏",
    subtitle: "暖岩砂金 · 左侧拱顶导航",
    recommended_palette_id: "custom_6E5B43_B49D7E",
    active_palette_id: "custom_6E5B43_B49D7E",
    signature_colors: ["#6E5B43", "#B49D7E", "#D7C8B5"],
    page_count: 20,
    cover_slide: null,
    mini_slides: [],
    all_pages: [],
  },
];

const TemplateMiniCoverWireframe: React.FC<{ packId: TemplatePackId; primary: string; secondary: string; name: string }> = ({
  packId,
  primary,
  secondary,
  name,
}) => {
  if (packId === "sidebar_arch_curve") {
    return (
      <div style={{ width: "100%", height: "100%", background: "#FFFFFF", display: "grid", gridTemplateColumns: "22% 78%", position: "relative" }}>
        <div style={{ background: primary, display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center", gap: 3, padding: 3 }}>
          <div style={{ width: 8, height: 8, borderRadius: 99, border: "1.5px solid #FFFFFF" }} />
          <div style={{ width: "60%", height: 2, background: "rgba(255,255,255,0.65)", borderRadius: 1 }} />
          <div style={{ width: "48%", height: 2, background: "rgba(255,255,255,0.38)", borderRadius: 1 }} />
        </div>
        <div style={{ padding: "12% 10%", display: "flex", flexDirection: "column", justifyContent: "center", gap: 4 }}>
          <div style={{ width: "36%", height: 2.5, background: secondary, borderRadius: 1 }} />
          <div style={{ fontSize: 8.5, fontWeight: 700, color: primary, lineHeight: 1.2 }}>{name}</div>
          <div style={{ width: "78%", height: 2, background: "#E2E0D8", borderRadius: 1 }} />
          <div style={{ width: "54%", height: 2, background: "#ECEAE3", borderRadius: 1 }} />
        </div>
      </div>
    );
  }
  if (packId === "executive_minimal") {
    return (
      <div style={{ width: "100%", height: "100%", background: "#FFFFFF", display: "flex", flexDirection: "column", justifyContent: "space-between" }}>
        <div style={{ height: "18%", background: primary, display: "flex", alignItems: "center", justifyContent: "center" }}>
          <div style={{ width: "34%", height: 3, background: "rgba(255,255,255,0.8)", borderRadius: 1 }} />
        </div>
        <div style={{ padding: "0 10%", textAlign: "center", display: "flex", flexDirection: "column", alignItems: "center", gap: 3 }}>
          <div style={{ fontSize: 8.5, fontWeight: 700, color: primary }}>{name}</div>
          <div style={{ width: "44%", height: 1.5, background: secondary }} />
          <div style={{ width: "72%", height: 2, background: "#E5E2DA", borderRadius: 1 }} />
        </div>
        <div style={{ height: "15%", background: primary, opacity: 0.92 }} />
      </div>
    );
  }
  if (packId === "modular_defense") {
    return (
      <div style={{ width: "100%", height: "100%", background: "#F7F6F3", display: "flex", flexDirection: "column", justifyContent: "space-between" }}>
        <div style={{ flex: 1, margin: "6% 6% 0", background: "#FFFFFF", borderRadius: 4, border: "1px solid #E5E2DA", display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 3 }}>
          <div style={{ width: 6, height: 6, background: secondary, transform: "rotate(45deg)" }} />
          <div style={{ fontSize: 8.5, fontWeight: 700, color: primary }}>{name}</div>
          <div style={{ width: "62%", height: 2, background: "#E5E2DA", borderRadius: 1 }} />
        </div>
        <div style={{ height: "24%", background: primary }} />
      </div>
    );
  }
  if (packId === "journal_2026_tabs") {
    return (
      <div style={{ width: "100%", height: "100%", background: "#FAFAF8", padding: "7%", display: "flex", flexDirection: "column", justifyContent: "space-between" }}>
        <div style={{ display: "flex", gap: 2 }}>
          {[0, 1, 2, 3].map((t) => (
            <div key={t} style={{ flex: 1, height: 4, borderRadius: 99, background: t === 0 ? primary : "#E4E1D8" }} />
          ))}
        </div>
        <div style={{ flex: 1, marginTop: 4, background: primary, borderRadius: 4, padding: "8% 9%", display: "flex", flexDirection: "column", justifyContent: "center", gap: 3 }}>
          <div style={{ width: "32%", height: 2, background: secondary, borderRadius: 1 }} />
          <div style={{ fontSize: 8.5, fontWeight: 700, color: "#FFFFFF" }}>{name}</div>
          <div style={{ width: "68%", height: 2, background: "rgba(255,255,255,0.45)", borderRadius: 1 }} />
        </div>
      </div>
    );
  }
  return (
    <div style={{ width: "100%", height: "100%", background: "#FAFAF8", display: "flex", flexDirection: "column", justifyContent: "space-between" }}>
      <div style={{ flex: 1, margin: "5% 5% 0", background: "#FFFFFF", border: "1px solid #DCE2EA", borderRadius: 2, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 3 }}>
        <div style={{ fontSize: 8.5, fontWeight: 700, color: primary }}>{name}</div>
        <div style={{ width: "34%", height: 1.5, background: secondary }} />
        <div style={{ width: "64%", height: 2, background: "#E5E2DA", borderRadius: 1 }} />
      </div>
      <div style={{ height: "2%", background: secondary }} />
      <div style={{ height: "20%", background: primary }} />
    </div>
  );
};

const TemplateMiniInnerWireframe: React.FC<{ idx: number; primary: string; secondary: string }> = ({ idx, primary, secondary }) => (
  <div style={{ width: "100%", height: "100%", background: "#FFFFFF", display: "flex", flexDirection: "column", padding: 2.5, gap: 2 }}>
    <div style={{ height: "18%", background: idx === 1 ? primary : `${primary}1A`, borderRadius: 1, display: "flex", alignItems: "center", padding: "0 2px", gap: 1.5 }}>
      <div style={{ width: "30%", height: 1.5, background: idx === 1 ? "#FFFFFF" : primary, borderRadius: 1 }} />
      <div style={{ width: "18%", height: 1.5, background: secondary, borderRadius: 1, opacity: 0.7 }} />
    </div>
    {idx === 0 ? (
      <div style={{ flex: 1, display: "grid", gridTemplateColumns: "1fr 1fr", gap: 2 }}>
        {[0, 1, 2, 3].map((k) => (
          <div key={k} style={{ background: "#F4F2EC", borderLeft: `1.5px solid ${k === 0 ? primary : secondary}`, borderRadius: 0.5 }} />
        ))}
      </div>
    ) : idx === 1 ? (
      <div style={{ flex: 1, display: "flex", alignItems: "center", justifyContent: "center", flexDirection: "column", gap: 1.5 }}>
        <div style={{ width: "42%", height: 2, background: primary, borderRadius: 1 }} />
        <div style={{ width: "26%", height: 1.5, background: secondary, borderRadius: 1 }} />
      </div>
    ) : (
      <div style={{ flex: 1, display: "grid", gridTemplateColumns: "44% 56%", gap: 2 }}>
        <div style={{ display: "flex", flexDirection: "column", gap: 1.5, justifyContent: "center" }}>
          <div style={{ height: 2, background: primary, width: "85%" }} />
          <div style={{ height: 1.5, background: "#D8D3C8", width: "92%" }} />
          <div style={{ height: 1.5, background: "#E5E2DA", width: "74%" }} />
        </div>
        <div style={{ background: "#F4F2EC", borderRadius: 1, display: "flex", alignItems: "flex-end", justifyContent: "space-around", padding: "2px 2px 1.5px" }}>
          <div style={{ width: "18%", height: "42%", background: secondary }} />
          <div style={{ width: "18%", height: "64%", background: `${primary}99` }} />
          <div style={{ width: "18%", height: "86%", background: primary }} />
        </div>
      </div>
    )}
  </div>
);

// Module-level static cache so reopening the template modal is 0ms instant
const GRID_CACHE = new Map<string, TemplateShowcaseGridItem[]>();
const PAGES_CACHE = new Map<string, TemplatePreviewPage[]>();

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
  const [packs, setPacks] = useState<TemplateShowcaseGridItem[]>(() => GRID_CACHE.get("general::__rec__") || STATIC_FALLBACK_PACKS);
  const [paletteMode, setPaletteMode] = useState<"recommended" | "override">("recommended");
  const [overridePaletteId, setOverridePaletteId] = useState<string>(
    currentPaletteId || "custom_2E475D_7D96A8",
  );
  const [selectedDisc, setSelectedDisc] = useState<string>("general");
  const [loadingGrid, setLoadingGrid] = useState(false);
  const [retryTick, setRetryTick] = useState(0);

  // 20-page HD Carousel Lightbox state
  const [carouselPack, setCarouselPack] = useState<TemplateShowcaseGridItem | null>(null);
  const [carouselPages, setCarouselPages] = useState<TemplatePreviewPage[]>([]);
  const [carouselIdx, setCarouselIdx] = useState<number>(0);
  const [loadingCarousel, setLoadingCarousel] = useState(false);

  const [applyingKey, setApplyingKey] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setCarouselPack(null);
    setOverridePaletteId(activeDeck?.meta.palette_id || currentPaletteId || "custom_2E475D_7D96A8");
    // Always open on pre-warmed universal showcase first so 5 template cards never stall waiting on cold rendering
    setSelectedDisc("general");
  }, [open, activeDeck?.meta.palette_id, currentPaletteId, discipline]);

  useEffect(() => {
    if (!open) return;
    let cancelled = false;
    const palKey = paletteMode === "override" ? overridePaletteId : "__rec__";
    const cacheKey = `${selectedDisc}::${palKey}`;
    const cached = GRID_CACHE.get(cacheKey);
    if (cached) {
      setPacks(cached);
      setLoadingGrid(false);
      setErrorMsg(null);
      return;
    }

    // Show cached general grid or crisp static architectural wireframes immediately (0ms, never empty spinning!)
    const warmFallback = GRID_CACHE.get("general::__rec__");
    setPacks(
      paletteMode === "recommended" && warmFallback
        ? warmFallback
        : STATIC_FALLBACK_PACKS.map((p) => {
            if (paletteMode !== "override") return p;
            const found = MORANDI_EDITORIAL_PRESETS.find((mp) => mp.id.toLowerCase() === overridePaletteId.toLowerCase());
            return {
              ...p,
              active_palette_id: overridePaletteId,
              signature_colors: found ? [found.primary, found.accent, found.swatches[3]] : p.signature_colors,
            };
          }),
    );

    setLoadingGrid(true);
    setErrorMsg(null);
    const timeoutId = window.setTimeout(() => {
      if (!cancelled) {
        setLoadingGrid(false);
        setErrorMsg("高清缩略图加载较慢，已显示版式示意；可直接应用模板或点击重试。");
      }
    }, 18000);

    fetchTemplateShowcaseGrid(selectedDisc, paletteMode === "override" ? overridePaletteId : undefined)
      .then((res) => {
        if (cancelled) return;
        window.clearTimeout(timeoutId);
        const list = res.packs || [];
        if (list.length > 0) {
          GRID_CACHE.set(cacheKey, list);
          for (const item of list) {
            if (item.all_pages && item.all_pages.length > 0) {
              PAGES_CACHE.set(`${item.id}::${item.active_palette_id}::${selectedDisc}`, item.all_pages);
            }
          }
          setPacks(list);
          setErrorMsg(null);
        }
      })
      .catch(() => {
        if (!cancelled) {
          window.clearTimeout(timeoutId);
          setErrorMsg("高清缩略图暂不可用，已切换为本地版式示意，仍可直接应用任意模板。");
        }
      })
      .finally(() => {
        if (!cancelled) {
          window.clearTimeout(timeoutId);
          setLoadingGrid(false);
        }
      });

    return () => {
      cancelled = true;
      window.clearTimeout(timeoutId);
    };
  }, [open, paletteMode, overridePaletteId, selectedDisc, retryTick]);

  // Eagerly warm all 20 filmstrip thumbnails (01-20) + adjacent Full-HD slides for 0ms smooth flipping
  useEffect(() => {
    if (!carouselPack || carouselPages.length === 0) return;
    for (const pg of carouselPages) {
      const src = pg.thumb_url || pg.preview_url;
      if (src) {
        const im = new Image();
        im.src = src;
      }
    }
  }, [carouselPack, carouselPages]);

  useEffect(() => {
    if (!carouselPack || carouselPages.length === 0) return;
    const neighbors = [carouselIdx - 1, carouselIdx + 1, carouselIdx + 2];
    for (const ni of neighbors) {
      if (ni >= 0 && ni < carouselPages.length && carouselPages[ni]?.preview_url) {
        const im = new Image();
        im.src = carouselPages[ni].preview_url;
      }
    }
  }, [carouselPack, carouselPages, carouselIdx]);

  // Keyboard ← / → / Esc navigation in 20-page Carousel
  useEffect(() => {
    if (!open) return;
    const onKey = (ev: KeyboardEvent) => {
      if (ev.key === "Escape") {
        if (carouselPack) setCarouselPack(null);
        else onClose();
      } else if (carouselPack && carouselPages.length > 0) {
        if (ev.key === "ArrowLeft") {
          setCarouselIdx((idx) => (idx > 0 ? idx - 1 : carouselPages.length - 1));
        } else if (ev.key === "ArrowRight") {
          setCarouselIdx((idx) => (idx < carouselPages.length - 1 ? idx + 1 : 0));
        }
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, carouselPack, carouselPages.length, onClose]);

  if (!open) return null;

  const openCarousel = async (pk: TemplateShowcaseGridItem, startSlideNo = 1) => {
    setCarouselPack(pk);
    setErrorMsg(null);
    const pKey = `${pk.id}::${pk.active_palette_id}::${selectedDisc}`;
    const cachedPages =
      (pk.all_pages && pk.all_pages.length >= 10 ? pk.all_pages : null) || PAGES_CACHE.get(pKey);
    if (cachedPages && cachedPages.length > 0) {
      setCarouselPages(cachedPages);
      const foundIdx = cachedPages.findIndex((p) => p.slide_no === startSlideNo);
      setCarouselIdx(foundIdx >= 0 ? foundIdx : 0);
      setLoadingCarousel(false);
      return;
    }

    setLoadingCarousel(true);
    setCarouselPages([]);
    setCarouselIdx(0);
    try {
      const res = await previewTemplatePack(pk.id, pk.active_palette_id, selectedDisc);
      const pages = res.pages || [];
      PAGES_CACHE.set(pKey, pages);
      setCarouselPages(pages);
      const foundIdx = pages.findIndex((p) => p.slide_no === startSlideNo);
      setCarouselIdx(foundIdx >= 0 ? foundIdx : 0);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : String(err));
    } finally {
      setLoadingCarousel(false);
    }
  };

  const handleApplyOrLoad = async (pk: TemplateShowcaseGridItem) => {
    setApplyingKey(pk.id);
    setErrorMsg(null);
    try {
      onTemplateSelected?.(pk.id, pk.active_palette_id);
      if (activeDeck) {
        const res = await applyTemplatePack(activeDeck, pk.id, pk.active_palette_id, false);
        onPackApplied(res);
      } else {
        const res = await loadTemplateSkeleton(pk.id, pk.active_palette_id, selectedDisc);
        onSkeletonLoaded(res);
      }
      onClose();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : String(err));
    } finally {
      setApplyingKey(null);
    }
  };

  const currentSlide = carouselPages[carouselIdx] || null;
  const activePackMeta = carouselPack ? COMPACT_PACK_LABELS[carouselPack.id] : null;

  return (
    <div className="studio-modal-backdrop" style={{ padding: 14, zIndex: 90 }} onClick={onClose}>
      <div
        className="studio-modal-shell"
        style={{
          maxWidth: 1380,
          height: carouselPack ? "min(88vh, 760px)" : "auto",
          maxHeight: "90vh",
          background: "#FFFFFF",
          isolation: "isolate",
        }}
        onClick={(e) => e.stopPropagation()}
      >
        {/* Top Modal Header */}
        <div className="studio-modal-header" style={{ padding: "10px 18px", gap: 10 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 10, minWidth: 0 }}>
            {carouselPack ? (
              <button
                type="button"
                className="studio-btn-ghost"
                style={{ height: 30, padding: "0 10px", fontSize: 12 }}
                onClick={() => setCarouselPack(null)}
              >
                <ArrowLeft size={14} /> 返回总览
              </button>
            ) : (
              <div
                style={{
                  width: 30,
                  height: 30,
                  borderRadius: 8,
                  background: "var(--morandi-slate)",
                  color: "#FFFFFF",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  flexShrink: 0,
                }}
              >
                <LayoutGrid size={15} />
              </div>
            )}
            <div style={{ minWidth: 0 }}>
              <div style={{ fontSize: 14.5, fontWeight: 700, color: "var(--ink-primary)", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                {carouselPack && activePackMeta
                  ? `${activePackMeta.code} ${activePackMeta.name} · 20 页预览`
                  : "学术模板"}
              </div>
              {carouselPack && (
                <div style={{ fontSize: 11, color: "var(--ink-muted)", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                  ← / → 键翻页
                </div>
              )}
            </div>
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: 8, flexShrink: 0 }}>
            {carouselPack ? (
              <button
                type="button"
                className="studio-btn-dark"
                disabled={applyingKey !== null}
                style={{
                  height: 32,
                  fontSize: 12,
                  background: carouselPack.signature_colors?.[0] || "var(--morandi-slate)",
                }}
                onClick={() => handleApplyOrLoad(carouselPack)}
              >
                {applyingKey === carouselPack.id ? (
                  <Loader2 size={13} className="spin" />
                ) : (
                  <Sparkles size={13} />
                )}
                {activeDeck ? "应用此模板" : "使用此模板"}
              </button>
            ) : (
              <>
                <div className="studio-pill-group">
                  <button
                    type="button"
                    onClick={() => setPaletteMode("recommended")}
                    className={`studio-pill-btn ${paletteMode === "recommended" ? "active" : ""}`}
                    style={{ height: 26, fontSize: 11.5, padding: "0 9px" }}
                  >
                    默认
                  </button>
                  <button
                    type="button"
                    onClick={() => setPaletteMode("override")}
                    className={`studio-pill-btn ${paletteMode === "override" ? "active" : ""}`}
                    style={{ height: 26, fontSize: 11.5, padding: "0 9px" }}
                  >
                    统一
                  </button>
                </div>

                {paletteMode === "override" && (
                  <StudioSelect
                    value={overridePaletteId}
                    onChange={(val) => setOverridePaletteId(val)}
                    options={[
                      ...MORANDI_EDITORIAL_PRESETS.map((mp) => ({
                        value: mp.id,
                        label: mp.name,
                        group: "主题配色",
                      })),
                      ...palettes
                        .filter((p) => !p.id.startsWith("sci_") && p.id !== "custom_user")
                        .map((pal) => ({
                          value: pal.id,
                          label: pal.name,
                          group: "顶刊经典配色",
                        })),
                    ]}
                    style={{ height: 30, fontSize: 11.5, minWidth: 150, maxWidth: 195 }}
                    menuMinWidth={205}
                    align="right"
                  />
                )}
              </>
            )}

            <button type="button" onClick={onClose} className="studio-icon-btn" title="关闭">
              <X size={16} />
            </button>
          </div>
        </div>

        {/* Discipline Context Switch Strip (Overview Mode Only) */}
        {!carouselPack && (
          <div
            style={{
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              padding: "7px 18px",
              background: "var(--surface-subtle)",
              borderBottom: "1px solid var(--rule-hairline)",
              gap: 10,
              flexShrink: 0,
            }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: 5, flexWrap: "nowrap", overflowX: "auto", minWidth: 0, flex: "1 1 auto" }}>
              <span style={{ fontSize: 11, fontWeight: 700, color: "var(--ink-muted)", whiteSpace: "nowrap" }}>
                示例语境：
              </span>
              {GALLERY_DISCIPLINE_TABS.map((tab) => {
                const active = selectedDisc === tab.id;
                return (
                  <button
                    key={tab.id}
                    type="button"
                    onClick={() => setSelectedDisc(tab.id)}
                    style={{
                      padding: "3px 9px",
                      borderRadius: 999,
                      border: `1px solid ${active ? "var(--ink-primary)" : "var(--rule-hairline)"}`,
                      background: active ? "var(--ink-primary)" : "#FFFFFF",
                      color: active ? "#FFFFFF" : "var(--ink-secondary)",
                      fontSize: 11,
                      fontWeight: active ? 600 : 500,
                      cursor: "pointer",
                      whiteSpace: "nowrap",
                    }}
                  >
                    {tab.label}
                  </button>
                );
              })}
            </div>
            {loadingGrid && (
              <span style={{ display: "inline-flex", alignItems: "center", gap: 5, fontSize: 11, color: "#2563EB", fontWeight: 600, whiteSpace: "nowrap", flexShrink: 0, paddingLeft: 8 }}>
                <Loader2 size={12} className="spin" /> 加载高清图…
              </span>
            )}
          </div>
        )}

        {errorMsg && (
          <div
            style={{
              padding: "7px 18px",
              background: "#F8F6F1",
              borderBottom: "1px solid var(--rule-hairline)",
              color: "var(--ink-secondary)",
              fontSize: 11.5,
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              gap: 10,
            }}
          >
            <span>{errorMsg}</span>
            <button
              type="button"
              className="studio-btn-ghost"
              style={{ height: 24, fontSize: 11, padding: "0 8px", flexShrink: 0 }}
              onClick={() => setRetryTick((t) => t + 1)}
            >
              重新加载
            </button>
          </div>
        )}

        {/* Main Body: Either 5-Column Single-Row Overview OR 20-Page HD Carousel */}
        {!carouselPack ? (
          <div
            style={{
              flex: 1,
              minHeight: 0,
              padding: "16px 18px",
              background: "var(--paper-bg)",
              display: "flex",
              flexDirection: "column",
              justifyContent: "center",
              overflowY: "auto",
            }}
          >
            {/* Strict 5-Column Equal Horizontal Grid — Never Wraps on Desktop */}
            <div className="template-gallery-5col">
              {(packs.length > 0 ? packs : []).map((pk) => {
                const meta = COMPACT_PACK_LABELS[pk.id] || { code: "01", name: pk.short_title, tag: "20页" };
                const primary = pk.signature_colors?.[0] || "#2E475D";
                const isActive = activeDeck?.meta.template_pack_id === pk.id;
                const minis = pk.mini_slides.slice(0, 3);

                return (
                  <div
                    key={pk.id}
                    className={`studio-card ${isActive ? "active" : ""}`}
                    style={{
                      display: "flex",
                      flexDirection: "column",
                      overflow: "hidden",
                      borderTop: `2.5px solid ${primary}`,
                      background: "#FFFFFF",
                    }}
                  >
                    {/* 1+3 Exact 16:9 Matched Mosaic: Left 30% (3 crisp inner pages highlighting nav bars) + Right 70% Cover */}
                    <div
                      onClick={() => void openCarousel(pk, 1)}
                      title={`点击浏览 ${meta.code} ${meta.name} 全部 20 页`}
                      style={{
                        display: "grid",
                        gridTemplateColumns: "30% 70%",
                        gap: 6,
                        padding: 8,
                        background: "#F4F2EC",
                        cursor: "pointer",
                        alignItems: "center",
                      }}
                    >
                      {/* Left 3 Small Inner Pages (TOC, Divider, Content/Chart) */}
                      <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
                        {[0, 1, 2].map((mi) => {
                          const mini = minis[mi];
                          const miniSrc = mini?.thumb_url || mini?.preview_url || "";
                          return (
                            <div
                              key={mi}
                              onClick={(ev) => {
                                ev.stopPropagation();
                                void openCarousel(pk, mini?.slide_no || mi + 2);
                              }}
                              style={{
                                position: "relative",
                                width: "100%",
                                aspectRatio: "16 / 9",
                                background: "#FFFFFF",
                                borderRadius: 4,
                                border: "1px solid #E2E8F0",
                                overflow: "hidden",
                                display: "flex",
                                alignItems: "center",
                                justifyContent: "center",
                                boxShadow: "0 1px 2px rgba(15, 23, 42, 0.04)",
                              }}
                            >
                              <TemplateMiniInnerWireframe
                                idx={mi}
                                primary={primary}
                                secondary={pk.signature_colors?.[1] || "#94A3B8"}
                              />
                              {miniSrc && (
                                <img
                                  src={miniSrc}
                                  alt={mini?.title || `P${mi + 2}`}
                                  decoding="async"
                                  onError={(ev) => {
                                    const img = ev.currentTarget;
                                    if (mini?.preview_url && img.src !== mini.preview_url && !img.dataset.retried) {
                                      img.dataset.retried = "1";
                                      img.src = mini.preview_url;
                                    } else {
                                      img.style.display = "none";
                                    }
                                  }}
                                  style={{ position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "cover", display: "block", background: "#FFFFFF" }}
                                />
                              )}
                            </div>
                          );
                        })}
                      </div>

                      {/* Right 1 Large 16:9 Cover Preview — Edge-to-Edge Zero White Letterbox Bars */}
                      <div
                        style={{
                          position: "relative",
                          width: "100%",
                          aspectRatio: "16 / 9",
                          background: "#F1F5F9",
                          borderRadius: 5,
                          border: "1px solid #E2E8F0",
                          overflow: "hidden",
                          display: "flex",
                          alignItems: "center",
                          justifyContent: "center",
                          boxShadow: "0 1px 3px rgba(15, 23, 42, 0.05)",
                        }}
                      >
                        <TemplateMiniCoverWireframe
                          packId={pk.id}
                          primary={primary}
                          secondary={pk.signature_colors?.[1] || "#94A3B8"}
                          name={meta.name}
                        />
                        {(pk.cover_slide?.thumb_url || pk.cover_slide?.preview_url) && (
                          <img
                            src={pk.cover_slide.thumb_url || pk.cover_slide.preview_url}
                            alt={meta.name}
                            decoding="async"
                            onError={(ev) => {
                              const img = ev.currentTarget;
                              if (pk.cover_slide?.preview_url && img.src !== pk.cover_slide.preview_url && !img.dataset.retried) {
                                img.dataset.retried = "1";
                                img.src = pk.cover_slide.preview_url;
                              } else {
                                img.style.display = "none";
                              }
                            }}
                            style={{ position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "cover", display: "block", background: "#FFFFFF" }}
                          />
                        )}
                      </div>
                    </div>

                    {/* Concise Card Footer: Name + 2 Single-Line Buttons */}
                    <div style={{ padding: "10px 10px 11px", display: "flex", flexDirection: "column", gap: 8 }}>
                      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 4 }}>
                        <div style={{ display: "flex", alignItems: "center", gap: 5, minWidth: 0 }}>
                          <span className="font-mono" style={{ fontSize: 11, fontWeight: 700, color: primary, flexShrink: 0 }}>
                            {meta.code}
                          </span>
                          <span
                            style={{
                              fontSize: 12.5,
                              fontWeight: 700,
                              color: "var(--ink-primary)",
                              whiteSpace: "nowrap",
                              overflow: "hidden",
                              textOverflow: "ellipsis",
                            }}
                          >
                            {meta.name}
                          </span>
                        </div>
                        <span
                          style={{
                            width: 9,
                            height: 9,
                            borderRadius: 99,
                            background: primary,
                            flexShrink: 0,
                          }}
                          title={meta.tag}
                        />
                      </div>

                      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 6 }}>
                        <button
                          type="button"
                          className="studio-btn-ghost"
                          style={{
                            height: 29,
                            padding: "0 6px",
                            fontSize: 11,
                            whiteSpace: "nowrap",
                          }}
                          onClick={() => void openCarousel(pk, 1)}
                        >
                          浏览 20 页
                        </button>
                        <button
                          type="button"
                          className="studio-btn-dark"
                          disabled={applyingKey !== null}
                          style={{
                            height: 29,
                            padding: "0 6px",
                            fontSize: 11,
                            background: primary,
                            whiteSpace: "nowrap",
                          }}
                          onClick={() => void handleApplyOrLoad(pk)}
                        >
                          {applyingKey === pk.id ? (
                            <Loader2 size={11} className="spin" />
                          ) : isActive ? (
                            <>
                              <Check size={11} /> 已应用
                            </>
                          ) : (
                            "应用此套系"
                          )}
                        </button>
                      </div>
                    </div>
                  </div>
                );
              })}

              {packs.length === 0 && loadingGrid &&
                [1, 2, 3, 4, 5].map((sk) => (
                  <div
                    key={sk}
                    className="studio-card"
                    style={{ height: 220, display: "flex", alignItems: "center", justifyContent: "center", color: "var(--ink-muted)", fontSize: 12 }}
                  >
                    <Loader2 size={16} className="spin" />
                  </div>
                ))}
            </div>
          </div>
        ) : (
          /* 20-Page High-Res Carousel / Lightbox */
          <div
            style={{
              flex: 1,
              minHeight: 0,
              display: "flex",
              flexDirection: "column",
              background: "var(--paper-bg)",
              padding: "14px 20px 12px",
              gap: 10,
            }}
          >
            {/* Central Stage with Fixed Left ‹ 上一张 and Right 下一张 › Buttons */}
            <div
              style={{
                flex: 1,
                minHeight: 0,
                display: "grid",
                gridTemplateColumns: "92px minmax(0, 1fr) 92px",
                alignItems: "center",
                gap: 14,
              }}
            >
              <button
                type="button"
                className="studio-btn-ghost"
                disabled={carouselPages.length === 0}
                onClick={() =>
                  setCarouselIdx((idx) => (idx > 0 ? idx - 1 : Math.max(0, carouselPages.length - 1)))
                }
                style={{ height: 42, fontSize: 12, padding: "0 10px", justifyContent: "center" }}
              >
                <ChevronLeft size={15} /> 上一张
              </button>

              <div
                style={{
                  height: "100%",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  minHeight: 0,
                  padding: "6px 12px",
                }}
              >
                {loadingCarousel ? (
                  <div style={{ display: "flex", alignItems: "center", gap: 8, color: "var(--ink-muted)", fontSize: 13 }}>
                    <Loader2 size={18} className="spin" /> 正在载入 20 页高清预览...
                  </div>
                ) : currentSlide?.preview_url ? (
                  <div
                    style={{
                      width: "100%",
                      maxWidth: 680,
                      maxHeight: 382,
                      aspectRatio: "16 / 9",
                      margin: "0 auto",
                      background: "#FFFFFF",
                      border: "1px solid #D8D3C8",
                      borderRadius: 8,
                      boxShadow: "0 10px 28px rgba(15, 23, 42, 0.10)",
                      overflow: "hidden",
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                    }}
                  >
                    <SmoothSlideImage
                      src={currentSlide.preview_url}
                      previewThumbSrc={currentSlide.thumb_url}
                      fallbackSrc={currentSlide.thumb_url}
                      alt={currentSlide.title}
                      style={{
                        width: "100%",
                        height: "100%",
                        objectFit: "contain",
                      }}
                    />
                  </div>
                ) : (
                  <span style={{ fontSize: 13, color: "var(--ink-muted)" }}>暂无预览图</span>
                )}
              </div>

              <button
                type="button"
                className="studio-btn-ghost"
                disabled={carouselPages.length === 0}
                onClick={() =>
                  setCarouselIdx((idx) => (idx < carouselPages.length - 1 ? idx + 1 : 0))
                }
                style={{ height: 42, fontSize: 12, padding: "0 10px", justifyContent: "center" }}
              >
                下一张 <ChevronRight size={15} />
              </button>
            </div>

            {/* Bottom Page Progress + Clickable Horizontal 20-Page Filmstrip */}
            <div style={{ display: "flex", flexDirection: "column", gap: 7, flexShrink: 0 }}>
              <div style={{ display: "flex", alignItems: "center", justifyContent: "center", gap: 10, fontSize: 12, color: "var(--ink-primary)", fontWeight: 600 }}>
                <span className="font-mono" style={{ color: carouselPack.signature_colors?.[0] || "var(--morandi-slate)" }}>
                  {String(carouselIdx + 1).padStart(2, "0")} / {String(carouselPages.length || 20).padStart(2, "0")}
                </span>
                <span>·</span>
                <span>
                  {currentSlide
                    ? `${SLIDE_KIND_ZH[currentSlide.slide_type] || currentSlide.section_name} · ${currentSlide.title}`
                    : "加载中"}
                </span>
              </div>

              <div
                style={{
                  display: "flex",
                  gap: 6,
                  overflowX: "auto",
                  padding: "4px 2px 6px",
                }}
              >
                {carouselPages.map((pg, idx) => {
                  const active = idx === carouselIdx;
                  const primary = carouselPack.signature_colors?.[0] || "#2E475D";
                  return (
                    <button
                      key={pg.slide_no}
                      type="button"
                      onClick={() => setCarouselIdx(idx)}
                      style={{
                        flexShrink: 0,
                        width: 82,
                        padding: 2,
                        borderRadius: 5,
                        border: active ? `2px solid ${primary}` : "1px solid var(--rule-hairline)",
                        background: "#FFFFFF",
                        cursor: "pointer",
                        opacity: active ? 1 : 0.72,
                        transition: "all 120ms ease",
                      }}
                      title={`${String(pg.slide_no).padStart(2, "0")} · ${pg.title}`}
                    >
                      <div style={{ width: "100%", aspectRatio: "16 / 9", overflow: "hidden", borderRadius: 3, background: "#FFFFFF" }}>
                        <img
                          src={pg.thumb_url || pg.preview_url}
                          alt={`P${pg.slide_no}`}
                          loading="eager"
                          decoding="async"
                          onError={(ev) => {
                            const img = ev.currentTarget;
                            if (pg.preview_url && img.src !== pg.preview_url && !img.dataset.retried) {
                              img.dataset.retried = "1";
                              img.src = pg.preview_url;
                            }
                          }}
                          style={{ width: "100%", height: "100%", objectFit: "cover", display: "block" }}
                        />
                      </div>
                      <div className="font-mono" style={{ fontSize: 9.5, textAlign: "center", color: active ? primary : "var(--ink-muted)", marginTop: 2, fontWeight: active ? 700 : 500 }}>
                        {String(pg.slide_no).padStart(2, "0")}
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
