App({
  globalData: {
    apiBaseUrl: "http://192.168.9.108:8000",
    sessionId: "",
    connectedPen: null,
    token: "",
    user: null
  },

  onLaunch() {
    const savedBase = wx.getStorageSync("of_api_base");
    if (savedBase && typeof savedBase === "string") {
      this.globalData.apiBaseUrl = savedBase;
    }
    const token = wx.getStorageSync("of_jwt_token");
    const user = wx.getStorageSync("of_user_info");
    if (token) {
      this.globalData.token = token;
    }
    if (user) {
      this.globalData.user = user;
    }
    const lastSession = wx.getStorageSync("of_last_session");
    if (lastSession && lastSession.sessionId) {
      this.globalData.sessionId = lastSession.sessionId;
      this.globalData.connectedPen = lastSession.connectedPen || null;
    }
  },

  setSession(sessionId, penInfo) {
    this.globalData.sessionId = sessionId || "";
    this.globalData.connectedPen = penInfo || null;
    if (sessionId) {
      wx.setStorageSync("of_last_session", { sessionId, connectedPen: penInfo || null });
    } else {
      wx.removeStorageSync("of_last_session");
    }
  },

  setAuth(token, user) {
    this.globalData.token = token || "";
    this.globalData.user = user || null;
    if (token) {
      wx.setStorageSync("of_jwt_token", token);
      wx.setStorageSync("of_user_info", user || null);
    } else {
      wx.removeStorageSync("of_jwt_token");
      wx.removeStorageSync("of_user_info");
    }
  }
});
