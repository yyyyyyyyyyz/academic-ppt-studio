import React from "react";
import { Plus, Trash2 } from "lucide-react";
import type { AuditReport, SlideSpec } from "../types/deckSpec";

interface DeckOutlinePanelProps {
  slides: SlideSpec[];
  selectedSlideNo: number;
  accentColor?: string;
  auditReport?: AuditReport | null;
  onSelectSlide: (slideNo: number) => void;
  onAddContentSlide: () => void;
  onAddDividerSlide?: () => void;
  onDeleteSlide: (slideNo: number) => void;
}

export const DeckOutlinePanel: React.FC<DeckOutlinePanelProps> = ({
  slides,
  selectedSlideNo,
  accentColor = "#0F0F0F",
  auditReport = null,
  onSelectSlide,
  onAddContentSlide,
  onAddDividerSlide,
  onDeleteSlide,
}) => {
  const issueSlideNos = new Set<number>();
  if (auditReport?.violations?.length) {
    for (const v of auditReport.violations) {
      if (typeof v.slide_no === "number") issueSlideNos.add(v.slide_no);
    }
  }
  return (
    <aside
      className="deck-outline-aside"
      style={{
        width: 204,
        background: "#FAFBFC",
        borderRight: "1px solid rgba(15, 23, 42, 0.08)",
        display: "flex",
        flexDirection: "column",
        height: "100%",
        flexShrink: 0,
      }}
    >
      {/* Clean Header */}
      <div
        style={{
          height: 44,
          padding: "0 12px",
          borderBottom: "1px solid rgba(15, 23, 42, 0.07)",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          flexShrink: 0,
        }}
      >
        <div style={{ display: "flex", alignItems: "baseline", gap: 5 }}>
          <span style={{ fontSize: 12, fontWeight: 700, color: "var(--ink-primary)" }}>幻灯片大纲</span>
          <span className="font-mono" style={{ fontSize: 10.5, color: "var(--ink-muted)" }}>
            ({slides.length} 页)
          </span>
        </div>
      </div>

      {/* Scrollable Slide List */}
      <div className="deck-outline-list" style={{ flex: 1, overflowY: "auto", padding: 6, display: "flex", flexDirection: "column", gap: 3 }}>
        {slides.map((sl) => {
          const active = sl.slide_no === selectedSlideNo;
          const fig = sl.figure_spec;
          const kindLabel =
            sl.slide_type === "cover"
              ? "封面"
              : sl.slide_type === "toc"
                ? "目录"
                : sl.slide_type === "part_divider"
                  ? "过渡"
                  : sl.slide_type === "closing"
                    ? "尾页"
                    : fig?.assets?.[0]?.engine === "cylview_3d"
                      ? "3D"
                      : fig?.assets?.[0]?.engine === "chemdraw_rdkit"
                        ? "2D"
                        : fig?.assets?.[0]?.engine === "origin_plot"
                          ? "图表"
                          : fig?.assets?.[0]?.engine === "vector_mech"
                            ? "排版"
                            : fig?.assets?.[0]?.engine === "uploaded_image"
                              ? "文献图"
                              : "正文";

          return (
            <div
              key={sl.slide_no}
              className="deck-outline-item"
              onClick={() => onSelectSlide(sl.slide_no)}
              style={{
                borderRadius: 10,
                padding: "7px 9px",
                cursor: "pointer",
                border: active ? `1.5px solid ${accentColor}` : "1px solid rgba(15, 23, 42, 0.06)",
                background: active ? "#F1F5F9" : "#FFFFFF",
                boxShadow: active ? "0 2px 6px rgba(15, 23, 42, 0.06)" : "none",
                transition: "all 120ms ease",
              }}
            >
              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 6, marginBottom: 4 }}>
                <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                  <span className="font-mono" style={{ fontSize: 10.5, fontWeight: 700, color: active ? accentColor : "#94A3B8" }}>
                    #{String(sl.slide_no).padStart(2, "0")}
                  </span>
                  <span
                    style={{
                      padding: "1px 6px",
                      borderRadius: 4,
                      fontSize: 10,
                      fontWeight: 600,
                      background: active ? accentColor : "#F1F5F9",
                      color: active ? "#FFFFFF" : "#475569",
                    }}
                  >
                    {kindLabel}
                  </span>
                </span>

                {(sl.slide_type === "content" || sl.slide_type === "part_divider") && slides.length > 3 && (
                  <button
                    type="button"
                    title="删除当前页"
                    onClick={(e) => {
                      e.stopPropagation();
                      onDeleteSlide(sl.slide_no);
                    }}
                    style={{ border: "none", background: "transparent", cursor: "pointer", padding: 2, color: "#94A3B8" }}
                  >
                    <Trash2 size={12} />
                  </button>
                )}
              </div>

              <div
                style={{
                  fontSize: 12,
                  fontWeight: active ? 700 : 500,
                  color: active ? "#0F172A" : "#334155",
                  lineHeight: 1.35,
                  whiteSpace: "nowrap",
                  overflow: "hidden",
                  textOverflow: "ellipsis",
                }}
              >
                {sl.title || sl.section_name}
              </div>

              {sl.slide_type === "content" && auditReport && (
                <div style={{ display: "flex", flexWrap: "wrap", gap: 4, marginTop: 5 }}>
                  {issueSlideNos.has(sl.slide_no) ? (
                    <span style={{ fontSize: 9.5, padding: "1px 5px", borderRadius: 4, background: "#FEF3C7", color: "#B45309", fontWeight: 600 }}>
                      待优化
                    </span>
                  ) : (
                    <span style={{ fontSize: 9.5, padding: "1px 5px", borderRadius: 4, background: "#ECFDF5", color: "#047857", fontWeight: 600 }}>
                      已通过
                    </span>
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Compact Sticky Bottom Footer */}
      <div
        style={{
          padding: 10,
          borderTop: "1px solid rgba(15, 23, 42, 0.08)",
          background: "#FFFFFF",
          display: "flex",
          alignItems: "center",
          gap: 8,
          flexShrink: 0,
        }}
      >
        {onAddDividerSlide && (
          <button type="button" onClick={onAddDividerSlide} className="studio-btn-ghost" style={{ flex: 1, height: 30, fontSize: 11.5 }}>
            <Plus size={13} /> 过渡页
          </button>
        )}
        <button type="button" onClick={onAddContentSlide} className="studio-btn-ghost" style={{ flex: 1, height: 30, fontSize: 11.5 }}>
          <Plus size={13} /> 正文页
        </button>
      </div>
    </aside>
  );
};
