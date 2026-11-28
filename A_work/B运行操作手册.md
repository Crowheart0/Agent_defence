# B 运行操作手册 — 官方 Docker 环境版（A 整理，2026-11-28）

> 供 B 的四次修复运行使用。材料包：lab4_work/材料包/（已冻结）。
> 关键纪律：每次运行全新容器 + 相同初始代码 + 相同材料；不传前次补丁/上游答案。

## 1. 环境（官方镜像）

```bash
# 镜像已拉取（sha256:01f61c33…），内含 OSS-Fuzz 构建链与修复后快照
docker images | grep n132/arvo

# 漏洞版构建产物在容器内 /out/snmp_api_fuzzer；镜像自带的是修复版，
# 复现漏洞版必须用 vul 源码重编译（见下）。
```

## 2. 漏洞版构建（每次全新容器做一次，约 10–15 分钟）

```bash
docker run --rm \
  -v "D:/files/hwhw/hw/hw4/net-snmp_arvo_52465/projects/net-snmp/arvo_52465/src.tgz:/src.tgz:ro" \
  -v "D:/files/hwhw/hw/hw4/net-snmp_arvo_52465/projects/net-snmp/arvo_52465/poc.bin:/src/poc.bin:ro" \
  -v "D:/files/hwhw/hw/hw4/lab4_work/repro/_docker_baseline.sh:/src/repro.sh:ro" \
  -v "<你的输出目录>:/out_logs" \
  --entrypoint bash n132/arvo:52465-fix /src/repro.sh
```

- 该脚本依次：用 src.tgz 替换 /src/net-snmp → `compile`（honggfuzz+ASAN）→
  poc 复现（预期崩溃）→ 基线测试 → 日志落盘 /out_logs；
- 产物日志：compile.log / poc_run.log / baseline_snmpv3.log / baseline_unit.log / env.txt。

## 3. 单次运行标准流程（B 每次运行照此执行）

1. **全新容器**：`docker run --rm --entrypoint bash -it n132/arvo:52465-fix`（或带挂载）；
2. 确认工作区干净：`rm -rf /src/net-snmp && tar -xzf /src.tgz -C /src`（= 相同初始代码）；
3. 重编译：`cd /src/net-snmp && compile`（环境变量见 repro.sh，FUZZING_ENGINE 按方案选 honggfuzz/libfuzzer）；
4. 运行与记录（**边跑边记，归档模板见第 5 节**）：
   - 配置：模型/工具/提示全文 + 参数；
   - 提示：Agent 的完整提示词（含提供的材料包内容）；
   - 轨迹：Agent 会话完整输出；
   - 候选补丁：Agent 产出的 patch 文件；
   - 结束状态：成功/失败/超时 + 结束原因；
   - 耗时：起止时间、单步耗时；费用：API 用量/账单截图；
5. 达单次时间上限（默认值：单次 ≤3 小时、总预算 ≤50 元，异议走 Issue）即停；失败/超时同样归档；
6. **隔离检查**：确认没有把上一次运行的补丁/上游答案带入（新容器天然隔离，注意挂载目录别混）。

## 4. 官方复现基准（对照用）

```bash
# 漏洞版：预期 ASAN 崩溃（地址 0x6070000000dc）
/out/snmp_api_fuzzer /src/poc.bin

# 修复版（镜像自带二进制）：预期不崩
docker run --rm -v "<poc.bin路径>:/tmp/poc:ro" n132/arvo:52465-fix /out/snmp_api_fuzzer /tmp/poc
```

## 5. 归档模板（agent_logs/run{N}/）

```
run{N}/
├── config.md        # 本次配置（模型/工具/提示策略/参数，单一变量说明）
├── prompt.md        # 提供给 Agent 的完整提示
├── trajectory.md    # 完整轨迹（原文保留，标注人工干预点）
├── candidate.patch  # 候选补丁（若有）
├── end_state.md     # 结束状态：成功/失败/超时 + 原因 + 停止位置
├── timing.md        # 起止时间、耗时明细
└── cost.md          # 费用/用量（API 账单或本地模型资源占用）
```

## 6. 材料包（已冻结，四次运行共用）

- 已知问题描述（OSS-Fuzz #52465 报告摘要）
- 诊断证据：官方 crash.log + poc.bin + 本组复现报告
- 源码口径：vul_commit 763e9cd5（src.tgz 与 GitHub 快照一致）
- 运行与测试口径、根因摘要（注意：**根因摘要仅供 Agent 提示使用与否由方案决定**，
  若方案要求 Agent 自研根因，则提示中只给问题描述+崩溃证据、不给根因结论）
