const api = require("./api");

function getUid() {
  const app = getApp();
  let uid = (app && app.globalData && app.globalData.uid) || wx.getStorageSync("academic_wx_uid") || "";
  if (!uid) {
    uid = "guest_" + Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
    wx.setStorageSync("academic_wx_uid", uid);
    if (app && app.globalData) app.globalData.uid = uid;
  }
  return uid;
}

function fetchDaily(redraw = 0) {
  const hour = new Date().getHours();
  return api.requestJson(`/api/companion/daily?hour=${hour}&redraw=${redraw}`).then((res) => {
    wx.setStorageSync("academic_wx_daily", res);
    const app = getApp();
    if (app && app.globalData) app.globalData.daily = res;
    return res;
  });
}

function recordMilestone(action, title = "") {
  const uid = getUid();
  return api
    .requestJson("/api/wx/milestone", {
      method: "POST",
      data: { uid, action, title: String(title || "").slice(0, 32) },
    })
    .then((res) => {
      if (res && res.profile) {
        const app = getApp();
        if (app && app.globalData) app.globalData.profile = res.profile;
        wx.setStorageSync("academic_wx_profile", res.profile);
      }
      return res;
    })
    .catch(() => null);
}

function fetchProfile() {
  const uid = getUid();
  return api.requestJson(`/api/wx/profile?uid=${encodeURIComponent(uid)}`).then((res) => {
    const prof = res.profile || null;
    if (prof) {
      wx.setStorageSync("academic_wx_profile", prof);
      const app = getApp();
      if (app && app.globalData) app.globalData.profile = prof;
    }
    return prof;
  });
}

module.exports = {
  getUid,
  fetchDaily,
  recordMilestone,
  fetchProfile,
};
