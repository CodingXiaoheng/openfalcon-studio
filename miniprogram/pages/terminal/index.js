const { request } = require("../../utils/request");

Page({
  data: {
    sessionId: "",
    connectedPen: null,
    cmdInput: "",
    busy: false,
    alertMsg: "",
    logs: [],
    presets: [
      { label: "系统内核", cmd: "uname -a" },
      { label: "内存占用", cmd: "free -m" },
      { label: "磁盘空间", cmd: "df -h" },
      { label: "进程列表", cmd: "ps" },
      { label: "OpenFalcon 日志", cmd: "cat /tmp/openfalcon.log" },
      { label: "护栏测试 (拦截)", cmd: "rm -rf /", danger: true }
    ]
  },

  onShow() {
    const app = getApp();
    this.setData({
      sessionId: app.globalData.sessionId || "",
      connectedPen: app.globalData.connectedPen || null
    });
    this.loadHistory();
  },

  onCmdInput(e) {
    this.setData({ cmdInput: e.detail.value, alertMsg: "" });
  },

  tapPreset(e) {
    const cmd = e.currentTarget.dataset.cmd;
    this.setData({ cmdInput: cmd, alertMsg: "" });
    this.runCommand();
  },

  async loadHistory() {
    try {
      const res = await request({ url: "/api/debug/history?limit=15" });
      this.setData({ logs: res.items || [] });
    } catch (e) {}
  },

  async runCommand() {
    if (this.data.busy) return; // 防抖防重入锁
    const cmd = this.data.cmdInput.trim();
    if (!cmd) {
      this.setData({ alertMsg: "提示：指令不能为空，请输入要执行的 Shell 命令" });
      return;
    }
    const sid = getApp().globalData.sessionId;
    if (!sid) {
      this.setData({ alertMsg: "尚未连接词典笔，请先前往「看板」连接设备或虚拟沙箱" });
      return;
    }

    this.setData({ busy: true, alertMsg: "" });
    try {
      const res = await request({
        url: "/api/debug/exec",
        method: "POST",
        data: { session_id: sid, cmd, timeout_sec: 10.0 }
      });
      const entry = {
        id: res.id || Date.now(),
        cmd: res.cmd,
        exit_code: res.exit_code,
        duration_ms: res.duration_ms,
        blocked: false,
        output_preview: res.output
      };
      this.setData({
        logs: [entry, ...this.data.logs].slice(0, 20),
        cmdInput: ""
      });
    } catch (e) {
      this.setData({ alertMsg: e.message || "执行失败" });
      this.loadHistory();
    } finally {
      this.setData({ busy: false });
    }
  }
});
