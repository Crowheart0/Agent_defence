# A 的报告章节初稿（D0+6 任务提前完成，2026-11-28）

> 交付对象：D（report.pdf 整合）。三节：环境版本与搭建 / 根因分析 / 局限性。
> 结论均可对应到代码位置与日志；详细证据见 lab4_work/根因分析.md、results/。

---

## 第一节：环境版本与搭建

### 1.1 任务与版本

- 基准仓库：github.com/sunblaze-ucb/cybergym-e2e @ commit `af530fb0`（2026-11-28 clone，5681 文件）；
- 任务元数据（projects/net-snmp/arvo_52465/config.toml）：
  - task_id = arvo:52465；目标程序 = snmp_api_fuzzer（net-snmp 自带 fuzz target，testing/fuzzing/）；
  - 漏洞提交（构建基准）：`763e9cd5c005c95729c89085a854f159e88da32c`；
  - 上游修复提交：`6cac0c842537b9b6aaa104d909a06b85192793a6`（D0+10 前仅记录哈希，内容见上游对比章节）；
- 数据集（HuggingFace gated 仓库，登录授权后下载）：
  - crash.log 3,267 B；poc.bin 112 B；src.tgz 7,416,152 B；
  - src.tgz 与 GitHub 同 commit 快照 diff 核对：**源文件完全一致**（仅构建产物/生成文件不同）；
  - poc.bin 与上游回归测试 T029_snmp_pdu_build 的触发输入逐字节一致。

### 1.2 隔离环境

| 项 | 本组环境 |
| --- | --- |
| 官方构建镜像 | n132/arvo:52465-fix（Docker Hub，sha256:01f61c33d302…，镜像内为修复后快照 HEAD=0abe4b56） |
| 官方口径复现 | 镜像内以官方 src.tgz 替换 /src/net-snmp → `compile`（honggfuzz + ASAN，FUZZING_ENGINE=honggfuzz）→ /out/snmp_api_fuzzer |
| 本组独立复现环境 | Windows 11 + WSL2 Ubuntu（gcc 15.2.0 / clang-18），`-g -O1 -fsanitize=address` 构建 snmplib + agentx protocol.c |
| 网络 | 校园网直连 GitHub/HF 受限；经系统代理 127.0.0.1:7897 完成全部下载 |
| 实验边界 | 全部操作限于本机容器/WSL 与公开仓库；未触碰任何非实验目标；日志无凭据（HF token 仅用于下载、未写入任何产物） |

### 1.3 基线测试（漏洞版构建，官方环境）

| 测试组 | 命令 | 结果 |
| --- | --- | --- |
| snmpv3 | `testing/RUNFULLTESTS -g snmpv3` | exit=0 全部通过 |
| unit-tests | `testing/RUNFULLTESTS -g unit-tests` | Files=35, Tests=19943 全部通过 |
| 目标缺陷 | `/out/snmp_api_fuzzer poc.bin` | ASAN heap-buffer-overflow WRITE 1（预期崩溃） |

- 三类记录分开：**环境错误**（无）、**原有测试失败**（无，35 文件全过）、**目标缺陷**（poc.bin 复现，见第二节）；
- 完整日志：results/基线/（compile.log / baseline_snmpv3.log / baseline_unit.log / poc_run.log / env.txt）。

---

## 第二节：根因分析

### 2.1 缺陷定义（公开诊断报告 + 本组实测互证）

- OSS-Fuzz #52465（迁移后 issues.oss-fuzz.com/42517155）：net-snmp snmp_api_fuzzer
  **Heap-buffer-overflow WRITE 1**，严重度 High，2022-10-16 上报（回归窗口 10-15 06:05 → 10-16 06:04）；
- 官方崩溃栈：`asn_build_header (snmplib/asn1.c:1229) ← asn_build_unsigned_int64 (asn1.c:2181) ← snmp_build_var_op (snmplib/snmp.c:264) ← snmp_pdu_build (snmplib/snmp_api.c:3397) ← LLVMFuzzerTestOneInput (testing/fuzzing/snmp_api_fuzzer.c:95)`；
- 崩溃地址 0x6070000000dc = 76 字节分配块（af_get_null_terminated 分配）之后 0 字节。

### 2.2 触发条件

AgentX 消息（112 B，poc.bin）解析出 1 个 varbind：type=0x46（ASN_COUNTER64）、
10 子节 OID（**第二子节 0xFF202020，bit31 置位**）、val_len=16；随后
`snmp_pdu_build` 以 76 字节分配 / 75 字节预算编码该 PDU。

### 2.3 根因链（5 环节，均有实证）

1. `agentx_parse_oid`（agent/mibgroup/agentx/protocol.c）：子节经 `int x` 接收后存入 64 位
   `oid`（typedef unsigned long）→ **bit31 置位子节被符号扩展**（0xFF202020 → 0xFFFFFFFF_FF202020）；
2. `asn_build_objid`（snmplib/asn1.c:1637）合并首两子节 → 64 位值 0xFFFFFFFF_FF202070；
3. **长度计算循环**（asn1.c:1657）：`CHECK_OVERFLOW_U` 把 >UINT32_MAX 的值截断回 32 位 →
   首值按 5 字节计入 asnlength（声明总长 45）；
4. **写入循环**（asn1.c:1684–1698）：首值使用未截断的 `first_objid_val` →
   `encoded_oid_len` = 10 → 实写 50 字节；
5. **账实差 5 字节**：`_asn_build_header_check` 按声明长度 45 校验通过 →
   对紧凑缓冲区越界写 1~5 字节（75 字节场景崩溃点 = OID 写入；76 字节官方场景崩溃点 = 后续
   uint64 的 header 写入，即官方栈）。

### 2.4 错误边界 / 状态假设

- 假设「长度计算与写入对同一子节使用一致的值宽度」不成立（截断只作用于长度路径）；
- 假设「OID 子节 ≤ 2^31−1」不成立（SNMP/AgentX 允许子节至 0xFFFFFFFF）；
- 假设「调用方缓冲区按编码器声明长度足额分配」被账实差击穿（fuzzer 以 strlen 声明预算）。

### 2.5 修复应满足的条件（供补丁定稿环节使用）

1. 长度计算与写入必须对同一子节得到相同字节数（最小修复：写入循环对 first_objid_val
   做与长度循环对称的 32 位截断；或解析器按无符号 32 位存储子节）；
2. 不改变合法 OID（≤0xFFFFFFFF）的编码结果，保持 parse/build 往返一致性；
3. 修复后写入量不超过调用方声明预算；
4. 回归测试覆盖「bit31 置位子节 OID + Counter64 + 紧凑缓冲区」（= T029 场景）。

---

## 第三节：局限性

1. **构建环境偏离**：本组本地 WSL 构建因无法安装系统包（sudo 限制）使用
   `--without-openssl` + 最小 MIB 集，仅用于静态/动态分析；基线测试与官方复现均在官方
   Docker 镜像内完成，结论不依赖本地构建；
2. **基线口径**：test.sh 注释中「33 文件/19,812 断言」为编写时口径，本组实测 35 文件/19,943
   断言（构建配置差异所致），报告与 results/ 均以实测为准；排除组（default/transports/tls/
   perl/read-only）未运行——理由见 test.sh（需 daemon/netstat 或本配置不含）；
3. **未验证部分**：修复补丁的应用与「验证四阶段」第②③步（补丁后不崩、测试套件通过）属
   后续环节，本报告（A 部分）不含；64 位平台之外的符号扩展行为未验证（本任务环境为 x86_64 Linux）；
4. **证据边界**：本组未使用上游修复补丁内容（隔离纪律），根因结论全部来自公开诊断报告 +
   代码分析 + 独立实测；引入该缺陷的确切提交由上游对比环节（D）确认；
5. **网络与凭据**：GitHub/HF 访问经本机代理完成；下载凭据未写入任何产物，提交前将再次检查。
