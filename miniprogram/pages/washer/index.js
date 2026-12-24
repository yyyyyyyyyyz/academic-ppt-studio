const api = require("../../utils/api");
const companion = require("../../utils/companion");

Page({
  data: {
    activeTab: "split", // split | wash | collage
    busy: false,
    error: "",
    note: "",

    // Split state
    splitTitle: "",
    splitPanels: [],

    // Wash state
    washParadigm: "life_med",
    washScalebar: "",
    washUpscale: 2,
    washFluorescence: true,
    washBleachWhite: true,
    washProtectScalebar: true,
    washSourcePath: "",
    washSourceRelPath: "",
    washBeforeUrl: "",
    washAfterUrl: "",

    // Collage state
    collageLayout: "1x2", // 1x2 | 2x1 | 2x2
    collageSlotIndices: [0, 1],
    collageSlots: [null, null, null, null], // { relPath, url, label }
    collageShowLabels: true,
    collageLabelStyle: "plain", // plain | paren
    collagePreviewUrl: "",
    collagePngUrl: "",
    collagePdfUrl: "",
  },

  onShow() {
    const app = getApp();
    if (app && app.globalData && app.globalData.pendingWashTab) {
      this.setData({ activeTab: app.globalData.pendingWashTab, error: "" });
      app.globalData.pendingWashTab = "";
    }
  },

  onSwitchTab(e) {
    this.setData({ activeTab: e.currentTarget.dataset.tab, error: "" });
  },

  // ---------- 1. Split ----------
  onRunSplitSample() {
    this.setData({ busy: true, error: "", note: "" });
    api
      .requestJson("/api/literature/sample", { method: "POST", data: {} })
      .then((res) => this.applySplitSession(res))
      .catch((err) => this.setData({ error: err.message }))
      .finally(() => this.setData({ busy: false }));
  },

  onPickSplitImage() {
    wx.chooseMedia({
      count: 1,
      mediaType: ["image"],
      sourceType: ["album", "camera"],
      success: (res) => {
        const tempPath = res.tempFiles && res.tempFiles[0] && res.tempFiles[0].tempFilePath;
        if (!tempPath) return;
        this.setData({ busy: true, error: "", note: "" });
        api
          .uploadFile("/api/literature/extract", tempPath, "file", {
            discipline: "auto",
            auto_split: "true",
          })
          .then((data) => this.applySplitSession(data))
          .catch((err) => this.setData({ error: err.message }))
          .finally(() => this.setData({ busy: false }));
      },
    });
  },

  applySplitSession(res) {
    const figs = (res && res.figures) || [];
    const panels = [];
    figs.forEach((f) => {
      (f.panels || []).forEach((p) => {
        panels.push({
          id: p.panel_id,
          label: p.label || "Panel",
          tag: p.panel_tag || "子图",
          rel_path: p.rel_path || "",
          url: api.fullUrl(p.png_url || f.orig_url || ""),
        });
      });
    });
    this.setData({
      splitTitle: (res && res.title) || "文献组合图",
      splitPanels: panels,
      note: `已拆解出 ${panels.length} 张高清子图，可直接存相册、送去洗图或加入拼板。`,
    });
    companion.recordMilestone("split", (res && res.title) || "文献组合图拆解");
    if (panels[0]) {
      companion.saveWorkHistory({
        kind: "split",
        title: (res && res.title) || `拆解 ${panels.length} 张子图`,
        previewUrl: panels[0].url,
        fileUrl: panels[0].url,
      });
    }
  },

  onPreviewSplit(e) {
    const url = e.currentTarget.dataset.url;
    const urls = this.data.splitPanels.map((p) => p.url).filter(Boolean);
    wx.previewImage({ current: url, urls: urls.length ? urls : [url] });
  },

  onSendPanelToWash(e) {
    const item = e.currentTarget.dataset.item;
    if (!item || !item.rel_path) {
      this.setData({ error: "该子图缺少源路径，请先存相册后从洗图页导入。" });
      return;
    }
    this.setData({
      activeTab: "wash",
      washSourceRelPath: item.rel_path,
      washSourcePath: "",
      washBeforeUrl: item.url,
      washAfterUrl: "",
      note: `已载入子图「${item.label}」，点下方一键精洗。`,
      error: "",
    });
  },

  onAddPanelToCollage(e) {
    const item = e.currentTarget.dataset.item;
    if (!item || !item.rel_path) {
      wx.showToast({ title: "缺少图片路径", icon: "none" });
      return;
    }
    const slots = this.data.collageSlots.slice();
    const emptyIdx = slots.findIndex((s) => !s);
    const targetIdx = emptyIdx >= 0 ? emptyIdx : 0;
    slots[targetIdx] = {
      relPath: item.rel_path,
      url: item.url,
      label: item.label || `Panel ${targetIdx + 1}`,
    };
    this.setData({ collageSlots: slots });
    wx.showToast({ title: `已放入格位 ${targetIdx + 1}`, icon: "success" });
  },

  // ---------- 2. Wash ----------
  onSetParadigm(e) {
    this.setData({ washParadigm: e.currentTarget.dataset.val });
  },

  onSetUpscale(e) {
    this.setData({ washUpscale: Number(e.currentTarget.dataset.val) });
  },

  onScalebarInput(e) {
    this.setData({ washScalebar: e.detail.value });
  },

  onToggleWashOpt(e) {
    const key = e.currentTarget.dataset.key;
    this.setData({ [key]: !this.data[key] });
  },

  onPickWashImage() {
    wx.chooseMedia({
      count: 1,
      mediaType: ["image"],
      sourceType: ["album", "camera"],
      success: (res) => {
        const tempPath = res.tempFiles && res.tempFiles[0] && res.tempFiles[0].tempFilePath;
        if (!tempPath) return;
        this.setData({
          washSourcePath: tempPath,
          washSourceRelPath: "",
          washBeforeUrl: tempPath,
          washAfterUrl: "",
          error: "",
          note: "已选择原图，点击下方按钮执行高清去噪。",
        });
      },
    });
  },

  onRunWash() {
    if (!this.data.washSourcePath && !this.data.washSourceRelPath) {
      this.setData({ error: "请先选择需要洗图的图片，或从拆图结果点「送去洗图」。" });
      return;
    }
    this.setData({ busy: true, error: "", note: "" });
    const formData = {
      paradigm: this.data.washParadigm,
      scalebar_label: this.data.washScalebar || "",
      protect_scalebar: String(this.data.washProtectScalebar),
      fluorescence_enhance: String(this.data.washFluorescence),
      bleach_white_bg: String(this.data.washBleachWhite),
      upscale_factor: String(this.data.washUpscale),
      source_rel_path: this.data.washSourceRelPath || "",
      erase_boxes_json: "[]",
      overlays_json: "[]",
    };

    const reqPromise = this.data.washSourcePath
      ? api.uploadFile("/api/v6/washer/process", this.data.washSourcePath, "file", formData)
      : api.requestForm("/api/v6/washer/process", formData);

    reqPromise
      .then((res) => {
        const afterUrl = api.fullUrl(res.after_url || "");
        const beforeUrl = api.fullUrl(res.before_url || this.data.washBeforeUrl);
        this.setData({
          washBeforeUrl: beforeUrl,
          washAfterUrl: afterUrl,
          washSourceRelPath: res.washed_rel_path || this.data.washSourceRelPath,
          note: `洗图完成（${this.data.washUpscale}× 超分），支持保存相册或加入多图拼板。`,
        });
        companion.recordMilestone("wash", "暗底荧光/科研洗图");
        companion.saveWorkHistory({
          kind: "wash",
          title: this.data.washScalebar ? `精洗 (${this.data.washScalebar})` : "高清洗图结果",
          previewUrl: afterUrl,
          fileUrl: afterUrl,
          filename: "washed_figure.png",
        });
      })
      .catch((err) => this.setData({ error: err.message }))
      .finally(() => this.setData({ busy: false }));
  },

  onAddWashedToCollage() {
    if (!this.data.washSourceRelPath || !this.data.washAfterUrl) return;
    const slots = this.data.collageSlots.slice();
    const emptyIdx = slots.findIndex((s) => !s);
    const idx = emptyIdx >= 0 ? emptyIdx : 0;
    slots[idx] = {
      relPath: this.data.washSourceRelPath,
      url: this.data.washAfterUrl,
      label: "洗图成品",
    };
    this.setData({ collageSlots: slots, activeTab: "collage" });
    wx.showToast({ title: `已加入格位 ${idx + 1}`, icon: "success" });
  },

  // ---------- 3. Collage ----------
  onSetCollageLayout(e) {
    const layout = e.currentTarget.dataset.layout;
    this.setData({
      collageLayout: layout,
      collageSlotIndices: layout === "2x2" ? [0, 1, 2, 3] : [0, 1],
    });
  },

  onToggleCollageLabels() {
    this.setData({ collageShowLabels: !this.data.collageShowLabels });
  },

  onSetLabelStyle(e) {
    this.setData({ collageLabelStyle: e.currentTarget.dataset.style });
  },

  onPickCollageSlot(e) {
    const idx = Number(e.currentTarget.dataset.idx);
    wx.chooseMedia({
      count: 1,
      mediaType: ["image"],
      sourceType: ["album", "camera"],
      success: (res) => {
        const tempPath = res.tempFiles && res.tempFiles[0] && res.tempFiles[0].tempFilePath;
        if (!tempPath) return;
        this.setData({ busy: true, error: "" });
        api
          .uploadFile("/api/v6/collage/upload", tempPath, "file", {})
          .then((data) => {
            const slots = this.data.collageSlots.slice();
            slots[idx] = {
              relPath: data.rel_path,
              url: api.fullUrl(data.url),
              label: data.name || `图 ${idx + 1}`,
            };
            this.setData({ collageSlots: slots });
          })
          .catch((err) => this.setData({ error: err.message }))
          .finally(() => this.setData({ busy: false }));
      },
    });
  },

  onClearCollageSlot(e) {
    const idx = Number(e.currentTarget.dataset.idx);
    const slots = this.data.collageSlots.slice();
    slots[idx] = null;
    this.setData({ collageSlots: slots });
  },

  onComposeCollage() {
    const countLimit = this.data.collageLayout === "2x2" ? 4 : 2;
    const picked = this.data.collageSlots.slice(0, countLimit).map((s) => (s ? s.relPath : null));
    if (!picked.some(Boolean)) {
      this.setData({ error: "请先上传至少 1 张图片放入拼板格位。" });
      return;
    }
    this.setData({ busy: true, error: "", note: "" });
    api
      .requestJson("/api/v6/collage/compose", {
        method: "POST",
        data: {
          layout: this.data.collageLayout,
          slots: picked,
          show_labels: this.data.collageShowLabels,
          label_style: this.data.collageLabelStyle,
          dpi: 600,
        },
        timeout: 60000,
      })
      .then((res) => {
        const previewUrl = api.fullUrl((res.urls && res.urls.preview) || "");
        const pngUrl = api.fullUrl((res.urls && res.urls.png) || previewUrl);
        const pdfUrl = api.fullUrl((res.urls && res.urls.pdf) || "");
        this.setData({
          collagePreviewUrl: previewUrl,
          collagePngUrl: pngUrl,
          collagePdfUrl: pdfUrl,
          note: `已合成 ${this.data.collageLayout} 多图拼板（${res.dpi || 600} DPI），可直接保存或导出 PDF。`,
        });
        companion.recordMilestone("wash", `多图拼板 ${this.data.collageLayout}`);
        companion.saveWorkHistory({
          kind: "collage",
          title: `${this.data.collageLayout} 学术拼板`,
          previewUrl,
          fileUrl: pngUrl,
          filename: `collage_${this.data.collageLayout}.png`,
        });
      })
      .catch((err) => this.setData({ error: err.message }))
      .finally(() => this.setData({ busy: false }));
  },

  // ---------- Shared actions ----------
  onSaveUrl(e) {
    const url = e.currentTarget.dataset.url;
    api.saveImageToAlbum(url).catch(() => {});
  },

  onSharePdf(e) {
    const url = e.currentTarget.dataset.url;
    api.downloadAndShareFile(url, "collage_600dpi.pdf").catch((err) => {
      wx.showToast({ title: err.message || "分享失败", icon: "none" });
    });
  },

  onPreviewSingle(e) {
    const url = e.currentTarget.dataset.url;
    if (url) wx.previewImage({ urls: [url] });
  },
});
