import React, { useCallback, useEffect, useRef, useState } from "react";
import { pickLoadingQuip, recordResearchMilestone } from "../utils/researchCompanion";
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

interface BuiltInSamplePreview {
  svgUrl: string;
  aiUrl: string;
  title: string;
  legend_zh: string;
  legend_en: string;
}

const BUILT_IN_SAMPLE_PREVIEWS: Record<string, BuiltInSamplePreview> = {
  kras_sotorasib: {
    svgUrl: "/mechanism-samples/kras_sotorasib_svg.svg",
    aiUrl: "/mechanism-samples/kras_sotorasib_ai.jpg",
    title: "Sotorasib 共价抑制 KRAS G12C 阻断 MAPK 增殖信号",
    legend_zh: "图注：Sotorasib 共价锁定 KRAS G12C Switch-II 口袋于非活性 GDP 态，阻断 RAF-MEK-ERK 级联磷酸化与核内 MYC/Cyclin D1 转录，诱导 G1 期阻滞与细胞凋亡。",
    legend_en: "Figure Legend. Sotorasib covalently locks KRAS G12C in its inactive GDP-bound state, suppressing RAF-MEK-ERK signaling and inducing G1 cell-cycle arrest.",
  },
  perovskite_passivation: {
    svgUrl: "/mechanism-samples/perovskite_passivation_svg.svg",
    aiUrl: "/mechanism-samples/perovskite_passivation_ai.jpg",
    title: "自组装分子单层钝化钙钛矿晶界缺陷与能带对齐传输机理",
    legend_zh: "图注：双亲性膦酸 SAM 锚定 NiOx 表面并配位钙钛矿底部未配位 Pb2+ 空位，实现界面能级对齐并抑制非辐射复合，器件 PCE 由 22.4% 提升至 25.8%。",
    legend_en: "Figure Legend. Amphiphilic phosphonic-acid SAM bridges NiOx and undercoordinated Pb2+ sites, aligning interfacial energy levels and boosting PCE from 22.4% to 25.8%.",
  },
  multimodal_moe_arch: {
    svgUrl: "/mechanism-samples/multimodal_moe_arch_svg.svg",
    aiUrl: "/mechanism-samples/multimodal_moe_arch_ai.jpg",
    title: "跨模态稀疏门控混合专家（Sparse MoE）动态路由推理架构",
    legend_zh: "图注：ViT 视觉与语义 Token 经 Top-2 门控路由器动态分配至专精专家与共享底层，配合负载均衡损失与跨注意力残差融合输出多模态结构化决策。",
    legend_en: "Figure Legend. Multimodal Sparse MoE architecture using Top-2 dynamic gating, load-balancing auxiliary loss, and cross-attention residual fusion.",
  },
};

const DEFAULT_PRESETS: MechanismPreset[] = [
  {
    id: "biorender_clean",
    name: "BioRender 极简矢量",
    tag: "期刊首选",
    desc: "柔和医学配色、平滑细胞膜与统一线宽。",
  },
  {
    id: "blender_3d",
    name: "Blender 3D 剖切",
    tag: "立体质感",
    desc: "磨砂玻璃、晶体层叠与三点柔光棚拍立体感。",
  },
  {
    id: "chemdraw_acs",
    name: "ChemDraw ACS 1996",
    tag: "有机/药化",
    desc: "标准固定键长结构式、反应条件与 .cdxml 导出。",
  },
  {
    id: "nature_hybrid",
    name: "Nature Reviews 混合",
    tag: "深蓝细线",
    desc: "双面板架构对照与顶刊双语图注规范。",
  },
];

const SOURCE_LABELS: Record<string, string> = {
  svg: "SVG 矢量",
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

  const [samplePreviewId, setSamplePreviewId] = useState<string | null>(null);
  const [showModelGate, setShowModelGate] = useState(false);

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

  const [svgEditOpen, setSvgEditOpen] = useState(false);
  const [svgEditLoading, setSvgEditLoading] = useState(false);
  const [svgTextNodes, setSvgTextNodes] = useState<Array<{ idx: number; text: string }>>([]);
  const [svgEditedUrl, setSvgEditedUrl] = useState<string | null>(null);
  const svgDocRef = useRef<Document | null>(null);
  const svgElsRef = useRef<Element[]>([]);
  const svgBlobUrlRef = useRef<string | null>(null);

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

  useEffect(() => {
    setSvgEditOpen(false);
    setSvgTextNodes([]);
    svgDocRef.current = null;
    svgElsRef.current = [];
    if (svgBlobUrlRef.current) {
      URL.revokeObjectURL(svgBlobUrlRef.current);
      svgBlobUrlRef.current = null;
    }
    setSvgEditedUrl(null);
  }, [activeVer?.version_id]);

  useEffect(() => {
    return () => {
      if (svgBlobUrlRef.current) {
        URL.revokeObjectURL(svgBlobUrlRef.current);
      }
    };
  }, []);

  const handleToggleSvgEditor = async () => {
    if (svgEditOpen) {
      setSvgEditOpen(false);
      return;
    }
    if (!activeVer?.svg_url) return;
    if (svgDocRef.current && svgElsRef.current.length > 0) {
      setSvgEditOpen(true);
      return;
    }
    setSvgEditLoading(true);
    setError(null);
    try {
      const resp = await fetch(activeVer.svg_url);
      if (!resp.ok) throw new Error(`读取 SVG 失败 (${resp.status})`);
      const xml = await resp.text();
      const parser = new DOMParser();
      const doc = parser.parseFromString(xml, "image/svg+xml");
      const allTexts = Array.from(doc.getElementsByTagName("text")).filter((el) => {
        const raw = (el.textContent || "").trim();
        return raw.length > 0;
      });
      svgDocRef.current = doc;
      svgElsRef.current = allTexts;
      setSvgTextNodes(
        allTexts.map((el, idx) => ({
          idx,
          text: (el.textContent || "").replace(/\s+/g, " ").trim(),
        })),
      );
      setSvgEditOpen(true);
    } catch (e) {
      setError(`SVG 轻编辑加载失败：${String(e)}`);
    } finally {
      setSvgEditLoading(false);
    }
  };

  const handleSvgTextChange = (idx: number, nextVal: string) => {
    const el = svgElsRef.current[idx];
    const doc = svgDocRef.current;
    if (!el || !doc) return;
    const tspan = el.getElementsByTagName("tspan")[0];
    if (tspan && el.childNodes.length === 1) {
      tspan.textContent = nextVal;
    } else {
      el.textContent = nextVal;
    }
    setSvgTextNodes((prev) => prev.map((it) => (it.idx === idx ? { ...it, text: nextVal } : it)));
    const serialized = new XMLSerializer().serializeToString(doc);
    const nextUrl = URL.createObjectURL(new Blob([serialized], { type: "image/svg+xml;charset=utf-8" }));
    if (svgBlobUrlRef.current) {
      URL.revokeObjectURL(svgBlobUrlRef.current);
    }
    svgBlobUrlRef.current = nextUrl;
    setSvgEditedUrl(nextUrl);
  };

  const handleDownloadEditedSvg = () => {
    if (!svgEditedUrl) return;
    const a = document.createElement("a");
    a.href = svgEditedUrl;
    a.download = `mechanism_v${activeVer?.version_no || 1}_edited.svg`;
    document.body.appendChild(a);
    a.click();
    a.remove();
  };

  const handleCopyMoleculeTable = () => {
    const mols = activeVer?.molecules || [];
    if (!mols.length) return;
    const lines = [
      "| 分子 | 分子式 | MW | cLogP | TPSA | HBD/HBA | QED | Lipinski |",
      "| :--- | :--- | ---: | ---: | ---: | :---: | ---: | :---: |",
      ...mols.map(
        (m) =>
          `| ${m.name || m.smiles} | ${m.formula || "-"} | ${(m.mw ?? 0).toFixed(1)} | ${(m.clogp ?? 0).toFixed(2)} | ${(m.tpsa ?? 0).toFixed(1)} | ${m.hbd ?? 0}/${m.hba ?? 0} | ${(m.qed ?? 0).toFixed(2)} | ${m.lipinski_pass ? "通过" : `违规 ${m.lipinski_violations ?? 0}`} |`,
      ),
    ];
    handleCopy("成药性 Markdown 表格", lines.join("\n"));
  };

  const isModeBlocked =
    (mode === "svg_llm" && caps !== null && !caps.text_model_ready) ||
    (mode === "ai_image" && caps !== null && !caps.image_model_ready);

  const activeSample =
    samplePreviewId && mode !== "chemdraw_local"
      ? BUILT_IN_SAMPLE_PREVIEWS[samplePreviewId] || null
      : null;

  const runGenerate = async (overrideMode?: MechanismRenderMode) => {
    const targetMode = overrideMode || mode;
    if (!sourceText.trim() && !docFile) {
      setError("请先粘贴机制文案、反应式 SMILES，或上传 Word/PDF/Markdown 文献片段。");
      return;
    }

    if (
      (targetMode === "svg_llm" && caps !== null && !caps.text_model_ready) ||
      (targetMode === "ai_image" && caps !== null && !caps.image_model_ready)
    ) {
      setError(null);
      setShowModelGate(true);
      return;
    }

    setGenerating(true);
    setError(null);
    setShowModelGate(false);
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
        recordResearchMilestone(
          res.mode === "chemdraw_local" ? "chemdraw" : "mechanism",
          res.version.title || title.trim(),
          {
            previewUrl: res.version.preview_url || res.version.png_url || undefined,
            fileUrl:
              res.version.source_urls?.pptx ||
              res.version.source_urls?.pdf ||
              res.version.source_urls?.cdxml ||
              res.version.png_url ||
              undefined,
          },
        );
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
      {/* Compact Capability Status Bar (Desktop) */}
      <div
        className="mech-cap-full"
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
              ? `文本模型：${caps.text_model || caps.text_backend}`
              : "文本模型：未配置"}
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
              : "生图模型：未配置"}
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
            ChemDraw：{caps?.chemdraw_ready === false ? "未安装 RDKit" : "免费就绪"}
          </span>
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

      {/* Sleek 1-Line Mobile Capability Pill */}
      <div
        className="mech-cap-compact"
        style={{
          alignItems: "center",
          justifyContent: "space-between",
          gap: 8,
          padding: "8px 12px",
          borderRadius: 12,
          background: "#FFFFFF",
          border: "1px solid rgba(15, 23, 42, 0.07)",
          boxShadow: "0 4px 12px -8px rgba(15, 23, 42, 0.08)",
          fontSize: 12,
        }}
      >
        <span style={{ display: "inline-flex", alignItems: "center", gap: 6, color: "#334155", fontWeight: 500, minWidth: 0, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
          <span style={{ width: 6, height: 6, borderRadius: 99, background: "#10B981", flexShrink: 0 }} />
          ChemDraw 免费 · {caps?.text_model_ready ? "模型已连" : "可配模型"}
        </span>
        {onOpenModelSettings && (
          <button
            type="button"
            onClick={onOpenModelSettings}
            style={{
              border: "none",
              background: "#F1F5F9",
              color: "#0F172A",
              fontSize: 11.5,
              fontWeight: 600,
              padding: "4px 10px",
              borderRadius: 999,
              flexShrink: 0,
              cursor: "pointer",
            }}
          >
            配置 API →
          </button>
        )}
      </div>

      {/* 3 Mode Switcher */}
      <div className="mech-mode-grid">
        {(
          [
            {
              id: "svg_llm" as const,
              title: "全学科矢量机制图",
              shortTitle: "矢量机制图",
              badge: caps?.text_model_ready ? "已就绪" : "需文本模型",
              desc: "任意学科文案直出可编辑 SVG / PDF / PPTX，支持多轮精修。",
              ready: Boolean(caps?.text_model_ready),
            },
            {
              id: "ai_image" as const,
              title: "高定 AI 机制底图",
              shortTitle: "AI 机制图",
              badge: caps?.image_model_ready ? "已就绪" : "需生图模型",
              desc: "一键渲染 BioRender / Blender 3D 质感底图，支持无字底板与局部改图。",
              ready: Boolean(caps?.image_model_ready),
            },
            {
              id: "chemdraw_local" as const,
              title: "ChemDraw 结构与反应",
              shortTitle: "ChemDraw",
              badge: "免费本地",
              desc: "支持中文括号 SMILES 与反应式，本地免费直出 ACS 1996 矢量与 .cdxml。",
              ready: caps?.chemdraw_ready !== false,
            },
          ]
        ).map((m) => {
          const active = mode === m.id;
          return (
            <button
              key={m.id}
              type="button"
              className={`mech-mode-card ${active ? "is-active" : ""}`}
              onClick={() => {
                setMode(m.id);
                setError(null);
                setShowModelGate(false);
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
              <div className="mech-mode-card-head" style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 6 }}>
                <span className="desktop-only-label" style={{ fontSize: 13, fontWeight: 700, color: "#0F172A" }}>{m.title}</span>
                <span className="mobile-only-label" style={{ fontSize: 12, fontWeight: active ? 700 : 600, color: active ? "#0F172A" : "#475569", whiteSpace: "nowrap" }}>
                  {m.shortTitle}
                </span>
                <span
                  className="mobile-only-dot"
                  style={{ background: m.ready ? "#10B981" : "#F59E0B" }}
                />
                <span
                  className="mobile-hide"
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
              <div className="mech-mode-desc" style={{ fontSize: 11.5, color: "#64748B", marginTop: 4, lineHeight: 1.45 }}>
                {m.desc}
              </div>
            </button>
          );
        })}
      </div>

      {/* Main Split Workspace */}
      <div className="mech-split-grid">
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
                {examples.map((ex) => {
                  const selectedEx = samplePreviewId === ex.id;
                  return (
                    <button
                      key={ex.id}
                      type="button"
                      onClick={() => {
                        setTitle(ex.title);
                        setSourceText(ex.text);
                        setStylePreset(ex.style_preset || "biorender_clean");
                        setError(null);
                        setShowModelGate(false);
                        setCompiledPromptOnly(null);
                        if (ex.style_preset === "chemdraw_acs") {
                          setMode("chemdraw_local");
                          setSamplePreviewId(null);
                        } else {
                          if (mode === "chemdraw_local") {
                            setMode("svg_llm");
                          }
                          setSamplePreviewId(ex.id);
                        }
                      }}
                      style={{
                        fontSize: 11,
                        padding: "4px 9px",
                        borderRadius: 6,
                        border: selectedEx ? "1px solid #0F172A" : "1px solid #E2E8F0",
                        background: selectedEx ? "#0F172A" : "#F8FAFC",
                        color: selectedEx ? "#FFFFFF" : "#1E293B",
                        fontWeight: selectedEx ? 600 : 500,
                        cursor: "pointer",
                      }}
                    >
                      {ex.label}
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          {/* Title Input */}
          <label style={{ display: "flex", flexDirection: "column", gap: 4 }}>
            <span style={{ fontSize: 11.5, fontWeight: 700, color: "#334155" }}>机制图标题（选填）</span>
            <input
              type="text"
              value={title}
              onChange={(e) => {
                setTitle(e.target.value);
                setSamplePreviewId(null);
                setShowModelGate(false);
              }}
              placeholder="例如：Fe-N-C 催化氯苯与哌啶 C–N 偶联机制"
              style={{
                padding: "8px 10px",
                borderRadius: 7,
                border: "1px solid #CBD5E1",
                fontSize: 12.5,
                color: "#0F172A",
              }}
            />
          </label>

          {/* Document / Text Input */}
          <div style={{ display: "flex", flexDirection: "column", gap: 5 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <span style={{ fontSize: 11.5, fontWeight: 700, color: "#334155" }}>
                {mode === "chemdraw_local" ? "反应式 / SMILES 或文献描述" : "论文机理描述 / 实验方法文案"}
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
                  onChange={(e) => {
                    setDocFile(e.target.files?.[0] || null);
                    setSamplePreviewId(null);
                    setShowModelGate(false);
                  }}
                />
              </label>
            </div>
            <textarea
              value={sourceText}
              onChange={(e) => {
                setSourceText(e.target.value);
                setSamplePreviewId(null);
                setShowModelGate(false);
              }}
              rows={6}
              placeholder={
                mode === "chemdraw_local"
                  ? "支持中文全角括号 SMILES 或反应式，例如：\n氯苯（c1ccccc1Cl）+ 哌啶（C1CCNCC1）→ 1-苯基哌啶（c1ccc(N2CCCCC2)cc1），Fe-N-C，30 Hz, 90 min，收率 91.4%"
                  : "粘贴药化通路、钙钛矿钝化、催化循环或 AI 架构等机理段落，逻辑越清晰出图越精准。"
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
            <div className="mech-controls-2col">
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
                  <option value="16:9">16:9 横版汇报</option>
                  <option value="4:3">4:3 期刊主图</option>
                  <option value="1:1">1:1 摘要方图</option>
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
                <span style={{ fontSize: 11, fontWeight: 600, color: "#475569" }}>文字标注模式</span>
                <select
                  value={labelMode}
                  onChange={(e) => setLabelMode(e.target.value as "short_labels" | "unlabeled_overlay")}
                  style={{ padding: "6px 8px", borderRadius: 6, border: "1px solid #CBD5E1", fontSize: 12 }}
                >
                  <option value="short_labels">精简专业短标签</option>
                  <option value="unlabeled_overlay">完全无字底图</option>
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
              placeholder="例如：突出线粒体损伤后的 ROS 爆发对比"
              style={{ padding: "7px 9px", borderRadius: 7, border: "1px solid #CBD5E1", fontSize: 12 }}
            />
          </label>

          {/* Primary Action Button */}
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
              ? pickLoadingQuip(sourceText.length)
              : mode === "svg_llm"
                ? "生成全学科矢量机制图 (SVG)"
                : mode === "ai_image"
                  ? "生成 AI 高定机制底图"
                  : "生成 ChemDraw 结构与反应 (免费)"}
          </button>

          {/* Deferred Honest Gate Card (shown on custom action or generate click when unconfigured) */}
          {isModeBlocked && (showModelGate || !activeSample) && (
            <div
              style={{
                padding: "12px 13px",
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
                  ? "自定义文案生成需要配置文本模型"
                  : "自定义生成底图需要配置云端生图模型"}
              </div>
              <div style={{ fontSize: 11.5, color: "#78350F", lineHeight: 1.5 }}>
                {mode === "svg_llm"
                  ? "自定义文案生成矢量机制图需连接文本模型（DeepSeek、Qwen、Gemini、Claude 或 GPT 等常见文本模型）。点击上方「跨学科一键示例」可直接浏览预置成品预览。"
                  : "自定义文案渲染高定底图需在「配置模型 → 独立生图通道」接入云端生图模型，也可免费编译生图 Prompt。"}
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
                    免费编译生图 Prompt
                  </button>
                )}
                <button
                  type="button"
                  onClick={() => {
                    setMode("chemdraw_local");
                    setShowModelGate(false);
                  }}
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
                  切到免费 ChemDraw
                </button>
              </div>
            </div>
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
                  已编译专业科研生图 Prompt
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

          {/* Built-in Sample Finished Preview (instant visual gratification before configuring an API key) */}
          {!activeVer && !compiledPromptOnly && activeSample && (
            <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
              <div
                style={{
                  display: "flex",
                  flexWrap: "wrap",
                  alignItems: "center",
                  justifyContent: "space-between",
                  gap: 8,
                  padding: "8px 12px",
                  borderRadius: 8,
                  background: "#F8FAFC",
                  border: "1px solid #E2E8F0",
                }}
              >
                <span style={{ fontSize: 12, fontWeight: 600, color: "#334155" }}>
                  示例成品预览 · 配置模型后支持任意自定义文案生成
                </span>
                {onOpenModelSettings && (
                  <button
                    type="button"
                    onClick={onOpenModelSettings}
                    style={{
                      fontSize: 11.5,
                      fontWeight: 600,
                      padding: "4px 10px",
                      borderRadius: 6,
                      border: "none",
                      background: "#0F172A",
                      color: "#FFFFFF",
                      cursor: "pointer",
                    }}
                  >
                    配置模型 →
                  </button>
                )}
              </div>

              <div
                style={{
                  borderRadius: 10,
                  border: "1px solid #E2E8F0",
                  background: "#FAFBFD",
                  padding: 10,
                  display: "flex",
                  justifyContent: "center",
                  alignItems: "center",
                  minHeight: 330,
                }}
              >
                <img
                  src={mode === "ai_image" ? activeSample.aiUrl : activeSample.svgUrl}
                  alt={activeSample.title}
                  style={{ maxWidth: "100%", maxHeight: 450, objectFit: "contain", borderRadius: 6 }}
                />
              </div>

              <div
                style={{
                  padding: 11,
                  borderRadius: 8,
                  background: "#F8FAFC",
                  border: "1px solid #E2E8F0",
                  fontSize: 12,
                  color: "#334155",
                  display: "flex",
                  flexDirection: "column",
                  gap: 5,
                }}
              >
                <div>
                  <strong>中文图注：</strong>
                  {activeSample.legend_zh}
                </div>
                <div>
                  <strong>Figure Legend：</strong>
                  {activeSample.legend_en}
                </div>
              </div>
            </div>
          )}

          {!activeVer && !compiledPromptOnly && !activeSample && (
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
                机制图与化学反应画布就绪
              </div>
              <div style={{ fontSize: 12, maxWidth: 460, lineHeight: 1.6 }}>
                点击左侧跨学科示例即可浏览示例成品；支持科研文案直出可编辑 SVG 机制图、AI 质感底图，或免费本地 ChemDraw ACS 反应式。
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
                  {activeVer.mode === "svg_llm" && activeVer.svg_url && (
                    <button
                      type="button"
                      disabled={svgEditLoading}
                      onClick={handleToggleSvgEditor}
                      style={{
                        fontSize: 11.5,
                        fontWeight: 600,
                        padding: "4px 10px",
                        borderRadius: 6,
                        border: svgEditOpen ? "1px solid #0F172A" : "1px solid #CBD5E1",
                        background: svgEditOpen ? "#0F172A" : "#FFFFFF",
                        color: svgEditOpen ? "#FFFFFF" : "#0F172A",
                        cursor: svgEditLoading ? "wait" : "pointer",
                      }}
                    >
                      {svgEditLoading ? "加载中..." : svgEditOpen ? "收起文字编辑" : "轻编辑文字"}
                    </button>
                  )}
                  {svgEditedUrl && (
                    <button
                      type="button"
                      onClick={handleDownloadEditedSvg}
                      style={{
                        fontSize: 11.5,
                        fontWeight: 600,
                        padding: "4px 10px",
                        borderRadius: 6,
                        border: "1px solid #059669",
                        background: "#ECFDF5",
                        color: "#065F46",
                        cursor: "pointer",
                      }}
                    >
                      下载修改后 SVG
                    </button>
                  )}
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
                {svgEditedUrl || activeVer.preview_url || activeVer.png_url || activeVer.svg_url ? (
                  <img
                    src={svgEditedUrl || activeVer.preview_url || activeVer.png_url || activeVer.svg_url || ""}
                    alt={activeVer.title || "Mechanism Preview"}
                    style={{ maxWidth: "100%", maxHeight: 460, objectFit: "contain", borderRadius: 6 }}
                  />
                ) : (
                  <span style={{ fontSize: 12, color: "#64748B" }}>暂无预览文件，请使用上方导出链接。</span>
                )}
              </div>

              {/* SVG Inline Text Light Editor */}
              {svgEditOpen && (
                <div
                  style={{
                    padding: 12,
                    borderRadius: 10,
                    background: "#F8FAFC",
                    border: "1px solid #CBD5E1",
                    display: "flex",
                    flexDirection: "column",
                    gap: 8,
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
                    <span style={{ fontSize: 12, fontWeight: 700, color: "#0F172A" }}>
                      SVG 图内文字轻编辑（共 {svgTextNodes.length} 处，实时预览）
                    </span>
                    {svgEditedUrl && (
                      <button
                        type="button"
                        onClick={handleDownloadEditedSvg}
                        style={{
                          fontSize: 11,
                          fontWeight: 600,
                          padding: "3px 9px",
                          borderRadius: 6,
                          border: "1px solid #059669",
                          background: "#ECFDF5",
                          color: "#065F46",
                          cursor: "pointer",
                        }}
                      >
                        下载修改后 SVG
                      </button>
                    )}
                  </div>
                  {svgTextNodes.length === 0 ? (
                    <div style={{ fontSize: 11.5, color: "#64748B" }}>
                      当前 SVG 中未检测到可编辑的 &lt;text&gt; 标签。
                    </div>
                  ) : (
                    <div
                      style={{
                        display: "grid",
                        gridTemplateColumns: "repeat(auto-fill, minmax(190px, 1fr))",
                        gap: 6,
                        maxHeight: 200,
                        overflowY: "auto",
                        paddingRight: 2,
                      }}
                    >
                      {svgTextNodes.map((node) => (
                        <input
                          key={node.idx}
                          type="text"
                          value={node.text}
                          onChange={(e) => handleSvgTextChange(node.idx, e.target.value)}
                          style={{
                            padding: "5px 8px",
                            borderRadius: 6,
                            border: "1px solid #CBD5E1",
                            background: "#FFFFFF",
                            fontSize: 11.5,
                            color: "#0F172A",
                          }}
                        />
                      ))}
                    </div>
                  )}
                </div>
              )}

              {/* ChemDraw Drug-Likeness & Property Card */}
              {activeVer.molecules && activeVer.molecules.length > 0 && (
                <div
                  style={{
                    padding: 12,
                    borderRadius: 10,
                    background: "#F8FAFC",
                    border: "1px solid #E2E8F0",
                    display: "flex",
                    flexDirection: "column",
                    gap: 8,
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                    <span style={{ fontSize: 12, fontWeight: 700, color: "#0F172A" }}>
                      ChemDraw 药化理化属性与 Lipinski 成药性评估
                    </span>
                    <button
                      type="button"
                      onClick={handleCopyMoleculeTable}
                      style={{
                        fontSize: 11,
                        fontWeight: 600,
                        padding: "3px 9px",
                        borderRadius: 6,
                        border: "1px solid #CBD5E1",
                        background: "#FFFFFF",
                        color: "#0F172A",
                        cursor: "pointer",
                      }}
                    >
                      复制 Markdown 表格
                    </button>
                  </div>
                  <div style={{ overflowX: "auto" }}>
                    <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 11.5, color: "#1E293B" }}>
                      <thead>
                        <tr style={{ background: "#EEF2F6", textAlign: "left" }}>
                          <th style={{ padding: "6px 8px", fontWeight: 700 }}>分子</th>
                          <th style={{ padding: "6px 8px", fontWeight: 700 }}>分子式</th>
                          <th style={{ padding: "6px 8px", fontWeight: 700, textAlign: "right" }}>MW</th>
                          <th style={{ padding: "6px 8px", fontWeight: 700, textAlign: "right" }}>cLogP</th>
                          <th style={{ padding: "6px 8px", fontWeight: 700, textAlign: "right" }}>TPSA</th>
                          <th style={{ padding: "6px 8px", fontWeight: 700, textAlign: "center" }}>HBD/HBA</th>
                          <th style={{ padding: "6px 8px", fontWeight: 700, textAlign: "right" }}>QED</th>
                          <th style={{ padding: "6px 8px", fontWeight: 700, textAlign: "center" }}>Lipinski</th>
                        </tr>
                      </thead>
                      <tbody>
                        {activeVer.molecules.map((mol, mIdx) => (
                          <tr key={`${mol.smiles}-${mIdx}`} style={{ borderTop: "1px solid #E2E8F0" }}>
                            <td style={{ padding: "6px 8px", fontWeight: 600, maxWidth: 160, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }} title={mol.smiles}>
                              {mol.name || mol.smiles}
                            </td>
                            <td style={{ padding: "6px 8px", fontFamily: "ui-monospace, monospace" }}>{mol.formula || "-"}</td>
                            <td style={{ padding: "6px 8px", textAlign: "right", fontFamily: "ui-monospace, monospace" }}>{(mol.mw ?? 0).toFixed(1)}</td>
                            <td style={{ padding: "6px 8px", textAlign: "right", fontFamily: "ui-monospace, monospace" }}>{(mol.clogp ?? 0).toFixed(2)}</td>
                            <td style={{ padding: "6px 8px", textAlign: "right", fontFamily: "ui-monospace, monospace" }}>{(mol.tpsa ?? 0).toFixed(1)}</td>
                            <td style={{ padding: "6px 8px", textAlign: "center", fontFamily: "ui-monospace, monospace" }}>{mol.hbd ?? 0}/{mol.hba ?? 0}</td>
                            <td style={{ padding: "6px 8px", textAlign: "right", fontFamily: "ui-monospace, monospace" }}>{(mol.qed ?? 0).toFixed(2)}</td>
                            <td style={{ padding: "6px 8px", textAlign: "center" }}>
                              <span
                                style={{
                                  display: "inline-block",
                                  padding: "2px 7px",
                                  borderRadius: 999,
                                  fontSize: 10.5,
                                  fontWeight: 700,
                                  background: mol.lipinski_pass ? "#ECFDF5" : "#FEF2F2",
                                  color: mol.lipinski_pass ? "#065F46" : "#991B1B",
                                }}
                              >
                                {mol.lipinski_pass ? "通过" : `违规 ${mol.lipinski_violations}`}
                              </span>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}

              {/* Multi-Round Refinement Bar */}
              {(activeVer.mode === "svg_llm" || activeVer.mode === "ai_image") && (
                <div style={{ display: "flex", gap: 8 }}>
                  <input
                    type="text"
                    value={refineText}
                    onChange={(e) => setRefineText(e.target.value)}
                    placeholder="多轮精修：例如“放大线粒体箭头并调整文字间距”"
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
