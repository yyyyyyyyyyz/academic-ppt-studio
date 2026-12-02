import React, { useRef, useState } from "react";
import { Check, Copy, Download, Monitor, Sparkles } from "lucide-react";
import type { V6ParadigmPlate } from "../api/v6Client";

interface MobileLandingViewProps {
  plates: V6ParadigmPlate[];
}

export const MobileLandingView: React.FC<MobileLandingViewProps> = ({ plates }) => {
  const [activeIdx, setActiveIdx] = useState(0);
  const [copied, setCopied] = useState(false);
  const scrollerRef = useRef<HTMLDivElement | null>(null);

  const items = plates.length
    ? plates
    : [
        {
          paradigm_id: "life_med" as const,
          name: "生命科学与医学",
          short_name: "生医范式",
          monogram: "Bio",
          tagline: "暗底荧光洗图保比例尺 · 雨云显著性检验",
          palette_id: "custom_3A5B56_7E9E97",
          template_id: "modular_defense",
          exclusive_component_label: "暗底荧光增强 & Scale bar 严保",
          caption: "暗底荧光高清增强 + 雨云显著性检验",
          preview_url: "/api/artifacts/decks/paradigm_showcase_v6/life_med.png",
        },
        {
          paradigm_id: "chem_mat" as const,
          name: "化学、药学与材料",
          short_name: "化材范式",
          monogram: "Chem",
          tagline: "ChemDraw 原生反应式 · 条件筛选三线表",
          palette_id: "custom_2E475D_7D96A8",
          template_id: "editorial_precision",
          exclusive_component_label: "ChemDraw ACS 1996 原生反应式",
          caption: "ChemDraw 原生可拆反应式 + 条件筛选高亮",
          preview_url: "/api/artifacts/decks/paradigm_showcase_v6/chem_mat.png",
        },
        {
          paradigm_id: "cs_eng" as const,
          name: "计算、AI 与工程",
          short_name: "计算 / AI 范式",
          monogram: "AI",
          tagline: "ELK 原生架构图 · SOTA 帕累托对标",
          palette_id: "custom_465169_8F97AD",
          template_id: "journal_2026_tabs",
          exclusive_component_label: "ELK 原生矢量架构图",
          caption: "ELK 原生矢量架构图 + 精度/延迟帕累托前沿",
          preview_url: "/api/artifacts/decks/paradigm_showcase_v6/cs_eng.png",
        },
        {
          paradigm_id: "econ_soc" as const,
          name: "经管与社科",
          short_name: "社科范式",
          monogram: "Soc",
          tagline: "实证回归三线表 · DID 平行趋势曲线",
          palette_id: "custom_7A4A48_B08A7E",
          template_id: "executive_minimal",
          exclusive_component_label: "原生中介/调节路径图",
          caption: "原生中介/调节路径图 + DID 平行趋势曲线",
          preview_url: "/api/artifacts/decks/paradigm_showcase_v6/econ_soc.png",
        },
      ];

  const handleCopyUrl = async () => {
    const url = window.location.href;
    try {
      await navigator.clipboard.writeText(url);
    } catch {
      const ta = document.createElement("textarea");
      ta.value = url;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      document.body.removeChild(ta);
    }
    setCopied(true);
    window.setTimeout(() => setCopied(false), 2400);
  };

  const scrollToCard = (idx: number) => {
    setActiveIdx(idx);
    const el = scrollerRef.current;
    if (el) {
      el.scrollTo({ left: idx * el.clientWidth, behavior: "smooth" });
    }
  };

  return (
    <div style={{ minHeight: "100vh", background: "var(--paper-bg)", display: "flex", flexDirection: "column", paddingBottom: 112 }}>
      {/* Clean Top Brand Strip */}
      <header
        style={{
          padding: "13px 16px",
          background: "rgba(255,255,255,0.94)",
          borderBottom: "1px solid var(--rule-hairline)",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          position: "sticky",
          top: 0,
          zIndex: 20,
        }}
      >
        <div style={{ display: "flex", alignItems: "baseline", gap: 5 }}>
          <span className="font-serif" style={{ fontSize: 18, fontWeight: 700, color: "var(--ink-primary)" }}>
            Academic
          </span>
          <span className="font-serif" style={{ fontSize: 18, fontWeight: 600, fontStyle: "italic", color: "var(--morandi-slate)" }}>
            Studio
          </span>
        </div>
        <span className="studio-chip" style={{ fontSize: 10.5 }}>
          v6.2.1 · 电脑端工作台
        </span>
      </header>

      {/* Hero Intro */}
      <div style={{ padding: "18px 16px 12px" }}>
        <div className="kicker" style={{ color: "var(--morandi-slate)", marginBottom: 6 }}>
          SCIENTIFIC PRESENTATION STUDIO
        </div>
        <h1 className="font-serif" style={{ margin: "0 0 8px", fontSize: 24, lineHeight: 1.28, color: "var(--ink-primary)" }}>
          顶刊级科研 PPT 与数据图谱工作台
        </h1>
        <p style={{ margin: 0, fontSize: 13, lineHeight: 1.6, color: "var(--ink-secondary)" }}>
          4 大科研范式自动适配 · 5 套莫兰迪模板 · 24 种统计图表互转 · 100% 原生可编辑 PPTX 导出。
        </p>
      </div>

      {/* Swipeable 4-Paradigm Real Showcase Cards */}
      <div style={{ padding: "4px 0 8px" }}>
        <div style={{ padding: "0 16px 8px", display: "flex", gap: 6, overflowX: "auto" }}>
          {items.map((p, idx) => {
            const active = idx === activeIdx;
            return (
              <button
                key={p.paradigm_id}
                type="button"
                onClick={() => scrollToCard(idx)}
                style={{
                  flexShrink: 0,
                  padding: "5px 11px",
                  borderRadius: 999,
                  border: active ? "1px solid var(--morandi-slate)" : "1px solid var(--rule-hairline)",
                  background: active ? "var(--morandi-slate)" : "#FFFFFF",
                  color: active ? "#FFFFFF" : "var(--ink-secondary)",
                  fontSize: 11.5,
                  fontWeight: active ? 700 : 500,
                }}
              >
                {p.name}
              </button>
            );
          })}
        </div>

        <div
          ref={scrollerRef}
          onScroll={(e) => {
            const el = e.currentTarget;
            if (el.clientWidth > 0) {
              setActiveIdx(Math.round(el.scrollLeft / el.clientWidth));
            }
          }}
          style={{
            display: "flex",
            overflowX: "auto",
            scrollSnapType: "x mandatory",
            WebkitOverflowScrolling: "touch",
          }}
        >
          {items.map((p) => (
            <div key={p.paradigm_id} style={{ flex: "0 0 100%", scrollSnapAlign: "center", padding: "0 16px" }}>
              <div
                style={{
                  background: "#FFFFFF",
                  border: "1px solid var(--rule-hairline)",
                  borderTop: "2.5px solid var(--morandi-slate)",
                  borderRadius: 12,
                  padding: 10,
                  boxShadow: "var(--shadow-sm)",
                }}
              >
                <div style={{ width: "100%", aspectRatio: "16 / 9", borderRadius: 6, overflow: "hidden", background: "#FAFAF8", border: "1px solid #ECEAE3" }}>
                  <img src={p.preview_url} alt={p.name} style={{ width: "100%", height: "100%", objectFit: "contain", display: "block" }} />
                </div>
                <div style={{ marginTop: 9, fontSize: 12.5, fontWeight: 700, color: "var(--ink-primary)" }}>
                  {p.name} · {p.exclusive_component_label}
                </div>
                <div style={{ marginTop: 3, fontSize: 11.5, color: "var(--ink-muted)" }}>{p.caption}</div>
              </div>
            </div>
          ))}
        </div>

        <div style={{ display: "flex", justifyContent: "center", gap: 6, marginTop: 10 }}>
          {items.map((p, idx) => (
            <span
              key={p.paradigm_id}
              style={{
                width: idx === activeIdx ? 18 : 6,
                height: 6,
                borderRadius: 99,
                background: idx === activeIdx ? "var(--morandi-slate)" : "#D2CEC4",
                transition: "all 180ms ease",
              }}
            />
          ))}
        </div>
      </div>

      {/* 3 Quick Value Cards */}
      <div style={{ padding: "10px 16px", display: "flex", flexDirection: "column", gap: 8 }}>
        {[
          { title: "5 套低饱和莫兰迪学术模板", desc: "涵盖开题、组会、答辩与顶刊汇报，20 页结构开箱即用。" },
          { title: "24 种顶刊统计图表免费转换", desc: "上传 Excel/CSV 自动跑统计学检验，导出 600 DPI SVG / PDF / PPTX。" },
          { title: "100% 原生可编辑 PPTX 导出", desc: "三线表、矢量图形与微软雅黑/Arial 双字体在 PowerPoint / WPS 直接改。" },
        ].map((v) => (
          <div key={v.title} style={{ background: "#FFFFFF", border: "1px solid var(--rule-hairline)", borderRadius: 10, padding: "10px 12px" }}>
            <div style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 12.5, fontWeight: 700, color: "var(--ink-primary)" }}>
              <Sparkles size={13} color="var(--morandi-slate)" /> {v.title}
            </div>
            <div style={{ fontSize: 11.5, color: "var(--ink-secondary)", marginTop: 3, lineHeight: 1.5 }}>{v.desc}</div>
          </div>
        ))}

        <a
          href="/api/sample/pptx"
          download="Academic_Studio_2Page_Sample.pptx"
          className="studio-btn-ghost"
          style={{ width: "100%", height: 38, textDecoration: "none", fontSize: 12.5, marginTop: 2 }}
        >
          <Download size={14} /> 下载 2 页原生可编辑示例 PPTX
        </a>
      </div>

      {/* Sticky Prominent Desktop Opening CTA Banner */}
      <div
        style={{
          position: "fixed",
          left: 0,
          right: 0,
          bottom: 0,
          zIndex: 40,
          background: "#1A2029",
          color: "#FFFFFF",
          padding: "12px 16px calc(12px + env(safe-area-inset-bottom, 0px))",
          boxShadow: "0 -8px 28px rgba(15, 23, 42, 0.25)",
          display: "flex",
          flexDirection: "column",
          gap: 8,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 12.5, fontWeight: 600 }}>
          <Monitor size={15} color="#93C5FD" style={{ flexShrink: 0 }} />
          <span>请在电脑浏览器打开以编辑与导出 PPT</span>
        </div>
        <button
          type="button"
          onClick={() => void handleCopyUrl()}
          style={{
            width: "100%",
            height: 38,
            borderRadius: 8,
            border: "none",
            background: copied ? "#2F6B4E" : "#FFFFFF",
            color: copied ? "#FFFFFF" : "#1A2029",
            fontSize: 13,
            fontWeight: 700,
            display: "inline-flex",
            alignItems: "center",
            justifyContent: "center",
            gap: 6,
            cursor: "pointer",
          }}
        >
          {copied ? <Check size={14} /> : <Copy size={14} />}
          {copied ? "网址已复制，请粘贴至电脑浏览器打开" : "一键复制网址"}
        </button>
      </div>
    </div>
  );
};
