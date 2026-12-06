import React, { useEffect, useRef, useState } from "react";
import {
  BarChart3,
  FileText,
  FolderOpen,
  LayoutGrid,
  Palette,
  RotateCcw,
  Scissors,
  Settings,
  Sparkles,
  Upload,
  X,
} from "lucide-react";
import {
  applyLiteraturePanel,
  applyPaletteToDeck,
  applyPaperFigureToSlide,
  buildDeckFromLiterature,
  buildPptx,
  checkAccessCode,
  fetchArchetypes,
  fetchDisciplines,
  fetchHealth,
  fetchPalettes,
  fetchShowcasePlates,
  fetchTemplateShowcaseGrid,
  formatFriendlyError,
  loadTemplateSkeleton,
  planDeck,
  planDeckFromFile,
  regenerateFigure,
  renderSlideLayersPreview,
  selectOrRefineFigure,
  syncWordToPptx,
  uploadCustomFigure,
} from "./api/client";
import {
  fetchV6Paradigms,
  fetchV6ParadigmShowcase,
  trackFunnelEvent,
} from "./api/v6Client";
import { AdminCodesPage } from "./components/AdminCodesPage";
import { LandingBeforeAfterStage } from "./components/LandingBeforeAfterStage";
import type { LandingSpecimenScene } from "./components/LandingBeforeAfterStage";
import { MobileLandingView } from "./components/MobileLandingView";
import { deriveUniversityMonogram } from "./utils/universitySearch";
import type { V6ParadigmInfo, V6ParadigmPlate, V6PlanDonePayload } from "./api/v6Client";
import {
  clearLatestDraft,
  downloadProjectFile,
  formatSavedClock,
  loadLatestDraft,
  markDraftExported,
  readProjectFile,
  saveDraftAuto,
} from "./utils/draftStorage";
import type { ParadigmId, StudioDraftPayload } from "./utils/draftStorage";
import { collectUniqueCitations, syncDeckReferenceSlide } from "./utils/citationFormatter";
import { recolorProcessedLogo } from "./utils/logoProcessor";
import {
  buildInstitutionBrandingPayload,
  DEFAULT_INSTITUTION_PROFILE,
  formatAffiliationDisplay,
  hasCustomLogo,
  loadInstitutionProfile,
  saveInstitutionProfile,
} from "./utils/profileStorage";
import type { InstitutionProfile } from "./utils/profileStorage";
import { UniversityBrandingModal } from "./components/UniversityBrandingModal";
import { V6PricingRedeemModal } from "./components/V6PricingRedeemModal";
import type { V6CollageApplyPayload, V6DataSyncPayload, V6WasherApplyPayload } from "./components/V6DataAndWasherTabs";
import {
  DISCIPLINE_SPECIMEN_PACK_MAP,
  formatPaletteLabel,
  resolvePaletteAccent,
} from "./types/deckSpec";
import type {
  ArchetypeId,
  ArchetypeInfo,
  AssetUrlBundle,
  AuditReport,
  CoverTemplateId,
  DeckSpec,
  DesignStyle,
  DisciplineId,
  DisciplineInfo,
  DisciplineOptionId,
  GeneratedPaperFigure,
  HealthInfo,
  LiteratureFigure,
  LiteraturePanel,
  MechModeInfo,
  OriginPresetInfo,
  PaletteInfo,
  ScenarioType,
  ShowcasePlate,
  SlideSpec,
  TemplatePackId,
} from "./types/deckSpec";
import { DeckOutlinePanel } from "./components/DeckOutlinePanel";
import { SlideCanvasPreview } from "./components/SlideCanvasPreview";
import { FigureWorkbench } from "./components/FigureWorkbench";
import { ImportModal } from "./components/ImportModal";
import { LiteratureSplitterModal } from "./components/LiteratureSplitterModal";
import { PaletteSelector } from "./components/PaletteSelector";
import { ExportPanel } from "./components/ExportPanel";
import { ModelSettingsModal } from "./components/ModelSettingsModal";
import { PaperFigureModal } from "./components/PaperFigureModal";
import { TemplateGalleryModal } from "./components/TemplateGalleryModal";
import { FALLBACK_DISCIPLINES } from "./data/disciplinesFallback";
import { isCloudAiActive, isHostedAiActive, loadAiConfig, saveAiConfig } from "./types/aiConfig";
import type { AiConfig } from "./types/aiConfig";

// Safely truncate titles without leaving unclosed Chinese/ASCII brackets (e.g. "示例（点击...")
function truncateBalancedTitle(raw: string, maxLen = 20): string {
  const clean = (raw || "未命名草稿").trim().replace(/\s+/g, " ");
  if (clean.length <= maxLen) return clean;
  let cut = clean.slice(0, maxLen).trim();
  // Drop trailing open bracket segment if bracket is not closed
  const lastOpenZh = cut.lastIndexOf("（");
  const lastCloseZh = cut.lastIndexOf("）");
  if (lastOpenZh > lastCloseZh) {
    cut = cut.slice(0, lastOpenZh).trim();
  }
  const lastOpenEn = cut.lastIndexOf("(");
  const lastCloseEn = cut.lastIndexOf(")");
  if (lastOpenEn > lastCloseEn) {
    cut = cut.slice(0, lastOpenEn).trim();
  }
  cut = cut.replace(/[·\-—:：,，、([{（【]+$/, "").trim();
  return `${cut || clean.slice(0, Math.min(12, clean.length))}…`;
}

const DEFAULT_PARADIGM_META: Array<{
  id: ParadigmId;
  name: string;
  short_name: string;
  monogram: string;
  default_palette_id: string;
  exclusive_component_label: string;
  legacy_discipline_id: DisciplineId;
}> = [
  { id: "cs_eng", name: "计算、AI 与工程", short_name: "计算 AI", monogram: "AI", default_palette_id: "custom_5B4E6E_9E93B0", exclusive_component_label: "原生架构图 + 消融对比表", legacy_discipline_id: "cs_engineering" },
  { id: "life_med", name: "生命科学与医学", short_name: "生医", monogram: "Bio", default_palette_id: "custom_3A5B56_7E9E97", exclusive_component_label: "荧光洗图保比例尺 + 分布图", legacy_discipline_id: "bio_life" },
  { id: "chem_mat", name: "化学、药学与材料", short_name: "化材", monogram: "Chem", default_palette_id: "custom_2E475D_7D96A8", exclusive_component_label: "反应式结构 + 条件筛选表", legacy_discipline_id: "chem_pharma" },
  { id: "econ_soc", name: "经管与社科", short_name: "经管社科", monogram: "Soc", default_palette_id: "custom_7A4A48_B08A7E", exclusive_component_label: "实证回归三线表 + 路径图", legacy_discipline_id: "social_econ" },
];

const SCENE_BEFORE_AFTER_COPY: Record<
  ParadigmId,
  {
    beforeTitle: string;
    beforeBadge: string;
    beforeLines: string[];
    afterTitle: string;
    afterKpiValue: string;
    afterKpiLabel: string;
    afterBullets: string[];
  }
> = {
  cs_eng: {
    beforeTitle: "组会草稿_最终版2.docx",
    beforeBadge: "fig_all_2x2.png（未拆分）",
    beforeLines: [
      "1. 我们试了稀疏跨模态注意力，在 6 个基准上 accuracy 从 81.2 涨到了 94.6...",
      "显存好像降了 48.2%（32K 上下文），延迟降低 56.8%，需要画消融柱状图",
      "基线 F1 79.5, +Sparse 85.1, +Cross-Modal 88.9, Full 92.8",
      "旧版稠密注意力数据不要放进去了",
    ],
    afterTitle: "稀疏跨模态门控使推理延迟降低 56.8%，精度达 94.6%",
    afterKpiValue: "94.6%",
    afterKpiLabel: "Accuracy (p < 0.001)",
    afterBullets: [
      "六大公开基准全面领先，较基线净增 +13.4%",
      "32K 长上下文显存峰值压缩 48.2%，支持单卡微调",
      "模块消融与误差线柱状图 100% 原生可编辑",
    ],
  },
  life_med: {
    beforeTitle: "scRNA_实验记录.txt",
    beforeBadge: "IF_merge_4panels.tif",
    beforeLines: [
      "小鼠队列 n=6，联用组 CD8+ T 细胞浸润明显增加（+128%，待算 ANOVA）",
      "共聚焦暗底荧光图比例尺 20um 千万别裁掉，要提亮对比度",
      "Ctrl 24.5±3.1, Low 46.8±3.6, High 69.4±2.9, Combo 84.6±2.4",
      "预实验离群样本待剔除",
    ],
    afterTitle: "联合干预显著逆转 CD8+ T 细胞耗竭表型（+128%）",
    afterKpiValue: "+128%",
    afterKpiLabel: "T 细胞浸润 (p < 0.001)",
    afterBullets: [
      "自动校验正态性与方差齐性，输出精确 P 值与字母标记",
      "暗底荧光洗图增强信号并严格保护比例尺",
      "雨云分布 + 原始散点一键导出 600 DPI 矢量",
    ],
  },
  chem_mat: {
    beforeTitle: "催化条件筛选笔记.docx",
    beforeBadge: "TEM_XPS_combo.png",
    beforeLines: [
      "CO2 电催化还原，双功能配体 L2 常压偶联收率 94.5%，选择性 >99%",
      "空白对照 4.2%，L1 64.2%，L2 81.6%，优化后 94.5%（需转三线表）",
      "DFT 决速步能垒从 1.42 eV 降到 0.68 eV，Fe3+ 价态可逆",
      "旧条件溶剂 DMF 废弃",
    ],
    afterTitle: "双功能配体 L2 催化常压偶联产率达 94.5%（选择性 >99%）",
    afterKpiValue: "94.5%",
    afterKpiLabel: "最优产率 (ee > 99%)",
    afterBullets: [
      "CO₂ / Fe³⁺ 化学式自动编译为 PPT 原生真上下标",
      "Excel 筛选表直贴生成顶刊三线表并高亮最优行",
      "反应动力学与能垒曲线 1:1 数据联动",
    ],
  },
  econ_soc: {
    beforeTitle: "DID_回归结果汇总.docx",
    beforeBadge: "event_study_2x2.png",
    beforeLines: [
      "2016-2025 年 1840 家上市公司面板，政策冲击使 TFP 净增 +8.6%***",
      "融资约束中介占比 46%，控制个体+年份固定效应，括号内为标准误",
      "t-3: 0.004(0.015), t-1: 0.002(0.013), t+1: 0.052**, t+3: 0.086***",
      "未缩尾样本回归仅作附录",
    ],
    afterTitle: "数字基建冲击使企业 TFP 净增 +8.6%（中介占比 46%）",
    afterKpiValue: "+8.6%",
    afterKpiLabel: "政策净效应 (***)",
    afterBullets: [
      "自动对齐星号显著性与括号标准误，无竖线三线表",
      "事前平行趋势检验 + 动态边际效应置信带直出",
      "页底文献角标自动去重汇总至参考文献页",
    ],
  },
};

export function App() {
  const [palettes, setPalettes] = useState<PaletteInfo[]>([]);
  const [archetypes, setArchetypes] = useState<ArchetypeInfo[]>([]);
  const [disciplines, setDisciplines] = useState<DisciplineInfo[]>(FALLBACK_DISCIPLINES);
  const [originPresets, setOriginPresets] = useState<OriginPresetInfo[]>([]);
  const [mechModes, setMechModes] = useState<MechModeInfo[]>([]);
  const [showcasePlates, setShowcasePlates] = useState<ShowcasePlate[]>([]);
  const [paradigms, setParadigms] = useState<V6ParadigmInfo[]>([]);
  const [paradigmPlates, setParadigmPlates] = useState<V6ParadigmPlate[]>([]);
  const [activeParadigm, setActiveParadigm] = useState<ParadigmId>("cs_eng");
  const [deckV6, setDeckV6] = useState<Record<string, unknown> | null>(null);
  const [savedDraft, setSavedDraft] = useState<StudioDraftPayload | null>(null);
  const [offlineDraftDismissed, setOfflineDraftDismissed] = useState(false);
  const [institutionProfile, setInstitutionProfile] = useState<InstitutionProfile>(DEFAULT_INSTITUTION_PROFILE);
  const [brandingOpen, setBrandingOpen] = useState(false);
  const [saveStatus, setSaveStatus] = useState<"idle" | "saving" | "saved">("idle");
  const [lastSavedAt, setLastSavedAt] = useState<number | null>(null);
  const [styleMenuOpen, setStyleMenuOpen] = useState(false);
  const [settingsDrawerOpen, setSettingsDrawerOpen] = useState(false);
  const [inspectorOpen, setInspectorOpen] = useState(false);
  const [inspectorReq, setInspectorReq] = useState<{ tab: "v6studio" | "style" | "params" | "replace"; seq: number } | null>(null);
  // Homepage C-position composite input state
  const [quickInputText, setQuickInputText] = useState("");
  const [quickInputFile, setQuickInputFile] = useState<File | null>(null);
  const [quickDragging, setQuickDragging] = useState(false);
  const [importInitialText, setImportInitialText] = useState<string>("");
  const [importInitialFile, setImportInitialFile] = useState<File | null>(null);
  const [splitterInitialFile, setSplitterInitialFile] = useState<File | null>(null);
  const quickFileInputRef = useRef<HTMLInputElement | null>(null);
  const styleMenuRef = useRef<HTMLDivElement | null>(null);
  const [pricingOpen, setPricingOpen] = useState(false);
  const [paperFigureTab, setPaperFigureTab] = useState<"v6studio" | "paper">("v6studio");
  const [paperFigureV6SubTab, setPaperFigureV6SubTab] = useState<"charts" | "washer" | "collage" | "export">("charts");
  const [washerPreloadRelPath, setWasherPreloadRelPath] = useState<string>("");
  const [onboardStep, setOnboardStep] = useState<number>(0); // 0 = off, 1..3 = active bubble
  const projectFileInputRef = useRef<HTMLInputElement | null>(null);
  const [healthInfo, setHealthInfo] = useState<HealthInfo | null>(null);
  const [activeLandingDisc, setActiveLandingDisc] = useState<DisciplineId>("cs_engineering");
  const [landingDiscipline, setLandingDiscipline] = useState<DisciplineOptionId>("auto");
  const [deck, setDeck] = useState<DeckSpec | null>(null);
  const [selectedSlideNo, setSelectedSlideNo] = useState<number>(1);
  const [previewUrls, setPreviewUrls] = useState<Record<string, string>>({});
  const [assetUrls, setAssetUrls] = useState<Record<string, AssetUrlBundle>>({});
  const [activeLayers, setActiveLayers] = useState<string[]>(["L1", "L2", "L3"]);

  const [importOpen, setImportOpen] = useState(false);
  const [splitterOpen, setSplitterOpen] = useState(false);
  const [paperFigureOpen, setPaperFigureOpen] = useState(false);
  const [templateGalleryOpen, setTemplateGalleryOpen] = useState(false);
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [exportOpen, setExportOpen] = useState(false);
  const [exportError, setExportError] = useState<string | null>(null);
  const [modelSettingsOpen, setModelSettingsOpen] = useState(false);
  const [modelSettingsInitTab, setModelSettingsInitTab] = useState<"local" | "byok" | "hosted" | undefined>(undefined);
  const [isMobileViewport, setIsMobileViewport] = useState<boolean>(() => {
    if (typeof window === "undefined") return false;
    return window.innerWidth < 768;
  });
  const isAdminRoute = typeof window !== "undefined" && window.location.pathname.replace(/\/+$/, "") === "/admin/codes";
  const [landingPaletteOverride, setLandingPaletteOverride] = useState<string | null>(null);
  const [selectedTemplatePackId, setSelectedTemplatePackId] = useState<TemplatePackId>(() => {
    try {
      const raw = window.localStorage.getItem("academic_studio_selected_template");
      if (
        raw &&
        ["editorial_precision", "modular_defense", "executive_minimal", "journal_2026_tabs", "sidebar_arch_curve"].includes(raw)
      ) {
        return raw as TemplatePackId;
      }
    } catch {
      // ignore
    }
    return "editorial_precision";
  });
  const [selectedPaletteId, setSelectedPaletteId] = useState<string>(() => {
    try {
      return window.localStorage.getItem("academic_studio_selected_palette") || "";
    } catch {
      return "";
    }
  });
  const persistTemplateChoice = (packId?: TemplatePackId | null, palId?: string | null) => {
    if (packId) {
      setSelectedTemplatePackId(packId);
      try {
        window.localStorage.setItem("academic_studio_selected_template", packId);
      } catch {
        // ignore
      }
    }
    if (palId && palId.trim()) {
      setSelectedPaletteId(palId.trim());
      try {
        window.localStorage.setItem("academic_studio_selected_palette", palId.trim());
      } catch {
        // ignore
      }
    }
  };
  const [aiConfig, setAiConfig] = useState<AiConfig>(() => loadAiConfig());
  const [hostedCredits, setHostedCredits] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);
  const [importBusy, setImportBusy] = useState(false);
  const [demoBusy, setDemoBusy] = useState(false);
  const [splitterBusy, setSplitterBusy] = useState(false);
  const [exportBusy, setExportBusy] = useState(false);
  const slidePreviewTimerRef = useRef<number | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [landingZoomOpen, setLandingZoomOpen] = useState<boolean>(false);

  useEffect(() => {
    if (!styleMenuOpen) return;
    const onDocDown = (ev: MouseEvent) => {
      if (styleMenuRef.current && !styleMenuRef.current.contains(ev.target as Node)) {
        setStyleMenuOpen(false);
      }
    };
    document.addEventListener("mousedown", onDocDown);
    return () => document.removeEventListener("mousedown", onDocDown);
  }, [styleMenuOpen]);

  useEffect(() => {
    if (!landingZoomOpen && !settingsDrawerOpen) return;
    const onKey = (ev: KeyboardEvent) => {
      if (ev.key === "Escape") {
        setLandingZoomOpen(false);
        setSettingsDrawerOpen(false);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [landingZoomOpen, settingsDrawerOpen]);

  const [buildResult, setBuildResult] = useState<{
    pptx_url: string;
    pptx_filename?: string;
    is_memory_blob?: boolean;
    deck_spec_url: string;
    preview_urls: string[];
    audit_report: AuditReport;
  } | null>(null);
  const lastBlobUrlRef = useRef<string | null>(null);
  const skipNextAutoSaveRef = useRef(false);
  const [syncedUrl, setSyncedUrl] = useState<string | null>(null);

  useEffect(() => {
    const onResize = () => setIsMobileViewport(window.innerWidth < 768);
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  }, []);

  useEffect(() => {
    if (isAdminRoute) return;
    trackFunnelEvent("home_visit");
    Promise.allSettled([
      fetchPalettes(),
      fetchArchetypes(),
      fetchDisciplines(),
      fetchShowcasePlates(),
      fetchHealth(),
      fetchV6Paradigms(),
      fetchV6ParadigmShowcase(),
      loadLatestDraft(),
      loadInstitutionProfile(),
    ]).then(([palsRes, archsRes, discRes, platesRes, healthRes, v6MetaRes, v6PlatesRes, draftRes, profileRes]) => {
      if (palsRes.status === "fulfilled") setPalettes(palsRes.value);
      if (archsRes.status === "fulfilled") setArchetypes(archsRes.value);
      if (discRes.status === "fulfilled") {
        if (discRes.value.disciplines?.length) setDisciplines(discRes.value.disciplines);
        setOriginPresets(discRes.value.origin_presets || []);
        setMechModes(discRes.value.mech_modes || []);
      }
      if (platesRes.status === "fulfilled") setShowcasePlates(platesRes.value);
      if (healthRes.status === "fulfilled") setHealthInfo(healthRes.value);
      if (v6MetaRes.status === "fulfilled" && v6MetaRes.value.paradigms?.length) {
        setParadigms(v6MetaRes.value.paradigms);
      }
      if (v6PlatesRes.status === "fulfilled" && v6PlatesRes.value.length) {
        setParadigmPlates(v6PlatesRes.value);
        // Preload all 4 paradigm showcase plates into browser memory for 0ms instant switching (no gray flash)
        v6PlatesRes.value.forEach((pl) => {
          if (pl.preview_url) {
            const img = new Image();
            img.src = pl.preview_url;
          }
        });
      }
      if (draftRes.status === "fulfilled" && draftRes.value && draftRes.value.unexported !== false) {
        setSavedDraft(draftRes.value);
      }
      if (profileRes.status === "fulfilled" && profileRes.value) {
        setInstitutionProfile(profileRes.value);
      }
      // Lazily warm universal template gallery cache in background so clicking "模板" is instant
      window.setTimeout(() => {
        void fetchTemplateShowcaseGrid("general").catch(() => {});
      }, 600);
    });
  }, [isAdminRoute]);

  // Revoke any previous client-side memory blob URL when unmounting
  useEffect(() => {
    return () => {
      if (lastBlobUrlRef.current) {
        URL.revokeObjectURL(lastBlobUrlRef.current);
      }
    };
  }, []);

  // Anti-loss debounced IndexedDB auto-save (`academic_studio_autosave`, 3s debounce) + beforeunload guard
  useEffect(() => {
    if (!deck) return;
    if (skipNextAutoSaveRef.current) {
      skipNextAutoSaveRef.current = false;
      return;
    }
    setSaveStatus("saving");
    const timer = window.setTimeout(() => {
      const payload: StudioDraftPayload = {
        schema_version: "6.4",
        savedAt: Date.now(),
        title: deck.meta.deck_title || "未命名学术汇报",
        slideCount: deck.slides.length,
        paradigm: activeParadigm,
        scene: deck.meta.scenario || "defense",
        deck,
        deckV6,
        selectedSlideNo,
        previewUrls,
        assetUrls,
        institutionProfile,
        unexported: true,
      };
      saveDraftAuto(payload).then(() => {
        setSavedDraft(payload);
        setLastSavedAt(payload.savedAt);
        setSaveStatus("saved");
      });
    }, 3000);
    return () => window.clearTimeout(timer);
  }, [deck, deckV6, selectedSlideNo, previewUrls, assetUrls, activeParadigm, institutionProfile]);

  useEffect(() => {
    if (!deck) return;
    const onBeforeUnload = (ev: BeforeUnloadEvent) => {
      ev.preventDefault();
      ev.returnValue = "";
    };
    window.addEventListener("beforeunload", onBeforeUnload);
    return () => window.removeEventListener("beforeunload", onBeforeUnload);
  }, [deck]);

  // Preload adjacent slide previews in workspace for instantaneous zero-flash flipping
  useEffect(() => {
    if (!deck) return;
    const neighbors = [selectedSlideNo - 1, selectedSlideNo + 1, selectedSlideNo + 2];
    for (const n of neighbors) {
      const url = previewUrls[`slide_${String(n).padStart(2, "0")}`];
      if (url) {
        const im = new Image();
        im.src = url;
      }
    }
  }, [deck, selectedSlideNo, previewUrls]);

  // First-time 3-step workspace onboarding bubbles
  useEffect(() => {
    if (!deck) return;
    try {
      if (!window.localStorage.getItem("academic_studio_v6_onboard_done")) {
        setOnboardStep(1);
      }
    } catch {
      // ignore
    }
  }, [deck]);

  useEffect(() => {
    if (aiConfig.provider === "hosted" && aiConfig.accessCode.trim()) {
      checkAccessCode(aiConfig.accessCode.trim())
        .then((res) => setHostedCredits(res.valid ? res.credits_left : 0))
        .catch(() => setHostedCredits(null));
    } else {
      setHostedCredits(null);
    }
  }, [aiConfig.provider, aiConfig.accessCode]);

  const appendCacheBust = (url: string | null | undefined, ts: number): string => {
    if (!url) return "";
    const sep = url.includes("?") ? "&" : "?";
    return `${url}${sep}t=${ts}`;
  };

  const bustAssetBundleMap = (
    map: Record<string, AssetUrlBundle>,
    ts: number,
  ): Record<string, AssetUrlBundle> => {
    const out: Record<string, AssetUrlBundle> = {};
    for (const [k, bundle] of Object.entries(map)) {
      out[k] = {
        ...bundle,
        png_url: bundle.png_url ? appendCacheBust(bundle.png_url, ts) : bundle.png_url,
        candidates: (bundle.candidates || []).map((c) => ({
          ...c,
          png_url: c.png_url ? appendCacheBust(c.png_url, ts) : c.png_url,
        })),
      };
    }
    return out;
  };

  const refreshSlidePreview = async (curDeck: DeckSpec, slideNo: number, layers: string[]) => {
    const res = await renderSlideLayersPreview(curDeck, slideNo, layers);
    const key = `slide_${String(slideNo).padStart(2, "0")}`;
    setPreviewUrls((prev) => ({ ...prev, [key]: appendCacheBust(res.preview_url, Date.now()) }));
  };

  const handlePlanText = async (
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
      cover_template?: CoverTemplateId;
      template_pack_id?: TemplatePackId;
      include_dividers?: boolean;
    },
    signal?: AbortSignal,
  ) => {
    setImportBusy(true);
    setErrorMsg(null);
    try {
      const res = await planDeck(payload, signal);
      setDeck(res.deck_spec);
      setPreviewUrls(res.artifact_urls);
      setAssetUrls(res.asset_urls);
      setSelectedSlideNo(res.deck_spec.slides[0]?.slide_no || 1);
      setImportOpen(false);
      setInspectorOpen(false);
      setOfflineDraftDismissed(true);
      setBuildResult(null);
      if (typeof res.billing?.credits_left === "number") {
        setHostedCredits(res.billing.credits_left);
      }
    } catch (err) {
      if (!(err instanceof DOMException && err.name === "AbortError")) {
        setErrorMsg(formatFriendlyError(err));
      }
      throw err;
    } finally {
      setImportBusy(false);
    }
  };

  const handleLoadDisciplineDemo = async (discId: DisciplineId, explicitPaletteId?: string) => {
    const cfg = DISCIPLINE_SPECIMEN_PACK_MAP[discId] || {
      packId: "editorial_precision" as TemplatePackId,
      paletteId: "custom_2E475D_7D96A8",
    };
    const chosenPalette = explicitPaletteId || landingPaletteOverride || cfg.paletteId;
    setDemoBusy(true);
    setErrorMsg(null);
    try {
      const res = await loadTemplateSkeleton(cfg.packId, chosenPalette, discId);
      handleSkeletonLoaded(res);
    } catch (err) {
      setErrorMsg(formatFriendlyError(err));
    } finally {
      setDemoBusy(false);
    }
  };

  const handlePlanFile = async (fd: FormData, signal?: AbortSignal) => {
    setImportBusy(true);
    setErrorMsg(null);
    try {
      const res = await planDeckFromFile(fd, signal);
      setDeck(res.deck_spec);
      setPreviewUrls(res.artifact_urls);
      setAssetUrls(res.asset_urls);
      setSelectedSlideNo(res.deck_spec.slides.find((s) => s.slide_type === "content")?.slide_no || 1);
      setImportOpen(false);
      setInspectorOpen(false);
      setOfflineDraftDismissed(true);
      setBuildResult(null);
      if (typeof res.billing?.credits_left === "number") {
        setHostedCredits(res.billing.credits_left);
      }
    } catch (err) {
      if (!(err instanceof DOMException && err.name === "AbortError")) {
        setErrorMsg(formatFriendlyError(err));
      }
      throw err;
    } finally {
      setImportBusy(false);
    }
  };

  const currentSlide: SlideSpec | undefined = deck?.slides.find((s) => s.slide_no === selectedSlideNo) || deck?.slides[0];

  const handleToggleLayer = async (layer: string) => {
    if (!deck || !currentSlide) return;
    const next = activeLayers.includes(layer)
      ? activeLayers.filter((l) => l !== layer)
      : [...activeLayers, layer];
    const safeNext = next.length > 0 ? next : ["L1"];
    setActiveLayers(safeNext);
    await refreshSlidePreview(deck, currentSlide.slide_no, safeNext);
  };

  const handleUpdateSlide = (updatedSlide: SlideSpec) => {
    if (!deck) return;
    const rawNext: DeckSpec = {
      ...deck,
      slides: deck.slides.map((s) => (s.slide_no === updatedSlide.slide_no ? updatedSlide : s)),
    };
    const { deck: syncedDeck, refSlideNo } = syncDeckReferenceSlide(rawNext);
    setDeck(syncedDeck);
    if (slidePreviewTimerRef.current !== null) {
      window.clearTimeout(slidePreviewTimerRef.current);
    }
    slidePreviewTimerRef.current = window.setTimeout(() => {
      void refreshSlidePreview(syncedDeck, updatedSlide.slide_no, activeLayers);
      if (refSlideNo && refSlideNo !== updatedSlide.slide_no) {
        void refreshSlidePreview(syncedDeck, refSlideNo, activeLayers);
      }
    }, 180);
  };

  const handleUpdateCoverMeta = (patch: { deck_title?: string; deck_subtitle?: string }) => {
    if (!deck) return;
    const nextDeck: DeckSpec = {
      ...deck,
      meta: {
        ...deck.meta,
        ...(patch.deck_title !== undefined ? { deck_title: patch.deck_title } : {}),
        ...(patch.deck_subtitle !== undefined ? { deck_subtitle: patch.deck_subtitle } : {}),
      },
      slides: deck.slides.map((s) =>
        s.slide_type === "cover"
          ? {
              ...s,
              ...(patch.deck_title !== undefined ? { title: patch.deck_title } : {}),
              ...(patch.deck_subtitle !== undefined ? { takeaway: patch.deck_subtitle } : {}),
            }
          : s,
      ),
    };
    setDeck(nextDeck);
    const coverNo = nextDeck.slides.find((s) => s.slide_type === "cover")?.slide_no || 1;
    if (slidePreviewTimerRef.current !== null) {
      window.clearTimeout(slidePreviewTimerRef.current);
    }
    slidePreviewTimerRef.current = window.setTimeout(() => {
      void refreshSlidePreview(nextDeck, coverNo, activeLayers);
    }, 180);
  };

  const handleOpenInspector = (tab: "v6studio" | "style" | "params" | "replace" = "v6studio") => {
    setInspectorOpen(true);
    setInspectorReq((prev) => ({ tab, seq: (prev?.seq || 0) + 1 }));
  };

  const handleQuickDroppedFile = (file: File) => {
    const nameLower = file.name.toLowerCase();
    if (/\.(png|jpe?g|webp|bmp|tiff?)$/i.test(nameLower)) {
      setSplitterInitialFile(file);
      setSplitterOpen(true);
      return;
    }
    if (/\.(astudio\.json|json)$/i.test(nameLower)) {
      void handleOpenProjectFile(file);
      return;
    }
    setQuickInputFile(file);
    setErrorMsg(null);
  };

  // Zero-config 1-click direct generation from homepage composite box
  const handleQuickDirectGenerate = async () => {
    const trimmed = quickInputText.trim();
    if (!trimmed && !quickInputFile) {
      trackFunnelEvent("open_studio_or_import");
      setLandingDiscipline(activeLandingDisc);
      setImportOpen(true);
      return;
    }
    trackFunnelEvent("open_studio_or_import");
    const defaultPack: TemplatePackId = selectedTemplatePackId || "editorial_precision";
    const defaultPal = selectedPaletteId || landingPaletteId || "custom_2E475D_7D96A8";
    const aff = formatAffiliationDisplay(institutionProfile) || "科研实验课题组";
    const authorName = institutionProfile.author.trim() || "汇报人";
    try {
      if (quickInputFile) {
        const fd = new FormData();
        fd.append("file", quickInputFile);
        fd.append("author", authorName);
        fd.append("affiliation", aff);
        if (institutionProfile.advisor.trim()) fd.append("advisor", institutionProfile.advisor.trim());
        if (institutionProfile.dateStr.trim()) fd.append("date_str", institutionProfile.dateStr.trim());
        fd.append("scenario", institutionProfile.scenario || "defense");
        fd.append("target_slide_count", "10");
        fd.append("palette_id", defaultPal);
        fd.append("discipline", activeLandingDisc);
        fd.append("template_pack_id", defaultPack);
        fd.append("design_style", "defense_modular");
        fd.append("include_dividers", "true");
        await handlePlanFile(fd);
        setQuickInputFile(null);
      } else {
        const firstLine = trimmed.split(/\r?\n/).find((l) => l.trim()) || "";
        const inferredTitle = firstLine.replace(/^#+\s*/, "").trim().slice(0, 32) || "学术研究工作汇报";
        await handlePlanText({
          source_text: trimmed,
          deck_title: inferredTitle,
          author: authorName,
          affiliation: aff,
          advisor: institutionProfile.advisor.trim() || undefined,
          date_str: institutionProfile.dateStr.trim() || undefined,
          scenario: institutionProfile.scenario || "defense",
          target_slide_count: 10,
          palette_id: defaultPal,
          discipline: activeLandingDisc,
          is_proposal: false,
          design_style: "defense_modular",
          template_pack_id: defaultPack,
          include_dividers: true,
        });
        setQuickInputText("");
      }
    } catch {
      // Friendly error banner already set by handlePlanText / handlePlanFile
    }
  };

  const handleAddReferenceSlide = async () => {
    if (!deck) return;
    const cits = collectUniqueCitations(deck);
    const insertAt = Math.max(1, deck.slides.length - 1);
    const refSlide: SlideSpec = {
      slide_no: insertAt + 1,
      slide_type: "content",
      layout_id: "three_line_table",
      header_variant: deck.slides.find((s) => s.slide_type === "content")?.header_variant || "nav_tabs",
      section_name: "参考文献",
      eyebrow: "REFERENCES",
      title: "参考文献",
      takeaway: `共汇总本汇报引用文献 ${cits.length} 篇（自动去重同步）`,
      figure_spec: null,
      kpis: [],
      insights: cits.slice(0, 12).map((c, idx) => ({
        index: String(idx + 1).padStart(2, "0"),
        heading: `[${idx + 1}]`,
        body: c,
      })),
      table_data: {
        headers: ["编号", "引用文献"],
        rows: cits.slice(0, 16).map((c, idx) => [`[${idx + 1}]`, c]),
        caption: "自动汇总自各页页底引文角标",
      },
      toc_items: [],
      footer_left: deck.meta.deck_title,
      speaker_notes: "",
    };
    const merged = [
      ...deck.slides.slice(0, insertAt),
      refSlide,
      ...deck.slides.slice(insertAt),
    ].map((s, idx) => ({ ...s, slide_no: idx + 1 }));
    const nextDeck: DeckSpec = {
      ...deck,
      meta: { ...deck.meta, target_slide_count: merged.length },
      slides: merged,
    };
    setDeck(nextDeck);
    const newNo = insertAt + 1;
    setSelectedSlideNo(newNo);
    await refreshSlidePreview(nextDeck, newNo, activeLayers);
  };

  const handleUpdateFonts = async (ea: string, latin: string) => {
    if (!deck || !currentSlide) return;
    const nextDeck: DeckSpec = {
      ...deck,
      locked_standards: {
        ...deck.locked_standards,
        fonts: { ea, latin },
      },
    };
    setDeck(nextDeck);
    await refreshSlidePreview(nextDeck, currentSlide.slide_no, activeLayers);
  };

  const handleUpdateCoverTemplate = async (cover_template: CoverTemplateId) => {
    if (!deck || !currentSlide) return;
    const nextDeck: DeckSpec = {
      ...deck,
      meta: {
        ...deck.meta,
        cover_template,
      },
    };
    setDeck(nextDeck);
    const targets = nextDeck.slides.filter(
      (s) => s.slide_type === "cover" || s.slide_type === "closing" || s.slide_no === currentSlide.slide_no,
    );
    await Promise.all(
      targets.map((s) => refreshSlidePreview(nextDeck, s.slide_no, activeLayers)),
    );
  };

  const handleAddContentSlide = async () => {
    if (!deck) return;
    const newNo = deck.slides.length + 1;
    const template = deck.slides.find((s) => s.slide_type === "content");
    const newSlide: SlideSpec = {
      slide_no: newNo,
      slide_type: "content",
      layout_id: "lit_overview_dual_card",
      section_name: `新增科学主题 ${newNo}`,
      eyebrow: `SECTION ${String(newNo).padStart(2, "0")} · NEW INSIGHT`,
      title: `新增科学分析页面 #${newNo}`,
      takeaway: "在此补充单句核心科学结论（≥14pt，简明精准）。",
      figure_spec: template?.figure_spec ? JSON.parse(JSON.stringify(template.figure_spec)) : null,
      kpis: [],
      insights: [{ index: "01", heading: "核心结论", body: "在此输入简明论据。", highlight: "简明论据" }],
      toc_items: [],
      footer_left: deck.meta.deck_title,
      speaker_notes: "",
    };
    const nextDeck: DeckSpec = {
      ...deck,
      meta: { ...deck.meta, target_slide_count: deck.slides.length + 1 },
      slides: [...deck.slides, newSlide],
    };
    setDeck(nextDeck);
    setSelectedSlideNo(newNo);
    await refreshSlidePreview(nextDeck, newNo, activeLayers);
  };

  const handleAddDividerSlide = async () => {
    if (!deck) return;
    const partCount = deck.slides.filter((s) => s.slide_type === "part_divider").length + 1;
    const insertAt = Math.max(1, deck.slides.length - 1);
    const dividerSlide: SlideSpec = {
      slide_no: insertAt + 1,
      slide_type: "part_divider",
      layout_id: "part_divider",
      section_name: `第${partCount}部分 章节过渡`,
      eyebrow: `PART 0${partCount}`,
      title: `研究进展第 ${partCount} 部分`,
      takeaway: "核心研究思路 · 关键实验结果 · 机理深入解析",
      figure_spec: null,
      kpis: [],
      insights: [],
      toc_items: [],
      footer_left: deck.meta.deck_title,
      speaker_notes: `过渡至第 ${partCount} 部分。`,
    };
    const merged = [
      ...deck.slides.slice(0, insertAt),
      dividerSlide,
      ...deck.slides.slice(insertAt),
    ].map((s, idx) => ({ ...s, slide_no: idx + 1 }));
    const nextDeck: DeckSpec = {
      ...deck,
      meta: { ...deck.meta, target_slide_count: merged.length },
      slides: merged,
    };
    setDeck(nextDeck);
    const addedNo = insertAt + 1;
    setSelectedSlideNo(addedNo);
    await refreshSlidePreview(nextDeck, addedNo, activeLayers);
  };

  const handleDeleteSlide = (slideNo: number) => {
    if (!deck || deck.slides.length <= 3) return;
    const filtered = deck.slides
      .filter((s) => s.slide_no !== slideNo)
      .map((s, idx) => ({ ...s, slide_no: idx + 1 }));
    setDeck({ ...deck, meta: { ...deck.meta, target_slide_count: filtered.length }, slides: filtered });
    setSelectedSlideNo(filtered[0].slide_no);
  };

  const handleRegenerateFigure = async () => {
    if (!deck || !currentSlide?.figure_spec) return;
    setBusy(true);
    try {
      const res = await regenerateFigure({
        deck_id: deck.meta.deck_id,
        slide_no: currentSlide.slide_no,
        palette_id: deck.meta.palette_id,
        scenario: deck.meta.scenario,
        is_proposal: deck.meta.is_proposal,
        figure_spec: currentSlide.figure_spec,
        best_of_n: 2,
      });
      const updatedSlide = { ...currentSlide, figure_spec: res.figure_spec };
      const nextDeck = { ...deck, slides: deck.slides.map((s) => (s.slide_no === updatedSlide.slide_no ? updatedSlide : s)) };
      setDeck(nextDeck);
      setAssetUrls((prev) => ({ ...prev, ...bustAssetBundleMap(res.asset_urls, Date.now()) }));
      await refreshSlidePreview(nextDeck, updatedSlide.slide_no, activeLayers);
    } catch (err) {
      setErrorMsg(String(err));
    } finally {
      setBusy(false);
    }
  };

  const handleRefineOrSwitch = async (params: {
    asset_id?: string;
    selected_candidate_idx?: number;
    refinement_instruction?: string;
    archetype_override?: ArchetypeId;
    smiles_override?: string;
    fixed_bond_length_px?: number;
    origin_preset?: string;
    render_mode?: string;
    mech_mode_override?: string;
    chem_style_override?: string;
    style_3d_override?: string;
    rotation_deg_override?: number[];
    show_nonpolar_h_override?: boolean;
    plot_data_override?: Record<string, unknown>;
    mech_data_override?: Record<string, unknown>;
  }) => {
    if (!deck || !currentSlide?.figure_spec) return;
    setBusy(true);
    try {
      const res = await selectOrRefineFigure({
        deck_id: deck.meta.deck_id,
        slide_no: currentSlide.slide_no,
        palette_id: deck.meta.palette_id,
        figure_spec: currentSlide.figure_spec,
        ...params,
      });
      const updatedSlide = { ...currentSlide, figure_spec: res.figure_spec };
      const nextDeck = { ...deck, slides: deck.slides.map((s) => (s.slide_no === updatedSlide.slide_no ? updatedSlide : s)) };
      setDeck(nextDeck);
      setAssetUrls((prev) => ({ ...prev, ...bustAssetBundleMap(res.asset_urls, Date.now()) }));
      await refreshSlidePreview(nextDeck, updatedSlide.slide_no, activeLayers);
    } catch (err) {
      setErrorMsg(String(err));
    } finally {
      setBusy(false);
    }
  };

  const handleUploadReplacement = async (file: File, assetId: string) => {
    if (!deck || !currentSlide?.figure_spec) return;
    setBusy(true);
    try {
      const res = await uploadCustomFigure(file, deck.meta.deck_id, currentSlide.slide_no, assetId);
      const updatedAssets = currentSlide.figure_spec.assets.map((a) =>
        a.asset_id === assetId
          ? { ...a, engine: "uploaded_image" as const, png_path: String(res.asset.png_path || "") }
          : a,
      );
      const updatedSlide = { ...currentSlide, figure_spec: { ...currentSlide.figure_spec, assets: updatedAssets } };
      const nextDeck = { ...deck, slides: deck.slides.map((s) => (s.slide_no === updatedSlide.slide_no ? updatedSlide : s)) };
      setDeck(nextDeck);
      setAssetUrls((prev) => ({ ...prev, [assetId]: { png_url: appendCacheBust(res.png_url, Date.now()) } }));
      await refreshSlidePreview(nextDeck, updatedSlide.slide_no, activeLayers);
    } catch (err) {
      setErrorMsg(String(err));
    } finally {
      setBusy(false);
    }
  };

  const handleApplyPalette = async (paletteId: string) => {
    if (!deck) return;
    setBusy(true);
    try {
      const res = await applyPaletteToDeck(deck, paletteId, true);
      const ts = Date.now();
      const bustedPreviews: Record<string, string> = {};
      for (const [k, u] of Object.entries(res.artifact_urls || {})) {
        bustedPreviews[k] = appendCacheBust(u, ts);
      }
      setDeck(res.deck_spec);
      setPreviewUrls(bustedPreviews);
      setAssetUrls(bustAssetBundleMap(res.asset_urls || {}, ts));
      persistTemplateChoice(res.deck_spec.meta.template_pack_id, res.deck_spec.meta.palette_id);
      setPaletteOpen(false);
    } catch (err) {
      setErrorMsg(String(err));
    } finally {
      setBusy(false);
    }
  };

  const mergeProfileIntoDeckMeta = (baseDeck: DeckSpec, prof: InstitutionProfile, explicitSave = false): DeckSpec => {
    const aff = formatAffiliationDisplay(prof);
    const nextMeta = { ...baseDeck.meta };
    if (explicitSave || prof.universityZh.trim()) nextMeta.university_zh = prof.universityZh.trim();
    if (explicitSave || prof.universityEn.trim()) nextMeta.university_en = prof.universityEn.trim();
    if (explicitSave || prof.department.trim()) nextMeta.department = prof.department.trim();
    if (aff) nextMeta.affiliation = aff;
    if (prof.author.trim()) nextMeta.author = prof.author.trim();
    if (prof.advisor.trim()) nextMeta.advisor = prof.advisor.trim();
    if (prof.dateStr.trim()) nextMeta.date_str = prof.dateStr.trim();
    if (explicitSave && prof.scenario) nextMeta.scenario = prof.scenario;
    const derivedMono = deriveUniversityMonogram(prof.universityZh, prof.universityEn);
    if (derivedMono) {
      nextMeta.monogram = derivedMono;
    }
    return { ...baseDeck, meta: nextMeta };
  };

  const handleSaveInstitutionProfile = async (
    nextProfile: InstitutionProfile,
    paletteAction?: { type: "apply"; paletteId: string } | { type: "restore"; paletteId: string } | null,
    fontsOverride?: { ea: string; latin: string } | null,
  ) => {
    await saveInstitutionProfile(nextProfile);
    setInstitutionProfile(nextProfile);
    setBuildResult(null);

    if (!deck) {
      if (paletteAction) {
        setLandingPaletteOverride(paletteAction.paletteId);
        persistTemplateChoice(undefined, paletteAction.paletteId);
      }
      return;
    }

    let updatedDeck = mergeProfileIntoDeckMeta(deck, nextProfile, true);
    if (fontsOverride?.ea && fontsOverride?.latin) {
      updatedDeck = {
        ...updatedDeck,
        locked_standards: {
          ...updatedDeck.locked_standards,
          fonts: { ea: fontsOverride.ea, latin: fontsOverride.latin },
        },
      };
    }
    setBusy(true);
    setErrorMsg(null);
    try {
      if (paletteAction) {
        const res = await applyPaletteToDeck(updatedDeck, paletteAction.paletteId, true);
        const ts = Date.now();
        const bustedPreviews: Record<string, string> = {};
        for (const [k, u] of Object.entries(res.artifact_urls || {})) {
          bustedPreviews[k] = appendCacheBust(u, ts);
        }
        setDeck(res.deck_spec);
        setPreviewUrls(bustedPreviews);
        setAssetUrls(bustAssetBundleMap(res.asset_urls || {}, ts));
        persistTemplateChoice(res.deck_spec.meta.template_pack_id, res.deck_spec.meta.palette_id);
      } else {
        setDeck(updatedDeck);
        const targetSlideNos = new Set<number>([selectedSlideNo]);
        for (const sl of updatedDeck.slides) {
          if (sl.slide_type === "cover" || sl.slide_type === "closing" || sl.slide_type === "toc" || sl.slide_type === "part_divider") {
            targetSlideNos.add(sl.slide_no);
          }
        }
        await Promise.allSettled(
          Array.from(targetSlideNos).map((sno) => refreshSlidePreview(updatedDeck, sno, activeLayers)),
        );
      }
    } catch (err) {
      setErrorMsg(formatFriendlyError(err));
    } finally {
      setBusy(false);
    }
  };

  const handleSkeletonLoaded = (res: {
    deck_spec: DeckSpec;
    artifact_urls: Record<string, string>;
    asset_urls: Record<string, AssetUrlBundle>;
  }) => {
    const ts = Date.now();
    const bustedPreviews: Record<string, string> = {};
    for (const [k, u] of Object.entries(res.artifact_urls || {})) {
      bustedPreviews[k] = appendCacheBust(u, ts);
    }
    const hydrated = mergeProfileIntoDeckMeta(res.deck_spec, institutionProfile, false);
    const metaChanged =
      hydrated.meta.affiliation !== res.deck_spec.meta.affiliation ||
      hydrated.meta.author !== res.deck_spec.meta.author ||
      hydrated.meta.advisor !== res.deck_spec.meta.advisor ||
      hydrated.meta.university_en !== res.deck_spec.meta.university_en ||
      hydrated.meta.monogram !== res.deck_spec.meta.monogram;
    setDeck(hydrated);
    setPreviewUrls(bustedPreviews);
    setAssetUrls(bustAssetBundleMap(res.asset_urls || {}, ts));
    persistTemplateChoice(hydrated.meta.template_pack_id, hydrated.meta.palette_id);
    setSelectedSlideNo(hydrated.slides[0]?.slide_no || 1);
    setInspectorOpen(false);
    setOfflineDraftDismissed(true);
    setBuildResult(null);
    if (metaChanged) {
      void refreshSlidePreview(hydrated, hydrated.slides[0]?.slide_no || 1, activeLayers);
      const closingSl = hydrated.slides.find((s) => s.slide_type === "closing");
      if (closingSl) void refreshSlidePreview(hydrated, closingSl.slide_no, activeLayers);
    }
  };

  const handlePackApplied = (res: {
    deck_spec: DeckSpec;
    artifact_urls: Record<string, string>;
    asset_urls: Record<string, AssetUrlBundle>;
  }) => {
    const ts = Date.now();
    const bustedPreviews: Record<string, string> = {};
    for (const [k, u] of Object.entries(res.artifact_urls || {})) {
      bustedPreviews[k] = appendCacheBust(u, ts);
    }
    setDeck(res.deck_spec);
    setPreviewUrls(bustedPreviews);
    setAssetUrls(bustAssetBundleMap(res.asset_urls || {}, ts));
    persistTemplateChoice(res.deck_spec.meta.template_pack_id, res.deck_spec.meta.palette_id);
    setBuildResult(null);
  };

  const handleBuildPptx = async (runQaLoop = false) => {
    if (!deck) return;
    setExportBusy(true);
    setExportError(null);
    try {
      const brandingPayload = buildInstitutionBrandingPayload(institutionProfile);
      const res = await buildPptx(deck, runQaLoop, 45000, brandingPayload);
      if (lastBlobUrlRef.current && lastBlobUrlRef.current !== res.pptx_url) {
        URL.revokeObjectURL(lastBlobUrlRef.current);
      }
      lastBlobUrlRef.current = res.is_memory_blob ? res.pptx_url : null;
      setBuildResult(res);
    } catch (err) {
      const msg = formatFriendlyError(err);
      setExportError(msg);
      setErrorMsg(msg);
    } finally {
      setExportBusy(false);
    }
  };

  const handleSyncWord = async (file: File) => {
    if (!deck) return;
    setExportBusy(true);
    setExportError(null);
    try {
      const brandingPayload = buildInstitutionBrandingPayload(institutionProfile);
      const res = await syncWordToPptx(file, deck.meta.deck_id, {
        deckSpec: deck,
        institutionBranding: brandingPayload as unknown as Record<string, unknown> | null,
      });
      setSyncedUrl(res.synced_pptx_url);
    } catch (err) {
      const msg = formatFriendlyError(err);
      setExportError(msg);
      setErrorMsg(msg);
    } finally {
      setExportBusy(false);
    }
  };

  const handleInsertSplitPanel = async (panel: LiteraturePanel, fig: LiteratureFigure) => {
    if (!deck || !currentSlide?.figure_spec) return;
    const primaryAsset = currentSlide.figure_spec.assets[0];
    if (!primaryAsset) return;
    setBusy(true);
    try {
      const res = await applyLiteraturePanel({
        deck_id: deck.meta.deck_id,
        slide_no: currentSlide.slide_no,
        asset_id: primaryAsset.asset_id,
        panel_rel_path: panel.rel_path,
        label: `${panel.panel_tag} (${panel.label})`,
        sublabel: fig.caption.slice(0, 36),
      });
      const updatedAssets = currentSlide.figure_spec.assets.map((a) =>
        a.asset_id === primaryAsset.asset_id
          ? {
              ...a,
              engine: "uploaded_image" as const,
              png_path: String(res.asset.png_path || ""),
              label: `${panel.panel_tag} (${panel.label})`,
            }
          : a,
      );
      const updatedSlide = { ...currentSlide, figure_spec: { ...currentSlide.figure_spec, assets: updatedAssets } };
      const nextDeck = { ...deck, slides: deck.slides.map((s) => (s.slide_no === updatedSlide.slide_no ? updatedSlide : s)) };
      setDeck(nextDeck);
      setAssetUrls((prev) => ({
        ...prev,
        [primaryAsset.asset_id]: { png_url: appendCacheBust(res.png_url, Date.now()) },
      }));
      setSplitterOpen(false);
      await refreshSlidePreview(nextDeck, updatedSlide.slide_no, activeLayers);
    } catch (err) {
      setErrorMsg(String(err));
    } finally {
      setBusy(false);
    }
  };

  const handleInsertPaperFigure = async (fig: GeneratedPaperFigure) => {
    if (!deck || !currentSlide?.figure_spec) return;
    const primaryAsset = currentSlide.figure_spec.assets[0];
    if (!primaryAsset) return;
    setBusy(true);
    setErrorMsg(null);
    try {
      const res = await applyPaperFigureToSlide({
        deck_id: deck.meta.deck_id,
        slide_no: currentSlide.slide_no,
        asset_id: primaryAsset.asset_id,
        figure_rel_path: fig.rel_path,
        label: fig.title,
        sublabel: fig.caption.slice(0, 36),
      });
      const updatedAssets = currentSlide.figure_spec.assets.map((a) =>
        a.asset_id === primaryAsset.asset_id
          ? {
              ...a,
              engine: "uploaded_image" as const,
              png_path: String(res.asset.png_path || ""),
              label: fig.title,
              sublabel: fig.caption.slice(0, 36),
            }
          : a,
      );
      const updatedSlide = { ...currentSlide, figure_spec: { ...currentSlide.figure_spec, assets: updatedAssets } };
      const nextDeck = { ...deck, slides: deck.slides.map((s) => (s.slide_no === updatedSlide.slide_no ? updatedSlide : s)) };
      setDeck(nextDeck);
      setAssetUrls((prev) => ({
        ...prev,
        [primaryAsset.asset_id]: { png_url: appendCacheBust(res.png_url, Date.now()) },
      }));
      setPaperFigureOpen(false);
      await refreshSlidePreview(nextDeck, updatedSlide.slide_no, activeLayers);
    } catch (err) {
      setErrorMsg(String(err));
    } finally {
      setBusy(false);
    }
  };

  const handleApplyV6ChartToSlide = async (payload: V6DataSyncPayload) => {
    if (!deck || !currentSlide?.figure_spec) return;
    const primaryAsset = currentSlide.figure_spec.assets[0];
    if (!primaryAsset) return;
    setBusy(true);
    setErrorMsg(null);
    try {
      const bm = payload.stats.bound_metrics || {};
      const res = await applyPaperFigureToSlide({
        deck_id: deck.meta.deck_id,
        slide_no: currentSlide.slide_no,
        asset_id: primaryAsset.asset_id,
        figure_rel_path: payload.pngRelPath,
        label: payload.chartType,
        sublabel: payload.stats.summary_text.slice(0, 40),
      });
      const updatedAssets = currentSlide.figure_spec.assets.map((a) =>
        a.asset_id === primaryAsset.asset_id
          ? { ...a, engine: "uploaded_image" as const, png_path: String(res.asset.png_path || ""), label: payload.chartType, preset: payload.chartType }
          : a,
      );
      const nextKpis =
        bm.gain_pct && bm.p_label
          ? [{ value: bm.gain_pct, label: `${bm.best_group || "最优组"} (${bm.p_label} ${bm.stars || ""})`, color_token: "s1" }]
          : currentSlide.kpis;
      const updatedSlide: SlideSpec = {
        ...currentSlide,
        kpis: nextKpis,
        table_data: { headers: payload.headers, rows: payload.rows, caption: payload.stats.summary_text },
        takeaway: payload.stats.summary_text || currentSlide.takeaway,
        speaker_notes: `${payload.stats.summary_text}\n\n${currentSlide.speaker_notes || ""}`.trim(),
        figure_spec: {
          ...currentSlide.figure_spec,
          caption: payload.stats.summary_text.slice(0, 68),
          assets: updatedAssets,
        },
      };
      const nextDeck = { ...deck, slides: deck.slides.map((s) => (s.slide_no === updatedSlide.slide_no ? updatedSlide : s)) };
      setDeck(nextDeck);
      setAssetUrls((prev) => ({
        ...prev,
        [primaryAsset.asset_id]: { png_url: appendCacheBust(res.png_url, Date.now()) },
      }));
      setPaperFigureOpen(false);
      await refreshSlidePreview(nextDeck, updatedSlide.slide_no, activeLayers);
    } catch (err) {
      setErrorMsg(String(err));
    } finally {
      setBusy(false);
    }
  };

  const handleApplyV6WashedToSlide = async (payload: V6WasherApplyPayload) => {
    if (!deck || !currentSlide?.figure_spec) return;
    const primaryAsset = currentSlide.figure_spec.assets[0];
    if (!primaryAsset) return;
    setBusy(true);
    setErrorMsg(null);
    try {
      const labelTxt = payload.overlays.map((o) => o.text_zh || o.text_en).filter(Boolean).join(" · ");
      const res = await applyPaperFigureToSlide({
        deck_id: deck.meta.deck_id,
        slide_no: currentSlide.slide_no,
        asset_id: primaryAsset.asset_id,
        figure_rel_path: payload.washedRelPath,
        label: labelTxt.slice(0, 28) || "深度洗图重标",
        sublabel: payload.scalebarProtected ? "比例尺已严保" : "高清重标图",
      });
      const updatedAssets = currentSlide.figure_spec.assets.map((a) =>
        a.asset_id === primaryAsset.asset_id
          ? { ...a, engine: "uploaded_image" as const, png_path: String(res.asset.png_path || ""), label: labelTxt.slice(0, 28) || "深度洗图重标" }
          : a,
      );
      const updatedSlide: SlideSpec = {
        ...currentSlide,
        figure_spec: {
          ...currentSlide.figure_spec,
          caption: `${labelTxt || "高清重标文献图"}${payload.scalebarProtected ? "（比例尺已严保）" : ""}`.slice(0, 68),
          assets: updatedAssets,
        },
      };
      const nextDeck = { ...deck, slides: deck.slides.map((s) => (s.slide_no === updatedSlide.slide_no ? updatedSlide : s)) };
      setDeck(nextDeck);
      setAssetUrls((prev) => ({
        ...prev,
        [primaryAsset.asset_id]: { png_url: appendCacheBust(res.png_url, Date.now()) },
      }));
      setPaperFigureOpen(false);
      await refreshSlidePreview(nextDeck, updatedSlide.slide_no, activeLayers);
    } catch (err) {
      setErrorMsg(String(err));
    } finally {
      setBusy(false);
    }
  };

  const handleApplyV6CollageToSlide = async (payload: V6CollageApplyPayload) => {
    if (!deck || !currentSlide?.figure_spec) return;
    const primaryAsset = currentSlide.figure_spec.assets[0];
    if (!primaryAsset) return;
    setBusy(true);
    setErrorMsg(null);
    try {
      const layoutLabel = payload.layout === "2x2" ? "2×2 四宫格拼板" : payload.layout === "2x1" ? "2×1 竖排拼板" : "1×2 横排拼板";
      const res = await applyPaperFigureToSlide({
        deck_id: deck.meta.deck_id,
        slide_no: currentSlide.slide_no,
        asset_id: primaryAsset.asset_id,
        figure_rel_path: payload.collageRelPath,
        label: layoutLabel,
        sublabel: "600 DPI 多联科研拼板",
      });
      const updatedAssets = currentSlide.figure_spec.assets.map((a) =>
        a.asset_id === primaryAsset.asset_id
          ? { ...a, engine: "uploaded_image" as const, png_path: String(res.asset.png_path || ""), label: layoutLabel }
          : a,
      );
      const updatedSlide: SlideSpec = {
        ...currentSlide,
        figure_spec: {
          ...currentSlide.figure_spec,
          caption: `Fig. ${currentSlide.slide_no}  ${layoutLabel}（600 DPI 出版级组合图）`,
          assets: updatedAssets,
        },
      };
      const nextDeck = { ...deck, slides: deck.slides.map((s) => (s.slide_no === updatedSlide.slide_no ? updatedSlide : s)) };
      setDeck(nextDeck);
      setAssetUrls((prev) => ({
        ...prev,
        [primaryAsset.asset_id]: { png_url: appendCacheBust(res.png_url, Date.now()) },
      }));
      setPaperFigureOpen(false);
      await refreshSlidePreview(nextDeck, updatedSlide.slide_no, activeLayers);
    } catch (err) {
      setErrorMsg(String(err));
    } finally {
      setBusy(false);
    }
  };

  const handleV6PlanReady = (res: V6PlanDonePayload) => {
    const pId = (String(res.deck_v6?.paradigm || "cs_eng") as ParadigmId) || "cs_eng";
    setActiveParadigm(pId);
    setDeckV6(res.deck_v6);
    setDeck(res.deck_spec);
    persistTemplateChoice(res.deck_spec.meta.template_pack_id, res.deck_spec.meta.palette_id);
    setPreviewUrls(res.artifact_urls || {});
    setSelectedSlideNo(1);
    setInspectorOpen(false);
    setOfflineDraftDismissed(true);
    setBuildResult(null);
    setImportOpen(false);
  };

  const handleSaveProjectFile = () => {
    if (!deck) return;
    downloadProjectFile({
      schema_version: "6.4",
      savedAt: Date.now(),
      title: deck.meta.deck_title || "未命名学术汇报",
      slideCount: deck.slides.length,
      paradigm: activeParadigm,
      scene: deck.meta.scenario || "defense",
      deck,
      deckV6,
      selectedSlideNo,
      previewUrls,
      assetUrls,
      institutionProfile,
      unexported: false,
    });
    void markDraftExported();
    setOfflineDraftDismissed(true);
    setSettingsDrawerOpen(false);
  };

  const handleOpenProjectFile = async (file: File) => {
    try {
      const loaded = await readProjectFile(file);
      setDeck(loaded.deck);
      setDeckV6(loaded.deckV6 || null);
      setActiveParadigm(loaded.paradigm || "cs_eng");
      setSelectedSlideNo(loaded.selectedSlideNo || 1);
      setPreviewUrls(loaded.previewUrls || {});
      setAssetUrls(loaded.assetUrls || {});
      if (loaded.institutionProfile) {
        const mergedProf = { ...DEFAULT_INSTITUTION_PROFILE, ...loaded.institutionProfile };
        setInstitutionProfile(mergedProf);
        void saveInstitutionProfile(mergedProf);
      }
      setInspectorOpen(false);
      setOfflineDraftDismissed(true);
      setSettingsDrawerOpen(false);
      setErrorMsg(null);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : String(err));
    }
  };

  const handleResumeDraft = () => {
    if (!savedDraft) return;
    skipNextAutoSaveRef.current = true;
    setDeck(savedDraft.deck);
    setDeckV6(savedDraft.deckV6 || null);
    setActiveParadigm(savedDraft.paradigm || "cs_eng");
    setSelectedSlideNo(savedDraft.selectedSlideNo || 1);
    setPreviewUrls(savedDraft.previewUrls || {});
    setAssetUrls(savedDraft.assetUrls || {});
    if (savedDraft.institutionProfile) {
      const mergedProf = { ...DEFAULT_INSTITUTION_PROFILE, ...savedDraft.institutionProfile };
      setInstitutionProfile(mergedProf);
      void saveInstitutionProfile(mergedProf);
    }
    setLastSavedAt(savedDraft.savedAt);
    setSaveStatus("saved");
    setInspectorOpen(false);
    setOfflineDraftDismissed(true);
  };

  const handleDismissOnboard = () => {
    setOnboardStep(0);
    try {
      window.localStorage.setItem("academic_studio_v6_onboard_done", "1");
    } catch {
      // ignore
    }
  };

  const handleBuildFromLiterature = async (params: {
    session_id: string;
    deck_title: string;
    discipline: DisciplineId;
    palette_id: string;
    selected_panels: Array<{ panel_rel_path: string; caption: string; tag: string }>;
  }) => {
    setSplitterBusy(true);
    setErrorMsg(null);
    try {
      const res = await buildDeckFromLiterature({
        session_id: params.session_id,
        deck_title: params.deck_title,
        discipline: params.discipline,
        palette_id: params.palette_id,
        selected_panels: params.selected_panels,
        scenario: "literature_review",
        target_slide_count: Math.min(16, Math.max(6, params.selected_panels.length + 3)),
        design_style: "defense_modular",
        cover_template: "hero_band_bottom_bar",
        include_dividers: true,
      });
      setDeck(res.deck_spec);
      setPreviewUrls(res.artifact_urls);
      setAssetUrls(res.asset_urls);
      setSelectedSlideNo(res.deck_spec.slides.find((s) => s.slide_type === "content")?.slide_no || 1);
      setSplitterOpen(false);
      setInspectorOpen(false);
      setOfflineDraftDismissed(true);
      setBuildResult(null);
      if (typeof res.billing?.credits_left === "number") {
        setHostedCredits(res.billing.credits_left);
      }
    } catch (err) {
      setErrorMsg(formatFriendlyError(err));
    } finally {
      setSplitterBusy(false);
    }
  };

  const LANDING_DISCIPLINE_ORDER: DisciplineId[] = [
    "cs_engineering",
    "bio_life",
    "clinical_med",
    "materials_energy",
    "social_econ",
    "chem_pharma",
  ];
  const orderedDisciplines = [...disciplines].sort((a, b) => {
    const ia = LANDING_DISCIPLINE_ORDER.indexOf(a.id);
    const ib = LANDING_DISCIPLINE_ORDER.indexOf(b.id);
    return (ia === -1 ? 99 : ia) - (ib === -1 ? 99 : ib);
  });

  const previewKey = currentSlide ? `slide_${String(currentSlide.slide_no).padStart(2, "0")}` : "";
  const activeLandingInfo = orderedDisciplines.find((d) => d.id === activeLandingDisc) || orderedDisciplines[0];
  const deckDiscInfo = deck ? disciplines.find((d) => d.id === deck.meta.discipline) : undefined;
  const activeParadigmPlate = paradigmPlates.find((p) => p.paradigm_id === activeParadigm) || paradigmPlates[0];
  const activeParadigmInfo = paradigms.find((p) => p.id === activeParadigm);
  const activePlate = showcasePlates.find((p) => p.discipline_id === activeLandingDisc);
  const landingDisplayUrl = activeParadigmPlate?.preview_url || activePlate?.preview_url || "";
  const landingDisplayCaption = activeParadigmPlate?.caption || activePlate?.caption || activeLandingInfo?.sample_title || "";
  const landingDisplayName = activeParadigmPlate?.name || activeParadigmInfo?.name || activeLandingInfo?.name || "全学科科研范式";
  const defaultDiscMorandi =
    (activeParadigmPlate?.palette_id && activeParadigmPlate.palette_id.toLowerCase() !== "custom_465169_8f97ad"
      ? activeParadigmPlate.palette_id
      : undefined) ||
    DISCIPLINE_SPECIMEN_PACK_MAP[activeLandingDisc]?.paletteId ||
    "custom_5B4E6E_9E93B0";
  const landingPaletteId = landingPaletteOverride || defaultDiscMorandi;
  const landingAccent = resolvePaletteAccent(landingPaletteId, palettes);
  const activeAccent = deck ? resolvePaletteAccent(deck.meta.palette_id, palettes) : landingAccent;

  const paradigmList = paradigms.length
    ? paradigms.map((p) => ({
        ...p,
        default_palette_id:
          p.id === "cs_eng" && p.default_palette_id?.toLowerCase() === "custom_465169_8f97ad"
            ? "custom_5B4E6E_9E93B0"
            : p.default_palette_id,
      }))
    : DEFAULT_PARADIGM_META;

  const landingScenes: LandingSpecimenScene[] = DEFAULT_PARADIGM_META.map((meta) => {
    const pInfo = paradigmList.find((p) => p.id === meta.id) || meta;
    const pl = paradigmPlates.find((item) => item.paradigm_id === meta.id);
    const legacyPl = showcasePlates.find((item) => item.discipline_id === meta.legacy_discipline_id);
    const palId =
      meta.id === activeParadigm && landingPaletteOverride
        ? landingPaletteOverride
        : pInfo.default_palette_id || meta.default_palette_id;
    const copy = SCENE_BEFORE_AFTER_COPY[meta.id];
    return {
      id: meta.id,
      name: pInfo.name,
      caption: pl?.caption || legacyPl?.caption || meta.exclusive_component_label,
      paletteLabel: formatPaletteLabel(palId, palettes),
      accent: resolvePaletteAccent(palId, palettes),
      previewUrl: pl?.preview_url || legacyPl?.preview_url || "",
      ...copy,
    };
  });
  const activeSceneIdx = Math.max(0, landingScenes.findIndex((s) => s.id === activeParadigm));
  const showInlineDraftLink = !deck && Boolean(savedDraft) && !offlineDraftDismissed;

  // Keep monochrome logo tint automatically synchronized with the active theme primary color
  useEffect(() => {
    const orig = institutionProfile.logoOriginalDataUrl;
    const normHex = (activeAccent || "").toUpperCase();
    if (!orig || !/^#[0-9A-F]{6}$/.test(normHex)) return;
    if (institutionProfile.logoMonoColor?.toUpperCase() === normHex) return;
    let cancelled = false;
    recolorProcessedLogo(orig, normHex)
      .then((monoUrl) => {
        if (cancelled || !monoUrl) return;
        setInstitutionProfile((prev) => {
          const next = { ...prev, logoMonoDataUrl: monoUrl, logoMonoColor: normHex };
          void saveInstitutionProfile(next);
          return next;
        });
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [activeAccent, institutionProfile.logoOriginalDataUrl, institutionProfile.logoMonoColor]);

  if (isAdminRoute) {
    return <AdminCodesPage />;
  }

  if (isMobileViewport) {
    return <MobileLandingView plates={paradigmPlates} />;
  }

  return (
    <div style={{ height: "100vh", display: "flex", flexDirection: "column", overflow: "hidden", background: "var(--paper-bg)" }}>
      {/* Tier 1: Quiet Morandi Top Accent Hairline */}
      <div style={{ height: 2.5, background: activeAccent, flexShrink: 0, transition: "background-color 220ms ease" }} />

      {/* Tier 2: Frosted Architectural Masthead Header */}
      <header
        className="studio-topbar"
        style={{
          position: "relative",
          zIndex: 40,
          height: 54,
          padding: "0 16px",
          background: "rgba(255, 255, 255, 0.92)",
          backdropFilter: "blur(12px)",
          borderBottom: "1px solid var(--rule-hairline)",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: 10,
          flexShrink: 0,
        }}
      >
        {/* Left Zone: Brand + Project Title (in workspace) */}
        <div style={{ display: "flex", alignItems: "center", gap: 10, minWidth: 0, flex: "1 1 auto" }}>
          <button
            type="button"
            onClick={() => {
              setDeck(null);
              setInspectorOpen(false);
              setStyleMenuOpen(false);
            }}
            style={{
              background: "transparent",
              border: "none",
              padding: 0,
              cursor: "pointer",
              display: "inline-flex",
              alignItems: "baseline",
              gap: 5,
              flexShrink: 0,
            }}
            title="返回首页"
          >
            <span className="font-serif" style={{ fontSize: 19.5, fontWeight: 700, color: "var(--ink-primary)", letterSpacing: "-0.02em" }}>
              Academic
            </span>
            <span className="font-serif" style={{ fontSize: 19.5, fontWeight: 600, fontStyle: "italic", color: activeAccent }}>
              Studio
            </span>
          </button>

          {deck && (
            <>
              <span style={{ width: 1, height: 18, background: "var(--rule-hairline)", flexShrink: 0 }} />
              <div style={{ display: "flex", alignItems: "center", gap: 7, minWidth: 0, flex: "1 1 auto" }}>
                <span
                  title={deck.meta.deck_title}
                  style={{
                    fontSize: 13.5,
                    fontWeight: 600,
                    color: "var(--ink-primary)",
                    overflow: "hidden",
                    textOverflow: "ellipsis",
                    whiteSpace: "nowrap",
                    maxWidth: 340,
                  }}
                >
                  {deck.meta.deck_title}
                </span>
                <span
                  style={{
                    fontSize: 10.5,
                    color: saveStatus === "saving" ? activeAccent : "var(--ink-muted)",
                    whiteSpace: "nowrap",
                    flexShrink: 0,
                  }}
                >
                  {saveStatus === "saving"
                    ? "保存中..."
                    : lastSavedAt
                      ? formatSavedClock(lastSavedAt)
                      : ""}
                </span>
              </div>
            </>
          )}
        </div>

        {/* Center Zone: Clean Context-Focused Actions */}
        {deck ? (
          <div className="studio-pill-group" style={{ flexShrink: 0, position: "relative" }}>
            <div ref={styleMenuRef} style={{ position: "relative", display: "inline-flex" }}>
              <button
                type="button"
                onClick={() => setStyleMenuOpen((v) => !v)}
                className={`studio-pill-btn ${styleMenuOpen || templateGalleryOpen || paletteOpen || brandingOpen ? "active" : ""}`}
                title="切换学术模板、配色方案或机构校徽"
              >
                <span
                  style={{
                    width: 7,
                    height: 7,
                    borderRadius: 99,
                    background: activeAccent,
                    display: "inline-block",
                  }}
                />
                <span>换风格 ▾</span>
              </button>
              {styleMenuOpen && (
                <div
                  style={{
                    position: "absolute",
                    top: "calc(100% + 8px)",
                    left: 0,
                    width: 210,
                    background: "#FFFFFF",
                    border: "1px solid var(--rule-hairline)",
                    borderRadius: 10,
                    boxShadow: "var(--shadow-lg)",
                    padding: 6,
                    zIndex: 75,
                    display: "flex",
                    flexDirection: "column",
                    gap: 2,
                  }}
                >
                  <button
                    type="button"
                    onClick={() => {
                      setStyleMenuOpen(false);
                      setTemplateGalleryOpen(true);
                    }}
                    style={{ display: "flex", alignItems: "center", gap: 8, textAlign: "left", padding: "8px 10px", fontSize: 12, border: "none", background: "transparent", cursor: "pointer", borderRadius: 6, color: "var(--ink-primary)", fontWeight: 500 }}
                  >
                    <LayoutGrid size={13} style={{ color: activeAccent }} /> 学术模板（5 套）
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setStyleMenuOpen(false);
                      setPaletteOpen(true);
                    }}
                    style={{ display: "flex", alignItems: "center", justifyContent: "space-between", textAlign: "left", padding: "8px 10px", fontSize: 12, border: "none", background: "transparent", cursor: "pointer", borderRadius: 6, color: "var(--ink-primary)", fontWeight: 500 }}
                  >
                    <span style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
                      <Palette size={13} style={{ color: activeAccent }} /> 配色方案
                    </span>
                    <span style={{ fontSize: 10.5, color: "var(--ink-muted)" }}>{formatPaletteLabel(deck.meta.palette_id, palettes)}</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setStyleMenuOpen(false);
                      setBrandingOpen(true);
                    }}
                    style={{ display: "flex", alignItems: "center", gap: 8, textAlign: "left", padding: "8px 10px", fontSize: 12, border: "none", background: "transparent", cursor: "pointer", borderRadius: 6, color: "var(--ink-primary)", fontWeight: 500 }}
                  >
                    <Sparkles size={13} style={{ color: activeAccent }} /> 机构、校徽与署名
                  </button>
                </div>
              )}
            </div>
            <button
              type="button"
              onClick={() => {
                trackFunnelEvent("open_studio_or_import");
                setPaperFigureTab("v6studio");
                setPaperFigureV6SubTab("charts");
                setPaperFigureOpen(true);
              }}
              className={`studio-pill-btn ${paperFigureOpen ? "active" : ""}`}
            >
              <span>绘图</span>
            </button>
            <button
              type="button"
              onClick={() => setSplitterOpen(true)}
              className={`studio-pill-btn ${splitterOpen ? "active" : ""}`}
            >
              <span>拆图</span>
            </button>
          </div>
        ) : (
          <div className="studio-pill-group" style={{ flexShrink: 0 }}>
            <button
              type="button"
              onClick={() => setTemplateGalleryOpen(true)}
              className={`studio-pill-btn ${templateGalleryOpen ? "active" : ""}`}
            >
              <span>模板</span>
            </button>
            <button
              type="button"
              onClick={() => setPaletteOpen(true)}
              className={`studio-pill-btn ${paletteOpen ? "active" : ""}`}
              title="配色方案"
            >
              <span
                style={{
                  width: 7,
                  height: 7,
                  borderRadius: 99,
                  background: activeAccent,
                  display: "inline-block",
                }}
              />
              <span>配色</span>
            </button>
            <button
              type="button"
              onClick={() => setBrandingOpen(true)}
              className={`studio-pill-btn ${brandingOpen ? "active" : ""}`}
              title="机构、校徽与署名设置"
            >
              <span>机构</span>
              {(hasCustomLogo(institutionProfile) || Boolean(institutionProfile.universityZh.trim())) && (
                <span style={{ width: 5, height: 5, borderRadius: 99, background: activeAccent, display: "inline-block" }} />
              )}
            </button>
            <button
              type="button"
              onClick={() => {
                trackFunnelEvent("open_studio_or_import");
                setPaperFigureTab("v6studio");
                setPaperFigureV6SubTab("charts");
                setPaperFigureOpen(true);
              }}
              className={`studio-pill-btn ${paperFigureOpen ? "active" : ""}`}
            >
              <span>绘图</span>
            </button>
            <button
              type="button"
              onClick={() => setSplitterOpen(true)}
              className={`studio-pill-btn ${splitterOpen ? "active" : ""}`}
            >
              <span>拆图</span>
            </button>
          </div>
        )}

        {/* Right Zone: Primary Actions + Settings Drawer Trigger */}
        <div style={{ display: "flex", alignItems: "center", justifyContent: "flex-end", gap: 7, flex: "0 0 auto", flexShrink: 0 }}>
          {!isHostedAiActive(aiConfig) && (
            <button
              type="button"
              className="studio-btn-ghost"
              style={{ borderColor: `${activeAccent}66`, color: activeAccent, fontWeight: 700, fontSize: 12, padding: "0 11px" }}
              title="方案与兑换码激活"
              onClick={() => {
                trackFunnelEvent("click_get_code");
                setPricingOpen(true);
              }}
            >
              Pro
            </button>
          )}
          {deck && (
            <>
              <button
                type="button"
                className="studio-btn-ghost"
                onClick={() => {
                  trackFunnelEvent("open_studio_or_import");
                  setLandingDiscipline(deck.meta.discipline || activeLandingDisc);
                  setImportOpen(true);
                }}
              >
                生成
              </button>
              <button
                type="button"
                className="studio-btn-dark"
                onClick={() => {
                  trackFunnelEvent("click_export");
                  setExportError(null);
                  setExportOpen(true);
                }}
                style={{ background: activeAccent }}
              >
                导出
              </button>
            </>
          )}
          <button
            type="button"
            onClick={() => setSettingsDrawerOpen((v) => !v)}
            className={`studio-btn-ghost ${settingsDrawerOpen ? "active" : ""}`}
            style={{ padding: "0 10px", gap: 5, fontSize: 12 }}
            title="学科切换、自带 API 模型设置与工程文件管理"
          >
            <Settings size={13} />
            <span>设置</span>
            {isCloudAiActive(aiConfig) && (
              <span style={{ width: 6, height: 6, borderRadius: 99, background: "var(--audit-sage)", display: "inline-block" }} />
            )}
          </button>
        </div>
      </header>

      {/* Right-Corner Unified Settings Drawer (学科切换 · 自带 API · 工程文件管理) */}
      {settingsDrawerOpen && (
        <div
          onClick={() => setSettingsDrawerOpen(false)}
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(15, 23, 42, 0.24)",
            zIndex: 82,
            display: "flex",
            justifyContent: "flex-end",
          }}
        >
          <aside
            onClick={(ev) => ev.stopPropagation()}
            style={{
              width: "min(330px, 90vw)",
              height: "100%",
              background: "#FFFFFF",
              borderLeft: "1px solid var(--rule-hairline)",
              boxShadow: "-12px 0 36px rgba(15, 23, 42, 0.14)",
              display: "flex",
              flexDirection: "column",
              overflow: "hidden",
            }}
          >
            <div style={{ padding: "14px 18px", borderBottom: "1px solid var(--rule-hairline)", display: "flex", alignItems: "center", justifyContent: "space-between" }}>
              <div style={{ fontSize: 14.5, fontWeight: 700, color: "var(--ink-primary)" }}>设置与工程</div>
              <button type="button" className="studio-icon-btn" onClick={() => setSettingsDrawerOpen(false)} aria-label="关闭设置抽屉">
                <X size={16} />
              </button>
            </div>

            <div style={{ flex: 1, overflowY: "auto", padding: 16, display: "flex", flexDirection: "column", gap: 18 }}>
              {/* AI Engine / BYOK */}
              <section style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                <div style={{ fontSize: 11, fontWeight: 700, color: "var(--ink-muted)" }}>AI 模型与自带 API</div>
                <div style={{ padding: 11, borderRadius: 9, background: "var(--paper-bg)", border: "1px solid var(--rule-hairline)", display: "flex", flexDirection: "column", gap: 8 }}>
                  <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", fontSize: 12 }}>
                    <span style={{ fontWeight: 600, color: "var(--ink-primary)" }}>
                      {isHostedAiActive(aiConfig)
                        ? hostedCredits !== null
                          ? `Pro 已激活（余 ${hostedCredits} 次）`
                          : "Pro 已激活"
                        : isCloudAiActive(aiConfig)
                          ? `自带 API · ${aiConfig.model || aiConfig.provider}`
                          : "本地免费引擎"}
                    </span>
                    <span style={{ width: 7, height: 7, borderRadius: 99, background: isCloudAiActive(aiConfig) ? "var(--audit-sage)" : "#94A3B8" }} />
                  </div>
                  <div style={{ display: "flex", gap: 6 }}>
                    <button
                      type="button"
                      className="studio-btn-dark"
                      style={{ flex: 1, height: 30, fontSize: 11.5, background: activeAccent }}
                      onClick={() => {
                        setSettingsDrawerOpen(false);
                        setModelSettingsInitTab(undefined);
                        setModelSettingsOpen(true);
                      }}
                    >
                      配置模型 / API
                    </button>
                    <button
                      type="button"
                      className="studio-btn-ghost"
                      style={{ height: 30, fontSize: 11.5, padding: "0 10px" }}
                      onClick={() => {
                        setSettingsDrawerOpen(false);
                        trackFunnelEvent("click_get_code");
                        setPricingOpen(true);
                      }}
                    >
                      升级 Pro
                    </button>
                  </div>
                </div>
              </section>

              {/* Discipline Switcher */}
              <section style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                <div style={{ fontSize: 11, fontWeight: 700, color: "var(--ink-muted)" }}>默认学科语境</div>
                {paradigmList.map((p) => {
                  const selected = p.id === activeParadigm;
                  const pAccent = resolvePaletteAccent(p.default_palette_id, palettes);
                  return (
                    <button
                      key={p.id}
                      type="button"
                      onClick={() => {
                        setActiveParadigm(p.id);
                        setActiveLandingDisc(p.legacy_discipline_id as DisciplineId);
                        setLandingPaletteOverride(null);
                      }}
                      style={{
                        display: "flex",
                        flexDirection: "column",
                        gap: 2,
                        padding: "8px 10px",
                        borderRadius: 8,
                        border: selected ? `1.5px solid ${pAccent}` : "1px solid var(--rule-hairline)",
                        background: selected ? `${pAccent}10` : "#FFFFFF",
                        color: selected ? pAccent : "var(--ink-primary)",
                        cursor: "pointer",
                        textAlign: "left",
                      }}
                    >
                      <div style={{ display: "flex", alignItems: "center", gap: 7 }}>
                        <span className="font-mono" style={{ fontSize: 9.5, fontWeight: 700, padding: "1px 5px", borderRadius: 4, background: selected ? pAccent : "var(--paper-bg)", color: selected ? "#FFFFFF" : "var(--ink-secondary)" }}>
                          {p.monogram}
                        </span>
                        <span style={{ fontSize: 12, fontWeight: selected ? 700 : 600 }}>{p.name}</span>
                      </div>
                      <span style={{ fontSize: 10.5, color: "var(--ink-muted)", paddingLeft: 30 }}>
                        {p.exclusive_component_label}
                      </span>
                    </button>
                  );
                })}
              </section>

              {/* Institution & Project File Management */}
              <section style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                <div style={{ fontSize: 11, fontWeight: 700, color: "var(--ink-muted)" }}>署名与工程文件</div>
                <button
                  type="button"
                  className="studio-btn-ghost"
                  style={{ justifyContent: "flex-start", height: 34, fontSize: 12 }}
                  onClick={() => {
                    setSettingsDrawerOpen(false);
                    setBrandingOpen(true);
                  }}
                >
                  机构、校徽与署名设置
                </button>
                {deck && (
                  <button
                    type="button"
                    className="studio-btn-ghost"
                    style={{ justifyContent: "flex-start", height: 34, fontSize: 12 }}
                    onClick={handleSaveProjectFile}
                  >
                    保存工程文件 (.astudio.json)
                  </button>
                )}
                <button
                  type="button"
                  className="studio-btn-ghost"
                  style={{ justifyContent: "flex-start", height: 34, fontSize: 12 }}
                  onClick={() => {
                    setSettingsDrawerOpen(false);
                    projectFileInputRef.current?.click();
                  }}
                >
                  打开本地工程文件...
                </button>
                {deck && (
                  <button
                    type="button"
                    className="studio-btn-ghost"
                    style={{ justifyContent: "flex-start", height: 34, fontSize: 12, color: "var(--ink-secondary)" }}
                    onClick={() => {
                      setSettingsDrawerOpen(false);
                      setInspectorOpen(false);
                      setDeck(null);
                    }}
                  >
                    新建项目 / 返回首页
                  </button>
                )}
              </section>
            </div>
          </aside>
        </div>
      )}

      {/* Dismissible Editorial Error Banner */}
      {errorMsg && (
        <div
          style={{
            padding: "8px 28px",
            background: "#FDF2F2",
            borderBottom: "1px solid #E5B4B4",
            color: "var(--nature-crimson)",
            fontSize: 12.5,
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
          }}
        >
          <span>{errorMsg}</span>
          <button
            type="button"
            onClick={() => setErrorMsg(null)}
            style={{ border: "none", background: "transparent", color: "var(--nature-crimson)", cursor: "pointer", padding: 2, fontSize: 16, lineHeight: 1 }}
          >
            ×
          </button>
        </div>
      )}

      {/* Main Content Area: Context-Driven Workspace OR Open-and-Work Homepage */}
      {deck && currentSlide ? (
        <div style={{ flex: 1, display: "flex", overflow: "hidden", position: "relative" }}>
          <DeckOutlinePanel
            slides={deck.slides}
            selectedSlideNo={currentSlide.slide_no}
            accentColor={activeAccent}
            onSelectSlide={setSelectedSlideNo}
            onAddContentSlide={handleAddContentSlide}
            onAddDividerSlide={handleAddDividerSlide}
            onDeleteSlide={handleDeleteSlide}
          />
          <SlideCanvasPreview
            deck={deck}
            slide={currentSlide}
            totalSlides={deck.slides.length}
            previewUrl={previewUrls[previewKey]}
            accentColor={activeAccent}
            institutionProfile={institutionProfile}
            layoutLabels={deckDiscInfo?.layout_labels}
            activeLayers={activeLayers}
            onToggleLayer={handleToggleLayer}
            onUpdateSlide={handleUpdateSlide}
            onUpdateCoverMeta={handleUpdateCoverMeta}
            onUpdateFonts={handleUpdateFonts}
            onUpdateCoverTemplate={handleUpdateCoverTemplate}
            onPrevSlide={() => setSelectedSlideNo((n) => Math.max(1, n - 1))}
            onNextSlide={() => setSelectedSlideNo((n) => Math.min(deck.slides.length, n + 1))}
            onAddReferenceSlide={() => void handleAddReferenceSlide()}
            inspectorOpen={inspectorOpen && currentSlide.slide_type === "content"}
            onOpenInspector={(tab) => handleOpenInspector(tab)}
            onToggleInspector={() => setInspectorOpen((v) => !v)}
            onOpenSplitter={() => setSplitterOpen(true)}
            onOpenWasher={() => {
              const pPath = currentSlide.figure_spec?.assets?.[0]?.png_path || "";
              if (pPath) setWasherPreloadRelPath(pPath);
              setPaperFigureTab("v6studio");
              setPaperFigureV6SubTab("washer");
              setPaperFigureOpen(true);
            }}
          />
          {/* On-Demand Slide-Out Inspector Drawer (hidden by default for an uncluttered canvas!) */}
          {inspectorOpen && currentSlide.slide_type === "content" && (
            <FigureWorkbench
              deckId={deck.meta.deck_id}
              paletteId={deck.meta.palette_id}
              paradigm={activeParadigm}
              discipline={deck.meta.discipline}
              disciplineInfo={deckDiscInfo}
              accentColor={activeAccent}
              slide={currentSlide}
              archetypes={archetypes}
              originPresets={originPresets}
              mechModes={mechModes}
              assetUrls={assetUrls}
              busy={busy}
              requestedTab={inspectorReq}
              onCloseDrawer={() => setInspectorOpen(false)}
              onRegenerate={handleRegenerateFigure}
              onOpenLiteratureSplitter={() => setSplitterOpen(true)}
              onOpenPaperFigure={() => {
                setPaperFigureTab("v6studio");
                setPaperFigureOpen(true);
              }}
              onApplyV6ChartToSlide={handleApplyV6ChartToSlide}
              onApplyV6WashedToSlide={handleApplyV6WashedToSlide}
              onApplyV6CollageToSlide={handleApplyV6CollageToSlide}
              onRefineOrSwitch={handleRefineOrSwitch}
              onUploadReplacement={handleUploadReplacement}
              onUpdateSlide={handleUpdateSlide}
            />
          )}

          {/* First-Time 3-Step Skippable Onboarding Bubbles */}
          {onboardStep > 0 && (
            <div
              style={{
                position: "fixed",
                bottom: 22,
                left: onboardStep === 1 ? 268 : onboardStep === 2 ? "calc(50% - 170px)" : undefined,
                right: onboardStep === 3 ? 28 : undefined,
                width: 316,
                background: "#1A2029",
                color: "#FFFFFF",
                borderRadius: 12,
                padding: "13px 15px",
                boxShadow: "0 18px 44px rgba(15, 23, 42, 0.35)",
                zIndex: 85,
                display: "flex",
                flexDirection: "column",
                gap: 8,
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", fontSize: 11, color: "#94A3B8" }}>
                <span>快速上手 · {onboardStep}/3</span>
                <button type="button" onClick={handleDismissOnboard} style={{ border: "none", background: "transparent", color: "#CBD5E1", cursor: "pointer", fontSize: 11 }}>
                  跳过
                </button>
              </div>
              <div style={{ fontSize: 12.5, lineHeight: 1.55 }}>
                {onboardStep === 1 && "① 直接点击画布上的标题、副标题或核心结论即可多行原地改写，告别单行截断。"}
                {onboardStep === 2 && "② 点击画布中的图表即可按需唤出右侧「图表微调」与真实数据表；点图片可唤出拆图/洗图条。"}
                {onboardStep === 3 && "③ 右上角一键导出原生可编辑 PPTX；学科切换、自带 API 与工程保存都在「设置」抽屉内。"}
              </div>
              <div style={{ display: "flex", justifyContent: "flex-end", gap: 8 }}>
                {onboardStep < 3 ? (
                  <button
                    type="button"
                    onClick={() => setOnboardStep((s) => s + 1)}
                    style={{ padding: "5px 12px", borderRadius: 6, border: "none", background: activeAccent, color: "#FFF", fontSize: 11.5, fontWeight: 700, cursor: "pointer" }}
                  >
                    下一步 →
                  </button>
                ) : (
                  <button
                    type="button"
                    onClick={handleDismissOnboard}
                    style={{ padding: "5px 12px", borderRadius: 6, border: "none", background: activeAccent, color: "#FFF", fontSize: 11.5, fontWeight: 700, cursor: "pointer" }}
                  >
                    开始编辑
                  </button>
                )}
              </div>
            </div>
          )}
        </div>
      ) : (
        <main style={{ flex: 1, overflowY: "auto", display: "flex", flexDirection: "column", position: "relative", zIndex: 1 }}>
          <div
            className="editorial-fade-in"
            style={{
              width: "100%",
              maxWidth: 1320,
              margin: "0 auto",
              padding: "12px 26px 12px",
              flex: 1,
              display: "flex",
              flexDirection: "column",
              justifyContent: "space-between",
              gap: 12,
            }}
          >
            {/* Open-and-Work Split Hero: Left Composite Dropzone + 3 Shortcuts | Right Live Before->After Stage */}
            <div
              style={{
                display: "grid",
                gridTemplateColumns: "minmax(380px, 0.92fr) minmax(460px, 1.08fr)",
                gap: 28,
                alignItems: "center",
                flex: 1,
              }}
            >
              {/* Left Column: Tightened Title + C-Position Composite Input + 3 High-Frequency Shortcuts */}
              <div style={{ display: "flex", flexDirection: "column", gap: 12, position: "relative", zIndex: 2, minWidth: 0 }}>
                <div>
                  <h1
                    className="font-serif"
                    style={{
                      margin: "0 0 6px 0",
                      fontSize: "clamp(25px, 2.35vw, 33px)",
                      lineHeight: 1.24,
                      fontWeight: 700,
                      letterSpacing: "-0.02em",
                      color: "var(--ink-primary)",
                    }}
                  >
                    粘贴笔记或拖入文件，直接出极简汇报
                  </h1>
                  <p style={{ margin: 0, fontSize: 13, color: "var(--ink-secondary)", lineHeight: 1.5 }}>
                    零前置配置，先出原生可编辑 PPTX，再按需换风格与微调。
                  </p>
                </div>

                {/* Single Lightweight Inline Draft Link (replaces both top full-width banner & large card) */}
                {showInlineDraftLink && savedDraft && (
                  <div
                    style={{
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "space-between",
                      gap: 8,
                      fontSize: 11.5,
                      color: "var(--ink-muted)",
                      padding: "0 2px",
                    }}
                  >
                    <button
                      type="button"
                      onClick={handleResumeDraft}
                      style={{
                        border: "none",
                        background: "transparent",
                        padding: 0,
                        cursor: "pointer",
                        color: landingAccent,
                        fontWeight: 600,
                        fontSize: 11.5,
                        display: "inline-flex",
                        alignItems: "center",
                        gap: 5,
                        minWidth: 0,
                        textAlign: "left",
                      }}
                      title={`恢复上次草稿：${savedDraft.title}`}
                    >
                      <RotateCcw size={11} style={{ flexShrink: 0 }} />
                      <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                        恢复上次草稿 · {truncateBalancedTitle(savedDraft.title, 18)}（{formatSavedClock(savedDraft.savedAt)}）
                      </span>
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        void clearLatestDraft();
                        setSavedDraft(null);
                        setOfflineDraftDismissed(true);
                      }}
                      style={{ border: "none", background: "transparent", color: "var(--ink-muted)", cursor: "pointer", fontSize: 11, padding: "0 2px", flexShrink: 0 }}
                    >
                      忽略
                    </button>
                  </div>
                )}

                {/* C-Position Composite Input & Drag-and-Drop Zone */}
                <div
                  onDragOver={(e) => {
                    e.preventDefault();
                    setQuickDragging(true);
                  }}
                  onDragLeave={() => setQuickDragging(false)}
                  onDrop={(e) => {
                    e.preventDefault();
                    setQuickDragging(false);
                    const f = e.dataTransfer.files?.[0];
                    if (f) handleQuickDroppedFile(f);
                  }}
                  style={{
                    background: quickDragging ? `${landingAccent}0A` : "#FFFFFF",
                    border: quickDragging ? `2px dashed ${landingAccent}` : "1.5px solid #D5D0C5",
                    borderRadius: 12,
                    padding: 12,
                    boxShadow: "0 8px 24px rgba(15, 23, 42, 0.05)",
                    display: "flex",
                    flexDirection: "column",
                    gap: 9,
                    transition: "border-color 150ms ease, background 150ms ease",
                  }}
                >
                  <textarea
                    rows={4}
                    value={quickInputText}
                    onChange={(e) => setQuickInputText(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
                        e.preventDefault();
                        void handleQuickDirectGenerate();
                      }
                    }}
                    placeholder={"直接粘贴论文摘要、实验记录或大纲（如 ## 1. 背景）…\n也可直接拖入 Word、PDF，或拖入组合图立即拆图"}
                    style={{
                      width: "100%",
                      border: "none",
                      outline: "none",
                      resize: "none",
                      background: "transparent",
                      fontSize: 13,
                      lineHeight: 1.6,
                      color: "var(--ink-primary)",
                      fontFamily: "inherit",
                      minHeight: 84,
                    }}
                  />

                  {quickInputFile && (
                    <div
                      style={{
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "space-between",
                        gap: 8,
                        padding: "5px 9px",
                        borderRadius: 7,
                        background: `${landingAccent}10`,
                        border: `1px solid ${landingAccent}33`,
                        fontSize: 11.5,
                        color: "var(--ink-primary)",
                      }}
                    >
                      <span style={{ display: "inline-flex", alignItems: "center", gap: 6, minWidth: 0, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                        <FileText size={12} style={{ color: landingAccent, flexShrink: 0 }} />
                        <span style={{ overflow: "hidden", textOverflow: "ellipsis" }}>{quickInputFile.name}</span>
                        <span style={{ color: "var(--ink-muted)", fontSize: 10.5 }}>
                          ({(quickInputFile.size / 1024).toFixed(0)} KB)
                        </span>
                      </span>
                      <button
                        type="button"
                        aria-label="移除文件"
                        onClick={() => setQuickInputFile(null)}
                        style={{ border: "none", background: "transparent", color: "var(--ink-muted)", cursor: "pointer", padding: 2, display: "inline-flex" }}
                      >
                        <X size={12} />
                      </button>
                    </div>
                  )}

                  <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8, paddingTop: 6, borderTop: "1px solid #F0EDE6", flexWrap: "wrap" }}>
                    <div style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                      <button
                        type="button"
                        className="studio-btn-ghost"
                        style={{ height: 30, padding: "0 10px", fontSize: 11.5, gap: 5 }}
                        onClick={() => quickFileInputRef.current?.click()}
                      >
                        <Upload size={12} /> 上传 Word / PDF / 图片
                      </button>
                      {(quickInputText.trim() || quickInputFile) && (
                        <button
                          type="button"
                          className="studio-btn-ghost"
                          style={{ height: 30, padding: "0 9px", fontSize: 11.5 }}
                          onClick={() => {
                            setImportInitialText(quickInputText);
                            setImportInitialFile(quickInputFile);
                            setLandingDiscipline(activeLandingDisc);
                            setImportOpen(true);
                          }}
                        >
                          先看大纲
                        </button>
                      )}
                    </div>

                    <button
                      type="button"
                      disabled={importBusy}
                      onClick={() => void handleQuickDirectGenerate()}
                      className="studio-btn-dark"
                      style={{
                        height: 32,
                        padding: "0 15px",
                        fontSize: 12.5,
                        fontWeight: 700,
                        background: landingAccent,
                        gap: 5,
                      }}
                    >
                      <Sparkles size={13} />
                      {importBusy ? "生成中..." : quickInputText.trim() || quickInputFile ? "一键排 PPT" : "粘贴或上传内容"}
                    </button>
                  </div>
                </div>

                <input
                  ref={quickFileInputRef}
                  type="file"
                  accept=".docx,.pdf,.md,.txt,.png,.jpg,.jpeg,.webp,.json,.astudio.json"
                  hidden
                  onChange={(e) => {
                    const f = e.target.files?.[0];
                    e.target.value = "";
                    if (f) handleQuickDroppedFile(f);
                  }}
                />

                {/* 3 High-Frequency Plain-Language Rescue Shortcuts */}
                <div style={{ display: "grid", gridTemplateColumns: "1fr", gap: 7 }}>
                  {[
                    {
                      icon: <FileText size={15} style={{ color: landingAccent }} />,
                      title: "文稿一键排 PPT",
                      desc: "忠于原文、不瞎编废话的极简汇报",
                      onClick: () => {
                        trackFunnelEvent("open_studio_or_import");
                        setImportInitialText(quickInputText);
                        setImportInitialFile(quickInputFile);
                        setLandingDiscipline(activeLandingDisc);
                        setImportOpen(true);
                      },
                    },
                    {
                      icon: <BarChart3 size={15} style={{ color: landingAccent }} />,
                      title: "数据快速出图表",
                      desc: "10 秒出干净统计图，可直接下载或入页",
                      onClick: () => {
                        trackFunnelEvent("open_studio_or_import");
                        setPaperFigureTab("v6studio");
                        setPaperFigureV6SubTab("charts");
                        setPaperFigureOpen(true);
                      },
                    },
                    {
                      icon: <Scissors size={15} style={{ color: landingAccent }} />,
                      title: "组图 / 长图一键拆开",
                      desc: "多合一图片自动切分、去杂边导出",
                      onClick: () => setSplitterOpen(true),
                    },
                  ].map((item) => (
                    <button
                      key={item.title}
                      type="button"
                      onClick={item.onClick}
                      className="studio-card"
                      style={{
                        display: "flex",
                        alignItems: "center",
                        gap: 11,
                        padding: "9px 12px",
                        background: "#FFFFFF",
                        border: "1px solid var(--rule-hairline)",
                        borderRadius: 9,
                        cursor: "pointer",
                        textAlign: "left",
                        transition: "border-color 140ms ease, transform 140ms ease",
                      }}
                    >
                      <div
                        style={{
                          width: 30,
                          height: 30,
                          borderRadius: 7,
                          background: `${landingAccent}12`,
                          display: "flex",
                          alignItems: "center",
                          justifyContent: "center",
                          flexShrink: 0,
                        }}
                      >
                        {item.icon}
                      </div>
                      <div style={{ minWidth: 0, flex: 1 }}>
                        <div style={{ fontSize: 12.5, fontWeight: 700, color: "var(--ink-primary)", lineHeight: 1.3 }}>
                          {item.title}
                        </div>
                        <div style={{ fontSize: 11, color: "var(--ink-muted)", marginTop: 1, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                          {item.desc}
                        </div>
                      </div>
                      <span style={{ fontSize: 12, color: "var(--ink-muted)", flexShrink: 0 }}>→</span>
                    </button>
                  ))}
                </div>

                {/* Quiet Secondary Links (no mandatory pre-entry discipline wall) */}
                <div style={{ display: "flex", alignItems: "center", gap: 14, flexWrap: "wrap", padding: "2px 2px 0", fontSize: 11.5 }}>
                  <button
                    type="button"
                    disabled={demoBusy}
                    onClick={() => void handleLoadDisciplineDemo(activeLandingDisc, landingPaletteId)}
                    style={{ border: "none", background: "transparent", padding: 0, cursor: "pointer", color: "var(--ink-secondary)", fontWeight: 600, display: "inline-flex", alignItems: "center", gap: 4, fontSize: 11.5 }}
                  >
                    <Sparkles size={11} style={{ color: landingAccent }} />
                    {demoBusy ? "载入示例中..." : "体验完整示例"}
                  </button>
                  <button
                    type="button"
                    onClick={() => projectFileInputRef.current?.click()}
                    style={{ border: "none", background: "transparent", padding: 0, cursor: "pointer", color: "var(--ink-secondary)", display: "inline-flex", alignItems: "center", gap: 4, fontSize: 11.5 }}
                  >
                    <FolderOpen size={11} /> 打开本地工程
                  </button>
                  <button
                    type="button"
                    onClick={() => setTemplateGalleryOpen(true)}
                    style={{ border: "none", background: "transparent", padding: 0, cursor: "pointer", color: "var(--ink-secondary)", display: "inline-flex", alignItems: "center", gap: 4, fontSize: 11.5 }}
                  >
                    <LayoutGrid size={11} /> 浏览 5 套模板
                  </button>
                </div>
              </div>

              {/* Right Column: Always-Rendered Interactive Before -> After Comparison Stage */}
              <LandingBeforeAfterStage
                scenes={landingScenes}
                activeIdx={activeSceneIdx}
                onSelectIdx={(nextIdx) => {
                  const chosen = DEFAULT_PARADIGM_META[nextIdx];
                  if (!chosen) return;
                  setActiveParadigm(chosen.id);
                  setActiveLandingDisc(chosen.legacy_discipline_id);
                  setLandingPaletteOverride(null);
                }}
                onZoomOpen={() => setLandingZoomOpen(true)}
              />
            </div>

            {/* Clean Trust Footer */}
            <footer
              style={{
                borderTop: "1px solid var(--rule-hairline)",
                paddingTop: 8,
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                fontSize: 11.5,
                color: "var(--ink-muted)",
              }}
            >
              <span>本地优先 · 校徽与草稿仅存浏览器 · 原生可编辑 PPTX</span>
              <span style={{ fontSize: 11.5 }}>
                Academic Studio v6.4 · 文稿不用于模型训练
              </span>
            </footer>
          </div>
        </main>
      )}

      {/* Landing Specimen 1:1 HD Lightbox */}
      {landingZoomOpen && landingDisplayUrl && (
        <div
          onClick={() => setLandingZoomOpen(false)}
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(15, 23, 42, 0.88)",
            zIndex: 80,
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            justifyContent: "center",
            padding: 20,
          }}
        >
          <img
            onClick={(ev) => ev.stopPropagation()}
            src={landingDisplayUrl}
            alt={landingDisplayCaption}
            style={{
              maxWidth: "94vw",
              maxHeight: "84vh",
              objectFit: "contain",
              background: "#FFFFFF",
              boxShadow: "0 24px 64px rgba(0, 0, 0, 0.55)",
            }}
          />
          <div style={{ display: "flex", alignItems: "center", gap: 14, marginTop: 12 }} onClick={(ev) => ev.stopPropagation()}>
            <span className="font-mono" style={{ color: "#E2E8F0", fontSize: 12 }}>
              {landingDisplayName} · 1920×1080
            </span>
            <button type="button" className="btn-editorial-ghost" style={{ padding: "4px 12px", fontSize: 12 }} onClick={() => setLandingZoomOpen(false)}>
              关闭 (Esc)
            </button>
          </div>
        </div>
      )}

      <ImportModal
        open={importOpen}
        palettes={palettes}
        disciplines={disciplines}
        aiActive={isCloudAiActive(aiConfig)}
        activeParadigm={activeParadigm}
        initialDiscipline={landingDiscipline}
        initialTemplatePack={deck?.meta.template_pack_id || selectedTemplatePackId}
        initialPaletteId={deck ? deck.meta.palette_id : selectedPaletteId || landingPaletteId}
        initialText={importInitialText}
        initialFile={importInitialFile}
        onConsumeInitialDraft={() => {
          setImportInitialText("");
          setImportInitialFile(null);
        }}
        defaultProfile={institutionProfile}
        loading={importBusy}
        onClose={() => setImportOpen(false)}
        onTemplateChoiceChanged={(packId, palId) => persistTemplateChoice(packId, palId)}
        onOpenSplitter={() => setSplitterOpen(true)}
        onOpenByok={() => {
          setModelSettingsInitTab("byok");
          setModelSettingsOpen(true);
        }}
        onOpenPricing={() => {
          trackFunnelEvent("click_get_code");
          setPricingOpen(true);
        }}
        onOpenCharts={() => {
          setPaperFigureTab("v6studio");
          setPaperFigureV6SubTab("charts");
          setPaperFigureOpen(true);
        }}
        onPlanText={handlePlanText}
        onPlanFile={handlePlanFile}
        onV6PlanReady={handleV6PlanReady}
      />

      <LiteratureSplitterModal
        open={splitterOpen}
        disciplines={disciplines}
        palettes={palettes}
        activeDiscipline={deck?.meta.discipline || activeLandingDisc}
        activePaletteId={deck ? deck.meta.palette_id : landingPaletteId}
        initialFile={splitterInitialFile}
        onConsumeInitialFile={() => setSplitterInitialFile(null)}
        hasActiveSlide={Boolean(deck && currentSlide?.figure_spec)}
        busy={splitterBusy}
        onClose={() => setSplitterOpen(false)}
        onInsertPanelToSlide={handleInsertSplitPanel}
        onSendPanelToWasher={(pan) => {
          setWasherPreloadRelPath(pan.rel_path);
          setPaperFigureTab("v6studio");
          setPaperFigureV6SubTab("washer");
          setSplitterOpen(false);
          setPaperFigureOpen(true);
        }}
        onSendPanelToChartReconstruct={(pan) => {
          setWasherPreloadRelPath(pan.rel_path);
          setPaperFigureTab("v6studio");
          setPaperFigureV6SubTab("washer");
          setSplitterOpen(false);
          setPaperFigureOpen(true);
        }}
        onSendPanelToCollage={() => {
          setPaperFigureTab("v6studio");
          setPaperFigureV6SubTab("collage");
          setSplitterOpen(false);
          setPaperFigureOpen(true);
        }}
        onBuildDeckFromPanels={handleBuildFromLiterature}
      />

      <PaperFigureModal
        open={paperFigureOpen}
        disciplines={disciplines}
        palettes={palettes}
        activeDiscipline={deck?.meta.discipline || activeLandingDisc}
        activePaletteId={deck ? deck.meta.palette_id : landingPaletteId}
        activeParadigm={activeParadigm}
        initialStudioTab={paperFigureTab}
        initialV6SubTab={paperFigureV6SubTab}
        initialWasherRelPath={washerPreloadRelPath}
        hasActiveSlide={Boolean(deck && currentSlide?.figure_spec)}
        busy={busy}
        onClose={() => setPaperFigureOpen(false)}
        onInsertFigureToSlide={handleInsertPaperFigure}
        onApplyV6ChartToSlide={handleApplyV6ChartToSlide}
        onApplyV6WashedToSlide={handleApplyV6WashedToSlide}
        onApplyV6CollageToSlide={handleApplyV6CollageToSlide}
        onCreditsUpdated={setHostedCredits}
      />

      <V6PricingRedeemModal
        open={pricingOpen}
        accentColor={activeAccent}
        initialAccessCode={aiConfig.accessCode}
        onClose={() => setPricingOpen(false)}
        onActivateCode={(code, creditsLeft) => {
          const nextCfg: AiConfig = {
            ...aiConfig,
            presetId: "hosted",
            provider: "hosted",
            accessCode: code,
          };
          saveAiConfig(nextCfg);
          setAiConfig(nextCfg);
          setHostedCredits(creditsLeft);
          setPricingOpen(false);
        }}
      />

      <ModelSettingsModal
        open={modelSettingsOpen}
        initialConfig={aiConfig}
        initialModeTab={modelSettingsInitTab}
        accentColor={activeAccent}
        onClose={() => {
          setModelSettingsOpen(false);
          setModelSettingsInitTab(undefined);
        }}
        onCreditsUpdated={setHostedCredits}
        onSaved={(cfg) => {
          saveAiConfig(cfg);
          setAiConfig(cfg);
          setModelSettingsOpen(false);
          setModelSettingsInitTab(undefined);
        }}
      />

      <TemplateGalleryModal
        open={templateGalleryOpen}
        onClose={() => setTemplateGalleryOpen(false)}
        palettes={palettes}
        activeDeck={deck}
        currentPaletteId={deck?.meta.palette_id || selectedPaletteId || landingPaletteId}
        discipline={deck?.meta.discipline || "general"}
        onTemplateSelected={(packId, palId) => persistTemplateChoice(packId, palId)}
        onSkeletonLoaded={handleSkeletonLoaded}
        onPackApplied={handlePackApplied}
      />

      <PaletteSelector
        open={paletteOpen}
        palettes={palettes}
        activePaletteId={deck ? deck.meta.palette_id : selectedPaletteId || landingPaletteId}
        recommendedPaletteId={deck ? deckDiscInfo?.default_palette_id : activeLandingInfo?.default_palette_id}
        busy={busy}
        onClose={() => setPaletteOpen(false)}
        onApplyPalette={async (pid) => {
          persistTemplateChoice(undefined, pid);
          if (deck) {
            await handleApplyPalette(pid);
          } else {
            setLandingPaletteOverride(pid);
            setPaletteOpen(false);
          }
        }}
      />

      <UniversityBrandingModal
        open={brandingOpen}
        profile={institutionProfile}
        currentPaletteId={deck ? deck.meta.palette_id : selectedPaletteId || landingPaletteId}
        currentFonts={deck?.locked_standards?.fonts}
        accentColor={activeAccent}
        busy={busy}
        onClose={() => setBrandingOpen(false)}
        onSaveProfile={handleSaveInstitutionProfile}
      />

      {deck && (
        <ExportPanel
          open={exportOpen}
          deck={deck}
          accentColor={activeAccent}
          buildResult={buildResult}
          syncedUrl={syncedUrl}
          busy={exportBusy}
          exportError={exportError}
          isFreeUser={!isHostedAiActive(aiConfig)}
          onClose={() => setExportOpen(false)}
          onBuildPptx={handleBuildPptx}
          onSyncWord={handleSyncWord}
          onSaveProjectFile={handleSaveProjectFile}
          onJumpToSlide={(slideNo) => setSelectedSlideNo(slideNo)}
          onExportDownloaded={() => {
            void markDraftExported();
            setOfflineDraftDismissed(true);
          }}
        />
      )}
      <input
        ref={projectFileInputRef}
        type="file"
        accept=".json,.astudio.json"
        hidden
        onChange={(e) => {
          const f = e.target.files?.[0];
          e.target.value = "";
          if (f) void handleOpenProjectFile(f);
        }}
      />
    </div>
  );
}

export default App;
