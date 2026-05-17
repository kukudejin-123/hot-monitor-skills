# Hot Monitor Skills — AI 热点监控 Agent Skill

让 Claude Code 直接搜索和管理 AI 热点，无需启动 server。纯 Python CLI，支持 8 个数据源。

## 功能

- **8 数据源** — Bing、Bing News、Hacker News、Reddit、Google News、Bilibili、Twitter
- **独立运行** — 不依赖任何后端服务
- **AI 评分** — 可选 DeepSeek 验证（标题党识别 + 0-10 评分）
- **互动数据** — Twitter 阅读/赞/转发，HN 票/评，B站 播放/弹幕
- **Markdown 输出** — Claude Code 终端内可读性
- **中英双语** — 自动适配中文搜索 locale

## 快速开始

### 安装依赖

```bash
pip install requests beautifulsoup4 lxml
```

### 基础搜索（无需任何 API Key）

```bash
python hot-monitor/scripts/hot_monitor.py search "AI coding"
python hot-monitor/scripts/hot_monitor.py search "Claude Code" --limit 20
python hot-monitor/scripts/hot_monitor.py search "大模型" --sources bing,bilibili
```

### 启用 Twitter 搜索

```bash
export TWITTERAPI_IO_KEY="your_key"
python hot-monitor/scripts/hot_monitor.py search "AI agent" --twitter
```

### 启用 AI 评分

```bash
export DEEPSEEK_API_KEY="sk-xxx"
python hot-monitor/scripts/hot_monitor.py search "GPT-5" --verify
```

### 完整模式

```bash
python hot-monitor/scripts/hot_monitor.py search "Claude Code" --twitter --verify --limit 20
```

### JSON 输出

```bash
python hot-monitor/scripts/hot_monitor.py search "AI" --json
```

## 可用数据源

| 源 | 标志 | API Key | 互动数据 |
|----|------|---------|----------|
| Bing | `bing` | 无需 | — |
| Bing News | `bing-news` | 无需 | — |
| Hacker News | `hn` | 无需 | points, comments |
| Reddit | `reddit` | 无需 | upvotes, comments |
| Google News | `google-news` | 无需 | — |
| Bilibili | `bilibili` | 无需 | 播放量, 弹幕 |
| Twitter | `twitter` | 需要 | 阅读量, 赞, 转发 |

## 与 Claude Code 集成

作为 Agent Skill 安装后，Claude 会在用户询问 AI 热点时自动调用：

```
用户: "最近 AI 领域有什么热点"
Claude: [执行 python hot-monitor/scripts/hot_monitor.py search "AI" --limit 10]
Claude: 🔥 "AI" 热点扫描 — 共 15 条，来自 Bing, HN, Reddit, B站...
```

## 项目结构

```
hot-monitor/
├── SKILL.md                      # Skill 定义
├── scripts/
│   └── hot_monitor.py            # 独立 Python CLI
└── references/
    ├── sources.md                # 数据源搜索技巧
    ├── analysis-framework.md     # 热点分析框架
    ├── chinese-search.md         # 中文搜索最佳实践
    └── twitter-search.md         # Twitter 搜索技巧
```

## 配套项目

Web 版热点监控系统: [hot-monitor](https://github.com/kukudejin-123/hot-monitor)

## License

MIT
