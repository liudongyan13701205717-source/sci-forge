"""联网工具（移植自 OpenCode 官方 webfetch/websearch 语义）。

对齐 `packages/core/src/tool/plugin/{webfetch,websearch}.ts`：
- webfetch：url/format/timeout；format ∈ text|markdown|html，默认 markdown。
  HTML→Markdown 轻量转换（标题/链接/列表/代码/强调），非 HTML 内容原样。
- websearch：query → [{url, title, snippet}]。官方用 Exa（需 key）；本实现
  用 DuckDuckGo HTML 端点免 key 兜底，留 `provider` 字段便于将来接 Exa/Brave。
纯标准库；SCI_FORGE_OFFLINE=1 优雅降级。
"""

from __future__ import annotations

import html
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

_USER_AGENT = ("Mozilla/5.0 (compatible; sciforge-agent/0.1; research workbench)")
_MAX_BYTES = 2 * 1024 * 1024  # 2MB
_TIMEOUT = 30
_MAX_TIMEOUT = 120
_FORMATS = ("text", "markdown", "html")

_TAG_SCRIPT = re.compile(r"<(script|style|noscript)\b[^>]*>.*?</\1>", re.I | re.S)


def _offline() -> bool:
    return os.environ.get("SCI_FORGE_OFFLINE") == "1"


def _get(url: str, timeout: int) -> tuple[int, str, bytes, str]:
    """GET → (status, content_type, body, final_url)；非 2xx 抛 HTTPError。"""
    req = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT,
                                               "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=min(max(int(timeout), 5), _MAX_TIMEOUT)) as resp:
        return (resp.status, resp.headers.get("Content-Type", ""),
                resp.read(_MAX_BYTES + 1)[:_MAX_BYTES], resp.geturl())


# ---------- HTML → Markdown（轻量转换） ----------

_BLOCK = re.compile(
    r"<(?P<tag>h[1-6]|p|li|tr|br|div|section|article|blockquote|pre)\b[^>]*>",
    re.I)


def _inline_md(s: str) -> str:
    """行内元素：a → [text](href)，strong/b → **，em/i → *，code → `。"""
    s = re.sub(r"<a\b[^>]*href=[\"']([^\"']+)[\"'][^>]*>(.*?)</a>",
               lambda m: f"[{m.group(2)}]({m.group(1)})", s, flags=re.I | re.S)
    s = re.sub(r"<(strong|b)\b[^>]*>(.*?)</\1>", r"**\2**", s, flags=re.I | re.S)
    s = re.sub(r"<(em|i)\b[^>]*>(.*?)</\1>", r"*\2*", s, flags=re.I | re.S)
    s = re.sub(r"<code\b[^>]*>(.*?)</code>", r"`\1`", s, flags=re.I | re.S)
    return s


def html_to_markdown(body: str) -> str:
    """HTML → Markdown（标题/链接/列表/引用/代码块/段落）。"""
    s = _TAG_SCRIPT.sub(" ", body)
    s = re.sub(r"<head\b.*?</head>", " ", s, flags=re.I | re.S)
    # 代码块保整体
    s = re.sub(r"<pre\b[^>]*>\s*<code\b[^>]*>(.*?)</code>\s*</pre>",
               lambda m: "\n```\n" + html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip()
               + "\n```\n", s, flags=re.I | re.S)
    s = re.sub(r"<pre\b[^>]*>(.*?)</pre>",
               lambda m: "\n```\n" + html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip()
               + "\n```\n", s, flags=re.I | re.S)
    # 标题
    for lvl in range(1, 7):
        s = re.sub(rf"<h{lvl}\b[^>]*>(.*?)</h{lvl}>",
                   lambda m: "\n\n" + "#" * lvl + " " + m.group(1).strip() + "\n\n",
                   s, flags=re.I | re.S)
    # 列表项 / 引用 / 表格行 / 段落
    s = re.sub(r"<li\b[^>]*>(.*?)</li>", lambda m: "\n- " + m.group(1).strip(), s, flags=re.I | re.S)
    s = re.sub(r"<blockquote\b[^>]*>(.*?)</blockquote>",
               lambda m: "\n> " + re.sub(r"<[^>]+>", " ", m.group(1)).strip() + "\n\n",
               s, flags=re.I | re.S)
    s = re.sub(r"<tr\b[^>]*>(.*?)</tr>", lambda m: "\n| " +
               " | ".join(re.findall(r"<t[dh]\b[^>]*>(.*?)</t[dh]>", m.group(1), re.I | re.S))
               + " |", s, flags=re.I | re.S)
    s = re.sub(r"<(p|div|br)\b[^>]*>", "\n\n", s, flags=re.I)
    s = re.sub(r"</(p|div|section|article|table|ul|ol)>", "\n\n", s, flags=re.I)
    s = _inline_md(s)
    s = re.sub(r"<[^>]+>", " ", s)  # 剩余标签剥掉
    s = html.unescape(s)
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in s.splitlines()]
    out = "\n".join(ln for ln in lines if ln)
    return re.sub(r"\n{3,}", "\n\n", out).strip()


def _html_to_text(body: str) -> str:
    s = _TAG_SCRIPT.sub(" ", body)
    s = re.sub(r"<(br|/p|/div|/li|/h[1-6]|/tr)[^>]*>", "\n", s, flags=re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s)
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in s.splitlines()]
    return "\n".join(ln for ln in lines if ln)


def fetch_url(url: str, timeout: int = _TIMEOUT, format: str = "markdown") -> dict[str, Any]:
    """抓取 http(s) URL，按 format 返回 markdown/text/html（默认 markdown）。"""
    url = str(url or "").strip()
    if _offline():
        return {"ok": False, "error": "离线模式（SCI_FORGE_OFFLINE=1）"}
    fmt = str(format or "markdown").strip().lower()
    if fmt not in _FORMATS:
        return {"ok": False, "error": f"format 须为 {'/'.join(_FORMATS)}，得到: {fmt}"}
    scheme = urllib.parse.urlparse(url).scheme.lower()
    if scheme not in ("http", "https") or not url:
        return {"ok": False, "error": f"仅支持 http/https URL，得到: {url[:80]}"}
    try:
        status, ctype, body, final_url = _get(url, timeout)
    except urllib.error.HTTPError as e:
        return {"ok": False, "error": f"HTTP {e.code}: {url[:100]}"}
    except (urllib.error.URLError, OSError, ValueError) as e:
        return {"ok": False, "error": f"{type(e).__name__}: {str(e)[:120]}"}
    ctype_main = ctype.split(";")[0].strip().lower()
    is_html = "html" in ctype_main or ctype_main in ("", "application/xhtml+xml")
    if fmt == "html":
        if not is_html and not ("xml" in ctype_main or "text/" in ctype_main):
            return {"ok": False, "error": f"非文本内容: {ctype_main or '未知'}"}
        content = body.decode("utf-8", errors="replace")
    elif ("text/" in ctype_main or "json" in ctype_main or "xml" in ctype_main
          or "javascript" in ctype_main) and not is_html:
        content = body.decode("utf-8", errors="replace")
    elif is_html:
        page = body.decode("utf-8", errors="replace")
        content = page if fmt == "html" else (
            html_to_markdown(page) if fmt == "markdown" else _html_to_text(page))
    else:
        return {"ok": False, "error": f"不支持的内容类型: {ctype_main or '未知'}",
                "content_type": ctype_main}
    return {"ok": True, "url": url, "final_url": final_url, "status": status,
            "content_type": ctype_main, "format": fmt, "bytes": len(body),
            "truncated": len(body) >= _MAX_BYTES, "text": content}


# ---------- websearch（DDG 免 key 兜底） ----------

_DDGO = "https://html.duckduckgo.com/html/?q="
_A_RE = re.compile(r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>', re.S)
_SNIP_RE = re.compile(r'class="result__snippet"[^>]*>(.*?)</a>', re.S)
_TAG = re.compile(r"<[^>]+>")


def _clean(s: str) -> str:
    return re.sub(r"[ \t]+", " ", html.unescape(_TAG.sub("", s or ""))).strip()


def _ddg_url(href: str) -> str:
    if "duckduckgo.com/l/" in href and "uddg=" in href:
        q = urllib.parse.urlparse(href).query
        u = urllib.parse.parse_qs(q).get("uddg", [""])[0]
        return urllib.parse.unquote(u) if u else href
    return href


def search_web(query: str, limit: int = 8) -> dict[str, Any]:
    """通用网页搜索 → [{title, url, snippet}]（provider=duckduckgo 免 key 兜底）。"""
    query = str(query or "").strip()
    if not query:
        return {"ok": False, "error": "查询为空"}
    if _offline():
        return {"ok": False, "error": "离线模式（SCI_FORGE_OFFLINE=1）"}
    limit = max(1, min(int(limit or 8), 20))
    try:
        _, _, body, _ = _get(_DDGO + urllib.parse.quote_plus(query), _TIMEOUT)
    except urllib.error.HTTPError as e:
        return {"ok": False, "error": f"搜索请求 HTTP {e.code}"}
    except (urllib.error.URLError, OSError, ValueError) as e:
        return {"ok": False, "error": f"{type(e).__name__}: {str(e)[:120]}"}
    page = body.decode("utf-8", errors="replace")
    links = _A_RE.findall(page)
    snippets = [_clean(m) for m in _SNIP_RE.findall(page)]
    results: list[dict[str, Any]] = []
    for i, (href, title) in enumerate(links[:limit]):
        t = _clean(title)
        if not t:
            continue
        results.append({"title": t, "url": _ddg_url(html.unescape(href)),
                        "snippet": snippets[i] if i < len(snippets) else ""})
    return {"ok": True, "query": query, "provider": "duckduckgo",
            "results": results, "count": len(results)}
