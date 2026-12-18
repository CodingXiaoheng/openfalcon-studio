function request(options) {
  const app = getApp();
  const base = (app.globalData.apiBaseUrl || "http://192.168.9.103:8000").replace(/\/+$/, "");
  const url = options.url.startsWith("http") ? options.url : base + options.url;
  const headers = Object.assign(
    { "Content-Type": "application/json" },
    options.header || {}
  );
  if (app.globalData.token) {
    headers["Authorization"] = "Bearer " + app.globalData.token;
  }

  return new Promise((resolve, reject) => {
    wx.request({
      url,
      method: options.method || "GET",
      data: options.data,
      timeout: options.timeout || 15000,
      header: headers,
      success(res) {
        const code = res.statusCode;
        if (code >= 200 && code < 300) {
          resolve(res.data);
          return;
        }
        const detail =
          (res.data && (res.data.detail || res.data.message)) ||
          ("HTTP " + code);

        if (code === 401) {
          if (app.globalData.token) {
            app.setAuth("", null);
          }
          reject({ statusCode: 401, message: detail, kind: "auth" });
          return;
        }
        if (code >= 400 && code < 500) {
          reject({ statusCode: code, message: detail, kind: "client" });
          return;
        }
        reject({ statusCode: code, message: "服务端异常: " + detail, kind: "server" });
      },
      fail(err) {
        const msg = (err && err.errMsg) || "网络请求失败";
        const isTimeout = msg.indexOf("timeout") >= 0;
        reject({
          statusCode: 0,
          message: isTimeout ? "请求超时，请检查局域网连接或后端服务" : "无法连接后端服务: " + msg,
          kind: "network"
        });
      }
    });
  });
}

module.exports = { request };
