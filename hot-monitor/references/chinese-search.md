# 中文搜索最佳实践

## 中文搜索策略

AI/技术领域的中文内容主要分布在以下平台：

| 平台 | 特点 | 搜索方式 |
|------|------|----------|
| B站 | 视频为主，技术评测/教程多 | B站搜索 API |
| 知乎 | 深度长文，技术分析 | Bing 搜索 `site:zhihu.com` |
| 腾讯云社区 | 技术博客，AI 专题 | Bing 搜索（自然覆盖） |
| CSDN | 技术博客，量大但质量参差 | Bing 搜索（自然覆盖） |
| 掘金 | 前端/全栈，技术分享 | Bing 搜索 |
| 微信公众号 | 封闭生态 | 难获取，忽略 |
| 微博 | 热搜/话题 | 不稳定，不包含 |

## Bing 中文搜索技巧

### 拼接中文查询

```python
url = f"https://www.bing.com/search?q={quote(query)}"
headers = {
    "User-Agent": UA,
    "Accept-Language": "zh-CN,zh;q=0.9",
}
```

### 中文过滤

- 设置 `Accept-Language: zh-CN,zh;q=0.9` 优先返回中文结果
- 中文关键词直接传入，无需特殊编码
- Bing 会自动处理中英文混合查询

### Site 限定搜索

```python
# 只搜知乎
query = f"{keyword} site:zhihu.com"

# 只搜掘金
query = f"{keyword} site:juejin.cn"

# 排除低质量源
query = f"{keyword} -site:csdn.net"  # 需要时排除CSDN
```

## Google News 中文搜索

```python
url = f"https://news.google.com/rss/search?q={quote(query)}&hl=zh-CN&gl=CN&ceid=CN:zh-Hans"
```

参数说明：
- `hl=zh-CN` — 界面语言为简体中文
- `gl=CN` — 地区为中国
- `ceid=CN:zh-Hans` — 内容源为中国简体中文

**注意**: Google News RSS 在中国大陆可能无法直接访问。

## B站中文搜索

B站天然支持中文，API 返回结果以中文为主：

```python
url = f"https://api.bilibili.com/x/web-interface/search/type"
params = {
    "search_type": "video",
    "keyword": query,  # 中文直接传入
    "page": 1,
}
```

**注意**: 
- 中文关键词如 "AI编程"、"大模型" 等直接使用
- 英文关键词如 "Claude Code" 也能搜到中文结果

## 中文热点标注

搜到中文内容后，在报告中：

1. **标注语言**: `[中文]` 标签
2. **翻译关键信息**: 如果用户用英文提问，关键中文内容翻译成英文
3. **注意文化差异**: 中文社区对 AI 的讨论角度可能与英文社区不同
   - 中文社区更关注: 国内厂商动态、使用教程、价格对比
   - 英文社区更关注: 论文、开源、技术架构、行业趋势

## 中英文混合搜索

当关键词是中英混合（如 "AI编程助手"、"Claude Code 教程"）时：

1. Bing 自然处理中英混合查询
2. B站优先用中文部分搜索
3. HN/Reddit 用英文部分搜索
4. Google News 中英文都搜

## 中文内容质量判断

- **高**: 知乎高赞回答、腾讯云/阿里云官方博客、掘金精选
- **中**: CSDN 技术博客、个人博客、B站热门视频
- **低**: 营销号、转载不注明来源、标题党中文站
