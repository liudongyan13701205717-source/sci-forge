"""文件读写与目录列举（agent 常用能力，零依赖）。"""

from __future__ import annotations

from pathlib import Path
from typing import Any

MAX_READ_BYTES = 1_048_576  # 1MB
MAX_LIST_ENTRIES = 500


def _resolve(path: str) -> Path:
    """展开 ~ 并转为绝对路径。"""
    return Path(str(path or "")).expanduser().resolve()


def read_file(path: str, max_bytes: int = MAX_READ_BYTES) -> dict[str, Any]:
    """读文本文件（UTF-8，超限截断）。"""
    try:
        p = _resolve(path)
        if not p.is_file():
            return {"ok": False, "error": f"文件不存在: {p}"}
        data = p.read_bytes()[: max(1, int(max_bytes))]
        text = data.decode("utf-8", errors="replace")
        size = p.stat().st_size
        return {"ok": True, "path": str(p), "size": size,
                "truncated": size > len(data), "content": text}
    except OSError as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}


def write_file(path: str, content: str) -> dict[str, Any]:
    """写文本文件（UTF-8，自动建父目录；已有文件覆盖）。"""
    try:
        p = _resolve(path)
        if p.parent != Path(p.anchor):
            p.parent.mkdir(parents=True, exist_ok=True)
        data = str(content or "").encode("utf-8")
        p.write_bytes(data)
        return {"ok": True, "path": str(p), "bytes": len(data)}
    except OSError as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}


def list_dir(path: str = ".", depth: int = 1) -> dict[str, Any]:
    """列目录（文件/子目录名、类型、大小；depth 1-2，最多 500 项）。"""
    try:
        p = _resolve(path)
        if not p.is_dir():
            return {"ok": False, "error": f"目录不存在: {p}"}
        depth = max(1, min(int(depth or 1), 2))
        entries: list[dict[str, Any]] = []

        def walk(d: Path, level: int) -> None:
            for child in sorted(d.iterdir()):
                if len(entries) >= MAX_LIST_ENTRIES:
                    return
                if child.is_dir():
                    entries.append({"name": str(child.relative_to(p)).replace("\\", "/"),
                                    "type": "dir", "size": 0})
                    if level < depth:
                        walk(child, level + 1)
                else:
                    try:
                        size = child.stat().st_size
                    except OSError:
                        size = 0
                    entries.append({"name": str(child.relative_to(p)).replace("\\", "/"),
                                    "type": "file", "size": size})

        walk(p, 1)
        return {"ok": True, "path": str(p), "entries": entries,
                "count": len(entries), "truncated": len(entries) >= MAX_LIST_ENTRIES}
    except OSError as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}
