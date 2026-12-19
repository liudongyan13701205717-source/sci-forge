"""workbench 扩展测试（T25-4/T26）：skill 读取、BibTeX 导入、审稿逐句对照。"""

from __future__ import annotations

import json
import sys
from pathlib import Path


_PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_PROJECT_ROOT))

from sciforge.workbench import align, bibtex_import, skills  # noqa: E402


# ---------- skills（T25-4） ----------

def test_skill_list_and_read(tmp_path, monkeypatch):
    monkeypatch.setattr(skills, "_skills_dir", lambda: tmp_path)
    (tmp_path / "latex-tips").mkdir()
    (tmp_path / "latex-tips" / "SKILL.md").write_text(
        "---\nname: latex-tips\ndescription: LaTeX 技巧\n---\n# 用法\n用 /latex", encoding="utf-8")
    lst = skills.list_skills()
    assert lst["ok"] and lst["count"] == 1
    assert lst["skills"][0]["description"] == "LaTeX 技巧"
    rd = skills.read_skill("latex-tips")
    assert rd["ok"] and "用 /latex" in rd["content"]
    assert skills.read_skill("nope")["ok"] is False
    assert "已装" in skills.read_skill("nope")["error"]
    assert skills.read_skill("../escape")["ok"] is False


def test_skill_list_empty(tmp_path, monkeypatch):
    monkeypatch.setattr(skills, "_skills_dir", lambda: tmp_path / "nope")
    r = skills.list_skills()
    assert r["ok"] and r["count"] == 0 and r["skills"] == []


# ---------- bibtex_import（T26-1） ----------

BIB = """
@article{zhang2024deep,
  title = {Deep Pruning at Scale},
  author = {Zhang, S. and Li, W.},
  journal = {Nature Methods},
  year = {2024},
  doi = {10.1000/x}
}

@inproceedings{li2025sparse,
  title = {Sparse {Transformers} Revisited},
  author = {Li, W. and Wang, Q.},
  booktitle = {NeurIPS},
  year = {2025}
}
"""


def test_bibtex_parse_two_entries():
    r = bibtex_import.parse_bibtex(BIB)
    assert r["ok"] and r["count"] == 2
    a = r["cards"][0]
    assert a["key"] == "zhang2024deep" and a["type"] == "article"
    assert a["title"] == "Deep Pruning at Scale"
    assert a["venue"] == "Nature Methods" and a["year"] == "2024" and a["doi"] == "10.1000/x"
    assert "Zhang" in a["authors"]
    b = r["cards"][1]
    assert b["venue"] == "NeurIPS"  # booktitle 兜底
    assert "Sparse Transformers Revisited" in b["title"]  # 内层花括号剥净


def test_bibtex_quoted_and_numeric_fields():
    bib = '@article{a1, title = "Quoted Title", year = 2023, author = {Wang, Q.}}'
    r = bibtex_import.parse_bibtex(bib)
    assert r["ok"] and r["cards"][0]["year"] == "2023"
    assert r["cards"][0]["title"] == "Quoted Title"


def test_bibtex_garbage_rejected():
    assert bibtex_import.parse_bibtex("")["ok"] is False
    assert bibtex_import.parse_bibtex("@misc{x, note = {no title}}")["ok"] is False


# ---------- review_align（T26-3） ----------

TEXT = ("我们提出了一种新的剪枝方法。\n该方法在三个数据集上验证了有效性。\n"
        "然而计算开销仍然较高。\nFuture work will reduce memory usage.")


def test_review_align_basic():
    r = align.align_review(TEXT, ["剪枝方法在哪些数据集验证了？", "计算开销问题需要讨论"])
    assert r["ok"] and r["count"] == 2 and r["sentences"] >= 4
    a0 = r["alignments"][0]
    assert a0["line"] == 1 and "三个数据集" in a0["sentence"] and not a0["weak"]
    a1 = r["alignments"][1]
    assert "开销" in a1["sentence"] and a1["line"] == 2


def test_review_align_weak_and_errors():
    r = align.align_review(TEXT, ["完全无关的量子引力评论"])
    assert r["ok"] and r["alignments"][0]["weak"] is True
    assert align.align_review("", ["x"])["ok"] is False
    assert align.align_review(TEXT, [])["ok"] is False


def test_review_align_dict_comments():
    r = align.align_review(TEXT, [{"text": "开销较高"}, {"text": "数据集"}])
    assert r["count"] == 2


# ---------- MCP 协议级：96 工具 ----------

def test_new_tools_registered_via_stdio():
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
                r1 = _text((await s.call_tool("skill_list", {})).content)
                r2 = _text((await s.call_tool(
                    "bibtex_import", {"bibtex_text": BIB})).content)
                r3 = _text((await s.call_tool(
                    "review_align", {"text": TEXT, "comments": ["数据集"]})).content)
                return names, r1, r2, r3

    names, r1, r2, r3 = asyncio.run(_run())
    assert {"skill_list", "skill_read", "bibtex_import", "review_align"} <= names
    assert len(names) == 100
    assert json.loads(r1)["ok"] is True
    assert json.loads(r2)["count"] == 2
    assert json.loads(r3)["count"] == 1
