import React, { useEffect, useRef, useState } from "react";
import { ChevronDown, ChevronRight, FileText, Layers, Plus, Sparkles, Trash2, Upload, X } from "lucide-react";
import { fetchWordOutlineSkill, summarizeOutlineFromFile } from "../api/client";
import type { WordOutlineResult } from "../api/client";
import { planDeckV6Stream } from "../api/v6Client";
import type { V6PlanDonePayload } from "../api/v6Client";
import {
  buildCustomHexRamp,
  COVER_TEMPLATE_OPTIONS,
  MORANDI_EDITORIAL_PRESETS,
  resolvePaletteAccent,
  resolvePaletteTint,
} from "../types/deckSpec";
import type {
  CoverTemplateId,
  DesignStyle,
  DisciplineInfo,
  DisciplineOptionId,
  PaletteInfo,
  ScenarioType,
  TemplatePackId,
} from "../types/deckSpec";

interface ImportModalProps {
  open: boolean;
  palettes: PaletteInfo[];
  disciplines: DisciplineInfo[];
  initialDiscipline?: DisciplineOptionId;
  initialTemplatePack?: TemplatePackId;
  initialPaletteId?: string;
  loading: boolean;
  onClose: () => void;
  onOpenSplitter?: () => void;
  onPlanText: (payload: {
    source_text: string;
    deck_title?: string;
    author: string;
    affiliation: string;
    advisor?: string;
    date_str?: string;
    scenario: ScenarioType;
    target_slide_count: number;
    palette_id: string;
    discipline?: string;
    is_proposal: boolean;
    design_style: DesignStyle;
    cover_template: CoverTemplateId;
    template_pack_id?: TemplatePackId;
    include_dividers: boolean;
  }) => Promise<void>;
  onPlanFile: (formData: FormData) => Promise<void>;
  onV6PlanReady?: (res: V6PlanDonePayload) => void;
}

const TEMPLATE_PACK_OPTIONS: Array<{
  id: TemplatePackId;
  name: string;
  badge: string;
  desc: string;
  cover: CoverTemplateId;
  style: DesignStyle;
  palette: string;
}> = [
  {
    id: "editorial_precision",
    name: "开题答辩 · 典藏蓝（雾岚深蓝）",
    badge: "开题 / 答辩",
    desc: "低饱和雾岚深蓝 · 顶栏章节导航 + 竖排目录",
    cover: "hero_band_bottom_bar",
    style: "defense_modular",
    palette: "custom_2E475D_7D96A8",
  },
  {
    id: "modular_defense",
    name: "硕博答辩 · 菱徽极简白（烟岚黛青）",
    badge: "学位 / 极简",
    desc: "烟岚黛青灰调 · 双菱角极简顶栏 + 柔灰目录",
    cover: "floating_rounded_hero_card",
    style: "defense_modular",
    palette: "custom_465169_8F97AD",
  },
  {
    id: "executive_minimal",
    name: "课题汇报 · 倒梯形顶栏（檀棕绛灰）",
    badge: "结题 / 评审",
    desc: "檀棕绛灰温润调 · 倒梯形导航 + 错位阴影目录",
    cover: "top_bottom_bands_framed",
    style: "consulting_editorial",
    palette: "custom_7A4A48_B08A7E",
  },
  {
    id: "journal_2026_tabs",
    name: "顶刊 2026 · 胶囊页签（苍松雾绿）",
    badge: "高颜 / 论文",
    desc: "苍松雾绿清雅调 · 2026 圆角页签 + 描边目录",
    cover: "left_aligned_rounded_panel",
    style: "defense_modular",
    palette: "custom_3A5B56_7E9E97",
  },
  {
    id: "sidebar_arch_curve",
    name: "学位汇报 · 拱顶侧栏（石墨砂金）",
    badge: "博士 / 侧栏",
    desc: "石墨砂金建筑感 · 全高侧栏导航 + 穹顶弧线封面",
    cover: "chevron_v_cut_banner",
    style: "defense_modular",
    palette: "custom_364654_8D7B68",
  },
];

interface EditableOutlineCard {
  title: string;
  takeaway: string;
  visualMode: "chart" | "diagram" | "2d" | "3d";
  extraLines: string[];
}

function parseMarkdownToCards(md: string): EditableOutlineCard[] {
  const lines = md.split(/\r?\n/);
  const cards: EditableOutlineCard[] = [];
  let cur: EditableOutlineCard | null = null;
  for (const rawLn of lines) {
    const ln = rawLn.trim();
    if (!ln || (ln.startsWith("# ") && !ln.startsWith("## "))) continue;
    if (ln.startsWith("## ")) {
      if (cur) cards.push(cur);
      const heading = ln.replace(/^##\s*(?:\d+[.、\s]+)?/, "").trim();
      const mode: EditableOutlineCard["visualMode"] =
        heading.includes("3D") || heading.includes("构象")
          ? "3d"
          : heading.includes("2D") || heading.includes("结构")
            ? "2d"
            : heading.includes("机理") || heading.includes("路线") || heading.includes("架构") || heading.includes("通路")
              ? "diagram"
              : "chart";
      cur = { title: heading, takeaway: "", visualMode: mode, extraLines: [] };
    } else if (cur) {
      if (!cur.takeaway && !ln.toUpperCase().startsWith("SMILES:")) {
        cur.takeaway = ln;
      } else {
        cur.extraLines.push(ln);
      }
    }
  }
  if (cur) cards.push(cur);
  return cards;
}

function serializeCardsToMarkdown(deckTitle: string, cards: EditableOutlineCard[]): string {
  const modeHint: Record<EditableOutlineCard["visualMode"], string> = {
    chart: "（定量图表）",
    diagram: "（机理路线）",
    "2d": "（2D 结构）",
    "3d": "（3D 构象）",
  };
  const blocks = cards.map((c, idx) => {
    const cleanTitle = c.title.replace(/（(?:定量图表|机理路线|2D 结构|3D 构象)）$/g, "").trim() || `板块 ${idx + 1}`;
    const bodyParts = [c.takeaway.trim(), ...c.extraLines].filter(Boolean);
    return `## ${idx + 1}. ${cleanTitle}${modeHint[c.visualMode]}\n${bodyParts.join("\n")}`;
  });
  return `# ${deckTitle || "学术研究工作汇报"}\n${blocks.join("\n")}`;
}

export const ImportModal: React.FC<ImportModalProps> = ({
  open,
  palettes,
  disciplines,
  initialDiscipline = "auto",
  initialTemplatePack = "editorial_precision",
  initialPaletteId,
  loading,
  onClose,
  onOpenSplitter,
  onPlanText,
  onPlanFile,
  onV6PlanReady,
}) => {
  const [discipline, setDiscipline] = useState<DisciplineOptionId>(initialDiscipline);
  const [v6Scene, setV6Scene] = useState<"proposal" | "group_meeting" | "defense" | "paper_reading">("defense");
  const [v6Progress, setV6Progress] = useState<{ stage: string; message: string; percent: number } | null>(null);
  const [v6Busy, setV6Busy] = useState(false);
  const [templatePackId, setTemplatePackId] = useState<TemplatePackId>(initialTemplatePack);
  const [paletteId, setPaletteId] = useState<string>(initialPaletteId || "custom_2E475D_7D96A8");
  const [customHex, setCustomHex] = useState<string>("#2E475D");
  const [customAlertHex, setCustomAlertHex] = useState<string>("#7D96A8");
  const [designStyle, setDesignStyle] = useState<DesignStyle>("defense_modular");
  const [coverTemplate, setCoverTemplate] = useState<CoverTemplateId>("hero_band_bottom_bar");
  const [slideCount, setSlideCount] = useState<number>(12);

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [deckTitle, setDeckTitle] = useState<string>("");
  const [sourceText, setSourceText] = useState<string>("");

  const [author, setAuthor] = useState("汇报人");
  const [affiliation, setAffiliation] = useState("科研实验课题组");
  const [advisor, setAdvisor] = useState("");
  const [dateStr, setDateStr] = useState("2026 年 11 月");
  const [scenario, setScenario] = useState<ScenarioType>("defense");
  const [isProposal, setIsProposal] = useState<boolean>(false);
  const [includeDividers, setIncludeDividers] = useState<boolean>(true);

  const [showOutline, setShowOutline] = useState<boolean>(false);
  const [outlining, setOutlining] = useState<boolean>(false);
  const [outlineData, setOutlineData] = useState<WordOutlineResult | null>(null);
  const [editableCards, setEditableCards] = useState<EditableOutlineCard[]>([]);
  const [expandedIdx, setExpandedIdx] = useState<number | null>(null);
  const [outlineView, setOutlineView] = useState<"cards" | "raw">("cards");
  const [skillOpen, setSkillOpen] = useState<boolean>(false);
  const [skillContent, setSkillContent] = useState<string>("");
  const [outlineErr, setOutlineErr] = useState<string | null>(null);

  const fileInputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    if (!open) return;
    setOutlineErr(null);
    setDiscipline(initialDiscipline);
    if (initialPaletteId) setPaletteId(initialPaletteId);
    if (initialDiscipline !== "auto") {
      const found = disciplines.find((d) => d.id === initialDiscipline);
      if (found) {
        setAffiliation(found.default_affiliation);
        if (!initialPaletteId && found.default_palette_id) setPaletteId(found.default_palette_id);
      }
    }
  }, [open, initialDiscipline, initialPaletteId, disciplines]);

  if (!open) return null;

  const classicPalettes = palettes.filter((p) => !p.id.startsWith("sci_") && p.id !== "custom_user");
  const sciPalettes = palettes.filter((p) => p.id.startsWith("sci_"));
  const previewPrimary = resolvePaletteAccent(paletteId, palettes);
  const previewTint = resolvePaletteTint(paletteId, palettes);
  const activeRamp =
    palettes.find((p) => p.id === paletteId)?.series ||
    buildCustomHexRamp(paletteId.startsWith("custom_") ? `#${paletteId.slice(7, 13)}` : customHex, customAlertHex);

  const syncCardsToSource = (nextCards: EditableOutlineCard[], titleOverride = deckTitle) => {
    setEditableCards(nextCards);
    setSourceText(serializeCardsToMarkdown(titleOverride, nextCards));
  };

  const handleLoadDisciplineDemo = () => {
    const discObj =
      disciplines.find((d) => d.id === (discipline === "auto" ? "cs_engineering" : discipline)) || disciplines[0];
    const demoTitle = discObj?.sample_title || "跨学科前沿关键机制与多维度实证研究汇报";
    const demoMd =
      discObj?.sample_outline ||
      `# ${demoTitle}
## 1. 研究背景与核心科学问题（定量图表）
梳理领域关键瓶颈、跨尺度耦合难点以及现有方法在泛化性与精度上的局限。
## 2. 方法框架与技术路线设计（机理路线）
构建多维度数据融合与理论建模框架，明确对照设计、核心参数与验证策略。
## 3. 多维度定量结果与消融分析（定量图表）
系统对比实验组与多组基线的核心评价指标、置信区间与统计显著性（p < 0.001）。
## 4. 创新贡献与下阶段计划（机理路线）
凝练核心学术创新点，制定论文撰写、复现实验与学位答辩里程碑。`;
    setDeckTitle(demoTitle);
    setSourceText(demoMd);
    if (discObj?.default_affiliation) setAffiliation(discObj.default_affiliation);
    setEditableCards(parseMarkdownToCards(demoMd));
    setShowOutline(true);
    setOutlineErr(null);
  };

  const handleGenerateOutline = async () => {
    setOutlineErr(null);
    if (selectedFile) {
      setOutlining(true);
      try {
        const fd = new FormData();
        fd.append("file", selectedFile);
        fd.append("target_slide_count", String(slideCount));
        fd.append("scenario", scenario);
        fd.append("discipline", discipline);
        fd.append("is_proposal", String(isProposal));
        const res = await summarizeOutlineFromFile(fd);
        setOutlineData(res);
        const nextTitle = res.title || deckTitle || selectedFile.name.replace(/\.[^.]+$/, "");
        setDeckTitle(nextTitle);
        setSourceText(res.outline_markdown || sourceText);
        const mappedCards: EditableOutlineCard[] = (res.slides || []).map((sl) => ({
          title: sl.title,
          takeaway: sl.takeaway,
          visualMode: sl.visual_mode || "chart",
          extraLines: sl.smiles ? [`SMILES: ${sl.smiles}`] : [],
        }));
        setEditableCards(
          mappedCards.length > 0 ? mappedCards : parseMarkdownToCards(res.outline_markdown || sourceText)
        );
        setOutlineView("cards");
        setShowOutline(true);
        setExpandedIdx(null);
      } catch (err) {
        setOutlineErr(String(err));
      } finally {
        setOutlining(false);
      }
      return;
    }

    if (!sourceText.trim() && !deckTitle.trim()) {
      setOutlineErr("请先上传文稿（Word / PDF / Markdown）或输入研究摘要与要点。");
      return;
    }

    const parsed = parseMarkdownToCards(sourceText);
    if (parsed.length > 0) {
      setEditableCards(parsed);
    } else {
      const fallbackCards: EditableOutlineCard[] = [
        { title: "研究背景与科学问题", takeaway: sourceText.trim().slice(0, 80) || deckTitle.trim(), visualMode: "chart", extraLines: [] },
        { title: "核心方案与技术路线", takeaway: "构建实验设计、关键变量对照与作用机理模型", visualMode: "diagram", extraLines: [] },
        { title: "关键定量结果与对照分析", takeaway: "对比各组实验指标、统计显著性与误差区间", visualMode: "chart", extraLines: [] },
        { title: "创新亮点与下阶段计划", takeaway: "凝练创新点并明确答辩/实验时间节点", visualMode: "diagram", extraLines: [] },
      ];
      syncCardsToSource(fallbackCards, deckTitle.trim() || "学术研究进展汇报");
    }
    setShowOutline(true);
    setOutlineView("cards");
    setExpandedIdx(null);
  };

  const toggleSkillPreview = async () => {
    if (!skillOpen && !skillContent) {
      try {
        const res = await fetchWordOutlineSkill();
        setSkillContent(res.content);
      } catch (err) {
        setOutlineErr(String(err));
      }
    }
    setSkillOpen((v) => !v);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setOutlineErr(null);

    if (selectedFile && !showOutline) {
      const fd = new FormData();
      fd.append("file", selectedFile);
      fd.append("deck_title", deckTitle.trim() || selectedFile.name.replace(/\.[^.]+$/, ""));
      fd.append("author", author);
      fd.append("affiliation", affiliation);
      fd.append("advisor", advisor);
      fd.append("date_str", dateStr);
      fd.append("scenario", scenario);
      fd.append("target_slide_count", String(slideCount));
      fd.append("palette_id", paletteId);
      fd.append("discipline", discipline);
      fd.append("is_proposal", String(isProposal));
      fd.append("design_style", designStyle);
      fd.append("cover_template", coverTemplate);
      fd.append("template_pack_id", templatePackId);
      fd.append("include_dividers", String(includeDividers));
      await onPlanFile(fd);
      return;
    }

    if (!sourceText.trim() && !deckTitle.trim()) {
      setOutlineErr("请先上传文稿，或填写研究标题/摘要，或点击“加载学科示例”。");
      return;
    }

    const effectiveText =
      sourceText.trim() ||
      serializeCardsToMarkdown(
        deckTitle.trim(),
        editableCards.length > 0
          ? editableCards
          : [{ title: deckTitle.trim(), takeaway: "结构化梳理研究背景、方案设计与实验对照。", visualMode: "chart", extraLines: [] }]
      );

    await onPlanText({
      source_text: effectiveText,
      deck_title: deckTitle.trim() || undefined,
      author,
      affiliation,
      advisor,
      date_str: dateStr,
      scenario,
      target_slide_count: slideCount,
      palette_id: paletteId,
      discipline,
      is_proposal: isProposal,
      design_style: designStyle,
      cover_template: coverTemplate,
      template_pack_id: templatePackId,
      include_dividers: includeDividers,
    });
  };

  return (
    <div className="studio-modal-backdrop">
      <div className="studio-modal-shell" style={{ width: "min(860px, 100%)", maxHeight: "91vh" }}>
        {/* Compact Modal Header */}
        <div className="studio-modal-header" style={{ padding: "13px 20px" }}>
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <div
              style={{
                width: 30,
                height: 30,
                borderRadius: 7,
                background: `${previewPrimary}14`,
                color: previewPrimary,
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
              }}
            >
              <FileText size={16} />
            </div>
            <div>
              <div style={{ fontSize: 15, fontWeight: 700, color: "#0F172A" }}>导入文稿生成 PPT</div>
              <div style={{ fontSize: 11.5, color: "#64748B" }}>
                上传 PDF / Word 或粘贴摘要 · 支持“一键直出”或“先拆解大纲层级”
              </div>
            </div>
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <button
              type="button"
              className="studio-btn-ghost"
              onClick={handleLoadDisciplineDemo}
              style={{ padding: "4px 10px", fontSize: 11.5 }}
            >
              加载学科示例
            </button>
            {onOpenSplitter && (
              <button
                type="button"
                className="studio-btn-ghost"
                onClick={() => {
                  onClose();
                  onOpenSplitter();
                }}
                style={{ padding: "4px 10px", fontSize: 11.5 }}
              >
                文献多图分割
              </button>
            )}
            <button
              type="button"
              onClick={onClose}
              style={{
                width: 28,
                height: 28,
                borderRadius: 6,
                border: "1px solid #E2E8F0",
                background: "#FFFFFF",
                color: "#475569",
                cursor: "pointer",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
              }}
              aria-label="关闭"
            >
              <X size={15} />
            </button>
          </div>
        </div>

        <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", flex: 1, minHeight: 0 }}>
          <div style={{ padding: "16px 20px", overflowY: "auto", flex: 1, display: "flex", flexDirection: "column", gap: 14 }}>
            {outlineErr && (
              <div
                style={{
                  fontSize: 12,
                  color: "#B91C1C",
                  background: "#FEF2F2",
                  padding: "8px 12px",
                  border: "1px solid #FECACA",
                  borderRadius: 8,
                }}
              >
                {outlineErr}
              </div>
            )}

            {/* Compact 4-control Bar — Scene-First De-Disciplined Creation */}
            <div
              className="studio-card"
              style={{
                padding: "12px 14px",
                display: "grid",
                gridTemplateColumns: "repeat(auto-fit, minmax(165px, 1fr))",
                gap: 10,
                alignItems: "end",
              }}
            >
              <div>
                <div style={{ fontSize: 11, fontWeight: 700, color: "#475569", marginBottom: 4 }}>汇报场景（自动识别 4 大范式）</div>
                <select
                  className="editorial-select"
                  value={v6Scene}
                  onChange={(e) => {
                    const sc = e.target.value as "proposal" | "group_meeting" | "defense" | "paper_reading";
                    setV6Scene(sc);
                    setIsProposal(sc === "proposal");
                    setScenario(sc === "proposal" ? "midterm" : sc === "paper_reading" ? "literature_review" : sc);
                    setDiscipline("auto");
                  }}
                >
                  <option value="defense">毕业答辩 · 证据链与评委追问</option>
                  <option value="proposal">开题报告 · 研究空白与技术路线</option>
                  <option value="group_meeting">组会汇报 · 阶段进展与异常排查</option>
                  <option value="paper_reading">论文精读 · 顶刊拆解与方法对比</option>
                </select>
              </div>

              <div>
                <div style={{ fontSize: 11, fontWeight: 700, color: "#475569", marginBottom: 4 }}>模板套系</div>
                <select
                  className="editorial-select"
                  value={templatePackId}
                  onChange={(e) => {
                    const nextId = e.target.value as TemplatePackId;
                    setTemplatePackId(nextId);
                    const found = TEMPLATE_PACK_OPTIONS.find((t) => t.id === nextId);
                    if (found) {
                      setCoverTemplate(found.cover);
                      setDesignStyle(found.style);
                      setPaletteId(found.palette);
                    }
                  }}
                >
                  {TEMPLATE_PACK_OPTIONS.map((pk) => (
                    <option key={pk.id} value={pk.id}>
                      {pk.name}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <div style={{ fontSize: 11, fontWeight: 700, color: "var(--ink-secondary)", marginBottom: 4 }}>低饱和配色</div>
                <select
                  className="editorial-select"
                  value={paletteId}
                  onChange={(e) => setPaletteId(e.target.value)}
                >
                  <optgroup label="莫兰迪低饱和高定 (推荐)">
                    {MORANDI_EDITORIAL_PRESETS.map((mp) => (
                      <option key={mp.id} value={mp.id}>
                        {mp.name}
                      </option>
                    ))}
                  </optgroup>
                  <optgroup label="10 大顶刊经典配色">
                    {classicPalettes.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.name}
                      </option>
                    ))}
                  </optgroup>
                  {sciPalettes.length > 0 && (
                    <optgroup label="科研专题拓展">
                      {sciPalettes.map((p) => (
                        <option key={p.id} value={p.id}>
                          {p.name}
                        </option>
                      ))}
                    </optgroup>
                  )}
                  <option
                    value={`custom_${customHex.replace(/^#/, "").toUpperCase()}_${customAlertHex.replace(/^#/, "").toUpperCase()}`}
                  >
                    自定义双色 ({customHex})
                  </option>
                </select>
              </div>

              <div>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11, fontWeight: 700, color: "#475569", marginBottom: 6 }}>
                  <span>汇报页数</span>
                  <span className="font-mono" style={{ color: previewPrimary }}>
                    {slideCount} 页
                  </span>
                </div>
                <input
                  type="range"
                  min={5}
                  max={28}
                  value={slideCount}
                  onChange={(e) => setSlideCount(Number(e.target.value))}
                  style={{ width: "100%", accentColor: previewPrimary }}
                />
              </div>

              {paletteId.startsWith("custom_") && (
                <div
                  style={{
                    gridColumn: "1 / -1",
                    display: "flex",
                    alignItems: "center",
                    gap: 14,
                    paddingTop: 6,
                    borderTop: "1px dashed #E2E8F0",
                    fontSize: 11.5,
                    color: "#475569",
                  }}
                >
                  <label style={{ display: "flex", alignItems: "center", gap: 6 }}>
                    主色：
                    <input
                      type="color"
                      value={customHex}
                      onChange={(e) => {
                        const hx = e.target.value.toUpperCase();
                        setCustomHex(hx);
                        setPaletteId(`custom_${hx.replace(/^#/, "")}_${customAlertHex.replace(/^#/, "")}`);
                      }}
                    />
                  </label>
                  <label style={{ display: "flex", alignItems: "center", gap: 6 }}>
                    强调色：
                    <input
                      type="color"
                      value={customAlertHex}
                      onChange={(e) => {
                        const ax = e.target.value.toUpperCase();
                        setCustomAlertHex(ax);
                        setPaletteId(`custom_${customHex.replace(/^#/, "")}_${ax.replace(/^#/, "")}`);
                      }}
                    />
                  </label>
                  <div style={{ display: "flex", width: 96, height: 10, borderRadius: 4, overflow: "hidden", border: "1px solid #CBD5E1" }}>
                    {activeRamp.slice(0, 5).map((hx, idx) => (
                      <div key={`${hx}_${idx}`} style={{ flex: 1, background: hx }} />
                    ))}
                  </div>
                </div>
              )}
            </div>

            {/* File Dropzone + Optional Textarea */}
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1.25fr", gap: 12 }}>
              <div
                onClick={() => fileInputRef.current?.click()}
                style={{
                  border: `1.5px dashed ${selectedFile ? previewPrimary : "#CBD5E1"}`,
                  borderRadius: 10,
                  background: selectedFile ? `${previewPrimary}08` : "#F8FAFC",
                  padding: "14px 12px",
                  cursor: "pointer",
                  display: "flex",
                  flexDirection: "column",
                  alignItems: "center",
                  justifyContent: "center",
                  textAlign: "center",
                  minHeight: 114,
                }}
              >
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".docx,.pdf,.txt,.md"
                  hidden
                  onChange={(e) => {
                    const f = e.target.files?.[0] || null;
                    setSelectedFile(f);
                    if (f && !deckTitle.trim()) {
                      setDeckTitle(f.name.replace(/\.[^.]+$/, ""));
                    }
                  }}
                />
                <Upload size={19} style={{ color: previewPrimary, marginBottom: 6 }} />
                {selectedFile ? (
                  <>
                    <div style={{ fontSize: 12.5, fontWeight: 700, color: "#0F172A", wordBreak: "break-all" }}>
                      {selectedFile.name}
                    </div>
                    <div style={{ fontSize: 11, color: "#64748B", marginTop: 4 }}>
                      {(selectedFile.size / 1024).toFixed(0)} KB · 点击替换文件
                    </div>
                  </>
                ) : (
                  <>
                    <div style={{ fontSize: 12.5, fontWeight: 700, color: "#0F172A" }}>点击上传开题报告 / 论文</div>
                    <div style={{ fontSize: 11, color: "#64748B", marginTop: 4 }}>支持 .docx / .pdf / .md / .txt</div>
                  </>
                )}
              </div>

              <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                <input
                  className="editorial-input"
                  placeholder="汇报主标题（留空将自动从文稿提炼）"
                  value={deckTitle}
                  onChange={(e) => setDeckTitle(e.target.value)}
                />
                <textarea
                  className="editorial-textarea"
                  rows={3}
                  placeholder="可粘贴研究摘要、实验要点或大纲草稿（若已上传文稿此处可留空）"
                  value={sourceText}
                  onChange={(e) => setSourceText(e.target.value)}
                  style={{ resize: "vertical", minHeight: 74 }}
                />
              </div>
            </div>

            {/* Collapsed Presentation Metadata Details */}
            <details style={{ border: "1px solid #E2E8F0", borderRadius: 8, padding: "8px 12px", background: "#FFFFFF" }}>
              <summary style={{ fontSize: 12, fontWeight: 600, color: "#475569", cursor: "pointer" }}>
                高级选项（汇报人、单位、场次、开题无假图模式与封面微调 — 可选）
              </summary>
              <div style={{ marginTop: 10, display: "flex", flexDirection: "column", gap: 10 }}>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))", gap: 8 }}>
                  <input className="editorial-input" placeholder="汇报人" value={author} onChange={(e) => setAuthor(e.target.value)} />
                  <input className="editorial-input" placeholder="所在单位 / 课题组" value={affiliation} onChange={(e) => setAffiliation(e.target.value)} />
                  <input className="editorial-input" placeholder="指导教师（选填）" value={advisor} onChange={(e) => setAdvisor(e.target.value)} />
                  <input className="editorial-input" placeholder="日期" value={dateStr} onChange={(e) => setDateStr(e.target.value)} />
                  <select className="editorial-select" value={scenario} onChange={(e) => setScenario(e.target.value as ScenarioType)}>
                    <option value="defense">学位答辩</option>
                    <option value="midterm">中期考核</option>
                    <option value="group_meeting">组会汇报</option>
                    <option value="literature_review">文献综述</option>
                  </select>
                  <select className="editorial-select" value={coverTemplate} onChange={(e) => setCoverTemplate(e.target.value as CoverTemplateId)}>
                    {COVER_TEMPLATE_OPTIONS.map((tpl) => (
                      <option key={tpl.id} value={tpl.id}>
                        {tpl.name}
                      </option>
                    ))}
                  </select>
                </div>
                <div style={{ display: "flex", alignItems: "center", gap: 18, fontSize: 12, color: "#475569" }}>
                  <label style={{ display: "inline-flex", alignItems: "center", gap: 5, cursor: "pointer" }}>
                    <input type="checkbox" checked={includeDividers} onChange={(e) => setIncludeDividers(e.target.checked)} style={{ accentColor: previewPrimary }} />
                    <span>包含章节过渡页</span>
                  </label>
                  <label style={{ display: "inline-flex", alignItems: "center", gap: 5, cursor: "pointer" }}>
                    <input type="checkbox" checked={isProposal} onChange={(e) => setIsProposal(e.target.checked)} style={{ accentColor: previewPrimary }} />
                    <span>开题无假图模式（仅预期机理与路线）</span>
                  </label>
                  <span className="font-mono" style={{ fontSize: 11, color: "#94A3B8" }}>
                    PreviewAccent: {previewTint}
                  </span>
                </div>
              </div>
            </details>

            {skillOpen && (
              <pre
                className="font-mono"
                style={{
                  margin: 0,
                  maxHeight: 130,
                  overflowY: "auto",
                  padding: 10,
                  fontSize: 11,
                  lineHeight: 1.5,
                  background: "#F8FAFC",
                  border: "1px solid #E2E8F0",
                  borderRadius: 8,
                  whiteSpace: "pre-wrap",
                }}
              >
                {skillContent || "正在加载..."}
              </pre>
            )}

            {/* Progressive Hierarchical Outline Drawer: Hidden Until Requested */}
            {showOutline && (
              <div
                className="studio-card"
                style={{
                  padding: 14,
                  borderColor: `${previewPrimary}45`,
                  display: "flex",
                  flexDirection: "column",
                  gap: 10,
                }}
              >
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                    <Layers size={15} style={{ color: previewPrimary }} />
                    <span style={{ fontSize: 13, fontWeight: 700, color: "#0F172A" }}>
                      {outlineData
                        ? `大纲层级结构（共 ${outlineData.content_slide_count} 节 · 识别表格 ${outlineData.table_count} 张）`
                        : `大纲层级结构（共 ${editableCards.length} 节）`}
                    </span>
                  </div>
                  <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
                    <button
                      type="button"
                      className="studio-btn-ghost"
                      onClick={() => setOutlineView(outlineView === "cards" ? "raw" : "cards")}
                      style={{ padding: "3px 9px", fontSize: 11.5 }}
                    >
                      {outlineView === "cards" ? "切换 Markdown" : "切换层级列表"}
                    </button>
                    <button
                      type="button"
                      className="studio-btn-ghost"
                      onClick={() =>
                        syncCardsToSource([
                          ...editableCards,
                          {
                            title: `新增研究章节 ${editableCards.length + 1}`,
                            takeaway: "补充关键定量数据或机理发现",
                            visualMode: "chart",
                            extraLines: [],
                          },
                        ])
                      }
                      style={{ padding: "3px 9px", fontSize: 11.5 }}
                    >
                      <Plus size={12} /> 新增节
                    </button>
                    <button
                      type="button"
                      className="studio-btn-ghost"
                      onClick={() => setShowOutline(false)}
                      style={{ padding: "3px 9px", fontSize: 11.5 }}
                    >
                      收起大纲
                    </button>
                  </div>
                </div>

                {outlineView === "raw" ? (
                  <textarea
                    rows={8}
                    className="editorial-textarea font-mono"
                    value={sourceText}
                    onChange={(e) => {
                      setSourceText(e.target.value);
                      setEditableCards(parseMarkdownToCards(e.target.value));
                    }}
                    style={{ fontSize: 12, lineHeight: 1.5 }}
                  />
                ) : (
                  <div style={{ display: "flex", flexDirection: "column", gap: 6, maxHeight: 270, overflowY: "auto" }}>
                    {editableCards.map((card, i) => {
                      const isExpanded = expandedIdx === i;
                      return (
                        <div
                          key={`outline_${i}`}
                          style={{
                            border: "1px solid #E2E8F0",
                            borderRadius: 8,
                            padding: "7px 10px",
                            background: "#FFFFFF",
                          }}
                        >
                          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                            <span
                              className="font-mono"
                              style={{
                                fontSize: 10.5,
                                fontWeight: 700,
                                color: previewPrimary,
                                background: `${previewPrimary}12`,
                                padding: "2px 6px",
                                borderRadius: 4,
                                flexShrink: 0,
                              }}
                            >
                              {String(i + 1).padStart(2, "0")}
                            </span>
                            <input
                              className="editorial-input"
                              value={card.title}
                              onChange={(e) => {
                                const next = editableCards.map((c, idx) => (idx === i ? { ...c, title: e.target.value } : c));
                                syncCardsToSource(next);
                              }}
                              style={{ flex: 1, padding: "4px 8px", fontSize: 12.5, fontWeight: 600 }}
                            />
                            <select
                              className="editorial-select"
                              value={card.visualMode}
                              onChange={(e) => {
                                const next = editableCards.map((c, idx) =>
                                  idx === i ? { ...c, visualMode: e.target.value as EditableOutlineCard["visualMode"] } : c
                                );
                                syncCardsToSource(next);
                              }}
                              style={{ width: 96, padding: "4px 6px", fontSize: 11 }}
                            >
                              <option value="chart">定量图表</option>
                              <option value="diagram">机理路线</option>
                              <option value="2d">2D 结构</option>
                              <option value="3d">3D 构象</option>
                            </select>
                            <button
                              type="button"
                              onClick={() => setExpandedIdx(isExpanded ? null : i)}
                              style={{
                                border: "1px solid #E2E8F0",
                                background: "#F8FAFC",
                                borderRadius: 5,
                                padding: "4px 6px",
                                cursor: "pointer",
                                color: "#475569",
                                display: "flex",
                                alignItems: "center",
                              }}
                              title="展开/收起本节结论与 SMILES"
                            >
                              {isExpanded ? <ChevronDown size={13} /> : <ChevronRight size={13} />}
                            </button>
                            {editableCards.length > 1 && (
                              <button
                                type="button"
                                onClick={() => syncCardsToSource(editableCards.filter((_, idx) => idx !== i))}
                                style={{
                                  border: "none",
                                  background: "transparent",
                                  cursor: "pointer",
                                  color: "#94A3B8",
                                  padding: 4,
                                }}
                                title="删除此节"
                              >
                                <Trash2 size={13} />
                              </button>
                            )}
                          </div>

                          {isExpanded && (
                            <div style={{ marginTop: 7, paddingTop: 7, borderTop: "1px dashed #E2E8F0", display: "flex", flexDirection: "column", gap: 6 }}>
                              <input
                                className="editorial-input"
                                placeholder="本节核心结论"
                                value={card.takeaway}
                                onChange={(e) => {
                                  const next = editableCards.map((c, idx) => (idx === i ? { ...c, takeaway: e.target.value } : c));
                                  syncCardsToSource(next);
                                }}
                                style={{ fontSize: 12 }}
                              />
                              <textarea
                                className="editorial-textarea font-mono"
                                rows={2}
                                placeholder="补充正文或 SMILES（选填）"
                                value={card.extraLines.join("\n")}
                                onChange={(e) => {
                                  const next = editableCards.map((c, idx) =>
                                    idx === i
                                      ? {
                                          ...c,
                                          extraLines: e.target.value
                                            .split(/\r?\n/)
                                            .map((x) => x.trim())
                                            .filter(Boolean),
                                        }
                                      : c
                                  );
                                  syncCardsToSource(next);
                                }}
                                style={{ fontSize: 11.5 }}
                              />
                            </div>
                          )}
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            )}
            {v6Progress && (
              <div
                style={{
                  padding: "10px 14px",
                  borderRadius: 8,
                  background: "var(--paper-bg)",
                  border: `1px solid ${previewPrimary}`,
                  display: "flex",
                  flexDirection: "column",
                  gap: 6,
                }}
              >
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11.5, fontWeight: 700, color: previewPrimary }}>
                  <span>{v6Progress.message}</span>
                  <span className="font-mono">{v6Progress.percent}%</span>
                </div>
                <div style={{ height: 5, borderRadius: 99, background: "#E2E8F0", overflow: "hidden" }}>
                  <div style={{ width: `${Math.max(8, v6Progress.percent)}%`, height: "100%", background: previewPrimary, transition: "width 240ms ease" }} />
                </div>
              </div>
            )}
          </div>

          {/* Clean Progressive Action Footer */}
          <div
            style={{
              padding: "12px 20px",
              borderTop: "1px solid #E2E8F0",
              background: "#F8FAFC",
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              flexWrap: "wrap",
              gap: 10,
            }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <button
                type="button"
                className="studio-btn-ghost"
                disabled={outlining || loading || v6Busy}
                onClick={() => void handleGenerateOutline()}
                style={{ fontSize: 12 }}
              >
                <Sparkles size={13} />
                {outlining ? "正在拆解大纲..." : showOutline ? "重新预览大纲" : "先预览大纲（推荐）"}
              </button>
              {onV6PlanReady && (
                <button
                  type="button"
                  className="studio-btn-ghost"
                  disabled={loading || outlining || v6Busy || (!selectedFile && !sourceText.trim())}
                  style={{ fontSize: 12, borderColor: previewPrimary, color: previewPrimary }}
                  onClick={async () => {
                    setOutlineErr(null);
                    setV6Busy(true);
                    setV6Progress({ stage: "start", message: "启动 v6.0 四范式识别与无标题文稿对抗策划...", percent: 8 });
                    try {
                      const fd = new FormData();
                      if (selectedFile) fd.append("file", selectedFile);
                      fd.append("raw_text", sourceText.trim());
                      fd.append("title", deckTitle.trim());
                      fd.append("scene", v6Scene);
                      fd.append("palette_id", paletteId);
                      fd.append("template_id", templatePackId);
                      const done = await planDeckV6Stream(fd, (stage, message, percent) => {
                        setV6Progress({ stage, message, percent });
                      });
                      setV6Progress(null);
                      onV6PlanReady(done);
                    } catch (ex) {
                      setOutlineErr(ex instanceof Error ? ex.message : String(ex));
                      setV6Progress(null);
                    } finally {
                      setV6Busy(false);
                    }
                  }}
                >
                  {v6Busy ? "对抗策划与自愈中..." : "v6 智能成稿（含评委追问）"}
                </button>
              )}
              {!showOutline && (
                <button
                  type="button"
                  onClick={() => {
                    if (editableCards.length === 0 && sourceText.trim()) {
                      setEditableCards(parseMarkdownToCards(sourceText));
                    } else if (editableCards.length === 0) {
                      setEditableCards([
                        { title: "研究背景与意义", takeaway: "凝练核心科学问题与实验瓶颈", visualMode: "chart", extraLines: [] },
                        { title: "研究方案与创新", takeaway: "拟定关键实验路线与验证节点", visualMode: "diagram", extraLines: [] },
                      ]);
                    }
                    setShowOutline(true);
                  }}
                  style={{
                    border: "none",
                    background: "transparent",
                    fontSize: 11.5,
                    color: "#64748B",
                    cursor: "pointer",
                    textDecoration: "underline",
                  }}
                >
                  手动编辑大纲
                </button>
              )}
            </div>

            <button
              type="submit"
              className="studio-btn-dark"
              disabled={loading || outlining || v6Busy}
              style={{ background: previewPrimary, borderColor: previewPrimary, padding: "8px 18px", fontSize: 13 }}
            >
              {loading ? "正在生成 PPT..." : showOutline && editableCards.length > 0 ? "按此大纲生成 PPT" : "直接生成整套 PPT"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
