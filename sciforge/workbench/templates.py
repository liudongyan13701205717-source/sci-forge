"""科研模板（与桌面端 gui/web/templates.json 同源同构）。"""

from __future__ import annotations

TEMPLATES: list[dict] = [
    {
        "id": "literature-review",
        "name": "文献综述",
        "desc": "系统综述骨架：检索策略 → 筛选 → 主题综合 → 研究缺口",
        "tag": "综述",
        "sections": ["abstract", "introduction", "search_strategy", "selection",
                     "synthesis", "gaps", "conclusion", "references"],
        "kickoff": "我要开始一篇文献综述。请帮我规划检索策略，并建议纳入/排除标准。我的主题是：",
    },
    {
        "id": "empirical-study",
        "name": "实证研究",
        "desc": "假设驱动：引言 → 文献 → 方法 → 结果 → 讨论",
        "tag": "实证",
        "sections": ["abstract", "introduction", "literature", "hypotheses", "method",
                     "results", "discussion", "conclusion", "references"],
        "kickoff": "我要做一个实证研究。请帮我梳理研究假设与实验设计要点。研究问题是：",
    },
    {
        "id": "methods-paper",
        "name": "方法论文",
        "desc": "新方法/算法：动机 → 方法 → 实验 → 消融 → 对比",
        "tag": "方法",
        "sections": ["abstract", "introduction", "related_work", "method", "experiments",
                     "ablation", "comparison", "conclusion", "references"],
        "kickoff": "我要写一篇方法论文。请帮我设计实验部分（基线、指标、消融）。方法是：",
    },
    {
        "id": "reproduction-report",
        "name": "复现报告",
        "desc": "论文复现闭环：目标 → 环境搭建 → 跑通 → 指标对齐 → 差异分析",
        "tag": "复现",
        "sections": ["target", "environment", "setup", "runs", "metrics",
                     "discrepancies", "conclusion"],
        "kickoff": "我要复现一篇论文。请帮我拆解复现步骤与环境清单。论文是：",
    },
    {
        "id": "proposal",
        "name": "课题开题",
        "desc": "开题报告：背景 → 问题 → 目标 → 技术路线 → 可行性 → 计划",
        "tag": "开题",
        "sections": ["background", "problem", "objectives", "approach", "feasibility",
                     "plan", "references"],
        "kickoff": "我要写开题报告。请帮我论证研究问题的价值与技术路线。课题方向是：",
    },
    {
        "id": "preregistration",
        "name": "预注册",
        "desc": "假设/分析计划前置锁定：研究问题 → 假设 → 设计 → 分析计划 → 样本量",
        "tag": "预注册",
        "sections": ["research_question", "hypotheses", "design", "analysis_plan",
                     "sample_size", "exclusions"],
        "kickoff": "我要做预注册。请帮我把研究假设和分析计划写成可锁定的表述。研究是：",
    },
]


def list_templates() -> list[dict]:
    """全部模板（深拷贝防误改）。"""
    return [dict(t) for t in TEMPLATES]


def get_template(template_id: str) -> dict | None:
    """按 id 取模板；未知返回 None。"""
    for t in TEMPLATES:
        if t["id"] == template_id:
            return dict(t)
    return None
