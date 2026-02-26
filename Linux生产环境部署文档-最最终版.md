# AI 推文生成工具 - 完整上线部署文档

> **目标：**
> 1. 微信小程序上线，用户可搜索并使用
> 2. 网页端通过域名（如 aitui.com）访问
>
> **服务器：** CentOS 7，宝塔面板，内网 IP 192.168.111.158
> **更新日期：** 2026-02-26

---

## ⚠️ 上线前必读

### 必备条件

| 条件 | 说明 | 获取方式 |
|------|------|----------|
| 公网 IP | 外网用户访问服务器必须 | 联系服务器提供商，或配置端口映射 |
| 域名 | 如 aitui.com | 阿里云/腾讯云购买，约 50-100元/年 |
| HTTPS 证书 | 微信小程序强制要求 | Let's Encrypt 免费申请 |
| 微信小程序账号 | 发布小程序必须 | 微信公众平台注册，个人/企业均可 |
| AI API Key | 至少一个 | Claude/千问/元宝/豆包 |

### 关于服务器 IP

你的服务器内网 IP 是 `192.168.111.158`，外网用户无法直接访问。

**方案 A：服务器有公网 IP（推荐）**
```bash
# 查看服务器公网 IP
curl -s ifconfig.me
# 或者
curl -s ip.sb
```
如果返回的 IP 不是 192.168.111.158，说明服务器有公网 IP，直接使用这个 IP。

**方案 B：服务器在内网，通过路由器端口映射**
- 在路由器上将公网 IP 的 80/443 端口映射到 192.168.111.158:80/443
- 联系网络管理员配置

**方案 C：使用内网穿透（frp/ngrok）**
- 适合没有公网 IP 的情况
- 本文档不涉及此方案

---

## 📋 部署流程概览

```
第一步：系统准备
    ↓
第二步：安装 Conda + 部署后端
    ↓
第三步：配置 Systemd 服务
    ↓
第四步：域名解析配置
    ↓
第五步：申请 SSL 证书
    ↓
第六步：配置 Nginx（HTTPS）
    ↓
第七步：微信小程序配置发布
    ↓
第八步：验证上线
```

---

## 第一步：系统准备

### 1.1 连接服务器

```bash
ssh root@192.168.111.158
```

### 1.2 安装系统依赖

```bash
# 安装 EPEL 仓库（CentOS 7 必须）
yum install -y epel-release

# 禁用有问题的 epel-source 仓库
sed -i 's/enabled=1/enabled=0/g' /etc/yum.repos.d/epel-source.repo 2>/dev/null || true

# 安装依赖
yum clean all
yum install -y git curl wget vim net-tools certbot python2-certbot-nginx
```

### 1.3 确认公网 IP

```bash
# 查看公网 IP（后续域名解析需要用到）
curl -s ifconfig.me
```

**记录这个 IP，后续配置域名解析时使用。**

### 1.4 配置防火墙

```bash
# 开放必要端口
firewall-cmd --permanent --add-service=http
firewall-cmd --permanent --add-service=https
firewall-cmd --reload

# 验证
firewall-cmd --list-all
```

---

## 第二步：安装 Conda + 部署后端

### 2.1 安装 Miniconda

```bash
# 下载 Miniconda（清华镜像）
wget https://mirrors.tuna.tsinghua.edu.cn/anaconda/miniconda/Miniconda3-py310_24.1.2-0-Linux-x86_64.sh

# 安装（-b 静默安装，-p 指定路径）
bash Miniconda3-py310_24.1.2-0-Linux-x86_64.sh -b -p /home/miniconda3

# 初始化
/home/miniconda3/bin/conda init bash
source ~/.bashrc

# 验证
conda --version
```

### 2.2 上传项目代码

```bash
# 方式1：Git
cd ~
git clone <你的仓库地址> tgproject

# 方式2：SCP（在本地执行）
# scp -r E:/yzh/workspace/code/ai/tgproject/tgproject root@<公网IP>:~/
```

### 2.3 创建 Conda 环境并安装依赖

```bash
cd ~/tgproject/backend

# 创建环境
conda create -n tgapp python=3.10 -y

# 激活环境
conda activate tgapp

# 安装依赖
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### 2.4 配置环境变量

```bash
cp .env.example .env
vim .env
```

**填写内容：**
```env
# 至少填写一个 AI API Key
ANTHROPIC_API_KEY=sk-ant-xxxxxxxxxxxxx

# 千问 API Key（可选）
QIANWEN_API_KEY=

# 元宝/混元 API Key（可选）
YUANBAO_API_KEY=

# 豆包 API Key（可选）
DOUBAO_API_KEY=
DOUBAO_MODEL_ID=

# 跨域配置（上线后改为你的域名）
ALLOWED_ORIGINS=https://aitui.com,https://www.aitui.com
```

### 2.5 创建必要目录

```bash
mkdir -p static/uploads
chmod 755 static/uploads
```

### 2.6 测试启动

```bash
conda activate tgapp
uvicorn main:app --host 127.0.0.1 --port 8000

# 另开终端测试
curl http://127.0.0.1:8000/health
# 返回 {"status":"ok"} 说明成功

# Ctrl+C 停止
```

---

## 第三步：配置 Systemd 服务

### 3.1 创建服务文件

```bash
vim /etc/systemd/system/tgapp.service
```

**写入以下内容：**
```ini
[Unit]
Description=AI Tweet Generator Service
After=network.target

[Service]
Type=simple
User=root
Group=root
WorkingDirectory=/root/tgproject/backend
Environment="PATH=/home/miniconda3/envs/tgapp/bin:/usr/local/bin:/usr/bin:/bin"
ExecStart=/home/miniconda3/envs/tgapp/bin/uvicorn main:app --host 127.0.0.1 --port 8000 --workers 2
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal
SyslogIdentifier=tgapp

[Install]
WantedBy=multi-user.target
```

### 3.2 启动并设置开机自启

```bash
systemctl daemon-reload
systemctl start tgapp
systemctl enable tgapp

# 验证
systemctl status tgapp
curl http://127.0.0.1:8000/health
```

---

## 第四步：域名解析配置

### 4.1 购买域名

推荐在以下平台购买：
- 阿里云：https://wanwang.aliyun.com/
- 腾讯云：https://dnspod.cloud.tencent.com/

### 4.2 配置 DNS 解析

在域名管理控制台添加以下解析记录：

| 主机记录 | 记录类型 | 记录值 | TTL |
|---------|---------|--------|-----|
| @ | A | 你的公网IP | 600 |
| www | A | 你的公网IP | 600 |

**等待 DNS 生效（通常 5-10 分钟）：**
```bash
# 在服务器上验证 DNS 解析
ping aitui.com
# 或者
nslookup aitui.com
```

---

## 第五步：申请 SSL 证书

> **微信小程序强制要求 HTTPS，此步骤必须完成**

### 5.1 使用宝塔面板申请证书（推荐）

1. 登录宝塔面板
2. 左侧菜单点击「网站」
3. 找到你的站点，点击「设置」
4. 点击「SSL」
5. 选择「Let's Encrypt」
6. 勾选域名 `aitui.com` 和 `www.aitui.com`
7. 点击「申请」

**申请成功后，证书文件路径：**
```
/www/server/panel/vhost/cert/aitui.com/fullchain.pem
/www/server/panel/vhost/cert/aitui.com/privkey.pem
```

### 5.2 使用命令行申请证书（备选）

```bash
# 申请证书（需要域名已解析到服务器）
certbot --nginx -d aitui.com -d www.aitui.com

# 或者使用 standalone 模式（需要先停止 nginx）
certbot certonly --standalone -d aitui.com -d www.aitui.com

# 证书路径
# /etc/letsencrypt/live/aitui.com/fullchain.pem
# /etc/letsencrypt/live/aitui.com/privkey.pem

# 设置自动续期
echo "0 0 1 * * certbot renew --quiet" >> /etc/crontab
```

---

## 第六步：配置 Nginx（HTTPS）

### 6.1 创建站点配置文件

```bash
# 创建 vhost 目录（如果不存在）
mkdir -p /www/server/panel/vhost/nginx/
mkdir -p /www/wwwlogs/
```

### 6.2 写入 Nginx 配置

```bash
cat > /www/server/panel/vhost/nginx/aitui.com.conf <<'EOF'
# HTTP 重定向到 HTTPS
server {
    listen 80;
    server_name aitui.com www.aitui.com;
    return 301 https://$host$request_uri;
}

# HTTPS 主配置
server {
    listen 443 ssl http2;
    server_name aitui.com www.aitui.com;

    # SSL 证书（宝塔面板路径）
    ssl_certificate /www/server/panel/vhost/cert/aitui.com/fullchain.pem;
    ssl_certificate_key /www/server/panel/vhost/cert/aitui.com/privkey.pem;

    # SSL 安全配置
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-RSA-AES128-GCM-SHA256:ECDHE-RSA-AES256-GCM-SHA384;
    ssl_prefer_server_ciphers on;
    ssl_session_cache shared:SSL:10m;
    ssl_session_timeout 10m;

    # 客户端最大上传大小
    client_max_body_size 10M;

    # 日志配置
    access_log /www/wwwlogs/aitui.com.log;
    error_log /www/wwwlogs/aitui.com.error.log;

    # 代理到后端服务
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }

    # 静态文件缓存
    location /static/ {
        proxy_pass http://127.0.0.1:8000/static/;
        expires 7d;
        add_header Cache-Control "public, immutable";
    }

    # Gzip 压缩
    gzip on;
    gzip_types text/plain text/css application/json application/javascript text/xml application/xml;
    gzip_min_length 1000;
}
EOF
```

> **注意：** 如果使用 certbot 命令行申请的证书，SSL 证书路径改为：
> ```
> ssl_certificate /etc/letsencrypt/live/aitui.com/fullchain.pem;
> ssl_certificate_key /etc/letsencrypt/live/aitui.com/privkey.pem;
> ```

### 6.3 测试并重启 Nginx

```bash
# 测试配置
/www/server/nginx/sbin/nginx -t

# 重启 nginx
/www/server/nginx/sbin/nginx -s reload

# 验证 HTTPS
curl https://aitui.com/health
# 返回 {"status":"ok"} 说明成功
```

---

## 第七步：微信小程序配置发布

### 7.1 注册微信小程序账号

1. 访问 https://mp.weixin.qq.com/
2. 点击「立即注册」→ 选择「小程序」
3. 填写邮箱、设置密码
4. 邮箱验证后，填写主体信息（个人或企业）
5. 登录后在「开发」→「开发管理」→「开发设置」中找到 **AppID**

### 7.2 配置服务器域名

在微信公众平台：
1. 进入「开发」→「开发管理」→「开发设置」
2. 找到「服务器域名」
3. 点击「修改」
4. 在 **request 合法域名** 中添加：`https://aitui.com`
5. 在 **uploadFile 合法域名** 中添加：`https://aitui.com`
6. 点击「保存并提交」

> **注意：** 域名必须是 HTTPS，且已备案（国内服务器要求）

### 7.3 修改小程序代码

编辑 `miniprogram/app.js`：

```javascript
App({
  globalData: {
    apiBase: "https://aitui.com",  // 改为你的域名
  },
});
```

### 7.4 在微信开发者工具中配置

1. 下载微信开发者工具：https://developers.weixin.qq.com/miniprogram/dev/devtools/download.html
2. 打开微信开发者工具
3. 点击「导入项目」
4. 选择 `miniprogram` 目录
5. 填写 **AppID**（从微信公众平台获取）
6. 点击「导入」

### 7.5 测试小程序

1. 在微信开发者工具中点击「编译」
2. 在模拟器中测试功能
3. 点击「预览」，用手机微信扫码真机测试

### 7.6 提交审核并发布

1. 在微信开发者工具中点击「上传」
2. 填写版本号（如 1.0.0）和项目备注
3. 点击「上传」
4. 在微信公众平台「版本管理」中找到刚上传的版本
5. 点击「提交审核」
6. 填写审核信息（功能描述、测试账号等）
7. 等待审核（通常 1-7 个工作日）
8. 审核通过后点击「发布」

---

## 第八步：验证上线

### 8.1 验证 HTTPS 访问

```bash
# 测试 HTTPS 健康检查
curl https://aitui.com/health

# 测试 API
curl -X POST "https://aitui.com/api/generate" \
  -F "prompt=测试推文生成" \
  -F "model=claude"
```

### 8.2 验证网页端

在浏览器中访问：
```
https://aitui.com
https://www.aitui.com
```

应该能看到 AI 推文生成的 Web 界面。

### 8.3 验证小程序

1. 在微信中搜索你的小程序名称
2. 或者扫描微信开发者工具生成的二维码
3. 测试生成推文功能

---

## 常见问题排查

### Q1: 申请 SSL 证书失败

**原因：** 域名未解析到服务器，或 80 端口被占用

**解决：**
```bash
# 检查域名解析
ping aitui.com

# 检查 80 端口
netstat -tlnp | grep :80

# 确保 nginx 在运行
systemctl status nginx
```

### Q2: 微信小程序提示"不合法域名"

**原因：** 服务器域名未在微信公众平台配置

**解决：**
1. 登录微信公众平台
2. 「开发」→「开发管理」→「开发设置」→「服务器域名」
3. 添加 `https://aitui.com`
4. 保存后等待 5 分钟生效

### Q3: HTTPS 证书过期

```bash
# 手动续期
certbot renew

# 或者在宝塔面板中重新申请
```

### Q4: 宝塔面板 Nginx 配置 404

**原因：** 站点配置文件不存在

**解决：**
```bash
# 检查配置文件是否存在
ls -la /www/server/panel/vhost/nginx/

# 如果不存在，手动创建（参考第六步）
```

### Q5: 后端服务启动失败

```bash
# 查看日志
journalctl -u tgapp -n 50

# 手动测试启动
cd ~/tgproject/backend
conda activate tgapp
uvicorn main:app --host 127.0.0.1 --port 8000
```

### Q6: 小程序审核被拒

**常见拒绝原因：**
- 功能描述不清晰
- 缺少用户隐私协议
- 涉及 AI 生成内容需要特殊资质

**解决：**
- 完善小程序描述
- 添加隐私协议页面
- 按照微信审核意见修改后重新提交

---

## 日常运维

### 服务管理

```bash
# 重启后端服务
systemctl restart tgapp

# 重启 nginx
/www/server/nginx/sbin/nginx -s reload

# 查看后端日志
journalctl -u tgapp -f

# 查看 nginx 日志
tail -f /www/wwwlogs/aitui.com.log
tail -f /www/wwwlogs/aitui.com.error.log
```

### 更新代码

```bash
# 拉取最新代码
cd ~/tgproject
git pull

# 更新依赖
cd backend
conda activate tgapp
pip install -r requirements.txt --upgrade

# 重启服务
systemctl restart tgapp

# 验证
curl https://aitui.com/health
```

### 备份配置

```bash
# 备份环境变量
cp ~/tgproject/backend/.env ~/tgproject/backend/.env.backup.$(date +%Y%m%d)

# 备份 nginx 配置
cp /www/server/panel/vhost/nginx/aitui.com.conf /www/server/panel/vhost/nginx/aitui.com.conf.backup.$(date +%Y%m%d)
```

---

## 上线检查清单

### 服务器配置
- [ ] 服务器有公网 IP
- [ ] 防火墙已开放 80/443 端口
- [ ] 后端服务正常运行（`curl http://127.0.0.1:8000/health` 返回 ok）
- [ ] Systemd 服务已设置开机自启

### 域名和 HTTPS
- [ ] 域名已购买
- [ ] DNS 解析已配置（A 记录指向公网 IP）
- [ ] SSL 证书已申请
- [ ] HTTPS 访问正常（`curl https://aitui.com/health` 返回 ok）
- [ ] HTTP 自动跳转 HTTPS

### 微信小程序
- [ ] 微信小程序账号已注册
- [ ] AppID 已获取
- [ ] 服务器域名已在微信公众平台配置
- [ ] `miniprogram/app.js` 中 apiBase 已改为 `https://aitui.com`
- [ ] 小程序已上传并提交审核
- [ ] 审核通过后已发布

### 功能验证
- [ ] 网页端 https://aitui.com 可正常访问
- [ ] 网页端可正常生成推文
- [ ] 小程序可正常生成推文
- [ ] 图片上传功能正常

---

## 快速命令参考

```bash
# 查看所有服务状态
systemctl status tgapp nginx

# 重启所有服务
systemctl restart tgapp && /www/server/nginx/sbin/nginx -s reload

# 测试 HTTPS
curl https://aitui.com/health

# 测试 API
curl -X POST https://aitui.com/api/generate \
  -F "prompt=测试" -F "model=claude"

# 查看实时日志
journalctl -u tgapp -f

# 查看 nginx 错误日志
tail -f /www/wwwlogs/aitui.com.error.log

# 查看系统资源
free -h && df -h
```

---

**部署完成后的访问方式：**

| 方式 | 地址 |
|------|------|
| 网页端 | https://aitui.com |
| 微信小程序 | 微信搜索小程序名称 |
| API 文档 | https://aitui.com/docs |
