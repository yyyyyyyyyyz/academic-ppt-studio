const API_BASE = "https://yzckhub.cn";

function fullUrl(pathOrUrl) {
  if (!pathOrUrl) return "";
  if (pathOrUrl.startsWith("http://") || pathOrUrl.startsWith("https://")) {
    return pathOrUrl;
  }
  return API_BASE + (pathOrUrl.startsWith("/") ? pathOrUrl : "/" + pathOrUrl);
}

function parseDetail(raw) {
  if (!raw) return "请求失败，请稍后重试";
  if (typeof raw === "string") {
    try {
      const obj = JSON.parse(raw);
      return obj.detail || obj.message || raw.slice(0, 120);
    } catch (e) {
      return raw.slice(0, 120);
    }
  }
  return raw.detail || raw.message || "请求失败，请稍后重试";
}

function requestJson(path, options = {}) {
  return new Promise((resolve, reject) => {
    wx.request({
      url: fullUrl(path),
      method: options.method || "GET",
      data: options.data,
      header: Object.assign({ "Content-Type": "application/json" }, options.header || {}),
      timeout: options.timeout || 30000,
      success(res) {
        if (res.statusCode >= 200 && res.statusCode < 300) {
          resolve(res.data);
        } else {
          reject(new Error(parseDetail(res.data)));
        }
      },
      fail(err) {
        reject(new Error((err && err.errMsg) || "网络连接失败"));
      },
    });
  });
}

function requestForm(path, formObj) {
  const encoded = Object.keys(formObj || {})
    .map((k) => `${encodeURIComponent(k)}=${encodeURIComponent(formObj[k] == null ? "" : String(formObj[k]))}`)
    .join("&");
  return new Promise((resolve, reject) => {
    wx.request({
      url: fullUrl(path),
      method: "POST",
      data: encoded,
      header: { "Content-Type": "application/x-www-form-urlencoded" },
      timeout: 60000,
      success(res) {
        if (res.statusCode >= 200 && res.statusCode < 300) {
          resolve(res.data);
        } else {
          reject(new Error(parseDetail(res.data)));
        }
      },
      fail(err) {
        reject(new Error((err && err.errMsg) || "网络请求失败"));
      },
    });
  });
}

function uploadFile(path, filePath, fieldName, formData = {}) {
  return new Promise((resolve, reject) => {
    wx.uploadFile({
      url: fullUrl(path),
      filePath,
      name: fieldName || "file",
      formData,
      timeout: 90000,
      success(res) {
        let parsed = res.data;
        try {
          parsed = JSON.parse(res.data);
        } catch (e) {}
        if (res.statusCode >= 200 && res.statusCode < 300) {
          resolve(parsed);
        } else {
          reject(new Error(parseDetail(parsed)));
        }
      },
      fail(err) {
        reject(new Error((err && err.errMsg) || "上传失败"));
      },
    });
  });
}

function saveImageToAlbum(url) {
  const target = fullUrl(url);
  if (!target) return Promise.reject(new Error("图片地址为空"));
  wx.showLoading({ title: "正在保存…" });
  return new Promise((resolve, reject) => {
    wx.downloadFile({
      url: target,
      success(dl) {
        if (dl.statusCode !== 200 || !dl.tempFilePath) {
          wx.hideLoading();
          reject(new Error("图片下载失败"));
          return;
        }
        wx.saveImageToPhotosAlbum({
          filePath: dl.tempFilePath,
          success() {
            wx.hideLoading();
            wx.showToast({ title: "已保存到相册", icon: "success" });
            resolve();
          },
          fail() {
            wx.hideLoading();
            wx.showModal({
              title: "需要相册权限",
              content: "请在右上角设置中允许保存图片到相册后重试。",
              showCancel: false,
            });
            reject(new Error("未授权相册权限"));
          },
        });
      },
      fail(err) {
        wx.hideLoading();
        reject(new Error((err && err.errMsg) || "下载失败"));
      },
    });
  });
}

function downloadAndShareFile(url, filename, openFallback = true) {
  const target = fullUrl(url);
  if (!target) return Promise.reject(new Error("文件地址为空"));
  wx.showLoading({ title: "准备文件中…" });
  return new Promise((resolve, reject) => {
    wx.downloadFile({
      url: target,
      success(dl) {
        wx.hideLoading();
        if (dl.statusCode !== 200 || !dl.tempFilePath) {
          reject(new Error("文件下载失败"));
          return;
        }
        if (typeof wx.shareFileMessage === "function") {
          wx.shareFileMessage({
            filePath: dl.tempFilePath,
            fileName: filename || "academic_output",
            success: () => resolve(),
            fail: () => {
              if (openFallback) {
                wx.openDocument({
                  filePath: dl.tempFilePath,
                  showMenu: true,
                  success: () => resolve(),
                  fail: () => reject(new Error("已下载，但当前微信版本不支持直接转发")),
                });
              } else {
                reject(new Error("已取消转发"));
              }
            },
          });
        } else {
          wx.openDocument({
            filePath: dl.tempFilePath,
            showMenu: true,
            success: () => resolve(),
            fail: (e) => reject(e),
          });
        }
      },
      fail(err) {
        wx.hideLoading();
        reject(new Error((err && err.errMsg) || "下载失败"));
      },
    });
  });
}

function downloadAndOpenDocument(url) {
  const target = fullUrl(url);
  wx.showLoading({ title: "正在打开预览…" });
  return new Promise((resolve, reject) => {
    wx.downloadFile({
      url: target,
      success(dl) {
        wx.hideLoading();
        if (dl.statusCode !== 200 || !dl.tempFilePath) {
          reject(new Error("下载失败"));
          return;
        }
        wx.openDocument({
          filePath: dl.tempFilePath,
          showMenu: true,
          success: () => resolve(),
          fail: () => reject(new Error("当前文件格式请点击发给电脑查看")),
        });
      },
      fail(err) {
        wx.hideLoading();
        reject(new Error((err && err.errMsg) || "下载失败"));
      },
    });
  });
}

module.exports = {
  API_BASE,
  fullUrl,
  requestJson,
  requestForm,
  uploadFile,
  saveImageToAlbum,
  downloadAndShareFile,
  downloadAndOpenDocument,
};
