import React, { useEffect, useState } from "react";
import { ArrowRight, FileText, Sparkles } from "lucide-react";
import { getLabTimeGreeting } from "../utils/researchCompanion";

export type WorkspaceMode = "home" | "ppt" | "splitter" | "plotting";

interface PortalHomeViewProps {
  onEnterWorkspace: (mode: Exclude<WorkspaceMode, "home">) => void;
  onBrowseTemplates: () => void;
  onOpenCompanion?: (tab?: "fortune" | "review" | "wx") => void;
  savedDraftTitle?: string | null;
  onResumeDraft?: () => void;
}

interface PortalStageSpec {
  id: Exclude<WorkspaceMode, "home">;
  num: string;
  headlineTop: string;
  headlineBottom: string;
  subtitle: string;
  primaryCta: string;
  secondaryCta: string;
  dockTitle: string;
  dockSub: string;
  dockThumb: string;
}

const PORTAL_STAGES: PortalStageSpec[] = [
  {
    id: "ppt",
    num: "01",
    headlineTop: "科研文稿直出",
    headlineBottom: "可编辑高定 PPT",
    subtitle: "导入 Word / PDF / 大纲，10 套 V9.0 模板一键生成原生 .pptx",
    primaryCta: "进入 PPT 工作台",
    secondaryCta: "细看 10 套模板",
    dockTitle: "PPT 制作",
    dockSub: "Word / PDF · 10 套高定模板",
    dockThumb: "/showcase/pack09_cover.jpg",
  },
  {
    id: "splitter",
    num: "02",
    headlineTop: "论文组合图",
    headlineBottom: "智能拆解与洗图",
    subtitle: "自动拆分子图 (a)–(d)、白底去灰噪、暗底荧光增强严保比例尺",
    primaryCta: "进入洗图拆图台",
    secondaryCta: "查看拆图示例",
    dockTitle: "洗图拆图",
    dockSub: "子图切分 · 暗底荧光洗图",
    dockThumb: "/showcase/comp_2x2.jpg",
  },
  {
    id: "plotting",
    num: "03",
    headlineTop: "出版级统计图",
    headlineBottom: "与机制图绘制",
    subtitle: "24 种 OriginPro 统计图 + 显著性标注，支持 ChemDraw 与 3D 机制图",
    primaryCta: "进入科研绘图台",
    secondaryCta: "查看机制图样式",
    dockTitle: "科研绘图",
    dockSub: "24 种统计图 · 机制图",
    dockThumb: "/showcase/mech_synapse.jpg",
  },
];

export const PortalHomeView: React.FC<PortalHomeViewProps> = ({
  onEnterWorkspace,
  onBrowseTemplates,
  onOpenCompanion,
  savedDraftTitle,
  onResumeDraft,
}) => {
  const [stageIdx, setStageIdx] = useState(0);
  const [paused, setPaused] = useState(false);
  const labGreet = getLabTimeGreeting();

  useEffect(() => {
    if (paused) return;
    const id = window.setInterval(() => {
      setStageIdx((prev) => (prev + 1) % PORTAL_STAGES.length);
    }, 5200);
    return () => window.clearInterval(id);
  }, [paused, stageIdx]);

  const activeStage = PORTAL_STAGES[stageIdx] || PORTAL_STAGES[0];

  return (
    <>
      {/* Dedicated Mobile Editorial Home (Porcelain + Obsidian + Real Artwork) */}
      <main className="portal-mobile-view">
        {/* Obsidian Silk & Champagne Gold Daily Companion Card */}
        <button
          type="button"
          onClick={() => onOpenCompanion?.("fortune")}
          style={{
            width: "100%",
            textAlign: "left",
            borderRadius: 22,
            padding: "18px 18px",
            background: "linear-gradient(148deg, #0D1424 0%, #1B263B 62%, #243248 100%)",
            border: "1px solid rgba(253, 230, 138, 0.24)",
            boxShadow: "0 16px 36px -14px rgba(15, 23, 42, 0.34)",
            color: "#FFFFFF",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            gap: 12,
            cursor: "pointer",
          }}
        >
          <div style={{ minWidth: 0, display: "flex", flexDirection: "column", gap: 6 }}>
            <span
              style={{
                display: "inline-flex",
                alignItems: "center",
                gap: 5,
                alignSelf: "flex-start",
                padding: "3px 10px",
                borderRadius: 999,
                background: "rgba(253, 230, 138, 0.14)",
                border: "1px solid rgba(253, 230, 138, 0.34)",
                color: "#FDE68A",
                fontSize: 11,
                fontWeight: 600,
              }}
            >
              <Sparkles size={11} />
              <span>今日科研签</span>
            </span>
            <div style={{ fontSize: 19, fontWeight: 700, letterSpacing: "-0.02em", color: "#FFFFFF" }}>
              {labGreet.greeting}
            </div>
            <div style={{ fontSize: 12, color: "rgba(255, 255, 255, 0.72)", lineHeight: 1.4 }}>
              排版、拆图与统计绘图交给工具
            </div>
          </div>
          <span
            style={{
              width: 34,
              height: 34,
              borderRadius: 999,
              background: "rgba(255, 255, 255, 0.10)",
              border: "1px solid rgba(255, 255, 255, 0.16)",
              display: "inline-flex",
              alignItems: "center",
              justifyContent: "center",
              flexShrink: 0,
              color: "#FDE68A",
            }}
          >
            <ArrowRight size={15} />
          </span>
        </button>

        {/* Resume Draft Pill */}
        {savedDraftTitle && onResumeDraft && (
          <button
            type="button"
            onClick={onResumeDraft}
            style={{
              width: "100%",
              padding: "11px 14px",
              borderRadius: 14,
              border: "1px solid rgba(15, 23, 42, 0.08)",
              background: "#FFFFFF",
              boxShadow: "0 4px 16px -8px rgba(15, 23, 42, 0.08)",
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              gap: 10,
              cursor: "pointer",
            }}
          >
            <span style={{ display: "inline-flex", alignItems: "center", gap: 8, minWidth: 0 }}>
              <FileText size={14} style={{ color: "#0F172A", flexShrink: 0 }} />
              <span style={{ fontSize: 12.5, fontWeight: 600, color: "#0F172A", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                继续草稿：{savedDraftTitle}
              </span>
            </span>
            <span style={{ fontSize: 12, fontWeight: 700, color: "#0F172A", flexShrink: 0 }}>打开 →</span>
          </button>
        )}

        {/* Hero Feature Card: PPT Studio */}
        <button
          type="button"
          onClick={() => onEnterWorkspace("ppt")}
          style={{
            width: "100%",
            textAlign: "left",
            padding: 0,
            borderRadius: 22,
            overflow: "hidden",
            background: "#FFFFFF",
            border: "1px solid rgba(15, 23, 42, 0.06)",
            boxShadow: "0 12px 32px -14px rgba(15, 23, 42, 0.14)",
            cursor: "pointer",
          }}
        >
          <div style={{ position: "relative", width: "100%", aspectRatio: "16 / 9", background: "#EEF1F6", overflow: "hidden" }}>
            <img
              src="/showcase/pack09_cover.jpg"
              alt="10 套 V9.0 学术 PPT 模板"
              style={{ width: "100%", height: "100%", objectFit: "cover", display: "block" }}
            />
            <div
              style={{
                position: "absolute",
                inset: 0,
                background: "linear-gradient(180deg, transparent 52%, rgba(15, 23, 42, 0.42) 100%)",
              }}
            />
            <span
              style={{
                position: "absolute",
                left: 12,
                bottom: 10,
                padding: "4px 10px",
                borderRadius: 999,
                background: "rgba(255, 255, 255, 0.88)",
                backdropFilter: "blur(8px)",
                WebkitBackdropFilter: "blur(8px)",
                color: "#0F172A",
                fontSize: 11,
                fontWeight: 600,
              }}
            >
              10 套 V9.0 模板 · 免费原生 .pptx
            </span>
          </div>
          <div style={{ padding: "14px 16px", display: "flex", alignItems: "center", justifyContent: "space-between", gap: 12 }}>
            <div style={{ minWidth: 0 }}>
              <div style={{ fontSize: 17, fontWeight: 700, color: "#0F172A", letterSpacing: "-0.02em" }}>
                文稿直出高定 PPT
              </div>
              <div style={{ fontSize: 12, color: "#64748B", marginTop: 2 }}>
                导入 Word / PDF / 大纲一键排版
              </div>
            </div>
            <span
              style={{
                padding: "8px 14px",
                borderRadius: 999,
                background: "#111827",
                color: "#FFFFFF",
                fontSize: 12,
                fontWeight: 600,
                whiteSpace: "nowrap",
                flexShrink: 0,
              }}
            >
              去制作 →
            </span>
          </div>
        </button>

        {/* 2-Column Real-Visual Studio Cards */}
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
          <button
            type="button"
            onClick={() => onEnterWorkspace("splitter")}
            style={{
              textAlign: "left",
              padding: 0,
              borderRadius: 20,
              overflow: "hidden",
              background: "#FFFFFF",
              border: "1px solid rgba(15, 23, 42, 0.06)",
              boxShadow: "0 8px 24px -12px rgba(15, 23, 42, 0.12)",
              cursor: "pointer",
            }}
          >
            <div style={{ width: "100%", aspectRatio: "16 / 10", background: "#EEF1F6", overflow: "hidden" }}>
              <img
                src="/showcase/comp_2x2.jpg"
                alt="组合图拆解与洗图"
                style={{ width: "100%", height: "100%", objectFit: "cover", display: "block" }}
              />
            </div>
            <div style={{ padding: "11px 12px 13px" }}>
              <div style={{ fontSize: 14.5, fontWeight: 700, color: "#0F172A" }}>洗图与拆图</div>
              <div style={{ fontSize: 11.5, color: "#64748B", marginTop: 2 }}>子图切分 · 荧光去噪</div>
            </div>
          </button>

          <button
            type="button"
            onClick={() => onEnterWorkspace("plotting")}
            style={{
              textAlign: "left",
              padding: 0,
              borderRadius: 20,
              overflow: "hidden",
              background: "#FFFFFF",
              border: "1px solid rgba(15, 23, 42, 0.06)",
              boxShadow: "0 8px 24px -12px rgba(15, 23, 42, 0.12)",
              cursor: "pointer",
            }}
          >
            <div style={{ width: "100%", aspectRatio: "16 / 10", background: "#EEF1F6", overflow: "hidden" }}>
              <img
                src="/showcase/mech_synapse.jpg"
                alt="科研统计绘图与机制图"
                style={{ width: "100%", height: "100%", objectFit: "cover", display: "block" }}
              />
            </div>
            <div style={{ padding: "11px 12px 13px" }}>
              <div style={{ fontSize: 14.5, fontWeight: 700, color: "#0F172A" }}>科研绘图</div>
              <div style={{ fontSize: 11.5, color: "#64748B", marginTop: 2 }}>24 种统计图 · 机制图</div>
            </div>
          </button>
        </div>

        {/* Curated V9.0 Horizontal Template Showcase Strip */}
        <section style={{ display: "flex", flexDirection: "column", gap: 10, marginTop: 2 }}>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", padding: "0 2px" }}>
            <span style={{ fontSize: 14.5, fontWeight: 700, color: "#0F172A", letterSpacing: "-0.015em" }}>
              精选 V9.0 模板
            </span>
            <button
              type="button"
              onClick={onBrowseTemplates}
              style={{
                border: "none",
                background: "transparent",
                padding: 0,
                fontSize: 12.5,
                fontWeight: 600,
                color: "#475569",
                cursor: "pointer",
              }}
            >
              全部 10 套 →
            </button>
          </div>
          <div
            style={{
              display: "flex",
              gap: 10,
              overflowX: "auto",
              WebkitOverflowScrolling: "touch",
              paddingBottom: 4,
            }}
          >
            {[
              { code: "06", name: "冰瓷磨砂", img: "/showcase/pack06_cover.jpg" },
              { code: "07", name: "顶刊精读", img: "/showcase/pack07_s08.jpg" },
              { code: "08", name: "森系油画", img: "/showcase/pack08_cover.jpg" },
              { code: "09", name: "硕士开题", img: "/showcase/pack09_cover.jpg" },
            ].map((tpl) => (
              <button
                key={tpl.code}
                type="button"
                onClick={onBrowseTemplates}
                style={{
                  flex: "0 0 156px",
                  padding: 0,
                  borderRadius: 15,
                  overflow: "hidden",
                  background: "#FFFFFF",
                  border: "1px solid rgba(15, 23, 42, 0.06)",
                  boxShadow: "0 6px 18px -10px rgba(15, 23, 42, 0.12)",
                  textAlign: "left",
                  cursor: "pointer",
                }}
              >
                <div style={{ width: "100%", aspectRatio: "16 / 9", background: "#EEF1F6", overflow: "hidden" }}>
                  <img src={tpl.img} alt={tpl.name} style={{ width: "100%", height: "100%", objectFit: "cover", display: "block" }} />
                </div>
                <div style={{ padding: "8px 10px", fontSize: 12.5, fontWeight: 600, color: "#0F172A" }}>
                  {tpl.code} {tpl.name}
                </div>
              </button>
            ))}
          </div>
        </section>
      </main>

      {/* Desktop Flowing 100vh Showcase Portal (unchanged for >768px) */}
      <main
        className={`hero-ambient-bg portal-shell portal-desktop-view ${paused ? "is-paused" : ""}`}
        onMouseEnter={() => setPaused(true)}
        onMouseLeave={() => setPaused(false)}
      >
      {/* Center Flowing Showcase Stage */}
      <div className="portal-stage-grid">
        <div key={activeStage.id} className="portal-stage-enter" style={{ minWidth: 0 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap", marginBottom: 18 }}>
            <div
              style={{
                display: "inline-flex",
                alignItems: "center",
                gap: 8,
                padding: "5px 12px",
                borderRadius: 999,
                background: "rgba(255, 255, 255, 0.90)",
                border: "1px solid rgba(15, 23, 42, 0.08)",
                boxShadow: "0 2px 8px rgba(15, 23, 42, 0.04)",
                fontSize: 12,
                fontWeight: 600,
                color: "#111827",
              }}
            >
              <span style={{ width: 7, height: 7, borderRadius: 99, background: "#10B981", display: "inline-block" }} />
              <span className="mono">{activeStage.num} / 03</span>
            </div>

            {onOpenCompanion && (
              <button
                type="button"
                onClick={() => onOpenCompanion("fortune")}
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  gap: 6,
                  padding: "5px 11px",
                  borderRadius: 999,
                  background: labGreet.isLateNight ? "#0F172A" : "rgba(255, 255, 255, 0.90)",
                  color: labGreet.isLateNight ? "#FDE68A" : "#334155",
                  border: labGreet.isLateNight ? "1px solid #0F172A" : "1px solid rgba(15, 23, 42, 0.09)",
                  boxShadow: "0 2px 8px rgba(15, 23, 42, 0.04)",
                  fontSize: 11.5,
                  fontWeight: 600,
                  cursor: "pointer",
                }}
              >
                <Sparkles size={12} />
                <span>{labGreet.greeting} · 今日科研签</span>
              </button>
            )}
          </div>

          <h1
            style={{
              margin: "0 0 12px",
              fontSize: "clamp(26px, 4.2vw, 48px)",
              fontWeight: 700,
              lineHeight: 1.16,
              letterSpacing: "-0.035em",
              color: "#0F172A",
            }}
          >
            {activeStage.headlineTop}
            <br />
            {activeStage.headlineBottom}
          </h1>

          <p
            style={{
              margin: "0 0 18px",
              fontSize: 15.5,
              lineHeight: 1.65,
              color: "#64748B",
              maxWidth: 460,
            }}
          >
            {activeStage.subtitle}
          </p>

          {savedDraftTitle && onResumeDraft && (
            <button
              type="button"
              onClick={onResumeDraft}
              style={{
                marginBottom: 18,
                padding: "6px 12px",
                borderRadius: 10,
                border: "1px solid rgba(15, 23, 42, 0.10)",
                background: "rgba(255, 255, 255, 0.88)",
                color: "#0F172A",
                fontSize: 12,
                fontWeight: 500,
                display: "inline-flex",
                alignItems: "center",
                gap: 7,
                cursor: "pointer",
                maxWidth: "100%",
              }}
            >
              <FileText size={13} style={{ color: "#475569", flexShrink: 0 }} />
              <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                继续草稿：{savedDraftTitle}
              </span>
              <span style={{ color: "#111827", fontWeight: 600, flexShrink: 0 }}>打开 →</span>
            </button>
          )}

          <div className="portal-cta-row" style={{ display: "flex", alignItems: "center", gap: 12, flexWrap: "wrap" }}>
            <button
              type="button"
              onClick={() => onEnterWorkspace(activeStage.id)}
              className="studio-btn-dark"
              style={{
                height: 44,
                padding: "0 22px",
                borderRadius: 12,
                fontSize: 14,
                gap: 8,
              }}
            >
              <span>{activeStage.primaryCta}</span>
              <ArrowRight size={15} />
            </button>

            <button
              type="button"
              onClick={() => {
                if (activeStage.id === "ppt") onBrowseTemplates();
                else onEnterWorkspace(activeStage.id);
              }}
              className="studio-btn-ghost"
              style={{
                height: 44,
                padding: "0 18px",
                borderRadius: 12,
                fontSize: 13.5,
              }}
            >
              {activeStage.secondaryCta}
            </button>
          </div>
        </div>

        {/* Right Flowing Visual Stage */}
        <div className="portal-visual-box">
          <div className="portal-light-sweep" />

          {activeStage.id === "ppt" && (
            <div key="vis-ppt" className="portal-stage-enter" style={{ position: "relative", width: "100%", height: "100%" }}>
              <div
                style={{
                  position: "absolute",
                  left: "4%",
                  top: "7%",
                  width: "42%",
                  aspectRatio: "16 / 9",
                  borderRadius: 12,
                  overflow: "hidden",
                  border: "1px solid rgba(15, 23, 42, 0.10)",
                  background: "#FFFFFF",
                  transform: "rotate(-3.5deg)",
                  boxShadow: "0 12px 28px -10px rgba(15, 23, 42, 0.16)",
                  zIndex: 1,
                }}
              >
                <img src="/showcase/pack06_cover.jpg" alt="06 冰瓷磨砂玻璃" style={{ width: "100%", height: "100%", objectFit: "cover", display: "block" }} />
              </div>

              <div
                style={{
                  position: "absolute",
                  right: "4%",
                  bottom: "7%",
                  width: "42%",
                  aspectRatio: "16 / 9",
                  borderRadius: 12,
                  overflow: "hidden",
                  border: "1px solid rgba(15, 23, 42, 0.10)",
                  background: "#FFFFFF",
                  transform: "rotate(3deg)",
                  boxShadow: "0 12px 28px -10px rgba(15, 23, 42, 0.16)",
                  zIndex: 2,
                }}
              >
                <img src="/showcase/pack08_cover.jpg" alt="08 森系油画画册" style={{ width: "100%", height: "100%", objectFit: "cover", display: "block" }} />
              </div>

              <div
                className="portal-float"
                onClick={() => onEnterWorkspace("ppt")}
                title="点击进入 PPT 制作工作台"
                style={{
                  position: "absolute",
                  left: "10%",
                  top: "17%",
                  width: "78%",
                  aspectRatio: "16 / 9",
                  borderRadius: 14,
                  overflow: "hidden",
                  border: "1.5px solid rgba(15, 23, 42, 0.12)",
                  background: "#FFFFFF",
                  boxShadow: "0 28px 64px -16px rgba(15, 23, 42, 0.28)",
                  cursor: "pointer",
                  zIndex: 4,
                }}
              >
                <img src="/showcase/pack07_s08.jpg" alt="07 顶刊脊柱导览正文示例" style={{ width: "100%", height: "100%", objectFit: "cover", display: "block" }} />
              </div>
            </div>
          )}

          {activeStage.id === "splitter" && (
            <div
              key="vis-split"
              className="portal-stage-enter portal-vis-pad"
              onClick={() => onEnterWorkspace("splitter")}
              title="点击进入洗图拆图工作台"
              style={{
                width: "100%",
                height: "100%",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                padding: 28,
                cursor: "pointer",
              }}
            >
              <div
                className="portal-float"
                style={{
                  position: "relative",
                  width: "min(540px, 92%)",
                  aspectRatio: "820 / 480",
                  borderRadius: 16,
                  overflow: "hidden",
                  border: "1px solid rgba(15, 23, 42, 0.10)",
                  background: "#FFFFFF",
                  boxShadow: "0 24px 56px -16px rgba(15, 23, 42, 0.22)",
                }}
              >
                <img src="/showcase/comp_2x2.jpg" alt="2x2 组合图自动拆解" style={{ width: "100%", height: "100%", objectFit: "cover", display: "block" }} />
                <div className="portal-laser-y" />
                <div style={{ position: "absolute", left: "3%", top: "4%", width: "45%", height: "43%", border: "1.5px dashed rgba(15, 23, 42, 0.42)", borderRadius: 8 }}>
                  <span className="mono" style={{ position: "absolute", left: 6, top: 4, fontSize: 10, fontWeight: 700, padding: "1px 6px", borderRadius: 4, background: "rgba(255,255,255,0.92)" }}>(a)</span>
                </div>
                <div className="portal-split-pop" style={{ position: "absolute", right: "3%", top: "4%", width: "45%", height: "43%", border: "2px dashed #0284C7", background: "rgba(14, 165, 233, 0.08)", borderRadius: 8 }}>
                  <span className="mono" style={{ position: "absolute", left: 6, top: 4, fontSize: 10, fontWeight: 700, padding: "1px 6px", borderRadius: 4, background: "#0284C7", color: "#FFFFFF" }}>(b)</span>
                </div>
                <div style={{ position: "absolute", left: "3%", bottom: "4%", width: "45%", height: "43%", border: "1.5px dashed rgba(15, 23, 42, 0.42)", borderRadius: 8 }}>
                  <span className="mono" style={{ position: "absolute", left: 6, top: 4, fontSize: 10, fontWeight: 700, padding: "1px 6px", borderRadius: 4, background: "rgba(255,255,255,0.92)" }}>(c)</span>
                </div>
                <div style={{ position: "absolute", right: "3%", bottom: "4%", width: "45%", height: "43%", border: "1.5px dashed rgba(15, 23, 42, 0.42)", borderRadius: 8 }}>
                  <span className="mono" style={{ position: "absolute", left: 6, top: 4, fontSize: 10, fontWeight: 700, padding: "1px 6px", borderRadius: 4, background: "rgba(255,255,255,0.92)" }}>(d)</span>
                </div>
              </div>
            </div>
          )}

          {activeStage.id === "plotting" && (
            <div
              key="vis-plot"
              className="portal-stage-enter portal-vis-pad"
              onClick={() => onEnterWorkspace("plotting")}
              title="点击进入科研绘图与机制图工作台"
              style={{
                width: "100%",
                height: "100%",
                padding: 24,
                display: "grid",
                gridTemplateColumns: "1.32fr 0.88fr",
                gap: 14,
                alignItems: "center",
                cursor: "pointer",
              }}
            >
              <div
                className="portal-float"
                style={{
                  height: "84%",
                  borderRadius: 16,
                  overflow: "hidden",
                  border: "1px solid rgba(15, 23, 42, 0.10)",
                  background: "#FFFFFF",
                  boxShadow: "0 24px 52px -16px rgba(15, 23, 42, 0.22)",
                }}
              >
                <img src="/showcase/mech_synapse.jpg" alt="Blender 3D / 通路机制图" style={{ width: "100%", height: "100%", objectFit: "cover", display: "block" }} />
              </div>

              <div style={{ height: "84%", display: "grid", gridTemplateRows: "minmax(0, 1fr) minmax(0, 1fr)", gap: 12 }}>
                <div
                  style={{
                    borderRadius: 14,
                    overflow: "hidden",
                    border: "1px solid rgba(15, 23, 42, 0.10)",
                    background: "#FFFFFF",
                    padding: 6,
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    boxShadow: "0 10px 24px -10px rgba(15, 23, 42, 0.14)",
                  }}
                >
                  <img src="/showcase/chem3d.jpg" alt="3D 分子构象" style={{ maxWidth: "100%", maxHeight: "100%", objectFit: "contain", display: "block", borderRadius: 8 }} />
                </div>
                <div
                  style={{
                    borderRadius: 14,
                    overflow: "hidden",
                    border: "1px solid rgba(15, 23, 42, 0.10)",
                    background: "#FFFFFF",
                    padding: 6,
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    boxShadow: "0 10px 24px -10px rgba(15, 23, 42, 0.14)",
                  }}
                >
                  <img src="/showcase/origin_chart.jpg" alt="OriginPro 统计图" style={{ maxWidth: "100%", maxHeight: "100%", objectFit: "contain", display: "block" }} />
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Bottom 3-Workbench Switcher & Launcher Dock */}
      <section className="portal-dock-3col">
        {PORTAL_STAGES.map((st, idx) => {
          const active = idx === stageIdx;
          return (
            <button
              key={st.id}
              type="button"
              className={`portal-dock-card ${active ? "active" : ""}`}
              onClick={() => {
                if (active || (typeof window !== "undefined" && window.innerWidth <= 768)) {
                  onEnterWorkspace(st.id);
                } else {
                  setStageIdx(idx);
                }
              }}
              onDoubleClick={() => onEnterWorkspace(st.id)}
              title={active ? `点击进入${st.dockTitle}工作台` : `切换到 ${st.dockTitle} 预览`}
            >
              {active && <div key={`prog-${stageIdx}`} className="portal-dock-progress" />}
              <div style={{ minWidth: 0 }}>
                <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 4 }}>
                  <span
                    className="mono"
                    style={{
                      padding: "2px 7px",
                      borderRadius: 6,
                      background: active ? "#111827" : "#F1F5F9",
                      color: active ? "#FFFFFF" : "#475569",
                      fontSize: 10.5,
                      fontWeight: 700,
                    }}
                  >
                    {st.num}
                  </span>
                  <span style={{ fontSize: 15, fontWeight: 700, color: "#0F172A" }}>{st.dockTitle}</span>
                </div>
                <div style={{ fontSize: 12, color: active ? "#475569" : "#64748B", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                  {st.dockSub}
                </div>
              </div>

              <div
                style={{
                  width: 82,
                  height: 48,
                  borderRadius: 8,
                  border: "1px solid rgba(15, 23, 42, 0.10)",
                  overflow: "hidden",
                  flexShrink: 0,
                  background: "#FFFFFF",
                }}
              >
                <img src={st.dockThumb} alt={st.dockTitle} style={{ width: "100%", height: "100%", objectFit: "cover", display: "block" }} />
              </div>
            </button>
          );
        })}
      </section>
    </main>
    </>
  );
};
