import React, { useEffect, useRef, useState } from "react";
import { Check, Copy, Download, FileText, Loader2, Maximize2, Sparkles, Upload, X } from "lucide-react";
import { fetchPaperFigureSkill, generatePaperFigures } from "../api/client";
import { resolvePaletteAccent } from "../types/deckSpec";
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
  disciplines: DisciplineInfo[];
  palettes: PaletteInfo[];
  activeDiscipline: DisciplineOptionId;
  activePaletteId?: string;
  hasActiveSlide: boolean;
  busy?: boolean;
  onClose: () => void;
  onInsertFigureToSlide?: (fig: GeneratedPaperFigure) => Promise<void>;
  onCreditsUpdated?: (credits: number) => void;
}

const FALLBACK_PRESETS: PaperFigurePresetInfo[] = [
  { id: "mechanism_cycle", name: "协同催化 / 信号机理图", tag: "Nature / BioRender", desc: "依据论文机理流程绘制双环催化/通路节点图" },
  { id: "dual_metric_chart", name: "600 DPI 定量对照图", tag: "OriginPro", desc: "提炼表格数值生成发表级统计对照图 (+CSV)" },
  { id: "energy_kinetics", name: "能垒与动力学曲线", tag: "DFT / KIE", desc: "自动提取 ΔG 与时间演化绘制平滑曲线" },
  { id: "gap_positioning", name: "研究空白四象限图", tag: "开题 / 综述", desc: "前人工作对照矩阵锚定本课题空白靶心" },
  { id: "tech_roadmap", name: "四阶段实验技术路线", tag: "开题 / 标书", desc: "背景—调控—表征—转化完整工艺技术闭环" },
  { id: "graphical_abstract_ai", name: "顶刊 3D 图形摘要", tag: "C4D / AI 生图", desc: "生成纯白底微界面 3D 图形摘要及生图 Prompt" },
];

export const PaperFigureModal: React.FC<PaperFigureModalProps> = ({
  open,
  disciplines,
  palettes,
  activeDiscipline,
  activePaletteId,
  hasActiveSlide,
  busy = false,
  onClose,
  onInsertFigureToSlide,
  onCreditsUpdated,
}) => {
  const fileRef = useRef<HTMLInputElement | null>(null);

  const [presets, setPresets] = useState<PaperFigurePresetInfo[]>(FALLBACK_PRESETS);
  const [skillContent, setSkillContent] = useState<string>("");
  const [skillOpen, setSkillOpen] = useState<boolean>(false);

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [paperTitle, setPaperTitle] = useState<string>("");
  const [paperText, setPaperText] = useState<string>("");
  const [figureType, setFigureType] = useState<string>("mechanism_cycle");
  const [discipline, setDiscipline] = useState<DisciplineOptionId>(activeDiscipline);
  const [paletteId, setPaletteId] = useState<string>(activePaletteId || "lancet");
  const [customInstruction, setCustomInstruction] = useState<string>("");
  const [useAiImage, setUseAiImage] = useState<boolean>(false);

  const [generating, setGenerating] = useState<boolean>(false);
  const [err, setErr] = useState<string | null>(null);
  const [result, setResult] = useState<PaperFigureGenerateResult | null>(null);
  const [zoomFig, setZoomFig] = useState<GeneratedPaperFigure | null>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setDiscipline(activeDiscipline);
    if (activePaletteId) setPaletteId(activePaletteId);
    setErr(null);
    fetchPaperFigureSkill()
      .then((res) => {
        if (res.presets?.length) setPresets(res.presets);
        if (res.content) setSkillContent(res.content);
      })
      .catch(() => {});
  }, [open, activeDiscipline, activePaletteId]);

  if (!open) return null;

  const accent = resolvePaletteAccent(paletteId, palettes);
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

  return (
    <div className="studio-modal-backdrop" onClick={onClose}>
      <div
        className="studio-modal-shell editorial-fade-in"
        style={{ maxWidth: 1120, height: "88vh", borderTop: `3px solid ${accent}` }}
        onClick={(e) => e.stopPropagation()}
      >
        {/* Top Modal Header */}
        <div className="studio-modal-header">
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <div
              style={{
                width: 30,
                height: 30,
                borderRadius: 8,
                background: accent,
                color: "#FFFFFF",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
              }}
            >
              <Sparkles size={15} />
            </div>
            <div>
              <div style={{ fontSize: 14, fontWeight: 700, color: "#0F172A", display: "flex", alignItems: "center", gap: 8 }}>
                <span>发表级科研生图工作台</span>
                <span className="studio-chip" style={{ background: "#FEF3C7", borderColor: "#FDE68A", color: "#92400E" }}>
                  Paper-to-Figure Skill
                </span>
              </div>
              <div style={{ fontSize: 11, color: "#64748B", marginTop: 1 }}>
                依据论文内容与数据生成发表级机理/统计/3D 素材，支持一键插入当前幻灯片或下载工程源码
              </div>
            </div>
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <button
              type="button"
              className="studio-btn-ghost"
              style={{ height: 30, fontSize: 11.5 }}
              onClick={() => setSkillOpen((v) => !v)}
            >
              <FileText size={13} />
              {skillOpen ? "收起生图 Skill" : "生图 Skill 规范"}
            </button>
            <button type="button" onClick={onClose} className="studio-icon-btn" title="关闭">
              <X size={16} />
            </button>
          </div>
        </div>

        {skillOpen && (
          <div style={{ padding: "10px 18px", borderBottom: "1px solid #E2E8F0", background: "#F8FAFC", maxHeight: 160, overflowY: "auto" }}>
            <pre className="font-mono" style={{ margin: 0, fontSize: 11, lineHeight: 1.5, color: "#334155", whiteSpace: "pre-wrap" }}>
              {skillContent || "正在加载 paper-to-figure skill..."}
            </pre>
          </div>
        )}

        {/* Main 2-Pane Split */}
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
              <div style={{ fontWeight: 600, color: "#475569", marginBottom: 4 }}>或直接粘贴论文摘要 / 实验数据描述</div>
              <textarea
                rows={4}
                className="editorial-textarea"
                value={paperText}
                onChange={(e) => setPaperText(e.target.value)}
                placeholder="例如：常压空气下 Ni(II)-bpy 配体与 4Å 分子筛球磨催化芳基 C-N 借氢偶联，AE=91.0%，相比 Br/Cl 传统方法减废 91.7%..."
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
              <label style={{ fontSize: 11.5 }}>
                <div style={{ fontWeight: 600, color: "#475569", marginBottom: 4 }}>所属学科</div>
                <select
                  className="editorial-select"
                  value={discipline}
                  onChange={(e) => setDiscipline(e.target.value as DisciplineOptionId)}
                  style={{ height: 32, borderRadius: 8, fontSize: 12 }}
                >
                  <option value="auto">自动识别</option>
                  {disciplines.map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.short_name}
                    </option>
                  ))}
                </select>
              </label>

              <label style={{ fontSize: 11.5 }}>
                <div style={{ fontWeight: 600, color: "#475569", marginBottom: 4 }}>顶刊配色</div>
                <select
                  className="editorial-select"
                  value={paletteId}
                  onChange={(e) => setPaletteId(e.target.value)}
                  style={{ height: 32, borderRadius: 8, fontSize: 12 }}
                >
                  {(journalPalettes.length > 0 ? journalPalettes : palettes).map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name}
                    </option>
                  ))}
                </select>
              </label>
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
                <div style={{ fontSize: 15, fontWeight: 700, color: "#0F172A", marginBottom: 8 }}>
                  像拆文献一样，直接按论文内容生成高质量插图
                </div>
                <div style={{ fontSize: 12.5, maxWidth: 460, lineHeight: 1.7 }}>
                  上传论文 PDF / Word 或粘贴摘要后点击生成，工作台将自动产出：
                  <br />① 核心科研机理 / 600 DPI 统计对照 / 3D 图形摘要（纯白顶刊画风）
                  <br />② 配套可编辑工程文件（`.csv` / `.svg` / `.cdxml` / `.sdf`）及生图 Prompt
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
                            {Object.entries(fig.source_urls || {}).map(([ext, url]) => (
                              <a
                                key={ext}
                                href={url}
                                download={`${fig.figure_id}.${ext}`}
                                className="studio-btn-ghost"
                                style={{ height: 26, padding: "0 8px", fontSize: 11, textDecoration: "none", textTransform: "uppercase" }}
                              >
                                .{ext}
                              </a>
                            ))}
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
      </div>

      {/* 1:1 Zoom Lightbox */}
      {zoomFig?.png_url && (
        <div className="studio-modal-backdrop" style={{ zIndex: 75 }} onClick={() => setZoomFig(null)}>
          <div style={{ maxWidth: "88vw", maxHeight: "88vh", background: "#FFFFFF", borderRadius: 12, padding: 14, display: "flex", flexDirection: "column", gap: 10 }} onClick={(e) => e.stopPropagation()}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <span style={{ fontSize: 13, fontWeight: 700, color: "#0F172A" }}>{zoomFig.title} ({zoomFig.width}×{zoomFig.height})</span>
              <button type="button" className="studio-icon-btn" onClick={() => setZoomFig(null)}>
                <X size={16} />
              </button>
            </div>
            <img src={zoomFig.png_url} alt={zoomFig.title} style={{ maxWidth: "82vw", maxHeight: "74vh", objectFit: "contain" }} />
          </div>
        </div>
      )}
    </div>
  );
};
