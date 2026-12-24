import React, { useEffect, useRef, useState } from "react";
import { extractLiterature, loadLiteratureSample, resplitLiteratureFigure } from "../api/client";
import { downloadSingleFigureExport } from "../api/v6Client";
import { addToCollageTray } from "../utils/collageTray";
import { recordResearchMilestone } from "../utils/researchCompanion";
import { StudioSelect } from "./StudioSelect";

function cleanFigCaption(raw?: string): string {
  const s = (raw || "").trim();
  if (!s || s.includes("source_sample_composite_2x2")) return "2×2 组合图示例";
  return s;
}
import type {
  DisciplineId,
  DisciplineInfo,
  DisciplineOptionId,
  LiteratureExtractResult,
  LiteratureFigure,
  LiteraturePanel,
  PaletteInfo,
} from "../types/deckSpec";

interface LiteratureSplitterModalProps {
  open: boolean;
  embedded?: boolean;
  disciplines: DisciplineInfo[];
  palettes: PaletteInfo[];
  activeDiscipline: DisciplineOptionId;
  activePaletteId?: string;
  initialFile?: File | null;
  onConsumeInitialFile?: () => void;
  hasActiveSlide: boolean;
  busy?: boolean;
  onClose: () => void;
  onInsertPanelToSlide?: (panel: LiteraturePanel, fig: LiteratureFigure) => Promise<void>;
  onSendPanelToWasher?: (panel: LiteraturePanel) => void;
  onSendPanelToChartReconstruct?: (panel: LiteraturePanel) => void;
  onSendPanelToCollage?: (panel: LiteraturePanel) => void;
  onBuildDeckFromPanels: (params: {
    session_id: string;
    deck_title: string;
    discipline: DisciplineId;
    palette_id: string;
    selected_panels: Array<{ panel_rel_path: string; caption: string; tag: string }>;
  }) => Promise<void>;
}

const SPLIT_PRESETS: Array<{ id: string; label: string }> = [
  { id: "auto", label: "自动识别" },
  { id: "grid_1x2", label: "1×2 横排" },
  { id: "grid_2x1", label: "2×1 竖排" },
  { id: "grid_2x2", label: "2×2 四宫格" },
  { id: "grid_1x3", label: "1×3 三联" },
  { id: "grid_2x3", label: "2×3 六宫格" },
  { id: "manual", label: "手动框选" },
];

export const LiteratureSplitterModal: React.FC<LiteratureSplitterModalProps> = ({
  open,
  embedded = false,
  disciplines,
  palettes,
  activeDiscipline,
  activePaletteId,
  initialFile,
  onConsumeInitialFile,
  hasActiveSlide,
  busy = false,
  onClose,
  onInsertPanelToSlide,
  onSendPanelToWasher,
  onSendPanelToChartReconstruct,
  onSendPanelToCollage,
  onBuildDeckFromPanels,
}) => {
  const fileRef = useRef<HTMLInputElement | null>(null);
  const imgStageRef = useRef<HTMLDivElement | null>(null);

  const [selectedDisc, setSelectedDisc] = useState<DisciplineOptionId>(activeDiscipline);
  const [extracting, setExtracting] = useState(false);
  const [resplitting, setResplitting] = useState(false);
  const [exportingKey, setExportingKey] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const [session, setSession] = useState<LiteratureExtractResult | null>(null);
  const [activeFigId, setActiveFigId] = useState<string>("");
  const [sensitivity, setSensitivity] = useState<number>(0.5);
  const [selectedMap, setSelectedMap] = useState<Record<string, boolean>>({});
  const [tagMap, setTagMap] = useState<Record<string, string>>({});

  // Interactive drag-to-draw boxes for manual mode
  const [manualMode, setManualMode] = useState(false);
  const [customBoxes, setCustomBoxes] = useState<number[][]>([]);
  const [dragStart, setDragStart] = useState<{ x: number; y: number } | null>(null);
  const [dragCurr, setDragCurr] = useState<{ x: number; y: number } | null>(null);

  useEffect(() => {
    if (open) {
      setSelectedDisc(activeDiscipline);
      setErr(null);
      if (initialFile) {
        const fileToRun = initialFile;
        onConsumeInitialFile?.();
        void handleUploadFile(fileToRun);
      }
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, activeDiscipline, initialFile]);

  if (!open) return null;

  const currentDiscId: DisciplineId =
    session?.detected_discipline || (selectedDisc === "auto" ? "chem_pharma" : selectedDisc);
  const discInfo = disciplines.find((d) => d.id === currentDiscId);
  void palettes;
  const paletteForDisc = activePaletteId || discInfo?.default_palette_id || "npg_classic";
  const accent = "#111827";
  const baseCategoryOptions =
    discInfo?.figure_panel_categories && discInfo.figure_panel_categories.length > 0
      ? discInfo.figure_panel_categories
      : ["定量图表", "机制/架构", "显微表征", "对比分析"];
  const categoryOptions = Array.from(
    new Set([
      "数据统计图",
      "示意图",
      ...baseCategoryOptions,
      ...(session?.figures.flatMap((f) => f.panels.map((p) => p.panel_tag).filter(Boolean)) || []),
    ]),
  );

  const activeFigure: LiteratureFigure | undefined =
    session?.figures.find((f) => f.figure_id === activeFigId) || session?.figures[0];

  const applyExtractedSession = (res: LiteratureExtractResult) => {
    setSession(res);
    setActiveFigId(res.figures[0]?.figure_id || "");
    recordResearchMilestone("split", res.title || "文献组合图拆解", {
      previewUrl: res.figures?.[0]?.panels?.[0]?.png_url || res.figures?.[0]?.orig_url || undefined,
      fileUrl: res.figures?.[0]?.panels?.[0]?.png_url || undefined,
    });
    setManualMode(false);
    setCustomBoxes([]);
    const nextSel: Record<string, boolean> = {};
    const nextTag: Record<string, string> = {};
    for (const f of res.figures) {
      for (const p of f.panels) {
        nextSel[p.panel_id] = true;
        nextTag[p.panel_id] = p.panel_tag;
      }
    }
    setSelectedMap(nextSel);
    setTagMap(nextTag);
  };

  const handleLoadBuiltInSample = async () => {
    setExtracting(true);
    setErr(null);
    try {
      const res = await loadLiteratureSample(selectedDisc === "auto" ? "general" : selectedDisc);
      applyExtractedSession(res);
    } catch (e) {
      setErr(String(e));
    } finally {
      setExtracting(false);
    }
  };

  const handleUploadFile = async (file: File) => {
    const isImage = /\.(png|jpe?g|webp|bmp|tiff?)$/i.test(file.name);
    const maxBytes = isImage ? 10 * 1024 * 1024 : 20 * 1024 * 1024;
    if (file.size > maxBytes) {
      setErr(`文件超过 ${isImage ? 10 : 20} MB 上限：文件较大，建议截取核心章节或直接上传关键页截图。`);
      return;
    }
    setExtracting(true);
    setErr(null);
    try {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("discipline", selectedDisc);
      fd.append("auto_split", "true");
      fd.append("sensitivity", String(sensitivity));
      const res = await extractLiterature(fd);
      applyExtractedSession(res);
    } catch (e) {
      setErr(String(e));
    } finally {
      setExtracting(false);
    }
  };

  const runResplit = async (mode: string, nextSens = sensitivity, boxes?: number[][]) => {
    if (!session || !activeFigure) return;
    setResplitting(true);
    setErr(null);
    try {
      const res = await resplitLiteratureFigure({
        session_id: session.session_id,
        figure_id: activeFigure.figure_id,
        mode,
        sensitivity: nextSens,
        custom_boxes: boxes,
        discipline: currentDiscId,
      });
      const updated = res.figure;
      setSession((prev) =>
        prev
          ? {
              ...prev,
              figures: prev.figures.map((f) => (f.figure_id === updated.figure_id ? updated : f)),
            }
          : prev,
      );
      setSelectedMap((prev) => {
        const next = { ...prev };
        for (const p of updated.panels) {
          if (next[p.panel_id] === undefined) next[p.panel_id] = true;
        }
        return next;
      });
      setTagMap((prev) => {
        const next = { ...prev };
        for (const p of updated.panels) {
          next[p.panel_id] = p.panel_tag;
        }
        return next;
      });
    } catch (e) {
      setErr(String(e));
    } finally {
      setResplitting(false);
    }
  };

  const toNormCoords = (clientX: number, clientY: number): { x: number; y: number } | null => {
    const el = imgStageRef.current;
    if (!el) return null;
    const rect = el.getBoundingClientRect();
    if (rect.width <= 0 || rect.height <= 0) return null;
    const x = Math.max(0, Math.min(1, (clientX - rect.left) / rect.width));
    const y = Math.max(0, Math.min(1, (clientY - rect.top) / rect.height));
    return { x, y };
  };

  const collectedPanels: Array<{ panel_rel_path: string; caption: string; tag: string }> = [];
  if (session) {
    for (const fig of session.figures) {
      for (const pan of fig.panels) {
        if (selectedMap[pan.panel_id]) {
          collectedPanels.push({
            panel_rel_path: pan.rel_path,
            caption: `${fig.caption} (${pan.label})`.trim(),
            tag: tagMap[pan.panel_id] || pan.panel_tag,
          });
        }
      }
    }
  }

  const innerShell = (
      <div
        className={embedded ? "embedded-workbench-shell" : "studio-modal-shell"}
        style={{
          width: "100%",
          maxWidth: embedded ? "100%" : 1100,
          height: embedded ? "100%" : "88vh",
          display: "flex",
          flexDirection: "column",
          background: "#FFFFFF",
          borderRadius: embedded ? 0 : 20,
          border: embedded ? "none" : "1px solid rgba(15, 23, 42, 0.09)",
          boxShadow: embedded ? "none" : "var(--shadow-lg)",
          overflow: "hidden",
          isolation: "isolate",
        }}
      >
        {/* Header Bar */}
        <div
          className="mobile-wrap-bar"
          style={{
            padding: embedded ? "12px 24px" : "14px 22px",
            borderBottom: "1px solid rgba(15, 23, 42, 0.08)",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            gap: 12,
            flexShrink: 0,
            background: "#FFFFFF",
          }}
        >
          <div className={embedded ? "mobile-hide" : undefined} style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <span style={{ fontSize: 15, fontWeight: 700, color: "#0F172A", letterSpacing: "-0.015em" }}>
              组图与文献拆图
            </span>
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
                独立导出高清图
              </span>
            )}
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap", maxWidth: "100%" }}>
            <StudioSelect
              value={selectedDisc}
              onChange={(val) => setSelectedDisc(val as DisciplineOptionId)}
              options={[
                { value: "auto", label: "学科：自动识别" },
                ...disciplines.map((d) => ({ value: d.id, label: d.short_name })),
              ]}
              style={{ minWidth: 132, height: 32, fontSize: 12 }}
            />

            {session && (
              <button
                type="button"
                className="studio-btn-ghost"
                disabled={extracting}
                onClick={() => void handleLoadBuiltInSample()}
                style={{ height: 32, padding: "0 12px", fontSize: 12, whiteSpace: "nowrap" }}
              >
                载入 2×2 示例
              </button>
            )}
            <button
              type="button"
              className="btn-editorial-primary"
              disabled={extracting}
              onClick={() => fileRef.current?.click()}
              style={{ background: accent, borderColor: accent, padding: "6px 14px", fontSize: 12, whiteSpace: "nowrap" }}
            >
              {extracting ? "提取分割中..." : session ? "重新上传文献 / 图片" : "上传 PDF / Word / 组合图"}
            </button>
            <input
              ref={fileRef}
              type="file"
              accept=".pdf,.docx,.png,.jpg,.jpeg,.webp,.bmp,.tif,.tiff"
              hidden
              onChange={(e) => {
                const f = e.target.files?.[0];
                e.target.value = "";
                if (f) handleUploadFile(f);
              }}
            />

            {!embedded && (
              <button
                type="button"
                onClick={onClose}
                className="studio-icon-btn"
                title="关闭"
              >
                ×
              </button>
            )}
          </div>
        </div>

        {err && (
          <div
            style={{
              padding: "8px 20px",
              background: "#FDF2F2",
              borderBottom: "1px solid #E5B4B4",
              color: "var(--nature-crimson)",
              fontSize: 12.5,
            }}
          >
            {err}
          </div>
        )}

        {/* Workspace Body */}
        {!session ? (
          <div
            style={{
              flex: 1,
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
              justifyContent: "center",
              padding: 40,
              background: "var(--paper-bg)",
              textAlign: "center",
            }}
          >
            <div
              className="splitter-empty-dropzone"
              onClick={() => fileRef.current?.click()}
              style={{
                maxWidth: 520,
                width: "100%",
                padding: "44px 32px",
                background: "var(--surface-pure)",
                border: "1.5px dashed rgba(15, 23, 42, 0.18)",
                borderRadius: 18,
                boxShadow: "var(--shadow-sm)",
                cursor: "pointer",
              }}
            >
              <div className="kicker" style={{ color: "#64748B", marginBottom: 10 }}>
                FIGURE SPLITTER
              </div>
              <div style={{ fontSize: 19, fontWeight: 700, color: "#0F172A", marginBottom: 8, letterSpacing: "-0.015em" }}>
                上传 PDF 文献、Word 或组合图
              </div>
              <div style={{ fontSize: 13, color: "#475569", lineHeight: 1.65, marginBottom: 18 }}>
                自动识别并切分 (a)–(d) 独立子图，支持去灰噪洗图或导出 PNG / PPT。
              </div>
              <button
                type="button"
                className="studio-btn-dark"
                disabled={extracting}
                style={{ fontSize: 12.5, padding: "0 18px" }}
                onClick={(ev) => {
                  ev.stopPropagation();
                  void handleLoadBuiltInSample();
                }}
              >
                {extracting ? "正在切分示例图..." : "载入 2×2 组合图示例"}
              </button>
            </div>
          </div>
        ) : (
          <div className="splitter-workspace-body" style={{ flex: 1, display: "flex", overflow: "hidden" }}>
            {/* Left Strip: Source Figures */}
            <div
              className="splitter-left-strip"
              style={{
                width: 224,
                borderRight: "1px solid var(--rule-hairline)",
                background: "var(--paper-bg)",
                overflowY: "auto",
                padding: 12,
                display: "flex",
                flexDirection: "column",
                gap: 8,
                flexShrink: 0,
              }}
            >
              <div style={{ fontSize: 11.5, fontWeight: 700, color: "var(--ink-secondary)", paddingBottom: 4, borderBottom: "1px solid var(--rule-hairline)" }}>
                识别原图 ({session.figures.length})
              </div>
              {session.figures.length === 0 ? (
                <div style={{ fontSize: 12, color: "var(--ink-muted)", lineHeight: 1.5, paddingTop: 12 }}>
                  未在该文档中检测到可裁切的位图插图，请尝试上传高分辨率组合图 PNG/JPG。
                </div>
              ) : (
                session.figures.map((fig) => {
                  const active = activeFigure?.figure_id === fig.figure_id;
                  return (
                    <button
                      key={fig.figure_id}
                      type="button"
                      onClick={() => {
                        setActiveFigId(fig.figure_id);
                        setManualMode(false);
                        setCustomBoxes([]);
                      }}
                      style={{
                        textAlign: "left",
                        padding: 8,
                        borderRadius: 2,
                        cursor: "pointer",
                        background: "#FFFFFF",
                        border: active ? `1.5px solid ${accent}` : "1px solid var(--rule-hairline)",
                      }}
                    >
                      <div style={{ height: 74, display: "flex", alignItems: "center", justifyContent: "center", background: "#FAF9F6", overflow: "hidden" }}>
                        {fig.orig_url && (
                          <img src={fig.orig_url} alt={fig.caption} style={{ maxWidth: "100%", maxHeight: "100%", objectFit: "contain" }} />
                        )}
                      </div>
                      <div style={{ display: "flex", justifyContent: "space-between", marginTop: 6, fontSize: 11 }}>
                        <span className="font-mono" style={{ fontWeight: 700, color: active ? accent : "var(--ink-primary)" }}>
                          P{fig.page_no} · {fig.figure_id}
                        </span>
                        <span style={{ color: "var(--ink-muted)" }}>{fig.panels.length} 子图</span>
                      </div>
                      <div style={{ fontSize: 11, color: "var(--ink-secondary)", marginTop: 2, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                        {cleanFigCaption(fig.caption)}
                      </div>
                    </button>
                  );
                })
              )}
            </div>

            {/* Center: Source Image + Split Overlay */}
            <div style={{ flex: 1, display: "flex", flexDirection: "column", overflow: "hidden", background: "#F5F4F0" }}>
              {/* Split Toolbar */}
              <div
                style={{
                  padding: "9px 14px",
                  background: "var(--surface-pure)",
                  borderBottom: "1px solid var(--rule-hairline)",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  flexWrap: "wrap",
                  gap: 8,
                }}
              >
                <div style={{ display: "flex", alignItems: "center", gap: 4, flexWrap: "wrap" }}>
                  {SPLIT_PRESETS.map((sp) => {
                    const isActive =
                      sp.id === "manual" ? manualMode : !manualMode && activeFigure?.split_mode === sp.id;
                    return (
                      <button
                        key={sp.id}
                        type="button"
                        disabled={resplitting || !activeFigure}
                        onClick={() => {
                          if (sp.id === "manual") {
                            setManualMode(true);
                            if (customBoxes.length === 0 && activeFigure) {
                              setCustomBoxes(activeFigure.panels.map((p) => p.bbox_norm));
                            }
                          } else {
                            setManualMode(false);
                            runResplit(sp.id, sensitivity);
                          }
                        }}
                        style={{
                          padding: "4px 9px",
                          fontSize: 11.5,
                          fontWeight: isActive ? 700 : 500,
                          borderRadius: 2,
                          cursor: "pointer",
                          border: isActive ? `1px solid ${accent}` : "1px solid #D6D2C8",
                          background: isActive ? accent : "#FFFFFF",
                          color: isActive ? "#FFFFFF" : "var(--ink-secondary)",
                        }}
                      >
                        {sp.label}
                      </button>
                    );
                  })}
                </div>

                {manualMode ? (
                  <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
                    <span style={{ fontSize: 11, color: "var(--ink-muted)" }}>在下图拖拽新增选区</span>
                    <button
                      type="button"
                      className="btn-editorial-ghost"
                      style={{ padding: "3px 8px", fontSize: 11 }}
                      onClick={() => setCustomBoxes([])}
                    >
                      清空框选
                    </button>
                    <button
                      type="button"
                      className="btn-editorial-primary"
                      disabled={resplitting || customBoxes.length === 0}
                      onClick={() => runResplit("manual", sensitivity, customBoxes)}
                      style={{ padding: "4px 10px", fontSize: 11.5, background: accent, borderColor: accent }}
                    >
                      应用裁剪 ({customBoxes.length})
                    </button>
                  </div>
                ) : (
                  <label style={{ display: "inline-flex", alignItems: "center", gap: 8, fontSize: 11.5, color: "var(--ink-secondary)" }}>
                    <span>沟槽灵敏度</span>
                    <input
                      type="range"
                      min={0.2}
                      max={0.9}
                      step={0.1}
                      value={sensitivity}
                      onChange={(e) => setSensitivity(Number(e.target.value))}
                      onMouseUp={() => activeFigure && runResplit("auto", sensitivity)}
                      style={{ width: 90, accentColor: accent }}
                    />
                  </label>
                )}
              </div>

              {/* Stage Canvas */}
              <div
                style={{
                  flex: 1,
                  padding: 18,
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  overflow: "auto",
                }}
              >
                {activeFigure?.orig_url ? (
                  <div
                    ref={imgStageRef}
                    onMouseDown={(e) => {
                      if (!manualMode) return;
                      const pt = toNormCoords(e.clientX, e.clientY);
                      if (pt) {
                        setDragStart(pt);
                        setDragCurr(pt);
                      }
                    }}
                    onMouseMove={(e) => {
                      if (!manualMode || !dragStart) return;
                      const pt = toNormCoords(e.clientX, e.clientY);
                      if (pt) setDragCurr(pt);
                    }}
                    onMouseUp={() => {
                      if (!manualMode || !dragStart || !dragCurr) return;
                      const x0 = Math.min(dragStart.x, dragCurr.x);
                      const y0 = Math.min(dragStart.y, dragCurr.y);
                      const x1 = Math.max(dragStart.x, dragCurr.x);
                      const y1 = Math.max(dragStart.y, dragCurr.y);
                      if (x1 - x0 > 0.04 && y1 - y0 > 0.04) {
                        setCustomBoxes((prev) => [...prev.slice(0, 11), [Number(x0.toFixed(4)), Number(y0.toFixed(4)), Number(x1.toFixed(4)), Number(y1.toFixed(4))]]);
                      }
                      setDragStart(null);
                      setDragCurr(null);
                    }}
                    style={{
                      position: "relative",
                      display: "inline-block",
                      background: "#FFFFFF",
                      border: "1px solid #D6D2C8",
                      cursor: manualMode ? "crosshair" : "default",
                      userSelect: "none",
                      maxWidth: "100%",
                      maxHeight: "100%",
                    }}
                  >
                    <img
                      src={activeFigure.orig_url}
                      alt={cleanFigCaption(activeFigure.caption)}
                      draggable={false}
                      style={{ display: "block", maxWidth: "100%", maxHeight: "56vh", objectFit: "contain" }}
                    />

                    {/* Bounding-box Overlay — inset top-right badge never covers top-left (a)/(b)/(c)/(d) or neighbor borders */}
                    {(manualMode ? customBoxes : activeFigure.panels.map((p) => p.bbox_norm)).map((nb, idx) => {
                      const [x0, y0, x1, y1] = nb;
                      const lbl = manualMode ? chrLabel(idx) : activeFigure.panels[idx]?.label || chrLabel(idx);
                      return (
                        <div
                          key={`${lbl}_${idx}`}
                          style={{
                            position: "absolute",
                            left: `${x0 * 100}%`,
                            top: `${y0 * 100}%`,
                            width: `${(x1 - x0) * 100}%`,
                            height: `${(y1 - y0) * 100}%`,
                            border: "1.5px solid #0F0F0F",
                            background: "rgba(24, 24, 27, 0.03)",
                            pointerEvents: manualMode ? "auto" : "none",
                          }}
                        >
                          <div
                            style={{
                              position: "absolute",
                              top: 4,
                              right: 4,
                              display: "inline-flex",
                              alignItems: "center",
                              gap: 2,
                            }}
                          >
                            <span
                              className="font-mono"
                              style={{
                                background: "rgba(24, 24, 27, 0.86)",
                                color: "#FFFFFF",
                                fontSize: 10,
                                fontWeight: 600,
                                lineHeight: "16px",
                                padding: "0 5px",
                                borderRadius: 4,
                                boxShadow: "0 1px 2px rgba(15, 23, 42, 0.18)",
                              }}
                            >
                              {lbl}
                            </span>
                            {manualMode && (
                              <button
                                type="button"
                                onClick={(ev) => {
                                  ev.stopPropagation();
                                  setCustomBoxes((prev) => prev.filter((_, i) => i !== idx));
                                }}
                                style={{
                                  border: "none",
                                  background: "rgba(24, 24, 27, 0.86)",
                                  color: "#FFFFFF",
                                  fontSize: 10.5,
                                  lineHeight: "16px",
                                  borderRadius: 4,
                                  cursor: "pointer",
                                  padding: "0 5px",
                                }}
                              >
                                ×
                              </button>
                            )}
                          </div>
                        </div>
                      );
                    })}

                    {/* Live Drag Rectangle */}
                    {manualMode && dragStart && dragCurr && (
                      <div
                        style={{
                          position: "absolute",
                          left: `${Math.min(dragStart.x, dragCurr.x) * 100}%`,
                          top: `${Math.min(dragStart.y, dragCurr.y) * 100}%`,
                          width: `${Math.abs(dragCurr.x - dragStart.x) * 100}%`,
                          height: `${Math.abs(dragCurr.y - dragStart.y) * 100}%`,
                          border: `2px dashed ${accent}`,
                          background: "rgba(181, 18, 27, 0.08)",
                          pointerEvents: "none",
                        }}
                      />
                    )}
                  </div>
                ) : (
                  <span style={{ fontSize: 13, color: "var(--ink-muted)" }}>请在左侧选择插图</span>
                )}
              </div>
            </div>

            {/* Right Strip: Split Sub-Panels */}
            <div
              className="splitter-right-strip"
              style={{
                width: 300,
                borderLeft: "1px solid var(--rule-hairline)",
                background: "var(--surface-pure)",
                overflowY: "auto",
                padding: 12,
                display: "flex",
                flexDirection: "column",
                gap: 10,
                flexShrink: 0,
              }}
            >
              <div style={{ fontSize: 12, fontWeight: 700, color: "var(--ink-primary)", paddingBottom: 5, borderBottom: "1px solid var(--rule-hairline)" }}>
                已切分子图 ({activeFigure?.panels.length || 0})
              </div>
              {activeFigure?.panels.map((pan) => {
                const checked = Boolean(selectedMap[pan.panel_id]);
                return (
                  <div
                    key={pan.panel_id}
                    style={{
                      padding: 9,
                      border: checked ? "1px solid #0F0F0F" : "1px solid #E5E7EB",
                      borderRadius: 8,
                      background: checked ? "#F9FAFB" : "#FFFFFF",
                      display: "flex",
                      flexDirection: "column",
                      gap: 7,
                    }}
                  >
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                      <label style={{ display: "inline-flex", alignItems: "center", gap: 6, fontSize: 12, fontWeight: 700, cursor: "pointer" }}>
                        <input
                          type="checkbox"
                          checked={checked}
                          onChange={(e) => setSelectedMap((prev) => ({ ...prev, [pan.panel_id]: e.target.checked }))}
                          style={{ accentColor: accent }}
                        />
                        <span className="font-mono">({pan.label})</span>
                      </label>
                      <span className="font-mono" style={{ fontSize: 10.5, color: "var(--ink-muted)" }}>
                        {pan.width}×{pan.height}
                      </span>
                    </div>

                    <div style={{ height: 96, display: "flex", alignItems: "center", justifyContent: "center", background: "#FFFFFF", border: "1px solid #E2E8F0", borderRadius: 6, padding: 4 }}>
                      {pan.png_url && (
                        <img src={pan.png_url} alt={pan.panel_id} style={{ maxWidth: "100%", maxHeight: "100%", objectFit: "contain" }} />
                      )}
                    </div>

                    <div style={{ display: "flex", gap: 6, alignItems: "center" }}>
                      <StudioSelect
                        value={
                          categoryOptions.includes(tagMap[pan.panel_id] || pan.panel_tag)
                            ? tagMap[pan.panel_id] || pan.panel_tag
                            : "数据统计图"
                        }
                        onChange={(val) => setTagMap((prev) => ({ ...prev, [pan.panel_id]: val }))}
                        options={categoryOptions.map((cat) => ({ value: cat, label: cat }))}
                        style={{ flex: 1, height: 28, fontSize: 11 }}
                      />
                      {onSendPanelToWasher && (
                        <button
                          type="button"
                          className="studio-btn-ghost"
                          style={{ height: 28, padding: "0 8px", fontSize: 11, whiteSpace: "nowrap" }}
                          onClick={() => onSendPanelToWasher(pan)}
                          title="进入洗图重标"
                        >
                          洗图
                        </button>
                      )}
                    </div>

                    {/* Clean Compact Export Actions (3 buttons max instead of 5-6 stacked) */}
                    <div style={{ display: "grid", gridTemplateColumns: hasActiveSlide && onInsertPanelToSlide ? "1fr 1fr 1fr" : "1fr 1fr", gap: 5 }}>
                      <button
                        type="button"
                        disabled={exportingKey !== null}
                        className="studio-btn-ghost"
                        style={{ height: 28, padding: "0 4px", fontSize: 11, justifyContent: "center", whiteSpace: "nowrap" }}
                        title="导出 600 DPI 高清 PNG"
                        onClick={async () => {
                          setExportingKey(`${pan.panel_id}_png`);
                          setErr(null);
                          try {
                            await downloadSingleFigureExport({
                              rel_path: pan.rel_path,
                              format: "png_600",
                              title: `panel_${pan.label}`,
                            });
                          } catch (ex) {
                            setErr(String(ex));
                          } finally {
                            setExportingKey(null);
                          }
                        }}
                      >
                        {exportingKey === `${pan.panel_id}_png` ? "..." : "存 PNG"}
                      </button>
                      <button
                        type="button"
                        disabled={exportingKey !== null}
                        className="studio-btn-ghost"
                        style={{ height: 28, padding: "0 4px", fontSize: 11, justifyContent: "center", whiteSpace: "nowrap" }}
                        title="导出单页可编辑 .pptx"
                        onClick={async () => {
                          setExportingKey(`${pan.panel_id}_pptx`);
                          setErr(null);
                          try {
                            await downloadSingleFigureExport({
                              rel_path: pan.rel_path,
                              format: "pptx",
                              title: `${tagMap[pan.panel_id] || pan.panel_tag} (${pan.label})`,
                              caption: cleanFigCaption(activeFigure?.caption),
                            });
                          } catch (ex) {
                            setErr(String(ex));
                          } finally {
                            setExportingKey(null);
                          }
                        }}
                      >
                        {exportingKey === `${pan.panel_id}_pptx` ? "..." : "单页 PPTX"}
                      </button>
                      {hasActiveSlide && onInsertPanelToSlide && (
                        <button
                          type="button"
                          disabled={busy}
                          className="studio-btn-dark"
                          onClick={() =>
                            onInsertPanelToSlide(
                              { ...pan, panel_tag: tagMap[pan.panel_id] || pan.panel_tag },
                              activeFigure,
                            )
                          }
                          style={{ height: 28, padding: "0 4px", fontSize: 11, background: accent, borderColor: accent, justifyContent: "center", whiteSpace: "nowrap" }}
                        >
                          插入当前页
                        </button>
                      )}
                    </div>
                    {(onSendPanelToCollage || onSendPanelToChartReconstruct) && (
                      <div style={{ display: "flex", justifyContent: "flex-end", gap: 10, fontSize: 10.5, color: "#64748B" }}>
                        {onSendPanelToChartReconstruct && (
                          <button
                            type="button"
                            onClick={() => onSendPanelToChartReconstruct(pan)}
                            style={{ border: "none", background: "transparent", padding: 0, color: "#64748B", fontSize: 10.5, cursor: "pointer" }}
                          >
                            提取重绘
                          </button>
                        )}
                        {onSendPanelToCollage && (
                          <button
                            type="button"
                            onClick={() => {
                              addToCollageTray({
                                label: `子图 ${pan.label}`,
                                relPath: pan.rel_path,
                                url: pan.png_url || "",
                                source: "literature",
                              });
                              onSendPanelToCollage(pan);
                            }}
                            style={{ border: "none", background: "transparent", padding: 0, color: "#64748B", fontSize: 10.5, cursor: "pointer" }}
                          >
                            送去拼板
                          </button>
                        )}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* Footer Bar */}
        <div
          style={{
            padding: "11px 20px",
            borderTop: "1px solid var(--rule-hairline)",
            background: "var(--surface-pure)",
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            flexShrink: 0,
          }}
        >
          <div style={{ fontSize: 12, color: "var(--ink-secondary)" }}>
            {session ? (
              <>
                <strong style={{ color: accent }}>{discInfo?.short_name || currentDiscId}</strong> · 已选{" "}
                <strong>{collectedPanels.length}</strong> 张子图（支持单图导出）
              </>
            ) : (
              "独立轻量拆图区，支持单图导出 600 DPI PNG / 单页 PPTX"
            )}
          </div>
          <div style={{ display: "flex", gap: 10 }}>
            {!embedded && (
              <button type="button" className="studio-btn-ghost" onClick={onClose}>
                关闭
              </button>
            )}
            {session && (
              <button
                type="button"
                className="studio-btn-dark"
                disabled={busy || collectedPanels.length === 0}
                onClick={() =>
                  onBuildDeckFromPanels({
                    session_id: session.session_id,
                    deck_title: session.title,
                    discipline: currentDiscId,
                    palette_id: paletteForDisc,
                    selected_panels: collectedPanels,
                  })
                }
                title="使用已选子图生成完整 PPT"
              >
                {busy ? "生成中..." : "生成文献 PPT →"}
              </button>
            )}
          </div>
        </div>
      </div>
  );

  if (embedded) {
    return innerShell;
  }

  return (
    <div className="studio-modal-backdrop" style={{ zIndex: 90 }} onClick={onClose}>
      <div style={{ width: "100%", maxWidth: 1100 }} onClick={(e) => e.stopPropagation()}>
        {innerShell}
      </div>
    </div>
  );
};

function chrLabel(idx: number): string {
  return String.fromCharCode(97 + idx);
}
