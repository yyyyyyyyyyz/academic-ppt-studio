import React, { useEffect, useRef, useState } from "react";
import { ArrowUpRight, Download, FileText, FolderOpen, GraduationCap, LayoutGrid, RotateCcw, Scissors, Sparkles } from "lucide-react";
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

// Fallback discipline metadata & demo outline live in ./data/disciplinesFallback.ts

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
  const [showRecoveryBanner, setShowRecoveryBanner] = useState(false);
  const [institutionProfile, setInstitutionProfile] = useState<InstitutionProfile>(DEFAULT_INSTITUTION_PROFILE);
  const [brandingOpen, setBrandingOpen] = useState(false);
  const [saveStatus, setSaveStatus] = useState<"idle" | "saving" | "saved">("idle");
  const [lastSavedAt, setLastSavedAt] = useState<number | null>(null);
  const [projectMenuOpen, setProjectMenuOpen] = useState(false);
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
  const [discDropdownOpen, setDiscDropdownOpen] = useState(false);
  const [isMobileViewport, setIsMobileViewport] = useState<boolean>(() => {
    if (typeof window === "undefined") return false;
    return window.innerWidth < 768;
  });
  const isAdminRoute = typeof window !== "undefined" && window.location.pathname.replace(/\/+$/, "") === "/admin/codes";
  const discDropdownRef = useRef<HTMLDivElement | null>(null);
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
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [plateLoadFailed, setPlateLoadFailed] = useState<boolean>(false);
  const [landingZoomOpen, setLandingZoomOpen] = useState<boolean>(false);

  useEffect(() => {
    if (!discDropdownOpen) return;
    const onDocDown = (ev: MouseEvent) => {
      if (discDropdownRef.current && !discDropdownRef.current.contains(ev.target as Node)) {
        setDiscDropdownOpen(false);
      }
    };
    document.addEventListener("mousedown", onDocDown);
    return () => document.removeEventListener("mousedown", onDocDown);
  }, [discDropdownOpen]);

  useEffect(() => {
    if (!landingZoomOpen) return;
    const onKey = (ev: KeyboardEvent) => {
      if (ev.key === "Escape") setLandingZoomOpen(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [landingZoomOpen]);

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
      if (draftRes.status === "fulfilled" && draftRes.value) {
        setSavedDraft(draftRes.value);
        if (draftRes.value.unexported !== false) {
          setShowRecoveryBanner(true);
        }
      }
      if (profileRes.status === "fulfilled" && profileRes.value) {
        setInstitutionProfile(profileRes.value);
      }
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

  const handlePlanText = async (payload: {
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
  }) => {
    setBusy(true);
    setErrorMsg(null);
    try {
      const res = await planDeck(payload);
      setDeck(res.deck_spec);
      setPreviewUrls(res.artifact_urls);
      setAssetUrls(res.asset_urls);
      setSelectedSlideNo(res.deck_spec.slides[0]?.slide_no || 1);
      setImportOpen(false);
      setBuildResult(null);
      if (typeof res.billing?.credits_left === "number") {
        setHostedCredits(res.billing.credits_left);
      }
    } catch (err) {
      setErrorMsg(String(err));
    } finally {
      setBusy(false);
    }
  };

  const handleLoadDisciplineDemo = async (discId: DisciplineId, explicitPaletteId?: string) => {
    const cfg = DISCIPLINE_SPECIMEN_PACK_MAP[discId] || {
      packId: "editorial_precision" as TemplatePackId,
      paletteId: "custom_2E475D_7D96A8",
    };
    const chosenPalette = explicitPaletteId || landingPaletteOverride || cfg.paletteId;
    setBusy(true);
    setErrorMsg(null);
    try {
      const res = await loadTemplateSkeleton(cfg.packId, chosenPalette, discId);
      handleSkeletonLoaded(res);
    } catch (err) {
      setErrorMsg(formatFriendlyError(err));
    } finally {
      setBusy(false);
    }
  };

  const handlePlanFile = async (fd: FormData) => {
    setBusy(true);
    setErrorMsg(null);
    try {
      const res = await planDeckFromFile(fd);
      setDeck(res.deck_spec);
      setPreviewUrls(res.artifact_urls);
      setAssetUrls(res.asset_urls);
      setSelectedSlideNo(res.deck_spec.slides.find((s) => s.slide_type === "content")?.slide_no || 1);
      setImportOpen(false);
      setBuildResult(null);
      if (typeof res.billing?.credits_left === "number") {
        setHostedCredits(res.billing.credits_left);
      }
    } catch (err) {
      setErrorMsg(String(err));
    } finally {
      setBusy(false);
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

  const handleUpdateSlide = async (updatedSlide: SlideSpec) => {
    if (!deck) return;
    const nextDeck: DeckSpec = {
      ...deck,
      slides: deck.slides.map((s) => (s.slide_no === updatedSlide.slide_no ? updatedSlide : s)),
    };
    setDeck(nextDeck);
    await refreshSlidePreview(nextDeck, updatedSlide.slide_no, activeLayers);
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
    return { ...baseDeck, meta: nextMeta };
  };

  const handleSaveInstitutionProfile = async (
    nextProfile: InstitutionProfile,
    paletteAction?: { type: "apply"; paletteId: string } | { type: "restore"; paletteId: string } | null,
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

    const updatedDeck = mergeProfileIntoDeckMeta(deck, nextProfile, true);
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
      hydrated.meta.university_en !== res.deck_spec.meta.university_en;
    setDeck(hydrated);
    setPreviewUrls(bustedPreviews);
    setAssetUrls(bustAssetBundleMap(res.asset_urls || {}, ts));
    persistTemplateChoice(hydrated.meta.template_pack_id, hydrated.meta.palette_id);
    setSelectedSlideNo(hydrated.slides[0]?.slide_no || 1);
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
    setBusy(true);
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
      setBusy(false);
    }
  };

  const handleSyncWord = async (file: File) => {
    if (!deck) return;
    setBusy(true);
    try {
      const res = await syncWordToPptx(file, deck.meta.deck_id);
      setSyncedUrl(res.synced_pptx_url);
    } catch (err) {
      setErrorMsg(String(err));
    } finally {
      setBusy(false);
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
    setShowRecoveryBanner(false);
    setProjectMenuOpen(false);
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
      setShowRecoveryBanner(false);
      setProjectMenuOpen(false);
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
    setShowRecoveryBanner(false);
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
    setBusy(true);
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
      setBuildResult(null);
      if (typeof res.billing?.credits_left === "number") {
        setHostedCredits(res.billing.credits_left);
      }
    } catch (err) {
      setErrorMsg(String(err));
    } finally {
      setBusy(false);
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
    activeParadigmPlate?.palette_id ||
    DISCIPLINE_SPECIMEN_PACK_MAP[activeLandingDisc]?.paletteId ||
    "custom_2E475D_7D96A8";
  const landingPaletteId = landingPaletteOverride || defaultDiscMorandi;
  const landingAccent = resolvePaletteAccent(landingPaletteId, palettes);
  const activeAccent = deck ? resolvePaletteAccent(deck.meta.palette_id, palettes) : landingAccent;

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
        {/* Left Zone: Brand + Context Pill + Project Title */}
        <div style={{ display: "flex", alignItems: "center", gap: 10, minWidth: 0, flex: "1 1 auto" }}>
          <button
            type="button"
            onClick={() => setDeck(null)}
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
            title="返回工作台首页"
          >
            <span className="font-serif" style={{ fontSize: 19.5, fontWeight: 700, color: "var(--ink-primary)", letterSpacing: "-0.02em" }}>
              Academic
            </span>
            <span className="font-serif" style={{ fontSize: 19.5, fontWeight: 600, fontStyle: "italic", color: activeAccent }}>
              Studio
            </span>
          </button>

          <span style={{ width: 1, height: 18, background: "var(--rule-hairline)", flexShrink: 0 }} />

          {/* 4-Paradigm Auto-Activated Capsule Switcher */}
          <div ref={discDropdownRef} style={{ position: "relative", flexShrink: 0 }}>
            <button
              type="button"
              onClick={() => setDiscDropdownOpen((o) => !o)}
              style={{
                display: "inline-flex",
                alignItems: "center",
                gap: 6,
                padding: "4px 10px",
                borderRadius: 999,
                border: "1px solid var(--rule-hairline)",
                background: "var(--surface-subtle)",
                color: "var(--ink-primary)",
                fontSize: 12,
                fontWeight: 600,
                cursor: "pointer",
                transition: "border-color 150ms ease",
              }}
              title="后台自动感知 4 大科研范式，交叉学科可手动一键切换"
            >
              <span
                className="font-mono"
                style={{
                  fontSize: 10,
                  fontWeight: 700,
                  padding: "1px 5px",
                  borderRadius: 4,
                  background: activeAccent,
                  color: "#FFFFFF",
                }}
              >
                {activeParadigmInfo?.monogram || activeParadigmPlate?.monogram || "AI"}
              </span>
              <span>{activeParadigmInfo?.short_name || activeParadigmPlate?.short_name || "4 大范式"}</span>
              <span style={{ fontSize: 10, color: "var(--ink-muted)" }}>▾</span>
            </button>

            {discDropdownOpen && (
              <div
                style={{
                  position: "absolute",
                  top: "calc(100% + 6px)",
                  left: 0,
                  width: 300,
                  background: "#FFFFFF",
                  border: "1px solid var(--rule-hairline)",
                  borderRadius: 12,
                  boxShadow: "var(--shadow-lg)",
                  padding: 6,
                  zIndex: 70,
                  display: "flex",
                  flexDirection: "column",
                  gap: 3,
                }}
              >
                <div style={{ fontSize: 10.5, fontWeight: 700, color: "var(--ink-muted)", padding: "5px 8px" }}>
                  四大底层科研范式（交叉学科可手动切换）
                </div>
                {(paradigms.length
                  ? paradigms
                  : [
                      { id: "life_med" as ParadigmId, name: "生命科学与医学", short_name: "生医范式", monogram: "Bio", default_palette_id: "custom_3A5B56_7E9E97", exclusive_component_label: "暗底荧光洗图保比例尺", legacy_discipline_id: "bio_life" },
                      { id: "chem_mat" as ParadigmId, name: "化学、药学与材料", short_name: "化材范式", monogram: "Chem", default_palette_id: "custom_2E475D_7D96A8", exclusive_component_label: "ChemDraw 原生反应式", legacy_discipline_id: "chem_pharma" },
                      { id: "cs_eng" as ParadigmId, name: "计算、AI 与工程", short_name: "计算 / AI 范式", monogram: "AI", default_palette_id: "custom_465169_8F97AD", exclusive_component_label: "ELK 原生架构 + SOTA 表", legacy_discipline_id: "cs_engineering" },
                      { id: "econ_soc" as ParadigmId, name: "经管与社科", short_name: "社科范式", monogram: "Soc", default_palette_id: "custom_7A4A48_B08A7E", exclusive_component_label: "实证回归表 + 路径图", legacy_discipline_id: "social_econ" },
                    ]
                ).map((p) => {
                  const selected = p.id === activeParadigm;
                  const pAccent = resolvePaletteAccent(p.default_palette_id, palettes);
                  return (
                    <button
                      key={p.id}
                      type="button"
                      onClick={() => {
                        setActiveParadigm(p.id);
                        setActiveLandingDisc(p.legacy_discipline_id as DisciplineId);
                        setPlateLoadFailed(false);
                        setLandingPaletteOverride(null);
                        setDiscDropdownOpen(false);
                      }}
                      style={{
                        display: "flex",
                        flexDirection: "column",
                        gap: 2,
                        padding: "7px 9px",
                        borderRadius: 8,
                        border: "none",
                        background: selected ? `${pAccent}14` : "transparent",
                        color: selected ? pAccent : "var(--ink-primary)",
                        cursor: "pointer",
                        textAlign: "left",
                      }}
                    >
                      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", width: "100%" }}>
                        <span style={{ display: "inline-flex", alignItems: "center", gap: 7 }}>
                          <span
                            className="font-mono"
                            style={{
                              fontSize: 10,
                              fontWeight: 700,
                              padding: "1px 5px",
                              borderRadius: 4,
                              background: selected ? pAccent : "var(--surface-tint)",
                              color: selected ? "#FFFFFF" : "var(--ink-secondary)",
                            }}
                          >
                            {p.monogram}
                          </span>
                          <span style={{ fontSize: 12, fontWeight: selected ? 700 : 600 }}>{p.name}</span>
                        </span>
                      </div>
                      <span style={{ fontSize: 10.5, color: "var(--ink-muted)", paddingLeft: 32 }}>
                        {p.exclusive_component_label}
                      </span>
                    </button>
                  );
                })}
              </div>
            )}
          </div>

          {deck && (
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
                  maxWidth: 360,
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
          )}
        </div>

        {/* Center Zone: Unified Segmented Pill Bar */}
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
          >
            <span
              style={{
                width: 9,
                height: 9,
                borderRadius: 99,
                background: activeAccent,
                display: "inline-block",
              }}
            />
            <span>
              {deck ? formatPaletteLabel(deck.meta.palette_id, palettes).replace(/^莫兰迪\s*·\s*/, "") : "配色"}
            </span>
          </button>
          <button
            type="button"
            onClick={() => setBrandingOpen(true)}
            className={`studio-pill-btn ${brandingOpen ? "active" : ""}`}
            title="高校校徽、校色与署名设置"
          >
            <GraduationCap size={13} />
            <span>高校与署名</span>
            {(hasCustomLogo(institutionProfile) || Boolean(institutionProfile.universityZh.trim())) && (
              <span
                style={{
                  width: 6,
                  height: 6,
                  borderRadius: 99,
                  background: activeAccent,
                  display: "inline-block",
                }}
              />
            )}
          </button>
          <button
            type="button"
            onClick={() => setSplitterOpen(true)}
            className={`studio-pill-btn ${splitterOpen ? "active" : ""}`}
          >
            文献拆图
          </button>
          <button
            type="button"
            onClick={() => {
              trackFunnelEvent("open_studio_or_import");
              setPaperFigureOpen(true);
            }}
            className={`studio-pill-btn ${paperFigureOpen ? "active" : ""}`}
          >
            <span>绘图工坊</span>
          </button>
          <button
            type="button"
            onClick={() => {
              setModelSettingsInitTab(undefined);
              setModelSettingsOpen(true);
            }}
            className={`studio-pill-btn ${modelSettingsOpen ? "active" : ""}`}
          >
            <span>AI 设置</span>
            <span
              className="font-mono"
              style={{
                fontSize: 10,
                padding: "1px 5px",
                borderRadius: 4,
                background: isCloudAiActive(aiConfig) ? "#EBF5F0" : "#E2E8F0",
                color: isCloudAiActive(aiConfig) ? "var(--audit-sage)" : "#475569",
              }}
            >
              {isHostedAiActive(aiConfig)
                ? hostedCredits !== null
                  ? `Pro·${hostedCredits}`
                  : "Pro"
                : isCloudAiActive(aiConfig)
                  ? aiConfig.model || aiConfig.provider
                  : "本地"}
            </span>
          </button>
        </div>

        {/* Right Zone: Unlock Pro / Project Menu / Export Actions */}
        <div style={{ display: "flex", alignItems: "center", justifyContent: "flex-end", gap: 7, flex: "0 0 auto", flexShrink: 0 }}>
          {!isHostedAiActive(aiConfig) && (
            <button
              type="button"
              className="studio-btn-ghost"
              style={{ borderColor: `${activeAccent}66`, color: activeAccent, fontWeight: 700, fontSize: 11.5, padding: "0 10px" }}
              onClick={() => {
                trackFunnelEvent("click_get_code");
                setPricingOpen(true);
              }}
            >
              解锁 Pro
            </button>
          )}
          {deck && (
            <div style={{ position: "relative" }}>
              <button
                type="button"
                className="studio-btn-ghost"
                onClick={() => setProjectMenuOpen((v) => !v)}
              >
                <FolderOpen size={13} /> 工程 ▾
              </button>
              {projectMenuOpen && (
                <div
                  style={{
                    position: "absolute",
                    top: "calc(100% + 6px)",
                    right: 0,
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
                    onClick={handleSaveProjectFile}
                    style={{ textAlign: "left", padding: "8px 10px", fontSize: 12, border: "none", background: "transparent", cursor: "pointer", borderRadius: 6, color: "var(--ink-primary)" }}
                  >
                    保存工程文件 (.astudio.json)
                  </button>
                  <button
                    type="button"
                    onClick={() => projectFileInputRef.current?.click()}
                    style={{ textAlign: "left", padding: "8px 10px", fontSize: 12, border: "none", background: "transparent", cursor: "pointer", borderRadius: 6, color: "var(--ink-primary)" }}
                  >
                    打开工程文件...
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setProjectMenuOpen(false);
                      setDeck(null);
                    }}
                    style={{ textAlign: "left", padding: "8px 10px", fontSize: 12, border: "none", background: "transparent", cursor: "pointer", borderRadius: 6, color: "var(--ink-secondary)" }}
                  >
                    新建项目 / 返回首页
                  </button>
                </div>
              )}
            </div>
          )}
          <button
            type="button"
            className={deck ? "studio-btn-ghost" : "studio-btn-dark"}
            style={!deck ? { background: activeAccent } : undefined}
            onClick={() => {
              trackFunnelEvent("open_studio_or_import");
              setLandingDiscipline(deck?.meta.discipline || "auto");
              setImportOpen(true);
            }}
          >
            导入文稿
          </button>
          {deck && (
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
              导出 PPTX
            </button>
          )}
        </div>
      </header>

      {/* Dismissible Local Auto-Draft Recovery Banner (`academic_studio_autosave`) */}
      {showRecoveryBanner && savedDraft && (
        <div
          style={{
            padding: "7px 20px",
            background: "#FFFFFF",
            borderBottom: `1px solid ${activeAccent}44`,
            color: "var(--ink-primary)",
            fontSize: 12,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            gap: 12,
            flexShrink: 0,
            zIndex: 35,
          }}
        >
          <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
            <span style={{ width: 6, height: 6, borderRadius: 99, background: activeAccent, display: "inline-block" }} />
            <span>检测到上次未保存的工程草稿</span>
            <span style={{ color: "var(--ink-muted)", fontSize: 11.5 }}>
              · {savedDraft.title.slice(0, 26)}（{formatSavedClock(savedDraft.savedAt)}）
            </span>
          </span>
          <div style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
            <button
              type="button"
              className="studio-btn-dark"
              style={{ height: 25, fontSize: 11.5, padding: "0 10px", background: activeAccent }}
              onClick={handleResumeDraft}
            >
              恢复草稿
            </button>
            <button
              type="button"
              className="studio-btn-ghost"
              style={{ height: 25, fontSize: 11.5, padding: "0 10px" }}
              onClick={() => {
                void clearLatestDraft();
                setSavedDraft(null);
                setShowRecoveryBanner(false);
              }}
            >
              忽略
            </button>
            <button
              type="button"
              onClick={() => setShowRecoveryBanner(false)}
              aria-label="关闭提示"
              style={{ border: "none", background: "transparent", color: "var(--ink-muted)", cursor: "pointer", padding: "0 4px", fontSize: 15, lineHeight: 1 }}
            >
              ×
            </button>
          </div>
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

      {/* Main Content Area: 3-Pane Editorial Desk OR Minimalist Academic Landing Spread */}
      {deck && currentSlide ? (
        <div style={{ flex: 1, display: "flex", overflow: "hidden" }}>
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
            onUpdateFonts={handleUpdateFonts}
            onUpdateCoverTemplate={handleUpdateCoverTemplate}
            onPrevSlide={() => setSelectedSlideNo((n) => Math.max(1, n - 1))}
            onNextSlide={() => setSelectedSlideNo((n) => Math.min(deck.slides.length, n + 1))}
          />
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
          />

          {/* First-Time 3-Step Skippable Onboarding Bubbles */}
          {onboardStep > 0 && (
            <div
              style={{
                position: "fixed",
                bottom: 22,
                left: onboardStep === 1 ? 268 : onboardStep === 2 ? "calc(50% - 170px)" : undefined,
                right: onboardStep === 3 ? 28 : undefined,
                width: 320,
                background: "#1A2029",
                color: "#FFFFFF",
                borderRadius: 12,
                padding: "14px 16px",
                boxShadow: "0 18px 44px rgba(15, 23, 42, 0.35)",
                zIndex: 85,
                display: "flex",
                flexDirection: "column",
                gap: 8,
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", fontSize: 11, color: "#94A3B8" }}>
                <span>新手 3 步指引 · 第 {onboardStep}/3 步</span>
                <button type="button" onClick={handleDismissOnboard} style={{ border: "none", background: "transparent", color: "#CBD5E1", cursor: "pointer", fontSize: 11 }}>
                  跳过
                </button>
              </div>
              <div style={{ fontSize: 12.5, lineHeight: 1.55 }}>
                {onboardStep === 1 && "① 左侧大纲自由切页与增删，每页自带「真数据联动 / 含评委追问 / 质检通过」状态徽标。"}
                {onboardStep === 2 && "② 右侧「24图/洗图」面板可一键改数切换 24 种顶刊图表，或上传文献原图深度洗图并严保比例尺。"}
                {onboardStep === 3 && "③ 右上角一键导出原生可编辑 PPTX，或在「工程」菜单随时保存 .astudio.json 跨电脑续写。"}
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
                    开始创作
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
              maxWidth: 1280,
              margin: "0 auto",
              padding: "18px 28px 16px",
              flex: 1,
              display: "flex",
              flexDirection: "column",
              justifyContent: "space-between",
              gap: 16,
            }}
          >
            {/* Asymmetric Luxury Editorial Spread */}
            <div
              style={{
                display: "grid",
                gridTemplateColumns: "minmax(340px, 0.85fr) minmax(440px, 1.15fr)",
                gap: 36,
                alignItems: "center",
                flex: 1,
              }}
            >
              {/* Left Typographic Narrative — All-Discipline Quiet Luxury */}
              <div style={{ display: "flex", flexDirection: "column", position: "relative", zIndex: 2 }}>
                <div
                  style={{
                    display: "inline-flex",
                    alignItems: "center",
                    gap: 8,
                    marginBottom: 10,
                  }}
                >
                  <span
                    style={{
                      width: 18,
                      height: 1.5,
                      background: landingAccent,
                      display: "inline-block",
                    }}
                  />
                  <span className="kicker" style={{ color: landingAccent }}>
                    ALL-DISCIPLINE SCIENTIFIC PRESENTATION STUDIO
                  </span>
                </div>

                <h1
                  className="font-serif"
                  style={{
                    margin: "0 0 12px 0",
                    fontSize: "clamp(28px, 2.75vw, 38px)",
                    lineHeight: 1.18,
                    fontWeight: 700,
                    letterSpacing: "-0.02em",
                    color: "var(--ink-primary)",
                  }}
                >
                  全学科科研汇报与
                  <br />
                  高定学术图谱工作台
                </h1>

                <p
                  style={{
                    margin: "0 0 16px 0",
                    fontSize: 13.5,
                    lineHeight: 1.65,
                    color: "var(--ink-secondary)",
                    maxWidth: 460,
                  }}
                >
                  5 套莫兰迪模板、24 种顶刊统计图表与文献洗图重标，一键导出 100% 原生可编辑 PPTX。
                </p>

                {/* Single Dominant Primary CTA + Secondary Outline Buttons */}
                <div style={{ display: "flex", flexDirection: "column", gap: 9, marginBottom: 12 }}>
                  <button
                    type="button"
                    className="btn-editorial-primary"
                    style={{
                      padding: "12px 20px",
                      fontSize: 14,
                      background: landingAccent,
                      borderColor: landingAccent,
                      justifyContent: "center",
                    }}
                    onClick={() => {
                      trackFunnelEvent("open_studio_or_import");
                      setLandingDiscipline("auto");
                      setImportOpen(true);
                    }}
                  >
                    <FileText size={15} />
                    导入文稿
                  </button>

                  <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
                    <button
                      type="button"
                      className="btn-editorial-ghost"
                      style={{
                        flex: 1,
                        padding: "8px 12px",
                        fontSize: 12.5,
                        borderColor: "var(--rule-hover)",
                        color: "var(--ink-primary)",
                        justifyContent: "center",
                      }}
                      onClick={() => setTemplateGalleryOpen(true)}
                    >
                      <LayoutGrid size={13} />
                      浏览模板
                    </button>
                    <button
                      type="button"
                      className="btn-editorial-ghost"
                      disabled={busy}
                      style={{
                        flex: 1,
                        padding: "8px 12px",
                        fontSize: 12.5,
                        borderColor: "var(--rule-hover)",
                        color: "var(--ink-primary)",
                        justifyContent: "center",
                      }}
                      onClick={() => void handleLoadDisciplineDemo(activeLandingDisc, landingPaletteId)}
                    >
                      <Sparkles size={13} style={{ color: landingAccent }} />
                      {busy ? "载入中..." : "体验示例"}
                    </button>
                  </div>
                </div>

                {/* Auto-Saved Draft Recovery Strip */}
                {savedDraft && (
                  <div
                    style={{
                      marginBottom: 18,
                      padding: "10px 14px",
                      borderRadius: 10,
                      background: "#FFFFFF",
                      border: `1px solid ${landingAccent}55`,
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "space-between",
                      gap: 10,
                    }}
                  >
                    <div style={{ minWidth: 0, flex: 1 }}>
                      <div style={{ fontSize: 12, fontWeight: 700, color: "var(--ink-primary)", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                        继续上次编辑：{savedDraft.title}
                      </div>
                      <div style={{ fontSize: 11, color: "var(--ink-muted)", marginTop: 2 }}>
                        {savedDraft.slideCount} 页 · 上次保存 {formatSavedClock(savedDraft.savedAt)}
                      </div>
                    </div>
                    <div style={{ display: "flex", gap: 6, flexShrink: 0 }}>
                      <button
                        type="button"
                        className="studio-btn-dark"
                        style={{ height: 28, fontSize: 11.5, background: landingAccent, padding: "0 10px" }}
                        onClick={handleResumeDraft}
                      >
                        <RotateCcw size={11} /> 继续编辑
                      </button>
                      <button
                        type="button"
                        className="studio-btn-ghost"
                        style={{ height: 28, fontSize: 11, padding: "0 8px" }}
                        onClick={() => {
                          clearLatestDraft();
                          setSavedDraft(null);
                        }}
                      >
                        清除草稿
                      </button>
                    </div>
                  </div>
                )}

                {/* Quiet Secondary Utility Strip */}
                <div
                  style={{
                    display: "flex",
                    flexWrap: "wrap",
                    alignItems: "center",
                    gap: 3,
                    marginBottom: 14,
                  }}
                >
                  <button
                    type="button"
                    className="studio-inline-link"
                    onClick={() => {
                      trackFunnelEvent("open_studio_or_import");
                      setPaperFigureTab("v6studio");
                      setPaperFigureV6SubTab("charts");
                      setPaperFigureOpen(true);
                    }}
                  >
                    <Sparkles size={12.5} style={{ color: landingAccent }} />
                    <span>24 种图表工坊</span>
                  </button>
                  <span style={{ color: "var(--rule-hover)", fontSize: 11 }}>·</span>
                  <button
                    type="button"
                    className="studio-inline-link"
                    onClick={() => setSplitterOpen(true)}
                  >
                    <Scissors size={12} />
                    <span>文献拆图洗图</span>
                  </button>
                  <span style={{ color: "var(--rule-hover)", fontSize: 11 }}>·</span>
                  <a
                    href="/api/sample/pptx"
                    download="Academic_Studio_2Page_Sample.pptx"
                    className="studio-inline-link"
                    style={{ textDecoration: "none", color: landingAccent, fontWeight: 600 }}
                  >
                    <Download size={12} />
                    <span>下载 2 页原生示例 PPTX</span>
                  </a>
                  <span style={{ color: "var(--rule-hover)", fontSize: 11 }}>·</span>
                  <button
                    type="button"
                    className="studio-inline-link"
                    onClick={() => projectFileInputRef.current?.click()}
                  >
                    <FolderOpen size={12} />
                    <span>打开工程</span>
                  </button>
                </div>

                {/* 3 Quiet Architectural Capability Pillars */}
                <div
                  style={{
                    display: "grid",
                    gridTemplateColumns: "repeat(3, 1fr)",
                    borderTop: "1px solid var(--rule-hairline)",
                    paddingTop: 14,
                    gap: 14,
                  }}
                >
                  {[
                    { num: "01", title: "低饱和莫兰迪体系", desc: "5 套建筑级答辩模板，全学科零偏科" },
                    { num: "02", title: "全学科图谱与拆图", desc: "定量谱图、机理图与 PDF 自动拆子图" },
                    { num: "03", title: "全原生可编辑导出", desc: "600 DPI 图谱与真矢量 PPTX 直出" },
                  ].map((pil, idx) => (
                    <div
                      key={pil.num}
                      style={{
                        borderLeft: idx > 0 ? "1px solid var(--rule-hairline)" : "none",
                        paddingLeft: idx > 0 ? 16 : 0,
                      }}
                    >
                      <div className="font-mono" style={{ fontSize: 11.5, fontWeight: 700, color: landingAccent }}>
                        {pil.num}
                      </div>
                      <div style={{ fontSize: 12.5, fontWeight: 700, color: "var(--ink-primary)", marginTop: 5 }}>
                        {pil.title}
                      </div>
                      <div style={{ fontSize: 11.5, color: "var(--ink-muted)", lineHeight: 1.5, marginTop: 4 }}>
                        {pil.desc}
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Right Column: Museum-Matted 16:9 Live Specimen Stage + 4-Paradigm Switcher */}
              <div style={{ display: "flex", flexDirection: "column", gap: 12, position: "relative", zIndex: 1, minWidth: 0 }}>
                <div
                  onClick={() => landingDisplayUrl && !plateLoadFailed && setLandingZoomOpen(true)}
                  title={landingDisplayUrl ? "点击 1:1 高清检视范式实景样张" : undefined}
                  style={{
                    background: "#FFFFFF",
                    border: "1px solid var(--rule-hairline)",
                    borderTop: `2.5px solid ${landingAccent}`,
                    borderRadius: 12,
                    padding: 12,
                    boxShadow: "var(--shadow-md)",
                    cursor: landingDisplayUrl && !plateLoadFailed ? "zoom-in" : "default",
                    transition: "border-color 220ms ease, box-shadow 220ms ease",
                  }}
                >
                  <div
                    style={{
                      position: "relative",
                      width: "100%",
                      aspectRatio: "16 / 9",
                      background: "#FFFFFF",
                      border: "1px solid #ECEAE3",
                      borderRadius: 6,
                      overflow: "hidden",
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                    }}
                  >
                    {landingDisplayUrl && !plateLoadFailed ? (
                      <img
                        src={landingDisplayUrl}
                        alt={landingDisplayCaption}
                        onError={() => setPlateLoadFailed(true)}
                        style={{ width: "100%", height: "100%", objectFit: "contain", display: "block" }}
                      />
                    ) : (
                      <div style={{ textAlign: "center", padding: 24, color: "var(--ink-muted)", fontSize: 12.5 }}>
                        点击左侧「体验 4 大范式示例」预览 {landingDisplayName} 实景幻灯片
                      </div>
                    )}
                  </div>

                  {/* Embedded Museum Plate Caption Strip */}
                  <div
                    style={{
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "space-between",
                      padding: "11px 4px 2px",
                      fontSize: 11.5,
                      color: "var(--ink-muted)",
                      gap: 10,
                    }}
                  >
                    <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", flex: 1 }}>
                      <strong style={{ color: "var(--ink-primary)", fontWeight: 600 }}>
                        {landingDisplayName}
                      </strong>
                      {" · "}
                      {landingDisplayCaption}
                    </span>
                    <div style={{ display: "inline-flex", alignItems: "center", gap: 10, flexShrink: 0 }}>
                      <span
                        style={{
                          display: "inline-flex",
                          alignItems: "center",
                          gap: 5,
                          fontSize: 11,
                          color: "var(--ink-secondary)",
                        }}
                      >
                        <span
                          style={{
                            width: 8,
                            height: 8,
                            borderRadius: 99,
                            background: landingAccent,
                            display: "inline-block",
                          }}
                        />
                        <span>{formatPaletteLabel(landingPaletteId, palettes)}</span>
                      </span>
                      {landingDisplayUrl && !plateLoadFailed && (
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            setLandingZoomOpen(true);
                          }}
                          style={{
                            border: "none",
                            background: "transparent",
                            color: landingAccent,
                            fontSize: 11.5,
                            fontWeight: 600,
                            cursor: "pointer",
                            padding: 0,
                            display: "inline-flex",
                            alignItems: "center",
                            gap: 2,
                          }}
                        >
                          <span>高清放大</span>
                          <ArrowUpRight size={13} />
                        </button>
                      )}
                    </div>
                  </div>
                </div>

                {/* 4-Paradigm Live Specimen Switcher Bar */}
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    gap: 6,
                    flexWrap: "wrap",
                  }}
                >
                  <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
                    {(paradigms.length
                      ? paradigms
                      : [
                          { id: "life_med" as ParadigmId, name: "生命科学与医学", short_name: "生医范式", default_palette_id: "custom_3A5B56_7E9E97", legacy_discipline_id: "bio_life" },
                          { id: "chem_mat" as ParadigmId, name: "化学、药学与材料", short_name: "化材范式", default_palette_id: "custom_2E475D_7D96A8", legacy_discipline_id: "chem_pharma" },
                          { id: "cs_eng" as ParadigmId, name: "计算、AI 与工程", short_name: "计算 / AI 范式", default_palette_id: "custom_465169_8F97AD", legacy_discipline_id: "cs_engineering" },
                          { id: "econ_soc" as ParadigmId, name: "经管与社科", short_name: "社科范式", default_palette_id: "custom_7A4A48_B08A7E", legacy_discipline_id: "social_econ" },
                        ]
                    ).map((p) => {
                      const selected = p.id === activeParadigm;
                      const pAccent = resolvePaletteAccent(p.default_palette_id, palettes);
                      return (
                        <button
                          key={p.id}
                          type="button"
                          onClick={() => {
                            setActiveParadigm(p.id);
                            setActiveLandingDisc(p.legacy_discipline_id as DisciplineId);
                            setPlateLoadFailed(false);
                            setLandingPaletteOverride(null);
                          }}
                          className={`specimen-disc-pill ${selected ? "active" : ""}`}
                          style={selected ? { background: pAccent, borderColor: pAccent } : undefined}
                        >
                          <span
                            style={{
                              width: 6,
                              height: 6,
                              borderRadius: 99,
                              background: selected ? "rgba(255,255,255,0.85)" : pAccent,
                              display: "inline-block",
                            }}
                          />
                          <span>{p.name}</span>
                        </button>
                      );
                    })}
                  </div>
                </div>
              </div>
            </div>

            {/* Clean Trust Footer — Zero Git Commit Hash Exposed */}
            <footer
              style={{
                borderTop: "1px solid var(--rule-hairline)",
                paddingTop: 10,
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                fontSize: 11.5,
                color: "var(--ink-muted)",
              }}
            >
              <span>4 大科研范式 · 5 套莫兰迪模板 · 24 种顶刊图表 · 深度洗图重标 · 原生可编辑 PPTX</span>
              <span style={{ fontSize: 11.5 }}>
                Academic Studio v6.3 · 本地优先处理，文稿不用于模型训练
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
        initialDiscipline={landingDiscipline}
        initialTemplatePack={deck?.meta.template_pack_id || selectedTemplatePackId}
        initialPaletteId={deck ? deck.meta.palette_id : selectedPaletteId || landingPaletteId}
        defaultProfile={institutionProfile}
        loading={busy}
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
        hasActiveSlide={Boolean(deck && currentSlide?.figure_spec)}
        busy={busy}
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
          busy={busy}
          exportError={exportError}
          isFreeUser={!isHostedAiActive(aiConfig)}
          onClose={() => setExportOpen(false)}
          onBuildPptx={handleBuildPptx}
          onSyncWord={handleSyncWord}
          onSaveProjectFile={handleSaveProjectFile}
          onExportDownloaded={() => {
            void markDraftExported();
            setShowRecoveryBanner(false);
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
