/**
 * Academic Studio v6.2 — Lightweight Scientific Multi-Panel Collage Composer (1x2 / 2x1 / 2x2).
 * Supports drag-and-drop & click-to-assign from generated charts, washed figures, split literature
 * subfigures, or local uploads; adds 12 pt bold Arial `a, b, c, d` or `(a), (b), (c), (d)` labels;
 * outputs 600 DPI PNG / Transparent PNG / PDF and 1-click Slide Insertion.
 */

import React, { useEffect, useRef, useState } from "react";
import { Download, Grid2x2, Layers, Loader2, Sparkles, Trash2, Upload } from "lucide-react";
import { composeCollageV6, uploadCollageImageV6 } from "../api/v6Client";
import type { V6CollageComposeResult, V6CollageLabelStyle, V6CollageLayout } from "../api/v6Client";
import { addToCollageTray, subscribeCollageTray } from "../utils/collageTray";
import type { CollageTrayAsset } from "../utils/collageTray";

export interface V6CollageApplyPayload {
  collageRelPath: string;
  previewUrl: string;
  layout: V6CollageLayout;
}

interface V6CollagePanelProps {
  accentColor: string;
  hasActiveSlide: boolean;
  layoutMode?: "compact" | "wide";
  onApplyCollageToSlide?: (payload: V6CollageApplyPayload) => Promise<void>;
}

const MAX_IMAGE_BYTES = 10 * 1024 * 1024;

const LAYOUT_OPTIONS: Array<{ id: V6CollageLayout; label: string; slots: number }> = [
  { id: "1x2", label: "1×2 横排双图", slots: 2 },
  { id: "2x1", label: "2×1 竖排双图", slots: 2 },
  { id: "2x2", label: "2×2 四宫格", slots: 4 },
];

const SOURCE_BADGE: Record<CollageTrayAsset["source"], string> = {
  chart: "统计图",
  washer: "洗图",
  literature: "拆图",
  upload: "本地",
};

const SLOT_LETTERS = ["a", "b", "c", "d"];

export const V6CollagePanel: React.FC<V6CollagePanelProps> = ({
  accentColor,
  hasActiveSlide,
  layoutMode = "compact",
  onApplyCollageToSlide,
}) => {
  const [tray, setTray] = useState<CollageTrayAsset[]>([]);
  const [collageLayout, setCollageLayout] = useState<V6CollageLayout>("1x2");
  const [slots, setSlots] = useState<Array<CollageTrayAsset | null>>([null, null, null, null]);
  const [activeSlotIdx, setActiveSlotIdx] = useState<number>(0);
  const [dragOverSlot, setDragOverSlot] = useState<number | null>(null);
  const [showLabels, setShowLabels] = useState<boolean>(true);
  const [labelStyle, setLabelStyle] = useState<V6CollageLabelStyle>("plain");
  const [composing, setComposing] = useState<boolean>(false);
  const [uploading, setUploading] = useState<boolean>(false);
  const [result, setResult] = useState<V6CollageComposeResult | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const uploadRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    return subscribeCollageTray((items) => {
      setTray(items);
    });
  }, []);

  const slotCount = collageLayout === "2x2" ? 4 : 2;
  const visibleSlots = slots.slice(0, slotCount);
  const filledCount = visibleSlots.filter(Boolean).length;

  const assignToSlot = (slotIdx: number, asset: CollageTrayAsset) => {
    setSlots((prev) => {
      const next = [...prev];
      next[slotIdx] = asset;
      return next;
    });
    setActiveSlotIdx((slotIdx + 1) % slotCount);
    setErr(null);
  };

  const clearSlot = (slotIdx: number) => {
    setSlots((prev) => {
      const next = [...prev];
      next[slotIdx] = null;
      return next;
    });
  };

  const handleAutoFill = () => {
    if (tray.length === 0) {
      setErr("素材池暂无图片：请先在「① 24图表」生成图表、「② 洗图重标」洗图，或点击下方上传本地图片。");
      return;
    }
    setSlots((prev) => {
      const next = [...prev];
      for (let i = 0; i < slotCount; i += 1) {
        if (tray[i]) next[i] = tray[i];
      }
      return next;
    });
    setErr(null);
  };

  const handleUploadLocal = async (file: File) => {
    if (file.size > MAX_IMAGE_BYTES) {
      setErr("图片超过 10 MB 上限，建议压缩或导出标准 PNG 后上传。");
      return;
    }
    setUploading(true);
    setErr(null);
    try {
      const res = await uploadCollageImageV6(file);
      const entry = {
        label: res.name || file.name,
        relPath: res.rel_path,
        url: res.url,
        source: "upload" as const,
      };
      addToCollageTray(entry);
      const assetObj: CollageTrayAsset = {
        ...entry,
        id: `up_${Date.now()}`,
        addedAt: Date.now(),
      };
      assignToSlot(Math.min(activeSlotIdx, slotCount - 1), assetObj);
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
    } finally {
      setUploading(false);
    }
  };

  const handleCompose = async () => {
    const slotRelPaths = visibleSlots.map((s) => s?.relPath || null);
    if (!slotRelPaths.some(Boolean)) {
      setErr("请先点击或拖拽至少 1 张图表/子图至拼板格位中。");
      return;
    }
    setComposing(true);
    setErr(null);
    try {
      const res = await composeCollageV6({
        layout: collageLayout,
        slots: slotRelPaths,
        show_labels: showLabels,
        label_style: labelStyle,
        dpi: 600,
      });
      setResult(res);
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
    } finally {
      setComposing(false);
    }
  };

  const formatSlotLabel = (idx: number) => {
    const ch = SLOT_LETTERS[idx] || "a";
    return labelStyle === "paren" ? `(${ch})` : ch;
  };

  const isWide = layoutMode === "wide";

  return (
    <div
      className="mobile-stack-grid"
      style={{
        display: "grid",
        gridTemplateColumns: isWide ? "minmax(340px, 1.05fr) minmax(360px, 1.15fr)" : "1fr",
        gap: 12,
        alignItems: "start",
      }}
    >
      {/* Left Pane: Layout, Label Settings, Drop Grid & Figure Tray */}
      <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
        {/* Layout + Label Settings Card */}
        <div
          style={{
            background: "#FFFFFF",
            border: "1px solid var(--rule-hairline)",
            borderRadius: 10,
            padding: 10,
            display: "flex",
            flexDirection: "column",
            gap: 8,
          }}
        >
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 6 }}>
            <span style={{ fontSize: 11.5, fontWeight: 700, color: "var(--ink-primary)", display: "inline-flex", alignItems: "center", gap: 5 }}>
              <Grid2x2 size={13} color={accentColor} /> 拼板布局与顶刊标号
            </span>
            <button
              type="button"
              className="studio-btn-ghost"
              style={{ height: 24, fontSize: 10.5, padding: "0 8px" }}
              onClick={handleAutoFill}
            >
              一键填入最近素材
            </button>
          </div>

          {/* 3 Layout Buttons */}
          <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 5 }}>
            {LAYOUT_OPTIONS.map((opt) => {
              const active = collageLayout === opt.id;
              return (
                <button
                  key={opt.id}
                  type="button"
                  onClick={() => {
                    setCollageLayout(opt.id);
                    if (activeSlotIdx >= opt.slots) setActiveSlotIdx(0);
                  }}
                  style={{
                    padding: "6px 6px",
                    borderRadius: 7,
                    fontSize: 11,
                    fontWeight: active ? 700 : 500,
                    border: active ? `1.5px solid ${accentColor}` : "1px solid var(--rule-hairline)",
                    background: active ? `${accentColor}12` : "#FFFFFF",
                    color: active ? accentColor : "var(--ink-secondary)",
                    cursor: "pointer",
                  }}
                >
                  {opt.label}
                </button>
              );
            })}
          </div>

          {/* 12 pt Bold Arial Panel Label Controls */}
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8, flexWrap: "wrap", fontSize: 11 }}>
            <label style={{ display: "inline-flex", alignItems: "center", gap: 5, cursor: "pointer", color: "var(--ink-secondary)" }}>
              <input
                type="checkbox"
                checked={showLabels}
                onChange={(e) => setShowLabels(e.target.checked)}
                style={{ accentColor }}
              />
              <span>左上角 12 pt 加粗 Arial 标号</span>
            </label>

            {showLabels && (
              <div style={{ display: "inline-flex", gap: 3, background: "var(--paper-bg)", padding: 2, borderRadius: 6, border: "1px solid var(--rule-hairline)" }}>
                {[
                  { id: "plain" as const, label: "a  b  c  d" },
                  { id: "paren" as const, label: "(a) (b) (c) (d)" },
                ].map((st) => (
                  <button
                    key={st.id}
                    type="button"
                    onClick={() => setLabelStyle(st.id)}
                    style={{
                      padding: "2px 7px",
                      borderRadius: 4,
                      border: "none",
                      fontSize: 10.5,
                      fontWeight: labelStyle === st.id ? 700 : 500,
                      background: labelStyle === st.id ? "#FFFFFF" : "transparent",
                      color: labelStyle === st.id ? accentColor : "var(--ink-muted)",
                      cursor: "pointer",
                    }}
                  >
                    {st.label}
                  </button>
                ))}
              </div>
            )}
          </div>

          {/* Interactive Drop-Target Collage Grid */}
          <div
            style={{
              display: "grid",
              gridTemplateColumns: collageLayout === "2x1" ? "1fr" : "1fr 1fr",
              gap: 8,
              padding: 8,
              background: "var(--paper-bg)",
              borderRadius: 8,
              border: "1px solid var(--rule-hairline)",
            }}
          >
            {visibleSlots.map((slotItem, idx) => {
              const isSelected = activeSlotIdx === idx;
              const isOver = dragOverSlot === idx;
              return (
                <div
                  key={idx}
                  onClick={() => setActiveSlotIdx(idx)}
                  onDragOver={(e) => {
                    e.preventDefault();
                    setDragOverSlot(idx);
                  }}
                  onDragLeave={() => setDragOverSlot(null)}
                  onDrop={(e) => {
                    e.preventDefault();
                    setDragOverSlot(null);
                    const assetId = e.dataTransfer.getData("text/plain");
                    const found = tray.find((t) => t.id === assetId);
                    if (found) assignToSlot(idx, found);
                  }}
                  style={{
                    position: "relative",
                    aspectRatio: collageLayout === "2x1" ? "16 / 9" : "4 / 3",
                    background: "#FFFFFF",
                    borderRadius: 6,
                    border: isOver
                      ? `2px dashed ${accentColor}`
                      : isSelected
                        ? `1.5px solid ${accentColor}`
                        : "1px dashed #CBD5E1",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    overflow: "hidden",
                    cursor: "pointer",
                  }}
                >
                  {showLabels && (
                    <span
                      style={{
                        position: "absolute",
                        top: 4,
                        left: 6,
                        fontFamily: "Arial, sans-serif",
                        fontWeight: 700,
                        fontSize: 12,
                        color: "#111827",
                        background: "rgba(255,255,255,0.85)",
                        padding: "0 3px",
                        borderRadius: 3,
                        zIndex: 2,
                      }}
                    >
                      {formatSlotLabel(idx)}
                    </span>
                  )}

                  {slotItem ? (
                    <>
                      <img
                        src={slotItem.url}
                        alt={slotItem.label}
                        decoding="async"
                        onError={(ev) => {
                          const img = ev.currentTarget;
                          if (slotItem.fallbackUrl && img.src !== slotItem.fallbackUrl && !img.dataset.retried) {
                            img.dataset.retried = "1";
                            img.src = slotItem.fallbackUrl;
                          }
                        }}
                        style={{ width: "100%", height: "100%", objectFit: "contain", padding: 6 }}
                      />
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          clearSlot(idx);
                        }}
                        title="移出此格位"
                        style={{
                          position: "absolute",
                          top: 4,
                          right: 4,
                          width: 20,
                          height: 20,
                          borderRadius: 4,
                          border: "1px solid #E2E8F0",
                          background: "rgba(255,255,255,0.92)",
                          color: "#64748B",
                          display: "flex",
                          alignItems: "center",
                          justifyContent: "center",
                          cursor: "pointer",
                          zIndex: 3,
                        }}
                      >
                        <Trash2 size={11} />
                      </button>
                    </>
                  ) : (
                    <div style={{ textAlign: "center", color: "var(--ink-muted)", fontSize: 10.5, padding: 8 }}>
                      <div style={{ fontWeight: 600, color: isSelected ? accentColor : "var(--ink-secondary)" }}>
                        格位 {formatSlotLabel(idx)}
                      </div>
                      <div style={{ marginTop: 2 }}>点击或拖入下方素材</div>
                    </div>
                  )}
                </div>
              );
            })}
          </div>

          <button
            type="button"
            disabled={composing || filledCount === 0}
            className="studio-btn-dark"
            style={{ width: "100%", height: 34, background: accentColor, fontSize: 12 }}
            onClick={() => void handleCompose()}
          >
            {composing ? <Loader2 size={14} className="spin" /> : <Layers size={14} />}
            {composing ? "正在毫秒对齐拼接 600 DPI 组合图..." : `生成 600 DPI 拼板图（已填 ${filledCount} / ${slotCount} 格）`}
          </button>

          {err && <div style={{ fontSize: 11, color: "#B91C1C" }}>{err}</div>}
        </div>

        {/* Shared Asset Tray (Draggable + Clickable) */}
        <div
          style={{
            background: "#FFFFFF",
            border: "1px solid var(--rule-hairline)",
            borderRadius: 10,
            padding: 10,
            display: "flex",
            flexDirection: "column",
            gap: 8,
          }}
        >
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 6 }}>
            <span style={{ fontSize: 11, fontWeight: 700, color: "var(--ink-primary)" }}>
              拼板素材池（{tray.length} 张 · 拖拽或点击填入格位 {formatSlotLabel(Math.min(activeSlotIdx, slotCount - 1))}）
            </span>
            <button
              type="button"
              className="studio-btn-ghost"
              disabled={uploading}
              style={{ height: 24, fontSize: 10.5, padding: "0 8px" }}
              onClick={() => uploadRef.current?.click()}
            >
              {uploading ? <Loader2 size={10} className="spin" /> : <Upload size={10} />} 上传本地子图
            </button>
            <input
              ref={uploadRef}
              type="file"
              accept="image/*"
              hidden
              onChange={(e) => {
                const f = e.target.files?.[0];
                e.target.value = "";
                if (f) void handleUploadLocal(f);
              }}
            />
          </div>

          {tray.length === 0 ? (
            <div style={{ fontSize: 11, color: "var(--ink-muted)", padding: "10px 6px", textAlign: "center", background: "var(--paper-bg)", borderRadius: 6 }}>
              在「① 图表」生成统计图、「② 洗图」清洗原图或「拆图」保存子图后，素材会自动出现在此处；也可直接上传本地图片。
            </div>
          ) : (
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(88px, 1fr))", gap: 6, maxHeight: 170, overflowY: "auto" }}>
              {tray.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  draggable
                  onDragStart={(e) => {
                    e.dataTransfer.setData("text/plain", item.id);
                  }}
                  onClick={() => assignToSlot(Math.min(activeSlotIdx, slotCount - 1), item)}
                  title={`点击或拖拽填入格位：${item.label}`}
                  style={{
                    padding: 4,
                    borderRadius: 6,
                    border: "1px solid var(--rule-hairline)",
                    background: "#FFFFFF",
                    cursor: "grab",
                    textAlign: "left",
                    display: "flex",
                    flexDirection: "column",
                    gap: 3,
                  }}
                >
                  <div style={{ width: "100%", aspectRatio: "4 / 3", background: "#F8FAFC", borderRadius: 4, overflow: "hidden", display: "flex", alignItems: "center", justifyContent: "center" }}>
                    <img
                      src={item.url}
                      alt={item.label}
                      decoding="async"
                      onError={(ev) => {
                        const img = ev.currentTarget;
                        if (item.fallbackUrl && img.src !== item.fallbackUrl && !img.dataset.retried) {
                          img.dataset.retried = "1";
                          img.src = item.fallbackUrl;
                        }
                      }}
                      style={{ maxWidth: "100%", maxHeight: "100%", objectFit: "contain", display: "block" }}
                    />
                  </div>
                  <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 3 }}>
                    <span style={{ fontSize: 9.5, color: "var(--ink-primary)", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", flex: 1 }}>
                      {item.label}
                    </span>
                    <span style={{ fontSize: 8.5, padding: "1px 4px", borderRadius: 3, background: "var(--paper-bg)", color: accentColor, flexShrink: 0 }}>
                      {SOURCE_BADGE[item.source]}
                    </span>
                  </div>
                </button>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Right Pane: Aligned Multi-Panel Preview & Dual Output (Slide Insert + 600 DPI PNG / Transparent PNG / PDF) */}
      <div
        style={{
          background: "#FFFFFF",
          border: "1px solid var(--rule-hairline)",
          borderRadius: 10,
          padding: 12,
          display: "flex",
          flexDirection: "column",
          gap: 10,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8 }}>
          <span style={{ fontSize: 12, fontWeight: 700, color: "var(--ink-primary)" }}>
            出版级多联拼板成图预览
          </span>
          {result && (
            <span className="font-mono" style={{ fontSize: 10.5, color: "var(--ink-muted)" }}>
              {result.width_px}×{result.height_px} px · {result.dpi} DPI
            </span>
          )}
        </div>

        <div
          style={{
            minHeight: isWide ? 280 : 180,
            background: "#F8FAFC",
            border: "1px solid #E2E8F0",
            borderRadius: 8,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            padding: 10,
            overflow: "hidden",
          }}
        >
          {result?.urls?.preview ? (
            <img
              src={result.urls.preview}
              alt={`Collage ${result.layout}`}
              style={{ maxWidth: "100%", maxHeight: isWide ? 360 : 240, objectFit: "contain", background: "#FFFFFF", boxShadow: "0 2px 10px rgba(15,23,42,0.08)" }}
            />
          ) : (
            <div style={{ textAlign: "center", color: "var(--ink-muted)", fontSize: 11.5, lineHeight: 1.6, maxWidth: 290 }}>
              在左侧选择 <strong style={{ color: "var(--ink-secondary)" }}>1×2 / 2×1 / 2×2</strong> 布局并拖入统计图或文献子图，点击「生成 600 DPI 拼板图」即可自动等高等宽对齐并标注顶刊标号。
            </div>
          )}
        </div>

        {result && (
          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            {hasActiveSlide && onApplyCollageToSlide && (
              <button
                type="button"
                className="studio-btn-dark"
                style={{ width: "100%", height: 34, background: accentColor, fontSize: 12 }}
                onClick={() =>
                  void onApplyCollageToSlide({
                    collageRelPath: result.collage_rel_path,
                    previewUrl: result.urls.preview,
                    layout: result.layout,
                  })
                }
              >
                <Sparkles size={13} /> 一键插入当前幻灯片
              </button>
            )}

            <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 6 }}>
              <a
                href={result.urls.png}
                download={`collage_${result.layout}_600dpi.png`}
                className="studio-btn-ghost"
                style={{ height: 30, fontSize: 11, textDecoration: "none", justifyContent: "center" }}
              >
                <Download size={11} /> 600 DPI PNG
              </a>
              <a
                href={result.urls.png_transparent}
                download={`collage_${result.layout}_transparent.png`}
                className="studio-btn-ghost"
                style={{ height: 30, fontSize: 11, textDecoration: "none", justifyContent: "center" }}
              >
                <Download size={11} /> 透明底 PNG
              </a>
              <a
                href={result.urls.pdf}
                download={`collage_${result.layout}_600dpi.pdf`}
                className="studio-btn-ghost"
                style={{ height: 30, fontSize: 11, textDecoration: "none", justifyContent: "center" }}
              >
                <Download size={11} /> 出版级 PDF
              </a>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
