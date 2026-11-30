import React, { useEffect, useRef, useState } from "react";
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
  planDeck,
  planDeckFromFile,
  regenerateFigure,
  renderSlideLayersPreview,
  selectOrRefineFigure,
  syncWordToPptx,
  uploadCustomFigure,
} from "./api/client";
import { formatPaletteLabel, resolvePaletteAccent } from "./types/deckSpec";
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
import { FALLBACK_DISCIPLINES, NIRMATRELVIR_DEMO_OUTLINE } from "./data/disciplinesFallback";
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
  const [healthInfo, setHealthInfo] = useState<HealthInfo | null>(null);
  const [activeLandingDisc, setActiveLandingDisc] = useState<DisciplineId>("chem_pharma");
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
  const [modelSettingsOpen, setModelSettingsOpen] = useState(false);
  const [discDropdownOpen, setDiscDropdownOpen] = useState(false);
  const discDropdownRef = useRef<HTMLDivElement | null>(null);
  const [landingPaletteOverride, setLandingPaletteOverride] = useState<string | null>(null);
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
    deck_spec_url: string;
    preview_urls: string[];
    audit_report: AuditReport;
  } | null>(null);
  const [syncedUrl, setSyncedUrl] = useState<string | null>(null);

  useEffect(() => {
    Promise.allSettled([fetchPalettes(), fetchArchetypes(), fetchDisciplines(), fetchShowcasePlates(), fetchHealth()]).then(
      ([palsRes, archsRes, discRes, platesRes, healthRes]) => {
        if (palsRes.status === "fulfilled") setPalettes(palsRes.value);
        if (archsRes.status === "fulfilled") setArchetypes(archsRes.value);
        if (discRes.status === "fulfilled") {
          if (discRes.value.disciplines?.length) setDisciplines(discRes.value.disciplines);
          setOriginPresets(discRes.value.origin_presets || []);
          setMechModes(discRes.value.mech_modes || []);
        }
        if (platesRes.status === "fulfilled") setShowcasePlates(platesRes.value);
        if (healthRes.status === "fulfilled") setHealthInfo(healthRes.value);
      },
    );
  }, []);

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

  const handleLoadDisciplineDemo = async (discId: DisciplineId) => {
    const info = disciplines.find((d) => d.id === discId);
    const useOutline = info?.sample_outline?.trim() ? info.sample_outline : NIRMATRELVIR_DEMO_OUTLINE;
    const useTitle = info?.sample_title || "Classic Medicinal Chemistry Structures & Catalytic Mechanisms";
    await handlePlanText({
      source_text: useOutline,
      deck_title: useTitle,
      author: "科研汇报人",
      affiliation: info?.default_affiliation || "Academic Studio 实验室",
      advisor: "",
      date_str: "2026 年 11 月",
      scenario: "defense",
      target_slide_count: 8,
      palette_id: info?.default_palette_id || "nejm",
      discipline: discId,
      is_proposal: false,
      design_style: "defense_modular",
      cover_template: "hero_band_bottom_bar",
      include_dividers: true,
    });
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
      setPaletteOpen(false);
    } catch (err) {
      setErrorMsg(String(err));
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
    setDeck(res.deck_spec);
    setPreviewUrls(bustedPreviews);
    setAssetUrls(bustAssetBundleMap(res.asset_urls || {}, ts));
    setSelectedSlideNo(res.deck_spec.slides[0]?.slide_no || 1);
    setBuildResult(null);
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
    setBuildResult(null);
  };

  const handleBuildPptx = async () => {
    if (!deck) return;
    setBusy(true);
    try {
      const res = await buildPptx(deck);
      setBuildResult(res);
    } catch (err) {
      setErrorMsg(String(err));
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

  const previewKey = currentSlide ? `slide_${String(currentSlide.slide_no).padStart(2, "0")}` : "";
  const activeLandingInfo = disciplines.find((d) => d.id === activeLandingDisc) || disciplines[0];
  const deckDiscInfo = deck ? disciplines.find((d) => d.id === deck.meta.discipline) : undefined;
  const activePlate = showcasePlates.find((p) => p.discipline_id === activeLandingDisc);
  const landingPaletteId = landingPaletteOverride || activeLandingInfo?.default_palette_id || "lancet";
  const landingAccent = resolvePaletteAccent(landingPaletteId, palettes);
  const activeAccent = deck ? resolvePaletteAccent(deck.meta.palette_id, palettes) : landingAccent;

  return (
    <div style={{ height: "100vh", display: "flex", flexDirection: "column", overflow: "hidden", background: "var(--paper-bg)" }}>
      {/* Tier 1: Theme Accent Masthead Rule */}
      <div style={{ height: 3, background: activeAccent, flexShrink: 0, transition: "background-color 180ms ease" }} />

      {/* Tier 2: Figma / Pitch / Linear Grouped 3-Zone Header */}
      <header
        style={{
          height: 54,
          padding: "0 20px",
          background: "#FFFFFF",
          borderBottom: "1px solid #E2E8F0",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: 12,
          flexShrink: 0,
        }}
      >
        {/* Left Zone: Brand + Active Deck Identity */}
        <div style={{ display: "flex", alignItems: "center", gap: 12, minWidth: 0, flex: "1 1 0%" }}>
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
            <span className="font-serif" style={{ fontSize: 19, fontWeight: 700, color: "#0F172A", letterSpacing: "-0.02em" }}>
              Academic
            </span>
            <span className="font-serif" style={{ fontSize: 19, fontWeight: 600, fontStyle: "italic", color: activeAccent }}>
              Studio
            </span>
          </button>

          <span style={{ width: 1, height: 18, background: "#E2E8F0", flexShrink: 0 }} />

          {/* Collapsed Discipline Dropdown Pill */}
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
                border: `1px solid ${activeAccent}45`,
                background: "#F8FAFC",
                color: "#0F172A",
                fontSize: 12,
                fontWeight: 600,
                cursor: "pointer",
              }}
              title="切换学科领域"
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
                {(deck ? deckDiscInfo?.monogram : activeLandingInfo?.monogram) || "Rx"}
              </span>
              <span>{(deck ? deckDiscInfo?.short_name : activeLandingInfo?.short_name) || "药学化学"}</span>
              <span style={{ fontSize: 10, color: "#64748B" }}>▾</span>
            </button>

            {discDropdownOpen && (
              <div
                style={{
                  position: "absolute",
                  top: "calc(100% + 6px)",
                  left: 0,
                  width: 248,
                  background: "#FFFFFF",
                  border: "1px solid #CBD5E1",
                  borderRadius: 10,
                  boxShadow: "0 14px 36px rgba(15, 23, 42, 0.14)",
                  padding: 6,
                  zIndex: 70,
                  display: "flex",
                  flexDirection: "column",
                  gap: 2,
                }}
              >
                <div style={{ fontSize: 10.5, fontWeight: 700, color: "#64748B", padding: "4px 8px" }}>
                  选择学科专业上下文
                </div>
                {disciplines.map((d) => {
                  const selected = d.id === activeLandingDisc;
                  const dAccent = resolvePaletteAccent(d.default_palette_id, palettes);
                  return (
                    <button
                      key={d.id}
                      type="button"
                      onClick={() => {
                        setActiveLandingDisc(d.id);
                        setPlateLoadFailed(false);
                        setLandingPaletteOverride(null);
                        setDiscDropdownOpen(false);
                      }}
                      style={{
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "space-between",
                        padding: "6px 8px",
                        borderRadius: 7,
                        border: "none",
                        background: selected ? `${dAccent}12` : "transparent",
                        color: selected ? dAccent : "#0F172A",
                        cursor: "pointer",
                        textAlign: "left",
                      }}
                    >
                      <span style={{ display: "inline-flex", alignItems: "center", gap: 7 }}>
                        <span
                          className="font-mono"
                          style={{
                            fontSize: 10,
                            fontWeight: 700,
                            padding: "1px 5px",
                            borderRadius: 4,
                            background: selected ? dAccent : "#F1F5F9",
                            color: selected ? "#FFFFFF" : "#475569",
                          }}
                        >
                          {d.monogram}
                        </span>
                        <span style={{ fontSize: 12, fontWeight: selected ? 700 : 500 }}>{d.short_name}</span>
                      </span>
                      <span style={{ fontSize: 10.5, color: "#94A3B8" }}>
                        {formatPaletteLabel(d.default_palette_id, palettes)}
                      </span>
                    </button>
                  );
                })}
              </div>
            )}
          </div>

          {deck && (
            <span
              style={{
                fontSize: 13.5,
                fontWeight: 600,
                color: "#0F172A",
                overflow: "hidden",
                textOverflow: "ellipsis",
                whiteSpace: "nowrap",
                maxWidth: 260,
              }}
            >
              {deck.meta.deck_title}
            </span>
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
              {deck ? formatPaletteLabel(deck.meta.palette_id, palettes) : "配色"}
            </span>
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
            onClick={() => setPaperFigureOpen(true)}
            className={`studio-pill-btn ${paperFigureOpen ? "active" : ""}`}
          >
            <span>科研生图</span>
            <span
              className="font-mono"
              style={{
                fontSize: 9.5,
                fontWeight: 700,
                padding: "1px 5px",
                borderRadius: 4,
                background: `${activeAccent}18`,
                color: activeAccent,
              }}
            >
              Pro
            </span>
          </button>
          <button
            type="button"
            onClick={() => setModelSettingsOpen(true)}
            className={`studio-pill-btn ${modelSettingsOpen ? "active" : ""}`}
          >
            <span>AI 模型</span>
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

        {/* Right Zone: Import / Export Actions */}
        <div style={{ display: "flex", alignItems: "center", justifyContent: "flex-end", gap: 8, flex: "1 1 0%", flexShrink: 0 }}>
          {deck && (
            <button type="button" className="studio-btn-ghost" onClick={() => setDeck(null)}>
              首页
            </button>
          )}
          <button
            type="button"
            className={deck ? "studio-btn-ghost" : "studio-btn-dark"}
            style={!deck ? { background: activeAccent } : undefined}
            onClick={() => {
              setLandingDiscipline(deck?.meta.discipline || activeLandingDisc);
              setImportOpen(true);
            }}
          >
            {deck ? "新建 / 导入" : "导入文稿生成"}
          </button>
          {deck && (
            <button
              type="button"
              className="studio-btn-dark"
              onClick={() => setExportOpen(true)}
              style={{ background: activeAccent }}
            >
              导出 PPTX
            </button>
          )}
        </div>
      </header>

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
            onOpenPaperFigure={() => setPaperFigureOpen(true)}
            onRefineOrSwitch={handleRefineOrSwitch}
            onUploadReplacement={handleUploadReplacement}
          />
        </div>
      ) : (
        <main style={{ flex: 1, overflowY: "auto", display: "flex", flexDirection: "column" }}>
          <div
            className="editorial-fade-in"
            style={{
              width: "100%",
              maxWidth: 1240,
              margin: "0 auto",
              padding: "32px 32px 28px",
              flex: 1,
              display: "flex",
              flexDirection: "column",
              justifyContent: "space-between",
              gap: 28,
            }}
          >
            {/* Asymmetric Minimalist Editorial Spread */}
            <div
              style={{
                display: "grid",
                gridTemplateColumns: "minmax(330px, 0.88fr) minmax(420px, 1.12fr)",
                gap: 48,
                alignItems: "center",
                flex: 1,
              }}
            >
              {/* Left Typographic Narrative */}
              <div style={{ display: "flex", flexDirection: "column" }}>
                <div className="kicker" style={{ color: landingAccent, marginBottom: 12 }}>
                  {activeLandingInfo?.en_kicker || activeLandingInfo?.cover_tagline}
                </div>

                <h1
                  className="font-serif"
                  style={{
                    margin: "0 0 14px 0",
                    fontSize: "clamp(28px, 2.8vw, 38px)",
                    lineHeight: 1.22,
                    fontWeight: 700,
                    letterSpacing: "-0.01em",
                    color: "var(--ink-primary)",
                  }}
                >
                  {activeLandingInfo?.hero_title || activeLandingInfo?.name}
                </h1>

                <p
                  style={{
                    margin: "0 0 24px 0",
                    fontSize: 14.5,
                    lineHeight: 1.75,
                    color: "var(--ink-secondary)",
                    maxWidth: 470,
                  }}
                >
                  {activeLandingInfo?.hero_subtitle || activeLandingInfo?.description}
                </p>

                <div style={{ display: "flex", flexWrap: "wrap", gap: 10, marginBottom: 28 }}>
                  <button
                    type="button"
                    className="btn-editorial-primary"
                    style={{ padding: "11px 20px", fontSize: 13, background: landingAccent, borderColor: landingAccent }}
                    onClick={() => {
                      setLandingDiscipline(activeLandingDisc);
                      setImportOpen(true);
                    }}
                  >
                    导入文献 / Word
                  </button>
                  <button
                    type="button"
                    className="btn-editorial-ghost"
                    style={{ padding: "11px 16px", fontSize: 13, borderColor: "#0F172A", color: "#0F172A", fontWeight: 600 }}
                    onClick={() => setTemplateGalleryOpen(true)}
                  >
                    浏览模板
                  </button>
                  <button
                    type="button"
                    className="btn-editorial-ghost"
                    style={{ padding: "11px 16px", fontSize: 13, borderColor: landingAccent, color: landingAccent, fontWeight: 600 }}
                    onClick={() => setPaperFigureOpen(true)}
                  >
                    科研生图 (Pro)
                  </button>
                  <button
                    type="button"
                    className="btn-editorial-ghost"
                    style={{ padding: "11px 16px", fontSize: 13, borderColor: "#CBD5E1", color: "var(--ink-primary)" }}
                    onClick={() => setSplitterOpen(true)}
                  >
                    文献拆图
                  </button>
                  <button
                    type="button"
                    className="btn-editorial-ghost"
                    style={{ padding: "11px 16px", fontSize: 13 }}
                    disabled={busy}
                    onClick={() => handleLoadDisciplineDemo(activeLandingDisc)}
                  >
                    {busy ? "载入中..." : "载入本学科示例"}
                  </button>
                </div>

                {/* 3 Quiet Capability Pillars */}
                <div
                  style={{
                    display: "grid",
                    gridTemplateColumns: "repeat(3, 1fr)",
                    borderTop: "1px solid var(--rule-hairline)",
                    paddingTop: 18,
                    gap: 16,
                  }}
                >
                  {(activeLandingInfo?.capability_pillars && activeLandingInfo.capability_pillars.length > 0
                    ? activeLandingInfo.capability_pillars
                    : [
                        { num: "01", title: "Word / PDF 提大纲", desc: "自动总结研究脉络与核心数据表" },
                        { num: "02", title: "文献多图自动裁切", desc: "识别 (a)(b)(c) 子图一键插页" },
                        { num: "03", title: "全原生可编辑导出", desc: "600 DPI 图表 + 真 Excel PPTX" },
                      ]
                  ).map((pil, idx) => (
                    <div
                      key={pil.num}
                      style={{
                        borderLeft: idx > 0 ? "1px solid var(--rule-hairline)" : "none",
                        paddingLeft: idx > 0 ? 14 : 0,
                      }}
                    >
                      <div className="font-mono" style={{ fontSize: 12, fontWeight: 700, color: landingAccent }}>
                        {pil.num}
                      </div>
                      <div style={{ fontSize: 12.5, fontWeight: 700, color: "var(--ink-primary)", marginTop: 4 }}>
                        {pil.title}
                      </div>
                      <div style={{ fontSize: 11.5, color: "var(--ink-muted)", lineHeight: 1.45, marginTop: 4 }}>
                        {pil.desc}
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Right Column: Museum-Matted 16:9 Live Discipline Specimen (Click to Zoom) */}
              <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                <div
                  onClick={() => activePlate?.preview_url && !plateLoadFailed && setLandingZoomOpen(true)}
                  title={activePlate?.preview_url ? "点击高清全屏查看样张" : undefined}
                  style={{
                    background: "var(--surface-pure)",
                    border: "1px solid var(--rule-hairline)",
                    borderTop: `2px solid ${landingAccent}`,
                    borderRadius: 2,
                    padding: 12,
                    boxShadow: "0 20px 48px rgba(20, 22, 25, 0.07)",
                    cursor: activePlate?.preview_url && !plateLoadFailed ? "zoom-in" : "default",
                  }}
                >
                  <div
                    style={{
                      width: "100%",
                      aspectRatio: "16 / 9",
                      background: "#FFFFFF",
                      border: "1px solid #ECEAE3",
                      overflow: "hidden",
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                    }}
                  >
                    {activePlate?.preview_url && !plateLoadFailed ? (
                      <img
                        key={activePlate.preview_url}
                        src={activePlate.preview_url}
                        alt={activePlate.caption}
                        onError={() => setPlateLoadFailed(true)}
                        style={{ width: "100%", height: "100%", objectFit: "contain", display: "block" }}
                      />
                    ) : (
                      <div style={{ textAlign: "center", padding: 28, color: "var(--ink-muted)", fontSize: 13 }}>
                        点击左侧“载入本学科示例”查看 {activeLandingInfo?.name} 示例幻灯片
                      </div>
                    )}
                  </div>
                </div>

                {/* Understated Specimen Caption Strip */}
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    padding: "4px 2px",
                    fontSize: 11.5,
                    color: "var(--ink-muted)",
                    gap: 8,
                  }}
                >
                  <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", flex: 1 }}>
                    <strong style={{ color: "var(--ink-primary)", fontWeight: 600 }}>
                      {activeLandingInfo?.short_name}
                    </strong>
                    {" · "}
                    {activePlate?.caption || activeLandingInfo?.sample_title}
                  </span>
                  <div style={{ display: "inline-flex", alignItems: "center", gap: 8, flexShrink: 0 }}>
                    {activePlate?.preview_url && !plateLoadFailed && (
                      <button
                        type="button"
                        onClick={() => setLandingZoomOpen(true)}
                        style={{ border: "none", background: "transparent", color: landingAccent, fontSize: 11, fontWeight: 600, cursor: "pointer", padding: 0 }}
                      >
                        高清放大 ↗
                      </button>
                    )}
                    <span className="font-mono" style={{ fontSize: 10.5, color: landingAccent }}>
                      {formatPaletteLabel(activeLandingInfo?.default_palette_id || "lancet", palettes)}
                    </span>
                  </div>
                </div>
              </div>
            </div>

            {/* Quiet Editorial Footer with Build/Version Stamp */}
            <footer
              style={{
                borderTop: "1px solid var(--rule-hairline)",
                paddingTop: 12,
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                fontSize: 11.5,
                color: "var(--ink-muted)",
              }}
            >
              <span>6 大学科 · 15 套顶刊配色 · 原生可编辑 PPTX</span>
              <span className="font-mono" style={{ fontSize: 11 }}>
                Academic Studio v{healthInfo?.version || "5.2.0"} · {healthInfo?.build_sha || "local"}
              </span>
            </footer>
          </div>
        </main>
      )}

      {/* Landing Specimen 1:1 HD Lightbox */}
      {landingZoomOpen && activePlate?.preview_url && (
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
            src={activePlate.preview_url}
            alt={activePlate.caption}
            style={{
              maxWidth: "94vw",
              maxHeight: "84vh",
              objectFit: "contain",
              background: "#FFFFFF",
              boxShadow: "0 24px 64px rgba(0, 0, 0, 0.55)",
            }}
          />
          <div style={{ display: "flex", alignItems: "center", gap: 14, marginTop: 12 }} onClick={(ev) => ev.stopPropagation()}>
            <button
              type="button"
              className="btn-editorial-ghost"
              style={{ padding: "4px 12px", fontSize: 12 }}
              onClick={() => {
                const idx = disciplines.findIndex((d) => d.id === activeLandingDisc);
                if (idx >= 0 && disciplines.length > 0) {
                  setActiveLandingDisc(disciplines[(idx - 1 + disciplines.length) % disciplines.length].id);
                }
              }}
            >
              ← 上一学科
            </button>
            <span className="font-mono" style={{ color: "#E2E8F0", fontSize: 12 }}>
              {activeLandingInfo?.short_name} · 1920×1080
            </span>
            <button
              type="button"
              className="btn-editorial-ghost"
              style={{ padding: "4px 12px", fontSize: 12 }}
              onClick={() => {
                const idx = disciplines.findIndex((d) => d.id === activeLandingDisc);
                if (idx >= 0 && disciplines.length > 0) {
                  setActiveLandingDisc(disciplines[(idx + 1) % disciplines.length].id);
                }
              }}
            >
              下一学科 →
            </button>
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
        initialDiscipline={landingDiscipline}
        initialPaletteId={landingPaletteId}
        loading={busy}
        onClose={() => setImportOpen(false)}
        onOpenSplitter={() => setSplitterOpen(true)}
        onPlanText={handlePlanText}
        onPlanFile={handlePlanFile}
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
        onBuildDeckFromPanels={handleBuildFromLiterature}
      />

      <PaperFigureModal
        open={paperFigureOpen}
        disciplines={disciplines}
        palettes={palettes}
        activeDiscipline={deck?.meta.discipline || activeLandingDisc}
        activePaletteId={deck ? deck.meta.palette_id : landingPaletteId}
        hasActiveSlide={Boolean(deck && currentSlide?.figure_spec)}
        busy={busy}
        onClose={() => setPaperFigureOpen(false)}
        onInsertFigureToSlide={handleInsertPaperFigure}
        onCreditsUpdated={setHostedCredits}
      />

      <ModelSettingsModal
        open={modelSettingsOpen}
        initialConfig={aiConfig}
        accentColor={activeAccent}
        onClose={() => setModelSettingsOpen(false)}
        onCreditsUpdated={setHostedCredits}
        onSaved={(cfg) => {
          saveAiConfig(cfg);
          setAiConfig(cfg);
          setModelSettingsOpen(false);
        }}
      />

      <TemplateGalleryModal
        open={templateGalleryOpen}
        onClose={() => setTemplateGalleryOpen(false)}
        palettes={palettes}
        activeDeck={deck}
        currentPaletteId={deck?.meta.palette_id || landingPaletteId}
        discipline={deck?.meta.discipline || activeLandingDisc}
        onSkeletonLoaded={handleSkeletonLoaded}
        onPackApplied={handlePackApplied}
      />

      <PaletteSelector
        open={paletteOpen}
        palettes={palettes}
        activePaletteId={deck ? deck.meta.palette_id : landingPaletteId}
        recommendedPaletteId={deck ? deckDiscInfo?.default_palette_id : activeLandingInfo?.default_palette_id}
        busy={busy}
        onClose={() => setPaletteOpen(false)}
        onApplyPalette={async (pid) => {
          if (deck) {
            await handleApplyPalette(pid);
          } else {
            setLandingPaletteOverride(pid);
            setPaletteOpen(false);
          }
        }}
      />

      {deck && (
        <ExportPanel
          open={exportOpen}
          deck={deck}
          accentColor={activeAccent}
          buildResult={buildResult}
          syncedUrl={syncedUrl}
          busy={busy}
          onClose={() => setExportOpen(false)}
          onBuildPptx={handleBuildPptx}
          onSyncWord={handleSyncWord}
        />
      )}
    </div>
  );
}

export default App;
