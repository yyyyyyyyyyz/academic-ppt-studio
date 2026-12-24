const api = require("../../utils/api");
const companion = require("../../utils/companion");

Page({
  data: {
    profile: { saved_minutes: 0, badges: [] },
    reviewText: "",
    busy: false,
    error: "",
    result: null,
  },

  onShow() {
    companion
      .fetchProfile()
      .then((prof) => {
        if (prof) this.setData({ profile: prof });
      })
      .catch(() => {});
  },

  fillExample1() {
    this.setData({
      reviewText:
        "The conclusions are overclaimed and lack proper vehicle/positive controls. Sample size and statistical test methods are unclear, and Figure 3 labels are too small to read.",
      result: null,
      error: "",
    });
  },

  fillExample2() {
    this.setData({
      reviewText: "这组结果只能看出相关性，为什么会有效还没讲清楚。图表字号太小，下周组会把对照和重复次数补齐再讲一遍。",
      result: null,
      error: "",
    });
  },

  onReviewInput(e) {
    this.setData({ reviewText: e.detail.value });
  },

  translate() {
    if (!this.data.reviewText.trim()) {
      this.setData({ error: "请先粘贴导师批注或审稿意见。" });
      return;
    }
    this.setData({ busy: true, error: "" });
    api
      .requestJson("/api/companion/translate-review", {
        method: "POST",
        data: { text: this.data.reviewText.trim(), tone: "warm" },
      })
      .then((res) => this.setData({ result: res }))
      .catch((err) => this.setData({ error: err.message }))
      .finally(() => this.setData({ busy: false }));
  },

  copyReply() {
    if (!this.data.result || !this.data.result.reply_en) return;
    wx.setClipboardData({
      data: this.data.result.reply_en,
      success: () => wx.showToast({ title: "已复制英文模板", icon: "success" }),
    });
  },

  generateReportPoster() {
    const cachedDaily = wx.getStorageSync("academic_wx_daily") || {};
    const fortune = cachedDaily.fortune || { rank: "上上签", title: "过柱一次纯", blessing: "排版交给工具，早点回宿舍休息。" };
    const prof = this.data.profile || {};
    const query = wx.createSelectorQuery();
    query
      .select("#reportCanvas")
      .fields({ node: true, size: true })
      .exec((res) => {
        if (!res || !res[0] || !res[0].node) {
          wx.showToast({ title: "画布初始化失败", icon: "none" });
          return;
        }
        const canvas = res[0].node;
        const ctx = canvas.getContext("2d");
        const w = 375;
        const h = 520;
        const dpr = 2;
        canvas.width = w * dpr;
        canvas.height = h * dpr;
        ctx.scale(dpr, dpr);

        ctx.fillStyle = "#F7F8FA";
        ctx.fillRect(0, 0, w, h);
        ctx.fillStyle = "#FFFFFF";
        ctx.fillRect(20, 20, w - 40, h - 40);
        ctx.fillStyle = "#111827";
        ctx.font = "bold 18px sans-serif";
        ctx.fillText("academic STUDIO", 40, 62);
        ctx.fillStyle = "#0F172A";
        ctx.fillRect(40, 84, w - 80, 130);
        ctx.fillStyle = "#FDE68A";
        ctx.font = "bold 12px sans-serif";
        ctx.fillText(`今日科研签 · ${fortune.rank}`, 56, 114);
        ctx.fillStyle = "#FFFFFF";
        ctx.font = "bold 26px sans-serif";
        ctx.fillText(fortune.title, 56, 152);
        ctx.fillStyle = "#CBD5E1";
        ctx.font = "12px sans-serif";
        ctx.fillText(String(fortune.blessing || "").slice(0, 22), 56, 184);

        ctx.fillStyle = "#0F172A";
        ctx.font = "bold 13px sans-serif";
        ctx.fillText("累计为你省下排版与绘图时间", 40, 258);
        ctx.fillStyle = "#2563EB";
        ctx.font = "bold 46px monospace";
        ctx.fillText(`${prof.saved_minutes || 0} min`, 40, 314);

        ctx.fillStyle = "#475569";
        ctx.font = "13px sans-serif";
        ctx.fillText(`汇报 PPT：${prof.pptx_cnt || 0} 份   ChemDraw：${prof.chemdraw_cnt || 0} 次`, 40, 368);
        ctx.fillText(`洗图 / 拆图：${(prof.wash_cnt || 0) + (prof.split_cnt || 0)} 次`, 40, 396);
        ctx.fillStyle = "#94A3B8";
        ctx.font = "11px sans-serif";
        ctx.fillText("yzckhub.cn · 排版交给工具，今晚准时关机", 40, 466);

        wx.canvasToTempFilePath({
          canvas,
          success: (r) => {
            wx.saveImageToPhotosAlbum({
              filePath: r.tempFilePath,
              success: () => wx.showToast({ title: "战报已存相册", icon: "success" }),
              fail: () => wx.showToast({ title: "请允许相册权限", icon: "none" }),
            });
          },
        });
      });
  },
});
