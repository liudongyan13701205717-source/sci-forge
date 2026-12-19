"""agent 包测试（T24）：文件读写/目录/网页抓取/通用搜索。"""

from __future__ import annotations

import json
import sys
from pathlib import Path


_PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_PROJECT_ROOT))

from sciforge.agent import fs, web  # noqa: E402


# ---------- fs ----------

def test_fs_write_read_roundtrip(tmp_path):
    p = tmp_path / "sub" / "a.txt"
    r = fs.write_file(str(p), "你好 sciforge\nline2")
    assert r["ok"] and r["bytes"] > 0
    r2 = fs.read_file(str(p))
    assert r2["ok"] and r2["content"] == "你好 sciforge\nline2"
    assert not r2["truncated"]


def test_fs_read_missing_and_truncation(tmp_path):
    assert fs.read_file(str(tmp_path / "nope.txt"))["ok"] is False
    p = tmp_path / "big.txt"
    p.write_text("x" * 100, encoding="utf-8")
    r = fs.read_file(str(p), max_bytes=10)
    assert r["truncated"] and len(r["content"]) <= 10


def test_fs_list(tmp_path):
    (tmp_path / "b.txt").write_text("12345", encoding="utf-8")
    (tmp_path / "c").mkdir()
    (tmp_path / "c" / "d.txt").write_text("y", encoding="utf-8")
    r = fs.list_dir(str(tmp_path), depth=1)
    names = {e["name"] for e in r["entries"]}
    assert names == {"b.txt", "c"}
    r2 = fs.list_dir(str(tmp_path), depth=2)
    assert "c/d.txt" in {e["name"] for e in r2["entries"]}
    assert fs.list_dir(str(tmp_path / "nope"))["ok"] is False


def test_fs_expanduser_home(monkeypatch):
    monkeypatch.setenv("USERPROFILE", str(Path.home()))
    r = fs.list_dir("~")
    assert r["ok"] and Path(r["path"]) == Path.home().resolve()


# ---------- web ----------

def test_fetch_url_offline(monkeypatch):
    monkeypatch.setenv("SCI_FORGE_OFFLINE", "1")
    assert web.fetch_url("https://example.com")["ok"] is False


def test_fetch_url_bad_scheme():
    assert web.fetch_url("ftp://x")["ok"] is False
    assert web.fetch_url("")["ok"] is False


def test_search_web_offline_and_empty(monkeypatch):
    monkeypatch.setenv("SCI_FORGE_OFFLINE", "1")
    assert web.search_web("x")["ok"] is False
    monkeypatch.setenv("SCI_FORGE_OFFLINE", "0")
    assert web.search_web("  ")["ok"] is False


def _ddg_page() -> bytes:
    return (
        '<a rel="nofollow" class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.com%2Fa">'
        "Example <b>A</b></a>"
        '<a class="result__snippet" href="#">Snip <em>one</em> text</a>'
        '<a rel="nofollow" class="result__a" href="https://direct.example.com/b">Direct B</a>'
    ).encode()


def test_search_web_parse(monkeypatch):
    monkeypatch.setenv("SCI_FORGE_OFFLINE", "0")
    monkeypatch.setattr(web, "_get", lambda url, timeout: (200, "text/html", _ddg_page()))
    r = web.search_web("sciforge", limit=5)
    assert r["ok"] and r["count"] == 2
    assert r["results"][0]["url"] == "https://example.com/a"
    assert r["results"][0]["title"] == "Example A"
    assert r["results"][0]["snippet"] == "Snip one text"
    assert r["results"][1]["url"] == "https://direct.example.com/b"


def test_fetch_url_html_to_text(monkeypatch):
    monkeypatch.setenv("SCI_FORGE_OFFLINE", "0")
    page = (b"<html><script>var x=1;</script><style>.c{}</style>"
            b"<body><h1>Hi</h1><p>World &amp; more</p></body></html>")
    monkeypatch.setattr(web, "_get",
                        lambda url, timeout: (200, "text/html; charset=utf-8", page))
    r = web.fetch_url("https://example.com/x")
    assert r["ok"] and r["status"] == 200
    assert "Hi" in r["text"] and "World & more" in r["text"]
    assert "var x" not in r["text"] and ".c{}" not in r["text"]


def test_fetch_url_binary_rejected(monkeypatch):
    monkeypatch.setenv("SCI_FORGE_OFFLINE", "0")
    monkeypatch.setattr(web, "_get", lambda url, timeout: (200, "image/png", b"\x89PNG"))
    r = web.fetch_url("https://example.com/i.png")
    assert r["ok"] is False and "png" in r["error"]


# ---------- MCP 协议级：89 工具 + 5 个新工具可发现可调用 ----------

def test_agent_tools_registered_via_stdio(tmp_path):
    import asyncio
    import os
    import re

    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    env = dict(os.environ)
    env["PYTHONPATH"] = str(_PROJECT_ROOT) + os.pathsep + env.get("PYTHONPATH", "")
    env["SCI_FORGE_OFFLINE"] = "1"
    params = StdioServerParameters(
        command=sys.executable, args=["-m", "sciforge.server"],
        cwd=str(_PROJECT_ROOT), env=env)

    def _text(content):
        for b in content:
            if getattr(b, "text", None) is not None:
                return re.sub(r"\x1b\[[0-9;]*m", "", b.text)
        return ""

    target = tmp_path / "roundtrip.txt"

    async def _run():
        async with stdio_client(params) as (r, w):
            async with ClientSession(r, w) as s:
                await s.initialize()
                tools = await s.list_tools()
                names = {t.name for t in tools.tools}
                r1 = _text((await s.call_tool(
                    "fs_write", {"path": str(target), "content": "协议级写入"})).content)
                r2 = _text((await s.call_tool("fs_read", {"path": str(target)})).content)
                r3 = _text((await s.call_tool("fs_list", {"path": str(tmp_path)})).content)
                r4 = _text((await s.call_tool("web_fetch", {"url": "ftp://x"})).content)
                r5 = _text((await s.call_tool("web_search", {"query": "  "})).content)
                return names, r1, r2, r3, r4, r5

    names, r1, r2, r3, r4, r5 = asyncio.run(_run())
    expected = {"fs_read", "fs_write", "fs_list", "web_fetch", "web_search"}
    assert expected <= names, f"缺少：{expected - names}"
    assert len(names) == 89
    assert json.loads(r1)["ok"] is True
    assert json.loads(r2)["content"] == "协议级写入"
    assert json.loads(r3)["count"] >= 1
    assert json.loads(r4)["ok"] is False
    assert json.loads(r5)["ok"] is False
