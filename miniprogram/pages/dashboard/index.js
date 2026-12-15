const { request } = require("../../utils/request");

Page({
  data: {
    sessionId: "",
    connectedPen: null,
    runtimeName: "OpenFalcon",
    screenshotUrl: "",
    shotWidth: 0,
    shotHeight: 0,
    shotBusy: false,
    scanning: false,
    connecting: false,
    showScanModal: false,
    showManualModal: false,
    discovered: [],
    selectedHost: "",
    selectedPort: 18492,
    pinInput: "000000",
    manualHost: "192.168.9.",
    manualPort: "18492",
    penTelemetry: null,
    stats: {
      commands: { total: 0, blocked: 0, avg_duration_ms: 0, top: [] },
      wishes: { total: 0, succeeded: 0, self_healed: 0, compile_success_rate: 100 }
    }
  },

  onShow() {
    const app = getApp();
    this.setData({
      sessionId: app.globalData.sessionId || "",
      connectedPen: app.globalData.connectedPen || null
    });
    this.loadOverview();
    if (app.globalData.sessionId && !this.data.screenshotUrl) {
      this.refreshScreenshot();
    }
  },

  async loadOverview() {
    const sid = getApp().globalData.sessionId;
    const query = sid ? "?session_id=" + encodeURIComponent(sid) : "";
    try {
      const res = await request({ url: "/api/stats/overview" + query });
      this.setData({
        stats: res,
        penTelemetry: res.pen_telemetry || null
      });
    } catch (e) {
      // keep existing stats on transient offline error
    }
  },

  async scanLanPens() {
    if (this.data.scanning) return;
    this.setData({ scanning: true });
    try {
      const res = await request({
        url: "/api/devices/discover",
        method: "POST",
        data: { port: 18492 }
      });
      const list = res.devices || [];
      const first = list[0] || null;
      this.setData({
        discovered: list,
        showScanModal: true,
        selectedHost: first ? first.host : "",
        selectedPort: first ? first.port : 18492,
        pinInput: first && first.is_mock ? "000000" : ""
      });
    } catch (e) {
      wx.showToast({ title: e.message || "局域网扫描失败", icon: "none" });
    } finally {
      this.setData({ scanning: false });
    }
  },

  selectDiscovered(e) {
    const idx = Number(e.currentTarget.dataset.idx);
    const dev = this.data.discovered[idx];
    if (!dev) return;
    this.setData({
      selectedHost: dev.host,
      selectedPort: dev.port,
      pinInput: dev.is_mock ? "000000" : ""
    });
  },

  closeScanModal() {
    this.setData({ showScanModal: false });
  },

  openManualModal() {
    this.setData({ showManualModal: true });
  },

  closeManualModal() {
    this.setData({ showManualModal: false });
  },

  onPinInput(e) { this.setData({ pinInput: e.detail.value }); },
  onManualHost(e) { this.setData({ manualHost: e.detail.value }); },
  onManualPort(e) { this.setData({ manualPort: e.detail.value }); },

  async connectVirtualSandbox() {
    await this._doConnect("mock", 18492, "000000");
  },

  async confirmConnect() {
    if (!this.data.selectedHost) {
      wx.showToast({ title: "请先选择设备", icon: "none" });
      return;
    }
    await this._doConnect(this.data.selectedHost, this.data.selectedPort, this.data.pinInput);
  },

  async confirmManualConnect() {
    const host = this.data.manualHost.trim();
    const port = Number(this.data.manualPort) || 18492;
    await this._doConnect(host, port, this.data.pinInput);
  },

  async _doConnect(host, port, pin) {
    if (this.data.connecting) return;
    if (!host || !pin.trim()) {
      wx.showToast({ title: "主机与 PIN 码不能为空", icon: "none" });
      return;
    }
    this.setData({ connecting: true });
    try {
      const res = await request({
        url: "/api/devices/connect",
        method: "POST",
        data: { host, port, pin: pin.trim() }
      });
      const pen = {
        host: res.host,
        port: res.port,
        is_mock: res.is_mock,
        model: (res.device && res.device.model) || host
      };
      getApp().setSession(res.session_id, pen);
      this.setData({
        sessionId: res.session_id,
        connectedPen: pen,
        runtimeName: (res.agent_status && res.agent_status.active_runtime) || "openfalcon",
        screenshotUrl: res.screenshot_b64 ? ("data:image/png;base64," + res.screenshot_b64) : "",
        shotWidth: res.screenshot_width || 960,
        shotHeight: res.screenshot_height || 266,
        showScanModal: false,
        showManualModal: false
      });
      wx.showToast({ title: "已连接词典笔", icon: "success" });
      this.loadOverview();
    } catch (e) {
      wx.showToast({ title: e.message || "连接失败", icon: "none" });
    } finally {
      this.setData({ connecting: false });
    }
  },

  async refreshScreenshot() {
    const sid = getApp().globalData.sessionId;
    if (!sid || this.data.shotBusy) return;
    this.setData({ shotBusy: true });
    try {
      const res = await request({
        url: "/api/devices/screenshot",
        method: "POST",
        data: { session_id: sid }
      });
      this.setData({
        screenshotUrl: res.screenshot_b64 ? ("data:image/png;base64," + res.screenshot_b64) : "",
        shotWidth: res.width || 960,
        shotHeight: res.height || 266
      });
    } catch (e) {
      if (e.statusCode === 404) {
        getApp().setSession("", null);
        this.setData({ sessionId: "", connectedPen: null });
      }
      wx.showToast({ title: e.message || "抓图失败", icon: "none" });
    } finally {
      this.setData({ shotBusy: false });
    }
  },

  async switchRuntime(e) {
    const sid = getApp().globalData.sessionId;
    const target = e.currentTarget.dataset.target;
    if (!sid) return;
    try {
      await request({
        url: "/api/devices/runtime-switch",
        method: "POST",
        data: { session_id: sid, target }
      });
      this.setData({ runtimeName: target });
      wx.showToast({ title: "已发送切换指令", icon: "success" });
      setTimeout(() => this.refreshScreenshot(), 500);
    } catch (err) {
      wx.showToast({ title: err.message || "切换失败", icon: "none" });
    }
  },

  async disconnectPen() {
    const sid = getApp().globalData.sessionId;
    if (sid) {
      try {
        await request({ url: "/api/devices/session/" + sid, method: "DELETE" });
      } catch (e) {}
    }
    getApp().setSession("", null);
    this.setData({
      sessionId: "",
      connectedPen: null,
      screenshotUrl: "",
      penTelemetry: null
    });
    wx.showToast({ title: "已断开连接", icon: "none" });
  }
});
