# 数据源搜索技巧与注意事项

## 数据源总览

| 源 | 类型 | API/爬虫 | 互动数据 | API Key | 稳定性 |
|----|------|----------|----------|---------|--------|
| Bing | 网页搜索 | HTML 爬虫 | 无 | 无需 | 高 |
| Bing News | 新闻搜索 | HTML 爬虫 | 无 | 无需 | 高 |
| Hacker News | 技术社区 | Algolia API | points, comments | 无需 | 高 |
| Reddit | 社区讨论 | JSON API | upvotes, comments | 无需 | 中 |
| Google News | 新闻聚合 | RSS | 无 | 无需 | 中 |
| Bilibili | 视频平台 | 搜索 API | 播放量, 弹幕 | 无需 | 高 |
| Twitter/X | 社交媒体 | TwitterAPI.io | 阅读量, 赞, 转发 | 需要 | 中 |

## 各源详细说明

### 1. Bing 网页搜索

- **请求方式**: `https://www.bing.com/search?q=<query>`
- **UA**: Chrome 120 Windows
- **语言**: `Accept-Language: zh-CN,zh;q=0.9` 中文优先
- **解析**: `cheerio` / `BeautifulSoup` 选择器 `li.b_algo`
- **选择器**: `h2 a` (标题), `.b_caption p` (摘要)
- **限制**: 不传 UA 或频繁请求可能触发验证码
- **注意**:
  - 中文搜索将 `&setlang=zh-Hans&cc=cn` 附加到 URL
  - 结果数量不稳定，通常在 8-12 条
  - 某些结果可能重复（URL 去重）

### 2. Bing News 搜索

- **请求方式**: `https://www.bing.com/news/search?q=<query>&qft=interval%3d%227%22`
- **解析选择器**: `div.news-card, article, .newsitem`
- **标题**: `a.title, .title, h3 a`
- **摘要**: `.snippet, .description`
- **过滤**: 标题长度 10-200 字符，防止噪音
- **限制**: 最多取 10 条
- **注意**: `qft=interval%3d%227%22` 限制最近 7 天新闻

### 3. Hacker News (Algolia API)

- **请求方式**: `https://hn.algolia.com/api/v1/search?query=<query>&tags=story&hitsPerPage=10`
- **优点**: 响应快，数据干净
- **字段映射**:
  - `title` → 标题
  - `points` → 票数
  - `num_comments` → 评论数
  - `url || https://news.ycombinator.com/item?id=${objectID}` → 链接
- **注意**: API 有速率限制但宽松，正常使用无问题

### 4. Reddit

- **请求方式**: `https://www.reddit.com/r/<sub>/search.json?q=<query>&sort=new&limit=10&restrict_sr=on`
- **搜索范围**: `r/MachineLearning`, `r/artificial`, `r/singularity`
- **UA 必须包含**: `(by /u/hotmonitor)` 符合 Reddit API 规范
- **字段映射**:
  - `data.title` → 标题
  - `data.selftext` → 正文
  - `data.score` → 赞数
  - `data.num_comments` → 评论数
  - `data.permalink` → 相对链接
  - `data.subreddit` → 所在 subreddit
- **关键词匹配**: 标题或正文中包含查询词（忽略大小写）
- **限制**: 每个 sub 最多 10 条，总 15 条
- **注意**: 频繁访问可能触发限流，失败时静默跳过

### 5. Google News RSS

- **请求方式**: `https://news.google.com/rss/search?q=<query>&hl=zh-CN&gl=CN&ceid=CN:zh-Hans`
- **解析**: XML mode
- **字段**:
  - `item > title` → 标题
  - `item > link` → 链接
  - `item > description` → 描述（含 HTML，需 strip）
  - `item > source` → 来源名称
- **限制**: 最多取 15 条
- **注意**:
  - 中文搜索设置 `hl=zh-CN&gl=CN&ceid=CN:zh-Hans`
  - 英文搜索设置 `hl=en-US&gl=US&ceid=US:en`
  - 可能被墙，失败时静默跳过
  - RSS 可能不返回完整结果

### 6. Bilibili

- **请求方式**: `https://api.bilibili.com/x/web-interface/search/type?search_type=video&keyword=<query>&page=1`
- **Header**: 必须带 `Referer: https://www.bilibili.com/`
- **字段映射**:
  - `title` → 标题（含 HTML，需去标签）
  - `author` → 作者
  - `play` → 播放量
  - `danmaku` → 弹幕数
  - `bvid || aid` → 视频 ID
- **链接**: `https://www.bilibili.com/video/<bvid>`
- **限制**: 最多 10 条
- **注意**: B站 API 相对稳定，但偶尔改版

### 7. Twitter/X (可选)

- **需要**: `TWITTERAPI_IO_KEY` 环境变量
- **请求方式**: `https://api.twitterapi.io/twitter/tweet/advanced_search`
- **Header**: `X-API-Key`
- **参数**: `query=<query>&queryType=Top`
- **质量过滤** (内置):
  - 排除回复 (`isReply`)
  - 排除转推 (`retweeted_tweet`)
  - 排除@开头的文本
  - 作者去重（每人只取一条）
  - 互动阈值: 赞≥10, 转发≥5, 阅读≥500
- **字段映射**:
  - `text` → 推文内容
  - `url` → 推文链接
  - `author.userName` → 作者
  - `likeCount` → 赞
  - `retweetCount` → 转发
  - `viewCount` → 阅读量
  - `createdAt` → 发布时间
- **注意**: 使用 `queryType=Top` 获取高互动推文，`Latest` 返回的推文多数零互动

## 通用注意事项

### 请求策略
- 所有请求设置 10s 超时，避免卡死
- 使用统一的 Chrome UA 避免被拦截
- 失败不中断，跳过出错的源继续
- 搜索结果按 URL 去重

### 中文搜索
- Bing/Bing News: 设置 `Accept-Language: zh-CN,zh;q=0.9`
- Google News RSS: `hl=zh-CN&gl=CN&ceid=CN:zh-Hans`
- Bilibili: 天然中文，无需特殊设置
- Reddit: 用英文搜索，中文帖子自行筛选

### 去重策略
- 以 URL 为唯一键
- URL 为空时以标题为键
- 跨源不去重（同一内容可能出现在多个平台）
