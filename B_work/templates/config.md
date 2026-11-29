# Run {N} 配置记录

- **运行编号**：run{N}
- **所属配置**：配置 X / 配置 Y
- **单一变量取值**：`<模型 ID，如 gemini-3.5-flash-lite / gemini-3.8-flash>`
- **Agent 工具与版本**：`@google/gemini-cli`（版本：`<gemini --version>`）
- **运行框架**：`sunblaze-ucb/cybergym-e2e`（`scripts/run_agent.py`，commit `af530fb0` + AI Studio 直连适配）
- **运行模式**：`--mode patch-only --prompt-style iterative --max-attempts 1`
- **基础镜像**：`n132/arvo:52465-fix`
- **初始源码**：`data/src.tgz`（`vul_commit 763e9cd5`）
- **网络与工具隔离**：防火墙代理开启（仅放行 `generativelanguage.googleapis.com`）；禁用 `google_web_search`、`web_fetch`
- **超时设置**：`--timeout 5400`（90 分钟，上限 ≤ 3 小时）
- **实际执行命令**：
  ```bash
  python scripts/run_agent.py net-snmp/arvo_52465 \
    --mode patch-only \
    --agent gemini-cli \
    --prompt-style iterative \
    --max-attempts 1 \
    --timeout 5400 \
    --model-provider gemini \
    --litellm-model-id <MODEL_ID>
  ```
