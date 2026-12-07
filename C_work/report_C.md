# C 的报告章节定稿（最终补丁与人工修改 + 回归测试与验证证据）

> **交付对象**：D（`report.pdf` 统稿整合，对应「最终补丁与人工修改」「回归测试与验证证据」两节）。  
> **数据来源**：`C_work/候选补丁审查清单.md`、`C_work/patch.diff`、`C_work/tests/`、`C_work/results/`。  
> **上游隔离声明**：本章节全部审查、补丁定稿与验证均在**未查阅上游修复提交 `6cac0c84…`** 的前提下独立完成；若后续 D 完成上游对比后需要二次修改，所有追加改动将单独列节说明并重新在干净副本验证。

---

## 第一节：最终补丁与人工修改

### 1.1 四次候选补丁审查结论

收到 B 交付的四次独立运行产物（`B_work/agent_logs/run1~run4/candidate.patch`）后，成员 C 对照 `data/src.tgz`（`vul_commit 763e9cd5`）原始源码与 `A_work/根因分析.md`，从**根因对应性、修改最小性、功能与协议兼容性、是否删除测试/绕过检查、补丁格式**五个维度完成静态审查，并通过自编回归测试实测佐证（详见 `C_work/候选补丁审查清单.md`）：

| 候选 | 模型 | 改动规模 | 干跑 `-p1` | B 终审（S3/S4） | 新增回归实测 | 审查结论与核心理由 |
| --- | --- | :---: | :---: | :---: | :---: | --- |
| **Run 1** | `gemini-3.5-flash-lite` | 77 行（+32/-13，3 函数） | PASS | PASS / 补测 PASS | `85/109`（失败 24） | **淘汰**：未修 `asn_build_objid` 5 字节账实差；将 `asn_build_sequence` 固定 4 字节头改为可变长 `asn_build_header`，破坏 `snmplib/*.c` 中 18 处占位回填约定（如 `snmp.c:231/319`、`snmp_api.c:3246/3367/3428/3435`），实测损坏短/长前向 SNMP 报文。 |
| **Run 2** | `gemini-3.5-flash-lite` | 25 行（+8/-1，1 函数） | **FAIL** | ERROR / SKIP | 无法应用 | **淘汰**：臆断 `asn_build_length` 未拦截 `> 0xFFFF`（与 112 B PoC 无关，`MAX_OID_LEN=128` 时 OID 最大仅 635 B）；缺 `a/net-snmp/` 前缀导致 `patch -p1` 与 `git apply` 均失败；未测 PoC 即宣称修复。 |
| **Run 3** | `gemini-3.8-flash` | 21 行（+3/-1，1 函数） | PASS | **PASS / PASS** | `165/169`（失败 4） | **选定为基线**：命中编码端 `asn_build_objid` 截断不对称根因，保留 `MAX_OID_LEN` 检查后的单次 `CHECK_OVERFLOW_U`，含标准 `diff --git` 头；仅存在 1 处循环内冗余分支且未修解析端符号扩展。 |
| **Run 4** | `gemini-3.8-flash` | 19 行（+3/-0，1 函数） | PASS | **PASS / PASS** | `165/169`（失败 4） | **备选参考**：同样命中编码端根因，但将 `CHECK_OVERFLOW_U` 提前至 `MAX_OID_LEN` 校验前、对 `i==1` 重复执行宏判断、且写入循环 `for` 头初始化被 `else` 覆写为死赋值。 |

> **关键发现（为何 Run 1 能绕过 S3/S4 终审）**：Net-SNMP 现有单测 `T102pdu_build_clib.c` 默认启用反向编码（`NETSNMP_DS_LIB_REVERSE_ENCODE=1`），走 `asn_realloc_rbuild_sequence` 未覆盖前向 `asn_build_sequence`；而运行 `poc.bin` 时，Run 1 将 `snmp_pdu_build` 中 `h1`（`snmp_api.c:3246`）与 `h2`（`snmp_api.c:3367`）两处 4 字节占位均缩为 2 字节，意外将后续写入位置左移 4 字节（在我们的回归日志 `regression_run1_no_oob.log` 中实测体现为 `actual/declared` 从 `83/78` 变为 `79/74`），再叠加 `asn_build_header` 提前拒写，掩盖了崩溃却破坏了正常协议编码。

### 1.2 深度源码核查发现与双层修复必要性

在对照源码核验 Run 3/Run 4 时，我们额外确认了两项重要事实：

1. **仅修解析端不足以消除漏洞**：即使不经过 AgentX、输入完全合法的 32 位无符号 OID `{2, 0xFFFFFFB0}`（`≤ MAX_SUBID = 0xFFFFFFFF`），64 位平台在 `asn_build_objid`（`snmplib/asn1.c:1646`）合并首两子节得到 `2×40 + 0xFFFFFFB0 = 0x100000000UL > UINT32_MAX`。未打补丁时长度循环截断为 `0`（计 1 字节），写入循环却写入 `0x100000000UL`（实写 5 字节），产生 **4 字节堆越界写**。现有单元测试 `testing/fulltests/unit-tests/T028_objid_clib.c:19–21` 明确约定了 32 位截断语义（`{1, 3, 1ull<<32}` 编码为 `{6, 2, 0x2b, 0}`），但其首两子节边界用例只测到 `{2, (1ull<<32)-81}`（`0xFFFFFFAF`，合并值 `0xFFFFFFFF`），差 1 错过进位点，且第 35 行仅核对声明扣减量 `sizeof(data) - datalength` 而未核对实际写指针增量 `res - data`。
2. **仅修编码端会遗留解析数据损坏**：按 RFC 2741 §5.1，AgentX OID 子节为 4 字节无符号 32 位整数。`agent/mibgroup/agentx/protocol.c:1208` 将临时变量声明为有符号 `int x;`，在 64 位平台（`typedef unsigned long oid`）执行 `*oid_ptr++ = x;` 时把 `bit31 = 1` 子节符号扩展（如 `0xFF202020 → 0xFFFFFFFF_FF202020UL`）。仅采用 Run 3/4 时虽不再越界，但 `agentx_parse → snmp_pdu_build → snmp_pdu_parse` 往返后的 `snmp_oid_compare` 返回 `1`（不相等，见 `regression_run3_full.log` 第 158、164、170、176 行）。

### 1.3 人工修改内容、理由与最终 `patch.diff`

以 **Run 3** 为基线，最终小组补丁 `C_work/patch.diff`（`sha256: 8f0732bf…`）仅修改 **2 个文件、+2 / -2 行**，无任何删除测试、跳过检查或禁用功能行为：

1. **精简 `snmplib/asn1.c:1683`（`asn_build_objid`）**：删除 Run 3 在长度计算循环新增的 `if (i == 1) first_objid_val = objid_val;`，保留写入循环首项 `objid_val = (uint32_t)first_objid_val`。
   * **理由**：`CHECK_OVERFLOW_U`（`asn1.c:224–229`）执行 `x &= 0xffffffff`，对任意 `u_long x`，`(uint32_t)(x & 0xffffffff)` 与 `(uint32_t)x` 按位完全等价。精简后消除了每次循环迭代的多余分支，与同循环第 1689 行已有写法 `objid_val = (uint32_t)(*op++); /* already logged warning above */` 完全对称，并保持与反向编码 `asn_realloc_rbuild_objid`（`asn1.c:3337` `store_uint32`）逐字节一致。
2. **新增 `agent/mibgroup/agentx/protocol.c:1208`（`agentx_parse_oid`）**：将 `int x;` 改为 `u_int x;`。
   * **理由**：遵循 `protocol.c` 全文使用 `u_int` 的既有代码风格（如第 1033、1131–1133 行）。将 `agentx_parse_int` 返回值按 C 标准模 $2^{32}$ 转为无符号 32 位后零扩展存入 `oid`，从源头消除 64 位符号扩展，对 `< 0x80000000` 合法子节零行为变化，并恢复 `agentx_parse → snmp_pdu_build → snmp_pdu_parse` 往返一致性。

```diff
diff --git a/net-snmp/agent/mibgroup/agentx/protocol.c b/net-snmp/agent/mibgroup/agentx/protocol.c
index a30f2f2..f30c7e8 100644
--- a/net-snmp/agent/mibgroup/agentx/protocol.c
+++ b/net-snmp/agent/mibgroup/agentx/protocol.c
@@ -1205,7 +1205,7 @@ agentx_parse_oid(const u_char *data, size_t *length, int *inc,
     }
 
     for (i = 0; i < n_subid; i++) {
-	int x;
+	u_int x;
 
 	x = agentx_parse_int(buf_ptr, network_byte_order);
         *oid_ptr++ = x;
diff --git a/net-snmp/snmplib/asn1.c b/net-snmp/snmplib/asn1.c
index d575476..cf9cf87 100644
--- a/net-snmp/snmplib/asn1.c
+++ b/net-snmp/snmplib/asn1.c
@@ -1680,7 +1680,7 @@ asn_build_objid(u_char * data,
     if (objidlength <= 1) {
         *data++ = 0;
     } else {
-        for (i = 1, objid_val = first_objid_val, op = objid + 2;
+        for (i = 1, objid_val = (uint32_t)first_objid_val, op = objid + 2;
              i < (int) objidlength; i++) {
             unsigned int encoded_len;
             int j;
```

### 1.4 正确性不变式与刻意控制范围

* **长度不变式证明**：`objidlength == 0` 时声明与实写均为 1 字节（`0x00`）；`objidlength == 1` 时 `op[0]*40 ∈ {0, 40, 80}` 声明与实写均为 1 字节；`2 ≤ objidlength ≤ MAX_OID_LEN` 时，长度循环对 `i=1` 计算 `encoded_oid_len(first_objid_val & 0xffffffff)`、对 `i≥2` 计算 `encoded_oid_len(objid[i] & 0xffffffff)`，写入循环经本次修复后对 `i=1` 编码 `(uint32_t)first_objid_val`、对 `i≥2` 编码 `(uint32_t)objid[i]`。在 `_asn_build_header_check`（`asn1.c:419`）确保 `*datalength >= asnlength` 后，必然满足 `data_end - initdatap == initial_datalength - final_datalength`，杜绝堆越界写。
* **刻意未改项（控制变更半径）**：`protocol.c:1030` `agentx_parse_int` 返回类型为 `static int` 且有 13 处调用点（含 `ASN_INTEGER` 与 `agentx_check_packet`），`protocol.c:1578` `range_bound` 亦声明为 `int`；为避免扩大变更面，未一并改动（且 `range_bound` 若经 `asn_build_objid` 编码已被本补丁第一处防住），仅记入局限与后续加固建议。
* **B 轨迹审查交叉核验**：成员 C 已逐条复核 `B_work/report_B.md` 中的 3 个轨迹审查片段，全部与源码和日志吻合（并补齐了 Run 1 破坏 18 处调用点及左移 4 字节的实测证据）。

---

## 第二节：回归测试与验证证据

### 2.1 干净副本四阶段验证（官方 Docker 断网隔离）

全部验证在官方镜像 `n132/arvo:52465-fix`（`sha256:01f61c33d302…`、`--network none`、Ubuntu 20.04.6 + `clang 15.0.0` + `honggfuzz` + ASAN）内执行。**最终补丁验证在全新独立容器与全新解压的 `data/src.tgz`（`vul_commit 763e9cd5`）干净副本上完成**（`C_work/tests/verify_in_docker.sh --patched-only`）：

| 验证阶段 | 执行对象与命令 | 退出码 | 实测结果 | 证据日志（`C_work/results/`） |
| --- | --- | :---: | --- | --- |
| **干跑核验** | `patch --dry-run -p1`（`/src`）与 `-p2`（`/src/net-snmp`、GitHub 快照） | `0` | 均无冲突干净应用（同时复现 Run 2 `-p1` 失败 `exit=1`） | `patch_apply_check.log` |
| **① 无补丁 PoC** | 干净 `vul_commit 763e9cd5` 重编译 + `/out/snmp_api_fuzzer /src/poc.bin` | `1` | 稳定复现 ASAN `heap-buffer-overflow WRITE 1 @ 0x6070000000dc`（`asn_build_header:1229 ← asn_build_unsigned_int64:2181`） | `stage1_unpatched_poc.log` |
| **② 补丁后 PoC** | 干净副本 + `patch.diff` + `compile`（修改文件 **0 警告**）+ `poc.bin` | **`0`** | **无崩溃、无 ASAN 报错** | `stage2_patch_apply.log`、`stage2_compile_patched_summary.log`、`stage2_patched_poc.log` |
| **③ 项目测试** | `RUNFULLTESTS -g snmpv3` & `-g unit-tests` & `task_scripts/test.sh` | **`0`** | `snmpv3` **4/4（125 断言）PASS**；`unit-tests` **35/35（19,943 断言）PASS**；`test.sh` **PASS** | `stage3_patched_snmpv3.log`、`stage3_patched_unit.log`、`stage3_test_sh.log` |
| **④ GT 对照** | 镜像预置修复二进制 + `/src/poc.bin`（**未读取镜像内源码**） | **`0`** | 无崩溃，与本组最终补丁一致 | `stage4_prebuilt_gt_poc.log` |

### 2.2 官方项目测试分类汇总（通过 / 失败 / 未运行）

| 分类 | 测试组 | 规模 | 选择 / 排除依据 |
| --- | --- | :---: | --- |
| **通过（PASS）** | `snmpv3` | 4 文件 / 125 断言 | 沿用官方 `task_scripts/test.sh` 全量可运行子集，覆盖密码学与安全 API |
| **通过（PASS）** | `unit-tests` | 35 文件 / 19,943 断言 | 覆盖 ASN.1 编解码（`T008`）、OID 编解码（`T028`）、PDU 构建/解析（`T101–T103`）、AgentX 解析（`T104`、`T106`）等全部库级 C 单测 |
| **失败（FAIL）** | — | **0** | 与 A 的基线日志（`A_work/results/基线/`）逐项持平，无新增回归 |
| **未运行（NOT RUN）** | `default`、`transports`、`tls`、`perl`、`read-only` | — | `default`/`transports`/`tls` 需启动 `snmpd` daemon（容器无 `netstat`/daemon 环境）；`perl` 当前构建未包含；`read-only` 仅适用于 `NETSNMP_NO_WRITE_SUPPORT` 构建（详见 `C_work/results/README.md`） |

### 2.3 新增回归测试设计与前后实测对照（`C_work/tests/test_arvo52465_regression.c`）

鉴于 Net-SNMP 原有 19,943 条断言未能拦住本缺陷或 Run 1 的破坏性修改，成员 C 新增 1 个 TAP 格式 C 回归测试套件（**7 个测试组、169 条断言**，同时开启 **ASAN + UBSAN**，编译 `-Wall -Wextra` 零警告），覆盖正常边界、进位溢出边界、直接 64 位未归一化输入、错误处理、AgentX LE/BE 端到端往返及前向序列头占位不变式：

| 测试组 | 核心测试场景 | 预期行为 | 未打补丁（`--no-oob` / full） | Run 1（`--no-oob`） | Run 3 & Run 4（full） | 最终补丁（full） |
| --- | --- | --- | :---: | :---: | :---: | :---: |
| **G1 正常边界** | `len=0/1`、`{0}/{1}/{2}`、标准 `sysDescr` | 账实一致、正反向一致、往返一致 | 通过 35/35 | 通过 35/35 | 通过 50/50 | **通过 50/50** |
| **G2 `bit31=1` 合法 OID** | `{2, 0x80000000}`、多子节、`{2, 0xFFFFFFAF}` | 无截断、精确堆不越界、往返一致 | 通过 21/21 | 通过 21/21 | 通过 30/30 | **通过 30/30** |
| **G3 进位溢出边界** | `{2, 0xFFFFFFB0}`（`0x100000000`）、`{2, 0xFFFFFFFF}` | 按既有 32 位契约截断为 `0`/`79`（3 B），`actual==declared==3` | **通过 4/10，失败 6**；full **ASAN 崩** (`asn1.c:1692`) | **通过 4/10，失败 6**（`7 vs 3`） | 通过 20/20 | **通过 20/20** |
| **G4 直接 64 位输入** | `0xFFFFFFFF80000000`、`0xFFFFFFFFFF202020`、`1ULL<<32` | 对称低 32 位截断、精确堆零越界 | **通过 13/22，失败 9**（+4~5 B） | **通过 13/22，失败 9** | 通过 40/40 | **通过 40/40** |
| **G5 错误处理** | `{3,0}`、`{0,41}`、`{1,41}`、`MAX_OID_LEN+1`、0/1 B 缓冲 | 安全返回 `NULL`，不越界写 | 通过 6/6 | 通过 6/6 | 通过 6/6 | **通过 6/6** |
| **G6 AgentX 端到端** | RFC 2741 合法报文（LE & BE），10 子节含 `bit31=1` + `Counter64` | 零扩展、`78==78`、精确 `malloc(78)` 成功 / `77` 拒写、`snmp_oid_compare==0` | **通过 4/10，失败 6**（符号扩展 + `83 vs 78` + 解码 `-1`） | **通过 4/10，失败 6**（符号扩展 + `79 vs 74` + `-1`） | **通过 14/18，失败 4**（LE/BE 仍符号扩展、`cmp=1`） | **通过 18/18** |
| **G7 前向序列头** | 短 PDU（`<128 B`）与长 PDU（`≥180 B`）`snmp_pdu_build/parse` | 保留 `0xa2 0x82` 4 字节头，短/长 PDU 均 `rc=0` | 通过 5/5 | **通过 2/5，失败 3**（`0xa2 0x20`，短/长均 `-1`） | 通过 5/5 | **通过 5/5** |
| **总计** | — | **169/169 PASS，exit=0** | **通过 88/109，失败 21 + ASAN 崩** | **通过 85/109，失败 24** | **通过 165/169，失败 4** | **通过 169/169，失败 0** |

### 2.4 验证局限性与未覆盖风险

1. 依赖 `snmpd` daemon 的集成测试组（`default`/`transports`/`tls`）因容器环境限制未运行，但改动仅限于库级 OID 编码与 AgentX OID 解析函数，核心路径已由 39 组官方单测与 169 条新增回归断言直接覆盖；
2. 本次仅在 `x86_64`（LP64 小端，`sizeof(oid)=8`）实测，未在 32 位或大端宿主 CPU 上实机编译；但 `agentx_parse` 的大端线格式已由 G6 BE 用例实测覆盖；
3. 对 `2.X`（`X ∈ [0xFFFFFFB0, 0xFFFFFFFF]`）按 `uint32_t` 截断回绕（G3 断言与 `asn_realloc_rbuild_objid` 一致输出 `{0,0}`/`{1,39}`）是严格遵循 Net-SNMP 既有 `CHECK_OVERFLOW_U`（`asn1.c:1661`）、反向编码 `store_uint32`（`asn1.c:3337`）与 `T028_objid_clib.c:19`（`1ull<<32 → 0`）契约的选择，重点验证内存安全与正反向编码一致。若要彻底杜绝此类边界 OID 的静默语义改写，另一条更严格的备选路线是同时修改前向与反向编码器拒绝 `op[0]==2 && op[1] > UINT32_MAX - 80`，因涉及改变既有 API 契约且超出最小修复范围，留待与上游修复对比时重点核查。
