const app = getApp();

Page({
  data: {
    imagePath: "",
    imageFile: null,
    prompt: "",
    loading: false,
    selectedModel: "claude",
    models: [
      { label: "Claude", value: "claude" },
      { label: "千问", value: "qianwen" },
      { label: "元宝", value: "yuanbao" },
      { label: "豆包", value: "doubao" },
    ],
  },

  chooseImage() {
    wx.chooseMedia({
      count: 1,
      mediaType: ["image"],
      sourceType: ["album", "camera"],
      success: (res) => {
        const file = res.tempFiles[0];
        this.setData({ imagePath: file.tempFilePath, imageFile: file });
      },
    });
  },

  onPromptInput(e) {
    this.setData({ prompt: e.detail.value });
  },

  selectModel(e) {
    this.setData({ selectedModel: e.currentTarget.dataset.value });
  },

  async generate() {
    if (!this.data.prompt.trim()) {
      wx.showToast({ title: "请输入描述内容", icon: "none" });
      return;
    }
    this.setData({ loading: true });

    const formData = {
      prompt: this.data.prompt,
      model: this.data.selectedModel,
    };
    const filePath = this.data.imageFile?.tempFilePath;

    wx.uploadFile({
      url: `${app.globalData.apiBase}/api/generate`,
      filePath: filePath || undefined,
      name: "image",
      formData,
      success: (res) => {
        const data = JSON.parse(res.data);
        if (res.statusCode !== 200) {
          wx.showToast({ title: "生成失败，请重试", icon: "none" });
          return;
        }
        wx.navigateTo({
          url: `/pages/result/result?data=${encodeURIComponent(JSON.stringify(data))}`,
        });
      },
      fail: () => {
        wx.showToast({ title: "网络错误，请重试", icon: "none" });
      },
      complete: () => {
        this.setData({ loading: false });
      },
    });
  },
});
