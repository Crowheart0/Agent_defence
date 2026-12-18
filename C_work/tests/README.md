# 新增回归测试说明（`C_work/tests/`）

> **主责**：成员 C ｜ **任务**：`net-snmp/arvo_52465`（`vul_commit 763e9cd5`）  
> **说明**：本目录仅包含正常边界、错误处理与协议往返回归测试及验证脚本，**不含**任何自主生成的攻击性 PoC 或利用脚本。

---

## 一、文件清单

| 文件 | 说明 |
| --- | --- |
| `test_arvo52465_regression.c` | C 语言 TAP（Test Anything Protocol）回归测试程序，共 **7 个测试组、169 条断言**（`--no-oob` 模式 109 条断言），链接被测 `libnetsnmp.a` 与 `agent/mibgroup/agentx/protocol.c`，在 **ASAN + UBSAN** 下运行。 |
| `verify_in_docker.sh` | 官方镜像 `n132/arvo:52465-fix` 内的隔离验证脚本（推荐 `--network none`），按四阶段完成干净源码解压、补丁干跑与实打、官方编译、`poc.bin` 验证、`snmpv3` + `unit-tests` 测试、以及本回归测试在无补丁 / Run 1 / Run 3 / Run 4 / 最终补丁上的全量对照。支持 `--patched-only` 参数仅运行干净补丁版。 |

---

## 二、7 组回归测试设计、预期与实测对比

| 测试组 | 覆盖场景与边界 | 断言数（full / `--no-oob`） | 预期行为 | 未打补丁（`763e9cd5`） | Run 1 候选 | Run 3 / Run 4 候选 | 最终补丁（`patch.diff`） |
| --- | --- | :---: | --- | :---: | :---: | :---: | :---: |
| **Group 1** | 正常 OID 边界：`{}`（len=0）、`{0}`、`{1}`、`{2}`、标准 `sysDescr`（9 子节） | 50 / 35 | `actual == declared`、正反向编码逐字节一致、精确堆分配不越界、短 1 字节返回 `NULL`、解析往返一致 | 通过 35/35 | 通过 35/35 | 通过 50/50 | **通过 50/50** |
| **Group 2** | 合法 32 位 `bit31=1` 子节：`{2, 0x80000000}`、多子节含 `0xFF202020/0x80000001/0xFFFFFFFF`、无进位上界 `{2, 0xFFFFFFAF}`（合并值 `0xFFFFFFFF`） | 30 / 21 | 同上（无截断、无越界、往返一致） | 通过 21/21 | 通过 21/21 | 通过 30/30 | **通过 30/30** |
| **Group 3** | **独立进位溢出边界**（不依赖 AgentX）：`{2, 0xFFFFFFB0}`（合并 `0x100000000`，恰比 `T028` 高 1）与 `{2, 0xFFFFFFFF}`（合并 `0x10000004F`） | 20 / 10 | 按既有 32 位契约截断为 `0` / `79`（各 3 B），`actual == declared == 3`，与 `asn_realloc_rbuild_objid` 一致，精确 `malloc(3)` 零越界 | **通过 4/10，失败 6**；full 模式 **ASAN 堆越界写崩溃**（`asn1.c:1692`） | **通过 4/10，失败 6**（仍 `actual=7, declared=3`） | 通过 20/20 | **通过 20/20** |
| **Group 4** | 直接传入 64 位未归一化/符号扩展 `oid`：`{2, 0xFFFFFFFF80000000}`、`{2, 0xFFFFFFFFFF202020, ...}`、`{2, 0x100000001}`、`{1, 3, 1ULL<<32}` | 40 / 22 | `CHECK_OVERFLOW_U` 与写入循环对称截断为低 32 位，`actual == declared`，精确堆分配零越界，往返恢复低 32 位 | **通过 13/22，失败 9**（+4~5 B 越界） | **通过 13/22，失败 9** | 通过 40/40 | **通过 40/40** |
| **Group 5** | 错误处理边界：首子节 `{3,0}`、次子节 `{0,41}`/`{1,41}`、超长 `MAX_OID_LEN+1`、0 字节与 1 字节缓冲 | 6 / 6 | 全部安全返回 `NULL`，不越界写 | 通过 6/6 | 通过 6/6 | 通过 6/6 | **通过 6/6** |
| **Group 6** | **AgentX 端到端**（RFC 2741 合法 `INDEX_ALLOCATE` 报文，同时测小端 LE 与大端 BE）：含 `0xFF202020`/`0x80000000`/`0xFFFFFFFF` 的 10 子节 OID + `Counter64` → `agentx_parse` → `snmp_pdu_build` → `snmp_pdu_parse` | 18 / 10 | 64 位 `oid` 严格零扩展（无符号扩展）；`actual == declared == 78`；精确 `malloc(78)` 成功、`malloc(77)` 返回 `NULL`；`snmp_oid_compare == 0`；`Counter64` 保真 | **通过 4/10，失败 6**（符号扩展 + `83 vs 78` + 解码 `rc=-1`） | **通过 4/10，失败 6**（符号扩展 + **`79 vs 74`** 左移 4 B + `rc=-1`） | **通过 14/18，失败 4**（无越界，但 LE/BE 均符号扩展且 `snmp_oid_compare=1`） | **通过 18/18** |
| **Group 7** | **前向 `asn_build_sequence` 4 字节头不变式**：短 PDU（VarBind `< 128 B`）与长 PDU（`>= 180 B` 载荷）前向编码并往返解码 | 5 / 5 | 保留 `0xa2 0x82` 固定 4 字节长形式头；短/长 PDU 均能被 `snmp_pdu_parse` 完整还原（`rc=0`） | 通过 5/5 | **通过 2/5，失败 3**（`0xa2 0x20` 破坏占位，短/长 PDU 均 `rc=-1`） | 通过 5/5 | **通过 5/5** |
| **合计** | — | **169 / 109** | **169/169 PASS，exit=0，零 ASAN/UBSAN 报错** | **通过 88/109，失败 21 + ASAN 崩** | **通过 85/109，失败 24** | **通过 165/169，失败 4** | **通过 169/169，失败 0** |

---

## 三、覆盖范围与局限性

* **已覆盖**：`asn_build_objid` 全部长度分支（0、1、2、多子节、非法参数）、`bit31=1` 与 `first_objid_val > UINT32_MAX` 进位边界、64 位直接未归一化调用、正反向编码一致性（`asn_build_objid` vs `asn_realloc_rbuild_objid`）、精确堆边界与短缓冲错误处理、AgentX LE/BE 双字节序解析与 `snmp_pdu_build ↔ snmp_pdu_parse` 完整往返、以及前向 `asn_build_sequence` 4 字节头兼容性；运行期同时启用 **AddressSanitizer** 与 **UndefinedBehaviorSanitizer**。
* **未覆盖**：32 位平台（`sizeof(oid) == 4`）与大端宿主 CPU 的实机执行（本容器为 `x86_64` 64 位小端 Linux）；AgentX `range_bound`（`protocol.c:1578`）与其他 `agentx_parse_int` 调用点（刻意未纳入本次最小补丁范围）；依赖运行 `snmpd` daemon 的集成测试组（`default`/`transports`/`tls`）。

---

## 四、复现运行命令

在仓库根目录执行（前提：已拉取官方镜像 `docker pull n132/arvo:52465-fix`）：

### 4.1 仅验证干净源码 + 最终补丁（推荐，约 1.5–2 分钟）

```bash
docker run --rm --network none \
  -v "$PWD/data/src.tgz:/src.tgz:ro" \
  -v "$PWD/data/poc.bin:/src/poc.bin:ro" \
  -v "$PWD/task_scripts:/task_scripts:ro" \
  -v "$PWD/C_work:/c_work:ro" \
  -v "$PWD/out_logs:/out_logs" \
  --entrypoint bash \
  n132/arvo:52465-fix /c_work/tests/verify_in_docker.sh --patched-only
```

### 4.2 完整四阶段 + Run 1/3/4 对照全跑（约 3–4 分钟）

```bash
docker run --rm --network none \
  -v "$PWD/data/src.tgz:/src.tgz:ro" \
  -v "$PWD/data/poc.bin:/src/poc.bin:ro" \
  -v "$PWD/env/net-snmp_vul_763e9cd5.tar.gz:/env_tarball.tar.gz:ro" \
  -v "$PWD/task_scripts:/task_scripts:ro" \
  -v "$PWD/B_work/agent_logs:/b_logs:ro" \
  -v "$PWD/C_work:/c_work:ro" \
  -v "$PWD/out_logs:/out_logs" \
  --entrypoint bash \
  n132/arvo:52465-fix /c_work/tests/verify_in_docker.sh
```

> **Windows PowerShell**：将 `$PWD` 替换为 `${PWD}` 即可（Docker Desktop 支持正斜杠或 PowerShell 路径）。

### 4.3 在已编译的容器内单独编译并运行回归测试

```bash
EXT_LIBS="$(/src/net-snmp/net-snmp-config --external-libs)"
clang -g -O1 -fsanitize=address,undefined -fno-omit-frame-pointer -Wall -Wextra \
  -I/src/net-snmp/include -I/src/net-snmp/agent/mibgroup -I/src/net-snmp/agent/mibgroup/agentx \
  -c /c_work/tests/test_arvo52465_regression.c -o /tmp/reg_test.o
clang -g -O1 -fsanitize=address,undefined -fno-omit-frame-pointer \
  -I/src/net-snmp/include -I/src/net-snmp/agent/mibgroup -I/src/net-snmp/agent/mibgroup/agentx \
  -c /src/net-snmp/agent/mibgroup/agentx/protocol.c -o /tmp/reg_protocol.o
clang -g -O1 -fsanitize=address,undefined \
  /tmp/reg_test.o /tmp/reg_protocol.o /src/net-snmp/snmplib/.libs/libnetsnmp.a \
  $EXT_LIBS -lm -ldl -lpthread -o /tmp/test_arvo52465_regression

# 完整模式（含精确堆分配 ASAN 检测）
/tmp/test_arvo52465_regression

# 或仅在未打补丁版本上查看全部失败断言而不因首个 ASAN 崩溃中止
/tmp/test_arvo52465_regression --no-oob
```
