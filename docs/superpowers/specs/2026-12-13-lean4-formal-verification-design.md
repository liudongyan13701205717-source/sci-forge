# Lean 4 形式化验证能力设计（简短设计，2026-12-13）

## 意图与动机

sciforge 增加 Lean 4 形式化验证能力：把论文中的定理陈述转成 Lean 4 骨架（scaffold）、
对用户写好的 Lean 代码做真实校验（check），并标注哪些学科适用该能力。
用户明确要求**双形态同步交付**：MCP 服务器（源仓）与桌面端（sciforge-desktop，"插件"）
同一份核心逻辑，靠既有 core/ 逐字节投影 + manifest 生成器天然达成。

## 目标

1. `core/formal/lean.py`（源仓）：
   - `find_lean()`: 定位 lean 可执行文件（PATH / elan 默认工具链 / 常见安装位置），
     未安装时返回 None → 上层给结构化降级提示（不抛异常）。
   - `lean_check(code: str, timeout: int = 60) -> dict`:
     写临时 .lean 文件 → `lean <file>` → 解析 stdout/stderr 为结构化诊断
     （`{ok, diagnostics: [{severity, line, col, message}], elapsed_ms, lean_version}`）。
     纯 Lean 4 core 环境（**无 mathlib**），超时与进程失败均有结构化返回。
   - `lean_scaffold(statement: str, context: str = "") -> str`:
     定理自然语言陈述/签名 → Lean 4 `theorem` 骨架（`:= by sorry`），
     附 `sorry` 警告说明；纯文本转换，不依赖网络。
   - `LEAN_CAPABLE_DISCIPLINES`: 适用学科名单（数学/计算机科学/逻辑学/统计学/
     物理学等，以 `get_discipline` 的 name 键匹配，约 20-40 项，含注释可维护）。
2. MCP 工具（源仓 `sciforge/server.py`，`@mcp.tool()`）：
   - `lean_check(code)`、`lean_scaffold(statement, context?)`、
     `lean_capable_disciplines()`（列出适用学科，供前端/agent 查询）。
   - `get_discipline` 返回体附加 `formal_lean: bool`（从名单推断，不改 Discipline 数据类、
     不动 1538 个学科文件）。
3. 桌面端同步（sciforge-desktop）：
   - `sync_core.py` 投影 `core/formal/` → 桌面 `core/formal/`（逐字节契约自动覆盖）。
   - `gen_tools_manifest.py --check` 重新生成 manifest（75 → 78 工具），
     `tool_registry` 的 impls 由 AST 提取自动获得新工具。
   - GUI 无需改动：新工具出现在侧栏树 / @弹层（manifest 驱动）。

## 非目标 / 反目标

- 不做自动证明搜索（proof search）——那是研究级难题，超出工具定位。
- 不引入 mathlib 依赖（巨大且拖慢校验）；设计留 `deps` 参数口子，未来可扩展。
- 不改 Discipline 数据类结构，不给 1538 个学科文件批量加字段。

## 约束

- core/ 逐字节投影契约：一切逻辑进 `core/formal/`，桌面零手写副本。
- 离线确定性测试：未装 Lean 时 `lean_check` 返回降级 dict（测试可断言）；
  装 Lean 后真实校验测试单独标记（环境依赖，非必跑）。
- 源仓与桌面仓测试都过；manifest `--check` 门绿。

## 已定决策（用户拍板）

- 双形态：MCP + 桌面端同步交付（架构自动保证）。
- 装 Lean 4 工具链（本机 elan 经 winget 安装中）。
- 学科标注用模块内映射表（不加 Discipline 字段）。

## 留给实现者

- 诊断解析的正则（Lean 4 错误格式 `file.lean:line:col: error: ...`）。
- 学科名单的具体条目与 category 交叉核对（以 get_discipline 现有 name 为准）。
- lean 可执行文件发现顺序与 Windows 路径细节。
- scaffold 的模板措辞（中文说明 + Lean 代码块）。
