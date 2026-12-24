const companion = require("../../utils/companion");
const api = require("../../utils/api");

Page({
  data: {
    daily: null,
    profile: null,
    savedHours: "0.0",
    recentWorks: [],
    loadingFortune: false,
    showcase: {
      ppt: api.fullUrl("/showcase/pack09_cover.jpg"),
      wash: api.fullUrl("/showcase/comp_2x2.jpg"),
      chem: api.fullUrl("/showcase/chem3d.jpg"),
      origin: api.fullUrl("/showcase/origin_chart.jpg"),
    },
  },

  onLoad() {
    const cachedDaily = wx.getStorageSync("academic_wx_daily");
    const cachedProf = wx.getStorageSync("academic_wx_profile");
    if (cachedDaily) {
      if (cachedDaily.fortune) {
        cachedDaily.fortune.suitableText = Array.isArray(cachedDaily.fortune.suitable) ? cachedDaily.fortune.suitable.join(" · ") : "";
        cachedDaily.fortune.avoidText = Array.isArray(cachedDaily.fortune.avoid) ? cachedDaily.fortune.avoid.join(" · ") : "";
      }
      this.setData({ daily: cachedDaily });
    }
    if (cachedProf) this.applyProfile(cachedProf);
    this.refreshDaily(0);
  },

  onShow() {
    this.refreshProfile();
    this.refreshRecentWorks();
  },

  onPullDownRefresh() {
    Promise.all([this.refreshDaily(0), this.refreshProfile(), this.refreshRecentWorks()]).finally(() => {
      wx.stopPullDownRefresh();
    });
  },

  applyProfile(prof) {
    if (!prof) return;
    const mins = prof.saved_minutes || 0;
    this.setData({
      profile: prof,
      savedHours: (mins / 60).toFixed(1),
    });
  },

  refreshDaily(redraw) {
    this.setData({ loadingFortune: true });
    return companion
      .fetchDaily(redraw)
      .then((res) => {
        if (res && res.fortune) {
          res.fortune.suitableText = Array.isArray(res.fortune.suitable) ? res.fortune.suitable.join(" · ") : (res.fortune.suitable || "");
          res.fortune.avoidText = Array.isArray(res.fortune.avoid) ? res.fortune.avoid.join(" · ") : (res.fortune.avoid || "");
        }
        this.setData({ daily: res });
      })
      .catch(() => {})
      .finally(() => this.setData({ loadingFortune: false }));
  },

  refreshProfile() {
    return companion
      .fetchProfile()
      .then((prof) => this.applyProfile(prof))
      .catch(() => {});
  },

  refreshRecentWorks() {
    const local = companion.getLocalHistory();
    if (local.length) {
      this.setData({ recentWorks: local.slice(0, 4) });
    }
    return companion
      .loadWorkHistory()
      .then((items) => this.setData({ recentWorks: (items || []).slice(0, 4) }))
      .catch(() => {});
  },

  onRedrawFortune() {
    const next = Math.floor(Math.random() * 9) + 1;
    this.refreshDaily(next);
  },

  onGoTab(e) {
    const url = e.currentTarget.dataset.url;
    const mode = e.currentTarget.dataset.mode || "";
    if (mode) {
      const app = getApp();
      if (app && app.globalData) {
        if (url.includes("chemdraw")) app.globalData.pendingPlotTab = mode;
        if (url.includes("washer")) app.globalData.pendingWashTab = mode;
      }
    }
    if (url) wx.switchTab({ url });
  },

  onPreviewRecent(e) {
    const item = e.currentTarget.dataset.item;
    if (!item) return;
    if (item.previewUrl && item.isImageFile) {
      wx.previewImage({ urls: [item.previewUrl] });
    } else if (item.fileUrl) {
      api.downloadAndShareFile(item.fileUrl, item.filename || "academic_output").catch((err) => {
        wx.showToast({ title: err.message || "打开失败", icon: "none" });
      });
    } else if (item.previewUrl) {
      wx.previewImage({ urls: [item.previewUrl] });
    }
  },
});
