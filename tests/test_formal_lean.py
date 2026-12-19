"""Lean 4 形式化验证模块测试（离线确定性；真实 Lean 校验单独标记）。"""

from __future__ import annotations

import subprocess

import pytest

from sciforge.formal import lean as lean_mod
from sciforge.formal.lean import find_lean, parse_diagnostics


def test_find_lean_returns_none_or_str():
    r = find_lean()
    assert r is None or (isinstance(r, str) and r)


def test_parse_diagnostics_error_line():
    ds = parse_diagnostics("t.lean:3:5: error: unknown identifier 'x'")
    assert len(ds) == 1
    d = ds[0]
    assert d["severity"] == "error"
    assert d["line"] == 3
    assert d["col"] == 5
    assert "unknown identifier" in d["message"]


def test_parse_diagnostics_warning_and_info():
    text = (
        "t.lean:1:1: warning: unused variable 'h'\n"
        "t.lean:2:1: information: declaration uses 'sorry'\n"
    )
    ds = parse_diagnostics(text)
    assert [d["severity"] for d in ds] == ["warning", "information"]
    assert ds[1]["line"] == 2


def test_check_degraded_without_lean(monkeypatch):
    monkeypatch.setattr(lean_mod, "find_lean", lambda: None)
    r = lean_mod.lean_check("theorem t : 1 + 1 = 2 := rfl")
    assert r["ok"] is False
    assert r["degraded"] is True
    assert "message" in r and r["message"]


def test_check_timeout(monkeypatch):
    monkeypatch.setattr(lean_mod, "find_lean", lambda: "lean")

    def _hang(*a, **k):
        raise subprocess.TimeoutExpired(cmd="lean", timeout=1)

    monkeypatch.setattr(lean_mod.subprocess, "run", _hang)
    r = lean_mod.lean_check("theorem t : True := trivial")
    assert r["ok"] is False
    assert r["degraded"] is False
    assert r["timed_out"] is True


def test_check_invokes_lean_and_parses(monkeypatch):
    monkeypatch.setattr(lean_mod, "find_lean", lambda: "/fake/lean")

    class _R:
        returncode = 1
        stdout = ""
        stderr = "t.lean:1:1: error: declaration uses 'sorry'\n"

    captured = {}

    def _run(cmd, **k):
        captured["cmd"] = cmd
        return _R()

    monkeypatch.setattr(lean_mod.subprocess, "run", _run)
    r = lean_mod.lean_check("theorem t : True := by sorry")
    assert captured["cmd"][0] == "/fake/lean"
    assert r["ok"] is False
    assert r["degraded"] is False
    assert len(r["diagnostics"]) == 1
    assert r["diagnostics"][0]["severity"] == "error"


def test_scaffold_contains_theorem_and_sorry():
    from sciforge.formal.lean import lean_scaffold
    out = lean_scaffold("任意两个偶数之和是偶数")
    assert "theorem" in out
    assert ":= by sorry" in out
    assert "-- 陈述：" in out


def test_scaffold_prose_statement():
    from sciforge.formal.lean import lean_scaffold
    out = lean_scaffold("这是一段没有任何数学结构的散文，说了些别的什么。", context="背景材料")
    assert "theorem" in out
    assert "背景材料" in out


def test_scaffold_empty_raises():
    from sciforge.formal.lean import lean_scaffold
    with pytest.raises(ValueError):
        lean_scaffold("   ")


def test_is_lean_capable_math_true():
    assert lean_mod.is_lean_capable("mathematics") is True


def test_is_lean_capable_history_false():
    assert lean_mod.is_lean_capable("history") is False


def test_parse_diagnostics_windows_drive_path():
    """Windows 绝对路径（含盘符冒号）不破坏解析。"""
    ds = parse_diagnostics(
        r"C:\Users\Fisher\AppData\Local\Temp\tmp1.lean:1:0: error: Not a definitional equality"
    )
    assert len(ds) == 1
    assert ds[0]["line"] == 1 and ds[0]["severity"] == "error"
    assert "definitional" in ds[0]["message"]
