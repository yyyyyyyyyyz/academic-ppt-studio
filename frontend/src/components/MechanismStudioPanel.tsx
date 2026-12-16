import React, { useEffect, useRef, useState } from "react";
import {
  Check,
  Copy,
  Download,
  Loader2,
  Maximize2,
  Plus,
  RefreshCw,
  Sparkles,
  Trash2,
  Upload,
  Wand2,
  X,
} from "lucide-react";
import {
  extractMechanismBlueprint,
  fetchMechanismPresets,
  refineMechanismFigure,
  renderMechanismFigure,
  type MechanismBlueprint,
  type MechanismEdge,
  type MechanismEdgeKind,
  type MechanismEmphasis,
  type MechanismIconType,
  type MechanismNode,
  type MechanismPresetsPayload,
  type MechanismRenderedVersion,
} from "../api/mechanismClient";
import { MORANDI_EDITORIAL_PRESETS, type GeneratedPaperFigure, type PaletteInfo } from "../types/deckSpec";
import { StudioSelect } from "./StudioSelect";

interface MechanismStudioPanelProps {
  palettes: PaletteInfo[];
  activePaletteId?: string;
  hasActiveSlide: boolean;
  busy?: boolean;
  onInsertFigureToSlide?: (fig: GeneratedPaperFigure) => Promise<void>;
  onCreditsUpdated?: (credits: number) => void;
}

const FALLBACK_MECH_PRESETS: MechanismPresetsPayload = {
  figure_types: [
    { id: "pathway_mechanism", name: "信号通路与机制图", tag: "分区 · 箭头", desc: "胞外 → 膜受体 → 胞质 → 核内级联" },
    { id: "chemdraw_reaction", name: "ChemDraw 反应机理", tag: "ACS 1996", desc: "RDKit 固定键长化学式与条件箭头" },
    { id: "blender_delivery", name: "Blender 3D 载体/催化", tag: "PBR 剖切", desc: "3D 物理渲染主图 + 清晰引线标注" },
    { id: "review_multipanel", name: "双面板机制对比", tag: "a vs b", desc: "对照组（a）与干预逆转组（b）" },
    { id: "experimental_workflow", name: "实验技术路线图", tag: "多步流程", desc: "样本建模 → 干预制备 → 表征验证" },
  ],
  style_presets: [
    { id: "biorender_clean", name: "BioRender 极简矢量", tag: "矢量", desc: "清晰分子/膜结构与柔和低饱和色" },
    { id: "blender_3d", name: "Blender 3D 剖切", tag: "Cycles", desc: "磨砂玻璃与金属立体质感" },
    { id: "chemdraw_acs", name: "ChemDraw ACS 1996", tag: "结构式", desc: "标准化学键长 + CDXML" },
    { id: "nature_hybrid", name: "Nature Reviews 混合", tag: "深蓝线", desc: "深海蓝细线与规范图注" },
  ],
  canvas_options: [
    { id: "16:9", name: "16:9", desc: "PPT / 横版" },
    { id: "4:3", name: "4:3", desc: "期刊正文" },
    { id: "1:1", name: "1:1", desc: "图形摘要" },
    { id: "3:4", name: "3:4", desc: "竖版插图" },
  ],
  quick_examples: [
    {
      id: "kras_sotorasib",
      label: "KRAS 通路阻断",
      title: "Sotorasib 共价抑制 KRAS G12C 阻断 MAPK 增殖信号",
      figure_type: "pathway_mechanism",
      style_preset: "biorender_clean",
      canvas_aspect: "16:9",
      text: "小分子抑制剂 Sotorasib 穿透肿瘤细胞膜并共价结合突变体 KRAS G12C 开关-II 口袋，将其锁定于非活性 GDP 结合态，抑制 RAF 二聚化及下游 MEK1/2 → ERK1/2 磷酸化级联，阻断核内转录因子 MYC 与 Cyclin D1 激活，最终导致 G1 期细胞周期阻滞并诱导肿瘤细胞凋亡。",
    },
    {
      id: "lnp_sirna_3d",
      label: "脂质体 3D 递送",
      title: "pH 响应型脂质纳米粒（LNP）靶向递送 siRNA 逆转耐药",
      figure_type: "blender_delivery",
      style_preset: "blender_3d",
      canvas_aspect: "16:9",
      text: "表面修饰靶向配体的 pH 响应型脂质纳米粒（LNP）包载治疗性 siRNA；经肿瘤细胞受体介导内吞进入内涵体后，酸性微环境触发可电离脂质质子化与膜融合，实现内涵体逃逸并在胞质释放 siRNA，与 RISC 复合物结合降解耐药基因 MDR1 mRNA，恢复肿瘤细胞对阿霉素的化疗敏感性。",
    },
    {
      id: "cn_coupling_chemdraw",
      label: "ChemDraw 偶联",
      title: "可见光 / 镍双催化芳基溴与吗啉 C–N 交叉偶联反应机理",
      figure_type: "chemdraw_reaction",
      style_preset: "chemdraw_acs",
      canvas_aspect: "16:9",
      text: "在可见光（450 nm 蓝光）照射与 Ni(II)/光敏剂双催化体系下，4-溴苯甲醚（SMILES: COc1ccc(Br)cc1）氧化加成至 Ni(0) 中心，同时吗啉（SMILES: C1COCCN1）发生配位与光氧化还原单电子转移（SET）促进 Ni(III) 还原消除，高效构建 C(sp2)–N 键合成 4-(4-甲氧基苯基)吗啉（SMILES: COc1ccc(N2CCOCC2)cc1），分离收率达 92%。",
    },
    {
      id: "tme_pd1_compare",
      label: "肿瘤免疫双面板",
      title: "缺氧肿瘤微环境中 M2 巨噬细胞极化与抗 PD-1 联合重塑",
      figure_type: "review_multipanel",
      style_preset: "nature_hybrid",
      canvas_aspect: "16:9",
      text: "对比两组机制：a 组（缺氧对照组）中，肿瘤微环境缺氧激活 HIF-1α 并分泌 CCL2/CSF1 招募单核细胞，诱导 M2 巨噬细胞极化并高表达 PD-L1，抑制 CD8+ 效应 T 细胞功能导致免疫耗竭；b 组（靶向联合干预组）利用抗 PD-1 抗体联合 HIF-1α 抑制剂重极化巨噬细胞为 M1 表型，显著恢复颗粒酶 B 释放与肿瘤杀伤活性。",
    },
  ],
};

const ICON_OPTIONS: Array<{ value: MechanismIconType; label: string }> = [
  { value: "small_molecule", label: "小分子 / SMILES" },
  { value: "receptor", label: "膜受体" },
  { value: "protein", label: "信号蛋白 / 激酶" },
  { value: "nanoparticle", label: "纳米载体 / LNP" },
  { value: "antibody", label: "抗体" },
  { value: "dna_rna", label: "DNA / RNA / 转录" },
  { value: "mitochondria", label: "线粒体 / ROS" },
  { value: "catalyst", label: "催化剂 / 晶格" },
  { value: "cell", label: "细胞" },
  { value: "assay", label: "检测表征" },
  { value: "outcome", label: "表型结局" },
];

const EMPHASIS_OPTIONS: Array<{ value: MechanismEmphasis; label: string }> = [
  { value: "normal", label: "常规" },
  { value: "primary", label: "核心枢纽" },
  { value: "inhibitor", label: "药物 / 抑制" },
  { value: "alert", label: "关键警示 / 结局" },
];

const EDGE_KIND_OPTIONS: Array<{ value: MechanismEdgeKind; label: string }> = [
  { value: "activation", label: "激活 / 促进 →" },
  { value: "inhibition", label: "抑制 / 阻断 ⊣" },
  { value: "transport", label: "跨膜 / 转运 ⇄" },
  { value: "indirect", label: "间接 / 虚线 ⇢" },
];

const QUICK_REFINE_CHIPS = [
  "精简节点文字标签",
  "强化抑制节点与红色 T 棒",
  "切换为双面板对比 (a vs b)",
  "转为无字底图方便后期排版",
];

export const MechanismStudioPanel: React.FC<MechanismStudioPanelProps> = ({
  palettes,
  activePaletteId,
  hasActiveSlide,
  busy = false,
  onInsertFigureToSlide,
  onCreditsUpdated,
}) => {
  const fileRef = useRef<HTMLInputElement | null>(null);
  const [presets, setPresets] = useState<MechanismPresetsPayload>(FALLBACK_MECH_PRESETS);

  const [mechText, setMechText] = useState<string>(FALLBACK_MECH_PRESETS.quick_examples[0].text);
  const [mechTitle, setMechTitle] = useState<string>(FALLBACK_MECH_PRESETS.quick_examples[0].title);
  const [sourceFile, setSourceFile] = useState<File | null>(null);
  const [figureType, setFigureType] = useState<string>("pathway_mechanism");
  const [stylePreset, setStylePreset] = useState<string>("biorender_clean");
  const [canvasAspect, setCanvasAspect] = useState<string>("16:9");
  const [paletteId, setPaletteId] = useState<string>(activePaletteId || "editorial_cool");
  const [renderEngine, setRenderEngine] = useState<"vector_hybrid" | "ai_cloud">("vector_hybrid");
  const [labelMode, setLabelMode] = useState<"short_labels" | "unlabeled_overlay">("short_labels");

  const [sessionId, setSessionId] = useState<string | null>(null);
  const [blueprint, setBlueprint] = useState<MechanismBlueprint | null>(null);
  const [versions, setVersions] = useState<MechanismRenderedVersion[]>([]);
  const [activeVerNo, setActiveVerNo] = useState<number>(0);

  const [stageTab, setStageTab] = useState<"preview" | "blueprint" | "prompt">("preview");
  const [refineFeedback, setRefineFeedback] = useState<string>("");
  const [workingStep, setWorkingStep] = useState<null | "blueprint" | "render" | "refine">(null);
  const [errMsg, setErrMsg] = useState<string | null>(null);
  const [zoomOpen, setZoomOpen] = useState<boolean>(false);
  const [copiedKey, setCopiedKey] = useState<string | null>(null);

  useEffect(() => {
    fetchMechanismPresets()
      .then((res) => {
        if (res?.figure_types?.length) setPresets(res);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (activePaletteId) setPaletteId(activePaletteId);
  }, [activePaletteId]);

  const journalPalettes = palettes.filter((p) => !p.id.startsWith("sci_"));
  const currentVersion =
    versions.find((v) => v.version_no === activeVerNo) || versions[versions.length - 1] || null;

  const buildForm = () => {
    const fd = new FormData();
    if (sourceFile) fd.append("file", sourceFile);
    fd.append("text", mechText.trim());
    fd.append("title", mechTitle.trim());
    fd.append("figure_type", figureType);
    fd.append("style_preset", stylePreset);
    fd.append("canvas_aspect", canvasAspect);
    fd.append("palette_id", paletteId);
    fd.append("label_mode", labelMode);
    return fd;
  };

  const handleExtractOnly = async () => {
    if (!sourceFile && !mechText.trim()) {
      setErrMsg("请先输入科研机制文案或上传 PDF / Word 文献。");
      return;
    }
    setWorkingStep("blueprint");
    setErrMsg(null);
    try {
      const res = await extractMechanismBlueprint(buildForm());
      setSessionId(res.session_id);
      setBlueprint(res.blueprint);
      setStageTab("blueprint");
      if (typeof res.billing?.credits_left === "number") {
        onCreditsUpdated?.(res.billing.credits_left);
      }
    } catch (err) {
      setErrMsg(err instanceof Error ? err.message : String(err));
    } finally {
      setWorkingStep(null);
    }
  };

  const handleGenerateOneClick = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!sourceFile && !mechText.trim()) {
      setErrMsg("请先输入科研机制文案或上传 PDF / Word 文献。");
      return;
    }
    setWorkingStep("blueprint");
    setErrMsg(null);
    try {
      const bpRes = await extractMechanismBlueprint(buildForm());
      setSessionId(bpRes.session_id);
      setBlueprint(bpRes.blueprint);
      setWorkingStep("render");
      const rRes = await renderMechanismFigure({
        session_id: bpRes.session_id,
        blueprint: bpRes.blueprint,
        palette_id: paletteId,
        render_engine: renderEngine,
        label_mode: labelMode,
      });
      setSessionId(rRes.session_id);
      setBlueprint(rRes.blueprint);
      setVersions(rRes.versions || [rRes.version]);
      setActiveVerNo(rRes.version.version_no);
      setStageTab("preview");
      if (typeof rRes.billing?.credits_left === "number") {
        onCreditsUpdated?.(rRes.billing.credits_left);
      }
    } catch (err) {
      setErrMsg(err instanceof Error ? err.message : String(err));
    } finally {
      setWorkingStep(null);
    }
  };

  const handleRenderFromBlueprint = async (bpToRender: MechanismBlueprint) => {
    setWorkingStep("render");
    setErrMsg(null);
    try {
      const rRes = await renderMechanismFigure({
        session_id: sessionId,
        blueprint: { ...bpToRender, palette_id: paletteId, label_mode: labelMode },
        palette_id: paletteId,
        render_engine: renderEngine,
        label_mode: labelMode,
      });
      setSessionId(rRes.session_id);
      setBlueprint(rRes.blueprint);
      setVersions(rRes.versions || [rRes.version]);
      setActiveVerNo(rRes.version.version_no);
      setStageTab("preview");
      if (typeof rRes.billing?.credits_left === "number") {
        onCreditsUpdated?.(rRes.billing.credits_left);
      }
    } catch (err) {
      setErrMsg(err instanceof Error ? err.message : String(err));
    } finally {
      setWorkingStep(null);
    }
  };

  const handleRefine = async (feedbackOverride?: string) => {
    const fb = (feedbackOverride ?? refineFeedback).trim();
    if (!fb || !blueprint || !sessionId) return;
    setWorkingStep("refine");
    setErrMsg(null);
    try {
      const rRes = await refineMechanismFigure({
        session_id: sessionId,
        blueprint,
        feedback: fb,
        base_version_rel_path: currentVersion?.rel_path || null,
        palette_id: paletteId,
        render_engine: renderEngine,
        label_mode: labelMode,
      });
      setBlueprint(rRes.blueprint);
      setVersions(rRes.versions || [rRes.version]);
      setActiveVerNo(rRes.version.version_no);
      setFigureType(rRes.blueprint.figure_type);
      setStylePreset(rRes.blueprint.style_preset);
      setLabelMode(rRes.blueprint.label_mode);
      if (!feedbackOverride) setRefineFeedback("");
      setStageTab("preview");
      if (typeof rRes.billing?.credits_left === "number") {
        onCreditsUpdated?.(rRes.billing.credits_left);
      }
    } catch (err) {
      setErrMsg(err instanceof Error ? err.message : String(err));
    } finally {
      setWorkingStep(null);
    }
  };

  const handleCopy = (key: string, text: string) => {
    navigator.clipboard?.writeText(text);
    setCopiedKey(key);
    window.setTimeout(() => setCopiedKey(null), 1800);
  };

  const handleInsertSlide = async () => {
    if (!currentVersion || !onInsertFigureToSlide) return;
    const figPayload: GeneratedPaperFigure = {
      figure_id: `mech_${currentVersion.version_id}`,
      figure_type: blueprint?.figure_type || "mechanism_cycle",
      title: currentVersion.title || blueprint?.title || "科研机制图",
      caption: blueprint?.legend_zh || "",
      engine: currentVersion.engine,
      width: currentVersion.width,
      height: currentVersion.height,
      rel_path: currentVersion.rel_path,
      png_url: currentVersion.png_url,
      source_urls: currentVersion.source_urls,
      prompt_blueprint: currentVersion.compiled_prompt,
    };
    await onInsertFigureToSlide(figPayload);
  };

  const updateNode = (idx: number, patch: Partial<MechanismNode>) => {
    if (!blueprint) return;
    const nextNodes = blueprint.nodes.map((n, i) => (i === idx ? { ...n, ...patch } : n));
    setBlueprint({ ...blueprint, nodes: nextNodes });
  };

  const addNode = () => {
    if (!blueprint) return;
    const nid = `n_custom_${blueprint.nodes.length + 1}`;
    const zid = blueprint.zones[blueprint.zones.length - 1]?.id || "z1";
    const nextNode: MechanismNode = {
      id: nid,
      label: `新节点 ${blueprint.nodes.length + 1}`,
      sublabel: "自定义说明",
      zone_id: zid,
      icon_type: "protein",
      emphasis: "normal",
      smiles: "",
    };
    setBlueprint({ ...blueprint, nodes: [...blueprint.nodes, nextNode] });
  };

  const removeNode = (idx: number) => {
    if (!blueprint || blueprint.nodes.length <= 2) return;
    const removed = blueprint.nodes[idx];
    const nextNodes = blueprint.nodes.filter((_, i) => i !== idx);
    const nextEdges = blueprint.edges.filter((e) => e.source !== removed.id && e.target !== removed.id);
    setBlueprint({ ...blueprint, nodes: nextNodes, edges: nextEdges });
  };

  const updateEdge = (idx: number, patch: Partial<MechanismEdge>) => {
    if (!blueprint) return;
    const nextEdges = blueprint.edges.map((e, i) => (i === idx ? { ...e, ...patch } : e));
    setBlueprint({ ...blueprint, edges: nextEdges });
  };

  const addEdge = () => {
    if (!blueprint || blueprint.nodes.length < 2) return;
    const a = blueprint.nodes[0].id;
    const b = blueprint.nodes[blueprint.nodes.length - 1].id;
    setBlueprint({
      ...blueprint,
      edges: [...blueprint.edges, { source: a, target: b, kind: "activation", label: "调控" }],
    });
  };

  const isBusy = workingStep !== null || busy;

  return (
    <div style={{ flex: 1, minHeight: 0, display: "flex", background: "#FFFFFF" }}>
      {/* Left Control Rail */}
      <form
        onSubmit={handleGenerateOneClick}
        style={{
          width: 372,
          borderRight: "1px solid rgba(15, 23, 42, 0.08)",
          background: "#F8FAFC",
          padding: 16,
          overflowY: "auto",
          flexShrink: 0,
          display: "flex",
          flexDirection: "column",
          gap: 12,
        }}
      >
        {/* Quick Examples Strip */}
        <div>
          <div style={{ fontSize: 11.5, fontWeight: 600, color: "#475569", marginBottom: 6 }}>
            科研示例（点击一键填入）
          </div>
          <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
            {presets.quick_examples.map((ex) => {
              const active = mechTitle === ex.title && figureType === ex.figure_type;
              return (
                <button
                  key={ex.id}
                  type="button"
                  onClick={() => {
                    setMechTitle(ex.title);
                    setMechText(ex.text);
                    setFigureType(ex.figure_type);
                    setStylePreset(ex.style_preset);
                    setCanvasAspect(ex.canvas_aspect);
                    setSourceFile(null);
                  }}
                  style={{
                    height: 26,
                    padding: "0 10px",
                    borderRadius: 99,
                    border: active ? "1px solid #111827" : "1px solid rgba(15, 23, 42, 0.12)",
                    background: active ? "#111827" : "#FFFFFF",
                    color: active ? "#FFFFFF" : "#334155",
                    fontSize: 11.5,
                    fontWeight: 500,
                    cursor: "pointer",
                  }}
                >
                  {ex.label}
                </button>
              );
            })}
          </div>
        </div>

        {/* Mechanism Prose + File Upload */}
        <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
            <span style={{ fontSize: 11.5, fontWeight: 600, color: "#475569" }}>机制描述文案（或上传论文）</span>
            <button
              type="button"
              onClick={() => fileRef.current?.click()}
              style={{
                border: "none",
                background: "transparent",
                padding: "2px 6px",
                fontSize: 11,
                fontWeight: 600,
                color: "#111827",
                cursor: "pointer",
                display: "inline-flex",
                alignItems: "center",
                gap: 4,
              }}
            >
              <Upload size={11} /> {sourceFile ? "更换文件" : "传 PDF/Word"}
            </button>
            <input
              ref={fileRef}
              type="file"
              accept=".pdf,.docx,.txt,.md"
              hidden
              onChange={(e) => {
                const f = e.target.files?.[0];
                e.target.value = "";
                if (f) setSourceFile(f);
              }}
            />
          </div>

          {sourceFile && (
            <div
              style={{
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                padding: "5px 9px",
                borderRadius: 8,
                background: "#FFFFFF",
                border: "1px solid rgba(15, 23, 42, 0.10)",
                fontSize: 11.5,
              }}
            >
              <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", fontWeight: 500 }}>
                {sourceFile.name}
              </span>
              <button
                type="button"
                onClick={() => setSourceFile(null)}
                style={{ border: "none", background: "transparent", cursor: "pointer", color: "#64748B", display: "inline-flex" }}
              >
                <X size={12} />
              </button>
            </div>
          )}

          <input
            className="editorial-input"
            value={mechTitle}
            onChange={(e) => setMechTitle(e.target.value)}
            placeholder="机制图题目（选填，留空自动提炼）"
            style={{ height: 32, borderRadius: 9, fontSize: 12 }}
          />

          <textarea
            rows={5}
            className="editorial-textarea"
            value={mechText}
            onChange={(e) => setMechText(e.target.value)}
            placeholder="输入因果过程（支持直接写药物名如 Sotorasib / Osimertinib 或 SMILES: ...），系统将自动拆解分区、节点与激活/抑制关系..."
            style={{ borderRadius: 10, fontSize: 12, lineHeight: 1.55 }}
          />
        </div>

        {/* Figure Type Grid */}
        <div>
          <div style={{ fontSize: 11.5, fontWeight: 600, color: "#475569", marginBottom: 6 }}>机制图结构类型</div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 6 }}>
            {presets.figure_types.map((ft) => {
              const active = figureType === ft.id;
              return (
                <button
                  key={ft.id}
                  type="button"
                  onClick={() => {
                    setFigureType(ft.id);
                    if (ft.id === "chemdraw_reaction") setStylePreset("chemdraw_acs");
                    else if (ft.id === "blender_delivery") setStylePreset("blender_3d");
                  }}
                  style={{
                    padding: "8px 9px",
                    textAlign: "left",
                    borderRadius: 10,
                    border: active ? "1.5px solid #111827" : "1px solid rgba(15, 23, 42, 0.10)",
                    background: active ? "#FFFFFF" : "#FFFFFF",
                    boxShadow: active ? "0 2px 8px rgba(15, 23, 42, 0.08)" : "none",
                    cursor: "pointer",
                  }}
                >
                  <div style={{ fontSize: 11.5, fontWeight: 700, color: "#111827" }}>{ft.name}</div>
                  {ft.tag && <div style={{ fontSize: 10, color: "#64748B", marginTop: 2 }}>{ft.tag}</div>}
                </button>
              );
            })}
          </div>
        </div>

        {/* Style + Aspect + Palette */}
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
          <div>
            <div style={{ fontSize: 11.5, fontWeight: 600, color: "#475569", marginBottom: 4 }}>视觉引擎风格</div>
            <StudioSelect
              value={stylePreset}
              onChange={(v) => setStylePreset(v)}
              options={presets.style_presets.map((s) => ({ value: s.id, label: s.name }))}
              style={{ width: "100%", height: 32, fontSize: 12 }}
            />
          </div>
          <div>
            <div style={{ fontSize: 11.5, fontWeight: 600, color: "#475569", marginBottom: 4 }}>期刊色板</div>
            <StudioSelect
              value={paletteId}
              onChange={(v) => setPaletteId(v)}
              options={[
                ...MORANDI_EDITORIAL_PRESETS.map((m) => ({ value: m.id, label: m.name, group: "主题配色" })),
                ...(journalPalettes.length > 0 ? journalPalettes : palettes).map((p) => ({
                  value: p.id,
                  label: p.name,
                  group: "顶刊色板",
                })),
              ]}
              style={{ width: "100%", height: 32, fontSize: 12 }}
              align="right"
            />
          </div>
        </div>

        {/* Canvas Aspect & Label Mode */}
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
          <div>
            <div style={{ fontSize: 11.5, fontWeight: 600, color: "#475569", marginBottom: 4 }}>画幅比例</div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 4 }}>
              {presets.canvas_options.map((c) => {
                const active = canvasAspect === c.id;
                return (
                  <button
                    key={c.id}
                    type="button"
                    onClick={() => setCanvasAspect(c.id)}
                    style={{
                      height: 30,
                      borderRadius: 8,
                      border: active ? "1.5px solid #111827" : "1px solid rgba(15, 23, 42, 0.12)",
                      background: active ? "#111827" : "#FFFFFF",
                      color: active ? "#FFFFFF" : "#334155",
                      fontSize: 11,
                      fontWeight: 600,
                      cursor: "pointer",
                    }}
                  >
                    {c.id}
                  </button>
                );
              })}
            </div>
          </div>

          <div>
            <div style={{ fontSize: 11.5, fontWeight: 600, color: "#475569", marginBottom: 4 }}>标注策略</div>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4 }}>
              {(
                [
                  { id: "short_labels", label: "短标签" },
                  { id: "unlabeled_overlay", label: "无字底图" },
                ] as const
              ).map((lm) => {
                const active = labelMode === lm.id;
                return (
                  <button
                    key={lm.id}
                    type="button"
                    onClick={() => setLabelMode(lm.id)}
                    style={{
                      height: 30,
                      borderRadius: 8,
                      border: active ? "1.5px solid #111827" : "1px solid rgba(15, 23, 42, 0.12)",
                      background: active ? "#111827" : "#FFFFFF",
                      color: active ? "#FFFFFF" : "#334155",
                      fontSize: 11,
                      fontWeight: 600,
                      cursor: "pointer",
                    }}
                  >
                    {lm.label}
                  </button>
                );
              })}
            </div>
          </div>
        </div>

        {/* Rendering Channel */}
        <div>
          <div style={{ fontSize: 11.5, fontWeight: 600, color: "#475569", marginBottom: 4 }}>渲染通道</div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 6 }}>
            <button
              type="button"
              onClick={() => setRenderEngine("vector_hybrid")}
              style={{
                padding: "7px 8px",
                borderRadius: 9,
                border: renderEngine === "vector_hybrid" ? "1.5px solid #111827" : "1px solid rgba(15, 23, 42, 0.10)",
                background: "#FFFFFF",
                textAlign: "left",
                cursor: "pointer",
              }}
            >
              <div style={{ fontSize: 11.5, fontWeight: 700, color: "#111827" }}>矢量 / 3D / RDKit</div>
              <div style={{ fontSize: 10, color: "#64748B" }}>免费直出 SVG/PDF/PPTX</div>
            </button>
            <button
              type="button"
              onClick={() => setRenderEngine("ai_cloud")}
              style={{
                padding: "7px 8px",
                borderRadius: 9,
                border: renderEngine === "ai_cloud" ? "1.5px solid #111827" : "1px solid rgba(15, 23, 42, 0.10)",
                background: "#FFFFFF",
                textAlign: "left",
                cursor: "pointer",
              }}
            >
              <div style={{ fontSize: 11.5, fontWeight: 700, color: "#111827" }}>云端 AI 精绘底图</div>
              <div style={{ fontSize: 10, color: "#64748B" }}>需已配 Gemini / GPT 图模型</div>
            </button>
          </div>
        </div>

        {errMsg && (
          <div style={{ padding: "8px 10px", borderRadius: 9, background: "#FEF2F2", border: "1px solid #FECACA", fontSize: 11.5, color: "#B91C1C" }}>
            {errMsg}
          </div>
        )}

        <div style={{ display: "grid", gridTemplateColumns: "0.85fr 1.15fr", gap: 8, marginTop: "auto", paddingTop: 4 }}>
          <button
            type="button"
            disabled={isBusy}
            onClick={() => void handleExtractOnly()}
            className="studio-btn-ghost"
            style={{ height: 38, fontSize: 12 }}
          >
            {workingStep === "blueprint" ? <Loader2 size={13} /> : <Wand2 size={13} />}
            仅解析蓝图
          </button>
          <button
            type="submit"
            disabled={isBusy}
            className="studio-btn-dark"
            style={{ height: 38, fontSize: 12.5, background: "#111827" }}
          >
            {workingStep ? <Loader2 size={14} /> : <Sparkles size={14} />}
            {workingStep === "blueprint"
              ? "拆解机制中..."
              : workingStep === "render"
                ? "绘制输出中..."
                : "一键生成机制图 →"}
          </button>
        </div>
      </form>

      {/* Right Interactive Stage */}
      <div style={{ flex: 1, minWidth: 0, display: "flex", flexDirection: "column", background: "#FFFFFF" }}>
        {/* Stage Tabs */}
        <div
          style={{
            height: 46,
            padding: "0 20px",
            borderBottom: "1px solid rgba(15, 23, 42, 0.08)",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            gap: 12,
            flexShrink: 0,
          }}
        >
          <div style={{ display: "inline-flex", padding: 3, borderRadius: 10, background: "#F1F5F9" }}>
            {(
              [
                { id: "preview", label: `画布与多轮精修${versions.length ? ` (${versions.length})` : ""}` },
                { id: "blueprint", label: `可视化蓝图编辑${blueprint ? ` (${blueprint.nodes.length} 节点)` : ""}` },
                { id: "prompt", label: "结构化 Prompt & 图注" },
              ] as const
            ).map((t) => {
              const active = stageTab === t.id;
              return (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => setStageTab(t.id)}
                  style={{
                    height: 28,
                    padding: "0 12px",
                    borderRadius: 7,
                    border: "none",
                    background: active ? "#FFFFFF" : "transparent",
                    color: active ? "#111827" : "#64748B",
                    fontSize: 12,
                    fontWeight: active ? 600 : 500,
                    cursor: "pointer",
                    boxShadow: active ? "0 1px 3px rgba(15, 23, 42, 0.08)" : "none",
                  }}
                >
                  {t.label}
                </button>
              );
            })}
          </div>

          {currentVersion && (
            <div style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
              {versions.map((v) => {
                const active = v.version_no === currentVersion.version_no;
                return (
                  <button
                    key={v.version_id}
                    type="button"
                    onClick={() => setActiveVerNo(v.version_no)}
                    className="font-mono"
                    style={{
                      height: 26,
                      padding: "0 9px",
                      borderRadius: 7,
                      border: active ? "1px solid #111827" : "1px solid rgba(15, 23, 42, 0.12)",
                      background: active ? "#111827" : "#FFFFFF",
                      color: active ? "#FFFFFF" : "#475569",
                      fontSize: 11,
                      fontWeight: 600,
                      cursor: "pointer",
                    }}
                  >
                    v{v.version_no}
                  </button>
                );
              })}
            </div>
          )}
        </div>

        {/* Stage Body */}
        <div style={{ flex: 1, minHeight: 0, overflowY: "auto", padding: 20, background: "#F8FAFC" }}>
          {!blueprint ? (
            <div
              style={{
                height: "100%",
                minHeight: 360,
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                justifyContent: "center",
                textAlign: "center",
                color: "#64748B",
                padding: 28,
              }}
            >
              <div style={{ fontSize: 16, fontWeight: 700, color: "#111827", marginBottom: 8 }}>
                文案一键拆解机制蓝图 · 导出矢量 SVG / PDF / 单页 PPTX
              </div>
              <div style={{ fontSize: 12.5, maxWidth: 520, lineHeight: 1.75 }}>
                输入通路文案、给药机制或催化反应，即可自动识别药物 SMILES 分子结构、生物膜/核膜分区与抑制关系，
                支持「可视化节点拖拽微调」和「自然语言多轮迭代」，并可生成 BioRender / Blender 3D / ChemDraw 规范 Prompt。
              </div>
            </div>
          ) : stageTab === "preview" ? (
            <div style={{ display: "flex", flexDirection: "column", gap: 14, maxWidth: 960, margin: "0 auto" }}>
              {!currentVersion ? (
                <div style={{ padding: 28, background: "#FFFFFF", borderRadius: 14, border: "1px solid rgba(15, 23, 42, 0.08)", textAlign: "center" }}>
                  <div style={{ fontSize: 14, fontWeight: 600, color: "#111827", marginBottom: 10 }}>
                    蓝图已就绪（{blueprint.nodes.length} 个节点 · {blueprint.edges.length} 条关系）
                  </div>
                  <button
                    type="button"
                    disabled={isBusy}
                    onClick={() => void handleRenderFromBlueprint(blueprint)}
                    className="studio-btn-dark"
                    style={{ height: 36, padding: "0 18px" }}
                  >
                    立即绘制机制图 →
                  </button>
                </div>
              ) : (
                <>
                  {/* Main Rendered Figure Card */}
                  <div
                    style={{
                      background: "#FFFFFF",
                      borderRadius: 16,
                      border: "1px solid rgba(15, 23, 42, 0.09)",
                      boxShadow: "0 6px 24px rgba(15, 23, 42, 0.05)",
                      overflow: "hidden",
                    }}
                  >
                    <div
                      style={{
                        padding: "10px 14px",
                        borderBottom: "1px solid rgba(15, 23, 42, 0.06)",
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "space-between",
                        gap: 10,
                        flexWrap: "wrap",
                      }}
                    >
                      <div style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
                        <span className="font-mono" style={{ fontSize: 11, fontWeight: 700, padding: "2px 8px", borderRadius: 6, background: "#F1F5F9", color: "#111827" }}>
                          {currentVersion.version_id.toUpperCase()}
                        </span>
                        <span style={{ fontSize: 12, color: "#475569" }}>
                          {currentVersion.engine} · {currentVersion.width}×{currentVersion.height} px
                        </span>
                      </div>

                      <div style={{ display: "inline-flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
                        {currentVersion.png_url && (
                          <button
                            type="button"
                            className="studio-btn-ghost"
                            style={{ height: 28, padding: "0 9px", fontSize: 11.5 }}
                            onClick={() => setZoomOpen(true)}
                          >
                            <Maximize2 size={12} /> 放大查看
                          </button>
                        )}
                        {currentVersion.png_url && (
                          <a
                            href={currentVersion.png_url}
                            download={`mechanism_${currentVersion.version_id}.png`}
                            className="studio-btn-ghost"
                            style={{ height: 28, padding: "0 9px", fontSize: 11.5, textDecoration: "none" }}
                          >
                            <Download size={12} /> PNG
                          </a>
                        )}
                        {Object.entries(currentVersion.source_urls || {}).map(([ext, url]) => (
                          <a
                            key={ext}
                            href={url}
                            download={ext === "blender_py" ? `mechanism_${currentVersion.version_id}.py` : `mechanism_${currentVersion.version_id}.${ext}`}
                            className="studio-btn-ghost"
                            style={{ height: 28, padding: "0 9px", fontSize: 11.5, textDecoration: "none" }}
                          >
                            {ext === "blender_py" ? "Blender .py" : ext === "pptx" ? "单页 .pptx" : `.${ext.toUpperCase()}`}
                          </a>
                        ))}
                        {onInsertFigureToSlide && (
                          <button
                            type="button"
                            disabled={!hasActiveSlide || isBusy}
                            onClick={() => void handleInsertSlide()}
                            className="studio-btn-dark"
                            style={{ height: 28, padding: "0 12px", fontSize: 11.5, background: "#111827" }}
                          >
                            {hasActiveSlide ? "插入当前 PPT 页" : "需先打开 PPT"}
                          </button>
                        )}
                      </div>
                    </div>

                    <div
                      onClick={() => currentVersion.png_url && setZoomOpen(true)}
                      style={{
                        background: "#FFFFFF",
                        padding: 12,
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "center",
                        cursor: "zoom-in",
                        minHeight: 320,
                      }}
                    >
                      {currentVersion.png_url && (
                        <img
                          src={currentVersion.png_url}
                          alt={currentVersion.title}
                          style={{ maxWidth: "100%", maxHeight: "54vh", objectFit: "contain", display: "block" }}
                        />
                      )}
                    </div>

                    {currentVersion.qa_notes?.length > 0 && (
                      <div style={{ padding: "8px 14px", background: "#F8FAFC", borderTop: "1px solid rgba(15, 23, 42, 0.06)", fontSize: 11.5, color: "#475569" }}>
                        {currentVersion.qa_notes.join(" · ")}
                      </div>
                    )}
                  </div>

                  {/* Iterative Conversational Refinement Bar */}
                  <div
                    style={{
                      background: "#FFFFFF",
                      borderRadius: 14,
                      border: "1px solid rgba(15, 23, 42, 0.09)",
                      padding: 14,
                      display: "flex",
                      flexDirection: "column",
                      gap: 10,
                    }}
                  >
                    <div style={{ fontSize: 12.5, fontWeight: 700, color: "#111827" }}>
                      多轮对话微调（保留当前结构，输入自然语言直接迭代下一版）
                    </div>
                    <div style={{ display: "flex", gap: 8 }}>
                      <input
                        className="editorial-input"
                        value={refineFeedback}
                        onChange={(e) => setRefineFeedback(e.target.value)}
                        onKeyDown={(e) => {
                          if (e.key === "Enter" && !e.shiftKey) {
                            e.preventDefault();
                            void handleRefine();
                          }
                        }}
                        placeholder="例：新增线粒体 ROS 凋亡节点 / 强化抑制红 T 棒 / 切换 Blender 3D / 转无字底图..."
                        style={{ flex: 1, height: 36, borderRadius: 10, fontSize: 12.5 }}
                      />
                      <button
                        type="button"
                        disabled={isBusy || !refineFeedback.trim()}
                        onClick={() => void handleRefine()}
                        className="studio-btn-dark"
                        style={{ height: 36, padding: "0 16px", fontSize: 12.5, background: "#111827", whiteSpace: "nowrap" }}
                      >
                        {workingStep === "refine" ? <Loader2 size={13} /> : <RefreshCw size={13} />}
                        继续微调 →
                      </button>
                    </div>
                    <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                      {QUICK_REFINE_CHIPS.map((chip) => (
                        <button
                          key={chip}
                          type="button"
                          disabled={isBusy}
                          onClick={() => void handleRefine(chip)}
                          style={{
                            height: 24,
                            padding: "0 10px",
                            borderRadius: 99,
                            border: "1px solid rgba(15, 23, 42, 0.10)",
                            background: "#F8FAFC",
                            color: "#475569",
                            fontSize: 11,
                            cursor: "pointer",
                          }}
                        >
                          {chip}
                        </button>
                      ))}
                    </div>
                  </div>
                </>
              )}
            </div>
          ) : stageTab === "blueprint" ? (
            <div style={{ display: "flex", flexDirection: "column", gap: 14, maxWidth: 960, margin: "0 auto" }}>
              {/* Title & Subtitle */}
              <div style={{ background: "#FFFFFF", borderRadius: 14, border: "1px solid rgba(15, 23, 42, 0.08)", padding: 14, display: "grid", gridTemplateColumns: "1.4fr 1fr", gap: 10 }}>
                <label style={{ fontSize: 11.5 }}>
                  <div style={{ fontWeight: 600, color: "#475569", marginBottom: 4 }}>图题（Title）</div>
                  <input
                    className="editorial-input"
                    value={blueprint.title}
                    onChange={(e) => setBlueprint({ ...blueprint, title: e.target.value })}
                    style={{ height: 32, borderRadius: 8, fontSize: 12.5 }}
                  />
                </label>
                <label style={{ fontSize: 11.5 }}>
                  <div style={{ fontWeight: 600, color: "#475569", marginBottom: 4 }}>右上副题（Subtitle）</div>
                  <input
                    className="editorial-input"
                    value={blueprint.subtitle}
                    onChange={(e) => setBlueprint({ ...blueprint, subtitle: e.target.value })}
                    style={{ height: 32, borderRadius: 8, fontSize: 12 }}
                  />
                </label>
              </div>

              {/* Editable Nodes */}
              <div style={{ background: "#FFFFFF", borderRadius: 14, border: "1px solid rgba(15, 23, 42, 0.08)", padding: 14, display: "flex", flexDirection: "column", gap: 10 }}>
                <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
                  <span style={{ fontSize: 13, fontWeight: 700, color: "#111827" }}>节点列表（实体 / 分子 / 细胞器）</span>
                  <button type="button" className="studio-btn-ghost" style={{ height: 28, fontSize: 11.5 }} onClick={addNode}>
                    <Plus size={12} /> 新增节点
                  </button>
                </div>

                {blueprint.nodes.map((node, ni) => (
                  <div
                    key={node.id}
                    style={{
                      display: "grid",
                      gridTemplateColumns: "1.1fr 1.1fr 0.9fr 0.9fr 0.8fr 1.1fr auto",
                      gap: 6,
                      alignItems: "center",
                      padding: 8,
                      borderRadius: 10,
                      background: "#F8FAFC",
                      border: "1px solid rgba(15, 23, 42, 0.06)",
                    }}
                  >
                    <input
                      className="editorial-input"
                      value={node.label}
                      onChange={(e) => updateNode(ni, { label: e.target.value })}
                      placeholder="短标签"
                      style={{ height: 28, fontSize: 11.5, borderRadius: 7 }}
                    />
                    <input
                      className="editorial-input"
                      value={node.sublabel}
                      onChange={(e) => updateNode(ni, { sublabel: e.target.value })}
                      placeholder="机制简注"
                      style={{ height: 28, fontSize: 11.5, borderRadius: 7 }}
                    />
                    <StudioSelect
                      value={node.zone_id}
                      onChange={(val) => updateNode(ni, { zone_id: val })}
                      options={blueprint.zones.map((z) => ({ value: z.id, label: z.title }))}
                      style={{ width: "100%", height: 28, fontSize: 11 }}
                    />
                    <StudioSelect
                      value={node.icon_type}
                      onChange={(val) => updateNode(ni, { icon_type: val as MechanismIconType })}
                      options={ICON_OPTIONS}
                      style={{ width: "100%", height: 28, fontSize: 11 }}
                    />
                    <StudioSelect
                      value={node.emphasis}
                      onChange={(val) => updateNode(ni, { emphasis: val as MechanismEmphasis })}
                      options={EMPHASIS_OPTIONS}
                      style={{ width: "100%", height: 28, fontSize: 11 }}
                    />
                    <input
                      className="editorial-input font-mono"
                      value={node.smiles || ""}
                      onChange={(e) => updateNode(ni, { smiles: e.target.value })}
                      placeholder="SMILES（可选）"
                      style={{ height: 28, fontSize: 10.5, borderRadius: 7 }}
                    />
                    <button
                      type="button"
                      onClick={() => removeNode(ni)}
                      disabled={blueprint.nodes.length <= 2}
                      style={{ border: "none", background: "transparent", cursor: "pointer", color: "#94A3B8", padding: 4 }}
                      title="删除节点"
                    >
                      <Trash2 size={13} />
                    </button>
                  </div>
                ))}
              </div>

              {/* Editable Edges */}
              <div style={{ background: "#FFFFFF", borderRadius: 14, border: "1px solid rgba(15, 23, 42, 0.08)", padding: 14, display: "flex", flexDirection: "column", gap: 10 }}>
                <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
                  <span style={{ fontSize: 13, fontWeight: 700, color: "#111827" }}>关系连线（激活 → / 抑制 ⊣）</span>
                  <button type="button" className="studio-btn-ghost" style={{ height: 28, fontSize: 11.5 }} onClick={addEdge}>
                    <Plus size={12} /> 新增连线
                  </button>
                </div>

                {blueprint.edges.map((edge, ei) => (
                  <div
                    key={`${edge.source}_${edge.target}_${ei}`}
                    style={{
                      display: "grid",
                      gridTemplateColumns: "1fr 1fr 1fr 1fr auto",
                      gap: 8,
                      alignItems: "center",
                      padding: 8,
                      borderRadius: 10,
                      background: "#F8FAFC",
                      border: "1px solid rgba(15, 23, 42, 0.06)",
                    }}
                  >
                    <StudioSelect
                      value={edge.source}
                      onChange={(val) => updateEdge(ei, { source: val })}
                      options={blueprint.nodes.map((n) => ({ value: n.id, label: n.label }))}
                      style={{ width: "100%", height: 28, fontSize: 11.5 }}
                    />
                    <StudioSelect
                      value={edge.target}
                      onChange={(val) => updateEdge(ei, { target: val })}
                      options={blueprint.nodes.map((n) => ({ value: n.id, label: n.label }))}
                      style={{ width: "100%", height: 28, fontSize: 11.5 }}
                    />
                    <StudioSelect
                      value={edge.kind}
                      onChange={(val) => updateEdge(ei, { kind: val as MechanismEdgeKind })}
                      options={EDGE_KIND_OPTIONS}
                      style={{ width: "100%", height: 28, fontSize: 11.5 }}
                    />
                    <input
                      className="editorial-input"
                      value={edge.label}
                      onChange={(e) => updateEdge(ei, { label: e.target.value })}
                      placeholder="连线标注"
                      style={{ height: 28, fontSize: 11.5, borderRadius: 7 }}
                    />
                    <button
                      type="button"
                      onClick={() =>
                        setBlueprint({ ...blueprint, edges: blueprint.edges.filter((_, idx) => idx !== ei) })
                      }
                      style={{ border: "none", background: "transparent", cursor: "pointer", color: "#94A3B8", padding: 4 }}
                    >
                      <Trash2 size={13} />
                    </button>
                  </div>
                ))}

                <div style={{ display: "flex", justifyContent: "flex-end", paddingTop: 4 }}>
                  <button
                    type="button"
                    disabled={isBusy}
                    onClick={() => void handleRenderFromBlueprint(blueprint)}
                    className="studio-btn-dark"
                    style={{ height: 36, padding: "0 20px", fontSize: 12.5, background: "#111827" }}
                  >
                    {workingStep === "render" ? <Loader2 size={13} /> : <Sparkles size={13} />}
                    应用蓝图改动并重绘 →
                  </button>
                </div>
              </div>
            </div>
          ) : (
            /* Tab 3: Structured Prompt & Bilingual Legends */
            <div style={{ display: "flex", flexDirection: "column", gap: 14, maxWidth: 960, margin: "0 auto" }}>
              <div style={{ background: "#FFFFFF", borderRadius: 14, border: "1px solid rgba(15, 23, 42, 0.08)", padding: 14, display: "flex", flexDirection: "column", gap: 8 }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <span style={{ fontSize: 13, fontWeight: 700, color: "#111827" }}>
                    结构化机制图 Prompt（已按 BioRender / Blender / ChemDraw 规范编译）
                  </span>
                  <button
                    type="button"
                    className="studio-btn-ghost"
                    style={{ height: 28, fontSize: 11.5 }}
                    onClick={() => handleCopy("prompt", blueprint.compiled_prompt)}
                  >
                    {copiedKey === "prompt" ? <Check size={12} /> : <Copy size={12} />}
                    {copiedKey === "prompt" ? "已复制" : "复制 Prompt"}
                  </button>
                </div>
                <textarea
                  rows={10}
                  className="editorial-textarea font-mono"
                  value={blueprint.compiled_prompt}
                  onChange={(e) => setBlueprint({ ...blueprint, compiled_prompt: e.target.value })}
                  style={{ fontSize: 11.5, lineHeight: 1.55, borderRadius: 10 }}
                />
              </div>

              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
                <div style={{ background: "#FFFFFF", borderRadius: 14, border: "1px solid rgba(15, 23, 42, 0.08)", padding: 14, display: "flex", flexDirection: "column", gap: 8 }}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                    <span style={{ fontSize: 12.5, fontWeight: 700, color: "#111827" }}>中文 Figure Legend（写入 PPT 备注）</span>
                    <button
                      type="button"
                      className="studio-btn-ghost"
                      style={{ height: 26, fontSize: 11 }}
                      onClick={() => handleCopy("zh", blueprint.legend_zh)}
                    >
                      {copiedKey === "zh" ? <Check size={11} /> : <Copy size={11} />}
                      {copiedKey === "zh" ? "已复制" : "复制"}
                    </button>
                  </div>
                  <textarea
                    rows={4}
                    className="editorial-textarea"
                    value={blueprint.legend_zh}
                    onChange={(e) => setBlueprint({ ...blueprint, legend_zh: e.target.value })}
                    style={{ fontSize: 12, lineHeight: 1.6, borderRadius: 8 }}
                  />
                </div>

                <div style={{ background: "#FFFFFF", borderRadius: 14, border: "1px solid rgba(15, 23, 42, 0.08)", padding: 14, display: "flex", flexDirection: "column", gap: 8 }}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                    <span style={{ fontSize: 12.5, fontWeight: 700, color: "#111827" }}>English Figure Legend</span>
                    <button
                      type="button"
                      className="studio-btn-ghost"
                      style={{ height: 26, fontSize: 11 }}
                      onClick={() => handleCopy("en", blueprint.legend_en)}
                    >
                      {copiedKey === "en" ? <Check size={11} /> : <Copy size={11} />}
                      {copiedKey === "en" ? "Copied" : "Copy"}
                    </button>
                  </div>
                  <textarea
                    rows={4}
                    className="editorial-textarea"
                    value={blueprint.legend_en}
                    onChange={(e) => setBlueprint({ ...blueprint, legend_en: e.target.value })}
                    style={{ fontSize: 12, lineHeight: 1.6, borderRadius: 8 }}
                  />
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* 1:1 Lightbox */}
      {zoomOpen && currentVersion?.png_url && (
        <div className="studio-modal-backdrop" style={{ zIndex: 1020 }} onClick={() => setZoomOpen(false)}>
          <div
            style={{
              maxWidth: "90vw",
              maxHeight: "90vh",
              background: "#FFFFFF",
              border: "1px solid rgba(15, 23, 42, 0.10)",
              borderRadius: 18,
              boxShadow: "var(--shadow-lg)",
              padding: 16,
              display: "flex",
              flexDirection: "column",
              gap: 12,
            }}
            onClick={(e) => e.stopPropagation()}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <span style={{ fontSize: 14, fontWeight: 700, color: "#111827" }}>
                {currentVersion.title} · {currentVersion.version_id.toUpperCase()} ({currentVersion.width}×{currentVersion.height})
              </span>
              <button type="button" className="studio-icon-btn" onClick={() => setZoomOpen(false)}>
                <X size={16} />
              </button>
            </div>
            <img
              src={currentVersion.png_url}
              alt={currentVersion.title}
              style={{ maxWidth: "84vw", maxHeight: "76vh", objectFit: "contain" }}
            />
          </div>
        </div>
      )}
    </div>
  );
};
