#!/usr/bin/env python3
"""
Hot Monitor — AI 热点搜索 CLI
================================
独立运行，不依赖后端 server。从多数据源搜索，汇总为 markdown 报告。

用法:
    python hot_monitor.py search "AI coding"
    python hot_monitor.py search "Claude" --twitter --verify --limit 20
    python hot_monitor.py search "大模型" --sources bing,bilibili

依赖: pip install requests beautifulsoup4 lxml
"""

import argparse
import json
import os
import re
import sys
import time
import html as html_mod
import xml.etree.ElementTree as ET
from typing import Optional
from urllib.parse import quote

import requests
from bs4 import BeautifulSoup

# ─── 常量 ────────────────────────────────────────────

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)

REDDIT_SUBS = ["MachineLearning", "artificial", "singularity"]

# Twitter 质量阈值 (复用后端逻辑)
MIN_LIKES = 10
MIN_RETWEETS = 5
MIN_VIEWS = 500

# 超时
TIMEOUT = 10

# ─── 工具函数 ─────────────────────────────────────────

def clean_html(text: str) -> str:
    """去除 HTML 标签"""
    return re.sub(r"<[^>]+>", "", text).strip()


def dedup_by_url(items: list[dict]) -> list[dict]:
    """按 URL 去重"""
    seen = set()
    result = []
    for item in items:
        key = item.get("url") or item.get("title", "")
        if key not in seen:
            seen.add(key)
            result.append(item)
    return result


def format_count(n: int) -> str:
    """格式化数字: 1000 → 1.0k, 10000 → 1.0万"""
    if n >= 10_000:
        return f"{n / 10_000:.1f}万"
    if n >= 1_000:
        return f"{n / 1_000:.1f}k"
    return str(n)


def safe_get(d: dict, *keys, default=""):
    """安全获取嵌套字典值"""
    for key in keys:
        if isinstance(d, dict):
            d = d.get(key, default)
        else:
            return default
    return d if d is not None else default


# ─── 各数据源搜索 ──────────────────────────────────────

def search_bing(query: str) -> list[dict]:
    """Bing 网页搜索"""
    results = []
    try:
        url = f"https://www.bing.com/search?q={quote(query)}"
        resp = requests.get(url, headers={
            "User-Agent": UA,
            "Accept-Language": "zh-CN,zh;q=0.9",
        }, timeout=TIMEOUT)
        soup = BeautifulSoup(resp.text, "html.parser")
        for el in soup.select("li.b_algo"):
            a = el.select_one("h2 a")
            p = el.select_one(".b_caption p, .b_lineclamp2")
            if a and a.get("href"):
                results.append({
                    "title": a.get_text(strip=True),
                    "snippet": p.get_text(strip=True) if p else "",
                    "url": a["href"],
                    "source": "bing",
                })
    except Exception as e:
        print(f"  [warn] Bing 搜索失败: {e}", file=sys.stderr)
    return results


def search_bing_news(query: str) -> list[dict]:
    """Bing News 搜索 (最近 7 天)"""
    results = []
    try:
        url = (
            f"https://www.bing.com/news/search?"
            f"q={quote(query)}&qft=interval%3d%227%22"
        )
        resp = requests.get(url, headers={
            "User-Agent": UA,
            "Accept-Language": "zh-CN,zh;q=0.9",
        }, timeout=TIMEOUT)
        soup = BeautifulSoup(resp.text, "html.parser")
        for el in soup.select("div.news-card, article, .newsitem"):
            a = el.select_one("a.title, .title, h3 a")
            s = el.select_one(".snippet, .description")
            title = a.get_text(strip=True) if a else ""
            href = a.get("href") if a else ""
            if title and href and 10 < len(title) < 200:
                results.append({
                    "title": title,
                    "snippet": s.get_text(strip=True) if s else "",
                    "url": href,
                    "source": "bing-news",
                })
    except Exception as e:
        print(f"  [warn] Bing News 搜索失败: {e}", file=sys.stderr)
    return results[:10]


def search_hackernews(query: str) -> list[dict]:
    """HN Algolia API 搜索"""
    results = []
    try:
        url = (
            f"https://hn.algolia.com/api/v1/search?"
            f"query={quote(query)}&tags=story&hitsPerPage=10"
        )
        resp = requests.get(url, timeout=TIMEOUT)
        hits = resp.json().get("hits", [])
        for h in hits:
            results.append({
                "title": h.get("title", ""),
                "snippet": f'{h.get("points", 0)} points · {h.get("num_comments", 0)} comments',
                "url": h.get("url") or f'https://news.ycombinator.com/item?id={h["objectID"]}',
                "source": "hackernews",
                "engagement": {
                    "points": h.get("points", 0) or 0,
                    "comments": h.get("num_comments", 0) or 0,
                },
            })
    except Exception as e:
        print(f"  [warn] HN 搜索失败: {e}", file=sys.stderr)
    return results


def search_reddit(query: str) -> list[dict]:
    """Reddit 搜索 (3 个 AI 相关 subreddit)"""
    results = []
    q_lower = query.lower()
    for sub in REDDIT_SUBS:
        try:
            url = (
                f"https://www.reddit.com/r/{sub}/search.json?"
                f"q={quote(query)}&sort=new&limit=10&restrict_sr=on"
            )
            resp = requests.get(url, headers={
                "User-Agent": f"{UA} (by /u/hotmonitor)",
            }, timeout=TIMEOUT)
            posts = resp.json().get("data", {}).get("children", [])
            for p in posts:
                d = p.get("data", {})
                title = d.get("title", "")
                if not title:
                    continue
                # 简单关键词匹配
                if (q_lower not in title.lower()
                        and q_lower not in (d.get("selftext", "") or "").lower()):
                    continue
                results.append({
                    "title": title,
                    "snippet": (
                        f'r/{d.get("subreddit", sub)} · '
                        f'{d.get("score", 0)} upvotes · '
                        f'{d.get("num_comments", 0)} comments'
                    ),
                    "url": f'https://www.reddit.com{d.get("permalink", "")}',
                    "source": "reddit",
                    "engagement": {
                        "points": d.get("score", 0) or 0,
                        "comments": d.get("num_comments", 0) or 0,
                    },
                })
        except Exception:
            pass  # Reddit 不稳定，静默跳过
    return results[:15]


def search_google_news_rss(query: str) -> list[dict]:
    """Google News RSS 搜索"""
    results = []
    try:
        url = (
            f"https://news.google.com/rss/search?"
            f"q={quote(query)}&hl=zh-CN&gl=CN&ceid=CN:zh-Hans"
        )
        resp = requests.get(url, headers={"User-Agent": UA}, timeout=TIMEOUT)
        root = ET.fromstring(resp.text)
        for item in root.iter("item"):
            title = ""
            link = ""
            description = ""
            source_name = ""
            for child in item:
                tag = child.tag.lower() if "}" not in child.tag else child.tag.split("}")[-1]
                if tag == "title":
                    title = (child.text or "").strip()
                elif tag == "link":
                    link = (child.text or "").strip()
                elif tag == "description":
                    description = (child.text or "").strip()
                elif tag == "source":
                    source_name = (child.text or "").strip()
            if title and link:
                plain = clean_html(description)[:200]
                snippet = f"{source_name} · {plain}" if source_name else plain
                results.append({
                    "title": title,
                    "snippet": snippet,
                    "url": link,
                    "source": "google-news",
                })
    except Exception:
        pass  # 可能被墙
    return results[:15]


def search_bilibili(query: str) -> list[dict]:
    """B站搜索"""
    results = []
    try:
        url = (
            f"https://api.bilibili.com/x/web-interface/search/type?"
            f"search_type=video&keyword={quote(query)}&page=1"
        )
        resp = requests.get(url, headers={
            "User-Agent": UA,
            "Referer": "https://www.bilibili.com/",
        }, timeout=TIMEOUT)
        items = resp.json().get("data", {}).get("result", [])
        for v in items[:10]:
            title = clean_html(v.get("title", ""))
            bvid = v.get("bvid") or v.get("aid", "")
            results.append({
                "title": title,
                "snippet": f'{v.get("author", "")} · 播放 {v.get("play", 0)}',
                "url": f"https://www.bilibili.com/video/{bvid}" if bvid else "",
                "source": "bilibili",
                "engagement": {
                    "views": v.get("play", 0) or 0,
                    "comments": v.get("danmaku", 0) or 0,
                },
            })
    except Exception:
        pass
    return results[:10]


def search_twitter(query: str) -> list[dict]:
    """Twitter 搜索 (需要 TWITTERAPI_IO_KEY 环境变量)"""
    api_key = os.environ.get("TWITTERAPI_IO_KEY", "")
    if not api_key:
        print("  [warn] 未设置 TWITTERAPI_IO_KEY，跳过 Twitter", file=sys.stderr)
        return []

    results = []
    try:
        resp = requests.get(
            "https://api.twitterapi.io/twitter/tweet/advanced_search",
            params={"query": query, "queryType": "Top"},
            headers={"X-API-Key": api_key},
            timeout=15,
        )
        raw = resp.json().get("tweets", resp.json().get("data", []))
        seen_authors = set()

        for t in raw:
            # 质量过滤
            if t.get("isReply"):
                continue
            if t.get("retweeted_tweet"):
                continue
            likes = t.get("likeCount", 0) or 0
            rts = t.get("retweetCount", 0) or 0
            views = t.get("viewCount", 0) or 0
            if likes < MIN_LIKES or rts < MIN_RETWEETS or views < MIN_VIEWS:
                continue
            text = (t.get("text") or "").strip()
            if not text or text.startswith("@"):
                continue

            author = (
                safe_get(t, "author", "userName")
                or safe_get(t, "author", "screen_name")
                or "unknown"
            )
            if author in seen_authors:
                continue
            seen_authors.add(author)

            results.append({
                "title": text[:200],
                "snippet": text,
                "url": (
                    t.get("url")
                    or f'https://x.com/i/status/{t["id"]}' if t.get("id") else ""
                ),
                "source": "twitter",
                "engagement": {
                    "views": views,
                    "likes": likes,
                    "retweets": rts,
                },
            })
    except Exception as e:
        print(f"  [warn] Twitter 搜索失败: {e}", file=sys.stderr)

    print(
        f"  [twitter] {len(raw)} raw → {len(results)} filtered",
        file=sys.stderr,
    )
    return results


def verify_with_deepseek(keyword: str, title: str, snippet: str) -> dict:
    """AI 验证 (需要 DEEPSEEK_API_KEY 环境变量)"""
    api_key = os.environ.get("DEEPSEEK_API_KEY", "")
    if not api_key:
        return {"relevant": True, "score": 0, "reason": "未启用 AI 验证"}

    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com/v1")
        prompt = (
            f'你是一个 AI 热点内容审核助手。请判断以下内容是否与关键词"{keyword}"真正相关。\n\n'
            f"判断标准：\n"
            f"1. 内容是否确实在讨论该关键词所指的主题（而非仅仅提到这个词）\n"
            f"2. 是否为标题党/营销号水文/虚假新闻\n"
            f"3. 信息的可信度和价值\n\n"
            f"标题：{title}\n摘要：{snippet}\n\n"
            f'请返回严格的 JSON 格式（不要包含 markdown 代码块标记）：\n'
            f'{{"relevant": true或false, "score": 0到10的整数, "reason": "简短中文理由，不超过50字"}}\n\n'
            f"只有 score >= 6 时才设置 relevant 为 true。"
        )
        resp = client.chat.completions.create(
            model="deepseek-v4-flash",
            messages=[{"role": "user", "content": prompt}],
            temperature=1.0,
            top_p=1.0,
            max_tokens=300,
        )
        raw = resp.choices[0].message.content or ""
        # 解析 JSON
        raw = raw.strip()
        if raw.startswith("```"):
            raw = re.sub(r"```\w*", "", raw).strip()
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            m = re.search(r"\{[\s\S]*\}", raw)
            if m:
                return json.loads(m.group())
            return {"relevant": False, "score": 0, "reason": "AI 返回解析失败"}
    except Exception as e:
        return {"relevant": True, "score": 0, "reason": f"AI 验证异常: {e}"}


# ─── 主搜索流程 ────────────────────────────────────────

def search_all(
    query: str,
    sources: Optional[list[str]] = None,
    use_twitter: bool = False,
    use_verify: bool = False,
    limit: int = 15,
) -> dict:
    """主搜索入口"""

    # 默认源 (不含 Twitter)
    all_sources = {
        "bing": search_bing,
        "bing-news": search_bing_news,
        "hackernews": search_hackernews,
        "reddit": search_reddit,
        "google-news": search_google_news_rss,
        "bilibili": search_bilibili,
    }

    if use_twitter:
        all_sources["twitter"] = search_twitter

    # 筛选要搜索的源
    if sources:
        active = {k: v for k, v in all_sources.items() if k in sources}
        if not active:
            print(f"[error] 未知数据源: {sources}", file=sys.stderr)
            sys.exit(1)
    else:
        active = all_sources

    items: list[dict] = []
    engine_count = 0

    for name, fn in active.items():
        engine_count += 1
        print(f"  [{name}] 搜索中...", file=sys.stderr)
        try:
            results = fn(query)
            items.extend(results)
            print(f"  [{name}] ✓ {len(results)} 条", file=sys.stderr)
        except Exception as e:
            print(f"  [{name}] ✗ {e}", file=sys.stderr)

    # 去重
    items = dedup_by_url(items)
    print(f"\n  去重后: {len(items)} 条 (来自 {engine_count} 个源)", file=sys.stderr)

    # AI 验证 (可选)
    verified_count = 0
    if use_verify:
        print(f"\n  [deepseek] AI 验证中...", file=sys.stderr)
        for item in items:
            result = verify_with_deepseek(query, item["title"], item["snippet"])
            item["ai_score"] = result.get("score", 0)
            item["ai_reason"] = result.get("reason", "")
            item["verified"] = 1 if result.get("relevant") else 0
            if item["verified"]:
                verified_count += 1
            time.sleep(0.3)  # 限速
        print(f"  [deepseek] ✓ {verified_count} 条通过验证", file=sys.stderr)

        # 按 AI 评分排序
        items.sort(key=lambda x: x.get("ai_score", 0), reverse=True)

    # 截取
    items = items[:limit]

    return {
        "query": query,
        "total": len(items),
        "sources": list(active.keys()),
        "verified": verified_count if use_verify else None,
        "items": items,
    }


# ─── 输出格式化 ────────────────────────────────────────

SOURCE_LABELS = {
    "twitter": "𝕏 Twitter",
    "bing": "Bing",
    "bing-news": "Bing News",
    "hackernews": "HN",
    "reddit": "Reddit",
    "google-news": "Google News",
    "bilibili": "B站",
}


def render_markdown(data: dict) -> str:
    """渲染为 markdown 报告"""
    items = data["items"]
    query = data["query"]
    total = data["total"]
    sources = ", ".join(SOURCE_LABELS.get(s, s) for s in data["sources"])

    lines = [
        f'## 🔥 "{query}" 热点扫描',
        "",
        f"**共 {total} 条，来自 {sources}**",
        "",
    ]

    if not items:
        lines.append("> 未找到相关结果，请尝试更具体的关键词或扩大搜索范围。")
        return "\n".join(lines)

    # 对每个条目格式化
    for i, item in enumerate(items, 1):
        src_label = SOURCE_LABELS.get(item["source"], item["source"])
        eng = item.get("engagement", {}) or {}
        ai_score = item.get("ai_score")
        title = item["title"]
        url = item["url"]
        snippet = item["snippet"]

        # 互动数据行
        eng_parts = []
        if eng.get("views"):
            eng_parts.append(f'👁 {format_count(eng["views"])}阅读')
        if eng.get("likes"):
            eng_parts.append(f'♥ {format_count(eng["likes"])}赞')
        if eng.get("retweets"):
            eng_parts.append(f'🔄 {format_count(eng["retweets"])}转发')
        if eng.get("points"):
            eng_parts.append(f'▲ {format_count(eng["points"])}票')
        if eng.get("comments"):
            eng_parts.append(f'💬 {format_count(eng["comments"])}评')

        # 标题行 (带链接)
        if url:
            title_display = f"[{title[:100]}]({url})"
        else:
            title_display = title[:100]

        line = f"**{i}.** `[{src_label}]` {title_display}"

        if eng_parts:
            line += f"  \n> {' · '.join(eng_parts)}"

        if ai_score is not None and ai_score > 0:
            emoji = "🟢" if ai_score >= 8 else ("🟡" if ai_score >= 6 else "🔴")
            reason = item.get("ai_reason", "")
            line += f"  \n> {emoji} AI评分 {ai_score}/10"
            if reason:
                line += f" — {reason}"

        # 摘要 (如果没有互动数据则展示)
        if not eng_parts and snippet:
            line += f"  \n> {snippet[:120]}"

        lines.append(line)
        lines.append("")

    # 摘要统计
    lines.append("---")
    lines.append(f"*搜索完成 · {data['total']} 条结果 · 来源: {sources}*")

    return "\n".join(lines)


# ─── CLI 入口 ──────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Hot Monitor — AI 热点搜索 CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  %(prog)s search "AI coding"
  %(prog)s search "Claude Code" --twitter --verify
  %(prog)s search "大模型" --sources bing,bilibili
  %(prog)s search "GPT" --limit 20 --json
        """.strip(),
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    # search 子命令
    sp = sub.add_parser("search", help="搜索热点")
    sp.add_argument("query", help="搜索关键词")
    sp.add_argument("--limit", type=int, default=15, help="最大结果数 (默认 15)")
    sp.add_argument(
        "--sources",
        help="数据源 (逗号分隔): bing,bing-news,hn,reddit,google-news,bilibili,twitter",
    )
    sp.add_argument("--twitter", action="store_true", help="启用 Twitter 搜索 (需 TWITTERAPI_IO_KEY)")
    sp.add_argument("--verify", action="store_true", help="启用 DeepSeek AI 评分 (需 DEEPSEEK_API_KEY)")
    sp.add_argument("--json", action="store_true", help="输出原始 JSON")
    args = parser.parse_args()

    # 解析数据源
    sources = None
    if args.sources:
        sources = [s.strip() for s in args.sources.split(",")]

    # 如果 --twitter 标志或 sources 中包含 twitter，自动包含
    use_twitter = args.twitter or (sources and "twitter" in sources)

    # 执行搜索
    print(f"🔍 搜索: \"{args.query}\"", file=sys.stderr)
    print("", file=sys.stderr)

    data = search_all(
        query=args.query,
        sources=sources,
        use_twitter=use_twitter,
        use_verify=args.verify,
        limit=args.limit,
    )

    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(render_markdown(data))


if __name__ == "__main__":
    main()
