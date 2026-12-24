const api = require("./utils/api");

App({
  globalData: {
    apiBase: api.API_BASE,
    uid: "",
    profile: null,
    daily: null,
  },

  onLaunch() {
    const cachedUid = wx.getStorageSync("academic_wx_uid") || "";
    if (cachedUid) {
      this.globalData.uid = cachedUid;
    }
    this.syncLogin();
  },

  syncLogin() {
    wx.login({
      success: (res) => {
        api
          .requestJson("/api/wx/login", {
            method: "POST",
            data: {
              code: res.code || "",
              uid: this.globalData.uid || "",
            },
          })
          .then((data) => {
            if (data && data.uid) {
              this.globalData.uid = data.uid;
              this.globalData.profile = data.profile || null;
              wx.setStorageSync("academic_wx_uid", data.uid);
            }
          })
          .catch(() => {});
      },
      fail: () => {},
    });
  },
});
