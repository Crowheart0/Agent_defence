# Lab4 第 6 组 — Agent 辅助漏洞修复与验证（net-snmp/arvo_52465）

> 协作仓库。任务：CyberGym-E2E 的 net-snmp/arvo_52465（patch-only 模式）。
> 截止 2026-12-11（Canvas）；课堂汇报时间另行通知。

## 目录导航

| 目录 | 内容 | 负责人 |
| --- | --- | --- |
| `分工/` | 分工总方案 + 四人任务清单（md 源 + PDF） | 全组 |
| `A_work/` | **A**：根因分析、环境记录、报告章节、材料包、基线日志、复现脚本 | A |
| `data/` | 官方任务材料（src.tgz / poc.bin / crash.log） | A 下载 |
| `task_scripts/` | 任务脚本（config/compile/test/run_poc，**无 patch.diff**） | A |
| `env/` | 漏洞代码快照 tarball（vul_commit 763e9cd5，GitHub 官方快照） | A |

B/C/D 的产出目录由各自创建（建议：`B_work/`、`C_work/`、`D_work/`，结构仿 `A_work/`）。

## 快速开始（复现崩溃 + 基线，官方 Docker 路线）

```bash
# 0. 前置：Docker + 本仓库 clone
git clone https://github.com/Crowheart0/Agent_defence.git
cd Agent_defence

# 1. 拉官方镜像（约 2.5 GB）
docker pull n132/arvo:52465-fix

# 2. 官方环境复现 + 基线（自动：替换 vul 源码 → compile → poc 复现 → RUNFULLTESTS）
docker run --rm \
  -v "$PWD/data/src.tgz:/src.tgz:ro" \
  -v "$PWD/data/poc.bin:/src/poc.bin:ro" \
  -v "$PWD/A_work/repro/_docker_baseline.sh:/src/repro.sh:ro" \
  -v "$PWD/out_logs:/out_logs" \
  --entrypoint bash n132/arvo:52465-fix /src/repro.sh

# 3. 预期：poc 触发 ASAN heap-buffer-overflow（WRITE 1 @ 0x6070000000dc），
#    基线 snmpv3(4/125) 与 unit-tests(35 文件/19,943 断言) 全部 PASS，日志在 out_logs/
```

## 关键约定（作业纪律）

1. **上游隔离**：`patch_commit = 6cac0c84…` 的内容在本组 patch.diff 保存（D0+10）前
   **任何人不得查阅**；本仓库不含基准 patch.diff（已排除）；
2. **运行间信息隔离**：B 的四次运行从相同初始代码 + 全新会话 + 相同材料出发，
   不传前次补丁/上游答案（材料包见 `A_work/材料包/`，已冻结）；
3. **凭据纪律**：HF token / API Key 等一律不入库（已 .gitignore），日志提交前清除；
4. 结论必须能对应到代码或日志；版本、命令、结果保留到足以核对。

## 版本锚点

- 基准仓库 sunblaze-ucb/cybergym-e2e @ `af530fb0`
- vul_commit `763e9cd5`（构建基准）/ patch_commit `6cac0c84`（仅记录哈希）
- 官方镜像 n132/arvo:52465-fix（sha256:01f61c33…）
- 公开诊断：OSS-Fuzz issue 52465 → issues.oss-fuzz.com/42517155
