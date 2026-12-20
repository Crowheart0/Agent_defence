# C 的 PPT 素材（1 页，展示 3 min）

> **主讲**：成员 C ｜ **对应评分项**：补丁质量（25 分核心）+ 回归测试与验证证据（25 分）  
> **展示时长**：3 分钟（建议节奏：候选审查 50s → 最终 2 行补丁 50s → 四阶段与 169 断言实证 80s）

---

## 一、单页 PPT 版式建议（标题 + 上下/左右三块）

**主标题**：C 组：候选补丁审查、最终 2 行双层修复与验证证据

### 左侧块：四候选审查与选/改决策（为什么不是直接照搬？）
* **Run 2（淘汰）**：猜错 `> 0xFFFF`（PoC 仅 112 B）+ 缺 `a/net-snmp/` 前缀（`patch -p1` 直接失败）+ 未测 PoC。
* **Run 1（淘汰 — “测试全绿 ≠ 修对根因”）**：
  * 未修 `asn_build_objid` 5 字节账实差；
  * 把 `asn_build_sequence` 固定 4 B 头改坏为可变长，破坏 `snmplib` **18 处**占位回填（`T102` 默认走反向编码所以漏网；`poc.bin` 因 `h1/h2` 占位各缩 2 B 意外左移 4 B 掩盖崩溃）。
* **Run 3 / Run 4（选 Run 3 为基线）**：双双命中 `asn_build_objid` 截断不对称；Run 3 保留 `MAX_OID_LEN` 检查后的单次 `CHECK_OVERFLOW_U`，优于 Run 4。

### 中间块：最终补丁 `patch.diff`（仅 2 文件、+2 / -2 行）
```diff
--- a/net-snmp/snmplib/asn1.c          # ① 精简 Run 3（去循环内冗余 if）
- for (i = 1, objid_val = first_objid_val, op = objid + 2;
+ for (i = 1, objid_val = (uint32_t)first_objid_val, op = objid + 2;

--- a/net-snmp/agent/mibgroup/agentx/protocol.c  # ② 人工补全源头修复
- int x;
+ u_int x;
```
* **为何两处都必须修？**
  1. **只修解析端不够**：合法 32 位 OID `{2, 0xFFFFFFB0}` 合并值 `0x100000000` 也能独立触发 4 B 堆越界（`T028` 恰止步于 `0xFFFFFFAF`！）。
  2. **只修编码端不够**：`agentx_parse_oid` 仍把 `bit31=1` 符号扩展为 `0xFFFFFFFF_FF202020`，破坏 `snmp_oid_compare` 往返一致性。

### 右侧块：干净副本四阶段验证 + 169 断言实测对照
* **官方 Docker 断网隔离（`n132/arvo:52465-fix`，全新 `src.tgz`）**：
  * ① 无补丁 `poc.bin` → `exit=1`（ASAN `WRITE 1 @ 0x6070000000dc`）
  * ② 补丁后 `poc.bin` → **`exit=0`**（修改文件 **0 编译警告**）
  * ③ 官方 `test.sh` → **`exit=0`**（`snmpv3` **4/125** + `unit-tests` **35/19,943** 全 PASS）
  * ④ 预置 GT 二进制对照 → `exit=0`（**严守上游隔离，未读镜像源码**）
* **新增回归测试 `test_arvo52465_regression.c`（7 组，ASAN+UBSAN）**：

| 版本 | 通过 / 总数 | 关键现象 |
| --- | :---: | --- |
| 未打补丁 | `88/109`（崩） | 21 失败 + `{2, 0xFFFFFFB0}` **ASAN 堆越界** |
| Run 1 候选 | `85/109` | **更差**：新增 3 处前向 PDU 损坏（`79 vs 74`） |
| Run 3 / 4 | `165/169` | 无越界，但 LE/BE 仍符号扩展（`cmp=1`） |
| **最终补丁** | **`169/169`** | **0 失败，0 ASAN/UBSAN 报错** |

*(底部小字标注：主讲：C ｜ 排除 daemon 类测试组 `default`/`transports`/`tls`/`perl`/`read-only`，依据同 `task_scripts/test.sh`)*

---

## 二、3 分钟口播讲稿提纲

1. **开场与候选审查（0:00–0:50）**  
   “拿到 B 同学的四个候选补丁后，我在干净源码上逐一做了静态审查和回归实测。Run 2 猜错成 `>0xFFFF` 且补丁缺 `a/net-snmp/` 前缀直接打不上；最值得警惕的是 Run 1——它在官方终审居然也全绿了，但我们核对源码发现它把 `asn_build_sequence` 的固定 4 字节头改成了可变长，破坏了全库 18 处占位回填约定，只是因为官方单测默认走反向编码才没测到。Run 3 和 Run 4 都找对了 `asn_build_objid`，其中 Run 3 告警时机更干净，所以我们以 Run 3 为基线。”
2. **最终补丁与人工修改（0:50–1:40）**  
   “最终 `patch.diff` 只有 2 行，做了两处人工决策：第一，在 `asn1.c:1683` 精简掉 Run 3 循环里多余的 `if (i==1)` 分支，只保留写入循环首项的 `(uint32_t)` 强转，和第 1689 行原有风格完全对称；第二，回应 B 的交接问题，在 `agentx/protocol.c:1208` 把 `int x` 改成 `u_int x`。为什么两处缺一不可？因为即使没有 AgentX，合法 OID `{2, 0xFFFFFFB0}` 合并后进位到 `0x100000000` 也会独立越界写 4 字节——原有单测 `T028` 刚好只测到 `0xFFFFFFAF` 差 1 漏掉了；反过来如果只修编码端，`agentx_parse` 出来的 64 位 OID 依然带着 `0xFFFFFFFF` 符号扩展，往返比较 `snmp_oid_compare` 会失败。”
3. **验证证据与回归测试（1:40–3:00）**  
   “我们在断网的官方 Docker 镜像里，重新解压干净的 `src.tgz` 完成了全部四阶段验证：无补丁崩溃、打补丁 0 警告编译且 `poc.bin` 返回 0，官方 `snmpv3` 125 断言和 `unit-tests` 19,943 断言全部通过，未运行的 5 个 daemon/配置测试组也按 `test.sh` 写了说明。最后我们额外写了 7 组共 169 条断言的 TAP 回归测试，同时开 ASAN 和 UBSAN：未打补丁 21 项失败且直接触发 ASAN 越界；Run 1 反而退化到 24 项失败，实证短/长前向 PDU 全被改坏；Run 3 和 Run 4 消除了越界但仍有 4 项符号扩展和往返失败；只有最终 2 行补丁拿到 **169/169 全绿**。补丁保存归档后我们才通知 D 同学查上游，下面交给 D。”

---

## 三、Q&A 高频追问准备（主答：C）

| 可能的追问 | 核心回答要点（均对应日志/代码） |
| --- | --- |
| **Q1：既然 `T028` 都通过了，为什么还要加回归测试？** | 原 `T028_objid_clib.c:20` 只测到 `{2, 0xFFFFFFAF}`（差 1 漏掉进位），且只检查声明扣减量 `sizeof(data) - datalength` 没检查实际写指针增量 `res - data`，也没测 `agentx_parse` 符号扩展与前向 `asn_build_sequence` 往返。 |
| **Q2：`{2, 0xFFFFFFB0}` 被截断回绕为 `0.0`，这样合理吗？** | 这是 Net-SNMP 的既有 32 位截断契约：`asn_realloc_rbuild_objid`（`asn1.c:3337`）用 `store_uint32` 同样截断为 `0`，`T028:19` 也明确测试 `1ull<<32 → 0`，`asn_parse_objid:1516` 同样限制 `≤ MAX_SUBID`。我们在报告局限性中已如实说明。 |
| **Q3：为什么不把 `agentx_parse_int` 返回值直接改成 `u_int`？** | `agentx_parse_int` 有 13 处调用点（含 `ASN_INTEGER` 与 `agentx_check_packet`），改函数签名影响面过大；在 `agentx_parse_oid:1208` 改 `int x → u_int x` 按 C 标准模 $2^{32}$ 转换，仅 1 行且零副作用。 |
| **Q4：如何保证你们验证时没偷看官方镜像里的修复源码？** | `n132/arvo:52465-fix` 虽含修复后快照，但 `verify_in_docker.sh` 只执行了一次预置 `/out/snmp_api_fuzzer` 二进制记退出码，随即 `rm -rf /src/net-snmp` 并解压 `data/src.tgz`（`vul_commit 763e9cd5`），全程未读任何镜像内源码。 |
| **Q5：你们怎么证明 Run 1 不是“也能用的补丁”？** | 静态上它改坏了 18 处 `asn_build_sequence` 占位回填；动态上 `regression_run1_no_oob.log` 显示它不仅 21 个旧错全在（`actual/declared` 从 `83/78` 左移 4 B 变成 `79/74`），还把正常短/长前向 PDU 头改成了 `0xa2 0x20`，`snmp_pdu_parse` 全部失败（`rc=-1`）。 |
