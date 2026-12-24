const api = require("../../utils/api");
const companion = require("../../utils/companion");

const EXAMPLES = [
  {
    label: "Fe-N-C 球磨偶联",
    title: "Fe-N-C 机械球磨 C–N 偶联反应",
    text: "在 Fe-N-C 催化下，30 Hz, 90 min 机械球磨反应中，氯苯（c1ccccc1Cl）+ 哌啶（C1CCNCC1）→ 1-苯基哌啶（c1ccc(N2CCCCC2)cc1），收率 91.4%。",
  },
  {
    label: "芳基溴偶联",
    title: "Buchwald–Hartwig C–N 偶联",
    text: "COc1ccc(Br)cc1.C1COCCN1>>COc1ccc(N2CCOCC2)cc1",
  },
  {
    label: "常见药物 · 奥希替尼",
    title: "Osimertinib 化学结构",
    text: "奥希替尼（Osimertinib）",
  },
];

Page({
  data: {
    examples: EXAMPLES,
    title: "",
    text: "",
    busy: false,
    error: "",
    warmNote: "",
    qaText: "",
    resultPng: "",
    cdxmlUrl: "",
    pdfUrl: "",
    pptxUrl: "",
  },

  pickExample(e) {
    const idx = Number(e.currentTarget.dataset.idx);
    const ex = EXAMPLES[idx];
    if (!ex) return;
    this.setData({ title: ex.title, text: ex.text, error: "" });
  },

  onTitleInput(e) {
    this.setData({ title: e.detail.value });
  },

  onTextInput(e) {
    this.setData({ text: e.detail.value });
  },

  generate() {
    if (!this.data.text.trim()) {
      this.setData({ error: "请先输入反应式、中文括号 SMILES 或药物名称。" });
      return;
    }
    this.setData({ busy: true, error: "", warmNote: "" });
    api
      .requestForm("/api/mechanism/generate", {
        mode: "chemdraw_local",
        title: this.data.title.trim(),
        text: this.data.text.trim(),
        canvas_aspect: "16:9",
      })
      .then((res) => {
        const ver = res.version || {};
        const src = ver.source_urls || {};
        this.setData({
          resultPng: api.fullUrl(ver.png_url || src.png || ""),
          cdxmlUrl: src.cdxml ? api.fullUrl(src.cdxml) : "",
          pdfUrl: src.pdf ? api.fullUrl(src.pdf) : "",
          pptxUrl: src.pptx ? api.fullUrl(src.pptx) : "",
          qaText: (ver.qa_notes || []).join(" · "),
        });
        companion.recordMilestone("chemdraw", ver.title || this.data.title).then((m) => {
          if (m && m.warm_note) this.setData({ warmNote: m.warm_note });
        });
      })
      .catch((err) => this.setData({ error: err.message }))
      .finally(() => this.setData({ busy: false }));
  },

  previewResult() {
    if (this.data.resultPng) {
      wx.previewImage({ current: this.data.resultPng, urls: [this.data.resultPng] });
    }
  },

  savePng() {
    api.saveImageToAlbum(this.data.resultPng).catch(() => {});
  },

  sendCdxml() {
    api.downloadAndShareFile(this.data.cdxmlUrl, "reaction_acs1996.cdxml").catch((e) => {
      wx.showToast({ title: e.message || "发送失败", icon: "none" });
    });
  },

  sendPdf() {
    api.downloadAndShareFile(this.data.pdfUrl, "reaction_acs1996.pdf").catch((e) => {
      wx.showToast({ title: e.message || "发送失败", icon: "none" });
    });
  },

  sendPptx() {
    api.downloadAndShareFile(this.data.pptxUrl, "reaction_slide.pptx").catch((e) => {
      wx.showToast({ title: e.message || "发送失败", icon: "none" });
    });
  },
});
