# `C_work/` — 成员 C 交付物索引（补丁定稿与回归验证）

> **任务**：`net-snmp/arvo_52465`（`vul_commit 763e9cd5`） ｜ **负责人**：成员 C ｜ **定稿日期**：2026-12-07  
> **上游隔离门状态**：✅ 本组 `patch.diff` 与全部验证日志已冻结归档；**本目录产出全程未查阅上游修复 `6cac0c84…`**。PR 评审通过/合并后，**@D 可正式启动上游修复对比**。

---

## 一、目录结构与交付映射

| 路径 | 内容说明 | 对应最终 `Lab4_Group6.zip` |
| --- | --- | --- |
| `patch.diff` | 最终小组补丁（2 文件、+2 / -2 行，基于 Run 3 精简 `asn1.c:1683` + 补全 `agentx/protocol.c:1208` `u_int x`） | 根目录 `patch.diff` |
| `候选补丁审查清单.md` | 四次候选补丁（Run 1–4）逐一静态审查 + 选/改方案 + 人工修改理由 + B 轨迹审查交叉核验（对应节点 #3） | 支撑报告正文 / 附件 |
| `tests/test_arvo52465_regression.c` | 新增 TAP 回归测试（7 组 / 169 断言，ASAN + UBSAN，不含攻击性 PoC） | `tests/` |
| `tests/verify_in_docker.sh` | 官方镜像 `--network none` 干净副本四阶段验证与对照组复现脚本 | `tests/` |
| `tests/README.md` | 新增回归测试的预期/实际对比、覆盖范围、局限性与复现命令 | `tests/README.md` |
| `results/` | 干净副本四阶段验证日志 + 官方 `snmpv3`/`unit-tests`/`test.sh` 日志 + 未打补丁/Run 1/3/4/最终补丁回归日志（详见 `results/README.md`，严格区分通过/失败/未运行） | 合并入 `results/`（与 `A_work/results/基线/` 一起） |
| `report_C.md` | 报告两章节定稿（「最终补丁与人工修改」「回归测试与验证证据」） | 交 D 统稿进 `report.pdf` |
| `PPT素材_C.md` | 1 页 PPT 版式内容 + 3 分钟口播提纲 + Q&A 追问准备 | 交 D 拼装进 `slides.*` |

---

## 二、版本与校验锚点

| 产物 | 标识 / SHA-256 |
| --- | --- |
| 官方 Docker 镜像 | `n132/arvo:52465-fix` (`sha256:01f61c33d302de2f4751015228529d110de49e87e91e2d62b05598f2a05d8465`) |
| 漏洞源码 `data/src.tgz` | `vul_commit 763e9cd5` (`sha256: cf87b54e08d76ed8009b6c807ea654c375bd77b8d33444f8842f5253f1f8599f`) |
| 官方触发样本 `data/poc.bin` | 112 B (`sha256: fb974a464dcc922f7e8b84a3e5ae3a7f553835fa2c519fd6b130ba66bcdeea29`) |
| 最终补丁 `C_work/patch.diff` | +2 / -2 行 (`sha256: 8f0732bfbb5f42c5992f2c897b59432531bc072e0a587beac39f6b7c5805f4af`) |

---

## 三、应用补丁与一键复现

### 3.1 应用 `patch.diff` 的两种路径口径（均已实测通过）

先在协作仓库根目录记录补丁路径：`PATCH_FILE="$PWD/C_work/patch.diff"`

* **在 `data/src.tgz` 解压根目录（含 `net-snmp/` 子目录，即 CyberGym-E2E `/src` 口径）**：
  ```bash
  patch -p1 < "$PATCH_FILE"
  # 或在 git 仓库中：git apply "$PATCH_FILE"
  ```
* **在 `net-snmp/` 源码目录内（或 `env/net-snmp_vul_763e9cd5.tar.gz` 解压后的根目录内）**：
  ```bash
  patch -p2 < "$PATCH_FILE"
  # 或在 git 仓库中：git apply -p2 "$PATCH_FILE"
  ```

### 3.2 一键复现干净副本验证（断网 Docker 容器）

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

> 去掉 `--patched-only` 并挂载 `env/` 与 `B_work/agent_logs/` 即可重跑含未打补丁与 Run 1/3/4 对照的全流程，详见 `tests/README.md`。

---

## 四、给队友的交接提示

* **@A / @B**：请异步评审 `候选补丁审查清单.md` 与 `patch.diff`（如对双层修复范围有异议请在 PR 评论提出；按小组规则 24h 无异议默认生效）。另顺带提醒 **@B / @D**：`B_work/agent_logs/run1~4/cost.md` 与 PR #2 已更新实测账单总费为 **¥30.55**，`B_work/report_B.md` §1.2 表格仍为旧估算（~¥28–¥29），统稿时请统一。
* **@D**：本 PR 合并/归档 `C_work/patch.diff` 后即满足**上游隔离门**，可开始查阅上游修复提交 `6cac0c84…` 并做四维度对比。如对照上游后决定二次修改补丁，请通知 C 重新在干净副本验证并单独记录差异。
