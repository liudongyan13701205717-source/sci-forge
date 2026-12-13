# Lean 4 形式化验证能力 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** sciforge 双形态（MCP + 桌面端）新增 Lean 4 形式化验证：`lean_check` 真校验、`lean_scaffold` 定理骨架、学科适用名单，`get_discipline` 带出 `formal_lean` 标注。

**Architecture:** 新逻辑全部进源仓内层包 `sciforge/formal/`（server.py 的既有导入根）；桌面端经 `sync_core.py` 投影（sciforge/formal → 桌面 core/formal）+ `gen_tools_manifest.py` 重新提取 server.py → manifest 与 impls 自动获得新工具，GUI 零改动。源仓顶层 `core/` 是与内层包逐字节同步的镜像，需镜像新模块保持三份一致。

**Tech Stack:** Python 3.12 stdlib（subprocess + tempfile + 正则诊断解析）、Lean 4 CLI（elan，用户机安装中）、pytest。

**Spec:** `docs/superpowers/specs/2026-12-13-lean4-formal-verification-design.md`

## Global Constraints

- core/ 逐字节投影契约：**绝不改任何既有 core 文件内容**；新模块只新增。
- 双仓测试全绿；桌面 manifest `--check` 门绿。
- 工具摘要文案与源仓 docs/mcp-tools.md 同步更新（文档表 + 详情节各一处）。
- Lean 未安装时 `lean_check` 返回结构化降级 dict（`{"ok": False, "degraded": True, "message": ...}`），不抛异常。
- `lean_check` 加入桌面审批名单（执行本机代码）；`lean_scaffold`、`lean_capable_disciplines` 不需要审批。
- 测试只断言离线可确定行为：诊断解析、降级、名单匹配、scaffold 文本结构；真实 Lean 校验测试标记 `@pytest.mark.skipif(not _have_lean())`。

## Review Focus

1. **Lean 未安装**（最常见）：`lean_check` 必须返回降级 dict 而非抛 FileNotFoundError —— Task 1 步骤 `test_check_degraded_without_lean`（monkeypatch find_lean 返回 None）。
2. **Lean 编译超时**：进程挂死时必须返回 `{"ok": False, "degraded": False, "timed_out": True}` 而非永久阻塞 —— Task 1 `test_check_timeout`（subprocess.TimeoutExpired 路径）。
3. **非 Lean 文本喂给 scaffold**：纯散文输入应仍产出可用骨架（statement 转单行注释 + `theorem` 占位），不抛错 —— Task 2 `test_scaffold_prose_statement`。
4. **未知学科名查询 formal_lean**：`get_discipline("nonexistent")` 走既有错误路径，不得因新字段回归 —— Task 3 `test_get_discipline_unknown_still_errors`。
5. **审批名单漏 lean_check**：桌面端直接跑 lean_check 应先弹审批 —— Task 5 `test_lean_check_needs_approval`（读 manifest 断言）。

---

### Task 1: `find_lean` + `lean_check`（源仓 core 层）

**Files:**
- Create: `D:\opencode工坊\sciforge\sciforge\formal\__init__.py`（空 docstring 包）
- Create: `D:\opencode工坊\sciforge\sciforge\formal\lean.py`
- Test: `D:\opencode工坊\sciforge\tests\test_formal_lean.py`

**Interfaces:**
- Consumes: 无（全新模块，stdlib only）
- Produces: `find_lean() -> str | None`；`lean_check(code: str, timeout: int = 60) -> dict`，
  返回 `{ok: bool, degraded: bool, timed_out: bool, diagnostics: [{severity, line, col, message}], elapsed_ms: int, lean_version: str | None, message: str}`；
  `parse_diagnostics(text: str) -> list[dict]`（`file.lean:line:col: severity: msg` 正则，severity ∈ error/warning/information）。
- Produces: `LEAN_CAPABLE_DISCIPLINES: frozenset[str]`（Task 3 消费）。

- [ ] **Step 1: 写失败测试** `tests/test_formal_lean.py`：
  `test_find_lean_returns_none_or_str`；`test_parse_diagnostics_error_line`（样例 `t.lean:3:5: error: unknown identifier 'x'` → 一条 `{severity:'error', line:3, col:5, message:...}`）；`test_parse_diagnostics_warning_and_info`；`test_check_degraded_without_lean`（monkeypatch `find_lean` → None，断言 degraded dict）；`test_check_timeout`（monkeypatch subprocess.run 抛 TimeoutExpired，断言 timed_out）；`test_check_invokes_lean_and_parses`（monkeypatch run 返回 rc=0 stdout 空/stderr 带 1 条 error，断言 ok=False + diagnostics 长度）。
- [ ] **Step 2: 跑测试确认失败**：`python -m pytest tests/test_formal_lean.py -q` → ModuleNotFoundError。
- [ ] **Step 3: 实现** `sciforge/formal/lean.py`：`find_lean` 按 PATH → `~/.elan/bin/lean(.exe)`（`shutil.which` + Path 检查）；`lean_check` 用 `tempfile.NamedTemporaryFile(suffix='.lean', delete=False)` + `subprocess.run([lean, '--stdin'? 用文件路径], capture_output=True, timeout=timeout)`，lean 版本取 `lean --version` 首行；finally 删临时文件。
- [ ] **Step 4: 跑测试全绿**：`python -m pytest tests/test_formal_lean.py -q` → 7 passed。
- [ ] **Step 5: 提交** `git add sciforge/formal tests/test_formal_lean.py && git commit -m "feat(formal): lean_check 诊断解析与降级路径"`。

### Task 2: `lean_scaffold` + 学科名单

**Files:**
- Modify: `D:\opencode工坊\sciforge\sciforge\formal\lean.py`
- Test: `D:\opencode工坊\sciforge\tests\test_formal_lean.py`

**Interfaces:**
- Consumes: Task 1 的 `lean_check`（scaffold 不调用它，仅同文件）
- Produces: `lean_scaffold(statement: str, context: str = "") -> str`（输出含 `theorem`、`:= by sorry`、中文说明注释；statement 非空断言）；`is_lean_capable(name: str) -> bool`。

- [ ] **Step 1: 写失败测试**：`test_scaffold_contains_theorem_and_sorry`；`test_scaffold_prose_statement`（散文不抛错，输出含 `-- 陈述：` 注释行）；`test_scaffold_empty_raises`（ValueError）；`test_is_lean_capable_math_true`（"mathematics" → True）；`test_is_lean_capable_history_false`（"history" → False）。
- [ ] **Step 2: 跑测试确认失败** → 5 failed。
- [ ] **Step 3: 实现**：`LEAN_CAPABLE_DISCIPLINES` 以 `get_discipline` 真实 name 键为准，先 `list_disciplines` 抽查数学/计算机/逻辑/统计相关真实键名（如 "mathematics"、"computer_science"、"logic"、"statistics"、"theoretical_computer_science"，以实际清单为准填 20-40 项，含一行注释）；`lean_scaffold` 纯文本模板（无网络无 LLM）。
- [ ] **Step 4: 跑测试全绿**。
- [ ] **Step 5: 提交** `git commit -m "feat(formal): lean_scaffold 定理骨架与学科适用名单"`。

### Task 3: server.py 三个 MCP 工具 + get_discipline 标注（源仓）

**Files:**
- Modify: `D:\opencode工坊\sciforge\sciforge\server.py`
- Modify: `D:\opencode工坊\sciforge\docs\mcp-tools.md`（工具表 + 详情节，与既有文案格式一致）
- Test: `D:\opencode工坊\sciforge\tests\test_formal_server.py`

**Interfaces:**
- Consumes: `from sciforge.formal.lean import lean_check, lean_scaffold, LEAN_CAPABLE_DISCIPLINES`（包装体逐字模式，`from sciforge.formal import lean as _lean` 于函数内导入）
- Produces: MCP 工具 `lean_check(code)` / `lean_scaffold(statement, context?)` / `lean_capable_disciplines()`；`get_discipline` 返回 dict 多 `formal_lean: bool` 键。

- [ ] **Step 1: 写失败测试**：stdio 协议级（仿 `tests/test_f3_coverage_tools.py` 的 ClientSession 模式，SCI_FORGE_OFFLINE=1）：`test_lean_capable_disciplines_lists_names`（返回 dict 含 disciplines 列表非空且全为 str）；`test_get_discipline_math_has_formal_lean`（mathematics → formal_lean True）；`test_get_discipline_unknown_still_errors`（既有错误契约不回归）。
- [ ] **Step 2: 跑测试确认失败**。
- [ ] **Step 3: 实现**：server.py 三个 `@mcp.tool()` 包装体（导入放函数内、返回 dict，与文件既有风格逐字一致）；`get_discipline` 组装返回处加 `"formal_lean": _lean.is_lean_capable(name)`；mcp-tools.md 按「21 | science_list_dbs」同格式补 3 行 + 3 个详情节。
- [ ] **Step 4: 跑测试全绿** + `pytest tests/ -q` 全量回归（mcp<2 环境已装）。
- [ ] **Step 5: 提交** `git commit -m "feat(mcp): lean_check / lean_scaffold / lean_capable_disciplines 三工具与学科标注"`。

### Task 4: 桌面端投影同步 + manifest 重建（双形态之桌面）

**Files:**
- Create: `D:\opencode工坊\sciforge-desktop\core\formal\`（sync_core 投影产物，**不许手写**）
- Modify: `D:\opencode工坊\sciforge-desktop\gui\tool_impls_gen.py`、`gui\web\tools_manifest.json`（生成器产物）
- Test: `D:\opencode工坊\sciforge-desktop\tests\test_formal_desktop.py`

**Interfaces:**
- Consumes: 源仓 Task 1-3 产物；`scripts/sync_core.py`（内层 sciforge/ → 桌面 core/）；`scripts/gen_tools_manifest.py`（DEFAULT_SOURCE = ../sciforge/sciforge/server.py）
- Produces: 桌面 manifest 78 工具（75+3）；桥 `runTool("lean_check", ...)` 可派发。

- [ ] **Step 1: 写失败测试** `tests/test_formal_desktop.py`：`test_core_formal_projected`（`core/formal/lean.py` 存在且 `import core.formal.lean` 可用、与源仓 `sciforge/formal/lean.py` 逐字节一致）；`test_manifest_has_lean_tools`（tools_manifest.json 含 lean_check/lean_scaffold/lean_capable_disciplines，总数 78）；`test_lean_check_needs_approval`（manifest 条目 needs_approval=True）。
- [ ] **Step 2: 跑测试确认失败**。
- [ ] **Step 3: 同步与重建**：`python scripts/sync_core.py`（桌面仓跑，源根=../sciforge/sciforge）→ `python scripts/gen_tools_manifest.py` → `python scripts/gen_tools_manifest.py --check` 绿。
- [ ] **Step 4: 跑测试全绿** + 桌面全量 pytest 回归。
- [ ] **Step 5: 提交** `git commit -m "feat(desktop): Lean4 工具投影与 manifest 78 工具重建"`。

### Task 5: 真机 Lean 校验冒烟 + 文档

**Files:**
- Modify: `D:\opencode工坊\sciforge\docs\mcp-tools.md`（若 Task 3 有遗漏）、源仓 README 工具数提及处（如有）
- Test: 手动冒烟记录（非 pytest）

**Interfaces:**
- Consumes: elan 工具链（本机 `~/.elan/bin/lean.exe`，安装中；镜像后备通道下载的 tar.zst 手动解包至 `~/.elan/toolchains/` 后 `elan toolchain link`）

- [ ] **Step 1: 确认 lean 可用**：`~/.elan/bin/lean.exe --version` 有版本号；不可用则走镜像 tar.zst → bsdtar 解包 → `elan toolchain link stable <dir>` + `elan default stable`。
- [ ] **Step 2: stdio 冒烟**：SCI_FORGE_OFFLINE=1 下 `lean_check("theorem t : 1 + 1 = 2 := rfl")` → ok=True；`lean_check("theorem t : 1 + 1 = 3 := rfl")` → ok=False 且 diagnostics 含 1 条 error；`lean_scaffold("任何两个偶数之和是偶数")` → 含 sorry 骨架。
- [ ] **Step 3: 双形态验收**：桌面 venv 下 `from core.formal.lean import lean_check` 同样两条冒烟；GUI 冒烟 `python scripts/smoke_gui.py`。
- [ ] **Step 4: 记录**：冒烟输出摘要写入 `notepads/sciforge-v3/lean4-smoke.md`（含 lean 版本与耗时）。
- [ ] **Step 5: 提交** `git commit -m "docs: Lean4 冒烟记录"`。

## Self-Review 结论

- 覆盖：设计文档 4 项目标 → Task 1(check/降级) 2(scaffold/名单) 3(MCP+标注+文档) 4(桌面投影) 5(真机冒烟)；非目标未引入任务。
- 类型一致：`lean_check` 返回 dict 键名在各任务间一致（ok/degraded/timed_out/diagnostics/elapsed_ms/lean_version/message）；`LEAN_CAPABLE_DISCIPLINES`/`is_lean_capable` 命名统一。
- Review Focus 5 条各落 Test（1/2→Task1，3→Task2，4→Task3，5→Task4）。
- 比例：5 任务 / 计划短于 spec 展开量，无转录代码。
