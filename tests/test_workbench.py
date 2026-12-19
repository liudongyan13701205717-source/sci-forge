"""workbench 包测试（T23）：模板/LaTeX 大纲/BibTeX/审稿 prompt/跨会话搜索（纯函数，离线）。"""

from __future__ import annotations

import json
import sys
from pathlib import Path


_PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_PROJECT_ROOT))

from sciforge.workbench import bibtex, latex, review, search, templates  # noqa: E402


def test_templates_list_and_get():
    all_t = templates.list_templates()
    assert len(all_t) == 6
    ids = {t["id"] for t in all_t}
    assert {"literature-review", "preregistration"} <= ids
    t = templates.get_template("methods-paper")
    assert t and "method" in t["sections"]
    assert templates.get_template("nope") is None


def test_latex_outline():
    tex = "\\documentclass{article}\n\\section{引言}\n正文\n\\subsection{方法}\n"
    r = latex.outline(tex)
    assert r["ok"] and r["sections"] == 2
    assert r["outline"][0] == {"level": "section", "title": "引言", "line": 1}
    assert r["outline"][1]["level"] == "subsection"


def test_bibtex_article_and_misc():
    r = bibtex.make_entry("Deep Pruning", doi="10.1/x", authors="Zhang, S. and Li, W.",
                          year="2024", venue="Nature")
    assert r["ok"] and r["bibtex"].startswith("@article{")
    assert "journal = {Nature}" in r["bibtex"] and "doi = {10.1/x}" in r["bibtex"]
    assert r["key"] == "zhang_2024_deep"
    r2 = bibtex.make_entry("Untitled Study")
    assert r2["bibtex"].startswith("@misc{") and "howpublished" in r2["bibtex"]


def test_review_prompt_truncation():
    r = review.build_deep_review_prompt("短文", claim_strength={"claims": 1},
                                        detect_style={"style": "学术"})
    assert r["ok"] and not r["truncated"] and "短文" in r["prompt"]
    assert "主张强度" in r["prompt"] and "文体检测" in r["prompt"]
    long = review.build_deep_review_prompt("字" * 40000)
    assert long["truncated"] and "已截断至 32k 字符" in long["prompt"]
    assert len(long["prompt"]) < 33000


def test_search_sessions(tmp_path, monkeypatch):
    monkeypatch.setattr(search, "_sessions_dir", lambda: tmp_path)
    (tmp_path / "a.json").write_text(json.dumps({
        "session_id": "a", "name": "s1",
        "data": {"messages": [
            {"t": "user", "text": "研究剪枝方法"},
            {"t": "tool", "name": "x", "args": {}, "ok": True, "result": "剪枝率 50%"},
            {"t": "user", "text": "无关"},
        ]}}), encoding="utf-8")
    r = search.search_sessions("剪枝")
    assert r["ok"] and r["total"] == 2 and len(r["hits"]) == 2
    assert all("剪枝" in h["snippet"] for h in r["hits"])
    assert search.search_sessions("  ")["ok"] is False


def test_search_sessions_no_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(search, "_sessions_dir", lambda: tmp_path / "nope")
    r = search.search_sessions("x")
    assert r["ok"] and r["hits"] == [] and "note" in r


def test_workbench_tools_registered_via_stdio():
    """6 个新工具经 MCP 协议可发现并可调用。"""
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

    async def _run():
        async with stdio_client(params) as (r, w):
            async with ClientSession(r, w) as s:
                await s.initialize()
                tools = await s.list_tools()
                names = {t.name for t in tools.tools}
                r1 = _text((await s.call_tool("research_templates", {})).content)
                r2 = _text((await s.call_tool(
                    "latex_outline", {"tex": "\section{A}\n\subsection{B}"})).content)
                r3 = _text((await s.call_tool(
                    "bibtex_from_metadata",
                    {"title": "T", "authors": "Zhang, S.", "year": "2024"})).content)
                r4 = _text((await s.call_tool("session_search", {"query": "x"})).content)
                return names, r1, r2, r3, r4

    names, r1, r2, r3, r4 = asyncio.run(_run())
    expected = {"research_templates", "research_template", "latex_outline",
                "bibtex_from_metadata", "review_prompt", "session_search"}
    assert expected <= names, f"缺少：{expected - names}"
    assert len(names) == 119
    assert len(json.loads(r1)["templates"]) == 6
    assert json.loads(r2)["sections"] == 2
    assert json.loads(r3)["bibtex"].startswith("@")
    assert json.loads(r4)["ok"] is True
