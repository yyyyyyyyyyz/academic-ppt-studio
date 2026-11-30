import React, { useEffect, useRef, useState } from "react";
import { fetchWordOutlineSkill, summarizeOutlineFromFile } from "../api/client";
import type { WordOutlineResult } from "../api/client";
import { buildCustomHexRamp, COVER_TEMPLATE_OPTIONS, resolvePaletteAccent, resolvePaletteTint } from "../types/deckSpec";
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
}

const TEMPLATE_PACK_OPTIONS: Array<{
  id: TemplatePackId;
  name: string;
  badge: string;
  desc: string;
  cover: CoverTemplateId;
  style: DesignStyle;
  palette: string;
  swatches: string[];
}> = [
  {
    id: "editorial_precision",
    name: "青岚 · 顶刊典藏版",
    badge: "答辩 / 综述",
    desc: "温润米白画布 · 梯形双语顶栏 · 莫兰迪五色",
    cover: "hero_band_bottom_bar",
    style: "defense_modular",
    palette: "sci_morandi_catalysis",
    swatches: ["#2E7D8B", "#EC7576", "#5E965C", "#7C649B", "#C27A38"],
  },
  {
    id: "modular_defense",
    name: "曜石 · 高密答辩版",
    badge: "开题 / 竞赛",
    desc: "冷灰视觉浮卡 · 实心五色进度栏 · 2×2 目录",
    cover: "floating_rounded_hero_card",
    style: "defense_modular",
    palette: "sci_nanoconfined_xps",
    swatches: ["#3D73B9", "#D9625C", "#5EB0A2", "#9A5B8A", "#B5793E"],
  },
  {
    id: "executive_minimal",
    name: "朱砂 · 战略看板版",
    badge: "组会 / 基金",
    desc: "瑞士纯白网格 · 五色谱带细线页眉 · 双栏目录",
    cover: "top_bottom_bands_framed",
    style: "consulting_editorial",
    palette: "nejm",
    swatches: ["#9E2F1E", "#1F4E78", "#2B7A67", "#6B428A", "#A86820"],
  },
];

interface EditableOutlineCard {
  title: string;
  takeaway: string;
  visualMode: "chart" | "diagram" | "2d" | "3d";
  extraLines: string[];
}

const CoverMiniPreview: React.FC<{ id: CoverTemplateId; color: string; tint: string }> = ({ id, color, tint }) => {
  if (id === "hero_band_bottom_bar") {
    return (
      <svg viewBox="0 0 80 45" style={{ width: "100%", height: 38, display: "block", border: "1px solid #E2E0D8", background: "#FFFFFF" }}>
        <rect x="0" y="0" width="80" height="33" fill={color} />
        <rect x="0" y="33" width="80" height="2" fill={tint} />
        <rect x="16" y="13" width="48" height="4" rx="1" fill="#FFFFFF" />
        <rect x="24" y="20" width="32" height="2" rx="1" fill="#FFFFFF" opacity="0.7" />
        <circle cx="20" cy="40" r="2" fill={color} />
        <circle cx="40" cy="40" r="2" fill={color} />
        <circle cx="60" cy="40" r="2" fill={color} />
      </svg>
    );
  }
  if (id === "top_bottom_bands_framed") {
    return (
      <svg viewBox="0 0 80 45" style={{ width: "100%", height: 38, display: "block", border: "1px solid #E2E0D8", background: "#FFFFFF" }}>
        <rect x="0" y="0" width="80" height="8" fill={color} />
        <rect x="0" y="37" width="80" height="8" fill={color} />
        <rect x="18" y="16" width="44" height="4" rx="1" fill={color} />
        <rect x="26" y="22" width="28" height="1.8" rx="0.9" fill="#64748B" />
      </svg>
    );
  }
  if (id === "floating_rounded_hero_card") {
    return (
      <svg viewBox="0 0 80 45" style={{ width: "100%", height: 38, display: "block", border: "1px solid #E2E0D8", background: "#FFFFFF" }}>
        <rect x="5" y="33" width="70" height="3.5" rx="1.5" fill={tint} />
        <rect x="3" y="3" width="74" height="31.5" rx="3" fill={color} />
        <rect x="7" y="14" width="44" height="4" rx="1" fill="#FFFFFF" />
        <rect x="7" y="20" width="32" height="2" rx="1" fill="#FFFFFF" opacity="0.7" />
      </svg>
    );
  }
  if (id === "left_aligned_rounded_panel") {
    return (
      <svg viewBox="0 0 80 45" style={{ width: "100%", height: 38, display: "block", border: "1px solid #E2E0D8", background: "#FFFFFF" }}>
        <rect x="2" y="2" width="76" height="33" rx="2.5" fill={color} />
        <rect x="6" y="15" width="44" height="4" rx="1" fill="#FFFFFF" />
        <rect x="6" y="21" width="34" height="2" rx="1" fill="#FFFFFF" opacity="0.7" />
      </svg>
    );
  }
  return (
    <svg viewBox="0 0 80 45" style={{ width: "100%", height: 38, display: "block", border: "1px solid #E2E0D8", background: "#FFFFFF" }}>
      <polygon points="0,0 80,0 80,30 40,35 0,30" fill={color} />
      <rect x="18" y="10" width="44" height="4" rx="1" fill="#FFFFFF" />
      <rect x="26" y="16" width="28" height="2" rx="1" fill="#FFFFFF" opacity="0.75" />
    </svg>
  );
};

const SAMPLE_OUTLINE = `# EGFR C797S 变构抑制剂设计与成药性研究
## 1. 研究背景与耐药痛点
第三代共价抑制剂诱发 C797S 耐药突变，亟需新型非共价变构抑制剂。
SMILES: COc1cc(N(C)CCN(C)C)c(NC(=O)C=C)cc1Nc2nccc(n2)c3cn(C)c4ccccc34
## 2. 先导结构优化（2D 结构）
引入吗啉极性侧链优化脂水分配系数（cLogP = 3.1），满足 Lipinski 规则。
SMILES: COc1cc2ncnc(Nc3ccc(F)c(Cl)c3)c2cc1OCCCN4CCOCC4
## 3. 3D 构象与结合模式（3D 球棍）
吲哚核心与铰链区形成双齿氢键，吗啉尾链深入溶剂区。
SMILES: Cc1nc(Nc2ncc(s2)C(=O)Nc3c(C)cccc3Cl)cc(n1)N4CCN(CCO)CC4
## 4. 总结与展望
明确后续安全性筛选与成药优化方向。`;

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
  loading,
  onClose,
  onOpenSplitter,
  onPlanText,
  onPlanFile,
}) => {
  const [step, setStep] = useState<1 | 2>(1);
  const [discipline, setDiscipline] = useState<DisciplineOptionId>(initialDiscipline);
  const [deckTitle, setDeckTitle] = useState("EGFR 抑制剂先导化合物研究汇报");
  const [author, setAuthor] = useState("汇报人");
  const [affiliation, setAffiliation] = useState("科研实验课题组");
  const [advisor, setAdvisor] = useState("");
  const [dateStr, setDateStr] = useState("2026 年 11 月");
  const [scenario, setScenario] = useState<ScenarioType>("defense");
  const [slideCount, setSlideCount] = useState<number>(10);
  const [paletteId, setPaletteId] = useState<string>("sci_morandi_catalysis");
  const [customHex, setCustomHex] = useState<string>("#1B5E7A");
  const [customAlertHex, setCustomAlertHex] = useState<string>("#D95F02");
  const [designStyle, setDesignStyle] = useState<DesignStyle>("defense_modular");
  const [templatePackId, setTemplatePackId] = useState<TemplatePackId>(initialTemplatePack);
  const [coverTemplate, setCoverTemplate] = useState<CoverTemplateId>("hero_band_bottom_bar");
  const [isProposal, setIsProposal] = useState<boolean>(false);
  const [includeDividers, setIncludeDividers] = useState<boolean>(true);
  const [sourceText, setSourceText] = useState<string>(SAMPLE_OUTLINE);

  const [outlining, setOutlining] = useState(false);
  const [outlineData, setOutlineData] = useState<WordOutlineResult | null>(null);
  const [editableCards, setEditableCards] = useState<EditableOutlineCard[]>(() => parseMarkdownToCards(SAMPLE_OUTLINE));
  const [outlineView, setOutlineView] = useState<"cards" | "raw">("cards");
  const [skillOpen, setSkillOpen] = useState(false);
  const [skillContent, setSkillContent] = useState<string>("");
  const [outlineErr, setOutlineErr] = useState<string | null>(null);
  const [selectedFileName, setSelectedFileName] = useState<string>("");

  const outlineFileRef = useRef<HTMLInputElement | null>(null);
  const directFileRef = useRef<HTMLInputElement | null>(null);

  const applyDisciplineSample = (nextDisc: DisciplineOptionId) => {
    setDiscipline(nextDisc);
    if (nextDisc === "auto") return;
    const found = disciplines.find((d) => d.id === nextDisc);
    if (!found) return;
    setAffiliation(found.default_affiliation);
    if (found.default_palette_id) {
      setPaletteId(found.default_palette_id);
    }
    if (!outlineData && found.sample_outline) {
      setDeckTitle(found.sample_title);
      setSourceText(found.sample_outline);
      setEditableCards(parseMarkdownToCards(found.sample_outline));
    }
  };

  useEffect(() => {
    if (!open) return;
    setStep(1);
    setOutlineErr(null);
    setDiscipline(initialDiscipline);
    if (initialDiscipline !== "auto") {
      const found = disciplines.find((d) => d.id === initialDiscipline);
      if (found) {
        setAffiliation(found.default_affiliation);
        if (found.default_palette_id) setPaletteId(found.default_palette_id);
        if (!outlineData && found.sample_outline) {
          setDeckTitle(found.sample_title);
          setSourceText(found.sample_outline);
          setEditableCards(parseMarkdownToCards(found.sample_outline));
        }
      }
    }
  }, [open, initialDiscipline]);

  if (!open) return null;

  const previewPrimary = resolvePaletteAccent(paletteId, palettes);
  const previewTint = resolvePaletteTint(paletteId, palettes);
  const activeRamp =
    palettes.find((p) => p.id === paletteId)?.series ||
    buildCustomHexRamp(paletteId.startsWith("custom_") ? `#${paletteId.slice(7, 13)}` : customHex);

  const syncCardsToSource = (nextCards: EditableOutlineCard[], titleOverride = deckTitle) => {
    setEditableCards(nextCards);
    setSourceText(serializeCardsToMarkdown(titleOverride, nextCards));
  };

  const handleOutlineFromFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    setSelectedFileName(file.name);
    setOutlining(true);
    setOutlineErr(null);
    try {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("target_slide_count", String(slideCount));
      fd.append("scenario", scenario);
      fd.append("discipline", discipline);
      fd.append("is_proposal", String(isProposal));
      const res = await summarizeOutlineFromFile(fd);
      setOutlineData(res);
      const nextTitle = res.title || deckTitle;
      setDeckTitle(nextTitle);
      setSourceText(res.outline_markdown || sourceText);
      const mappedCards: EditableOutlineCard[] = (res.slides || []).map((sl) => ({
        title: sl.title,
        takeaway: sl.takeaway,
        visualMode: sl.visual_mode || "chart",
        extraLines: sl.smiles ? [`SMILES: ${sl.smiles}`] : [],
      }));
      if (mappedCards.length > 0) {
        setEditableCards(mappedCards);
      } else {
        setEditableCards(parseMarkdownToCards(res.outline_markdown || sourceText));
      }
      setOutlineView("cards");
    } catch (err) {
      setOutlineErr(String(err));
    } finally {
      setOutlining(false);
    }
  };

  const handleDirectFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    fd.append("deck_title", deckTitle);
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
    await onPlanText({
      source_text: sourceText,
      deck_title: deckTitle,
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

  const discLabel =
    discipline === "auto" ? "自动识别" : disciplines.find((d) => d.id === discipline)?.short_name || discipline;

  return (
    <div
      style={{
        position: "fixed",
        inset: 0,
        background: "rgba(20, 22, 25, 0.50)",
        backdropFilter: "blur(4px)",
        zIndex: 50,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        padding: 20,
      }}
    >
      <div
        className="editorial-fade-in"
        style={{
          width: "100%",
          maxWidth: 880,
          maxHeight: "92vh",
          display: "flex",
          flexDirection: "column",
          background: "var(--surface-pure)",
          borderRadius: 2,
          border: "1px solid var(--rule-hairline)",
          borderTop: `3px solid ${previewPrimary}`,
          boxShadow: "0 24px 60px rgba(20, 22, 25, 0.22)",
          overflow: "hidden",
        }}
      >
        {/* Top Modal Header + 2-Step Indicator */}
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            padding: "13px 20px",
            borderBottom: "1px solid var(--rule-strong)",
            background: "var(--surface-pure)",
            flexShrink: 0,
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
            <span className="font-serif" style={{ fontSize: 18, fontWeight: 700, color: "var(--ink-primary)" }}>
              新建 / 导入文献与 Word
            </span>
            <div className="studio-pill-group">
              {[
                { n: 1 as const, label: "1. 内容与大纲" },
                { n: 2 as const, label: "2. 样式与套系" },
              ].map((st) => {
                const active = step === st.n;
                return (
                  <button
                    key={st.n}
                    type="button"
                    onClick={() => setStep(st.n)}
                    className={`studio-pill-btn ${active ? "active" : ""}`}
                    style={active ? { color: previewPrimary } : undefined}
                  >
                    {st.label}
                  </button>
                );
              })}
            </div>
          </div>

          <button
            type="button"
            onClick={onClose}
            style={{ border: "none", background: "transparent", cursor: "pointer", color: "var(--ink-secondary)", fontSize: 20, lineHeight: 1, padding: 4 }}
          >
            ×
          </button>
        </div>

        {/* Form Body */}
        <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", flex: 1, overflow: "hidden" }}>
          <div style={{ padding: 20, overflowY: "auto", flex: 1, display: "flex", flexDirection: "column", gap: 15 }}>
            {step === 1 ? (
              <>
                {/* Discipline Quick Selector */}
                <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
                  <span style={{ fontSize: 12, fontWeight: 600, color: "var(--ink-secondary)", marginRight: 2 }}>目标学科</span>
                  <button
                    type="button"
                    onClick={() => applyDisciplineSample("auto")}
                    style={{
                      padding: "4px 10px",
                      fontSize: 11.5,
                      fontWeight: discipline === "auto" ? 700 : 500,
                      borderRadius: 2,
                      cursor: "pointer",
                      border: discipline === "auto" ? `1.5px solid ${previewPrimary}` : "1px solid #D5D1C8",
                      background: discipline === "auto" ? previewPrimary : "#FFFFFF",
                      color: discipline === "auto" ? "#FFFFFF" : "var(--ink-secondary)",
                    }}
                  >
                    自动识别
                  </button>
                  {disciplines.map((d) => {
                    const active = discipline === d.id;
                    return (
                      <button
                        key={d.id}
                        type="button"
                        onClick={() => applyDisciplineSample(d.id)}
                        style={{
                          padding: "4px 10px",
                          fontSize: 11.5,
                          fontWeight: active ? 700 : 500,
                          borderRadius: 2,
                          cursor: "pointer",
                          border: active ? `1.5px solid ${previewPrimary}` : "1px solid #D5D1C8",
                          background: active ? previewPrimary : "#FFFFFF",
                          color: active ? "#FFFFFF" : "var(--ink-secondary)",
                        }}
                      >
                        <span className="font-mono" style={{ fontSize: 10, opacity: 0.8, marginRight: 4 }}>{d.monogram}</span>
                        {d.short_name}
                      </button>
                    );
                  })}
                </div>

                {/* Clean Upload Card */}
                <div
                  style={{
                    padding: "13px 16px",
                    background: "var(--paper-bg)",
                    border: "1px dashed #BDB8AD",
                    borderRadius: 2,
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    flexWrap: "wrap",
                    gap: 10,
                  }}
                >
                  <div>
                    <div style={{ fontSize: 13, fontWeight: 700, color: "var(--ink-primary)" }}>
                      导入 Word / PDF 文献 {selectedFileName ? `· ${selectedFileName}` : ""}
                    </div>
                    <div style={{ fontSize: 11.5, color: "var(--ink-muted)", marginTop: 2 }}>
                      支持 .docx / .pdf / .md 自动提炼结构、真实表格与文献插图
                    </div>
                  </div>
                  <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                    <button
                      type="button"
                      className="btn-editorial-primary"
                      disabled={outlining || loading}
                      onClick={() => outlineFileRef.current?.click()}
                      style={{ background: previewPrimary, borderColor: previewPrimary, padding: "6px 12px", fontSize: 12 }}
                    >
                      {outlining ? "正在提炼..." : "上传并提炼大纲"}
                    </button>
                    <button
                      type="button"
                      className="btn-editorial-ghost"
                      disabled={outlining || loading}
                      onClick={() => directFileRef.current?.click()}
                      style={{ padding: "5px 11px", fontSize: 12 }}
                    >
                      直出 PPT
                    </button>
                    {onOpenSplitter && (
                      <button
                        type="button"
                        className="btn-editorial-ghost"
                        onClick={() => {
                          onClose();
                          onOpenSplitter();
                        }}
                        style={{ padding: "5px 11px", fontSize: 12 }}
                      >
                        文献多图分割
                      </button>
                    )}
                    <input ref={outlineFileRef} type="file" accept=".docx,.pdf,.txt,.md" hidden onChange={handleOutlineFromFile} />
                    <input ref={directFileRef} type="file" accept=".docx,.pdf,.txt,.md" hidden onChange={handleDirectFileUpload} />
                  </div>
                </div>

                {outlineErr && (
                  <div style={{ fontSize: 12, color: "var(--nature-crimson)", background: "#FDF2F2", padding: "7px 10px", border: "1px solid #E5B4B4" }}>
                    {outlineErr}
                  </div>
                )}

                {/* Outline Editor Bar */}
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
                  <div style={{ fontSize: 12, color: "var(--ink-secondary)", display: "flex", alignItems: "center", gap: 10 }}>
                    {outlineData ? (
                      <span>
                        已总结 <strong>{outlineData.content_slide_count}</strong> 页 · 表格 {outlineData.table_count} 张 · 引擎{" "}
                        <span className="font-mono" style={{ color: previewPrimary }}>{outlineData.engine_used}</span>
                      </span>
                    ) : (
                      <span>逐页大纲卡片（共 {editableCards.length} 节 · 可直接修改或切至原文）</span>
                    )}
                  </div>
                  <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
                    <button
                      type="button"
                      className="btn-editorial-ghost"
                      onClick={toggleSkillPreview}
                      style={{ padding: "3px 8px", fontSize: 11 }}
                    >
                      {skillOpen ? "收起 Skill" : "大纲 Skill"}
                    </button>
                    <div style={{ display: "inline-flex", border: "1px solid #D5D1C8", borderRadius: 2, overflow: "hidden" }}>
                      <button
                        type="button"
                        onClick={() => {
                          setEditableCards(parseMarkdownToCards(sourceText));
                          setOutlineView("cards");
                        }}
                        style={{
                          fontSize: 11,
                          padding: "3px 9px",
                          border: "none",
                          cursor: "pointer",
                          background: outlineView === "cards" ? "var(--ink-primary)" : "#FFFFFF",
                          color: outlineView === "cards" ? "#FFFFFF" : "var(--ink-secondary)",
                        }}
                      >
                        大纲卡片
                      </button>
                      <button
                        type="button"
                        onClick={() => setOutlineView("raw")}
                        style={{
                          fontSize: 11,
                          padding: "3px 9px",
                          border: "none",
                          borderLeft: "1px solid #D5D1C8",
                          cursor: "pointer",
                          background: outlineView === "raw" ? "var(--ink-primary)" : "#FFFFFF",
                          color: outlineView === "raw" ? "#FFFFFF" : "var(--ink-secondary)",
                        }}
                      >
                        Markdown
                      </button>
                    </div>
                  </div>
                </div>

                {skillOpen && (
                  <pre
                    className="font-mono"
                    style={{
                      margin: 0,
                      maxHeight: 140,
                      overflowY: "auto",
                      padding: 10,
                      fontSize: 11,
                      lineHeight: 1.5,
                      background: "var(--paper-bg)",
                      border: "1px solid #DCD8CF",
                      whiteSpace: "pre-wrap",
                    }}
                  >
                    {skillContent || "正在加载..."}
                  </pre>
                )}

                {outlineView === "cards" ? (
                  <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, maxHeight: 280, overflowY: "auto", paddingRight: 2 }}>
                      {editableCards.map((card, i) => (
                        <div
                          key={`card_${i}`}
                          style={{
                            padding: "9px 11px",
                            background: "#FFFFFF",
                            border: "1px solid var(--rule-hairline)",
                            borderLeft: `3px solid ${previewPrimary}`,
                            borderRadius: 2,
                            display: "flex",
                            flexDirection: "column",
                            gap: 6,
                          }}
                        >
                          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 6 }}>
                            <span className="font-mono" style={{ fontSize: 10.5, fontWeight: 700, color: previewPrimary }}>
                              #{String(i + 1).padStart(2, "0")}
                            </span>
                            <select
                              className="editorial-select"
                              value={card.visualMode}
                              onChange={(e) => {
                                const next = editableCards.map((c, idx) =>
                                  idx === i ? { ...c, visualMode: e.target.value as EditableOutlineCard["visualMode"] } : c,
                                );
                                syncCardsToSource(next);
                              }}
                              style={{ width: "auto", fontSize: 10.5, padding: "2px 6px", background: "var(--paper-bg)" }}
                            >
                              <option value="chart">定量图表</option>
                              <option value="diagram">机制/架构</option>
                              <option value="2d">2D 结构</option>
                              <option value="3d">3D 构象</option>
                            </select>
                            {editableCards.length > 1 && (
                              <button
                                type="button"
                                onClick={() => syncCardsToSource(editableCards.filter((_, idx) => idx !== i))}
                                style={{ border: "none", background: "transparent", cursor: "pointer", fontSize: 13, color: "var(--ink-muted)", padding: "0 4px" }}
                                title="删除此页"
                              >
                                ×
                              </button>
                            )}
                          </div>
                          <input
                            className="editorial-input"
                            value={card.title}
                            onChange={(e) => {
                              const next = editableCards.map((c, idx) => (idx === i ? { ...c, title: e.target.value } : c));
                              syncCardsToSource(next);
                            }}
                            placeholder="本页标题"
                            style={{ fontSize: 12.5, fontWeight: 700, padding: "4px 7px" }}
                          />
                          <input
                            className="editorial-input"
                            value={card.takeaway}
                            onChange={(e) => {
                              const next = editableCards.map((c, idx) => (idx === i ? { ...c, takeaway: e.target.value } : c));
                              syncCardsToSource(next);
                            }}
                            placeholder="一句核心结论或关键数值..."
                            style={{ fontSize: 11.5, color: "var(--ink-secondary)", padding: "4px 7px" }}
                          />
                        </div>
                      ))}
                    </div>
                    <div style={{ display: "flex", justifyContent: "flex-start" }}>
                      <button
                        type="button"
                        className="btn-editorial-ghost"
                        style={{ padding: "4px 10px", fontSize: 11.5 }}
                        onClick={() =>
                          syncCardsToSource([
                            ...editableCards,
                            { title: `研究拓展 ${editableCards.length + 1}`, takeaway: "补充关键定量数据或机理结论。", visualMode: "chart", extraLines: [] },
                          ])
                        }
                      >
                        + 新增一节内容
                      </button>
                    </div>
                  </div>
                ) : (
                  <textarea
                    rows={10}
                    className="editorial-textarea font-mono"
                    value={sourceText}
                    onChange={(e) => setSourceText(e.target.value)}
                    style={{ lineHeight: 1.55, fontSize: 12 }}
                  />
                )}
              </>
            ) : (
              <>
                {/* Step 2 (Streamlined 3-Section Stack): Template Pack -> 5-Color Palette -> Core Meta + Collapsed Advanced */}
                <div>
                  <div style={{ fontSize: 12.5, fontWeight: 700, color: "#0F172A", marginBottom: 8, display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                    <span>1. 选择整套模板风格（统一封面 · 目录 · 过渡 · 内容排版 · 尾页）</span>
                    <span className="studio-chip">3 套 20 页风格体系</span>
                  </div>
                  <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 10 }}>
                    {TEMPLATE_PACK_OPTIONS.map((pk) => {
                      const selected = templatePackId === pk.id;
                      const cardColor = pk.swatches[0];
                      return (
                        <button
                          key={pk.id}
                          type="button"
                          onClick={() => {
                            setTemplatePackId(pk.id);
                            setCoverTemplate(pk.cover);
                            setDesignStyle(pk.style);
                            setPaletteId(pk.palette);
                          }}
                          className={`studio-card ${selected ? "active" : ""}`}
                          style={{
                            textAlign: "left",
                            padding: 11,
                            cursor: "pointer",
                            background: selected ? "#FCFBFA" : "#FFFFFF",
                          }}
                        >
                          <CoverMiniPreview id={pk.cover} color={cardColor} tint={pk.swatches[2]} />
                          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 6, marginTop: 8 }}>
                            <span style={{ fontSize: 12.5, fontWeight: 700, color: selected ? cardColor : "#0F172A" }}>
                              {pk.name}
                            </span>
                            <span className="studio-chip" style={{ fontSize: 10 }}>{pk.badge}</span>
                          </div>
                          <div style={{ fontSize: 11, color: "#64748B", marginTop: 4, lineHeight: 1.4 }}>
                            {pk.desc}
                          </div>
                          <div style={{ display: "flex", alignItems: "center", gap: 4, marginTop: 8 }}>
                            {pk.swatches.map((hx) => (
                              <span
                                key={hx}
                                style={{ width: 14, height: 6, borderRadius: 3, background: hx }}
                              />
                            ))}
                          </div>
                        </button>
                      );
                    })}
                  </div>
                </div>

                {/* Section 2: Compact 5-Color Quick Strip + Dual Custom Pickers */}
                <div
                  style={{
                    padding: "10px 14px",
                    borderRadius: 10,
                    border: "1px solid #E2E8F0",
                    background: "#F8FAFC",
                    display: "flex",
                    flexDirection: "column",
                    gap: 8,
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
                    <span style={{ fontSize: 12, fontWeight: 700, color: "#0F172A" }}>2. 5 色学术配色</span>
                    <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                      <span style={{ fontSize: 11, color: "#64748B" }}>自定义主色/点缀色：</span>
                      <input
                        type="color"
                        value={customHex}
                        title="自选主色调"
                        onChange={(e) => {
                          const hx = e.target.value.toUpperCase();
                          setCustomHex(hx);
                          setPaletteId(`custom_${hx.replace(/^#/, "")}_${customAlertHex.replace(/^#/, "")}`);
                        }}
                        style={{ width: 26, height: 24, padding: 1, border: "1px solid #CBD5E1", borderRadius: 5, cursor: "pointer" }}
                      />
                      <input
                        type="color"
                        value={customAlertHex}
                        title="自选点缀强调色"
                        onChange={(e) => {
                          const ax = e.target.value.toUpperCase();
                          setCustomAlertHex(ax);
                          setPaletteId(`custom_${customHex.replace(/^#/, "")}_${ax.replace(/^#/, "")}`);
                        }}
                        style={{ width: 26, height: 24, padding: 1, border: "1px solid #CBD5E1", borderRadius: 5, cursor: "pointer" }}
                      />
                    </div>
                  </div>

                  <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
                    <select
                      key={`pal_${palettes.length}`}
                      className="editorial-select"
                      value={paletteId}
                      onChange={(e) => setPaletteId(e.target.value)}
                      style={{ flex: 1, minWidth: 220, height: 32, borderRadius: 8, background: "#FFFFFF" }}
                    >
                      {palettes.length === 0 ? (
                        <option value="sci_morandi_catalysis">催化 · 莫兰迪青（默认五色）</option>
                      ) : (
                        palettes.map((p) => (
                          <option key={p.id} value={p.id}>
                            {p.name}
                          </option>
                        ))
                      )}
                      <option value={`custom_${customHex.replace(/^#/, "").toUpperCase()}_${customAlertHex.replace(/^#/, "").toUpperCase()}`}>
                        自定义双色 · {customHex.toUpperCase()} + {customAlertHex.toUpperCase()}
                      </option>
                    </select>
                    <div style={{ display: "flex", width: 120, height: 12, borderRadius: 6, overflow: "hidden", border: "1px solid #CBD5E1", flexShrink: 0 }}>
                      {activeRamp.slice(0, 5).map((hx, idx) => (
                        <div key={`${hx}_${idx}`} style={{ flex: 1, background: hx }} />
                      ))}
                    </div>
                  </div>
                </div>

                {/* Section 3: Compact Core Presentation Metadata */}
                <div
                  style={{
                    padding: "12px 14px",
                    borderRadius: 10,
                    border: "1px solid #E2E8F0",
                    background: "#FFFFFF",
                    display: "grid",
                    gridTemplateColumns: "1.6fr 0.9fr 0.9fr 0.9fr",
                    gap: 10,
                    alignItems: "end",
                  }}
                >
                  <label style={{ fontSize: 11.5 }}>
                    <div style={{ fontWeight: 600, marginBottom: 4, color: "#475569" }}>汇报主标题</div>
                    <input
                      className="editorial-input"
                      value={deckTitle}
                      onChange={(e) => {
                        setDeckTitle(e.target.value);
                        setSourceText(serializeCardsToMarkdown(e.target.value, editableCards));
                      }}
                      style={{ height: 32, fontSize: 12.5, fontWeight: 600, borderRadius: 8 }}
                    />
                  </label>
                  <label style={{ fontSize: 11.5 }}>
                    <div style={{ fontWeight: 600, marginBottom: 4, color: "#475569" }}>汇报人</div>
                    <input className="editorial-input" value={author} onChange={(e) => setAuthor(e.target.value)} style={{ height: 32, borderRadius: 8 }} />
                  </label>
                  <label style={{ fontSize: 11.5 }}>
                    <div style={{ fontWeight: 600, marginBottom: 4, color: "#475569" }}>汇报场景</div>
                    <select className="editorial-select" value={scenario} onChange={(e) => setScenario(e.target.value as ScenarioType)} style={{ height: 32, borderRadius: 8 }}>
                      <option value="defense">学位答辩</option>
                      <option value="midterm">中期考核</option>
                      <option value="group_meeting">组会汇报</option>
                      <option value="literature_review">文献综述</option>
                    </select>
                  </label>
                  <label style={{ fontSize: 11.5 }}>
                    <div style={{ fontWeight: 600, marginBottom: 6, color: "#475569", display: "flex", justifyContent: "space-between" }}>
                      <span>总页数</span>
                      <span className="font-mono" style={{ color: previewPrimary, fontWeight: 700 }}>{slideCount} 页</span>
                    </div>
                    <input
                      type="range"
                      min={3}
                      max={30}
                      value={slideCount}
                      onChange={(e) => setSlideCount(Number(e.target.value))}
                      style={{ width: "100%", accentColor: previewPrimary }}
                    />
                  </label>
                </div>

                {/* Collapsed Secondary Options */}
                <details style={{ border: "1px solid #E2E8F0", borderRadius: 10, padding: "8px 12px", background: "#F8FAFC" }}>
                  <summary style={{ fontSize: 11.5, fontWeight: 600, color: "#475569", cursor: "pointer" }}>
                    高级选项 ▾（单位 · 导师 · 日期 · 开题保护 · 单页封面覆盖）
                  </summary>
                  <div style={{ marginTop: 10, display: "flex", flexDirection: "column", gap: 10 }}>
                    <div style={{ display: "grid", gridTemplateColumns: "1.4fr 1fr 0.9fr auto", gap: 10, alignItems: "end" }}>
                      <label style={{ fontSize: 11.5 }}>
                        <div style={{ fontWeight: 600, marginBottom: 3, color: "#64748B" }}>所在单位</div>
                        <input className="editorial-input" value={affiliation} onChange={(e) => setAffiliation(e.target.value)} style={{ height: 30, borderRadius: 6 }} />
                      </label>
                      <label style={{ fontSize: 11.5 }}>
                        <div style={{ fontWeight: 600, marginBottom: 3, color: "#64748B" }}>指导教师</div>
                        <input className="editorial-input" value={advisor} onChange={(e) => setAdvisor(e.target.value)} placeholder="选填" style={{ height: 30, borderRadius: 6 }} />
                      </label>
                      <label style={{ fontSize: 11.5 }}>
                        <div style={{ fontWeight: 600, marginBottom: 3, color: "#64748B" }}>日期</div>
                        <input className="editorial-input" value={dateStr} onChange={(e) => setDateStr(e.target.value)} style={{ height: 30, borderRadius: 6 }} />
                      </label>
                      <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
                        <label style={{ display: "inline-flex", alignItems: "center", gap: 5, fontSize: 11.5, color: "#475569", cursor: "pointer" }}>
                          <input type="checkbox" checked={includeDividers} onChange={(e) => setIncludeDividers(e.target.checked)} style={{ accentColor: previewPrimary }} />
                          <span>章节过渡页</span>
                        </label>
                        <label style={{ display: "inline-flex", alignItems: "center", gap: 5, fontSize: 11.5, color: "#475569", cursor: "pointer" }}>
                          <input type="checkbox" checked={isProposal} onChange={(e) => setIsProposal(e.target.checked)} style={{ accentColor: previewPrimary }} />
                          <span>开题无假图模式</span>
                        </label>
                      </div>
                    </div>

                    <div style={{ display: "grid", gridTemplateColumns: "repeat(5, 1fr)", gap: 8 }}>
                      {COVER_TEMPLATE_OPTIONS.map((tpl) => {
                        const selected = coverTemplate === tpl.id;
                        return (
                          <button
                            key={tpl.id}
                            type="button"
                            onClick={() => setCoverTemplate(tpl.id)}
                            style={{
                              textAlign: "left",
                              padding: 6,
                              background: selected ? "#FFFFFF" : "#F1F5F9",
                              border: selected ? `1.5px solid ${previewPrimary}` : "1px solid #E2E8F0",
                              borderRadius: 6,
                              cursor: "pointer",
                            }}
                          >
                            <CoverMiniPreview id={tpl.id} color={previewPrimary} tint={previewTint} />
                            <div style={{ fontSize: 10.5, fontWeight: 700, color: selected ? previewPrimary : "#0F172A", marginTop: 4 }}>
                              {tpl.name}
                            </div>
                          </button>
                        );
                      })}
                    </div>
                  </div>
                </details>
              </>
            )}
          </div>

          {/* Persistent Wizard Footer */}
          <div
            style={{
              padding: "12px 20px",
              borderTop: "1px solid var(--rule-hairline)",
              background: "var(--surface-pure)",
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              flexShrink: 0,
            }}
          >
            <div style={{ fontSize: 12, color: "var(--ink-muted)" }}>
              {discLabel} · {slideCount} 页 · {editableCards.length} 节大纲
            </div>
            <div style={{ display: "flex", gap: 8 }}>
              {step === 2 && (
                <button type="button" className="btn-editorial-ghost" onClick={() => setStep(1)}>
                  ← 返回改大纲
                </button>
              )}
              {step === 1 && (
                <button type="button" className="studio-btn-ghost" onClick={() => setStep(2)}>
                  下一步：套系与配色 →
                </button>
              )}
              <button
                type="submit"
                className="btn-editorial-primary"
                disabled={loading || outlining}
                style={{ background: previewPrimary, borderColor: previewPrimary }}
              >
                {loading ? "正在生成 PPT..." : "立即生成 PPT"}
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>
  );
};
