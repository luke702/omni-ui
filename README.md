# AI 自动化测试平台

基于 Playwright 的 UI 自动化测试平台：录制操作生成用例、传统/AI 断言、批量执行与报告。

---

## 依赖关系概览

```
                    ┌─────────────┐
                    │  frontend   │  (Nginx, 端口 80)
                    │  Vue3+Vite  │
                    └──────┬──────┘
                           │ /api/*, /static/* 代理
                           ▼
                    ┌─────────────┐
                    │   backend   │  (Flask+Gunicorn, 端口 5000)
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

- **frontend**：前端静态资源 + 反向代理，将 `/api`、`/static` 转到 backend。
- **backend**：提供 API、执行调度、截图存储；依赖 db、redis。
- **worker**：Celery 执行异步用例（Playwright 浏览器），依赖 db、redis、backend。
- **db**：PostgreSQL 15 + pgvector 扩展，存项目/用例/执行记录/批量记录。
- **redis**：Celery broker 与 result backend。

---

## 使用 Docker 一键启动（推荐）

### 环境要求

- Docker
- Docker Compose（v2 或随 Docker Desktop 自带）

### 步骤

1. **克隆或拷贝项目到目标机器**

2. **配置环境变量**

   ```bash
   cp .env.example .env
   ```

   编辑 `.env`，至少修改：

   - `SECRET_KEY`、`JWT_SECRET_KEY`：随机字符串，用于会话与 JWT。
   - `DEEPSEEK_API_KEY`：若使用 AI 执行与 AI 断言，必填；否则可留空。

   其他项可选。数据库与 Redis 地址由 docker-compose 自动注入，无需在 `.env` 里写。

3. **启动所有服务**

   ```bash
   docker compose up -d --build
   ```

   首次会拉镜像并构建 backend、frontend，耗时稍长。

4. **首次初始化数据库（建表）**

   - 确保 `.env` 中 `BOOTSTRAP_DB=1`。
   - 启动后 backend 会执行内置 SQL 迁移并建表；**首次成功启动后**将 `BOOTSTRAP_DB` 改为 `0` 或删除，避免重复执行。

5. **访问**

   - 浏览器打开：**http://localhost**（或本机 IP:80）
   - 首次使用可注册账号，再登录。

### 常用命令

```bash
# 查看状态
docker compose ps

# 查看后端/worker 日志
docker compose logs -f backend
docker compose logs -f worker

# 停止
docker compose down

# 停止并删除数据卷（清空数据库等）
docker compose down -v
```

### 端口与服务

| 服务     | 容器端口 | 主机端口 | 说明           |
|----------|----------|----------|----------------|
| frontend | 80       | 80       |  Web 入口      |
| backend  | 5000     | 5000     | API（可选直连）|
| db       | 5432     | 5432     | PostgreSQL     |
| redis    | 6379     | 6379     | Redis          |

---

## 非 Docker 本地开发

- **后端**：需 Python 3.11+、PostgreSQL（含 pgvector）、Redis；见 `backend/requirements.txt`；Playwright 需安装 Chromium。
- **前端**：Node 18+，`npm install` 与 `npm run dev`；通过 Vite 代理访问本地后端（如 5001）。
- **Celery**：若需异步执行，在 backend 目录运行 `celery -A celery_worker worker --loglevel=info`。

数据库与 Redis 可改用远程或本地安装，在 `backend/.env` 中配置 `DATABASE_URL`、`REDIS_URL` 等。

---

## 主要环境变量（Docker 用 .env）

| 变量 | 说明 | 示例 |
|------|------|------|
| SECRET_KEY | 应用密钥 | 随机长字符串 |
| JWT_SECRET_KEY | JWT 签名密钥 | 随机长字符串 |
| JWT_ACCESS_TOKEN_EXPIRES | 登录过期：false=永久；或秒数 | false / 86400 |
| DEEPSEEK_API_KEY | DeepSeek API Key（AI 断言/执行） | sk-xxx |
| OPENAI_BASE_URL | 兼容 OpenAI 的 API 地址 | https://api.deepseek.com/v1 |
| BOOTSTRAP_DB | 首次建表：1=执行，之后改 0 | 1 |
| PLAYWRIGHT_HEADLESS | 浏览器无头模式 | true |

数据库与 Redis 的 URL 在 `docker-compose.yml` 中已写死为容器内地址，一般无需在 `.env` 里再配。

---

## 项目结构（简要）

```
├── docker-compose.yml   # 编排：db, redis, backend, worker, frontend
├── .env.example         # 环境变量模板（复制为 .env）
├── init-db.sql          # PostgreSQL 初始化（pgvector 扩展）
├── backend/             # Flask 后端
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── wsgi.py
│   ├── celery_worker.py
│   └── app/
├── frontend/            # Vue3 + Vite 前端
│   ├── Dockerfile
│   ├── nginx.conf       # 生产环境 Nginx 配置
│   └── src/
└── recorder_extension/  # 浏览器录制扩展（可选安装）
```

---

## 故障排查

- **前端能开但接口 502**：等 backend 健康检查通过（约 20 秒），或 `docker compose logs backend` 看是否有启动/数据库错误。
- **执行一直 pending**：确认 worker 在跑且连上 Redis，`docker compose logs worker`。
- **AI 断言报错**：检查 `DEEPSEEK_API_KEY` 与 `OPENAI_BASE_URL`，并确认 backend 能访问外网。
