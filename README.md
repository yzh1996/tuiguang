# 部署启动说明

## 项目结构

```
promotion/
├── backend/          # FastAPI 后端
│   ├── main.py
│   ├── requirements.txt
│   ├── .env.example
│   └── routers/
│       └── generate.py
└── miniprogram/      # 微信小程序前端
    ├── app.js
    ├── app.json
    └── pages/
```

---

## 一、后端部署

### 环境要求

- Python 3.10+
- Anthropic API Key（[获取地址](https://console.anthropic.com/)）

### 步骤

**1. 进入后端目录**

```bash
cd promotion/backend
```

**2. 创建并激活虚拟环境**

```bash
# 创建（项目已有 .venv，可跳过）
python -m venv .venv

# 激活（Windows）
.venv\Scripts\activate

# 激活（Linux/macOS）
source .venv/bin/activate
```

**3. 安装依赖**

```bash
pip install -r requirements.txt
```

**4. 配置环境变量**

复制 `.env.example` 为 `.env`，填入你的 API Key：

```bash
cp .env.example .env
```

编辑 `.env`：

```env
ANTHROPIC_API_KEY=sk-ant-xxxxxxxxxxxxxxxx
# 可选：限制跨域来源，生产环境建议填写小程序域名
ALLOWED_ORIGINS=*
```

**5. 启动服务**

```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```

服务启动后访问 `http://localhost:8000/health` 返回 `{"status":"ok"}` 即为成功。

API 文档：`http://localhost:8000/docs`

---

## 二、微信小程序配置

### 环境要求

- 微信开发者工具（[下载地址](https://developers.weixin.qq.com/miniprogram/dev/devtools/download.html)）
- 微信小程序 AppID（在微信公众平台申请）

### 步骤

**1. 配置后端地址**

编辑 `miniprogram/app.js`，将 `apiBase` 替换为你的后端实际地址：

```js
App({
  globalData: {
    apiBase: "https://your-backend-domain.com",  // 替换为实际地址
  },
});
```

> 本地开发时可填 `http://localhost:8000`，但需在微信开发者工具中开启「不校验合法域名」。

**2. 用微信开发者工具导入项目**

- 打开微信开发者工具
- 选择「导入项目」
- 目录选择 `promotion/miniprogram`
- 填入你的 AppID

**3. 运行/预览**

点击工具栏「编译」即可在模拟器中运行。真机调试点击「预览」扫码。

---

## 三、生产环境注意事项

- 后端需部署到有公网 IP 的服务器，并配置 HTTPS（微信小程序要求合法域名 + HTTPS）
- 在微信公众平台「开发 → 开发设置 → 服务器域名」中添加后端域名
- `.env` 中 `ALLOWED_ORIGINS` 建议设置为小程序的实际请求来源，避免滥用
- 生产环境推荐用 `gunicorn` 或 `supervisor` 管理 uvicorn 进程：

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 2
```
