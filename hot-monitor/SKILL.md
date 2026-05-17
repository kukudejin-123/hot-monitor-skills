---
name: hot-monitor
description: AI 热点监控与搜索技能。当用户询问 AI/技术领域最新热点、热搜趋势、新闻动态，或想要搜索特定话题在外网的讨论热度时使用。触发场景包括："最近有什么AI热点"、"查看最新技术趋势"、"搜索 XXX 在外网的讨论"、"DeepSeek最近有什么消息"、"帮我看看AI圈发生了什么"。此技能直接从多个数据源（Bing、HackerNews、Reddit、B站、Google News）搜索，汇总结果并分析热点真实性、重要性和相关性。
---

# Hot Monitor — AI 热点监控

## 触发条件

当用户表达以下意图时，使用本技能：

- 查询 AI / 技术领域最新热点、趋势、新闻
- 搜索特定关键词在外网的讨论情况
- 了解某个话题的热度和舆论
- "最近有什么"、"发生了什么"、"最新动态" 类问题
- "帮我看看 AI 圈"、"技术热点" 类请求

## 核心原则

1. **先搜索，后分析** — 不要直接回答，先执行搜索脚本获取真实数据
2. **标注来源** — 每条信息必须标注来源和互动数据
3. **诚实说明** — 如果某条信息无法验证真实性，明确告知用户
4. **区分事实和观点** — 区分官方公告 vs 个人推测 vs 谣言

## 使用方式

### 基础搜索（无需任何 API Key）

```bash
python scripts/hot_monitor.py search "<关键词>" --limit 15
```

示例：
```bash
python scripts/hot_monitor.py search "AI coding"
python scripts/hot_monitor.py search "Claude Code" --limit 20
python scripts/hot_monitor.py search "DeepSeek" --sources bing,hn,reddit
```

### 指定数据源

```bash
# 只看特定平台
python scripts/hot_monitor.py search "AI" --sources twitter
python scripts/hot_monitor.py search "GPT" --sources bing,hn

# 可用源: bing, bing-news, hn, reddit, google-news, bilibili, twitter
```

### 启用 Twitter 搜索

需要设置环境变量 `TWITTERAPI_IO_KEY`：

```bash
python scripts/hot_monitor.py search "AI agent" --twitter
```

### 启用 AI 真实性评分

需要设置环境变量 `DEEPSEEK_API_KEY`：

```bash
python scripts/hot_monitor.py search "GPT-5" --verify
```

### 完整模式

```bash
python scripts/hot_monitor.py search "Claude Code" --twitter --verify --limit 20
```

### 输出 JSON

```bash
python scripts/hot_monitor.py search "AI" --json
```

## 如何分析热点

完成搜索后，按以下框架分析结果：

1. **筛选真正的热点**（详见 `references/analysis-framework.md`）
   - 多个独立来源同时报道 → 高可信度
   - 带互动数据（阅读/点赞/转发高）→ 高热度
   - 官方/知名账号发布 → 高可信度

2. **识别噪声**
   - 标题党/营销文 → 排除或标为低可信
   - 仅有单一来源 → 提醒用户存疑
   - AI 评分 < 6 → 可能不相关

3. **按热度排序**
   - Twitter: 优先展示高互动推文
   - HN: 优先展示高分帖子
   - 其他: 优先展示多源交叉验证的内容

## 输出格式

搜索完成后，用以下 markdown 格式呈现给用户：

```markdown
## 🔥 "{关键词}" 热点扫描

**共找到 N 条，来自 [来源列表]**

### 高热度 🔥

| # | 来源 | 互动 | 标题 |
|---|------|------|------|
| 1 | 𝕏 | 👁12.5万 ♥3.2k 🔄890 | [标题](链接) |
| 2 | HN | ▲2127 💬963 | [标题](链接) |

### 其他动态

[列表形式展示...]

### 总结

- 本周期最热话题: ...
- 可信度评估: ...
```

## 环境变量

| 变量 | 用途 | 必需 |
|------|------|------|
| `DEEPSEEK_API_KEY` | AI 评分/验证 | 仅 `--verify` |
| `TWITTERAPI_IO_KEY` | Twitter API | 仅 `--twitter` |

## 参考文档

- `references/sources.md` — 各数据源特点和搜索技巧
- `references/analysis-framework.md` — 热点分析评判框架
- `references/chinese-search.md` — 中文搜索最佳实践
- `references/twitter-search.md` — Twitter 搜索技巧

## 注意事项

- 网页搜索（Bing/Google News）无需任何 API Key，直接请求即可
- 同一来源的作者/URL 会自动去重
- 默认限制 15 条结果，避免输出过长
- API 请求有超时保护（10s），失败的源自动跳过
- 中文搜索自动使用 zh-CN locale
