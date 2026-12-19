"""审稿意见与原文逐句对照（T26-3）：意见 → 最相关原句 + 行号。

对齐策略（零依赖）：句子切分（中英文标点）→ 意见与句子的字符 bigram 重合度 +
关键词命中打分 → Top1 句 + 行号（0 基）。低分（<阈值）标 weak 提示人工确认。
"""

from __future__ import annotations

import re
from typing import Any

_SENT_SPLIT = re.compile(r"(?<=[。！？!?\.\n])\s*")
_STOP = set("的了是在和与就都而及著被把向从对以于为其中等等我们你们它们该此这那有无之或并但"
            "the a an of in on for and or is are was were be to with by from as that this it"
            "de la le les des du un une et".split())
_MIN_SCORE = 0.12


def _sentences(text: str) -> list[tuple[int, str]]:
    """→ [(line_0base, sentence)]；句首行号 = 该句首字符所在行。"""
    out: list[tuple[int, str]] = []
    line_starts: list[int] = [0]
    for i, ch in enumerate(text):
        if ch == "\n":
            line_starts.append(i + 1)
    pos = 0
    for raw in _SENT_SPLIT.split(text):
        s = raw.strip()
        if not s:
            pos += len(raw)
            continue
        start = text.find(raw, pos) if pos <= len(text) else pos
        if start < 0:
            start = pos
        pos = start + len(raw)
        line = 0
        for li, ls in enumerate(line_starts):
            if ls <= start:
                line = li
            else:
                break
        out.append((line, s))
    return out


def _bigrams(s: str) -> set[str]:
    t = re.sub(r"\s+", "", s.lower())
    return {t[i:i + 2] for i in range(len(t) - 1)} if len(t) > 1 else {t} if t else set()


def _keywords(s: str) -> set[str]:
    words = re.findall(r"[a-zA-Z]{2,}|[\u4e00-\u9fff]{2,6}", s.lower())
    return {w for w in words if w not in _STOP}


def align_review(text: str, comments: list) -> dict[str, Any]:
    """comments: [str | {text}] → [{comment, line, sentence, score, weak}]。"""
    text = str(text or "")
    sents = _sentences(text)
    if not sents:
        return {"ok": False, "error": "原文为空"}
    if not comments:
        return {"ok": False, "error": "无审稿意见"}
    sent_vecs = [(line, s, _bigrams(s), _keywords(s)) for line, s in sents]
    results: list[dict[str, Any]] = []
    for i, c in enumerate(comments):
        c_text = c.get("text") if isinstance(c, dict) else str(c)
        c_text = (c_text or "").strip()
        if not c_text:
            continue
        cb, ck = _bigrams(c_text), _keywords(c_text)
        best = None
        for line, s, sb, sk in sent_vecs:
            inter = len(cb & sb)
            score = inter / max(1, min(len(cb), len(sb)))
            kw = len(ck & sk)
            score += 0.1 * kw / max(1, len(ck)) if ck else 0.0
            if best is None or score > best[0]:
                best = (score, line, s)
        score, line, s = best
        results.append({
            "index": len(results), "comment": c_text, "line": line,
            "sentence": s[:300], "score": round(min(1.0, score), 3),
            "weak": score < _MIN_SCORE,
        })
    return {"ok": True, "alignments": results, "count": len(results),
            "sentences": len(sents)}
