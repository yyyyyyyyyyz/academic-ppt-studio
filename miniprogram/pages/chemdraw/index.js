const api = require("../../utils/api");
const companion = require("../../utils/companion");

const CHEM_PRESETS = [
  {
    label: "Fe-N-C 球磨偶联",
    text: "氯苯（c1ccccc1Cl） + 哌啶（C1CCNCC1） → 1-苯基哌啶（c1ccc(N2CCCCC2)cc1），Fe-N-C，30 Hz, 90 min，91.4%",
  },
  {
    label: "塞来昔布",
    text: "塞来昔布（Celecoxib）",
  },
  {
    label: "阿托伐他汀",
    text: "阿托伐他汀（Atorvastatin）",
  },
  {
    label: "芳基溴偶联",
    text: "4-溴苯甲醚（COc1ccc(Br)cc1） + 苯硼酸（OB(O)c1ccccc1） → 4-甲氧基联苯（COc1ccc(-c2ccccc2)cc1），Pd(PPh3)4, K2CO3，94%",
  },
];

const ORIGIN_DATASETS = [
  {
    name: "柱状显著性",
    chart: "bar_swarm_sig",
    ylabel: "Inhibition Rate (%)",
    csv: "Group,Value\nControl,12.4\nControl,14.1\nControl,11.8\nControl,13.5\nLow Dose,41.2\nLow Dose,38.9\nLow Dose,44.5\nLow Dose,42.1\nMid Dose,65.3\nMid Dose,68.2\nMid Dose,62.9\nMid Dose,67.4\nHigh Dose,86.1\nHigh Dose,84.8\nHigh Dose,89.2\nHigh Dose,87.5",
  },
  {
    name: "细胞活力折线",
    chart: "line_error_band",
    ylabel: "Relative Signal",
    csv: "Time (h),Control,Treatment A,Treatment B\n0,1.0,1.0,1.0\n6,1.25,1.12,1.06\n12,1.62,1.35,1.14\n24,2.18,1.58,1.22\n48,2.94,1.76,1.28",
  },
  {
    name: "剂量抑制曲线",
    chart: "dose_response_4pl",
    ylabel: "Viability (%)",
    csv: "Conc_nM,Compound A,Compound B\n0.1,98,99\n1,94,96\n10,82,88\n100,51,69\n1000,22,42\n10000,8,19",
  },
  {
    name: "相关性热图",
    chart: "heatmap_corr",
    ylabel: "Correlation",
    csv: "Metric,AUC,Cmax,T1/2,CL,F%\nAUC,1.00,0.88,0.64,-0.79,0.72\nCmax,0.88,1.00,0.45,-0.66,0.68\nT1/2,0.64,0.45,1.00,-0.82,0.49\nCL,-0.79,-0.66,-0.82,1.00,-0.61\nF%,0.72,0.68,0.49,-0.61,1.00",
  },
];

const CHART_TYPES = [
  { id: "bar_swarm_sig", label: "柱状散点" },
  { id: "box_jitter", label: "箱线抖动" },
  { id: "raincloud_plot", label: "云雨图" },
  { id: "line_error_band", label: "折线误差带" },
  { id: "dose_response_4pl", label: "4PL 剂量" },
  { id: "regression_ci", label: "回归置信" },
  { id: "heatmap_corr", label: "热图矩阵" },
  { id: "radar_chart", label: "雷达图" },
];

const COLOR_PRESETS = [
  { id: "nature_editorial", label: "默认阶梯" },
  { id: "nature", label: "Nature" },
  { id: "science", label: "Science" },
  { id: "lancet", label: "Lancet" },
  { id: "cell", label: "Cell" },
];

const SIG_MODES = [
  { id: "cld", label: "字母 a/b" },
  { id: "stars", label: "星号 *" },
  { id: "exact_p", label: "精确 P" },
];

Page({
  data: {
    activeTab: "chemdraw", // chemdraw | origin
    busy: false,
    error: "",
    note: "",

    // ChemDraw
    chemPresets: CHEM_PRESETS,
    chemText: CHEM_PRESETS[0].text,
    chemPreviewUrl: "",
    chemPngUrl: "",
    chemCdxmlUrl: "",
    chemMolecules: [],
    chemTitle: "",

    // Origin
    originDatasets: ORIGIN_DATASETS,
    chartTypes: CHART_TYPES,
    colorPresets: COLOR_PRESETS,
    sigModes: SIG_MODES,
    originCsv: ORIGIN_DATASETS[0].csv,
    originTitle: "药效剂量梯度显著性",
    originYLabel: ORIGIN_DATASETS[0].ylabel,
    originChartType: "bar_swarm_sig",
    originColorPreset: "nature",
    originSigMode: "cld",
    originPngUrl: "",
    originSvgUrl: "",
    originPdfUrl: "",
    originPptxUrl: "",
    originStatsText: "",
  },

  onShow() {
    const app = getApp();
    if (app && app.globalData && app.globalData.pendingPlotTab) {
      this.setData({ activeTab: app.globalData.pendingPlotTab, error: "" });
      app.globalData.pendingPlotTab = "";
    }
  },

  onSwitchTab(e) {
    this.setData({ activeTab: e.currentTarget.dataset.tab, error: "" });
  },

  // ---------- ChemDraw ----------
  onChemInput(e) {
    this.setData({ chemText: e.detail.value });
  },

  onPickChemPreset(e) {
    const txt = e.currentTarget.dataset.text;
    this.setData({ chemText: txt, error: "" });
  },

  onRunChemDraw() {
    const text = (this.data.chemText || "").trim();
    if (!text) {
      this.setData({ error: "请输入中英文药名、SMILES 或反应文案。" });
      return;
    }
    this.setData({ busy: true, error: "", note: "" });
    api
      .requestForm("/api/mechanism/generate", {
        mode: "chemdraw_local",
        text,
        style_preset: "chemdraw_acs",
        canvas_aspect: "16:9",
      })
      .then((res) => {
        const ver = res.version || {};
        const previewUrl = api.fullUrl(ver.preview_url || ver.png_url || "");
        const pngUrl = api.fullUrl(ver.png_url || previewUrl);
        const cdxmlUrl = api.fullUrl((ver.source_urls && ver.source_urls.cdxml) || "");
        const molecules = Array.isArray(ver.molecules)
          ? ver.molecules.map((m) => ({
              ...m,
              mwText: Number(m.mw || 0).toFixed(1),
              clogpText: Number(m.clogp || 0).toFixed(2),
              tpsaText: Number(m.tpsa || 0).toFixed(1),
              qedText: Number(m.qed || 0).toFixed(2),
            }))
          : [];
        this.setData({
          chemPreviewUrl: previewUrl,
          chemPngUrl: pngUrl,
          chemCdxmlUrl: cdxmlUrl,
          chemMolecules: molecules,
          chemTitle: ver.title || "ChemDraw 反应式",
          note: molecules.length
            ? `已识别 ${molecules.length} 个分子并计算 Lipinski / QED 成药性指标。`
            : "已生成 ACS 1996 标准结构式与反应箭头。",
        });
        companion.recordMilestone("chemdraw", ver.title || text.slice(0, 18));
        companion.saveWorkHistory({
          kind: "chemdraw",
          title: ver.title || text.slice(0, 22),
          previewUrl,
          fileUrl: pngUrl,
          filename: "chemdraw_scheme.png",
        });
      })
      .catch((err) => this.setData({ error: err.message }))
      .finally(() => this.setData({ busy: false }));
  },

  onCopyMolProps() {
    const mols = this.data.chemMolecules || [];
    if (!mols.length) return;
    const lines = mols.map(
      (m) =>
        `${m.name || m.smiles} | ${m.formula} | MW ${m.mwText} | cLogP ${m.clogpText} | TPSA ${m.tpsaText} | HBD/HBA ${m.hbd}/${m.hba} | QED ${m.qedText} | Lipinski ${m.lipinski_pass ? "通过" : "违规" + m.lipinski_violations}`,
    );
    wx.setClipboardData({
      data: lines.join("\n"),
      success: () => wx.showToast({ title: "已复制理化属性", icon: "success" }),
    });
  },

  // ---------- Origin Statistical Plots ----------
  onOriginCsvInput(e) {
    this.setData({ originCsv: e.detail.value });
  },

  onOriginTitleInput(e) {
    this.setData({ originTitle: e.detail.value });
  },

  onPickDataset(e) {
    const idx = Number(e.currentTarget.dataset.idx);
    const ds = ORIGIN_DATASETS[idx];
    if (!ds) return;
    this.setData({
      originCsv: ds.csv,
      originChartType: ds.chart,
      originYLabel: ds.ylabel,
      originTitle: ds.name,
      error: "",
    });
  },

  onSetChartType(e) {
    this.setData({ originChartType: e.currentTarget.dataset.id });
  },

  onSetColorPreset(e) {
    this.setData({ originColorPreset: e.currentTarget.dataset.id });
  },

  onSetSigMode(e) {
    this.setData({ originSigMode: e.currentTarget.dataset.id });
  },

  onRunOriginPlot() {
    const csv = (this.data.originCsv || "").trim();
    if (!csv) {
      this.setData({ error: "请粘贴 CSV / Tab 表格数据或选择示例数据集。" });
      return;
    }
    this.setData({ busy: true, error: "", note: "" });
    api
      .requestForm("/api/v6/charts/parse-table", { pasted_text: csv })
      .then((parsed) => {
        const tbl = (parsed && parsed.table) || {};
        const headers = tbl.headers || [];
        const rows = tbl.rows || [];
        if (!headers.length || !rows.length) {
          throw new Error("未解析到有效表格行列，请确认首行为列名。");
        }
        return api.requestJson("/api/v6/charts/render", {
          method: "POST",
          data: {
            chart_type: this.data.originChartType,
            headers,
            rows,
            palette_id: "custom_2E475D_7D96A8",
            color_preset: this.data.originColorPreset,
            sig_mode: this.data.originSigMode,
            title: this.data.originTitle || "Scientific Plot",
            ylabel: this.data.originYLabel || "",
            width_in: 6.4,
            height_in: 3.9,
            dpi: 300,
          },
          timeout: 60000,
        });
      })
      .then((res) => {
        const urls = res.urls || {};
        const pngUrl = api.fullUrl(urls.png || "");
        const svgUrl = api.fullUrl(urls.svg || "");
        const pdfUrl = api.fullUrl(urls.pdf || "");
        const pptxUrl = api.fullUrl(urls.pptx || "");
        const stats = res.stats || {};
        const statsSummary = stats.summary || stats.method || "";
        this.setData({
          originPngUrl: pngUrl,
          originSvgUrl: svgUrl,
          originPdfUrl: pdfUrl,
          originPptxUrl: pptxUrl,
          originStatsText: statsSummary,
          note: `已按 ${this.data.originColorPreset} 顶刊配色出图（300 DPI），可导出 SVG/PDF/PPTX。`,
        });
        companion.recordMilestone("mechanism", `统计绘图·${this.data.originTitle || this.data.originChartType}`);
        companion.saveWorkHistory({
          kind: "chart",
          title: this.data.originTitle || this.data.originChartType,
          previewUrl: pngUrl,
          fileUrl: pngUrl,
          filename: `${this.data.originChartType}.png`,
        });
      })
      .catch((err) => this.setData({ error: err.message }))
      .finally(() => this.setData({ busy: false }));
  },

  // ---------- Shared ----------
  onPreviewImg(e) {
    const url = e.currentTarget.dataset.url;
    if (url) wx.previewImage({ urls: [url] });
  },

  onSaveImg(e) {
    api.saveImageToAlbum(e.currentTarget.dataset.url).catch(() => {});
  },

  onShareAsset(e) {
    const url = e.currentTarget.dataset.url;
    const name = e.currentTarget.dataset.name || "academic_figure";
    api.downloadAndShareFile(url, name).catch((err) => {
      wx.showToast({ title: err.message || "导出失败", icon: "none" });
    });
  },
});
