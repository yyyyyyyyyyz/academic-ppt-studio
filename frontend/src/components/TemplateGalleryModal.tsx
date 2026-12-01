import React, { useEffect, useState } from "react";
import { ArrowLeft, Check, Layers, LayoutGrid, Loader2, Maximize2, Sparkles, X } from "lucide-react";
import type {
  AssetUrlBundle,
  DeckSpec,
  PaletteInfo,
  TemplatePackId,
  TemplatePackInfo,
  TemplatePosterResult,
  TemplatePreviewPage,
} from "../types/deckSpec";
import { formatPaletteLabel, MORANDI_EDITORIAL_PRESETS } from "../types/deckSpec";
import {
  applyTemplatePack,
  fetchTemplatePacks,
  fetchTemplatePoster,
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

const GALLERY_DISCIPLINE_TABS: Array<{ id: string; label: string; badge: string }> = [
  { id: "general", label: "全学科通用", badge: "AC" },
  { id: "cs_engineering", label: "计算机 AI", badge: "AI" },
  { id: "bio_life", label: "生命科学", badge: "Bio" },
  { id: "clinical_med", label: "临床医学", badge: "MD" },
  { id: "materials_energy", label: "材料能源", badge: "Mat" },
  { id: "social_econ", label: "经管社科", badge: "SS" },
  { id: "chem_pharma", label: "药学化学", badge: "Rx" },
];

const LAYOUT_SHORT_ZH: Record<string, string> = {
  cover: "封面首页",
  toc: "目录总览",
  part_divider: "章节过渡页",
  closing: "致谢尾页",
  pdf_summary_left2_rightfig: "左二摘要 + 右主图谱",
  pdf_butterfly_vs: "蝴蝶对撞双翼 + VS",
  pdf_dual_header_fig_cards: "研究目标 + 双拼实证",
  pdf_donut_3sector_right: "三环扇区 + 右实证",
  pdf_banner_dualfig_bottom: "顶部结论 + 三栏底卡",
  pdf_center_fig_dual_wings: "中心全景 + 六翼实证",
  pdf_radial_4corner_ring: "四角中心辐射环",
  pdf_tri_column_fig_cards: "三栏立柱图卡",
  pdf_gantt_5yr_matrix: "五阶段甘特矩阵",
  pdf_ascending_4step_timeline: "四阶梯递进跃迁",
  pdf_left_hero_fig_right_3stack: "左大图 + 右三叠标签",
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
  const [posters, setPosters] = useState<Partial<Record<TemplatePackId, TemplatePosterResult>>>({});
  const [paletteMode, setPaletteMode] = useState<"recommended" | "override">("recommended");
  const [overridePaletteId, setOverridePaletteId] = useState<string>(
    currentPaletteId || "custom_2E475D_7D96A8",
  );
  const [selectedDisc, setSelectedDisc] = useState<string>("general");
  const [loadingPosters, setLoadingPosters] = useState(false);

  // Drill-down 20-page inspection for a single pack
  const [drillPackId, setDrillPackId] = useState<TemplatePackId | null>(null);
  const [drillPages, setDrillPages] = useState<TemplatePreviewPage[]>([]);
  const [loadingDrill, setLoadingDrill] = useState(false);

  const [applyingPackId, setApplyingPackId] = useState<string | null>(null);
  const [zoomPage, setZoomPage] = useState<TemplatePreviewPage | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setDrillPackId(null);
    setOverridePaletteId(activeDeck?.meta.palette_id || currentPaletteId || "custom_2E475D_7D96A8");
    const initDisc = !discipline || discipline === "auto" ? "general" : discipline;
    setSelectedDisc(initDisc);
  }, [open, activeDeck?.meta.palette_id, currentPaletteId, discipline]);

  useEffect(() => {
    if (!open) return;
    let cancelled = false;
    setLoadingPosters(true);
    setErrorMsg(null);

    const loadAll = async () => {
      try {
        const list = packs.length > 0 ? packs : await fetchTemplatePacks();
        if (cancelled) return;
        if (packs.length === 0) setPacks(list);

        const entries = await Promise.all(
          list.map(async (pk) => {
            const palId = paletteMode === "override" ? overridePaletteId : pk.recommended_palette_id;
            const res = await fetchTemplatePoster(pk.id, palId, selectedDisc);
            return [pk.id, res] as const;
          }),
        );
        if (!cancelled) {
          const map: Partial<Record<TemplatePackId, TemplatePosterResult>> = {};
          for (const [id, data] of entries) {
            map[id] = data;
          }
          setPosters(map);
        }
      } catch (err) {
        if (!cancelled) setErrorMsg(err instanceof Error ? err.message : String(err));
      } finally {
        if (!cancelled) setLoadingPosters(false);
      }
    };

    loadAll();
    return () => {
      cancelled = true;
    };
  }, [open, paletteMode, overridePaletteId, selectedDisc]);

  useEffect(() => {
    if (!zoomPage) return;
    const onKey = (ev: KeyboardEvent) => {
      if (ev.key === "Escape") setZoomPage(null);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [zoomPage]);

  if (!open) return null;

  const openFull20Drill = async (pk: TemplatePackInfo) => {
    setDrillPackId(pk.id);
    setLoadingDrill(true);
    setErrorMsg(null);
    try {
      const palId = paletteMode === "override" ? overridePaletteId : pk.recommended_palette_id;
      const res = await previewTemplatePack(pk.id, palId, selectedDisc);
      setDrillPages(res.pages || []);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : String(err));
    } finally {
      setLoadingDrill(false);
    }
  };

  const handleLoadSkeleton = async (pk: TemplatePackInfo) => {
    const palId = paletteMode === "override" ? overridePaletteId : pk.recommended_palette_id;
    setApplyingPackId(`sk_${pk.id}`);
    setErrorMsg(null);
    try {
      const res = await loadTemplateSkeleton(pk.id, palId, selectedDisc);
      onSkeletonLoaded(res);
      onClose();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : String(err));
    } finally {
      setApplyingPackId(null);
    }
  };

  const handleApplyToActive = async (pk: TemplatePackInfo) => {
    if (!activeDeck) return;
    const palId = paletteMode === "override" ? overridePaletteId : pk.recommended_palette_id;
    setApplyingPackId(`ap_${pk.id}`);
    setErrorMsg(null);
    try {
      const res = await applyTemplatePack(activeDeck, pk.id, palId, false);
      onPackApplied(res);
      onClose();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : String(err));
    } finally {
      setApplyingPackId(null);
    }
  };

  const scrollToPoster = (id: TemplatePackId) => {
    const el = document.getElementById(`poster-card-${id}`);
    if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  const drillPack = drillPackId ? packs.find((p) => p.id === drillPackId) : null;

  return (
    <div className="studio-modal-backdrop" onClick={onClose}>
      <div
        className="studio-modal-shell editorial-fade-in"
        style={{ maxWidth: 1260, height: "91vh" }}
        onClick={(e) => e.stopPropagation()}
      >
        {/* Top Header Bar */}
        <div className="studio-modal-header" style={{ padding: "12px 22px" }}>
          <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
            <div
              style={{
                width: 34,
                height: 34,
                borderRadius: 9,
                background: "var(--morandi-slate)",
                color: "#FFFFFF",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
              }}
            >
              <LayoutGrid size={17} />
            </div>
            <div>
              <div style={{ fontSize: 15, fontWeight: 700, color: "var(--ink-primary)", letterSpacing: "-0.01em" }}>
                高定学术模板陈列馆 · 5 套低饱和莫兰迪 20 页答辩体系
              </div>
              <div style={{ fontSize: 11.5, color: "var(--ink-muted)", marginTop: 1 }}>
                默认全学科通用内容与徽标，可一键切换 6 大学科内容语境；点击任意幻灯片 1:1 高清检视
              </div>
            </div>
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <div className="studio-pill-group">
              <button
                type="button"
                onClick={() => setPaletteMode("recommended")}
                className={`studio-pill-btn ${paletteMode === "recommended" ? "active" : ""}`}
                style={{ height: 28, fontSize: 11.5 }}
              >
                各套原配莫兰迪配色
              </button>
              <button
                type="button"
                onClick={() => setPaletteMode("override")}
                className={`studio-pill-btn ${paletteMode === "override" ? "active" : ""}`}
                style={{ height: 28, fontSize: 11.5 }}
              >
                统一指定配色
              </button>
            </div>

            {paletteMode === "override" && (
              <select
                value={overridePaletteId}
                onChange={(e) => setOverridePaletteId(e.target.value)}
                className="editorial-select"
                style={{
                  width: "auto",
                  height: 32,
                  padding: "0 10px",
                  fontSize: 12,
                  maxWidth: 205,
                }}
              >
                <optgroup label="莫兰迪低饱和高定 (推荐)">
                  {MORANDI_EDITORIAL_PRESETS.map((mp) => (
                    <option key={mp.id} value={mp.id}>
                      {mp.name}
                    </option>
                  ))}
                </optgroup>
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
              </select>
            )}

            <button type="button" onClick={onClose} className="studio-icon-btn" title="关闭">
              <X size={16} />
            </button>
          </div>
        </div>

        {/* Discipline Context + Quick Jump Bar */}
        {!drillPackId && (
          <div
            style={{
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              padding: "9px 22px",
              background: "var(--surface-subtle)",
              borderBottom: "1px solid var(--rule-hairline)",
              gap: 12,
              flexWrap: "wrap",
            }}
          >
            {/* Cross-Disciplinary Content Context Switcher */}
            <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
              <span style={{ fontSize: 11, fontWeight: 700, color: "var(--ink-muted)", marginRight: 2 }}>
                示例学科语境:
              </span>
              {GALLERY_DISCIPLINE_TABS.map((tab) => {
                const active = selectedDisc === tab.id;
                return (
                  <button
                    key={tab.id}
                    type="button"
                    onClick={() => setSelectedDisc(tab.id)}
                    style={{
                      display: "inline-flex",
                      alignItems: "center",
                      gap: 5,
                      padding: "4px 10px",
                      borderRadius: 999,
                      border: `1px solid ${active ? "var(--ink-primary)" : "var(--rule-hairline)"}`,
                      background: active ? "var(--ink-primary)" : "#FFFFFF",
                      color: active ? "#FFFFFF" : "var(--ink-secondary)",
                      fontSize: 11.5,
                      fontWeight: active ? 600 : 500,
                      cursor: "pointer",
                      transition: "all 140ms ease",
                    }}
                  >
                    <span className="font-mono" style={{ fontSize: 9.5, opacity: active ? 0.85 : 0.65 }}>
                      {tab.badge}
                    </span>
                    <span>{tab.label}</span>
                  </button>
                );
              })}
            </div>

            {/* Suite Quick Jump or Sync Indicator */}
            <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
              {loadingPosters ? (
                <span style={{ display: "inline-flex", alignItems: "center", gap: 6, fontSize: 11.5, color: "var(--morandi-slate)", fontWeight: 600 }}>
                  <Loader2 size={13} className="spin" /> 同步 5 套高清海报样本…
                </span>
              ) : (
                packs.map((pk, idx) => (
                  <button
                    key={pk.id}
                    type="button"
                    onClick={() => scrollToPoster(pk.id)}
                    style={{
                      display: "inline-flex",
                      alignItems: "center",
                      gap: 5,
                      padding: "3px 9px",
                      borderRadius: 999,
                      border: "1px solid var(--rule-hairline)",
                      background: "#FFFFFF",
                      fontSize: 11,
                      fontWeight: 600,
                      color: "var(--ink-primary)",
                      cursor: "pointer",
                    }}
                  >
                    <span className="font-mono" style={{ color: pk.signature_colors?.[0] || "var(--morandi-slate)", fontWeight: 700 }}>
                      0{idx + 1}
                    </span>
                    <span>{pk.short_title}</span>
                  </button>
                ))
              )}
            </div>
          </div>
        )}

        {/* Main Scrollable Content */}
        <div
          style={{
            flex: 1,
            overflowY: "auto",
            padding: "20px 22px 28px",
            background: "var(--paper-bg)",
            display: "flex",
            flexDirection: "column",
            gap: 24,
          }}
        >
          {errorMsg && (
            <div
              style={{
                padding: "9px 14px",
                borderRadius: 9,
                background: "#FAF1F0",
                border: "1px solid #DFC2BF",
                color: "#7A3B39",
                fontSize: 12,
              }}
            >
              {errorMsg}
            </div>
          )}

          {drillPack ? (
            /* 20-Page Full Grid Drill-Down */
            <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
              <div
                style={{
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  background: "#FFFFFF",
                  padding: "13px 18px",
                  borderRadius: 12,
                  border: "1px solid var(--rule-hairline)",
                  boxShadow: "var(--shadow-xs)",
                  flexWrap: "wrap",
                  gap: 10,
                }}
              >
                <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                  <button
                    type="button"
                    onClick={() => setDrillPackId(null)}
                    className="studio-btn-ghost"
                  >
                    <ArrowLeft size={14} /> 返回 5 套海报总览
                  </button>
                  <div>
                    <div style={{ fontSize: 14.5, fontWeight: 700, color: "var(--ink-primary)" }}>
                      {drillPack.name} · 全部 20 页逐页实拍图谱
                    </div>
                    <div style={{ fontSize: 11.5, color: "var(--ink-muted)" }}>{drillPack.subtitle}</div>
                  </div>
                </div>
                <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                  <button
                    type="button"
                    disabled={!!applyingPackId}
                    onClick={() => handleLoadSkeleton(drillPack)}
                    className="studio-btn-primary"
                    style={{ background: drillPack.signature_colors?.[0] || "var(--morandi-slate)" }}
                  >
                    <Sparkles size={13} /> 载入 20 页标准骨架
                  </button>
                  {activeDeck && (
                    <button
                      type="button"
                      disabled={!!applyingPackId}
                      onClick={() => handleApplyToActive(drillPack)}
                      className="studio-btn-ghost"
                    >
                      <Check size={13} /> 套用至当前文稿
                    </button>
                  )}
                </div>
              </div>

              {loadingDrill ? (
                <div style={{ padding: 64, textAlign: "center", color: "var(--ink-muted)", fontSize: 13 }}>
                  <Loader2 size={24} className="spin" style={{ marginBottom: 8 }} />
                  <div>正在渲染全套 20 页高清幻灯片…</div>
                </div>
              ) : (
                <div className="template-page-grid">
                  {drillPages.map((pg) => (
                    <div
                      key={pg.slide_no}
                      onClick={() => setZoomPage(pg)}
                      className="template-page-card"
                    >
                      <div style={{ position: "relative", width: "100%", aspectRatio: "16/9", background: "var(--surface-subtle)" }}>
                        <img
                          src={pg.preview_url}
                          alt={`P${pg.slide_no} ${pg.title}`}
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
                            background: "rgba(26, 32, 41, 0.78)",
                            color: "#FFFFFF",
                            fontSize: 10,
                            fontWeight: 600,
                          }}
                        >
                          P{String(pg.slide_no).padStart(2, "0")}
                        </span>
                      </div>
                      <div style={{ padding: "8px 11px" }}>
                        <div
                          style={{
                            fontSize: 11.5,
                            fontWeight: 600,
                            color: "var(--ink-primary)",
                            whiteSpace: "nowrap",
                            overflow: "hidden",
                            textOverflow: "ellipsis",
                          }}
                        >
                          {pg.title}
                        </div>
                        <div style={{ fontSize: 10.5, color: "var(--ink-muted)", marginTop: 2 }}>
                          {LAYOUT_SHORT_ZH[pg.layout_id] || pg.layout_id}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ) : (
            /* 5 Scrollable Luxury Editorial Posters */
            packs.map((pk, pkIdx) => {
              const poster = posters[pk.id];
              const isActiveDeckPack = activeDeck?.meta.template_pack_id === pk.id;
              const suiteAccent = pk.signature_colors?.[0] || "#2E475D";
              const palDisplay = formatPaletteLabel(
                poster?.palette_id || (paletteMode === "override" ? overridePaletteId : pk.recommended_palette_id),
                palettes,
              );

              return (
                <section
                  key={pk.id}
                  id={`poster-card-${pk.id}`}
                  style={{
                    background: "#FFFFFF",
                    border: isActiveDeckPack ? `1.5px solid ${suiteAccent}` : "1px solid var(--rule-hairline)",
                    borderTop: `3px solid ${suiteAccent}`,
                    borderRadius: 14,
                    padding: "18px 20px 20px",
                    boxShadow: "var(--shadow-sm)",
                    display: "flex",
                    flexDirection: "column",
                    gap: 15,
                  }}
                >
                  {/* Poster Top Identity & Action Bar */}
                  <div
                    style={{
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "space-between",
                      gap: 12,
                      paddingBottom: 13,
                      borderBottom: "1px solid var(--rule-hairline)",
                      flexWrap: "wrap",
                    }}
                  >
                    <div style={{ display: "flex", flexDirection: "column", gap: 5 }}>
                      <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
                        <span
                          className="font-mono"
                          style={{
                            padding: "2px 8px",
                            borderRadius: 6,
                            background: suiteAccent,
                            color: "#FFFFFF",
                            fontSize: 10.5,
                            fontWeight: 700,
                          }}
                        >
                          SUITE 0{pkIdx + 1}
                        </span>
                        <h3 style={{ margin: 0, fontSize: 15.5, fontWeight: 700, color: "var(--ink-primary)", letterSpacing: "-0.01em" }}>
                          {pk.name}
                        </h3>
                        <span style={{ fontSize: 11.5, color: "var(--ink-muted)", fontWeight: 500 }}>
                          {palDisplay}
                        </span>
                        {pk.signature_colors && (
                          <span style={{ display: "inline-flex", alignItems: "center", gap: 3 }}>
                            {pk.signature_colors.slice(0, 5).map((hex, ci) => (
                              <span
                                key={`${pk.id}-sw-${ci}`}
                                title={hex}
                                style={{
                                  width: 11,
                                  height: 11,
                                  borderRadius: 999,
                                  background: hex,
                                  border: "1px solid rgba(26,32,41,0.12)",
                                }}
                              />
                            ))}
                          </span>
                        )}
                      </div>
                      <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                        <span style={{ fontSize: 12, color: "var(--ink-secondary)" }}>{pk.description}</span>
                        {pk.theme_tags.map((tg) => (
                          <span key={tg} className="studio-chip">
                            {tg}
                          </span>
                        ))}
                      </div>
                    </div>

                    <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                      <button
                        type="button"
                        onClick={() => openFull20Drill(pk)}
                        className="studio-btn-ghost"
                      >
                        <Layers size={13} /> 查看全部 20 页
                      </button>
                      <button
                        type="button"
                        disabled={!!applyingPackId}
                        onClick={() => handleLoadSkeleton(pk)}
                        className="studio-btn-primary"
                        style={{ background: suiteAccent }}
                      >
                        {applyingPackId === `sk_${pk.id}` ? (
                          <Loader2 size={13} className="spin" />
                        ) : (
                          <Sparkles size={13} />
                        )}
                        载入 20 页骨架
                      </button>
                      {activeDeck && (
                        <button
                          type="button"
                          disabled={!!applyingPackId}
                          onClick={() => handleApplyToActive(pk)}
                          className="studio-btn-ghost"
                          style={{ borderColor: suiteAccent, color: suiteAccent }}
                        >
                          <Check size={13} /> 套用至当前文稿
                        </button>
                      )}
                    </div>
                  </div>

                  {/* Editorial Poster Collage: Left 8 Stacked Mini Thumbs (~23%) + Right 3 Stacked Hero Slides */}
                  {!poster ? (
                    <div
                      style={{
                        height: 320,
                        borderRadius: 10,
                        background: "var(--surface-subtle)",
                        border: "1px dashed var(--rule-hover)",
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "center",
                        gap: 8,
                        color: "var(--ink-muted)",
                        fontSize: 12.5,
                      }}
                    >
                      <Loader2 size={16} className="spin" /> 正在渲染高定实景海报样本…
                    </div>
                  ) : (
                    <div
                      style={{
                        display: "grid",
                        gridTemplateColumns: "23% minmax(0, 1fr)",
                        gap: 14,
                        background: "var(--paper-bg)",
                        padding: 13,
                        borderRadius: 11,
                        border: "1px solid var(--rule-hairline)",
                        alignItems: "stretch",
                      }}
                    >
                      {/* Left Column: 8 Stacked Mini Thumbnails */}
                      <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 8 }}>
                        {poster.left_thumbs.map((pg) => (
                          <div
                            key={`${pk.id}-lt-${pg.slide_no}`}
                            onClick={() => setZoomPage(pg)}
                            title={`P${pg.slide_no} ${pg.title} · 点击放大`}
                            style={{
                              position: "relative",
                              width: "100%",
                              aspectRatio: "16/9",
                              borderRadius: 6,
                              overflow: "hidden",
                              background: "#FFFFFF",
                              border: "1px solid var(--rule-hairline)",
                              boxShadow: "var(--shadow-xs)",
                              cursor: "zoom-in",
                            }}
                          >
                            <img
                              src={pg.preview_url}
                              alt={`P${pg.slide_no} ${pg.title}`}
                              style={{ width: "100%", height: "100%", objectFit: "cover", display: "block" }}
                            />
                            <span
                              style={{
                                position: "absolute",
                                bottom: 3,
                                left: 4,
                                padding: "1px 5px",
                                borderRadius: 4,
                                background: "rgba(26, 32, 41, 0.74)",
                                color: "#FFFFFF",
                                fontSize: 9.5,
                                fontWeight: 600,
                              }}
                            >
                              P{String(pg.slide_no).padStart(2, "0")} · {LAYOUT_SHORT_ZH[pg.layout_id] || pg.slide_type}
                            </span>
                          </div>
                        ))}
                      </div>

                      {/* Right Column: 3 Large Stacked Hero Slides */}
                      <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 12 }}>
                        {poster.hero_slides.map((pg) => (
                          <div
                            key={`${pk.id}-hr-${pg.slide_no}`}
                            onClick={() => setZoomPage(pg)}
                            title={`P${pg.slide_no} ${pg.title} · 点击 1:1 放大`}
                            style={{
                              position: "relative",
                              width: "100%",
                              aspectRatio: "16/9",
                              borderRadius: 8,
                              overflow: "hidden",
                              background: "#FFFFFF",
                              border: "1px solid var(--rule-hairline)",
                              boxShadow: "var(--shadow-sm)",
                              cursor: "zoom-in",
                            }}
                          >
                            <img
                              src={pg.preview_url}
                              alt={`P${pg.slide_no} ${pg.title}`}
                              style={{ width: "100%", height: "100%", objectFit: "cover", display: "block" }}
                            />
                            <div
                              style={{
                                position: "absolute",
                                bottom: 9,
                                right: 11,
                                display: "inline-flex",
                                alignItems: "center",
                                gap: 6,
                                padding: "3px 10px",
                                borderRadius: 999,
                                background: "rgba(26, 32, 41, 0.78)",
                                backdropFilter: "blur(4px)",
                                color: "#FFFFFF",
                                fontSize: 11,
                                fontWeight: 600,
                              }}
                            >
                              <span className="font-mono">P{String(pg.slide_no).padStart(2, "0")}</span>
                              <span>·</span>
                              <span>{LAYOUT_SHORT_ZH[pg.layout_id] || pg.title}</span>
                              <Maximize2 size={11} />
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </section>
              );
            })
          )}
        </div>
      </div>

      {/* 1:1 Lightbox Zoom Overlay */}
      {zoomPage && (
        <div
          onClick={() => setZoomPage(null)}
          style={{
            position: "fixed",
            inset: 0,
            zIndex: 1200,
            background: "rgba(20, 26, 34, 0.86)",
            backdropFilter: "blur(8px)",
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            justifyContent: "center",
            padding: 24,
            gap: 12,
          }}
        >
          <div
            onClick={(e) => e.stopPropagation()}
            style={{
              maxWidth: 1180,
              width: "100%",
              background: "#FFFFFF",
              borderRadius: 14,
              overflow: "hidden",
              boxShadow: "var(--shadow-lg)",
            }}
          >
            <div
              style={{
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                padding: "11px 18px",
                borderBottom: "1px solid var(--rule-hairline)",
              }}
            >
              <div style={{ fontSize: 13.5, fontWeight: 700, color: "var(--ink-primary)" }}>
                <span className="font-mono" style={{ marginRight: 6 }}>P{String(zoomPage.slide_no).padStart(2, "0")}</span>
                {zoomPage.title}
                <span style={{ marginLeft: 10, fontSize: 11.5, color: "var(--ink-muted)", fontWeight: 500 }}>
                  {LAYOUT_SHORT_ZH[zoomPage.layout_id] || zoomPage.layout_id}
                </span>
              </div>
              <button type="button" onClick={() => setZoomPage(null)} className="studio-icon-btn">
                <X size={16} />
              </button>
            </div>
            <img
              src={zoomPage.preview_url}
              alt={zoomPage.title}
              style={{ width: "100%", height: "auto", display: "block", aspectRatio: "16/9" }}
            />
          </div>
        </div>
      )}
    </div>
  );
};
