const { request } = require("../../utils/request");

Page({
  data: {
    wishId: 0,
    item: null,
    shotUrl: "",
    installOutput: "",
    deploying: false,
    showCode: false
  },

  onLoad(options) {
    const id = Number(options && options.id);
    if (id) {
      this.setData({ wishId: id });
      this.loadDetail(id);
    }
  },

  async loadDetail(id) {
    try {
      const res = await request({ url: "/api/wishes/" + id });
      const item = res.item;
      this.setData({
        item,
        shotUrl: item.last_shot_b64 ? ("data:image/png;base64," + item.last_shot_b64) : ""
      });
    } catch (e) {
      wx.showToast({ title: e.message || "读取详情失败", icon: "none" });
    }
  },

  toggleCode() {
    this.setData({ showCode: !this.data.showCode });
  },

  async deployToPen() {
    if (this.data.deploying) return;
    const sid = getApp().globalData.sessionId;
    if (!sid) {
      wx.showToast({ title: "请先在「看板」连接词典笔或 000000 虚拟沙箱", icon: "none" });
      return;
    }
    this.setData({ deploying: true });
    try {
      const res = await request({
        url: "/api/wishes/" + this.data.wishId + "/deploy",
        method: "POST",
        timeout: 30000,
        data: { session_id: sid, page: "index" }
      });
      this.setData({
        shotUrl: res.screenshot_b64 ? ("data:image/png;base64," + res.screenshot_b64) : "",
        installOutput: res.install_output || "推送安装并启动成功"
      });
      wx.showToast({ title: "笔端已点亮", icon: "success" });
    } catch (e) {
      wx.showToast({ title: e.message || "推送失败", icon: "none" });
    } finally {
      this.setData({ deploying: false });
    }
  }
});
