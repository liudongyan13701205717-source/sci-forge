"""LaTeX 结构大纲提取（与桌面端 app.js latexOutline 同构）。"""

from __future__ import annotations

import re

_SECTION_RE = re.compile(r"^\s*\\(section|subsection|subsubsection)\*?\{(.+?)\}")


def outline(tex: str) -> dict:
    """提取 section/subsection/subsubsection → [{level, title, line}]（行号 0 基）。"""
    items: list[dict] = []
    for i, line in enumerate(str(tex or "").split("\n")):
        m = _SECTION_RE.match(line)
        if m:
            items.append({"level": m.group(1), "title": m.group(2), "line": i})
    return {"ok": True, "outline": items, "sections": len(items)}
