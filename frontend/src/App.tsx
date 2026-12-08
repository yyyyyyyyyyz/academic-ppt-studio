import React, { useEffect, useRef, useState } from "react";
import {
  BarChart3,
  FileText,
  FolderOpen,
  LayoutGrid,
  MoreHorizontal,
  Palette,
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
import {
  CURATED_EXAMPLES,
  GALLERY_CATEGORY_TABS,
  HERO_NPG_SWATCHES,
  NATURE_TEMPLATES_10,
  QUICK_FILL_PROMPTS,
  type CuratedExampleItem,
  type GalleryCategory,
  type NatureTemplateItem,
} from "./data/curatedExamples";
import { ExampleVectorThumbnail } from "./components/SlideVectorThumbnail";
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
  const [paradigmPlates, setParadigmPlates] = useState<V6ParadigmPlate[]>([]);
  const [galleryCategory, setGalleryCategory] = useState<GalleryCategory>("all");
  const [loadingExampleId, setLoadingExampleId] = useState<string | null>(null);
  const [instrumentMode, setInstrumentMode] = useState<"doc" | "chart" | "split">("doc");
  const [heroPlateIdx, setHeroPlateIdx] = useState<0 | 1 | 2>(0);
  const [heroSwatchId, setHeroSwatchId] = useState<string>("navy");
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
    return "editorial_precision";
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
    if (isAdminRoute) return;
    trackFunnelEvent("home_visit");
    Promise.allSettled([
      fetchPalettes(),
      fetchArchetypes(),
      fetchDisciplines(),
      fetchHealth(),
      fetchV6Paradigms(),
      fetchV6ParadigmShowcase(),
      loadLatestDraft(),
      loadInstitutionProfile(),
    ]).then(([palsRes, archsRes, discRes, healthRes, v6MetaRes, v6PlatesRes, draftRes, profileRes]) => {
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

  const handleOpenCuratedExample = async (ex: CuratedExampleItem) => {
    if (loadingExampleId || importBusy) return;
    setActiveParadigm(ex.paradigm);
    setActiveLandingDisc(ex.discipline);
    setLoadingExampleId(ex.id);
    setErrorMsg(null);
    try {
      const res = await planDeck({
        source_text: ex.sourceMarkdown,
        deck_title: ex.deckTitle,
        author: ex.author,
        affiliation: ex.affiliation,
        advisor: ex.advisor,
        date_str: ex.dateStr,
        scenario: ex.scenario,
        target_slide_count: 0,
        palette_id: ex.paletteId,
        discipline: ex.discipline,
        is_proposal: false,
        design_style: ex.designStyle,
        cover_template: ex.coverTemplate,
        template_pack_id: ex.templatePackId,
        include_dividers: false,
      });
      setHasUserEditedDeck(false);
      setDeck(res.deck_spec);
      setPreviewUrls(res.artifact_urls);
      setAssetUrls(res.asset_urls);
      setSelectedSlideNo(res.deck_spec.slides[0]?.slide_no || 1);
      setImportOpen(false);
      setInspectorOpen(false);
      setOfflineDraftDismissed(true);
      setBuildResult(null);
    } catch (err) {
      setErrorMsg(formatFriendlyError(err));
    } finally {
      setLoadingExampleId(null);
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
  const landingPaletteId = landingPaletteOverride || "custom_3C5488_E64B35";
  const uiPrimary = "#0F0F0F";
  const activeSlideSwatch = deck ? resolvePaletteAccent(deck.meta.palette_id, palettes) : "#3C5488";
  const heroStageExamples: [CuratedExampleItem, CuratedExampleItem, CuratedExampleItem] = [
    CURATED_EXAMPLES[0], // Fig. 1: 项目季度汇报 (12页)
    CURATED_EXAMPLES[1], // Fig. 2: 业务数据复盘 (14页)
    CURATED_EXAMPLES[3], // Fig. 3: 组会进展汇报 (10页)
  ];
  const activeHeroExample = heroStageExamples[heroPlateIdx] || CURATED_EXAMPLES[0];
  const activeHeroSwatch = HERO_NPG_SWATCHES.find((s) => s.id === heroSwatchId) || HERO_NPG_SWATCHES[1];

  const paradigmList = paradigms.length
    ? paradigms.map((p) => ({
        ...p,
        default_palette_id:
          p.id === "cs_eng"
            ? "custom_3C5488_E64B35"
            : p.default_palette_id,
      }))
    : DEFAULT_PARADIGM_META;

  const filteredCuratedExamples =
    galleryCategory === "all"
      ? CURATED_EXAMPLES
      : CURATED_EXAMPLES.filter((item) => item.category === galleryCategory);

  const showInlineDraftLink = !deck && Boolean(savedDraft) && !offlineDraftDismissed;

  if (isAdminRoute) {
    return <AdminCodesPage />;
  }

  if (isMobileViewport) {
    return <MobileLandingView plates={paradigmPlates} />;
  }

  return (
    <div style={{ height: "100vh", display: "flex", flexDirection: "column", overflow: "hidden", background: "#F6F6F3" }}>
      {/* Tier 1: Nature Journal 3px Crimson Masthead Bar (#C4161C) */}
      <div style={{ height: 3, background: "#C4161C", flexShrink: 0 }} />

      {/* Tier 2: Light Journal Issue Strip (Homepage only) */}
      {!deck && (
        <div
          style={{
            height: 26,
            padding: "0 28px",
            background: "#F6F6F3",
            borderBottom: "1px solid rgba(15, 15, 15, 0.10)",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            fontSize: 10,
            color: "#85857F",
            letterSpacing: "0.10em",
            flexShrink: 0,
          }}
          className="font-mono"
        >
          <div style={{ display: "inline-flex", alignItems: "center", gap: 10, whiteSpace: "nowrap", overflow: "hidden" }}>
            <span style={{ color: "#4A4A46", fontWeight: 600 }}>VOL. 06 · ISSUE 04</span>
            <span>·</span>
            <span>13.333 × 7.5 IN</span>
            <span>·</span>
            <span>NATIVE .PPTX</span>
          </div>
          <div style={{ display: "inline-flex", alignItems: "center", gap: 8, flexShrink: 0 }}>
            <span>NPG PALETTE</span>
            <span style={{ display: "inline-flex", alignItems: "center", gap: 3 }}>
              {["#E64B35", "#3C5488", "#00A087", "#4DBBD5"].map((hx) => (
                <span key={hx} style={{ width: 7, height: 7, background: hx, display: "inline-block" }} title={hx} />
              ))}
            </span>
          </div>
        </div>
      )}

      {/* Tier 3: Sticky Primary Navigation Masthead (strictly single-line nowrap) */}
      <header
        className="studio-topbar"
        style={{
          position: "sticky",
          top: 0,
          zIndex: 40,
          height: deck ? 48 : 52,
          padding: deck ? "0 18px" : "0 28px",
          background: "#FFFFFF",
          borderBottom: "1px solid #0F0F0F",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          flexWrap: "nowrap",
          gap: 12,
          flexShrink: 0,
        }}
      >
        {/* Left Zone: "academic" serif masthead + STUDIO mono + descriptor/project title */}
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
              alignItems: "baseline",
              gap: 6,
              flexShrink: 0,
            }}
            title="返回首页"
          >
            <span
              className="font-masthead"
              style={{
                fontSize: deck ? 19 : 21,
                fontWeight: 700,
                color: "#0F0F0F",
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
                fontSize: 9,
                fontWeight: 700,
                letterSpacing: "0.14em",
                color: "#0F0F0F",
                border: "1px solid #0F0F0F",
                borderRadius: 1,
                padding: "1px 4px",
                lineHeight: 1.15,
                transform: "translateY(-2px)",
                display: "inline-block",
              }}
            >
              STUDIO
            </span>
          </button>

          {!deck ? (
            <>
              <span style={{ width: 1, height: 14, background: "rgba(15, 15, 15, 0.16)", flexShrink: 0 }} />
              <span style={{ fontSize: 12, color: "#85857F", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                极简 PPT 排版工具
              </span>
            </>
          ) : (
            <>
              <span style={{ width: 1, height: 15, background: "rgba(15, 15, 15, 0.16)", flexShrink: 0 }} />
              <div style={{ display: "flex", alignItems: "center", gap: 8, minWidth: 0, flex: "1 1 auto", overflow: "hidden" }}>
                <span
                  title={deck.meta.deck_title}
                  style={{
                    fontSize: 13,
                    fontWeight: 600,
                    color: "#0F0F0F",
                    overflow: "hidden",
                    textOverflow: "ellipsis",
                    whiteSpace: "nowrap",
                    maxWidth: inspectorOpen ? 180 : 320,
                  }}
                >
                  {deck.meta.deck_title}
                </span>
                {(() => {
                  const matchedTpl = activeTemplateVariant
                    ? NATURE_TEMPLATES_10.find((t) => t.templateVariant === activeTemplateVariant)
                    : NATURE_TEMPLATES_10.find(
                        (t) =>
                          t.backendPackId === deck.meta.template_pack_id &&
                          t.designStyle === deck.meta.design_style &&
                          !t.templateVariant,
                      ) || NATURE_TEMPLATES_10.find((t) => t.backendPackId === deck.meta.template_pack_id && !t.templateVariant);
                  return matchedTpl ? (
                    <span
                      className="font-mono"
                      title={`当前模板：${matchedTpl.code} ${matchedTpl.name}`}
                      style={{
                        fontSize: 10.5,
                        color: "#4A4A46",
                        border: "1px solid rgba(15, 15, 15, 0.16)",
                        borderRadius: 2,
                        padding: "1px 6px",
                        background: "#F6F6F3",
                        whiteSpace: "nowrap",
                        flexShrink: 0,
                      }}
                    >
                      {matchedTpl.code} {matchedTpl.name}
                    </span>
                  ) : null;
                })()}
                <span
                  style={{
                    fontSize: 11,
                    color: saveStatus === "saving" ? "#111827" : "#9CA3AF",
                    whiteSpace: "nowrap",
                    flexShrink: 0,
                    fontVariantNumeric: "tabular-nums",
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

        {/* Center/Right Zone */}
        {deck ? (
          <>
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
                      background: activeSlideSwatch,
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
                    className={`nav-ghost-btn ${paperFigureOpen ? "active" : ""}`}
                    style={{ fontSize: 12.5, padding: "0 10px" }}
                  >
                    绘图
                  </button>
                  <button
                    type="button"
                    onClick={() => setSplitterOpen(true)}
                    className={`nav-ghost-btn ${splitterOpen ? "active" : ""}`}
                    style={{ fontSize: 12.5, padding: "0 10px" }}
                  >
                    拆图
                  </button>
                </>
              ) : (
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
            </div>

            <div style={{ display: "flex", alignItems: "center", justifyContent: "flex-end", gap: 6, flex: "0 0 auto", flexShrink: 0, flexWrap: "nowrap" }}>
              {!isHostedAiActive(aiConfig) && (
                <button
                  type="button"
                  className="nav-ghost-btn"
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
                style={{ height: 32, padding: "0 14px", fontSize: 12, whiteSpace: "nowrap" }}
              >
                导出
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
          </>
        ) : (
          /* Homepage Right Nav: 5 unified pure-text ghost buttons (zero boxed capsules) */
          <nav style={{ display: "flex", alignItems: "center", gap: 2, flexShrink: 0, flexWrap: "nowrap" }}>
            <button
              type="button"
              onClick={() => setTemplateGalleryOpen(true)}
              className={`nav-ghost-btn ${templateGalleryOpen ? "active" : ""}`}
            >
              <span>模板库</span>
              <span className="font-mono" style={{ fontSize: 10.5, color: "#85857F" }}>10</span>
            </button>
            <button
              type="button"
              onClick={() => {
                trackFunnelEvent("open_studio_or_import");
                setPaperFigureTab("v6studio");
                setPaperFigureV6SubTab("charts");
                setPaperFigureOpen(true);
              }}
              className={`nav-ghost-btn ${paperFigureOpen ? "active" : ""}`}
            >
              绘图
            </button>
            <button
              type="button"
              onClick={() => setSplitterOpen(true)}
              className={`nav-ghost-btn ${splitterOpen ? "active" : ""}`}
            >
              拆图
            </button>
            {!isHostedAiActive(aiConfig) && (
              <button
                type="button"
                onClick={() => {
                  trackFunnelEvent("click_get_code");
                  setPricingOpen(true);
                }}
                className={`nav-ghost-btn ${pricingOpen ? "active" : ""}`}
                title="方案与兑换码激活"
              >
                Pro
              </button>
            )}
            <button
              type="button"
              onClick={() => setSettingsDrawerOpen((v) => !v)}
              className={`nav-ghost-btn ${settingsDrawerOpen ? "active" : ""}`}
              title="模型设置、默认学科、机构署名与工程文件"
            >
              <span>设置</span>
              {isCloudAiActive(aiConfig) && (
                <span style={{ width: 5, height: 5, borderRadius: 99, background: "#00A087", display: "inline-block" }} />
              )}
            </button>
          </nav>
        )}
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
                        borderRadius: 2,
                        border: selected ? "1.5px solid #0F0F0F" : "1px solid rgba(15,15,15,0.16)",
                        background: selected ? "#F6F6F3" : "#FFFFFF",
                        color: "#0F0F0F",
                        cursor: "pointer",
                        textAlign: "left",
                        transition: "border-color 140ms ease, background 140ms ease",
                      }}
                    >
                      <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                        <span className="font-mono" style={{ fontSize: 9.5, fontWeight: 600, padding: "2px 6px", borderRadius: 2, background: selected ? "#0F0F0F" : "#ECECE8", color: selected ? "#FFFFFF" : "#4A4A46" }}>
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
        <main style={{ flex: 1, overflowY: "auto", overflowX: "hidden", background: "#F6F6F3" }}>
          <div className="editorial-fade-in" style={{ paddingBottom: 40 }}>
            {/* 12-Column Asymmetric Hero (Left 5: Pure White Editorial + Sharp Input Instrument | Right 7: Live Plate Stage #ECECE8) */}
            <div
              style={{
                maxWidth: 1320,
                margin: "0 auto",
                background: "#FFFFFF",
                borderLeft: "1px solid rgba(15, 15, 15, 0.10)",
                borderRight: "1px solid rgba(15, 15, 15, 0.10)",
                borderBottom: "1px solid #0F0F0F",
              }}
            >
              <section className="swiss-hero-grid">
                {/* LEFT 5 COLUMNS: Editorial Headline + Sharp Input Instrument */}
                <div
                  style={{
                    padding: "32px 32px 28px",
                    background: "#FFFFFF",
                    borderRight: "1px solid rgba(15, 15, 15, 0.12)",
                    display: "flex",
                    flexDirection: "column",
                    justifyContent: "space-between",
                    gap: 18,
                    minWidth: 0,
                  }}
                >
                  <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                    <div className="kicker" style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                      <span style={{ width: 6, height: 6, background: "#C4161C", display: "inline-block" }} />
                      <span>EDITORIAL COMPOSER · ZERO API REQUIRED</span>
                    </div>

                    <h1
                      style={{
                        margin: 0,
                        fontSize: "clamp(27px, 2.45vw, 35px)",
                        lineHeight: 1.22,
                        fontWeight: 700,
                        letterSpacing: "-0.025em",
                        color: "#0F0F0F",
                        textAlign: "left",
                      }}
                    >
                      把零散文稿，整理成纯白极简 PPT
                      <span style={{ color: "#C4161C" }}>.</span>
                    </h1>

                    <p
                      style={{
                        margin: 0,
                        fontSize: 13.5,
                        color: "#4A4A46",
                        lineHeight: 1.65,
                        textAlign: "left",
                      }}
                    >
                      粘贴大纲或上传 Word / PDF，无需填 API，直接生成可在 PowerPoint 里自由修改的 .pptx。
                    </p>

                    {/* Balanced Draft Recovery Strip (Hidden when no draft) */}
                    {showInlineDraftLink && savedDraft && (
                      <div
                        style={{
                          display: "flex",
                          alignItems: "center",
                          justifyContent: "space-between",
                          gap: 10,
                          padding: "7px 10px",
                          background: "#F6F6F3",
                          border: "1px solid rgba(15, 15, 15, 0.14)",
                          borderRadius: 2,
                          fontSize: 11.5,
                        }}
                      >
                        <span style={{ display: "inline-flex", alignItems: "center", gap: 6, minWidth: 0, overflow: "hidden" }} title={savedDraft.title}>
                          <FileText size={12} strokeWidth={1.6} style={{ color: "#C4161C", flexShrink: 0 }} />
                          <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", fontWeight: 600, color: "#0F0F0F" }}>
                            {truncateBalancedTitle(savedDraft.title, 20)}
                          </span>
                          <span className="font-mono" style={{ fontSize: 10.5, color: "#85857F", flexShrink: 0 }}>
                            {formatSavedClock(savedDraft.savedAt)}
                          </span>
                        </span>
                        <div style={{ display: "inline-flex", alignItems: "center", gap: 10, flexShrink: 0 }}>
                          <button
                            type="button"
                            onClick={handleResumeDraft}
                            style={{ border: "none", background: "transparent", padding: 0, cursor: "pointer", color: "#0F0F0F", fontWeight: 700, fontSize: 11.5 }}
                          >
                            继续编辑
                          </button>
                          <button
                            type="button"
                            onClick={() => {
                              void clearLatestDraft();
                              setSavedDraft(null);
                              setOfflineDraftDismissed(true);
                            }}
                            style={{ border: "none", background: "transparent", padding: 0, cursor: "pointer", color: "#85857F", fontSize: 11.5 }}
                          >
                            忽略
                          </button>
                        </div>
                      </div>
                    )}

                    {/* Sharp 1px #0F0F0F Input Instrument + 4px 4px offset shadow */}
                    <div
                      className={`swiss-instrument ${quickDragging ? "is-dragging" : ""}`}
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
                      {/* Instrument Mode Bar: 01 | 02 | 03 */}
                      <div
                        style={{
                          display: "grid",
                          gridTemplateColumns: "repeat(3, minmax(0, 1fr))",
                          borderBottom: "1px solid rgba(15, 15, 15, 0.14)",
                          background: "#F6F6F3",
                        }}
                      >
                        {(
                          [
                            { id: "doc", num: "01", label: "文稿出 PPT" },
                            { id: "chart", num: "02", label: "数据画图" },
                            { id: "split", num: "03", label: "组合拆图" },
                          ] as const
                        ).map((t, ti) => {
                          const active = instrumentMode === t.id;
                          return (
                            <button
                              key={t.id}
                              type="button"
                              onClick={() => setInstrumentMode(t.id)}
                              style={{
                                height: 34,
                                padding: "0 6px",
                                border: "none",
                                borderRight: ti < 2 ? "1px solid rgba(15, 15, 15, 0.12)" : "none",
                                borderBottom: active ? "2px solid #C4161C" : "2px solid transparent",
                                background: active ? "#FFFFFF" : "#F6F6F3",
                                color: active ? "#0F0F0F" : "#85857F",
                                fontSize: 11.5,
                                fontWeight: active ? 600 : 500,
                                cursor: "pointer",
                                display: "inline-flex",
                                alignItems: "center",
                                justifyContent: "center",
                                gap: 4,
                                whiteSpace: "nowrap",
                              }}
                            >
                              <span className="font-mono" style={{ fontSize: 10, color: active ? "#C4161C" : "#85857F" }}>
                                {t.num}
                              </span>
                              <span>{t.label}</span>
                            </button>
                          );
                        })}
                      </div>

                      {instrumentMode === "doc" && (
                        <>
                          <div style={{ padding: "12px 14px 10px", display: "flex", flexDirection: "column", gap: 8 }}>
                            <textarea
                              rows={6}
                              value={quickInputText}
                              onChange={(e) => setQuickInputText(e.target.value)}
                              onKeyDown={(e) => {
                                if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
                                  e.preventDefault();
                                  void handleQuickDirectGenerate();
                                }
                              }}
                              placeholder={"粘贴汇报提纲、正文或 Markdown 表格（支持 ## 标题与 | 表格 |）…\n也可直接拖入 Word (.docx) 或 PDF 文件，本地解析免费直出。"}
                              style={{
                                width: "100%",
                                border: "none",
                                outline: "none",
                                resize: "none",
                                background: "transparent",
                                fontSize: 13,
                                lineHeight: 1.65,
                                color: "#0F0F0F",
                                fontFamily: "inherit",
                                minHeight: 118,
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
                                  borderRadius: 2,
                                  background: "#F6F6F3",
                                  border: "1px solid rgba(15, 15, 15, 0.16)",
                                  fontSize: 12,
                                  color: "#0F0F0F",
                                }}
                              >
                                <span style={{ display: "inline-flex", alignItems: "center", gap: 6, minWidth: 0, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                                  <FileText size={12} style={{ color: "#4A4A46", flexShrink: 0 }} />
                                  <span style={{ overflow: "hidden", textOverflow: "ellipsis", fontWeight: 500 }}>{quickInputFile.name}</span>
                                  <span className="font-mono" style={{ color: "#85857F", fontSize: 10.5 }}>
                                    {(quickInputFile.size / 1024).toFixed(0)} KB
                                  </span>
                                </span>
                                <button
                                  type="button"
                                  aria-label="移除文件"
                                  onClick={() => setQuickInputFile(null)}
                                  style={{ border: "none", background: "transparent", color: "#4A4A46", cursor: "pointer", padding: 2, display: "inline-flex" }}
                                >
                                  <X size={13} />
                                </button>
                              </div>
                            )}

                            {/* 3 Quick-Fill Sample Buttons */}
                            <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap", paddingTop: 2 }}>
                              <span className="font-mono" style={{ fontSize: 10, color: "#85857F", letterSpacing: "0.04em" }}>
                                试填:
                              </span>
                              {QUICK_FILL_PROMPTS.map((qp) => (
                                <button
                                  key={qp.id}
                                  type="button"
                                  onClick={() => {
                                    setQuickInputText(qp.text);
                                    setQuickInputFile(null);
                                  }}
                                  style={{
                                    height: 22,
                                    padding: "0 8px",
                                    borderRadius: 2,
                                    border: "1px solid rgba(15, 15, 15, 0.14)",
                                    background: "#F6F6F3",
                                    color: "#4A4A46",
                                    fontSize: 11,
                                    cursor: "pointer",
                                    transition: "border-color 120ms ease, color 120ms ease",
                                  }}
                                >
                                  {qp.label}
                                </button>
                              ))}
                            </div>
                          </div>

                          {/* Instrument Footer Actions */}
                          <div
                            style={{
                              display: "flex",
                              alignItems: "center",
                              justifyContent: "space-between",
                              gap: 8,
                              padding: "9px 12px",
                              borderTop: "1px solid rgba(15, 15, 15, 0.12)",
                              background: "#F6F6F3",
                              flexWrap: "wrap",
                            }}
                          >
                            <div style={{ display: "inline-flex", alignItems: "center", gap: 4 }}>
                              <button
                                type="button"
                                className="studio-inline-link"
                                style={{ fontSize: 11.5, padding: "4px 7px" }}
                                onClick={() => quickFileInputRef.current?.click()}
                                title="上传 Word / PDF / Markdown / 工程文件"
                              >
                                <Upload size={12.5} strokeWidth={1.6} /> 上传文件
                              </button>
                              <button
                                type="button"
                                className="studio-inline-link"
                                style={{ fontSize: 11.5, padding: "4px 7px" }}
                                onClick={() => setBrandingOpen(true)}
                              >
                                署名
                                {(hasCustomLogo(institutionProfile) || Boolean(institutionProfile.universityZh.trim())) && (
                                  <span style={{ width: 5, height: 5, background: "#C4161C", display: "inline-block" }} />
                                )}
                              </button>
                            </div>

                            <div style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                              <button
                                type="button"
                                className="studio-btn-ghost"
                                style={{ height: 32, padding: "0 10px", fontSize: 12 }}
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
                                disabled={importBusy || Boolean(loadingExampleId)}
                                onClick={() => void handleQuickDirectGenerate()}
                                className="studio-btn-dark"
                                style={{ height: 32, padding: "0 14px", fontSize: 12 }}
                              >
                                {importBusy ? "生成中…" : "立即生成 PPT →"}
                              </button>
                            </div>
                          </div>
                        </>
                      )}

                      {instrumentMode === "chart" && (
                        <div style={{ padding: "22px 16px", display: "flex", flexDirection: "column", gap: 14, minHeight: 204, justifyContent: "space-between" }}>
                          <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                            <div style={{ fontSize: 13.5, fontWeight: 600, color: "#0F0F0F" }}>
                              24 种统计图表 · 粘贴数据直接出图
                            </div>
                            <p style={{ margin: 0, fontSize: 12.5, color: "#4A4A46", lineHeight: 1.6 }}>
                              支持柱状散点、云雨图、折线误差带、森林图、热图与 4PL 剂量曲线，内置显著性检验（星号 / 字母 / 精确 P 值）与 NPG 色板，可直接下载 PNG / SVG / PDF 或单页 PPTX。
                            </p>
                          </div>
                          <div style={{ display: "flex", alignItems: "center", justifyContent: "flex-end", gap: 8 }}>
                            <button
                              type="button"
                              className="studio-btn-dark"
                              style={{ height: 34, padding: "0 16px", fontSize: 12.5 }}
                              onClick={() => {
                                trackFunnelEvent("open_studio_or_import");
                                setPaperFigureTab("v6studio");
                                setPaperFigureV6SubTab("charts");
                                setPaperFigureOpen(true);
                              }}
                            >
                              <BarChart3 size={13} /> 打开数据绘图工坊 →
                            </button>
                          </div>
                        </div>
                      )}

                      {instrumentMode === "split" && (
                        <div style={{ padding: "22px 16px", display: "flex", flexDirection: "column", gap: 14, minHeight: 204, justifyContent: "space-between" }}>
                          <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                            <div style={{ fontSize: 13.5, fontWeight: 600, color: "#0F0F0F" }}>
                              多合一组合图自动切分与去杂边
                            </div>
                            <p style={{ margin: 0, fontSize: 12.5, color: "#4A4A46", lineHeight: 1.6 }}>
                              直接拖入论文组合图或长截图，自动按空白沟槽切分为 (a)–(d) 独立子图，支持手动框选微调、批量导出高清图或一键生成文献精读 PPT。
                            </p>
                          </div>
                          <div style={{ display: "flex", alignItems: "center", justifyContent: "flex-end", gap: 8 }}>
                            <button
                              type="button"
                              className="studio-btn-ghost"
                              style={{ height: 34, padding: "0 12px", fontSize: 12 }}
                              onClick={() => quickFileInputRef.current?.click()}
                            >
                              <Upload size={13} /> 选择图片
                            </button>
                            <button
                              type="button"
                              className="studio-btn-dark"
                              style={{ height: 34, padding: "0 16px", fontSize: 12.5 }}
                              onClick={() => setSplitterOpen(true)}
                            >
                              <Scissors size={13} /> 打开拆图工具 →
                            </button>
                          </div>
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Subtle keyboard hint line */}
                  <div className="font-mono" style={{ display: "flex", alignItems: "center", justifyContent: "space-between", fontSize: 10.5, color: "#85857F" }}>
                    <span>CTRL + ENTER 快速生成</span>
                    <span>支持 .DOCX / .PDF / .MD / .PNG</span>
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

                {/* RIGHT 7 COLUMNS: Journal Live Plate Stage (#ECECE8) */}
                <div
                  style={{
                    background: "#ECECE8",
                    padding: "18px 26px 18px",
                    display: "flex",
                    flexDirection: "column",
                    justifyContent: "space-between",
                    gap: 14,
                    minWidth: 0,
                  }}
                >
                  {/* Top Architectural Ruler Bar + 4 Live NPG Color Dots */}
                  <div
                    className="plate-ruler-bar"
                    style={{
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "space-between",
                      gap: 12,
                      paddingBottom: 9,
                      borderBottom: "1px solid rgba(15, 15, 15, 0.16)",
                    }}
                  >
                    <span className="font-mono" style={{ fontSize: 10.5, fontWeight: 600, color: "#4A4A46", letterSpacing: "0.08em" }}>
                      PLATE 0{heroPlateIdx + 1} | 13.333 × 7.5 IN
                    </span>
                    <div style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
                      <span className="font-mono" style={{ fontSize: 10, color: "#85857F", letterSpacing: "0.06em" }}>
                        {activeHeroSwatch.label}
                      </span>
                      <div style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                        {HERO_NPG_SWATCHES.map((sw) => {
                          const active = sw.id === heroSwatchId;
                          return (
                            <button
                              key={sw.id}
                              type="button"
                              title={`切换样张数据主色：${sw.label} (${sw.primary})`}
                              aria-label={`切换样张配色为${sw.label}`}
                              aria-pressed={active}
                              onClick={() => {
                                setHeroSwatchId(sw.id);
                                setLandingPaletteOverride(sw.paletteId);
                              }}
                              style={{
                                width: 13,
                                height: 13,
                                borderRadius: 999,
                                border: "none",
                                background: sw.primary,
                                cursor: "pointer",
                                padding: 0,
                                boxShadow: active
                                  ? "0 0 0 2px #ECECE8, 0 0 0 3.5px #0F0F0F"
                                  : "0 0 0 1px rgba(15, 15, 15, 0.18)",
                                transition: "transform 120ms ease, box-shadow 120ms ease",
                                transform: active ? "scale(1.1)" : "scale(1)",
                              }}
                            />
                          );
                        })}
                      </div>
                    </div>
                  </div>

                  {/* Center Floating Pure-White 16:9 Live Slide Plate */}
                  <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                    <div
                      onClick={() =>
                        void handleOpenCuratedExample({
                          ...activeHeroExample,
                          paletteId: activeHeroSwatch.paletteId,
                          primaryColor: activeHeroSwatch.primary,
                          secondaryColor: activeHeroSwatch.secondary,
                        })
                      }
                      title="点击直接打开该套完整示例进入编辑"
                      style={{
                        width: "100%",
                        aspectRatio: "16 / 9",
                        background: "#FFFFFF",
                        border: "1px solid rgba(15, 15, 15, 0.18)",
                        borderRadius: 2,
                        overflow: "hidden",
                        boxShadow: "0 16px 36px -14px rgba(15, 15, 15, 0.22), 3px 3px 0 rgba(15, 15, 15, 0.05)",
                        cursor: loadingExampleId ? "wait" : "pointer",
                      }}
                    >
                      <ExampleVectorThumbnail
                        item={activeHeroExample}
                        overridePrimary={activeHeroSwatch.primary}
                        overrideSecondary={activeHeroSwatch.secondary}
                      />
                    </div>

                    <p style={{ margin: 0, fontSize: 11.5, color: "#4A4A46", lineHeight: 1.55 }}>
                      <strong className="font-masthead" style={{ fontStyle: "italic", color: "#0F0F0F", fontWeight: 700 }}>
                        Fig. {heroPlateIdx + 1}
                      </strong>
                      <span style={{ color: "#85857F", margin: "0 6px" }}>|</span>
                      导出样张参考：纯白画布、细线分隔与清晰数据配色，文字和图表均可在本地 PPT 中继续编辑。
                    </p>
                  </div>

                  {/* Bottom Plate Selector & Full Outline Link */}
                  <div
                    style={{
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "space-between",
                      gap: 10,
                      paddingTop: 10,
                      borderTop: "1px solid rgba(15, 15, 15, 0.14)",
                    }}
                  >
                    <div style={{ display: "inline-flex", alignItems: "center", gap: 4 }}>
                      {([0, 1, 2] as const).map((idx) => {
                        const active = heroPlateIdx === idx;
                        return (
                          <button
                            key={idx}
                            type="button"
                            onClick={() => setHeroPlateIdx(idx)}
                            className="font-mono"
                            style={{
                              height: 26,
                              padding: "0 10px",
                              borderRadius: 2,
                              border: active ? "1px solid #0F0F0F" : "1px solid rgba(15, 15, 15, 0.16)",
                              background: active ? "#0F0F0F" : "#FFFFFF",
                              color: active ? "#FFFFFF" : "#4A4A46",
                              fontSize: 11,
                              fontWeight: active ? 600 : 500,
                              cursor: "pointer",
                            }}
                          >
                            Fig. {idx + 1}
                          </button>
                        );
                      })}
                    </div>

                    <button
                      type="button"
                      disabled={Boolean(loadingExampleId) || importBusy}
                      onClick={() =>
                        void handleOpenCuratedExample({
                          ...activeHeroExample,
                          paletteId: activeHeroSwatch.paletteId,
                          primaryColor: activeHeroSwatch.primary,
                          secondaryColor: activeHeroSwatch.secondary,
                        })
                      }
                      style={{
                        border: "none",
                        background: "transparent",
                        padding: "3px 4px",
                        fontSize: 12,
                        fontWeight: 600,
                        color: "#0F0F0F",
                        cursor: loadingExampleId ? "wait" : "pointer",
                        display: "inline-flex",
                        alignItems: "center",
                        gap: 4,
                      }}
                    >
                      {loadingExampleId === activeHeroExample.id
                        ? "正在生成整套…"
                        : `查看整套大纲（${activeHeroExample.pageCount} 页）↗`}
                    </button>
                  </div>
                </div>
              </section>

              {/* 4-Column Restrained Spec Strip */}
              <div
                className="swiss-specs-4col"
                style={{
                  borderTop: "1px solid rgba(15, 15, 15, 0.12)",
                  background: "#FFFFFF",
                }}
              >
                {[
                  { num: "01", title: "本地解析免费用", sub: "Word / PDF / Markdown 离线拆页" },
                  { num: "02", title: "纯白无框高留白", sub: "90% 纯白骨架 + 10% NPG 数据色" },
                  { num: "03", title: "保留原文不乱改", sub: "数字、单位与 Markdown 表格直出" },
                  { num: "04", title: "导出可编辑 .pptx", sub: "原生文本框、三线表与矢量图表" },
                ].map((sp, si) => (
                  <div
                    key={sp.num}
                    style={{
                      padding: "14px 20px",
                      borderRight: si < 3 ? "1px solid rgba(15, 15, 15, 0.10)" : "none",
                      display: "flex",
                      flexDirection: "column",
                      gap: 3,
                    }}
                  >
                    <div style={{ display: "flex", alignItems: "baseline", gap: 8 }}>
                      <span className="font-mono" style={{ fontSize: 10, fontWeight: 700, color: "#C4161C" }}>
                        {sp.num}
                      </span>
                      <span style={{ fontSize: 13, fontWeight: 600, color: "#0F0F0F" }}>{sp.title}</span>
                    </div>
                    <span style={{ fontSize: 11.5, color: "#85857F", paddingLeft: 21 }}>{sp.sub}</span>
                  </div>
                ))}
              </div>
            </div>

            {/* Double-Rule 2-Column Editorial Gallery Wall (Figures a–f, 10–18 pages each) */}
            <section style={{ maxWidth: 1320, margin: "44px auto 0", padding: "0 28px" }}>
              <div className="swiss-double-rule" />
              <div
                style={{
                  display: "flex",
                  alignItems: "flex-end",
                  justifyContent: "space-between",
                  gap: 16,
                  padding: "18px 0 22px",
                  flexWrap: "wrap",
                }}
              >
                <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
                  <span className="kicker">FIGURES a–f · FULL SAMPLE DECKS</span>
                  <div style={{ display: "inline-flex", alignItems: "baseline", gap: 10 }}>
                    <h2 style={{ margin: 0, fontSize: 20, fontWeight: 700, color: "#0F0F0F", letterSpacing: "-0.02em" }}>
                      精选完整示例
                    </h2>
                    <span className="font-mono" style={{ fontSize: 12, color: "#85857F" }}>
                      {String(filteredCuratedExamples.length).padStart(2, "0")} / 06 · 每套 10–18 页
                    </span>
                  </div>
                </div>

                <div style={{ display: "inline-flex", alignItems: "center", gap: 4, flexWrap: "wrap" }}>
                  {GALLERY_CATEGORY_TABS.map((tab) => {
                    const active = galleryCategory === tab.id;
                    const count =
                      tab.id === "all"
                        ? CURATED_EXAMPLES.length
                        : CURATED_EXAMPLES.filter((e) => e.category === tab.id).length;
                    return (
                      <button
                        key={tab.id}
                        type="button"
                        onClick={() => setGalleryCategory(tab.id)}
                        style={{
                          height: 28,
                          padding: "0 11px",
                          borderRadius: 2,
                          border: active ? "1px solid #0F0F0F" : "1px solid rgba(15, 15, 15, 0.16)",
                          background: active ? "#0F0F0F" : "#FFFFFF",
                          color: active ? "#FFFFFF" : "#4A4A46",
                          fontSize: 12,
                          fontWeight: 500,
                          cursor: "pointer",
                          display: "inline-flex",
                          alignItems: "center",
                          gap: 5,
                        }}
                      >
                        <span>{tab.label}</span>
                        <span className="font-mono" style={{ fontSize: 10.5, opacity: active ? 0.78 : 0.65 }}>
                          {String(count).padStart(2, "0")}
                        </span>
                      </button>
                    );
                  })}
                </div>
              </div>

              <div className="swiss-gallery-2col">
                {filteredCuratedExamples.map((ex) => {
                  const isLoading = loadingExampleId === ex.id;
                  const disabled = Boolean(loadingExampleId) || importBusy;
                  return (
                    <button
                      key={ex.id}
                      type="button"
                      disabled={disabled}
                      className="gallery-exhibit"
                      onClick={() => void handleOpenCuratedExample(ex)}
                      style={{
                        cursor: isLoading ? "wait" : disabled ? "default" : "pointer",
                        opacity: disabled && !isLoading ? 0.65 : 1,
                      }}
                    >
                      <div className="gallery-exhibit-frame">
                        <ExampleVectorThumbnail item={ex} />
                      </div>
                      <div
                        style={{
                          marginTop: 11,
                          paddingTop: 8,
                          borderTop: "1px solid rgba(15, 15, 15, 0.12)",
                          display: "flex",
                          alignItems: "baseline",
                          justifyContent: "space-between",
                          gap: 12,
                        }}
                      >
                        <span style={{ display: "inline-flex", alignItems: "baseline", gap: 6, minWidth: 0 }}>
                          <span className="font-masthead" style={{ fontSize: 14, fontWeight: 700, fontStyle: "italic", color: "#C4161C" }}>
                            {ex.panelLetter}
                          </span>
                          <span style={{ color: "rgba(15, 15, 15, 0.25)", fontSize: 12 }}>|</span>
                          <span style={{ fontSize: 14.5, fontWeight: 600, color: "#0F0F0F", letterSpacing: "-0.01em" }}>
                            {isLoading ? `${ex.title} · 生成中…` : ex.title}
                          </span>
                        </span>
                        <span className="font-mono" style={{ fontSize: 11, color: "#85857F", whiteSpace: "nowrap", flexShrink: 0 }}>
                          {ex.pageCount} 页 · {ex.categoryLabel}
                        </span>
                      </div>
                      <span
                        style={{
                          marginTop: 3,
                          fontSize: 12,
                          color: "#4A4A46",
                          overflow: "hidden",
                          textOverflow: "ellipsis",
                          whiteSpace: "nowrap",
                        }}
                      >
                        {ex.subtitle}
                      </span>
                    </button>
                  );
                })}
              </div>
            </section>

            {/* Inverted-Black Template Archive CTA Band */}
            <section style={{ maxWidth: 1320, margin: "44px auto 0", padding: "0 28px" }}>
              <div
                style={{
                  background: "#0F0F0F",
                  color: "#FFFFFF",
                  borderRadius: 2,
                  padding: "26px 32px",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  gap: 20,
                  flexWrap: "wrap",
                }}
              >
                <div style={{ display: "flex", flexDirection: "column", gap: 6, minWidth: 0 }}>
                  <span className="font-mono" style={{ fontSize: 10, fontWeight: 600, letterSpacing: "0.14em", color: "#E64B35" }}>
                    TEMPLATE ARCHIVE · 10 SUITES
                  </span>
                  <div style={{ fontSize: 18, fontWeight: 600, letterSpacing: "-0.015em", color: "#FFFFFF" }}>
                    完整保留原有 5 套 20 页经典模板 + 新增 5 套纯白无框模板
                  </div>
                  <div style={{ fontSize: 12.5, color: "rgba(255, 255, 255, 0.68)" }}>
                    典藏蓝、菱徽极简白、倒梯形顶栏、胶囊页签、拱顶侧栏与 5 套通用/数据专题模板，统一纯白画布秒开预览。
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => setTemplateGalleryOpen(true)}
                  style={{
                    height: 38,
                    padding: "0 20px",
                    borderRadius: 2,
                    border: "1px solid #FFFFFF",
                    background: "#FFFFFF",
                    color: "#0F0F0F",
                    fontSize: 13,
                    fontWeight: 600,
                    cursor: "pointer",
                    whiteSpace: "nowrap",
                    flexShrink: 0,
                  }}
                >
                  浏览模板库 10 →
                </button>
              </div>
            </section>

            {/* Editorial Colophon Footer */}
            <footer style={{ maxWidth: 1320, margin: "36px auto 0", padding: "0 28px" }}>
              <div className="swiss-double-rule" />
              <div
                style={{
                  paddingTop: 14,
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  flexWrap: "wrap",
                  gap: 12,
                  fontSize: 12,
                  color: "#85857F",
                }}
              >
                <div style={{ display: "inline-flex", alignItems: "center", gap: 16, flexWrap: "wrap" }}>
                  <span style={{ display: "inline-flex", alignItems: "baseline", gap: 5, color: "#0F0F0F" }}>
                    <span className="font-masthead" style={{ fontWeight: 700, fontSize: 14 }}>academic</span>
                    <span className="font-mono" style={{ fontSize: 9, letterSpacing: "0.1em" }}>STUDIO</span>
                  </span>
                  <button
                    type="button"
                    onClick={() => projectFileInputRef.current?.click()}
                    style={{ border: "none", background: "transparent", padding: 0, cursor: "pointer", color: "#4A4A46", fontSize: 12, display: "inline-flex", alignItems: "center", gap: 5 }}
                  >
                    <FolderOpen size={12} strokeWidth={1.6} /> 打开本地工程
                  </button>
                  <button
                    type="button"
                    onClick={() => setBrandingOpen(true)}
                    style={{ border: "none", background: "transparent", padding: 0, cursor: "pointer", color: "#4A4A46", fontSize: 12, display: "inline-flex", alignItems: "center", gap: 5 }}
                  >
                    机构署名
                    {(hasCustomLogo(institutionProfile) || Boolean(institutionProfile.universityZh.trim())) && (
                      <span style={{ width: 5, height: 5, background: "#C4161C", display: "inline-block" }} />
                    )}
                  </button>
                  <button
                    type="button"
                    onClick={() => setTemplateGalleryOpen(true)}
                    style={{ border: "none", background: "transparent", padding: 0, cursor: "pointer", color: "#4A4A46", fontSize: 12 }}
                  >
                    模板库 10
                  </button>
                </div>
                <span className="font-mono" style={{ fontSize: 10.5 }}>
                  本地解析免费 · 校徽与草稿仅存浏览器 · VOL. 06 · ISSUE 04
                </span>
              </div>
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

      <TemplateGalleryModal
        open={templateGalleryOpen}
        onClose={() => setTemplateGalleryOpen(false)}
        palettes={palettes}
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
