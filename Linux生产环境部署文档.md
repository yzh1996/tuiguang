# AI 推文生成工具 - Linux 生产环境部署文档

> 服务器 IP: 192.168.111.158
> 系统: Linux (Ubuntu/Debian/CentOS)
> 更新日期: 2026-02-26

---

## 📋 目录

- [系统要求](#系统要求)
- [部署前准备](#部署前准备)
- [步骤 1: 系统环境配置](#步骤-1-系统环境配置)
- [步骤 2: 部署后端服务](#步骤-2-部署后端服务)
- [步骤 3: 配置 Systemd 服务](#步骤-3-配置-systemd-服务)
- [步骤 4: 配置 Nginx 反向代理](#步骤-4-配置-nginx-反向代理)
- [步骤 5: 验证部署](#步骤-5-验证部署)
- [步骤 6: 配置微信小程序](#步骤-6-配置微信小程序)
- [常见问题排查](#常见问题排查)
- [日常运维](#日常运维)

---

## 系统要求

### 硬件配置
- CPU: 2核及以上
- 内存: 2GB 及以上
- 磁盘: 10GB 可用空间

### 软件要求
- 操作系统: Ubuntu 20.04+ / Debian 11+ / CentOS 8+
- Python: 3.10 或更高版本
- Nginx: 1.18+
- 网络: 能访问外网（调用 AI API）

### API Key 准备
至少需要以下其中一个 API Key：
- **Claude API Key** (推荐): https://console.anthropic.com/
- **千问 API Key**: https://dashscope.aliyuncs.com/
- **元宝/混元 API Key**: https://cloud.tencent.com/product/hunyuan
- **豆包 API Key**: https://console.volcengine.com/ark

---

## 部署前准备

### 1. 连接到服务器

```bash
ssh root@192.168.111.158
```

### 2. 创建部署用户（推荐）

```bash
# 创建专用用户
useradd -m -s /bin/bash tgapp

# 设置密码
passwd tgapp

# 添加 sudo 权限（可选）
usermod -aG sudo tgapp
```

### 3. 上传代码到服务器

**方式一：使用 Git（推荐）**
```bash
# 在服务器上克隆代码
su - tgapp
cd ~
git clone <你的仓库地址> tgproject
cd tgproject
```

**方式二：使用 SCP 上传**
```bash
# 在本地执行
scp -r E:/yzh/workspace/code/ai/tgproject/tgproject tgapp@192.168.111.158:~/
```

---

## 步骤 1: 系统环境配置

### 1.1 更新系统包

**Ubuntu/Debian:**
```bash
sudo apt update
sudo apt upgrade -y
```

**CentOS/RHEL 7:**
```bash
# 先安装 EPEL 仓库（nginx 需要）
sudo yum install -y epel-release

# 更新系统
sudo yum update -y
```

**CentOS/RHEL 8+:**
```bash
sudo yum update -y
```

### 1.2 安装 Python 3.10+

**Ubuntu/Debian:**
```bash
# 检查 Python 版本
python3 --version

# 如果版本低于 3.10，安装新版本
sudo apt install -y software-properties-common
sudo add-apt-repository ppa:deadsnakes/ppa -y
sudo apt update
sudo apt install -y python3.10 python3.10-venv python3.10-dev python3-pip
```

**CentOS/RHEL:**
```bash
# 安装 Python 3.10
sudo yum install -y python3.10 python3.10-devel python3-pip
```

### 1.3 安装 Nginx

**Ubuntu/Debian:**
```bash
sudo apt install -y nginx
```

**CentOS/RHEL 7:**
```bash
# 先安装 EPEL 仓库（nginx 需要）
sudo yum install -y epel-release
sudo yum install -y nginx
```

**CentOS/RHEL 8+:**
```bash
sudo yum install -y nginx
```

### 1.4 安装其他依赖

```bash
sudo apt install -y git curl wget vim
```

### 1.5 配置防火墙

**使用 UFW (Ubuntu/Debian):**
```bash
sudo ufw allow 22/tcp    # SSH
sudo ufw allow 80/tcp    # HTTP
sudo ufw allow 443/tcp   # HTTPS (可选)
sudo ufw enable
sudo ufw status
```

**使用 firewalld (CentOS/RHEL):**
```bash
sudo firewall-cmd --permanent --add-service=ssh
sudo firewall-cmd --permanent --add-service=http
sudo firewall-cmd --permanent --add-service=https
sudo firewall-cmd --reload
```

---

## 步骤 2: 部署后端服务

### 2.1 进入项目目录

```bash
cd ~/tgproject/backend
```

### 2.2 创建 Python 虚拟环境

```bash
python3.10 -m venv .venv
```

### 2.3 激活虚拟环境

```bash
source .venv/bin/activate
```

> 激活成功后，命令行前会显示 `(.venv)` 标识

### 2.4 升级 pip

```bash
pip install --upgrade pip
```

### 2.5 安装项目依赖

```bash
pip install -r requirements.txt
```

**依赖列表：**
- `fastapi==0.115.0` - Web 框架
- `uvicorn[standard]==0.30.0` - ASGI 服务器
- `anthropic==0.40.0` - Claude AI SDK
- `openai>=1.30.0` - OpenAI 兼容 SDK（千问、元宝、豆包）
- `python-multipart==0.0.12` - 文件上传支持
- `python-dotenv==1.0.1` - 环境变量管理
- `httpx==0.27.0` - HTTP 客户端
- `Pillow==10.4.0` - 图片处理

### 2.6 配置环境变量

```bash
# 复制配置模板
cp .env.example .env

# 编辑配置文件
vim .env
```

**配置内容：**
```env
# Claude API Key（必填其一）
ANTHROPIC_API_KEY=sk-ant-xxxxxxxxxxxxx

# 千问 API Key（可选）
QIANWEN_API_KEY=sk-xxxxxxxxxxxxx

# 元宝/混元 API Key（可选）
YUANBAO_API_KEY=xxxxxxxxxxxxx

# 豆包 API Key 和模型 ID（可选）
DOUBAO_API_KEY=xxxxxxxxxxxxx
DOUBAO_MODEL_ID=ep-xxxxxxxxxxxxx

# 跨域配置
ALLOWED_ORIGINS=*
```

> **重要提示：**
> - 至少配置一个模型的 API Key
> - 豆包需要在火山引擎控制台创建推理接入点，获取 endpoint ID
> - 生产环境建议将 `ALLOWED_ORIGINS` 改为具体域名或 IP

### 2.7 创建静态文件目录

```bash
mkdir -p static/uploads
chmod 755 static/uploads
```

### 2.8 测试启动

```bash
# 测试启动（前台运行）
uvicorn main:app --host 0.0.0.0 --port 8000
```

**启动成功标志：**
```
INFO:     Started server process [xxxxx]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000
```

按 `Ctrl+C` 停止测试。

---

## 步骤 3: 配置 Systemd 服务

### 3.1 创建服务文件

```bash
sudo vim /etc/systemd/system/tgapp.service
```

### 3.2 写入以下内容

```ini
[Unit]
Description=AI Tweet Generator Service
After=network.target

[Service]
Type=simple
User=tgapp
Group=tgapp
WorkingDirectory=/home/tgapp/tgproject/backend
Environment="PATH=/home/tgapp/tgproject/backend/.venv/bin"
ExecStart=/home/tgapp/tgproject/backend/.venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000 --workers 2
Restart=always
RestartSec=10

# 日志配置
StandardOutput=journal
StandardError=journal
SyslogIdentifier=tgapp

[Install]
WantedBy=multi-user.target
```

> **配置说明：**
> - `User=tgapp`: 运行用户（根据实际情况修改）
> - `WorkingDirectory`: 项目路径（根据实际情况修改）
> - `--workers 2`: 工作进程数（根据 CPU 核心数调整）
> - `--host 127.0.0.1`: 仅监听本地（通过 Nginx 反向代理）

### 3.3 重载 Systemd 配置

```bash
sudo systemctl daemon-reload
```

### 3.4 启动服务

```bash
sudo systemctl start tgapp
```

### 3.5 设置开机自启

```bash
sudo systemctl enable tgapp
```

### 3.6 检查服务状态

```bash
sudo systemctl status tgapp
```

**正常运行输出：**
```
● tgapp.service - AI Tweet Generator Service
   Loaded: loaded (/etc/systemd/system/tgapp.service; enabled)
   Active: active (running) since ...
```

### 3.7 查看服务日志

```bash
# 实时查看日志
sudo journalctl -u tgapp -f

# 查看最近 100 行日志
sudo journalctl -u tgapp -n 100
```

---

## 步骤 4: 配置 Nginx 反向代理

### 4.1 创建 Nginx 配置文件

```bash
sudo vim /etc/nginx/sites-available/tgapp
```

**如果是 CentOS/RHEL:**
```bash
sudo vim /etc/nginx/conf.d/tgapp.conf
```

### 4.2 写入以下内容

```nginx
server {
    listen 80;
    server_name 192.168.111.158;

    # 客户端最大上传大小
    client_max_body_size 10M;

    # 日志配置
    access_log /var/log/nginx/tgapp_access.log;
    error_log /var/log/nginx/tgapp_error.log;

    # 代理到后端服务
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # 超时配置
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
```

### 4.3 启用配置（Ubuntu/Debian）

```bash
sudo ln -s /etc/nginx/sites-available/tgapp /etc/nginx/sites-enabled/
```

### 4.4 测试 Nginx 配置

```bash
sudo nginx -t
```

**预期输出：**
```
nginx: configuration file /etc/nginx/nginx.conf test is successful
```

### 4.5 重启 Nginx

```bash
sudo systemctl restart nginx
```

### 4.6 设置 Nginx 开机自启

```bash
sudo systemctl enable nginx
```

---

## 步骤 5: 验证部署

### 5.1 检查服务状态

```bash
# 检查后端服务
sudo systemctl status tgapp

# 检查 Nginx
sudo systemctl status nginx

# 检查端口监听
sudo netstat -tlnp | grep -E ':(80|8000)'
```

### 5.2 健康检查

```bash
# 本地测试
curl http://127.0.0.1:8000/health

# 通过 Nginx 测试
curl http://192.168.111.158/health
```

**预期响应：**
```json
{"status":"ok"}
```

### 5.3 测试 API

```bash
# 测试文本生成
curl -X POST "http://192.168.111.158/api/generate" \
  -F "prompt=测试推文生成" \
  -F "model=claude"
```

**预期响应：**
```json
{
  "xiaohongshu": "小红书风格推文...",
  "douyin": "抖音风格推文...",
  "moments": "朋友圈风格推文...",
  "image_url": null
}
```

### 5.4 测试图片上传

```bash
# 准备测试图片
curl -X POST "http://192.168.111.158/api/generate" \
  -F "prompt=描述这张图片" \
  -F "model=claude" \
  -F "image=@/path/to/test.jpg"
```

### 5.5 浏览器访问

打开浏览器访问：
```
http://192.168.111.158
```

应该能看到 Web 界面，可以：
1. 选择 AI 模型（Claude / 千问 / 元宝 / 豆包）
2. 上传图片（可选）
3. 输入描述内容
4. 生成推文

---

## 步骤 6: 配置微信小程序

### 6.1 修改小程序配置

编辑 `miniprogram/app.js`：

```javascript
App({
  globalData: {
    apiBase: "http://192.168.111.158",  // 生产环境地址
  },
});
```

### 6.2 配置服务器域名（正式发布需要）

如果要正式发布小程序，需要：

1. 准备域名和 HTTPS 证书
2. 在微信公众平台配置服务器域名
3. 修改 Nginx 配置支持 HTTPS

**HTTPS 配置示例（可选）：**

```bash
# 安装 Certbot
sudo apt install -y certbot python3-certbot-nginx

# 申请证书（需要域名）
sudo certbot --nginx -d your-domain.com

# 自动续期
sudo certbot renew --dry-run
```

### 6.3 小程序开发者工具配置

1. 打开微信开发者工具
2. 导入项目：`miniprogram` 目录
3. 开发阶段勾选「不校验合法域名」
4. 编译运行

---

## 常见问题排查

### Q1: 服务无法启动

**检查步骤：**
```bash
# 查看详细日志
sudo journalctl -u tgapp -n 50

# 检查端口占用
sudo netstat -tlnp | grep 8000

# 检查 Python 环境
/home/tgapp/tgproject/backend/.venv/bin/python --version

# 手动启动测试
cd /home/tgapp/tgproject/backend
source .venv/bin/activate
uvicorn main:app --host 127.0.0.1 --port 8000
```

### Q2: API 调用失败

**检查步骤：**
```bash
# 检查环境变量
cat /home/tgapp/tgproject/backend/.env

# 测试 API Key 是否有效
# 查看日志中的错误信息
sudo journalctl -u tgapp -f
```

### Q3: Nginx 502 错误

**原因：** 后端服务未启动或无法连接

**解决：**
```bash
# 检查后端服务
sudo systemctl status tgapp

# 重启后端服务
sudo systemctl restart tgapp

# 检查 Nginx 配置
sudo nginx -t

# 重启 Nginx
sudo systemctl restart nginx
```

### Q4: 图片上传失败

**检查步骤：**
```bash
# 检查上传目录权限
ls -la /home/tgapp/tgproject/backend/static/uploads

# 修复权限
sudo chown -R tgapp:tgapp /home/tgapp/tgproject/backend/static
sudo chmod -R 755 /home/tgapp/tgproject/backend/static
```

### Q5: 防火墙阻止访问

**检查步骤：**
```bash
# 检查防火墙状态
sudo ufw status

# 允许 80 端口
sudo ufw allow 80/tcp

# 或者临时关闭防火墙测试
sudo ufw disable
```

### Q6: 内存不足

**检查内存：**
```bash
free -h
```

**优化方案：**
```bash
# 减少 worker 数量
# 编辑 /etc/systemd/system/tgapp.service
# 将 --workers 2 改为 --workers 1

sudo systemctl daemon-reload
sudo systemctl restart tgapp
```

---

## 日常运维

### 服务管理

```bash
# 启动服务
sudo systemctl start tgapp

# 停止服务
sudo systemctl stop tgapp

# 重启服务
sudo systemctl restart tgapp

# 查看状态
sudo systemctl status tgapp

# 查看日志
sudo journalctl -u tgapp -f
```

### 更新代码

```bash
# 切换到项目目录
cd ~/tgproject

# 拉取最新代码
git pull

# 激活虚拟环境
cd backend
source .venv/bin/activate

# 更新依赖
pip install -r requirements.txt

# 重启服务
sudo systemctl restart tgapp
```

### 备份配置

```bash
# 备份环境变量
cp ~/tgproject/backend/.env ~/tgproject/backend/.env.backup

# 备份 Nginx 配置
sudo cp /etc/nginx/sites-available/tgapp /etc/nginx/sites-available/tgapp.backup

# 备份 Systemd 配置
sudo cp /etc/systemd/system/tgapp.service /etc/systemd/system/tgapp.service.backup
```

### 监控日志

```bash
# 实时查看应用日志
sudo journalctl -u tgapp -f

# 查看 Nginx 访问日志
sudo tail -f /var/log/nginx/tgapp_access.log

# 查看 Nginx 错误日志
sudo tail -f /var/log/nginx/tgapp_error.log

# 查看系统资源
htop
```

### 性能优化

**增加 Worker 数量：**
```bash
# 编辑服务文件
sudo vim /etc/systemd/system/tgapp.service

# 修改 --workers 参数（建议 CPU 核心数 * 2）
ExecStart=.../uvicorn main:app --host 127.0.0.1 --port 8000 --workers 4

# 重载并重启
sudo systemctl daemon-reload
sudo systemctl restart tgapp
```

**使用 Gunicorn（可选）：**
```bash
# 安装 Gunicorn
source ~/tgproject/backend/.venv/bin/activate
pip install gunicorn

# 修改服务文件
ExecStart=/home/tgapp/tgproject/backend/.venv/bin/gunicorn main:app \
  -w 4 \
  -k uvicorn.workers.UvicornWorker \
  --bind 127.0.0.1:8000

sudo systemctl daemon-reload
sudo systemctl restart tgapp
```

---

## 安全建议

### 1. 限制跨域访问

编辑 `.env`：
```env
ALLOWED_ORIGINS=http://192.168.111.158
```

### 2. 配置 HTTPS（推荐）

如果有域名，强烈建议配置 HTTPS：
```bash
sudo certbot --nginx -d your-domain.com
```

### 3. 定期更新系统

```bash
sudo apt update && sudo apt upgrade -y
```

### 4. 配置日志轮转

创建 `/etc/logrotate.d/tgapp`：
```
/var/log/nginx/tgapp_*.log {
    daily
    rotate 14
    compress
    delaycompress
    notifempty
    create 0640 www-data adm
    sharedscripts
    postrotate
        systemctl reload nginx > /dev/null
    endscript
}
```

### 5. 监控磁盘空间

```bash
# 检查磁盘使用
df -h

# 清理上传的图片（定期执行）
find ~/tgproject/backend/static/uploads -type f -mtime +30 -delete
```

---

## 快速命令参考

```bash
# 查看服务状态
sudo systemctl status tgapp nginx

# 重启所有服务
sudo systemctl restart tgapp nginx

# 查看实时日志
sudo journalctl -u tgapp -f

# 测试健康检查
curl http://192.168.111.158/health

# 测试 API
curl -X POST http://192.168.111.158/api/generate \
  -F "prompt=测试" -F "model=claude"

# 查看端口监听
sudo netstat -tlnp | grep -E ':(80|8000)'

# 查看系统资源
htop
free -h
df -h
```

---

## 技术支持

部署过程中遇到问题，请按以下顺序排查：

1. 检查服务状态：`sudo systemctl status tgapp`
2. 查看日志：`sudo journalctl -u tgapp -n 100`
3. 检查网络：`curl http://127.0.0.1:8000/health`
4. 检查配置：`cat ~/tgproject/backend/.env`
5. 检查权限：`ls -la ~/tgproject/backend/`

---

**部署完成！** 🎉

访问地址：http://192.168.111.158
