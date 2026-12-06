import React, { useEffect, useRef, useState } from "react";
import { ChevronDown, ChevronRight, FileText, KeyRound, Layers, Lock, Plus, Sparkles, Trash2, Upload, X } from "lucide-react";
import { formatFriendlyError, summarizeOutlineFromFile } from "../api/client";
import type { WordOutlineResult } from "../api/client";
import { fetchGuestTrialStatus, planDeckV6Stream } from "../api/v6Client";
import type { V6PlanDonePayload } from "../api/v6Client";
import type { ParadigmId } from "../utils/draftStorage";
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
    badge: "答辩",
    desc: "雾岚深蓝 · 横排标尺导航",
    cover: "hero_band_bottom_bar",
    style: "defense_modular",
    palette: "custom_2E475D_7D96A8",
  },
  {
    id: "modular_defense",
    shortLabel: "02 菱徽极简白",
    name: "02 菱徽极简白",
    badge: "极简",
    desc: "暮紫灰岚 · 菱形节点导轨",
    cover: "floating_rounded_hero_card",
    style: "defense_modular",
    palette: "custom_5B4E6E_9E93B0",
  },
  {
    id: "executive_minimal",
    shortLabel: "03 倒梯形顶栏",
    name: "03 倒梯形顶栏",
    badge: "评审",
    desc: "檀棕绛灰 · 斜切徽章顶栏",
    cover: "top_bottom_bands_framed",
    style: "consulting_editorial",
    palette: "custom_7A4A48_B08A7E",
  },
  {
    id: "journal_2026_tabs",
    shortLabel: "04 胶囊页签",
    name: "04 胶囊页签",
    badge: "顶刊",
    desc: "苍松雾绿 · 悬浮胶囊页签",
    cover: "left_aligned_rounded_panel",
    style: "defense_modular",
    palette: "custom_3A5B56_7E9E97",
  },
  {
    id: "sidebar_arch_curve",
    shortLabel: "05 拱顶侧栏",
    name: "05 拱顶侧栏",
    badge: "侧栏",
    desc: "暖岩砂金 · 左侧拱顶目录",
    cover: "chevron_v_cut_banner",
    style: "defense_modular",
    palette: "custom_6E5B43_B49D7E",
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
  aiActive = false,
  activeParadigm,
  initialDiscipline = "auto",
  initialTemplatePack = "editorial_precision",
  initialPaletteId,
  initialText,
  initialFile,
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
  const [slideCount, setSlideCount] = useState<number>(12);

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [deckTitle, setDeckTitle] = useState<string>("");
  const [sourceText, setSourceText] = useState<string>("");

  const [author, setAuthor] = useState("汇报人");
  const [affiliation, setAffiliation] = useState("科研实验课题组");
  const [advisor, setAdvisor] = useState("");
  const [dateStr, setDateStr] = useState("2026 年 12 月");
  const [scenario, setScenario] = useState<ScenarioType>("defense");
  const [isProposal, setIsProposal] = useState<boolean>(false);
  const [includeDividers, setIncludeDividers] = useState<boolean>(true);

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
    if (initialDiscipline !== "auto") {
      const found = disciplines.find((d) => d.id === initialDiscipline);
      if (found) {
        if (!defaultProfile?.universityZh && !defaultProfile?.department) {
          setAffiliation(found.default_affiliation);
        }
        if (!initialPaletteId && !matchedPack && found.default_palette_id) setPaletteId(found.default_palette_id);
      }
    }
    if (defaultProfile) {
      const affStr = [defaultProfile.universityZh.trim(), defaultProfile.department.trim()]
        .filter(Boolean)
        .join(" · ");
      if (affStr) setAffiliation(affStr);
      if (defaultProfile.author.trim()) setAuthor(defaultProfile.author.trim());
      if (defaultProfile.advisor.trim()) setAdvisor(defaultProfile.advisor.trim());
      if (defaultProfile.dateStr.trim()) setDateStr(defaultProfile.dateStr.trim());
      if (defaultProfile.scenario) setScenario(defaultProfile.scenario);
    }
    if (initialText && initialText.trim()) {
      setSourceText(initialText);
    }
    if (initialFile) {
      setSelectedFile(initialFile);
    }
    if ((initialText && initialText.trim()) || initialFile) {
      onConsumeInitialDraft?.();
    }
  }, [open, initialDiscipline, initialTemplatePack, initialPaletteId, initialText, initialFile, onConsumeInitialDraft, defaultProfile, disciplines]);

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
    if (selectedFile) {
      if (!aiActive) {
        setOutlineErr("Word / PDF 长文自主策划需 AI 引擎支持，请先填写自有 API Key（免费）或激活 Pro 兑换码。");
        return;
      }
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
        setOutlineErr(formatFriendlyError(err));
      } finally {
        setOutlining(false);
      }
      return;
    }

    if (!aiActive && isRawLongProse) {
      setOutlineErr("长文自主拆解需 AI 引擎支持；免费模式可使用下方「手动编辑大纲卡片」直接套 5 套模板。");
    }

    const parsed = parseMarkdownToCards(sourceText);
    if (parsed.length > 0) {
      setEditableCards(parsed);
    } else {
      const fallbackCards: EditableOutlineCard[] = [
        { title: "研究背景与科学问题", takeaway: sourceText.trim().slice(0, 64) || deckTitle.trim() || "凝练领域核心痛点与研究空白", visualMode: "chart", extraLines: [] },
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

    const needsDocStream = Boolean(selectedFile || (isRawLongProse && !showOutline));
    const canUseFreeTrial = !aiActive && needsDocStream && trialRemaining > 0 && Boolean(onV6PlanReady);

    // Free engine lock on Word/PDF or unstructured long prose once 1-time free trial is exhausted
    if (!aiActive && needsDocStream && !canUseFreeTrial) {
      setOutlineErr("免费试跑额度已用完。请点击「自带 API」或「升级 Pro」解锁长文解析，也可先点「生成大纲」手动套模板。");
      return;
    }

    const ctrl = new AbortController();
    abortCtrlRef.current = ctrl;
    let timedOut = false;
    const timeoutId = window.setTimeout(() => {
      timedOut = true;
      ctrl.abort();
    }, 30000);

    // Run SSE stream for AI-active OR 1-time guest free trial (<= 6 slides)
    if ((aiActive || canUseFreeTrial) && !showOutline && onV6PlanReady && (selectedFile || isRawLongProse)) {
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
        await onPlanFile(fd, ctrl.signal);
        setGenStepIdx(4);
        return;
      }

      if (!sourceText.trim() && !deckTitle.trim() && editableCards.length === 0) {
        setOutlineErr("请填写汇报标题 / 大纲要点，或点击右上角「加载学科示例」。");
        setGenStepIdx(0);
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

      await onPlanText(
        {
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
                <div style={{ fontSize: 11, fontWeight: 700, color: "#475569", marginBottom: 4 }}>汇报场景</div>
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
                  <option value="defense">毕业答辩</option>
                  <option value="proposal">开题报告</option>
                  <option value="group_meeting">课题组会</option>
                  <option value="paper_reading">论文精读</option>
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
                    const nextPal = found ? found.palette : paletteId;
                    if (found) {
                      setCoverTemplate(found.cover);
                      setDesignStyle(found.style);
                      setPaletteId(found.palette);
                    }
                    onTemplateChoiceChanged?.(nextId, nextPal);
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
                <div style={{ fontSize: 11, fontWeight: 700, color: "var(--ink-secondary)", marginBottom: 4 }}>配色方案</div>
                <select
                  className="editorial-select"
                  value={paletteId}
                  onChange={(e) => {
                    const nextPal = e.target.value;
                    setPaletteId(nextPal);
                    onTemplateChoiceChanged?.(templatePackId, nextPal);
                  }}
                >
                  <optgroup label="主题配色">
                    {MORANDI_EDITORIAL_PRESETS.map((mp) => (
                      <option key={mp.id} value={mp.id}>
                        {mp.name}
                      </option>
                    ))}
                  </optgroup>
                  <optgroup label="顶刊配色">
                    {classicPalettes.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.name}
                      </option>
                    ))}
                  </optgroup>
                  {sciPalettes.length > 0 && (
                    <optgroup label="科研专题">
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

            {/* File Dropzone (AI-Locked When on Free Basic Engine) + Outline/Title Input */}
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1.25fr", gap: 12 }}>
              {!aiActive ? (
                <div
                  style={{
                    border: "1.5px dashed #CBD5E1",
                    borderRadius: 10,
                    background: "#F8FAFC",
                    padding: "13px 14px",
                    display: "flex",
                    flexDirection: "column",
                    justifyContent: "center",
                    gap: 8,
                    minHeight: 124,
                  }}
                >
                  <div style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 12, fontWeight: 700, color: "#0F172A" }}>
                    <Lock size={14} color={previewPrimary} />
                    <span>Word / PDF 导入需配置 AI</span>
                  </div>
                  <div style={{ fontSize: 11, color: "#64748B", lineHeight: 1.5 }}>
                    当前免费版支持右侧大纲成稿与图表绘制
                  </div>
                  <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                    <button
                      type="button"
                      className="studio-btn-ghost"
                      style={{ height: 28, fontSize: 11, padding: "0 10px" }}
                      onClick={() => {
                        onClose();
                        onOpenByok?.();
                      }}
                    >
                      <KeyRound size={11} /> 填写 API Key
                    </button>
                    <button
                      type="button"
                      className="studio-btn-dark"
                      style={{ height: 28, fontSize: 11, padding: "0 10px", background: previewPrimary }}
                      onClick={() => {
                        onClose();
                        onOpenPricing?.();
                      }}
                    >
                      Pro 兑换码
                    </button>
                  </div>
                  {onOpenCharts && (
                    <button
                      type="button"
                      onClick={() => {
                        onClose();
                        onOpenCharts();
                      }}
                      style={{ alignSelf: "flex-start", border: "none", background: "transparent", padding: 0, fontSize: 11, color: previewPrimary, cursor: "pointer", textDecoration: "underline" }}
                    >
                      或免费使用 24 种顶刊图表工坊 →
                    </button>
                  )}
                </div>
              ) : (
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
                      e.target.value = "";
                      if (f && f.size > MAX_DOC_BYTES) {
                        setOutlineErr("文件超过 20 MB 上限：文件较大，建议截取核心章节或直接上传关键页截图。");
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
                        {(selectedFile.size / 1024).toFixed(0)} KB · 点击替换文件（≤ 20 MB）
                      </div>
                    </>
                  ) : (
                    <>
                      <div style={{ fontSize: 12.5, fontWeight: 700, color: "#0F172A" }}>{SCENE_UPLOAD_HINT[v6Scene]}</div>
                      <div style={{ fontSize: 11, color: "#64748B", marginTop: 4 }}>支持 .docx / .pdf / .md / .txt（≤ 20 MB）</div>
                    </>
                  )}
                </div>
              )}

              <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                <input
                  className="editorial-input"
                  placeholder="汇报主标题（留空将自动提炼）"
                  value={deckTitle}
                  onChange={(e) => setDeckTitle(e.target.value)}
                />
                <textarea
                  className="editorial-textarea"
                  rows={3}
                  placeholder={
                    aiActive
                      ? "粘贴论文摘要、实验要点或杂乱草稿（已上传文稿可留空）"
                      : "免费模式可粘贴结构化大纲（如 ## 1. 背景），或点下方「生成大纲」可视化编辑"
                  }
                  value={sourceText}
                  onChange={(e) => setSourceText(e.target.value)}
                  style={{ resize: "vertical", minHeight: 78 }}
                />
              </div>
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
                  <label style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 11.5, color: "#475569" }}>
                    <span style={{ whiteSpace: "nowrap", fontWeight: 600 }}>汇报场次</span>
                    <select className="editorial-select" value={scenario} onChange={(e) => setScenario(e.target.value as ScenarioType)} style={{ flex: 1 }}>
                      <option value="defense">学位答辩</option>
                      <option value="midterm">中期考核</option>
                      <option value="group_meeting">组会汇报</option>
                      <option value="literature_review">文献综述</option>
                    </select>
                  </label>
                  <label style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 11.5, color: "#475569" }}>
                    <span style={{ whiteSpace: "nowrap", fontWeight: 600 }}>封面版式</span>
                    <select className="editorial-select" value={coverTemplate} onChange={(e) => setCoverTemplate(e.target.value as CoverTemplateId)} style={{ flex: 1 }}>
                      {COVER_TEMPLATE_OPTIONS.map((tpl) => (
                        <option key={tpl.id} value={tpl.id}>
                          {tpl.name}
                        </option>
                      ))}
                    </select>
                  </label>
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
                <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 6 }}>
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
              {!aiActive && trialRemaining > 0 && (
                <span style={{ fontSize: 11, color: "var(--audit-sage)", fontWeight: 600 }}>
                  免费试跑剩余 {trialRemaining} 次（≤6 页）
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
