# Twitter 搜索技巧

## 前提条件

Twitter 搜索需要 `TWITTERAPI_IO_KEY` 环境变量。

```bash
export TWITTERAPI_IO_KEY="your_api_key"
```

获取 API Key: https://twitterapi.io

## API 选择

### Advanced Search (推荐)

```
GET https://api.twitterapi.io/twitter/tweet/advanced_search
Header: X-API-Key: <key>
Params:
  query: "AI coding"
  queryType: "Top"  ← 必须用 Top，Latest 返回的全是零互动推文
```

### 为什么用 Top 而非 Latest

| queryType | 结果特点 | 适用场景 |
|-----------|----------|----------|
| Top | 高互动（万级阅读）、原创多 | **热点监控** |
| Latest | 零互动、回复多、噪音大 | 实时追踪 |

## 质量过滤规则

脚本内置以下过滤（从现有后端代码复用）：

```python
# 必须全部满足才保留
MIN_LIKES = 10          # 至少 10 赞
MIN_RETWEETS = 5        # 至少 5 转发
MIN_VIEWS = 500         # 至少 500 阅读
isReply == False        # 排除回复
retweeted_tweet == None # 排除转推
not text.startswith("@") # 排除@开头的对话
# 同一作者只保留一条
```

## 搜索关键词技巧

### 技术话题
```bash
--query "Claude Code"        # 精确匹配
--query "AI coding agent"    # 多词（AND 关系）
--query "GPT OR DeepSeek"    # OR 关系（不一定支持）
```

### 排除噪音
- 避免过于宽泛的词（如 "AI"），会返回大量无关内容
- 用具体产品名/公司名（如 "Claude Code", "xAI"）
- 配合时间上下文（Twitter 主要讨论进行时的事件）

### 中文 Twitter 搜索
- 中文关键词直接使用（如 "大模型"、"智谱"）
- 中文推文数量较少，质量门槛可适当降低
- 中文 AI 圈在 Twitter 上的讨论偏技术/产品

## 互动数据解读

| 指标 | 低 | 中 | 高 | 爆 |
|------|-----|-----|-----|-----|
| 阅读量 | <5k | 5k-50k | 50k-500k | >500k |
| 点赞 | <50 | 50-500 | 500-5k | >5k |
| 转发 | <20 | 20-200 | 200-2k | >2k |

高互动 ≠ 高价值（娱乐内容互动高但技术价值低），需要结合内容判断。

## 作者权威性参考

- **官方账号**: @OpenAI, @AnthropicAI, @GoogleDeepMind — 一手信息
- **知名研究员**: 学术界/工业界知名人物 — 专业解读
- **科技媒体**: @TechCrunch, @verge — 新闻转载
- **普通开发者**: 使用体验、bug 反馈 — 仅供参考

## 限制

- TwitterAPI.io 免费/低价 plan 可能有请求次数限制
- 搜索结果数量不稳定（10-20 条 raw）
- 部分中文推文可能搜索不到
- API 返回的 viewCount 可能被记作 0（API bug）
