# Loom（织讯）— 个人高信噪比情报与兴趣终端

Loom 是一个可扩展的个人多领域信息聚合、AI 编织、学习沉淀与多渠道推送平台。

- **专注模式（Focus）**：覆盖 **AI & 推理 / 前沿科技 / 金融 & 宏观 / Crypto & Web3**（内置 15 个经实测可用中英文高信噪比源）。
- **休闲模式（Leisure）**：内置 **游戏世界（机核 / PC Gamer / IGN）** 与 **滑雪 & 雪季（Powder / SnowBrains / SKI Magazine）**，并支持在 Web 端零代码继续扩展任意兴趣频道。

## 核心能力（M1 – M5 全栈闭环）

- **插件化数据源引擎**：内置 `rss`、`github_trending`、`wallstreetcn`、`arxiv`、`hackernews`、`huggingface`、`defillama`、`blockbeats` 八类适配器，带单源熔断、延迟监控与短摘要正文智能抽取。
- **AI Weave 编织引擎（零训练）**：在 Web 端「系统设置」一键切换 **Gemini / DeepSeek / OpenAI / 本地 Ollama**，支持自定义个人偏好 Prompt、连通性测速、单条/批量重织；未填 Key 自动启用启发式降级引擎。
- **多通道自动推送**：支持 **飞书交互卡片 / Telegram Bot / HTML 精排邮件日报（SMTP）/ 通用 Webhook**，覆盖定时早晚日报与高分突发实时提醒（内置防重账本）与实时渲染预览。
- **语义检索与个人洞察**：多语言轻量语义向量引擎驱动 `⌘K` 全局检索与精读抽屉「多源对比」，零训练动态兴趣画像驱动「为你推荐」排序，一键导出适配 Obsidian / Notion 的 Markdown 学习周报。
- **Editorial 双色 UI & PWA**：静谧暗黑 / 暖纸浅色双主题、实时织网进度条、键盘流阅读（`J/K`、`Enter`、`B`、`M`、`O`、`⌘K`）、Focus / Leisure 一键切场景，支持手机浏览器添加至主屏幕（PWA）。

## 一键启动（本地开发，零外部依赖）

```bash
./scripts/dev.sh
```

启动后访问：
- **Web 终端**：http://localhost:3000
- **API 文档**：http://localhost:8000/docs

## 生产部署（Docker Compose：PostgreSQL 16 + pgvector + Redis）

```bash
cp .env.example .env
docker compose up -d --build
```
