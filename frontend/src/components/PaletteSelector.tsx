import React, { useEffect, useState } from "react";
import { Check, Sparkles, X } from "lucide-react";
import {
  buildCustomHexRamp,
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
  const [customPrimary, setCustomPrimary] = useState<string>("#1B5E7A");
  const [primaryInput, setPrimaryInput] = useState<string>("#1B5E7A");
  const [customAlert, setCustomAlert] = useState<string>("#D95F02");
  const [alertInput, setAlertInput] = useState<string>("#D95F02");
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
        style={{ maxWidth: 980, maxHeight: "88vh", borderTop: `3px solid ${topBorderColor}` }}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="studio-modal-header">
          <div>
            <div style={{ fontSize: 14, fontWeight: 700, color: "#0F172A" }}>
              5 色学术配色方案 · 主色调 + 点缀色自由切换
            </div>
            <div style={{ fontSize: 11, color: "#64748B", marginTop: 1 }}>
              每套配色含 5 个协调学术色：点击卡片直接应用，或点击卡片内任意色点将其设为主色调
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
            background: "#F8FAFC",
            padding: 18,
            display: "flex",
            flexDirection: "column",
            gap: 14,
          }}
        >
          {/* Dual Custom Primary + Accent Strip */}
          <div
            className={`studio-card ${isCustomActive ? "active" : ""}`}
            style={{
              padding: "12px 16px",
              display: "flex",
              flexWrap: "wrap",
              alignItems: "center",
              justifyContent: "space-between",
              gap: 12,
            }}
          >
            <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: 16 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <span style={{ fontSize: 12, fontWeight: 700, color: "#1E293B" }}>主色调 Primary</span>
                <input
                  type="color"
                  value={customPrimary}
                  onChange={(e) => {
                    const v = e.target.value.toUpperCase();
                    setCustomPrimary(v);
                    setPrimaryInput(v);
                  }}
                  aria-label="选择自定义主色调"
                  style={{ width: 32, height: 28, padding: 1, border: "1px solid #CBD5E1", borderRadius: 6, background: "#FFFFFF", cursor: "pointer" }}
                />
                <input
                  type="text"
                  value={primaryInput}
                  onChange={(e) => handleHexInputChange(e.target.value, setCustomPrimary, setPrimaryInput)}
                  maxLength={7}
                  className="font-mono"
                  style={{ width: 78, height: 28, padding: "0 8px", borderRadius: 6, border: "1px solid #CBD5E1", fontSize: 12 }}
                />
              </div>

              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <span style={{ fontSize: 12, fontWeight: 700, color: "#1E293B" }}>点缀色 Accent</span>
                <input
                  type="color"
                  value={customAlert}
                  onChange={(e) => {
                    const v = e.target.value.toUpperCase();
                    setCustomAlert(v);
                    setAlertInput(v);
                  }}
                  aria-label="选择自定义点缀色"
                  style={{ width: 32, height: 28, padding: 1, border: "1px solid #CBD5E1", borderRadius: 6, background: "#FFFFFF", cursor: "pointer" }}
                />
                <input
                  type="text"
                  value={alertInput}
                  onChange={(e) => handleHexInputChange(e.target.value, setCustomAlert, setAlertInput)}
                  maxLength={7}
                  className="font-mono"
                  style={{ width: 78, height: 28, padding: "0 8px", borderRadius: 6, border: "1px solid #CBD5E1", fontSize: 12 }}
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

          {/* Filter Bar */}
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 8 }}>
            <div className="studio-pill-group">
              {[
                { id: "classic", label: `顶刊经典 (${palettes.filter((p) => !p.id.startsWith("sci_") && p.id !== "custom_user").length})` },
                { id: "sci", label: `科研专题 (${palettes.filter((p) => p.id.startsWith("sci_")).length || 5})` },
                { id: "all", label: `全部方案 (${palettes.length})` },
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
            <span style={{ fontSize: 11, color: "#64748B" }}>
              小圆点代表全套 5 色，点击任意色点可设其为主色调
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
                        <div style={{ fontSize: 12.5, fontWeight: 700, color: "#0F172A", display: "flex", alignItems: "center", gap: 6 }}>
                          <span style={{ width: 9, height: 9, borderRadius: 99, backgroundColor: cardPrimaryHex, flexShrink: 0 }} />
                          <span style={{ whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>{pal.name}</span>
                        </div>
                        <div style={{ fontSize: 11, color: "#64748B", marginTop: 3, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                          {pal.description || pal.category}
                        </div>
                      </div>
                      <div style={{ display: "flex", alignItems: "center", gap: 4, flexShrink: 0 }}>
                        {isRec && (
                          <span style={{ padding: "2px 6px", borderRadius: 5, background: "#FEF3C7", border: "1px solid #FDE68A", color: "#B45309", fontSize: 10, fontWeight: 600 }}>
                            学科推荐
                          </span>
                        )}
                        {isSelected && (
                          <span style={{ width: 18, height: 18, borderRadius: 99, background: "#0F172A", color: "#FFFFFF", display: "flex", alignItems: "center", justifyContent: "center" }}>
                            <Check size={11} />
                          </span>
                        )}
                      </div>
                    </div>

                    {/* Interactive 5-swatch primary selector */}
                    <div style={{ marginTop: 12, paddingTop: 10, borderTop: "1px solid #F1F5F9", display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8 }}>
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
                      <span className="font-mono" style={{ fontSize: 10, color: "#94A3B8" }}>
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
