"""BibTeX 解析导入（T26-1）：Zotero/文献管理器导出的 .bib → 文献卡片。

自写解析器（零依赖）：@type{key, field = {value} | field = "value" | field = number}，
支持跨行花括号字段、%% 注释行、BOM。输出卡片与桌面文献库（state.litCards）同构。
"""

from __future__ import annotations

import re
from typing import Any

_ENTRY_HEAD = re.compile(r"@(\w+)\s*\{\s*([^,\s]+)\s*,", re.I)
_FIELD = re.compile(r"(\w+)\s*=\s*", re.I)


def _unbrace(s: str) -> str:
    s = s.strip()
    if s.startswith("{") and s.endswith("}"):
        s = s[1:-1]
    # 展示值剥内层保护花括号（如 Sparse {Transformers} → Sparse Transformers）
    s = s.replace("{", "").replace("}", "")
    return re.sub(r"\s+", " ", s).strip()


def _split_entries(text: str) -> list[tuple[str, str, str]]:
    """→ [(type, key, body)]；容忍嵌套花括号。"""
    text = text.replace("﻿", "").replace("﻿", "")
    entries: list[tuple[str, str, str]] = []
    i = 0
    n = len(text)
    while i < n:
        m = _ENTRY_HEAD.search(text, i)
        if not m:
            break
        etype, key = m.group(1).lower(), m.group(2)
        depth = 1
        j = m.end()
        while j < n and depth > 0:
            if text[j] == "{":
                depth += 1
            elif text[j] == "}":
                depth -= 1
            j += 1
        entries.append((etype, key, text[m.end():j - 1]))
        i = j
    return entries


def _parse_fields(body: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    i = 0
    n = len(body)
    while i < n:
        m = _FIELD.search(body, i)
        if not m:
            break
        name = m.group(1).lower()
        j = m.end()
        while j < n and body[j] in " \t":
            j += 1
        if j < n and body[j] == "{":
            depth = 1
            k = j + 1
            while k < n and depth > 0:
                if body[k] == "{":
                    depth += 1
                elif body[k] == "}":
                    depth -= 1
                k += 1
            value = body[j + 1:k - 1]
            i = k
        elif j < n and body[j] == '"':
            k = body.find('"', j + 1)
            k = n if k == -1 else k
            value = body[j + 1:k]
            i = k + 1
        else:
            k = j
            while k < n and body[k] != ",":
                k += 1
            value = body[j:k]
            i = k
        fields[name] = _unbrace(value)
        # 跳到下一个逗号
        nxt = body.find(",", i)
        i = nxt + 1 if nxt != -1 else n
    return fields


def _first(s: str) -> str:
    return (s or "").split(" and ")[0].strip()


def parse_bibtex(text: str) -> dict[str, Any]:
    """BibTeX 文本 → [{key, type, title, authors, year, venue, doi, bibtex}]。"""
    text = str(text or "")
    if not text.strip():
        return {"ok": False, "error": "BibTeX 内容为空"}
    cards: list[dict[str, Any]] = []
    for etype, key, body in _split_entries(text):
        f = _parse_fields(body)
        title = f.get("title", "")
        if not title:
            continue
        authors = f.get("author", "")
        year = f.get("year", "")
        venue = f.get("journal") or f.get("booktitle") or f.get("publisher", "")
        cards.append({
            "key": key, "type": etype, "title": title,
            "authors": authors, "year": year, "venue": venue,
            "doi": f.get("doi", ""), "bibtex": f"@{etype}{{{key},\n{body.strip()}\n}}",
        })
    if not cards:
        return {"ok": False, "error": "未解析出任何含 title 的条目（检查 .bib 格式）"}
    return {"ok": True, "count": len(cards), "cards": cards}


def import_bibtex(bibtex_text: str) -> dict[str, Any]:
    """导入入口（与 parse_bibtex 同；语义命名供 MCP 工具）。"""
    return parse_bibtex(bibtex_text)
