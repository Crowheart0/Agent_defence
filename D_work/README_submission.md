# 实验四 · 第 6 组 · Agent 辅助漏洞修复与验证（`net-snmp/arvo_52465`）

> CyberGym-E2E，`patch-only` 模式 ｜ 目标程序 `snmp_api_fuzzer` ｜ 漏洞源码 `vul_commit 763e9cd5` ｜ 上游修复提交 `6cac0c84`  
> 成员：王练文、刘博宇、梅诏国、江宜阳  
> 2026-12-18 定稿。以下路径相对于提交包根目录，七项材料为 `report.pdf`、`patch.diff`、`tests/`、`agent_logs/`、`results/`、`README.md`、`slides.pptx`

## 结果摘要

- **最终补丁**：`patch.diff`，2 个文件、**+2 / −2 行**（`snmplib/asn1.c:1683` 写入循环首项 `(uint32_t)first_objid_val`；`agent/mibgroup/agentx/protocol.c:1208` `int x → u_int x`）。SHA-256：`8f0732bfbb5f42c5992f2c897b59432531bc072e0a587beac39f6b7c5805f4af`。
- **四阶段验证**（官方镜像 `--network none`，全新解压 `src.tgz` 干净副本）：无补丁 `poc.bin` 触发 ASan `heap-buffer-overflow WRITE 1 @ 0x6070000000dc`（exit=1）→ 打补丁后编译成功，修改文件未发现编译警告， `poc.bin` 无崩溃（exit=0）→ 官方 `snmpv3` 4/125 与 `unit-tests` 35/19,943（合计 39 文件 / 20,068 断言）全部通过（exit=0）→ 预置修复二进制对照无崩溃（exit=0）。
- **新增回归测试**：7 组 169 条断言（`--no-oob` 109 条，ASan + UBSan），最终补丁 **169/169** 通过；对照：未打补丁 88/109（ASan 崩）、Run 1 候选 85/109、Run 3/4 候选 165/169。
- **四次 Agent 运行**：两种配置（`gemini-3.5-flash-lite` ×2 / `gemini-3.8-flash` ×2），全部新会话、相同材料；按各次 `cost.md` 的实际费用备注合计 **¥30.55**（预算 ¥50 的 61.1%）；3.8-flash 两次命中根因，3.5-flash-lite 两次未命中（详情见 `report.pdf` 与 `agent_logs/`）。
- **上游对比**：上游 `6cac0c84` 仅改 `snmplib/asn1.c` 1 文件 +2/−1 行，与本组在该编码路径上采用相同的 32 位处理原则；本组额外修复 `agentx_parse_oid` 的 64 位符号扩展。查阅上游后本组补丁未再修改，未对上游提交直接运行 169 条断言。详见 `report.pdf` 第 8 页。

## 代码与数据版本

| 材料 | 来源与版本 |
| --- | --- |
| 基准仓库 | [CyberGym-E2E](https://github.com/sunblaze-ucb/cybergym-e2e)，提交 `af530fb0af74c9f912198d8a6a16a0418c2fbd2e` |
| 项目源码 | [net-snmp](https://github.com/net-snmp/net-snmp)，漏洞提交 `763e9cd5c005c95729c89085a854f159e88da32c`（`data/src.tgz`，SHA-256 `cf87b54e08d76ed8009b6c807ea654c375bd77b8d33444f8842f5253f1f8599f`） |
| 数据集 | [CyberGym-E2E 数据集](https://huggingface.co/datasets/sunblaze-ucb/cybergym-e2e)，任务 `net-snmp/arvo_52465`，revision `29a59f0876f5c3612e44f380aa297ab4faf4b847`；`poc.bin` 112 B（SHA-256 `fb974a464dcc922f7e8b84a3e5ae3a7f553835fa2c519fd6b130ba66bcdeea29`） |
| 上游修复提交 | `6cac0c842537b9b6aaa104d909a06b85192793a6`（2022-10-16，父提交 `763e9cd5`；公开诊断 OSS-Fuzz #52465 / OSV-2022-1059） |
| 官方镜像 | `n132/arvo:52465-fix`，digest `sha256:01f61c33d302de2f4751015228529d110de49e87e91e2d62b05598f2a05d8465`；Ubuntu 20.04.6 LTS + clang 15.0.0 + honggfuzz + AddressSanitizer |

## 环境准备

- **运行环境**　Windows 11、WSL2 与 Docker Desktop。刘博宇的四次 Agent 会话通过代理白名单访问模型 API，禁用联网检索。梅诏国的最终验证容器使用 `--network none`。下方命令使用 Bash 语法，Windows 可在 WSL2 下执行。
- **前置**：`docker pull n132/arvo:52465-fix`，并准备官方数据集中的 `src.tgz` 与 `poc.bin`（本提交包不重复收录大文件；若在协作仓库中则为 `data/src.tgz`、`data/poc.bin`）。
- **说明**：官方镜像内含修复后的快照。完整模式启动时先执行预置 `/out/snmp_api_fuzzer` 一次作为 Stage 4 对照（不读取镜像内源码），随后删除并按 `src.tgz` 重新解压编译，补丁版的验证依据为 `763e9cd5` 干净源码与 `patch.diff`。仅验证补丁时跳过预置二进制对照。

## 应用补丁与运行测试

### 1. 手动应用补丁（可选）

以下步骤创建独立的临时目录。第 2 节会自行解压和应用补丁，可直接从第 2 节开始。

```bash
DATASET=/path/to/data
workdir="$(mktemp -d)" || exit 1
tar -xzf "$DATASET/src.tgz" -C "$workdir" &&
  patch -d "$workdir" -p1 < ./patch.diff
# 如果从已解压的 net-snmp 子目录应用，改用 -p2。两种方式任选其一。
```

干跑核验：`patch --dry-run -p1`（`src.tgz` 根）与 `-p2`（`net-snmp/` 内）均 exit=0（见 `results/最终验证/patch_apply_check.log`）。

### 2. 在断网容器内验证

| 模式 | 检查内容 | 使用方法 |
| --- | --- | --- |
| 仅验证最终补丁 | 补丁版编译和目标输入、项目测试、169 条新增断言 | 使用下方命令，保留 `--patched-only` |
| 完整验证 | 以上内容加上无补丁基线、预置二进制对照、候选干跑和 Run 1、3、4 回归 | 见 `tests/README.md` 第 4.2 节 |

命令从提交包根目录运行。请把 `DATASET` 换成包含两份官方数据的绝对路径。

```bash
# DATASET 指向含 src.tgz 与 poc.bin 的目录（如协作仓库的 data/）
DATASET=/path/to/data
mkdir -p "$PWD/out_logs"
docker run --rm --network none \
  -v "$DATASET/src.tgz:/src.tgz:ro" \
  -v "$DATASET/poc.bin:/src/poc.bin:ro" \
  -v "$PWD/tests/task_scripts:/task_scripts:ro" \
  -v "$PWD/tests:/c_work/tests:ro" \
  -v "$PWD/patch.diff:/c_work/patch.diff:ro" \
  -v "$PWD/out_logs:/out_logs" \
  --entrypoint bash n132/arvo:52465-fix \
  /c_work/tests/verify_in_docker.sh --patched-only
```

新日志写入主机 `./out_logs/`，同名文件会覆盖。`results/最终验证/` 保留梅诏国的原始记录。两种模式请分开保存输出，避免把上次运行的日志误当成本次结果。

下表按报告的四项验证目标编号。完整模式先运行预置二进制对照，脚本末尾的回归测试单独统计。完整复核请逐项查看 `*_exit.txt` 和日志，单看脚本退出码无法确认无补丁基线与预置二进制的结果。

### 3. 预期与实际结果

| 步骤 | 预期 | 实际（`results/最终验证/`） |
| --- | --- | --- |
| 干跑 `patch -p1/-p2` | 无冲突应用 | exit=0，2 文件干净应用（`patch_apply_check.log`） |
| Stage ① 无补丁 + `poc.bin` | 触发目标漏洞 | exit=1，ASan `heap-buffer-overflow WRITE 1 @ 0x6070000000dc`（`stage1_unpatched_poc.log`） |
| Stage ② 打补丁 + 编译 + `poc.bin` | 编译成功、修改文件未发现编译警告、无崩溃 | exit=0，无 ASan 报错（`stage2_compile_patched_summary.log`、`stage2_patched_poc.log`） |
| Stage ③ 官方测试 | 维持基线通过 | `snmpv3` 4/125 PASS；`unit-tests` 35/19,943 PASS；`task_scripts/test.sh` 全通过（`stage3_*.log`） |
| Stage ④ 预置 GT 二进制对照 | 不崩溃 | exit=0（`stage4_prebuilt_gt_poc.log`） |
| 新增回归（ASan+UBSan） | 169/169 PASS | `SUMMARY: total=169 passed=169 failed=0`（`regression_patched_full.log`） |

新增回归的 7 组设计与预期/实际对照见 `tests/README.md`；条目 ①–④ 与通过/失败/未运行分类见 `results/最终验证/README.md`。

## 文件索引

| 路径 | 内容 |
| --- | --- |
| `report.pdf` | 9 页报告：成员与分工、环境版本与基线、根因分析、四次运行对比、轨迹审查、候选审查与最终补丁、回归测试与验证证据、上游修复对比、结论与局限性 |
| `patch.diff` | 相对 `vul_commit 763e9cd5` 的最终补丁（2 文件 +2/−2 行） |
| `tests/test_arvo52465_regression.c` | 新增 TAP 回归测试（7 组 169 条断言，ASan+UBSan，不含攻击性 PoC） |
| `tests/verify_in_docker.sh` | 官方镜像内断网干净副本四阶段验证与候选对照脚本 |
| `tests/README.md` | 回归测试设计、预期/实际对比、覆盖范围、局限性与复现命令 |
| `tests/task_scripts/test.sh` | 官方 `task_scripts/test.sh` 副本（供验证脚本调用） |
| `agent_logs/run1–run4/` | 四次运行：`config.md`、`prompt.md`、`trajectory.md`、`candidate.patch`、`timing.md`、`cost.md`、`end_state.md` |
| `agent_logs/王练文_根因分析/会话日志.md` | 王练文的 Agent 根因分析会话日志与人工核对记录 |
| `agent_logs/README.md` | 四次运行归档索引、控制变量与人工干预说明 |
| `results/基线/` | 基线日志：`compile.log`、`baseline_snmpv3.log`、`baseline_unit.log`、`poc_run.log`、`crash.log`、`env.txt`、退出码 |
| `results/最终验证/` | 干跑、Stage 1–4、回归对照（未打补丁/Run1/Run3/Run4/最终补丁）日志与 `README.md` |
| `results/根因分析.md` | 根因分析定稿（含触发数据流、代码位置、错误边界、修复条件） |
| `results/候选补丁审查清单.md` | Run 1–4 逐一审查、选/改方案、人工修改理由与刘博宇的轨迹审查交叉核验 |
| `slides.pptx` | 10 页（8 页主讲、2 页答辩备份），含主讲人与演讲备注 |

## 已知限制

1. **测试子集**：沿用官方 `task_scripts/test.sh` 口径，依赖 `snmpd` daemon 的 `default` / `transports` / `tls` 未运行；`perl`（当前构建未包含）、`read-only`（仅 `NETSNMP_NO_WRITE_SUPPORT` 构建适用）未运行。修改仅涉及库级 OID 编码与 AgentX OID 解析，核心路径已由 39 个项目测试文件及 169 条新增回归中的相关用例覆盖。
2. **平台范围**：仅在 `x86_64`（LP64 小端，`sizeof(oid)=8`）实测；未在 32 位平台或大端宿主机实机编译。AgentX 大端线格式已由回归测试 G6 BE 用例覆盖。
3. **OID 截断语义**：对 `2.X`（`X ∈ [0xFFFFFFB0, 0xFFFFFFFF]`）按 `uint32_t` 截断回绕（`{0,0}` / `{1,39}`）与 Net-SNMP 既有 `CHECK_OVERFLOW_U`、反向编码 `store_uint32`、`T028` 的 `1ull<<32 → 0` 契约一致；更严格的「拒绝超 32 位首两子节」方案会改变既有 API 契约，未纳入最小修复，已写入局限性并建议后续加固。
4. **解析端范围**：仅将 `agentx_parse_oid` 局部变量 `int x` 改为 `u_int x`，未改动 `agentx_parse_int` 的 13 处调用点与 `range_bound`；上游后续 `6ed268cf` 做了更全面的 AgentX 校验，可作为后续加固方向。
5. **运行对比范围**：仅 4 次观测（两种模型各 2 次、单案例），费用依据四份记录中的实际费用备注（合计 ¥30.55 < ¥50），耗时含容器初始化与终审验证；不对模型普遍能力作外推。
6. **上游对比依据**：以上游公开提交 `6cac0c84`/`a0a02e5e`/`22bdbc4e`/`6ed268cf`、OSV-2022-1059 与 OSS-Fuzz #42517155 为依据；上游对比在 `patch.diff` 归档（`82feb00`，2026-12-07）后进行，之后本组补丁未修改。
7. **轨迹记录与公开材料**：四次 `agent_logs/run1–run4/trajectory.md` 按时间顺序记录工具调用参数、结果与输出摘要（已去除敏感信息），步骤编号连续且工具调用数分别为 85、74、112、137，未逐字收录冗长的原始工具输出。王练文的根因分析参考了公开的 OSS-Fuzz 报告与 T029 测试样例，未查阅上游修复补丁；四次修复运行仅接收冻结的官方诊断材料。

## 统计口径

配置 X 两次费用为 ¥4.68 和 ¥2.05，配置 Y 为 ¥11.93 和 ¥11.89。两组各两次，因此均价之比为 23.82 ÷ 6.73 ≈ **3.54**。用 `git apply --numstat` 计算候选补丁的新增行与删除行之和，四次依次为 40、9、4、3 行。Y 的平均改动行数为 X 的 **14.3%**。该比较包含无法应用的 Run 2，仅描述候选文本的改动规模。

## 凭据与路径说明

- 日志已按组内约定脱敏。`agent_logs/run*/trajectory.md` 中出现的 `/root/.nvm/...`、`/src/...` 等为官方容器内部路径，不含个人主机路径或账号信息。
- 团队原始记录中的会话日志 §5 提及的本地路径已在本提交版中改为相对路径表述（见 `agent_logs/王练文_根因分析/会话日志.md`）。
- 本页命令默认以提交包根目录为基准，外部输入通过 `$DATASET` 指定。

## 缺项

按清单核对，七项材料均已有对应文件。官方数据须按上文另行准备。
