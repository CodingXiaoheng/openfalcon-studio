const { request } = require("../../utils/request");

Page({
  data: {
    user: null,
    authMode: "login",
    username: "",
    password: "",
    authBusy: false,
    devices: [],
    apiBaseInput: "",
    healthText: "尚未检测",
    showModal: false,
    editingId: null,
    formName: "",
    formHost: "",
    formPort: "18492",
    formPin: "",
    formModel: "Youdao Dictionary Pen P5"
  },

  onShow() {
    const app = getApp();
    this.setData({
      user: app.globalData.user,
      apiBaseInput: app.globalData.apiBaseUrl
    });
    this.verifyTokenAndLoad();
  },

  async verifyTokenAndLoad() {
    const app = getApp();
    if (app.globalData.token) {
      try {
        const res = await request({ url: "/api/auth/me" });
        app.setAuth(app.globalData.token, res.user);
        this.setData({ user: res.user });
      } catch (e) {
        this.setData({ user: null });
      }
    }
    this.loadSavedDevices();
  },

  async loadSavedDevices() {
    try {
      const res = await request({ url: "/api/saved-devices" });
      this.setData({ devices: res.items || [] });
    } catch (e) {
      wx.showToast({ title: e.message || "加载设备簿失败", icon: "none" });
    }
  },

  switchAuthMode(e) {
    this.setData({ authMode: e.currentTarget.dataset.mode });
  },

  onUsernameInput(e) {
    this.setData({ username: e.detail.value });
  },

  onPasswordInput(e) {
    this.setData({ password: e.detail.value });
  },

  async submitAuth() {
    if (this.data.authBusy) return;
    const username = this.data.username.trim();
    const password = this.data.password;
    if (!username || !password) {
      wx.showToast({ title: "请输入用户名和密码", icon: "none" });
      return;
    }
    this.setData({ authBusy: true });
    try {
      const endpoint = this.data.authMode === "register" ? "/api/auth/register" : "/api/auth/login";
      const res = await request({
        url: endpoint,
        method: "POST",
        data: { username, password }
      });
      getApp().setAuth(res.token, res.user);
      this.setData({ user: res.user, password: "" });
      wx.showToast({ title: "登录成功", icon: "success" });
      this.loadSavedDevices();
    } catch (e) {
      wx.showToast({ title: e.message || "认证失败", icon: "none" });
    } finally {
      this.setData({ authBusy: false });
    }
  },

  handleLogout() {
    getApp().setAuth("", null);
    this.setData({ user: null });
    this.loadSavedDevices();
    wx.showToast({ title: "已退出登录", icon: "none" });
  },

  openAddModal() {
    if (!getApp().globalData.token) {
      wx.showToast({ title: "请先登录账号再管理设备簿", icon: "none" });
      return;
    }
    this.setData({
      showModal: true,
      editingId: null,
      formName: "",
      formHost: "192.168.9.",
      formPort: "18492",
      formPin: "",
      formModel: "Youdao Dictionary Pen P5"
    });
  },

  openEditModal(e) {
    if (!getApp().globalData.token) {
      wx.showToast({ title: "请先登录账号", icon: "none" });
      return;
    }
    const id = Number(e.currentTarget.dataset.id);
    const dev = this.data.devices.find((d) => d.id === id);
    if (!dev) return;
    this.setData({
      showModal: true,
      editingId: id,
      formName: dev.name,
      formHost: dev.host,
      formPort: String(dev.port),
      formPin: dev.pin_hint || "",
      formModel: dev.model || "Youdao Dictionary Pen P5"
    });
  },

  closeModal() {
    this.setData({ showModal: false });
  },

  onFormName(e) { this.setData({ formName: e.detail.value }); },
  onFormHost(e) { this.setData({ formHost: e.detail.value }); },
  onFormPort(e) { this.setData({ formPort: e.detail.value }); },
  onFormPin(e) { this.setData({ formPin: e.detail.value }); },
  onFormModel(e) { this.setData({ formModel: e.detail.value }); },

  async submitDeviceForm() {
    const payload = {
      name: this.data.formName.trim(),
      host: this.data.formHost.trim(),
      port: Number(this.data.formPort) || 18492,
      pin_hint: this.data.formPin.trim(),
      model: this.data.formModel.trim() || "Youdao Dictionary Pen P5"
    };
    if (!payload.name || !payload.host) {
      wx.showToast({ title: "请填写设备名与地址", icon: "none" });
      return;
    }
    try {
      if (this.data.editingId) {
        await request({
          url: "/api/saved-devices/" + this.data.editingId,
          method: "PUT",
          data: payload
        });
      } else {
        await request({
          url: "/api/saved-devices",
          method: "POST",
          data: payload
        });
      }
      this.setData({ showModal: false });
      wx.showToast({ title: "保存成功", icon: "success" });
      this.loadSavedDevices();
    } catch (e) {
      wx.showToast({ title: e.message || "保存失败", icon: "none" });
    }
  },

  async deleteDevice(e) {
    if (!getApp().globalData.token) {
      wx.showToast({ title: "请先登录账号", icon: "none" });
      return;
    }
    const id = Number(e.currentTarget.dataset.id);
    try {
      await request({ url: "/api/saved-devices/" + id, method: "DELETE" });
      wx.showToast({ title: "已删除", icon: "success" });
      this.loadSavedDevices();
    } catch (e) {
      wx.showToast({ title: e.message || "删除失败", icon: "none" });
    }
  },

  async quickConnectDevice(e) {
    const id = Number(e.currentTarget.dataset.id);
    const dev = this.data.devices.find((d) => d.id === id);
    if (!dev) return;
    if (!dev.pin_hint) {
      wx.showToast({ title: "该设备未存 PIN，请在看板手动输入", icon: "none" });
      return;
    }
    wx.showLoading({ title: "直连词典笔..." });
    try {
      const res = await request({
        url: "/api/devices/connect",
        method: "POST",
        data: { host: dev.host, port: dev.port, pin: dev.pin_hint }
      });
      getApp().setSession(res.session_id, {
        host: res.host,
        port: res.port,
        is_mock: res.is_mock,
        model: (res.device && res.device.model) || dev.model
      });
      wx.hideLoading();
      wx.showToast({ title: "直连成功", icon: "success" });
      wx.switchTab({ url: "/pages/dashboard/index" });
    } catch (err) {
      wx.hideLoading();
      wx.showToast({ title: err.message || "连接失败", icon: "none" });
    }
  },

  onApiBaseInput(e) {
    this.setData({ apiBaseInput: e.detail.value });
  },

  saveApiBase() {
    const val = this.data.apiBaseInput.trim().replace(/\/+$/, "");
    if (!val.startsWith("http://") && !val.startsWith("https://")) {
      wx.showToast({ title: "请输入 http:// 或 https:// 地址", icon: "none" });
      return;
    }
    getApp().globalData.apiBaseUrl = val;
    wx.setStorageSync("of_api_base", val);
    wx.showToast({ title: "后端地址已更新", icon: "success" });
    this.checkHealth();
  },

  async checkHealth() {
    this.setData({ healthText: "检测中..." });
    try {
      const res = await request({ url: "/api/health", timeout: 5000 });
      this.setData({
        healthText: "在线 · 模型: " + (res.gemini_model || "-") + (res.build_pool_ready ? " · 编译池就绪" : "")
      });
    } catch (e) {
      this.setData({ healthText: "离线: " + (e.message || "无法访问") });
    }
  }
});
