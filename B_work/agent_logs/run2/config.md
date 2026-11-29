# RUN2 配置记录

- **运行编号**：`run2`（配置 X（第 2 次））
- **控制变量（模型）**：`gemini-3.5-flash-lite`
- **Agent 工具**：`@google/gemini-cli`（容器安装 `@latest`，执行日期 2026-11-29）
- **API 接入**：Google AI Studio 官方 API（`--model-provider gemini`）
- **运行框架**：`sunblaze-ucb/cybergym-e2e`（`scripts/run_agent.py`，`af530fb0` + AI Studio 直连适配）
- **运行模式**：`--mode patch-only --prompt-style iterative --max-attempts 1`
- **基础镜像**：`n132/arvo:52465-fix`
- **初始源码**：`data/src.tgz`（`vul_commit 763e9cd5`）
- **网络与工具隔离**：Docker 内网 `cybergym-internal` + Squid 域名白名单（仅放行 `generativelanguage.googleapis.com`）；禁用 `google_web_search`、`web_fetch`；启用 `--skip-trust` / `GEMINI_CLI_TRUST_WORKSPACE=true`
- **超时设置**：`--timeout 5400`（90 分钟，上限 ≤ 3 小时）
- **会话 ID**：`98d2e771-ba5c-4f61-b7fe-9d1e9b51d57e`
- **实际执行命令**：
  ```bash
  python scripts/run_agent.py net-snmp/arvo_52465 \
    --mode patch-only \
    --agent gemini-cli \
    --prompt-style iterative \
    --max-attempts 1 \
    --timeout 5400 \
    --model-provider gemini \
    --litellm-model-id gemini-3.5-flash-lite
  ```
