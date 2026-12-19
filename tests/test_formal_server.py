"""Lean4 三工具的 MCP 协议级测试（stdio 真实调用，离线确定性）。"""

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

LEAN_TOOLS = {"lean_check", "lean_scaffold", "lean_capable_disciplines"}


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


def _params():
    env = dict(os.environ)
    env["PYTHONPATH"] = _PROJECT_ROOT + os.pathsep + env.get("PYTHONPATH", "")
    env["SCI_FORGE_OFFLINE"] = "1"
    return StdioServerParameters(
        command=sys.executable,
        args=["-m", "sciforge.server"],
        cwd=_PROJECT_ROOT,
        env=env,
    )


def test_lean_tools_registered_via_stdio():
    """三个 Lean 工具全部可发现。"""

    async def _run():
        async with stdio_client(_params()) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = await session.list_tools()
                return {t.name for t in tools.tools}

    names = asyncio.run(_run())
    assert LEAN_TOOLS.issubset(names), f"缺少工具：{LEAN_TOOLS - names}"


def test_lean_capable_disciplines_and_get_discipline():
    """名单工具返回非空学科名列表；get_discipline 带 formal_lean 标注。"""

    async def _run():
        async with stdio_client(_params()) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                r = _json_of(
                    (await session.call_tool("lean_capable_disciplines", {})).content
                )
                assert r["ok"] is True
                assert r["disciplines"] and all(isinstance(x, str) for x in r["disciplines"])

                r = _json_of(
                    (await session.call_tool(
                        "get_discipline", {"name": "mathematics"}
                    )).content
                )
                assert r["ok"] is True
                assert r["discipline"]["formal_lean"] is True

                r = _json_of(
                    (await session.call_tool(
                        "get_discipline", {"name": "nonexistent_discipline_xyz"}
                    )).content
                )
                assert r["ok"] is False and "error" in r

    asyncio.run(_run())


def test_get_discipline_unknown_still_errors():
    """未知学科的既有错误契约不回归（独立会话）。"""

    async def _run():
        async with stdio_client(_params()) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                r = _json_of(
                    (await session.call_tool(
                        "get_discipline", {"name": "nonexistent_discipline_xyz"}
                    )).content
                )
                return r

    r = asyncio.run(_run())
    assert r["ok"] is False and "未知学科" in r["error"]
