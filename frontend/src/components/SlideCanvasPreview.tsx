import React, { useEffect, useState } from "react";
import { Pencil, Scissors, SlidersHorizontal, Sparkles, Upload, Wand2, X } from "lucide-react";
import { COVER_TEMPLATE_OPTIONS } from "../types/deckSpec";
import type { CoverTemplateId, DeckSpec, LayoutId, SlideSpec } from "../types/deckSpec";
import { resolveSlideLogoSlot, SLIDE_H_IN, SLIDE_W_IN } from "../utils/logoPlacement";
import { getDarkBgLogoUrl, getLightBgLogoUrl, hasCustomLogo } from "../utils/profileStorage";
import type { InstitutionProfile } from "../utils/profileStorage";
import { formatCompactCitation, findReferenceSlide, collectUniqueCitations } from "../utils/citationFormatter";
import { SmoothSlideImage } from "./SmoothSlideImage";
import { StudioSelect } from "./StudioSelect";

const LAYOUT_OPTIONS: Array<{ id: LayoutId; label: string }> = [
  { id: "three_line_table", label: "学术三线表" },
  { id: "pdf_summary_left2_rightfig", label: "左二摘要 + 右图谱" },
  { id: "pdf_butterfly_vs", label: "左右双翼对比" },
  { id: "pdf_dual_header_fig_cards", label: "目标栏 + 双拼实证" },
  { id: "pdf_donut_3sector_right", label: "三环扇区 + 右图谱" },
  { id: "pdf_banner_dualfig_bottom", label: "顶部要点 + 宽图 + 双列结论" },
  { id: "pdf_center_fig_dual_wings", label: "中心全景 + 双翼六卡" },
  { id: "pdf_radial_4corner_ring", label: "四角中心辐射环" },
  { id: "pdf_tri_column_fig_cards", label: "三柱并列展卡" },
  { id: "pdf_gantt_5yr_matrix", label: "五阶段甘特矩阵" },
  { id: "pdf_ascending_4step_timeline", label: "四阶梯递进流程" },
  { id: "pdf_left_hero_fig_right_3stack", label: "左主图 + 右三叠要点" },
  { id: "bento_mosaic_grid", label: "拼贴全景网格" },
  { id: "fishbone_cause_matrix", label: "多维因果鱼骨" },
  { id: "concentric_target_layers", label: "三层同心架构" },
  { id: "funnel_screening_flow", label: "四级漏斗筛选" },
  { id: "step_ladder_evolution", label: "四阶梯跃迁" },
  { id: "swimlane_roadmap_grid", label: "四×三泳道甘特" },
  { id: "lit_overview_dual_card", label: "双卡片对照" },
  { id: "mechanism_3col_flow", label: "三栏流程推导" },
  { id: "data_dashboard_table", label: "数据看板表格" },
  { id: "bg_top_summary_3box", label: "三框对比" },
  { id: "pain_points_left_arrows", label: "痛点列表" },
  { id: "fig_left_3step_chain", label: "左图右链" },
  { id: "vs_center_wing", label: "双翼对比" },
  { id: "roadmap_layered_matrix", label: "路线矩阵" },
  { id: "timeline_chevron_flow", label: "五阶流程轴" },
  { id: "quadrant_2x2_matrix", label: "四象限矩阵" },
  { id: "hub_spoke_radial", label: "中心环辐射" },
  { id: "dual_compare_cards", label: "双栏对照" },
  { id: "tri_column_showcase", label: "三栏立柱展" },
  { id: "frameless_63_37", label: "极简 63:37" },
  { id: "split_50_50", label: "极简 50:50" },
  { id: "full_roadmap", label: "全幅路线" },
  { id: "fg_spine_research_roadmap", label: "脊柱·研究路径全景" },
  { id: "fg_academic_venn_wings", label: "脊柱·双环 Venn 痛点" },
  { id: "fg_radial_6method_hub", label: "脊柱·六维机制辐射" },
  { id: "fg_swimlane_6stage_exp", label: "脊柱·六阶实验泳道" },
  { id: "fg_dual_branch_tree", label: "脊柱·双分支树状对比" },
  { id: "fg_semicircle_3sector", label: "脊柱·三扇区半环" },
  { id: "fg_spine_multi_panel_data", label: "脊柱·火山图+多维解读" },
  { id: "fg_dual_result_compare", label: "脊柱·分组定量+对照" },
  { id: "fg_mechanism_4step_strip", label: "脊柱·通路图+四步流" },
  { id: "fg_spine_three_line_table", label: "脊柱·出版级三线表" },
  { id: "fg_quadrant_cross_4box", label: "脊柱·四象限交叉矩阵" },
  { id: "fg_z_zigzag_route", label: "脊柱·Z 形阶段路线" },
  { id: "fg_spine_synthesis_card", label: "脊柱·闭环机理总览" },
  { id: "fg_value_creation_matrix", label: "战略·价值创造矩阵" },
  { id: "fg_first_principles_5step", label: "战略·五阶等距跃迁" },
  { id: "fg_formula_fraction_card", label: "战略·核心分式公式" },
  { id: "fg_swot_windmill_4box", label: "战略·SWOT 四叶风车" },
  { id: "fg_porter_5forces_pentagon", label: "战略·五力竞争五边形" },
  { id: "fg_u_shape_thinking", label: "战略·U 型破局路径" },
  { id: "fg_kpi_ring_4col", label: "战略·环形指标+阶梯图" },
  { id: "fg_lever_table_savings", label: "战略·降本杠杆+明细表" },
  { id: "fg_butterfly_vs_bars", label: "战略·双翼蝴蝶对比图" },
  { id: "fg_funnel_aarrr_metrics", label: "战略·AARRR 转化漏斗" },
  { id: "fg_pyramid_3d_layers", label: "战略·3D 金字塔层级" },
  { id: "fg_risk_response_pills", label: "战略·风控双列胶囊" },
  { id: "fg_6step_chevron_flow", label: "战略·六阶箭头推进流" },
];

const FONT_PRESETS = [
  { id: "inter_noto_sans", label: "Inter + Noto Sans SC", latin: "Inter", ea: "Noto Sans SC" },
  { id: "inter_noto_serif", label: "Inter + Noto Serif SC", latin: "Inter", ea: "Noto Serif SC" },
  { id: "mono_noto_sans", label: "IBM Plex Mono + Noto Sans SC", latin: "IBM Plex Mono", ea: "Noto Sans SC" },
];

interface SlideCanvasPreviewProps {
  deck: DeckSpec;
  slide: SlideSpec;
  totalSlides?: number;
  previewUrl?: string;
  previewLoading?: boolean;
  accentColor?: string;
  institutionProfile?: InstitutionProfile | null;
  layoutLabels?: Record<string, string>;
  activeLayers: string[];
  onToggleLayer: (layer: string) => void;
  onUpdateSlide: (updated: SlideSpec, immediate?: boolean) => void;
  onUpdateCoverMeta?: (patch: { deck_title?: string; deck_subtitle?: string }) => void;
  onUpdateFonts?: (ea: string, latin: string) => void;
  onUpdateCoverTemplate?: (tpl: CoverTemplateId | "swiss_frameless") => void;
  onPrevSlide?: () => void;
  onNextSlide?: () => void;
  onAddReferenceSlide?: () => void;
  inspectorOpen?: boolean;
  onOpenInspector?: (tab?: "v6studio" | "style" | "params" | "replace") => void;
  onToggleInspector?: () => void;
  onOpenSplitter?: () => void;
  onOpenWasher?: () => void;
}

const maskBgFor = (color: "white" | "alabaster" | "primary", accentColor: string): string => {
  if (color === "primary") return accentColor;
  return "#FFFFFF";
};

const SlideLogoOverlay: React.FC<{
  slide: SlideSpec;
  deck: DeckSpec;
  profile?: InstitutionProfile | null;
  accentColor: string;
  visible: boolean;
}> = ({ slide, deck, profile, accentColor, visible }) => {
  if (!visible || !profile || !hasCustomLogo(profile)) return null;
  const slot = resolveSlideLogoSlot(slide, deck, {
    showOnCover: profile.showOnCover,
    showOnContentSlides: profile.showOnContentSlides,
    showOnClosing: profile.showOnClosing,
    coverPosition: profile.coverPosition,
    contentPosition: profile.contentPosition,
  });
  if (!slot) return null;
  const src = slot.isDarkBg
    ? (getDarkBgLogoUrl(profile) || profile.logoOriginalDataUrl)
    : (profile.logoOriginalDataUrl || getLightBgLogoUrl(profile));
  if (!src) return null;

  const justify =
    slot.align === "center" ? "center" : slot.align === "right" ? "flex-end" : "flex-start";

  return (
    <div style={{ position: "absolute", inset: 0, pointerEvents: "none", zIndex: 4 }}>
      {slot.maskRectIn && (
        <div
          style={{
            position: "absolute",
            left: `${(slot.maskRectIn.leftIn / SLIDE_W_IN) * 100}%`,
            top: `${(slot.maskRectIn.topIn / SLIDE_H_IN) * 100}%`,
            width: `${(slot.maskRectIn.widthIn / SLIDE_W_IN) * 100}%`,
            height: `${(slot.maskRectIn.heightIn / SLIDE_H_IN) * 100}%`,
            background: maskBgFor(slot.maskRectIn.color, accentColor),
            borderRadius: slot.maskRectIn.rounded ? "50%" : 2,
          }}
        />
      )}
      {slot.extraMaskIn && (
        <div
          style={{
            position: "absolute",
            left: `${(slot.extraMaskIn.leftIn / SLIDE_W_IN) * 100}%`,
            top: `${(slot.extraMaskIn.topIn / SLIDE_H_IN) * 100}%`,
            width: `${(slot.extraMaskIn.widthIn / SLIDE_W_IN) * 100}%`,
            height: `${(slot.extraMaskIn.heightIn / SLIDE_H_IN) * 100}%`,
            background: maskBgFor(slot.extraMaskIn.color, accentColor),
            borderRadius: slot.extraMaskIn.rounded ? "50%" : 2,
          }}
        />
      )}
      <div
        style={{
          position: "absolute",
          left: `${(slot.leftIn / SLIDE_W_IN) * 100}%`,
          top: `${(slot.topIn / SLIDE_H_IN) * 100}%`,
          width: `${(slot.maxWIn / SLIDE_W_IN) * 100}%`,
          height: `${(slot.targetHIn / SLIDE_H_IN) * 100}%`,
          display: "flex",
          alignItems: "center",
          justifyContent: justify,
        }}
      >
        <img
          src={src}
          alt={profile.universityZh || "校徽"}
          style={{
            maxWidth: "100%",
            maxHeight: "100%",
            height: "100%",
            width: "auto",
            objectFit: "contain",
            display: "block",
          }}
        />
      </div>
    </div>
  );
};

export const SlideCanvasPreview: React.FC<SlideCanvasPreviewProps> = ({
  deck,
  slide,
  totalSlides,
  previewUrl,
  previewLoading = false,
  accentColor = "#0F0F0F",
  institutionProfile,
  layoutLabels,
  activeLayers,
  onToggleLayer,
  onUpdateSlide,
  onUpdateCoverMeta,
  onUpdateFonts,
  onUpdateCoverTemplate,
  onPrevSlide,
  onNextSlide,
  onAddReferenceSlide,
  inspectorOpen = false,
  onOpenInspector,
  onToggleInspector,
  onOpenSplitter,
  onOpenWasher,
}) => {
  const [showNotes, setShowNotes] = useState(false);
  const [zoomOpen, setZoomOpen] = useState(false);
  const [actualSize, setActualSize] = useState(false);
  const [editingField, setEditingField] = useState<"title" | "takeaway" | "citation" | null>(null);
  const [editDraft, setEditDraft] = useState("");
  const [imageBarOpen, setImageBarOpen] = useState(false);
  const [hoveredZone, setHoveredZone] = useState<string | null>(null);

  useEffect(() => {
    setEditingField(null);
    setImageBarOpen(false);
  }, [slide.slide_no]);

  const isCover = slide.slide_type === "cover";
  const displayTitle = isCover ? deck.meta.deck_title || slide.title : slide.title;
  const displaySubtitle = isCover ? deck.meta.deck_subtitle || slide.takeaway : slide.takeaway;

  const openInlineEditor = (field: "title" | "takeaway" | "citation") => {
    setImageBarOpen(false);
    setEditingField(field);
    if (field === "title") setEditDraft(displayTitle || "");
    else if (field === "takeaway") setEditDraft(displaySubtitle || "");
    else setEditDraft(slide.citation || "");
  };

  const commitInlineEditor = () => {
    if (!editingField) return;
    if (editingField === "title") {
      // Single atomic update (App.tsx syncs deck.meta.deck_title when slide_type === "cover")
      onUpdateSlide({ ...slide, title: editDraft }, true);
    } else if (editingField === "takeaway") {
      onUpdateSlide({ ...slide, takeaway: editDraft }, true);
    } else if (editingField === "citation") {
      const raw = editDraft.trim();
      const fmt = raw ? formatCompactCitation(raw) : "";
      onUpdateSlide({ ...slide, citation: fmt || raw }, true);
    }
    setEditingField(null);
  };

  const primaryAsset = slide.figure_spec?.assets?.[0];
  const isUploadedImg = primaryAsset?.engine === "uploaded_image";
  const isTableSlide = slide.layout_id === "three_line_table" || Boolean(slide.table_data?.rows?.length);
  const hasVisualElement = Boolean(slide.figure_spec) || isTableSlide;
  const figBox = slide.figure_spec?.box_in;
  const figOverlayStyle: React.CSSProperties | null =
    slide.slide_type === "content" && figBox && figBox.width > 1 && figBox.height > 1
      ? {
          left: `${Math.max(2, (figBox.left / SLIDE_W_IN) * 100)}%`,
          top: `${Math.max(16, (figBox.top / SLIDE_H_IN) * 100)}%`,
          width: `${Math.min(96, (figBox.width / SLIDE_W_IN) * 100)}%`,
          height: `${Math.min(72, (figBox.height / SLIDE_H_IN) * 100)}%`,
        }
      : slide.slide_type === "content" && isTableSlide
        ? { left: "6%", top: "30%", width: "88%", height: "54%" }
        : null;

  useEffect(() => {
    if (!zoomOpen) return;
    const onKey = (ev: KeyboardEvent) => {
      if (ev.key === "Escape") setZoomOpen(false);
      else if (ev.key === "ArrowLeft") onPrevSlide?.();
      else if (ev.key === "ArrowRight") onNextSlide?.();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [zoomOpen, onPrevSlide, onNextSlide]);
  const curLatin = deck.locked_standards?.fonts?.latin || "Inter";
  const curEa = deck.locked_standards?.fonts?.ea || "Noto Sans SC";
  const curFontId = FONT_PRESETS.find((f) => f.latin === curLatin && f.ea === curEa)?.id || "inter_noto_sans";

  return (
    <main
      style={{
        flex: 1,
        minWidth: 0,
        display: "flex",
        flexDirection: "column",
        padding: "12px 14px",
        gap: 10,
        overflowY: "auto",
        background: "var(--stage-bg)",
      }}
    >
      {/* Clean Top Controls Bar */}
      <div
        style={{
          width: "100%",
          maxWidth: 1280,
          margin: "0 auto",
          display: "flex",
          flexWrap: "wrap",
          alignItems: "center",
          justifyContent: "space-between",
          gap: 10,
          padding: "8px 14px",
          background: "#FFFFFF",
          borderRadius: 14,
          border: "1px solid rgba(15, 23, 42, 0.08)",
          boxShadow: "0 4px 16px rgba(15, 23, 42, 0.04)",
        }}
      >
        <div className="slide-toolbar-group" style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap", fontSize: 12, minWidth: 0 }}>
          {onUpdateFonts && (
            <StudioSelect
              value={curFontId}
              onChange={(val) => {
                const found = FONT_PRESETS.find((f) => f.id === val);
                if (found) onUpdateFonts(found.ea, found.latin);
              }}
              options={FONT_PRESETS.map((fp) => ({ value: fp.id, label: fp.label }))}
              title="切换全局字体"
              style={{ minWidth: 112, height: 30, fontSize: 12 }}
            />
          )}

          {(slide.slide_type === "cover" || slide.slide_type === "closing") && onUpdateCoverTemplate && (
            <StudioSelect
              value={deck.meta.design_style === "zero_fill_frameless" ? "swiss_frameless" : (deck.meta.cover_template || "hero_band_bottom_bar")}
              onChange={(val) => onUpdateCoverTemplate(val as CoverTemplateId | "swiss_frameless")}
              options={[
                ...COVER_TEMPLATE_OPTIONS.map((tpl) => ({ value: tpl.id, label: tpl.name })),
                ...(deck.meta.design_style === "zero_fill_frameless" ||
                ["hero_band_bottom_bar", "floating_rounded_hero_card", "left_aligned_rounded_panel", "chevron_v_cut_banner", "top_bottom_bands_framed"].includes(deck.meta.cover_template || "")
                  ? [{ value: "swiss_frameless", label: "纯白无框 · 瑞士双线" }]
                  : []),
              ]}
              title="切换封面样式"
              style={{ minWidth: 112, height: 30, fontSize: 12 }}
            />
          )}

          {slide.slide_type === "content" && (
            <div style={{ display: "inline-flex", alignItems: "center", gap: 5, fontSize: 12, color: "#64748B" }}>
              <span style={{ whiteSpace: "nowrap" }}>版式</span>
              <StudioSelect
                value={slide.layout_id}
                onChange={(val) => onUpdateSlide({ ...slide, layout_id: val as LayoutId }, true)}
                options={LAYOUT_OPTIONS.map((opt) => ({
                  value: opt.id,
                  label: layoutLabels?.[opt.id] || opt.label,
                }))}
                title="换一种版式"
                style={{ minWidth: 112, height: 30, fontSize: 12 }}
                menuMinWidth={210}
              />
            </div>
          )}
        </div>

        <div className="slide-toolbar-group" style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap", flexShrink: 0 }}>
          {onPrevSlide && onNextSlide && (
            <div style={{ display: "inline-flex", alignItems: "center", border: "1px solid rgba(15, 23, 42, 0.12)", borderRadius: 9, overflow: "hidden", background: "#FFFFFF" }}>
              <button
                type="button"
                disabled={slide.slide_no <= 1}
                onClick={onPrevSlide}
                style={{ border: "none", background: "transparent", padding: "0 8px", height: 28, fontSize: 12, color: slide.slide_no <= 1 ? "#CBD5E1" : "#334155", cursor: slide.slide_no <= 1 ? "default" : "pointer" }}
                title="上一页"
              >
                ←
              </button>
              <span style={{ padding: "0 6px", fontSize: 11.5, fontWeight: 500, color: "#475569", whiteSpace: "nowrap" }}>
                {slide.slide_no}/{totalSlides || deck.slides.length}
              </span>
              <button
                type="button"
                disabled={slide.slide_no >= (totalSlides || deck.slides.length)}
                onClick={onNextSlide}
                style={{ border: "none", borderLeft: "1px solid #E2E8F0", background: "transparent", padding: "0 8px", height: 28, fontSize: 12, color: slide.slide_no >= (totalSlides || deck.slides.length) ? "#CBD5E1" : "#334155", cursor: slide.slide_no >= (totalSlides || deck.slides.length) ? "default" : "pointer" }}
                title="下一页"
              >
                →
              </button>
            </div>
          )}
          {previewUrl && (
            <button
              type="button"
              className="studio-btn-ghost"
              onClick={() => setZoomOpen(true)}
              style={{ height: 30, fontSize: 11.5, padding: "0 10px", whiteSpace: "nowrap" }}
            >
              放大
            </button>
          )}
          {/* Soft light-gray/white segmented pill switch for canvas layers */}
          <div
            style={{
              display: "inline-flex",
              alignItems: "center",
              padding: 3,
              gap: 2,
              borderRadius: 10,
              background: "#F1F5F9",
              border: "1px solid rgba(15, 23, 42, 0.06)",
            }}
          >
            {[
              { id: "L1", label: "配图", title: "显示/隐藏配图" },
              { id: "L2", label: "版式框", title: "显示/隐藏版式框" },
              { id: "L3", label: "文字", title: "显示/隐藏文字" },
            ].map((ly) => {
              const on = activeLayers.includes(ly.id);
              return (
                <button
                  key={ly.id}
                  type="button"
                  aria-pressed={on}
                  title={ly.title}
                  onClick={() => onToggleLayer(ly.id)}
                  style={{
                    display: "inline-flex",
                    alignItems: "center",
                    height: 26,
                    fontSize: 11.5,
                    padding: "0 11px",
                    borderRadius: 7,
                    cursor: "pointer",
                    fontWeight: on ? 600 : 500,
                    border: "none",
                    background: on ? "#FFFFFF" : "transparent",
                    color: on ? "#111827" : "#64748B",
                    boxShadow: on ? "0 1px 3px rgba(15, 23, 42, 0.08)" : "none",
                    transition: "all 120ms ease",
                    whiteSpace: "nowrap",
                  }}
                >
                  {ly.label}
                </button>
              );
            })}
          </div>
          {/* Only surface chart/table inspector button when the current slide actually has a chart, image, or table */}
          {slide.slide_type === "content" && hasVisualElement && onToggleInspector && (
            <button
              type="button"
              onClick={onToggleInspector}
              className={inspectorOpen ? "studio-btn-dark" : "studio-btn-ghost"}
              style={{
                height: 30,
                padding: "0 10px",
                fontSize: 11.5,
                gap: 5,
                background: inspectorOpen ? accentColor : "#FFFFFF",
                borderColor: inspectorOpen ? accentColor : "#CBD5E1",
                color: inspectorOpen ? "#FFFFFF" : "#0F172A",
                fontWeight: 600,
                whiteSpace: "nowrap",
              }}
              title="展开或收起右侧微调抽屉"
            >
              <SlidersHorizontal size={12} />
              <span>{isTableSlide && !slide.figure_spec ? "编辑表格" : isUploadedImg ? "图片精修" : "图表微调"}</span>
            </button>
          )}
        </div>
      </div>

      {/* 16:9 Slide Preview — Interactive WYSIWYG Direct-Edit Canvas */}
      <div style={{ width: "100%", maxWidth: 1280, margin: "0 auto", flexShrink: 0, position: "relative" }}>
        <div
          onClick={() => {
            if (editingField) commitInlineEditor();
            if (imageBarOpen) setImageBarOpen(false);
          }}
          style={{
            position: "relative",
            width: "100%",
            aspectRatio: "16 / 9",
            background: "#ffffff",
            borderRadius: 10,
            border: "1px solid rgba(15, 23, 42, 0.10)",
            boxShadow: "0 18px 44px rgba(15, 23, 42, 0.12)",
            overflow: "hidden",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
          }}
        >
          {previewLoading && (
            <div
              style={{
                position: "absolute",
                top: 0,
                left: 0,
                right: 0,
                height: 3,
                background: `${accentColor}22`,
                overflow: "hidden",
                zIndex: 30,
              }}
            >
              <div
                style={{
                  width: "45%",
                  height: "100%",
                  background: accentColor,
                  borderRadius: 99,
                  animation: "pulse 0.9s ease-in-out infinite",
                }}
              />
            </div>
          )}
          {previewUrl ? (
            <>
              <SmoothSlideImage
                slideKey={`${deck.meta.deck_id}_${slide.slide_no}`}
                src={previewUrl}
                alt={`Slide ${slide.slide_no}`}
                style={{ width: "100%", height: "100%", objectFit: "contain", pointerEvents: "none" }}
              />
              <SlideLogoOverlay
                slide={slide}
                deck={deck}
                profile={institutionProfile}
                accentColor={accentColor}
                visible={activeLayers.includes("L2")}
              />

              {/* Direct-edit clickable zones on canvas */}
              {activeLayers.includes("L3") && (
                <>
                  {/* Title hotspot */}
                  <button
                    type="button"
                    aria-label="点击原地编辑标题"
                    title="点击原地编辑标题"
                    onMouseEnter={() => setHoveredZone("title")}
                    onMouseLeave={() => setHoveredZone((z) => (z === "title" ? null : z))}
                    onClick={(ev) => {
                      ev.stopPropagation();
                      openInlineEditor("title");
                    }}
                    onDoubleClick={(ev) => {
                      ev.stopPropagation();
                      openInlineEditor("title");
                    }}
                    style={{
                      position: "absolute",
                      left: isCover ? "10%" : slide.header_variant === "left_sidebar" ? "11.5%" : "3.6%",
                      top: isCover
                        ? "23%"
                        : slide.slide_type === "content"
                          ? slide.header_variant === "left_sidebar"
                            ? "3.0%"
                            : "8.2%"
                          : "30%",
                      width: isCover ? "80%" : slide.header_variant === "left_sidebar" ? "82%" : "86%",
                      height: isCover
                        ? "19%"
                        : slide.slide_type === "content"
                          ? slide.layout_id.startsWith("pdf_")
                            ? "6.8%"
                            : "7.4%"
                          : "18%",
                      background: hoveredZone === "title" || editingField === "title" ? `${accentColor}12` : "transparent",
                      border: hoveredZone === "title" || editingField === "title" ? `1.5px dashed ${accentColor}` : "1.5px solid transparent",
                      borderRadius: 4,
                      cursor: "text",
                      zIndex: 5,
                      padding: 0,
                      transition: "all 120ms ease",
                    }}
                  >
                    {hoveredZone === "title" && editingField !== "title" && (
                      <span
                        style={{
                          position: "absolute",
                          top: "50%",
                          right: 8,
                          transform: "translateY(-50%)",
                          background: "#0F0F0F",
                          color: "#FFFFFF",
                          fontSize: 10,
                          fontWeight: 500,
                          padding: "2px 8px",
                          borderRadius: 6,
                          display: "inline-flex",
                          alignItems: "center",
                          gap: 3,
                          whiteSpace: "nowrap",
                          boxShadow: "0 2px 6px rgba(15,23,42,0.16)",
                          pointerEvents: "none",
                        }}
                      >
                        <Pencil size={9} /> 编辑标题
                      </span>
                    )}
                  </button>

                  {/* Subtitle / Takeaway hotspot (omitted on TOC slides which have no takeaway) */}
                  {slide.slide_type !== "toc" && (
                    <button
                      type="button"
                      aria-label={isCover ? "点击原地编辑副标题" : "点击原地编辑核心结论"}
                      title={isCover ? "点击原地编辑副标题" : "点击原地编辑核心结论"}
                      onMouseEnter={() => setHoveredZone("takeaway")}
                      onMouseLeave={() => setHoveredZone((z) => (z === "takeaway" ? null : z))}
                      onClick={(ev) => {
                        ev.stopPropagation();
                        openInlineEditor("takeaway");
                      }}
                      onDoubleClick={(ev) => {
                        ev.stopPropagation();
                        openInlineEditor("takeaway");
                      }}
                      style={{
                        position: "absolute",
                        left: isCover ? "12%" : slide.header_variant === "left_sidebar" ? "11.5%" : "3.6%",
                        top: isCover
                          ? "44%"
                          : slide.slide_type === "content"
                            ? slide.header_variant === "left_sidebar"
                              ? "11.0%"
                              : "15.8%"
                            : "50%",
                        width: isCover ? "76%" : slide.header_variant === "left_sidebar" ? "82%" : "86%",
                        height: isCover
                          ? "12%"
                          : slide.slide_type === "content"
                            ? "5.6%"
                            : "12%",
                        background: hoveredZone === "takeaway" || editingField === "takeaway" ? "rgba(15,15,15,0.06)" : "transparent",
                        border: hoveredZone === "takeaway" || editingField === "takeaway" ? "1.5px dashed #0F0F0F" : "1.5px solid transparent",
                        borderRadius: 4,
                        cursor: "text",
                        zIndex: 5,
                        padding: 0,
                        transition: "all 120ms ease",
                      }}
                    >
                      {hoveredZone === "takeaway" && editingField !== "takeaway" && (
                        <span
                          style={{
                            position: "absolute",
                            top: "50%",
                            right: 8,
                            transform: "translateY(-50%)",
                            background: "#0F0F0F",
                            color: "#FFFFFF",
                            fontSize: 10,
                            fontWeight: 500,
                            padding: "2px 8px",
                            borderRadius: 6,
                            display: "inline-flex",
                            alignItems: "center",
                            gap: 3,
                            whiteSpace: "nowrap",
                            boxShadow: "0 2px 6px rgba(15,23,42,0.16)",
                            pointerEvents: "none",
                          }}
                        >
                          <Pencil size={9} /> {isCover ? "编辑副标题" : "编辑核心结论"}
                        </span>
                      )}
                    </button>
                  )}

                  {/* Footer citation hotspot on content slides */}
                  {slide.slide_type === "content" && (
                    <button
                      type="button"
                      aria-label="点击编辑页底引文"
                      title="点击添加或编辑页底文献角标"
                      onMouseEnter={() => setHoveredZone("citation")}
                      onMouseLeave={() => setHoveredZone((z) => (z === "citation" ? null : z))}
                      onClick={(ev) => {
                        ev.stopPropagation();
                        openInlineEditor("citation");
                      }}
                      style={{
                        position: "absolute",
                        left: "6%",
                        bottom: "2.5%",
                        width: "76%",
                        height: "6.5%",
                        background: hoveredZone === "citation" || editingField === "citation" ? `${accentColor}10` : "transparent",
                        border: hoveredZone === "citation" || editingField === "citation" ? `1px dashed ${accentColor}` : "1px solid transparent",
                        borderRadius: 4,
                        cursor: "text",
                        zIndex: 5,
                        padding: 0,
                      }}
                    >
                      {hoveredZone === "citation" && editingField !== "citation" && (
                        <span
                          style={{
                            position: "absolute",
                            top: -21,
                            left: 0,
                            background: "#334155",
                            color: "#FFFFFF",
                            fontSize: 10,
                            fontWeight: 600,
                            padding: "1px 7px",
                            borderRadius: 4,
                            whiteSpace: "nowrap",
                          }}
                        >
                          {slide.citation ? "点击修改页底引文" : "点击添加文献角标"}
                        </span>
                      )}
                    </button>
                  )}
                </>
              )}

              {/* Contextual Figure / Table / Image Hotspot — slides open inspector or floating image bar on demand! */}
              {activeLayers.includes("L1") && figOverlayStyle && (
                <button
                  type="button"
                  aria-label={isUploadedImg ? "点击唤出图片精修工具条" : isTableSlide ? "点击编辑三线表" : "点击微调图表与数据"}
                  title={isUploadedImg ? "点击唤出拆图/精修工具条" : isTableSlide ? "点击编辑三线表数据" : "点击唤出右侧图表微调与数据表"}
                  onMouseEnter={() => setHoveredZone("figure")}
                  onMouseLeave={() => setHoveredZone((z) => (z === "figure" ? null : z))}
                  onClick={(ev) => {
                    ev.stopPropagation();
                    setEditingField(null);
                    if (isUploadedImg) {
                      setImageBarOpen((v) => !v);
                    } else {
                      onOpenInspector?.("v6studio");
                    }
                  }}
                  style={{
                    position: "absolute",
                    ...figOverlayStyle,
                    background: hoveredZone === "figure" || imageBarOpen ? `${accentColor}0E` : "transparent",
                    border: hoveredZone === "figure" || imageBarOpen ? `1.5px dashed ${accentColor}` : "1.5px solid transparent",
                    borderRadius: 6,
                    cursor: "pointer",
                    zIndex: 4,
                    padding: 0,
                    transition: "all 140ms ease",
                  }}
                >
                  {hoveredZone === "figure" && !imageBarOpen && (
                    <span
                      style={{
                        position: "absolute",
                        top: 6,
                        right: 6,
                        background: accentColor,
                        color: "#FFFFFF",
                        fontSize: 10.5,
                        fontWeight: 600,
                        padding: "3px 8px",
                        borderRadius: 99,
                        display: "inline-flex",
                        alignItems: "center",
                        gap: 4,
                        boxShadow: "0 3px 10px rgba(15,23,42,0.22)",
                        whiteSpace: "nowrap",
                      }}
                    >
                      <Sparkles size={10} />
                      {isUploadedImg ? "点击拆图 / 精修" : isTableSlide ? "点击编辑三线表" : "点击微调图表与数据"}
                    </span>
                  )}
                </button>
              )}

              {/* Floating contextual toolbar for uploaded/split images */}
              {imageBarOpen && isUploadedImg && figOverlayStyle && (
                <div
                  onClick={(ev) => ev.stopPropagation()}
                  style={{
                    position: "absolute",
                    left: figOverlayStyle.left,
                    top: `max(8px, calc(${String(figOverlayStyle.top)} - 42px))`,
                    zIndex: 12,
                    display: "inline-flex",
                    alignItems: "center",
                    gap: 4,
                    padding: "4px 6px",
                    borderRadius: 9,
                    background: "#1A2029",
                    color: "#FFFFFF",
                    boxShadow: "0 10px 28px rgba(15,23,42,0.32)",
                  }}
                >
                  {onOpenWasher && (
                    <button
                      type="button"
                      onClick={() => {
                        setImageBarOpen(false);
                        onOpenWasher();
                      }}
                      style={{ display: "inline-flex", alignItems: "center", gap: 4, border: "none", background: "transparent", color: "#FFFFFF", fontSize: 11, fontWeight: 600, padding: "4px 8px", borderRadius: 6, cursor: "pointer" }}
                    >
                      <Wand2 size={11} /> 洗图重标
                    </button>
                  )}
                  {onOpenSplitter && (
                    <button
                      type="button"
                      onClick={() => {
                        setImageBarOpen(false);
                        onOpenSplitter();
                      }}
                      style={{ display: "inline-flex", alignItems: "center", gap: 4, border: "none", background: "transparent", color: "#FFFFFF", fontSize: 11, fontWeight: 600, padding: "4px 8px", borderRadius: 6, cursor: "pointer" }}
                    >
                      <Scissors size={11} /> 拆分子图
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() => {
                      setImageBarOpen(false);
                      onOpenInspector?.("replace");
                    }}
                    style={{ display: "inline-flex", alignItems: "center", gap: 4, border: "none", background: "transparent", color: "#FFFFFF", fontSize: 11, fontWeight: 600, padding: "4px 8px", borderRadius: 6, cursor: "pointer" }}
                  >
                    <Upload size={11} /> 换图
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setImageBarOpen(false);
                      onOpenInspector?.("params");
                    }}
                    style={{ display: "inline-flex", alignItems: "center", gap: 4, border: "none", background: accentColor, color: "#FFFFFF", fontSize: 11, fontWeight: 600, padding: "4px 8px", borderRadius: 6, cursor: "pointer" }}
                  >
                    <SlidersHorizontal size={11} /> 缩放微调
                  </button>
                  <button
                    type="button"
                    aria-label="关闭工具条"
                    onClick={() => setImageBarOpen(false)}
                    style={{ border: "none", background: "transparent", color: "#94A3B8", cursor: "pointer", padding: "2px 4px", display: "inline-flex" }}
                  >
                    <X size={12} />
                  </button>
                </div>
              )}
            </>
          ) : (
            <div style={{ color: "var(--ink-muted)", fontSize: 13 }}>正在渲染预览...</div>
          )}
        </div>

        {/* Nearby Multi-Line WYSIWYG Popover Bubble (Zero truncation for long titles/subtitles!) */}
        {editingField && (
          <div
            onClick={(ev) => ev.stopPropagation()}
            style={{
              position: "absolute",
              left: "50%",
              transform: "translateX(-50%)",
              top: editingField === "citation" ? undefined : editingField === "title" ? (isCover ? "20%" : "6%") : isCover ? "40%" : "17%",
              bottom: editingField === "citation" ? "10%" : undefined,
              width: "min(680px, 92%)",
              background: "#FFFFFF",
              border: `1.5px solid ${accentColor}`,
              borderRadius: 10,
              boxShadow: "0 18px 44px rgba(15, 23, 42, 0.24)",
              padding: "10px 12px",
              zIndex: 20,
              display: "flex",
              flexDirection: "column",
              gap: 7,
            }}
          >
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", fontSize: 11.5 }}>
              <span style={{ fontWeight: 700, color: accentColor }}>
                {editingField === "title"
                  ? "编辑标题"
                  : editingField === "takeaway"
                    ? isCover
                      ? "编辑副标题"
                      : "编辑核心结论"
                    : "编辑页底文献角标"}
              </span>
              <span style={{ fontSize: 10.5, color: "var(--ink-muted)" }}>
                {editingField === "citation"
                  ? "支持直接粘贴 DOI / BibTeX 自动格式化"
                  : "支持 CO_2 / Fe^{3+} / $E=mc^2$ · Ctrl+Enter 完成"}
              </span>
            </div>
            <textarea
              autoFocus
              rows={editingField === "citation" ? 2 : 3}
              className="editorial-textarea"
              value={editDraft}
              onChange={(e) => setEditDraft(e.target.value)}
              onPaste={(e) => {
                if (editingField !== "citation") return;
                const pasted = e.clipboardData.getData("text");
                if (pasted && (/^@\w+\s*\{/.test(pasted.trim()) || /10\.\d{4,9}\//.test(pasted))) {
                  e.preventDefault();
                  setEditDraft(formatCompactCitation(pasted));
                }
              }}
              onKeyDown={(e) => {
                if (e.key === "Escape") {
                  e.preventDefault();
                  setEditingField(null);
                } else if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
                  e.preventDefault();
                  commitInlineEditor();
                }
              }}
              placeholder={
                editingField === "citation"
                  ? "例如：Zhang et al., Nat. Chem., 2025（或直接粘贴 DOI / BibTeX）"
                  : "输入完整内容，支持多行自动换行，不会截断..."
              }
              style={{
                width: "100%",
                fontSize: 13.5,
                lineHeight: 1.55,
                resize: "vertical",
                minHeight: editingField === "citation" ? 54 : 74,
              }}
            />
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8 }}>
              <span style={{ fontSize: 10.5, color: "var(--ink-muted)" }}>
                共 {editDraft.length} 字 · Esc 取消
              </span>
              <div style={{ display: "inline-flex", gap: 6 }}>
                <button
                  type="button"
                  className="btn-editorial-ghost"
                  style={{ padding: "3px 10px", fontSize: 11.5 }}
                  onClick={() => setEditingField(null)}
                >
                  取消
                </button>
                <button
                  type="button"
                  className="studio-btn-dark"
                  style={{ height: 27, padding: "0 12px", fontSize: 11.5, background: accentColor }}
                  onClick={commitInlineEditor}
                >
                  应用到画布
                </button>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Slim Contextual Bottom Bar (Replaces truncated single-line inputs!) */}
      <div
        style={{
          width: "100%",
          maxWidth: 1280,
          margin: "0 auto",
          flexShrink: 0,
          background: "var(--surface-pure)",
          borderRadius: 8,
          border: "1px solid var(--rule-hairline)",
          padding: "7px 11px",
          display: "flex",
          flexDirection: "column",
          gap: 8,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8, flexWrap: "wrap" }}>
          <div style={{ display: "inline-flex", alignItems: "center", gap: 6, flexWrap: "wrap", fontSize: 11.5 }}>
            <span style={{ fontSize: 11, color: "var(--ink-muted)" }}>直接点画布文字可原地改写：</span>
            <button
              type="button"
              className="btn-editorial-ghost"
              onClick={() => openInlineEditor("title")}
              style={{ padding: "3px 9px", fontSize: 11.5, display: "inline-flex", alignItems: "center", gap: 4 }}
            >
              <Pencil size={10} /> 标题
            </button>
            {slide.slide_type !== "toc" && (
              <button
                type="button"
                className="btn-editorial-ghost"
                onClick={() => openInlineEditor("takeaway")}
                style={{ padding: "3px 9px", fontSize: 11.5, display: "inline-flex", alignItems: "center", gap: 4 }}
              >
                <Pencil size={10} /> {isCover ? "副标题" : "核心结论"}
              </button>
            )}
            {slide.slide_type === "content" && (
              <>
                <button
                  type="button"
                  className="btn-editorial-ghost"
                  onClick={() => openInlineEditor("citation")}
                  style={{ padding: "3px 9px", fontSize: 11.5, maxWidth: 260, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}
                  title={slide.citation || "添加页底文献角标"}
                >
                  {slide.citation ? `引文：${slide.citation}` : "+ 文献角标"}
                </button>
                {(() => {
                  const refSl = findReferenceSlide(deck);
                  const totalCits = collectUniqueCitations(deck).length;
                  if (refSl && totalCits > 0) {
                    return (
                      <span style={{ fontSize: 10.5, color: "var(--audit-sage)", whiteSpace: "nowrap" }}>
                        已汇总 {totalCits} 条
                      </span>
                    );
                  }
                  if (!refSl && totalCits > 0 && onAddReferenceSlide) {
                    return (
                      <button
                        type="button"
                        className="btn-editorial-ghost"
                        onClick={onAddReferenceSlide}
                        style={{ padding: "3px 8px", fontSize: 10.5, whiteSpace: "nowrap" }}
                      >
                        + 参考文献页
                      </button>
                    );
                  }
                  return null;
                })()}
              </>
            )}
          </div>

          <button
            type="button"
            className="btn-editorial-ghost"
            onClick={() => setShowNotes(!showNotes)}
            style={{ padding: "3px 10px", fontSize: 11.5, flexShrink: 0 }}
          >
            {showNotes ? "收起备注" : "演讲备注"}
          </button>
        </div>

        {showNotes && (
          <textarea
            rows={3}
            className="editorial-textarea"
            value={slide.speaker_notes}
            onChange={(e) => onUpdateSlide({ ...slide, speaker_notes: e.target.value })}
            placeholder="输入本页口头讲稿或答辩备答要点..."
            style={{ fontSize: 12.5, lineHeight: 1.55 }}
          />
        )}
      </div>

      {zoomOpen && previewUrl && (
        <div
          onClick={() => setZoomOpen(false)}
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(15, 23, 42, 0.88)",
            zIndex: 80,
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            justifyContent: "center",
            padding: 20,
            overflow: "auto",
          }}
        >
          <div
            onClick={(ev) => ev.stopPropagation()}
            style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 10 }}
          >
            <button
              type="button"
              className="btn-editorial-ghost"
              onClick={() => setActualSize((v) => !v)}
              style={{ padding: "4px 10px", fontSize: 11.5 }}
            >
              {actualSize ? "适配窗口" : "100% 原始清晰度"}
            </button>
            {onPrevSlide && onNextSlide && (
              <>
                <button type="button" className="btn-editorial-ghost" disabled={slide.slide_no <= 1} onClick={onPrevSlide} style={{ padding: "4px 10px", fontSize: 11.5 }}>
                  ← 上一页
                </button>
                <button type="button" className="btn-editorial-ghost" disabled={slide.slide_no >= (totalSlides || deck.slides.length)} onClick={onNextSlide} style={{ padding: "4px 10px", fontSize: 11.5 }}>
                  下一页 →
                </button>
              </>
            )}
            <button type="button" className="btn-editorial-ghost" onClick={() => setZoomOpen(false)} style={{ padding: "4px 10px", fontSize: 11.5 }}>
              关闭 (Esc)
            </button>
          </div>
          <div
            onClick={(ev) => ev.stopPropagation()}
            style={{
              position: "relative",
              aspectRatio: "16 / 9",
              width: actualSize ? 1280 : "min(94vw, calc(84vh * 16 / 9))",
              background: "#FFFFFF",
              boxShadow: "0 24px 64px rgba(0, 0, 0, 0.55)",
              overflow: "hidden",
            }}
          >
            <img
              src={previewUrl}
              alt={`Slide ${slide.slide_no} HD`}
              style={{
                width: "100%",
                height: "100%",
                objectFit: "contain",
                display: "block",
              }}
            />
            <SlideLogoOverlay
              slide={slide}
              deck={deck}
              profile={institutionProfile}
              accentColor={accentColor}
              visible={activeLayers.includes("L2")}
            />
          </div>
          <div className="font-mono" style={{ color: "#CBD5E1", fontSize: 11.5, marginTop: 10 }}>
            1920 × 1080 FULL HD · # {slide.slide_no}/{totalSlides || deck.slides.length}
          </div>
        </div>
      )}
    </main>
  );
};
