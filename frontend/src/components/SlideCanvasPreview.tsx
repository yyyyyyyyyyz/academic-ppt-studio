import React, { useEffect, useState } from "react";
import { COVER_TEMPLATE_OPTIONS } from "../types/deckSpec";
import type { CoverTemplateId, DeckSpec, LayoutId, SlideSpec } from "../types/deckSpec";
import { resolveSlideLogoSlot, SLIDE_H_IN, SLIDE_W_IN } from "../utils/logoPlacement";
import { getDarkBgLogoUrl, getLightBgLogoUrl, hasCustomLogo } from "../utils/profileStorage";
import type { InstitutionProfile } from "../utils/profileStorage";
import { formatCompactCitation, findReferenceSlide, collectUniqueCitations } from "../utils/citationFormatter";
import { SmoothSlideImage } from "./SmoothSlideImage";

const LAYOUT_OPTIONS: Array<{ id: LayoutId; label: string }> = [
  { id: "three_line_table", label: "学术三线表" },
  { id: "pdf_summary_left2_rightfig", label: "PDF · 左二摘要+右图谱" },
  { id: "pdf_butterfly_vs", label: "PDF · 蝴蝶对撞双翼" },
  { id: "pdf_dual_header_fig_cards", label: "PDF · 目标栏+双拼实证" },
  { id: "pdf_donut_3sector_right", label: "PDF · 三环扇区+右图谱" },
  { id: "pdf_banner_dualfig_bottom", label: "PDF · 顶部要点+三列结论" },
  { id: "pdf_center_fig_dual_wings", label: "PDF · 中心全景+双翼六卡" },
  { id: "pdf_radial_4corner_ring", label: "PDF · 四角中心辐射环" },
  { id: "pdf_tri_column_fig_cards", label: "PDF · 三柱并列展卡" },
  { id: "pdf_gantt_5yr_matrix", label: "PDF · 五阶段甘特矩阵" },
  { id: "pdf_ascending_4step_timeline", label: "PDF · 四阶梯递进跃迁" },
  { id: "pdf_left_hero_fig_right_3stack", label: "PDF · 左主图+右三叠标签" },
  { id: "bento_mosaic_grid", label: "Bento 拼贴全景" },
  { id: "fishbone_cause_matrix", label: "多维因果鱼骨" },
  { id: "concentric_target_layers", label: "三层同心架构" },
  { id: "funnel_screening_flow", label: "四级漏斗筛选" },
  { id: "step_ladder_evolution", label: "四阶梯跃迁" },
  { id: "swimlane_roadmap_grid", label: "四×三泳道甘特" },
  { id: "lit_overview_dual_card", label: "双分子卡片" },
  { id: "mechanism_3col_flow", label: "三栏构象" },
  { id: "data_dashboard_table", label: "数据看板" },
  { id: "bg_top_summary_3box", label: "三框对比" },
  { id: "pain_points_left_arrows", label: "痛点列表" },
  { id: "fig_left_3step_chain", label: "左图右链" },
  { id: "vs_center_wing", label: "双翼对比" },
  { id: "roadmap_layered_matrix", label: "路线矩阵" },
  { id: "timeline_chevron_flow", label: "五阶流程轴" },
  { id: "quadrant_2x2_matrix", label: "四象限矩阵" },
  { id: "hub_spoke_radial", label: "中心环辐射" },
  { id: "dual_compare_cards", label: "双栏 VS 对照" },
  { id: "tri_column_showcase", label: "三栏立柱展" },
  { id: "frameless_63_37", label: "极简 63:37" },
  { id: "split_50_50", label: "极简 50:50" },
  { id: "full_roadmap", label: "全幅路线" },
];

const FONT_PRESETS = [
  { id: "arial_msyh", label: "Arial + 微软雅黑", latin: "Arial", ea: "微软雅黑" },
  { id: "times_simsun", label: "Times + 宋体", latin: "Times New Roman", ea: "宋体" },
  { id: "times_msyh", label: "Times + 微软雅黑", latin: "Times New Roman", ea: "微软雅黑" },
];

interface SlideCanvasPreviewProps {
  deck: DeckSpec;
  slide: SlideSpec;
  totalSlides?: number;
  previewUrl?: string;
  accentColor?: string;
  institutionProfile?: InstitutionProfile | null;
  layoutLabels?: Record<string, string>;
  activeLayers: string[];
  onToggleLayer: (layer: string) => void;
  onUpdateSlide: (updated: SlideSpec) => void;
  onUpdateFonts?: (ea: string, latin: string) => void;
  onUpdateCoverTemplate?: (tpl: CoverTemplateId) => void;
  onPrevSlide?: () => void;
  onNextSlide?: () => void;
  onAddReferenceSlide?: () => void;
}

const maskBgFor = (color: "white" | "alabaster" | "primary", accentColor: string): string => {
  if (color === "primary") return accentColor;
  if (color === "alabaster") return "#FAFAF8";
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
  const src = slot.isDarkBg ? getDarkBgLogoUrl(profile) : getLightBgLogoUrl(profile);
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
  accentColor = "var(--rule-strong)",
  institutionProfile,
  layoutLabels,
  activeLayers,
  onToggleLayer,
  onUpdateSlide,
  onUpdateFonts,
  onUpdateCoverTemplate,
  onPrevSlide,
  onNextSlide,
  onAddReferenceSlide,
}) => {
  const [showNotes, setShowNotes] = useState(false);
  const [zoomOpen, setZoomOpen] = useState(false);
  const [actualSize, setActualSize] = useState(false);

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
  const curLatin = deck.locked_standards?.fonts?.latin || "Arial";
  const curEa = deck.locked_standards?.fonts?.ea || "微软雅黑";
  const curFontId = FONT_PRESETS.find((f) => f.latin === curLatin && f.ea === curEa)?.id || "arial_msyh";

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
        background: "var(--paper-bg)",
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
          padding: "7px 11px",
          background: "#FFFFFF",
          borderRadius: 10,
          border: "1px solid var(--rule-hairline)",
          borderTop: `2px solid ${accentColor}`,
          boxShadow: "var(--shadow-xs)",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap", fontSize: 12 }}>
          {onUpdateFonts && (
            <select
              className="editorial-select"
              value={curFontId}
              onChange={(e) => {
                const found = FONT_PRESETS.find((f) => f.id === e.target.value);
                if (found) onUpdateFonts(found.ea, found.latin);
              }}
              style={{ width: "auto", fontSize: 12, padding: "4px 8px", background: "var(--paper-bg)" }}
            >
              {FONT_PRESETS.map((fp) => (
                <option key={fp.id} value={fp.id}>
                  {fp.label}
                </option>
              ))}
            </select>
          )}

          {(slide.slide_type === "cover" || slide.slide_type === "closing") && onUpdateCoverTemplate && (
            <select
              className="editorial-select"
              value={deck.meta.cover_template || "hero_band_bottom_bar"}
              onChange={(e) => onUpdateCoverTemplate(e.target.value as CoverTemplateId)}
              style={{ width: "auto", fontSize: 12, padding: "4px 8px", background: "var(--paper-bg)" }}
            >
              {COVER_TEMPLATE_OPTIONS.map((tpl) => (
                <option key={tpl.id} value={tpl.id}>
                  {tpl.name}
                </option>
              ))}
            </select>
          )}

          {slide.slide_type === "content" && (
            <select
              className="editorial-select"
              value={slide.layout_id}
              onChange={(e) => onUpdateSlide({ ...slide, layout_id: e.target.value as LayoutId })}
              style={{ width: "auto", fontSize: 12, padding: "4px 8px", background: "var(--paper-bg)" }}
            >
              {LAYOUT_OPTIONS.map((opt) => (
                <option key={opt.id} value={opt.id}>
                  {layoutLabels?.[opt.id] || opt.label}
                </option>
              ))}
            </select>
          )}
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          {onPrevSlide && onNextSlide && (
            <div style={{ display: "inline-flex", alignItems: "center", border: "1px solid #D5D1C8", borderRadius: 2, overflow: "hidden" }}>
              <button
                type="button"
                className="btn-editorial-ghost"
                disabled={slide.slide_no <= 1}
                onClick={onPrevSlide}
                style={{ border: "none", padding: "4px 8px", fontSize: 11.5 }}
                title="上一页"
              >
                ←
              </button>
              <span className="font-mono" style={{ padding: "0 7px", fontSize: 11, color: "var(--ink-secondary)" }}>
                {slide.slide_no}/{totalSlides || deck.slides.length}
              </span>
              <button
                type="button"
                className="btn-editorial-ghost"
                disabled={slide.slide_no >= (totalSlides || deck.slides.length)}
                onClick={onNextSlide}
                style={{ border: "none", borderLeft: "1px solid #D5D1C8", padding: "4px 8px", fontSize: 11.5 }}
                title="下一页"
              >
                →
              </button>
            </div>
          )}
          {previewUrl && (
            <button
              type="button"
              className="btn-editorial-ghost"
              onClick={() => setZoomOpen(true)}
              style={{ fontSize: 11.5, padding: "4px 10px" }}
            >
              高清放大
            </button>
          )}
          <div style={{ display: "inline-flex", gap: 4, alignItems: "center" }}>
            {[
              { id: "L1", label: "配图", title: "点击切换显示/隐藏配图层" },
              { id: "L2", label: "版式框", title: "点击切换显示/隐藏版式框层" },
              { id: "L3", label: "文字", title: "点击切换显示/隐藏文字层" },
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
                    gap: 4,
                    fontSize: 11.5,
                    padding: "4px 9px",
                    borderRadius: 6,
                    cursor: "pointer",
                    fontWeight: on ? 700 : 500,
                    border: on ? "1px solid var(--ink-primary)" : "1px dashed #C7C2B8",
                    background: on ? "var(--ink-primary)" : "#F4F2EC",
                    color: on ? "#FFFFFF" : "#94A3B8",
                    transition: "all 140ms ease",
                    whiteSpace: "nowrap",
                  }}
                >
                  <span
                    style={{
                      width: 6,
                      height: 6,
                      borderRadius: 99,
                      background: on ? "#86EFAC" : "#CBD5E1",
                      display: "inline-block",
                    }}
                  />
                  <span>{ly.label}</span>
                </button>
              );
            })}
          </div>
        </div>
      </div>

      {/* 16:9 Slide Preview — Smooth Preloaded Zero-Flash Presenter */}
      <div style={{ width: "100%", maxWidth: 1280, margin: "0 auto", flexShrink: 0 }}>
        <div
          onClick={() => previewUrl && setZoomOpen(true)}
          title={previewUrl ? "点击高清全屏查看" : undefined}
          style={{
            position: "relative",
            width: "100%",
            aspectRatio: "16 / 9",
            background: "#ffffff",
            borderRadius: 4,
            border: "1px solid #D6D2C8",
            boxShadow: "0 14px 36px rgba(23, 23, 23, 0.08)",
            overflow: "hidden",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            cursor: previewUrl ? "zoom-in" : "default",
          }}
        >
          {previewUrl ? (
            <>
              <SmoothSlideImage
                src={previewUrl}
                alt={`Slide ${slide.slide_no}`}
                style={{ width: "100%", height: "100%", objectFit: "contain" }}
              />
              <SlideLogoOverlay
                slide={slide}
                deck={deck}
                profile={institutionProfile}
                accentColor={accentColor}
                visible={activeLayers.includes("L2")}
              />
            </>
          ) : (
            <div style={{ color: "var(--ink-muted)", fontSize: 13 }}>正在渲染预览...</div>
          )}
        </div>
      </div>

      {/* Concise Text Editor */}
      <div
        style={{
          width: "100%",
          maxWidth: 1280,
          margin: "0 auto",
          flexShrink: 0,
          background: "var(--surface-pure)",
          borderRadius: 6,
          border: "1px solid var(--rule-hairline)",
          padding: 12,
          display: "flex",
          flexDirection: "column",
          gap: 10,
        }}
      >
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
          <label style={{ fontSize: 12 }}>
            <div style={{ display: "flex", justifyContent: "space-between", fontWeight: 600, marginBottom: 4, color: "var(--ink-secondary)" }}>
              <span>标题</span>
              <span style={{ fontSize: 10, fontWeight: 400, color: "var(--ink-muted)" }}>
                支持 CO_2 / Fe&#123;3+&#125; / $E=mc^2$
              </span>
            </div>
            <input
              className="editorial-input"
              value={slide.title}
              onChange={(e) => onUpdateSlide({ ...slide, title: e.target.value })}
            />
          </label>
          <label style={{ fontSize: 12 }}>
            <div style={{ fontWeight: 600, marginBottom: 4, color: "var(--ink-secondary)" }}>核心结论</div>
            <input
              className="editorial-input"
              value={slide.takeaway}
              onChange={(e) => onUpdateSlide({ ...slide, takeaway: e.target.value })}
            />
          </label>
        </div>

        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8, flexWrap: "wrap" }}>
          {slide.slide_type === "content" ? (
            <div style={{ display: "flex", alignItems: "center", gap: 6, flex: 1, minWidth: 260 }}>
              <span style={{ fontSize: 11.5, fontWeight: 600, color: "var(--ink-secondary)", whiteSpace: "nowrap" }}>
                引文
              </span>
              <input
                className="editorial-input"
                value={slide.citation || ""}
                onChange={(e) => onUpdateSlide({ ...slide, citation: e.target.value })}
                onPaste={(e) => {
                  const pasted = e.clipboardData.getData("text");
                  if (pasted && (/^@\w+\s*\{/.test(pasted.trim()) || /10\.\d{4,9}\//.test(pasted))) {
                    e.preventDefault();
                    onUpdateSlide({ ...slide, citation: formatCompactCitation(pasted) });
                  }
                }}
                onBlur={(e) => {
                  const raw = e.target.value.trim();
                  if (!raw) return;
                  const fmt = formatCompactCitation(raw);
                  if (fmt && fmt !== raw) {
                    onUpdateSlide({ ...slide, citation: fmt });
                  }
                }}
                placeholder="粘贴 DOI、BibTeX 或 作者, 期刊, 年份"
                style={{ flex: 1, height: 28, fontSize: 11.5 }}
              />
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
            </div>
          ) : (
            <span />
          )}

          <button
            type="button"
            className="btn-editorial-ghost"
            onClick={() => setShowNotes(!showNotes)}
            style={{ padding: "4px 10px", fontSize: 11.5, flexShrink: 0 }}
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
