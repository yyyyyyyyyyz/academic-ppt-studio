const api = require("./api");

const HISTORY_KEY = "academic_wx_history";

const KIND_LABELS = {
  split: "拆图",
  wash: "洗图",
  collage: "拼板",
  chemdraw: "ChemDraw",
  chart: "统计图",
  pptx: "PPT",
  mechanism: "机制图",
  other: "作品",
};

function getKindLabel(kind) {
  return KIND_LABELS[kind] || "作品";
}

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

function decorateHistoryItem(item) {
  const previewUrl = api.fullUrl(item.preview_url || item.previewUrl || "");
  const fileUrl = api.fullUrl(item.file_url || item.fileUrl || previewUrl || "");
  return {
    id: item.id || `${Date.now()}_${Math.random().toString(36).slice(2, 6)}`,
    kind: item.kind || "other",
    kindLabel: getKindLabel(item.kind || "other"),
    title: item.title || "科研成果",
    previewUrl,
    fileUrl,
    filename: item.filename || "",
    created_at: item.created_at || formatNow(),
    isImageFile: /\.(png|jpe?g|webp)(\?|$)/i.test(fileUrl || ""),
  };
}

function formatNow() {
  const d = new Date();
  const pad = (n) => (n < 10 ? "0" + n : "" + n);
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

function getLocalHistory() {
  const raw = wx.getStorageSync(HISTORY_KEY);
  return Array.isArray(raw) ? raw.map(decorateHistoryItem) : [];
}

function saveWorkHistory({ kind = "other", title = "", previewUrl = "", fileUrl = "", filename = "" }) {
  const uid = getUid();
  const entry = {
    id: `local_${Date.now()}`,
    kind,
    title: String(title || "科研成果").slice(0, 60),
    preview_url: previewUrl || "",
    file_url: fileUrl || previewUrl || "",
    filename: String(filename || "").slice(0, 120),
    created_at: formatNow(),
  };

  // Write immediately to local cache so UI stays responsive even offline
  const existing = wx.getStorageSync(HISTORY_KEY);
  const nextLocal = [entry, ...(Array.isArray(existing) ? existing : [])].slice(0, 20);
  wx.setStorageSync(HISTORY_KEY, nextLocal);

  return api
    .requestJson("/api/wx/history", {
      method: "POST",
      data: {
        uid,
        kind: entry.kind,
        title: entry.title,
        preview_url: entry.preview_url,
        file_url: entry.file_url,
        filename: entry.filename,
      },
    })
    .then((res) => {
      if (res && Array.isArray(res.items) && res.items.length > 0) {
        wx.setStorageSync(HISTORY_KEY, res.items.slice(0, 20));
        return res.items.map(decorateHistoryItem);
      }
      return nextLocal.map(decorateHistoryItem);
    })
    .catch(() => nextLocal.map(decorateHistoryItem));
}

function loadWorkHistory() {
  const uid = getUid();
  const local = getLocalHistory();
  return api
    .requestJson(`/api/wx/history?uid=${encodeURIComponent(uid)}`, { timeout: 12000 })
    .then((res) => {
      if (res && Array.isArray(res.items) && res.items.length > 0) {
        wx.setStorageSync(HISTORY_KEY, res.items.slice(0, 20));
        return res.items.map(decorateHistoryItem);
      }
      return local;
    })
    .catch(() => local);
}

module.exports = {
  getUid,
  getKindLabel,
  fetchDaily,
  recordMilestone,
  fetchProfile,
  getLocalHistory,
  saveWorkHistory,
  loadWorkHistory,
};
