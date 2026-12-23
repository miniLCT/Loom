from datetime import datetime, timedelta, timezone
import logging

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
import yaml

from app.adapters.base import compute_content_hash
from app.config import settings
from app.models import Channel, Enrichment, Item, PushRule, Source, UserAction

logger = logging.getLogger(__name__)


STARTER_ITEMS = [
    {
        "channel_slug": "ai-reasoning",
        "source_name": "Hugging Face Daily Papers",
        "title": "Scaling Test-Time Verification for Long-Horizon Reasoning Models",
        "title_zh": "扩展测试时验证算力：长程推理模型在数学与代码基准上的新范式",
        "url": "https://huggingface.co/papers/loom-starter-reasoning-01",
        "author": "Deep Reasoning Lab et al.",
        "hours_ago": 2,
        "raw_content": (
            "Recent breakthroughs demonstrate that allocating additional compute at inference time via "
            "process-supervised verifiers and parallel tree search yields logarithmic gains on multi-step "
            "reasoning benchmarks without retraining base model weights. The authors introduce an adaptive "
            "budget controller that cuts median inference token cost by 42% while matching full best-of-64 accuracy."
        ),
        "tldr": "研究提出自适应测试时验证预算控制器，通过动态分配并行树搜索算力，在保持 Best-of-64 推理精度的同时将平均推理 Token 成本降低 42%。",
        "key_points": [
            "测试时算力（Test-Time Compute）正从固定采样转向动态难度感知调度。",
            "结合过程奖励验证器（PRM），中小参数模型在复杂代码与数学推理上可逼近超大模型。",
            "推理阶段延迟与成本的下降，将直接加速 Agent 在生产环境中的长程自动化落地。",
        ],
        "cross_domain_insight": "推理端算力占比持续抬升，利好专注低延迟推理芯片与边缘加速的科技硬件股；同时开源推理栈成本下降将催生更多垂直金融与链上分析 Agent。",
        "signal_score": 94,
        "tags": ["Reasoning", "Test-Time Compute", "Inference", "PRM"],
        "sentiment": "breakthrough",
        "reading_minutes": 5,
        "extra_meta": {"upvotes": 186},
    },
    {
        "channel_slug": "ai-reasoning",
        "source_name": "arXiv AI & Reasoning (cs.AI / cs.CL)",
        "title": "Verifiable Reward Shaping for Autonomous Multi-Step Tool-Use Agents",
        "title_zh": "面向自主多步工具调用 Agent 的可验证奖励塑形框架",
        "url": "https://arxiv.org/abs/loom-starter-agent-02",
        "author": "M. Chen, K. Patel et al.",
        "hours_ago": 5,
        "raw_content": (
            "We propose a reinforcement learning pipeline that replaces noisy LLM-as-a-judge scores with "
            "deterministic sandbox execution checks across SQL, Python, and API workflows, dramatically "
            "reducing reward hacking and hallucinated tool calls."
        ),
        "tldr": "用确定性沙箱执行校验替代主观 LLM 打分进行强化学习训练，显著降低多步工具调用 Agent 的奖励作弊与幻觉率。",
        "key_points": [
            "可验证环境（代码执行、数据库查询、编译器反馈）成为 RL 后训练的核心护城河。",
            "在跨 12 步以上的复杂任务链中，端到端成功率提升 28.4%。",
            "训练数据完全通过合成任务与自动验证闭环生成，具备极强规模化潜力。",
        ],
        "cross_domain_insight": "企业级软件与量化研究工作流将最快受益于可验证 RL Agent，自动化回测与数据管线维护门槛进一步降低。",
        "signal_score": 89,
        "tags": ["RL", "AI Agent", "Verification"],
        "sentiment": "breakthrough",
        "reading_minutes": 4,
        "extra_meta": {"categories": ["cs.AI", "cs.CL"]},
    },
    {
        "channel_slug": "tech",
        "source_name": "Hacker News Top",
        "title": "Inside Next-Gen KV-Cache Compression: Serving 1M Context on Single-Node GPUs",
        "title_zh": "深入解析新一代 KV-Cache 压缩：单节点 GPU 稳定承载百万上下文推理",
        "url": "https://news.ycombinator.com/item?id=loom-starter-tech-03",
        "author": "systems_architect",
        "hours_ago": 3,
        "raw_content": (
            "An engineering deep-dive on combining 2-bit asymmetric KV quantization with page-level "
            "attention sparsity, enabling sub-second time-to-first-token for million-token repository indexing."
        ),
        "tldr": "工程深度拆解：结合 2-bit 非对称 KV 量化与页级注意力稀疏，实现单机百万 Token 上下文亚秒级首字延迟。",
        "key_points": [
            "显存带宽而非纯算力已成为长上下文推理的核心瓶颈。",
            "页级稀疏调度几乎不损失代码库检索与长文档问答准确率。",
            "开源内核已支持主流推理引擎直接插拔替换，适合个人本地工作站部署。",
        ],
        "cross_domain_insight": "长上下文推理成本的断崖式下降，意味着个人本地化全库知识检索（如 Loom 个人记忆库）与端侧金融研报分析成为现实。",
        "signal_score": 91,
        "tags": ["Inference", "Systems", "Quantization", "GPU"],
        "sentiment": "bullish",
        "reading_minutes": 6,
        "extra_meta": {"hn_score": 462, "hn_comments": 194},
    },
    {
        "channel_slug": "tech",
        "source_name": "Techmeme",
        "title": "Cloud Hyperscalers Shift Capex Mix Toward Custom Inference Silicon and Optical Interconnects",
        "title_zh": "云巨头资本开支重心转向自研推理芯片与光互联基础设施",
        "url": "https://www.techmeme.com/loom-starter-tech-04",
        "author": "Techmeme Desk",
        "hours_ago": 7,
        "raw_content": (
            "Quarterly infrastructure disclosures reveal a decisive pivot from pure pre-training clusters "
            "toward high-throughput inference ASICs, liquid cooling, and co-packaged optics to lower cost per million tokens."
        ),
        "tldr": "最新季度基建披露显示，云厂商 Capex 正从预训练集群加速转向自研推理 ASIC、液冷及共封装光学（CPO），全力压低每百万 Token 成本。",
        "key_points": [
            "AI 基础设施投资进入「推理 ROI 驱动」的第二阶段。",
            "光互联与供电散热成为数据中心扩张的新约束项。",
            "通用 GPU 与定制 ASIC 的竞合将重塑半导体供应链利润分配。",
        ],
        "cross_domain_insight": "直接关联美股半导体、光模块与电力基建板块的业绩能见度，是连接 AI 技术趋势与二级市场定价的核心主线。",
        "signal_score": 86,
        "tags": ["Capex", "Compute", "Hardware"],
        "sentiment": "bullish",
        "reading_minutes": 3,
        "extra_meta": {},
    },
    {
        "channel_slug": "finance",
        "source_name": "华尔街见闻 · 美股与科技",
        "title": "Global Liquidity Pulse: Real Yields Ease as AI Productivity Gains Offset Services Inflation",
        "title_zh": "全球流动性脉搏：AI 生产率红利缓释服务通胀，实际利率呈现温和下行",
        "url": "https://fredblog.stlouisfed.org/loom-starter-fin-05",
        "author": "Macro Research",
        "hours_ago": 4,
        "raw_content": (
            "Updated macro indicators suggest core productivity growth in software-intensive industries is "
            "helping anchor unit labor costs, giving central banks greater room to keep real yields balanced."
        ),
        "tldr": "最新宏观数据显示，软件与知识密集型行业的生产率提升正在压低单位人工成本，为央行维持温和实际利率打开空间。",
        "key_points": [
            "实际利率与美元流动性仍是科技成长股与加密资产的共同定价之锚。",
            "企业财报中 AI 降本增效开始从叙事转化为真实毛利率改善。",
            "需持续跟踪长端美债收益率与财政发债节奏带来的阶段性波动。",
        ],
        "cross_domain_insight": "宽松预期叠加 AI 真实生产率改善，历史上对纳斯达克科技龙头与主流加密资产均构成中期顺风。",
        "signal_score": 88,
        "tags": ["Macro", "Liquidity", "Yields"],
        "sentiment": "bullish",
        "reading_minutes": 4,
        "extra_meta": {},
    },
    {
        "channel_slug": "finance",
        "source_name": "华尔街见闻 · 全球宏观快讯",
        "title": "Institutional Asset Managers Expand Tokenized Treasury Pilots for 24/7 Collateral Settlement",
        "title_zh": "传统资管巨头扩大美债代币化试点，推进 7×24 小时抵押品实时结算",
        "url": "https://www.ft.com/loom-starter-fin-06",
        "author": "FT Markets",
        "hours_ago": 8,
        "raw_content": (
            "Major global asset managers are scaling on-chain money market funds to allow weekend margin "
            "settlement and instant collateral mobility between traditional desks and digital asset venues."
        ),
        "tldr": "多家全球顶级资管机构正扩大链上货币市场基金规模，打通传统交易台与数字资产市场的 7×24 小时实时抵押品结算。",
        "key_points": [
            "RWA（现实世界资产代币化）已从概念验证迈向机构资金效率刚需。",
            "生息美债代币正逐步成为衍生品交易所和机构做市商的新型保证金标准。",
            "传统金融与链上清结算基础设施的边界加速融合。",
        ],
        "cross_domain_insight": "这是金融与 Crypto 最强交汇点之一：既提升了传统金融资金周转率，也为公链和稳定币生态引入了合规低波动的长期资金。",
        "signal_score": 85,
        "tags": ["RWA", "Markets", "Settlement"],
        "sentiment": "bullish",
        "reading_minutes": 4,
        "extra_meta": {},
    },
    {
        "channel_slug": "crypto",
        "source_name": "DeFiLlama Top Movers",
        "title": "[链上异动] 头部以太坊再质押与稳定币收益协议 24h TVL 净流入 +14.8%",
        "title_zh": "[链上异动] 头部以太坊再质押与稳定币收益协议 24h TVL 净流入 +14.8%",
        "url": "https://defillama.com/protocol/loom-starter-crypto-07",
        "author": "DeFiLlama On-Chain",
        "hours_ago": 1,
        "raw_content": (
            "On-chain capital flows tracked by DeFiLlama indicate a 14.8% 24h TVL expansion across leading "
            "yield-bearing stablecoin vaults and Ethereum L2 liquidity hubs, driven by institutional basis trades."
        ),
        "tldr": "链上资金监测显示，受机构基差套利与生息稳定币需求推动，头部收益协议与以太坊 L2 流动性枢纽 24 小时锁仓量净增 14.8%。",
        "key_points": [
            "大额稳定币净流入通常领先于风险资产现货买盘 3-7 天。",
            "链上真实收益（Real Yield）协议重新吸引长期配置资金，杠杆泡沫维持低位。",
            "跨链桥净流入集中在低费率 L2 生态，链上活跃度同步抬升。",
        ],
        "cross_domain_insight": "结合宏观实际利率回落信号，链上稳定币扩张印证风险偏好正在温和回暖，值得将其与美股科技情绪指标联动观察。",
        "signal_score": 90,
        "tags": ["On-Chain", "DeFi", "Stablecoin", "ETH"],
        "sentiment": "bullish",
        "reading_minutes": 3,
        "extra_meta": {"tvl_usd": 1480000000, "change_1d": 14.8},
    },
    {
        "channel_slug": "crypto",
        "source_name": "PANews · Crypto 中文深度",
        "title": "Zero-Knowledge Prover Networks Slash Proof Generation Costs Below 1 Cent via GPU Parallelism",
        "title_zh": "零知识证明网络借助 GPU 并行优化，单笔 ZK 证明成本首次跌破 1 美分",
        "url": "https://www.theblock.co/loom-starter-crypto-08",
        "author": "The Block Research",
        "hours_ago": 6,
        "raw_content": (
            "New CUDA-accelerated zkVM releases reduce proof latency by 5x, unlocking real-time rollup "
            "finality and verifiable off-chain AI inference attestations."
        ),
        "tldr": "新一代 CUDA 加速 zkVM 将证明延迟压缩 5 倍、单笔成本压至 1 美分以下，解锁实时 Rollup 终局性与可验证 AI 推理证明。",
        "key_points": [
            "zkVM 硬件加速让通用 Rust/C++ 程序生成零知识证明进入实用经济区间。",
            "可验证计算（zkML / zk-Inference）开始用于验证外部模型推理结果的真实性。",
            "去中心化算力市场在推理与 ZK 证明两类任务间出现算力复用趋势。",
        ],
        "cross_domain_insight": "连接 Crypto 密码学与 AI 推理验证：未来模型输出溯源与去中心化推理市场将共用同一套 GPU 加速基础设施。",
        "signal_score": 84,
        "tags": ["ZK", "L2", "zkML", "Compute"],
        "sentiment": "breakthrough",
        "reading_minutes": 4,
        "extra_meta": {},
    },
    {
        "channel_slug": "skiing",
        "source_name": "Powder Magazine",
        "title": "Early Winter Powder Outlook: Hokkaido, Alps & Rockies Snowpack Setup",
        "title_zh": "新雪季粉雪前瞻：北海道、阿尔卑斯与落基山脉积雪格局与雪板选型",
        "url": "https://www.powder.com/loom-starter-ski-09",
        "author": "Powder Editorial",
        "hours_ago": 5,
        "raw_content": (
            "Deep Pacific storm tracks and colder early-season air masses are building a solid base across "
            "Niseko, Hakuba, and major North American resorts. Gear testers break down all-mountain vs powder quiver setups."
        ),
        "tldr": "太平洋强水汽通道与低温冷空气助力二世谷、白马及北美核心雪场早雪打底，评测团队解析全地域雪板与粉雪板组合策略。",
        "key_points": [
            "北海道与日本本州北部冷空气活跃，预计 1 月中旬进入黄金干粉窗口期。",
            "腰宽 98-106mm 的轻量化全地域板成为「一板走天下」主流选择。",
            "建议出行前结合风速与雪崩预警图层规划道外路线。",
        ],
        "cross_domain_insight": "周末休闲灵感：可提前锁定雪季机票与雪场通票，顺带关注轻量化碳纤维雪具新材料趋势。",
        "signal_score": 82,
        "tags": ["Skiing", "Powder", "Gear", "Outdoor"],
        "sentiment": "bullish",
        "reading_minutes": 4,
        "extra_meta": {},
    },
    {
        "channel_slug": "gaming",
        "source_name": "机核 GCores",
        "title": "从 AI NPC 到程序化叙事：新一代开放世界游戏的设计演进",
        "title_zh": "从 AI NPC 到程序化叙事：新一代开放世界游戏的设计演进",
        "url": "https://www.gcores.com/loom-starter-game-10",
        "author": "机核编辑部",
        "hours_ago": 4,
        "raw_content": (
            "探讨轻量化端侧小模型如何赋能动态 NPC 记忆、实时语音交互与分支任务生成，以及独立工作室如何在小团队规模下做出高自由度世界。"
        ),
        "tldr": "深度拆解端侧小模型如何赋能开放世界 NPC 长期记忆与动态叙事，助力小型独立工作室打造高自由度沉浸体验。",
        "key_points": [
            "端侧推理延迟压至 200ms 内后，AI 驱动的动态对话开始具备真实可玩性。",
            "核心设计难点不在于让 NPC 无限闲聊，而在于约束叙事节奏与玩法反馈闭环。",
            "独立游戏成为新技术玩法试验田，Steam 创意品类的爆发周期明显缩短。",
        ],
        "cross_domain_insight": "有趣地呼应了 AI 推理端降本趋势：端侧推理优化不仅服务生产力工具，也正在打开互动娱乐的新品类天花板。",
        "signal_score": 83,
        "tags": ["Gaming", "Indie", "AI-NPC"],
        "sentiment": "breakthrough",
        "reading_minutes": 5,
        "extra_meta": {},
    },
]


async def seed_initial_data(db: AsyncSession) -> None:
    """Idempotently seed channels, sources, default push rules, and starter items."""
    seed_path = settings.resolved_seed_path
    if not seed_path.exists():
        logger.warning("Seed YAML not found at %s", seed_path)
        return

    with seed_path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}

    channel_by_slug: dict[str, Channel] = {}
    for ch_cfg in data.get("channels", []):
        slug = ch_cfg["slug"]
        res = await db.execute(select(Channel).where(Channel.slug == slug))
        channel = res.scalar_one_or_none()
        if not channel:
            channel = Channel(
                slug=slug,
                name=ch_cfg["name"],
                description=ch_cfg.get("description", ""),
                color=ch_cfg.get("color", "#818CF8"),
                icon=ch_cfg.get("icon", "sparkles"),
                mode_group=ch_cfg.get("mode_group", "focus"),
                sort_order=int(ch_cfg.get("sort_order", 0)),
            )
            db.add(channel)
            await db.flush()
        channel_by_slug[slug] = channel

    source_by_name: dict[str, Source] = {}
    for src_cfg in data.get("sources", []):
        slug = src_cfg["channel_slug"]
        channel = channel_by_slug.get(slug)
        if not channel:
            continue
        res = await db.execute(
            select(Source).where(Source.name == src_cfg["name"], Source.channel_id == channel.id)
        )
        source = res.scalar_one_or_none()
        if not source:
            source = Source(
                channel_id=channel.id,
                name=src_cfg["name"],
                adapter_type=src_cfg["adapter_type"],
                config=src_cfg.get("config") or {},
                poll_interval_sec=int(src_cfg.get("poll_interval_sec", 1800)),
                weight=float(src_cfg.get("weight", 1.0)),
                enabled=bool(src_cfg.get("enabled", True)),
                health_status="healthy",
            )
            db.add(source)
            await db.flush()
        source_by_name[source.name] = source

    # Seed default push rules if none exist
    rule_count = (await db.execute(select(func.count(PushRule.id)))).scalar() or 0
    if rule_count == 0:
        db.add_all(
            [
                PushRule(
                    name="每日织锦晨报 · 飞书卡片",
                    notifier_type="feishu",
                    notifier_config={"webhook_url": settings.feishu_webhook_url},
                    trigger_type="daily_digest",
                    schedule_time="08:30",
                    channel_slugs=[],
                    min_signal_score=80,
                    max_items=6,
                    enabled=True,
                ),
                PushRule(
                    name="高分 Alpha 突发提醒 · Telegram",
                    notifier_type="telegram",
                    notifier_config={
                        "bot_token": settings.telegram_bot_token,
                        "chat_id": settings.telegram_chat_id,
                    },
                    trigger_type="realtime",
                    schedule_time="09:00",
                    channel_slugs=["ai-reasoning", "crypto", "finance"],
                    min_signal_score=88,
                    max_items=3,
                    enabled=True,
                ),
            ]
        )

    # Seed curated starter items on very first boot so UI has immediate editorial showcase
    item_count = (await db.execute(select(func.count(Item.id)))).scalar() or 0
    if item_count == 0:
        now = datetime.now(timezone.utc)
        for row in STARTER_ITEMS:
            channel = channel_by_slug.get(row["channel_slug"])
            source = source_by_name.get(row["source_name"])
            if not channel or not source:
                continue
            item = Item(
                source_id=source.id,
                channel_id=channel.id,
                external_id=row["url"],
                canonical_url=row["url"],
                title=row["title"],
                raw_content=row["raw_content"],
                author=row["author"],
                published_at=now - timedelta(hours=row["hours_ago"]),
                fetched_at=now,
                content_hash=compute_content_hash(row["title"], row["url"]),
                cluster_key=f"starter-{row['channel_slug']}-{row['hours_ago']}",
                extra_meta=row["extra_meta"],
                weave_status="done",
            )
            db.add(item)
            await db.flush()
            db.add(
                Enrichment(
                    item_id=item.id,
                    title_zh=row["title_zh"],
                    tldr=row["tldr"],
                    key_points=row["key_points"],
                    cross_domain_insight=row["cross_domain_insight"],
                    signal_score=row["signal_score"],
                    tags=row["tags"],
                    sentiment=row["sentiment"],
                    reading_minutes=row["reading_minutes"],
                    llm_model="loom-curated-seed",
                )
            )
            db.add(UserAction(item_id=item.id))

    await db.commit()
    logger.info("Loom seed data verified.")
