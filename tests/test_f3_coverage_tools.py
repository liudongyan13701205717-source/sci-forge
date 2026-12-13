"""F3 审查建议补测：8 个无直接测试覆盖工具的 MCP 协议级测试。

来源：F3 审查第一轮建议「为 8 个无直接测试覆盖的工具添加端到端测试」
（review_panel_intake / select_guidelines / claims_evidence_matrix 为兼容别名，
prisma_review / convert_citation / convert_citation_all / calibrate_style /
score_style_text 为新工具）。经 stdio 真实调用，别名同时断言与正名输出等价。

离线确定性验证（SCI_FORGE_OFFLINE=1）：验证协议级可发现 + 可调用 + 输出契约。

运行：python -m pytest tests/test_f3_coverage_tools.py -v
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import sys

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

COVERAGE_TOOLS = {
    "review_panel_intake",
    "select_guidelines",
    "claims_evidence_matrix",
    "prisma_review",
    "convert_citation",
    "convert_citation_all",
    "calibrate_style",
    "score_style_text",
}

_BIBTEX = (
    "@article{demo2024,\n"
    "  author = {Zhang, San},\n"
    "  title = {Deep Learning},\n"
    "  journal = {Nature},\n"
    "  year = {2024},\n"
    "}\n"
)


def _clean(text: str) -> str:
    return re.sub(r"\x1b\[[0-9;]*m", "", text)


def _text_of(content) -> str:
    for block in content:
        text = getattr(block, "text", None)
        if text is not None:
            return _clean(text)
    return ""


def _json_of(content) -> dict:
    return json.loads(_text_of(content))


def _params(offline: bool = True):
    env = dict(os.environ)
    env["PYTHONPATH"] = _PROJECT_ROOT + os.pathsep + env.get("PYTHONPATH", "")
    if offline:
        env["SCI_FORGE_OFFLINE"] = "1"
    return StdioServerParameters(
        command=sys.executable,
        args=["-m", "sciforge.server"],
        cwd=_PROJECT_ROOT,
        env=env,
    )


def test_coverage_tools_registered_via_stdio():
    """MCP server 经 stdio 启动，8 个补测工具全部可发现。"""

    async def _run():
        async with stdio_client(_params()) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = await session.list_tools()
                return {t.name for t in tools.tools}

    names = asyncio.run(_run())
    assert COVERAGE_TOOLS.issubset(names), f"缺少工具：{COVERAGE_TOOLS - names}"


def test_alias_tools_equivalent_to_canonical():
    """三个兼容别名与正名输出逐键等价（同会话同参对比）。"""

    async def _run():
        async with stdio_client(_params()) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                intake = {
                    "paper_id": "p1",
                    "mode": "full",
                    "authorization": {"authorized": True},
                    "conflict_of_interest": {"declared": True, "resolved": True},
                    "external_services": [],
                }
                r_alias = _json_of(
                    (await session.call_tool(
                        "review_panel_intake", {"intake": intake}
                    )).content
                )
                r_canon = _json_of(
                    (await session.call_tool(
                        "validate_review_intake", {"intake": intake}
                    )).content
                )
                assert r_alias == r_canon
                assert r_alias["ok"] is True
                assert r_alias["status"] == "READY_FOR_LOCAL_REVIEW"

                r_alias = _json_of(
                    (await session.call_tool(
                        "select_guidelines",
                        {"design": "randomized controlled trial"},
                    )).content
                )
                r_canon = _json_of(
                    (await session.call_tool(
                        "select_reporting_guidelines",
                        {"design": "randomized controlled trial"},
                    )).content
                )
                assert r_alias == r_canon
                assert "CONSORT" in r_alias["selected"]

                claims = [{"id": "C1", "text": "剪枝降低延迟 23%"}]
                evidence = [{"id": "E1", "text": "实验显示剪枝使延迟降低 23%"}]
                r_alias = _json_of(
                    (await session.call_tool(
                        "claims_evidence_matrix",
                        {"claims": claims, "evidence": evidence},
                    )).content
                )
                r_canon = _json_of(
                    (await session.call_tool(
                        "validate_claims_evidence",
                        {"claims": claims, "evidence": evidence},
                    )).content
                )
                assert r_alias == r_canon
                assert r_alias["ok"] is True
                assert r_alias["matrix"][0]["verdict"] == "ALIGNED"

    asyncio.run(_run())


def test_prisma_review_via_stdio():
    """prisma_review 协议级调用（离线降级：检索为空仍产出流程计数）。"""

    async def _run():
        async with stdio_client(_params()) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                r = await session.call_tool(
                    "prisma_review", {"topic": "graph neural network", "limit": 5}
                )
                d = _json_of(r.content)
                assert d["ok"] is True
                assert "counts" in d
                assert d["topic"] == "graph neural network"

    asyncio.run(_run())


def test_citation_convert_tools_via_stdio():
    """convert_citation / convert_citation_all 协议级调用（BibTeX → 6 样式）。"""

    async def _run():
        async with stdio_client(_params()) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                r1 = await session.call_tool(
                    "convert_citation", {"bibtex": _BIBTEX, "style": "apa"}
                )
                d1 = _json_of(r1.content)
                assert d1["ok"] is True
                assert "Zhang" in d1["citation"]

                r2 = await session.call_tool(
                    "convert_citation_all", {"bibtex": _BIBTEX}
                )
                d2 = _json_of(r2.content)
                assert d2["ok"] is True
                assert set(d2["styles"]) == {
                    "apa", "chicago-notes", "chicago-author-date",
                    "mla", "ieee", "vancouver",
                }

    asyncio.run(_run())


def test_style_tools_via_stdio():
    """calibrate_style → score_style_text 链式协议级调用（画像传递）。"""

    async def _run():
        async with stdio_client(_params()) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                r1 = await session.call_tool(
                    "calibrate_style",
                    {"text": "机器学习提升图像识别准确率。实验表明剪枝使延迟降低 23%，模型保持稳定。"},
                )
                d1 = _json_of(r1.content)
                assert d1["ok"] is True
                assert "sentences" in d1

                r2 = await session.call_tool(
                    "score_style_text",
                    {"text": "本文提出一种新的剪枝方法。", "profile": d1},
                )
                d2 = _json_of(r2.content)
                assert d2["ok"] is True
                assert 0 <= d2["score"] <= 100

    asyncio.run(_run())
