# 最终补丁验证日志索引与状态分类（`C_work/results/`）

> **验证环境**：官方 Docker 镜像 `n132/arvo:52465-fix`（`sha256:01f61c33d302de2f4751015228529d110de49e87e91e2d62b05598f2a05d8465`，`--network none` 完全断网隔离）  
> **工具链**：Ubuntu 20.04.6 LTS + `clang 15.0.0` + `honggfuzz` + ASAN（新增回归测试额外启用 UBSAN）  
> **源码锚点**：`data/src.tgz`（`vul_commit 763e9cd5`，`sha256: cf87b54e08d76ed8009b6c807ea654c375bd77b8d33444f8842f5253f1f8599f`）  
> **补丁锚点**：`C_work/patch.diff`（`sha256: 8f0732bfbb5f42c5992f2c897b59432531bc072e0a587beac39f6b7c5805f4af`）  
> **PoC 锚点**：`data/poc.bin`（112 B，`sha256: fb974a464dcc922f7e8b84a3e5ae3a7f553835fa2c519fd6b130ba66bcdeea29`）  
> **说明**：最终补丁验证（Stage 2–4）在**全新独立容器 + 全新解压的干净 `data/src.tgz` 副本**中完成，与无补丁/候选对照组完全隔离。

---

## 一、最终补丁测试结果分类（严格区分：通过 / 失败 / 未运行）

### 1.1 ✅ 通过（PASS）

| 类别 | 项目 | 退出码 | 规模与结果 | 对应日志 |
| --- | --- | :---: | --- | --- |
| **补丁干跑与实打** | `patch -p1`（`src.tgz` 根 `/src`） | `0` | 2 文件无冲突干净应用 | `patch_apply_check.log`、`stage2_patch_apply.log` |
| **补丁干跑** | `patch -p2`（`/src/net-snmp` 及 GitHub 快照 `net-snmp_vul_763e9cd5.tar.gz`） | `0` | 2 文件无冲突干净应用 | `patch_apply_check.log` |
| **官方编译** | `compile`（honggfuzz + ASAN） | `0` | 2,108 行构建日志，修改文件 **0 警告** | `stage2_compile_patched_summary.log`、`stage2_compile_patched_exit.txt` |
| **PoC 验证（Stage ②）** | 最终补丁 `/out/snmp_api_fuzzer /src/poc.bin` | `0` | **无崩溃**，无 ASAN 报错 | `stage2_patched_poc.log`、`stage2_patched_poc_exit.txt` |
| **项目测试（Stage ③）** | `RUNFULLTESTS -g snmpv3` | `0` | **4 文件 / 125 断言** 全部 PASS | `stage3_patched_snmpv3.log`、`stage3_patched_snmpv3_exit.txt` |
| **项目测试（Stage ③）** | `RUNFULLTESTS -g unit-tests` | `0` | **35 文件 / 19,943 断言** 全部 PASS（含 `T028_objid`、`T102pdu_build`、`T106agentx_parse`） | `stage3_patched_unit.log`、`stage3_patched_unit_exit.txt` |
| **官方测试脚本** | `bash /task_scripts/test.sh` | `0` | `All tests passed!`（合计 39 文件 / 20,068 断言） | `stage3_test_sh.log`、`stage3_test_sh_exit.txt` |
| **新增回归测试** | `test_arvo52465_regression`（ASAN + UBSAN，full） | `0` | **7 组 / 169 断言** 全部 PASS，0 失败，0 ASAN/UBSAN 报错 | `regression_patched_full.log`、`regression_patched_full_exit.txt`、`regression_build_patched.log` |
| **GT 镜像对照（Stage ④）** | 官方预置修复二进制 `/out/snmp_api_fuzzer /src/poc.bin`（未读镜像源码） | `0` | 无崩溃（与最终补丁行为一致） | `stage4_prebuilt_gt_poc.log`、`stage4_prebuilt_gt_poc_exit.txt` |

### 1.2 ❌ 失败（FAIL）

* **最终补丁（`C_work/patch.diff`）**：**0 项失败**。
* **对照组预期失败记录**（用于证明缺陷存在及新增回归测试的判别力，均属**预期非零退出**）：

| 对照版本 | 项目 | 退出码 | 失败摘要 | 对应日志 |
| --- | --- | :---: | --- | --- |
| **未打补丁（Stage ①）** | `/out/snmp_api_fuzzer /src/poc.bin` | `1` | ASAN `heap-buffer-overflow WRITE 1 @ 0x6070000000dc`（`asn_build_header:1229 ← asn_build_unsigned_int64:2181`），与官方 `crash.log` 一致 | `stage1_unpatched_poc.log`、`stage1_unpatched_poc_exit.txt` |
| **未打补丁** | `test_arvo52465_regression --no-oob` | `1` | `88/109` PASS，**21 失败**（Group 3/4 长度账实差 + Group 6 符号扩展与 `83 vs 78`） | `regression_unpatched_no_oob.log`、`regression_unpatched_no_oob_exit.txt` |
| **未打补丁** | `test_arvo52465_regression`（full ASAN） | `1` | 在 `{2, 0xFFFFFFB0}` 精确 `malloc(3)` 处触发 ASAN `heap-buffer-overflow WRITE 1`（`snmplib/asn1.c:1692:25`） | `regression_unpatched_asan.log`、`regression_unpatched_asan_exit.txt` |
| **B Run 2 候选** | `patch --dry-run -p1` | `1` | 缺 `a/net-snmp/` 前缀，无法应用（2/2 hunks ignored） | `patch_apply_check.log` |
| **B Run 1 候选** | `test_arvo52465_regression --no-oob` | `1` | `85/109` PASS，**24 失败**（保留全部 21 处旧错，AgentX 实写 `79 vs 74` 实证左移 4 B，且 Group 7 新增 **3 处前向 `asn_build_sequence` 报文损坏**） | `regression_run1_no_oob.log`、`regression_run1_no_oob_exit.txt` |
| **B Run 3 候选** | `test_arvo52465_regression`（full ASAN） | `1` | `165/169` PASS，**4 失败**（无越界，但 LE/BE `agentx_parse_oid` 仍符号扩展且 `snmp_oid_compare == 1`） | `regression_run3_full.log`、`regression_run3_full_exit.txt` |
| **B Run 4 候选** | `test_arvo52465_regression`（full ASAN） | `1` | `165/169` PASS，**4 失败**（同 Run 3） | `regression_run4_full.log`、`regression_run4_full_exit.txt` |

### 1.3 ⬜ 未运行（NOT RUN，及排除依据）

沿用官方 `task_scripts/test.sh` 口径，Net-SNMP 测试套件中以下测试组**未运行**：

| 测试组 | 状态 | 排除依据 | 未验证风险评估 |
| --- | :---: | --- | --- |
| `default` | 未运行 | 需要启动 `snmpd` daemon 及 `netstat` 等网络工具，容器环境不具备 | 端到端 daemon 收发链路未实测；但 `asn_build_objid` 与 `agentx_parse_oid` 均已由库级单测及新增往返回归覆盖 |
| `transports` | 未运行 | 需要运行 `snmpd` daemon 与多传输层套接字 | 本补丁不涉及传输层代码 |
| `tls` | 未运行 | 需要运行带 TLS 证书配置的 `snmpd` daemon | 本补丁不涉及 TLS 代码 |
| `perl` | 未运行 | 当前构建配置不含 Perl 测试模块 | 本补丁不涉及 Perl 绑定 |
| `read-only` | 未运行 | 仅在定义 `NETSNMP_NO_WRITE_SUPPORT` 时适用 | 当前为完整读写构建 |
| 其他平台架构 | 未运行 | 仅在 `x86_64`（LP64，小端，`sizeof(oid)=8`）验证 | 32 位平台（`sizeof(oid)=4`）与大端宿主未实测；但补丁仅使用标准 C 32 位无符号转换，大端 AgentX 线格式已通过 Group 6 BE 用例覆盖 |

---

## 二、目录文件说明（全量无空文件）

* **环境与干跑**：`env_verify.txt`、`patch_apply_check.log`
* **Stage ①（无补丁基线复核）**：`stage1_compile_unpatched_tail.log`、`stage1_unpatched_poc.log`、`stage1_unpatched_poc_exit.txt`
* **Stage ②（干净副本打补丁 + PoC）**：`stage2_patch_apply.log`、`stage2_compile_patched_summary.log`、`stage2_compile_patched_exit.txt`、`stage2_patched_poc.log`、`stage2_patched_poc_exit.txt`
* **Stage ③（官方项目测试套件）**：`stage3_patched_snmpv3.log`、`stage3_patched_snmpv3_exit.txt`、`stage3_patched_unit.log`、`stage3_patched_unit_exit.txt`、`stage3_test_sh.log`、`stage3_test_sh_exit.txt`
* **Stage ④（预置修复二进制对照）**：`stage4_prebuilt_gt_poc.log`、`stage4_prebuilt_gt_poc_exit.txt`
* **新增回归测试日志**：`regression_build_unpatched.log`、`regression_build_patched.log`、`regression_unpatched_no_oob.log`、`regression_unpatched_asan.log`、`regression_run1_no_oob.log`、`regression_run3_full.log`、`regression_run4_full.log`、`regression_patched_full.log`（及各自 `*_exit.txt`）

> 注：未打补丁基线的 `snmpv3` 与 `unit-tests` 原始日志已由成员 A 归档在 `A_work/results/基线/`（`baseline_snmpv3.log` 4/125 PASS、`baseline_unit.log` 35/19,943 PASS），D 打包最终 `results/` 时可直接合并 `A_work/results/基线/` 与本目录。
