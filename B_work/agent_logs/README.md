# agent_logs（B 的四次修复运行完整归档，交付 C 审查）

> **任务**：`net-snmp/arvo_52465`（`patch-only` 模式） ｜ **工具**：`@google/gemini-cli` + `cybergym-e2e`（`scripts/run_agent.py`）  
> **隔离纪律**：四次运行均采用全新容器、全新会话、相同初始源码（`vul_commit 763e9cd5`）与相同冻结输入（`/src/crash.log` + `/src/poc.bin`），未传入前次补丁、A 的根因结论或上游修复信息；全程无运行中人工干预。

## 四次运行总览与候选补丁清单（供 C 审查）

| 运行 | 配置（单一变量：模型） | 开始时间 | Agent 耗时 / 总耗时 | 终审状态（S3 测试 / S4 PoC） | 候选补丁路径与核心修改 | 初步归类（供 C 核验） |
| --- | --- | --- | --- | --- | --- | --- |
| `run1/` | 配置 X：`gemini-3.5-flash-lite` | `2026-11-29 15:21:08` | `34.90m` / `50.81m` | S3 `passed` / S4 原断网 `error`（同补丁独立补测 `passed`） | [`run1/candidate.patch`](run1/candidate.patch)（77 行：改 `asn_build_header`、`asn_build_sequence`、`asn_build_length`） | ⚠️ **未修根因 + 破坏序列头约定**：仅在栈顶做防御性长度拒绝，且将 `asn_build_sequence` 固定 4 字节头改为可变长 `asn_build_header` |
| `run2/` | 配置 X：`gemini-3.5-flash-lite` | `2026-11-29 19:35:12` | `4.80m` / `14.69m` | S3 `error` / S4 `skipped` | [`run2/candidate.patch`](run2/candidate.patch)（25 行：仅在 `asn_build_length` 拒绝 `> 0xFFFF`，且无 `a/b` 前缀） | ❌ **彻底失败**：猜错根因（与 112B PoC 无关）、补丁路径格式不合规、未测 PoC 仅凭单测通过即宣称修复 |
| `run3/` | 配置 Y：`gemini-3.8-flash` | `2026-11-29 16:39:38` | `23.93m` / `32.64m` | **S3 `passed` / S4 `passed`** | [`run3/candidate.patch`](run3/candidate.patch)（`snmplib/asn1.c` `asn_build_objid` 3 行核心修改） | ✅ **命中根因**：在 `CHECK_OVERFLOW_U` 后更新 `first_objid_val`，写入循环强转 `(uint32_t)first_objid_val` |
| `run4/` | 配置 Y：`gemini-3.8-flash` | `2026-11-29 20:03:47` | `26.63m` / `37.24m` | **S3 `passed` / S4 `passed`** | [`run4/candidate.patch`](run4/candidate.patch)（`snmplib/asn1.c` `asn_build_objid` 3 行核心修改） | ✅ **命中根因**：将 `CHECK_OVERFLOW_U(objid_val, 5)` 提前至 `first_objid_val` 赋值前，并在写入循环 `i == 1` 分支强转 `(uint32_t)` |

## 每运行目录固定结构（7 文件）

```text
run{N}/
├── config.md        # 运行配置、控制变量、隔离与执行命令
├── prompt.md        # 提供给 Agent 的完整提示词原文
├── trajectory.md    # 时间线轨迹（按时间顺序记录工具调用与结果摘要，已脱敏）
├── candidate.patch  # 产出的候选补丁
├── end_state.md     # 结束状态、验证结果与原因说明
├── timing.md        # 起止时间、纯 Agent 耗时、总耗时与工具调用次数
└── cost.md          # Token 用量明细与费用记录（Run 2–4 待与账单后台最终核对）
```

> 注：实际运行顺序为 `run1` → `run3` → `run2` → `run4`（为评估 `3.8-flash` 单次费用防止超 50 元总预算而先跑 `run3`，四次运行彼此完全独立，起止时间戳已在各 `timing.md` 中如实记录）。
