// 各平台 URL Scheme（iOS/Android 均支持，需在 app.json 配置 scheme 白名单）
const APP_SCHEMES = {
  xiaohongshu: "xhsdiscover://",
  douyin: "snssdk1128://",
  moments: null, // 朋友圈无法通过 scheme 直接跳转发布
};

Page({
  data: {
    platforms: [],
  },

  onLoad(options) {
    const raw = JSON.parse(decodeURIComponent(options.data));
    this.setData({
      platforms: [
        { key: "xiaohongshu", name: "小红书", icon: "📕", content: raw.xiaohongshu, scheme: APP_SCHEMES.xiaohongshu },
        { key: "douyin", name: "抖音", icon: "🎵", content: raw.douyin, scheme: APP_SCHEMES.douyin },
        { key: "moments", name: "朋友圈", icon: "💬", content: raw.moments, scheme: null },
      ],
    });
  },

  copyContent(e) {
    const content = e.currentTarget.dataset.content;
    wx.setClipboardData({
      data: content,
      success: () => wx.showToast({ title: "已复制", icon: "success" }),
    });
  },

  openApp(e) {
    const scheme = e.currentTarget.dataset.scheme;
    if (!scheme) return;
    wx.openAppAuthorizePage({
      appid: "",  // 留空走 scheme 跳转
    });
    // 通过剪贴板 + scheme 跳转的组合方式
    wx.setClipboardData({
      data: e.currentTarget.dataset.content || "",
      success: () => {
        // 微信内跳转外部 App 需要用户手动操作，提示用户
        wx.showModal({
          title: "提示",
          content: "文案已复制，请打开对应 App 粘贴发布",
          showCancel: false,
        });
      },
    });
  },

  goBack() {
    wx.navigateBack();
  },
});
