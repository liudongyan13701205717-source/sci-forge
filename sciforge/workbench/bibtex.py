"""BibTeX 条目生成（与桌面端 litCardToBibtex 同构的最小合法条目）。"""

from __future__ import annotations

import re


def _key_part(s: str) -> str:
    return re.sub(r"[^a-zA-Z0-9]", "", s or "")


def make_entry(title: str, doi: str = "", authors: str = "", year: str = "",
               venue: str = "") -> dict:
    """生成 BibTeX 条目。

    有 venue → @article；否则 @misc。key = 第一作者姓 + 年 + 标题首词（兜底 title/doi）。
    """
    title = (title or "").strip() or "未命名"
    key_parts = []
    first_author = (authors or "").split(" and ")[0].strip() if authors else ""
    surname = first_author.split(",")[0].split()[-1] if first_author else ""
    if surname:
        key_parts.append(_key_part(surname).lower())
    if year:
        key_parts.append(_key_part(year))
    first_word = _key_part(title.split()[0]) if title.split() else ""
    if first_word:
        key_parts.append(first_word.lower())
    key = "_".join(key_parts) or ("sciforge" + (_key_part(doi) or "entry"))

    fields = [f"  title = {{{title}}}"]
    if authors:
        fields.append(f"  author = {{{authors}}}")
    if year:
        fields.append(f"  year = {{{year}}}")
    if doi:
        fields.append(f"  doi = {{{doi}}}")
    entry_type = "article"
    if venue:
        fields.insert(1, f"  journal = {{{venue}}}")
    else:
        entry_type = "misc"
        fields.append("  howpublished = {sciforge 文献卡片库}")
    body = ",\n".join(fields)
    return {"ok": True, "key": key, "bibtex": f"@{entry_type}{{{key},\n{body}\n}}"}
