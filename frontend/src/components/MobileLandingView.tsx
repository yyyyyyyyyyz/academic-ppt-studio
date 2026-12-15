import React, { useState } from "react";
import { Check, Copy, Eye, Monitor, X } from "lucide-react";
import type { TemplateShowcaseGridItem } from "../api/client";
import type { V6ParadigmPlate } from "../api/v6Client";
import { NATURE_TEMPLATES_10, type NatureTemplateItem } from "../data/curatedExamples";
import { TemplateVectorThumbnail } from "./SlideVectorThumbnail";

interface MobileLandingViewProps {
  plates: V6ParadigmPlate[];
  showcasePacks?: TemplateShowcaseGridItem[];
}

export const MobileLandingView: React.FC<MobileLandingViewProps> = ({ showcasePacks = [] }) => {
  const [copied, setCopied] = useState(false);
  const [inspectTpl, setInspectTpl] = useState<NatureTemplateItem | null>(null);
  const [brokenThumbs, setBrokenThumbs] = useState<Record<string, boolean>>({});

  const packById: Record<string, TemplateShowcaseGridItem> = {};
  for (const p of showcasePacks) {
    packById[p.id] = p;
  }

  const orderedTemplates = [
    ...NATURE_TEMPLATES_10.filter((t) => t.code >= "06"),
    ...NATURE_TEMPLATES_10.filter((t) => t.code <= "05"),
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

  const inspectPack = inspectTpl ? packById[inspectTpl.backendPackId] : undefined;

  return (
    <div style={{ minHeight: "100vh", background: "#F7F8FA", display: "flex", flexDirection: "column", paddingBottom: 120 }}>
      {/* Frosted Top Brand Strip */}
      <header
        style={{
          padding: "13px 16px",
          background: "rgba(255, 255, 255, 0.90)",
          backdropFilter: "blur(14px)",
          WebkitBackdropFilter: "blur(14px)",
          borderBottom: "1px solid rgba(15, 23, 42, 0.08)",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          position: "sticky",
          top: 0,
          zIndex: 20,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
          <span className="font-masthead" style={{ fontSize: 19, fontWeight: 700, color: "#111827" }}>
            academic
          </span>
          <span
            className="font-mono"
            style={{
              fontSize: 9.5,
              fontWeight: 700,
              letterSpacing: "0.10em",
              color: "#FFFFFF",
              background: "#111827",
              borderRadius: 6,
              padding: "2px 6px",
            }}
          >
            STUDIO
          </span>
        </div>
        <span
          style={{
            fontSize: 11,
            fontWeight: 600,
            color: "#475569",
            background: "#F1F5F9",
            padding: "4px 9px",
            borderRadius: 99,
          }}
        >
          电脑端完整工作台
        </span>
      </header>

      {/* Compact Capabilities Intro */}
      <div style={{ padding: "18px 16px 14px" }}>
        <div className="kicker" style={{ marginBottom: 6 }}>ACADEMIC STUDIO · WORKBENCHES</div>
        <h1 style={{ margin: "0 0 8px", fontSize: 22, fontWeight: 700, lineHeight: 1.28, letterSpacing: "-0.02em", color: "#111827" }}>
          科研汇报 PPT、洗图拆图与专业绘图
        </h1>
        <p style={{ margin: 0, fontSize: 13, lineHeight: 1.6, color: "#64748B" }}>
          支持 10 套 20 页科研模板、组合图自动切分、暗底荧光洗图与 24 种统计绘图。点击下方缩略图可放大浏览详情。
        </p>

        <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 8, marginTop: 14 }}>
          {[
            { num: "01", title: "PPT 制作", desc: "10 套 20 页" },
            { num: "02", title: "洗图拆图", desc: "子图切分" },
            { num: "03", title: "科研绘图", desc: "统计 / 机制" },
          ].map((c) => (
            <div
              key={c.num}
              style={{
                background: "#FFFFFF",
                border: "1px solid rgba(15, 23, 42, 0.08)",
                borderRadius: 12,
                padding: "10px 10px",
              }}
            >
              <div className="font-mono" style={{ fontSize: 10, fontWeight: 700, color: "#64748B" }}>{c.num}</div>
              <div style={{ fontSize: 12.5, fontWeight: 700, color: "#111827", marginTop: 2 }}>{c.title}</div>
              <div style={{ fontSize: 11, color: "#64748B", marginTop: 1 }}>{c.desc}</div>
            </div>
          ))}
        </div>
      </div>

      {/* 2-Column Clickable V9.0 Template Overview Grid */}
      <div style={{ padding: "4px 16px 8px" }}>
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 10 }}>
          <span style={{ fontSize: 14, fontWeight: 700, color: "#111827" }}>10 套 V9.0 模板总览</span>
          <span className="font-mono" style={{ fontSize: 11, color: "#64748B" }}>点按预览详情</span>
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "repeat(2, minmax(0, 1fr))", gap: 10 }}>
          {orderedTemplates.map((tpl) => {
            const pack = packById[tpl.backendPackId];
            const thumb = pack?.cover_slide?.thumb_url || pack?.cover_slide?.preview_url || "";
            return (
              <button
                key={tpl.id}
                type="button"
                onClick={() => setInspectTpl(tpl)}
                style={{
                  textAlign: "left",
                  padding: 0,
                  background: "#FFFFFF",
                  border: "1px solid rgba(15, 23, 42, 0.09)",
                  borderRadius: 14,
                  overflow: "hidden",
                  boxShadow: "0 2px 8px rgba(15, 23, 42, 0.04)",
                  cursor: "pointer",
                }}
              >
                <div style={{ position: "relative", aspectRatio: "16 / 9", background: "#F1F5F9", overflow: "hidden" }}>
                  {thumb && !brokenThumbs[tpl.backendPackId] ? (
                    <img
                      src={thumb}
                      alt={tpl.name}
                      loading="lazy"
                      onError={() => setBrokenThumbs((prev) => ({ ...prev, [tpl.backendPackId]: true }))}
                      style={{ width: "100%", height: "100%", objectFit: "cover", display: "block" }}
                    />
                  ) : (
                    <TemplateVectorThumbnail tpl={tpl} />
                  )}
                  <span
                    style={{
                      position: "absolute",
                      right: 6,
                      bottom: 6,
                      display: "inline-flex",
                      alignItems: "center",
                      gap: 3,
                      fontSize: 10,
                      fontWeight: 600,
                      color: "#FFFFFF",
                      background: "rgba(17, 24, 39, 0.78)",
                      borderRadius: 99,
                      padding: "2px 7px",
                    }}
                  >
                    <Eye size={10} /> 详情
                  </span>
                </div>
                <div style={{ padding: "8px 10px" }}>
                  <div style={{ fontSize: 12, fontWeight: 600, color: "#111827", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                    {tpl.code} {tpl.name}
                  </div>
                  <div style={{ fontSize: 10.5, color: "#64748B", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis", marginTop: 2 }}>
                    {tpl.desc}
                  </div>
                </div>
              </button>
            );
          })}
        </div>
      </div>

      {/* Tap-to-Inspect Preview Overlay */}
      {inspectTpl && (
        <div
          onClick={() => setInspectTpl(null)}
          style={{
            position: "fixed",
            inset: 0,
            zIndex: 60,
            background: "rgba(15, 23, 42, 0.55)",
            backdropFilter: "blur(6px)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            padding: 16,
          }}
        >
          <div
            onClick={(e) => e.stopPropagation()}
            style={{
              width: "100%",
              maxWidth: 480,
              maxHeight: "82vh",
              background: "#FFFFFF",
              borderRadius: 20,
              overflow: "hidden",
              display: "flex",
              flexDirection: "column",
              boxShadow: "0 20px 50px rgba(15, 23, 42, 0.28)",
            }}
          >
            <div style={{ padding: "12px 16px", borderBottom: "1px solid rgba(15, 23, 42, 0.08)", display: "flex", alignItems: "center", justifyContent: "space-between" }}>
              <div>
                <div style={{ fontSize: 14, fontWeight: 700, color: "#111827" }}>
                  {inspectTpl.code} {inspectTpl.name}
                </div>
                <div style={{ fontSize: 11, color: "#64748B" }}>{inspectTpl.desc} · 共 20 页</div>
              </div>
              <button
                type="button"
                onClick={() => setInspectTpl(null)}
                style={{ border: "none", background: "#F1F5F9", width: 28, height: 28, borderRadius: 99, display: "flex", alignItems: "center", justifyContent: "center", cursor: "pointer", color: "#111827" }}
              >
                <X size={15} />
              </button>
            </div>
            <div style={{ padding: 14, overflowY: "auto", display: "flex", flexDirection: "column", gap: 10 }}>
              {inspectPack?.all_pages?.length ? (
                inspectPack.all_pages.slice(0, 6).map((sl) => (
                  <div key={sl.slide_no} style={{ borderRadius: 10, overflow: "hidden", border: "1px solid rgba(15, 23, 42, 0.10)" }}>
                    <img
                      src={sl.preview_url || sl.thumb_url}
                      alt={`${inspectTpl.name} P${sl.slide_no}`}
                      style={{ width: "100%", aspectRatio: "16 / 9", objectFit: "cover", display: "block" }}
                    />
                  </div>
                ))
              ) : (
                <div style={{ borderRadius: 10, overflow: "hidden", border: "1px solid rgba(15, 23, 42, 0.10)", aspectRatio: "16 / 9" }}>
                  <TemplateVectorThumbnail tpl={inspectTpl} />
                </div>
              )}
              <div style={{ fontSize: 11.5, color: "#64748B", textAlign: "center", paddingTop: 4 }}>
                复制网址在电脑浏览器打开，可完整预览 20 页并一键套用导出 .pptx
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Sticky Desktop Opening CTA Banner */}
      <div
        style={{
          position: "fixed",
          left: 0,
          right: 0,
          bottom: 0,
          zIndex: 40,
          background: "#111827",
          color: "#FFFFFF",
          padding: "12px 16px calc(12px + env(safe-area-inset-bottom, 0px))",
          boxShadow: "0 -8px 28px rgba(15, 23, 42, 0.22)",
          display: "flex",
          flexDirection: "column",
          gap: 8,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 12.5, fontWeight: 600 }}>
          <Monitor size={15} color="#CBD5E1" style={{ flexShrink: 0 }} />
          <span>请在电脑浏览器打开工作台以编辑与导出</span>
        </div>
        <button
          type="button"
          onClick={() => void handleCopyUrl()}
          style={{
            width: "100%",
            height: 38,
            borderRadius: 10,
            border: "none",
            background: copied ? "#059669" : "#FFFFFF",
            color: copied ? "#FFFFFF" : "#111827",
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
          {copied ? "网址已复制，请粘贴至电脑浏览器打开" : "一键复制工作台网址"}
        </button>
      </div>
    </div>
  );
};
