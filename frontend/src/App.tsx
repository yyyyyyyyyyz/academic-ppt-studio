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
  type CuratedExampleItem,
  type GalleryCategory,
} from "./data/curatedExamples";
import { ExampleVectorThumbnail } from "./components/SlideVectorThumbnail";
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
      });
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
  const landingPaletteId = landingPaletteOverride || "custom_3C5488_E64B35";
  const uiPrimary = "#18181B";
  const activeSlideSwatch = deck ? resolvePaletteAccent(deck.meta.palette_id, palettes) : "#3C5488";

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
    <div style={{ height: "100vh", display: "flex", flexDirection: "column", overflow: "hidden", background: deck ? "var(--paper-bg)" : "#FFFFFF" }}>
      {/* Frosted Minimal Single-Row Topbar (Zero colored top stripe, pure monochrome shell) */}
      <header
        className="studio-topbar"
        style={{
          position: "sticky",
          top: 0,
          zIndex: 40,
          height: 56,
          padding: deck ? "0 20px" : "0 28px",
          background: "rgba(255, 255, 255, 0.84)",
          backdropFilter: "blur(12px)",
          WebkitBackdropFilter: "blur(12px)",
          borderBottom: "1px solid rgba(15, 23, 42, 0.06)",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          flexWrap: "nowrap",
          gap: 12,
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
              gap: 8,
              flexShrink: 0,
            }}
            title="返回首页"
          >
            <span
              style={{
                width: 24,
                height: 24,
                borderRadius: 6,
                background: uiPrimary,
                color: "#FFFFFF",
                fontSize: 12,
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
            <span style={{ fontSize: 15, fontWeight: 600, color: "#111827", letterSpacing: "-0.025em", whiteSpace: "nowrap" }}>
              Academic Studio
            </span>
          </button>

          {deck && (
            <>
              <span style={{ width: 1, height: 16, background: "#E5E7EB", flexShrink: 0 }} />
              <div style={{ display: "flex", alignItems: "center", gap: 8, minWidth: 0, flex: "1 1 auto", overflow: "hidden" }}>
                <span
                  title={deck.meta.deck_title}
                  style={{
                    fontSize: 13,
                    fontWeight: 600,
                    color: "#111827",
                    overflow: "hidden",
                    textOverflow: "ellipsis",
                    whiteSpace: "nowrap",
                    maxWidth: inspectorOpen ? 200 : 360,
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
                        borderRadius: 8,
                        border: selected ? "1.5px solid #18181B" : "1px solid #E5E7EB",
                        background: selected ? "#F9FAFB" : "#FFFFFF",
                        color: "#111827",
                        cursor: "pointer",
                        textAlign: "left",
                        transition: "border-color 140ms ease, background 140ms ease",
                      }}
                    >
                      <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                        <span className="font-mono" style={{ fontSize: 9.5, fontWeight: 600, padding: "2px 6px", borderRadius: 6, background: selected ? "#18181B" : "#F3F4F6", color: selected ? "#FFFFFF" : "#4B5563" }}>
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
                    style={{ padding: "5px 12px", borderRadius: 6, border: "1px solid rgba(255,255,255,0.22)", background: "#FFFFFF", color: "#18181B", fontSize: 11.5, fontWeight: 600, cursor: "pointer" }}
                  >
                    下一步 →
                  </button>
                ) : (
                  <button
                    type="button"
                    onClick={handleDismissOnboard}
                    style={{ padding: "5px 12px", borderRadius: 6, border: "1px solid rgba(255,255,255,0.22)", background: "#FFFFFF", color: "#18181B", fontSize: 11.5, fontWeight: 600, cursor: "pointer" }}
                  >
                    开始编辑
                  </button>
                )}
              </div>
            </div>
          )}
        </div>
      ) : (
        <main className="landing-atmosphere" style={{ flex: 1, overflowY: "auto", overflowX: "hidden" }}>
          <div className="landing-dot-grid" aria-hidden="true" />

          <div className="editorial-fade-in" style={{ position: "relative", zIndex: 1, paddingBottom: 40 }}>
            {/* Centered Hero + Hero Composer */}
            <section style={{ maxWidth: 920, margin: "0 auto", padding: "44px 24px 0", display: "flex", flexDirection: "column", alignItems: "center" }}>
              <div
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  gap: 6,
                  padding: "4px 12px",
                  borderRadius: 999,
                  border: "1px solid rgba(15, 23, 42, 0.08)",
                  background: "rgba(255, 255, 255, 0.78)",
                  fontSize: 11,
                  fontWeight: 500,
                  letterSpacing: "0.08em",
                  color: "#6B7280",
                  marginBottom: 16,
                }}
              >
                极简排版 · 原生可编辑 PPTX
              </div>

              <h1
                style={{
                  margin: 0,
                  textAlign: "center",
                  fontSize: "clamp(34px, 3.6vw, 42px)",
                  lineHeight: 1.15,
                  fontWeight: 600,
                  letterSpacing: "-0.03em",
                  color: "#0F172A",
                }}
              >
                把文稿和数据，快速变成极简 PPT
              </h1>

              <p
                style={{
                  margin: "12px 0 32px",
                  textAlign: "center",
                  fontSize: 15.5,
                  color: "#64748B",
                  lineHeight: 1.6,
                  maxWidth: 620,
                }}
              >
                粘贴文字或拖入 Word / PDF，无需配置 AI，一键导出纯白无框可编辑 PPTX。
              </p>

              {/* Hero Composer */}
              <div
                className={`hero-composer ${quickDragging ? "is-dragging" : ""}`}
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
                  padding: "20px 24px 16px",
                  display: "flex",
                  flexDirection: "column",
                  gap: 12,
                }}
              >
                {/* Balanced Draft Recovery Strip (left: doc + name, right: actions) */}
                {showInlineDraftLink && savedDraft && (
                  <div
                    style={{
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "space-between",
                      gap: 12,
                      paddingBottom: 10,
                      borderBottom: "1px solid #F1F5F9",
                      fontSize: 12,
                    }}
                  >
                    <span
                      style={{
                        display: "inline-flex",
                        alignItems: "center",
                        gap: 6,
                        minWidth: 0,
                        color: "#4B5563",
                        overflow: "hidden",
                      }}
                      title={savedDraft.title}
                    >
                      <FileText size={13} strokeWidth={1.6} style={{ color: "#6B7280", flexShrink: 0 }} />
                      <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", fontWeight: 500, color: "#111827" }}>
                        {truncateBalancedTitle(savedDraft.title, 26)}
                      </span>
                      <span style={{ color: "#9CA3AF", fontSize: 11, whiteSpace: "nowrap", flexShrink: 0, fontVariantNumeric: "tabular-nums" }}>
                        {formatSavedClock(savedDraft.savedAt)}
                      </span>
                    </span>
                    <div style={{ display: "inline-flex", alignItems: "center", gap: 12, flexShrink: 0 }}>
                      <button
                        type="button"
                        onClick={handleResumeDraft}
                        style={{
                          border: "none",
                          background: "transparent",
                          padding: 0,
                          cursor: "pointer",
                          color: "#111827",
                          fontWeight: 600,
                          fontSize: 12,
                        }}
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
                        style={{ border: "none", background: "transparent", color: "#9CA3AF", cursor: "pointer", fontSize: 12, padding: 0 }}
                      >
                        忽略
                      </button>
                    </div>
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
                    fontSize: 14.5,
                    lineHeight: 1.65,
                    color: "#111827",
                    fontFamily: "inherit",
                    minHeight: 112,
                  }}
                />

                {quickInputFile && (
                  <div
                    style={{
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "space-between",
                      gap: 8,
                      padding: "7px 12px",
                      borderRadius: 8,
                      background: "#F3F4F6",
                      border: "1px solid #E5E7EB",
                      fontSize: 12.5,
                      color: "#111827",
                    }}
                  >
                    <span style={{ display: "inline-flex", alignItems: "center", gap: 6, minWidth: 0, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                      <FileText size={13} strokeWidth={1.6} style={{ color: "#4B5563", flexShrink: 0 }} />
                      <span style={{ overflow: "hidden", textOverflow: "ellipsis", fontWeight: 500 }}>{quickInputFile.name}</span>
                      <span style={{ color: "#6B7280", fontSize: 11, fontVariantNumeric: "tabular-nums" }}>
                        {(quickInputFile.size / 1024).toFixed(0)} KB
                      </span>
                    </span>
                    <button
                      type="button"
                      aria-label="移除文件"
                      onClick={() => setQuickInputFile(null)}
                      style={{ border: "none", background: "transparent", color: "#6B7280", cursor: "pointer", padding: 2, display: "inline-flex" }}
                    >
                      <X size={13} />
                    </button>
                  </div>
                )}

                {/* Bottom Action Bar */}
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    gap: 10,
                    paddingTop: 12,
                    borderTop: "1px solid #F1F5F9",
                    flexWrap: "wrap",
                  }}
                >
                  <div style={{ display: "inline-flex", alignItems: "center", gap: 4, flexWrap: "wrap" }}>
                    <button
                      type="button"
                      className="nav-ghost-btn"
                      style={{ height: 32, padding: "0 10px", fontSize: 12.5, gap: 5 }}
                      onClick={() => quickFileInputRef.current?.click()}
                      title="上传 Word / PDF / 图片 / 工程文件"
                    >
                      <Upload size={14} strokeWidth={1.5} /> 上传
                    </button>
                    <span style={{ width: 1, height: 14, background: "#E5E7EB", margin: "0 2px" }} />
                    <button
                      type="button"
                      className="nav-ghost-btn"
                      style={{ height: 32, padding: "0 10px", fontSize: 12.5, gap: 5 }}
                      onClick={() => {
                        trackFunnelEvent("open_studio_or_import");
                        setImportInitialText(quickInputText);
                        setImportInitialFile(quickInputFile);
                        setImportStartInOutline(false);
                        setLandingDiscipline("auto");
                        setImportOpen(true);
                      }}
                    >
                      <FileText size={14} strokeWidth={1.5} /> 文稿出 PPT
                    </button>
                    <button
                      type="button"
                      className="nav-ghost-btn"
                      style={{ height: 32, padding: "0 10px", fontSize: 12.5, gap: 5 }}
                      onClick={() => {
                        trackFunnelEvent("open_studio_or_import");
                        setPaperFigureTab("v6studio");
                        setPaperFigureV6SubTab("charts");
                        setPaperFigureOpen(true);
                      }}
                    >
                      <BarChart3 size={14} strokeWidth={1.5} /> 数据画图
                    </button>
                    <button
                      type="button"
                      className="nav-ghost-btn"
                      style={{ height: 32, padding: "0 10px", fontSize: 12.5, gap: 5 }}
                      onClick={() => setSplitterOpen(true)}
                    >
                      <Scissors size={14} strokeWidth={1.5} /> 组合图拆图
                    </button>
                  </div>

                  <div style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
                    {(quickInputText.trim() || quickInputFile) && (
                      <button
                        type="button"
                        className="studio-btn-ghost"
                        style={{ height: 34, padding: "0 12px", fontSize: 12.5 }}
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
                      disabled={importBusy || Boolean(loadingExampleId)}
                      onClick={() => void handleQuickDirectGenerate()}
                      className="studio-btn-dark"
                      style={{
                        height: 36,
                        padding: "0 18px",
                        fontSize: 13,
                        fontWeight: 600,
                        gap: 6,
                      }}
                    >
                      {importBusy ? "生成中…" : "生成 PPT"}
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
            </section>

            {/* Museum-Wall Curated Gallery (6 Real Static Vector Examples, 3×2 Grid) */}
            <section style={{ maxWidth: 1120, margin: "56px auto 0", padding: "0 24px" }}>
              <div
                style={{
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  gap: 16,
                  marginBottom: 20,
                  flexWrap: "wrap",
                }}
              >
                <div style={{ display: "inline-flex", alignItems: "baseline", gap: 8 }}>
                  <h2 style={{ margin: 0, fontSize: 15, fontWeight: 600, color: "#111827", letterSpacing: "-0.015em" }}>
                    精选示例
                  </h2>
                  <span style={{ fontSize: 12, color: "#9CA3AF", fontVariantNumeric: "tabular-nums" }}>
                    {String(filteredCuratedExamples.length).padStart(2, "0")}
                  </span>
                </div>

                <div style={{ display: "inline-flex", alignItems: "center", gap: 4 }}>
                  {GALLERY_CATEGORY_TABS.map((tab) => {
                    const active = galleryCategory === tab.id;
                    return (
                      <button
                        key={tab.id}
                        type="button"
                        onClick={() => setGalleryCategory(tab.id)}
                        style={{
                          height: 28,
                          padding: "0 11px",
                          borderRadius: 999,
                          border: active ? "1px solid #18181B" : "1px solid transparent",
                          background: active ? "#18181B" : "transparent",
                          color: active ? "#FFFFFF" : "#6B7280",
                          fontSize: 12,
                          fontWeight: 500,
                          cursor: "pointer",
                          transition: "all 150ms cubic-bezier(0.2, 0, 0, 1)",
                        }}
                      >
                        {tab.label}
                      </button>
                    );
                  })}
                </div>
              </div>

              <div
                style={{
                  display: "grid",
                  gridTemplateColumns: "repeat(3, minmax(0, 1fr))",
                  columnGap: 24,
                  rowGap: 32,
                }}
              >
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
                        border: "none",
                        background: "transparent",
                        padding: 0,
                        textAlign: "left",
                        cursor: isLoading ? "wait" : disabled ? "default" : "pointer",
                        opacity: disabled && !isLoading ? 0.65 : 1,
                        display: "flex",
                        flexDirection: "column",
                      }}
                    >
                      <div className="gallery-exhibit-frame">
                        <ExampleVectorThumbnail item={ex} />
                      </div>
                      <div
                        style={{
                          marginTop: 12,
                          display: "flex",
                          alignItems: "baseline",
                          justifyContent: "space-between",
                          gap: 12,
                          padding: "0 2px",
                        }}
                      >
                        <span style={{ fontSize: 14, fontWeight: 500, color: "#111827", letterSpacing: "-0.01em" }}>
                          {isLoading ? `${ex.title} · 加载中…` : ex.title}
                        </span>
                        <span style={{ fontSize: 12, color: "#9CA3AF", whiteSpace: "nowrap", flexShrink: 0 }}>
                          {ex.categoryLabel}
                        </span>
                      </div>
                      <span
                        style={{
                          marginTop: 3,
                          padding: "0 2px",
                          fontSize: 12,
                          color: "#6B7280",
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

            {/* Quiet Compact Footer (spacing <= 48px) */}
            <footer
              style={{
                maxWidth: 1120,
                margin: "48px auto 0",
                padding: "16px 24px 0",
                borderTop: "1px solid #E5E7EB",
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                flexWrap: "wrap",
                gap: 12,
                fontSize: 12,
                color: "#9CA3AF",
              }}
            >
              <div style={{ display: "inline-flex", alignItems: "center", gap: 16 }}>
                <button
                  type="button"
                  onClick={() => projectFileInputRef.current?.click()}
                  style={{ border: "none", background: "transparent", padding: 0, cursor: "pointer", color: "#6B7280", fontSize: 12, display: "inline-flex", alignItems: "center", gap: 5 }}
                >
                  <FolderOpen size={12} strokeWidth={1.6} /> 打开本地工程
                </button>
                <button
                  type="button"
                  onClick={() => setBrandingOpen(true)}
                  style={{ border: "none", background: "transparent", padding: 0, cursor: "pointer", color: "#6B7280", fontSize: 12, display: "inline-flex", alignItems: "center", gap: 5 }}
                >
                  机构署名
                  {(hasCustomLogo(institutionProfile) || Boolean(institutionProfile.universityZh.trim())) && (
                    <span style={{ width: 5, height: 5, borderRadius: 99, background: "#18181B", display: "inline-block" }} />
                  )}
                </button>
                <button
                  type="button"
                  onClick={() => setTemplateGalleryOpen(true)}
                  style={{ border: "none", background: "transparent", padding: 0, cursor: "pointer", color: "#6B7280", fontSize: 12 }}
                >
                  全部模板 (10)
                </button>
              </div>
              <span>本地解析免费 · 校徽与草稿仅存浏览器 · Academic Studio</span>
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
