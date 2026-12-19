"""shell 工具（移植自 OpenCode 官方 shell 语义）。

对齐 `packages/core/src/tool/plugin/shell.ts`：
- command/workdir/timeout（OpenCode 用毫秒；这里同参数名 timeout_ms，
  默认 120000，上限 600000）。
- 组合 stdout+stderr；全量输出落盘到 tool-output 目录，返回有界尾部，
  截断时带全量输出路径（"Shell stores combined process output in its backing
  file and returns a bounded tail with the full-output path when truncated."）。
"""

from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path
from typing import Any

DEFAULT_TIMEOUT_MS = 120_000
MAX_TIMEOUT_MS = 600_000
TAIL_CHARS = 32_000

_MAX_LINES = 2000


def _output_dir() -> Path:
    d = Path.home() / ".sciforge-desktop" / "tool-output"
    d.mkdir(parents=True, exist_ok=True)
    return d


def run_shell(command: str, workdir: str = "",
              timeout_ms: int = DEFAULT_TIMEOUT_MS) -> dict[str, Any]:
    """执行 shell 命令，返回有界输出尾部 + 全量输出路径。"""
    command = str(command or "").strip()
    if not command:
        return {"ok": False, "error": "command 为空"}
    timeout_ms = max(1000, min(int(timeout_ms or DEFAULT_TIMEOUT_MS), MAX_TIMEOUT_MS))
    cwd = Path(workdir).expanduser() if workdir else Path.cwd()
    if not cwd.is_dir():
        return {"ok": False, "error": f"workdir 不存在: {workdir}"}
    started = time.monotonic()
    try:
        proc = subprocess.run(
            command, shell=True, cwd=str(cwd), capture_output=True,
            timeout=timeout_ms / 1000,
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        )
        code = proc.returncode
        combined = (proc.stdout or b"") + (proc.stderr or b"")
        timed_out = False
    except subprocess.TimeoutExpired as e:
        code = -1
        timed_out = True
        out = e.stdout or b""
        err = e.stderr or b""
        combined = out + err
    except OSError as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}
    duration_ms = int((time.monotonic() - started) * 1000)
    text = combined.decode("utf-8", errors="replace")
    full_path = None
    truncated = False
    try:
        stamp = time.strftime("%Y%m%d-%H%M%S")
        full_path = _output_dir() / f"shell-{stamp}-{os.getpid()}.log"
        full_path.write_text(text, encoding="utf-8")
    except OSError:
        full_path = None
    if len(text) > TAIL_CHARS:
        text = text[-TAIL_CHARS:]
        truncated = True
    lines = text.split("\n")
    if len(lines) > _MAX_LINES:
        text = "\n".join(lines[-_MAX_LINES:])
        truncated = True
    result: dict[str, Any] = {
        "ok": not timed_out,
        "exit_code": code,
        "duration_ms": duration_ms,
        "workdir": str(cwd).replace("\\", "/"),
        "output": text,
        "truncated": truncated,
    }
    if timed_out:
        result["error"] = f"命令超时（>{timeout_ms}ms），已终止"
    if truncated and full_path is not None:
        result["full_output_path"] = str(full_path).replace("\\", "/")
        result["output"] = ("[Output truncated. Full combined output saved to: "
                            f"{result['full_output_path']}]\n\n" + text)
    return result
