import React, { useEffect, useRef, useState } from "react";
import {
  BarChart3,
  Eye,
  FileText,
  FolderOpen,
  Home,
  LayoutGrid,
  MoreHorizontal,
  Palette,
  Presentation,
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
  fetchTemplateShowcaseGrid,
  formatFriendlyError,
  planDeck,
  planDeckFromFile,
  regenerateFigure,
  renderSlideLayersPreview,
  selectOrRefineFigure,
  syncWordToPptx,
  uploadCustomFigure,
  type TemplateShowcaseGridItem,
} from "./api/client";
import {
  fetchV6Paradigms,
  trackFunnelEvent,
} from "./api/v6Client";
import { AdminCodesPage } from "./components/AdminCodesPage";
import { ResearchCompanionModal } from "./components/ResearchCompanionModal";
import { deriveUniversityMonogram } from "./utils/universitySearch";
import { recordResearchMilestone } from "./utils/researchCompanion";
import type { V6ParadigmInfo, V6PlanDonePayload } from "./api/v6Client";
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
import {
  NATURE_TEMPLATES_10,
  QUICK_FILL_PROMPTS,
  type NatureTemplateItem,
} from "./data/curatedExamples";
import { PortalHomeView, type WorkspaceMode } from "./components/PortalHomeView";
import { TemplateVectorThumbnail } from "./components/SlideVectorThumbnail";
import { preloadSlideImage } from "./components/SmoothSlideImage";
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
  { id: "cs_eng", name: "计算、AI 与工程", short_name: "计算 AI", monogram: "AI", default_palette_id: "custom_3C5488_E64B35", exclusive_component_label: "原生架构图 + 消融对比表", legacy_discipline_id: "cs_engineering" },
  { id: "life_med", name: "生命科学与医学", short_name: "生医", monogram: "Bio", default_palette_id: "custom_00A087_4DBBD5", exclusive_component_label: "荧光洗图保比例尺 + 分布图", legacy_discipline_id: "bio_life" },
  { id: "chem_mat", name: "化学、药学与材料", short_name: "化材", monogram: "Chem", default_palette_id: "custom_3C5488_4DBBD5", exclusive_component_label: "反应式结构 + 条件筛选表", legacy_discipline_id: "chem_pharma" },
  { id: "econ_soc", name: "经管与社科", short_name: "经管社科", monogram: "Soc", default_palette_id: "custom_E64B35_F39B7F", exclusive_component_label: "实证回归三线表 + 路径图", legacy_discipline_id: "social_econ" },
];

export function App() {
  const [palettes, setPalettes] = useState<PaletteInfo[]>([]);
  const [archetypes, setArchetypes] = useState<ArchetypeInfo[]>([]);
  const [disciplines, setDisciplines] = useState<DisciplineInfo[]>(FALLBACK_DISCIPLINES);
  const [originPresets, setOriginPresets] = useState<OriginPresetInfo[]>([]);
  const [mechModes, setMechModes] = useState<MechModeInfo[]>([]);
  const [paradigms, setParadigms] = useState<V6ParadigmInfo[]>([]);
  const [activeWorkspace, setActiveWorkspace] = useState<WorkspaceMode>("home");
  const [splitterSubMode, setSplitterSubMode] = useState<"split" | "washer" | "collage">("split");
  const [plottingSubMode, setPlottingSubMode] = useState<"v6studio" | "paper">("v6studio");
  const [showcasePacks, setShowcasePacks] = useState<TemplateShowcaseGridItem[]>([]);
  const [showcaseLoading, setShowcaseLoading] = useState<boolean>(true);
  const [galleryInitialTpl, setGalleryInitialTpl] = useState<NatureTemplateItem | null>(null);
  const [pptTemplateFilter, setPptTemplateFilter] = useState<"all" | "flagship" | "classic">("all");
  const [brokenCardThumbs, setBrokenCardThumbs] = useState<Record<string, boolean>>({});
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
  const [companionOpen, setCompanionOpen] = useState(false);
  const [companionTab, setCompanionTab] = useState<"fortune" | "review" | "wx">("fortune");
  const [milestoneToast, setMilestoneToast] = useState<{ warmNote: string } | null>(null);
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
        [
          "editorial_precision",
          "modular_defense",
          "executive_minimal",
          "journal_2026_tabs",
          "sidebar_arch_curve",
          "glassmorphism_lumen",
          "morandi_atelier",
          "bento_grid_pro",
          "journal_spine_editorial",
          "consulting_mental_models",
        ].includes(raw)
      ) {
        return raw as TemplatePackId;
      }
    } catch {
      // ignore
    }
    return "journal_spine_editorial";
  });
  const [hasUserEditedDeck, setHasUserEditedDeck] = useState(false);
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
  const [splitterBusy, setSplitterBusy] = useState(false);
  const [exportBusy, setExportBusy] = useState(false);
  const [activeTemplateVariant, setActiveTemplateVariant] = useState<string>("");
  const slidePreviewTimerRef = useRef<number | null>(null);
  const previewAbortMapRef = useRef<Map<number, AbortController>>(new Map());
  const deckEpochRef = useRef<number>(0);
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
    let timer: number | undefined;
    const onMilestone = (ev: Event) => {
      const detail = (ev as CustomEvent<{ warmNote?: string }>).detail;
      if (!detail?.warmNote) return;
      setMilestoneToast({ warmNote: detail.warmNote });
      if (timer) window.clearTimeout(timer);
      timer = window.setTimeout(() => setMilestoneToast(null), 6000);
    };
    window.addEventListener("academic-milestone", onMilestone);
    return () => {
      window.removeEventListener("academic-milestone", onMilestone);
      if (timer) window.clearTimeout(timer);
    };
  }, []);

  useEffect(() => {
    if (isAdminRoute) return;
    trackFunnelEvent("home_visit");
    Promise.allSettled([
      fetchPalettes(),
      fetchArchetypes(),
      fetchDisciplines(),
      fetchHealth(),
      fetchV6Paradigms(),
      loadLatestDraft(),
      loadInstitutionProfile(),
    ]).then(([palsRes, archsRes, discRes, healthRes, v6MetaRes, draftRes, profileRes]) => {
      if (palsRes.status === "fulfilled") setPalettes(palsRes.value);
      if (archsRes.status === "fulfilled") setArchetypes(archsRes.value);
      if (discRes.status === "fulfilled") {
        if (discRes.value.disciplines?.length) setDisciplines(discRes.value.disciplines);
        setOriginPresets(discRes.value.origin_presets || []);
        setMechModes(discRes.value.mech_modes || []);
      }
      if (healthRes.status === "fulfilled") setHealthInfo(healthRes.value);
      if (v6MetaRes.status === "fulfilled" && v6MetaRes.value.paradigms?.length) {
        setParadigms(v6MetaRes.value.paradigms);
      }
      if (draftRes.status === "fulfilled" && draftRes.value && draftRes.value.unexported !== false) {
        setSavedDraft(draftRes.value);
      }
      if (profileRes.status === "fulfilled" && profileRes.value) {
        setInstitutionProfile(profileRes.value);
      }
      // Load real V9.0 rendered template covers & 20-page gallery cache immediately
      fetchTemplateShowcaseGrid("general")
        .then((res) => {
          if (res?.packs?.length) setShowcasePacks(res.packs);
        })
        .catch(() => {})
        .finally(() => setShowcaseLoading(false));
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

  // Preload current neighbors immediately and progressively warm all slides for 0ms outline jumps
  useEffect(() => {
    if (!deck) return;
    const neighbors = [selectedSlideNo - 1, selectedSlideNo + 1, selectedSlideNo + 2];
    for (const n of neighbors) {
      preloadSlideImage(previewUrls[`slide_${String(n).padStart(2, "0")}`]);
    }
    const timer = window.setTimeout(() => {
      for (const sl of deck.slides) {
        preloadSlideImage(previewUrls[`slide_${String(sl.slide_no).padStart(2, "0")}`]);
      }
    }, 120);
    return () => window.clearTimeout(timer);
  }, [deck, selectedSlideNo, previewUrls]);

  // If current slide PNG isn't in previewUrls yet (e.g. fast template switch), render it on demand
  useEffect(() => {
    if (!deck) return;
    const key = `slide_${String(selectedSlideNo).padStart(2, "0")}`;
    if (previewUrls[key]) return;
    if (previewLoadingSlide === selectedSlideNo) return;
    void refreshSlidePreview(deck, selectedSlideNo, activeLayers);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [deck?.meta.deck_id, deck?.meta.template_pack_id, deck?.meta.design_style, deck?.meta.palette_id, selectedSlideNo, previewUrls]);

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

  const abortPendingPreviews = () => {
    deckEpochRef.current += 1;
    for (const ctrl of previewAbortMapRef.current.values()) {
      ctrl.abort();
    }
    previewAbortMapRef.current.clear();
  };

  const refreshSlidePreview = async (curDeck: DeckSpec, slideNo: number, layers: string[]) => {
    const prevCtrl = previewAbortMapRef.current.get(slideNo);
    if (prevCtrl) prevCtrl.abort();
    const ctrl = new AbortController();
    previewAbortMapRef.current.set(slideNo, ctrl);
    const epoch = deckEpochRef.current;

    setPreviewLoadingSlide(slideNo);
    try {
      const res = await renderSlideLayersPreview(curDeck, slideNo, layers, ctrl.signal);
      if (ctrl.signal.aborted || deckEpochRef.current !== epoch) return;
      const key = `slide_${String(slideNo).padStart(2, "0")}`;
      const nextUrl = appendCacheBust(res.preview_url, Date.now());
      preloadSlideImage(nextUrl);
      setPreviewUrls((prev) => ({ ...prev, [key]: nextUrl }));
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") return;
      if (err instanceof Error && err.name === "AbortError") return;
      throw err;
    } finally {
      if (previewAbortMapRef.current.get(slideNo) === ctrl) {
        previewAbortMapRef.current.delete(slideNo);
      }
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
      setHasUserEditedDeck(true);
      setDeck(res.deck_spec);
      setPreviewUrls(res.artifact_urls);
      setAssetUrls(res.asset_urls);
      setSelectedSlideNo(res.deck_spec.slides[0]?.slide_no || 1);
      setImportOpen(false);
      setInspectorOpen(false);
      setOfflineDraftDismissed(true);
      setBuildResult(null);
      setActiveWorkspace("ppt");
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

  const handlePlanFile = async (fd: FormData, signal?: AbortSignal) => {
    setImportBusy(true);
    setErrorMsg(null);
    try {
      const res = await planDeckFromFile(fd, signal);
      setHasUserEditedDeck(true);
      setDeck(res.deck_spec);
      setPreviewUrls(res.artifact_urls);
      setAssetUrls(res.asset_urls);
      setSelectedSlideNo(res.deck_spec.slides.find((s) => s.slide_type === "content")?.slide_no || 1);
      setImportOpen(false);
      setInspectorOpen(false);
      setOfflineDraftDismissed(true);
      setBuildResult(null);
      setActiveWorkspace("ppt");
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
    setHasUserEditedDeck(true);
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
    setHasUserEditedDeck(true);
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
      setSplitterSubMode("split");
      setActiveWorkspace("splitter");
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
    const defaultPack: TemplatePackId = selectedTemplatePackId || "journal_spine_editorial";
    const defaultPal = selectedPaletteId || landingPaletteId || "custom_3C5488_E64B35";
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

  const handleUpdateCoverTemplate = async (choice: CoverTemplateId | "swiss_frameless") => {
    if (!deck || !currentSlide) return;
    const isSwiss = choice === "swiss_frameless";
    const nextCoverTpl: CoverTemplateId = isSwiss
      ? (deck.meta.cover_template || "hero_band_bottom_bar")
      : choice;
    const nextDesignStyle = isSwiss
      ? "zero_fill_frameless"
      : deck.meta.design_style === "zero_fill_frameless"
        ? (deck.meta.template_pack_id === "executive_minimal" ? "consulting_editorial" : "defense_modular")
        : deck.meta.design_style;
    const nextVisualTheme = isSwiss
      ? "classic_white"
      : nextCoverTpl === "cover_glass_aurora"
        ? "glassmorphism"
        : nextCoverTpl === "cover_morandi_editorial"
          ? "morandi_editorial"
          : nextCoverTpl === "cover_bento_mosaic"
            ? "bento_grid"
            : nextCoverTpl === "cover_journal_spine"
              ? "journal_spine"
              : nextCoverTpl === "cover_consulting_model"
                ? "consulting_watermark"
                : "classic_white";
    const nextDeck: DeckSpec = {
      ...deck,
      meta: {
        ...deck.meta,
        cover_template: nextCoverTpl,
        design_style: nextDesignStyle,
        visual_theme: nextVisualTheme,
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
        timeoutId = window.setTimeout(() => reject(new Error("配色同步超时，请稍后重试或直接关闭弹窗继续编辑")), 60000);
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

  const handleSkeletonLoaded = (
    res: {
      deck_spec: DeckSpec;
      artifact_urls: Record<string, string>;
      asset_urls: Record<string, AssetUrlBundle>;
    },
    tpl?: NatureTemplateItem,
  ) => {
    abortPendingPreviews();
    setActiveTemplateVariant(tpl?.templateVariant || "");
    setHasUserEditedDeck(false);
    const ts = Date.now();
    const bustedPreviews: Record<string, string> = {};
    for (const [k, u] of Object.entries(res.artifact_urls || {})) {
      bustedPreviews[k] = appendCacheBust(u, ts);
    }
    const skipProfileInject =
      Boolean(res.deck_spec.meta?.is_synthetic_demo) ||
      res.deck_spec.meta?.content_source === "template_demo";
    const hydrated = skipProfileInject
      ? res.deck_spec
      : mergeProfileIntoDeckMeta(res.deck_spec, institutionProfile, false);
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
    setActiveWorkspace("ppt");
    if (metaChanged) {
      for (const sl of hydrated.slides) {
        if (sl.slide_type === "cover" || sl.slide_type === "toc" || sl.slide_type === "part_divider" || sl.slide_type === "closing") {
          void refreshSlidePreview(hydrated, sl.slide_no, activeLayers);
        }
      }
    }
  };

  const handlePackApplied = (
    res: {
      deck_spec: DeckSpec;
      artifact_urls: Record<string, string>;
      asset_urls: Record<string, AssetUrlBundle>;
      pending_slides?: number[];
    },
    tpl?: NatureTemplateItem,
  ) => {
    abortPendingPreviews();
    setActiveTemplateVariant(tpl?.templateVariant || "");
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
      recordResearchMilestone("pptx", deck.meta.deck_title, {
        fileUrl: res.is_memory_blob ? undefined : res.pptx_url,
      });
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
    setActiveWorkspace("ppt");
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
      setActiveWorkspace("ppt");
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
    setActiveWorkspace("ppt");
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
      setActiveWorkspace("ppt");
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
  const landingPaletteId = landingPaletteOverride || "custom_3C5488_E64B35";
  const uiPrimary = "#111827";
  const activeSlideSwatch = deck ? resolvePaletteAccent(deck.meta.palette_id, palettes) : "#3C5488";

  const activeSelectedTpl =
    NATURE_TEMPLATES_10.find((t) => t.backendPackId === selectedTemplatePackId) || NATURE_TEMPLATES_10[8];
  const showcaseByPackId: Record<string, TemplateShowcaseGridItem> = {};
  for (const p of showcasePacks) {
    showcaseByPackId[p.id] = p;
  }
  const activeTplMeta = showcaseByPackId[activeSelectedTpl.backendPackId];
  const activeTplThumbUrl = activeTplMeta?.cover_slide?.thumb_url || activeTplMeta?.cover_slide?.preview_url || "";
  const flagshipList = NATURE_TEMPLATES_10.filter((t) => t.code >= "06");
  const classicList = NATURE_TEMPLATES_10.filter((t) => t.code <= "05");

  const paradigmList = paradigms.length
    ? paradigms.map((p) => ({
        ...p,
        default_palette_id:
          p.id === "cs_eng"
            ? "custom_3C5488_E64B35"
            : p.default_palette_id,
      }))
    : DEFAULT_PARADIGM_META;

  const showInlineDraftLink = !deck && Boolean(savedDraft) && !offlineDraftDismissed;

  if (isAdminRoute) {
    return <AdminCodesPage />;
  }

  return (
    <div className="app-root-shell">
      {/* Unified Frosted Minimalist Topbar (Apple Graphite Light) */}
      <header
        className="studio-topbar"
        style={{
          position: "sticky",
          top: 0,
          zIndex: 40,
          height: 58,
          padding: "0 24px",
          background: "rgba(255, 255, 255, 0.86)",
          backdropFilter: "blur(16px)",
          WebkitBackdropFilter: "blur(16px)",
          borderBottom: "1px solid rgba(15, 23, 42, 0.08)",
          display: "grid",
          gridTemplateColumns: "minmax(0, 1fr) auto minmax(0, 1fr)",
          alignItems: "center",
          gap: 12,
          flexShrink: 0,
        }}
      >
        {/* Left Zone: Brand + Context */}
        <div style={{ display: "flex", alignItems: "center", gap: 10, minWidth: 0, overflow: "hidden" }}>
          <button
            type="button"
            onClick={() => {
              setActiveWorkspace("home");
              setInspectorOpen(false);
              setSettingsDrawerOpen(false);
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
            title="返回桌面门户"
          >
            <span
              className="font-masthead"
              style={{
                fontSize: 20,
                fontWeight: 700,
                color: "#111827",
                letterSpacing: "-0.03em",
                lineHeight: 1,
                whiteSpace: "nowrap",
              }}
            >
              academic
            </span>
            <span
              className="font-mono"
              style={{
                fontSize: 9.5,
                fontWeight: 700,
                letterSpacing: "0.10em",
                color: "#FFFFFF",
                background: "#111827",
                borderRadius: 6,
                padding: "2px 6px",
                lineHeight: 1.15,
                display: "inline-block",
              }}
            >
              STUDIO
            </span>
          </button>

          {activeWorkspace === "ppt" && deck ? (
            <>
              <span style={{ width: 1, height: 14, background: "rgba(15, 23, 42, 0.14)", flexShrink: 0 }} />
              <div style={{ display: "flex", alignItems: "center", gap: 8, minWidth: 0, overflow: "hidden" }}>
                <span
                  title={deck.meta.deck_title}
                  style={{
                    fontSize: 13,
                    fontWeight: 600,
                    color: "#111827",
                    overflow: "hidden",
                    textOverflow: "ellipsis",
                    whiteSpace: "nowrap",
                    maxWidth: inspectorOpen ? 150 : 240,
                  }}
                >
                  {deck.meta.deck_title}
                </span>
                <span
                  style={{
                    fontSize: 11,
                    color: saveStatus === "saving" ? "#111827" : "#9CA3AF",
                    whiteSpace: "nowrap",
                    flexShrink: 0,
                    fontVariantNumeric: "tabular-nums",
                  }}
                >
                  {saveStatus === "saving" ? "保存中..." : lastSavedAt ? formatSavedClock(lastSavedAt) : ""}
                </span>
              </div>
            </>
          ) : (
            <>
              <span className="topbar-brand-subtitle" style={{ width: 1, height: 14, background: "rgba(15, 23, 42, 0.12)", flexShrink: 0 }} />
              <span className="topbar-brand-subtitle" style={{ fontSize: 12, color: "#6B7280", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                科研演示与绘图工坊
              </span>
            </>
          )}
        </div>

        {/* Center Zone: Segmented 4-View Workspace Switcher */}
        <nav
          aria-label="主工作台切换"
          className="topbar-nav-switcher"
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: 2,
            padding: 3,
            borderRadius: 12,
            background: "rgba(15, 23, 42, 0.045)",
            border: "1px solid rgba(15, 23, 42, 0.06)",
            flexShrink: 0,
          }}
        >
          {(
            [
              { id: "home", label: "首页" },
              { id: "ppt", label: "PPT 制作" },
              { id: "splitter", label: "洗图拆图" },
              { id: "plotting", label: "科研绘图" },
            ] as const
          ).map((nav) => {
            const active = activeWorkspace === nav.id;
            return (
              <button
                key={nav.id}
                type="button"
                onClick={() => {
                  setActiveWorkspace(nav.id);
                  setStyleMenuOpen(false);
                  setMoreMenuOpen(false);
                }}
                style={{
                  height: 30,
                  padding: "0 13px",
                  borderRadius: 9,
                  border: "none",
                  background: active ? "#FFFFFF" : "transparent",
                  color: active ? "#111827" : "#64748B",
                  fontSize: 12.5,
                  fontWeight: active ? 600 : 500,
                  cursor: "pointer",
                  whiteSpace: "nowrap",
                  boxShadow: active ? "0 1px 4px rgba(15, 23, 42, 0.08)" : "none",
                  transition: "all 140ms ease",
                  display: "inline-flex",
                  alignItems: "center",
                  gap: 6,
                }}
              >
                <span>{nav.label}</span>
                {nav.id === "ppt" && deck && (
                  <span
                    style={{
                      width: 6,
                      height: 6,
                      borderRadius: 99,
                      background: "#10B981",
                      display: "inline-block",
                    }}
                    title="当前有正在编辑的 PPT 工程"
                  />
                )}
              </button>
            );
          })}
        </nav>

        {/* Right Zone: Contextual Actions */}
        <div className="topbar-right-actions" style={{ display: "flex", alignItems: "center", justifyContent: "flex-end", gap: 6, flexShrink: 0, flexWrap: "nowrap" }}>
          {activeWorkspace === "ppt" && deck && (
            <>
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
                      background: activeSlideSwatch,
                      display: "inline-block",
                    }}
                  />
                  <span>{isMobileViewport ? "风格" : "换风格 ▾"}</span>
                </button>
                {styleMenuOpen && (
                  <div
                    style={{
                      position: "absolute",
                      top: "calc(100% + 6px)",
                      right: 0,
                      width: 220,
                      background: "#FFFFFF",
                      border: "1px solid #E5E7EB",
                      borderRadius: 12,
                      boxShadow: "0 12px 32px rgba(15, 23, 42, 0.10)",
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
                        setGalleryInitialTpl(null);
                        setTemplateGalleryOpen(true);
                      }}
                      style={{ display: "flex", alignItems: "center", gap: 8, textAlign: "left", padding: "8px 10px", fontSize: 12, border: "none", background: "transparent", cursor: "pointer", borderRadius: 8, color: "#111827", fontWeight: 500 }}
                    >
                      <LayoutGrid size={13} strokeWidth={1.6} style={{ color: "#4B5563" }} /> 模板库（10 套）
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        setStyleMenuOpen(false);
                        setPaletteError(null);
                        setPaletteOpen(true);
                      }}
                      style={{ display: "flex", alignItems: "center", justifyContent: "space-between", textAlign: "left", padding: "8px 10px", fontSize: 12, border: "none", background: "transparent", cursor: "pointer", borderRadius: 8, color: "#111827", fontWeight: 500 }}
                    >
                      <span style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
                        <Palette size={13} strokeWidth={1.6} style={{ color: "#4B5563" }} /> 配色方案
                      </span>
                      <span style={{ fontSize: 10.5, color: "#6B7280" }}>{formatPaletteLabel(deck.meta.palette_id, palettes)}</span>
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        setStyleMenuOpen(false);
                        setBrandingOpen(true);
                      }}
                      style={{ display: "flex", alignItems: "center", gap: 8, textAlign: "left", padding: "8px 10px", fontSize: 12, border: "none", background: "transparent", cursor: "pointer", borderRadius: 8, color: "#111827", fontWeight: 500 }}
                    >
                      <Sparkles size={13} strokeWidth={1.6} style={{ color: "#4B5563" }} /> 机构、校徽与署名
                    </button>
                  </div>
                )}
              </div>

              {inspectorOpen && (
                <div ref={moreMenuRef} style={{ position: "relative", display: "inline-flex" }}>
                  <button
                    type="button"
                    onClick={() => setMoreMenuOpen((v) => !v)}
                    className={`nav-ghost-btn ${moreMenuOpen ? "active" : ""}`}
                    style={{ width: 32, padding: 0 }}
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
                        border: "1px solid #E5E7EB",
                        borderRadius: 12,
                        boxShadow: "0 12px 32px rgba(15, 23, 42, 0.10)",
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
                        style={{ display: "flex", alignItems: "center", gap: 8, textAlign: "left", padding: "7px 10px", fontSize: 12, border: "none", background: "transparent", cursor: "pointer", borderRadius: 8, color: "#111827", fontWeight: 500 }}
                      >
                        <BarChart3 size={13} strokeWidth={1.6} style={{ color: "#4B5563" }} /> 独立绘图
                      </button>
                      <button
                        type="button"
                        onClick={() => {
                          setMoreMenuOpen(false);
                          setSplitterOpen(true);
                        }}
                        style={{ display: "flex", alignItems: "center", gap: 8, textAlign: "left", padding: "7px 10px", fontSize: 12, border: "none", background: "transparent", cursor: "pointer", borderRadius: 8, color: "#111827", fontWeight: 500 }}
                      >
                        <Scissors size={13} strokeWidth={1.6} style={{ color: "#4B5563" }} /> 组合图拆分
                      </button>
                    </div>
                  )}
                </div>
              )}

              <button
                type="button"
                className="studio-btn-ghost mobile-hide-sm"
                style={{ height: 32, padding: "0 11px", fontSize: 12, whiteSpace: "nowrap" }}
                onClick={() => {
                  setInspectorOpen(false);
                  setDeck(null);
                }}
                title="返回新建控制台与模板总览"
              >
                新建
              </button>
              <button
                type="button"
                className="studio-btn-dark"
                onClick={() => {
                  trackFunnelEvent("click_export");
                  setExportError(null);
                  setExportOpen(true);
                }}
                style={{ height: 32, padding: "0 14px", fontSize: 12, whiteSpace: "nowrap" }}
              >
                导出 .pptx
              </button>
            </>
          )}

          {!isHostedAiActive(aiConfig) && (
            <button
              type="button"
              className="nav-ghost-btn mobile-hide"
              style={{ fontSize: 12.5, padding: "0 10px" }}
              title="方案与兑换码激活"
              onClick={() => {
                trackFunnelEvent("click_get_code");
                setPricingOpen(true);
              }}
            >
              Pro
            </button>
          )}
          <button
            type="button"
            onClick={() => {
              setCompanionTab("fortune");
              setCompanionOpen(true);
            }}
            className="nav-ghost-btn"
            style={{ fontSize: 12.5, padding: "0 10px" }}
            title="今日科研好运签、审稿意见翻译器与微信小程序"
          >
            <Sparkles size={13} strokeWidth={1.7} />
            <span>好运签</span>
          </button>
          <button
            type="button"
            onClick={() => setSettingsDrawerOpen((v) => !v)}
            className={`nav-ghost-btn ${settingsDrawerOpen ? "active" : ""}`}
            style={{ fontSize: 12.5, padding: "0 10px" }}
            title="模型设置、配色、机构署名与工程文件"
          >
            <Settings size={13} strokeWidth={1.6} />
            <span>设置</span>
            {isCloudAiActive(aiConfig) && (
              <span style={{ width: 6, height: 6, borderRadius: 99, background: "#00A087", display: "inline-block" }} />
            )}
          </button>
        </div>
      </header>

      {/* Right-Corner Unified Settings Drawer (pure monochrome Linear shell) */}
      {settingsDrawerOpen && (
        <div
          onClick={() => setSettingsDrawerOpen(false)}
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(15, 23, 42, 0.28)",
            backdropFilter: "blur(4px)",
            WebkitBackdropFilter: "blur(4px)",
            zIndex: 82,
            display: "flex",
            justifyContent: "flex-end",
          }}
        >
          <aside
            onClick={(ev) => ev.stopPropagation()}
            style={{
              width: "min(340px, 90vw)",
              height: "100%",
              background: "#FFFFFF",
              borderLeft: "1px solid #E5E7EB",
              boxShadow: "-12px 0 36px rgba(15, 23, 42, 0.12)",
              display: "flex",
              flexDirection: "column",
              overflow: "hidden",
            }}
          >
            <div style={{ padding: "16px 20px", borderBottom: "1px solid #E5E7EB", display: "flex", alignItems: "center", justifyContent: "space-between" }}>
              <div style={{ fontSize: 14.5, fontWeight: 600, color: "#111827", letterSpacing: "-0.015em" }}>设置与工程</div>
              <button type="button" className="studio-icon-btn" onClick={() => setSettingsDrawerOpen(false)} aria-label="关闭设置抽屉">
                <X size={16} />
              </button>
            </div>

            <div style={{ flex: 1, overflowY: "auto", padding: 18, display: "flex", flexDirection: "column", gap: 20 }}>
              {/* AI Engine / BYOK */}
              <section style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                <div style={{ fontSize: 11.5, fontWeight: 600, color: "#6B7280" }}>模型引擎</div>
                <div style={{ padding: 12, borderRadius: 12, background: "#F9FAFB", border: "1px solid #E5E7EB", display: "flex", flexDirection: "column", gap: 10 }}>
                  <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", fontSize: 12.5 }}>
                    <span style={{ fontWeight: 600, color: "#111827" }}>
                      {isHostedAiActive(aiConfig)
                        ? hostedCredits !== null
                          ? `Pro 已激活（余 ${hostedCredits} 次）`
                          : "Pro 已激活"
                        : isCloudAiActive(aiConfig)
                          ? `自带 API · ${aiConfig.model || aiConfig.provider}`
                          : "本地免费引擎"}
                    </span>
                    <span style={{ width: 7, height: 7, borderRadius: 99, background: isCloudAiActive(aiConfig) ? "#00A087" : "#9CA3AF" }} />
                  </div>
                  <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
                    <button
                      type="button"
                      className="studio-btn-dark"
                      style={{ width: "100%", height: 32, fontSize: 12, padding: "0 10px" }}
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
                      style={{ width: "100%", height: 32, fontSize: 12, padding: "0 10px" }}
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
                <div style={{ fontSize: 11.5, fontWeight: 600, color: "#6B7280" }}>默认学科语境</div>
                {paradigmList.map((p) => {
                  const selected = p.id === activeParadigm;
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
                        padding: "9px 12px",
                        borderRadius: 10,
                        border: selected ? "1.5px solid #111827" : "1px solid rgba(15, 23, 42, 0.10)",
                        background: selected ? "#F8FAFC" : "#FFFFFF",
                        color: "#111827",
                        cursor: "pointer",
                        textAlign: "left",
                        transition: "border-color 140ms ease, background 140ms ease",
                      }}
                    >
                      <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                        <span className="font-mono" style={{ fontSize: 9.5, fontWeight: 600, padding: "2px 6px", borderRadius: 6, background: selected ? "#111827" : "#F1F5F9", color: selected ? "#FFFFFF" : "#475569" }}>
                          {p.monogram}
                        </span>
                        <span style={{ fontSize: 12.5, fontWeight: selected ? 600 : 500, color: "#111827" }}>{p.name}</span>
                      </div>
                      <span style={{ fontSize: 11, color: "#6B7280", paddingLeft: 32 }}>
                        {p.exclusive_component_label}
                      </span>
                    </button>
                  );
                })}
              </section>

              {/* Institution & Project File Management */}
              <section style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                <div style={{ fontSize: 11.5, fontWeight: 600, color: "#6B7280" }}>署名与工程文件</div>
                <button
                  type="button"
                  className="studio-btn-ghost"
                  style={{ justifyContent: "flex-start", height: 34, fontSize: 12.5, width: "100%" }}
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
                    style={{ justifyContent: "flex-start", height: 34, fontSize: 12.5, width: "100%" }}
                    onClick={handleSaveProjectFile}
                  >
                    保存本地工程文件
                  </button>
                )}
                <button
                  type="button"
                  className="studio-btn-ghost"
                  style={{ justifyContent: "flex-start", height: 34, fontSize: 12.5, width: "100%" }}
                  onClick={() => {
                    setSettingsDrawerOpen(false);
                    projectFileInputRef.current?.click();
                  }}
                >
                  打开本地工程文件…
                </button>
                {deck && (
                  <button
                    type="button"
                    className="studio-btn-ghost"
                    style={{ justifyContent: "flex-start", height: 34, fontSize: 12.5, color: "#6B7280", width: "100%" }}
                    onClick={() => {
                      setSettingsDrawerOpen(false);
                      setInspectorOpen(false);
                      setDeck(null);
                      setActiveWorkspace("ppt");
                    }}
                  >
                    新建项目 / 返回 PPT 控制台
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

      {/* Main Content Area: 4-View Workspace Router */}
      {activeWorkspace === "home" ? (
        <PortalHomeView
          onEnterWorkspace={(mode) => setActiveWorkspace(mode)}
          onBrowseTemplates={() => {
            setGalleryInitialTpl(null);
            setTemplateGalleryOpen(true);
          }}
          onOpenCompanion={(t) => {
            setCompanionTab(t || "fortune");
            setCompanionOpen(true);
          }}
          savedDraftTitle={showInlineDraftLink && savedDraft ? truncateBalancedTitle(savedDraft.title, 22) : null}
          onResumeDraft={showInlineDraftLink ? handleResumeDraft : undefined}
        />
      ) : activeWorkspace === "splitter" ? (
        <div style={{ flex: 1, minHeight: 0, display: "flex", flexDirection: "column", background: "#F7F8FA" }}>
          <div className="workbench-subbar">
            <div className="workbench-subbar-title" style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
              <span className="font-mono" style={{ fontSize: 10.5, fontWeight: 700, color: "#64748B", letterSpacing: "0.06em" }}>
                WORKBENCH 02 ·
              </span>
              <span style={{ fontSize: 13, fontWeight: 600, color: "#111827" }}>洗图与组合图拆解工作台</span>
            </div>
            <div className="workbench-subtabs">
              {(
                [
                  { id: "split", label: isMobileViewport ? "组合拆图" : "组合图自动拆解" },
                  { id: "washer", label: isMobileViewport ? "荧光洗图" : "暗底荧光洗图" },
                  { id: "collage", label: isMobileViewport ? "多图拼板" : "多图对比拼板" },
                ] as const
              ).map((sm) => {
                const active = splitterSubMode === sm.id;
                return (
                  <button
                    key={sm.id}
                    type="button"
                    className={active ? "is-active" : undefined}
                    onClick={() => setSplitterSubMode(sm.id)}
                    style={{
                      height: 28,
                      padding: "0 12px",
                      borderRadius: 7,
                      border: "none",
                      background: active ? "#111827" : "transparent",
                      color: active ? "#FFFFFF" : "#475569",
                      fontSize: 12,
                      fontWeight: 600,
                      cursor: "pointer",
                      whiteSpace: "nowrap",
                    }}
                  >
                    {sm.label}
                  </button>
                );
              })}
            </div>
          </div>

          <div className="workbench-scroll-area" style={{ flex: 1, minHeight: 0, overflowY: "auto" }}>
            <div style={{ maxWidth: 1280, margin: "0 auto" }}>
              {splitterSubMode === "split" ? (
                <LiteratureSplitterModal
                  open
                  embedded
                  disciplines={disciplines}
                  palettes={palettes}
                  activeDiscipline={deck?.meta.discipline || activeLandingDisc}
                  activePaletteId={deck ? deck.meta.palette_id : landingPaletteId}
                  initialFile={splitterInitialFile}
                  onConsumeInitialFile={() => setSplitterInitialFile(null)}
                  hasActiveSlide={Boolean(deck && currentSlide?.figure_spec)}
                  busy={splitterBusy}
                  onClose={() => setActiveWorkspace("home")}
                  onInsertPanelToSlide={handleInsertSplitPanel}
                  onSendPanelToWasher={(pan) => {
                    setWasherPreloadRelPath(pan.rel_path);
                    setSplitterSubMode("washer");
                  }}
                  onSendPanelToChartReconstruct={(pan) => {
                    setWasherPreloadRelPath(pan.rel_path);
                    setSplitterSubMode("washer");
                  }}
                  onSendPanelToCollage={() => setSplitterSubMode("collage")}
                  onBuildDeckFromPanels={handleBuildFromLiterature}
                />
              ) : (
                <PaperFigureModal
                  open
                  embedded
                  hideStudioTabs
                  hideInnerV6Tabs
                  disciplines={disciplines}
                  palettes={palettes}
                  activeDiscipline={deck?.meta.discipline || activeLandingDisc}
                  activePaletteId={deck ? deck.meta.palette_id : landingPaletteId}
                  activeParadigm={activeParadigm}
                  initialStudioTab="v6studio"
                  initialV6SubTab={splitterSubMode}
                  initialWasherRelPath={washerPreloadRelPath}
                  hasActiveSlide={Boolean(deck && currentSlide?.figure_spec)}
                  busy={busy}
                  onClose={() => setActiveWorkspace("home")}
                  onInsertFigureToSlide={handleInsertPaperFigure}
                  onApplyV6ChartToSlide={handleApplyV6ChartToSlide}
                  onApplyV6WashedToSlide={handleApplyV6WashedToSlide}
                  onApplyV6CollageToSlide={handleApplyV6CollageToSlide}
                  onCreditsUpdated={setHostedCredits}
                  aiConfigSignature={`${aiConfig.provider}:${aiConfig.model}:${aiConfig.accessCode}:${aiConfig.figureProvider}:${aiConfig.figureModel}:${Boolean(aiConfig.apiKey || aiConfig.figureApiKey)}`}
                  onOpenModelSettings={() => {
                    setModelSettingsInitTab("byok");
                    setModelSettingsOpen(true);
                  }}
                />
              )}
            </div>
          </div>
        </div>
      ) : activeWorkspace === "plotting" ? (
        <div style={{ flex: 1, minHeight: 0, display: "flex", flexDirection: "column", background: "#F7F8FA" }}>
          <div className="workbench-subbar">
            <div className="workbench-subbar-title" style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
              <span className="font-mono" style={{ fontSize: 10.5, fontWeight: 700, color: "#64748B", letterSpacing: "0.06em" }}>
                WORKBENCH 03 ·
              </span>
              <span style={{ fontSize: 13, fontWeight: 600, color: "#111827" }}>科研数据图表与机制图工作台</span>
            </div>
            <div className="workbench-subtabs">
              {(
                [
                  { id: "v6studio", label: isMobileViewport ? "统计绘图" : "OriginPro 统计绘图（24 种）" },
                  { id: "paper", label: isMobileViewport ? "机制图 · ChemDraw" : "机制图 · Blender / ChemDraw" },
                ] as const
              ).map((pm) => {
                const active = plottingSubMode === pm.id;
                return (
                  <button
                    key={pm.id}
                    type="button"
                    className={active ? "is-active" : undefined}
                    onClick={() => setPlottingSubMode(pm.id)}
                    style={{
                      height: 28,
                      padding: "0 12px",
                      borderRadius: 7,
                      border: "none",
                      background: active ? "#111827" : "transparent",
                      color: active ? "#FFFFFF" : "#475569",
                      fontSize: 12,
                      fontWeight: 600,
                      cursor: "pointer",
                      whiteSpace: "nowrap",
                    }}
                  >
                    {pm.label}
                  </button>
                );
              })}
            </div>
          </div>

          <div className="workbench-scroll-area" style={{ flex: 1, minHeight: 0, overflowY: "auto" }}>
            <div style={{ maxWidth: 1280, margin: "0 auto" }}>
              <PaperFigureModal
                open
                embedded
                hideStudioTabs
                hideInnerV6Tabs
                disciplines={disciplines}
                palettes={palettes}
                activeDiscipline={deck?.meta.discipline || activeLandingDisc}
                activePaletteId={deck ? deck.meta.palette_id : landingPaletteId}
                activeParadigm={activeParadigm}
                initialStudioTab={plottingSubMode}
                initialV6SubTab="charts"
                initialWasherRelPath={washerPreloadRelPath}
                hasActiveSlide={Boolean(deck && currentSlide?.figure_spec)}
                busy={busy}
                onClose={() => setActiveWorkspace("home")}
                onInsertFigureToSlide={handleInsertPaperFigure}
                onApplyV6ChartToSlide={handleApplyV6ChartToSlide}
                onApplyV6WashedToSlide={handleApplyV6WashedToSlide}
                onApplyV6CollageToSlide={handleApplyV6CollageToSlide}
                onCreditsUpdated={setHostedCredits}
                aiConfigSignature={`${aiConfig.provider}:${aiConfig.model}:${aiConfig.accessCode}:${aiConfig.figureProvider}:${aiConfig.figureModel}:${Boolean(aiConfig.apiKey || aiConfig.figureApiKey)}`}
                onOpenModelSettings={() => {
                  setModelSettingsInitTab("byok");
                  setModelSettingsOpen(true);
                }}
              />
            </div>
          </div>
        </div>
      ) : deck && currentSlide ? (
        <div className="ppt-editor-shell" style={{ flex: 1, display: "flex", overflow: "hidden", position: "relative" }}>
          <DeckOutlinePanel
            slides={deck.slides}
            selectedSlideNo={currentSlide.slide_no}
            accentColor={uiPrimary}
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
            accentColor={uiPrimary}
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
              accentColor={uiPrimary}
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

          {/* First-Time 3-Step Skippable Onboarding Bubbles (desktop only) */}
          {!isMobileViewport && onboardStep > 0 && (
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
                    style={{ padding: "5px 12px", borderRadius: 2, border: "1px solid rgba(255,255,255,0.22)", background: "#FFFFFF", color: "#0F0F0F", fontSize: 11.5, fontWeight: 600, cursor: "pointer" }}
                  >
                    下一步 →
                  </button>
                ) : (
                  <button
                    type="button"
                    onClick={handleDismissOnboard}
                    style={{ padding: "5px 12px", borderRadius: 2, border: "1px solid rgba(255,255,255,0.22)", background: "#FFFFFF", color: "#0F0F0F", fontSize: 11.5, fontWeight: 600, cursor: "pointer" }}
                  >
                    开始编辑
                  </button>
                )}
              </div>
            </div>
          )}
        </div>
      ) : (
        <main className="hero-ambient-bg" style={{ flex: 1, overflowY: "auto", overflowX: "hidden" }}>
          <div className="workbench-scroll-area" style={{ maxWidth: 1280, margin: "0 auto", display: "flex", flexDirection: "column", gap: 36 }}>
            {/* Compact Creation Console */}
            <section style={{ maxWidth: 860, width: "100%", margin: "0 auto", display: "flex", flexDirection: "column", gap: 14 }}>
              <div style={{ display: "flex", alignItems: "flex-end", justifyContent: "space-between", gap: 16, flexWrap: "wrap" }}>
                <div>
                  <div className="kicker mobile-hide" style={{ marginBottom: 4 }}>WORKBENCH 01 · PPT COMPOSER</div>
                  <h1 style={{ margin: 0, fontSize: "clamp(24px, 2.2vw, 30px)", fontWeight: 700, letterSpacing: "-0.025em", color: "#111827" }}>
                    把文稿与数据整理成科研 PPT
                  </h1>
                </div>
                <span style={{ fontSize: 12, color: "#64748B" }}>
                  本地解析免费 · 输出可编辑原生 .pptx
                </span>
              </div>

              {showInlineDraftLink && savedDraft && (
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    gap: 10,
                    padding: "8px 14px",
                    background: "#FFFFFF",
                    border: "1px solid rgba(15, 23, 42, 0.10)",
                    borderRadius: 12,
                    fontSize: 12,
                    boxShadow: "0 2px 8px rgba(15, 23, 42, 0.04)",
                  }}
                >
                  <span style={{ display: "inline-flex", alignItems: "center", gap: 8, minWidth: 0, overflow: "hidden" }} title={savedDraft.title}>
                    <FileText size={13} strokeWidth={1.7} style={{ color: "#111827", flexShrink: 0 }} />
                    <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", fontWeight: 600, color: "#111827" }}>
                      {truncateBalancedTitle(savedDraft.title, 28)}
                    </span>
                    <span className="font-mono" style={{ fontSize: 11, color: "#64748B", flexShrink: 0 }}>
                      {formatSavedClock(savedDraft.savedAt)}
                    </span>
                  </span>
                  <div style={{ display: "inline-flex", alignItems: "center", gap: 12, flexShrink: 0 }}>
                    <button
                      type="button"
                      onClick={handleResumeDraft}
                      style={{ border: "none", background: "transparent", padding: 0, cursor: "pointer", color: "#111827", fontWeight: 700, fontSize: 12 }}
                    >
                      继续编辑 →
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        void clearLatestDraft();
                        setSavedDraft(null);
                        setOfflineDraftDismissed(true);
                      }}
                      style={{ border: "none", background: "transparent", padding: 0, cursor: "pointer", color: "#94A3B8", fontSize: 12 }}
                    >
                      忽略
                    </button>
                  </div>
                </div>
              )}

              <div
                className={`hero-glass-console ${quickDragging ? "is-dragging" : ""}`}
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
              >
                {/* Current Selected Template Context Bar */}
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    gap: 12,
                    padding: "10px 16px",
                    borderBottom: "1px solid rgba(15, 23, 42, 0.08)",
                    background: "rgba(248, 250, 252, 0.78)",
                  }}
                >
                  <div style={{ display: "inline-flex", alignItems: "center", gap: 10, minWidth: 0 }}>
                    {activeTplThumbUrl && !brokenCardThumbs[activeSelectedTpl.backendPackId] ? (
                      <img
                        src={activeTplThumbUrl}
                        alt={activeSelectedTpl.name}
                        onError={() => setBrokenCardThumbs((prev) => ({ ...prev, [activeSelectedTpl.backendPackId]: true }))}
                        style={{
                          width: 48,
                          height: 27,
                          objectFit: "cover",
                          borderRadius: 6,
                          border: "1px solid rgba(15, 23, 42, 0.12)",
                          flexShrink: 0,
                        }}
                      />
                    ) : (
                      <div style={{ width: 48, height: 27, borderRadius: 6, overflow: "hidden", border: "1px solid rgba(15, 23, 42, 0.12)", flexShrink: 0 }}>
                        <TemplateVectorThumbnail tpl={activeSelectedTpl} />
                      </div>
                    )}
                    <div style={{ display: "flex", alignItems: "baseline", gap: 8, minWidth: 0, overflow: "hidden" }}>
                      <span className="font-mono" style={{ fontSize: 11, fontWeight: 700, color: "#111827" }}>
                        {activeSelectedTpl.code}
                      </span>
                      <span style={{ fontSize: 13, fontWeight: 600, color: "#111827", whiteSpace: "nowrap" }}>
                        {activeSelectedTpl.name}
                      </span>
                      <span className="mobile-hide" style={{ fontSize: 11.5, color: "#64748B", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                        {activeSelectedTpl.desc}
                      </span>
                    </div>
                  </div>
                  <button
                    type="button"
                    className="studio-btn-ghost"
                    style={{ height: 28, padding: "0 10px", fontSize: 12, flexShrink: 0 }}
                    onClick={() => {
                      setGalleryInitialTpl(activeSelectedTpl);
                      setTemplateGalleryOpen(true);
                    }}
                  >
                    切换模板 ▾
                  </button>
                </div>

                {/* Textarea & Drag File Slot */}
                <div style={{ padding: "14px 16px 10px", display: "flex", flexDirection: "column", gap: 10 }}>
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
                    placeholder={"粘贴汇报提纲、正文或 Markdown 表格（支持 ## 标题与 | 表格 |）…\n也可直接拖入 .docx / .pdf 文件，本地解析免费直出。"}
                    style={{
                      width: "100%",
                      border: "none",
                      outline: "none",
                      resize: "none",
                      background: "transparent",
                      fontSize: 13.5,
                      lineHeight: 1.65,
                      color: "#111827",
                      fontFamily: "inherit",
                      minHeight: 106,
                    }}
                  />

                  {quickInputFile && (
                    <div
                      style={{
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "space-between",
                        gap: 8,
                        padding: "6px 12px",
                        borderRadius: 10,
                        background: "#F8FAFC",
                        border: "1px solid rgba(15, 23, 42, 0.10)",
                        fontSize: 12,
                        color: "#111827",
                      }}
                    >
                      <span style={{ display: "inline-flex", alignItems: "center", gap: 6, minWidth: 0, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                        <FileText size={13} style={{ color: "#475569", flexShrink: 0 }} />
                        <span style={{ overflow: "hidden", textOverflow: "ellipsis", fontWeight: 500 }}>{quickInputFile.name}</span>
                        <span className="font-mono" style={{ color: "#64748B", fontSize: 10.5 }}>
                          {(quickInputFile.size / 1024).toFixed(0)} KB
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

                  {/* Quick-Fill Pills */}
                  <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
                    <span style={{ fontSize: 11, color: "#64748B" }}>试填示例：</span>
                    {QUICK_FILL_PROMPTS.map((qp) => (
                      <button
                        key={qp.id}
                        type="button"
                        onClick={() => {
                          setQuickInputText(qp.text);
                          setQuickInputFile(null);
                        }}
                        style={{
                          height: 24,
                          padding: "0 10px",
                          borderRadius: 99,
                          border: "1px solid rgba(15, 23, 42, 0.10)",
                          background: "#F8FAFC",
                          color: "#334155",
                          fontSize: 11.5,
                          fontWeight: 500,
                          cursor: "pointer",
                        }}
                      >
                        {qp.label}
                      </button>
                    ))}
                  </div>
                </div>

                {/* Console Footer Actions */}
                <div
                  className="mobile-wrap-bar"
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    gap: 10,
                    padding: "10px 16px",
                    borderTop: "1px solid rgba(15, 23, 42, 0.08)",
                    background: "rgba(248, 250, 252, 0.85)",
                    flexWrap: "wrap",
                  }}
                >
                  <div style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                    <button
                      type="button"
                      className="studio-inline-link"
                      style={{ fontSize: 12, padding: "4px 8px" }}
                      onClick={() => quickFileInputRef.current?.click()}
                      title="上传 Word / PDF / Markdown / 工程文件"
                    >
                      <Upload size={13} strokeWidth={1.6} /> 上传文件
                    </button>
                    <button
                      type="button"
                      className="studio-inline-link"
                      style={{ fontSize: 12, padding: "4px 8px" }}
                      onClick={() => setBrandingOpen(true)}
                    >
                      机构署名
                      {(hasCustomLogo(institutionProfile) || Boolean(institutionProfile.universityZh.trim())) && (
                        <span style={{ width: 6, height: 6, borderRadius: 99, background: "#111827", display: "inline-block" }} />
                      )}
                    </button>
                    <span className="font-mono mobile-hide" style={{ fontSize: 10.5, color: "#94A3B8", marginLeft: 4 }}>
                      Ctrl + Enter 生成
                    </span>
                  </div>

                  <div style={{ display: "inline-flex", alignItems: "center", gap: 8, flex: "1 1 auto", justifyContent: "flex-end" }}>
                    <button
                      type="button"
                      className="studio-btn-ghost"
                      style={{ height: 34, padding: "0 13px", fontSize: 12.5 }}
                      onClick={() => {
                        const seedText = quickInputText.trim() || (!quickInputFile ? QUICK_FILL_PROMPTS[0].text : "");
                        if (!quickInputText.trim() && !quickInputFile) {
                          setQuickInputText(seedText);
                        }
                        setImportInitialText(seedText);
                        setImportInitialFile(quickInputFile);
                        setImportStartInOutline(true);
                        setLandingDiscipline("auto");
                        setImportOpen(true);
                      }}
                    >
                      先看大纲
                    </button>
                    <button
                      type="button"
                      disabled={importBusy}
                      onClick={() => void handleQuickDirectGenerate()}
                      className="studio-btn-dark"
                      style={
                        isMobileViewport
                          ? { height: 40, padding: "0 18px", fontSize: 13, borderRadius: 12, flex: 1 }
                          : { height: 34, padding: "0 18px", fontSize: 12.5 }
                      }
                    >
                      {importBusy ? "生成中…" : "立即生成 PPT →"}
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
              </div>
            </section>

            {/* 5x2 Real V9.0 Template Overview Wall */}
            <section style={{ display: "flex", flexDirection: "column", gap: 18 }}>
              <div style={{ display: "flex", alignItems: "flex-end", justifyContent: "space-between", gap: 12, flexWrap: "wrap" }}>
                <div>
                  <div className="kicker mobile-hide" style={{ marginBottom: 4 }}>V9.0 TEMPLATE OVERVIEW · CLICK TO INSPECT 20 PAGES</div>
                  <h2 style={{ margin: 0, fontSize: 20, fontWeight: 700, color: "#111827", letterSpacing: "-0.02em" }}>
                    全站 10 套 20 页科研模板总览
                  </h2>
                </div>

                <div className="mobile-scroll-x" style={{ display: "inline-flex", alignItems: "center", gap: 4, padding: 3, borderRadius: 10, background: "rgba(15, 23, 42, 0.05)" }}>
                  {(
                    [
                      { id: "all", label: "全部 10" },
                      { id: "flagship", label: "高定旗舰 06–10" },
                      { id: "classic", label: "经典学术 01–05" },
                    ] as const
                  ).map((f) => {
                    const active = pptTemplateFilter === f.id;
                    return (
                      <button
                        key={f.id}
                        type="button"
                        onClick={() => setPptTemplateFilter(f.id)}
                        style={{
                          height: 28,
                          padding: "0 12px",
                          borderRadius: 7,
                          border: "none",
                          background: active ? "#FFFFFF" : "transparent",
                          color: active ? "#111827" : "#64748B",
                          fontSize: 12,
                          fontWeight: 600,
                          cursor: "pointer",
                          boxShadow: active ? "0 1px 3px rgba(15, 23, 42, 0.08)" : "none",
                        }}
                      >
                        {f.label}
                      </button>
                    );
                  })}
                </div>
              </div>

              {(pptTemplateFilter === "all" || pptTemplateFilter === "flagship") && (
                <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                  <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", fontSize: 12, color: "#475569" }}>
                    <span style={{ fontWeight: 600, color: "#111827" }}>高定旗舰模板 · V9.0 全新实景配图与差异化排版（06–10）</span>
                    <span className="font-mono mobile-hide" style={{ fontSize: 11, color: "#64748B" }}>5 SUITES · 20 SLIDES EACH</span>
                  </div>
                  <div className="template-overview-5col">
                    {flagshipList.map((tpl) => {
                      const meta = showcaseByPackId[tpl.backendPackId];
                      const thumbUrl = meta?.cover_slide?.thumb_url || meta?.cover_slide?.preview_url || "";
                      const isSelected = selectedTemplatePackId === tpl.backendPackId;
                      return (
                        <button
                          key={tpl.id}
                          type="button"
                          className={`template-overview-card ${isSelected ? "selected" : ""}`}
                          onClick={() => {
                            setActiveTemplateVariant(tpl.templateVariant || "");
                            persistTemplateChoice(tpl.backendPackId, tpl.paletteId);
                            setGalleryInitialTpl(tpl);
                            setTemplateGalleryOpen(true);
                          }}
                        >
                          <div className="template-overview-thumb">
                            {thumbUrl && !brokenCardThumbs[tpl.backendPackId] ? (
                              <img
                                src={thumbUrl}
                                alt={`${tpl.code} ${tpl.name}`}
                                loading="lazy"
                                onError={() => setBrokenCardThumbs((prev) => ({ ...prev, [tpl.backendPackId]: true }))}
                              />
                            ) : showcaseLoading ? (
                              <div className="shimmer-box" style={{ width: "100%", height: "100%" }} />
                            ) : (
                              <TemplateVectorThumbnail tpl={tpl} />
                            )}
                            <span className="template-inspect-badge">
                              <Eye size={12} /> 预览 20 页
                            </span>
                          </div>
                          <div style={{ padding: "10px 11px", display: "flex", flexDirection: "column", gap: 3 }}>
                            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 6 }}>
                              <span style={{ fontSize: 13, fontWeight: 600, color: "#111827", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                                {tpl.code} {tpl.name}
                              </span>
                              <span className="font-mono" style={{ fontSize: 10, color: isSelected ? "#111827" : "#64748B", fontWeight: isSelected ? 700 : 500, flexShrink: 0 }}>
                                {isSelected ? "已选" : "20页"}
                              </span>
                            </div>
                            <span style={{ fontSize: 11, color: "#64748B", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                              {tpl.desc}
                            </span>
                          </div>
                        </button>
                      );
                    })}
                  </div>
                </div>
              )}

              {(pptTemplateFilter === "all" || pptTemplateFilter === "classic") && (
                <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                  <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", fontSize: 12, color: "#475569" }}>
                    <span style={{ fontWeight: 600, color: "#111827" }}>经典科研主题 · 20 页完整骨架（01–05）</span>
                    <span className="font-mono mobile-hide" style={{ fontSize: 11, color: "#64748B" }}>5 SUITES · 20 SLIDES EACH</span>
                  </div>
                  <div className="template-overview-5col">
                    {classicList.map((tpl) => {
                      const meta = showcaseByPackId[tpl.backendPackId];
                      const thumbUrl = meta?.cover_slide?.thumb_url || meta?.cover_slide?.preview_url || "";
                      const isSelected = selectedTemplatePackId === tpl.backendPackId;
                      return (
                        <button
                          key={tpl.id}
                          type="button"
                          className={`template-overview-card ${isSelected ? "selected" : ""}`}
                          onClick={() => {
                            setActiveTemplateVariant(tpl.templateVariant || "");
                            persistTemplateChoice(tpl.backendPackId, tpl.paletteId);
                            setGalleryInitialTpl(tpl);
                            setTemplateGalleryOpen(true);
                          }}
                        >
                          <div className="template-overview-thumb">
                            {thumbUrl && !brokenCardThumbs[tpl.backendPackId] ? (
                              <img
                                src={thumbUrl}
                                alt={`${tpl.code} ${tpl.name}`}
                                loading="lazy"
                                onError={() => setBrokenCardThumbs((prev) => ({ ...prev, [tpl.backendPackId]: true }))}
                              />
                            ) : showcaseLoading ? (
                              <div className="shimmer-box" style={{ width: "100%", height: "100%" }} />
                            ) : (
                              <TemplateVectorThumbnail tpl={tpl} />
                            )}
                            <span className="template-inspect-badge">
                              <Eye size={12} /> 预览 20 页
                            </span>
                          </div>
                          <div style={{ padding: "10px 11px", display: "flex", flexDirection: "column", gap: 3 }}>
                            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 6 }}>
                              <span style={{ fontSize: 13, fontWeight: 600, color: "#111827", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                                {tpl.code} {tpl.name}
                              </span>
                              <span className="font-mono" style={{ fontSize: 10, color: isSelected ? "#111827" : "#64748B", fontWeight: isSelected ? 700 : 500, flexShrink: 0 }}>
                                {isSelected ? "已选" : "20页"}
                              </span>
                            </div>
                            <span style={{ fontSize: 11, color: "#64748B", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                              {tpl.desc}
                            </span>
                          </div>
                        </button>
                      );
                    })}
                  </div>
                </div>
              )}
            </section>

            {/* Concise Footer */}
            <footer
              style={{
                paddingTop: 18,
                borderTop: "1px solid rgba(15, 23, 42, 0.08)",
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                gap: 12,
                flexWrap: "wrap",
                fontSize: 12,
                color: "#64748B",
              }}
            >
              <div style={{ display: "inline-flex", alignItems: "center", gap: 16 }}>
                <span style={{ fontWeight: 600, color: "#111827" }}>Academic Studio</span>
                <button
                  type="button"
                  onClick={() => projectFileInputRef.current?.click()}
                  style={{ border: "none", background: "transparent", padding: 0, cursor: "pointer", color: "#475569", fontSize: 12, display: "inline-flex", alignItems: "center", gap: 5 }}
                >
                  <FolderOpen size={12} /> 打开本地工程
                </button>
                <button
                  type="button"
                  onClick={() => setBrandingOpen(true)}
                  style={{ border: "none", background: "transparent", padding: 0, cursor: "pointer", color: "#475569", fontSize: 12 }}
                >
                  机构署名
                </button>
              </div>
              <span className="font-mono mobile-hide" style={{ fontSize: 11 }}>
                13.333 × 7.5 IN · NATIVE .PPTX · CHROMELESS LIGHT
              </span>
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
        aiConfigSignature={`${aiConfig.provider}:${aiConfig.model}:${aiConfig.accessCode}:${aiConfig.figureProvider}:${aiConfig.figureModel}:${Boolean(aiConfig.apiKey || aiConfig.figureApiKey)}`}
        onOpenModelSettings={() => {
          setPaperFigureOpen(false);
          setModelSettingsInitTab("byok");
          setModelSettingsOpen(true);
        }}
      />

      <V6PricingRedeemModal
        open={pricingOpen}
        accentColor={uiPrimary}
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
        accentColor={uiPrimary}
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

      <ResearchCompanionModal
        open={companionOpen}
        initialTab={companionTab}
        onClose={() => setCompanionOpen(false)}
      />

      {milestoneToast && (
        <div
          style={{
            position: "fixed",
            right: 18,
            bottom: 20,
            zIndex: 95,
            maxWidth: "calc(100vw - 36px)",
            background: "#0F172A",
            color: "#FFFFFF",
            borderRadius: 12,
            padding: "10px 14px",
            boxShadow: "0 16px 36px rgba(15, 23, 42, 0.28)",
            display: "flex",
            alignItems: "center",
            gap: 10,
            fontSize: 12.5,
          }}
        >
          <span style={{ color: "#34D399", fontWeight: 700 }}>✓</span>
          <span>{milestoneToast.warmNote}</span>
          <button
            type="button"
            onClick={() => {
              setMilestoneToast(null);
              setCompanionTab("fortune");
              setCompanionOpen(true);
            }}
            style={{
              border: "1px solid rgba(255,255,255,0.28)",
              background: "rgba(255,255,255,0.10)",
              color: "#FFFFFF",
              borderRadius: 6,
              padding: "3px 8px",
              fontSize: 11,
              cursor: "pointer",
              whiteSpace: "nowrap",
            }}
          >
            看战报
          </button>
        </div>
      )}

      <TemplateGalleryModal
        open={templateGalleryOpen}
        onClose={() => {
          setTemplateGalleryOpen(false);
          setGalleryInitialTpl(null);
        }}
        palettes={palettes}
        showcasePacks={showcasePacks}
        initialPreviewTpl={galleryInitialTpl}
        activeDeck={deck}
        activeSlideNo={currentSlide?.slide_no || 1}
        activeTemplateVariant={activeTemplateVariant}
        hasUserEditedDeck={hasUserEditedDeck}
        currentPaletteId={deck?.meta.palette_id || selectedPaletteId || landingPaletteId}
        discipline={deck?.meta.discipline || "general"}
        onTemplateSelected={(packId, palId, tpl) => {
          setActiveTemplateVariant(tpl?.templateVariant || "");
          persistTemplateChoice(packId, palId);
        }}
        onSelectForHero={(tpl) => {
          setActiveTemplateVariant(tpl.templateVariant || "");
          persistTemplateChoice(tpl.backendPackId, tpl.paletteId);
          setActiveWorkspace("ppt");
        }}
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
        activeDeckMeta={deck?.meta || null}
        currentPaletteId={deck ? deck.meta.palette_id : selectedPaletteId || landingPaletteId}
        currentFonts={deck?.locked_standards?.fonts}
        accentColor={uiPrimary}
        busy={busy}
        onClose={() => setBrandingOpen(false)}
        onSaveProfile={handleSaveInstitutionProfile}
      />

      {deck && (
        <ExportPanel
          open={exportOpen}
          deck={deck}
          accentColor={uiPrimary}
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
      {/* Mobile Native-Style Fixed Bottom Tab Bar */}
      <nav aria-label="移动端主导航" className="mobile-bottom-tabbar">
        {(
          [
            { id: "home", label: "首页", Icon: Home },
            { id: "ppt", label: "PPT 制作", Icon: Presentation },
            { id: "splitter", label: "洗图拆图", Icon: Scissors },
            { id: "plotting", label: "科研绘图", Icon: BarChart3 },
          ] as const
        ).map((item) => {
          const active = activeWorkspace === item.id;
          const IconComp = item.Icon;
          return (
            <button
              key={item.id}
              type="button"
              className={`mobile-bottom-tab ${active ? "active" : ""}`}
              onClick={() => {
                setActiveWorkspace(item.id);
                setStyleMenuOpen(false);
                setMoreMenuOpen(false);
                setSettingsDrawerOpen(false);
                window.scrollTo({ top: 0, behavior: "instant" as ScrollBehavior });
              }}
            >
              <span className="mobile-bottom-tab-icon">
                <IconComp size={18} strokeWidth={active ? 2.2 : 1.75} />
              </span>
              <span>{item.label}</span>
              {item.id === "ppt" && deck && (
                <span
                  style={{
                    position: "absolute",
                    top: 7,
                    right: "calc(50% - 14px)",
                    width: 6,
                    height: 6,
                    borderRadius: 99,
                    background: "#10B981",
                  }}
                />
              )}
            </button>
          );
        })}
      </nav>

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
