"""联网抓取与通用搜索（agent 常用能力，零依赖、免 key）。

web_fetch：任意 http(s) URL → 正文文本（HTML 剥标签）。
web_search：DuckDuckGo HTML 端点（无需 API key），解析前 N 条结果。
SCI_FORGE_OFFLINE=1 时返回 ok=False（与 science 层降级语义一致）。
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
_MAX_BYTES = 2_097_152  # 2MB
_TIMEOUT = 30

_TAG_SCRIPT = re.compile(r"<(script|style)\b[^>]*>.*?</\1>", re.I | re.S)
_TAG_ANY = re.compile(r"<[^>]+>")
_WS = re.compile(r"[ \t\r\f\v]+")


def _offline() -> bool:
    return os.environ.get("SCI_FORGE_OFFLINE") == "1"


def _get(url: str, timeout: int) -> tuple[int, str, bytes]:
    """GET → (status, content_type, body)；非 2xx 抛 HTTPError。"""
    req = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
    with urllib.request.urlopen(req, timeout=min(max(int(timeout or _TIMEOUT), 5), 60)) as resp:
        return (resp.status, resp.headers.get("Content-Type", ""),
                resp.read(_MAX_BYTES + 1)[:_MAX_BYTES])


def _html_to_text(body: bytes) -> str:
    """剥 script/style/标签 → 可读文本（保行结构）。"""
    s = body.decode("utf-8", errors="replace")
    s = _TAG_SCRIPT.sub(" ", s)
    s = re.sub(r"<(br|/p|/div|/li|/h[1-6]|/tr)[^>]*>", "\n", s, flags=re.I)
    s = _TAG_ANY.sub(" ", s)
    s = html.unescape(s)
    lines = [_WS.sub(" ", ln).strip() for ln in s.splitlines()]
    return "\n".join(ln for ln in lines if ln)


def fetch_url(url: str, timeout: int = _TIMEOUT) -> dict[str, Any]:
    """抓取 http(s) URL → 文本（HTML 剥标签；JSON/纯文本原样）。"""
    url = str(url or "").strip()
    if _offline():
        return {"ok": False, "error": "离线模式（SCI_FORGE_OFFLINE=1）"}
    scheme = urllib.parse.urlparse(url).scheme.lower()
    if scheme not in ("http", "https") or not url:
        return {"ok": False, "error": f"仅支持 http/https URL，得到: {url[:80]}"}
    try:
        status, ctype, body = _get(url, timeout)
    except urllib.error.HTTPError as e:
        return {"ok": False, "error": f"HTTP {e.code}: {url[:100]}"}
    except (urllib.error.URLError, OSError, ValueError) as e:
        return {"ok": False, "error": f"{type(e).__name__}: {str(e)[:120]}"}
    ctype_main = ctype.split(";")[0].strip().lower()
    if "html" in ctype_main or ctype_main in ("", "application/xhtml+xml"):
        text = _html_to_text(body)
    elif ("text/" in ctype_main or "json" in ctype_main or "xml" in ctype_main
          or "javascript" in ctype_main):
        text = body.decode("utf-8", errors="replace")
    else:
        return {"ok": False, "error": f"不支持的内容类型: {ctype_main or '未知'}",
                "content_type": ctype_main}
    return {"ok": True, "url": url, "status": status, "content_type": ctype_main,
            "bytes": len(body), "truncated": len(body) >= _MAX_BYTES, "text": text}


_DDGO = "https://html.duckduckgo.com/html/?q="
_A_RE = re.compile(r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>', re.S)
_SNIP_RE = re.compile(r'class="result__snippet"[^>]*>(.*?)</a>', re.S)
_TAG = re.compile(r"<[^>]+>")


def _clean(s: str) -> str:
    return _WS.sub(" ", html.unescape(_TAG.sub("", s or ""))).strip()


def _ddg_url(href: str) -> str:
    """DuckDuckGo 重定向链接 → 真实 URL（uddg 参数）。"""
    if "duckduckgo.com/l/" in href and "uddg=" in href:
        q = urllib.parse.urlparse(href).query
        u = urllib.parse.parse_qs(q).get("uddg", [""])[0]
        return urllib.parse.unquote(u) if u else href
    return href


def search_web(query: str, limit: int = 8) -> dict[str, Any]:
    """通用网页搜索（DuckDuckGo HTML，免 key）→ [{title, url, snippet}]。"""
    query = str(query or "").strip()
    if not query:
        return {"ok": False, "error": "查询为空"}
    if _offline():
        return {"ok": False, "error": "离线模式（SCI_FORGE_OFFLINE=1）"}
    limit = max(1, min(int(limit or 8), 20))
    try:
        _, _, body = _get(_DDGO + urllib.parse.quote_plus(query), _TIMEOUT)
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
    return {"ok": True, "query": query, "engine": "duckduckgo",
            "results": results, "count": len(results)}
