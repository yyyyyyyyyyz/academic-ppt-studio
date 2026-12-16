import React, { useEffect, useRef, useState } from "react";
import { ChevronDown, ChevronRight, FileText, KeyRound, Layers, Plus, Sparkles, Trash2, Upload, X } from "lucide-react";
import { formatFriendlyError, summarizeOutlineFromFile } from "../api/client";
import type { WordOutlineResult } from "../api/client";
import { fetchGuestTrialStatus, planDeckV6Stream } from "../api/v6Client";
import type { V6PlanDonePayload } from "../api/v6Client";
import type { ParadigmId } from "../utils/draftStorage";
import { StudioSelect } from "./StudioSelect";
import {
  buildCustomHexRamp,
  COVER_TEMPLATE_OPTIONS,
  formatPaletteLabel,
  MORANDI_EDITORIAL_PRESETS,
  parsePaletteIdMeta,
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
  aiActive?: boolean;
  activeParadigm?: ParadigmId;
  initialDiscipline?: DisciplineOptionId;
  initialTemplatePack?: TemplatePackId;
  initialPaletteId?: string;
  initialText?: string;
  initialFile?: File | null;
  initialShowOutline?: boolean;
  onConsumeInitialDraft?: () => void;
  defaultProfile?: import("../utils/profileStorage").InstitutionProfile | null;
  loading: boolean;
  onClose: () => void;
  onTemplateChoiceChanged?: (packId: TemplatePackId, paletteId: string) => void;
  onOpenSplitter?: () => void;
  onOpenByok?: () => void;
  onOpenPricing?: () => void;
  onOpenCharts?: () => void;
  onPlanText: (
    payload: {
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
    },
    signal?: AbortSignal,
  ) => Promise<void>;
  onPlanFile: (formData: FormData, signal?: AbortSignal) => Promise<void>;
  onV6PlanReady?: (res: V6PlanDonePayload) => void;
}

const MAX_DOC_BYTES = 20 * 1024 * 1024;

const SCENE_UPLOAD_HINT: Record<"proposal" | "group_meeting" | "defense" | "paper_reading", string> = {
  defense: "点击上传毕业答辩文稿 / 论文",
  proposal: "点击上传开题报告 / 论文",
  group_meeting: "点击上传组会材料 / 实验草稿",
  paper_reading: "点击上传精读文献 / 论文",
};

const TEMPLATE_PACK_OPTIONS: Array<{
  id: TemplatePackId;
  shortLabel: string;
  name: string;
  badge: string;
  desc: string;
  cover: CoverTemplateId;
  style: DesignStyle;
  palette: string;
}> = [
  {
    id: "editorial_precision",
    shortLabel: "01 典藏蓝",
    name: "01 典藏蓝",
    badge: "原版20页",
    desc: "雾岚深蓝 · 白框底栏封面",
    cover: "hero_band_bottom_bar",
    style: "defense_modular",
    palette: "custom_2E475D_7D96A8",
  },
  {
    id: "modular_defense",
    shortLabel: "02 菱徽极简白",
    name: "02 菱徽极简白",
    badge: "原版20页",
    desc: "暮紫灰岚 · 菱徽圆角白卡",
    cover: "floating_rounded_hero_card",
    style: "defense_modular",
    palette: "custom_5B4E6E_9E93B0",
  },
  {
    id: "executive_minimal",
    shortLabel: "03 倒梯形顶栏",
    name: "03 倒梯形顶栏",
    badge: "原版20页",
    desc: "檀棕绛灰 · 双框主屏封面",
    cover: "top_bottom_bands_framed",
    style: "consulting_editorial",
    palette: "custom_7A4A48_B08A7E",
  },
  {
    id: "journal_2026_tabs",
    shortLabel: "04 胶囊页签",
    name: "04 胶囊页签",
    badge: "原版20页",
    desc: "苍松雾绿 · 刊印年份色带",
    cover: "left_aligned_rounded_panel",
    style: "defense_modular",
    palette: "custom_3A5B56_7E9E97",
  },
  {
    id: "sidebar_arch_curve",
    shortLabel: "05 拱顶侧栏",
    name: "05 拱顶侧栏",
    badge: "原版20页",
    desc: "暖岩砂金 · 圆弧穹顶封面",
    cover: "chevron_v_cut_banner",
    style: "defense_modular",
    palette: "custom_6E5B43_B49D7E",
  },
  {
    id: "glassmorphism_lumen",
    shortLabel: "06 冰瓷磨砂",
    name: "06 冰瓷磨砂",
    badge: "高定20页",
    desc: "冰川钴蓝 · 3D磨砂玻璃发布风",
    cover: "cover_glass_aurora",
    style: "defense_modular",
    palette: "custom_2B518F_7E9AC2",
  },
  {
    id: "morandi_atelier",
    shortLabel: "07 顶刊精读",
    name: "07 顶刊精读",
    badge: "高定20页",
    desc: "深海藏青 · 脊柱导览与陶土红",
    cover: "cover_morandi_editorial",
    style: "consulting_editorial",
    palette: "custom_132C4E_C86D51",
  },
  {
    id: "bento_grid_pro",
    shortLabel: "08 森系油画",
    name: "08 森系油画",
    badge: "高定20页",
    desc: "哑光松绿×烤赭 · 博物画册风",
    cover: "cover_bento_mosaic",
    style: "defense_modular",
    palette: "custom_43785B_8C5620",
  },
  {
    id: "journal_spine_editorial",
    shortLabel: "09 硕士开题",
    name: "09 硕士开题",
    badge: "高定20页",
    desc: "蓝白学术渐变 · 渐进泳道+ChemDraw",
    cover: "cover_journal_spine",
    style: "defense_modular",
    palette: "custom_173459_5B7FAE",
  },
  {
    id: "consulting_mental_models",
    shortLabel: "10 插画手账",
    name: "10 插画手账",
    badge: "高定20页",
    desc: "晴空天蓝×黄油便签 · 活页手账风",
    cover: "cover_consulting_model",
    style: "consulting_editorial",
    palette: "custom_1E7CB8_D8A84E",
  },
];

interface EditableOutlineCard {
  title: string;
  takeaway: string;
  visualMode: "text" | "table" | "chart" | "diagram" | "2d" | "3d";
  extraLines: string[];
}

function parseMarkdownToCards(md: string): EditableOutlineCard[] {
  const lines = md.split(/\r?\n/);
  const cards: EditableOutlineCard[] = [];
  let cur: EditableOutlineCard | null = null;
  for (const rawLn of lines) {
    const ln = rawLn.trim();
    if (!ln || (ln.startsWith("# ") && !ln.startsWith("## "))) continue;
    if (/^#{2,3}\s+/.test(ln)) {
      if (cur) cards.push(cur);
      const rawH = ln.replace(/^#{2,3}\s*(?:\d+[.、．:：)\s]+)?/, "").replace(/[*`]/g, "").trim();
      const heading = rawH.replace(/[（(](?:定量图表|机理路线|纯文字排版|原生三线表|2D 结构|3D 构象)[)）]$/g, "").trim() || rawH;
      const mode: EditableOutlineCard["visualMode"] =
        /3D|构象/.test(rawH)
          ? "3d"
          : /2D|分子结构/.test(rawH)
            ? "2d"
            : /三线表|对比表/.test(rawH)
              ? "table"
              : /定量图表/.test(rawH)
                ? "chart"
                : /机理|路线|架构|通路|流程|计划|步骤|阶段/.test(rawH)
                  ? "diagram"
                  : "text";
      cur = { title: heading, takeaway: "", visualMode: mode, extraLines: [] };
    } else if (cur) {
      if (ln.startsWith("|") && ln.endsWith("|")) {
        cur.visualMode = "table";
        cur.extraLines.push(ln);
      } else if (!cur.takeaway && !ln.toUpperCase().startsWith("SMILES:")) {
        cur.takeaway = ln.replace(/^[-*•]\s+/, "").trim();
      } else {
        cur.extraLines.push(ln);
      }
    }
  }
  if (cur) cards.push(cur);
  // If user pasted plain numbered/paragraph text without ## headings, split by numbered headings or paragraphs cleanly
  if (cards.length === 0 && md.trim()) {
    const numBlocks = md
      .trim()
      .split(/\n(?=(?:\d{1,2}|[一二三四五六七八九十]+)[.、．]\s*\S)/)
      .map((b) => b.trim())
      .filter(Boolean);
    if (numBlocks.length >= 2) {
      for (const blk of numBlocks) {
        const bLines = blk.split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
        const h = (bLines[0] || "").replace(/^(?:\d{1,2}|[一二三四五六七八九十]+)[.、．]\s*/, "").trim().slice(0, 32);
        const rest = bLines.slice(1);
        const hasTable = rest.some((l) => l.startsWith("|") && l.endsWith("|"));
        cards.push({
          title: h || `板块 ${cards.length + 1}`,
          takeaway: (rest.find((l) => !l.startsWith("|")) || "").replace(/^[-*•]\s+/, ""),
          visualMode: hasTable ? "table" : /流程|架构|计划|路线|阶段/.test(h) ? "diagram" : "text",
          extraLines: rest.slice(rest.find((l) => !l.startsWith("|")) ? 1 : 0),
        });
      }
    }
  }
  return cards;
}

function serializeCardsToMarkdown(deckTitle: string, cards: EditableOutlineCard[]): string {
  const modeHint: Record<EditableOutlineCard["visualMode"], string> = {
    text: "",
    table: "",
    chart: "（定量图表）",
    diagram: "（机理路线）",
    "2d": "（2D 结构）",
    "3d": "（3D 构象）",
  };
  const blocks = cards.map((c, idx) => {
    const cleanTitle = c.title.replace(/[（(](?:定量图表|机理路线|纯文字排版|原生三线表|2D 结构|3D 构象)[)）]$/g, "").trim() || `板块 ${idx + 1}`;
    const bodyParts = [c.takeaway.trim(), ...c.extraLines].filter(Boolean);
    return `## ${idx + 1}. ${cleanTitle}${modeHint[c.visualMode]}\n${bodyParts.join("\n")}`;
  });
  return `# ${deckTitle || "汇报演示"}\n${blocks.join("\n")}`;
}

export const ImportModal: React.FC<ImportModalProps> = ({
  open,
  palettes,
  disciplines,
  aiActive = false,
  activeParadigm,
  initialDiscipline = "auto",
  initialTemplatePack = "editorial_precision",
  initialPaletteId,
  initialText,
  initialFile,
  initialShowOutline = false,
  onConsumeInitialDraft,
  defaultProfile,
  loading,
  onClose,
  onTemplateChoiceChanged,
  onOpenSplitter,
  onOpenByok,
  onOpenPricing,
  onOpenCharts,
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
  const [autoSlideCount, setAutoSlideCount] = useState<boolean>(true);
  const [slideCount, setSlideCount] = useState<number>(6);
  const [useAiEnhance, setUseAiEnhance] = useState<boolean>(aiActive);
  const [outlineOnlyMode, setOutlineOnlyMode] = useState<boolean>(false);

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [deckTitle, setDeckTitle] = useState<string>("");
  const [sourceText, setSourceText] = useState<string>("");

  const [author, setAuthor] = useState("");
  const [affiliation, setAffiliation] = useState("");
  const [advisor, setAdvisor] = useState("");
  const [dateStr, setDateStr] = useState("");
  const [scenario, setScenario] = useState<ScenarioType>("defense");
  const [isProposal, setIsProposal] = useState<boolean>(false);
  const [includeDividers, setIncludeDividers] = useState<boolean>(false);

  const [showOutline, setShowOutline] = useState<boolean>(false);
  const [outlining, setOutlining] = useState<boolean>(false);
  const [outlineData, setOutlineData] = useState<WordOutlineResult | null>(null);
  const [editableCards, setEditableCards] = useState<EditableOutlineCard[]>([]);
  const [expandedIdx, setExpandedIdx] = useState<number | null>(null);
  const [outlineView, setOutlineView] = useState<"cards" | "raw">("cards");
  const [outlineErr, setOutlineErr] = useState<string | null>(null);
  const [trialRemaining, setTrialRemaining] = useState<number>(0);
  const [genStepIdx, setGenStepIdx] = useState<number>(0); // 0=idle, 1=解析文稿, 2=规划版式, 3=渲染图表, 4=完成
  const [genMessage, setGenMessage] = useState<string>("");
  const abortCtrlRef = useRef<AbortController | null>(null);

  const fileInputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    if (!open || aiActive) return;
    fetchGuestTrialStatus()
      .then((res) => setTrialRemaining(Math.max(0, Number(res.remaining || 0))))
      .catch(() => setTrialRemaining(0));
  }, [open, aiActive]);

  useEffect(() => {
    if (!open && abortCtrlRef.current) {
      abortCtrlRef.current.abort();
      abortCtrlRef.current = null;
    }
  }, [open]);

  useEffect(() => {
    if (!open) return;
    setOutlineErr(null);
    setDiscipline(initialDiscipline);
    const nextPack = initialTemplatePack || "editorial_precision";
    setTemplatePackId(nextPack);
    const matchedPack = TEMPLATE_PACK_OPTIONS.find((t) => t.id === nextPack);
    if (matchedPack) {
      setCoverTemplate(matchedPack.cover);
      setDesignStyle(matchedPack.style);
    }
    if (initialPaletteId) {
      setPaletteId(initialPaletteId);
    } else if (matchedPack) {
      setPaletteId(matchedPack.palette);
    }
    setUseAiEnhance(aiActive);
    if (defaultProfile) {
      const affStr = [defaultProfile.universityZh.trim(), defaultProfile.department.trim()]
        .filter(Boolean)
        .join(" · ");
      setAffiliation(affStr);
      setAuthor(defaultProfile.author.trim());
      setAdvisor(defaultProfile.advisor.trim());
      setDateStr(defaultProfile.dateStr.trim());
      if (defaultProfile.scenario) setScenario(defaultProfile.scenario);
    } else {
      setAffiliation("");
      setAuthor("");
      setAdvisor("");
      setDateStr("");
    }
    const incomingText = (initialText || "").trim();
    if (incomingText) {
      setSourceText(incomingText);
      const firstLine = incomingText.split(/\r?\n/).find((l) => l.trim()) || "";
      const inferred = firstLine.replace(/^#+\s*/, "").replace(/[*`]/g, "").trim().slice(0, 32);
      if (inferred) setDeckTitle(inferred);
    }
    if (initialFile) {
      setSelectedFile(initialFile);
      setDeckTitle(initialFile.name.replace(/\.[^.]+$/, ""));
    }
    if (initialShowOutline && (incomingText || initialFile)) {
      setOutlineOnlyMode(true);
      setShowOutline(true);
      setOutlineView("cards");
      if (initialFile) {
        setOutlining(true);
        const fd = new FormData();
        fd.append("file", initialFile);
        fd.append("target_slide_count", "0");
        fd.append("scenario", defaultProfile?.scenario || "defense");
        fd.append("discipline", initialDiscipline);
        fd.append("is_proposal", "false");
        summarizeOutlineFromFile(fd)
          .then((res) => {
            setOutlineData(res);
            const nextTitle = res.title || initialFile.name.replace(/\.[^.]+$/, "");
            setDeckTitle(nextTitle);
            if (res.outline_markdown) setSourceText(res.outline_markdown);
            const mapped: EditableOutlineCard[] = (res.slides || []).map((sl) => ({
              title: sl.title,
              takeaway: sl.takeaway,
              visualMode: (["text", "table", "chart", "diagram", "2d", "3d"].includes(String(sl.visual_mode))
                ? sl.visual_mode
                : "text") as EditableOutlineCard["visualMode"],
              extraLines: sl.smiles ? [`SMILES: ${sl.smiles}`] : [],
            }));
            setEditableCards(mapped.length > 0 ? mapped : parseMarkdownToCards(res.outline_markdown || ""));
          })
          .catch((err) => setOutlineErr(formatFriendlyError(err)))
          .finally(() => setOutlining(false));
      } else if (incomingText) {
        const parsed = parseMarkdownToCards(incomingText);
        setEditableCards(
          parsed.length > 0
            ? parsed
            : [{ title: incomingText.split(/\r?\n/)[0].replace(/^#+\s*/, "").slice(0, 28) || "核心内容", takeaway: incomingText.slice(0, 80), visualMode: "text", extraLines: [] }],
        );
      }
    } else {
      setOutlineOnlyMode(false);
    }
    if (incomingText || initialFile || initialShowOutline) {
      onConsumeInitialDraft?.();
    }
  }, [open, aiActive, initialDiscipline, initialTemplatePack, initialPaletteId, initialText, initialFile, initialShowOutline, onConsumeInitialDraft, defaultProfile, disciplines]);

  useEffect(() => {
    const meta = parsePaletteIdMeta(paletteId);
    if (meta.customPrimary) {
      setCustomHex(meta.customPrimary);
      setCustomAlertHex(meta.customAlert || buildCustomHexRamp(meta.customPrimary)[2]);
    } else {
      setCustomHex(resolvePaletteAccent(paletteId, palettes));
      setCustomAlertHex(resolvePaletteTint(paletteId, palettes));
    }
  }, [paletteId, palettes]);

  if (!open) return null;

  const classicPalettes = palettes.filter((p) => !p.id.startsWith("sci_") && p.id !== "custom_user");
  const sciPalettes = palettes.filter((p) => p.id.startsWith("sci_"));
  const previewPrimary = resolvePaletteAccent(paletteId, palettes);
  const activeRamp =
    palettes.find((p) => p.id === paletteId)?.series ||
    buildCustomHexRamp(paletteId.startsWith("custom_") ? `#${paletteId.slice(7, 13)}` : customHex, customAlertHex);

  const syncCardsToSource = (nextCards: EditableOutlineCard[], titleOverride = deckTitle) => {
    setEditableCards(nextCards);
    setSourceText(serializeCardsToMarkdown(titleOverride, nextCards));
  };

  const handleLoadDisciplineDemo = () => {
    const paradigmToDisc: Record<ParadigmId, string> = {
      life_med: "bio_life",
      chem_mat: "chem_pharma",
      cs_eng: "cs_engineering",
      econ_soc: "social_econ",
    };
    const resolvedId =
      discipline !== "auto"
        ? discipline
        : activeParadigm
          ? paradigmToDisc[activeParadigm]
          : "cs_engineering";
    const discObj = disciplines.find((d) => d.id === resolvedId) || disciplines[0];
    if (discObj && discipline === "auto") {
      setDiscipline(discObj.id);
    }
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
    if (discObj?.default_affiliation && !defaultProfile?.universityZh && !defaultProfile?.department) {
      setAffiliation(discObj.default_affiliation);
    }
    setEditableCards(parseMarkdownToCards(demoMd));
    setShowOutline(true);
    setOutlineErr(null);
  };

  const isRawLongProse = sourceText.trim().length > 350 && !/^##\s+/m.test(sourceText);

  const handleGenerateOutline = async () => {
    setOutlineErr(null);
    const effectiveCount = autoSlideCount ? 0 : (isUsingFreeTrial ? Math.min(6, slideCount) : slideCount);
    if (selectedFile) {
      // Pure local python-docx / pypdf deterministic outline works with ZERO API Key!
      setOutlining(true);
      try {
        const fd = new FormData();
        fd.append("file", selectedFile);
        fd.append("target_slide_count", String(effectiveCount));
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
          visualMode: (["text", "table", "chart", "diagram", "2d", "3d"].includes(String(sl.visual_mode))
            ? sl.visual_mode
            : "text") as EditableOutlineCard["visualMode"],
          extraLines: sl.smiles ? [`SMILES: ${sl.smiles}`] : [],
        }));
        setEditableCards(
          mappedCards.length > 0 ? mappedCards : parseMarkdownToCards(res.outline_markdown || sourceText)
        );
        setOutlineView("cards");
        setShowOutline(true);
        setExpandedIdx(null);
      } catch (err) {
        setOutlineErr(formatFriendlyError(err));
      } finally {
        setOutlining(false);
      }
      return;
    }

    const parsed = parseMarkdownToCards(sourceText);
    if (parsed.length > 0) {
      setEditableCards(parsed);
    } else if (sourceText.trim()) {
      const paras = sourceText.trim().split(/\n{2,}/).map((p) => p.trim()).filter(Boolean);
      const fromParas: EditableOutlineCard[] = paras.slice(0, 12).map((p, idx) => {
        const lines = p.split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
        return {
          title: (lines[0] || `第 ${idx + 1} 节`).replace(/^#+\s*/, "").slice(0, 28),
          takeaway: (lines.slice(1).join(" ") || lines[0] || "").slice(0, 80),
          visualMode: lines.some((l) => l.startsWith("|") && l.endsWith("|")) ? "table" : "text",
          extraLines: lines.filter((l) => l.startsWith("|") && l.endsWith("|")),
        };
      });
      setEditableCards(fromParas);
    } else {
      setOutlineErr("请先粘贴正文内容、上传 Word/PDF 文件，或点击右上角「加载学科示例」。");
      return;
    }
    setShowOutline(true);
    setOutlineView("cards");
    setExpandedIdx(null);
  };

  const isUsingFreeTrial = !aiActive && useAiEnhance && trialRemaining > 0;

  const handleCancelGenerate = () => {
    if (abortCtrlRef.current) {
      abortCtrlRef.current.abort();
      abortCtrlRef.current = null;
    }
    setV6Busy(false);
    setV6Progress(null);
    setGenStepIdx(0);
    setGenMessage("");
    setOutlineErr("已取消本次生成。");
  };

  const mapStageToStep = (stage: string, percent: number): number => {
    const s = (stage || "").toLowerCase();
    if (s === "done" || percent >= 100) return 4;
    if (s.includes("plot") || s.includes("render") || s.includes("heal") || percent >= 68) return 3;
    if (s.includes("plan") || s.includes("atom") || s.includes("route") || percent >= 32) return 2;
    return 1;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setOutlineErr(null);

    if (!selectedFile && !sourceText.trim() && !deckTitle.trim() && editableCards.length === 0) {
      setOutlineErr("请先粘贴正文内容、上传 Word/PDF 文件，或点击右上角「加载学科示例」。");
      return;
    }

    const ctrl = new AbortController();
    abortCtrlRef.current = ctrl;
    let timedOut = false;
    const timeoutId = window.setTimeout(() => {
      timedOut = true;
      ctrl.abort();
    }, 30000);

    // Optional AI enhancement path (ONLY when user opted in AND either has API Key/Pro OR has 1 free trial <= 6 slides)
    const shouldRunAiStream =
      useAiEnhance &&
      (aiActive || trialRemaining > 0) &&
      !showOutline &&
      Boolean(onV6PlanReady) &&
      (Boolean(selectedFile) || isRawLongProse);
    const canUseFreeTrial = shouldRunAiStream && !aiActive && trialRemaining > 0;

    if (shouldRunAiStream && onV6PlanReady) {
      setV6Busy(true);
      setGenStepIdx(1);
      setGenMessage(canUseFreeTrial ? "正在免费试跑解析文稿（上限 6 页）..." : "正在解析文稿结构...");
      setV6Progress({ stage: "extract", message: "正在解析文稿结构...", percent: 15 });
      try {
        const fd = new FormData();
        if (selectedFile) fd.append("file", selectedFile);
        fd.append("raw_text", sourceText.trim());
        fd.append("title", deckTitle.trim());
        fd.append("scene", v6Scene);
        fd.append("palette_id", paletteId);
        fd.append("template_id", templatePackId);
        if (activeParadigm) fd.append("paradigm_override", activeParadigm);
        if (canUseFreeTrial) fd.append("use_free_trial", "true");
        const done = await planDeckV6Stream(
          fd,
          (stage, message, percent) => {
            setGenStepIdx(mapStageToStep(stage, percent));
            setGenMessage(message);
            setV6Progress({ stage, message, percent });
          },
          ctrl.signal,
        );
        if (canUseFreeTrial) setTrialRemaining(0);
        setGenStepIdx(4);
        setGenMessage("完成");
        setV6Progress(null);
        onV6PlanReady(done);
        return;
      } catch (ex) {
        if (timedOut) {
          setOutlineErr("生成超过 30 秒，已自动中断，建议精简页数或重试。");
        } else if (ctrl.signal.aborted) {
          setOutlineErr("已取消本次生成。");
        } else {
          setOutlineErr(formatFriendlyError(ex));
        }
        setV6Progress(null);
        setGenStepIdx(0);
        return;
      } finally {
        window.clearTimeout(timeoutId);
        abortCtrlRef.current = null;
        setV6Busy(false);
      }
    }

    // Staged transparent progress timer for synchronous /api/plan & /api/plan/upload calls
    setGenStepIdx(1);
    setGenMessage("正在解析文稿与大纲...");
    const t2 = window.setTimeout(() => {
      setGenStepIdx((cur) => (cur > 0 && cur < 2 ? 2 : cur));
      setGenMessage("正在规划学术版式...");
    }, 900);
    const t3 = window.setTimeout(() => {
      setGenStepIdx((cur) => (cur > 0 && cur < 3 ? 3 : cur));
      setGenMessage("正在渲染图表与页面预览...");
    }, 2400);

    try {
      const effectiveTargetCount = autoSlideCount ? 0 : (isUsingFreeTrial ? Math.min(6, slideCount) : slideCount);
      if (selectedFile && !showOutline) {
        const fd = new FormData();
        fd.append("file", selectedFile);
        fd.append("deck_title", deckTitle.trim() || selectedFile.name.replace(/\.[^.]+$/, ""));
        fd.append("author", author.trim());
        fd.append("affiliation", affiliation.trim());
        fd.append("advisor", advisor.trim());
        fd.append("date_str", dateStr.trim());
        fd.append("scenario", scenario);
        fd.append("target_slide_count", String(effectiveTargetCount));
        fd.append("palette_id", paletteId);
        fd.append("discipline", discipline);
        fd.append("is_proposal", String(isProposal));
        fd.append("design_style", designStyle);
        fd.append("cover_template", coverTemplate);
        fd.append("template_pack_id", templatePackId);
        fd.append("include_dividers", String(includeDividers));
        await onPlanFile(fd, ctrl.signal);
        setGenStepIdx(4);
        return;
      }

      const effectiveText =
        sourceText.trim() ||
        serializeCardsToMarkdown(
          deckTitle.trim(),
          editableCards.length > 0
            ? editableCards
            : [{ title: deckTitle.trim(), takeaway: "", visualMode: "text", extraLines: [] }]
        );

      await onPlanText(
        {
          source_text: effectiveText,
          deck_title: deckTitle.trim() || undefined,
          author: author.trim(),
          affiliation: affiliation.trim(),
          advisor: advisor.trim(),
          date_str: dateStr.trim(),
          scenario,
          target_slide_count: effectiveTargetCount,
          palette_id: paletteId,
          discipline,
          is_proposal: isProposal,
          design_style: designStyle,
          cover_template: coverTemplate,
          template_pack_id: templatePackId,
          include_dividers: includeDividers,
        },
        ctrl.signal,
      );
      setGenStepIdx(4);
    } catch (ex) {
      if (timedOut) {
        setOutlineErr("生成超过 30 秒，已自动中断，建议精简页数或重试。");
      } else if (ctrl.signal.aborted) {
        setOutlineErr("已取消本次生成。");
      } else {
        setOutlineErr(formatFriendlyError(ex));
      }
      setGenStepIdx(0);
    } finally {
      window.clearTimeout(t2);
      window.clearTimeout(t3);
      window.clearTimeout(timeoutId);
      abortCtrlRef.current = null;
      window.setTimeout(() => setGenStepIdx(0), 600);
    }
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
            <div style={{ fontSize: 15, fontWeight: 700, color: "#0F172A" }}>粘贴或上传内容</div>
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

            {/* Auto-Inherited Template & Palette Banner */}
            {(() => {
              const curPack = TEMPLATE_PACK_OPTIONS.find((t) => t.id === templatePackId) || TEMPLATE_PACK_OPTIONS[0];
              const curPalLabel = formatPaletteLabel(paletteId, palettes);
              return (
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    gap: 8,
                    padding: "7px 12px",
                    borderRadius: 8,
                    background: `${previewPrimary}0D`,
                    border: `1px solid ${previewPrimary}33`,
                    fontSize: 12,
                    color: "var(--ink-primary)",
                  }}
                >
                  <span style={{ display: "inline-flex", alignItems: "center", gap: 7, fontWeight: 600 }}>
                    <span
                      style={{
                        width: 8,
                        height: 8,
                        borderRadius: 99,
                        background: previewPrimary,
                        flexShrink: 0,
                      }}
                    />
                    <span>
                      已套用：{curPack.shortLabel} · {curPalLabel}
                    </span>
                  </span>
                </div>
              );
            })()}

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
                <div style={{ fontSize: 11, fontWeight: 600, color: "#475569", marginBottom: 4 }}>汇报场景</div>
                <StudioSelect
                  value={v6Scene}
                  onChange={(val) => {
                    const sc = val as "proposal" | "group_meeting" | "defense" | "paper_reading";
                    setV6Scene(sc);
                    setIsProposal(sc === "proposal");
                    setScenario(sc === "proposal" ? "midterm" : sc === "paper_reading" ? "literature_review" : sc);
                    setDiscipline("auto");
                  }}
                  options={[
                    { value: "defense", label: "项目汇报 / 答辩" },
                    { value: "proposal", label: "开题报告" },
                    { value: "group_meeting", label: "团队周会 / 组会" },
                    { value: "paper_reading", label: "文献精读" },
                  ]}
                  style={{ width: "100%", height: 34 }}
                />
              </div>

              <div>
                <div style={{ fontSize: 11, fontWeight: 600, color: "#475569", marginBottom: 4 }}>模板套系</div>
                <StudioSelect
                  value={templatePackId}
                  onChange={(val) => {
                    const nextId = val as TemplatePackId;
                    setTemplatePackId(nextId);
                    const found = TEMPLATE_PACK_OPTIONS.find((t) => t.id === nextId);
                    const nextPal = found ? found.palette : paletteId;
                    if (found) {
                      setCoverTemplate(found.cover);
                      setDesignStyle(found.style);
                      setPaletteId(found.palette);
                    }
                    onTemplateChoiceChanged?.(nextId, nextPal);
                  }}
                  options={TEMPLATE_PACK_OPTIONS.map((pk) => ({ value: pk.id, label: pk.name }))}
                  style={{ width: "100%", height: 34 }}
                />
              </div>

              <div>
                <div style={{ fontSize: 11, fontWeight: 600, color: "#475569", marginBottom: 4 }}>配色方案</div>
                <StudioSelect
                  value={paletteId}
                  onChange={(nextPal) => {
                    setPaletteId(nextPal);
                    onTemplateChoiceChanged?.(templatePackId, nextPal);
                  }}
                  options={[
                    ...MORANDI_EDITORIAL_PRESETS.map((mp) => ({ value: mp.id, label: mp.name, group: "主题配色" })),
                    ...classicPalettes.map((p) => ({ value: p.id, label: p.name, group: "经典配色" })),
                    ...sciPalettes.map((p) => ({ value: p.id, label: p.name, group: "专题配色" })),
                    {
                      value: `custom_${customHex.replace(/^#/, "").toUpperCase()}_${customAlertHex.replace(/^#/, "").toUpperCase()}`,
                      label: `自定义双色 (${customHex})`,
                      group: "自定义",
                    },
                  ]}
                  style={{ width: "100%", height: 34 }}
                  menuMinWidth={200}
                />
              </div>

              <div>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", fontSize: 11, fontWeight: 600, color: "#475569", marginBottom: 5 }}>
                  <label style={{ display: "inline-flex", alignItems: "center", gap: 4, cursor: "pointer" }}>
                    <input
                      type="checkbox"
                      checked={autoSlideCount && !isUsingFreeTrial}
                      disabled={isUsingFreeTrial}
                      onChange={(e) => setAutoSlideCount(e.target.checked)}
                      style={{ accentColor: previewPrimary }}
                    />
                    <span>自动匹配页数</span>
                  </label>
                  <span style={{ color: previewPrimary, fontWeight: 600 }}>
                    {isUsingFreeTrial
                      ? `${Math.min(6, slideCount)} 页 (试跑≤6)`
                      : autoSlideCount
                        ? "按章节直出"
                        : `${slideCount} 页`}
                  </span>
                </div>
                <input
                  type="range"
                  min={4}
                  max={isUsingFreeTrial ? 6 : 28}
                  disabled={autoSlideCount && !isUsingFreeTrial}
                  value={isUsingFreeTrial ? Math.min(6, slideCount) : slideCount}
                  onChange={(e) => {
                    setAutoSlideCount(false);
                    setSlideCount(Number(e.target.value));
                  }}
                  style={{ width: "100%", accentColor: previewPrimary, opacity: autoSlideCount && !isUsingFreeTrial ? 0.45 : 1 }}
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

            {/* When entering directly via homepage「先看大纲」, skip repeating the upload screen (allow quick back-toggle) */}
            {outlineOnlyMode && showOutline ? (
              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", padding: "8px 12px", borderRadius: 8, background: "#F8FAFC", border: "1px solid #E2E8F0", fontSize: 12 }}>
                <span style={{ color: "#334155", fontWeight: 500 }}>
                  {selectedFile ? `已解析文件：${selectedFile.name}` : `已从首页内容解析大纲：${deckTitle || "未命名汇报"}`}
                </span>
                <button
                  type="button"
                  onClick={() => setOutlineOnlyMode(false)}
                  style={{ border: "none", background: "transparent", color: previewPrimary, fontSize: 12, fontWeight: 600, cursor: "pointer" }}
                >
                  修改原文 / 更换文件
                </button>
              </div>
            ) : (
            <div className="mobile-stack-grid" style={{ display: "grid", gridTemplateColumns: "1fr 1.25fr", gap: 12 }}>
              {/* Unlocked Local Deterministic Word / PDF Dropzone (works with ZERO API Key!) */}
              <div
                onClick={() => fileInputRef.current?.click()}
                onDragOver={(e) => e.preventDefault()}
                onDrop={(e) => {
                  e.preventDefault();
                  const f = e.dataTransfer.files?.[0] || null;
                  if (!f) return;
                  if (f.size > MAX_DOC_BYTES) {
                    setOutlineErr("文件超过 20 MB 上限，建议截取核心章节后再试。");
                    return;
                  }
                  setOutlineErr(null);
                  setSelectedFile(f);
                  if (!deckTitle.trim()) setDeckTitle(f.name.replace(/\.[^.]+$/, ""));
                }}
                style={{
                  border: `1.5px dashed ${selectedFile ? previewPrimary : "#CBD5E1"}`,
                  borderRadius: 10,
                  background: selectedFile ? "#EFF6FF" : "#F8FAFC",
                  padding: "14px 12px",
                  cursor: "pointer",
                  display: "flex",
                  flexDirection: "column",
                  alignItems: "center",
                  justifyContent: "center",
                  textAlign: "center",
                  minHeight: 118,
                }}
              >
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".docx,.pdf,.txt,.md"
                  hidden
                  onChange={(e) => {
                    const f = e.target.files?.[0] || null;
                    e.target.value = "";
                    if (f && f.size > MAX_DOC_BYTES) {
                      setOutlineErr("文件超过 20 MB 上限，建议截取核心章节后再试。");
                      return;
                    }
                    setOutlineErr(null);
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
                      {(selectedFile.size / 1024).toFixed(0)} KB · 点击替换（免费本地极速解析）
                    </div>
                  </>
                ) : (
                  <>
                    <div style={{ fontSize: 12.5, fontWeight: 600, color: "#0F172A" }}>{SCENE_UPLOAD_HINT[v6Scene]}</div>
                    <div style={{ fontSize: 11, color: "#64748B", marginTop: 4 }}>
                      支持 .docx / .pdf / .md / .txt · 无需 API Key 免费解析
                    </div>
                  </>
                )}
              </div>

              <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                <input
                  className="editorial-input"
                  placeholder="汇报主标题（留空自动取首行）"
                  value={deckTitle}
                  onChange={(e) => setDeckTitle(e.target.value)}
                />
                <textarea
                  className="editorial-textarea"
                  rows={3}
                  placeholder="粘贴正文、Markdown 标题（## 1. 背景）或表格（| 列1 | 列2 |）… 已上传文件可留空"
                  value={sourceText}
                  onChange={(e) => setSourceText(e.target.value)}
                  style={{ resize: "vertical", minHeight: 78 }}
                />
              </div>
            </div>
            )}

            {/* Optional AI Enhancement Toggle (never blocks free deterministic local generation) */}
            <div
              style={{
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                flexWrap: "wrap",
                gap: 8,
                padding: "8px 12px",
                borderRadius: 8,
                background: "#FFFFFF",
                border: "1px solid #E2E8F0",
                fontSize: 12,
              }}
            >
              <label style={{ display: "inline-flex", alignItems: "center", gap: 7, cursor: aiActive || trialRemaining > 0 ? "pointer" : "default", color: "#0F172A", fontWeight: 500 }}>
                <input
                  type="checkbox"
                  checked={useAiEnhance && (aiActive || trialRemaining > 0)}
                  disabled={!aiActive && trialRemaining <= 0}
                  onChange={(e) => {
                    const checked = e.target.checked;
                    setUseAiEnhance(checked);
                    if (checked && !aiActive && trialRemaining > 0) {
                      setAutoSlideCount(false);
                      setSlideCount((prev) => Math.min(6, Math.max(4, prev)));
                    }
                  }}
                  style={{ accentColor: previewPrimary }}
                />
                <span>AI 智能提炼与润色（可选）</span>
                <span style={{ fontSize: 11, color: "#64748B", fontWeight: 400 }}>
                  {aiActive
                    ? "已就绪 · 未勾选则使用 1 秒本地忠实解析"
                    : trialRemaining > 0
                      ? `免费试跑剩余 ${trialRemaining} 次（≤6 页）`
                      : "当前默认免费本地解析（忠于原文不改写）"}
                </span>
              </label>
              {!aiActive && (
                <div style={{ display: "inline-flex", alignItems: "center", gap: 8, fontSize: 11.5 }}>
                  <button
                    type="button"
                    onClick={() => {
                      onClose();
                      onOpenByok?.();
                    }}
                    style={{ border: "none", background: "transparent", color: "#475569", cursor: "pointer", padding: 0, display: "inline-flex", alignItems: "center", gap: 3 }}
                  >
                    <KeyRound size={11} /> 自带 API
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      onClose();
                      onOpenPricing?.();
                    }}
                    style={{ border: "none", background: "transparent", color: previewPrimary, fontWeight: 600, cursor: "pointer", padding: 0 }}
                  >
                    升级 Pro
                  </button>
                </div>
              )}
            </div>

            {/* Collapsed Presentation Metadata Details */}
            <details style={{ border: "1px solid #E2E8F0", borderRadius: 8, padding: "8px 12px", background: "#FFFFFF" }}>
              <summary style={{ fontSize: 12, fontWeight: 600, color: "#475569", cursor: "pointer" }}>
                高级选项（汇报人、单位、场次与封面微调）
              </summary>
              <div style={{ marginTop: 10, display: "flex", flexDirection: "column", gap: 10 }}>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))", gap: 8 }}>
                  <input className="editorial-input" placeholder="汇报人" value={author} onChange={(e) => setAuthor(e.target.value)} />
                  <input className="editorial-input" placeholder="所在单位 / 课题组" value={affiliation} onChange={(e) => setAffiliation(e.target.value)} />
                  <input className="editorial-input" placeholder="指导教师（选填）" value={advisor} onChange={(e) => setAdvisor(e.target.value)} />
                  <input className="editorial-input" placeholder="日期" value={dateStr} onChange={(e) => setDateStr(e.target.value)} />
                  <div style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 11.5, color: "#475569" }}>
                    <span style={{ whiteSpace: "nowrap", fontWeight: 600 }}>汇报场次</span>
                    <StudioSelect
                      value={scenario}
                      onChange={(val) => setScenario(val as ScenarioType)}
                      options={[
                        { value: "defense", label: "汇报 / 答辩" },
                        { value: "midterm", label: "中期考核" },
                        { value: "group_meeting", label: "组会汇报" },
                        { value: "literature_review", label: "文献综述" },
                      ]}
                      style={{ flex: 1, height: 32 }}
                    />
                  </div>
                  <div style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 11.5, color: "#475569" }}>
                    <span style={{ whiteSpace: "nowrap", fontWeight: 600 }}>封面版式</span>
                    <StudioSelect
                      value={coverTemplate}
                      onChange={(val) => setCoverTemplate(val as CoverTemplateId)}
                      options={COVER_TEMPLATE_OPTIONS.map((tpl) => ({ value: tpl.id, label: tpl.name }))}
                      style={{ flex: 1, height: 32 }}
                    />
                  </div>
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
                </div>
              </div>
            </details>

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
                            title: `新增章节 ${editableCards.length + 1}`,
                            takeaway: "在此补充本页核心要点",
                            visualMode: "text",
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
                            <StudioSelect
                              value={card.visualMode}
                              onChange={(val) => {
                                const next = editableCards.map((c, idx) =>
                                  idx === i ? { ...c, visualMode: val as EditableOutlineCard["visualMode"] } : c
                                );
                                syncCardsToSource(next);
                              }}
                              options={[
                                { value: "text", label: "纯文字排版" },
                                { value: "table", label: "原生三线表" },
                                { value: "diagram", label: "流程 / 路线" },
                                { value: "chart", label: "定量图表" },
                                { value: "2d", label: "2D 结构" },
                                { value: "3d", label: "3D 构象" },
                              ]}
                              style={{ width: 108, height: 28, fontSize: 11 }}
                              align="right"
                            />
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
            {(loading || v6Busy || genStepIdx > 0) && (
              <div
                style={{
                  padding: "11px 14px",
                  borderRadius: 9,
                  background: "var(--paper-bg)",
                  border: `1px solid ${previewPrimary}66`,
                  display: "flex",
                  flexDirection: "column",
                  gap: 8,
                }}
              >
                <div className="mobile-2col-grid" style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 6 }}>
                  {[
                    { idx: 1, label: "① 解析文稿" },
                    { idx: 2, label: "② 规划版式" },
                    { idx: 3, label: "③ 渲染图表" },
                    { idx: 4, label: "④ 完成" },
                  ].map((st) => {
                    const activeStep = Math.max(1, genStepIdx);
                    const isDone = activeStep > st.idx || activeStep === 4;
                    const isCurr = activeStep === st.idx && activeStep < 4;
                    return (
                      <div
                        key={st.idx}
                        style={{
                          padding: "5px 6px",
                          borderRadius: 6,
                          fontSize: 11,
                          fontWeight: isCurr || isDone ? 700 : 500,
                          textAlign: "center",
                          background: isDone ? `${previewPrimary}18` : isCurr ? previewPrimary : "#FFFFFF",
                          color: isCurr ? "#FFFFFF" : isDone ? previewPrimary : "var(--ink-muted)",
                          border: `1px solid ${isCurr || isDone ? previewPrimary : "var(--rule-hairline)"}`,
                          transition: "all 180ms ease",
                        }}
                      >
                        {st.label}
                      </div>
                    );
                  })}
                </div>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", fontSize: 11, color: "var(--ink-secondary)" }}>
                  <span>{genMessage || v6Progress?.message || "正在处理..."}（30s 超时自动熔断）</span>
                  <span className="font-mono" style={{ fontWeight: 700, color: previewPrimary }}>
                    {v6Progress ? `${v6Progress.percent}%` : `${Math.min(100, Math.max(1, genStepIdx) * 25)}%`}
                  </span>
                </div>
              </div>
            )}
          </div>

          {/* Clean Footer with Trial Hint, Cancel & Generate */}
          <div
            style={{
              padding: "12px 20px",
              borderTop: "1px solid #E2E8F0",
              background: "#F8FAFC",
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              gap: 10,
              flexShrink: 0,
            }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
              <button
                type="button"
                className="studio-btn-ghost"
                disabled={outlining || loading || v6Busy}
                onClick={() => void handleGenerateOutline()}
                style={{ fontSize: 12.5, padding: "0 14px" }}
              >
                <Sparkles size={13} />
                {outlining ? "拆解中..." : showOutline ? "刷新大纲" : "生成大纲"}
              </button>
              {isUsingFreeTrial ? (
                <span style={{ fontSize: 11, color: "#15803D", fontWeight: 600 }}>
                  将消耗 1 次免费 AI 试跑（上限 6 页）
                </span>
              ) : (
                <span style={{ fontSize: 11, color: "#64748B" }}>
                  {aiActive && useAiEnhance ? "云端 AI 提炼模式" : "本地免费解析 · 不扣次数"}
                </span>
              )}
            </div>

            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              {(loading || v6Busy) && (
                <button
                  type="button"
                  className="studio-btn-ghost"
                  onClick={handleCancelGenerate}
                  style={{ fontSize: 12.5, padding: "0 13px", borderColor: "#CBD5E1" }}
                >
                  取消
                </button>
              )}
              <button
                type="submit"
                className="studio-btn-dark"
                disabled={loading || outlining || v6Busy}
                style={{ background: previewPrimary, borderColor: previewPrimary, padding: "8px 20px", fontSize: 13 }}
              >
                {loading || v6Busy ? "生成中..." : "直接生成"}
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>
  );
};
