"""联网搜索封装：必应（Bing）搜索结果页解析 —— 国内网络可用、免 API Key。

设计要点：
- 用 httpx 抓取 cn.bing.com/search 结果页，lxml 解析标题/链接/摘要；
- 搜索放入线程池执行，整体 15 秒超时，避免阻塞事件循环；
- 任何异常/超时/无结果 → 返回空列表，上层降级为普通对话（绝不打断聊天）；
- 搜索结果仅用于本次对话的模型上下文与前端来源展示，不写入数据库。

说明：本实现解析公开搜索结果页，面向教学/演示场景；
生产环境建议替换为官方搜索 API（Bing Web Search API、Tavily、Serper 等）。
"""

import asyncio
import logging
import re

import httpx
from lxml import html as lxml_html
from starlette.concurrency import run_in_threadpool

logger = logging.getLogger(__name__)

SEARCH_TIMEOUT_SECONDS = 15
MAX_RESULTS = 5

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}


def _sync_search(query: str) -> list[dict]:
    """同步抓取并解析必应搜索结果（在线程池中调用）。"""
    params = {"q": query, "count": MAX_RESULTS + 3}
    with httpx.Client(timeout=12, headers=_HEADERS, follow_redirects=True) as client:
        resp = client.get("https://cn.bing.com/search", params=params)
        resp.raise_for_status()

    doc = lxml_html.fromstring(resp.text)
    results: list[dict] = []
    for item in doc.xpath("//li[contains(@class, 'b_algo')]"):
        anchors = item.xpath(".//h2/a")
        if not anchors:
            continue
        title = (anchors[0].text_content() or "").strip()
        link = (anchors[0].get("href") or "").strip()
        if not title or not link.startswith("http"):
            continue

        paragraphs = item.xpath(".//p")
        if not paragraphs:
            paragraphs = item.xpath(".//div[contains(@class, 'b_caption')]")
        snippet = re.sub(
            r"\s+", " ", " ".join((p.text_content() or "").strip() for p in paragraphs)
        ).strip()

        results.append(
            {"title": title[:120], "url": link, "snippet": snippet[:300]}
        )
        if len(results) >= MAX_RESULTS:
            break
    return results


async def web_search(query: str) -> list[dict]:
    """异步联网搜索；失败/超时返回 []（降级，不向上抛异常）。"""
    try:
        results = await asyncio.wait_for(
            run_in_threadpool(_sync_search, query),
            timeout=SEARCH_TIMEOUT_SECONDS,
        )
        logger.info("联网搜索「%s」返回 %d 条结果", query[:40], len(results))
        return results
    except Exception as exc:  # noqa: BLE001 — 搜索失败必须降级而非中断聊天
        logger.warning("联网搜索失败（降级为普通对话）: %s", exc)
        return []


def build_search_context(results: list[dict]) -> str:
    """把搜索结果组装为带引用指令的 system 上下文（注入本次模型请求，不落库）。"""
    lines = [
        "你是一个有用的助手。以下是与用户问题相关的联网搜索结果，请结合这些结果回答，"
        "并在文中相关位置用 [1][2] 等编号标注引用的来源。若结果不足以回答，请说明情况并基于你自己的知识回答。",
        "",
    ]
    for i, r in enumerate(results, 1):
        lines.append(f"[{i}] 标题：{r['title']}")
        lines.append(f"    网址：{r['url']}")
        lines.append(f"    摘要：{r['snippet']}")
        lines.append("")
    return "\n".join(lines)