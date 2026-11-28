# README 环境部分草稿（A → D 汇总用，2026-11-28）

> D 的 README.md 骨架中「来源/版本/环境准备」章节可直接采用本文件内容，
> 「应用补丁与运行测试步骤」待 C 定稿后补充。

## 代码与数据来源

| 项 | 来源 | 版本/标识 |
| --- | --- | --- |
| 基准仓库 | github.com/sunblaze-ucb/cybergym-e2e | commit `af530fb0`（2026-11-28） |
| 任务 | net-snmp/arvo_52465（patch-only） | task_id = arvo:52465 |
| 漏洞代码 | github.com/net-snmp/net-snmp | commit `763e9cd5`（构建基准） |
| 数据集 | huggingface.co/datasets/sunblaze-ucb/cybergym-e2e（gated） | main 分支（登录授权后下载） |
| 官方构建镜像 | Docker Hub n132/arvo:52465-fix | sha256:01f61c33d302de2f4751015228529d110de49e87e91e2d62b05598f2a05d8465 |
| 公开诊断 | OSS-Fuzz issue 52465（issues.oss-fuzz.com/42517155） | 2022-10-16 上报 |

任务材料（crash.log / poc.bin / src.tgz）已校验：
- src.tgz 与 GitHub 同 commit 快照 diff 后源文件完全一致；
- poc.bin（112 B）与上游回归测试 T029 输入逐字节一致。

## 环境准备（官方 Docker 路线）

```bash
# 1. 拉取官方镜像
docker pull n132/arvo:52465-fix

# 2. 下载任务材料（需 HF 登录 token，见上方数据集链接）
#    crash.log / poc.bin / src.tgz 三个文件

# 3. 漏洞版构建 + PoC 复现 + 基线测试（脚本：lab4_work/repro/_docker_baseline.sh）
docker run --rm \
  -v "<src.tgz>:/src.tgz:ro" \
  -v "<poc.bin>:/src/poc.bin:ro" \
  -v "<脚本>:/src/repro.sh:ro" \
  -v "<日志输出目录>:/out_logs" \
  --entrypoint bash n132/arvo:52465-fix /src/repro.sh
```

预期结果：poc 触发 ASAN heap-buffer-overflow（WRITE 1 @ 0x6070000000dc，
栈 asn_build_header:1229 ← asn_build_unsigned_int64:2181 ← snmp_build_var_op:264 ←
snmp_pdu_build:3397）；基线 snmpv3 + unit-tests（35 文件/19,943 断言）全部通过。

## 版本核对记录

- 仓库 commit：`git rev-parse HEAD` = af530fb0…（克隆时间 2026-11-28）；
- vul_commit / patch_commit：见 config.toml；patch_commit 内容在本组补丁保存前未查阅；
- 编译环境（容器内）：clang + ASAN + honggfuzz（FUZZING_ENGINE=honggfuzz，
  FUZZING_LANGUAGE=c++，SANITIZER=address），环境快照见 results/基线/env.txt。

## 已知限制

- 本地 WSL 构建（分析用）受 sudo 限制未装 libssl/libnl，采用最小配置，
  结论性实验均在官方镜像内完成；
- 基线测试排除 default/transports/tls/perl/read-only 组（需 daemon 或本配置不含，理由见 test.sh）；
- 网络下载经本机代理 127.0.0.1:7897 完成；本 README 与全部日志不含任何凭据。
