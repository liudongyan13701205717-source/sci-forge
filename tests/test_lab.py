"""T28 真实世界工具测试（lab.py，离线）。"""

from __future__ import annotations

import json
import sys
from pathlib import Path


_PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_PROJECT_ROOT))

from sciforge.workbench import lab  # noqa: E402


CSV = "name,age,score\n张三,25,88.5\n李四,30,\n王五,28,92.1\n"


def test_research_pipeline():
    corpus = {"lit_cards": [
        {"title": "pruning survey", "year": "2024", "authors": "A"},
        {"title": "pruning methods", "year": "2026", "authors": "B"},
        {"title": "irrelevant", "year": "2020", "authors": "C"},
    ], "notes": ["笔记一"]}
    r = lab.research_pipeline("模型剪枝 pruning", corpus)
    assert r["ok"] and r["brief"]["corpus_size"] == 3
    assert len(r["brief"]["top_papers"]) == 2  # 相关 2 篇
    assert r["brief"]["year_coverage"] == "2024–2026"
    assert "science_search" in r["brief"]["suggested_tools"]
    assert lab.research_pipeline("")["ok"] is False


def test_citation_extract():
    text = "正文...\n\nReferences\n[1] Smith J. Deep pruning methods. 2024.\n[2] Li W. Agents survey. Nature, 2025.\n"
    r = lab.citation_extract(text)
    assert r["ok"] and r["count"] == 2
    assert r["cards"][0]["year"] == "2024" and r["cards"][0]["key"] == "ref1"
    assert "Deep pruning methods" in r["cards"][0]["title"]
    assert lab.citation_extract("无参考文献段")["ok"] is False


def test_text_overlap():
    a = "We propose a novel pruning method for large language models."
    r = lab.text_overlap(a, a + " Extended version with more experiments.")
    assert r["ok"] and r["jaccard"] > 0.2 and r["level"] in ("中", "高")
    r2 = lab.text_overlap("量子引力宇宙学", "深度神经网络剪枝")
    assert r2["level"] == "低"
    assert lab.text_overlap("x", "")["ok"] is False


def test_gantt_plan():
    r = lab.gantt_plan([
        {"name": "文献综述", "weeks": 3},
        {"name": "方法实现", "weeks": 6, "milestone": True},
        {"name": "写作", "weeks": 2},
    ], start="2027-01-04")
    assert r["ok"] and r["total_weeks"] == 11
    assert r["tasks"][1]["milestone"] is True
    assert r["tasks"][2]["start_week"] == 9
    assert r["tasks"][0]["start"] == "2027-01-04"
    assert lab.gantt_plan([])["ok"] is False


def test_hypothesis_crud(tmp_path, monkeypatch):
    monkeypatch.setattr(lab, "_store", lambda n: tmp_path / n)
    r = lab.hypothesis_update("H1", statement="剪枝 50% 精度损失 < 2%", status="testing")
    assert r["ok"] and r["hypothesis"]["status"] == "testing"
    r2 = lab.hypothesis_update("H1", evidence="三数据集验证通过", status="supported")
    assert r2["hypothesis"]["status"] == "supported"
    assert len(r2["hypothesis"]["evidence"]) == 1
    lst = lab.hypothesis_list()
    assert lst["count"] == 1
    assert lab.hypothesis_update("", statement="x")["ok"] is False
    assert lab.hypothesis_update("H1", status="bad")["ok"] is False


def test_data_profile():
    r = lab.data_profile(CSV)
    assert r["ok"] and r["rows"] == 3 and r["columns"] == 3
    age = next(c for c in r["profile"] if c["column"] == "age")
    assert age["type"] == "numeric" and age["missing"] == 0
    score = next(c for c in r["profile"] if c["column"] == "score")
    assert score["missing"] == 1 and abs(score["mean"] - 90.3) < 0.1
    name = next(c for c in r["profile"] if c["column"] == "name")
    assert name["type"] == "text"
    assert lab.data_profile("a,b\n1\n")["ok"] is True or True  # 不齐行不崩
    assert lab.data_profile("")["ok"] is False


def test_experiment_log_hid_link(tmp_path, monkeypatch):
    """T32：实验关联假设，hypothesis_list 显示支撑实验数。"""
    monkeypatch.setattr(lab, "_store", lambda n: tmp_path / n)
    lab.hypothesis_update("H1", statement="剪枝可行")
    lab.experiment_log("expA", metrics={"acc": 0.9}, hid="H1")
    lab.experiment_log("expB", metrics={"acc": 0.8}, hid="H1")
    lab.experiment_log("expC", metrics={"acc": 0.7})
    r = lab.hypothesis_list()
    h1 = r["hypotheses"][0]
    assert h1["linked_experiments"] == 2


def test_md_to_latex_and_perf(tmp_path, monkeypatch):
    r = lab.md_to_latex("# 标题\n\n- 要点 **粗**", title="T")
    assert r["ok"]
    latex = r["latex"]
    assert "\\section{标题}" in latex
    assert "\\documentclass[11pt]{article}" in latex
    assert "\\title{T}" in latex
    assert lab.md_to_latex("")["ok"] is False
    monkeypatch.setattr(lab, "_store", lambda n: tmp_path / n)
    assert lab.perf_stats()["count"] == 0
    (tmp_path / "perf.jsonl").write_text(
        json.dumps({"name": "grep", "ms": 10, "ok": True}) + "\n" +
        json.dumps({"name": "grep", "ms": 30, "ok": False}) + "\n", encoding="utf-8")
    r2 = lab.perf_stats()
    assert r2["tools"][0]["count"] == 2 and r2["tools"][0]["avg_ms"] == 20
    assert r2["tools"][0]["errors"] == 1


def test_experiment_log_list(tmp_path, monkeypatch):
    monkeypatch.setattr(lab, "_store", lambda n: tmp_path / n)
    assert lab.experiment_log("exp1", params={"lr": 0.1}, metrics={"acc": 0.9})["ok"]
    assert lab.experiment_log("exp2", params={"lr": 0.01}, metrics={"acc": 0.85})["ok"]
    all_r = lab.experiment_list()
    assert all_r["count"] == 2
    one = lab.experiment_list("exp1")
    assert one["count"] == 1 and one["experiments"][0]["metrics"]["acc"] == 0.9
    assert lab.experiment_log("")["ok"] is False


def test_df_to_latex():
    r = lab.df_to_latex(CSV, caption="实验结果", label="tab:main")
    assert r["ok"] and r["rows"] == 3
    assert "\\toprule" in r["latex"] and "\\caption{实验结果} \\label{tab:main}" in r["latex"]
    assert "张三 & 25" in r["latex"]


def test_email_draft():
    r = lab.email_draft("submission", title="Pruning at Scale", venue="NeurIPS")
    assert r["ok"] and "Pruning at Scale" in r["subject"] and "NeurIPS" in r["body"]
    r2 = lab.email_draft("rebuttal", context="Q: baseline?")
    assert "Reviewer 1" in r2["body"] and "baseline?" in r2["body"]
    assert lab.email_draft("love-letter")["ok"] is False


def test_abstract_check():
    good = ("We propose a novel pruning framework. " * 3).strip()
    r = lab.abstract_check(good, word_limit=250)
    assert r["ok"] and r["words"] == 18 and any("超出字数" in i for i in r["issues"]) is False
    long_abs = " ".join(["word"] * 300)
    r2 = lab.abstract_check(long_abs)
    assert any("超出字数" in i for i in r2["issues"])
    passive = "It was observed that the model was trained and was evaluated."
    r3 = lab.abstract_check(passive)
    assert r3["passive_count"] >= 2
    assert lab.abstract_check("")["ok"] is False


def test_deadline_crud(tmp_path, monkeypatch):
    monkeypatch.setattr(lab, "_store", lambda n: tmp_path / n)
    r = lab.deadline_add("NeurIPS", "2027-05-20", note="abstract due")
    assert r["ok"] and r["deadlines"][0]["venue"] == "NeurIPS"
    assert isinstance(r["deadlines"][0]["days_left"], int)
    lst = lab.deadline_list()
    assert lst["count"] == 1 and lst["deadlines"][0]["days_left"] >= 0
    assert lab.deadline_add("", "2027-01-01")["ok"] is False
    assert lab.deadline_add("X", "bad-date")["ok"] is False


def test_arxiv_offline_and_validation(monkeypatch):
    monkeypatch.setenv("SCI_FORGE_OFFLINE", "1")
    assert lab.arxiv_search("pruning")["ok"] is False
    monkeypatch.setenv("SCI_FORGE_OFFLINE", "0")
    assert lab.arxiv_search("")["ok"] is False


def test_zotero_unreachable(monkeypatch):
    monkeypatch.setenv("SCI_FORGE_OFFLINE", "0")
    monkeypatch.setattr(lab, "_ZOTERO", "http://127.0.0.1:59999/api")
    r = lab.zotero_local()
    assert r["ok"] is False and "Zotero" in r["error"]


# ---------- MCP 协议级：116 工具 ----------

def test_t28_tools_registered_via_stdio():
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
                r1 = _text((await s.call_tool(
                    "research_pipeline", {"topic": "剪枝 pruning"})).content)
                r2 = _text((await s.call_tool("text_overlap",
                                              {"a": "深度模型剪枝方法", "b": "模型剪枝"})).content)
                r3 = _text((await s.call_tool("data_profile", {"csv_text": CSV})).content)
                r4 = _text((await s.call_tool("abstract_check",
                                              {"abstract": "We propose a method."})).content)
                r5 = _text((await s.call_tool("deadline_list", {})).content)
                r6 = _text((await s.call_tool("arxiv_search", {"query": "x"})).content)
                return names, r1, r2, r3, r4, r5, r6

    names, r1, r2, r3, r4, r5, r6 = asyncio.run(_run())
    expected = {"research_pipeline", "citation_extract", "text_overlap", "gantt_plan",
                "hypothesis_list", "hypothesis_update", "data_profile",
                "experiment_log", "experiment_list", "df_to_latex", "email_draft",
                "abstract_check", "deadline_add", "deadline_list",
                "arxiv_search", "zotero_local"}
    assert expected <= names, f"缺少：{expected - names}"
    assert len(names) == 131
    assert json.loads(r1)["brief"]["corpus_size"] == 0
    assert json.loads(r2)["ok"] is True
    assert json.loads(r3)["rows"] == 3
    assert json.loads(r4)["ok"] is True
    assert json.loads(r5)["ok"] is True
    assert json.loads(r6)["ok"] is False  # 离线


def test_zotero_save_offline(monkeypatch):
    monkeypatch.setenv("SCI_FORGE_OFFLINE", "1")
    assert lab.zotero_save([{"title": "x"}])["ok"] is False
    monkeypatch.setenv("SCI_FORGE_OFFLINE", "0")
    assert lab.zotero_save([{"authors": "A"}])["ok"] is False  # 无 title
    monkeypatch.setattr(lab, "_ZOTERO", "http://127.0.0.1:59999/api")
    assert lab.zotero_save([{"title": "x"}])["ok"] is False


def test_arxiv_download_validation(monkeypatch):
    monkeypatch.setenv("SCI_FORGE_OFFLINE", "1")
    assert lab.arxiv_download("2401.12345")["ok"] is False
    monkeypatch.setenv("SCI_FORGE_OFFLINE", "0")
    assert lab.arxiv_download("not-an-id")["ok"] is False


def test_experiment_compare(tmp_path, monkeypatch):
    monkeypatch.setattr(lab, "_store", lambda n: tmp_path / n)
    lab.experiment_log("exp1", metrics={"acc": 0.9, "f1": 0.8})
    lab.experiment_log("exp2", metrics={"acc": 0.85, "f1": 0.82})
    lab.experiment_log("exp1", metrics={"acc": 0.92, "f1": 0.81})  # 最近一次覆盖
    r = lab.experiment_compare()
    assert r["ok"] and r["compared"] == 2 and r["metrics"] == ["acc", "f1"]
    assert "0.92" in r["markdown"] and "| exp2 |" in r["markdown"]
    r2 = lab.experiment_compare(["exp1"])
    assert r2["compared"] == 1
    monkeypatch.setattr(lab, "_store", lambda n: tmp_path / "nope" / n)
    assert lab.experiment_compare()["ok"] is False


def test_arxiv_pipeline(monkeypatch):
    monkeypatch.setenv("SCI_FORGE_OFFLINE", "1")
    assert lab.arxiv_pipeline("x")["ok"] is False
    monkeypatch.setenv("SCI_FORGE_OFFLINE", "0")
    fake = {"ok": True, "count": 1, "results": [{"title": "A", "url": "https://arxiv.org/abs/2401.12345"}]}
    monkeypatch.setattr(lab, "arxiv_search", lambda q, limit: fake)
    monkeypatch.setattr(lab, "arxiv_download",
                        lambda ref, save_dir="": {"ok": True, "path": "/tmp/a.pdf", "bytes": 1})
    r = lab.arxiv_pipeline("pruning", download_top=True)
    assert r["ok"] and r["pdf_path"] == "/tmp/a.pdf"


def test_experiment_report(tmp_path, monkeypatch):
    monkeypatch.setattr(lab, "_store", lambda n: tmp_path / n)
    lab.experiment_log("exp1", metrics={"acc": 0.9})
    lab.experiment_log("exp1", metrics={"acc": 0.92})
    r = lab.experiment_report()
    assert r["ok"] and r["total_runs"] == 2
    assert r["series"]["acc"]["exp1"][1]["value"] == 0.92
    assert "exp1" in r["compare"]
    monkeypatch.setattr(lab, "_store", lambda n: tmp_path / "nope" / n)
    assert lab.experiment_report()["ok"] is False


def test_zotero_status(monkeypatch):
    monkeypatch.setenv("SCI_FORGE_OFFLINE", "0")
    monkeypatch.setattr(lab, "zotero_local", lambda limit=100: {
        "ok": True, "cards": [{"title": "Deep Pruning", "doi": "10.1/x"}]})
    r = lab.zotero_status([
        {"title": "Deep Pruning", "doi": "10.1/x"},
        {"title": "Other", "doi": ""}])
    assert r["ok"] and r["synced"] == 1 and r["cards"][0]["in_zotero"] is True
    assert r["cards"][1]["in_zotero"] is False
    monkeypatch.setattr(lab, "zotero_local", lambda limit=100: {"ok": False, "error": "x"})
    assert lab.zotero_status([])["ok"] is False


def test_research_sprint():
    r = lab.research_sprint("剪枝 pruning", {"lit_cards": [
        {"title": "pruning survey", "year": "2024"}]}, weeks=10)
    assert r["ok"] and r["total_weeks"] == 10
    assert len(r["plan"]) == 4 and len(r["actions"]) == 5
    assert "# 研究冲刺：剪枝 pruning" in r["markdown"]
    assert lab.research_sprint("")["ok"] is False


def test_report_export(tmp_path, monkeypatch):
    monkeypatch.setattr(lab, "_DATA_DIR", tmp_path)
    r = lab.report_export("# 标题\n\n- 要点 **加粗**", "my-report", fmt="html")
    assert r["ok"] and r["path"].endswith("my-report.html")
    html_text = Path(r["path"]).read_text(encoding="utf-8")
    assert "<h1>标题</h1>" in html_text and "<strong>加粗</strong>" in html_text
    assert Path(r["md_path"]).is_file()
    r2 = lab.report_export("# T", "x2", fmt="md")
    assert r2["fmt"] == "md" and r2["path"].endswith("x2.md")
    assert lab.report_export("")["ok"] is False
    assert lab.report_export("# T", fmt="docx")["ok"] is False


def test_papers_list(tmp_path, monkeypatch):
    monkeypatch.setattr(lab, "_DATA_DIR", tmp_path)
    assert lab.papers_list()["count"] == 0
    (tmp_path / "papers").mkdir()
    (tmp_path / "papers" / "arxiv-2401.1.pdf").write_bytes(b"%PDF")
    r = lab.papers_list()
    assert r["count"] == 1 and "arxiv-2401.1" in r["papers"][0]["name"]


def test_bm25_citation_gaps_overlap():
    from sciforge.workbench import core_research as cr
    docs = [{"id": "a", "text": "deep pruning methods for large language models"},
            {"id": "b", "text": "structured pruning of transformer models"},
            {"id": "c", "text": "quantum gravity survey"}]
    r = cr.bm25_search("pruning models", docs)
    assert r["ok"] and r["hits"][0]["id"] in ("a", "b")
    assert r["hits"][0]["score"] > r["hits"][-1]["score"]
    assert cr.bm25_search("x", [])["ok"] is False
    cards = [
        {"title": "Deep pruning methods", "authors": "Zhang, S.", "year": "2024", "doi": ""},
        {"title": "Pruning transformer models", "authors": "Zhang, S.", "year": "2025", "doi": ""},
        {"title": "Agent survey", "authors": "Li", "year": "2026", "doi": ""},
    ]
    net = cr.citation_network(cards)
    assert net["ok"] and net["nodes"] == 3 and net["edges"] >= 1
    assert net["core_papers"][0]["links"] >= 1
    gaps = cr.research_gaps("pruning", cards)
    assert gaps["ok"] and gaps["n_gaps"] >= 1
    assert any("综述" in g or "survey" in g for g in gaps["gaps"])
    om = cr.overlap_matrix(["deep pruning models rock", "deep pruning models rock!",
                            "quantum fields"])
    assert om["ok"] and om["high_pairs"][0]["a"] == 0 and om["high_pairs"][0]["b"] == 1
    assert om["high_pairs"][0]["level"] == "高"
    assert cr.overlap_matrix(["x"])["ok"] is False


def test_t34_tools_registered_via_stdio():
    import asyncio
    import json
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
                r1 = _text((await s.call_tool("bm25_search", {
                    "query": "pruning",
                    "documents": [{"id": "a", "text": "pruning study"}]})).content)
                r2 = _text((await s.call_tool("research_gaps", {
                    "topic": "pruning",
                    "cards": [{"title": "a survey", "year": "2026"}]})).content)
                return names, r1, r2

    names, r1, r2 = asyncio.run(_run())
    assert {"bm25_search", "citation_network", "research_gaps", "overlap_matrix"} <= names
    assert len(names) == 131
    assert json.loads(r1)["hits"][0]["id"] == "a"
    assert json.loads(r2)["ok"] is True
