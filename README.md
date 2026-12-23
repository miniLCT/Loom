# Loom（织讯）— 个人高信噪比信息聚合与智能推送平台

Loom 是一个可扩展的个人多领域信息聚合、AI 编织与推送平台。首期覆盖 **AI & 推理 / 前沿科技 / 金融 & 宏观 / Crypto**，并采用插件化架构，零代码即可扩展 **游戏 / 滑雪 / 任意新兴趣频道**。

## 核心特性

- **丝线数据源插件化（Threads / Adapters）**：内置 `rss`、`arxiv`、`hackernews`、`huggingface`、`defillama` 适配器，带单源熔断退避与健康监控。
- **AI 编织管线（Weave Engine）**：支持任意 OpenAI 兼容接口（Gemini / OpenAI / DeepSeek / Ollama），自动完成信噪比打分、提炼摘要、要点拆解与跨界推演；无 API Key 时自动启用启发式降级模式，开箱即用。
- **高美感 Editorial 信息流（Tapestry Web）**：Linear 暗色工艺 + 暖纸浅色双主题、今日织锦晨报、右侧平滑精读抽屉、个人 Markdown 学习笔记、`Cmd+K` 全局搜索。
- **多渠道智能推送（Push Studio）**：内置 `Telegram`、`飞书 (Feishu)`、`Webhook` 通知插件，支持高分突发提醒与定时日报，带实时消息预览。
- **双模式部署**：本地零依赖 SQLite 秒启 + 生产级 Docker Compose（PostgreSQL 16 + pgvector + Redis）。

## 快速开始（本地开发，零依赖）

### 1. 启动后端（FastAPI + SQLite + Scheduler）

```bash
cd backend
uv venv && source .venv/bin/activate
uv pip install -e .
cp ../.env.example .env
uvicorn app.main:app --reload --port 8000
```

### 2. 启动前端（Next.js）

```bash
cd frontend
npm install
npm run dev
```

打开浏览器访问 `http://localhost:3000`。

## 生产部署（Docker Compose：PostgreSQL + pgvector + Redis）

```bash
cp .env.example .env
# 按需填入 LLM_API_KEY / Telegram / 飞书 Webhook
docker compose up -d --build
```

## 扩展新兴趣频道（如：游戏 / 滑雪）

方式一：直接在 Web 端点击左侧 **「+ 新建频道」** 与 **「丝线管理 → 添加数据源」**。  
方式二：编辑 `config/seed_sources.yaml`，取消注释 `gaming` / `skiing` 示例配置并重启。
