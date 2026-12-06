import React, { useRef, useState } from "react";
import { ArrowUpRight, ChevronLeft, ChevronRight, FileText, MoveHorizontal, Sparkles } from "lucide-react";

export interface LandingSpecimenScene {
  id: string;
  name: string;
  caption: string;
  paletteLabel: string;
  accent: string;
  previewUrl: string;
  beforeTitle: string;
  beforeBadge: string;
  beforeLines: string[];
  afterTitle: string;
  afterKpiValue: string;
  afterKpiLabel: string;
  afterBullets: string[];
}

interface LandingBeforeAfterStageProps {
  scenes: LandingSpecimenScene[];
  activeIdx: number;
  onSelectIdx: (idx: number) => void;
  onZoomOpen: () => void;
}

/**
 * Pure-HTML/CSS miniature real-looking academic slide shown instantly at 0 ms
 * before (or if) the remote 1920x1080 PNG arrives, guaranteeing zero empty white frame.
 */
const StaticSlideSpecimenFallback: React.FC<{ scene: LandingSpecimenScene }> = ({ scene }) => {
  const accent = scene.accent || "#5B4E6E";
  return (
    <div
      style={{
        width: "100%",
        height: "100%",
        background: "#FFFFFF",
        display: "flex",
        flexDirection: "column",
        padding: "3.2% 4.2%",
        boxSizing: "border-box",
        userSelect: "none",
      }}
    >
      {/* Top nav strip */}
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", paddingBottom: "2%", borderBottom: `1.5px solid ${accent}28`, gap: 6 }}>
        <div style={{ display: "flex", gap: 5 }}>
          {["01 背景", "02 方法", "03 核心证据", "04 总结"].map((tb, i) => (
            <span
              key={tb}
              style={{
                fontSize: "clamp(7px, 0.72vw, 10px)",
                fontWeight: i === 2 ? 700 : 500,
                padding: "2px 7px",
                borderRadius: 99,
                background: i === 2 ? accent : "#F4F2EC",
                color: i === 2 ? "#FFFFFF" : "#64748B",
                whiteSpace: "nowrap",
              }}
            >
              {tb}
            </span>
          ))}
        </div>
        <span style={{ fontSize: "clamp(7px, 0.68vw, 9.5px)", color: "#94A3B8", fontWeight: 600 }}>
          {scene.name}
        </span>
      </div>

      {/* Action title + KPI */}
      <div style={{ display: "flex", alignItems: "flex-start", justifyContent: "space-between", gap: 12, marginTop: "3.2%", marginBottom: "3%" }}>
        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ fontSize: "clamp(10px, 1.15vw, 16px)", fontWeight: 700, color: "#1A2029", lineHeight: 1.32 }}>
            {scene.afterTitle}
          </div>
          <div style={{ fontSize: "clamp(7.5px, 0.72vw, 10px)", color: "#64748B", marginTop: 3 }}>
            {scene.caption}
          </div>
        </div>
        <div
          style={{
            padding: "4px 10px",
            borderRadius: 6,
            background: `${accent}12`,
            borderLeft: `2.5px solid ${accent}`,
            textAlign: "right",
            flexShrink: 0,
          }}
        >
          <div style={{ fontSize: "clamp(11px, 1.25vw, 18px)", fontWeight: 800, color: accent, lineHeight: 1.1 }}>
            {scene.afterKpiValue}
          </div>
          <div style={{ fontSize: "clamp(6.5px, 0.62vw, 8.5px)", color: "#64748B", marginTop: 1 }}>
            {scene.afterKpiLabel}
          </div>
        </div>
      </div>

      {/* Main 2-column content: Crisp SVG chart + 3 concise bullet cards */}
      <div style={{ flex: 1, minHeight: 0, display: "grid", gridTemplateColumns: "1.22fr 0.78fr", gap: "3.5%", alignItems: "stretch" }}>
        <div
          style={{
            background: "#FAFAF8",
            border: "1px solid #E6E3DA",
            borderRadius: 6,
            padding: "4% 5%",
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
          }}
        >
          <div style={{ display: "flex", justifyContent: "space-between", fontSize: "clamp(6.5px, 0.64vw, 9px)", color: "#64748B", fontWeight: 600 }}>
            <span>Benchmark Score (%)</span>
            <span style={{ color: accent }}>ANOVA p &lt; 0.001 ***</span>
          </div>
          <svg viewBox="0 0 280 120" style={{ width: "100%", flex: 1, minHeight: 0 }} aria-hidden="true">
            <line x1="28" y1="100" x2="266" y2="100" stroke="#334155" strokeWidth="1.2" />
            <line x1="28" y1="14" x2="28" y2="100" stroke="#334155" strokeWidth="1.2" />
            <line x1="28" y1="70" x2="266" y2="70" stroke="#E2E8F0" strokeWidth="0.7" strokeDasharray="3 3" />
            <line x1="28" y1="40" x2="266" y2="40" stroke="#E2E8F0" strokeWidth="0.7" strokeDasharray="3 3" />
            {[
              { x: 46, h: 42, lbl: "Ctrl", val: "76.4", col: "#CBD5E1", cld: "c" },
              { x: 102, h: 56, lbl: "Abl-1", val: "85.1", col: `${accent}66`, cld: "b" },
              { x: 158, h: 68, lbl: "Abl-2", val: "90.4", col: `${accent}AA`, cld: "ab" },
              { x: 214, h: 80, lbl: "Ours", val: "94.6", col: accent, cld: "a" },
            ].map((b) => (
              <g key={b.lbl}>
                <rect x={b.x} y={100 - b.h} width="32" height={b.h} rx="2" fill={b.col} />
                <line x1={b.x + 16} y1={100 - b.h - 6} x2={b.x + 16} y2={100 - b.h + 4} stroke="#1E293B" strokeWidth="1" />
                <text x={b.x + 16} y={100 - b.h - 9} textAnchor="middle" fontSize="8" fontWeight="700" fill={accent}>
                  {b.cld}
                </text>
                <text x={b.x + 16} y={113} textAnchor="middle" fontSize="8" fill="#475569">
                  {b.lbl}
                </text>
              </g>
            ))}
          </svg>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: "6%", justifyContent: "center" }}>
          {scene.afterBullets.slice(0, 3).map((b, bi) => (
            <div
              key={bi}
              style={{
                background: "#FAFAF8",
                border: "1px solid #E6E3DA",
                borderLeft: `2.5px solid ${bi === 0 ? accent : "#94A3B8"}`,
                borderRadius: 5,
                padding: "6% 8%",
              }}
            >
              <div style={{ fontSize: "clamp(6.5px, 0.62vw, 8.5px)", fontWeight: 700, color: accent, marginBottom: 2 }}>
                0{bi + 1} · 核心要点
              </div>
              <div style={{ fontSize: "clamp(7px, 0.68vw, 9.5px)", color: "#334155", lineHeight: 1.38 }}>
                {b}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Clean footer */}
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", paddingTop: "2%", borderTop: "1px solid #ECEAE3", fontSize: "clamp(6px, 0.58vw, 8px)", color: "#94A3B8", marginTop: "2%" }}>
        <span>Academic Studio v6.4 · 原生可编辑导出</span>
        <span>04 / 12</span>
      </div>
    </div>
  );
};

/**
 * Cluttered "Before" source material layer (messy Word draft notes + raw unsplit 2x2 screenshot)
 * contrasting sharply against the clean academic slide on the right.
 */
const BeforeSourceLayer: React.FC<{ scene: LandingSpecimenScene }> = ({ scene }) => (
  <div
    style={{
      width: "100%",
      height: "100%",
      background: "#F1EFEA",
      backgroundImage: "radial-gradient(#D9D5CA 0.7px, transparent 0.7px)",
      backgroundSize: "14px 14px",
      padding: "4.2% 4.6%",
      boxSizing: "border-box",
      display: "grid",
      gridTemplateColumns: "1.15fr 0.85fr",
      gap: "3.5%",
      alignItems: "stretch",
      userSelect: "none",
    }}
  >
    {/* Messy Word raw text dump card */}
    <div
      style={{
        background: "#FFFFFF",
        border: "1px solid #CFCBC2",
        boxShadow: "0 4px 14px rgba(15,23,42,0.08)",
        borderRadius: 4,
        padding: "5.5% 6%",
        display: "flex",
        flexDirection: "column",
        gap: "4.5%",
        overflow: "hidden",
      }}
    >
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", borderBottom: "1px dashed #D6D3CB", paddingBottom: 4 }}>
        <span style={{ display: "inline-flex", alignItems: "center", gap: 4, fontSize: "clamp(7.5px, 0.74vw, 10px)", fontWeight: 700, color: "#57534E" }}>
          <FileText size={11} /> {scene.beforeTitle}
        </span>
        <span style={{ fontSize: "clamp(6.5px, 0.6vw, 8.5px)", color: "#A16207", background: "#FEF9C3", padding: "1px 5px", borderRadius: 3 }}>
          未排版草稿
        </span>
      </div>

      {scene.beforeLines.map((ln, idx) => (
        <div
          key={idx}
          style={{
            fontSize: "clamp(7px, 0.69vw, 9.5px)",
            lineHeight: 1.5,
            color: idx === 1 ? "#7C2D12" : "#57534E",
            background: idx === 1 ? "#FEF3C7" : idx === 3 ? "#FEE2E2" : "transparent",
            padding: idx === 1 || idx === 3 ? "2px 4px" : 0,
            borderRadius: 2,
            textDecoration: idx === 3 ? "line-through" : "none",
            fontFamily: "var(--font-mono)",
          }}
        >
          {ln}
        </div>
      ))}

      <div style={{ marginTop: "auto", fontSize: "clamp(6.5px, 0.62vw, 8.5px)", color: "#78716C", borderTop: "1px dashed #E5E2DA", paddingTop: 4 }}>
        ※ TODO: 手动算显著性 p 值？表头没对齐、上下标 CO2 还没改、组图得自己截成 4 张...
      </div>
    </div>

    {/* Raw unsplit multi-panel figure + messy table */}
    <div style={{ display: "flex", flexDirection: "column", gap: "4.5%" }}>
      <div
        style={{
          flex: 1,
          background: "#E7E5DF",
          border: "1px dashed #A8A29E",
          borderRadius: 4,
          padding: "5%",
          display: "flex",
          flexDirection: "column",
          gap: 4,
          transform: "rotate(-0.8deg)",
        }}
      >
        <div style={{ fontSize: "clamp(6.5px, 0.62vw, 8.5px)", fontWeight: 700, color: "#57534E" }}>
          {scene.beforeBadge}
        </div>
        <div style={{ flex: 1, display: "grid", gridTemplateColumns: "1fr 1fr", gridTemplateRows: "1fr 1fr", gap: 3 }}>
          {["(a)", "(b)", "(c)", "(d)"].map((lbl) => (
            <div
              key={lbl}
              style={{
                background: "#D6D3CB",
                border: "1px solid #BDB8AD",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                fontSize: "clamp(7px, 0.65vw, 9px)",
                color: "#57534E",
                fontWeight: 700,
              }}
            >
              {lbl} 原图
            </div>
          ))}
        </div>
      </div>

      <div
        style={{
          background: "#FFFFFF",
          border: "1px solid #CFCBC2",
          borderRadius: 4,
          padding: "5%",
          fontSize: "clamp(6.5px, 0.6vw, 8.5px)",
          fontFamily: "var(--font-mono)",
          color: "#57534E",
          lineHeight: 1.45,
        }}
      >
        <div>raw_data_final_v3.xlsx</div>
        <div style={{ color: "#78716C" }}>Base: 81.2 | Abl: 86.8 | New: 94.6</div>
        <div style={{ color: "#991B1B" }}>! 格式杂乱 · 带灰底竖线</div>
      </div>
    </div>
  </div>
);

export const LandingBeforeAfterStage: React.FC<LandingBeforeAfterStageProps> = ({
  scenes,
  activeIdx,
  onSelectIdx,
  onZoomOpen,
}) => {
  const [viewMode, setViewMode] = useState<"compare" | "after">("compare");
  const [splitPct, setSplitPct] = useState<number>(36);
  const [imgLoadedUrl, setImgLoadedUrl] = useState<string>("");
  const [imgFailedUrl, setImgFailedUrl] = useState<string>("");
  const stageRef = useRef<HTMLDivElement | null>(null);
  const draggingRef = useRef(false);

  const safeIdx = Math.max(0, Math.min(scenes.length - 1, activeIdx));
  const scene = scenes[safeIdx] || scenes[0];
  if (!scene) return null;

  const hasRemoteImg = Boolean(scene.previewUrl) && imgFailedUrl !== scene.previewUrl;
  const imgReady = hasRemoteImg && imgLoadedUrl === scene.previewUrl;

  const updateSplitFromClientX = (clientX: number) => {
    const el = stageRef.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    if (rect.width <= 0) return;
    const pct = ((clientX - rect.left) / rect.width) * 100;
    setSplitPct(Math.max(10, Math.min(88, Math.round(pct))));
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 10, minWidth: 0 }}>
      <div
        style={{
          background: "#FFFFFF",
          border: "1px solid var(--rule-hairline)",
          borderTop: `2.5px solid ${scene.accent}`,
          borderRadius: 12,
          padding: 11,
          boxShadow: "var(--shadow-md)",
          transition: "border-color 220ms ease",
        }}
      >
        {/* Top compact mode bar */}
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            gap: 8,
            padding: "0 2px 8px",
            fontSize: 11.5,
          }}
        >
          <div style={{ display: "inline-flex", alignItems: "center", gap: 6, color: "var(--ink-secondary)", minWidth: 0 }}>
            <Sparkles size={12} style={{ color: scene.accent, flexShrink: 0 }} />
            <span style={{ fontWeight: 600, color: "var(--ink-primary)", whiteSpace: "nowrap" }}>
              {viewMode === "compare" ? "杂乱笔记 / 组图 → 1 分钟直出汇报页" : "精选实景汇报页"}
            </span>
          </div>

          <div className="studio-pill-group" style={{ flexShrink: 0 }}>
            <button
              type="button"
              onClick={() => setViewMode("compare")}
              className={`studio-pill-btn ${viewMode === "compare" ? "active" : ""}`}
              style={{ height: 24, padding: "0 8px", fontSize: 11 }}
            >
              前后对比
            </button>
            <button
              type="button"
              onClick={() => setViewMode("after")}
              className={`studio-pill-btn ${viewMode === "after" ? "active" : ""}`}
              style={{ height: 24, padding: "0 8px", fontSize: 11 }}
            >
              实景大图
            </button>
          </div>
        </div>

        {/* 16:9 Interactive Before -> After Stage (NEVER blank!) */}
        <div
          ref={stageRef}
          onPointerDown={(e) => {
            if (viewMode !== "compare") return;
            draggingRef.current = true;
            e.currentTarget.setPointerCapture(e.pointerId);
            updateSplitFromClientX(e.clientX);
          }}
          onPointerMove={(e) => {
            if (viewMode !== "compare" || !draggingRef.current) return;
            updateSplitFromClientX(e.clientX);
          }}
          onPointerUp={(e) => {
            if (draggingRef.current) {
              draggingRef.current = false;
              try {
                e.currentTarget.releasePointerCapture(e.pointerId);
              } catch {
                // ignore
              }
            }
          }}
          onClick={() => {
            if (viewMode === "after" && imgReady) onZoomOpen();
          }}
          style={{
            position: "relative",
            width: "100%",
            aspectRatio: "16 / 9",
            background: "#FFFFFF",
            border: "1px solid #E5E2D9",
            borderRadius: 7,
            overflow: "hidden",
            cursor: viewMode === "compare" ? "ew-resize" : imgReady ? "zoom-in" : "default",
            touchAction: "none",
          }}
        >
          {/* Base AFTER layer: instant crisp fallback + real 1920x1080 PNG on top */}
          <div style={{ position: "absolute", inset: 0 }}>
            <StaticSlideSpecimenFallback scene={scene} />
            {hasRemoteImg && (
              <img
                src={scene.previewUrl}
                alt={scene.caption}
                onLoad={() => setImgLoadedUrl(scene.previewUrl)}
                onError={() => setImgFailedUrl(scene.previewUrl)}
                style={{
                  position: "absolute",
                  inset: 0,
                  width: "100%",
                  height: "100%",
                  objectFit: "contain",
                  background: "#FFFFFF",
                  display: "block",
                  opacity: imgReady ? 1 : 0,
                  transition: "opacity 220ms ease",
                }}
              />
            )}
          </div>

          {/* Clipped BEFORE layer in compare mode */}
          {viewMode === "compare" && (
            <>
              <div
                style={{
                  position: "absolute",
                  inset: 0,
                  clipPath: `inset(0 ${100 - splitPct}% 0 0)`,
                  WebkitClipPath: `inset(0 ${100 - splitPct}% 0 0)`,
                  pointerEvents: "none",
                }}
              >
                <BeforeSourceLayer scene={scene} />
              </div>

              {/* Corner Before / After tags */}
              <span
                style={{
                  position: "absolute",
                  top: 8,
                  left: 8,
                  fontSize: 10,
                  fontWeight: 700,
                  padding: "2px 7px",
                  borderRadius: 4,
                  background: "rgba(41, 37, 36, 0.78)",
                  color: "#FFFFFF",
                  pointerEvents: "none",
                  opacity: splitPct >= 18 ? 1 : 0,
                  transition: "opacity 140ms ease",
                }}
              >
                整理前 · 原稿/截图
              </span>
              <span
                style={{
                  position: "absolute",
                  top: 8,
                  right: 8,
                  fontSize: 10,
                  fontWeight: 700,
                  padding: "2px 7px",
                  borderRadius: 4,
                  background: scene.accent,
                  color: "#FFFFFF",
                  pointerEvents: "none",
                  opacity: splitPct <= 78 ? 1 : 0,
                  transition: "opacity 140ms ease",
                  boxShadow: "0 2px 6px rgba(15,23,42,0.18)",
                }}
              >
                生成后 · 原生可编辑
              </span>

              {/* Draggable Divider Line + Handle */}
              <div
                style={{
                  position: "absolute",
                  top: 0,
                  bottom: 0,
                  left: `${splitPct}%`,
                  width: 2,
                  background: scene.accent,
                  transform: "translateX(-1px)",
                  pointerEvents: "none",
                  boxShadow: "0 0 8px rgba(15, 23, 42, 0.25)",
                }}
              >
                <div
                  style={{
                    position: "absolute",
                    top: "50%",
                    left: "50%",
                    transform: "translate(-50%, -50%)",
                    width: 28,
                    height: 28,
                    borderRadius: 99,
                    background: "#FFFFFF",
                    border: `2px solid ${scene.accent}`,
                    color: scene.accent,
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    boxShadow: "0 3px 10px rgba(15, 23, 42, 0.22)",
                  }}
                >
                  <MoveHorizontal size={13} />
                </div>
              </div>
            </>
          )}
        </div>

        {/* Bottom Caption + Quiet Pager (replaces mandatory discipline selection row) */}
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            padding: "9px 2px 1px",
            fontSize: 11.5,
            color: "var(--ink-muted)",
            gap: 10,
          }}
        >
          <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", flex: 1 }}>
            <strong style={{ color: "var(--ink-primary)", fontWeight: 600 }}>{scene.name}</strong>
            {" · "}
            {scene.paletteLabel}
          </span>

          <div style={{ display: "inline-flex", alignItems: "center", gap: 8, flexShrink: 0 }}>
            {viewMode === "compare" && (
              <span style={{ fontSize: 10.5, color: "var(--ink-muted)" }}>拖动对比</span>
            )}
            <div style={{ display: "inline-flex", alignItems: "center", gap: 3 }}>
              <button
                type="button"
                aria-label="上一个示例"
                onClick={() => onSelectIdx((safeIdx - 1 + scenes.length) % scenes.length)}
                style={{
                  width: 22,
                  height: 22,
                  borderRadius: 6,
                  border: "1px solid var(--rule-hairline)",
                  background: "#FFFFFF",
                  color: "var(--ink-secondary)",
                  display: "inline-flex",
                  alignItems: "center",
                  justifyContent: "center",
                  cursor: "pointer",
                  padding: 0,
                }}
              >
                <ChevronLeft size={12} />
              </button>
              <span className="font-mono" style={{ fontSize: 10.5, padding: "0 3px", color: "var(--ink-secondary)" }}>
                {safeIdx + 1}/{scenes.length}
              </span>
              <button
                type="button"
                aria-label="下一个示例"
                onClick={() => onSelectIdx((safeIdx + 1) % scenes.length)}
                style={{
                  width: 22,
                  height: 22,
                  borderRadius: 6,
                  border: "1px solid var(--rule-hairline)",
                  background: "#FFFFFF",
                  color: "var(--ink-secondary)",
                  display: "inline-flex",
                  alignItems: "center",
                  justifyContent: "center",
                  cursor: "pointer",
                  padding: 0,
                }}
              >
                <ChevronRight size={12} />
              </button>
            </div>
            {imgReady && (
              <button
                type="button"
                onClick={onZoomOpen}
                style={{
                  border: "none",
                  background: "transparent",
                  color: scene.accent,
                  fontSize: 11.5,
                  fontWeight: 600,
                  cursor: "pointer",
                  padding: 0,
                  display: "inline-flex",
                  alignItems: "center",
                  gap: 2,
                }}
              >
                <span>放大</span>
                <ArrowUpRight size={12} />
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
