import React, { useEffect, useRef, useState } from "react";
import type {
  ArchetypeId,
  ArchetypeInfo,
  AssetUrlBundle,
  DisciplineId,
  FigureSpec,
  MechModeInfo,
  OriginPresetInfo,
  SlideSpec,
} from "../types/deckSpec";

interface FigureWorkbenchProps {
  deckId: string;
  paletteId: string;
  discipline?: DisciplineId;
  disciplineInfo?: import("../types/deckSpec").DisciplineInfo;
  accentColor?: string;
  slide: SlideSpec;
  archetypes: ArchetypeInfo[];
  originPresets: OriginPresetInfo[];
  mechModes: MechModeInfo[];
  assetUrls: Record<string, AssetUrlBundle>;
  busy: boolean;
  onRegenerate: () => Promise<void>;
  onOpenLiteratureSplitter?: () => void;
  onRefineOrSwitch: (params: {
    asset_id?: string;
    selected_candidate_idx?: number;
    refinement_instruction?: string;
    archetype_override?: ArchetypeId;
    smiles_override?: string;
    fixed_bond_length_px?: number;
    origin_preset?: string;
    render_mode?: string;
    mech_mode_override?: string;
    chem_style_override?: string;
    style_3d_override?: string;
    rotation_deg_override?: number[];
    show_nonpolar_h_override?: boolean;
    plot_data_override?: Record<string, unknown>;
    mech_data_override?: Record<string, unknown>;
  }) => Promise<void>;
  onUploadReplacement: (file: File, assetId: string) => Promise<void>;
}

interface StyleCardOption {
  id: string;
  group: string;
  label: string;
  swatchA: string;
  swatchB: string;
}

const CHEM_STYLES_2D: StyleCardOption[] = [
  { id: "acs1996", group: "标准线稿", label: "杂原子着色", swatchA: "#1E293B", swatchB: "#00468B" },
  { id: "minimal_mono", group: "标准线稿", label: "纯黑极简", swatchA: "#111827", swatchB: "#6B7280" },
  { id: "nature_burgundy", group: "期刊单色", label: "绛红手绘", swatchA: "#7C1D35", swatchB: "#B91C1C" },
  { id: "jacs_terracotta", group: "期刊单色", label: "砖红印刷", swatchA: "#9A3412", swatchB: "#C2410C" },
  { id: "shaded_scaffold", group: "重点标注", label: "环骨架填色", swatchA: "#1E293B", swatchB: "#93C5FD" },
  { id: "reactive_spot", group: "重点标注", label: "反应位点高亮", swatchA: "#1E293B", swatchB: "#2563EB" },
];

const STYLES_3D: StyleCardOption[] = [
  { id: "ball_stick", group: "球棍建模", label: "经典灰碳", swatchA: "#687482", swatchB: "#D42430" },
  { id: "pymol_neon_green", group: "球棍建模", label: "PyMOL 亮绿", swatchA: "#3AE048", swatchB: "#446CFF" },
  { id: "metallic_studio", group: "球棍建模", label: "高光金属", swatchA: "#A4ACB8", swatchB: "#1E3A8A" },
  { id: "stick_clean", group: "棒状模型", label: "纯化学键", swatchA: "#5292A6", swatchB: "#D42430" },
  { id: "spacefill_cpk", group: "空间填充", label: "范德华球", swatchA: "#5C6068", swatchB: "#305CD4" },
];

const VIEW_PRESETS_3D: Array<{ label: string; deg: number[] }> = [
  { label: "正面", deg: [0, 0, 0] },
  { label: "俯视", deg: [35, 0, 0] },
  { label: "侧视", deg: [10, 55, 0] },
  { label: "翻转", deg: [0, 90, 0] },
];

export const FigureWorkbench: React.FC<FigureWorkbenchProps> = ({
  discipline = "chem_pharma",
  disciplineInfo,
  accentColor = "var(--nature-crimson)",
  slide,
  originPresets,
  mechModes,
  assetUrls,
  busy,
  onRegenerate,
  onOpenLiteratureSplitter,
  onRefineOrSwitch,
  onUploadReplacement,
}) => {
  const fig: FigureSpec | null | undefined = slide.figure_spec;
  const [smilesInput, setSmilesInput] = useState("");
  const [bondLen, setBondLen] = useState<number>(28);
  const [paramDraft, setParamDraft] = useState<Record<string, string>>({});
  const uploadRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    setSmilesInput("");
    setParamDraft({});
    const bLen = slide.figure_spec?.assets?.[0]?.fixed_bond_length_px;
    if (typeof bLen === "number" && bLen >= 20 && bLen <= 42) {
      setBondLen(bLen);
    }
  }, [slide.slide_no, fig?.figure_id]);

  if (!fig) {
    return (
      <aside
        style={{
          width: 348,
          background: "var(--surface-pure)",
          borderLeft: "1px solid var(--rule-hairline)",
          padding: 24,
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
          alignItems: "center",
          color: "var(--ink-muted)",
          textAlign: "center",
          flexShrink: 0,
          fontSize: 13,
        }}
      >
        封面 / 目录 / 尾页
      </aside>
    );
  }

  const primaryAsset = fig.assets[0];
  const bundle = primaryAsset ? assetUrls[primaryAsset.asset_id] : undefined;
  const activeUrl = bundle?.png_url;
  const is2D = primaryAsset?.engine === "chemdraw_rdkit";
  const is3D = primaryAsset?.engine === "cylview_3d";
  const isChart = primaryAsset?.engine === "origin_plot";
  const isMech = primaryAsset?.engine === "vector_mech";
  const curRot = primaryAsset?.rotation_deg || [0, 0, 0];
  const cur2DStyle = primaryAsset?.chem_style || "acs1996";
  const cur3DStyle = primaryAsset?.style_3d || "ball_stick";
  const curPreset = primaryAsset?.preset || originPresets.find((p) => p.discipline === discipline)?.id || "nature_grouped_bar";
  const curMechMode = primaryAsset?.mech_mode || mechModes.find((m) => m.discipline === discipline)?.id || "roadmap_4stage";

  const sortedOrigin = [...originPresets].sort((a, b) => Number(b.discipline === discipline) - Number(a.discipline === discipline));
  const sortedMech = [...mechModes].sort((a, b) => Number(b.discipline === discipline) - Number(a.discipline === discipline));

  const supportsMolecules = discipline === "chem_pharma" || discipline === "materials_energy";
  const mechTabLabel =
    discipline === "bio_life"
      ? "信号通路"
      : discipline === "clinical_med"
        ? "CONSORT 流程"
        : discipline === "cs_engineering"
          ? "系统架构"
          : discipline === "social_econ"
            ? "SEM 路径"
            : discipline === "materials_energy"
              ? "能垒/机理"
              : "机理路线";

  const modeTabs: Array<{ id: ArchetypeId; label: string; active: boolean; extra?: Record<string, string> }> =
    discipline === "chem_pharma"
      ? [
          { id: "A05_chemdraw_halo", label: "2D 结构", active: is2D },
          { id: "A04_cylview_3d", label: "3D 构象", active: is3D },
          { id: "A06_origin_suite", label: "定量图表", active: isChart, extra: { origin_preset: curPreset } },
          { id: "A10_vector_cycle", label: mechTabLabel, active: isMech, extra: { mech_mode_override: curMechMode } },
        ]
      : supportsMolecules
        ? [
            { id: "A06_origin_suite", label: "定量图表", active: isChart, extra: { origin_preset: curPreset } },
            { id: "A10_vector_cycle", label: mechTabLabel, active: isMech, extra: { mech_mode_override: curMechMode } },
            { id: "A05_chemdraw_halo", label: "2D 配体", active: is2D },
            { id: "A04_cylview_3d", label: "3D 配体", active: is3D },
          ]
        : [
            { id: "A06_origin_suite", label: "定量图表", active: isChart, extra: { origin_preset: curPreset } },
            { id: "A10_vector_cycle", label: mechTabLabel, active: isMech, extra: { mech_mode_override: curMechMode } },
          ];

  const paramFields: Array<{ key: string; label: string; placeholder: string; target: "plot" | "mech" }> = (() => {
    if (isChart && curPreset === "bio_volcano_plot") {
      return [{ key: "gene_names", label: "标注基因（逗号分隔）", placeholder: "CXCL9, GZMB, PDCD1, TOX", target: "plot" }];
    }
    if (isChart && curPreset === "clinical_km_survival") {
      return [
        { key: "exp_label", label: "实验组名称", placeholder: "Experimental Arm", target: "plot" },
        { key: "ctl_label", label: "对照组名称", placeholder: "Standard Control", target: "plot" },
        { key: "hr_text", label: "HR 与 P 值标注", placeholder: "HR = 0.58 (0.44-0.76) p < 0.001", target: "plot" },
      ];
    }
    if (isChart) {
      return [
        { key: "xlabel", label: "横轴标题", placeholder: "输入 X 轴指标名称", target: "plot" },
        { key: "ylabel", label: "纵轴标题", placeholder: "输入 Y 轴指标名称", target: "plot" },
      ];
    }
    if (isMech && curMechMode === "bio_signaling_pathway") {
      return [
        { key: "receptor", label: "膜受体节点", placeholder: "RTK / Receptor", target: "mech" },
        { key: "kinase_1", label: "上游激酶", placeholder: "JAK / RAS Phospho.", target: "mech" },
        { key: "target_gene", label: "核内效应基因", placeholder: "CXCL9 / GZMB", target: "mech" },
      ];
    }
    if (isMech && curMechMode === "clinical_consort_flow") {
      return [
        { key: "assessed", label: "筛查纳入", placeholder: "Assessed (n = 560)", target: "mech" },
        { key: "excluded", label: "排除说明", placeholder: "Excluded (n = 140)", target: "mech" },
        { key: "randomized", label: "随机分组", placeholder: "Randomized 1:1 (n = 420)", target: "mech" },
      ];
    }
    if (isMech && curMechMode === "cs_system_architecture") {
      return [
        { key: "input_a", label: "输入流 A", placeholder: "Visual / Spatial Stream X", target: "mech" },
        { key: "core_title", label: "核心架构标题", placeholder: "Core Sparse Attention Architecture", target: "mech" },
        { key: "fusion_block", label: "融合模块", placeholder: "Cross-Modal Sparse Fusion", target: "mech" },
        { key: "head", label: "输出头与指标", placeholder: "Prediction Head AUROC 0.962", target: "mech" },
      ];
    }
    if (isMech && curMechMode === "social_sem_framework") {
      return [
        { key: "x_var", label: "自变量 (X)", placeholder: "Independent (X) Policy Input", target: "mech" },
        { key: "m_var", label: "中介变量 (M)", placeholder: "Mediator (M) Info Transparency", target: "mech" },
        { key: "y_var", label: "因变量 (Y)", placeholder: "Outcome (Y) TFP & Resilience", target: "mech" },
        { key: "w_var", label: "调节变量 (W)", placeholder: "Moderator (W) Institutional Env.", target: "mech" },
      ];
    }
    return [];
  })();

  const applyParamDraft = async () => {
    if (!primaryAsset || paramFields.length === 0) return;
    const plotPatch: Record<string, unknown> = {};
    const mechPatch: Record<string, unknown> = {};
    for (const f of paramFields) {
      const val = (paramDraft[f.key] ?? "").trim();
      if (!val) continue;
      if (f.target === "plot") plotPatch[f.key] = val;
      else mechPatch[f.key] = val;
    }
    if (Object.keys(plotPatch).length === 0 && Object.keys(mechPatch).length === 0) return;
    await onRefineOrSwitch({
      asset_id: primaryAsset.asset_id,
      plot_data_override: Object.keys(plotPatch).length > 0 ? plotPatch : undefined,
      mech_data_override: Object.keys(mechPatch).length > 0 ? mechPatch : undefined,
    });
  };

  return (
    <aside
      style={{
        width: 356,
        background: "var(--surface-pure)",
        borderLeft: "1px solid var(--rule-hairline)",
        display: "flex",
        flexDirection: "column",
        height: "100%",
        overflowY: "auto",
        flexShrink: 0,
      }}
    >
      <div
        style={{
          padding: "13px 16px",
          borderBottom: "1px solid var(--rule-strong)",
          borderTop: `2px solid ${accentColor}`,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <span
            style={{
              width: 8,
              height: 8,
              borderRadius: 99,
              background: accentColor,
              display: "inline-block",
            }}
          />
          <span className="font-serif" style={{ fontWeight: 700, fontSize: 15.5, color: "var(--ink-primary)" }}>
            科研配图工作台
          </span>
        </div>
        <button
          type="button"
          className="btn-editorial-primary"
          disabled={busy}
          onClick={onRegenerate}
          style={{ padding: "5px 12px", fontSize: 12, background: accentColor, borderColor: accentColor }}
        >
          重绘
        </button>
      </div>

      <div style={{ padding: 15, display: "flex", flexDirection: "column", gap: 14 }}>
        {/* Transparent Figure Preview */}
        <div>
          <div
            className="alpha-checkerboard"
            style={{
              width: "100%",
              height: 176,
              borderRadius: 2,
              border: "1px solid #D6D2C8",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              overflow: "hidden",
              padding: 10,
            }}
          >
            {activeUrl ? (
              <img
                key={activeUrl}
                src={activeUrl}
                alt="Figure preview"
                style={{ maxWidth: "100%", maxHeight: "100%", objectFit: "contain" }}
              />
            ) : (
              <span style={{ fontSize: 12, color: "var(--ink-muted)" }}>暂无预览</span>
            )}
          </div>

          {(bundle?.cdxml_url || bundle?.svg_url || bundle?.sdf_url || bundle?.csv_url) && (
            <div style={{ display: "flex", flexWrap: "wrap", gap: 6, marginTop: 8 }}>
              {bundle.csv_url && (
                <a className="btn-editorial-ghost font-mono" style={{ padding: "3px 8px", fontSize: 11, textDecoration: "none" }} href={bundle.csv_url} download>
                  .csv
                </a>
              )}
              {bundle.cdxml_url && (
                <a className="btn-editorial-ghost font-mono" style={{ padding: "3px 8px", fontSize: 11, textDecoration: "none" }} href={bundle.cdxml_url} download>
                  .cdxml
                </a>
              )}
              {bundle.svg_url && (
                <a className="btn-editorial-ghost font-mono" style={{ padding: "3px 8px", fontSize: 11, textDecoration: "none" }} href={bundle.svg_url} download>
                  .svg
                </a>
              )}
              {bundle.sdf_url && (
                <a className="btn-editorial-ghost font-mono" style={{ padding: "3px 8px", fontSize: 11, textDecoration: "none" }} href={bundle.sdf_url} download>
                  .sdf
                </a>
              )}
            </div>
          )}
        </div>

        {/* 4-Modality Figure Engine Switcher */}
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "1fr 1fr",
            padding: 3,
            background: "var(--paper-bg)",
            border: "1px solid #D6D2C8",
            borderRadius: 3,
            gap: 3,
          }}
        >
          {modeTabs.map((tab) => (
            <button
              key={tab.id}
              type="button"
              disabled={busy}
              onClick={() =>
                onRefineOrSwitch({
                  archetype_override: tab.id,
                  smiles_override:
                    tab.id === "A05_chemdraw_halo" || tab.id === "A04_cylview_3d"
                      ? smilesInput || primaryAsset?.smiles || undefined
                      : undefined,
                  ...tab.extra,
                })
              }
              style={{
                padding: "6px 8px",
                fontSize: 12,
                fontWeight: 700,
                borderRadius: 2,
                cursor: "pointer",
                border: "none",
                background: tab.active ? accentColor : "transparent",
                color: tab.active ? "#FFFFFF" : "var(--ink-secondary)",
              }}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {/* Origin Quantitative Chart Selector */}
        {primaryAsset && isChart && (
          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            <div style={{ fontSize: 12, color: "var(--ink-secondary)", fontWeight: 600 }}>期刊定量图表模板</div>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 6, maxHeight: 260, overflowY: "auto" }}>
              {sortedOrigin.map((op) => {
                const selected = curPreset === op.id;
                const matched = op.discipline === discipline;
                return (
                  <button
                    key={op.id}
                    type="button"
                    disabled={busy}
                    onClick={() => onRefineOrSwitch({ asset_id: primaryAsset.asset_id, origin_preset: op.id })}
                    style={{
                      textAlign: "left",
                      padding: "7px 9px",
                      borderRadius: 2,
                      cursor: "pointer",
                      border: selected ? `1.5px solid ${accentColor}` : "1px solid #DCD8CF",
                      background: selected ? "var(--paper-bg)" : "#FFFFFF",
                    }}
                  >
                    <div style={{ fontSize: 10, color: matched ? accentColor : "var(--ink-muted)", fontWeight: matched ? 700 : 400 }}>
                      {op.group}{matched ? " · 推荐" : ""}
                    </div>
                    <div style={{ fontSize: 12, fontWeight: 700, color: selected ? accentColor : "var(--ink-primary)", marginTop: 2 }}>
                      {op.label}
                    </div>
                  </button>
                );
              })}
            </div>
          </div>
        )}

        {/* Vector Mechanism / Architecture Selector */}
        {primaryAsset && isMech && (
          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            <div style={{ fontSize: 12, color: "var(--ink-secondary)", fontWeight: 600 }}>矢量流程图 / 机理模板</div>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 6, maxHeight: 260, overflowY: "auto" }}>
              {sortedMech.map((mm) => {
                const selected = curMechMode === mm.id;
                const matched = mm.discipline === discipline;
                return (
                  <button
                    key={mm.id}
                    type="button"
                    disabled={busy}
                    onClick={() => onRefineOrSwitch({ asset_id: primaryAsset.asset_id, mech_mode_override: mm.id })}
                    style={{
                      textAlign: "left",
                      padding: "7px 9px",
                      borderRadius: 2,
                      cursor: "pointer",
                      border: selected ? `1.5px solid ${accentColor}` : "1px solid #DCD8CF",
                      background: selected ? "var(--paper-bg)" : "#FFFFFF",
                    }}
                  >
                    <div style={{ fontSize: 10, color: matched ? accentColor : "var(--ink-muted)", fontWeight: matched ? 700 : 400 }}>
                      {mm.group}{matched ? " · 推荐" : ""}
                    </div>
                    <div style={{ fontSize: 12, fontWeight: 700, color: selected ? accentColor : "var(--ink-primary)", marginTop: 2 }}>
                      {mm.label}
                    </div>
                  </button>
                );
              })}
            </div>
          </div>
        )}

        {/* Molecule Input (only shown in 2D / 3D molecule modes) */}
        {(is2D || is3D) && (
          <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
            <span style={{ fontSize: 12, color: "var(--ink-secondary)", fontWeight: 600 }}>药名或 SMILES</span>
            {disciplineInfo?.quick_compounds && disciplineInfo.quick_compounds.length > 0 && (
              <div style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
                {disciplineInfo.quick_compounds.map((qc) => (
                  <button
                    key={qc.name}
                    type="button"
                    disabled={busy}
                    onClick={() => {
                      setSmilesInput(qc.smiles);
                      onRefineOrSwitch({
                        asset_id: primaryAsset?.asset_id,
                        smiles_override: qc.smiles,
                        fixed_bond_length_px: is2D ? bondLen : undefined,
                      });
                    }}
                    style={{
                      fontSize: 10.5,
                      padding: "2px 7px",
                      borderRadius: 2,
                      border: "1px solid #DCD8CF",
                      background: "var(--paper-bg)",
                      color: "var(--ink-secondary)",
                      cursor: "pointer",
                    }}
                  >
                    {qc.name}
                  </button>
                ))}
              </div>
            )}
            <div style={{ display: "flex", gap: 6 }}>
              <input
                className="editorial-input font-mono"
                placeholder={primaryAsset?.smiles || "Osimertinib / 青蒿素"}
                value={smilesInput}
                onChange={(e) => setSmilesInput(e.target.value)}
                style={{ flex: 1, fontSize: 11.5 }}
              />
              <button
                type="button"
                className="btn-editorial-navy"
                disabled={busy}
                onClick={() =>
                  onRefineOrSwitch({
                    asset_id: primaryAsset?.asset_id,
                    smiles_override: smilesInput || primaryAsset?.smiles || undefined,
                    fixed_bond_length_px: is2D ? bondLen : undefined,
                  })
                }
                style={{ padding: "6px 12px", fontSize: 12, flexShrink: 0 }}
              >
                生成
              </button>
            </div>
          </div>
        )}

        {/* 2D Visual Swatch Grid */}
        {primaryAsset && is2D && (
          <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            <div style={{ fontSize: 12, color: "var(--ink-secondary)", fontWeight: 600 }}>2D 绘制风格</div>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 6 }}>
              {CHEM_STYLES_2D.map((cs) => {
                const selected = cur2DStyle === cs.id;
                return (
                  <button
                    key={cs.id}
                    type="button"
                    disabled={busy}
                    onClick={() =>
                      onRefineOrSwitch({
                        asset_id: primaryAsset.asset_id,
                        chem_style_override: cs.id,
                      })
                    }
                    style={{
                      textAlign: "left",
                      padding: "7px 9px",
                      borderRadius: 2,
                      cursor: "pointer",
                      border: selected ? `1.5px solid ${accentColor}` : "1px solid #DCD8CF",
                      background: selected ? "var(--paper-bg)" : "#FFFFFF",
                      boxShadow: selected ? "0 2px 8px rgba(0,0,0,0.06)" : "none",
                      display: "flex",
                      alignItems: "center",
                      gap: 8,
                    }}
                  >
                    <span
                      style={{
                        width: 14,
                        height: 24,
                        borderRadius: 2,
                        background: `linear-gradient(135deg, ${cs.swatchA} 50%, ${cs.swatchB} 50%)`,
                        flexShrink: 0,
                        border: "1px solid rgba(0,0,0,0.08)",
                      }}
                    />
                    <span style={{ minWidth: 0 }}>
                      <div style={{ fontSize: 10.5, color: "var(--ink-muted)", lineHeight: 1.1 }}>{cs.group}</div>
                      <div style={{ fontSize: 12, fontWeight: 700, color: selected ? accentColor : "var(--ink-primary)", marginTop: 2 }}>
                        {cs.label}
                      </div>
                    </span>
                  </button>
                );
              })}
            </div>
            <label style={{ fontSize: 12, paddingTop: 2 }}>
              <div style={{ display: "flex", justifyContent: "space-between", color: "var(--ink-secondary)", fontWeight: 600 }}>
                <span>键长</span>
                <span className="font-mono">{bondLen} px</span>
              </div>
              <input
                type="range"
                min={20}
                max={42}
                value={bondLen}
                onChange={(e) => setBondLen(Number(e.target.value))}
                onMouseUp={() =>
                  onRefineOrSwitch({
                    asset_id: primaryAsset.asset_id,
                    fixed_bond_length_px: bondLen,
                  })
                }
                style={{ width: "100%", marginTop: 4, accentColor }}
              />
            </label>
          </div>
        )}

        {/* 3D Visual Swatch Grid */}
        {primaryAsset && is3D && (
          <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            <div style={{ fontSize: 12, color: "var(--ink-secondary)", fontWeight: 600 }}>3D 建模风格</div>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 6 }}>
              {STYLES_3D.map((st) => {
                const selected = cur3DStyle === st.id;
                return (
                  <button
                    key={st.id}
                    type="button"
                    disabled={busy}
                    onClick={() =>
                      onRefineOrSwitch({
                        asset_id: primaryAsset.asset_id,
                        style_3d_override: st.id,
                      })
                    }
                    style={{
                      textAlign: "left",
                      padding: "7px 9px",
                      borderRadius: 2,
                      cursor: "pointer",
                      border: selected ? `1.5px solid ${accentColor}` : "1px solid #DCD8CF",
                      background: selected ? "var(--paper-bg)" : "#FFFFFF",
                      boxShadow: selected ? "0 2px 8px rgba(0,0,0,0.06)" : "none",
                      display: "flex",
                      alignItems: "center",
                      gap: 8,
                    }}
                  >
                    <span
                      style={{
                        width: 14,
                        height: 24,
                        borderRadius: 99,
                        background: `radial-gradient(circle at 35% 30%, #FFFFFF 0%, ${st.swatchA} 45%, ${st.swatchB} 100%)`,
                        flexShrink: 0,
                        border: "1px solid rgba(0,0,0,0.08)",
                      }}
                    />
                    <span style={{ minWidth: 0 }}>
                      <div style={{ fontSize: 10.5, color: "var(--ink-muted)", lineHeight: 1.1 }}>{st.group}</div>
                      <div style={{ fontSize: 12, fontWeight: 700, color: selected ? accentColor : "var(--ink-primary)", marginTop: 2 }}>
                        {st.label}
                      </div>
                    </span>
                  </button>
                );
              })}
            </div>

            <div>
              <div style={{ fontSize: 12, color: "var(--ink-secondary)", fontWeight: 600, marginBottom: 5 }}>视角</div>
              <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 4 }}>
                {VIEW_PRESETS_3D.map((vp) => {
                  const active = curRot[0] === vp.deg[0] && curRot[1] === vp.deg[1] && curRot[2] === vp.deg[2];
                  return (
                    <button
                      key={vp.label}
                      type="button"
                      disabled={busy}
                      onClick={() =>
                        onRefineOrSwitch({
                          asset_id: primaryAsset.asset_id,
                          rotation_deg_override: vp.deg,
                        })
                      }
                      style={{
                        padding: "5px 4px",
                        fontSize: 11.5,
                        fontWeight: 600,
                        borderRadius: 2,
                        cursor: "pointer",
                        border: active ? `1px solid ${accentColor}` : "1px solid #D6D2C8",
                        background: active ? accentColor : "#FFFFFF",
                        color: active ? "#FFFFFF" : "var(--ink-secondary)",
                      }}
                    >
                      {vp.label}
                    </button>
                  );
                })}
              </div>
            </div>

            <label style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 12, color: "var(--ink-secondary)", cursor: "pointer" }}>
              <input
                type="checkbox"
                checked={Boolean(primaryAsset.show_nonpolar_h)}
                disabled={busy}
                onChange={(e) =>
                  onRefineOrSwitch({
                    asset_id: primaryAsset.asset_id,
                    show_nonpolar_h_override: e.target.checked,
                  })
                }
                style={{ accentColor }}
              />
              <span>显示全部氢原子</span>
            </label>
          </div>
        )}

        {/* Discipline-Targeted Parameter Micro-Editor */}
        {primaryAsset && paramFields.length > 0 && (
          <div
            style={{
              padding: 10,
              background: "var(--paper-bg)",
              border: "1px solid var(--rule-hairline)",
              borderRadius: 2,
              display: "flex",
              flexDirection: "column",
              gap: 7,
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <span style={{ fontSize: 11.5, fontWeight: 700, color: "var(--ink-primary)" }}>
                {disciplineInfo?.short_name || "当前学科"} · 参数微调
              </span>
              <button
                type="button"
                disabled={busy}
                className="btn-editorial-primary"
                onClick={applyParamDraft}
                style={{ padding: "3px 9px", fontSize: 11, background: accentColor, borderColor: accentColor }}
              >
                应用到图
              </button>
            </div>
            {paramFields.map((pf) => {
              const existingVal = String(
                (pf.target === "plot" ? primaryAsset.plot_data?.[pf.key] : primaryAsset.mech_data?.[pf.key]) ?? "",
              );
              return (
                <label key={pf.key} style={{ display: "flex", flexDirection: "column", gap: 2 }}>
                  <span style={{ fontSize: 10.5, color: "var(--ink-muted)", fontWeight: 600 }}>{pf.label}</span>
                  <input
                    className="editorial-input"
                    value={paramDraft[pf.key] ?? existingVal}
                    placeholder={pf.placeholder}
                    onChange={(e) => setParamDraft((prev) => ({ ...prev, [pf.key]: e.target.value }))}
                    style={{ fontSize: 11.5, padding: "5px 8px" }}
                  />
                </label>
              );
            })}
          </div>
        )}

        {/* Custom Upload & Literature Splitter */}
        {primaryAsset && (
          <div style={{ paddingTop: 8, borderTop: "1px solid #ECEAE3", display: "flex", flexDirection: "column", gap: 6 }}>
            {onOpenLiteratureSplitter && (
              <button
                type="button"
                disabled={busy}
                onClick={onOpenLiteratureSplitter}
                style={{
                  width: "100%",
                  padding: "7px 12px",
                  borderRadius: 2,
                  border: `1px solid ${accentColor}`,
                  background: "#FFFFFF",
                  color: accentColor,
                  fontSize: 12,
                  fontWeight: 700,
                  cursor: "pointer",
                }}
              >
                从 PDF 文献拆切子图并插入本页
              </button>
            )}
            <button
              type="button"
              disabled={busy}
              onClick={() => uploadRef.current?.click()}
              style={{
                width: "100%",
                padding: "7px 12px",
                borderRadius: 2,
                border: "1px dashed #A8A49B",
                background: "var(--paper-bg)",
                color: "var(--ink-secondary)",
                fontSize: 12,
                fontWeight: 600,
                cursor: "pointer",
              }}
            >
              上传本地图片替换
            </button>
            <input
              ref={uploadRef}
              type="file"
              accept=".png,.jpg,.jpeg,.svg"
              hidden
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) onUploadReplacement(f, primaryAsset.asset_id);
              }}
            />
          </div>
        )}
      </div>
    </aside>
  );
};
