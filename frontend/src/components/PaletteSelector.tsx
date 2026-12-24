import React, { useEffect, useState } from "react";
import { Check, Sparkles, X } from "lucide-react";
import {
  buildCustomHexRamp,
  MORANDI_EDITORIAL_PRESETS,
  parsePaletteIdMeta,
} from "../types/deckSpec";
import type { PaletteInfo } from "../types/deckSpec";

const FEATURED_NPG_AND_THEME_PRESETS = [
  {
    id: "custom_3C5488_E64B35",
    shortName: "NPG 经典",
    primary: "#3C5488",
    swatches: ["#3C5488", "#E64B35", "#00A087", "#4DBBD5", "#F39B7F"],
    desc: "Nature 出版集团经典通透数据色",
  },
  ...MORANDI_EDITORIAL_PRESETS.slice(0, 4),
];

interface PaletteSelectorProps {
  open: boolean;
  palettes: PaletteInfo[];
  activePaletteId: string;
  recommendedPaletteId?: string;
  busy: boolean;
  pendingPaletteId?: string | null;
  errorMessage?: string | null;
  onClose: () => void;
  onApplyPalette: (paletteId: string) => Promise<void>;
}

export const PaletteSelector: React.FC<PaletteSelectorProps> = ({
  open,
  palettes,
  activePaletteId,
  recommendedPaletteId,
  busy,
  pendingPaletteId = null,
  errorMessage = null,
  onClose,
  onApplyPalette,
}) => {
  const [customPrimary, setCustomPrimary] = useState<string>("#3C5488");
  const [primaryInput, setPrimaryInput] = useState<string>("#3C5488");
  const [customAlert, setCustomAlert] = useState<string>("#E64B35");
  const [alertInput, setAlertInput] = useState<string>("#E64B35");
  const [catFilter, setCatFilter] = useState<string>("classic");

  useEffect(() => {
    const meta = parsePaletteIdMeta(activePaletteId);
    if (meta.customPrimary) {
      setCustomPrimary(meta.customPrimary);
      setPrimaryInput(meta.customPrimary);
      if (meta.customAlert) {
        setCustomAlert(meta.customAlert);
        setAlertInput(meta.customAlert);
      }
      return;
    }
    const found = palettes.find((p) => p.id === meta.baseId);
    if (found) {
      const series = found.series?.length ? found.series : [found.tokens.s1, found.tokens.s2];
      const pHex = (series[meta.primaryIdx] || found.tokens.s1 || "#3C5488").toUpperCase();
      const aHex = (found.tokens.alert || series[1] || found.tokens.s2 || "#E64B35").toUpperCase();
      setCustomPrimary(pHex);
      setPrimaryInput(pHex);
      setCustomAlert(aHex);
      setAlertInput(aHex);
    }
  }, [activePaletteId, palettes]);

  if (!open) return null;

  const activeMeta = parsePaletteIdMeta(activePaletteId);
  const isCustomActive = Boolean(activeMeta.customPrimary);
  const customRamp = buildCustomHexRamp(customPrimary, customAlert);

  const handleHexInputChange = (val: string, setterHex: (v: string) => void, setterIn: (v: string) => void) => {
    setterIn(val);
    const cleaned = val.trim().replace(/^#/, "");
    if (/^[0-9A-Fa-f]{6}$/.test(cleaned)) {
      setterHex(`#${cleaned.toUpperCase()}`);
    }
  };

  const applyCustom = () => {
    if (busy) return;
    const p = customPrimary.replace(/^#/, "").toUpperCase();
    const a = customAlert.replace(/^#/, "").toUpperCase();
    onApplyPalette(`custom_${p}_${a}`);
  };

  return (
    <div className="studio-modal-backdrop" style={{ zIndex: 90 }} onClick={onClose}>
      <div
        className="studio-modal-shell"
        style={{ maxWidth: 1020, maxHeight: "89vh", background: "#FFFFFF", isolation: "isolate", border: "1px solid #E5E7EB" }}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="studio-modal-header">
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <span style={{ fontSize: 15, fontWeight: 600, color: "#111827", letterSpacing: "-0.015em" }}>
              配色方案
            </span>
            {busy && (
              <span style={{ fontSize: 11.5, color: "#4B5563", fontWeight: 500 }}>
                正在同步幻灯片配色…
              </span>
            )}
          </div>
          <button type="button" onClick={onClose} className="studio-icon-btn" title="关闭">
            <X size={16} />
          </button>
        </div>

        {errorMessage && (
          <div style={{ padding: "8px 20px", background: "#FEF2F2", borderBottom: "1px solid #FECACA", color: "#B91C1C", fontSize: 12 }}>
            {errorMessage}
          </div>
        )}

        <div
          style={{
            flex: 1,
            overflowY: "auto",
            background: "var(--paper-bg)",
            padding: 20,
            display: "flex",
            flexDirection: "column",
            gap: 16,
          }}
        >
          {/* Featured Section: 5 Curated Low-Saturation Morandi Editorial Palettes */}
          <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 8 }}>
              <span className="kicker" style={{ color: "var(--morandi-slate)" }}>
                主题配色
              </span>
            </div>

            <div
              className="mobile-2col-grid"
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(5, minmax(0, 1fr))",
                gap: 10,
              }}
            >
              {FEATURED_NPG_AND_THEME_PRESETS.map((mp) => {
                const isSelected = activePaletteId.toLowerCase() === mp.id.toLowerCase();
                const isCardPending = busy && pendingPaletteId?.toLowerCase() === mp.id.toLowerCase();
                return (
                  <button
                    key={mp.id}
                    type="button"
                    disabled={busy}
                    onClick={() => {
                      setCustomPrimary(mp.primary.toUpperCase());
                      setPrimaryInput(mp.primary.toUpperCase());
                      if (mp.swatches[1]) {
                        setCustomAlert(mp.swatches[1].toUpperCase());
                        setAlertInput(mp.swatches[1].toUpperCase());
                      }
                      void onApplyPalette(mp.id);
                    }}
                    className={`studio-card ${isSelected ? "active" : ""}`}
                    style={{
                      padding: "13px 14px",
                      textAlign: "left",
                      cursor: busy ? "wait" : "pointer",
                      opacity: busy && !isCardPending ? 0.65 : 1,
                      display: "flex",
                      flexDirection: "column",
                      gap: 8,
                      borderColor: isSelected ? "#0F0F0F" : undefined,
                      boxShadow: isSelected ? "0 0 0 1px #0F0F0F, var(--shadow-sm)" : undefined,
                    }}
                  >
                    <div
                      style={{
                        display: "flex",
                        height: 22,
                        borderRadius: 6,
                        overflow: "hidden",
                        border: "1px solid rgba(26, 32, 41, 0.08)",
                      }}
                    >
                      {mp.swatches.map((hex, i) => (
                        <div key={`${mp.id}_${i}`} style={{ flex: i === 0 ? 1.5 : 1, background: hex }} title={hex} />
                      ))}
                    </div>

                    <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 6, minWidth: 0 }}>
                      <span style={{ fontSize: 13, fontWeight: 600, color: "#111827", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                        {mp.shortName}
                      </span>
                      <span style={{ display: "inline-flex", alignItems: "center", gap: 5, flexShrink: 0 }}>
                        <span className="font-mono" style={{ fontSize: 10, color: "#6B7280" }}>
                          {mp.primary}
                        </span>
                        {isSelected && (
                          <span
                            style={{
                              width: 16,
                              height: 16,
                              borderRadius: 99,
                              background: "#0F0F0F",
                              color: "#FFFFFF",
                              display: "inline-flex",
                              alignItems: "center",
                              justifyContent: "center",
                              flexShrink: 0,
                            }}
                          >
                            <Check size={10} />
                          </span>
                        )}
                      </span>
                    </div>

                    <div style={{ fontSize: 11, color: "#6B7280", lineHeight: 1.4 }}>
                      {mp.desc}
                    </div>
                  </button>
                );
              })}
            </div>
          </div>

          {/* Dual Custom Primary + Accent Strip */}
          <div
            className="studio-card"
            style={{
              padding: "12px 16px",
              display: "flex",
              flexWrap: "wrap",
              alignItems: "center",
              justifyContent: "space-between",
              gap: 12,
              background: "#FFFFFF",
            }}
          >
            <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: 16 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <span style={{ fontSize: 12, fontWeight: 600, color: "var(--ink-primary)" }}>自定义主色</span>
                <input
                  type="color"
                  value={customPrimary}
                  onChange={(e) => {
                    const v = e.target.value.toUpperCase();
                    setCustomPrimary(v);
                    setPrimaryInput(v);
                  }}
                  aria-label="选择自定义主色调"
                  style={{ width: 32, height: 28, padding: 1, border: "1px solid var(--rule-hairline)", borderRadius: 6, background: "#FFFFFF", cursor: "pointer" }}
                />
                <input
                  type="text"
                  value={primaryInput}
                  onChange={(e) => handleHexInputChange(e.target.value, setCustomPrimary, setPrimaryInput)}
                  maxLength={7}
                  className="font-mono"
                  style={{ width: 78, height: 28, padding: "0 8px", borderRadius: 6, border: "1px solid var(--rule-hairline)", fontSize: 12, color: "var(--ink-primary)" }}
                />
              </div>

              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <span style={{ fontSize: 12, fontWeight: 600, color: "var(--ink-primary)" }}>点缀辅色</span>
                <input
                  type="color"
                  value={customAlert}
                  onChange={(e) => {
                    const v = e.target.value.toUpperCase();
                    setCustomAlert(v);
                    setAlertInput(v);
                  }}
                  aria-label="选择自定义点缀色"
                  style={{ width: 32, height: 28, padding: 1, border: "1px solid var(--rule-hairline)", borderRadius: 6, background: "#FFFFFF", cursor: "pointer" }}
                />
                <input
                  type="text"
                  value={alertInput}
                  onChange={(e) => handleHexInputChange(e.target.value, setCustomAlert, setAlertInput)}
                  maxLength={7}
                  className="font-mono"
                  style={{ width: 78, height: 28, padding: "0 8px", borderRadius: 6, border: "1px solid var(--rule-hairline)", fontSize: 12, color: "var(--ink-primary)" }}
                />
              </div>
            </div>

            <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 5 }}>
                {customRamp.map((hx, i) => (
                  <span
                    key={`${hx}_${i}`}
                    style={{ width: 18, height: 18, borderRadius: 99, background: hx, border: "1.5px solid #FFFFFF", boxShadow: "0 1px 2px rgba(0,0,0,0.12)" }}
                    title={hx}
                  />
                ))}
              </div>
              <button
                type="button"
                disabled={busy}
                onClick={applyCustom}
                className="studio-btn-dark"
                style={{ padding: "0 14px", gap: 6 }}
              >
                <Sparkles size={13} />
                {busy && pendingPaletteId?.toLowerCase() === `custom_${customPrimary.replace(/^#/, "")}_${customAlert.replace(/^#/, "")}`.toLowerCase()
                  ? "应用中..."
                  : isCustomActive
                    ? "更新双色搭配"
                    : "应用双色搭配"}
              </button>
            </div>
          </div>

          {/* Filter Bar for 15 Classic & Scientific Journal Palettes */}
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 8 }}>
            <div className="studio-pill-group">
              {[
                { id: "classic", label: `顶刊经典 (${palettes.filter((p) => !p.id.startsWith("sci_") && p.id !== "custom_user").length})` },
                { id: "sci", label: `科研专题 (${palettes.filter((p) => p.id.startsWith("sci_")).length || 5})` },
                { id: "all", label: `全部 (${palettes.length})` },
              ].map((cf) => (
                <button
                  key={cf.id}
                  type="button"
                  onClick={() => setCatFilter(cf.id)}
                  className={`studio-pill-btn ${catFilter === cf.id ? "active" : ""}`}
                >
                  {cf.label}
                </button>
              ))}
            </div>
            <span style={{ fontSize: 11, color: "var(--ink-muted)" }}>
              点击卡片应用，点圆点切换主色
            </span>
          </div>

          {/* 15 Unified Palettes Grid — Balanced 5-Column Layout (10 classic = 2x5, 5 sci = 1x5, 15 all = 3x5) */}
          <div
            className="mobile-2col-grid"
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(5, minmax(0, 1fr))",
              gap: 10,
            }}
          >
            {[...palettes]
              .filter((p) => {
                if (catFilter === "classic") return !p.id.startsWith("sci_");
                if (catFilter === "sci") return p.id.startsWith("sci_");
                return true;
              })
              .sort((a, b) => Number(b.id === recommendedPaletteId) - Number(a.id === recommendedPaletteId))
              .map((pal) => {
                const isSelected = activeMeta.baseId === pal.id && !isCustomActive;
                const activeSwatchIdx = isSelected ? activeMeta.primaryIdx : 0;
                const isRec = pal.id === recommendedPaletteId;
                const fiveSwatches = (
                  pal.series?.length ? pal.series : [pal.tokens.s1, pal.tokens.s2, pal.tokens.s3, pal.tokens.s4, pal.tokens.s5]
                ).slice(0, 5);
                const cardPrimaryHex = fiveSwatches[activeSwatchIdx] || pal.tokens.s1;

                return (
                  <div
                    key={pal.id}
                    onClick={() => {
                      if (busy) return;
                      const pHex = cardPrimaryHex.toUpperCase();
                      const aHex = (pal.tokens.alert || fiveSwatches[1] || pHex).toUpperCase();
                      setCustomPrimary(pHex);
                      setPrimaryInput(pHex);
                      setCustomAlert(aHex);
                      setAlertInput(aHex);
                      void onApplyPalette(pal.id);
                    }}
                    className={`studio-card ${isSelected ? "active" : ""}`}
                    style={{
                      padding: "11px 12px",
                      cursor: busy ? "wait" : "pointer",
                      opacity: busy && pendingPaletteId !== pal.id ? 0.65 : 1,
                    }}
                  >
                    <div style={{ display: "flex", alignItems: "flex-start", justifyContent: "space-between", gap: 6 }}>
                      <div style={{ minWidth: 0 }}>
                        <div style={{ fontSize: 12, fontWeight: 700, color: "var(--ink-primary)", display: "flex", alignItems: "center", gap: 5 }}>
                          <span style={{ width: 8, height: 8, borderRadius: 99, backgroundColor: cardPrimaryHex, flexShrink: 0 }} />
                          <span style={{ whiteSpace: "nowrap" }}>{pal.name}</span>
                        </div>
                        <div style={{ fontSize: 10.5, color: "var(--ink-muted)", marginTop: 3, whiteSpace: "nowrap" }}>
                          {pal.description || pal.category}
                        </div>
                      </div>
                      <div style={{ display: "flex", alignItems: "center", gap: 4, flexShrink: 0 }}>
                        {isRec && !isSelected && (
                          <span style={{ padding: "1px 5px", borderRadius: 4, background: "#F4EFE6", border: "1px solid #DFD4C0", color: "#6E5A3E", fontSize: 9.5, fontWeight: 600 }}>
                            经典
                          </span>
                        )}
                        {isSelected && (
                          <span style={{ width: 17, height: 17, borderRadius: 99, background: "var(--ink-primary)", color: "#FFFFFF", display: "flex", alignItems: "center", justifyContent: "center" }}>
                            <Check size={10} />
                          </span>
                        )}
                      </div>
                    </div>

                    {/* Interactive 5-swatch primary selector */}
                    <div style={{ marginTop: 10, paddingTop: 8, borderTop: "1px solid var(--surface-tint)", display: "flex", alignItems: "center", justifyContent: "space-between", gap: 4 }}>
                      <div style={{ display: "flex", alignItems: "center", gap: 5 }}>
                        {fiveSwatches.map((hx, idx) => {
                          const isPrimaryDot = isSelected && activeSwatchIdx === idx;
                          return (
                            <button
                              key={`${pal.id}_${idx}`}
                              type="button"
                              disabled={busy}
                              title={`设 ${hx} 为主色`}
                              onClick={(e) => {
                                e.stopPropagation();
                                if (busy) return;
                                onApplyPalette(idx === 0 ? pal.id : `${pal.id}__p${idx}`);
                              }}
                              className={`swatch-dot-btn ${isPrimaryDot ? "is-primary" : ""}`}
                              style={{ backgroundColor: hx }}
                            />
                          );
                        })}
                      </div>
                      <span className="font-mono" style={{ fontSize: 9.5, color: "#6B7280", flexShrink: 0 }}>
                        {cardPrimaryHex}
                      </span>
                    </div>
                  </div>
                );
              })}
          </div>
        </div>
      </div>
    </div>
  );
};
