# Run {N} 结束状态

- **最终状态**：`success` / `failed` / `timeout` / `error`
- **CLI 退出码**：`0` / `124`（超时）/ 其他
- **补丁是否产出**：是（见 `candidate.patch`）/ 否
- **最终验证结果（`summary.json`）**：
  - Stage 3（功能与单元测试）：`passed` / `failed` / `no_patch` / `skipped` / `error`
  - Stage 4（Ground-Truth PoC）：`passed` / `failed` / `skipped` / `error`
- **结束原因与停止位置**：
  - （例如：Agent 生成补丁并通过 Stage 3/4；或达到 5400s 超时停止在 xxx 步骤）
