import React, { useEffect, useState } from "react";
import { Check, Sparkles, X } from "lucide-react";
import {
  buildCustomHexRamp,
  MORANDI_EDITORIAL_PRESETS,
  parsePaletteIdMeta,
  resolvePaletteAccent,
} from "../types/deckSpec";
import type { PaletteInfo } from "../types/deckSpec";

interface PaletteSelectorProps {
  open: boolean;
  palettes: PaletteInfo[];
  activePaletteId: string;
  recommendedPaletteId?: string;
  busy: boolean;
  onClose: () => void;
  onApplyPalette: (paletteId: string) => Promise<void>;
}

export const PaletteSelector: React.FC<PaletteSelectorProps> = ({
  open,
  palettes,
  activePaletteId,
  recommendedPaletteId,
  busy,
  onClose,
  onApplyPalette,
}) => {
  const [customPrimary, setCustomPrimary] = useState<string>("#2E475D");
  const [primaryInput, setPrimaryInput] = useState<string>("#2E475D");
  const [customAlert, setCustomAlert] = useState<string>("#7D96A8");
  const [alertInput, setAlertInput] = useState<string>("#7D96A8");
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
    }
  }, [activePaletteId]);

  if (!open) return null;

  const activeMeta = parsePaletteIdMeta(activePaletteId);
  const isCustomActive = Boolean(activeMeta.customPrimary);
  const customRamp = buildCustomHexRamp(customPrimary, customAlert);
  const topBorderColor = resolvePaletteAccent(activePaletteId, palettes);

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
    <div className="studio-modal-backdrop" onClick={onClose}>
      <div
        className="studio-modal-shell editorial-fade-in"
        style={{ maxWidth: 1000, maxHeight: "89vh", borderTop: `3px solid ${topBorderColor}` }}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="studio-modal-header">
          <div>
            <div style={{ fontSize: 15, fontWeight: 700, color: "var(--ink-primary)", letterSpacing: "-0.01em" }}>
              学术色彩工坊 · 低饱和莫兰迪高定 & 15 套顶刊配色
            </div>
            <div style={{ fontSize: 11.5, color: "var(--ink-muted)", marginTop: 2 }}>
              优先选用低饱和莫兰迪色系呈现克制高级感；亦可自由切换期刊配色或自定义双色 HEX
            </div>
          </div>
          <button type="button" onClick={onClose} className="studio-icon-btn" title="关闭">
            <X size={16} />
          </button>
        </div>

        <div
          style={{
            flex: 1,
            overflowY: "auto",
            background: "var(--paper-bg)",
            padding: 20,
            display: "flex",
            flexDirection: "column",
            gap: 18,
          }}
        >
          {/* Featured Section: 5 Curated Low-Saturation Morandi Editorial Palettes */}
          <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 8 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <span className="kicker" style={{ color: "var(--morandi-slate)" }}>
                  MORANDI EDITORIAL · 推荐首选
                </span>
                <span style={{ fontSize: 11.5, color: "var(--ink-muted)" }}>
                  5 套低饱和度高定学术灰调（全学科通用）
                </span>
              </div>
            </div>

            <div
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(auto-fill, minmax(175px, 1fr))",
                gap: 10,
              }}
            >
              {MORANDI_EDITORIAL_PRESETS.map((mp) => {
                const isSelected = activePaletteId.toLowerCase() === mp.id.toLowerCase();
                return (
                  <button
                    key={mp.id}
                    type="button"
                    disabled={busy}
                    onClick={() => onApplyPalette(mp.id)}
                    className={`studio-card ${isSelected ? "active" : ""}`}
                    style={{
                      padding: "13px 14px",
                      textAlign: "left",
                      cursor: busy ? "wait" : "pointer",
                      display: "flex",
                      flexDirection: "column",
                      gap: 9,
                      borderColor: isSelected ? mp.primary : undefined,
                      boxShadow: isSelected ? `0 0 0 1px ${mp.primary}, var(--shadow-sm)` : undefined,
                    }}
                  >
                    {/* 5-band continuous Morandi color bar */}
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

                    <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 6 }}>
                      <span style={{ fontSize: 13, fontWeight: 700, color: "var(--ink-primary)" }}>
                        {mp.shortName}
                      </span>
                      {isSelected ? (
                        <span
                          style={{
                            width: 18,
                            height: 18,
                            borderRadius: 99,
                            background: mp.primary,
                            color: "#FFFFFF",
                            display: "inline-flex",
                            alignItems: "center",
                            justifyContent: "center",
                          }}
                        >
                          <Check size={11} />
                        </span>
                      ) : (
                        <span className="font-mono" style={{ fontSize: 10, color: "var(--ink-muted)" }}>
                          {mp.primary}
                        </span>
                      )}
                    </div>

                    <div style={{ fontSize: 11, color: "var(--ink-muted)", lineHeight: 1.4 }}>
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
                style={{ backgroundColor: customRamp[0] }}
              >
                <Sparkles size={13} />
                {busy ? "重绘中..." : isCustomActive ? "更新双色搭配" : "应用双色搭配"}
              </button>
            </div>
          </div>

          {/* Filter Bar for 15 Classic & Scientific Journal Palettes */}
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 8 }}>
            <div className="studio-pill-group">
              {[
                { id: "classic", label: `顶刊经典 (${palettes.filter((p) => !p.id.startsWith("sci_") && p.id !== "custom_user").length})` },
                { id: "sci", label: `科研专题 (${palettes.filter((p) => p.id.startsWith("sci_")).length || 5})` },
                { id: "all", label: `全部期刊色 (${palettes.length})` },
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
              点击卡片直接应用，或点击任意圆点设为主色调
            </span>
          </div>

          {/* 15 Unified Palettes Grid */}
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fill, minmax(276px, 1fr))",
              gap: 12,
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
                    onClick={() => !busy && onApplyPalette(pal.id)}
                    className={`studio-card ${isSelected ? "active" : ""}`}
                    style={{ padding: 14, cursor: busy ? "wait" : "pointer" }}
                  >
                    <div style={{ display: "flex", alignItems: "flex-start", justifyContent: "space-between", gap: 8 }}>
                      <div style={{ minWidth: 0 }}>
                        <div style={{ fontSize: 12.5, fontWeight: 700, color: "var(--ink-primary)", display: "flex", alignItems: "center", gap: 6 }}>
                          <span style={{ width: 9, height: 9, borderRadius: 99, backgroundColor: cardPrimaryHex, flexShrink: 0 }} />
                          <span style={{ whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>{pal.name}</span>
                        </div>
                        <div style={{ fontSize: 11, color: "var(--ink-muted)", marginTop: 3, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                          {pal.description || pal.category}
                        </div>
                      </div>
                      <div style={{ display: "flex", alignItems: "center", gap: 4, flexShrink: 0 }}>
                        {isRec && (
                          <span style={{ padding: "2px 6px", borderRadius: 5, background: "#F4EFE6", border: "1px solid #DFD4C0", color: "#6E5A3E", fontSize: 10, fontWeight: 600 }}>
                            期刊经典
                          </span>
                        )}
                        {isSelected && (
                          <span style={{ width: 18, height: 18, borderRadius: 99, background: "var(--ink-primary)", color: "#FFFFFF", display: "flex", alignItems: "center", justifyContent: "center" }}>
                            <Check size={11} />
                          </span>
                        )}
                      </div>
                    </div>

                    {/* Interactive 5-swatch primary selector */}
                    <div style={{ marginTop: 12, paddingTop: 10, borderTop: "1px solid var(--surface-tint)", display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8 }}>
                      <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
                        {fiveSwatches.map((hx, idx) => {
                          const isPrimaryDot = isSelected && activeSwatchIdx === idx;
                          return (
                            <button
                              key={`${pal.id}_${idx}`}
                              type="button"
                              disabled={busy}
                              title={`点击设 ${hx} 为主色（其余 4 色自动为点缀/辅色）`}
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
                      <span className="font-mono" style={{ fontSize: 10, color: "var(--ink-muted)" }}>
                        {isSelected && activeSwatchIdx > 0 ? `主色#${activeSwatchIdx + 1}` : cardPrimaryHex}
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
