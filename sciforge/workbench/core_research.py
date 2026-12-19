"""T34 科研内核强化：BM25 检索 / 引用网络 / 缺口分析 / 多文本互查。

纯算法、零依赖——这是工作台的"内核层"，与 agent/UI 无关。
"""

from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any

from sciforge.workbench.archive import _norm


def _tokens(s: str) -> list[str]:
    return re.findall(r"[a-z0-9]{2,}|[\u4e00-\u9fff]", _norm(s))


# ---------- BM25 文献语义检索 ----------

def bm25_search(query: str, documents: list,
                k1: float = 1.5, b: float = 0.75,
                limit: int = 10) -> dict[str, Any]:
    """Okapi BM25 检索：documents: [{id, text, ...meta}] → 相关性排序。

    比子串匹配强：词频饱和 + 文档长度归一，支持多词查询。
    """
    query = str(query or "").strip()
    if not query:
        return {"ok": False, "error": "query 为空"}
    if not documents:
        return {"ok": False, "error": "文档集为空"}
    limit = max(1, min(int(limit or 10), 50))
    docs = []
    for d in documents:
        toks = _tokens(str(d.get("text", "")))
        docs.append((d, toks, Counter(toks)))
    n_docs = len(docs)
    avgdl = sum(len(t) for _, t, _ in docs) / n_docs if n_docs else 1.0
    df: dict[str, int] = {}
    for _, _, tf in docs:
        for w in tf:
            df[w] = df.get(w, 0) + 1
    q_toks = _tokens(query)
    results = []
    for d, toks, tf in docs:
        score = 0.0
        matched = 0
        dl = len(toks) or 1
        for qt in q_toks:
            f = tf.get(qt, 0)
            if not f:
                continue
            matched += 1
            idf = math.log((n_docs - df.get(qt, 0) + 0.5) / (df.get(qt, 0) + 0.5) + 1)
            score += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * dl / avgdl))
        if matched:
            results.append({"id": d.get("id", ""), "score": round(score, 4),
                            "matched": matched,
                            "doc": {k: v for k, v in d.items() if k != "text"}})
    results.sort(key=lambda r: -r["score"])
    return {"ok": True, "query": query, "n_docs": n_docs,
            "hits": results[:limit], "total": len(results)}


# ---------- 引用网络 ----------

def citation_network(cards: list) -> dict[str, Any]:
    """从文献卡片构建引用网络：title 中互相提及 + 共享作者 → 边；按连接度排核心文献。

    cards: [{title, authors, year, doi}]。
    """
    if not cards:
        return {"ok": False, "error": "卡片为空"}
    nodes = []
    for i, c in enumerate(cards):
        t = _norm(c.get("title", ""))
        words = set(re.findall(r"[a-z]{4,}", t)) - {
            "with", "from", "using", "based", "towards", "study", "novel"}
        nodes.append({"i": i, "title": c.get("title", ""), "year": c.get("year", ""),
                      "authors": set(_norm(c.get("authors", "")).split(" and ")) - {""},
                      "words": words})
    edges = []
    for a in nodes:
        for b in nodes:
            if a["i"] >= b["i"]:
                continue
            shared_a = len(a["authors"] & b["authors"])
            word_jac = (len(a["words"] & b["words"]) / len(a["words"] | b["words"])
                        if a["words"] | b["words"] else 0)
            if shared_a or word_jac > 0.35:
                edges.append({"a": a["i"], "b": b["i"],
                              "weight": round(shared_a * 0.5 + word_jac, 3),
                              "shared_authors": shared_a})
    degree = Counter()
    for e in edges:
        degree[e["a"]] += 1
        degree[e["b"]] += 1
    core = [{"title": nodes[i]["title"], "year": nodes[i]["year"],
             "links": deg}
            for i, deg in degree.most_common(8)]
    return {"ok": True, "nodes": len(nodes), "edges": len(edges),
            "edges_list": edges[:100], "core_papers": core,
            "isolated": sum(1 for i in range(len(nodes)) if degree[i] == 0)}


# ---------- 缺口分析 ----------

def research_gaps(topic: str, cards: list) -> dict[str, Any]:
    """多维度缺口分析：年份断层 / 关键词盲区 / 单一来源 / 综述缺失。"""
    topic = str(topic or "").strip()
    if not topic:
        return {"ok": False, "error": "topic 为空"}
    if not cards:
        return {"ok": False, "error": "语料为空"}
    gaps: list[str] = []
    years = sorted(int(c["year"]) for c in cards
                   if str(c.get("year", "")).isdigit())
    if years:
        span = years[-1] - years[0]
        present = {y - years[0] for y in years}
        holes = [str(years[0] + i) for i in range(span + 1) if i not in present]
        if holes:
            gaps.append(f"年份断层：{years[0]}–{years[-1]} 间缺 {', '.join(holes[:5])}")
        if years[-1] <= 2024:
            gaps.append(f"最新文献止于 {years[-1]}，近两年进展未覆盖")
    kw_topic = set(_tokens(topic))
    df: Counter = Counter()
    for c in cards:
        for w in set(_tokens(str(c.get("title", "")) + " " + str(c.get("venue", "")))):
            df[w] += 1
    n = len(cards)
    blind = [w for w in kw_topic if df.get(w, 0) <= n * 0.2]
    if blind:
        gaps.append(f"主题关键词覆盖不足：{', '.join(list(blind)[:6])}（各 ≤20% 文献涉及）")
    venues = {_norm(c.get("venue", "")) for c in cards if c.get("venue")}
    if cards and len(venues) <= 2:
        gaps.append(f"来源单一：仅 {len(venues)} 个 venue，存在选择偏差风险")
    has_review = any("review" in _norm(c.get("title", ""))
                     or "综述" in str(c.get("title", "")) for c in cards)
    if not has_review:
        gaps.append("缺少综述类文献，建议先读 1-2 篇 survey 建立全景")
    return {"ok": True, "topic": topic, "corpus": n,
            "gaps": gaps or ["未检出明显缺口"], "n_gaps": len(gaps)}


# ---------- 多文本互查矩阵 ----------

def overlap_matrix(texts: list) -> dict[str, Any]:
    """N 篇文本两两 3-gram Jaccard 互查矩阵 → 高重合对预警。"""
    if len(texts) < 2:
        return {"ok": False, "error": "至少需要 2 篇文本"}
    if len(texts) > 12:
        return {"ok": False, "error": "最多 12 篇（避免 O(n²) 爆炸）"}
    grams = [_grams_of(t) for t in texts]
    pairs = []
    for i in range(len(texts)):
        for j in range(i + 1, len(texts)):
            inter = len(grams[i] & grams[j])
            union = len(grams[i] | grams[j]) or 1
            jac = round(inter / union, 3)
            if jac >= 0.1:
                pairs.append({"a": i, "b": j, "jaccard": jac,
                              "level": "高" if jac > 0.3 else "中"})
    pairs.sort(key=lambda p: -p["jaccard"])
    return {"ok": True, "n_texts": len(texts), "high_pairs": pairs,
            "n_alerts": len(pairs)}


def _grams_of(s: str, n: int = 3) -> set[str]:
    words = re.findall(r"[a-z0-9]+|[\u4e00-\u9fff]", _norm(s))
    return {" ".join(words[i:i + n]) for i in range(len(words) - n + 1)}
