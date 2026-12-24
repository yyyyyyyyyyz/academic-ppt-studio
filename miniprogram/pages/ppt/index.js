const api = require("../../utils/api");
const companion = require("../../utils/companion");
const { TEMPLATE_PACKS } = require("../../utils/templates");

const SCENARIOS = [
  { id: "group_meeting", label: "组会汇报" },
  { id: "proposal", label: "开题答辩" },
  { id: "defense", label: "毕业答辩" },
  { id: "literature_review", label: "文献精读" },
];

const SLIDE_COUNTS = [6, 10, 14];

const OUTLINE_TEMPLATES = [
  {
    label: "组会进展",
    title: "课题阶段进展汇报",
    text: "一、本周实验目标\n优化催化剂配比与反应温度，评估收率与选择性变化。\n二、关键实验结果\n最佳条件下转化率达到 94.2%，分离收率 89.6%，副产物低于 3%。\n三、问题与排查\n底物含吸电子基时速率偏慢，拟补充溶剂极性梯度对照。\n四、下周计划\n完成放大实验与表征谱图整理。",
  },
  {
    label: "开题答辩",
    title: "硕士学位论文开题报告",
    text: "一、研究背景与意义\n针对现有小分子抑制剂选择性与代谢稳定性不足，构建高活性新骨架。\n二、国内外研究现状\n综述近五年靶点晶体结构与共价/非共价先导优化策略。\n三、研究内容与技术路线\n分子设计 → 化学合成 → 体外酶活/细胞筛选 → PK/PD 评价。\n四、预期创新与进度安排\n计划申报专利 1 项并完成硕士学位论文核心章节。",
  },
  {
    label: "文献精读",
    title: "顶刊文献精读与启发",
    text: "一、文献基本信息\n梳理核心科学问题、研究假设与创新亮点。\n二、核心实验设计\n重点分析关键对照设置、统计方法与表征闭环。\n三、主要结论与机制\n总结作者如何从结构、活性与体内验证构建完整证据链。\n四、对本课题的借鉴\n可引入其界面钝化/高通量筛选流程，改进现有体系重复性。",
  },
];

Page({
  data: {
    templates: TEMPLATE_PACKS,
    selectedPackId: TEMPLATE_PACKS[0].id,
    selectedPalette: TEMPLATE_PACKS[0].palette,
    scenarios: SCENARIOS,
    scenario: "group_meeting",
    slideCounts: SLIDE_COUNTS,
    targetSlideCount: 10,
    outlineTemplates: OUTLINE_TEMPLATES,

    deckTitle: "",
    text: "",
    pickedFileName: "",
    pickedFilePath: "",

    busy: false,
    error: "",
    result: null,
    previewUrls: [],
  },

  onSelectTemplate(e) {
    const id = e.currentTarget.dataset.id;
    const palette = e.currentTarget.dataset.palette || "lancet";
    this.setData({ selectedPackId: id, selectedPalette: palette });
  },

  onSelectScenario(e) {
    this.setData({ scenario: e.currentTarget.dataset.id });
  },

  onSelectSlideCount(e) {
    this.setData({ targetSlideCount: Number(e.currentTarget.dataset.count) });
  },

  onApplyOutline(e) {
    const tpl = OUTLINE_TEMPLATES[Number(e.currentTarget.dataset.idx)];
    if (!tpl) return;
    this.setData({
      deckTitle: tpl.title,
      text: tpl.text,
      pickedFileName: "",
      pickedFilePath: "",
      error: "",
    });
  },

  onTitleInput(e) {
    this.setData({ deckTitle: e.detail.value });
  },

  onTextInput(e) {
    this.setData({ text: e.detail.value });
  },

  onPickChatFile() {
    wx.chooseMessageFile({
      count: 1,
      type: "file",
      extension: ["docx", "pdf", "txt", "md"],
      success: (res) => {
        const f = res.tempFiles && res.tempFiles[0];
        if (!f) return;
        this.setData({
          pickedFileName: f.name || "文档",
          pickedFilePath: f.path,
          deckTitle: this.data.deckTitle || (f.name || "").replace(/\.(docx|pdf|txt|md)$/i, ""),
          error: "",
        });
      },
    });
  },

  onClearFile() {
    this.setData({ pickedFileName: "", pickedFilePath: "" });
  },

  onGenerate() {
    if (!this.data.pickedFilePath && !(this.data.text || "").trim()) {
      this.setData({ error: "请先选择聊天文档，或点上方模板填入简短汇报大纲。" });
      return;
    }
    this.setData({ busy: true, error: "", result: null, previewUrls: [] });

    const fields = {
      deck_title: this.data.deckTitle || "",
      text: this.data.text || "",
      template_pack_id: this.data.selectedPackId,
      palette_id: this.data.selectedPalette,
      scenario: this.data.scenario,
      target_slide_count: String(this.data.targetSlideCount),
      discipline: "auto",
    };

    const reqPromise = this.data.pickedFilePath
      ? api.uploadFile("/api/wx/quick-pptx", this.data.pickedFilePath, "file", fields)
      : api.requestForm("/api/wx/quick-pptx", fields);

    reqPromise
      .then((res) => {
        const rawList = Array.isArray(res.slide_preview_urls) && res.slide_preview_urls.length
          ? res.slide_preview_urls
          : res.cover_preview_url
            ? [res.cover_preview_url]
            : [];
        const previewUrls = rawList.map((u) => api.fullUrl(u));
        const pptxUrl = api.fullUrl(res.pptx_url || "");
        const resultObj = {
          ...res,
          pptxUrl,
          coverUrl: previewUrls[0] || "",
        };
        this.setData({
          result: resultObj,
          previewUrls,
        });
        companion.recordMilestone("pptx", res.title || this.data.deckTitle || "科研汇报PPT");
        companion.saveWorkHistory({
          kind: "pptx",
          title: res.title || this.data.deckTitle || `${res.slide_count || 0}页学术PPT`,
          previewUrl: previewUrls[0] || "",
          fileUrl: pptxUrl,
          filename: res.pptx_filename || "academic_deck.pptx",
        });
      })
      .catch((err) => this.setData({ error: err.message }))
      .finally(() => this.setData({ busy: false }));
  },

  onPreviewSlide(e) {
    const url = e.currentTarget.dataset.url;
    if (!url) return;
    wx.previewImage({
      current: url,
      urls: this.data.previewUrls.length ? this.data.previewUrls : [url],
    });
  },

  onSendToComputer() {
    const res = this.data.result;
    if (!res || !res.pptxUrl) return;
    api.downloadAndShareFile(res.pptxUrl, res.pptx_filename || "academic_deck.pptx").catch((err) => {
      wx.showToast({ title: err.message || "转发失败", icon: "none" });
    });
  },

  onOpenInWechat() {
    const res = this.data.result;
    if (!res || !res.pptxUrl) return;
    api.downloadAndOpenDocument(res.pptxUrl).catch((err) => {
      wx.showToast({ title: err.message || "预览失败", icon: "none" });
    });
  },
});
