# agent_logs（B 的四次修复运行归档目录）

目录结构（每次运行独立子目录，开跑后按 `B_work/templates/` 填入）：
- `run1/`：配置 X（`gemini-3.5-flash-lite`）第 1 次
- `run2/`：配置 X（`gemini-3.5-flash-lite`）第 2 次
- `run3/`：配置 Y（`gemini-3.8-flash`）第 1 次
- `run4/`：配置 Y（`gemini-3.8-flash`）第 2 次

每次运行完整包含 7 个文件：
`config.md`、`prompt.md`、`trajectory.md`、`candidate.patch`、`end_state.md`、`timing.md`、`cost.md`。
