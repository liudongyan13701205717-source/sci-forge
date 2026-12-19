"""通用 Agent 能力（桌面端与 MCP 共用）：文件读写 / 目录 / 网页抓取 / 通用搜索。

桌面端定位 = 完整 agent + 科研核心，故除科研工具外还提供 agent 常用能力。
纯标准库实现（零依赖约束）；SCI_FORGE_OFFLINE=1 时网络能力优雅降级。
"""

from __future__ import annotations
