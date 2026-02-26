# AI 推文生成工具 - Linux 生产环境部署文档（最终版）

> **服务器信息**
> - IP: 192.168.111.158
> - 系统: CentOS 7
> - Python 环境: Conda (Miniconda3)
> - 更新日期: 2026-02-26

---

## 📋 部署流程概览

```
1. 系统准备 → 2. 安装 Conda → 3. 部署后端 → 4. 配置服务 → 5. 配置 Nginx → 6. 验证测试
```

---

## 第一步：系统准备

### 1.1 连接服务器

```bash
ssh root@192.168.111.158
```

### 1.2 创建部署用户

```bash
# 创建用户
useradd -m -s /bin/bash tgapp

# 设置密码
passwd tgapp

# 添加 sudo 权限
echo "tgapp ALL=(ALL) NOPASSWD: ALL" >> /etc/sudoers
```

### 1.3 安装系统依赖

```bash
# 安装 EPEL 仓库
yum install -y epel-release

# 禁用有问题的 epel-source 仓库
sed -i 's/enabled=1/enabled=0/g' /etc/yum.repos.d/epel-source.repo

# 创建 nginx 官方源
cat > /etc/yum.repos.d/nginx.repo <<EOF
[nginx-stable]
name=nginx stable repo
baseurl=http://nginx.org/packages/centos/7/x86_64/
gpgcheck=1
enabled=1
gpgkey=https://nginx.org/keys/nginx_signing.key
module_hotfixes=true
EOF

# 安装依赖
yum clean all
yum install -y nginx git curl wget vim net-tools

# 启动 nginx
systemctl start nginx
systemctl enable nginx
```

### 1.4 配置防火墙

```bash
# 检查防火墙状态
systemctl status firewalld

# 开放端口
firewall-cmd --permanent --add-service=http
firewall-cmd --permanent --add-service=https
firewall-cmd --permanent --add-port=8000/tcp
firewall-cmd --reload

# 查看已开放端口
firewall-cmd --list-all
```

### 1.5 上传代码

```bash
# 切换到部署用户
su - tgapp

# 方式1：使用 Git
cd ~
git clone <你的仓库地址> tgproject

# 方式2：从本地上传（在本地执行）
# scp -r E:/yzh/workspace/code/ai/tgproject/tgproject tgapp@192.168.111.158:~/
```

---

## 第二步：安装 Conda

### 2.1 下载 Miniconda

```bash
# 确保是 tgapp 用户
whoami  # 应该显示 tgapp

cd ~

# 下载 Miniconda（使用清华镜像）
wget https://mirrors.tuna.tsinghua.edu.cn/anaconda/miniconda/Miniconda3-py310_24.1.2-0-Linux-x86_64.sh

# 或者使用官方源
# wget https://repo.anaconda.com/miniconda/Miniconda3-py310_24.1.2-0-Linux-x86_64.sh
```

### 2.2 安装 Miniconda

```bash
# 添加执行权限
chmod +x Miniconda3-py310_24.1.2-0-Linux-x86_64.sh

# 运行安装（自动回答 yes）
bash Miniconda3-py310_24.1.2-0-Linux-x86_64.sh -b -p $HOME/miniconda3

# 初始化 conda
$HOME/miniconda3/bin/conda init bash

# 重新加载配置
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

### 2.3 配置 Conda（可选）

```bash
# 配置清华镜像源
conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/main/
conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/free/
conda config --set show_channel_urls yes

# 关闭自动激活 base 环境
conda config --set auto_activate_base false

# 重新加载
source ~/.bashrc
```

---

## 第三步：部署后端服务

### 3.1 创建 Conda 环境

```bash
# 进入项目目录
cd ~/tgproject/backend

# 创建环境
conda create -n tgapp python=3.10 -y

# 激活环境
conda activate tgapp
```

### 3.2 安装依赖

```bash
# 确保环境已激活（命令行前有 (tgapp) 标识）
pip install -r requirements.txt

# 如果速度慢，使用清华镜像
# pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### 3.3 配置环境变量

```bash
# 复制配置模板
cp .env.example .env

# 编辑配置
vim .env
```

**配置内容（至少填一个 API Key）：**
```env
# Claude API Key
ANTHROPIC_API_KEY=sk-ant-xxxxxxxxxxxxx

# 千问 API Key（可选）
QIANWEN_API_KEY=

# 元宝/混元 API Key（可选）
YUANBAO_API_KEY=

# 豆包 API Key（可选）
DOUBAO_API_KEY=
DOUBAO_MODEL_ID=

# 跨域配置
ALLOWED_ORIGINS=*
```

### 3.4 创建必要目录

```bash
mkdir -p static/uploads
chmod 755 static/uploads
```

### 3.5 测试启动

```bash
# 确保在 backend 目录且环境已激活
conda activate tgapp
uvicorn main:app --host 0.0.0.0 --port 8000
```

**看到以下输出说明成功：**
```
INFO:     Started server process [xxxxx]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000
```

**在另一个终端测试：**
```bash
curl http://127.0.0.1:8000/health
# 应该返回: {"status":"ok"}
```

按 `Ctrl+C` 停止测试。

### 3.6 记录 Conda 环境路径

```bash
# 查看环境路径
conda env list
```

**输出示例：**
```
base                     /home/tgapp/miniconda3
tgapp                 *  /home/tgapp/miniconda3/envs/tgapp
```

记住路径：`/home/tgapp/miniconda3/envs/tgapp`

---

## 第四步：配置 Systemd 服务

### 4.1 创建服务文件

```bash
# 切换到 root 用户
exit  # 退出 tgapp 用户

# 创建服务文件
vim /etc/systemd/system/tgapp.service
```

### 4.2 写入配置

```ini
[Unit]
Description=AI Tweet Generator Service
After=network.target

[Service]
Type=simple
User=tgapp
Group=tgapp
WorkingDirectory=/home/tgapp/tgproject/backend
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

**保存并退出（vim 操作）：**
- 按 `i` 进入编辑模式
- 粘贴上面的内容
- 按 `Esc` 退出编辑模式
- 输入 `:wq` 保存并退出

### 4.3 启动服务

```bash
# 重载配置
systemctl daemon-reload

# 启动服务
systemctl start tgapp

# 设置开机自启
systemctl enable tgapp

# 检查状态
systemctl status tgapp
```

**正常运行应该显示：**
```
● tgapp.service - AI Tweet Generator Service
   Loaded: loaded (/etc/systemd/system/tgapp.service; enabled)
   Active: active (running) since ...
```

### 4.4 测试后端服务

```bash
# 测试健康检查
curl http://127.0.0.1:8000/health

# 应该返回
{"status":"ok"}

# 如果失败，查看日志
journalctl -u tgapp -n 50
```

---

## 第五步：配置 Nginx 反向代理

> **重要提示：** 如果使用宝塔面板，请跳到 [5.7 宝塔面板配置方法](#57-宝塔面板配置方法)

### 5.1 备份默认配置

```bash
# 备份 nginx 默认配置
cp /etc/nginx/nginx.conf /etc/nginx/nginx.conf.backup
```

### 5.2 创建应用配置

```bash
# CentOS 7 使用 conf.d 目录
vim /etc/nginx/conf.d/tgapp.conf
```

### 5.3 写入 Nginx 配置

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

### 5.4 测试并重启 Nginx

```bash
# 测试配置
nginx -t

# 应该显示
# nginx: configuration file /etc/nginx/nginx.conf test is successful

# 重启 Nginx
systemctl restart nginx

# 检查状态
systemctl status nginx
```

---

### 5.5 宝塔面板配置方法

> **如果你使用宝塔面板安装的 Nginx，请使用此方法**

#### 5.5.1 检查是否使用宝塔面板

```bash
# 检查 nginx 进程
ps aux | grep nginx | grep master

# 如果看到类似这样的输出，说明使用的是宝塔面板：
# nginx: master process /www/server/nginx/sbin/nginx -c /www/server/nginx/conf/nginx.conf
```

#### 5.5.2 创建站点配置目录

```bash
# 创建 vhost 目录（如果不存在）
mkdir -p /www/server/panel/vhost/nginx/
```

#### 5.5.3 创建站点配置文件

```bash
# 创建站点配置文件
cat > /www/server/panel/vhost/nginx/192.168.111.158.conf <<'EOF'
server {
    listen 80;
    server_name 192.168.111.158;

    # 客户端最大上传大小
    client_max_body_size 10M;

    # 日志配置
    access_log /www/wwwlogs/192.168.111.158.log;
    error_log /www/wwwlogs/192.168.111.158.error.log;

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
}
EOF
```

#### 5.5.4 验证配置文件

```bash
# 查看创建的配置文件
cat /www/server/panel/vhost/nginx/192.168.111.158.conf

# 检查 nginx 主配置是否包含 vhost 目录
grep "include.*vhost" /www/server/nginx/conf/nginx.conf

# 应该看到类似：
# include /www/server/panel/vhost/nginx/*.conf;
```

#### 5.5.5 测试并重启 Nginx

```bash
# 测试配置
/www/server/nginx/sbin/nginx -t

# 重启 nginx
/www/server/nginx/sbin/nginx -s reload

# 或者在宝塔面板中重启 nginx
```

#### 5.5.6 宝塔面板 UI 配置（可选）

如果你更喜欢使用宝塔面板 UI：

1. 登录宝塔面板
2. 左侧菜单点击「网站」
3. 点击「添加站点」
4. 填写信息：
   - **域名**：`192.168.111.158`
   - **根目录**：随便选（不重要）
   - **PHP版本**：纯静态
5. 点击「提交」
6. 在站点列表找到 `192.168.111.158`，点击「设置」
7. 点击「反向代理」
8. 点击「添加反向代理」
9. 填写：
   - **代理名称**：tgapp
   - **目标URL**：`http://127.0.0.1:8000`
   - **发送域名**：`$host`
10. 点击「提交」
11. 在宝塔面板重启 Nginx

**注意：** 如果宝塔面板 UI 配置失败或不生效，请使用命令行方法（5.5.3）手动创建配置文件。

---

## 第六步：验证部署

### 6.1 检查所有服务

```bash
# 检查后端服务
systemctl status tgapp

# 检查 Nginx
systemctl status nginx

# 检查端口监听
netstat -tlnp | grep -E ':(80|8000)'
```

**应该看到：**
```
tcp  0  0 127.0.0.1:8000  0.0.0.0:*  LISTEN  xxxxx/python
tcp  0  0 0.0.0.0:80      0.0.0.0:*  LISTEN  xxxxx/nginx
```

### 6.2 健康检查

```bash
# 本地测试后端
curl http://127.0.0.1:8000/health

# 通过 Nginx 测试
curl http://192.168.111.158/health

# 都应该返回
{"status":"ok"}
```

### 6.3 测试 API

```bash
# 测试文本生成
curl -X POST "http://192.168.111.158/api/generate" \
  -F "prompt=测试推文生成" \
  -F "model=claude"
```

**预期返回：**
```json
{
  "xiaohongshu": "小红书风格推文...",
  "douyin": "抖音风格推文...",
  "moments": "朋友圈风格推文...",
  "image_url": null
}
```

### 6.4 浏览器访问

在浏览器中打开：
```
http://192.168.111.158
```

应该能看到 Web 界面。

---

## 常见问题排查

### 问题 1: curl 返回 404 Not Found

**症状：**
```bash
curl http://192.168.111.158/health
# 返回 nginx 的 404 页面
```

**原因 1（最常见）：宝塔面板站点配置文件不存在**

这是最常见的问题。宝塔面板的 nginx 通过 `include /www/server/panel/vhost/nginx/*.conf;` 加载站点配置，如果配置文件不存在，nginx 就找不到对应的 server 块，返回 404。

**解决：**
```bash
# 检查配置文件是否存在
find /www -name "*192.168.111.158*" -type f

# 如果没有找到，手动创建
mkdir -p /www/server/panel/vhost/nginx/

cat > /www/server/panel/vhost/nginx/192.168.111.158.conf <<'EOF'
server {
    listen 80;
    server_name 192.168.111.158;
    client_max_body_size 10M;
    access_log /www/wwwlogs/192.168.111.158.log;
    error_log /www/wwwlogs/192.168.111.158.error.log;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /static/ {
        proxy_pass http://127.0.0.1:8000/static/;
        expires 7d;
    }
}
EOF

# 重启 nginx
/www/server/nginx/sbin/nginx -s reload

# 测试
curl http://192.168.111.158/health
```

**原因 2：后端服务未运行**

```bash
# 检查后端服务
systemctl status tgapp

# 重启后端服务
systemctl restart tgapp

# 测试后端
curl http://127.0.0.1:8000/health
```

**症状：**
```bash
curl http://192.168.111.158/health
# 返回 nginx 的 404 页面
```

**原因：** 后端服务未运行或 nginx 配置未生效

**排查步骤：**
```bash
# 1. 检查后端服务
systemctl status tgapp
# 如果显示 inactive 或 failed，查看日志
journalctl -u tgapp -n 50

# 2. 检查端口 8000
netstat -tlnp | grep 8000
# 应该看到 python 进程监听 8000 端口

# 3. 直接测试后端
curl http://127.0.0.1:8000/health
# 如果这个成功，说明是 nginx 配置问题

# 4. 检查 nginx 配置
nginx -t
cat /etc/nginx/conf.d/tgapp.conf

# 5. 重启 nginx
systemctl restart nginx
```

### 问题 2: 后端服务启动失败

**查看日志：**
```bash
journalctl -u tgapp -n 100 --no-pager
```

**常见错误：**

**错误 1: ModuleNotFoundError**
```bash
# 重新安装依赖
su - tgapp
cd ~/tgproject/backend
conda activate tgapp
pip install -r requirements.txt
exit

# 重启服务
systemctl restart tgapp
```

**错误 2: API key not found**
```bash
# 检查环境变量
cat /home/tgapp/tgproject/backend/.env

# 确保至少有一个 API Key 已配置
vim /home/tgapp/tgproject/backend/.env

# 重启服务
systemctl restart tgapp
```

**错误 3: Permission denied**
```bash
# 修复权限
chown -R tgapp:tgapp /home/tgapp/tgproject
chmod -R 755 /home/tgapp/tgproject/backend/static

# 重启服务
systemctl restart tgapp
```

### 问题 3: Nginx 502 Bad Gateway

**原因：** 后端服务未运行

**解决：**
```bash
# 启动后端服务
systemctl start tgapp
systemctl status tgapp
```

### 问题 4: 防火墙阻止访问

```bash
# 检查防火墙
firewall-cmd --list-all

# 开放 80 端口
firewall-cmd --permanent --add-service=http
firewall-cmd --reload

# 或者临时关闭防火墙测试
systemctl stop firewalld
```

### 问题 5: SELinux 阻止

```bash
# 检查 SELinux 状态
getenforce

# 临时关闭 SELinux 测试
setenforce 0

# 如果关闭后正常，永久关闭（不推荐）
vim /etc/selinux/config
# 修改 SELINUX=disabled

# 或者配置 SELinux 策略（推荐）
setsebool -P httpd_can_network_connect 1
```

---

## 日常运维

### 服务管理

```bash
# 启动服务
systemctl start tgapp

# 停止服务
systemctl stop tgapp

# 重启服务
systemctl restart tgapp

# 查看状态
systemctl status tgapp

# 查看日志
journalctl -u tgapp -f
```

### 更新代码

```bash
# 1. 拉取最新代码
su - tgapp
cd ~/tgproject
git pull

# 2. 更新依赖
cd backend
conda activate tgapp
pip install -r requirements.txt --upgrade

# 3. 重启服务
exit
systemctl restart tgapp

# 4. 验证
curl http://192.168.111.158/health
```

### 查看日志

```bash
# 应用日志
journalctl -u tgapp -f

# Nginx 访问日志
tail -f /var/log/nginx/tgapp_access.log

# Nginx 错误日志
tail -f /var/log/nginx/tgapp_error.log

# 查看最近 100 行
journalctl -u tgapp -n 100
```

### 备份配置

```bash
# 备份环境变量
cp /home/tgapp/tgproject/backend/.env /home/tgapp/tgproject/backend/.env.backup.$(date +%Y%m%d)

# 导出 conda 环境
su - tgapp
conda activate tgapp
conda env export > /home/tgapp/tgproject/backend/environment.yml

# 备份 Nginx 配置
cp /etc/nginx/conf.d/tgapp.conf /etc/nginx/conf.d/tgapp.conf.backup.$(date +%Y%m%d)

# 备份 Systemd 配置
cp /etc/systemd/system/tgapp.service /etc/systemd/system/tgapp.service.backup.$(date +%Y%m%d)
```

### 监控资源

```bash
# 查看系统资源
top
htop  # 需要安装: yum install -y htop

# 查看内存
free -h

# 查看磁盘
df -h

# 查看进程
ps aux | grep uvicorn
```

---

## 快速命令参考

```bash
# === 服务管理 ===
systemctl status tgapp nginx          # 查看服务状态
systemctl restart tgapp nginx         # 重启服务
journalctl -u tgapp -f                # 查看实时日志

# === 测试命令 ===
curl http://127.0.0.1:8000/health     # 测试后端
curl http://192.168.111.158/health    # 测试 Nginx
netstat -tlnp | grep -E ':(80|8000)'  # 查看端口

# === 日志查看 ===
journalctl -u tgapp -n 100            # 查看应用日志
tail -f /var/log/nginx/tgapp_error.log  # 查看 Nginx 错误日志

# === Conda 环境 ===
su - tgapp                            # 切换用户
conda activate tgapp                  # 激活环境
conda env list                        # 查看环境列表
```

---

## 微信小程序配置

### 修改小程序配置

编辑 `miniprogram/app.js`：

```javascript
App({
  globalData: {
    apiBase: "http://192.168.111.158",
  },
});
```

### 开发者工具配置

1. 打开微信开发者工具
2. 导入项目：`miniprogram` 目录
3. 勾选「不校验合法域名」
4. 编译运行
我要
---

## 性能优化

### 增加 Worker 数量

```bash
# 编辑服务文件
vim /etc/systemd/system/tgapp.service

# 修改 --workers 参数（建议 CPU 核心数 * 2）
ExecStart=.../uvicorn main:app --host 127.0.0.1 --port 8000 --workers 4

# 重载并重启
systemctl daemon-reload
systemctl restart tgapp
```

### 使用 Gunicorn

```bash
# 安装 Gunicorn
su - tgapp
conda activate tgapp
pip install gunicorn
exit

# 修改服务文件
vim /etc/systemd/system/tgapp.service

# 修改 ExecStart
ExecStart=/home/tgapp/miniconda3/envs/tgapp/bin/gunicorn main:app \
  -w 4 \
  -k uvicorn.workers.UvicornWorker \
  --bind 127.0.0.1:8000

# 重启
systemctl daemon-reload
systemctl restart tgapp
```

---

## 安全建议

### 1. 限制跨域访问

```bash
vim /home/tgapp/tgproject/backend/.env
# 修改
ALLOWED_ORIGINS=http://192.168.111.158

systemctl restart tgapp
```

### 2. 配置 HTTPS（可选）

如果有域名：
```bash
yum install -y certbot python2-certbot-nginx
certbot --nginx -d your-domain.com
```

### 3. 定期更新

```bash
# 更新系统
yum update -y

# 更新 conda
su - tgapp
conda update -n base conda
conda activate tgapp
conda update --all
```

### 4. 配置日志轮转

```bash
cat > /etc/logrotate.d/tgapp <<EOF
/var/log/nginx/tgapp_*.log {
    daily
    rotate 14
    compress
    delaycompress
    notifempty
    create 0640 nginx nginx
    sharedscripts
    postrotate
        systemctl reload nginx > /dev/null
    endscript
}
EOF
```

---

## 部署检查清单

- [ ] 系统依赖已安装（nginx, git, curl 等）
- [ ] 防火墙已配置（80, 8000 端口开放）
- [ ] Conda 已安装并配置
- [ ] Python 环境已创建（tgapp）
- [ ] 项目依赖已安装
- [ ] 环境变量已配置（.env 文件）
- [ ] 静态文件目录已创建
- [ ] Systemd 服务已配置并启动
- [ ] Nginx 已配置反向代理
- [ ] 健康检查通过（/health 返回 ok）
- [ ] API 测试通过
- [ ] Web 界面可访问
- [ ] 服务已设置开机自启

---

**部署完成！** 🎉

**访问地址：** http://192.168.111.158

**支持的 AI 模型：**
- Claude (Anthropic)
- 千问 (阿里云)
- 元宝/混元 (腾讯)
- 豆包 (字节跳动)

如有问题，请按照「常见问题排查」章节逐步检查。
