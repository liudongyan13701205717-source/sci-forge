"""跨会话搜索（与桌面端 bridge.searchAll 同构）。

纯 MCP 环境无桌面会话库（~/.sciforge-desktop/sessions 不存在）时，
返回 ok=True 且 hits 为空并附 note——不报错，能力存在但无数据。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _sessions_dir() -> Path:
    return Path.home() / ".sciforge-desktop" / "sessions"


def search_sessions(query: str, limit: int = 50) -> dict[str, Any]:
    """大小写不敏感匹配会话库里的 user/assistant/tool 条目。"""
    query = (query or "").strip()
    if not query:
        return {"ok": False, "error": "查询为空"}
    q = query.lower()
    d = _sessions_dir()
    if not d.exists():
        return {"ok": True, "query": query, "hits": [], "total": 0,
                "note": "无桌面会话库（~/.sciforge-desktop/sessions 不存在）"}
    hits: list[dict[str, Any]] = []
    total = 0
    for p in sorted(d.glob("*.json")):
        try:
            doc = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        for m in doc.get("data", {}).get("messages", []):
            text = str(m.get("text") or m.get("result")
                       or json.dumps(m.get("args", ""), ensure_ascii=False, default=str))
            if q in text.lower():
                total += 1
                if len(hits) < limit:
                    pos = text.lower().find(q)
                    snippet = text[max(0, pos - 30):pos + 60].replace("\n", " ")
                    hits.append({
                        "session_id": doc.get("session_id", p.stem),
                        "session_name": doc.get("name", ""),
                        "t": m.get("t", ""),
                        "snippet": ("…" if pos > 30 else "") + snippet + "…",
                    })
    return {"ok": True, "query": query, "hits": hits, "total": total}
