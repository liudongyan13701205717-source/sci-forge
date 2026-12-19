"""T28 真实世界科研工具集：开题/实验/写作投稿/真实接入。

全部零依赖（除 arxiv/zotero 走 urllib 真实网络，失败优雅降级）。
用户数据落盘 ~/.sciforge-desktop/（hypotheses/experiments/deadlines）。
"""

from __future__ import annotations

import csv
import html
import io
import json
import re
import time
import urllib.parse
import urllib.request
from datetime import date, datetime
from pathlib import Path
from typing import Any

from sciforge.workbench.archive import _norm, _title_key, archive_search, lit_merge  # noqa: F401

_DATA_DIR = Path.home() / ".sciforge-desktop"


def _store(name: str) -> Path:
    return _DATA_DIR / name


def _load_json(name: str, default: Any) -> Any:
    try:
        return json.loads(_store(name).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def _save_json(name: str, data: Any) -> dict[str, Any] | None:
    try:
        _store(name).parent.mkdir(parents=True, exist_ok=True)
        _store(name).write_text(json.dumps(data, ensure_ascii=False, indent=1),
                                encoding="utf-8")
        return None
    except OSError as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}


# ---------- A1: 开题编排 ----------

def research_pipeline(topic: str, corpus: dict | None = None) -> dict[str, Any]:
    """topic + 本地语料 → 研究简报（现状/代表文献/缺口/建议工具链/排期骨架）。

    corpus: {lit_cards: [...], notes: [str]}（可选，来自文献库与会话摘录）。
    """
    topic = str(topic or "").strip()
    if not topic:
        return {"ok": False, "error": "topic 为空"}
    corpus = corpus or {}
    cards = corpus.get("lit_cards") or []
    notes = corpus.get("notes") or []
    kw = set(re.findall(r"[a-zA-Z]{3,}|[\u4e00-\u9fff]{2,6}", _norm(topic)))
    scored = []
    for c in cards:
        blob = _norm(" ".join(str(c.get(k, "")) for k in ("title", "authors", "venue")))
        hit = sum(1 for k in kw if k in blob)
        if hit:
            scored.append((hit, c))
    scored.sort(key=lambda x: -x[0])
    top = [c for _, c in scored[:8]]
    search = archive_search(topic, [], [], cards, [])
    years = sorted({str(c.get("year")) for c in top if c.get("year")})
    coverage = (f"{years[0]}–{years[-1]}" if len(years) > 1 else (years[0] if years else "—"))
    brief = {
        "topic": topic,
        "corpus_size": len(cards),
        "top_papers": [{"title": c.get("title", ""), "year": c.get("year", ""),
                        "doi": c.get("doi", "")} for c in top],
        "year_coverage": coverage,
        "gaps": [
            "语料中与主题直接相关的文献仅 %d 篇，需补充检索" % len(top) if len(top) < 5
            else "代表文献较充分，可进入方法对比阶段",
            "建议用 /plan 建立里程碑并用 lean_check 形式化核心命题（如适用）",
        ],
        "suggested_tools": ["science_search", "recommend_papers", "research_plan",
                            "bibtex_import", "gantt_plan", "hypothesis_update"],
        "notes_count": len(notes),
        "query_hits": search.get("total", 0),
    }
    return {"ok": True, "brief": brief}


# ---------- A2: 引文提取 ----------

_REF_LINE = re.compile(r"^\s*\[?(\d{1,3})\]?\s+(.{20,})$")


def citation_extract(text: str) -> dict[str, Any]:
    """从论文文本（含 References 段）提取结构化引文。"""
    text = str(text or "")
    if not text.strip():
        return {"ok": False, "error": "文本为空"}
    m = re.search(r"References|参考文献", text, re.I)
    seg = text[m.start():] if m else text
    cards: list[dict[str, Any]] = []
    for line in seg.split("\n"):
        lm = _REF_LINE.match(line.strip())
        if not lm:
            continue
        body = lm.group(2)
        ym = re.search(r"\b(19|20)\d{2}\b", body)
        parts = [p.strip() for p in re.split(r"\.\s+", body) if p.strip()]
        title = max(parts[:3], key=len) if parts else body[:80]
        if len(title) < 8:
            continue
        cards.append({"key": f"ref{lm.group(1)}", "type": "article",
                      "title": title, "authors": "",
                      "year": ym.group(0) if ym else "", "venue": "", "doi": "",
                      "raw": body[:200]})
    if not cards:
        return {"ok": False, "error": "未识别出编号引文行（需 [n] 开头的 References 段）"}
    merged = lit_merge(cards)
    return {"ok": True, "count": merged["count"], "duplicates": merged["duplicates"],
            "cards": merged["cards"]}


# ---------- A3: 重合检测 ----------

def _grams(s: str, n: int = 3) -> set[str]:
    words = re.findall(r"[a-z0-9]+|[\u4e00-\u9fff]", _norm(s))
    return {" ".join(words[i:i + n]) for i in range(len(words) - n + 1)}


def text_overlap(a: str, b: str) -> dict[str, Any]:
    """两段文本 3-gram Jaccard / Dice + 公共片段数（重复率自查）。"""
    a, b = str(a or ""), str(b or "")
    if not a.strip() or not b.strip():
        return {"ok": False, "error": "两段文本都需非空"}
    ga, gb = _grams(a), _grams(b)
    inter = ga & gb
    jac = len(inter) / len(ga | gb) if ga | gb else 0.0
    dice = 2 * len(inter) / (len(ga) + len(gb)) if (ga or gb) else 0.0
    return {"ok": True, "jaccard": round(jac, 3), "dice": round(dice, 3),
            "shared_grams": len(inter),
            "level": "高" if jac > 0.3 else "中" if jac > 0.1 else "低"}


# ---------- A4: 甘特排期 ----------

def gantt_plan(tasks: list, start: str = "") -> dict[str, Any]:
    """tasks: [{name, weeks, milestone?}] → 甘特网格（周为刻度，串行铺排）。"""
    if not tasks:
        return {"ok": False, "error": "tasks 为空"}
    begin = start or date.today().isoformat()
    try:
        cur = datetime.fromisoformat(begin).date()
    except ValueError:
        return {"ok": False, "error": f"start 日期无效: {start}"}
    grid: list[dict[str, Any]] = []
    total = 0
    for t in tasks:
        weeks = max(1, int(t.get("weeks", 1)))
        grid.append({"name": str(t.get("name", ""))[:40], "start_week": total,
                     "weeks": weeks, "milestone": bool(t.get("milestone")),
                     "start": cur.isoformat(),
                     "end": (cur.fromordinal(cur.toordinal() + weeks * 7 - 1)).isoformat()})
        total += weeks
        cur = cur.fromordinal(cur.toordinal() + weeks * 7)
    return {"ok": True, "start": begin, "total_weeks": total, "tasks": grid}


# ---------- A5: 假设追踪 ----------

def hypothesis_list() -> dict[str, Any]:
    data = _load_json("hypotheses.json", [])
    counts: dict[str, int] = {}
    try:
        lines = _store("experiments.jsonl").read_text(encoding="utf-8").splitlines()
    except OSError:
        lines = []
    for ln in lines:
        try:
            e = json.loads(ln)
        except json.JSONDecodeError:
            continue
        if isinstance(e, dict) and e.get("hid"):
            counts[e["hid"]] = counts.get(e["hid"], 0) + 1
    for h in data:
        if isinstance(h, dict):
            h["linked_experiments"] = counts.get(h.get("id", ""), 0)
    return {"ok": True, "count": len(data), "hypotheses": data}


def hypothesis_update(hid: str, statement: str = "", status: str = "",
                      evidence: str = "") -> dict[str, Any]:
    """登记/更新假设：status ∈ proposed|testing|supported|refuted。"""
    hid = str(hid or "").strip()
    if not hid:
        return {"ok": False, "error": "hid 为空"}
    data = _load_json("hypotheses.json", [])
    if not isinstance(data, list):
        data = []
    item = next((h for h in data if h.get("id") == hid), None)
    if item is None:
        item = {"id": hid, "statement": "", "status": "proposed", "evidence": [],
                "created": time.strftime("%Y-%m-%d")}
        data.append(item)
    if statement:
        item["statement"] = str(statement)[:500]
    if status:
        if status not in ("proposed", "testing", "supported", "refuted"):
            return {"ok": False, "error": "status 须为 proposed/testing/supported/refuted"}
        item["status"] = status
    if evidence:
        item.setdefault("evidence", []).append(
            {"text": str(evidence)[:300], "at": time.strftime("%Y-%m-%dT%H:%M:%SZ")})
    item["updated"] = time.strftime("%Y-%m-%dT%H:%M:%SZ")
    err = _save_json("hypotheses.json", data)
    if err:
        return err
    return {"ok": True, "hypothesis": item, "count": len(data)}


# ---------- B1: CSV 数据体检 ----------

def data_profile(csv_text: str) -> dict[str, Any]:
    """CSV 体检：列类型/缺失率/数值摘要/恒定列警告。"""
    text = str(csv_text or "").strip()
    if not text:
        return {"ok": False, "error": "CSV 内容为空"}
    try:
        rows = list(csv.reader(io.StringIO(text)))
    except csv.Error as e:
        return {"ok": False, "error": f"CSV 解析失败: {e}"}
    if len(rows) < 2:
        return {"ok": False, "error": "至少需要表头 + 1 行数据"}
    header = [h.strip() for h in rows[0]]
    body = [r for r in rows[1:] if any(c.strip() for c in r)]
    cols = []
    for i, name in enumerate(header):
        vals = [r[i].strip() if i < len(r) else "" for r in body]
        n = len(vals)
        missing = sum(1 for v in vals if v == "")
        nums = [float(v) for v in vals if re.fullmatch(r"-?\d+(\.\d+)?", v)]
        valid = n - missing
        kinds = "numeric" if (valid and len(nums) >= valid * 0.8) else "text"
        col: dict[str, Any] = {"column": name, "type": kinds, "missing": missing,
                               "missing_pct": round(missing / n * 100, 1) if n else 0}
        if kinds == "numeric" and nums:
            col.update({"min": min(nums), "max": max(nums),
                        "mean": round(sum(nums) / len(nums), 4),
                        "n": len(nums)})
        if len(set(vals)) == 1 and n > 1:
            col["warning"] = "恒定列"
        cols.append(col)
    return {"ok": True, "rows": len(body), "columns": len(header), "profile": cols,
            "warnings": [c["column"] for c in cols if c.get("warning")]}


# ---------- B2: 实验台账 ----------

def experiment_log(name: str, params: dict | None = None, result: str = "",
                   metrics: dict | None = None, hid: str = "") -> dict[str, Any]:
    """登记一次实验（追加 JSONL 台账；hid 关联假设）。"""
    name = str(name or "").strip()
    if not name:
        return {"ok": False, "error": "实验名为空"}
    entry = {"name": name, "params": params or {}, "result": str(result)[:500],
             "metrics": metrics or {}, "hid": str(hid or "").strip(),
             "at": time.strftime("%Y-%m-%dT%H:%M:%SZ")}
    try:
        f = _store("experiments.jsonl")
        f.parent.mkdir(parents=True, exist_ok=True)
        with f.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except OSError as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}
    return {"ok": True, "experiment": entry}


def experiment_list(name: str = "") -> dict[str, Any]:
    """实验台账列表（可按名过滤）。"""
    try:
        lines = _store("experiments.jsonl").read_text(encoding="utf-8").splitlines()
    except OSError:
        lines = []
    out = []
    for ln in lines:
        try:
            e = json.loads(ln)
        except json.JSONDecodeError:
            continue
        if not name or _norm(e.get("name", "")) == _norm(name):
            out.append(e)
    return {"ok": True, "count": len(out), "experiments": out[-50:]}


# ---------- B3: 表格转 LaTeX ----------

def df_to_latex(csv_text: str, caption: str = "", label: str = "") -> dict[str, Any]:
    """CSV → LaTeX booktabs 表格（论文排版一键生成）。"""
    prof = data_profile(csv_text)
    if not prof.get("ok"):
        return prof
    rows = list(csv.reader(io.StringIO(str(csv_text).strip())))
    header, body = rows[0], [r for r in rows[1:] if any(c.strip() for c in r)]
    colspec = "l" + "r" * (len(header) - 1) if len(header) > 1 else "l"
    lines = ["\\begin{table}[htbp]", "\\centering",
             f"\\caption{{{caption or 'TODO 表题'}}}" +
             (f" \\label{{{label}}}" if label else ""),
             f"\\begin{{tabular}}{{{colspec}}}", "\\toprule",
             " & ".join(str(h) for h in header) + " \\\\", "\\midrule"]
    for r in body:
        cells = [(r[i] if i < len(r) else "") for i in range(len(header))]
        lines.append(" & ".join(cells) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}"]
    return {"ok": True, "latex": "\n".join(lines), "rows": len(body),
            "columns": len(header)}


# ---------- C1: 学术邮件草稿 ----------

_EMAILS = {
    "submission": ("Submission of manuscript \"{title}\" to {venue}",
                   ["Dear Editor,", "",
                    "Please consider our manuscript \"{title}\" for publication in {venue}.",
                    "Brief summary: {context}", "",
                    "This work has not been published elsewhere and is not under",
                    "consideration by any other journal.", "",
                    "Sincerely,", "{name}"]),
    "rebuttal": ("Response to reviewers — \"{title}\"",
                 ["Dear Editor and Reviewers,", "",
                  "We thank the reviewers for their careful comments. Point-by-point",
                  "responses follow.", "", "Reviewer 1:", "Comment: {context}",
                  "Response: [逐条填写]", "", "Sincerely,", "{name}"]),
    "collaboration": ("Collaboration inquiry — {topic}",
                      ["Dear Prof. {name},", "",
                       "I am writing to explore a potential collaboration on {topic}.",
                       "Our recent work: {context}", "",
                       "Would you be open to a short call in the coming weeks?", "",
                       "Best regards,", "{name}"]),
}


def email_draft(kind: str, title: str = "", venue: str = "", context: str = "",
                name: str = "") -> dict[str, Any]:
    """学术邮件骨架：submission / rebuttal / collaboration。"""
    key = str(kind or "").strip().lower()
    if key not in _EMAILS:
        return {"ok": False, "error": f"kind 须为 {'/'.join(_EMAILS)}"}
    subject, body = _EMAILS[key]
    fields = {"title": title or "TODO 题目", "venue": venue or "TODO 期刊/会议",
              "context": context or "TODO 背景", "name": name or "TODO 署名",
              "topic": title or "TODO 方向"}
    return {"ok": True, "kind": key, "subject": subject.format(**fields),
            "body": "\n".join(body).format(**fields)}


# ---------- C2: 摘要体检 ----------

def abstract_check(abstract: str, word_limit: int = 250) -> dict[str, Any]:
    """摘要体检：字数/句长/被动语态/关键词密度/常见问题。"""
    text = str(abstract or "").strip()
    if not text:
        return {"ok": False, "error": "摘要为空"}
    words = re.findall(r"[A-Za-z]+|[\u4e00-\u9fff]", text)
    wc = len(words)
    sents = [s for s in re.split(r"(?<=[.!?。！？])\s+", text) if s.strip()]
    long_sents = [s[:60] for s in sents if len(re.findall(r"[A-Za-z]+|[\u4e00-\u9fff]", s)) > 40]
    passive = len(re.findall(r"\b(?:is|are|was|were|be|been)\b\s+\w+ed\b", text, re.I))
    issues: list[str] = []
    if wc > word_limit:
        issues.append(f"超出字数限制（{wc}/{word_limit}）")
    if long_sents:
        issues.append(f"{len(long_sents)} 个超长句（>40 词），建议拆分")
    if passive >= 5:
        issues.append(f"被动语态 {passive} 处偏多，建议改主动")
    if not re.search(r"we|our|本文|我们", text, re.I):
        issues.append("缺少明确的贡献陈述（we propose / 本文提出）")
    return {"ok": True, "words": wc, "limit": word_limit, "sentences": len(sents),
            "passive_count": passive, "issues": issues or ["未发现明显问题"]}


# ---------- C3: 截稿日倒计时 ----------

def deadline_add(venue: str, deadline: str, note: str = "") -> dict[str, Any]:
    venue = str(venue or "").strip()
    if not venue:
        return {"ok": False, "error": "venue 为空"}
    try:
        d = datetime.fromisoformat(str(deadline).strip()).date()
    except ValueError:
        return {"ok": False, "error": f"deadline 须为 YYYY-MM-DD，得到: {deadline}"}
    data = _load_json("deadlines.json", [])
    data = [x for x in data if isinstance(x, dict)]
    data.append({"venue": venue, "deadline": d.isoformat(), "note": str(note)[:200]})
    err = _save_json("deadlines.json", data)
    if err:
        return err
    return deadline_list()


def deadline_list() -> dict[str, Any]:
    data = [x for x in _load_json("deadlines.json", []) if isinstance(x, dict)]
    today = date.today()
    for x in data:
        try:
            x["days_left"] = (datetime.fromisoformat(x["deadline"]).date() - today).days
        except (ValueError, KeyError):
            x["days_left"] = None
    data.sort(key=lambda x: (x["days_left"] is None, x["days_left"] if x["days_left"] is not None else 0))
    return {"ok": True, "count": len(data), "deadlines": data, "today": today.isoformat()}


# ---------- D1: arXiv API 直连 ----------

_ARXIV = "http://export.arxiv.org/api/query?search_query={q}&max_results={n}"


def _offline() -> bool:
    import os
    return os.environ.get("SCI_FORGE_OFFLINE") == "1"


def arxiv_search(query: str, limit: int = 5) -> dict[str, Any]:
    """arXiv 官方 API 检索（免费无 key；Atom XML 手解析）。"""
    query = str(query or "").strip()
    if not query:
        return {"ok": False, "error": "query 为空"}
    if _offline():
        return {"ok": False, "error": "离线模式（SCI_FORGE_OFFLINE=1）"}
    limit = max(1, min(int(limit or 5), 20))
    url = _ARXIV.format(q=urllib.parse.quote_plus(f"all:{query}"), n=limit)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "sciforge-agent/0.1"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            xml = resp.read(512 * 1024).decode("utf-8", errors="replace")
    except (urllib.error.URLError, OSError, ValueError) as e:
        return {"ok": False, "error": f"arXiv 请求失败: {type(e).__name__}: {str(e)[:100]}"}
    entries = re.findall(r"<entry>(.*?)</entry>", xml, re.S)
    results = []
    for e in entries:
        tid = re.search(r"<id>(.*?)</id>", e)
        ti = re.search(r"<title>(.*?)</title>", e, re.S)
        sm = re.search(r"<summary>(.*?)</summary>", e, re.S)
        pub = re.search(r"<published>(\d{4})", e)
        aus = re.findall(r"<name>(.*?)</name>", e)
        if not ti:
            continue
        results.append({"title": re.sub(r"\s+", " ", ti.group(1)).strip(),
                        "url": tid.group(1).strip() if tid else "",
                        "year": pub.group(1) if pub else "",
                        "authors": aus[:6],
                        "abstract": re.sub(r"\s+", " ", sm.group(1)).strip()[:300] if sm else ""})
    return {"ok": True, "query": query, "provider": "arxiv",
            "count": len(results), "results": results}


# ---------- D2: Zotero 本地 API ----------

_ZOTERO = "http://127.0.0.1:23119/api/users/0/items?format=json&limit={n}"


def zotero_local(limit: int = 20) -> dict[str, Any]:
    """连接本机 Zotero 桌面客户端（localhost:23119），拉取最近条目。"""
    if _offline():
        return {"ok": False, "error": "离线模式（SCI_FORGE_OFFLINE=1）"}
    limit = max(1, min(int(limit or 20), 100))
    url = _ZOTERO.format(n=limit)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "sciforge-agent/0.1"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            items = json.loads(resp.read(2 * 1024 * 1024).decode("utf-8"))
    except (urllib.error.URLError, OSError, json.JSONDecodeError) as e:
        return {"ok": False, "error": ("Zotero 本地 API 不可达（请确认 Zotero 桌面端已"
                                       "启动且 Local API 已开启）: " + str(e)[:80])}
    cards = []
    for it in items if isinstance(items, list) else []:
        d = it.get("data", {}) if isinstance(it, dict) else {}
        title = d.get("title", "")
        if not title:
            continue
        cards.append({"key": str(it.get("key", "")), "type": str(d.get("itemType", "misc")),
                      "title": title, "authors": _csl_names(d.get("creators")),
                      "year": str(d.get("date", ""))[:4], "venue": str(d.get("publicationTitle", "")),
                      "doi": str(d.get("DOI", "")), "url": str(d.get("url", ""))})
    return {"ok": True, "provider": "zotero-local", "count": len(cards), "cards": cards}


def _csl_names(v: Any) -> str:
    if isinstance(v, list):
        parts = []
        for n in v:
            if isinstance(n, dict):
                parts.append(f"{n.get('lastName', n.get('name', ''))}, "
                             f"{n.get('firstName', '')}".strip(", "))
        return " and ".join(p for p in parts if p)
    return ""


# ---------- T29: Zotero 写回 / arXiv 下载 / 实验对比 ----------

def zotero_save(items: list) -> dict[str, Any]:
    """把条目保存进本机 Zotero 库（connector API /connector/saveItems）。

    items: [{title, authors("A and B"), year, doi, url}]（与文献卡片同构）。
    """
    if _offline():
        return {"ok": False, "error": "离线模式（SCI_FORGE_OFFLINE=1）"}
    clean = []
    for c in items or []:
        if not isinstance(c, dict) or not str(c.get("title", "")).strip():
            continue
        creators = [{"creatorType": "author",
                     "firstName": p.split(",")[1].strip() if "," in p else "",
                     "lastName": p.split(",")[0].strip()}
                    for p in str(c.get("authors", "")).split(" and ") if p.strip()]
        clean.append({
            "itemType": "journalArticle",
            "title": str(c["title"])[:300],
            "creators": creators,
            "date": str(c.get("year", "")),
            "DOI": str(c.get("doi", "")),
            "url": str(c.get("url", "")),
            "publicationTitle": str(c.get("venue", "")),
        })
    if not clean:
        return {"ok": False, "error": "无有效条目（需含 title）"}
    url = "http://127.0.0.1:23119/connector/saveItems"
    payload = json.dumps({"items": clean, "uri": "http://localhost/sciforge"}).encode()
    try:
        req = urllib.request.Request(
            url, data=payload, method="POST",
            headers={"Content-Type": "application/json",
                     "User-Agent": "sciforge-agent/0.1"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            resp.read(65536)
    except (urllib.error.URLError, OSError) as e:
        return {"ok": False, "error": ("Zotero 本地写回不可达（需 Zotero 桌面端启动）: "
                                       + str(e)[:80])}
    return {"ok": True, "saved": len(clean), "provider": "zotero-local"}


def arxiv_download(url_or_id: str, save_dir: str = "") -> dict[str, Any]:
    """下载 arXiv PDF 到本地 papers 目录（返回路径，可接 parse/reproduce 链路）。"""
    if _offline():
        return {"ok": False, "error": "离线模式（SCI_FORGE_OFFLINE=1）"}
    ref = str(url_or_id or "").strip()
    m = re.search(r"(\d{4}\.\d{4,5})(v\d+)?", ref)
    if not m:
        return {"ok": False, "error": f"无法识别 arXiv ID: {ref[:60]}"}
    aid = m.group(1)
    pdf_url = f"https://arxiv.org/pdf/{aid}"
    out_dir = Path(save_dir).expanduser() if save_dir else _DATA_DIR / "papers"
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
        out = out_dir / f"arxiv-{aid}.pdf"
        req = urllib.request.Request(pdf_url, headers={"User-Agent": "sciforge-agent/0.1"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = resp.read(64 * 1024 * 1024)
        if not data.startswith(b"%PDF"):
            return {"ok": False, "error": "响应不是 PDF（可能被拦截）"}
        out.write_bytes(data)
    except (urllib.error.URLError, OSError, ValueError) as e:
        return {"ok": False, "error": f"下载失败: {type(e).__name__}: {str(e)[:100]}"}
    return {"ok": True, "arxiv_id": aid, "path": str(out).replace("\\", "/"),
            "bytes": len(data)}


def experiment_compare(names: list = None) -> dict[str, Any]:
    """实验对比报告：台账中各实验（或指定名）最近一次的 metrics → Markdown 对比表。"""
    lst = experiment_list()
    exps = lst.get("experiments", [])
    if names:
        want = {_norm(n) for n in names if str(n).strip()}
        exps = [e for e in exps if _norm(e.get("name", "")) in want]
    if not exps:
        return {"ok": False, "error": "台账为空（先 experiment_log 登记）"}
    latest: dict[str, dict] = {}
    for e in exps:
        latest[_norm(e.get("name", ""))] = e  # 台账按时间追加，后者覆盖
    rows = list(latest.values())
    metric_keys: list[str] = []
    for e in rows:
        for k in (e.get("metrics") or {}):
            if k not in metric_keys:
                metric_keys.append(k)
    lines = ["| 实验 | " + " | ".join(metric_keys) + " | 时间 |",
             "|" + "---|" * (len(metric_keys) + 2)]
    for e in rows:
        vals = [str((e.get("metrics") or {}).get(k, "—")) for k in metric_keys]
        lines.append(f"| {e.get('name', '')} | " + " | ".join(vals) + f" | {e.get('at', '')} |")
    return {"ok": True, "compared": len(rows), "metrics": metric_keys,
            "markdown": "\n".join(lines)}


# ---------- T30: 一键链 / 实验报告 / Zotero 同步状态 ----------

def arxiv_pipeline(query: str, limit: int = 5,
                   download_top: bool = False) -> dict[str, Any]:
    """一键链：arXiv 检索 → （可选）下载第一篇 PDF → 返回可接 parse/引用提取的结果。"""
    r = arxiv_search(query, limit=limit)
    if not r.get("ok"):
        return r
    out: dict[str, Any] = {"ok": True, "query": query, "results": r["results"],
                           "count": r["count"]}
    if download_top and r["results"]:
        dl = arxiv_download(r["results"][0]["url"] or "")
        out["download"] = dl
        if dl.get("ok"):
            out["pdf_path"] = dl["path"]
    return out


def experiment_report(names: list = None) -> dict[str, Any]:
    """实验报告：对比表 + 趋势数据（每次 run 的指标按时间序列，供画曲线）。"""
    lst = experiment_list()
    exps = lst.get("experiments", [])
    if names:
        want = {_norm(n) for n in names if str(n).strip()}
        exps = [e for e in exps if _norm(e.get("name", "")) in want]
    if not exps:
        return {"ok": False, "error": "台账为空（先 experiment_log 登记）"}
    series: dict[str, dict[str, list]] = {}
    for e in exps:
        n = e.get("name", "")
        at = e.get("at", "")
        for k, v in (e.get("metrics") or {}).items():
            series.setdefault(k, {}).setdefault(n, []).append(
                {"at": at, "value": v})
    cmp_r = experiment_compare(names)
    return {"ok": True, "compare": cmp_r.get("markdown", ""),
            "series": series, "total_runs": len(exps)}


def zotero_status(cards: list) -> dict[str, Any]:
    """双向同步状态：比对工作台卡片与 Zotero 库（DOI/标题归一），标记已同步项。"""
    z = zotero_local(limit=100)
    if not z.get("ok"):
        return {"ok": False, "error": z.get("error", "Zotero 不可达")}
    zkeys = {_norm(c.get("doi", "")) for c in z.get("cards", []) if c.get("doi")}
    zkeys |= {_title_key(c.get("title", "")) for c in z.get("cards", [])}
    out = []
    synced = 0
    for c in cards or []:
        doi = _norm(c.get("doi", ""))
        in_z = (doi and doi in zkeys) or _title_key(c.get("title", "")) in zkeys
        if in_z:
            synced += 1
        out.append({"title": c.get("title", ""), "in_zotero": in_z})
    return {"ok": True, "count": len(out), "synced": synced,
            "cards": out}


# ---------- T31: 研究冲刺编排 / 报告导出 ----------

def research_sprint(topic: str, corpus: dict | None = None,
                    weeks: int = 12) -> dict[str, Any]:
    """研究冲刺：pipeline 简报 + 排期骨架 + 行动清单，一次给出可执行开题包。"""
    brief = research_pipeline(topic, corpus)
    if not brief.get("ok"):
        return brief
    b = brief["brief"]
    plan = gantt_plan([
        {"name": "文献深读与缺口确认", "weeks": max(1, weeks // 4)},
        {"name": "方法/假设定型", "weeks": max(1, weeks // 6), "milestone": True},
        {"name": "实现与实验", "weeks": max(2, weeks // 2)},
        {"name": "写作与投稿", "weeks": max(1, weeks // 4)},
    ])
    actions = [
        "1. 用 science_search / arxiv_search 补充检索（当前语料 " + str(b["corpus_size"]) + " 篇）",
        "2. 用 bibtex_import / citation_extract 建库，lit_merge 去重",
        "3. 用 hypothesis_update 登记核心假设（H1…）",
        "4. 用 experiment_log 记录每次实验，experiment_compare 对比",
        "5. 写作期用 abstract_check / df_to_latex / email_draft",
    ]
    md = "\n".join([
        f"# 研究冲刺：{topic}", "",
        "## 现状", f"- 语料 {b['corpus_size']} 篇（覆盖 {b['year_coverage']}），"
        f"代表文献 {len(b['top_papers'])} 篇", "",
        "## 排期（共 " + str(plan.get("total_weeks", weeks)) + " 周）", "",
        "## 行动清单", *actions,
    ])
    return {"ok": True, "brief": b, "plan": plan.get("tasks", []),
            "total_weeks": plan.get("total_weeks"), "actions": actions,
            "markdown": md}


def report_export(markdown: str, filename: str = "report",
                  fmt: str = "html") -> dict[str, Any]:
    """把 Markdown 报告落盘为 .md / .html（html 带极简样式，双击即看）。"""
    md = str(markdown or "")
    if not md.strip():
        return {"ok": False, "error": "内容为空"}
    fmt = str(fmt or "html").strip().lower()
    if fmt not in ("md", "html"):
        return {"ok": False, "error": "fmt 须为 md 或 html"}
    stem = re.sub(r"[^a-zA-Z0-9_-]", "", str(filename or "report"))[:40] or "report"
    out_dir = _DATA_DIR / "tool-output"
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
        p_md = out_dir / f"{stem}.md"
        p_md.write_text(md, encoding="utf-8")
        if fmt == "md":
            return {"ok": True, "path": str(p_md).replace("\\", "/"), "fmt": "md"}
        # md → html（零依赖：标题/列表/代码/粗体/段落）
        def _md_line(ln: str) -> str:
            ln = html.escape(ln)
            if ln.startswith("### "):
                return f"<h3>{ln[4:]}</h3>"
            if ln.startswith("## "):
                return f"<h2>{ln[3:]}</h2>"
            if ln.startswith("# "):
                return f"<h1>{ln[2:]}</h1>"
            if ln.startswith("- "):
                return f"<li>{_inline(ln[2:])}</li>"
            if ln.startswith("> "):
                return f"<blockquote>{_inline(ln[2:])}</blockquote>"
            if re.fullmatch(r"\s*", ln):
                return ""
            return f"<p>{_inline(ln)}</p>"

        def _inline(s: str) -> str:
            s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
            s = re.sub(r"`(.+?)`", r"<code>\1</code>", s)
            return s

        body = "\n".join(_md_line(ln) for ln in md.split("\n"))
        html_doc = ("<!doctype html><meta charset='utf-8'>"
                    "<title>sciforge report</title>"
                    "<style>body{font-family:Georgia,serif;max-width:760px;"
                    "margin:40px auto;line-height:1.6;padding:0 16px}"
                    "code{background:#f2f2f2;padding:1px 4px;border-radius:3px}"
                    "blockquote{border-left:3px solid #ccc;margin-left:0;"
                    "padding-left:12px;color:#555}"
                    "table{border-collapse:collapse}td,th{border:1px solid #999;"
                    "padding:2px 8px}</style>") + body
        p_html = out_dir / f"{stem}.html"
        p_html.write_text(html_doc, encoding="utf-8")
        return {"ok": True, "fmt": "html", "path": str(p_html).replace("\\", "/"),
                "md_path": str(p_md).replace("\\", "/")}
    except OSError as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}


# ---------- T32: LaTeX 导出 / 性能档案 ----------

def _md_block_to_latex(ln):
    if ln.startswith("### "):
        return "\\subsubsection{" + ln[4:] + "}"
    if ln.startswith("## "):
        return "\\subsection{" + ln[3:] + "}"
    if ln.startswith("# "):
        return "\\section{" + ln[2:] + "}"
    if ln.startswith("- "):
        return "\\item " + ln[2:]
    if re.fullmatch(r"\s*", ln):
        return ""
    t = html.escape(ln)
    t = re.sub(r"\*\*(.+?)\*\*", r"\\textbf{\1}", t)
    t = re.sub(r"`(.+?)`", r"\\texttt{\1}", t)
    return t + ".\n"


def md_to_latex(markdown: str, title: str = "") -> dict[str, Any]:
    """Markdown 报告 → LaTeX 全文（article 骨架：标题/节/列表/强调）。"""
    md = str(markdown or "")
    if not md.strip():
        return {"ok": False, "error": "内容为空"}
    body = "\n".join(_md_block_to_latex(ln) for ln in md.split("\n"))
    doc = [
        "\\documentclass[11pt]{article}",
        "\\usepackage[UTF8]{ctex}",
        "\\usepackage{booktabs}",
        "\\title{" + html.escape(title or "Research Report") + "}",
        "\\begin{document}",
        "\\maketitle",
        "",
        body,
        "",
        "\\end{document}",
    ]
    return {"ok": True, "latex": "\n".join(doc)}


def perf_stats() -> dict[str, Any]:
    """工具调用性能档案（桌面 bridge 落盘 perf.jsonl；纯 MCP 环境返回空提示）。"""
    try:
        lines = _store("perf.jsonl").read_text(encoding="utf-8").splitlines()
    except OSError:
        lines = []
    agg = {}
    for ln in lines:
        try:
            e = json.loads(ln)
        except json.JSONDecodeError:
            continue
        n = str(e.get("name", ""))
        ms = e.get("ms")
        if not n or not isinstance(ms, (int, float)):
            continue
        a = agg.setdefault(n, {"count": 0, "total": 0, "max": 0, "errors": 0})
        a["count"] += 1
        a["total"] += ms
        a["max"] = max(a["max"], ms)
        if e.get("ok") is False:
            a["errors"] += 1
    rows = [{"name": n, "count": a["count"], "avg_ms": round(a["total"] / a["count"]),
             "max_ms": a["max"], "errors": a["errors"]}
            for n, a in agg.items()]
    rows.sort(key=lambda r: -r["avg_ms"])
    return {"ok": True, "count": len(rows), "tools": rows[:20],
            "note": "" if lines else "暂无性能记录（桌面端会自动记录）"}


# ---------- T33: 论文库列表 ----------

def papers_list() -> dict[str, Any]:
    """列出已下载的 arXiv PDF（供 parse/reproduce/阅读链路选取）。"""
    d = _DATA_DIR / "papers"
    if not d.is_dir():
        return {"ok": True, "count": 0, "papers": [], "note": "暂无下载（arxiv_download）"}
    papers = []
    for f in sorted(d.glob("*.pdf"), key=lambda x: -x.stat().st_mtime):
        try:
            stat = f.stat()
        except OSError:
            continue
        papers.append({"name": f.name, "path": str(f).replace("\\", "/"),
                       "bytes": stat.st_size,
                       "modified": time.strftime("%Y-%m-%d", time.localtime(stat.st_mtime))})
    return {"ok": True, "count": len(papers), "papers": papers[:50]}
