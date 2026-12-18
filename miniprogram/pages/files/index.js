const { request } = require("../../utils/request");

Page({
  data: {
    tab: "files",
    sessionId: "",
    currentPath: "/userdisk",
    entries: [],
    apps: [],
    activeApp: "",
    activeAppName: "",
    loading: false,
    showEditor: false,
    editorPath: "",
    editorSha: "",
    editorContent: "",
    saving: false
  },

  onShow() {
    const sid = getApp().globalData.sessionId || "";
    this.setData({ sessionId: sid });
    if (sid) {
      if (this.data.tab === "files") this.loadFiles();
      else this.loadApps();
    }
  },

  switchTab(e) {
    const tab = e.currentTarget.dataset.tab;
    this.setData({ tab });
    if (!this.data.sessionId) return;
    if (tab === "files") this.loadFiles();
    else this.loadApps();
  },

  async loadFiles() {
    const sid = getApp().globalData.sessionId;
    if (!sid) return;
    this.setData({ loading: true });
    try {
      const res = await request({
        url: "/api/fs/list?session_id=" + encodeURIComponent(sid) + "&path=" + encodeURIComponent(this.data.currentPath)
      });
      this.setData({ currentPath: res.path, entries: res.entries || [] });
    } catch (e) {
      wx.showToast({ title: e.message || "目录读取失败", icon: "none" });
    } finally {
      this.setData({ loading: false });
    }
  },

  goParent() {
    const cur = this.data.currentPath;
    if (cur === "/") return;
    const parts = cur.split("/").filter(Boolean);
    parts.pop();
    const next = "/" + parts.join("/");
    this.setData({ currentPath: next || "/" });
    this.loadFiles();
  },

  async openEntry(e) {
    const idx = Number(e.currentTarget.dataset.idx);
    const ent = this.data.entries[idx];
    if (!ent) return;
    const nextPath = (this.data.currentPath === "/" ? "" : this.data.currentPath) + "/" + ent.name;
    if (ent.is_dir) {
      this.setData({ currentPath: nextPath });
      this.loadFiles();
      return;
    }
    const sid = getApp().globalData.sessionId;
    wx.showLoading({ title: "读取文件..." });
    try {
      const res = await request({
        url: "/api/fs/read?session_id=" + encodeURIComponent(sid) + "&path=" + encodeURIComponent(nextPath)
      });
      wx.hideLoading();
      if (res.is_binary) {
        wx.showToast({ title: "二进制文件 (" + res.size + " B)，不支持文本编辑", icon: "none" });
        return;
      }
      this.setData({
        showEditor: true,
        editorPath: res.path,
        editorSha: (res.sha256 || "").slice(0, 16) + "...",
        editorContent: res.content
      });
    } catch (err) {
      wx.hideLoading();
      wx.showToast({ title: err.message || "读取失败", icon: "none" });
    }
  },

  closeEditor() {
    this.setData({ showEditor: false });
  },

  onEditorInput(e) {
    this.setData({ editorContent: e.detail.value });
  },

  async saveFile() {
    if (this.data.saving) return;
    const sid = getApp().globalData.sessionId;
    this.setData({ saving: true });
    try {
      await request({
        url: "/api/fs/write",
        method: "POST",
        data: {
          session_id: sid,
          path: this.data.editorPath,
          content: this.data.editorContent
        }
      });
      wx.showToast({ title: "写回成功", icon: "success" });
      this.setData({ showEditor: false });
      this.loadFiles();
    } catch (e) {
      wx.showToast({ title: e.message || "写回失败", icon: "none" });
    } finally {
      this.setData({ saving: false });
    }
  },

  async loadApps() {
    const sid = getApp().globalData.sessionId;
    if (!sid) return;
    try {
      const res = await request({
        url: "/api/fs/apps?session_id=" + encodeURIComponent(sid)
      });
      this.setData({
        apps: res.apps || [],
        activeApp: res.active_app || "",
        activeAppName: res.active_app_name || ""
      });
    } catch (e) {
      wx.showToast({ title: e.message || "读取应用列表失败", icon: "none" });
    }
  },

  async controlApp(e) {
    const appId = e.currentTarget.dataset.id;
    const action = e.currentTarget.dataset.act;
    const sid = getApp().globalData.sessionId;
    try {
      await request({
        url: "/api/fs/apps/action",
        method: "POST",
        data: { session_id: sid, app_id: appId, action }
      });
      wx.showToast({ title: action === "start" ? "已启动" : "已停止", icon: "success" });
      this.loadApps();
    } catch (err) {
      wx.showToast({ title: err.message || "操作失败", icon: "none" });
    }
  }
});
