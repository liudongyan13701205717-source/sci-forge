"""Skill 读取（T25-4）：core 侧列出/读取已装 Skill（与桌面 agent_ext 共用存储）。

存储：~/.sciforge-desktop/skills/<name>/SKILL.md（agent_ext.skill_install 写入）。
core 只读（list/read）；安装/移除是桌面专有（agent_ext）。
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

_SKILLS_DIR = Path.home() / ".sciforge-desktop" / "skills"

_FRONT_DESC = re.compile(r"^description:\s*(.+)$", re.M)
_FRONT_END = re.compile(r"^---\s*$", re.M)


def _skills_dir() -> Path:
    return _SKILLS_DIR


def list_skills() -> dict[str, Any]:
    """列出已安装 Skill（名称、描述、路径、字符数）。"""
    skills: list[dict[str, Any]] = []
    d = _skills_dir()
    if d.is_dir():
        for entry in sorted(d.iterdir()):
            f = entry / "SKILL.md"
            if not entry.is_dir() or not f.is_file():
                continue
            try:
                text = f.read_text(encoding="utf-8")
            except OSError:
                continue
            m = _FRONT_DESC.search(text)
            skills.append({
                "name": entry.name,
                "description": m.group(1).strip() if m else "",
                "path": str(f).replace("\\", "/"),
                "chars": len(text),
            })
    return {"ok": True, "skills_dir": str(d).replace("\\", "/"),
            "count": len(skills), "skills": skills}


def read_skill(name: str) -> dict[str, Any]:
    """读取已装 Skill 的 SKILL.md 全文（含 frontmatter）。"""
    name = str(name or "").strip()
    if not re.match(r"^[a-zA-Z][a-zA-Z0-9_-]{0,63}$", name):
        return {"ok": False, "error": f"非法名称: {name[:40]}"}
    p = _skills_dir() / name / "SKILL.md"
    if not p.is_file():
        lst = list_skills()
        known = "、".join(s["name"] for s in lst["skills"][:8]) or "（无）"
        return {"ok": False, "error": f"未安装: {name}（已装：{known}）"}
    try:
        text = p.read_text(encoding="utf-8")
    except OSError as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}
    return {"ok": True, "name": name, "path": str(p).replace("\\", "/"),
            "content": text}
