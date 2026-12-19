"""T27 科研核心深化测试：CSL 导入 / 档案检索 / 结题报告 / 文献合并。"""

from __future__ import annotations

import json
import sys
from pathlib import Path


_PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_PROJECT_ROOT))

from sciforge.workbench import archive  # noqa: E402

CSL = json.dumps([
    {"id": "10.1/a", "type": "article-journal", "title": "Sparse Transformers",
     "author": [{"family": "Li", "given": "W."}, {"family": "Wang", "given": "Q."}],
     "container-title": ["NeurIPS"], "issued": {"date-parts": [[2025]]},
     "DOI": "10.1/a", "URL": "https://example.org/a"},
    {"id": "x2", "type": "webpage", "title": "Agent Survey",
     "issued": {"date-parts": [[2024]]}},
])

BIB = "@article{b1, title = {Sparse Transformers}, author = {Li, W.}, year = {2025}}"


def test_csl_json_import():
    r = archive.import_csl_json(CSL)
    assert r["ok"] and r["count"] == 2
    a = r["cards"][0]
    assert a["key"] == "10.1a" and a["type"] == "article"
    assert a["title"] == "Sparse Transformers"
    assert a["authors"] == "Li, W. and Wang, Q."
    assert a["venue"] == "NeurIPS" and a["year"] == "2025" and a["doi"] == "10.1/a"
    assert r["cards"][1]["type"] == "misc"


def test_csl_validation():
    assert archive.import_csl_json("")["ok"] is False
    assert archive.import_csl_json("not json")["ok"] is False
    assert archive.import_csl_json('[{"id": "x"}]')["ok"] is False


def test_import_any_format():
    assert archive.import_any_format(CSL)["count"] == 2
    assert archive.import_any_format(BIB)["count"] == 1
    assert archive.import_any_format("garbage")["ok"] is False


def test_archive_search_four_kinds():
    sessions = [{"name": "s1", "messages": [{"text": "研究剪枝方法", "ts": "2026-01-01"}]}]
    projects = [{"name": "p1", "timeline": [{"name": "grep", "result": "剪枝率", "ts": "2026-01-02"}]}]
    lit = [{"title": "剪枝综述", "authors": "Zhang", "year": "2024", "venue": "", "doi": ""}]
    skills = [{"name": "lit-tips", "description": "剪枝文献检索技巧"}]
    r = archive.archive_search("剪枝", sessions, projects, lit, skills)
    assert r["ok"] and r["total"] == 4 and len(r["hits"]) == 4
    kinds = {h["kind"] for h in r["hits"]}
    assert kinds == {"session", "project", "literature", "skill"}
    assert archive.archive_search("  ", [], [], [], [])["ok"] is False


def test_project_report():
    project = {"name": "剪枝课题", "data": {"timeline": [
        {"t": "user", "text": "研究结构化剪枝"},
        {"t": "tool", "name": "grep", "ok": True},
        {"t": "tool", "name": "grep", "ok": True},
        {"t": "tool", "name": "lean_check", "ok": False},
    ]}}
    r = archive.build_project_report(project)
    assert r["ok"] and r["stats"]["tool_runs"] == 3
    assert r["stats"]["pass_rate"] == "67%" and r["path"]
    assert Path(r["path"]).is_file()
    assert "67%" in r["markdown"] and "`grep` × 2" in r["markdown"]
    assert "1 次工具调用未通过" in r["markdown"]
    assert archive.build_project_report({"name": "空", "data": {"timeline": []}})["ok"] is False


def test_lit_merge():
    cards = [
        {"title": "Deep Pruning", "doi": "10.1/x", "year": "2024"},
        {"title": "deep  pruning!", "doi": "", "venue": "Nature", "authors": "Li"},  # 标题归一同条
        {"title": "Other Work", "doi": "10.2/y"},
    ]
    r = archive.lit_merge(cards)
    assert r["ok"] and r["count"] == 2 and r["duplicates"] == 1
    m = [c for c in r["cards"] if c["title"].startswith("Deep")]
    assert m[0]["venue"] == "Nature" and m[0]["authors"] == "Li" and m[0]["doi"] == "10.1/x"
    assert archive.lit_merge([])["ok"] is False


# ---------- MCP 协议级：100 工具 ----------

def test_t27_tools_registered_via_stdio(tmp_path):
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
                names = {t.name for t in (await s.list_tools()).tools}
                r1 = _text((await s.call_tool("csl_json_import", {"csl_text": CSL})).content)
                r2 = _text((await s.call_tool(
                    "archive_search",
                    {"query": "剪枝", "lit_cards": [{"title": "剪枝综述"}]})).content)
                r3 = _text((await s.call_tool("project_report", {"project": {
                    "name": "P", "data": {"timeline": [{"t": "tool", "name": "grep", "ok": True}]},
                }})).content)
                r4 = _text((await s.call_tool("lit_merge", {"cards": [
                    {"title": "A", "doi": "1"}, {"title": "A", "doi": "1"}]})).content)
                return names, r1, r2, r3, r4

    names, r1, r2, r3, r4 = asyncio.run(_run())
    assert {"csl_json_import", "archive_search", "project_report", "lit_merge"} <= names
    assert len(names) == 124
    assert json.loads(r1)["count"] == 2
    assert json.loads(r2)["total"] == 1
    assert json.loads(r3)["ok"] is True
    assert json.loads(r4)["duplicates"] == 1
