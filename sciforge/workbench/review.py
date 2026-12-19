"""深度审稿提示词（与桌面端 deepReviewLlm 同构）。"""

from __future__ import annotations

import json

CHAR_LIMIT = 32000


def build_deep_review_prompt(text: str, claim_strength: dict | None = None,
                             detect_style: dict | None = None) -> dict:
    """全文（>32k 截断）+ 本地双视角预分析 → 深度审稿 prompt。"""
    text = str(text or "")
    truncated = len(text) > CHAR_LIMIT
    full = text[:CHAR_LIMIT] if truncated else text
    prompt = (
        "请作为审稿人对下述全文做深度审稿：先给出 3 个最关键的问题（含定位），再给结构性与"
        "可复现性评价，最后给出可执行的修改清单。\n\n"
        "【本地双视角预分析】\n"
        f"- 主张强度：{json.dumps(claim_strength or {}, ensure_ascii=False)}\n"
        f"- 文体检测：{json.dumps(detect_style or {}, ensure_ascii=False)}\n\n"
        f"【全文{'（已截断至 32k 字符）' if truncated else ''}】\n{full}"
    )
    return {"ok": True, "prompt": prompt, "truncated": truncated, "chars": len(text)}
