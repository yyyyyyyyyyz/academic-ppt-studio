const api = require("../../utils/api");
const companion = require("../../utils/companion");

Page({
  data: {
    activeTab: "library", // library | reviewer
    profile: null,
    savedHours: "0.0",
    badges: [],
    historyList: [],
    posterReady: false,
    busyPoster: false,

    // Reviewer translator
    reviewerComment: "",
    reviewerStyle: "polite",
    reviewerReply: null,
    reviewerBusy: false,
    reviewerError: "",
  },

  onShow() {
    this.loadData();
  },

  onPullDownRefresh() {
    this.loadData().finally(() => wx.stopPullDownRefresh());
  },

  loadData() {
    const local = companion.getLocalHistory();
    if (local.length) this.setData({ historyList: local });

    return Promise.all([
      companion.fetchProfile().then((prof) => {
        if (!prof) return;
        const mins = prof.saved_minutes || 0;
        const badges = Array.isArray(prof.badges)
          ? prof.badges.filter((b) => b && (typeof b === "string" || b.unlocked)).map((b) => (typeof b === "string" ? b : b.title))
          : [];
        this.setData({
          profile: prof,
          savedHours: (mins / 60).toFixed(1),
          badges,
        });
      }),
      companion.loadWorkHistory().then((items) => {
        this.setData({ historyList: items || [] });
      }),
    ]).catch(() => {});
  },

  onSwitchTab(e) {
    this.setData({ activeTab: e.currentTarget.dataset.tab });
  },

  // ---------- History Library Actions ----------
  onPreviewHistory(e) {
    const item = e.currentTarget.dataset.item;
    if (!item) return;
    if (item.previewUrl) {
      wx.previewImage({ urls: [item.previewUrl] });
    } else if (item.fileUrl) {
      api.downloadAndOpenDocument(item.fileUrl).catch((err) => {
        wx.showToast({ title: err.message || "无法预览", icon: "none" });
      });
    }
  },

  onSaveHistoryImg(e) {
    const item = e.currentTarget.dataset.item;
    const url = (item && (item.isImageFile ? item.fileUrl : item.previewUrl)) || "";
    if (!url) {
      wx.showToast({ title: "无可保存图片", icon: "none" });
      return;
    }
    api.saveImageToAlbum(url).catch(() => {});
  },

  onShareHistoryFile(e) {
    const item = e.currentTarget.dataset.item;
    if (!item || !item.fileUrl) {
      wx.showToast({ title: "暂无可转发文件", icon: "none" });
      return;
    }
    const ext = item.kind === "pptx" ? ".pptx" : ".png";
    const fname = item.filename || `${item.kindLabel || "academic"}_${item.id}${ext}`;
    api.downloadAndShareFile(item.fileUrl, fname).catch((err) => {
      wx.showToast({ title: err.message || "转发失败", icon: "none" });
    });
  },

  // ---------- Poster ----------
  onDrawPoster() {
    this.setData({ busyPoster: true });
    const query = wx.createSelectorQuery();
    query
      .select("#posterCanvas")
      .fields({ node: true, size: true })
      .exec((res) => {
        if (!res || !res[0] || !res[0].node) {
          this.setData({ busyPoster: false });
          wx.showToast({ title: "画布未就绪，请重试", icon: "none" });
          return;
        }
        const canvas = res[0].node;
        const ctx = canvas.getContext("2d");
        const w = 600;
        const h = 400;
        canvas.width = w;
        canvas.height = h;

        const grad = ctx.createLinearGradient(0, 0, w, h);
        grad.addColorStop(0, "#0F172A");
        grad.addColorStop(1, "#1E293B");
        ctx.fillStyle = grad;
        ctx.fillRect(0, 0, w, h);

        ctx.strokeStyle = "rgba(253, 230, 138, 0.35)";
        ctx.lineWidth = 2;
        ctx.strokeRect(24, 24, w - 48, h - 48);

        ctx.fillStyle = "#FDE68A";
        ctx.font = "bold 20px sans-serif";
        ctx.fillText("科研效率实验台 · 个人战报", 52, 74);

        ctx.fillStyle = "#FFFFFF";
        ctx.font = "bold 62px sans-serif";
        ctx.fillText(`${this.data.savedHours} 小时`, 52, 168);

        ctx.fillStyle = "rgba(255,255,255,0.78)";
        ctx.font = "22px sans-serif";
        ctx.fillText("累计为你省下的手工排版与出图时间", 52, 210);

        const acts = (this.data.profile && this.data.profile.total_actions) || 0;
        const histCount = this.data.historyList.length || 0;
        ctx.fillStyle = "#FFFFFF";
        ctx.font = "bold 24px sans-serif";
        ctx.fillText(`完成任务 ${acts} 次   ·   归档作品 ${histCount} 份`, 52, 286);

        ctx.fillStyle = "rgba(255,255,255,0.56)";
        ctx.font = "18px sans-serif";
        ctx.fillText("yzckhub.cn · 愿每一组数据都一次过审", 52, 344);

        wx.canvasToTempFilePath({
          canvas,
          success: (tmp) => {
            wx.saveImageToPhotosAlbum({
              filePath: tmp.tempFilePath,
              success: () => wx.showToast({ title: "战报已存相册", icon: "success" }),
              fail: () => wx.showToast({ title: "请允许相册权限", icon: "none" }),
            });
            this.setData({ posterReady: true });
          },
          fail: () => wx.showToast({ title: "导出失败", icon: "none" }),
          complete: () => this.setData({ busyPoster: false }),
        });
      });
  },

  // ---------- Reviewer Translator ----------
  onReviewerInput(e) {
    this.setData({ reviewerComment: e.detail.value });
  },

  onSetReviewerStyle(e) {
    this.setData({ reviewerStyle: e.currentTarget.dataset.style });
  },

  onTranslateReviewer() {
    const comment = (this.data.reviewerComment || "").trim();
    if (!comment || comment.length < 4) {
      this.setData({ reviewerError: "请先粘贴至少 4 个字符的审稿人意见或导师评语。" });
      return;
    }
    this.setData({ reviewerBusy: true, reviewerError: "", reviewerReply: null });
    api
      .requestJson("/api/companion/translate-review", {
        method: "POST",
        data: { text: comment, tone: this.data.reviewerStyle },
      })
      .then((res) => this.setData({ reviewerReply: res }))
      .catch((err) => this.setData({ reviewerError: err.message }))
      .finally(() => this.setData({ reviewerBusy: false }));
  },

  onCopyReply() {
    const r = this.data.reviewerReply;
    const text = (r && r.reply_en) || "";
    if (!text) return;
    wx.setClipboardData({
      data: text,
      success: () => wx.showToast({ title: "已复制英文回复", icon: "success" }),
    });
  },
});
