# AI 推文生成工具 - Linux 生产环境部署文档（Conda 版）

> 服务器 IP: 192.168.111.158
> 系统: Linux (Ubuntu/Debian/CentOS)
> Python 环境管理: Conda
> 更新日期: 2026-02-26

---

## 📋 目录

- [系统要求](#系统要求)
- [部署前准备](#部署前准备)
- [步骤 1: 安装 Conda](#步骤-1-安装-conda)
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
- Conda: Miniconda 或 Anaconda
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
# 切换到部署用户
su - tgapp
cd ~

# 克隆代码
git clone <你的仓库地址> tgproject
cd tgproject
```

**方式二：使用 SCP 上传**
```bash
# 在本地执行
scp -r E:/yzh/workspace/code/ai/tgproject/tgproject tgapp@192.168.111.158:~/
```

---

## 步骤 1: 安装 Conda

### 1.1 下载 Miniconda

```bash
# 切换到部署用户
su - tgapp
cd ~

# 下载 Miniconda（Python 3.10 版本）
wget https://repo.anaconda.com/miniconda/Miniconda3-py310_24.1.2-0-Linux-x86_64.sh

# 或者使用清华镜像（国内更快）
wget https://mirrors.tuna.tsinghua.edu.cn/anaconda/miniconda/Miniconda3-py310_24.1.2-0-Linux-x86_64.sh
```

### 1.2 安装 Miniconda

```bash
# 添加执行权限
chmod +x Miniconda3-py310_24.1.2-0-Linux-x86_64.sh

# 运行安装脚本
bash Miniconda3-py310_24.1.2-0-Linux-x86_64.sh
```

**安装过程中的选项：**
- 阅读许可协议后输入 `yes`
- 安装路径默认 `/home/tgapp/miniconda3`，直接回车
- 是否初始化 conda？输入 `yes`

### 1.3 激活 Conda

```bash
# 重新加载 shell 配置
source ~/.bashrc

# 验证安装
conda --version
python --version
```

**预期输出：**
```
conda 24.1.2
Python 3.10.x
```

### 1.4 配置 Conda（可选但推荐）

```bash
# 配置清华镜像源（国内加速）
conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/main/
conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/free/
conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/cloud/conda-forge/
conda config --set show_channel_urls yes

# 关闭自动激活 base 环境（推荐）
conda config --set auto_activate_base false
```

### 1.5 安装系统依赖

**Ubuntu/Debian:**
```bash
sudo apt update
sudo apt install -y nginx git curl wget vim
```

**CentOS/RHEL 7:**
```bash
# 先安装 EPEL 仓库（nginx 需要）
sudo yum install -y epel-release

# 更新系统
sudo yum update -y

# 安装依赖
sudo yum install -y nginx git curl wget vim
```

**CentOS/RHEL 8+:**
```bash
sudo yum update -y
sudo yum install -y nginx git curl wget vim
```

### 1.6 配置防火墙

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

### 2.2 创建 Conda 环境

```bash
# 创建名为 tgapp 的 Python 3.10 环境
conda create -n tgapp python=3.10 -y
```

### 2.3 激活 Conda 环境

```bash
conda activate tgapp
```

> 激活成功后，命令行前会显示 `(tgapp)` 标识

### 2.4 安装项目依赖

```bash
# 使用 pip 安装依赖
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

**可选：使用 conda 安装部分依赖（更快）**
```bash
# 先用 conda 安装常用包
conda install -y fastapi uvicorn pillow httpx

# 再用 pip 安装其他包
pip install anthropic openai python-multipart python-dotenv
```

### 2.5 配置环境变量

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

### 2.6 创建静态文件目录

```bash
mkdir -p static/uploads
chmod 755 static/uploads
```

### 2.7 测试启动

```bash
# 确保 conda 环境已激活
conda activate tgapp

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

### 2.8 获取 Conda 环境路径

```bash
# 查看 conda 环境路径（后面配置服务需要）
conda env list
```
/home/miniconda3/envs/tgapp
**输出示例：**
```
# conda environments:
#
base                     /home/tgapp/miniconda3
tgapp                 *  /home/tgapp/miniconda3/envs/tgapp
```

记住 `tgapp` 环境的完整路径：`/home/tgapp/miniconda3/envs/tgapp`

---

## 步骤 3: 配置 Systemd 服务

### 3.1 创建服务文件

```bash
sudo vim /etc/systemd/system/tgapp.service
```

### 3.2 写入以下内容

```ini
[Unit]
Description=AI Tweet Generator Service (Conda)
After=network.target

[Service]
Type=simple
User=tgapp
Group=tgapp
WorkingDirectory=/home/tgapp/tgproject/backend

# 重要：使用 conda 环境的 Python 和 uvicorn
Environment="PATH=/home/tgapp/miniconda3/envs/tgapp/bin:/usr/local/bin:/usr/bin:/bin"
ExecStart=/home/tgapp/miniconda3/envs/tgapp/bin/uvicorn main:app --host 127.0.0.1 --port 8000 --workers 2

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
> - `Environment="PATH=..."`: 将 conda 环境的 bin 目录加入 PATH
> - `ExecStart`: 使用 conda 环境中的 uvicorn（完整路径）
> - `--workers 2`: 工作进程数（根据 CPU 核心数调整）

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
● tgapp.service - AI Tweet Generator Service (Conda)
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

# 检查 conda 环境
/home/tgapp/miniconda3/envs/tgapp/bin/python --version

# 手动启动测试
su - tgapp
cd ~/tgproject/backend
conda activate tgapp
uvicorn main:app --host 127.0.0.1 --port 8000
```

### Q2: conda 命令找不到

**原因：** systemd 服务中 conda 未正确初始化

**解决：** 使用完整路径，不依赖 conda activate

服务文件已经使用了完整路径，无需 conda activate。

### Q3: API 调用失败

**检查步骤：**
```bash
# 检查环境变量
cat ~/tgproject/backend/.env

# 测试 API Key 是否有效
# 查看日志中的错误信息
sudo journalctl -u tgapp -f
```

### Q4: Nginx 502 错误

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

### Q5: 图片上传失败

**检查步骤：**
```bash
# 检查上传目录权限
ls -la ~/tgproject/backend/static/uploads

# 修复权限
sudo chown -R tgapp:tgapp ~/tgproject/backend/static
sudo chmod -R 755 ~/tgproject/backend/static
```

### Q6: conda 环境包冲突

**解决：**
```bash
# 删除旧环境
conda deactivate
conda env remove -n tgapp

# 重新创建环境
conda create -n tgapp python=3.10 -y
conda activate tgapp
pip install -r requirements.txt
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

# 激活 conda 环境
cd backend
conda activate tgapp

# 更新依赖
pip install -r requirements.txt --upgrade

# 重启服务
sudo systemctl restart tgapp
```

### Conda 环境管理

```bash
# 列出所有环境
conda env list

# 激活环境
conda activate tgapp

# 退出环境
conda deactivate

# 查看环境中的包
conda list

# 更新包
conda update --all
pip list --outdated
```

### 备份配置

```bash
# 备份环境变量
cp ~/tgproject/backend/.env ~/tgproject/backend/.env.backup

# 导出 conda 环境
conda env export > ~/tgproject/backend/environment.yml

# 备份 Nginx 配置
sudo cp /etc/nginx/sites-available/tgapp /etc/nginx/sites-available/tgapp.backup

# 备份 Systemd 配置
sudo cp /etc/systemd/system/tgapp.service /etc/systemd/system/tgapp.service.backup
```

### 恢复环境

```bash
# 从 environment.yml 恢复环境
conda env create -f environment.yml

# 或者手动创建并安装
conda create -n tgapp python=3.10 -y
conda activate tgapp
pip install -r requirements.txt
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
free -h
df -h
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
# 激活环境并安装 Gunicorn
conda activate tgapp
pip install gunicorn

# 修改服务文件
ExecStart=/home/tgapp/miniconda3/envs/tgapp/bin/gunicorn main:app \
  -w 4 \
  -k uvicorn.workers.UvicornWorker \
  --bind 127.0.0.1:8000

sudo systemctl daemon-reload
sudo systemctl restart tgapp
```

---

## Conda 特有优势

### 1. 环境隔离更彻底

```bash
# 可以轻松创建多个版本的环境
conda create -n tgapp-test python=3.11 -y
conda create -n tgapp-prod python=3.10 -y
```

### 2. 包管理更方便

```bash
# conda 可以安装非 Python 包
conda install -y nodejs npm

# 查看包依赖
conda list --show-channel-urls
```

### 3. 快速回滚

```bash
# 克隆环境
conda create -n tgapp-backup --clone tgapp

# 如果出问题，切换回备份环境
# 修改 systemd 服务文件中的环境路径即可
```

### 4. 跨平台一致性

```bash
# 导出环境（包含所有依赖）
conda env export > environment.yml

# 在其他机器上恢复
conda env create -f environment.yml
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

### 3. 定期更新系统和包

```bash
# 更新系统
sudo apt update && sudo apt upgrade -y

# 更新 conda
conda update -n base conda

# 更新环境中的包
conda activate tgapp
conda update --all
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

# 清理 conda 缓存
conda clean --all -y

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

# 激活 conda 环境
conda activate tgapp

# 测试健康检查
curl http://192.168.111.158/health

# 测试 API
curl -X POST http://192.168.111.158/api/generate \
  -F "prompt=测试" -F "model=claude"

# 查看端口监听
sudo netstat -tlnp | grep -E ':(80|8000)'

# 查看 conda 环境
conda env list
conda list

# 查看系统资源
htop
free -h
df -h
```

---

## Conda vs Venv 对比

| 特性 | Conda | Venv |
|------|-------|------|
| 安装复杂度 | 需要额外安装 Miniconda | Python 自带 |
| 环境隔离 | 完全隔离（包括系统库） | 仅隔离 Python 包 |
| 包管理 | conda + pip | 仅 pip |
| 跨平台 | 优秀 | 一般 |
| 磁盘占用 | 较大（~500MB） | 较小（~50MB） |
| 性能 | 略慢 | 较快 |
| 适用场景 | 复杂依赖、科学计算 | 简单 Web 应用 |

---

## 技术支持

部署过程中遇到问题，请按以下顺序排查：

1. 检查服务状态：`sudo systemctl status tgapp`
2. 查看日志：`sudo journalctl -u tgapp -n 100`
3. 检查网络：`curl http://127.0.0.1:8000/health`
4. 检查配置：`cat ~/tgproject/backend/.env`
5. 检查 conda 环境：`conda env list`
6. 检查权限：`ls -la ~/tgproject/backend/`

---

**部署完成！** 🎉

访问地址：http://192.168.111.158

Conda 环境：`tgapp` (Python 3.10)
