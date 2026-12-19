"""文件工具三件套（移植自 OpenCode 官方 read/write/edit 工具语义）。

对齐 anomalyco/opencode `packages/core/src/tool/plugin/{read,write,edit}.ts`：
- read：offset/limit 分页（默认与上限 2000 行）、单页字节上限、行号前缀
  `N: content`、`next` 续读标记、目录条目分页、二进制探测、超长行截断提示、
  "Did you mean" 纠错建议。
- write：覆盖写、自动建父目录，返回 "Created/Wrote file successfully: <path>"。
- edit：oldString 精确匹配（唯一或 replaceAll），0 次或多次命中给出可执行的
  错误信息（出现次数、空白容错建议）。

输出为面向模型的文本（与 OpenCode 的 toModelContent 同构），平台为 Windows 时
行号/分页语义不变，路径统一转正斜杠显示。
"""

from __future__ import annotations

import difflib
import re
from pathlib import Path
from typing import Any

MAX_READ_LINES = 2000
MAX_READ_BYTES = 256 * 1024  # 256KB 单页字节上限
OVERSIZED_LINE_EXCERPT = 2000  # 超长行仅显示前 N 字符

_WS_LINE = re.compile(r"^\s*(.+?)\s*$")


def _display(path: Path) -> str:
    return str(path).replace("\\", "/")


def _resolve(path: str) -> Path:
    return Path(str(path or "")).expanduser()


def _resolve_strict(path: str) -> Path:
    p = _resolve(path)
    if not p.is_absolute():
        p = Path.cwd() / p
    return p


# ---------- read ----------

def _is_binary(data: bytes) -> bool:
    """OpenCode FileRef 语义：前 8KB 含 NUL 视为二进制。"""
    return b"\x00" in data[:8192]


def _did_you_mean(directory: Path, requested: str) -> list[str]:
    """对缺失文件名给出相似条目建议（同词干/包含/编辑距离分层）。"""
    try:
        names = [c.name for c in directory.iterdir()]
    except OSError:
        return []
    wanted = requested.lower()
    stem = wanted.rsplit(".", 1)[0] or wanted
    typos = 0 if len(stem) < 3 else 1 if len(stem) < 5 else 2
    ranked: list[tuple[int, int, str]] = []
    for n in names:
        if n == requested:
            continue
        low = n.lower()
        n_stem = low.rsplit(".", 1)[0] or low
        rank = None
        if low == wanted:
            rank = 1
        elif n_stem == stem:
            rank = 2
        elif len(min(n_stem, stem, key=len)) >= 3 and (n_stem in stem or stem in n_stem):
            rank = 3
        elif typos and abs(len(n_stem) - len(stem)) <= typos:
            if difflib.SequenceMatcher(None, n_stem, stem).ratio() >= 0.7:
                rank = 4
        if rank is not None:
            ranked.append((rank, abs(len(low) - len(wanted)), n))
    ranked.sort()
    return [n for _, _, n in ranked[:3]]


def _missing_error(path: str, resolved: Path) -> dict[str, Any]:
    msg = f"File not found: {path}"
    parent = resolved.parent
    if not parent.exists():
        child = parent
        nearest = None
        while child != child.parent:
            if child.exists():
                nearest = child
                break
            child = child.parent
        if nearest is not None:
            msg += (f"\n\nThe folder {_display(parent)} does not exist. "
                    f"The nearest folder that does is {_display(nearest)}.")
    suggestions = _did_you_mean(parent, resolved.name)
    if suggestions:
        msg += "\n\nDid you mean one of these?\n" + "\n".join(suggestions[:3])
    return {"ok": False, "error": msg}


def _page_text(text: str, offset: int, limit: int) -> dict[str, Any]:
    """按行分页：返回行号内容、next、超长行截断。"""
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines = lines[:-1]  # 保留语义：结尾换行不产生空行
    total = len(lines)
    start = max(1, offset)
    if start > total:
        # offset 越界：回读文件尾部一页（OpenCode 语义）
        start = max(1, total - limit + 1)
    end = min(total, start + limit - 1)
    selected = lines[start - 1:end]
    out: list[str] = []
    oversized = None
    for i, line in enumerate(selected):
        encoded = line.encode("utf-8", errors="replace")
        if len(encoded) > MAX_READ_BYTES:
            excerpt = line[:OVERSIZED_LINE_EXCERPT]
            out.append(f"{start + i}: [line {start + i} is {len(encoded)} bytes; "
                       f"only its first {OVERSIZED_LINE_EXCERPT} characters are shown below]")
            out.append(excerpt)
            oversized = start + i
        else:
            out.append(f"{start + i}: {line}")
    nxt = end + 1 if end < total else None
    return {"lines": out, "start": start, "end": end, "total": total,
            "next": nxt, "oversized": oversized}


def read_file(path: str, offset: int = 1, limit: int | None = None) -> dict[str, Any]:
    """读文件或目录（分页，面向模型的行号文本）。"""
    limit = MAX_READ_LINES if limit is None else int(limit)
    offset = int(offset or 1)
    if limit <= 0:
        return {"ok": False, "error": "Limit must be a positive integer"}
    limit = min(limit, MAX_READ_LINES)
    p = _resolve_strict(path)
    if not p.exists():
        return _missing_error(path, p)
    if p.is_dir():
        entries = sorted(p.iterdir(), key=lambda c: (not c.is_dir(), c.name.lower()))
        names = [("dir " if c.is_dir() else "file ") + c.name for c in entries]
        total = len(names)
        start = max(1, offset)
        if start > total and total:
            start = max(1, total - limit + 1)
        end = min(total, start + limit - 1)
        sel = names[start - 1:end]
        content = [f"Read directory {_display(p)}, entries {start}-{end} of {total}"]
        content.extend(sel)
        if end < total:
            content.append(f"[Output truncated. Continue reading with offset: {end + 1}]")
        return {"ok": True, "path": _display(p), "type": "directory",
                "content": "\n".join(content),
                "next": end + 1 if end < total else None, "total": total}
    try:
        data = p.read_bytes()
    except OSError as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}
    if _is_binary(data):
        return {"ok": False, "error": (
            f"Binary file: {_display(p)} ({len(data)} bytes). "
            "read 仅支持文本文件；请用 shell/grep 处理二进制内容。")}
    page = _page_text(data.decode("utf-8", errors="replace"), offset, limit)
    header = (f"Read file {_display(p)}, lines {page['start']}-{page['end']} "
              f"of {page['total']}")
    if offset > 1 and page["start"] < offset:
        header += f" (offset {offset} is past the end; the file has {page['total']} lines)"
    content = [header, *page["lines"]]
    if page["next"] is not None:
        content.append(f"[Output truncated. Continue reading with offset: {page['next']}]")
    return {"ok": True, "path": _display(p), "type": "text",
            "content": "\n".join(content),
            "next": page["next"], "total_lines": page["total"],
            "truncated": page["next"] is not None or page["oversized"] is not None}


# ---------- write ----------

def write_file(path: str, content: str) -> dict[str, Any]:
    """写文件（覆盖；自动建父目录）。返回 OpenCode 语义的成功消息。"""
    try:
        p = _resolve_strict(path)
        existed = p.exists()
        parent = p.parent
        if str(parent) not in ("", p.anchor):
            parent.mkdir(parents=True, exist_ok=True)
        data = str(content or "").encode("utf-8")
        p.write_bytes(data)
        verb = "Wrote" if existed else "Created"
        return {"ok": True, "path": _display(p), "existed": existed, "bytes": len(data),
                "message": f"{verb} file successfully: {_display(p)}"}
    except OSError as e:
        return {"ok": False, "error": f"Unable to write {path}: {type(e).__name__}: {e}"}


# ---------- edit ----------

def _flexible_positions(text: str, old: str) -> list[tuple[int, int]]:
    """空白容错匹配：归并行内空白后逐行比对（用于 0 命中时的建议）。"""
    norm_line = lambda ln: re.sub(r"\s+", " ", ln).strip()  # noqa: E731
    old_lines = [norm_line(ln) for ln in old.split("\n")]
    text_lines = text.split("\n")
    n = len(old_lines)
    hits: list[tuple[int, int]] = []
    for i in range(len(text_lines) - n + 1):
        window = text_lines[i:i + n]
        norm = [norm_line(ln) for ln in window]
        if norm == old_lines:
            start = len("\n".join(text_lines[:i])) + (1 if i else 0)
            length = len("\n".join(window))
            hits.append((start, length))
    return hits


def edit_file(path: str, old_string: str, new_string: str,
              replace_all: bool = False) -> dict[str, Any]:
    """精确文本替换（OpenCode edit 语义：唯一命中或 replaceAll）。"""
    if old_string == new_string:
        return {"ok": False, "error":
                "oldString and newString must differ. "
                "To change line endings, make oldString and newString differ only in \\r."}
    p = _resolve_strict(path)
    if not p.is_file():
        return _missing_error(path, p)
    try:
        text = p.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        return {"ok": False, "error": f"Unable to read {path}: {e}"}
    old = str(old_string)
    new = str(new_string)
    count = text.count(old)
    if count == 0:
        hits = _flexible_positions(text, old)
        msg = (f"oldString not found in {path}. Try reading the file again with exact "
               "indentation (tabs vs spaces), or adjust surrounding context.")
        if hits:
            msg += f"\n\n空白容错匹配到 {len(hits)} 处（仅缩进/尾随空格差异）：可 read 后按精确文本重试。"
        return {"ok": False, "error": msg}
    if count > 1 and not replace_all:
        lines = text[:text.find(old) + len(old)].count("\n") + 1
        return {"ok": False, "error": (
            f"oldString 在 {path} 中出现 {count} 次（首次约在第 {lines} 行），"
            "但未指定 replaceAll。请加入更多上下文使匹配唯一，或设 replaceAll=true。")}
    replaced = text.replace(old, new) if replace_all else text.replace(old, new, 1)
    try:
        p.write_text(replaced, encoding="utf-8")
    except OSError as e:
        return {"ok": False, "error": f"Unable to write {path}: {e}"}
    n = count if replace_all else 1
    return {"ok": True, "path": _display(p), "replacements": n,
            "message": f"Edited {_display(p)} ({n} replacement{'s' if n != 1 else ''})"}
