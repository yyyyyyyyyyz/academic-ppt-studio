import React, { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { Check, Copy, Download, FileText, Loader2, Maximize2, Sparkles, Upload, X } from "lucide-react";
import { fetchPaperFigureSkill, generatePaperFigures } from "../api/client";
import { V6DataAndWasherTabs } from "./V6DataAndWasherTabs";
import { StudioSelect } from "./StudioSelect";
import type { V6CollageApplyPayload, V6DataSyncPayload, V6WasherApplyPayload } from "./V6DataAndWasherTabs";
import type { ParadigmId } from "../utils/draftStorage";
import { MORANDI_EDITORIAL_PRESETS } from "../types/deckSpec";
import type {
  DisciplineInfo,
  DisciplineOptionId,
  GeneratedPaperFigure,
  PaletteInfo,
  PaperFigureGenerateResult,
  PaperFigurePresetInfo,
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
}

const FALLBACK_PRESETS: PaperFigurePresetInfo[] = [
  { id: "mechanism_cycle", name: "协同机理 / 信号通路图", tag: "矢量流程", desc: "依据论文机理流程绘制双环催化或系统架构节点图" },
  { id: "dual_metric_chart", name: "600 DPI 统计对照图", tag: "PNG + SVG", desc: "解析 Word 多列均值±SD 生成蜂群散点与显著性星号图" },
  { id: "energy_kinetics", name: "双轴 / 剂量响应曲线", tag: "PNG + SVG", desc: "自动提取多组定量序列绘制双 Y 轴或 4PL 拟合曲线" },
  { id: "gap_positioning", name: "四象限对照 + 小提琴图", tag: "分布统计", desc: "前人对照四象限定位与半小提琴箱线分布双联图" },
  { id: "tech_roadmap", name: "四阶段实验路线 + 3D 响应面", tag: "路线 / 3D 曲面", desc: "工艺路线闭环与参数优化 3D 响应面等高线投影" },
  { id: "graphical_abstract_ai", name: "3D 物理渲染图形摘要", tag: "3D 渲染 + .py", desc: "内置 3D 立体渲染并支持导出可运行 Python 场景脚本" },
];

export const PaperFigureModal: React.FC<PaperFigureModalProps> = ({
  open,
  embedded = false,
  hideStudioTabs = false,
  hideInnerV6Tabs = false,
  disciplines,
  palettes,
  activeDiscipline,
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
}) => {
  const fileRef = useRef<HTMLInputElement | null>(null);
  const [studioMode, setStudioMode] = useState<"v6studio" | "paper">(initialStudioTab);

  const [presets, setPresets] = useState<PaperFigurePresetInfo[]>(FALLBACK_PRESETS);
  const [skillContent, setSkillContent] = useState<string>("");
  const [skillOpen, setSkillOpen] = useState<boolean>(false);

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [paperTitle, setPaperTitle] = useState<string>("");
  const [paperText, setPaperText] = useState<string>("");
  const [figureType, setFigureType] = useState<string>("dual_metric_chart");
  const [discipline, setDiscipline] = useState<DisciplineOptionId>(activeDiscipline);
  const [paletteId, setPaletteId] = useState<string>(activePaletteId || "custom_2E475D_7D96A8");
  const [customInstruction, setCustomInstruction] = useState<string>("");
  const [useAiImage, setUseAiImage] = useState<boolean>(false);

  const [generating, setGenerating] = useState<boolean>(false);
  const [err, setErr] = useState<string | null>(null);
  const [result, setResult] = useState<PaperFigureGenerateResult | null>(null);
  const [zoomFig, setZoomFig] = useState<GeneratedPaperFigure | null>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setStudioMode(initialStudioTab);
    setDiscipline(activeDiscipline);
    if (activePaletteId) setPaletteId(activePaletteId);
    setErr(null);
    fetchPaperFigureSkill()
      .then((res) => {
        if (res.presets?.length) setPresets(res.presets);
        if (res.content) setSkillContent(res.content);
      })
      .catch(() => {});
  }, [open, initialStudioTab, activeDiscipline, activePaletteId]);

  if (!open) return null;

  const accent = "#111827";
  const journalPalettes = palettes.filter((p) => !p.id.startsWith("sci_"));

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile && !paperText.trim()) {
      setErr("请上传论文文件（PDF / Word），或粘贴论文摘要、方法/实验文本。");
      return;
    }
    setGenerating(true);
    setErr(null);
    try {
      const fd = new FormData();
      if (selectedFile) fd.append("file", selectedFile);
      fd.append("paper_title", paperTitle.trim());
      fd.append("paper_text", paperText.trim());
      fd.append("figure_type", figureType);
      fd.append("palette_id", paletteId);
      fd.append("discipline", discipline);
      fd.append("custom_instruction", customInstruction.trim());
      fd.append("use_ai_image", String(useAiImage));
      const res = await generatePaperFigures(fd);
      setResult(res);
      if (typeof res.billing?.credits_left === "number") {
        onCreditsUpdated?.(res.billing.credits_left);
      }
    } catch (ex) {
      setErr(ex instanceof Error ? ex.message : String(ex));
    } finally {
      setGenerating(false);
    }
  };

  const handleCopyPrompt = (id: string, text: string) => {
    navigator.clipboard?.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 1800);
  };

  const studioShell = (
    <>
      <div
        className={embedded ? undefined : "studio-modal-shell"}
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
        <div className="studio-modal-header" style={{ padding: embedded ? "12px 24px" : "14px 24px" }}>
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
            <div style={{ fontSize: 15, fontWeight: 700, color: "#0F172A", display: "flex", alignItems: "center", gap: 8, whiteSpace: "nowrap" }}>
              <span>{studioMode === "paper" ? "论文配图与机制图" : "科研统计绘图与洗图"}</span>
              {!hasActiveSlide && (
                <span
                  style={{
                    fontSize: 11,
                    fontWeight: 500,
                    padding: "3px 9px",
                    borderRadius: 999,
                    background: "#F1F5F9",
                    color: "#475569",
                  }}
                >
                  独立导出 600 DPI / SVG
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
          <div style={{ flex: 1, minHeight: 0, overflowY: "auto", padding: 18, background: "#FFFFFF" }}>
            <div style={{ maxWidth: 980, margin: "0 auto", background: "#FFFFFF" }}>
              <V6DataAndWasherTabs
                slideKey={`modal_${activeParadigm}`}
                paletteId={activePaletteId || paletteId}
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
        /* Main 2-Pane Split */
        <div style={{ flex: 1, minHeight: 0, display: "flex" }}>
          {/* Left Rail Controls */}
          <form
            onSubmit={handleGenerate}
            style={{
              width: 344,
              borderRight: "1px solid #E2E8F0",
              background: "#F8FAFC",
              padding: 16,
              overflowY: "auto",
              flexShrink: 0,
              display: "flex",
              flexDirection: "column",
              gap: 12,
            }}
          >
            {/* Upload Paper */}
            <div
              onClick={() => fileRef.current?.click()}
              style={{
                padding: "12px 14px",
                borderRadius: 10,
                border: `1.5px dashed ${selectedFile ? accent : "#CBD5E1"}`,
                background: "#FFFFFF",
                cursor: "pointer",
                display: "flex",
                alignItems: "center",
                gap: 10,
              }}
            >
              <Upload size={16} color={selectedFile ? accent : "#64748B"} />
              <div style={{ minWidth: 0, flex: 1 }}>
                <div style={{ fontSize: 12.5, fontWeight: 700, color: "#0F172A", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                  {selectedFile ? selectedFile.name : "上传论文 PDF / Word 文档"}
                </div>
                <div style={{ fontSize: 11, color: "#64748B", marginTop: 1 }}>
                  自动解析全文文本、实验数据表与化学分子
                </div>
              </div>
              <input
                ref={fileRef}
                type="file"
                accept=".pdf,.docx,.txt,.md"
                hidden
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  e.target.value = "";
                  if (f) setSelectedFile(f);
                }}
              />
            </div>

            <label style={{ fontSize: 11.5 }}>
              <div style={{ fontWeight: 600, color: "var(--ink-secondary)", marginBottom: 4 }}>或直接粘贴论文摘要 / Word 实验数据</div>
              <textarea
                rows={4}
                className="editorial-textarea"
                value={paperText}
                onChange={(e) => setPaperText(e.target.value)}
                placeholder="例如：对照组准确率 78.2 ± 2.4%，基线模型 84.5 ± 1.9%，本工作提出的方法达 94.3 ± 1.2%（p < 0.001），推理延迟降低 38%..."
                style={{ borderRadius: 8, fontSize: 12, lineHeight: 1.5 }}
              />
            </label>

            <div>
              <div style={{ fontSize: 11.5, fontWeight: 600, color: "#475569", marginBottom: 6 }}>1. 选择发表级图谱类型</div>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 6 }}>
                {presets.map((p) => {
                  const active = figureType === p.id;
                  return (
                    <button
                      key={p.id}
                      type="button"
                      onClick={() => setFigureType(p.id)}
                      className={`studio-card ${active ? "active" : ""}`}
                      style={{
                        padding: "8px 9px",
                        textAlign: "left",
                        cursor: "pointer",
                        borderColor: active ? accent : undefined,
                      }}
                    >
                      <div style={{ fontSize: 11.5, fontWeight: 700, color: active ? accent : "#0F172A", lineHeight: 1.3 }}>
                        {p.name}
                      </div>
                      <div style={{ fontSize: 10, color: "#64748B", marginTop: 3 }}>
                        {p.tag}
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
              <div style={{ fontSize: 11.5 }}>
                <div style={{ fontWeight: 600, color: "#475569", marginBottom: 4 }}>所属学科</div>
                <StudioSelect
                  value={discipline}
                  onChange={(val) => setDiscipline(val as DisciplineOptionId)}
                  options={[
                    { value: "auto", label: "自动识别" },
                    ...disciplines.map((d) => ({ value: d.id, label: d.short_name })),
                  ]}
                  style={{ width: "100%", height: 32, fontSize: 12 }}
                />
              </div>

              <div style={{ fontSize: 11.5 }}>
                <div style={{ fontWeight: 600, color: "var(--ink-secondary)", marginBottom: 4 }}>色系搭配</div>
                <StudioSelect
                  value={paletteId}
                  onChange={(val) => setPaletteId(val)}
                  options={[
                    ...MORANDI_EDITORIAL_PRESETS.map((m) => ({ value: m.id, label: m.name, group: "主题配色" })),
                    ...(journalPalettes.length > 0 ? journalPalettes : palettes).map((p) => ({
                      value: p.id,
                      label: p.name,
                      group: "经典顶刊色板",
                    })),
                  ]}
                  style={{ width: "100%", height: 32, fontSize: 12 }}
                  align="right"
                />
              </div>
            </div>

            <label style={{ fontSize: 11.5 }}>
              <div style={{ fontWeight: 600, color: "#475569", marginBottom: 4 }}>图题与额外精细要求（选填）</div>
              <input
                className="editorial-input"
                value={paperTitle}
                onChange={(e) => setPaperTitle(e.target.value)}
                placeholder="自定义图题，如 Dual-cycle Ni-BH mechanism"
                style={{ height: 30, borderRadius: 8, fontSize: 12, marginBottom: 6 }}
              />
              <input
                className="editorial-input"
                value={customInstruction}
                onChange={(e) => setCustomInstruction(e.target.value)}
                placeholder="细节约束：如标注 AE 91.0% 与水副产物..."
                style={{ height: 30, borderRadius: 8, fontSize: 12 }}
              />
            </label>

            <label style={{ display: "inline-flex", alignItems: "center", gap: 6, fontSize: 11.5, color: "#475569", cursor: "pointer" }}>
              <input type="checkbox" checked={useAiImage} onChange={(e) => setUseAiImage(e.target.checked)} style={{ accentColor: accent }} />
              <span>启用云端生图模型渲染 3D 图形摘要（需配置 AI 模型）</span>
            </label>

            {err && (
              <div style={{ padding: "8px 10px", borderRadius: 8, background: "#FEF2F2", border: "1px solid #FECACA", fontSize: 11.5, color: "#B91C1C" }}>
                {err}
              </div>
            )}

            <button
              type="submit"
              disabled={generating || busy}
              className="studio-btn-dark"
              style={{ width: "100%", height: 38, background: accent, marginTop: "auto" }}
            >
              {generating ? <Loader2 size={14} /> : <Sparkles size={14} />}
              {generating ? "正在依据论文生成素材..." : "生成发表级科研图"}
            </button>
          </form>

          {/* Right Stage Gallery */}
          <div style={{ flex: 1, overflowY: "auto", padding: 20, background: "#FFFFFF", display: "flex", flexDirection: "column", gap: 16 }}>
            {!result ? (
              <div style={{ flex: 1, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", textAlign: "center", color: "#64748B", padding: 32 }}>
                <div style={{ fontSize: 15, fontWeight: 700, color: "#0F0F0F", marginBottom: 8 }}>
                  依据论文 Word / PDF 数据生成高分辨率统计与示意图
                </div>
                <div style={{ fontSize: 12.5, maxWidth: 490, lineHeight: 1.75, color: "#4A4A46" }}>
                  上传论文 Word / PDF 或粘贴实验数值后点击生成，可导出：
                  <br />① 600 DPI 统计对照 / 蜂群散点 / 双 Y 轴 / 半小提琴 / 3D 响应面
                  <br />② 3D 图形摘要与矢量源码包（含 .svg / .csv / .py）
                </div>
              </div>
            ) : (
              <>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", paddingBottom: 10, borderBottom: "1px solid #E2E8F0", gap: 10, flexWrap: "wrap" }}>
                  <div>
                    <div style={{ fontSize: 14, fontWeight: 700, color: "#0F172A" }}>{result.paper_title}</div>
                    <div style={{ fontSize: 11.5, color: "#64748B", marginTop: 2 }}>
                      学科：{result.discipline_name} · 配色：{result.palette_id} · 共生成 {result.figures.length} 张素材
                    </div>
                  </div>
                  <button
                    type="button"
                    className="studio-btn-ghost"
                    onClick={() => handleCopyPrompt("global", result.prompt_blueprint)}
                  >
                    {copiedId === "global" ? <Check size={13} /> : <Copy size={13} />}
                    {copiedId === "global" ? "已复制生图 Prompt" : "复制通用 Prompt"}
                  </button>
                </div>

                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(320px, 1fr))", gap: 14 }}>
                  {result.figures.map((fig) => (
                    <div
                      key={fig.figure_id}
                      style={{
                        border: "1px solid #E2E8F0",
                        borderRadius: 10,
                        background: "#FFFFFF",
                        overflow: "hidden",
                        display: "flex",
                        flexDirection: "column",
                      }}
                    >
                      <div
                        onClick={() => setZoomFig(fig)}
                        style={{
                          aspectRatio: "16 / 10",
                          background: "#FFFFFF",
                          borderBottom: "1px solid #F1F5F9",
                          display: "flex",
                          alignItems: "center",
                          justifyContent: "center",
                          padding: 10,
                          position: "relative",
                          cursor: "zoom-in",
                        }}
                      >
                        {fig.png_url && (
                          <img src={fig.png_url} alt={fig.title} style={{ maxWidth: "100%", maxHeight: "100%", objectFit: "contain" }} />
                        )}
                        <span
                          className="font-mono"
                          style={{
                            position: "absolute",
                            top: 8,
                            left: 8,
                            fontSize: 10,
                            padding: "2px 7px",
                            borderRadius: 5,
                            background: "#F8FAFC",
                            border: "1px solid #E2E8F0",
                            color: "#475569",
                          }}
                        >
                          {fig.engine}
                        </span>
                        <span
                          style={{
                            position: "absolute",
                            bottom: 8,
                            right: 8,
                            fontSize: 10.5,
                            padding: "2px 7px",
                            borderRadius: 5,
                            background: "rgba(255,255,255,0.92)",
                            border: "1px solid #E2E8F0",
                            color: "#0F172A",
                            display: "inline-flex",
                            alignItems: "center",
                            gap: 4,
                          }}
                        >
                          <Maximize2 size={10} /> 放大
                        </span>
                      </div>

                      <div style={{ padding: 12, display: "flex", flexDirection: "column", gap: 8, flex: 1 }}>
                        <div style={{ fontSize: 12.5, fontWeight: 700, color: "#0F172A" }}>{fig.title}</div>
                        <div style={{ fontSize: 11, color: "#64748B", lineHeight: 1.5, flex: 1 }}>{fig.caption}</div>

                        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 6, flexWrap: "wrap", paddingTop: 6, borderTop: "1px solid #F1F5F9" }}>
                          <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                            {fig.png_url && (
                              <a
                                href={fig.png_url}
                                download={`${fig.figure_id}.png`}
                                className="studio-btn-ghost"
                                style={{ height: 26, padding: "0 8px", fontSize: 11, textDecoration: "none" }}
                              >
                                <Download size={11} /> PNG
                              </a>
                            )}
                            {Object.entries(fig.source_urls || {}).map(([ext, url]) => {
                              const isBlender = ext === "blender_py";
                              return (
                                <a
                                  key={ext}
                                  href={url}
                                  download={isBlender ? `${fig.figure_id}_blender.py` : `${fig.figure_id}.${ext}`}
                                  className="studio-btn-ghost"
                                  style={{
                                    height: 26,
                                    padding: "0 8px",
                                    fontSize: 11,
                                    textDecoration: "none",
                                    textTransform: isBlender ? "none" : "uppercase",
                                  }}
                                  title={isBlender ? "导出科研源码包（含 .svg / .csv / .py）" : `下载 ${ext.toUpperCase()} 源文件`}
                                >
                                  {isBlender ? "源码 .py" : `.${ext}`}
                                </a>
                              );
                            })}
                          </div>

                          {onInsertFigureToSlide && (
                            <button
                              type="button"
                              disabled={!hasActiveSlide || busy}
                              onClick={() => onInsertFigureToSlide(fig)}
                              className="studio-btn-dark"
                              style={{ height: 28, padding: "0 10px", fontSize: 11.5, background: accent }}
                              title={hasActiveSlide ? "替换当前选中幻灯片配图" : "请先创建或打开一份 PPT 文稿"}
                            >
                              {hasActiveSlide ? "插入当前页" : "需先打开文稿"}
                            </button>
                          )}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </>
            )}
          </div>
        </div>
        )}
      </div>

      {/* 1:1 Zoom Lightbox */}
      {zoomFig?.png_url && (
        <div className="studio-modal-backdrop" style={{ zIndex: 1020 }} onClick={() => setZoomFig(null)}>
          <div style={{ maxWidth: "88vw", maxHeight: "88vh", background: "#FFFFFF", backgroundColor: "#FFFFFF", opacity: 1, border: "1px solid rgba(15, 23, 42, 0.09)", borderRadius: 18, boxShadow: "var(--shadow-lg)", padding: 16, display: "flex", flexDirection: "column", gap: 12 }} onClick={(e) => e.stopPropagation()}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <span style={{ fontSize: 13.5, fontWeight: 700, color: "#0F172A" }}>{zoomFig.title} ({zoomFig.width}×{zoomFig.height})</span>
              <button type="button" className="studio-icon-btn" onClick={() => setZoomFig(null)}>
                <X size={16} />
              </button>
            </div>
            <img src={zoomFig.png_url} alt={zoomFig.title} style={{ maxWidth: "82vw", maxHeight: "74vh", objectFit: "contain" }} />
          </div>
        </div>
      )}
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
