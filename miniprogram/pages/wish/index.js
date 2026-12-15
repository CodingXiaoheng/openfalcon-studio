const { request } = require("../../utils/request");

Page({
  data: {
    prompt: "",
    targetProfile: "p5",
    profiles: ["p5", "x3s", "r3"],
    submitting: false,
    activeWish: null,
    wishes: [],
    pollTimer: 0,
    templates: [
      { label: "纯黑番茄钟", prompt: "做一个纯黑底色的词典笔 25 分钟番茄钟，支持开始、暂停与重置" },
      { label: "考研倒计时", prompt: "做一个期末/考研倒计时看板，显示剩余天数和每日激励语，支持切换目标" },
      { label: "单词闪卡", prompt: "做一个英语高频词汇闪卡应用，点击切换单词与中文释义，支持上一条下一条" },
      { label: "触控计数器", prompt: "做一个简洁的物理/触控计数器，支持 +1、-1 和归零并显示总计数" }
    ]
  },

  onShow() {
    this.loadWishes();
  },

  onHide() {
    this.stopPolling();
  },

  onUnload() {
    this.stopPolling();
  },

  stopPolling() {
    if (this.data.pollTimer) {
      clearInterval(this.data.pollTimer);
      this.setData({ pollTimer: 0 });
    }
  },

  onPromptInput(e) {
    this.setData({ prompt: e.detail.value });
  },

  fillTemplate(e) {
    this.setData({ prompt: e.currentTarget.dataset.text });
  },

  selectProfile(e) {
    this.setData({ targetProfile: e.currentTarget.dataset.prof });
  },

  async loadWishes() {
    try {
      const res = await request({ url: "/api/wishes?limit=25" });
      this.setData({ wishes: res.items || [] });
    } catch (e) {}
  },

  async submitWish() {
    if (this.data.submitting) return;
    const prompt = this.data.prompt.trim();
    if (!prompt) {
      wx.showToast({ title: "请先输入许愿需求", icon: "none" });
      return;
    }

    this.setData({ submitting: true });
    try {
      const res = await request({
        url: "/api/wishes",
        method: "POST",
        data: { prompt, target_profile: this.data.targetProfile }
      });
      const item = res.item;
      this.setData({ activeWish: item, prompt: "" });
      this.loadWishes();
      this.startPolling(item.id);
    } catch (e) {
      wx.showToast({ title: e.message || "提交失败", icon: "none" });
    } finally {
      this.setData({ submitting: false });
    }
  },

  startPolling(wishId) {
    this.stopPolling();
    const tid = setInterval(async () => {
      try {
        const res = await request({ url: "/api/wishes/" + wishId });
        const item = res.item;
        this.setData({ activeWish: item });
        if (item.status === "succeeded" || item.status === "failed") {
          this.stopPolling();
          this.loadWishes();
          wx.showToast({
            title: item.status === "succeeded" ? ".amr 编译校验通过" : "构建未通过",
            icon: item.status === "succeeded" ? "success" : "none"
          });
        }
      } catch (e) {
        this.stopPolling();
      }
    }, 1400);
    this.setData({ pollTimer: tid });
  },

  goDetail(e) {
    const id = e.currentTarget.dataset.id;
    wx.navigateTo({ url: "/pages/wish-detail/index?id=" + id });
  }
});
