"""研究工作台共享逻辑（T23）：MCP 与桌面端共用。

桌面端的模板/LaTeX 大纲/BibTeX/审稿 prompt/跨会话搜索在 UI 层（app.js）实现；
本包把同样的能力以纯函数形式提供给 MCP server（sciforge.workbench.*），
保证两种形态功能对齐。逻辑与 app.js 对应函数保持同构。
"""

from __future__ import annotations
