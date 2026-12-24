const companion = require("../../utils/companion");

Page({
  data: {
    greeting: "你好，科研人",
    subGreeting: "排版交给工具，早点回宿舍休息。",
    fortune: {
      rank: "上上签",
      title: "过柱一次纯",
      suitable: ["跑 TLC 点板", "组会先讲结论"],
      avoid: ["不标比例尺"],
      blessing: "你熬过的夜，都会变成色谱柱里那道干干净净的主峰。",
    },
    suitableText: "跑 TLC 点板 · 组会先讲结论",
    avoidText: "不标比例尺",
    savedMinutes: 0,
    redrawIdx: 0,
  },

  onShow() {
    this.loadData();
  },

  loadData() {
    companion
      .fetchDaily(this.data.redrawIdx)
      .then((res) => {
        const f = res.fortune || this.data.fortune;
        this.setData({
          greeting: res.greeting || this.data.greeting,
          subGreeting: res.sub_greeting || this.data.subGreeting,
          fortune: f,
          suitableText: (f.suitable || []).join(" · "),
          avoidText: (f.avoid || []).join(" · "),
        });
      })
      .catch(() => {});

    companion
      .fetchProfile()
      .then((prof) => {
        if (prof) {
          this.setData({ savedMinutes: prof.saved_minutes || 0 });
        }
      })
      .catch(() => {});
  },

  redrawFortune() {
    const next = this.data.redrawIdx + 1;
    this.setData({ redrawIdx: next });
    companion.fetchDaily(next).then((res) => {
      const f = res.fortune || this.data.fortune;
      this.setData({
        fortune: f,
        suitableText: (f.suitable || []).join(" · "),
        avoidText: (f.avoid || []).join(" · "),
      });
    });
  },

  goTab(e) {
    const url = e.currentTarget.dataset.url;
    if (url) wx.switchTab({ url });
  },

  openCompanion() {
    wx.navigateTo({ url: "/pages/companion/index" });
  },

  onShareAppMessage() {
    return {
      title: `今日科研签：${this.data.fortune.title} · 免费 ChemDraw / 洗图 / PPT`,
      path: "/pages/index/index",
    };
  },
});
