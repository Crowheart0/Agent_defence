# A 的 PPT 素材（1 页，D0+10 前交 D；2026-11-28 预置）

> 展示 3 min：任务与评分、环境准备、根因分析（文件:行 + 诊断证据）。

## 页面结构建议（一页三栏/三块）

**① 任务与口径（30 秒）**
- 案例 net-snmp/arvo_52465，patch-only，目标 snmp_api_fuzzer
- 评分四主线 25/15/25+25/10（本页对应「环境记录与根因分析」25 分）
- 双环境：官方镜像 n132/arvo:52465-fix + WSL2 本地 ASAN 复现

**② 环境与基线（30 秒）**
- 版本锚点：仓库 af530fb0 / vul_commit 763e9cd5（patch_commit 仅记录哈希）
- 基线（官方环境，漏洞版构建）：snmpv3 ✓ + unit-tests 35 文件/19,943 断言 ✓
- 三类记录：环境错误 0 / 原有测试失败 0 / 目标缺陷 = poc.bin 崩溃

**③ 根因（2 分钟，核心）**
- 崩溃签名：WRITE 1 @ 0x6070000000dc（与官方 crash.log 逐项一致）
- 根因链（配图/代码行号）：
  1. agentx_parse_oid：`int x` → 64 位 oid → **符号扩展**（protocol.c）
  2. asn_build_objid 合并 → 0xFFFFFFFF_FF202070（asn1.c:1637）
  3. 长度循环 CHECK_OVERFLOW_U 截断 → 计 5 字节（asn1.c:1657）
  4. 写入循环用未截断副本 → 写 10 字节（asn1.c:1692 崩溃点）
  5. 账实差 5 字节 → 越界写
- 证据三件：官方 crash.log / 本组 ASAN 复现 / 插桩输出（first=0xFFFFFFFF_FF202070, enc=10）
- 修复条件一句话：长度与写入必须同宽度截断

## 配图建议（可用材料）

- 官方 crash.log 崩溃栈截图；
- 本组缓冲区 dump（OID 声明 0x2d=45 vs 实写 50，uint64 header 后移 5 字节）；
- 根因链流程图（5 环节箭头图，可直接让 D 按此排版）。

## 预演自查问题（预演前过一遍）

- [ ] 为什么符号扩展发生在解析器而不是编码器？
- [ ] CHECK_OVERFLOW_U 为什么只救长度路径？
- [ ] 官方栈顶是 uint64，为什么结论落在 asn_build_objid？（预算超报 → 后续字段越界）
- [ ] 修复后如何验证？（T029 场景回归测试 + parse/build 往返）
