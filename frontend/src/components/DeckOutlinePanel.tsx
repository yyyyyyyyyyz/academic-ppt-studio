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
  accentColor = "#2563EB",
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
      style={{
        width: 192,
        background: "#FFFFFF",
        borderRight: "1px solid var(--rule-hairline)",
        borderTop: `2px solid ${accentColor}`,
        display: "flex",
        flexDirection: "column",
        height: "100%",
        flexShrink: 0,
      }}
    >
      {/* Clean Header */}
      <div
        style={{
          height: 42,
          padding: "0 10px",
          borderBottom: "1px solid var(--rule-hairline)",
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
      <div style={{ flex: 1, overflowY: "auto", padding: 6, display: "flex", flexDirection: "column", gap: 3 }}>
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
              onClick={() => onSelectSlide(sl.slide_no)}
              style={{
                borderRadius: 7,
                padding: "6px 8px",
                cursor: "pointer",
                border: active ? "1px solid #CBD5E1" : "1px solid transparent",
                borderLeft: active ? `3px solid ${accentColor}` : "1px solid transparent",
                background: active ? "#F8FAFC" : "#FFFFFF",
                boxShadow: active ? "0 1px 2px rgba(15, 23, 42, 0.05)" : "none",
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

              {sl.slide_type === "content" && (
                <div style={{ display: "flex", flexWrap: "wrap", gap: 4, marginTop: 5 }}>
                  {(sl.table_data || fig?.assets?.[0]?.engine === "origin_plot") && (
                    <span style={{ fontSize: 9.5, padding: "1px 5px", borderRadius: 4, background: "#EFF6FF", color: "#1D4ED8", fontWeight: 600 }}>
                      {sl.table_data ? "表格" : "图表"}
                    </span>
                  )}
                  {fig?.assets?.[0]?.engine === "uploaded_image" && (
                    <span style={{ fontSize: 9.5, padding: "1px 5px", borderRadius: 4, background: "#F0FDF4", color: "#15803D", fontWeight: 600 }}>
                      插图
                    </span>
                  )}
                  {auditReport && (
                    issueSlideNos.has(sl.slide_no) ? (
                      <span style={{ fontSize: 9.5, padding: "1px 5px", borderRadius: 4, background: "#FEF3C7", color: "#B45309", fontWeight: 600 }}>
                        待优化
                      </span>
                    ) : (
                      <span style={{ fontSize: 9.5, padding: "1px 5px", borderRadius: 4, background: "#F0FDF4", color: "#15803D", fontWeight: 600 }}>
                        已通过
                      </span>
                    )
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
          borderTop: "1px solid #E2E8F0",
          background: "#F8FAFC",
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
        <button type="button" onClick={onAddContentSlide} className="studio-btn-dark" style={{ flex: 1, height: 30, fontSize: 11.5 }}>
          <Plus size={13} /> 正文页
        </button>
      </div>
    </aside>
  );
};
