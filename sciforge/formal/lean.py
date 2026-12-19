"""Lean 4 形式化验证：定位 lean 可执行文件、真实校验、定理骨架、学科适用名单。

设计文档：docs/superpowers/specs/2026-12-13-lean4-formal-verification-design.md
约束：stdlib only；Lean 未安装时走结构化降级，不抛异常。
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

__all__ = [
    "find_lean",
    "lean_check",
    "lean_scaffold",
    "parse_diagnostics",
    "is_lean_capable",
    "LEAN_CAPABLE_DISCIPLINES",
]

_DIAG_RE = re.compile(
    r"^[^\s:]+\.lean:(\d+):(\d+):\s+(error|warning|information):\s?(.*)$",
    re.MULTILINE,
)


def find_lean() -> str | None:
    """定位 lean 可执行文件：PATH 优先，其次 elan 默认安装位置。未找到返回 None。"""
    exe = shutil.which("lean")
    if exe:
        return exe
    home = Path.home() / ".elan" / "bin"
    for name in ("lean.exe", "lean"):
        p = home / name
        if p.is_file():
            return str(p)
    return None


def _lean_version(lean: str) -> str | None:
    try:
        r = subprocess.run([lean, "--version"], capture_output=True, text=True, timeout=30)
        line = (r.stdout or "").strip().splitlines()
        return line[0] if line else None
    except Exception:
        return None


def parse_diagnostics(text: str) -> list[dict]:
    """解析 Lean 4 编译输出为结构化诊断列表。

    识别 ``file.lean:line:col: severity: message``（error/warning/information）。
    """
    out: list[dict] = []
    for m in _DIAG_RE.finditer(text or ""):
        out.append({
            "severity": m.group(3),
            "line": int(m.group(1)),
            "col": int(m.group(2)),
            "message": m.group(4).strip(),
        })
    return out


def lean_check(code: str, timeout: int = 60) -> dict:
    """把 Lean 4 代码写入临时文件并调用 lean CLI 校验。

    返回结构化结果，键固定为：
    ok / degraded / timed_out / diagnostics / elapsed_ms / lean_version / message。
    纯 Lean 4 core 环境（无 mathlib）。
    """
    result: dict = {
        "ok": False,
        "degraded": False,
        "timed_out": False,
        "diagnostics": [],
        "elapsed_ms": 0,
        "lean_version": None,
        "message": "",
    }
    lean = find_lean()
    if not lean:
        result["degraded"] = True
        result["message"] = "未检测到 Lean 4 工具链（lean 不在 PATH，也未安装于 ~/.elan/bin）。" \
                            "安装方式：winget install Lean.Elan 后运行 elan toolchain install stable。"
        return result
    result["lean_version"] = _lean_version(lean)
    path = ""
    start = time.monotonic()
    try:
        with tempfile.NamedTemporaryFile(
            "w", suffix=".lean", delete=False, encoding="utf-8"
        ) as f:
            f.write(code)
            path = f.name
        try:
            r = subprocess.run(
                [lean, path], capture_output=True, text=True,
                timeout=timeout, encoding="utf-8", errors="replace",
            )
        except subprocess.TimeoutExpired:
            result["timed_out"] = True
            result["message"] = f"Lean 校验超时（>{timeout}s）"
            return result
        text = (r.stderr or "") + "\n" + (r.stdout or "")
        result["diagnostics"] = parse_diagnostics(text)
        has_error = any(d["severity"] == "error" for d in result["diagnostics"])
        result["ok"] = r.returncode == 0 and not has_error
        if result["ok"]:
            result["message"] = "校验通过"
        else:
            first = result["diagnostics"][0] if result["diagnostics"] else None
            result["message"] = (
                f"第 {first['line']} 行：{first['message']}" if first
                else f"lean 退出码 {r.returncode}"
            )
        return result
    except Exception as e:  # noqa: BLE001 —— 结构化降级，绝不外抛
        result["degraded"] = True
        result["message"] = f"lean 调用失败：{e}"
        return result
    finally:
        if path:
            try:
                os.unlink(path)
            except OSError:
                pass
        result["elapsed_ms"] = int((time.monotonic() - start) * 1000)
