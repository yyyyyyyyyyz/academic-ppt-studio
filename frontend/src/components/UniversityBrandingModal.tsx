import React, { useEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { Check, GraduationCap, RotateCcw, Search, Trash2, Upload, X } from "lucide-react";
import { StudioSelect } from "./StudioSelect";
import type { DeckSpec, ScenarioType } from "../types/deckSpec";
import {
  adaptUniversityColorToMorandi,
  buildUniversityPaletteId,
  searchUniversities,
  UNIVERSITY_PRESETS,
} from "../utils/universitySearch";
import type { UniversityPreset } from "../utils/universitySearch";
import {
  normalizeLogoSource,
  processLogoFromSource,
} from "../utils/logoProcessor";
import type { LogoRenderMode } from "../utils/logoProcessor";
import {
  downloadLabThemePack,
  readLabThemePackFile,
} from "../utils/labThemePack";
import {
  getLightBgLogoUrl,
  hasCustomLogo,
} from "../utils/profileStorage";
import type {
  ContentLogoPosition,
  CoverLogoPosition,
  InstitutionProfile,
} from "../utils/profileStorage";

interface UniversityBrandingModalProps {
  open: boolean;
  profile: InstitutionProfile;
  activeDeckMeta?: DeckSpec["meta"] | null;
  currentPaletteId: string;
  currentFonts?: { ea: string; latin: string };
  accentColor: string;
  busy?: boolean;
  onClose: () => void;
  onSaveProfile: (
    nextProfile: InstitutionProfile,
    paletteAction?: { type: "apply"; paletteId: string } | { type: "restore"; paletteId: string } | null,
    fontsOverride?: { ea: string; latin: string } | null,
  ) => Promise<void>;
}

const SCENARIO_OPTIONS: Array<{ id: ScenarioType; label: string }> = [
  { id: "defense", label: "毕业答辩" },
  { id: "midterm", label: "中期考核" },
  { id: "group_meeting", label: "课题组会" },
  { id: "literature_review", label: "文献综述" },
];

const RENDER_MODE_OPTIONS: Array<{ id: LogoRenderMode; label: string }> = [
  { id: "original", label: "保持原色" },
  { id: "white", label: "深底反白" },
];

export const UniversityBrandingModal: React.FC<UniversityBrandingModalProps> = ({
  open,
  profile,
  activeDeckMeta = null,
  currentPaletteId,
  currentFonts,
  accentColor,
  busy = false,
  onClose,
  onSaveProfile,
}) => {
  const [draft, setDraft] = useState<InstitutionProfile>(profile);
  const [importedFonts, setImportedFonts] = useState<{ ea: string; latin: string } | null>(null);
  const [importedPaletteId, setImportedPaletteId] = useState<string>("");
  const [packNotice, setPackNotice] = useState<string | null>(null);
  const labPackInputRef = useRef<HTMLInputElement | null>(null);
  const [query, setQuery] = useState("");
  const [dropdownOpen, setDropdownOpen] = useState(false);
  const [dragActive, setDragActive] = useState(false);
  const [processing, setProcessing] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [paletteDirty, setPaletteDirty] = useState<"apply" | "restore" | null>(null);
  const [saving, setSaving] = useState(false);

  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const searchWrapRef = useRef<HTMLDivElement | null>(null);
  const reprocessTimerRef = useRef<number | null>(null);

  useEffect(() => {
    if (!open) return;
    let hydrated: InstitutionProfile = {
      ...profile,
      renderMode: profile.renderMode === "white" ? "white" : "original",
    };
    if (activeDeckMeta) {
      const affRaw = (activeDeckMeta.affiliation || "").trim();
      const affParts = affRaw ? affRaw.split(/\s*[·|｜/／]\s*/).filter(Boolean) : [];
      const fallbackUniv = affParts[0] || "";
      const fallbackDept = affParts.length > 1 ? affParts.slice(1).join(" · ") : "";
      hydrated = {
        ...hydrated,
        universityZh: hydrated.universityZh.trim() || fallbackUniv,
        universityEn: hydrated.universityEn.trim() || (activeDeckMeta.university_en || "").trim(),
        department: hydrated.department.trim() || fallbackDept,
        author: hydrated.author.trim() || (activeDeckMeta.author || "").trim(),
        advisor: hydrated.advisor.trim() || (activeDeckMeta.advisor || "").trim(),
        dateStr: hydrated.dateStr.trim() || (activeDeckMeta.date_str || "").trim(),
        scenario: hydrated.scenario || activeDeckMeta.scenario || "defense",
      };
    }
    setDraft(hydrated);
    setQuery(hydrated.universityZh || "");
    setDropdownOpen(false);
    setErrorMsg(null);
    setPaletteDirty(null);
  }, [open, profile, activeDeckMeta]);

  // Close search dropdown on outside click
  useEffect(() => {
    if (!dropdownOpen) return;
    const onDown = (ev: MouseEvent) => {
      if (searchWrapRef.current && !searchWrapRef.current.contains(ev.target as Node)) {
        setDropdownOpen(false);
      }
    };
    document.addEventListener("mousedown", onDown);
    return () => document.removeEventListener("mousedown", onDown);
  }, [dropdownOpen]);

  // Effective theme color preview (accounts for synced school color & Morandi adaptation)
  const previewPrimaryHex = useMemo(() => {
    if (draft.syncSchoolColor && draft.primaryColor) {
      return draft.morandiAdapt
        ? adaptUniversityColorToMorandi(draft.primaryColor, "primary")
        : draft.primaryColor.toUpperCase();
    }
    return accentColor || "#2E475D";
  }, [draft.syncSchoolColor, draft.primaryColor, draft.morandiAdapt, accentColor]);

  const previewAccentHex = useMemo(() => {
    if (draft.syncSchoolColor && draft.accentColor) {
      return draft.morandiAdapt
        ? adaptUniversityColorToMorandi(draft.accentColor, "accent")
        : draft.accentColor.toUpperCase();
    }
    return "#7D96A8";
  }, [draft.syncSchoolColor, draft.accentColor, draft.morandiAdapt]);

  const runProcessSource = async (
    rawUrl: string,
    removeWhiteBg: boolean,
    tolerance: number,
    autoCrop: boolean,
    monoHex: string,
  ) => {
    if (!rawUrl) return;
    setProcessing(true);
    setErrorMsg(null);
    try {
      const res = await processLogoFromSource(rawUrl, {
        removeWhiteBg,
        tolerance,
        autoCrop,
        monoHex,
      });
      setDraft((prev) => ({
        ...prev,
        rawLogoDataUrl: res.rawDataUrl,
        logoOriginalDataUrl: res.originalDataUrl,
        logoMonoDataUrl: res.monoDataUrl,
        logoWhiteDataUrl: res.whiteDataUrl,
        logoMonoColor: res.monoColor,
        logoWidth: res.width,
        logoHeight: res.height,
        removeWhiteBg,
        whiteTolerance: tolerance,
        autoCrop,
      }));
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : String(err));
    } finally {
      setProcessing(false);
    }
  };

  const handleIngestBlob = async (blob: Blob) => {
    const validType =
      !blob.type ||
      /^image\/(png|jpeg|jpg|webp|svg\+xml|gif|bmp)$/i.test(blob.type);
    if (!validType) {
      setErrorMsg("仅支持 PNG / JPG / WebP / SVG 图片格式。");
      return;
    }
    if (blob.size > 10 * 1024 * 1024) {
      setErrorMsg("图片体积超过 10 MB，请换用更小的校徽文件。");
      return;
    }
    setProcessing(true);
    setErrorMsg(null);
    try {
      const normalized = await normalizeLogoSource(blob);
      await runProcessSource(
        normalized,
        draft.removeWhiteBg,
        draft.whiteTolerance,
        draft.autoCrop,
        previewPrimaryHex,
      );
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : String(err));
      setProcessing(false);
    }
  };

  // Global Ctrl+V / Cmd+V clipboard paste listener while modal is open
  useEffect(() => {
    if (!open) return;
    const onPaste = (ev: ClipboardEvent) => {
      const items = ev.clipboardData?.items;
      if (!items) return;
      for (let i = 0; i < items.length; i++) {
        const it = items[i];
        if (it.kind === "file" && it.type.startsWith("image/")) {
          const blob = it.getAsFile();
          if (blob) {
            ev.preventDefault();
            void handleIngestBlob(blob);
            return;
          }
        }
      }
    };
    const onKeyDown = (ev: KeyboardEvent) => {
      if (ev.key === "Escape") {
        if (dropdownOpen) setDropdownOpen(false);
        else onClose();
      }
    };
    window.addEventListener("paste", onPaste);
    window.addEventListener("keydown", onKeyDown);
    return () => {
      window.removeEventListener("paste", onPaste);
      window.removeEventListener("keydown", onKeyDown);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, dropdownOpen, draft.removeWhiteBg, draft.whiteTolerance, draft.autoCrop, previewPrimaryHex]);

  // Cleanup debounce timer
  useEffect(() => {
    return () => {
      if (reprocessTimerRef.current) window.clearTimeout(reprocessTimerRef.current);
    };
  }, []);

  const scheduleReprocess = (
    nextRemoveWhite: boolean,
    nextTol: number,
    nextCrop: boolean,
    monoHex = previewPrimaryHex,
  ) => {
    if (!draft.rawLogoDataUrl) return;
    if (reprocessTimerRef.current) window.clearTimeout(reprocessTimerRef.current);
    reprocessTimerRef.current = window.setTimeout(() => {
      void runProcessSource(draft.rawLogoDataUrl, nextRemoveWhite, nextTol, nextCrop, monoHex);
    }, 90);
  };

  const matches = useMemo(() => searchUniversities(query, 18), [query]);

  if (!open) return null;

  const selectUniversity = (u: UniversityPreset) => {
    const nextPrevPalette = draft.previousPaletteId || currentPaletteId;
    const nextMonoHex = draft.syncSchoolColor
      ? draft.morandiAdapt
        ? adaptUniversityColorToMorandi(u.primaryColor, "primary")
        : u.primaryColor
      : accentColor;
    setDraft((prev) => ({
      ...prev,
      universityId: u.id,
      universityZh: u.nameZh,
      universityEn: u.nameEn,
      primaryColor: u.primaryColor,
      accentColor: u.accentColor,
      previousPaletteId: nextPrevPalette,
    }));
    setQuery(u.nameZh);
    setDropdownOpen(false);
    if (draft.syncSchoolColor) {
      setPaletteDirty("apply");
    }
    if (draft.rawLogoDataUrl) {
      scheduleReprocess(draft.removeWhiteBg, draft.whiteTolerance, draft.autoCrop, nextMonoHex);
    }
  };

  const handleToggleSyncColor = (checked: boolean) => {
    const nextMonoHex =
      checked && draft.primaryColor
        ? draft.morandiAdapt
          ? adaptUniversityColorToMorandi(draft.primaryColor, "primary")
          : draft.primaryColor
        : accentColor;
    setDraft((prev) => ({
      ...prev,
      syncSchoolColor: checked,
      previousPaletteId: checked ? prev.previousPaletteId || currentPaletteId : prev.previousPaletteId,
    }));
    if (checked && draft.primaryColor) {
      setPaletteDirty("apply");
    } else if (!checked && draft.previousPaletteId) {
      setPaletteDirty("restore");
    }
    if (draft.rawLogoDataUrl) {
      scheduleReprocess(draft.removeWhiteBg, draft.whiteTolerance, draft.autoCrop, nextMonoHex);
    }
  };

  const handleToggleMorandi = (checked: boolean) => {
    setDraft((prev) => ({ ...prev, morandiAdapt: checked }));
    if (draft.syncSchoolColor && draft.primaryColor) {
      setPaletteDirty("apply");
      const nextMonoHex = checked
        ? adaptUniversityColorToMorandi(draft.primaryColor, "primary")
        : draft.primaryColor;
      if (draft.rawLogoDataUrl) {
        scheduleReprocess(draft.removeWhiteBg, draft.whiteTolerance, draft.autoCrop, nextMonoHex);
      }
    }
  };

  const handleRestoreOriginalPalette = () => {
    setDraft((prev) => ({ ...prev, syncSchoolColor: false }));
    setPaletteDirty("restore");
  };

  const handleClearLogo = () => {
    setDraft((prev) => ({
      ...prev,
      rawLogoDataUrl: "",
      logoOriginalDataUrl: "",
      logoMonoDataUrl: "",
      logoWhiteDataUrl: "",
      logoMonoColor: "",
      logoWidth: 0,
      logoHeight: 0,
    }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setErrorMsg(null);
    try {
      const cleaned: InstitutionProfile = {
        ...draft,
        universityZh: draft.universityZh.trim(),
        universityEn: draft.universityEn.trim(),
        department: draft.department.trim(),
        author: draft.author.trim(),
        advisor: draft.advisor.trim(),
        dateStr: draft.dateStr.trim(),
        updatedAt: Date.now(),
      };
      let action:
        | { type: "apply"; paletteId: string }
        | { type: "restore"; paletteId: string }
        | null = null;
      if (paletteDirty === "apply" && cleaned.syncSchoolColor && cleaned.primaryColor) {
        const pid = buildUniversityPaletteId(
          cleaned.primaryColor,
          cleaned.accentColor || cleaned.primaryColor,
          cleaned.morandiAdapt,
        );
        if (pid.toLowerCase() !== currentPaletteId.toLowerCase()) {
          action = { type: "apply", paletteId: pid };
        }
      } else if (paletteDirty === "restore" && cleaned.previousPaletteId) {
        if (cleaned.previousPaletteId.toLowerCase() !== currentPaletteId.toLowerCase()) {
          action = { type: "restore", paletteId: cleaned.previousPaletteId };
        }
      }
      if (!action && importedPaletteId && importedPaletteId.toLowerCase() !== currentPaletteId.toLowerCase()) {
        action = { type: "apply", paletteId: importedPaletteId };
      }
      await onSaveProfile(cleaned, action, importedFonts);
      setImportedFonts(null);
      setImportedPaletteId("");
      setPackNotice(null);
      onClose();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : String(err));
    } finally {
      setSaving(false);
    }
  };

  const logoReady = hasCustomLogo(draft);
  const lightPreviewSrc = getLightBgLogoUrl(draft);
  const darkPreviewSrc = draft.logoWhiteDataUrl || draft.logoOriginalDataUrl;

  return createPortal(
    <div
      className="studio-modal-backdrop"
      style={{ zIndex: 1000, padding: 18 }}
      onClick={onClose}
    >
      <div
        className="studio-modal-shell"
        style={{
          maxWidth: 920,
          maxHeight: "90vh",
          background: "#FFFFFF",
          backgroundColor: "#FFFFFF",
          opacity: 1,
          isolation: "isolate",
          border: "1px solid rgba(15, 23, 42, 0.09)",
          borderRadius: 20,
          boxShadow: "var(--shadow-lg)",
        }}
        onClick={(e) => e.stopPropagation()}
      >
        {/* Minimalist Modal Header (pure monochrome shell — school color applies only to slide palette) */}
        <div className="studio-modal-header" style={{ padding: "14px 20px" }}>
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <div
              style={{
                width: 28,
                height: 28,
                borderRadius: 9,
                background: "#111827",
                color: "#FFFFFF",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                flexShrink: 0,
              }}
            >
              <GraduationCap size={15} />
            </div>
            <div style={{ fontSize: 15, fontWeight: 600, color: "#111827" }}>
              机构与署名
            </div>
          </div>
          <button type="button" onClick={onClose} className="studio-icon-btn" aria-label="关闭">
            <X size={16} />
          </button>
        </div>

        <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", flex: 1, minHeight: 0, background: "#FFFFFF" }}>
          <div
            className="mobile-stack-grid"
            style={{
              flex: 1,
              overflowY: "auto",
              padding: 20,
              background: "#F8FAFC",
              display: "grid",
              gridTemplateColumns: "minmax(300px, 0.96fr) minmax(320px, 1.04fr)",
              gap: 16,
              alignItems: "start",
            }}
          >
            {errorMsg && (
              <div
                style={{
                  gridColumn: "1 / -1",
                  padding: "8px 12px",
                  borderRadius: 8,
                  background: "#FEF2F2",
                  border: "1px solid #FECACA",
                  color: "#991B1B",
                  fontSize: 12,
                }}
              >
                {errorMsg}
              </div>
            )}

            {/* LEFT COLUMN: Local Logo Upload & Canvas Preprocessing */}
            <div
              className="studio-card"
              style={{ padding: 16, display: "flex", flexDirection: "column", gap: 12, background: "#FFFFFF" }}
            >
              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
                <span style={{ fontSize: 13, fontWeight: 700, color: "var(--ink-primary)" }}>校徽设置</span>
                {logoReady && (
                  <button
                    type="button"
                    onClick={handleClearLogo}
                    style={{
                      display: "inline-flex",
                      alignItems: "center",
                      gap: 4,
                      border: "none",
                      background: "transparent",
                      color: "#B91C1C",
                      fontSize: 11.5,
                      fontWeight: 600,
                      cursor: "pointer",
                      padding: "2px 6px",
                    }}
                  >
                    <Trash2 size={12} /> 清除本地校徽
                  </button>
                )}
              </div>

              <input
                ref={fileInputRef}
                type="file"
                accept="image/png,image/jpeg,image/webp,image/svg+xml,.png,.jpg,.jpeg,.webp,.svg"
                hidden
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  e.target.value = "";
                  if (f) void handleIngestBlob(f);
                }}
              />

              {!logoReady ? (
                <div
                  onClick={() => fileInputRef.current?.click()}
                  onDragOver={(e) => {
                    e.preventDefault();
                    setDragActive(true);
                  }}
                  onDragLeave={() => setDragActive(false)}
                  onDrop={(e) => {
                    e.preventDefault();
                    setDragActive(false);
                    const f = e.dataTransfer.files?.[0];
                    if (f) void handleIngestBlob(f);
                  }}
                  style={{
                    border: `1.5px dashed ${dragActive ? previewPrimaryHex : "#CBD5E1"}`,
                    borderRadius: 10,
                    background: dragActive ? `${previewPrimaryHex}0D` : "var(--paper-bg)",
                    minHeight: 152,
                    padding: "20px 16px",
                    display: "flex",
                    flexDirection: "column",
                    alignItems: "center",
                    justifyContent: "center",
                    textAlign: "center",
                    gap: 8,
                    cursor: "pointer",
                    transition: "all 140ms ease",
                  }}
                >
                  <Upload size={22} color={previewPrimaryHex} />
                  <div style={{ fontSize: 12.5, fontWeight: 600, color: "var(--ink-primary)", lineHeight: 1.5 }}>
                    {processing ? "正在处理校徽..." : "上传透明校徽，或直接 Ctrl+V 粘贴（仅保存在本地浏览器）"}
                  </div>
                  <div style={{ fontSize: 11, color: "var(--ink-muted)" }}>
                    PNG · JPG · WebP · SVG
                  </div>
                </div>
              ) : (
                <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                  {/* Dual Light + Dark Live Contrast Preview */}
                  <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
                    <div
                      onClick={() => fileInputRef.current?.click()}
                      onDragOver={(e) => {
                        e.preventDefault();
                        setDragActive(true);
                      }}
                      onDragLeave={() => setDragActive(false)}
                      onDrop={(e) => {
                        e.preventDefault();
                        setDragActive(false);
                        const f = e.dataTransfer.files?.[0];
                        if (f) void handleIngestBlob(f);
                      }}
                      title="点击或拖拽更换校徽"
                      className={draft.renderMode === "white" ? undefined : "alpha-checkerboard"}
                      style={{
                        height: 98,
                        borderRadius: 8,
                        border: `1px solid ${dragActive ? previewPrimaryHex : "var(--rule-hairline)"}`,
                        background: draft.renderMode === "white" ? "#334155" : undefined,
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "center",
                        padding: 12,
                        position: "relative",
                        cursor: "pointer",
                        overflow: "hidden",
                      }}
                    >
                      <img
                        src={lightPreviewSrc}
                        alt="浅底校徽预览"
                        style={{ maxWidth: "100%", maxHeight: "100%", objectFit: "contain", display: "block" }}
                      />
                      <span
                        style={{
                          position: "absolute",
                          left: 6,
                          top: 5,
                          fontSize: 9.5,
                          fontWeight: 600,
                          color: draft.renderMode === "white" ? "#E2E8F0" : "#475569",
                          background: draft.renderMode === "white" ? "rgba(15,23,42,0.55)" : "rgba(255,255,255,0.85)",
                          padding: "1px 5px",
                          borderRadius: 4,
                        }}
                      >
                        浅底预览
                      </span>
                    </div>

                    <div
                      style={{
                        height: 98,
                        borderRadius: 8,
                        border: "1px solid var(--rule-hairline)",
                        background: previewPrimaryHex,
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "center",
                        padding: 12,
                        position: "relative",
                        overflow: "hidden",
                      }}
                    >
                      <img
                        src={darkPreviewSrc}
                        alt="深底反白预览"
                        style={{ maxWidth: "100%", maxHeight: "100%", objectFit: "contain", display: "block" }}
                      />
                      <span
                        style={{
                          position: "absolute",
                          left: 6,
                          top: 5,
                          fontSize: 9.5,
                          fontWeight: 600,
                          color: "#F8FAFC",
                          background: "rgba(0,0,0,0.28)",
                          padding: "1px 5px",
                          borderRadius: 4,
                        }}
                      >
                        深底自动反白
                      </span>
                    </div>
                  </div>

                  <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", fontSize: 11, color: "var(--ink-muted)" }}>
                    <span className="font-mono">
                      {processing ? "处理中..." : `${draft.logoWidth} × ${draft.logoHeight} px`}
                    </span>
                    <button
                      type="button"
                      className="studio-btn-ghost"
                      style={{ height: 24, fontSize: 11, padding: "0 9px" }}
                      onClick={() => fileInputRef.current?.click()}
                    >
                      <Upload size={11} /> 更换图片
                    </button>
                  </div>
                </div>
              )}

              {/* Render Mode Selector */}
              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8 }}>
                <span style={{ fontSize: 12, fontWeight: 600, color: "var(--ink-secondary)", whiteSpace: "nowrap" }}>
                  渲染模式
                </span>
                <div
                  style={{
                    display: "grid",
                    gridTemplateColumns: "repeat(3, 1fr)",
                    gap: 3,
                    padding: 3,
                    borderRadius: 7,
                    background: "var(--paper-bg)",
                    border: "1px solid var(--rule-hairline)",
                    flex: 1,
                    maxWidth: 240,
                  }}
                >
                  {RENDER_MODE_OPTIONS.map((opt) => {
                    const active = draft.renderMode === opt.id;
                    return (
                      <button
                        key={opt.id}
                        type="button"
                        onClick={() => setDraft((prev) => ({ ...prev, renderMode: opt.id }))}
                        style={{
                          padding: "4px 6px",
                          borderRadius: 5,
                          border: "none",
                          fontSize: 11.5,
                          fontWeight: active ? 700 : 500,
                          background: active ? "#FFFFFF" : "transparent",
                          color: active ? previewPrimaryHex : "var(--ink-secondary)",
                          boxShadow: active ? "0 1px 2px rgba(15,23,42,0.06)" : "none",
                          cursor: "pointer",
                          whiteSpace: "nowrap",
                        }}
                      >
                        {opt.label}
                      </button>
                    );
                  })}
                </div>
              </div>

              {/* Background Removal + Tolerance + Tight Crop */}
              <div
                style={{
                  padding: "10px 12px",
                  borderRadius: 8,
                  background: "var(--paper-bg)",
                  border: "1px solid var(--rule-hairline)",
                  display: "flex",
                  flexDirection: "column",
                  gap: 8,
                  fontSize: 12,
                }}
              >
                <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 10 }}>
                  <label style={{ display: "inline-flex", alignItems: "center", gap: 6, cursor: "pointer", color: "var(--ink-primary)", fontWeight: 600 }}>
                    <input
                      type="checkbox"
                      checked={draft.removeWhiteBg}
                      onChange={(e) => {
                        const v = e.target.checked;
                        setDraft((prev) => ({ ...prev, removeWhiteBg: v }));
                        scheduleReprocess(v, draft.whiteTolerance, draft.autoCrop);
                      }}
                      style={{ accentColor: previewPrimaryHex }}
                    />
                    自动去白底
                  </label>
                  <label style={{ display: "inline-flex", alignItems: "center", gap: 6, cursor: "pointer", color: "var(--ink-primary)", fontWeight: 600 }}>
                    <input
                      type="checkbox"
                      checked={draft.autoCrop}
                      onChange={(e) => {
                        const v = e.target.checked;
                        setDraft((prev) => ({ ...prev, autoCrop: v }));
                        scheduleReprocess(draft.removeWhiteBg, draft.whiteTolerance, v);
                      }}
                      style={{ accentColor: previewPrimaryHex }}
                    />
                    自动紧裁留白
                  </label>
                </div>

                {draft.removeWhiteBg && (
                  <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                    <span style={{ fontSize: 11.5, color: "var(--ink-secondary)", whiteSpace: "nowrap" }}>容差</span>
                    <input
                      type="range"
                      min={0}
                      max={75}
                      value={draft.whiteTolerance}
                      onChange={(e) => {
                        const tol = Number(e.target.value);
                        setDraft((prev) => ({ ...prev, whiteTolerance: tol }));
                        scheduleReprocess(draft.removeWhiteBg, tol, draft.autoCrop);
                      }}
                      style={{ flex: 1, accentColor: previewPrimaryHex }}
                    />
                    <span className="font-mono" style={{ fontSize: 11, color: "var(--ink-muted)", width: 24, textAlign: "right" }}>
                      {draft.whiteTolerance}
                    </span>
                  </div>
                )}
              </div>

              {/* Display Switches & Safe-Zone Placement */}
              <div
                style={{
                  borderTop: "1px solid var(--rule-hairline)",
                  paddingTop: 10,
                  display: "flex",
                  flexDirection: "column",
                  gap: 8,
                  fontSize: 12,
                }}
              >
                <div style={{ display: "flex", alignItems: "center", gap: 14, flexWrap: "wrap" }}>
                  <label style={{ display: "inline-flex", alignItems: "center", gap: 5, cursor: "pointer", color: "var(--ink-primary)" }}>
                    <input
                      type="checkbox"
                      checked={draft.showOnCover}
                      onChange={(e) => setDraft((prev) => ({ ...prev, showOnCover: e.target.checked }))}
                      style={{ accentColor: previewPrimaryHex }}
                    />
                    封面页
                  </label>
                  <label style={{ display: "inline-flex", alignItems: "center", gap: 5, cursor: "pointer", color: "var(--ink-primary)" }}>
                    <input
                      type="checkbox"
                      checked={draft.showOnContentSlides}
                      onChange={(e) => setDraft((prev) => ({ ...prev, showOnContentSlides: e.target.checked }))}
                      style={{ accentColor: previewPrimaryHex }}
                    />
                    正文页眉显示校徽
                  </label>
                  <label style={{ display: "inline-flex", alignItems: "center", gap: 5, cursor: "pointer", color: "var(--ink-primary)" }}>
                    <input
                      type="checkbox"
                      checked={draft.showOnClosing}
                      onChange={(e) => setDraft((prev) => ({ ...prev, showOnClosing: e.target.checked }))}
                      style={{ accentColor: previewPrimaryHex }}
                    />
                    致谢页
                  </label>
                </div>

                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
                  <div style={{ fontSize: 11.5 }}>
                    <div style={{ color: "var(--ink-muted)", marginBottom: 3 }}>封面位置</div>
                    <StudioSelect
                      value={draft.coverPosition}
                      onChange={(val) =>
                        setDraft((prev) => ({ ...prev, coverPosition: val as CoverLogoPosition }))
                      }
                      options={[
                        { value: "top_left", label: "左上安全区" },
                        { value: "top_right", label: "右上安全区" },
                      ]}
                      style={{ width: "100%", height: 32, fontSize: 12 }}
                    />
                  </div>
                  <div style={{ fontSize: 11.5 }}>
                    <div style={{ color: "var(--ink-muted)", marginBottom: 3 }}>正文位置</div>
                    <StudioSelect
                      value={draft.contentPosition}
                      onChange={(val) =>
                        setDraft((prev) => ({ ...prev, contentPosition: val as ContentLogoPosition }))
                      }
                      options={[
                        { value: "header_right", label: "页眉右上" },
                        { value: "footer_left", label: "底栏左下" },
                      ]}
                      style={{ width: "100%", height: 32, fontSize: 12 }}
                    />
                  </div>
                </div>
              </div>
            </div>

            {/* RIGHT COLUMN: Built-in University Search + School Color Sync + Signature Fields */}
            <div
              className="studio-card"
              style={{ padding: 16, display: "flex", flexDirection: "column", gap: 12, background: "#FFFFFF" }}
            >
              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
                <span style={{ fontSize: 13, fontWeight: 700, color: "var(--ink-primary)" }}>署名信息</span>
                <span className="font-mono" style={{ fontSize: 10.5, color: "var(--ink-muted)" }}>
                  内置 {UNIVERSITY_PRESETS.length} 所高校
                </span>
              </div>

              {/* Searchable University / Custom Institution Input */}
              <div ref={searchWrapRef} style={{ position: "relative" }}>
                <div style={{ fontSize: 11.5, fontWeight: 600, color: "var(--ink-secondary)", marginBottom: 4 }}>
                  学校 / 机构
                </div>
                <div style={{ position: "relative", display: "flex", alignItems: "center" }}>
                  <Search
                    size={14}
                    style={{ position: "absolute", left: 10, color: "var(--ink-muted)", pointerEvents: "none" }}
                  />
                  <input
                    className="editorial-input"
                    value={query}
                    onFocus={() => setDropdownOpen(true)}
                    onChange={(e) => {
                      const val = e.target.value;
                      setQuery(val);
                      setDropdownOpen(true);
                      setDraft((prev) => ({
                        ...prev,
                        universityId: "",
                        universityZh: val,
                      }));
                    }}
                    placeholder="搜索高校或输入机构名"
                    style={{ paddingLeft: 30, fontSize: 12.5 }}
                  />
                </div>

                {dropdownOpen && (
                  <div
                    style={{
                      position: "absolute",
                      top: "calc(100% + 4px)",
                      left: 0,
                      right: 0,
                      maxHeight: 224,
                      overflowY: "auto",
                      background: "#FFFFFF",
                      border: "1px solid var(--rule-hairline)",
                      borderRadius: 10,
                      boxShadow: "0 14px 34px rgba(15, 23, 42, 0.14)",
                      zIndex: 40,
                      padding: 4,
                    }}
                  >
                    {matches.length > 0 ? (
                      matches.map((u) => {
                        const selected = draft.universityId === u.id;
                        return (
                          <button
                            key={u.id}
                            type="button"
                            onClick={() => selectUniversity(u)}
                            style={{
                              width: "100%",
                              textAlign: "left",
                              padding: "7px 9px",
                              borderRadius: 6,
                              border: "none",
                              background: selected ? `${u.primaryColor}12` : "transparent",
                              cursor: "pointer",
                              display: "flex",
                              alignItems: "center",
                              justifyContent: "space-between",
                              gap: 8,
                            }}
                          >
                            <div style={{ display: "flex", alignItems: "center", gap: 8, minWidth: 0 }}>
                              <span
                                style={{
                                  width: 11,
                                  height: 11,
                                  borderRadius: 99,
                                  background: u.primaryColor,
                                  border: `2px solid ${u.accentColor}`,
                                  flexShrink: 0,
                                }}
                              />
                              <div style={{ minWidth: 0 }}>
                                <div style={{ fontSize: 12.5, fontWeight: 600, color: "var(--ink-primary)", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                                  {u.nameZh}
                                </div>
                                <div style={{ fontSize: 10, color: "var(--ink-muted)", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                                  {u.nameEn}
                                </div>
                              </div>
                            </div>
                            {selected ? (
                              <Check size={13} color={u.primaryColor} style={{ flexShrink: 0 }} />
                            ) : (
                              <span className="font-mono" style={{ fontSize: 10, color: "var(--ink-muted)", flexShrink: 0 }}>
                                {u.abbr[0] || ""}
                              </span>
                            )}
                          </button>
                        );
                      })
                    ) : (
                      <button
                        type="button"
                        onClick={() => {
                          setDraft((prev) => ({ ...prev, universityId: "", universityZh: query.trim() }));
                          setDropdownOpen(false);
                        }}
                        style={{
                          width: "100%",
                          textAlign: "left",
                          padding: "8px 10px",
                          borderRadius: 6,
                          border: "none",
                          background: "var(--paper-bg)",
                          fontSize: 12,
                          color: "var(--ink-primary)",
                          cursor: "pointer",
                        }}
                      >
                        使用自定义机构：<strong>{query.trim()}</strong>
                      </button>
                    )}
                  </div>
                )}
              </div>

              {/* School Color Sync Strip */}
              {draft.primaryColor && (
                <div
                  style={{
                    padding: "9px 11px",
                    borderRadius: 8,
                    background: "var(--paper-bg)",
                    border: "1px solid var(--rule-hairline)",
                    display: "flex",
                    flexDirection: "column",
                    gap: 7,
                  }}
                >
                  <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8, flexWrap: "wrap" }}>
                    <div style={{ display: "inline-flex", alignItems: "center", gap: 12, fontSize: 12 }}>
                      <label style={{ display: "inline-flex", alignItems: "center", gap: 5, cursor: "pointer", fontWeight: 600, color: "var(--ink-primary)" }}>
                        <input
                          type="checkbox"
                          checked={draft.syncSchoolColor}
                          onChange={(e) => handleToggleSyncColor(e.target.checked)}
                          style={{ accentColor: previewPrimaryHex }}
                        />
                        同步校色
                      </label>
                      {draft.syncSchoolColor && (
                        <label style={{ display: "inline-flex", alignItems: "center", gap: 5, cursor: "pointer", color: "var(--ink-secondary)" }}>
                          <input
                            type="checkbox"
                            checked={draft.morandiAdapt}
                            onChange={(e) => handleToggleMorandi(e.target.checked)}
                            style={{ accentColor: previewPrimaryHex }}
                          />
                          柔和适配
                        </label>
                      )}
                    </div>

                    {draft.previousPaletteId && (
                      <button
                        type="button"
                        onClick={handleRestoreOriginalPalette}
                        style={{
                          display: "inline-flex",
                          alignItems: "center",
                          gap: 3,
                          border: "none",
                          background: "transparent",
                          color: "var(--ink-secondary)",
                          fontSize: 11,
                          cursor: "pointer",
                          padding: 0,
                        }}
                      >
                        <RotateCcw size={11} /> 恢复原配色
                      </button>
                    )}
                  </div>

                  <div style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 10.5, color: "var(--ink-muted)" }}>
                    <span
                      style={{
                        width: 18,
                        height: 18,
                        borderRadius: 5,
                        background: previewPrimaryHex,
                        border: "1px solid rgba(0,0,0,0.1)",
                      }}
                    />
                    <span className="font-mono">{previewPrimaryHex}</span>
                    <span
                      style={{
                        width: 18,
                        height: 18,
                        borderRadius: 5,
                        background: previewAccentHex,
                        border: "1px solid rgba(0,0,0,0.1)",
                      }}
                    />
                    <span className="font-mono">{previewAccentHex}</span>
                    {draft.morandiAdapt && draft.syncSchoolColor && (
                      <span style={{ marginLeft: "auto" }}>
                        原校色 {draft.primaryColor}
                      </span>
                    )}
                  </div>
                </div>
              )}

              {/* English Name */}
              <label style={{ fontSize: 11.5 }}>
                <div style={{ fontWeight: 600, color: "var(--ink-secondary)", marginBottom: 3 }}>英文名称</div>
                <input
                  className="editorial-input"
                  value={draft.universityEn}
                  onChange={(e) => setDraft((prev) => ({ ...prev, universityEn: e.target.value }))}
                  placeholder="Example University"
                  style={{ fontSize: 12 }}
                />
              </label>

              {/* Department / Lab */}
              <label style={{ fontSize: 11.5 }}>
                <div style={{ fontWeight: 600, color: "var(--ink-secondary)", marginBottom: 3 }}>学院 / 课题组</div>
                <input
                  className="editorial-input"
                  value={draft.department}
                  onChange={(e) => setDraft((prev) => ({ ...prev, department: e.target.value }))}
                  placeholder="某学院 · 某研究中心"
                  style={{ fontSize: 12.5 }}
                />
              </label>

              {/* Author + Advisor */}
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10 }}>
                <label style={{ fontSize: 11.5 }}>
                  <div style={{ fontWeight: 600, color: "var(--ink-secondary)", marginBottom: 3 }}>姓名</div>
                  <input
                    className="editorial-input"
                    value={draft.author}
                    onChange={(e) => setDraft((prev) => ({ ...prev, author: e.target.value }))}
                    placeholder="汇报人姓名"
                    style={{ fontSize: 12.5 }}
                  />
                </label>
                <label style={{ fontSize: 11.5 }}>
                  <div style={{ fontWeight: 600, color: "var(--ink-secondary)", marginBottom: 3 }}>导师</div>
                  <input
                    className="editorial-input"
                    value={draft.advisor}
                    onChange={(e) => setDraft((prev) => ({ ...prev, advisor: e.target.value }))}
                    placeholder="指导教师"
                    style={{ fontSize: 12.5 }}
                  />
                </label>
              </div>

              {/* Date + Scenario */}
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10 }}>
                <label style={{ fontSize: 11.5 }}>
                  <div style={{ fontWeight: 600, color: "var(--ink-secondary)", marginBottom: 3 }}>日期</div>
                  <input
                    className="editorial-input"
                    value={draft.dateStr}
                    onChange={(e) => setDraft((prev) => ({ ...prev, dateStr: e.target.value }))}
                    placeholder="2026 年 12 月"
                    style={{ fontSize: 12.5 }}
                  />
                </label>
                <div style={{ fontSize: 11.5 }}>
                  <div style={{ fontWeight: 600, color: "var(--ink-secondary)", marginBottom: 3 }}>汇报类型</div>
                  <StudioSelect
                    value={draft.scenario}
                    onChange={(val) => setDraft((prev) => ({ ...prev, scenario: val as ScenarioType }))}
                    options={SCENARIO_OPTIONS.map((sc) => ({ value: sc.id, label: sc.label }))}
                    style={{ width: "100%", height: 34, fontSize: 12.5 }}
                  />
                </div>
              </div>
            </div>
          </div>

          {/* Minimalist Footer with Lab Theme Pack (.astudio-lab.json) Export / Import */}
          <div
            style={{
              padding: "12px 20px",
              borderTop: "1px solid var(--rule-hairline)",
              background: "#FFFFFF",
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              gap: 10,
              flexWrap: "wrap",
              flexShrink: 0,
            }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
              <button
                type="button"
                className="studio-btn-ghost"
                style={{ height: 30, fontSize: 11.5, padding: "0 10px" }}
                title="导出课题组主题包 (.astudio-lab.json，不含 PPT 内容)"
                onClick={() => {
                  const effPal =
                    draft.syncSchoolColor && draft.primaryColor
                      ? buildUniversityPaletteId(
                          draft.primaryColor,
                          draft.accentColor || draft.primaryColor,
                          draft.morandiAdapt,
                        )
                      : importedPaletteId || currentPaletteId;
                  downloadLabThemePack(draft, effPal, importedFonts || currentFonts);
                  setPackNotice("已导出课题组主题包");
                }}
              >
                导出组包
              </button>
              <button
                type="button"
                className="studio-btn-ghost"
                style={{ height: 30, fontSize: 11.5, padding: "0 10px" }}
                title="导入课题组主题包 (.astudio-lab.json)"
                onClick={() => labPackInputRef.current?.click()}
              >
                导入组包
              </button>
              <input
                ref={labPackInputRef}
                type="file"
                accept=".json,.astudio-lab.json"
                hidden
                onChange={async (e) => {
                  const f = e.target.files?.[0];
                  e.currentTarget.value = "";
                  if (!f) return;
                  try {
                    const res = await readLabThemePackFile(f, draft);
                    setDraft(res.profile);
                    setQuery(res.profile.universityZh || "");
                    setImportedFonts(res.fonts);
                    setImportedPaletteId(res.paletteId);
                    setPackNotice(`已载入「${res.packName}」，点保存生效`);
                    setErrorMsg(null);
                  } catch (ex) {
                    setErrorMsg(ex instanceof Error ? ex.message : String(ex));
                  }
                }}
              />
              {packNotice && (
                <span style={{ fontSize: 11, color: "var(--audit-sage)", fontWeight: 600 }}>
                  {packNotice}
                </span>
              )}
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <button type="button" className="studio-btn-ghost" onClick={onClose}>
                取消
              </button>
              <button
                type="submit"
                disabled={saving || busy || processing}
                className="studio-btn-dark"
                style={{ padding: "0 18px" }}
              >
                {saving ? "应用中…" : "保存并应用"}
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>,
    document.body,
  );
};
