const api = require("../../utils/api");
const companion = require("../../utils/companion");

Page({
  data: {
    mode: "split",
    busy: false,
    error: "",
    statusText: "",
    warmNote: "",
    fluorescenceEnhance: true,
    bleachWhiteBg: true,
    protectScalebar: true,
    panels: [],
    washBeforeUrl: "",
    washAfterUrl: "",
  },

  switchMode(e) {
    this.setData({ mode: e.currentTarget.dataset.mode, error: "", warmNote: "", statusText: "" });
  },

  toggleFluo() {
    this.setData({ fluorescenceEnhance: !this.data.fluorescenceEnhance });
  },

  toggleBleach() {
    this.setData({ bleachWhiteBg: !this.data.bleachWhiteBg });
  },

  toggleScale() {
    this.setData({ protectScalebar: !this.data.protectScalebar });
  },

  pickFromChat() {
    const ext = this.data.mode === "split" ? ["pdf", "png", "jpg", "jpeg"] : ["png", "jpg", "jpeg"];
    wx.chooseMessageFile({
      count: 1,
      type: "file",
      extension: ext,
      success: (res) => {
        const f = res.tempFiles && res.tempFiles[0];
        if (f && f.path) this.processPath(f.path, f.name || "file");
      },
      fail: () => {},
    });
  },

  pickFromAlbum() {
    wx.chooseMedia({
      count: 1,
      mediaType: ["image"],
      sourceType: ["album", "camera"],
      success: (res) => {
        const f = res.tempFiles && res.tempFiles[0];
        if (f && f.tempFilePath) this.processPath(f.tempFilePath, "photo.png");
      },
      fail: () => {},
    });
  },

  loadSampleSplit() {
    this.setData({ busy: true, error: "", statusText: "正在帮你的组合图切分子图…", panels: [] });
    api
      .requestJson("/api/literature/sample", { method: "POST", data: {} })
      .then((res) => this.handleSplitResponse(res))
      .catch((err) => this.setData({ error: err.message, statusText: "" }))
      .finally(() => this.setData({ busy: false }));
  },

  processPath(filePath, name) {
    this.setData({ busy: true, error: "", warmNote: "" });
    if (this.data.mode === "split") {
      this.setData({ statusText: "正在智能切分组合图子面板…", panels: [] });
      api
        .uploadFile("/api/literature/extract", filePath, "file", {
          discipline: "auto",
          auto_split: "true",
          sensitivity: "0.5",
        })
        .then((res) => this.handleSplitResponse(res))
        .catch((err) => this.setData({ error: err.message, statusText: "" }))
        .finally(() => this.setData({ busy: false }));
    } else {
      this.setData({ statusText: "正在去灰噪并保护比例尺…", washAfterUrl: "" });
      api
        .uploadFile("/api/v6/washer/process", filePath, "file", {
          paradigm: "life_med",
          protect_scalebar: this.data.protectScalebar ? "true" : "false",
          fluorescence_enhance: this.data.fluorescenceEnhance ? "true" : "false",
          bleach_white_bg: this.data.bleachWhiteBg ? "true" : "false",
          upscale_factor: "2",
        })
        .then((res) => {
          this.setData({
            washBeforeUrl: api.fullUrl(res.before_url),
            washAfterUrl: api.fullUrl(res.after_url),
            statusText: "",
          });
          companion.recordMilestone("wash", name).then((m) => {
            if (m && m.warm_note) this.setData({ warmNote: m.warm_note });
          });
        })
        .catch((err) => this.setData({ error: err.message, statusText: "" }))
        .finally(() => this.setData({ busy: false }));
    }
  },

  handleSplitResponse(res) {
    const out = [];
    const figs = (res && res.figures) || [];
    figs.forEach((f) => {
      (f.panels || []).forEach((p) => {
        out.push(Object.assign({}, p, { fullUrl: api.fullUrl(p.png_url || p.url) }));
      });
    });
    this.setData({ panels: out, statusText: "" });
    companion.recordMilestone("split", (res && res.title) || "组合图拆解").then((m) => {
      if (m && m.warm_note) this.setData({ warmNote: m.warm_note });
    });
  },

  previewUrl(e) {
    const u = e.currentTarget.dataset.url;
    if (u) wx.previewImage({ current: u, urls: [u] });
  },

  saveImg(e) {
    api.saveImageToAlbum(e.currentTarget.dataset.url).catch(() => {});
  },

  shareFile(e) {
    api.downloadAndShareFile(e.currentTarget.dataset.url, e.currentTarget.dataset.name).catch((err) => {
      wx.showToast({ title: err.message || "发送失败", icon: "none" });
    });
  },
});
