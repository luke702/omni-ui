# omniUI - 一站式 UI 自动化测试平台

**录制即用例，执行即回归**

omniUI 是一款现代化的 UI 自动化测试平台，支持 **Web 自动化** 和 **Qt 桌面应用自动化**，提供可视化录制、智能断言、批量执行与报告导出等完整功能。

---

## 系统功能

### 1. 登录界面

![登录界面](images/1.png)

简洁现代的登录界面，支持邮箱密码登录和账号注册。

### 2. 项目管理

![项目管理](images/2.png)

支持 Web 自动化和 Qt 自动化两种项目类型，可配置应用路径和 AI API 地址。

### 3. 用例列表

![用例列表](images/3.png)

管理测试用例，支持传统执行、AI 执行、批量执行，查看执行历史和编辑用例。

### 4. 步骤录制

![步骤录制](images/4.png)

可视化录制操作步骤，自动捕获点击、输入等动作，支持添加断言和 AI 智能断言。

### 5. 执行记录

![执行记录](images/5.png)

执行记录随时回溯

### 6. 执行回放

![执行回放](images/6.png)

执行过程全程录像，支持回放查看每一步操作，方便问题定位和演示。


### 7. 执行日志

![执行日志](images/7.png)

详细的执行日志，记录每个步骤的时间戳、操作内容和状态，便于调试和分析。

---

## 核心功能

### 双平台支持

| 平台 | 技术栈 | 特点 |
|------|--------|------|
| **Web 自动化** | Playwright + 浏览器扩展录制 | 跨浏览器支持，云端执行 |
| **Qt 自动化** | pywinauto + Win32 API | 原生 Windows 控件操作 |

### 双执行模式

| 模式 | 说明 |
|------|------|
| **传统执行** | 按预设步骤顺序执行，断言基于选择器匹配 |
| **AI 执行** | 每步执行后由 AI 智能评估结果，支持自然语言断言 |

### AI 断言能力

支持自然语言描述断言，并通过 `@` 引用外部资源：

- `@api(url)` - 请求 API 接口获取数据
- `@txt(url)` - 读取文本文件内容
- `@markdown(url)` - 读取 Markdown 文档
- `@docs(url)` - 读取文档内容
- `@pdf(url)` - 读取 PDF 文件内容

示例：`检查接口@api(https://api.example.com/status)返回状态码为200`

---

## 架构概览

```
                    ┌─────────────┐
                    │  frontend   │  (Nginx, 端口 80)
                    │  Vue3+Vite  │
                    └──────┬──────┘
                           │ /api/*, /static/* 代理
                           ▼
                    ┌─────────────┐
                    │   backend   │  (Flask+Gunicorn, 端口 5001)
                    │  REST API   │
                    └──────┬──────┘
                           │
         ┌─────────────────┼─────────────────┐
         ▼                 ▼                 ▼
   ┌──────────┐     ┌──────────┐     ┌──────────┐
   │    db    │     │  redis   │     │  worker  │
   │PostgreSQL│     │  Redis   │     │  Celery  │
   │+pgvector │     │  队列/缓存 │     │Playwright│
   └──────────┘     └──────────┘     └──────────┘
```

- **frontend**：Vue3 + Vite 前端，Nginx 反向代理
- **backend**：Flask REST API，执行调度，截图/录像存储
- **worker**：Celery 异步执行 Web 用例（Playwright）
- **db**：PostgreSQL 15 + pgvector 向量扩展
- **redis**：Celery 消息队列与缓存

---

## 快速开始

### Docker 一键部署（推荐）

```bash
# 1. 配置环境变量
cp .env.example .env
# 编辑 .env，设置 SECRET_KEY、JWT_SECRET_KEY、DEEPSEEK_API_KEY

# 2. 启动服务
docker compose up -d --build

# 3. 访问系统
# 浏览器打开 http://localhost
```

### 本地开发

**后端**：
```bash
cd backend
python -m venv venv && venv\\Scripts\\activate  # Windows
pip install -r requirements.txt
# Playwright 浏览器二选一：
#   playwright install chromium   # 在线安装（仅首次或升级后）
#   python scripts/install_chromium_from_zip.py [chromium-win64.zip]  # 使用项目内或指定 zip 离线安装
# 执行录屏需要 ffmpeg（可选）。二选一：在线安装 / 下载到项目后离线安装
#   playwright install ffmpeg   # 在线安装
#   python scripts/download_ffmpeg.py   # 下载 ffmpeg-win64.zip 到 backend/tools，便于离线
#   python scripts/install_ffmpeg_from_zip.py [ffmpeg-win64.zip]  # 使用项目内 zip 安装
flask db upgrade
python wsgi.py
```

**前端**：
```bash
cd frontend
npm install
npm run dev
```

**Qt Runner**（Windows）：
```bash
cd backend
python scripts/qt_runner.py
```

---

## 环境变量

| 变量 | 说明 | 必填 |
|------|------|------|
| SECRET_KEY | 应用密钥 | ✓ |
| JWT_SECRET_KEY | JWT 签名密钥 | ✓ |
| DEEPSEEK_API_KEY | AI 执行/断言 API Key | AI功能必填 |
| OPENAI_BASE_URL | AI API 地址 | 默认 DeepSeek |
| DATABASE_URL | PostgreSQL 连接串 | Docker 自动配置 |
| REDIS_URL | Redis 连接串 | Docker 自动配置 |

---

## 项目结构

```
├── backend/                 # Flask 后端
│   ├── app/                 # 应用核心
│   │   ├── api/             # REST API 接口
│   │   ├── models/          # 数据模型
│   │   └── services/        # 业务服务
│   ├── scripts/             # 脚本工具
│   │   ├── qt_runner.py     # Qt 执行器
│   │   └── pywinauto_recorder.py  # Qt 录制器
│   └── static/              # 静态文件（截图/录像）
├── frontend/                # Vue3 前端
│   └── src/views/           # 页面组件
│       ├── qt/              # Qt 自动化页面
│       └── ...              # Web 自动化页面
├── recorder_extension/      # 浏览器录制扩展
└── images/                  # 系统截图
```

---

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端 | Vue 3 + Vite + Element Plus |
| 后端 | Flask + SQLAlchemy + Flask-JWT-Extended |
| 数据库 | PostgreSQL 15 + pgvector |
| 消息队列 | Redis + Celery |
| Web 自动化 | Playwright |
| Qt 自动化 | pywinauto + UIA |
| AI 能力 | LangGraph + DeepSeek/OpenAI |

---

## 故障排查

| 问题 | 解决方案 |
|------|----------|
| 前端 502 | 等待 backend 启动完成，检查 `docker compose logs backend` |
| 执行一直 pending | 确认 worker/qt_runner 正在运行 |
| AI 断言失败 | 检查 DEEPSEEK_API_KEY 配置和网络连接 |
| Qt 录制无响应 | 确认目标应用为 Windows 原生控件 |

---

## License

MIT
