import React, { useEffect, useState } from "react";
import { Check, Layers, LayoutGrid, Loader2, Maximize2, Sparkles, X } from "lucide-react";
import type {
  AssetUrlBundle,
  DeckSpec,
  PaletteInfo,
  TemplatePackId,
  TemplatePackInfo,
  TemplatePreviewPage,
} from "../types/deckSpec";
import { formatPaletteLabel } from "../types/deckSpec";
import {
  applyTemplatePack,
  fetchTemplatePacks,
  loadTemplateSkeleton,
  previewTemplatePack,
} from "../api/client";

interface TemplateGalleryModalProps {
  open: boolean;
  onClose: () => void;
  palettes: PaletteInfo[];
  activeDeck: DeckSpec | null;
  currentPaletteId: string;
  discipline: string;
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

const LAYOUT_SHORT_ZH: Record<string, string> = {
  cover: "封面首页",
  toc: "四段目录",
  part_divider: "章节过渡页",
  closing: "致谢尾页",
  bento_mosaic_grid: "Bento 六区全景",
  fishbone_cause_matrix: "多维因果鱼骨",
  concentric_target_layers: "三层同心架构",
  funnel_screening_flow: "四级漏斗筛选",
  step_ladder_evolution: "四阶柱梯跃迁",
  swimlane_roadmap_grid: "四×三泳道甘特",
  lit_overview_dual_card: "文献双栏卡片",
  bg_top_summary_3box: "立题三框总览",
  hub_spoke_radial: "中心辐射拓扑",
  mechanism_3col_flow: "三栏机理流",
  data_dashboard_table: "定量仪表台",
  quadrant_2x2_matrix: "双维四象限",
  vs_center_wing: "左右对撞 VS",
  fig_left_3step_chain: "左图右三步链",
  tri_column_showcase: "三柱亮点展示",
  pain_points_left_arrows: "痛点箭头拆解",
  dual_compare_cards: "优劣双栏对比",
  timeline_chevron_flow: "箭头推进时序",
  roadmap_layered_matrix: "分层路线矩阵",
};

export const TemplateGalleryModal: React.FC<TemplateGalleryModalProps> = ({
  open,
  onClose,
  palettes,
  activeDeck,
  currentPaletteId,
  discipline,
  onSkeletonLoaded,
  onPackApplied,
}) => {
  const [packs, setPacks] = useState<TemplatePackInfo[]>([]);
  const [selectedPackId, setSelectedPackId] = useState<TemplatePackId>(
    activeDeck?.meta.template_pack_id || "editorial_precision",
  );
  const [previewPaletteId, setPreviewPaletteId] = useState<string>(currentPaletteId || "sci_morandi_catalysis");
  const [lockPalette, setLockPalette] = useState<boolean>(false);
  const [pages, setPages] = useState<TemplatePreviewPage[]>([]);
  const [loadingPacks, setLoadingPacks] = useState(false);
  const [loadingPreview, setLoadingPreview] = useState(false);
  const [applying, setApplying] = useState<"skeleton" | "apply" | null>(null);
  const [zoomPage, setZoomPage] = useState<TemplatePreviewPage | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    const initPackId = activeDeck?.meta.template_pack_id || "editorial_precision";
    setSelectedPackId(initPackId);
    const matchedPack = packs.find((p) => p.id === initPackId);
    setPreviewPaletteId(
      activeDeck?.meta.palette_id || matchedPack?.recommended_palette_id || currentPaletteId || "sci_morandi_catalysis",
    );
  }, [open]);

  const handleSelectPackCard = (pack: TemplatePackInfo) => {
    setSelectedPackId(pack.id);
    if (!lockPalette && pack.recommended_palette_id) {
      setPreviewPaletteId(pack.recommended_palette_id);
    }
  };

  useEffect(() => {
    if (!open || packs.length > 0) return;
    setLoadingPacks(true);
    fetchTemplatePacks()
      .then((list) => setPacks(list))
      .catch((err) => setErrorMsg(err instanceof Error ? err.message : String(err)))
      .finally(() => setLoadingPacks(false));
  }, [open, packs.length]);

  useEffect(() => {
    if (!open) return;
    let cancelled = false;
    setLoadingPreview(true);
    setErrorMsg(null);
    previewTemplatePack(selectedPackId, previewPaletteId, discipline === "auto" ? "chem_pharma" : discipline)
      .then((res) => {
        if (!cancelled) setPages(res.pages || []);
      })
      .catch((err) => {
        if (!cancelled) setErrorMsg(err instanceof Error ? err.message : String(err));
      })
      .finally(() => {
        if (!cancelled) setLoadingPreview(false);
      });
    return () => {
      cancelled = true;
    };
  }, [open, selectedPackId, previewPaletteId, discipline]);

  if (!open) return null;

  const selectedPack = packs.find((p) => p.id === selectedPackId);

  const handleLoadSkeleton = async () => {
    setApplying("skeleton");
    setErrorMsg(null);
    try {
      const res = await loadTemplateSkeleton(
        selectedPackId,
        previewPaletteId,
        discipline === "auto" ? "chem_pharma" : discipline,
      );
      onSkeletonLoaded(res);
      onClose();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : String(err));
    } finally {
      setApplying(null);
    }
  };

  const handleApplyToActive = async () => {
    if (!activeDeck) return;
    setApplying("apply");
    setErrorMsg(null);
    try {
      const res = await applyTemplatePack(activeDeck, selectedPackId, previewPaletteId, false);
      onPackApplied(res);
      onClose();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : String(err));
    } finally {
      setApplying(null);
    }
  };

  return (
    <div className="studio-modal-backdrop" onClick={onClose}>
      <div
        className="studio-modal-shell editorial-fade-in"
        style={{ maxWidth: 1180, height: "88vh" }}
        onClick={(e) => e.stopPropagation()}
      >
        {/* Top bar */}
        <div className="studio-modal-header">
          <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
            <div
              style={{
                width: 32,
                height: 32,
                borderRadius: 8,
                background: "#0F172A",
                color: "#FFFFFF",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
              }}
            >
              <LayoutGrid size={16} />
            </div>
            <div>
              <div style={{ fontSize: 14, fontWeight: 700, color: "#0F172A" }}>
                学术答辩模板库
              </div>
              <div style={{ fontSize: 11, color: "#64748B", marginTop: 1 }}>
                选中整套模板后统一锁定封面、目录、过渡页、内容信息图与致谢尾页
              </div>
            </div>
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <label style={{ display: "inline-flex", alignItems: "center", gap: 4, fontSize: 11.5, color: "#475569", cursor: "pointer" }}>
              <input type="checkbox" checked={lockPalette} onChange={(e) => setLockPalette(e.target.checked)} />
              <span>锁定配色</span>
            </label>
            {selectedPack && (
              <button
                type="button"
                onClick={() => setPreviewPaletteId(selectedPack.recommended_palette_id)}
                className="studio-btn-ghost"
                style={{ height: 30, fontSize: 11.5 }}
              >
                用本套推荐 5 色
              </button>
            )}
            <select
              value={previewPaletteId}
              onChange={(e) => setPreviewPaletteId(e.target.value)}
              style={{
                height: 30,
                padding: "0 10px",
                borderRadius: 8,
                border: "1px solid #CBD5E1",
                fontSize: 12,
                color: "#0F172A",
                background: "#FFFFFF",
                maxWidth: 210,
              }}
            >
              <optgroup label="10 大顶刊经典配色">
                {palettes
                  .filter((p) => !p.id.startsWith("sci_") && p.id !== "custom_user")
                  .map((pal) => (
                    <option key={pal.id} value={pal.id}>
                      {pal.name}
                    </option>
                  ))}
              </optgroup>
              {palettes.some((p) => p.id.startsWith("sci_")) && (
                <optgroup label="科研专题拓展">
                  {palettes
                    .filter((p) => p.id.startsWith("sci_"))
                    .map((pal) => (
                      <option key={pal.id} value={pal.id}>
                        {pal.name}
                      </option>
                    ))}
                </optgroup>
              )}
              {currentPaletteId && !palettes.some((p) => p.id === currentPaletteId) && (
                <option value={currentPaletteId}>
                  当前配色 ({formatPaletteLabel(currentPaletteId, palettes)})
                </option>
              )}
            </select>
            <button type="button" onClick={onClose} className="studio-icon-btn" title="关闭">
              <X size={16} />
            </button>
          </div>
        </div>

        {/* Main 2-column content */}
        <div style={{ flex: 1, minHeight: 0, display: "flex" }}>
          {/* Left rail */}
          <aside
            style={{
              width: 284,
              borderRight: "1px solid #E2E8F0",
              background: "#F8FAFC",
              padding: 14,
              overflowY: "auto",
              flexShrink: 0,
              display: "flex",
              flexDirection: "column",
              gap: 10,
            }}
          >
            <div style={{ fontSize: 11, fontWeight: 700, letterSpacing: "0.05em", color: "#64748B", padding: "0 4px" }}>
              选择整套模板（{packs.length || 3} 套）
            </div>
            {loadingPacks && packs.length === 0 ? (
              <div style={{ padding: "40px 0", display: "flex", alignItems: "center", justifyContent: "center", gap: 8, color: "#64748B", fontSize: 12 }}>
                <Loader2 size={15} /> 加载模板库...
              </div>
            ) : (
              packs.map((pack) => {
                const active = pack.id === selectedPackId;
                const recPal = palettes.find((p) => p.id === pack.recommended_palette_id);
                const sigCols = (pack as TemplatePackInfo & { signature_colors?: string[] }).signature_colors;
                const dots = sigCols && sigCols.length > 0 ? sigCols.slice(0, 5) : (recPal?.series || []).slice(0, 5);
                return (
                  <button
                    key={pack.id}
                    type="button"
                    onClick={() => handleSelectPackCard(pack)}
                    className={`studio-card ${active ? "active" : ""}`}
                    style={{ width: "100%", textAlign: "left", padding: 12, cursor: "pointer" }}
                  >
                    <div style={{ display: "flex", alignItems: "flex-start", justifyContent: "space-between", gap: 8 }}>
                      <span style={{ fontSize: 12.5, fontWeight: 700, color: "#0F172A", lineHeight: 1.35 }}>
                        {pack.name}
                      </span>
                      <span className="studio-chip" style={{ flexShrink: 0 }}>
                        {pack.page_count} 页
                      </span>
                    </div>
                    <p style={{ margin: "6px 0 0", fontSize: 11, color: "#64748B", lineHeight: 1.45 }}>
                      {pack.description}
                    </p>
                    <div style={{ marginTop: 10, display: "flex", alignItems: "center", justifyContent: "space-between" }}>
                      <div style={{ display: "flex", alignItems: "center", gap: 4 }}>
                        {dots.map((hex, i) => (
                          <span
                            key={i}
                            style={{
                              width: 11,
                              height: 11,
                              borderRadius: 99,
                              backgroundColor: hex,
                              border: "1px solid #FFFFFF",
                              boxShadow: "0 0 0 1px rgba(0,0,0,0.08)",
                            }}
                          />
                        ))}
                      </div>
                      <span style={{ fontSize: 10, color: "#94A3B8" }}>
                        {pack.theme_tags[0] || pack.header_variant}
                      </span>
                    </div>
                  </button>
                );
              })
            )}

            {selectedPack && (
              <div style={{ marginTop: 4, padding: 12, borderRadius: 10, background: "#FFFFFF", border: "1px solid #E2E8F0" }}>
                <div style={{ fontSize: 11, fontWeight: 700, color: "#334155", display: "flex", alignItems: "center", gap: 6, marginBottom: 6 }}>
                  <Layers size={13} color="#64748B" />
                  20 页构成明细
                </div>
                <div style={{ fontSize: 11, color: "#64748B", lineHeight: 1.65 }}>
                  <div>· P01 封面 + P02 四段目录</div>
                  <div>· P03 / P07 / P11 / P16 章节过渡页</div>
                  <div>· 13 张不重样信息图内容骨架</div>
                  <div>· P20 统一视觉致谢尾页</div>
                </div>
              </div>
            )}
          </aside>

          {/* Right pane: 20-page visual skeleton grid */}
          <div style={{ flex: 1, display: "flex", flexDirection: "column", minWidth: 0, background: "#FFFFFF" }}>
            <div
              style={{
                padding: "12px 20px",
                borderBottom: "1px solid #F1F5F9",
                background: "#FAFBFC",
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                gap: 12,
                flexShrink: 0,
              }}
            >
              <div style={{ minWidth: 0 }}>
                <div style={{ fontSize: 12.5, fontWeight: 700, color: "#0F172A", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                  {selectedPack?.name || selectedPackId} · 20 页实时骨架预览
                </div>
                <div style={{ fontSize: 11, color: "#64748B", marginTop: 2, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                  {selectedPack?.subtitle || "内容页仅保留精致结构占位，突出排版层次与 5 色主从配色"}
                </div>
              </div>

              <div style={{ display: "flex", alignItems: "center", gap: 8, flexShrink: 0 }}>
                <button
                  type="button"
                  disabled={applying !== null || loadingPreview}
                  onClick={handleLoadSkeleton}
                  className={activeDeck ? "studio-btn-ghost" : "studio-btn-dark"}
                >
                  {applying === "skeleton" ? <Loader2 size={14} /> : <Sparkles size={14} />}
                  载入 20 页整套骨架
                </button>

                {activeDeck && (
                  <button
                    type="button"
                    disabled={applying !== null || loadingPreview}
                    onClick={handleApplyToActive}
                    className="studio-btn-dark"
                  >
                    {applying === "apply" ? <Loader2 size={14} /> : <Check size={14} />}
                    套用至当前文稿
                  </button>
                )}
              </div>
            </div>

            {errorMsg && (
              <div style={{ margin: "12px 20px 0", padding: "8px 12px", borderRadius: 8, background: "#FEF2F2", border: "1px solid #FECACA", fontSize: 12, color: "#B91C1C" }}>
                {errorMsg}
              </div>
            )}

            <div style={{ flex: 1, overflowY: "auto", padding: 20 }}>
              {loadingPreview ? (
                <div style={{ height: "100%", display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 10, padding: "60px 0", color: "#64748B", fontSize: 12 }}>
                  <Loader2 size={22} />
                  <span>正在按当前配色生成 20 页全套高清预览...</span>
                </div>
              ) : (
                <div className="template-page-grid">
                  {pages.map((pg) => (
                    <button
                      key={pg.slide_no}
                      type="button"
                      onClick={() => setZoomPage(pg)}
                      className="template-page-card"
                    >
                      <div style={{ position: "relative", aspectRatio: "16 / 9", background: "#F1F5F9", overflow: "hidden" }}>
                        <img
                          src={pg.preview_url}
                          alt={pg.title}
                          loading="lazy"
                          style={{ width: "100%", height: "100%", objectFit: "cover", display: "block" }}
                        />
                        <span
                          className="font-mono"
                          style={{
                            position: "absolute",
                            top: 6,
                            left: 6,
                            padding: "2px 6px",
                            borderRadius: 5,
                            background: "rgba(15, 23, 42, 0.78)",
                            color: "#FFFFFF",
                            fontSize: 10,
                            fontWeight: 600,
                          }}
                        >
                          P{String(pg.slide_no).padStart(2, "0")}
                        </span>
                        <span
                          style={{
                            position: "absolute",
                            bottom: 6,
                            right: 6,
                            padding: "2px 6px",
                            borderRadius: 5,
                            background: "rgba(255, 255, 255, 0.9)",
                            color: "#0F172A",
                            fontSize: 10,
                            display: "inline-flex",
                            alignItems: "center",
                            gap: 3,
                          }}
                        >
                          <Maximize2 size={10} /> 放大
                        </span>
                      </div>
                      <div style={{ padding: "7px 10px", display: "flex", alignItems: "center", justifyContent: "space-between", gap: 6 }}>
                        <span style={{ fontSize: 11, fontWeight: 600, color: "#1E293B", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                          {LAYOUT_SHORT_ZH[pg.layout_id] || pg.section_name}
                        </span>
                        <span style={{ fontSize: 10, color: "#94A3B8", flexShrink: 0 }}>
                          {pg.slide_type === "content" ? "排版" : "结构"}
                        </span>
                      </div>
                    </button>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* 1:1 HD Lightbox Zoom */}
      {zoomPage && (
        <div
          className="studio-modal-backdrop"
          style={{ zIndex: 70, background: "rgba(2, 6, 23, 0.84)" }}
          onClick={() => setZoomPage(null)}
        >
          <div
            className="studio-modal-shell"
            style={{ maxWidth: 1020 }}
            onClick={(e) => e.stopPropagation()}
          >
            <div className="studio-modal-header" style={{ height: 46, padding: "0 16px" }}>
              <span style={{ fontSize: 12.5, fontWeight: 700, color: "#0F172A" }}>
                P{String(zoomPage.slide_no).padStart(2, "0")} · {zoomPage.title} ({LAYOUT_SHORT_ZH[zoomPage.layout_id] || zoomPage.layout_id})
              </span>
              <button type="button" onClick={() => setZoomPage(null)} className="studio-icon-btn" style={{ width: 28, height: 28 }}>
                <X size={14} />
              </button>
            </div>
            <div style={{ background: "#F1F5F9", padding: 12 }}>
              <img
                src={zoomPage.preview_url}
                alt={zoomPage.title}
                style={{ width: "100%", height: "auto", borderRadius: 8, display: "block" }}
              />
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
