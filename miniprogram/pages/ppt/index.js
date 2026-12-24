const api = require("../../utils/api");
const companion = require("../../utils/companion");

const TEMPLATES = [
  { id: "editorial_precision", name: "极简期刊风", thumb: "https://yzckhub.cn/showcase/pack09_cover.jpg" },
  { id: "glassmorphism_lumen", name: "冰瓷磨砂玻璃", thumb: "https://yzckhub.cn/showcase/pack06_cover.jpg" },
  { id: "morandi_atelier", name: "森系油画画册", thumb: "https://yzckhub.cn/showcase/pack08_cover.jpg" },
  { id: "journal_2026_tabs", name: "顶刊脊柱导览", thumb: "https://yzckhub.cn/showcase/pack07_s08.jpg" },
];

Page({
  data: {
    templates: TEMPLATES,
    selectedTpl: "editorial_precision",
    pickedFilePath: "",
    pickedFileName: "",
    deckTitle: "",
    outlineText: "",
    busy: false,
    error: "",
    warmNote: "",
    pptxUrl: "",
    pptxFilename: "academic_deck.pptx",
    coverUrl: "",
    resultTitle: "",
    slideCount: 0,
  },

  selectTpl(e) {
    this.setData({ selectedTpl: e.currentTarget.dataset.id });
  },

  onTitleInput(e) {
    this.setData({ deckTitle: e.detail.value });
  },

  onTextInput(e) {
    this.setData({ outlineText: e.detail.value });
  },

  pickDoc() {
    wx.chooseMessageFile({
      count: 1,
      type: "file",
      extension: ["docx", "pdf", "md", "txt"],
      success: (res) => {
        const f = res.tempFiles && res.tempFiles[0];
        if (f && f.path) {
          this.setData({
            pickedFilePath: f.path,
            pickedFileName: f.name || "文稿文件",
            error: "",
          });
        }
      },
      fail: () => {},
    });
  },

  buildPpt() {
    if (!this.data.pickedFilePath && !this.data.outlineText.trim()) {
      this.setData({ error: "请先从微信聊天选择 Word / PDF 文档，或粘贴简短汇报大纲。" });
      return;
    }
    this.setData({ busy: true, error: "", warmNote: "", pptxUrl: "" });
    const formData = {
      deck_title: this.data.deckTitle.trim(),
      text: this.data.outlineText.trim(),
      template_pack_id: this.data.selectedTpl,
      palette_id: "lancet",
    };
    const promise = this.data.pickedFilePath
      ? api.uploadFile("/api/wx/quick-pptx", this.data.pickedFilePath, "file", formData)
      : api.requestForm("/api/wx/quick-pptx", formData);

    promise
      .then((res) => {
        this.setData({
          pptxUrl: api.fullUrl(res.pptx_url),
          pptxFilename: res.pptx_filename || "academic_deck.pptx",
          coverUrl: res.cover_preview_url ? api.fullUrl(res.cover_preview_url) : "",
          resultTitle: res.title || "科研汇报 PPT",
          slideCount: res.slide_count || 0,
          warmNote: res.warm_note || "PPT 已生成！",
        });
        companion.recordMilestone("pptx", res.title || "一键 PPT");
      })
      .catch((err) => this.setData({ error: err.message }))
      .finally(() => this.setData({ busy: false }));
  },

  previewCover() {
    if (this.data.coverUrl) {
      wx.previewImage({ current: this.data.coverUrl, urls: [this.data.coverUrl] });
    }
  },

  sharePptx() {
    api.downloadAndShareFile(this.data.pptxUrl, this.data.pptxFilename).catch((e) => {
      wx.showToast({ title: e.message || "转发失败", icon: "none" });
    });
  },

  openPptx() {
    api.downloadAndOpenDocument(this.data.pptxUrl).catch((e) => {
      wx.showToast({ title: e.message || "预览失败", icon: "none" });
    });
  },
});
