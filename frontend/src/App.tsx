import React, { useEffect, useRef, useState } from "react";
import {
  BarChart3,
  FileText,
  FolderOpen,
  LayoutGrid,
  MoreHorizontal,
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
  { id: "cs_eng", name: "计算、AI 与工程", short_name: "计算 AI", monogram: "AI", default_palette_id: "custom_2563EB_60A5FA", exclusive_component_label: "原生架构图 + 消融对比表", legacy_discipline_id: "cs_engineering" },
  { id: "life_med", name: "生命科学与医学", short_name: "生医", monogram: "Bio", default_palette_id: "custom_3A5B56_7E9E97", exclusive_component_label: "荧光洗图保比例尺 + 分布图", legacy_discipline_id: "bio_life" },
  { id: "chem_mat", name: "化学、药学与材料", short_name: "化材", monogram: "Chem", default_palette_id: "custom_2E475D_7D96A8", exclusive_component_label: "反应式结构 + 条件筛选表", legacy_discipline_id: "chem_pharma" },
  { id: "econ_soc", name: "经管与社科", short_name: "经管社科", monogram: "Soc", default_palette_id: "custom_7A4A48_B08A7E", exclusive_component_label: "实证回归三线表 + 路径图", legacy_discipline_id: "social_econ" },
];

const HOME_PREVIEW_CARDS: Array<{
  id: string;
  title: string;
  tag: string;
  desc: string;
  disc: DisciplineId;
  paradigm: ParadigmId;
  paletteId: string;
  accent: string;
  mockKpi: string;
  mockBars: number[];
}> = [
  {
    id: "project_report",
    title: "项目汇报",
    tag: "工程 / 产品",
    desc: "结构化要点、核心指标与进度甘特",
    disc: "cs_engineering",
    paradigm: "cs_eng",
    paletteId: "custom_2563EB_60A5FA",
    accent: "#2563EB",
    mockKpi: "94.6%",
    mockBars: [42, 64, 78, 96],
  },
  {
    id: "data_review",
    title: "数据复盘",
    tag: "分析 / 经管",
    desc: "原生三线表、对比柱图与趋势结论",
    disc: "social_econ",
    paradigm: "econ_soc",
    paletteId: "custom_2E475D_7D96A8",
    accent: "#2E475D",
    mockKpi: "+8.6%",
    mockBars: [35, 52, 68, 88],
  },
  {
    id: "defense_demo",
    title: "答辩演示",
    tag: "论文 / 课题",
    desc: "极简封面目录、流程图与实证展板",
    disc: "bio_life",
    paradigm: "life_med",
    paletteId: "custom_3A5B56_7E9E97",
    accent: "#0F766E",
    mockKpi: "p<0.001",
    mockBars: [28, 56, 74, 92],
  },
];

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
  const [moreMenuOpen, setMoreMenuOpen] = useState(false);
  const [settingsDrawerOpen, setSettingsDrawerOpen] = useState(false);
  const [inspectorOpen, setInspectorOpen] = useState(false);
  const [inspectorReq, setInspectorReq] = useState<{ tab: "v6studio" | "style" | "params" | "replace"; seq: number } | null>(null);
  // Homepage C-position composite input state
  const [quickInputText, setQuickInputText] = useState("");
  const [quickInputFile, setQuickInputFile] = useState<File | null>(null);
  const [quickDragging, setQuickDragging] = useState(false);
  const [importInitialText, setImportInitialText] = useState<string>("");
  const [importInitialFile, setImportInitialFile] = useState<File | null>(null);
  const [importStartInOutline, setImportStartInOutline] = useState<boolean>(false);
  const [splitterInitialFile, setSplitterInitialFile] = useState<File | null>(null);
  const quickFileInputRef = useRef<HTMLInputElement | null>(null);
  const styleMenuRef = useRef<HTMLDivElement | null>(null);
  const moreMenuRef = useRef<HTMLDivElement | null>(null);
  const [failedHomeThumbs, setFailedHomeThumbs] = useState<Record<string, boolean>>({});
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
  const [paletteBusy, setPaletteBusy] = useState(false);
  const [palettePendingId, setPalettePendingId] = useState<string | null>(null);
  const [paletteError, setPaletteError] = useState<string | null>(null);
  const [previewLoadingSlide, setPreviewLoadingSlide] = useState<number | null>(null);
  const [importBusy, setImportBusy] = useState(false);
  const [demoBusy, setDemoBusy] = useState(false);
  const [splitterBusy, setSplitterBusy] = useState(false);
  const [exportBusy, setExportBusy] = useState(false);
  const slidePreviewTimerRef = useRef<number | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!moreMenuOpen) return;
    const onDocDown = (ev: MouseEvent) => {
      if (moreMenuRef.current && !moreMenuRef.current.contains(ev.target as Node)) {
        setMoreMenuOpen(false);
      }
    };
    document.addEventListener("mousedown", onDocDown);
    return () => document.removeEventListener("mousedown", onDocDown);
  }, [moreMenuOpen]);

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
    if (!settingsDrawerOpen) return;
    const onKey = (ev: KeyboardEvent) => {
      if (ev.key === "Escape") {
        setSettingsDrawerOpen(false);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [settingsDrawerOpen]);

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
    setPreviewLoadingSlide(slideNo);
    try {
      const res = await renderSlideLayersPreview(curDeck, slideNo, layers);
      const key = `slide_${String(slideNo).padStart(2, "0")}`;
      setPreviewUrls((prev) => ({ ...prev, [key]: appendCacheBust(res.preview_url, Date.now()) }));
    } finally {
      setPreviewLoadingSlide((cur) => (cur === slideNo ? null : cur));
    }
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

  const handleUpdateSlide = (updatedSlide: SlideSpec, immediate = false) => {
    if (!deck) return;
    const isCoverSlide = updatedSlide.slide_type === "cover";
    // Atomically sync deck.meta title/subtitle for cover edits so stale closures never wipe meta!
    const rawNext: DeckSpec = {
      ...deck,
      meta: isCoverSlide
        ? {
            ...deck.meta,
            deck_title: updatedSlide.title,
            deck_subtitle: updatedSlide.takeaway,
          }
        : deck.meta,
      slides: deck.slides.map((s) => (s.slide_no === updatedSlide.slide_no ? updatedSlide : s)),
    };
    const { deck: syncedDeck, refSlideNo } = syncDeckReferenceSlide(rawNext);
    setDeck(syncedDeck);
    if (slidePreviewTimerRef.current !== null) {
      window.clearTimeout(slidePreviewTimerRef.current);
      slidePreviewTimerRef.current = null;
    }
    const runRefresh = () => {
      void refreshSlidePreview(syncedDeck, updatedSlide.slide_no, activeLayers);
      if (refSlideNo && refSlideNo !== updatedSlide.slide_no) {
        void refreshSlidePreview(syncedDeck, refSlideNo, activeLayers);
      }
    };
    if (immediate) {
      runRefresh();
    } else {
      slidePreviewTimerRef.current = window.setTimeout(runRefresh, 120);
    }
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
      slidePreviewTimerRef.current = null;
    }
    void refreshSlidePreview(nextDeck, coverNo, activeLayers);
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

  // Zero-config 1-click direct generation from homepage composite box (auto-match slide count, zero fake author/affiliation)
  const handleQuickDirectGenerate = async () => {
    const trimmed = quickInputText.trim();
    if (!trimmed && !quickInputFile) {
      trackFunnelEvent("open_studio_or_import");
      setImportStartInOutline(false);
      setLandingDiscipline("auto");
      setImportOpen(true);
      return;
    }
    trackFunnelEvent("open_studio_or_import");
    const defaultPack: TemplatePackId = selectedTemplatePackId || "editorial_precision";
    const defaultPal = selectedPaletteId || landingPaletteId || "custom_2563EB_60A5FA";
    const aff = formatAffiliationDisplay(institutionProfile) || "";
    const authorName = institutionProfile.author.trim() || "";
    try {
      if (quickInputFile) {
        const fd = new FormData();
        fd.append("file", quickInputFile);
        fd.append("author", authorName);
        fd.append("affiliation", aff);
        if (institutionProfile.advisor.trim()) fd.append("advisor", institutionProfile.advisor.trim());
        if (institutionProfile.dateStr.trim()) fd.append("date_str", institutionProfile.dateStr.trim());
        fd.append("scenario", institutionProfile.scenario || "defense");
        fd.append("target_slide_count", "0");
        fd.append("palette_id", defaultPal);
        fd.append("discipline", "auto");
        fd.append("template_pack_id", defaultPack);
        fd.append("design_style", "defense_modular");
        await handlePlanFile(fd);
        setQuickInputFile(null);
      } else {
        const firstLine = trimmed.split(/\r?\n/).find((l) => l.trim()) || "";
        const inferredTitle = firstLine.replace(/^#+\s*/, "").replace(/[*`]/g, "").trim().slice(0, 32) || "汇报演示";
        await handlePlanText({
          source_text: trimmed,
          deck_title: inferredTitle,
          author: authorName,
          affiliation: aff,
          advisor: institutionProfile.advisor.trim() || undefined,
          date_str: institutionProfile.dateStr.trim() || undefined,
          scenario: institutionProfile.scenario || "defense",
          target_slide_count: 0,
          palette_id: defaultPal,
          discipline: "auto",
          is_proposal: false,
          design_style: "defense_modular",
          template_pack_id: defaultPack,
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
    setPaletteBusy(true);
    setPalettePendingId(paletteId);
    setPaletteError(null);
    // Optimistically reflect palette selection so swatch highlight & HEX inputs sync immediately
    const optimisticDeck: DeckSpec = {
      ...deck,
      meta: { ...deck.meta, palette_id: paletteId },
    };
    setDeck(optimisticDeck);
    persistTemplateChoice(deck.meta.template_pack_id, paletteId);
    let timeoutId: number | null = null;
    try {
      const timeoutPromise = new Promise<never>((_, reject) => {
        timeoutId = window.setTimeout(() => reject(new Error("配色重绘超时，请稍后重试或直接关闭弹窗继续编辑")), 30000);
      });
      const res = await Promise.race([applyPaletteToDeck(optimisticDeck, paletteId, true), timeoutPromise]);
      const ts = Date.now();
      const bustedPreviews: Record<string, string> = {};
      for (const [k, u] of Object.entries(res.artifact_urls || {})) {
        bustedPreviews[k] = appendCacheBust(u, ts);
      }
      setDeck(res.deck_spec);
      setPreviewUrls((prev) => ({ ...prev, ...bustedPreviews }));
      setAssetUrls(bustAssetBundleMap(res.asset_urls || {}, ts));
      persistTemplateChoice(res.deck_spec.meta.template_pack_id, res.deck_spec.meta.palette_id);
      setPaletteOpen(false);
    } catch (err) {
      const msg = formatFriendlyError(err);
      setPaletteError(msg);
      setErrorMsg(msg);
    } finally {
      if (timeoutId !== null) window.clearTimeout(timeoutId);
      setPaletteBusy(false);
      setPalettePendingId(null);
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
  const landingPaletteId = landingPaletteOverride || "custom_2563EB_60A5FA";
  const landingAccent = landingPaletteOverride ? resolvePaletteAccent(landingPaletteOverride, palettes) : "#2563EB";
  const activeAccent = deck ? resolvePaletteAccent(deck.meta.palette_id, palettes) : landingAccent;

  const paradigmList = paradigms.length
    ? paradigms.map((p) => ({
        ...p,
        default_palette_id:
          p.id === "cs_eng" && p.default_palette_id?.toLowerCase() === "custom_465169_8f97ad"
            ? "custom_2563EB_60A5FA"
            : p.default_palette_id,
      }))
    : DEFAULT_PARADIGM_META;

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

      {/* Minimal Single-Row Topbar (strictly nowrap) */}
      <header
        className="studio-topbar"
        style={{
          position: "relative",
          zIndex: 40,
          height: 52,
          padding: "0 20px",
          background: "#FFFFFF",
          borderBottom: "1px solid var(--rule-hairline)",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          flexWrap: "nowrap",
          gap: 10,
          flexShrink: 0,
        }}
      >
        {/* Left Zone: Brand + Project Title (in workspace) */}
        <div style={{ display: "flex", alignItems: "center", gap: 10, minWidth: 0, flex: "1 1 auto", overflow: "hidden" }}>
          <button
            type="button"
            onClick={() => {
              setDeck(null);
              setInspectorOpen(false);
              setStyleMenuOpen(false);
              setMoreMenuOpen(false);
            }}
            style={{
              background: "transparent",
              border: "none",
              padding: 0,
              cursor: "pointer",
              display: "inline-flex",
              alignItems: "center",
              gap: 7,
              flexShrink: 0,
            }}
            title="返回首页"
          >
            <span
              style={{
                width: 22,
                height: 22,
                borderRadius: 6,
                background: activeAccent,
                color: "#FFFFFF",
                fontSize: 11.5,
                fontWeight: 700,
                display: "inline-flex",
                alignItems: "center",
                justifyContent: "center",
                letterSpacing: "-0.02em",
                flexShrink: 0,
              }}
            >
              A
            </span>
            <span style={{ fontSize: 15.5, fontWeight: 700, color: "#0F172A", letterSpacing: "-0.025em", whiteSpace: "nowrap" }}>
              Academic Studio
            </span>
          </button>

          {deck && (
            <>
              <span style={{ width: 1, height: 16, background: "#E2E8F0", flexShrink: 0 }} />
              <div style={{ display: "flex", alignItems: "center", gap: 7, minWidth: 0, flex: "1 1 auto", overflow: "hidden" }}>
                <span
                  title={deck.meta.deck_title}
                  style={{
                    fontSize: 13,
                    fontWeight: 600,
                    color: "#0F172A",
                    overflow: "hidden",
                    textOverflow: "ellipsis",
                    whiteSpace: "nowrap",
                    maxWidth: inspectorOpen ? 200 : 340,
                  }}
                >
                  {deck.meta.deck_title}
                </span>
                <span
                  style={{
                    fontSize: 11,
                    color: saveStatus === "saving" ? activeAccent : "#64748B",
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

        {/* Center Zone: Single-Line Context Actions (collapses secondary tools into ··· when right drawer is open) */}
        {deck ? (
          <div style={{ display: "flex", alignItems: "center", gap: 6, flexShrink: 0, flexWrap: "nowrap" }}>
            <div ref={styleMenuRef} style={{ position: "relative", display: "inline-flex" }}>
              <button
                type="button"
                onClick={() => setStyleMenuOpen((v) => !v)}
                className={`studio-btn-ghost ${styleMenuOpen || templateGalleryOpen || paletteOpen || brandingOpen ? "active" : ""}`}
                style={{ height: 32, padding: "0 10px", fontSize: 12, gap: 6, whiteSpace: "nowrap" }}
                title="切换模板、配色方案或机构校徽"
              >
                <span
                  style={{
                    width: 8,
                    height: 8,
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
                    top: "calc(100% + 6px)",
                    left: 0,
                    width: 214,
                    background: "#FFFFFF",
                    border: "1px solid #E2E8F0",
                    borderRadius: 10,
                    boxShadow: "0 12px 32px rgba(15, 23, 42, 0.12)",
                    padding: 5,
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
                    style={{ display: "flex", alignItems: "center", gap: 8, textAlign: "left", padding: "8px 10px", fontSize: 12, border: "none", background: "transparent", cursor: "pointer", borderRadius: 6, color: "#0F172A", fontWeight: 500 }}
                  >
                    <LayoutGrid size={13} style={{ color: activeAccent }} /> 模板库（5 套）
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setStyleMenuOpen(false);
                      setPaletteError(null);
                      setPaletteOpen(true);
                    }}
                    style={{ display: "flex", alignItems: "center", justifyContent: "space-between", textAlign: "left", padding: "8px 10px", fontSize: 12, border: "none", background: "transparent", cursor: "pointer", borderRadius: 6, color: "#0F172A", fontWeight: 500 }}
                  >
                    <span style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
                      <Palette size={13} style={{ color: activeAccent }} /> 配色方案
                    </span>
                    <span style={{ fontSize: 10.5, color: "#64748B" }}>{formatPaletteLabel(deck.meta.palette_id, palettes)}</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setStyleMenuOpen(false);
                      setBrandingOpen(true);
                    }}
                    style={{ display: "flex", alignItems: "center", gap: 8, textAlign: "left", padding: "8px 10px", fontSize: 12, border: "none", background: "transparent", cursor: "pointer", borderRadius: 6, color: "#0F172A", fontWeight: 500 }}
                  >
                    <Sparkles size={13} style={{ color: activeAccent }} /> 机构、校徽与署名
                  </button>
                </div>
              )}
            </div>
            {!inspectorOpen ? (
              <>
                <button
                  type="button"
                  onClick={() => {
                    trackFunnelEvent("open_studio_or_import");
                    setPaperFigureTab("v6studio");
                    setPaperFigureV6SubTab("charts");
                    setPaperFigureOpen(true);
                  }}
                  className={`studio-btn-ghost ${paperFigureOpen ? "active" : ""}`}
                  style={{ height: 32, padding: "0 10px", fontSize: 12, whiteSpace: "nowrap" }}
                >
                  绘图
                </button>
                <button
                  type="button"
                  onClick={() => setSplitterOpen(true)}
                  className={`studio-btn-ghost ${splitterOpen ? "active" : ""}`}
                  style={{ height: 32, padding: "0 10px", fontSize: 12, whiteSpace: "nowrap" }}
                >
                  拆图
                </button>
              </>
            ) : (
              <div ref={moreMenuRef} style={{ position: "relative", display: "inline-flex" }}>
                <button
                  type="button"
                  onClick={() => setMoreMenuOpen((v) => !v)}
                  className={`studio-btn-ghost ${moreMenuOpen ? "active" : ""}`}
                  style={{ height: 32, width: 32, padding: 0, justifyContent: "center" }}
                  title="更多工具（绘图 / 拆图）"
                  aria-label="更多工具"
                >
                  <MoreHorizontal size={15} />
                </button>
                {moreMenuOpen && (
                  <div
                    style={{
                      position: "absolute",
                      top: "calc(100% + 6px)",
                      right: 0,
                      width: 156,
                      background: "#FFFFFF",
                      border: "1px solid #E2E8F0",
                      borderRadius: 10,
                      boxShadow: "0 12px 32px rgba(15, 23, 42, 0.12)",
                      padding: 5,
                      zIndex: 75,
                      display: "flex",
                      flexDirection: "column",
                      gap: 2,
                    }}
                  >
                    <button
                      type="button"
                      onClick={() => {
                        setMoreMenuOpen(false);
                        setPaperFigureTab("v6studio");
                        setPaperFigureV6SubTab("charts");
                        setPaperFigureOpen(true);
                      }}
                      style={{ display: "flex", alignItems: "center", gap: 8, textAlign: "left", padding: "7px 10px", fontSize: 12, border: "none", background: "transparent", cursor: "pointer", borderRadius: 6, color: "#0F172A", fontWeight: 500 }}
                    >
                      <BarChart3 size={13} style={{ color: activeAccent }} /> 独立绘图
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        setMoreMenuOpen(false);
                        setSplitterOpen(true);
                      }}
                      style={{ display: "flex", alignItems: "center", gap: 8, textAlign: "left", padding: "7px 10px", fontSize: 12, border: "none", background: "transparent", cursor: "pointer", borderRadius: 6, color: "#0F172A", fontWeight: 500 }}
                    >
                      <Scissors size={13} style={{ color: activeAccent }} /> 组合图拆分
                    </button>
                  </div>
                )}
              </div>
            )}
          </div>
        ) : (
          <nav style={{ display: "flex", alignItems: "center", gap: 4, flexShrink: 0, flexWrap: "nowrap" }}>
            <button
              type="button"
              onClick={() => setTemplateGalleryOpen(true)}
              style={{ border: "none", background: templateGalleryOpen ? "#F1F5F9" : "transparent", color: "#334155", fontSize: 13, fontWeight: 500, padding: "6px 11px", borderRadius: 7, cursor: "pointer", whiteSpace: "nowrap" }}
            >
              模板
            </button>
            <button
              type="button"
              onClick={() => {
                trackFunnelEvent("open_studio_or_import");
                setPaperFigureTab("v6studio");
                setPaperFigureV6SubTab("charts");
                setPaperFigureOpen(true);
              }}
              style={{ border: "none", background: paperFigureOpen ? "#F1F5F9" : "transparent", color: "#334155", fontSize: 13, fontWeight: 500, padding: "6px 11px", borderRadius: 7, cursor: "pointer", whiteSpace: "nowrap" }}
            >
              绘图
            </button>
            <button
              type="button"
              onClick={() => setSplitterOpen(true)}
              style={{ border: "none", background: splitterOpen ? "#F1F5F9" : "transparent", color: "#334155", fontSize: 13, fontWeight: 500, padding: "6px 11px", borderRadius: 7, cursor: "pointer", whiteSpace: "nowrap" }}
            >
              拆图
            </button>
          </nav>
        )}

        {/* Right Zone: Primary Actions + Settings Drawer Trigger */}
        <div style={{ display: "flex", alignItems: "center", justifyContent: "flex-end", gap: 6, flex: "0 0 auto", flexShrink: 0, flexWrap: "nowrap" }}>
          {!isHostedAiActive(aiConfig) && (
            <button
              type="button"
              className="studio-btn-ghost"
              style={{ height: 32, borderColor: `${activeAccent}44`, color: activeAccent, fontWeight: 600, fontSize: 12, padding: "0 11px", whiteSpace: "nowrap" }}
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
                style={{ height: 32, padding: "0 11px", fontSize: 12, whiteSpace: "nowrap" }}
                onClick={() => {
                  trackFunnelEvent("open_studio_or_import");
                  setImportStartInOutline(false);
                  setLandingDiscipline(deck.meta.discipline || "auto");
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
                style={{ height: 32, padding: "0 13px", fontSize: 12, background: activeAccent, whiteSpace: "nowrap" }}
              >
                导出
              </button>
            </>
          )}
          <button
            type="button"
            onClick={() => setSettingsDrawerOpen((v) => !v)}
            className={`studio-btn-ghost ${settingsDrawerOpen ? "active" : ""}`}
            style={{ height: 32, padding: "0 10px", gap: 5, fontSize: 12, whiteSpace: "nowrap" }}
            title="模型设置、配色、机构署名与工程文件"
          >
            <Settings size={13} />
            <span>设置</span>
            {isCloudAiActive(aiConfig) && (
              <span style={{ width: 6, height: 6, borderRadius: 99, background: "#10B981", display: "inline-block" }} />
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
            auditReport={buildResult?.audit_report || null}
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
            previewLoading={previewLoadingSlide === currentSlide.slide_no}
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
        <main style={{ flex: 1, overflowY: "auto", background: "#F8FAFC", display: "flex", flexDirection: "column" }}>
          <div
            className="editorial-fade-in"
            style={{
              width: "100%",
              maxWidth: 860,
              margin: "0 auto",
              padding: "28px 24px 20px",
              flex: 1,
              display: "flex",
              flexDirection: "column",
              gap: 20,
            }}
          >
            {/* Centered Compact Headline + Plain-Language Subtitle */}
            <div style={{ textAlign: "center", display: "flex", flexDirection: "column", alignItems: "center", gap: 8 }}>
              <h1
                style={{
                  margin: 0,
                  fontSize: "clamp(26px, 2.7vw, 34px)",
                  lineHeight: 1.22,
                  fontWeight: 700,
                  letterSpacing: "-0.025em",
                  color: "#0F172A",
                }}
              >
                把文档和数据，快速变成干净的 PPT
              </h1>
              <p style={{ margin: 0, fontSize: 14, color: "#475569", lineHeight: 1.55, maxWidth: 580 }}>
                粘贴文字或拖入 Word / PDF，无需配置 AI，直接导出原生可编辑 PPTX。
              </p>
            </div>

            {/* C-Position Rounded Composite Input & Drag-Drop Card */}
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
                background: quickDragging ? "#EFF6FF" : "#FFFFFF",
                border: quickDragging ? `2px dashed ${landingAccent}` : "1px solid #CBD5E1",
                borderRadius: 14,
                padding: "12px 16px 12px",
                boxShadow: "0 4px 20px rgba(15, 23, 42, 0.04)",
                display: "flex",
                flexDirection: "column",
                gap: 10,
                transition: "border-color 140ms ease, background 140ms ease, box-shadow 140ms ease",
              }}
            >
              {/* Optional Lightweight Single-Line Draft Recovery at Top-Right of Input Box */}
              {showInlineDraftLink && savedDraft && (
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "flex-end",
                    gap: 8,
                    fontSize: 11.5,
                    paddingBottom: 4,
                    borderBottom: "1px solid #F1F5F9",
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
                      gap: 4,
                      maxWidth: "82%",
                    }}
                    title={`恢复上次草稿：${savedDraft.title}`}
                  >
                    <RotateCcw size={11} style={{ flexShrink: 0 }} />
                    <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                      恢复上次草稿 · {truncateBalancedTitle(savedDraft.title, 20)}（{formatSavedClock(savedDraft.savedAt)}）
                    </span>
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      void clearLatestDraft();
                      setSavedDraft(null);
                      setOfflineDraftDismissed(true);
                    }}
                    style={{ border: "none", background: "transparent", color: "#94A3B8", cursor: "pointer", fontSize: 11, padding: 0 }}
                  >
                    忽略
                  </button>
                </div>
              )}

              <textarea
                rows={5}
                value={quickInputText}
                onChange={(e) => setQuickInputText(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
                    e.preventDefault();
                    void handleQuickDirectGenerate();
                  }
                }}
                placeholder={"直接粘贴汇报正文、Markdown 表格或提纲（支持 ## 标题与 | 表格 |）…\n也可直接拖入 Word (.docx)、PDF，或拖入组合图自动拆分"}
                style={{
                  width: "100%",
                  border: "none",
                  outline: "none",
                  resize: "none",
                  background: "transparent",
                  fontSize: 13.5,
                  lineHeight: 1.65,
                  color: "#0F172A",
                  fontFamily: "inherit",
                  minHeight: 108,
                }}
              />

              {quickInputFile && (
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    gap: 8,
                    padding: "6px 10px",
                    borderRadius: 8,
                    background: "#EFF6FF",
                    border: "1px solid #BFDBFE",
                    fontSize: 12,
                    color: "#0F172A",
                  }}
                >
                  <span style={{ display: "inline-flex", alignItems: "center", gap: 6, minWidth: 0, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                    <FileText size={13} style={{ color: landingAccent, flexShrink: 0 }} />
                    <span style={{ overflow: "hidden", textOverflow: "ellipsis", fontWeight: 500 }}>{quickInputFile.name}</span>
                    <span style={{ color: "#64748B", fontSize: 11 }}>
                      ({(quickInputFile.size / 1024).toFixed(0)} KB)
                    </span>
                  </span>
                  <button
                    type="button"
                    aria-label="移除文件"
                    onClick={() => setQuickInputFile(null)}
                    style={{ border: "none", background: "transparent", color: "#64748B", cursor: "pointer", padding: 2, display: "inline-flex" }}
                  >
                    <X size={13} />
                  </button>
                </div>
              )}

              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8, paddingTop: 8, borderTop: "1px solid #F1F5F9" }}>
                <div style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                  <button
                    type="button"
                    className="studio-btn-ghost"
                    style={{ height: 34, padding: "0 12px", fontSize: 12, gap: 6, borderRadius: 8 }}
                    onClick={() => quickFileInputRef.current?.click()}
                  >
                    <Upload size={13} /> 上传 Word / PDF / 图片
                  </button>
                  <button
                    type="button"
                    className="studio-btn-ghost"
                    style={{ height: 34, padding: "0 10px", fontSize: 12, gap: 5, borderRadius: 8, color: "#475569" }}
                    onClick={() => setBrandingOpen(true)}
                  >
                    机构署名
                    {(hasCustomLogo(institutionProfile) || Boolean(institutionProfile.universityZh.trim())) && (
                      <span style={{ width: 6, height: 6, borderRadius: 99, background: landingAccent, display: "inline-block" }} />
                    )}
                  </button>
                </div>

                <div style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
                  {(quickInputText.trim() || quickInputFile) && (
                    <button
                      type="button"
                      className="studio-btn-ghost"
                      style={{ height: 34, padding: "0 12px", fontSize: 12.5, borderRadius: 8 }}
                      onClick={() => {
                        setImportInitialText(quickInputText);
                        setImportInitialFile(quickInputFile);
                        setImportStartInOutline(true);
                        setLandingDiscipline("auto");
                        setImportOpen(true);
                      }}
                    >
                      先看大纲
                    </button>
                  )}
                  <button
                    type="button"
                    disabled={importBusy}
                    onClick={() => void handleQuickDirectGenerate()}
                    className="studio-btn-dark"
                    style={{
                      height: 36,
                      padding: "0 18px",
                      fontSize: 13,
                      fontWeight: 600,
                      borderRadius: 8,
                      background: landingAccent,
                      gap: 6,
                    }}
                  >
                    <Sparkles size={13} />
                    {importBusy ? "生成中..." : "一键出 PPT"}
                  </button>
                </div>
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

            {/* 3 Clear Horizontal Functional Shortcuts */}
            <div style={{ display: "grid", gridTemplateColumns: "repeat(3, minmax(0, 1fr))", gap: 10 }}>
              {[
                {
                  icon: <FileText size={15} style={{ color: landingAccent }} />,
                  title: "文稿一键出 PPT",
                  desc: "忠于原文自动分页，支持表格直转",
                  onClick: () => {
                    trackFunnelEvent("open_studio_or_import");
                    setImportInitialText(quickInputText);
                    setImportInitialFile(quickInputFile);
                    setImportStartInOutline(false);
                    setLandingDiscipline("auto");
                    setImportOpen(true);
                  },
                },
                {
                  icon: <BarChart3 size={15} style={{ color: landingAccent }} />,
                  title: "数据快速画图",
                  desc: "粘贴数据 10 秒出统计图直接下载",
                  onClick: () => {
                    trackFunnelEvent("open_studio_or_import");
                    setPaperFigureTab("v6studio");
                    setPaperFigureV6SubTab("charts");
                    setPaperFigureOpen(true);
                  },
                },
                {
                  icon: <Scissors size={15} style={{ color: landingAccent }} />,
                  title: "组合图一键拆开",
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
                    gap: 10,
                    padding: "11px 13px",
                    background: "#FFFFFF",
                    border: "1px solid #E2E8F0",
                    borderRadius: 10,
                    cursor: "pointer",
                    textAlign: "left",
                  }}
                >
                  <div
                    style={{
                      width: 32,
                      height: 32,
                      borderRadius: 8,
                      background: "#EFF6FF",
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                      flexShrink: 0,
                    }}
                  >
                    {item.icon}
                  </div>
                  <div style={{ minWidth: 0, flex: 1 }}>
                    <div style={{ fontSize: 13, fontWeight: 600, color: "#0F172A", lineHeight: 1.3 }}>
                      {item.title}
                    </div>
                    <div style={{ fontSize: 11.5, color: "#64748B", marginTop: 2, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                      {item.desc}
                    </div>
                  </div>
                </button>
              ))}
            </div>

            {/* Lower Section: 3 Clean Static Finished-Deck Preview Thumbnails */}
            <section style={{ display: "flex", flexDirection: "column", gap: 10, marginTop: 4 }}>
              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", fontSize: 12 }}>
                <span style={{ fontWeight: 600, color: "#334155" }}>
                  成品示例 · 点击直接体验编辑
                </span>
                <div style={{ display: "inline-flex", alignItems: "center", gap: 14 }}>
                  <button
                    type="button"
                    onClick={() => projectFileInputRef.current?.click()}
                    style={{ border: "none", background: "transparent", padding: 0, cursor: "pointer", color: "#64748B", fontSize: 12, display: "inline-flex", alignItems: "center", gap: 4 }}
                  >
                    <FolderOpen size={12} /> 打开本地工程
                  </button>
                  <button
                    type="button"
                    onClick={() => setTemplateGalleryOpen(true)}
                    style={{ border: "none", background: "transparent", padding: 0, cursor: "pointer", color: landingAccent, fontWeight: 500, fontSize: 12 }}
                  >
                    浏览全部模板 →
                  </button>
                </div>
              </div>

              <div style={{ display: "grid", gridTemplateColumns: "repeat(3, minmax(0, 1fr))", gap: 14 }}>
                {HOME_PREVIEW_CARDS.map((card) => {
                  const pPlate = paradigmPlates.find((p) => p.paradigm_id === card.paradigm);
                  const sPlate = showcasePlates.find((s) => s.discipline_id === card.disc);
                  const thumbUrl = pPlate?.preview_url || sPlate?.preview_url || "";
                  const imgFailed = Boolean(failedHomeThumbs[card.id]);
                  return (
                    <button
                      key={card.id}
                      type="button"
                      disabled={demoBusy}
                      className="home-preview-card"
                      onClick={() => {
                        setActiveParadigm(card.paradigm);
                        setActiveLandingDisc(card.disc);
                        void handleLoadDisciplineDemo(card.disc, card.paletteId);
                      }}
                      style={{
                        border: "1px solid #E2E8F0",
                        borderRadius: 11,
                        background: "#FFFFFF",
                        padding: 0,
                        overflow: "hidden",
                        textAlign: "left",
                        cursor: demoBusy ? "wait" : "pointer",
                        display: "flex",
                        flexDirection: "column",
                      }}
                    >
                      {/* 16:9 Thumbnail Stage: crisp miniature slide fallback underneath real PNG */}
                      <div
                        style={{
                          position: "relative",
                          width: "100%",
                          aspectRatio: "16 / 9",
                          background: "#FFFFFF",
                          borderBottom: "1px solid #F1F5F9",
                          overflow: "hidden",
                        }}
                      >
                        {/* Always-rendered miniature static slide wireframe fallback */}
                        <div style={{ position: "absolute", inset: 0, display: "flex", flexDirection: "column", background: "#FFFFFF" }}>
                          <div style={{ height: "15%", background: card.accent, padding: "0 10px", display: "flex", alignItems: "center", justifyContent: "space-between" }}>
                            <span style={{ width: "38%", height: 5, borderRadius: 3, background: "rgba(255,255,255,0.9)" }} />
                            <div style={{ display: "flex", gap: 4 }}>
                              <span style={{ width: 16, height: 4, borderRadius: 2, background: "rgba(255,255,255,0.45)" }} />
                              <span style={{ width: 16, height: 4, borderRadius: 2, background: "rgba(255,255,255,0.85)" }} />
                            </div>
                          </div>
                          <div style={{ flex: 1, padding: "10px 12px", display: "grid", gridTemplateColumns: "0.95fr 1.05fr", gap: 8 }}>
                            <div style={{ display: "flex", flexDirection: "column", gap: 5, justifyContent: "center" }}>
                              <div style={{ fontSize: 15, fontWeight: 700, color: card.accent, lineHeight: 1.1 }}>{card.mockKpi}</div>
                              <div style={{ height: 4, width: "90%", borderRadius: 2, background: "#CBD5E1" }} />
                              <div style={{ height: 4, width: "74%", borderRadius: 2, background: "#E2E8F0" }} />
                              <div style={{ height: 4, width: "82%", borderRadius: 2, background: "#E2E8F0" }} />
                            </div>
                            <div style={{ background: "#F8FAFC", border: "1px solid #E2E8F0", borderRadius: 5, padding: "8px 8px 5px", display: "flex", alignItems: "flex-end", gap: 5 }}>
                              {card.mockBars.map((bh, bi) => (
                                <div
                                  key={bi}
                                  style={{
                                    flex: 1,
                                    height: `${bh}%`,
                                    borderRadius: "2px 2px 0 0",
                                    background: card.accent,
                                    opacity: bi === card.mockBars.length - 1 ? 1 : 0.28 + bi * 0.18,
                                  }}
                                />
                              ))}
                            </div>
                          </div>
                        </div>

                        {thumbUrl && !imgFailed && (
                          <img
                            src={thumbUrl}
                            alt={card.title}
                            loading="lazy"
                            onError={() => setFailedHomeThumbs((prev) => ({ ...prev, [card.id]: true }))}
                            style={{
                              position: "absolute",
                              inset: 0,
                              width: "100%",
                              height: "100%",
                              objectFit: "cover",
                              display: "block",
                              background: "#FFFFFF",
                            }}
                          />
                        )}
                      </div>

                      <div style={{ padding: "9px 12px", display: "flex", flexDirection: "column", gap: 2 }}>
                        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 6 }}>
                          <span style={{ fontSize: 12.5, fontWeight: 600, color: "#0F172A" }}>{card.title}</span>
                          <span style={{ fontSize: 10.5, color: "#64748B", background: "#F1F5F9", padding: "1px 6px", borderRadius: 4 }}>
                            {card.tag}
                          </span>
                        </div>
                        <span style={{ fontSize: 11, color: "#64748B", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                          {card.desc}
                        </span>
                      </div>
                    </button>
                  );
                })}
              </div>
            </section>

            {/* Clean Quiet Footer */}
            <footer
              style={{
                marginTop: "auto",
                paddingTop: 12,
                borderTop: "1px solid #E2E8F0",
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                fontSize: 11.5,
                color: "#64748B",
              }}
            >
              <span>本地解析免费可用 · 校徽与草稿仅存浏览器 · 原生可编辑 PPTX</span>
              <span>Academic Studio</span>
            </footer>
          </div>
        </main>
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
        initialShowOutline={importStartInOutline}
        onConsumeInitialDraft={() => {
          setImportInitialText("");
          setImportInitialFile(null);
          setImportStartInOutline(false);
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
        busy={paletteBusy}
        pendingPaletteId={palettePendingId}
        errorMessage={paletteError}
        onClose={() => {
          setPaletteError(null);
          setPaletteOpen(false);
        }}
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
