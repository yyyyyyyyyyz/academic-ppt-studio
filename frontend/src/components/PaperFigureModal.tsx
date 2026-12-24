import React, { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { FileText, Sparkles, X } from "lucide-react";
import { fetchPaperFigureSkill } from "../api/client";
import { MechanismStudioPanel } from "./MechanismStudioPanel";
import { V6DataAndWasherTabs } from "./V6DataAndWasherTabs";
import type { V6CollageApplyPayload, V6DataSyncPayload, V6WasherApplyPayload } from "./V6DataAndWasherTabs";
import type { ParadigmId } from "../utils/draftStorage";
import type {
  DisciplineInfo,
  DisciplineOptionId,
  GeneratedPaperFigure,
  PaletteInfo,
} from "../types/deckSpec";

interface PaperFigureModalProps {
  open: boolean;
  embedded?: boolean;
  hideStudioTabs?: boolean;
  hideInnerV6Tabs?: boolean;
  disciplines: DisciplineInfo[];
  palettes: PaletteInfo[];
  activeDiscipline: DisciplineOptionId;
  activePaletteId?: string;
  activeParadigm?: ParadigmId;
  initialStudioTab?: "v6studio" | "paper";
  initialV6SubTab?: "charts" | "washer" | "collage" | "export";
  initialWasherRelPath?: string;
  hasActiveSlide: boolean;
  busy?: boolean;
  onClose: () => void;
  onInsertFigureToSlide?: (fig: GeneratedPaperFigure) => Promise<void>;
  onApplyV6ChartToSlide?: (payload: V6DataSyncPayload) => Promise<void>;
  onApplyV6WashedToSlide?: (payload: V6WasherApplyPayload) => Promise<void>;
  onApplyV6CollageToSlide?: (payload: V6CollageApplyPayload) => Promise<void>;
  onCreditsUpdated?: (credits: number) => void;
  aiConfigSignature?: string;
  onOpenModelSettings?: () => void;
}

export const PaperFigureModal: React.FC<PaperFigureModalProps> = ({
  open,
  embedded = false,
  hideStudioTabs = false,
  hideInnerV6Tabs = false,
  disciplines: _disciplines,
  palettes,
  activeDiscipline: _activeDiscipline,
  activePaletteId,
  activeParadigm = "cs_eng",
  initialStudioTab = "v6studio",
  initialV6SubTab = "charts",
  initialWasherRelPath = "",
  hasActiveSlide,
  busy = false,
  onClose,
  onInsertFigureToSlide,
  onApplyV6ChartToSlide,
  onApplyV6WashedToSlide,
  onApplyV6CollageToSlide,
  onCreditsUpdated,
  aiConfigSignature,
  onOpenModelSettings,
}) => {
  const [studioMode, setStudioMode] = useState<"v6studio" | "paper">(initialStudioTab);
  const [skillContent, setSkillContent] = useState<string>("");
  const [skillOpen, setSkillOpen] = useState<boolean>(false);

  useEffect(() => {
    if (!open) return;
    setStudioMode(initialStudioTab);
    fetchPaperFigureSkill()
      .then((res) => {
        if (res.content) setSkillContent(res.content);
      })
      .catch(() => {});
  }, [open, initialStudioTab]);

  if (!open) return null;

  const accent = "#111827";

  const studioShell = (
    <>
      <div
        className={embedded ? "embedded-workbench-shell" : "studio-modal-shell"}
        style={{
          maxWidth: embedded ? "100%" : 1040,
          width: "100%",
          height: embedded ? "100%" : "88vh",
          background: "#FFFFFF",
          backgroundColor: "#FFFFFF",
          opacity: 1,
          isolation: "isolate",
          display: "flex",
          flexDirection: "column",
          overflow: "hidden",
        }}
        onClick={(e) => e.stopPropagation()}
      >
        {/* Top Header */}
        <div className={embedded ? "studio-modal-header embedded-mobile-hide-header" : "studio-modal-header"} style={{ padding: embedded ? "12px 24px" : "14px 24px" }}>
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <div
              style={{
                width: 28,
                height: 28,
                borderRadius: 8,
                background: "#111827",
                color: "#FFFFFF",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
              }}
            >
              <Sparkles size={14} />
            </div>
            <div style={{ fontSize: 15, fontWeight: 700, color: "#0F172A", display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap", minWidth: 0 }}>
              <span>{studioMode === "paper" ? "文案生成机制图工坊" : "科研统计绘图与洗图"}</span>
              {!hasActiveSlide && (
                <span
                  className="mobile-hide"
                  style={{
                    fontSize: 11,
                    fontWeight: 500,
                    padding: "3px 9px",
                    borderRadius: 999,
                    background: "#F1F5F9",
                    color: "#475569",
                  }}
                >
                  {studioMode === "paper" ? "PNG / SVG / PDF / PPTX / CDXML / Blender" : "独立导出 600 DPI / SVG"}
                </span>
              )}
            </div>
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: 8, flexShrink: 0 }}>
            {!hideStudioTabs && (
              <div style={{ display: "inline-flex", padding: 3, borderRadius: 10, background: "#F1F5F9", border: "1px solid rgba(15,23,42,0.06)" }}>
                <button
                  type="button"
                  onClick={() => setStudioMode("v6studio")}
                  style={{
                    padding: "5px 11px",
                    fontSize: 12,
                    fontWeight: studioMode === "v6studio" ? 600 : 500,
                    borderRadius: 7,
                    border: "none",
                    cursor: "pointer",
                    whiteSpace: "nowrap",
                    background: studioMode === "v6studio" ? "#FFFFFF" : "transparent",
                    color: studioMode === "v6studio" ? accent : "#475569",
                  }}
                >
                  OriginPro 绘图 &amp; 洗图
                </button>
                <button
                  type="button"
                  onClick={() => setStudioMode("paper")}
                  style={{
                    padding: "5px 11px",
                    fontSize: 12,
                    fontWeight: studioMode === "paper" ? 600 : 500,
                    borderRadius: 7,
                    border: "none",
                    cursor: "pointer",
                    whiteSpace: "nowrap",
                    background: studioMode === "paper" ? "#FFFFFF" : "transparent",
                    color: studioMode === "paper" ? accent : "#475569",
                  }}
                >
                  机制图 · Blender / ChemDraw
                </button>
              </div>
            )}
            <button
              type="button"
              className="studio-btn-ghost"
              style={{ height: 32, fontSize: 12, whiteSpace: "nowrap" }}
              onClick={() => setSkillOpen((v) => !v)}
            >
              <FileText size={13} />
              {skillOpen ? "收起规范" : "绘图规范"}
            </button>
            {!embedded && (
              <button type="button" onClick={onClose} className="studio-icon-btn" title="关闭">
                <X size={16} />
              </button>
            )}
          </div>
        </div>

        {skillOpen && (
          <div style={{ padding: "10px 18px", borderBottom: "1px solid #E2E8F0", background: "#F8FAFC", maxHeight: 160, overflowY: "auto" }}>
            <pre className="font-mono" style={{ margin: 0, fontSize: 11, lineHeight: 1.5, color: "#334155", whiteSpace: "pre-wrap" }}>
              {skillContent || "正在加载科研绘图规范..."}
            </pre>
          </div>
        )}

        {studioMode === "v6studio" ? (
          <div className="embedded-workbench-body" style={{ flex: 1, minHeight: 0, overflowY: "auto", padding: 18, background: "#FFFFFF" }}>
            <div style={{ maxWidth: 980, margin: "0 auto", background: "#FFFFFF" }}>
              <V6DataAndWasherTabs
                slideKey={`modal_${activeParadigm}`}
                paletteId={activePaletteId || "editorial_cool"}
                accentColor={accent}
                paradigm={activeParadigm}
                initialTab={initialV6SubTab}
                initialWasherRelPath={initialWasherRelPath}
                hasActiveSlide={hasActiveSlide}
                layout="wide"
                hideInnerTabs={hideInnerV6Tabs}
                onApplyChartToSlide={onApplyV6ChartToSlide}
                onApplyWashedToSlide={onApplyV6WashedToSlide}
                onApplyCollageToSlide={onApplyV6CollageToSlide}
              />
            </div>
          </div>
        ) : (
          <div className="embedded-workbench-body" style={{ flex: 1, minHeight: 0, overflowY: "auto", padding: 16, background: "#F8FAFC" }}>
            <MechanismStudioPanel
              palettes={palettes}
              activePaletteId={activePaletteId}
              hasActiveSlide={hasActiveSlide}
              busy={busy}
              aiConfigSignature={aiConfigSignature}
              onOpenModelSettings={onOpenModelSettings}
              onInsertFigureToSlide={onInsertFigureToSlide}
              onCreditsUpdated={onCreditsUpdated}
            />
          </div>
        )}
      </div>
    </>
  );

  if (embedded) {
    return studioShell;
  }

  return createPortal(
    <div className="studio-modal-backdrop" style={{ zIndex: 1000 }} onClick={onClose}>
      {studioShell}
    </div>,
    document.body,
  );
};
