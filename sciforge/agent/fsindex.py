"""检索工具（移植自 OpenCode 官方 glob/grep 工具语义）。

对齐 `packages/core/src/tool/plugin/{glob,grep}.ts` 的输入契约：
- glob：pattern/path/limit（默认 100），隐藏文件可选，按修改时间排序（常用文件优先）。
- grep：pattern/path/include/literal，大小写默认不敏感（与 OpenCode 一致），
  递归跳过 .git/node_modules/__pycache__ 等目录，输出 `文件:行号: 内容`。
纯标准库实现（零依赖约束；不引入 ripgrep 二进制）。
"""

from __future__ import annotations

import fnmatch
import os
import re
from pathlib import Path
from typing import Any

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv",
             "dist", "build", ".idea", ".vscode", ".mypy_cache", ".pytest_cache"}
MAX_GREP_RESULTS = 200


def _root(path: str | None) -> Path:
    p = Path(path).expanduser() if path else Path.cwd()
    if not p.is_absolute():
        p = Path.cwd() / p
    return p


def _display(p: Path) -> str:
    return str(p).replace("\\", "/")


def glob_files(pattern: str, path: str = "", hidden: bool = False,
               limit: int = 100) -> dict[str, Any]:
    """按 glob 模式匹配文件（递归；`**` 支持任意层级）。"""
    pattern = str(pattern or "").strip()
    if not pattern:
        return {"ok": False, "error": "Glob pattern 不能为空"}
    limit = max(1, min(int(limit or 100), 1000))
    root = _root(path)
    if not root.is_dir():
        return {"ok": False, "error": f"目录不存在: {_display(root)}"}
    rx = re.compile(fnmatch.translate(pattern))
    # fast-glob 语义：无 / 的模式只匹配根层文件名；`**/x` 也匹配根层 x；
    # 其余含 / 模式按相对路径匹配
    tail = re.compile(fnmatch.translate(pattern[3:])) if pattern.startswith("**/") else None
    root_only = "/" not in pattern
    results: list[dict[str, Any]] = []
    try:
        for dp, dns, fns in os.walk(root):
            if not hidden:
                dns[:] = [d for d in dns if not d.startswith(".") and d not in SKIP_DIRS]
            else:
                dns[:] = [d for d in dns if d not in SKIP_DIRS]
            for fn in fns:
                if not hidden and fn.startswith("."):
                    continue
                full = os.path.join(dp, fn)
                rel = os.path.relpath(full, root).replace("\\", "/")
                if root_only:
                    hit = Path(dp).resolve() == root.resolve() and rx.match(fn)
                else:
                    hit = rx.match(rel) or (tail is not None and tail.match(rel))
                if hit:
                    try:
                        mtime = os.path.getmtime(full)
                    except OSError:
                        mtime = 0
                    results.append({"path": rel, "mtime": mtime})
                    if len(results) > 10000:
                        break
            if len(results) > 10000:
                break
    except OSError as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}
    results.sort(key=lambda r: -r["mtime"])
    truncated = len(results) > limit
    results = results[:limit]
    return {"ok": True, "pattern": pattern, "root": _display(root),
            "count": len(results), "truncated": truncated,
            "files": [r["path"] for r in results]}


def grep_search(pattern: str, path: str = "", include: str = "",
                literal: bool = False, case_sensitive: bool = False,
                context: int = 0) -> dict[str, Any]:
    """递归搜索文件内容（正则或字面量；OpenCode grep 语义）。"""
    pattern = str(pattern or "")
    if not pattern:
        return {"ok": False, "error": "pattern 不能为空"}
    flags = 0 if case_sensitive else re.IGNORECASE
    if literal:
        rx = re.compile(re.escape(pattern), flags)
    else:
        try:
            rx = re.compile(pattern, flags)
        except re.error as e:
            return {"ok": False, "error": f"无效正则: {e}"}
    root = _root(path)
    inc_rx = None
    if include:
        inc_rx = re.compile(fnmatch.translate(include))
    context = max(0, min(int(context or 0), 5))
    matches: list[dict[str, Any]] = []

    def search_file(f: Path) -> None:
        try:
            data = f.read_bytes()
        except OSError:
            return
        if b"\x00" in data[:8192]:
            return  # 二进制跳过
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            text = data.decode("utf-8", errors="replace")
        lines = text.split("\n")
        for i, line in enumerate(lines):
            if rx.search(line):
                m = {"file": _display(f), "line": i + 1, "text": line[:500]}
                if context:
                    lo = max(0, i - context)
                    hi = min(len(lines), i + context + 1)
                    m["context"] = "\n".join(lines[lo:hi])[:2000]
                matches.append(m)
                if len(matches) >= MAX_GREP_RESULTS:
                    return

    def walk(d: Path) -> None:
        if len(matches) >= MAX_GREP_RESULTS:
            return
        try:
            children = sorted(d.iterdir())
        except OSError:
            return
        for c in children:
            if len(matches) >= MAX_GREP_RESULTS:
                return
            if c.is_dir():
                if c.name in SKIP_DIRS or (c.name.startswith(".") and c != root):
                    continue
                walk(c)
            else:
                if inc_rx is not None and not (inc_rx.match(c.name)
                                               or inc_rx.match(_display(c))):
                    continue
                if c == root or root.is_dir():
                    search_file(c)

    if root.is_file():
        if inc_rx is None or inc_rx.match(root.name):
            search_file(root)
    elif root.is_dir():
        walk(root)
    else:
        return {"ok": False, "error": f"路径不存在: {_display(root)}"}
    return {"ok": True, "pattern": pattern, "matches": matches,
            "count": len(matches), "truncated": len(matches) >= MAX_GREP_RESULTS}
