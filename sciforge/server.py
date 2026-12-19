"""MCP stdio server 入口：注册三条功能线的工具集。

阶段 0：仅注册工具签名（空实现 stub），打通 opencode MCP 通道；
后续阶段在各自模块内填充真实实现。
"""

from __future__ import annotations

from mcp.server.fastmcp import FastMCP


mcp = FastMCP(
    "sci-forge",
    instructions=(
        "SciForge：论文复现五步闭环、论文写作助力、端到端交付。"
        "所有工具均本地自建，不依赖任何官方站点。"
    ),
)


@mcp.tool()
def reproduce_paper(
    pdf_path: str,
    framework: str = "pytorch",
) -> dict:
    """论文复现五步闭环：解析 PDF → 复现方案 → 生成代码 → 沙箱运行比对 → 产出交付物。

    Args:
        pdf_path: 论文 PDF 的本地绝对路径。
        framework: 生成代码框架，`pytorch` 或 `tensorflow`，默认 pytorch。
    """
    from sciforge.reproduce.api import reproduce_paper as _impl

    return _impl(pdf_path=pdf_path, framework=framework)


@mcp.tool()
def reproduce_status(task_id: str) -> dict:
    """查询论文复现任务的异步状态与阶段进度。"""
    from sciforge.reproduce.api import reproduce_status as _impl

    return _impl(task_id=task_id)


@mcp.tool()
def write_section(
    paper_id: str,
    section: str,
    prompt: str,
    format: str = "latex",
) -> dict:
    """论文写作助力：按章节引导生成内容（摘要/问题/假设/符号/建模/求解/结果/参考文献/附录）。

    Args:
        paper_id: 论文/项目标识。
        section: 章节名，如 abstract/introduction/problem/assumptions/notation/
            modeling/solution/results/references/appendix。
        prompt: 该章节的写作引导/要点。
        format: 输出格式，`latex` 或 `markdown`。
    """
    from sciforge.write.api import write_section as _impl

    return _impl(paper_id=paper_id, section=section, prompt=prompt, format=format)


@mcp.tool()
def export_document(
    paper_id: str,
    target: str = "pdf",
) -> dict:
    """论文写作助力：将已写 doc（markdown）导出为 LaTeX / PDF / docx。

    Args:
        paper_id: 论文/项目标识。
        target: 导出目标，`pdf` 或 `docx`（LaTeX 源始终生成）。
    """
    from sciforge.export.api import export_document as _impl

    return _impl(paper_id=paper_id, target=target)


@mcp.tool()
def get_deliverables(task_id: str = "") -> dict:
    """端到端交付：列出某任务（复现/写作）的交付物清单（图/数据/源码/报告）。

    Args:
        task_id: 复现任务 ID（或写作项目 ID，二者其一）。
    """
    from sciforge.deliver.api import get_deliverables as _impl

    return _impl(task_id=task_id)


@mcp.tool()
def ideate_paper(
    topic: str,
    paper_id: str,
) -> dict:
    """研究起点：由研究方向构思选题，产出研究缺口、候选假设、多视角评审与实验计划。

    Args:
        topic: 研究方向/主题/关键词。
        paper_id: 论文/项目标识（产物存 projects/{paper_id}/research/）。
    """
    from sciforge.core import get_layout
    from sciforge.research.api import ideate_paper as _impl

    return _impl(topic=topic, paper_id=paper_id, layout=get_layout())


@mcp.tool()
def inject_results(
    paper_id: str,
    task_id: str,
    section: str = "results",
) -> dict:
    """将复现任务的真实实验结果并入论文对应章节（实验数据→论文）。

    Args:
        paper_id: 论文/项目标识。
        task_id: 已完成复现闭环的任务 ID。
        section: 注入目标章节，`results` 或 `experiments`。
    """
    from sciforge.core import get_layout
    from sciforge.research.api import inject_results as _impl

    return _impl(paper_id=paper_id, task_id=task_id, layout=get_layout(), section=section)


@mcp.tool()
def research_verdict(task_id: str) -> dict:
    """结果分析自旋门：根据复现产物给出 PROCEED/REFINE/PIVOT 决策建议。

    Args:
        task_id: 已完成复现闭环的任务 ID。
    """
    from sciforge.core import get_layout
    from sciforge.research.api import decision_readout as _impl

    return _impl(task_id=task_id, layout=get_layout())


@mcp.tool()
def research_plan(
    topic: str,
    paper_id: str,
) -> dict:
    """研究计划书：由选题展开成完整研究计划（RQ/假设/目标/贡献/方法/数据/
    基线/指标/消融/里程碑/风险），可复用已有 ideation/experiment plan。

    Args:
        topic: 研究方向/主题/关键词。
        paper_id: 论文/项目标识（产物存 projects/{paper_id}/research/research_plan.*）。
    """
    from sciforge.core import get_layout
    from sciforge.research.plan import research_plan as _impl

    return _impl(topic=topic, paper_id=paper_id, layout=get_layout()).to_dict()


@mcp.tool()
def literature_review(
    topic: str,
    paper_id: str,
) -> dict:
    """文献综述：基于免 key OpenAlex 检索生成综述框架（代表文献/主题聚类/
    研究缺口/综述结构），可直接作为 related work 素材。

    Args:
        topic: 综述主题/关键词。
        paper_id: 论文/项目标识（产物存 projects/{paper_id}/research/literature_review.*）。
    """
    from sciforge.core import get_layout
    from sciforge.research.survey import literature_review as _impl

    return _impl(topic=topic, paper_id=paper_id, layout=get_layout()).to_dict()


@mcp.tool()
def auto_title_abstract(paper_id: str) -> dict:
    """标题/摘要/关键词提炼：从已写正文自动生成投稿所需元数据。

    Args:
        paper_id: 论文/项目标识（产物存 projects/{paper_id}/research/metadata.*）。
    """
    from sciforge.core import get_layout
    from sciforge.research.extract import auto_title_abstract as _impl

    return _impl(paper_id=paper_id, layout=get_layout()).to_dict()


@mcp.tool()
def peer_review(paper_id: str) -> dict:
    """模拟同行评审：对已有论文生成结构化审稿意见（novelty/rigor/clarity/
    soundness 评分 + 推荐 + 优点/缺点/修改建议）。

    Args:
        paper_id: 论文/项目标识（产物存 projects/{paper_id}/research/peer_review.*）。
    """
    from sciforge.core import get_layout
    from sciforge.research.review import peer_review as _impl

    return _impl(paper_id=paper_id, layout=get_layout()).to_dict()


@mcp.tool()
def venue_suggest(
    topic: str,
    paper_id: str,
) -> dict:
    """投稿建议：根据主题/关键词推荐目标期刊与会议（内置映射库 + 可选 LLM）。

    Args:
        topic: 研究方向/主题/关键词。
        paper_id: 论文/项目标识（产物存 projects/{paper_id}/research/venue_suggest.*）。
    """
    from sciforge.core import get_layout
    from sciforge.research.venue import venue_suggest as _impl

    return _impl(topic=topic, paper_id=paper_id, layout=get_layout()).to_dict()


@mcp.tool()
def paper_polish(
    paper_id: str,
    mode: str = "completeness",
) -> dict:
    """论文润色与检查：对已有正文做质量检查并产出建议。

    Args:
        paper_id: 论文/项目标识。
        mode: 检查模式，`completeness`(完整性) / `consistency`(一致性) /
            `grammar`(语言润色)，默认 completeness。
    """
    from sciforge.core import get_layout
    from sciforge.research.polish import paper_polish as _impl

    return _impl(paper_id=paper_id, layout=get_layout(), mode=mode).to_dict()


@mcp.tool()
def compare_metrics(
    paper_id: str,
    tasks: list[str],
    baseline: str = "",
    metric: str = "",
) -> dict:
    """对比表与显著性检验：汇总多个任务/基线的指标序列并做检验。

    Args:
        paper_id: 论文/项目标识。
        tasks: 一个或多个复现任务 ID（读取各自 results.json 的指标序列）。
        baseline: 作为对照组的任务 ID，默认取 tasks[0]。
        metric: 可选，仅统计名称含该子串的指标；留空则全部。
    """
    from sciforge.core import get_layout
    from sciforge.research.bench import compare_metrics as _impl

    return _impl(paper_id=paper_id, task_ids=list(tasks),
                 layout=get_layout(), baseline=baseline, metric=metric).to_dict()


@mcp.tool()
def check_novelty(paper_id: str, max_papers: int = 8) -> dict:
    """创新性检查：从标题/摘要抽关键词检索相似工作，给出重叠与候选差异点。

    Args:
        paper_id: 论文/项目标识（需已有 doc.md 或 metadata.json）。
        max_papers: 检索的相似论文数量上限，默认 8。
    """
    from sciforge.core import get_layout
    from sciforge.research.novelty import check_novelty as _impl

    return _impl(paper_id=paper_id, layout=get_layout(), limit=max_papers).to_dict()


@mcp.tool()
def package_submission(
    paper_id: str,
    task_id: str = "",
) -> dict:
    """投稿材料一键打包：把论文导出物与研究/复现产物打成 zip（含 cover letter）。

    Args:
        paper_id: 论文/项目标识。
        task_id: 可选，一并打包该复现任务的代码/数据/图表。
    """
    from sciforge.core import get_layout
    from sciforge.deliver.package import package_submission as _impl

    return _impl(paper_id=paper_id, layout=get_layout(), task_id=task_id)


@mcp.tool()
def citation_landscape(paper_id: str, doi_or_topic: str) -> dict:
    """引文邻域与热度分析：围绕 DOI 或主题分析热度/年度分布/高被引代表。

    Args:
        paper_id: 论文/项目标识。
        doi_or_topic: 目标 DOI（含 10.xxxx）或主题关键词。
    """
    from sciforge.core import get_layout
    from sciforge.research.community import citation_landscape as _impl

    return _impl(paper_id=paper_id, layout=get_layout(),
                 doi_or_topic=doi_or_topic).to_dict()


@mcp.tool()
def project_memory(
    paper_id: str,
    action: str = "read",
    note: str = "",
    milestone: str = "",
    status: str = "",
) -> dict:
    """项目进度记账：为论文/项目维护可回溯 timeline（备忘/里程碑/状态）。

    Args:
        paper_id: 论文/项目标识。
        action: `read`(读取) / `note`(备忘) / `milestone`(里程碑) / `status`(状态)。
        note: 备忘/说明文本。
        milestone: 里程碑标识（如 1.0.0、方案评审）。
        status: 状态描述（如 构思/实验/写作/已投稿/返修）。
    """
    from sciforge.core import get_layout
    from sciforge.core.memory import project_memory as _impl

    return _impl(paper_id=paper_id, layout=get_layout(), action=action,
                 note=note, milestone=milestone, status=status).to_dict()


@mcp.tool()
def review_code(task_id: str) -> dict:
    """复现代化码静态点评：对任务下的 .py 做风格/风险/可复现性检查。

    Args:
        task_id: 已生成代码的复现任务 ID。
    """
    from sciforge.core import get_layout
    from sciforge.reproduce.codereview import review_code as _impl

    return _impl(task_id=task_id, layout=get_layout()).to_dict()


@mcp.tool()
def science_list_dbs(domain: str = "") -> dict:
    """列出当前可用的科学数据库（跨 7 大领域，共 46 个），可按领域筛选。

    Args:
        domain: 可选领域筛选，如 literature/proteins/chemistry/genomics/
            pathways/omics/datasets；留空则列出全部。
    """
    from sciforge.science.api import science_list_dbs as _impl
    return _impl(domain=domain)


@mcp.tool()
def science_search(database: str, query: str, limit: int = 5) -> dict:
    """在指定科学数据库中进行关键词检索。

    Args:
        database: 数据库标识（如 openalex/uniprot/chembl），先用
            science_list_dbs 查看全部。
        query: 检索关键词。
        limit: 返回条数上限，默认 5。
    """
    from sciforge.science.api import science_search as _impl
    return _impl(database=database, query=query, limit=limit)


@mcp.tool()
def science_fetch(database: str, id: str, format: str = "") -> dict:
    """按记录 ID 从指定科学数据库获取单条完整记录。

    Args:
        database: 数据库标识。
        id: 记录 ID（如 P53_HUMAN / 1ABC / W123456789）。
        format: 期望返回格式，留空用默认。
    """
    from sciforge.science.api import science_fetch as _impl
    return _impl(database=database, id=id, format=format)


@mcp.tool()
def science_cross_lookup(query: str, databases: list[str] | None = None,
                         limit: int = 5) -> dict:
    """跨多个科学数据库联合查询同一关键词。

    Args:
        query: 检索关键词。
        databases: 可选，限定查询的数据库列表；留空则全库搜索。
        limit: 每个库返回条数上限，默认 5。
    """
    from sciforge.science.api import science_cross_lookup as _impl
    return _impl(query=query, databases=databases, limit=limit)


@mcp.tool()
def science_batch_search(query: str, databases: list[str] | None = None,
                         limit: int = 10) -> dict:
    """批量跨库检索：在多个数据库上并行执行同一查询并汇总结果。

    Args:
        query: 检索关键词。
        databases: 可选，要检索的数据库列表；留空则覆盖主要库。
        limit: 每个库返回条数上限，默认 10。
    """
    from sciforge.science.api import science_batch_search as _impl
    return _impl(query=query, databases=databases, limit=limit)


@mcp.resource("science://databases")
def science_databases_resource() -> dict:
    from sciforge.science import DOMAINS
    from sciforge.science.api import science_list_dbs
    return {"databases": science_list_dbs()["databases"], "domains": DOMAINS}


@mcp.resource("science://databases/{domain}")
def science_domain_resource(domain: str) -> dict:
    from sciforge.science.api import science_list_dbs
    return science_list_dbs(domain=domain)


@mcp.tool()
def ref_to_bibtex(doi: str) -> dict:
    """按 DOI 生成 BibTeX 条目。

    Args:
        doi: DOI 标识（含 10.xxxx 前缀）。
    """
    from sciforge.research.references import ref_to_bibtex as _impl
    return _impl(doi=doi)


@mcp.tool()
def batch_ref_export(text: str) -> dict:
    """批量导出参考文献：解析文本中的 DOI/引用，转成 BibTeX 条目。

    Args:
        text: 一段任意文本，内含一个或多个 DOI 或引用信息。
    """
    from sciforge.research.references import batch_ref_export as _impl
    return _impl(text=text)


@mcp.tool()
def recommend_papers(topic: str, limit: int = 5, sources: list[str] | None = None) -> dict:
    """围绕研究主题推荐论文。

    Args:
        topic: 研究方向/主题/关键词。
        limit: 返回条数上限，默认 5。
        sources: 可选来源过滤，留空用默认源。
    """
    from sciforge.research.recommender import recommend_papers as _impl
    return _impl(topic=topic, limit=limit, sources=sources)


@mcp.tool()
def run_panel(
    text: str,
    mode: str = "full",
    journal: str = "",
    design: str = "",
    adjudications: dict | None = None,
    author_response: str = "",
    gold_set: list | None = None,
    paper_id: str = "",
    layout=None,
) -> dict:
    """多视角同行评审面板（7 席位：field_analyst/eic/methodology_R1/domain_R2/perspective_R3/devils_advocate/editorial_synthesizer）。

    Args:
        text: 论文全文（必填）。
        mode: 运行模式，`full`/`quick`/`re-review`/`methodology_focus`/`calibration`，默认 full。
        journal: 目标期刊名（用于 eic journal-fit），可选。
        design: 研究设计描述（如 "randomized controlled trial"），用于 validators 指南选择，可选。
        adjudications: CRITICAL 裁决字典 {issue_id: adjudication}，adjudication ∈ {addressed, countered, unaddressed, wontfix}。
        author_response: 作者回应文本（re-review 模式用）。
        gold_set: calibration 模式用的金标准集合 [{text, verdict}, ...]。
        paper_id / layout: 给定时落盘 projects/{paper_id}/research/review_*.

    Returns:
        dict：{ok, verdict, phases: {phase1, phase2}, decision, ...}。
    """
    from sciforge.review.panel import run_panel as _impl
    from sciforge.core import get_layout

    return _impl(
        text=text,
        mode=mode,
        journal=journal,
        design=design,
        adjudications=adjudications,
        author_response=author_response,
        gold_set=gold_set,
        paper_id=paper_id,
        layout=layout or get_layout(),
    )


@mcp.tool()
def validate_review_intake(intake: dict) -> dict:
    """评审准入门：校验评审请求是否满足本地评审前置条件（fail-closed）。

    Args:
        intake: 评审请求字典，含 paper_id, mode, authorization, conflict_of_interest, external_services。

    Returns:
        dict：{ok, status (READY_FOR_LOCAL_REVIEW/BLOCKED), paper_id, mode, blockers, warnings}。
    """
    from sciforge.review.validators import validate_review_intake as _impl

    return _impl(intake)


@mcp.tool()
def select_reporting_guidelines(design: str, text: str = "", as_of: str = "") -> dict:
    """按研究设计选择报告指南并做覆盖审计（非计分、带日期）。

    Args:
        design: 研究设计描述（如 "randomized controlled trial"），空则从 text 前 2000 字探测。
        text: 论文正文（用于覆盖审计）。
        as_of: 审计日期（ISO 格式），缺省取今天。

    Returns:
        dict：{ok, selected, probe_source, coverage, coverage_summary, text_provided, note, audit_date}。
    """
    from sciforge.review.validators import select_reporting_guidelines as _impl

    return _impl(design=design, text=text, as_of=as_of)


@mcp.tool()
def validate_claims_evidence(claims: list, evidence: list) -> dict:
    """claim/evidence 对齐矩阵：每条 claim 判定 ALIGNED / PARTIAL / UNSUPPORTED。

    Args:
        claims: [{"id", "text", "requires_evidence?"}] 或纯字符串列表。
        evidence: [{"id", "text"}] 或纯字符串列表。

    Returns:
        dict：{ok, n_claims, n_evidence, matrix, summary}。
    """
    from sciforge.review.validators import validate_claims_evidence as _impl

    return _impl(claims=claims, evidence=evidence)


@mcp.tool()
def review_panel_intake(intake: dict) -> dict:
    """评审准入门（兼容旧名，等同 validate_review_intake）。

    Args:
        intake: 同 validate_review_intake。

    Returns:
        dict：同 validate_review_intake。
    """
    from sciforge.review.validators import validate_review_intake as _impl

    return _impl(intake)


@mcp.tool()
def select_guidelines(design: str, text: str = "", as_of: str = "") -> dict:
    """报告指南选择（兼容旧名，等同 select_reporting_guidelines）。

    Args:
        design: 研究设计描述。
        text: 论文正文。
        as_of: 审计日期。

    Returns:
        dict：同 select_reporting_guidelines。
    """
    from sciforge.review.validators import select_reporting_guidelines as _impl

    return _impl(design=design, text=text, as_of=as_of)


@mcp.tool()
def claims_evidence_matrix(claims: list, evidence: list) -> dict:
    """claim/evidence 对齐矩阵（兼容旧名，等同 validate_claims_evidence）。

    Args:
        claims: claim 列表。
        evidence: evidence 列表。

    Returns:
        dict：同 validate_claims_evidence。
    """
    from sciforge.review.validators import validate_claims_evidence as _impl

    return _impl(claims=claims, evidence=evidence)


@mcp.tool()
def verify(text: str, sources: dict | None = None) -> dict:
    """claim→source 核验：解析 doc.md 中 claims + 引文（含锚点），5 类锚点分类，输出 gate_refuse。

    Args:
        text: 待核验文本（doc.md 全文）。
        sources: 可选，外部来源索引 {anchor_key: source_text}。

    Returns:
        dict：{ok, gate_refuse, findings, summary, offline}。
    """
    from sciforge.claims.verify import verify as _impl

    return _impl(text=text, sources=sources)


@mcp.tool()
def gate_2_5(context: dict) -> dict:
    """完整性门 Stage 2.5：代码生成 → 执行之间的完整性门。

    Args:
        context: {code, plan}。

    Returns:
        dict：{stage, passed, blocked_patterns, checks, bypassed}。
    """
    from sciforge.claims.gates import gate_2_5 as _impl

    return _impl(context)


@mcp.tool()
def gate_4_5(context: dict) -> dict:
    """完整性门 Stage 4.5：结果 → 论文/交付之间的完整性门。

    Args:
        context: {results, runs, claims, doc_text, negative_results}。

    Returns:
        dict：{stage, passed, blocked_patterns, checks, bypassed}。
    """
    from sciforge.claims.gates import gate_4_5 as _impl

    return _impl(context)


@mcp.tool()
def run_gates(context: dict) -> dict:
    """一次性跑两道完整性门（2.5 + 4.5）。

    Args:
        context: 同时包含 gate_2_5 和 gate_4_5 所需字段。

    Returns:
        dict：{"2.5": ..., "4.5": ...}。
    """
    from sciforge.claims.gates import run_gates as _impl

    return _impl(context)


@mcp.tool()
def request_bypass(gate: dict, reason: str) -> dict:
    """fail-closed bypass：无理由拒绝放行；有理由记录放行。

    Args:
        gate: gate_2_5/gate_4_5/run_gates 返回的 gate 字典。
        reason: 放行理由（必填，fail-closed）。

    Returns:
        dict：{allowed, stage, bypassed, bypass_reason, error}。
    """
    from sciforge.claims.gates import request_bypass as _impl

    return _impl(gate=gate, reason=reason)


@mcp.tool()
def build_passport(
    task_id: str,
    results: dict | None = None,
    runs: list | None = None,
    claims: list | None = None,
    gate_results: dict | None = None,
    hypothesis: str = "",
    negative_results: list | None = None,
    doc_text: str = "",
    as_of: str = "",
) -> dict:
    """Material Passport（per-run artifact）：含 experiment provenance + claim 审计。

    Args:
        task_id: 任务标识。
        results: 实验结果 dict。
        runs: 运行记录列表。
        claims: claim 列表。
        gate_results: run_gates 返回的双门结果。
        hypothesis: 初始假设。
        negative_results: 反面证据列表。
        doc_text: 论文全文（用于 claim 审计）。
        as_of: 生成日期（ISO），缺省今天。

    Returns:
        dict：Material Passport artifact。
    """
    from sciforge.claims.gates import build_passport as _impl

    return _impl(
        task_id=task_id,
        results=results,
        runs=runs,
        claims=claims,
        gate_results=gate_results,
        hypothesis=hypothesis,
        negative_results=negative_results,
        doc_text=doc_text,
        as_of=as_of,
    )


@mcp.tool()
def journal_fit(paper_text: str, venue: str) -> dict:
    """journal-fit 评分：论文与目标期刊/会议的匹配度（领域/体裁/方法/结构/合规）。

    Args:
        paper_text: 论文全文。
        venue: 目标期刊/会议名（如 Nature, Cell, NeurIPS）。

    Returns:
        dict：{ok, venue, score, breakdown, gaps, recommendations}。
    """
    from sciforge.venue.fit import journal_fit as _impl

    return _impl(paper_text=paper_text, venue=venue)


@mcp.tool()
def list_disciplines(domain: str = "") -> dict:
    """列出当前注册的学科（自动发现，零注册即可发现）。

    Args:
        domain: 可选领域筛选，预留参数（当前忽略，供未来按领域分组）。

    Returns:
        dict：{ok, disciplines: [学科名列表]}。
    """
    from sciforge.disciplines import list_disciplines as _impl

    return {"ok": True, "disciplines": _impl()}


@mcp.tool()
def get_discipline(name: str) -> dict:
    """获取指定学科的完整配置（结构体裁/引用样式/报告标准/顶刊/单位公式）。

    Args:
        name: 学科名（如 mathematics, physics, medicine）。

    Returns:
        dict：学科配置对象。
    """
    from dataclasses import asdict

    from sciforge.disciplines import get_discipline as _impl
    from sciforge.formal.lean import is_lean_capable

    d = _impl(name)
    if d is None:
        return {"ok": False, "error": f"未知学科: {name}"}
    out = {"ok": True, "discipline": asdict(d)}
    out["discipline"]["formal_lean"] = is_lean_capable(d.name)
    return out


@mcp.tool()
def prisma_review(topic: str, hits: list[dict] | None = None,
                  databases: list[str] | None = None, limit: int = 10,
                  include_keywords: list[str] | None = None,
                  exclude_keywords: list[str] | None = None,
                  paper_id: str = "", persist: bool = False) -> dict:
    """PRISMA 系统综述：7 阶段协议（规划→多库检索→筛选→全文评估→主题综合→引文核验→文档生成），带流程计数。

    Args:
        topic: 综述主题（检索查询语句）。
        hits: 预取检索结果（可选，给定则跳过检索阶段）。
        databases: 检索库列表（不足 3 个自动补默认库）。
        limit: 每库检索条数上限，默认 10。
        include_keywords: title/abstract 纳入关键词（未命中即排除）。
        exclude_keywords: title/abstract 排除关键词（命中即排除）。
        paper_id: 项目标识（persist=True 时落盘）。
        persist: 是否落盘 prisma.json/md，默认 False。

    Returns:
        dict：{ok, topic, counts, included, themes, verification, queries, phases, notes, offline}。
    """
    from sciforge.core import get_layout
    from sciforge.research.prisma import flow as _impl

    layout = get_layout() if (persist and paper_id) else None
    return _impl(topic=topic, hits=hits, databases=databases, limit=limit,
                 include_keywords=include_keywords, exclude_keywords=exclude_keywords,
                 paper_id=paper_id, layout=layout, persist=persist)


@mcp.tool()
def convert_citation(bibtex: str, style: str = "apa") -> dict:
    """引用样式转换：解析 BibTeX 条目并渲染为指定样式。

    Args:
        bibtex: BibTeX 条目文本（@article{...} 等）。
        style: 目标样式，可选 apa / chicago-notes / chicago-author-date /
            mla / ieee / vancouver，默认 apa。

    Returns:
        dict：{ok, style, citation, missing}。missing 为缺字段清单（优雅降级标注 (missing)）。
    """
    from sciforge.research.styles import parse_bibtex, render

    cit = parse_bibtex(bibtex or "")
    return render(cit, style)


@mcp.tool()
def convert_citation_all(bibtex: str) -> dict:
    """引用样式一键转换：BibTeX → 全部 6 种样式（APA/Chicago×2/MLA/IEEE/Vancouver）。

    Args:
        bibtex: BibTeX 条目文本。

    Returns:
        dict：{ok, styles: {style: rendered}, missing}。
    """
    from sciforge.research.styles import parse_bibtex, render_all

    return render_all(parse_bibtex(bibtex or ""))


@mcp.tool()
def revision_coach(comments_text: str, paper_id: str = "") -> dict:
    """修订教练：评审意见 → 结构化路线图（comment→类型 CRITICAL/MAJOR/MINOR→位置→回应计划）。

    Args:
        comments_text: 评审意见原文（多条意见用编号/空行分隔）。
        paper_id: 可选，给定时落盘 rebuttal_plan.json。

    Returns:
        dict：{ok, total, roadmap, summary}。
    """
    from sciforge.core import get_layout
    from sciforge.research.rebuttal import revision_coach as _impl

    layout = get_layout() if paper_id else None
    return _impl(comments_text, paper_id=paper_id, layout=layout)


@mcp.tool()
def rebuttal_audit(rebuttal_text: str, comments: str, paper_id: str = "") -> dict:
    """rebuttal 审计：逐条检查 rebuttal 是否回应了每条评审意见（fail-closed）。

    Args:
        rebuttal_text: rebuttal 草稿全文。
        comments: 评审意见原文。
        paper_id: 可选，给定时落盘 rebuttal_audit.json。

    Returns:
        dict：{ok, total, addressed, unaddressed, coverage, pass}。
    """
    from sciforge.core import get_layout
    from sciforge.research.rebuttal import rebuttal_audit as _impl

    layout = get_layout() if paper_id else None
    return _impl(rebuttal_text, comments, paper_id=paper_id, layout=layout)


@mcp.tool()
def detect_style(text: str) -> dict:
    """机器文风检测：hedging 密度 + 模板化句式 + 空洞连接词 → 0-100 分 + 证据列表。

    Args:
        text: 待检文本（论文正文或章节）。

    Returns:
        dict：{ok, score, sentences, metrics, evidence}。分数越高越像机器生成。
    """
    from sciforge.research.quality import detect_style as _impl

    return _impl(text)


@mcp.tool()
def claim_strength(text: str) -> dict:
    """claim-strength ladder：检测表述强度（associated<predicts<causes）与无授权的强度上移。

    Args:
        text: 待检文本。

    Returns:
        dict：{ok, max_level, claims, escalations}。
    """
    from sciforge.research.quality import claim_strength as _impl

    return _impl(text)


@mcp.tool()
def calibrate_style(text: str) -> dict:
    """风格校准：从已有正文学习作者声音画像（句长分布/用词偏好/结构习惯）。

    Args:
        text: 已有正文（如 doc.md 全文）。

    Returns:
        dict：{ok, sentences, tokens, structure}。画像可用于 score_style_text 评分。
    """
    from sciforge.research.stylecal import learn_style as _impl

    return _impl(text)


@mcp.tool()
def score_style_text(text: str, profile: dict) -> dict:
    """文风评分：新文本与作者画像的相似度（0-100，越高越接近作者声音）。

    Args:
        text: 待评文本。
        profile: calibrate_style 产出的画像 dict。

    Returns:
        dict：{ok, score, components, verdict}。
    """
    from sciforge.research.stylecal import score_text as _impl

    return _impl(text, profile)


@mcp.tool()
def verify_citation(doi: str) -> dict:
    """引用核验：核验单个 DOI 是否真实存在（Crossref）。离线可用、免 key。

    Args:
        doi: 待核验的 DOI（如 "10.1038/s41586-020-2649-2"）。

    Returns:
        dict：{ok, doi, reason, checked_at}。
    """
    from sciforge.research.verify import verify_citation as _impl

    return _impl(doi)


@mcp.tool()
def verify_claim(claim: str, topic: str = "", limit: int = 5) -> dict:
    """主张核验：检索 OpenAlex 支持证据并判定 SUPPORTED/PARTIAL/UNSUPPORTED。离线可用、免 key。

    Args:
        claim: 待核验的主张/论断文本。
        topic: 检索主题（为空时用 claim 前 80 字符）。
        limit: 检索条数上限。

    Returns:
        dict：{ok, claim, evidence, verdict, notes}。
    """
    from sciforge.research.verify import verify_claim as _impl

    return _impl(claim, topic=topic, limit=limit)


@mcp.tool()
def verify_reference_list(refs: list[str]) -> dict:
    """批量引用核验：逐条核验参考文献 DOI。离线可用、免 key。

    Args:
        refs: DOI 字符串列表。

    Returns:
        dict：{ok, total, valid, invalid, notes}。
    """
    from sciforge.research.verify import verify_reference_list as _impl

    return _impl(refs)


@mcp.tool()
def paper_metadata(doi: str) -> dict:
    """论文元数据：经 Crossref 获取标题/作者/年份/期刊/摘要。离线可用、免 key。

    Args:
        doi: 论文 DOI。

    Returns:
        dict：{ok, title, authors, year, venue, doi, url, abstract, notes}。
    """
    from sciforge.research.papers import paper_metadata as _impl

    return _impl(doi)


@mcp.tool()
def citation_graph(doi: str, depth: int = 1) -> dict:
    """引用图谱：经 OpenAlex 获取被引数与参考文献。离线可用、免 key。

    Args:
        doi: 论文 DOI。
        depth: 展开深度（当前实现仅一层）。

    Returns:
        dict：{ok, root, citing_count, referenced, notes}。
    """
    from sciforge.research.papers import citation_graph as _impl

    return _impl(doi, depth=depth)


@mcp.tool()
def download_paper_pdf(doi: str, out_dir: str = "") -> dict:
    """论文 PDF 下载：经 OpenAlex OA 定位并下载开放获取 PDF。离线可用、免 key。

    Args:
        doi: 论文 DOI。
        out_dir: 保存目录（默认当前目录）。

    Returns:
        dict：{ok, path, source, size_bytes, notes}。
    """
    from sciforge.research.papers import download_paper_pdf as _impl

    return _impl(doi, out_dir=out_dir)


@mcp.tool()
def scout_topic(topic: str, limit: int = 10) -> dict:
    """主题侦察：多源聚合检索 + 去重 + 评分排序（被引/新近度/关键词）。离线可用、免 key。

    Args:
        topic: 检索主题/关键词。
        limit: 每源检索条数上限。

    Returns:
        dict：{ok, topic, total, ranked, notes}。
    """
    from sciforge.research.scout import scout_topic as _impl

    return _impl(topic, limit=limit)


@mcp.tool()
def scout_compare(topics: list[str], limit: int = 5) -> dict:
    """主题对比：多主题横向对比（按命中数降序）。离线可用、免 key。

    Args:
        topics: 主题列表。
        limit: 每主题检索条数上限。

    Returns:
        dict：{ok, topics, comparison, notes}。
    """
    from sciforge.research.scout import scout_compare as _impl

    return _impl(topics, limit=limit)


@mcp.tool()
def rag_answer(question: str, topic: str = "", limit: int = 5) -> dict:
    """检索增强问答：检索相关文献并用本地模板合成答案（无 LLM）。离线可用、免 key。

    Args:
        question: 用户问题。
        topic: 检索主题（为空时用问题前 80 字符）。
        limit: 检索条数上限。

    Returns:
        dict：{ok, question, sources, answer, method, notes}。
    """
    from sciforge.research.rag import rag_answer as _impl

    return _impl(question, topic=topic, limit=limit)


@mcp.tool()
def rag_sources(question: str, limit: int = 5) -> dict:
    """RAG 来源：仅检索并排序相关来源（按被引降序）。离线可用、免 key。

    Args:
        question: 检索问题/主题。
        limit: 检索条数上限。

    Returns:
        dict：{ok, question, sources, notes}。
    """
    from sciforge.research.rag import rag_sources as _impl

    return _impl(question, limit=limit)


@mcp.tool()
def find_code_for_paper(title: str, limit: int = 5) -> dict:
    """论文找代码：定位论文并检索关联代码/数据集（HuggingFace/Zenodo）。离线可用、免 key。

    Args:
        title: 论文标题。
        limit: 代码检索条数上限。

    Returns:
        dict：{ok, paper, code_links, notes}。
    """
    from sciforge.research.code_link import find_code_for_paper as _impl

    return _impl(title, limit=limit)


@mcp.tool()
def link_papers_to_code(topic: str, limit: int = 5) -> dict:
    """主题找代码：主题论文批量关联代码/数据集。离线可用、免 key。

    Args:
        topic: 检索主题。
        limit: 论文条数上限。

    Returns:
        dict：{ok, topic, links, notes}。
    """
    from sciforge.research.code_link import link_papers_to_code as _impl

    return _impl(topic, limit=limit)


# ---------- v3 backlog: retraction / citation-context / alerts / discovery / credibility / screening ----------

def _layout_for(paper_id: str):
    from sciforge.core import get_layout

    lay = get_layout()
    lay.ensure()
    return lay


@mcp.tool()
def retraction_watch(paper_id: str, records: list, databases: list | None = None) -> dict:
    """撤稿/更正监测 + 信任评分：检测一组文献是否已被撤稿或更正，并给可解释信任分。

    Args:
        paper_id: 项目标识。
        records: DOI 字符串、标题字符串或 {doi,title} dict 的列表。
        databases: 可选数据源白名单（联网时用）。

    Returns:
        dict：{ok, checked, retracted, corrected, suspicious, works, min_trust_score, verdict, offline}。
    """
    from sciforge.research.retraction import check_works

    return check_works(
        paper_id=paper_id, layout=_layout_for(paper_id), records=records,
        sources=databases,
    ).to_dict()


@mcp.tool()
def citation_context(sentences: list, paper_id: str = "") -> dict:
    """引文上下文立场分类：判定每条引注是支持 / 对比 / 提及，附触发线索与置信度。

    Args:
        sentences: 含 [..] 引注标记的句子或段落列表。
        paper_id: 可选项目标识（提供则持久化报告）。

    Returns:
        dict：{ok, spans, counts, verdict, method}。
    """
    from sciforge.research.citation_context import classify

    layout = _layout_for(paper_id) if paper_id else None
    return classify(sentences, paper_id=paper_id, layout=layout)


@mcp.tool()
def evidence_alert(paper_id: str, query: str = "", databases: list | None = None,
                   limit: int = 25, alert_id: str = "",
                   enabled: bool | None = None) -> dict:
    """证据流监测：把已存检索式变成自更新告警，返回本次新增命中。

    Args:
        paper_id: 项目标识。
        query: 检索式（alert_id 为空时用于创建监测）。
        databases: 数据源白名单。
        limit: 单轮条数上限。
        alert_id: 既有监测 id（运行既有监测时传入）。
        enabled: 传 False 停用该监测。

    Returns:
        dict：{ok, action, id, first_seen, new, new_count, cumulative_seen}。
    """
    from sciforge.research.alerts import list_alerts, remove_alert, run_alert

    layout = _layout_for(paper_id)
    action = (query or "").strip().lower()
    if action == "list":
        return list_alerts(layout=layout, paper_id=paper_id)
    if action == "remove":
        return remove_alert(layout=layout, paper_id=paper_id,
                            alert_id=alert_id or query)
    return run_alert(layout=layout, paper_id=paper_id, query=query,
                     databases=databases, limit=limit, alert_id=alert_id,
                     enabled=enabled)


@mcp.tool()
def discovery_curve(paper_id: str, query: str, databases: list | None = None,
                    max_rounds: int = 8, min_new_per_round: int = 3,
                    limit: int = 25) -> dict:
    """迭代发现曲线 + 停止判据：逐轮检索，输出累计曲线与可辩护的饱和终止规则。

    Args:
        paper_id: 项目标识。
        query: 检索式。
        databases: 数据源白名单。
        max_rounds: 轮数上限。
        min_new_per_round: 每轮新增下限（连续 2 轮低于即判定 plateau）。
        limit: 单轮条数上限。

    Returns:
        dict：{ok, rounds, total_unique, curve, new_per_round, stop_reason}。
    """
    from sciforge.research.discovery import evaluate

    return evaluate(paper_id=paper_id, layout=_layout_for(paper_id), query=query,
                    databases=databases, max_rounds=max_rounds,
                    min_new_per_round=min_new_per_round, limit=limit)


@mcp.tool()
def credibility_score(paper_id: str, records: list) -> dict:
    """引文可信度评分：载体质量 × 引用度 × 诚信记录 × 字段完备性，附可复算 breakdown。

    Args:
        paper_id: 项目标识。
        records: 文献 dict 列表（title/doi/venue/cited_by/year/authors/status）。

    Returns:
        dict：{ok, items, ranked, mean_score}（tier A/B/C）。
    """
    from sciforge.research.credibility import score_works

    return score_works(paper_id=paper_id, layout=_layout_for(paper_id),
                       records=records)


@mcp.tool()
def blinded_screening(paper_id: str, records: list,
                      reviewer_names: list | None = None,
                      adjudications: dict | None = None) -> dict:
    """双盲独立筛选 + 冲突裁决：多筛选人 κ 一致性、冲突清单与第三方终裁。

    Args:
        paper_id: 项目标识。
        records: [{"id","title","decisions":[...]}] 形式。
        reviewer_names: 筛选人名（用于报告标签）。
        adjudications: {"<id>": "include"|"exclude"} 终裁。

    Returns:
        dict：{ok, n_items, pairwise, conflicts, kappa_overall, agreement}。
    """
    from sciforge.review.screening import screen

    return screen(paper_id=paper_id, layout=_layout_for(paper_id), records=records,
                  reviewer_names=reviewer_names, adjudications=adjudications)


@mcp.tool()
def grounded_compose(paper_id: str, sources: list, outline: list | None = None,
                     text: str = "") -> dict:
    """源约束写作：按大纲从来源生成草稿，并审计每句是否绑定来源 span（有违规则阻断）。

    Args:
        paper_id: 项目标识。
        sources: 来源列表（{id, span/text} 或字符串）。
        outline: [["小节标题", [句子/素材...]], ...]；缺省按来源逐条生成。
        text: 直接审计既有正文（提供则跳过 draft，只做 audit）。

    Returns:
        dict：{ok, draft, violations, grounded_ratio, sentences}。
        ok=False 表示存在未绑定来源的句子。
    """
    from sciforge.research.composer import audit, draft

    layout = _layout_for(paper_id)
    if text:
        return audit(paper_id=paper_id, layout=layout, text=text, sources=sources)
    d = draft(paper_id=paper_id, layout=layout, sources=sources, outline=outline)
    if not d.get("ok"):
        return d
    a = audit(paper_id=paper_id, layout=layout, text=d["draft"], sources=sources)
    a["draft"] = d["draft"]
    return a


@mcp.tool()
def screening_audit(paper_id: str, records: list,
                    reviewer_names: list | None = None,
                    adjudications: dict | None = None,
                    round_id: str = "") -> dict:
    """筛选决定审计日志：盲筛 κ + 冲突 + 终裁，导出可引用的 JSON/Markdown。

    Args:
        paper_id: 项目标识。
        records: [{"id","title","decisions":[...]}]。
        reviewer_names: 筛选人名。
        adjudications: {"<id>": "include"|"exclude"} 终裁。
        round_id: 轮次标识（用于审计日志）。

    Returns:
        dict：{ok, round_id, counts, decisions, markdown, kappa_overall}。
    """
    from sciforge.review.screening import export_audit_log

    return export_audit_log(paper_id=paper_id, layout=_layout_for(paper_id),
                           records=records, reviewer_names=reviewer_names,
                           adjudications=adjudications, round_id=round_id)


@mcp.tool()
def evidence_grade(paper_id: str, outcomes: list, rob: dict | None = None) -> dict:
    """证据权重层：RoB2/ROBINS-I 偏倚汇总 + GRADE 确定性分级（降级/升级因素可复算）。

    Args:
        paper_id: 项目标识。
        outcomes: [{outcome, design, downgrades, upgrades}]。
            design: rct / cohort / case-control / case series ...
            downgrades: risk_of_bias / inconsistency / indirectness /
                        imprecision / publication_bias
            upgrades: large_effect / dose_response / confounding_would_reduce
        rob: {"tool": "rob2"|"robins-i", "domains": {"D1_...": "y"|"py"|"pn"|"n"|"ni"}}。

    Returns:
        dict：{ok, rows(含 start/downgrades/upgrades/certainty), rob, summary}。
    """
    from sciforge.research.grade import grade

    return grade(paper_id=paper_id, layout=_layout_for(paper_id),
                 outcomes=outcomes, rob=rob)


@mcp.tool()
def screening_triage(paper_id: str, records: list,
                     saturation_window: int = 10) -> dict:
    """主动学习式筛选分流：按启发式信息量排「先看谁」，并给饱和提示。

    Args:
        paper_id: 项目标识。
        records: [{"id","title","abstract","doi","cited_by","year","decisions"}]。
        saturation_window: 连续排除多少条触发饱和提示。

    Returns:
        dict：{ok, queue(按 score 降序), included_count, excluded_count,
               unresolved_count, saturation_note, method}。
    """
    from sciforge.research.triage import triage

    return triage(paper_id=paper_id, layout=_layout_for(paper_id),
                  records=records, saturation_window=saturation_window)


@mcp.tool()
def read(path: str, offset: int = 1, limit: int = 2000) -> dict:
    """读文件或目录（OpenCode read 语义）。

    每次返回一页：默认至多 2000 行（上限 2000），文本行带 1 基行号前缀
    `N: content`；目录每行一个条目。offset/limit 分段读大文件；
    返回 `next` 指示下一页起点；二进制文件报错。

    Args:
        path: 文件或目录路径。
        offset: 起始行/条目（1 基），默认 1。
        limit: 最大行数/条目数（默认且上限 2000）。

    Returns:
        dict：{ok, path, type, content, next, total_lines} 或 {ok: False, error}。
    """
    from sciforge.agent import fs as _impl

    return _impl.read_file(path, offset=offset, limit=limit)


@mcp.tool()
def write(path: str, content: str) -> dict:
    """写文件到本地文件系统，已存在则覆盖（OpenCode write 语义）。

    缺失的父目录自动创建。新建文件或整体覆盖用本工具；局部修改用 edit。

    Args:
        path: 目标文件路径。
        content: 要写入的内容。

    Returns:
        dict：{ok, path, existed, message} 或 {ok: False, error}。
    """
    from sciforge.agent import fs as _impl

    return _impl.write_file(path, content)


@mcp.tool()
def edit(path: str, old_string: str, new_string: str,
         replace_all: bool = False) -> dict:
    """精确查找替换文件内容（OpenCode edit 语义）。

    oldString 必须与文件内容精确匹配（含缩进）。默认必须唯一命中；
    命中多次时需补充上下文或设 replace_all=true。0 命中时给出空白容错建议。

    Args:
        path: 要编辑的文件。
        old_string: 查找并替换的精确文本。
        new_string: 替换为的文本（必须与 old_string 不同）。
        replace_all: 替换全部出现；默认 false（要求唯一命中）。

    Returns:
        dict：{ok, path, replacements, message} 或 {ok: False, error}。
    """
    from sciforge.agent import fs as _impl

    return _impl.edit_file(path, old_string, new_string, replace_all=replace_all)


@mcp.tool()
def shell(command: str, workdir: str = "", timeout_ms: int = 120000) -> dict:
    """执行 shell 命令（OpenCode shell 语义；需审批）。

    组合 stdout+stderr；全量输出落盘，返回有界尾部（截断时附全量输出路径）。

    Args:
        command: shell 命令串。
        workdir: 工作目录；默认当前目录。尽量在此参数指定而非命令内 cd。
        timeout_ms: 超时毫秒（1000-600000），默认 120000。

    Returns:
        dict：{ok, exit_code, duration_ms, output, truncated, full_output_path}。
    """
    from sciforge.agent import shell as _impl

    return _impl.run_shell(command, workdir=workdir, timeout_ms=timeout_ms)


@mcp.tool()
def glob(pattern: str, path: str = "", hidden: bool = False,
         limit: int = 100) -> dict:
    """按 glob 模式匹配文件（OpenCode glob 语义；`**` 跨层级）。

    结果按修改时间排序（常用文件优先）。跳过 .git/node_modules 等。

    Args:
        pattern: glob 模式（如 "**/*.ts"）。
        path: 搜索目录；默认当前目录。
        hidden: 包含隐藏文件/目录（默认 false）。
        limit: 最大返回数（默认 100，上限 1000）。

    Returns:
        dict：{ok, pattern, count, files: [相对路径], truncated}。
    """
    from sciforge.agent import fsindex as _impl

    return _impl.glob_files(pattern, path=path, hidden=hidden, limit=limit)


@mcp.tool()
def grep(pattern: str, path: str = "", include: str = "",
         literal: bool = False, case_sensitive: bool = False,
         context: int = 0) -> dict:
    """递归搜索文件内容，正则或字面量（OpenCode grep 语义）。

    输出 `文件:行号: 内容`；默认大小写不敏感；跳过二进制与常见垃圾目录。

    Args:
        pattern: 正则或字面文本。
        path: 搜索的文件或目录；默认当前目录。
        include: 文件名 glob 过滤（如 "*.py" 或 "*.{ts,tsx}"）。
        literal: true 时按字面量匹配（默认 false）。
        case_sensitive: 大小写敏感（默认 false）。
        context: 每条命中附带上下文行数（0-5，默认 0）。

    Returns:
        dict：{ok, pattern, matches: [{file, line, text}], count, truncated}。
    """
    from sciforge.agent import fsindex as _impl

    return _impl.grep_search(pattern, path=path, include=include, literal=literal,
                             case_sensitive=case_sensitive, context=context)


@mcp.tool()
def web_fetch(url: str, timeout: int = 30, format: str = "markdown") -> dict:
    """抓取 http(s) URL，返回 Markdown/纯文本/HTML（OpenCode webfetch 语义）。

    HTML 默认转 Markdown（标题/链接/列表/代码/表格）；非 HTML 文本原样返回。

    Args:
        url: HTTP/HTTPS URL。
        timeout: 超时秒数（5-120），默认 30。
        format: text / markdown / html，默认 markdown。

    Returns:
        dict：{ok, url, final_url, status, content_type, format, bytes, text}。
    """
    from sciforge.agent import web as _impl

    return _impl.fetch_url(url, timeout=timeout, format=format)


@mcp.tool()
def web_search(query: str, limit: int = 8) -> dict:
    """通用网页搜索（OpenCode websearch 语义；DuckDuckGo 免 key 兜底）。

    Args:
        query: 搜索关键词。
        limit: 结果上限 1-20，默认 8。

    Returns:
        dict：{ok, query, provider, results: [{title, url, snippet}], count}。
    """
    from sciforge.agent import web as _impl

    return _impl.search_web(query, limit=limit)


@mcp.tool()
def skill_list() -> dict:
    """列出已安装 Skill（~/.sciforge-desktop/skills/；桌面 skill_install 安装）。

    Returns:
        dict：{ok, skills_dir, count, skills: [{name, description, path, chars}]}。
    """
    from sciforge.workbench import skills as _impl

    return _impl.list_skills()


@mcp.tool()
def skill_read(name: str) -> dict:
    """读取已安装 Skill 的 SKILL.md 全文（含 frontmatter），供按需加载流程。

    Args:
        name: Skill 名（见 skill_list）。

    Returns:
        dict：{ok, name, path, content} 或 {ok: False, error}。
    """
    from sciforge.workbench import skills as _impl

    return _impl.read_skill(name)


@mcp.tool()
def bibtex_import(bibtex_text: str) -> dict:
    """解析 BibTeX 文本（Zotero/文献管理器导出的 .bib）→ 文献卡片列表。

    自写解析器：@type{key, field = {value}}，支持嵌套花括号/引号值/数字值。

    Args:
        bibtex_text: .bib 文件内容（可多条目）。

    Returns:
        dict：{ok, count, cards: [{key, type, title, authors, year, venue, doi, bibtex}]}。
    """
    from sciforge.workbench import bibtex_import as _impl

    return _impl.import_bibtex(bibtex_text)


@mcp.tool()
def review_align(text: str, comments: list) -> dict:
    """审稿意见与原文逐句对照：每条意见 → 最相关原句 + 行号 + 重合度。

    Args:
        text: 原文全文。
        comments: 审稿意见列表（字符串或 {text} 对象数组）。

    Returns:
        dict：{ok, alignments: [{comment, line, sentence, score, weak}], count, sentences}。
    """
    from sciforge.workbench import align as _impl

    return _impl.align_review(text, comments)


@mcp.tool()
def csl_json_import(csl_text: str) -> dict:
    """导入 Zotero CSL JSON → 文献卡片（补齐 bibtex_import 的另一半格式）。

    Args:
        csl_text: CSL JSON 文本（数组或单对象）。

    Returns:
        dict：{ok, count, cards: [{key, type, title, authors, year, venue, doi, url}]}。
    """
    from sciforge.workbench import archive as _impl

    return _impl.import_csl_json(csl_text)


@mcp.tool()
def archive_search(query: str, sessions: list = None, projects: list = None,
                   lit_cards: list = None, skills: list = None,
                   limit: int = 30) -> dict:
    """统一研究档案检索：跨会话、课题时间线、文献卡片、Skill 四类存储。

    Args:
        query: 检索关键词。
        sessions: [{name, messages: [{text, ts}]}]（可选）。
        projects: [{name, timeline: [{name, text, result, ts}]}]（可选）。
        lit_cards: [{title, authors, year, venue, doi}]（可选）。
        skills: [{name, description}]（可选）。
        limit: 命中上限，默认 30。

    Returns:
        dict：{ok, query, hits: [{kind, title, snippet, source, ts}], total}。
    """
    from sciforge.workbench import archive as _impl

    return _impl.archive_search(query, sessions or [], projects or [],
                                lit_cards or [], skills or [], limit=limit)


@mcp.tool()
def project_report(project: dict) -> dict:
    """课题 → 结题报告骨架（Markdown）：时间线汇总、工具使用、验证率、产出清单。

    Args:
        project: {name, data: {timeline: [{t, name, ok, text, ts}]}}（课题文档）。

    Returns:
        dict：{ok, markdown, path（落盘路径，可能为空）, stats}。
    """
    from sciforge.workbench import archive as _impl

    return _impl.build_project_report(project)


@mcp.tool()
def lit_merge(cards: list) -> dict:
    """文献卡片去重合并：DOI 相同或标题归一化相同视为同条，字段取并集。

    Args:
        cards: 文献卡片列表（与文献卡片库同构）。

    Returns:
        dict：{ok, count, duplicates, cards}。
    """
    from sciforge.workbench import archive as _impl

    return _impl.lit_merge(cards)


@mcp.tool()
def research_pipeline(topic: str, corpus: dict = None) -> dict:
    """开题编排：topic + 本地语料 → 研究简报（代表文献/年份覆盖/缺口/建议工具链）。

    Args:
        topic: 研究主题。
        corpus: {lit_cards: [...], notes: [str]}（可选）。

    Returns:
        dict：{ok, brief: {topic, top_papers, gaps, suggested_tools, ...}}。
    """
    from sciforge.workbench import lab as _impl

    return _impl.research_pipeline(topic, corpus)


@mcp.tool()
def citation_extract(text: str) -> dict:
    """从论文文本的 References 段提取结构化引文（[n] 编号行）。

    Args:
        text: 论文全文或 References 段（PDF 复制粘贴即可）。

    Returns:
        dict：{ok, count, duplicates, cards: [{key, title, year, raw}]}。
    """
    from sciforge.workbench import lab as _impl

    return _impl.citation_extract(text)


@mcp.tool()
def text_overlap(a: str, b: str) -> dict:
    """两段文本重合检测：3-gram Jaccard/Dice + 公共片段（自查重复率/审稿比对）。

    Args:
        a: 文本 A。
        b: 文本 B。

    Returns:
        dict：{ok, jaccard, dice, shared_grams, level}。
    """
    from sciforge.workbench import lab as _impl

    return _impl.text_overlap(a, b)


@mcp.tool()
def gantt_plan(tasks: list, start: str = "") -> dict:
    """研究排期：任务/里程碑 → 甘特网格（周刻度，串行铺排）。

    Args:
        tasks: [{name, weeks, milestone?}]。
        start: 起始日 YYYY-MM-DD（默认今天）。

    Returns:
        dict：{ok, total_weeks, tasks: [{name, start_week, weeks, start, end, milestone}]}。
    """
    from sciforge.workbench import lab as _impl

    return _impl.gantt_plan(tasks, start=start)


@mcp.tool()
def hypothesis_list() -> dict:
    """列出全部科研假设及其证据与状态。"""
    from sciforge.workbench import lab as _impl

    return _impl.hypothesis_list()


@mcp.tool()
def hypothesis_update(hid: str, statement: str = "", status: str = "",
                      evidence: str = "") -> dict:
    """登记/更新科研假设（status ∈ proposed/testing/supported/refuted，证据追加）。

    Args:
        hid: 假设 ID（如 H1）。
        statement: 假设陈述（新登记时必填）。
        status: 状态（可选）。
        evidence: 追加的证据描述（可选）。

    Returns:
        dict：{ok, hypothesis, count}。
    """
    from sciforge.workbench import lab as _impl

    return _impl.hypothesis_update(hid, statement=statement, status=status,
                                   evidence=evidence)


@mcp.tool()
def data_profile(csv_text: str) -> dict:
    """CSV 数据体检：列类型/缺失率/数值摘要/恒定列警告。

    Args:
        csv_text: CSV 文本（含表头）。

    Returns:
        dict：{ok, rows, columns, profile: [{column, type, missing, mean...}], warnings}。
    """
    from sciforge.workbench import lab as _impl

    return _impl.data_profile(csv_text)


@mcp.tool()
def experiment_log(name: str, params: dict = None, result: str = "",
                   metrics: dict = None) -> dict:
    """登记一次实验（参数/结果/指标 → JSONL 台账，可对比可导出）。

    Args:
        name: 实验名。
        params: 参数 dict（可选）。
        result: 结论一句话（可选）。
        metrics: 指标 dict（可选）。

    Returns:
        dict：{ok, experiment}。
    """
    from sciforge.workbench import lab as _impl

    return _impl.experiment_log(name, params=params, result=result, metrics=metrics)


@mcp.tool()
def experiment_list(name: str = "") -> dict:
    """实验台账列表（可按实验名过滤，最近 50 条）。"""
    from sciforge.workbench import lab as _impl

    return _impl.experiment_list(name)


@mcp.tool()
def df_to_latex(csv_text: str, caption: str = "", label: str = "") -> dict:
    """CSV → LaTeX booktabs 表格（论文表格一键生成）。

    Args:
        csv_text: CSV 文本（首行表头）。
        caption: 表题（可选）。
        label: LaTeX label（可选）。

    Returns:
        dict：{ok, latex, rows, columns}。
    """
    from sciforge.workbench import lab as _impl

    return _impl.df_to_latex(csv_text, caption=caption, label=label)


@mcp.tool()
def email_draft(kind: str, title: str = "", venue: str = "", context: str = "",
                name: str = "") -> dict:
    """学术邮件草稿骨架：submission（投稿信）/ rebuttal（回复审稿）/ collaboration（合作邀约）。

    Args:
        kind: 邮件类型。
        title: 论文题目/方向（可选）。
        venue: 期刊或会议（可选）。
        context: 背景说明（可选）。
        name: 署名（可选）。

    Returns:
        dict：{ok, kind, subject, body}。
    """
    from sciforge.workbench import lab as _impl

    return _impl.email_draft(kind, title=title, venue=venue, context=context, name=name)


@mcp.tool()
def abstract_check(abstract: str, word_limit: int = 250) -> dict:
    """摘要体检：字数/超长句/被动语态/贡献陈述缺失检查。

    Args:
        abstract: 摘要文本。
        word_limit: 字数上限，默认 250。

    Returns:
        dict：{ok, words, limit, sentences, passive_count, issues: [...]}。
    """
    from sciforge.workbench import lab as _impl

    return _impl.abstract_check(abstract, word_limit=word_limit)


@mcp.tool()
def deadline_add(venue: str, deadline: str, note: str = "") -> dict:
    """登记投稿截止日（YYYY-MM-DD），返回含倒计时的完整清单。

    Args:
        venue: 期刊/会议名。
        deadline: 截止日。
        note: 备注（可选）。

    Returns:
        dict：{ok, deadlines: [{venue, deadline, days_left}]}。
    """
    from sciforge.workbench import lab as _impl

    return _impl.deadline_add(venue, deadline, note=note)


@mcp.tool()
def deadline_list() -> dict:
    """截稿日清单（按剩余天数排序，含 today）。"""
    from sciforge.workbench import lab as _impl

    return _impl.deadline_list()


@mcp.tool()
def arxiv_search(query: str, limit: int = 5) -> dict:
    """arXiv 官方 API 检索（免费无 key；需真实网络）。

    Args:
        query: 检索词。
        limit: 结果上限 1-20，默认 5。

    Returns:
        dict：{ok, results: [{title, url, year, authors, abstract}]} 或网络错误。
    """
    from sciforge.workbench import lab as _impl

    return _impl.arxiv_search(query, limit=limit)


@mcp.tool()
def zotero_local(limit: int = 20) -> dict:
    """连接本机 Zotero 桌面客户端（localhost:23119）拉取最近文献条目。

    Args:
        limit: 条目上限 1-100，默认 20。

    Returns:
        dict：{ok, cards: [...]} 或不可达错误（需 Zotero 开启 Local API）。
    """
    from sciforge.workbench import lab as _impl

    return _impl.zotero_local(limit=limit)


@mcp.tool()
def zotero_save(items: list) -> dict:
    """把文献条目写回本机 Zotero 库（connector API；需 Zotero 桌面端启动）。

    Args:
        items: [{title, authors, year, doi, url}]（与文献卡片同构）。

    Returns:
        dict：{ok, saved} 或不可达错误。
    """
    from sciforge.workbench import lab as _impl

    return _impl.zotero_save(items)


@mcp.tool()
def arxiv_download(url_or_id: str, save_dir: str = "") -> dict:
    """下载 arXiv PDF 到本地 papers 目录（路径可接 parse/reproduce 链路）。

    Args:
        url_or_id: arXiv ID（2401.12345）或含 ID 的 URL。
        save_dir: 保存目录（默认 ~/.sciforge-desktop/papers/）。

    Returns:
        dict：{ok, arxiv_id, path, bytes}。
    """
    from sciforge.workbench import lab as _impl

    return _impl.arxiv_download(url_or_id, save_dir=save_dir)


@mcp.tool()
def experiment_compare(names: list = None) -> dict:
    """实验对比报告：台账各实验最近一次 metrics → Markdown 对比表。

    Args:
        names: 要对比的实验名列表（缺省=全部）。

    Returns:
        dict：{ok, compared, metrics, markdown}。
    """
    from sciforge.workbench import lab as _impl

    return _impl.experiment_compare(names)


@mcp.tool()
def arxiv_pipeline(query: str, limit: int = 5, download_top: bool = False) -> dict:
    """一键链：arXiv 检索 →（可选）下载第一篇 PDF → 结果可接 parse/引用提取。

    Args:
        query: 检索词。
        limit: 结果上限 1-20，默认 5。
        download_top: 是否下载第一篇 PDF（默认 false）。

    Returns:
        dict：{ok, results, count, download?, pdf_path?}。
    """
    from sciforge.workbench import lab as _impl

    return _impl.arxiv_pipeline(query, limit=limit, download_top=download_top)


@mcp.tool()
def experiment_report(names: list = None) -> dict:
    """实验报告：对比表 + 趋势数据（每次 run 的指标时间序列，供画曲线）。

    Args:
        names: 实验名列表（缺省=全部）。

    Returns:
        dict：{ok, compare, series: {metric: {name: [{at, value}]}}, total_runs}。
    """
    from sciforge.workbench import lab as _impl

    return _impl.experiment_report(names)


@mcp.tool()
def zotero_status(cards: list) -> dict:
    """双向同步状态：比对工作台卡片与 Zotero 库（DOI/标题），标记已同步项。

    Args:
        cards: 工作台文献卡片列表。

    Returns:
        dict：{ok, count, synced, cards: [{title, in_zotero}]}。
    """
    from sciforge.workbench import lab as _impl

    return _impl.zotero_status(cards)


@mcp.tool()
def research_sprint(topic: str, corpus: dict = None, weeks: int = 12) -> dict:
    """研究冲刺编排：pipeline 简报 + 排期骨架 + 行动清单，一次给出可执行开题包。

    Args:
        topic: 研究主题。
        corpus: {lit_cards, notes}（可选）。
        weeks: 冲刺总周数，默认 12。

    Returns:
        dict：{ok, brief, plan: [...], actions: [...], markdown}。
    """
    from sciforge.workbench import lab as _impl

    return _impl.research_sprint(topic, corpus, weeks=weeks)


@mcp.tool()
def report_export(markdown: str, filename: str = "report", fmt: str = "html") -> dict:
    """把 Markdown 报告落盘为 .md / .html（html 带样式，双击即看）。

    Args:
        markdown: 报告 Markdown 全文。
        filename: 文件名主干（默认 report）。
        fmt: md 或 html，默认 html。

    Returns:
        dict：{ok, path, md_path?}。
    """
    from sciforge.workbench import lab as _impl

    return _impl.report_export(markdown, filename=filename, fmt=fmt)


@mcp.tool()
def md_to_latex(markdown: str, title: str = "") -> dict:
    """Markdown 报告 → LaTeX 全文（article 骨架：节/列表/强调，UTF8 中文）。

    Args:
        markdown: 报告 Markdown 全文。
        title: 文档标题（可选）。

    Returns:
        dict：{ok, latex}。
    """
    from sciforge.workbench import lab as _impl

    return _impl.md_to_latex(markdown, title=title)


@mcp.tool()
def perf_stats() -> dict:
    """工具调用性能档案（各工具次数/平均耗时/最大耗时/错误数；桌面端自动记录）。

    Returns:
        dict：{ok, tools: [{name, count, avg_ms, max_ms, errors}]}。
    """
    from sciforge.workbench import lab as _impl

    return _impl.perf_stats()


@mcp.tool()
def papers_list() -> dict:
    """列出已下载的 arXiv PDF（~/.sciforge-desktop/papers/，供 parse/reproduce 选取）。

    Returns:
        dict：{ok, papers: [{name, path, bytes, modified}]}。
    """
    from sciforge.workbench import lab as _impl

    return _impl.papers_list()


@mcp.tool()
def bm25_search(query: str, documents: list, limit: int = 10) -> dict:
    """BM25 文献语义检索（词频饱和+长度归一，强于子串匹配）。

    Args:
        query: 检索词（可多词）。
        documents: [{id, text, ...任意元数据}]。
        limit: 命中上限，默认 10。

    Returns:
        dict：{ok, hits: [{id, score, matched, doc}], total}。
    """
    from sciforge.workbench import core_research as _impl

    return _impl.bm25_search(query, documents, limit=limit)


@mcp.tool()
def citation_network(cards: list) -> dict:
    """引用网络：卡片间共享作者/标题词重合 → 边；按连接度排核心文献。

    Args:
        cards: [{title, authors, year, doi}]。

    Returns:
        dict：{ok, nodes, edges, core_papers: [{title, links}], isolated}。
    """
    from sciforge.workbench import core_research as _impl

    return _impl.citation_network(cards)


@mcp.tool()
def research_gaps(topic: str, cards: list) -> dict:
    """多维度缺口分析：年份断层/关键词盲区/来源单一/综述缺失。

    Args:
        topic: 研究主题。
        cards: 文献卡片列表。

    Returns:
        dict：{ok, gaps: [...], n_gaps}。
    """
    from sciforge.workbench import core_research as _impl

    return _impl.research_gaps(topic, cards)


@mcp.tool()
def overlap_matrix(texts: list) -> dict:
    """N 篇文本两两 3-gram 重合矩阵（≤12 篇），高重合对预警。

    Args:
        texts: 文本数组。

    Returns:
        dict：{ok, high_pairs: [{a, b, jaccard, level}], n_alerts}。
    """
    from sciforge.workbench import core_research as _impl

    return _impl.overlap_matrix(texts)


@mcp.tool()
def research_templates() -> dict:
    """列出内置科研模板（综述/实证/方法/复现/开题/预注册），含章节骨架与引导消息。

    Returns:
        dict：{ok, templates: [{id, name, desc, tag, sections, kickoff}]}。
    """
    from sciforge.workbench import templates as _impl

    return {"ok": True, "templates": _impl.list_templates()}


@mcp.tool()
def research_template(id: str) -> dict:
    """取单个科研模板的完整内容（章节骨架 + 引导消息）。

    Args:
        id: 模板 id（见 research_templates）。

    Returns:
        dict：{ok, template} 或 {ok: False, error}。
    """
    from sciforge.workbench import templates as _impl

    t = _impl.get_template(id)
    if t is None:
        return {"ok": False, "error": f"未知模板: {id}"}
    return {"ok": True, "template": t}


@mcp.tool()
def latex_outline(tex: str) -> dict:
    """提取 LaTeX 源码的章节结构大纲（section/subsection/subsubsection，带行号）。

    Args:
        tex: LaTeX 源码文本。

    Returns:
        dict：{ok, outline: [{level, title, line}], sections: int}。
    """
    from sciforge.workbench import latex as _impl

    return _impl.outline(tex)


@mcp.tool()
def bibtex_from_metadata(title: str, doi: str = "", authors: str = "", year: str = "",
                         venue: str = "") -> dict:
    """由文献元数据生成 BibTeX 条目（最小合法 @article/@misc，缺字段兜底）。

    Args:
        title: 文献标题。
        doi: DOI（可选）。
        authors: 作者串（可选，"and" 分隔）。
        year: 年份（可选）。
        venue: 期刊/会议名（可选）。

    Returns:
        dict：{ok, bibtex, key}。
    """
    from sciforge.workbench import bibtex as _impl

    return _impl.make_entry(title=title, doi=doi, authors=authors, year=year, venue=venue)


@mcp.tool()
def review_prompt(text: str, claim_strength: dict | None = None,
                  detect_style: dict | None = None) -> dict:
    """生成「深度审稿」提示词：全文（>32k 截断）+ 本地双视角预分析，供 LLM 接续分析。

    Args:
        text: 待审全文。
        claim_strength: claim_strength 工具的返回（可选）。
        detect_style: detect_style 工具的返回（可选）。

    Returns:
        dict：{ok, prompt, truncated: bool, chars: int}。
    """
    from sciforge.workbench import review as _impl

    return _impl.build_deep_review_prompt(text, claim_strength=claim_strength,
                                          detect_style=detect_style)


@mcp.tool()
def session_search(query: str, limit: int = 50) -> dict:
    """跨会话搜索（桌面端本地会话库）：大小写不敏感匹配 user/assistant/tool 条目。

    Args:
        query: 搜索关键词（空查询报错）。
        limit: 命中上限，默认 50。

    Returns:
        dict：{ok, query, hits: [{session_id, session_name, t, snippet}], total}。
        无桌面会话库（纯 MCP 环境）时返回 ok=True, hits=[], note 说明。
    """
    from sciforge.workbench import search as _impl

    return _impl.search_sessions(query, limit=limit)


@mcp.tool()
def lean_check(code: str, timeout: int = 60) -> dict:
    """Lean 4 形式化验证：对给出的 Lean 代码做真实编译校验，返回结构化诊断。

    Args:
        code: 完整的 Lean 4 代码（可含 import/def/theorem）。
        timeout: 编译超时秒数，默认 60。

    Returns:
        dict：{ok, degraded, timed_out, diagnostics: [{severity, line, col, message}],
        elapsed_ms, lean_version, message}。Lean 未安装时 degraded=True 并给出安装指引。
    """
    from sciforge.formal.lean import lean_check as _impl

    return _impl(code, timeout=timeout)


@mcp.tool()
def lean_scaffold(statement: str, context: str = "") -> dict:
    """把定理的自然语言陈述转成 Lean 4 定理骨架（:= by sorry，供人工补证明）。

    Args:
        statement: 定理的自然语言陈述。
        context: 可选背景说明（写进注释）。

    Returns:
        dict：{ok, scaffold: Lean 4 代码文本}。纯文本转换，不联网。
    """
    from sciforge.formal.lean import lean_scaffold as _impl

    try:
        return {"ok": True, "scaffold": _impl(statement, context=context)}
    except ValueError as e:
        return {"ok": False, "error": str(e)}


@mcp.tool()
def lean_capable_disciplines() -> dict:
    """列出适用 Lean 4 形式化验证的学科（数学/计算机/逻辑/统计/运筹等）。

    Returns:
        dict：{ok, disciplines: [学科名列表], count}。
    """
    from sciforge.formal.lean import LEAN_CAPABLE_DISCIPLINES

    names = sorted(LEAN_CAPABLE_DISCIPLINES)
    return {"ok": True, "disciplines": names, "count": len(names)}


def run() -> None:
    mcp.run()


if __name__ == "__main__":
    run()
