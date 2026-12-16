import React, { useCallback, useEffect, useState } from "react";
import type {
  GeneratedPaperFigure,
  PaletteInfo,
} from "../types/deckSpec";
import {
  fetchMechanismCapabilities,
  fetchMechanismPresets,
  generateMechanismStudio,
  refineMechanismStudio,
} from "../api/mechanismClient";
import type {
  MechanismCapabilities,
  MechanismPreset,
  MechanismQuickExample,
  MechanismRenderMode,
  MechanismVersion,
} from "../api/mechanismClient";

interface MechanismStudioPanelProps {
  palettes: PaletteInfo[];
  activePaletteId?: string;
  hasActiveSlide: boolean;
  busy: boolean;
  aiConfigSignature?: string;
  onOpenModelSettings?: () => void;
  onInsertFigureToSlide?: (fig: GeneratedPaperFigure, caption?: string) => Promise<void>;
  onCreditsUpdated?: (credits: number) => void;
}

const DEFAULT_PRESETS: MechanismPreset[] = [
  {
    id: "biorender_clean",
    name: "BioRender 极简矢量",
    tag: "期刊首选",
    desc: "柔和低饱和医学配色、平滑细胞膜与分子图标、统一线宽与大留白。",
  },
  {
    id: "blender_3d",
    name: "Blender 3D 剖切",
    tag: "Cycles 光照",
    desc: "高硼硅磨砂玻璃、金属催化微球与三点柔光棚拍立体质感。",
  },
  {
    id: "chemdraw_acs",
    name: "ChemDraw ACS 1996",
    tag: "有机/药化",
    desc: "标准固定键长化学结构式、杂原子高亮、反应式条件与 CDXML 导出。",
  },
  {
    id: "nature_hybrid",
    name: "Nature Reviews 混合",
    tag: "深蓝细线",
    desc: "深海蓝细描边、双面板结构对照与发表级中英双语图注规范。",
  },
];

const SOURCE_LABELS: Record<string, string> = {
  svg: "SVG 矢量原图",
  png: "PNG 高清图",
  pdf: "PDF 印刷稿",
  pptx: "单页 .pptx",
  cdxml: "ChemDraw (.cdxml)",
};

export const MechanismStudioPanel: React.FC<MechanismStudioPanelProps> = ({
  palettes,
  activePaletteId,
  hasActiveSlide,
  busy,
  aiConfigSignature,
  onOpenModelSettings,
  onInsertFigureToSlide,
  onCreditsUpdated,
}) => {
  const [caps, setCaps] = useState<MechanismCapabilities | null>(null);
  const [capsLoading, setCapsLoading] = useState(false);
  const [presets, setPresets] = useState<MechanismPreset[]>(DEFAULT_PRESETS);
  const [examples, setExamples] = useState<MechanismQuickExample[]>([]);

  const [mode, setMode] = useState<Exclude<MechanismRenderMode, "prompt_only">>("svg_llm");
  const [title, setTitle] = useState("");
  const [sourceText, setSourceText] = useState("");
  const [docFile, setDocFile] = useState<File | null>(null);
  const [stylePreset, setStylePreset] = useState("biorender_clean");
  const [canvasAspect, setCanvasAspect] = useState<"16:9" | "4:3" | "1:1">("16:9");
  const [paletteId, setPaletteId] = useState(activePaletteId || palettes[0]?.id || "nature_editorial");
  const [labelMode, setLabelMode] = useState<"short_labels" | "unlabeled_overlay">("short_labels");
  const [transparentBg, setTransparentBg] = useState(false);
  const [customInstruction, setCustomInstruction] = useState("");

  const [sessionId, setSessionId] = useState("");
  const [versions, setVersions] = useState<MechanismVersion[]>([]);
  const [selectedVerIdx, setSelectedVerIdx] = useState<number>(-1);
  const [compiledPromptOnly, setCompiledPromptOnly] = useState<{
    prompt: string;
    legend_zh: string;
    legend_en: string;
  } | null>(null);

  const [refineText, setRefineText] = useState("");
  const [generating, setGenerating] = useState(false);
  const [refining, setRefining] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copiedMsg, setCopiedMsg] = useState<string | null>(null);

  const refreshCapabilities = useCallback(() => {
    setCapsLoading(true);
    fetchMechanismCapabilities()
      .then((c) => setCaps(c))
      .catch(() => {})
      .finally(() => setCapsLoading(false));
  }, []);

  useEffect(() => {
    refreshCapabilities();
  }, [refreshCapabilities, aiConfigSignature]);

  useEffect(() => {
    fetchMechanismPresets()
      .then((res) => {
        if (res.style_presets?.length) setPresets(res.style_presets);
        if (res.quick_examples?.length) setExamples(res.quick_examples);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (activePaletteId) setPaletteId(activePaletteId);
  }, [activePaletteId]);

  const activeVer: MechanismVersion | null =
    selectedVerIdx >= 0 && selectedVerIdx < versions.length
      ? versions[selectedVerIdx]
      : versions.length > 0
        ? versions[versions.length - 1]
        : null;

  const isModeBlocked =
    (mode === "svg_llm" && caps !== null && !caps.text_model_ready) ||
    (mode === "ai_image" && caps !== null && !caps.image_model_ready);

  const runGenerate = async (overrideMode?: MechanismRenderMode) => {
    const targetMode = overrideMode || mode;
    if (!sourceText.trim() && !docFile) {
      setError("请先粘贴机制文案、SMILES 反应式，或上传 Word/PDF/Markdown 文献段落。");
      return;
    }
    setGenerating(true);
    setError(null);
    setCompiledPromptOnly(null);
    try {
      const fd = new FormData();
      if (docFile) fd.append("file", docFile);
      fd.append("mode", targetMode);
      fd.append("text", sourceText);
      fd.append("title", title.trim());
      fd.append("style_preset", stylePreset);
      fd.append("canvas_aspect", canvasAspect);
      fd.append("palette_id", paletteId);
      fd.append("label_mode", labelMode);
      fd.append("transparent_bg", transparentBg ? "true" : "false");
      fd.append("custom_instruction", customInstruction.trim());

      const res = await generateMechanismStudio(fd);
      if (typeof res.billing?.remaining === "number") {
        onCreditsUpdated?.(res.billing.remaining);
      }
      setSessionId(res.session_id);
      if (res.mode === "prompt_only") {
        setCompiledPromptOnly({
          prompt: res.compiled_prompt || "",
          legend_zh: res.legend_zh || "",
          legend_en: res.legend_en || "",
        });
      } else if (res.version) {
        const list = res.versions?.length ? res.versions : [res.version];
        setVersions(list);
        setSelectedVerIdx(list.length - 1);
      }
    } catch (err) {
      setError(String(err));
    } finally {
      setGenerating(false);
    }
  };

  const handleRefine = async () => {
    if (!sessionId || !activeVer || !refineText.trim()) return;
    if (activeVer.mode !== "svg_llm" && activeVer.mode !== "ai_image") return;
    setRefining(true);
    setError(null);
    try {
      const res = await refineMechanismStudio({
        session_id: sessionId,
        mode: activeVer.mode,
        feedback: refineText.trim(),
        base_version_rel_path: activeVer.rel_path,
        base_svg_rel_path: activeVer.svg_rel_path || "",
        title: title.trim() || activeVer.title,
        canvas_aspect: canvasAspect,
        palette_id: paletteId,
        style_preset: stylePreset,
        label_mode: labelMode,
        transparent_bg: transparentBg,
      });
      if (typeof res.billing?.remaining === "number") {
        onCreditsUpdated?.(res.billing.remaining);
      }
      const list = res.versions?.length ? res.versions : [...versions, res.version];
      setVersions(list);
      setSelectedVerIdx(list.length - 1);
      setRefineText("");
    } catch (err) {
      setError(String(err));
    } finally {
      setRefining(false);
    }
  };

  const handleCopy = (label: string, text: string) => {
    navigator.clipboard
      ?.writeText(text)
      .then(() => {
        setCopiedMsg(`已复制${label}`);
        window.setTimeout(() => setCopiedMsg(null), 1800);
      })
      .catch(() => {});
  };

  const handleInsertCurrent = async () => {
    if (!activeVer || !onInsertFigureToSlide) return;
    const rel = activeVer.rel_path || activeVer.svg_rel_path || "";
    const fig: GeneratedPaperFigure = {
      figure_id: activeVer.version_id,
      figure_type: activeVer.mode,
      title: activeVer.title || title || "Mechanism Figure",
      caption: activeVer.legend_zh || activeVer.legend_en || "",
      engine: activeVer.engine,
      width: activeVer.width || 1600,
      height: activeVer.height || 900,
      rel_path: rel,
      png_url: activeVer.png_url || activeVer.svg_url || undefined,
      source_urls: activeVer.source_urls || {},
      prompt_blueprint: activeVer.compiled_prompt || "",
    };
    await onInsertFigureToSlide(fig, activeVer.legend_zh || activeVer.legend_en || activeVer.title);
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
      {/* Live Capability Honesty Bar */}
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          alignItems: "center",
          justifyContent: "space-between",
          gap: 10,
          padding: "10px 14px",
          borderRadius: 10,
          background: "#FFFFFF",
          border: "1px solid rgba(15, 23, 42, 0.08)",
        }}
      >
        <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: 8 }}>
          <span
            style={{
              fontSize: 11.5,
              fontWeight: 600,
              padding: "3px 9px",
              borderRadius: 999,
              background: caps?.text_model_ready ? "#ECFDF5" : "#FEF3C7",
              color: caps?.text_model_ready ? "#065F46" : "#92400E",
              border: caps?.text_model_ready ? "1px solid #A7F3D0" : "1px solid #FDE68A",
            }}
          >
            {caps?.text_model_ready
              ? `文本/SVG 模型：${caps.text_model || caps.text_backend}`
              : "文本/SVG 模型：未连接"}
          </span>

          <span
            style={{
              fontSize: 11.5,
              fontWeight: 600,
              padding: "3px 9px",
              borderRadius: 999,
              background: caps?.image_model_ready ? "#ECFDF5" : "#FEF3C7",
              color: caps?.image_model_ready ? "#065F46" : "#92400E",
              border: caps?.image_model_ready ? "1px solid #A7F3D0" : "1px solid #FDE68A",
            }}
          >
            {caps?.image_model_ready
              ? `生图模型：${caps.image_model || caps.image_backend}`
              : "独立生图模型：未配置"}
          </span>

          <span
            style={{
              fontSize: 11.5,
              fontWeight: 600,
              padding: "3px 9px",
              borderRadius: 999,
              background: "#F1F5F9",
              color: "#334155",
              border: "1px solid #CBD5E1",
            }}
          >
            ChemDraw 本地引擎：{caps?.chemdraw_ready === false ? "未安装 RDKit" : "免费就绪"}
          </span>

          {caps?.svg_rasterizer && (
            <span style={{ fontSize: 11, color: "#64748B" }}>
              光栅器：{caps.svg_rasterizer === "none" ? "仅导出 SVG（线上 Docker 支持 PNG/PDF）" : caps.svg_rasterizer}
            </span>
          )}
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <button
            type="button"
            onClick={refreshCapabilities}
            disabled={capsLoading}
            style={{
              fontSize: 11.5,
              padding: "4px 10px",
              borderRadius: 6,
              border: "1px solid rgba(15,23,42,0.12)",
              background: "#FFFFFF",
              color: "#475569",
              cursor: "pointer",
            }}
          >
            {capsLoading ? "检测中..." : "刷新状态"}
          </button>
          {onOpenModelSettings && (
            <button
              type="button"
              onClick={onOpenModelSettings}
              style={{
                fontSize: 11.5,
                fontWeight: 600,
                padding: "4px 11px",
                borderRadius: 6,
                border: "none",
                background: "#0F172A",
                color: "#FFFFFF",
                cursor: "pointer",
              }}
            >
              配置模型 / API
            </button>
          )}
        </div>
      </div>

      {/* Mode Switcher */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(3, minmax(0, 1fr))", gap: 10 }}>
        {(
          [
            {
              id: "svg_llm" as const,
              title: "全学科矢量机制图",
              badge: caps?.text_model_ready ? "LLM + VLM 自检" : "需配置文本模型",
              desc: "任意学科长文案 -> 纯净学术 SVG / PDF / PPTX，支持文字无重叠多轮精修",
              ready: Boolean(caps?.text_model_ready),
            },
            {
              id: "ai_image" as const,
              title: "高定 AI 机制底图",
              badge: caps?.image_model_ready ? "Seedream 5.5 / NB3 / GPT-Image" : "需配置生图模型",
              desc: "BioRender / Blender 3D 光影质感底图与无字结构底板，支持局部对谈修图",
              ready: Boolean(caps?.image_model_ready),
            },
            {
              id: "chemdraw_local" as const,
              title: "ChemDraw 化学结构与反应",
              badge: "100% 免费本地",
              desc: "SMILES / 反应式 (>>) 直出 ACS 1996 矢量 SVG、PNG、PDF、.cdxml",
              ready: caps?.chemdraw_ready !== false,
            },
          ]
        ).map((m) => {
          const active = mode === m.id;
          return (
            <button
              key={m.id}
              type="button"
              onClick={() => {
                setMode(m.id);
                setError(null);
              }}
              style={{
                textAlign: "left",
                padding: "11px 13px",
                borderRadius: 10,
                cursor: "pointer",
                background: active ? "#FFFFFF" : "#F8FAFC",
                border: active ? "1.5px solid #0F172A" : "1px solid rgba(15, 23, 42, 0.08)",
                boxShadow: active ? "0 6px 18px rgba(15, 23, 42, 0.06)" : "none",
              }}
            >
              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 6 }}>
                <span style={{ fontSize: 13, fontWeight: 700, color: "#0F172A" }}>{m.title}</span>
                <span
                  style={{
                    fontSize: 10.5,
                    fontWeight: 600,
                    padding: "2px 7px",
                    borderRadius: 999,
                    background: m.ready ? "#ECFDF5" : "#FEF3C7",
                    color: m.ready ? "#047857" : "#92400E",
                  }}
                >
                  {m.badge}
                </span>
              </div>
              <div style={{ fontSize: 11.5, color: "#64748B", marginTop: 4, lineHeight: 1.45 }}>
                {m.desc}
              </div>
            </button>
          );
        })}
      </div>

      {/* Main Split Workspace */}
      <div style={{ display: "grid", gridTemplateColumns: "minmax(340px, 430px) minmax(0, 1fr)", gap: 14, alignItems: "start" }}>
        {/* Left Control Column */}
        <div
          style={{
            background: "#FFFFFF",
            borderRadius: 12,
            border: "1px solid rgba(15, 23, 42, 0.08)",
            padding: 15,
            display: "flex",
            flexDirection: "column",
            gap: 12,
          }}
        >
          {/* Quick Cross-Disciplinary Examples */}
          {examples.length > 0 && (
            <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
              <div style={{ fontSize: 11.5, fontWeight: 700, color: "#334155" }}>跨学科一键示例</div>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
                {examples.map((ex) => (
                  <button
                    key={ex.id}
                    type="button"
                    onClick={() => {
                      setTitle(ex.title);
                      setSourceText(ex.text);
                      setStylePreset(ex.style_preset || "biorender_clean");
                      if (ex.style_preset === "chemdraw_acs") {
                        setMode("chemdraw_local");
                      }
                      setError(null);
                    }}
                    style={{
                      fontSize: 11,
                      padding: "4px 9px",
                      borderRadius: 6,
                      border: "1px solid #E2E8F0",
                      background: "#F8FAFC",
                      color: "#1E293B",
                      cursor: "pointer",
                    }}
                  >
                    {ex.label}
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* File + Text Input */}
          <label style={{ display: "flex", flexDirection: "column", gap: 4 }}>
            <span style={{ fontSize: 11.5, fontWeight: 700, color: "#334155" }}>机制图标题（选填）</span>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="例如：KRAS-G12C 共价抑制剂阻断 MAPK 信号通路"
              style={{
                padding: "8px 10px",
                borderRadius: 7,
                border: "1px solid #CBD5E1",
                fontSize: 12.5,
                color: "#0F172A",
              }}
            />
          </label>

          <div style={{ display: "flex", flexDirection: "column", gap: 5 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <span style={{ fontSize: 11.5, fontWeight: 700, color: "#334155" }}>
                {mode === "chemdraw_local" ? "反应式 / SMILES 或文献片段" : "论文机理描述 / 实验方法文案"}
              </span>
              <label
                style={{
                  fontSize: 11,
                  color: "#2563EB",
                  cursor: "pointer",
                  fontWeight: 600,
                }}
              >
                {docFile ? `已选：${docFile.name}` : "上传 Word / PDF / MD"}
                <input
                  type="file"
                  accept=".txt,.md,.docx,.pdf"
                  style={{ display: "none" }}
                  onChange={(e) => setDocFile(e.target.files?.[0] || null)}
                />
              </label>
            </div>
            <textarea
              value={sourceText}
              onChange={(e) => setSourceText(e.target.value)}
              rows={6}
              placeholder={
                mode === "chemdraw_local"
                  ? "输入分子 SMILES 或反应式 (>>) ，例如：\nCOc1ccc(Br)cc1.C1COCCN1>>COc1ccc(N2CCOCC2)cc1\n也可直接在文中嵌入 SMILES，系统会自动抽取。"
                  : "粘贴任意学科论文的机制段落（药物作用机制、钙钛矿界面钝化、催化循环、Transformer/MoE 模型结构等），越具体越好。"
              }
              style={{
                width: "100%",
                padding: "9px 10px",
                borderRadius: 8,
                border: "1px solid #CBD5E1",
                fontSize: 12.5,
                lineHeight: 1.55,
                color: "#0F172A",
                resize: "vertical",
                fontFamily: mode === "chemdraw_local" ? "var(--font-mono)" : "inherit",
              }}
            />
          </div>

          {/* Style, Aspect, Palette, Label Controls */}
          {mode !== "chemdraw_local" && (
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
              <label style={{ display: "flex", flexDirection: "column", gap: 3 }}>
                <span style={{ fontSize: 11, fontWeight: 600, color: "#475569" }}>视觉风格母版</span>
                <select
                  value={stylePreset}
                  onChange={(e) => setStylePreset(e.target.value)}
                  style={{ padding: "6px 8px", borderRadius: 6, border: "1px solid #CBD5E1", fontSize: 12 }}
                >
                  {presets.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name} · {p.tag}
                    </option>
                  ))}
                </select>
              </label>

              <label style={{ display: "flex", flexDirection: "column", gap: 3 }}>
                <span style={{ fontSize: 11, fontWeight: 600, color: "#475569" }}>画布比例</span>
                <select
                  value={canvasAspect}
                  onChange={(e) => setCanvasAspect(e.target.value as "16:9" | "4:3" | "1:1")}
                  style={{ padding: "6px 8px", borderRadius: 6, border: "1px solid #CBD5E1", fontSize: 12 }}
                >
                  <option value="16:9">16:9（汇报/Graphic Abstract）</option>
                  <option value="4:3">4:3（标准机制版面）</option>
                  <option value="1:1">1:1（正方形摘要图）</option>
                </select>
              </label>

              <label style={{ display: "flex", flexDirection: "column", gap: 3 }}>
                <span style={{ fontSize: 11, fontWeight: 600, color: "#475569" }}>期刊色板</span>
                <select
                  value={paletteId}
                  onChange={(e) => setPaletteId(e.target.value)}
                  style={{ padding: "6px 8px", borderRadius: 6, border: "1px solid #CBD5E1", fontSize: 12 }}
                >
                  {palettes.map((pal) => (
                    <option key={pal.id} value={pal.id}>
                      {pal.name}
                    </option>
                  ))}
                </select>
              </label>

              <label style={{ display: "flex", flexDirection: "column", gap: 3 }}>
                <span style={{ fontSize: 11, fontWeight: 600, color: "#475569" }}>文字标签模式</span>
                <select
                  value={labelMode}
                  onChange={(e) => setLabelMode(e.target.value as "short_labels" | "unlabeled_overlay")}
                  style={{ padding: "6px 8px", borderRadius: 6, border: "1px solid #CBD5E1", fontSize: 12 }}
                >
                  <option value="short_labels">精简专业短标签（推荐）</option>
                  <option value="unlabeled_overlay">完全无字底图（便于 PPT/AI 自标）</option>
                </select>
              </label>
            </div>
          )}

          {mode === "ai_image" && (
            <label style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 12, color: "#334155" }}>
              <input
                type="checkbox"
                checked={transparentBg}
                onChange={(e) => setTransparentBg(e.target.checked)}
              />
              尝试纯白/透明背景输出（便于贴入 PPT）
            </label>
          )}

          <label style={{ display: "flex", flexDirection: "column", gap: 3 }}>
            <span style={{ fontSize: 11, fontWeight: 600, color: "#475569" }}>补充构图 / 配色指令（选填）</span>
            <input
              type="text"
              value={customInstruction}
              onChange={(e) => setCustomInstruction(e.target.value)}
              placeholder="例如：突出线粒体受损后的 ROS 爆发与细胞焦亡对比"
              style={{ padding: "7px 9px", borderRadius: 7, border: "1px solid #CBD5E1", fontSize: 12 }}
            />
          </label>

          {/* Honest Gating Card OR Action Button */}
          {isModeBlocked ? (
            <div
              style={{
                padding: "13px 14px",
                borderRadius: 10,
                background: "#FFFBEB",
                border: "1px solid #FCD34D",
                display: "flex",
                flexDirection: "column",
                gap: 8,
              }}
            >
              <div style={{ fontSize: 12.5, fontWeight: 700, color: "#92400E" }}>
                {mode === "svg_llm"
                  ? "当前未配置文本大模型，无法生成跨学科 SVG 机制图"
                  : "当前未配置独立生图模型，无法直接渲染 AI 机制底图"}
              </div>
              <div style={{ fontSize: 11.5, color: "#78350F", lineHeight: 1.5 }}>
                {mode === "svg_llm"
                  ? "为避免生成失真或套模板的假图，全学科矢量机制图要求连接可用的文本/多模态模型（如 Gemini 4、Claude 5.5、GPT-6、DeepSeek V4.1 或 Qwen3.8）。"
                  : "高定视觉底图需在「配置模型 / API -> 独立生图通道」中填写 Seedream 5.5 / Nano Banana 3 / GPT-Image 2.6 的 Key。"}
              </div>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
                {onOpenModelSettings && (
                  <button
                    type="button"
                    onClick={onOpenModelSettings}
                    style={{
                      padding: "6px 12px",
                      borderRadius: 7,
                      border: "none",
                      background: "#0F172A",
                      color: "#FFFFFF",
                      fontSize: 12,
                      fontWeight: 600,
                      cursor: "pointer",
                    }}
                  >
                    前往配置模型 →
                  </button>
                )}
                {mode === "ai_image" && (
                  <button
                    type="button"
                    disabled={generating}
                    onClick={() => runGenerate("prompt_only")}
                    style={{
                      padding: "6px 12px",
                      borderRadius: 7,
                      border: "1px solid #CBD5E1",
                      background: "#FFFFFF",
                      color: "#0F172A",
                      fontSize: 12,
                      fontWeight: 600,
                      cursor: generating ? "wait" : "pointer",
                    }}
                  >
                    仅免费编译生图 Prompt
                  </button>
                )}
                <button
                  type="button"
                  onClick={() => setMode("chemdraw_local")}
                  style={{
                    padding: "6px 12px",
                    borderRadius: 7,
                    border: "1px solid #CBD5E1",
                    background: "#FFFFFF",
                    color: "#334155",
                    fontSize: 12,
                    cursor: "pointer",
                  }}
                >
                  切到免费 ChemDraw 本地绘图
                </button>
              </div>
            </div>
          ) : (
            <button
              type="button"
              disabled={generating || busy}
              onClick={() => runGenerate()}
              style={{
                padding: "10px 16px",
                borderRadius: 9,
                border: "none",
                background: generating ? "#64748B" : "#0F172A",
                color: "#FFFFFF",
                fontSize: 13,
                fontWeight: 700,
                cursor: generating ? "wait" : "pointer",
              }}
            >
              {generating
                ? mode === "svg_llm"
                  ? "正在构建跨学科矢量机制图并自检..."
                  : mode === "ai_image"
                    ? "正在调用 AI 生图引擎..."
                    : "正在局部渲染 ACS ChemDraw 图形..."
                : mode === "svg_llm"
                  ? "生成跨学科矢量机制图 (SVG)"
                  : mode === "ai_image"
                    ? "生成 AI 高定机制底图"
                    : "生成 ChemDraw 分子 / 反应图 (免费)"}
            </button>
          )}

          {error && (
            <div
              style={{
                padding: "9px 11px",
                borderRadius: 8,
                background: "#FEF2F2",
                border: "1px solid #FECACA",
                color: "#991B1B",
                fontSize: 12,
                lineHeight: 1.45,
              }}
            >
              {error}
            </div>
          )}
        </div>

        {/* Right Preview & Multi-Round Refinement Column */}
        <div
          style={{
            background: "#FFFFFF",
            borderRadius: 12,
            border: "1px solid rgba(15, 23, 42, 0.08)",
            padding: 16,
            minHeight: 480,
            display: "flex",
            flexDirection: "column",
            gap: 12,
          }}
        >
          {copiedMsg && (
            <div style={{ fontSize: 11.5, color: "#047857", fontWeight: 600 }}>{copiedMsg}</div>
          )}

          {compiledPromptOnly && (
            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <span style={{ fontSize: 13.5, fontWeight: 700, color: "#0F172A" }}>
                  已编译科研绘生图 Prompt（可复制到外部 Seedream / Nano Banana / Midjourney）
                </span>
                <button
                  type="button"
                  onClick={() => handleCopy("生图 Prompt", compiledPromptOnly.prompt)}
                  style={{
                    padding: "4px 10px",
                    borderRadius: 6,
                    border: "1px solid #CBD5E1",
                    background: "#F8FAFC",
                    fontSize: 11.5,
                    cursor: "pointer",
                  }}
                >
                  复制英文 Prompt
                </button>
              </div>
              <pre
                style={{
                  margin: 0,
                  padding: 12,
                  borderRadius: 8,
                  background: "#F8FAFC",
                  border: "1px solid #E2E8F0",
                  fontSize: 12,
                  lineHeight: 1.55,
                  whiteSpace: "pre-wrap",
                  color: "#1E293B",
                }}
              >
                {compiledPromptOnly.prompt}
              </pre>
            </div>
          )}

          {!activeVer && !compiledPromptOnly && (
            <div
              style={{
                flex: 1,
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                justifyContent: "center",
                textAlign: "center",
                padding: "42px 24px",
                color: "#64748B",
                gap: 8,
              }}
            >
              <div style={{ fontSize: 14, fontWeight: 700, color: "#334155" }}>
                机制图与分子反应画布就绪
              </div>
              <div style={{ fontSize: 12, maxWidth: 460, lineHeight: 1.6 }}>
                左侧支持任一学科论文段落生成纯净 SVG 矢量机制图、Seedream 5.5 / Nano Banana 3 高定底图，或 100% 免费的本地 RDKit ChemDraw ACS 反应式。
              </div>
            </div>
          )}

          {activeVer && (
            <>
              {/* Version & Engine Header */}
              <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", justifyContent: "space-between", gap: 8 }}>
                <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
                  {versions.map((v, idx) => {
                    const isSel = v.version_id === activeVer.version_id;
                    return (
                      <button
                        key={v.version_id}
                        type="button"
                        onClick={() => setSelectedVerIdx(idx)}
                        style={{
                          padding: "4px 10px",
                          borderRadius: 999,
                          fontSize: 11.5,
                          fontWeight: 700,
                          cursor: "pointer",
                          border: isSel ? "1.5px solid #0F172A" : "1px solid #CBD5E1",
                          background: isSel ? "#0F172A" : "#FFFFFF",
                          color: isSel ? "#FFFFFF" : "#334155",
                        }}
                      >
                        v{v.version_no}
                      </button>
                    );
                  })}
                  <span style={{ fontSize: 11.5, color: "#64748B" }}>{activeVer.engine}</span>
                  {typeof activeVer.critic_score === "number" && (
                    <span
                      style={{
                        fontSize: 11,
                        fontWeight: 600,
                        padding: "2px 8px",
                        borderRadius: 999,
                        background: "#ECFDF5",
                        color: "#065F46",
                      }}
                    >
                      视觉质检 {activeVer.critic_score}/10{activeVer.repaired ? " · 已自动修复" : ""}
                    </span>
                  )}
                </div>

                <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
                  {Object.entries(activeVer.source_urls || {}).map(([fmt, url]) => (
                    <a
                      key={fmt}
                      href={url}
                      download
                      target="_blank"
                      rel="noreferrer"
                      style={{
                        fontSize: 11.5,
                        fontWeight: 600,
                        padding: "4px 10px",
                        borderRadius: 6,
                        border: "1px solid #CBD5E1",
                        background: "#F8FAFC",
                        color: "#0F172A",
                        textDecoration: "none",
                      }}
                    >
                      下载 {SOURCE_LABELS[fmt] || fmt.toUpperCase()}
                    </a>
                  ))}
                  {hasActiveSlide && Boolean(onInsertFigureToSlide) && (
                    <button
                      type="button"
                      disabled={busy}
                      onClick={handleInsertCurrent}
                      style={{
                        fontSize: 11.5,
                        fontWeight: 700,
                        padding: "5px 12px",
                        borderRadius: 6,
                        border: "none",
                        background: "#2563EB",
                        color: "#FFFFFF",
                        cursor: busy ? "wait" : "pointer",
                      }}
                    >
                      插入当前 PPT 页
                    </button>
                  )}
                </div>
              </div>

              {/* Graphic Canvas */}
              <div
                style={{
                  borderRadius: 10,
                  border: "1px solid #E2E8F0",
                  background: "#FAFBFD",
                  padding: 10,
                  display: "flex",
                  justifyContent: "center",
                  alignItems: "center",
                  minHeight: 320,
                }}
              >
                {activeVer.preview_url || activeVer.png_url || activeVer.svg_url ? (
                  <img
                    src={activeVer.preview_url || activeVer.png_url || activeVer.svg_url || ""}
                    alt={activeVer.title || "Mechanism Preview"}
                    style={{ maxWidth: "100%", maxHeight: 460, objectFit: "contain", borderRadius: 6 }}
                  />
                ) : (
                  <span style={{ fontSize: 12, color: "#64748B" }}>暂无预览文件，请使用上方导出链接。</span>
                )}
              </div>

              {/* Multi-Round Refinement Bar */}
              {(activeVer.mode === "svg_llm" || activeVer.mode === "ai_image") && (
                <div style={{ display: "flex", gap: 8 }}>
                  <input
                    type="text"
                    value={refineText}
                    onChange={(e) => setRefineText(e.target.value)}
                    placeholder="多轮对话微调：例如“把磷酸化修饰符号改为琥珀色”或“放大线粒体箭头与文字间距”"
                    style={{
                      flex: 1,
                      padding: "8px 11px",
                      borderRadius: 8,
                      border: "1px solid #CBD5E1",
                      fontSize: 12.5,
                    }}
                  />
                  <button
                    type="button"
                    disabled={refining || !refineText.trim()}
                    onClick={handleRefine}
                    style={{
                      padding: "8px 14px",
                      borderRadius: 8,
                      border: "none",
                      background: refining || !refineText.trim() ? "#94A3B8" : "#0F172A",
                      color: "#FFFFFF",
                      fontSize: 12.5,
                      fontWeight: 700,
                      cursor: refining ? "wait" : "pointer",
                    }}
                  >
                    {refining ? "精修中..." : "多轮精修"}
                  </button>
                </div>
              )}

              {/* Bilingual Legends & QA Notes */}
              {(activeVer.legend_zh || activeVer.legend_en || activeVer.qa_notes?.length > 0) && (
                <div
                  style={{
                    padding: 12,
                    borderRadius: 8,
                    background: "#F8FAFC",
                    border: "1px solid #E2E8F0",
                    display: "flex",
                    flexDirection: "column",
                    gap: 6,
                    fontSize: 12,
                    color: "#334155",
                  }}
                >
                  {activeVer.legend_zh && (
                    <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
                      <span>
                        <strong>中文图注：</strong>
                        {activeVer.legend_zh}
                      </span>
                      <button
                        type="button"
                        onClick={() => handleCopy("中文图注", activeVer.legend_zh || "")}
                        style={{
                          flexShrink: 0,
                          fontSize: 11,
                          padding: "2px 8px",
                          borderRadius: 5,
                          border: "1px solid #CBD5E1",
                          background: "#FFFFFF",
                          cursor: "pointer",
                        }}
                      >
                        复制
                      </button>
                    </div>
                  )}
                  {activeVer.legend_en && (
                    <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
                      <span>
                        <strong>Figure Legend：</strong>
                        {activeVer.legend_en}
                      </span>
                      <button
                        type="button"
                        onClick={() => handleCopy("英文 Legend", activeVer.legend_en || "")}
                        style={{
                          flexShrink: 0,
                          fontSize: 11,
                          padding: "2px 8px",
                          borderRadius: 5,
                          border: "1px solid #CBD5E1",
                          background: "#FFFFFF",
                          cursor: "pointer",
                        }}
                      >
                        复制
                      </button>
                    </div>
                  )}
                  {activeVer.qa_notes?.length > 0 && (
                    <div style={{ fontSize: 11, color: "#64748B", marginTop: 2 }}>
                      {activeVer.qa_notes.join(" · ")}
                    </div>
                  )}
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
};
