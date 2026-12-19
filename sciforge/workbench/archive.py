"""T27 科研核心深化：CSL JSON 导入 / 统一档案检索 / 结题报告 / 文献合并。

全部纯函数、零依赖、离线可用（数据由调用方传入）。
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from sciforge.workbench.bibtex_import import parse_bibtex

# ---------- A1: CSL JSON 导入 ----------

_CSL_TYPES = {"article-journal": "article", "paper-conference": "inproceedings",
              "book": "book", "thesis": "phdthesis", "report": "techreport",
              "webpage": "misc", "post-weblog": "misc", "chapter": "incollection"}


def _csl_names(v: Any) -> str:
    if isinstance(v, list):
        parts = []
        for n in v:
            if isinstance(n, dict):
                fam = n.get("family", "")
                giv = n.get("given", "")
                parts.append(f"{fam}, {giv}".strip(", "))
            else:
                parts.append(str(n))
        return " and ".join(p for p in parts if p)
    return str(v or "")


def import_csl_json(csl_text: str) -> dict[str, Any]:
    """Zotero CSL JSON（数组或单个对象）→ 文献卡片（与 bibtex_import 同构）。"""
    csl_text = str(csl_text or "").strip()
    if not csl_text:
        return {"ok": False, "error": "CSL JSON 内容为空"}
    try:
        data = json.loads(csl_text)
    except json.JSONDecodeError as e:
        return {"ok": False, "error": f"JSON 解析失败: {e}"}
    items = data if isinstance(data, list) else [data]
    cards: list[dict[str, Any]] = []
    for it in items:
        if not isinstance(it, dict):
            continue
        title = str(it.get("title") or "").strip()
        if not title:
            continue
        itype = _CSL_TYPES.get(str(it.get("type", "misc")), "misc")
        venue = ""
        cont = it.get("container-title")
        if isinstance(cont, list):
            venue = str(cont[0]) if cont else ""
        elif cont:
            venue = str(cont)
        issued = it.get("issued") or {}
        dp = issued.get("date-parts") if isinstance(issued, dict) else None
        year = ""
        if dp and isinstance(dp, list) and dp[0]:
            year = str(dp[0][0])
        ids = it.get("id") or it.get("DOI") or ""
        key = re.sub(r"[^a-zA-Z0-9._-]", "", str(ids))[:40] or f"csl{len(cards) + 1}"
        cards.append({
            "key": key, "type": itype, "title": title,
            "authors": _csl_names(it.get("author")), "year": year,
            "venue": venue, "doi": str(it.get("DOI") or ""),
            "bibtex": "",  # CSL 无原始 bib；由 litCardToBibtex 兜底
            "url": str(it.get("URL") or ""),
        })
    if not cards:
        return {"ok": False, "error": "未解析出含 title 的条目"}
    return {"ok": True, "count": len(cards), "cards": cards}


def import_any_format(text: str) -> dict[str, Any]:
    """自动识别 .bib / CSL JSON → 卡片（统一导入入口）。"""
    t = str(text or "").strip()
    if not t:
        return {"ok": False, "error": "内容为空"}
    if t.startswith(("[", "{")):
        r = import_csl_json(t)
        if r.get("ok"):
            return r
    r = parse_bibtex(t)
    if r.get("ok"):
        return r
    if t.startswith(("[", "{")):
        return import_csl_json(t)  # 已失败过，返回其错误
    return {"ok": False, "error": "无法识别格式（既非 BibTeX 也非 CSL JSON）"}


# ---------- A2: 统一档案检索 ----------

def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", str(s or "")).strip().lower()


def archive_search(query: str, sessions: list, projects: list,
                   lit_cards: list, skills: list,
                   limit: int = 30) -> dict[str, Any]:
    """跨四类存储统一检索 → [{kind, title, snippet, source, ts}]。

    sessions/projects: [{name, messages|timeline: [{text|name, ts}]}]；
    lit_cards: [{title, authors, year, venue}]；skills: [{name, description}]。
    """
    q = _norm(query)
    if not q:
        return {"ok": False, "error": "查询为空"}
    hits: list[dict[str, Any]] = []

    def snip(text: str) -> str:
        low = _norm(text)
        i = low.find(q)
        if i < 0:
            return text[:80]
        return ("…" if i > 20 else "") + text[max(0, i - 20):i + 60] + "…"

    for s in sessions or []:
        for m in (s.get("messages") or []):
            text = str(m.get("text") or m.get("result") or "")
            if q in _norm(text):
                hits.append({"kind": "session", "title": s.get("name", ""),
                             "snippet": snip(text), "source": s.get("name", ""),
                             "ts": m.get("ts", "")})
    for p in projects or []:
        for m in (p.get("timeline") or []):
            text = str(m.get("text") or m.get("result") or m.get("name") or "")
            if q in _norm(text):
                hits.append({"kind": "project", "title": p.get("name", ""),
                             "snippet": snip(text), "source": p.get("name", ""),
                             "ts": m.get("ts", "")})
    for c in lit_cards or []:
        blob = " ".join(str(c.get(k, "")) for k in ("title", "authors", "venue", "doi"))
        if q in _norm(blob):
            hits.append({"kind": "literature", "title": c.get("title", ""),
                         "snippet": blob[:100], "source": "文献卡片库",
                         "ts": str(c.get("year", ""))})
    for sk in skills or []:
        blob = f"{sk.get('name', '')} {sk.get('description', '')}"
        if q in _norm(blob):
            hits.append({"kind": "skill", "title": sk.get("name", ""),
                         "snippet": str(sk.get("description", ""))[:100],
                         "source": "Skill 库", "ts": ""})
    total = len(hits)
    return {"ok": True, "query": query, "hits": hits[:max(1, int(limit))],
            "total": total}


# ---------- A3: 结题报告 ----------

def build_project_report(project: dict) -> dict[str, Any]:
    """课题 → 结题报告骨架 Markdown（timeline 汇总 + 文献 + 验证率）。"""
    name = str(project.get("name") or project.get("project_id") or "未命名课题")
    data = project.get("data") or {}
    timeline = data.get("timeline") or []
    if not timeline:
        return {"ok": False, "error": f"课题「{name}」时间线为空，无可汇总内容"}
    tools: dict[str, int] = {}
    ok_n = fail_n = 0
    user_msgs: list[str] = []
    for m in timeline:
        if m.get("t") == "tool":
            tools[m.get("name", "(unknown)")] = tools.get(m.get("name", ""), 0) + 1
            if m.get("ok") is True:
                ok_n += 1
            elif m.get("ok") is False:
                fail_n += 1
        elif m.get("t") == "user":
            t = str(m.get("text", "")).strip()
            if t:
                user_msgs.append(t[:120])
    runs = ok_n + fail_n
    rate = f"{ok_n / runs * 100:.0f}%" if runs else "—"
    top = sorted(tools.items(), key=lambda kv: -kv[1])[:8]
    lines = [
        f"# 结题报告：{name}",
        "",
        f"- 时间线条目：{len(timeline)}（工具调用 {runs} 次，验证通过率 {rate}）",
        "- 研究问题（用户输入摘要）：",
    ]
    lines += [f"  {i + 1}. {t}" for i, t in enumerate(user_msgs[:5])] or ["  （无）"]
    lines += ["", "## 工具使用", ""]
    lines += [f"- `{n}` × {c}" for n, c in top] or ["- （无工具调用）"]
    if fail_n:
        lines += ["", f"> ⚠ {fail_n} 次工具调用未通过，建议复核对应环节。"]
    lines += ["", "## 产出清单", "", "（由 agent 按时间线补全：报告/代码/图表交付物）"]
    md = "\n".join(lines)
    out_dir = Path.home() / ".sciforge-desktop" / "tool-output"
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
        out = out_dir / f"report-{re.sub(r'[^a-zA-Z0-9_-]', '', name)[:30] or 'project'}.md"
        out.write_text(md, encoding="utf-8")
        path = str(out).replace("\\", "/")
    except OSError:
        path = ""
    return {"ok": True, "markdown": md, "path": path,
            "stats": {"timeline": len(timeline), "tool_runs": runs,
                      "pass_rate": rate, "tools_used": len(tools)}}


# ---------- A4: 文献合并 ----------

def _title_key(t: str) -> str:
    return re.sub(r"[^a-z0-9]", "", _norm(t))[:60]


def lit_merge(cards: list) -> dict[str, Any]:
    """文献卡片去重合并：DOI 相同或标题归一化相同视为同条；信息取并集。"""
    if not cards:
        return {"ok": False, "error": "卡片列表为空"}
    by_doi: dict[str, dict] = {}
    by_title: dict[str, dict] = {}
    merged: list[dict] = []
    dup = 0
    for raw in cards:
        c = dict(raw)
        doi = _norm(c.get("doi", ""))
        tk = _title_key(c.get("title", ""))
        hit = None
        if doi and doi in by_doi:
            hit = by_doi[doi]
        elif tk and tk in by_title:
            hit = by_title[tk]
        if hit is not None:
            dup += 1
            for k, v in c.items():
                if (not hit.get(k)) and v:
                    hit[k] = v
            continue
        merged.append(c)
        if doi:
            by_doi[doi] = c
        if tk:
            by_title[tk] = c
    return {"ok": True, "count": len(merged), "duplicates": dup, "cards": merged}
