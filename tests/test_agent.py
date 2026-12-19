"""agent 包测试（T24-2）：OpenCode 八件套语义移植验证。

对齐 anomalyco/opencode packages/core/src/tool/plugin 的行为契约：
read 分页/行号/next/目录/二进制/did-you-mean、write 覆盖+mkdir、
edit 唯一性/replaceAll/空白容错、shell 超时+落盘、glob/grep、
webfetch 三格式+HTML→Markdown、websearch 解析。
"""

from __future__ import annotations

import os
import sys
from pathlib import Path


_PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_PROJECT_ROOT))

from sciforge.agent import fs, fsindex, shell, web  # noqa: E402


# ---------- read（OpenCode read 语义） ----------

def test_write_then_read_line_numbers(tmp_path):
    p = tmp_path / "a.txt"
    r = fs.write_file(str(p), "第一行\n第二行\n第三行")
    assert r["ok"] and r["existed"] is False
    assert r["message"].startswith("Created file successfully:")
    r2 = fs.read_file(str(p))
    lines = r2["content"].split("\n")
    assert lines[0] == f"Read file {str(p).replace(chr(92), '/')}, lines 1-3 of 3"
    assert lines[1] == "1: 第一行"
    assert r2["next"] is None and not r2["truncated"]


def test_read_write_overwrite_message(tmp_path):
    p = tmp_path / "a.txt"
    fs.write_file(str(p), "old")
    r = fs.write_file(str(p), "new")
    assert r["existed"] is True and r["message"].startswith("Wrote file successfully:")


def test_read_pagination_next(tmp_path):
    p = tmp_path / "big.txt"
    fs.write_file(str(p), "\n".join(f"line{i}" for i in range(1, 51)))
    r = fs.read_file(str(p), offset=1, limit=10)
    assert r["next"] == 11 and r["truncated"]
    assert "Continue reading with offset: 11" in r["content"]
    r2 = fs.read_file(str(p), offset=45, limit=10)
    assert "lines 45-50" in r2["content"] and r2["next"] is None


def test_read_offset_past_end_returns_tail(tmp_path):
    p = tmp_path / "t.txt"
    fs.write_file(str(p), "\n".join(f"l{i}" for i in range(1, 6)))
    r = fs.read_file(str(p), offset=100)
    assert r["ok"] and "past the end" in r["content"] and "5 lines" in r["content"]
    assert "1: l1" in r["content"]


def test_read_directory_paged(tmp_path):
    (tmp_path / "b.txt").write_text("x", encoding="utf-8")
    (tmp_path / "sub").mkdir()
    r = fs.read_file(str(tmp_path))
    assert r["type"] == "directory"
    assert "Read directory" in r["content"]
    assert "dir sub" in r["content"] and "file b.txt" in r["content"]


def test_read_binary_rejected(tmp_path):
    p = tmp_path / "x.bin"
    p.write_bytes(b"ok\x00\x00binary")
    r = fs.read_file(str(p))
    assert r["ok"] is False and "Binary file" in r["error"]


def test_read_missing_did_you_mean(tmp_path):
    (tmp_path / "config.json").write_text("x", encoding="utf-8")
    r = fs.read_file(str(tmp_path / "conf.json"))
    assert r["ok"] is False and r["error"].startswith("File not found:")
    assert "Did you mean" in r["error"] and "config.json" in r["error"]


def test_read_missing_folder_nearest(tmp_path):
    r = fs.read_file(str(tmp_path / "nope" / "deep.txt"))
    assert r["ok"] is False
    assert "The folder" in r["error"] and "nearest" in r["error"]


def test_read_oversized_line(tmp_path):
    p = tmp_path / "huge.txt"
    fs.write_file(str(p), "x" * (300 * 1024))
    r = fs.read_file(str(p))
    assert r["truncated"] and "only its first 2000 characters" in r["content"]


def test_read_limit_must_be_positive(tmp_path):
    assert fs.read_file(str(tmp_path), limit=0)["ok"] is False


# ---------- edit（OpenCode edit 语义） ----------

def test_edit_unique_and_replace_all(tmp_path):
    p = tmp_path / "c.py"
    fs.write_file(str(p), "a = 1\nb = 2\na = 3\n")
    r = fs.edit_file(str(p), "b = 2", "b = 22")
    assert r["ok"] and r["replacements"] == 1
    assert "b = 22" in fs.read_file(str(p))["content"]
    r2 = fs.edit_file(str(p), "a = ", "z = ", replace_all=True)
    assert r2["replacements"] == 2
    assert fs.read_file(str(p))["content"].count("z = ") == 2


def test_edit_multiple_without_replace_all(tmp_path):
    p = tmp_path / "m.txt"
    fs.write_file(str(p), "x\nx\nx")
    r = fs.edit_file(str(p), "x", "y")
    assert r["ok"] is False and "3" in r["error"] and "replaceAll" in r["error"]


def test_edit_same_strings_rejected(tmp_path):
    p = tmp_path / "s.txt"
    fs.write_file(str(p), "same")
    r = fs.edit_file(str(p), "same", "same")
    assert r["ok"] is False and "must differ" in r["error"]


def test_edit_zero_hits_whitespace_hint(tmp_path):
    p = tmp_path / "w.txt"
    fs.write_file(str(p), "def  foo():\n    return 1\n")
    r = fs.edit_file(str(p), "def foo():", "def bar():")
    assert r["ok"] is False and "not found" in r["error"]
    assert "空白容错" in r["error"]  # 缩进差异命中提示


# ---------- shell（OpenCode shell 语义） ----------

def test_shell_basic_and_exit_code():
    r = shell.run_shell("echo hello-sciforge")
    assert r["ok"] and r["exit_code"] == 0 and "hello-sciforge" in r["output"]


def test_shell_timeout():
    cmd = "ping -n 5 127.0.0.1" if os.name == "nt" else "sleep 5"
    r = shell.run_shell(cmd, timeout_ms=1500)
    assert r["ok"] is False and "超时" in r["error"]


def test_shell_full_output_backing_file(tmp_path):
    r = shell.run_shell("echo ok", workdir=str(tmp_path))
    assert Path(r["workdir"]).resolve() == tmp_path.resolve()
    if r.get("full_output_path"):
        assert Path(r["full_output_path"]).is_file()


def test_shell_validation():
    assert shell.run_shell("")["ok"] is False
    assert shell.run_shell("echo x", workdir="Z:/definitely/missing")["ok"] is False


# ---------- glob / grep（OpenCode 语义） ----------

def test_glob_recursive_and_hidden(tmp_path):
    (tmp_path / "a.ts").write_text("x", encoding="utf-8")
    sub = tmp_path / "src" / "deep"
    sub.mkdir(parents=True)
    (sub / "b.ts").write_text("x", encoding="utf-8")
    (tmp_path / ".hidden.ts").write_text("x", encoding="utf-8")
    r = fsindex.glob_files("**/*.ts", path=str(tmp_path))
    assert r["ok"] and sorted(r["files"]) == ["a.ts", "src/deep/b.ts"]
    rh = fsindex.glob_files("**/*.ts", path=str(tmp_path), hidden=True)
    assert ".hidden.ts" in rh["files"]
    rg = fsindex.glob_files("*.ts", path=str(tmp_path))
    assert rg["files"] == ["a.ts"]  # 非 ** 只匹配当前层
    assert fsindex.glob_files("", path=str(tmp_path))["ok"] is False


def test_grep_regex_literal_case_context(tmp_path):
    p = tmp_path / "code.py"
    p.write_text("def foo():\n    return Hello_World\n# hello world comment\n",
                 encoding="utf-8")
    r = fsindex.grep_search("hello.world", path=str(tmp_path))
    assert r["count"] == 2  # 默认大小写不敏感 + . 通配
    rc = fsindex.grep_search("hello world", path=str(tmp_path), literal=True)
    assert rc["count"] == 1 and rc["matches"][0]["line"] == 3
    rs = fsindex.grep_search("Hello_World", path=str(tmp_path), case_sensitive=True)
    assert rs["count"] == 1 and rs["matches"][0]["line"] == 2
    rx = fsindex.grep_search("return", path=str(tmp_path), context=1)
    assert "context" in rx["matches"][0] and "def foo" in rx["matches"][0]["context"]
    bad = fsindex.grep_search("(unclosed", path=str(tmp_path))
    assert bad["ok"] is False and "无效正则" in bad["error"]


def test_grep_skips_binary_and_junk_dirs(tmp_path):
    (tmp_path / "x.bin").write_bytes(b"a\x00b")
    junk = tmp_path / ".git"
    junk.mkdir()
    (junk / "y.txt").write_text("needles in git dir", encoding="utf-8")
    (tmp_path / "z.txt").write_text("needle here", encoding="utf-8")
    r = fsindex.grep_search("needle", path=str(tmp_path))
    assert r["count"] == 1 and "z.txt" in r["matches"][0]["file"]


# ---------- webfetch（OpenCode 三格式 + HTML→Markdown） ----------

def test_fetch_offline_and_validation(monkeypatch):
    monkeypatch.setenv("SCI_FORGE_OFFLINE", "1")
    assert web.fetch_url("https://example.com")["ok"] is False
    monkeypatch.setenv("SCI_FORGE_OFFLINE", "0")
    assert web.fetch_url("ftp://x")["ok"] is False
    assert web.fetch_url("https://x", format="rss")["ok"] is False


def test_html_to_markdown():
    page = ('<html><head><style>.x{}</style></head><body>'
            '<h1>Title</h1><p>Hello <a href="/next">link</a> and <b>bold</b>.</p>'
            '<ul><li>one</li><li>two</li></ul>'
            '<pre><code>print(1)</code></pre>'
            '<script>var evil=1;</script></body></html>')
    md = web.html_to_markdown(page)
    assert "# Title" in md
    assert "[link](/next)" in md and "**bold**" in md
    assert "- one" in md and "- two" in md
    assert "```\nprint(1)\n```" in md
    assert "var evil" not in md and ".x{}" not in md


def test_fetch_formats(monkeypatch):
    monkeypatch.setenv("SCI_FORGE_OFFLINE", "0")
    page = b"<html><body><h1>Hi</h1><p>Para <b>x</b></p></body></html>"
    monkeypatch.setattr(web, "_get",
                        lambda url, timeout: (200, "text/html; charset=utf-8", page, url))
    rm = web.fetch_url("https://e.com/a", format="markdown")
    assert rm["ok"] and "# Hi" in rm["text"] and "Para **x**" in rm["text"]
    rt = web.fetch_url("https://e.com/a", format="text")
    assert "Hi" in rt["text"] and "<h1>" not in rt["text"]
    rh = web.fetch_url("https://e.com/a", format="html")
    assert "<h1>Hi</h1>" in rh["text"]
    rj = web.fetch_url("https://e.com/a", format="markdown")
    assert rj["status"] == 200 and rj["final_url"].endswith("/a")


def test_fetch_json_passthrough(monkeypatch):
    monkeypatch.setenv("SCI_FORGE_OFFLINE", "0")
    monkeypatch.setattr(web, "_get",
                        lambda url, timeout: (200, "application/json", b'{"a": 1}', url))
    r = web.fetch_url("https://api.e.com")
    assert r["ok"] and r["text"] == '{"a": 1}' and r["format"] == "markdown"


# ---------- websearch ----------

def test_search_validation_and_offline(monkeypatch):
    monkeypatch.setenv("SCI_FORGE_OFFLINE", "1")
    assert web.search_web("x")["ok"] is False
    monkeypatch.setenv("SCI_FORGE_OFFLINE", "0")
    assert web.search_web("  ")["ok"] is False


def test_search_parse(monkeypatch):
    monkeypatch.setenv("SCI_FORGE_OFFLINE", "0")
    page = (
        '<a rel="nofollow" class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.com%2Fa">'
        "Example <b>A</b></a>"
        '<a class="result__snippet" href="#">Snip <em>one</em></a>'
        '<a rel="nofollow" class="result__a" href="https://direct.example.com/b">Direct B</a>'
    ).encode()
    monkeypatch.setattr(web, "_get", lambda url, timeout: (200, "text/html", page, url))
    r = web.search_web("sciforge", limit=5)
    assert r["ok"] and r["provider"] == "duckduckgo" and r["count"] == 2
    assert r["results"][0]["url"] == "https://example.com/a"
    assert r["results"][0]["title"] == "Example A"
    assert r["results"][0]["snippet"] == "Snip one"


# ---------- MCP 协议级：92 工具 + 八件套可发现可调用 ----------

def test_agent_tools_registered_via_stdio(tmp_path):
    import asyncio
    import json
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
                    "write", {"path": str(target), "content": "第一行\n第二行"})).content)
                r2 = _text((await s.call_tool("read", {"path": str(target)})).content)
                r3 = _text((await s.call_tool(
                    "edit", {"path": str(target), "old_string": "第二行",
                             "new_string": "第 2 行"})).content)
                r4 = _text((await s.call_tool(
                    "grep", {"pattern": "第", "path": str(tmp_path)})).content)
                r5 = _text((await s.call_tool(
                    "glob", {"pattern": "*.txt", "path": str(tmp_path)})).content)
                r6 = _text((await s.call_tool(
                    "read", {"path": str(tmp_path)})).content)
                r7 = _text((await s.call_tool("web_fetch", {"url": "ftp://x"})).content)
                r8 = _text((await s.call_tool("web_search", {"query": "  "})).content)
                return names, r1, r2, r3, r4, r5, r6, r7, r8

    names, r1, r2, r3, r4, r5, r6, r7, r8 = asyncio.run(_run())
    expected = {"read", "write", "edit", "shell", "glob", "grep",
                "web_fetch", "web_search"}
    assert expected <= names, f"缺少：{expected - names}"
    assert len(names) == 131
    assert json.loads(r1)["message"].startswith("Created file successfully:")
    assert "1: 第一行" in json.loads(r2)["content"]
    assert json.loads(r3)["replacements"] == 1
    assert json.loads(r4)["count"] >= 1
    assert json.loads(r5)["count"] >= 1
    assert json.loads(r6)["type"] == "directory"
    assert json.loads(r7)["ok"] is False
    assert json.loads(r8)["ok"] is False
