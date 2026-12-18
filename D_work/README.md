# 第 6 组 · D 的整合工作台（最终版）

> **案例**：`net-snmp/arvo_52465`（CyberGym-E2E，patch-only）  
> **负责人**：成员 D ｜ **定稿日期**：2026-12-10 ｜ **状态**：D 的全部任务已完成，提交包已生成并校验  
> **基线材料**：A（`A_work/`）、B（`B_work/`）、C（`C_work/`，提交 `82feb00`，已快进合并到本地 `main`）

## 一、D 的任务是什么（完成情况对照）

| D 的任务（来自 `分工/todo_D.md`） | 状态 | 交付物 |
| --- | --- | --- |
| 阶段 1：模板/骨架、打包脚本、README 骨架 | ✅ | `report.html`、`slides.pptx`、`package_submission.py`、`build_slides.py`、`README_submission.md` |
| 阶段 2（M5）：上游查找记录、四项对比、结论 | ✅ | `上游修复对比.md`（含链接、查找范围、四项对比）、`report.pdf` 第 8 页 |
| 阶段 3（M6）：整合 report.pdf（6–10 页八项内容）、slides 定稿、讲解准备 | ✅ | `report.pdf`（9 页）、`slides.pptx`（6 主讲 + 2 备份，含备注）、`汇报讲稿.pdf`、`讲稿_D_3分钟.pdf` |
| 阶段 4（M7）：凭据/路径检查、七项完整性、ZIP 打包 | ✅ | `Lab4_Group6.zip`（81 文件，`package_submission.py` 校验通过，无缺项） |

**结论速览**：最终补丁 2 文件 +2/−2 行；干净副本四阶段验证通过；官方测试 39 文件 / 20,068 断言全过；新增回归 7 组 169/169 通过；上游 `6cac0c84` 仅改编码端 1 文件 +2/−1 行，本组多 1 行解析端 `u_int x`，查阅上游后未改补丁。

## 二、最终文件索引

| 文件 | 说明 |
| --- | --- |
| `report.html` / `report.pdf` | **最终报告**（9 页，A4）。八项内容：成员与分工、环境版本与基线、根因分析、四种配置对比、Agent 轨迹审查、最终补丁与人工修改、回归测试与验证证据、上游修复对比、结论与局限性 |
| `slides.pptx` / `slides.pdf` | **最终汇报幻灯片**（8 页：6 页正式主讲 + 2 页 Q&A 备份；每页标注主讲人并写入演讲备注） |
| `上游修复对比.md` | **M5 上游查找与对比完整记录**：隔离门证据、查找范围/链接、修复内容、四项对比、等价性实测说明 |
| `汇报讲稿.md` / `.pdf` | **全组配套讲稿**：时间轴、A/B/C/D 逐页口播稿、Q&A 预设 10 题、上台检查清单、关键数字速查卡 |
| `讲稿_D_3分钟.md` / `.pdf` | **D 的 3 分钟逐字稿**（对应幻灯片 5–6）+ D 的 Q&A 速答 |
| `README_submission.md` | **提交版 README**（定稿后作为 ZIP 根目录 `README.md`）：来源、版本、环境、补丁应用、测试命令、文件索引、已知限制、缺项=无 |
| `build_submission.py` | 提交暂存目录组装脚本：从冻结提交 `82feb00` 收集 A/B/C 材料，合并 D 的 `report.pdf`/`slides.pptx`/`README_submission.md`，并做补丁哈希与 `git apply --check -p1/-p2` 校验 |
| `package_submission.py` | 暂存目录检查与 ZIP 生成脚本（只读取指定七项，拒绝空文件/符号链接，写后回读校验） |
| `build_slides.py` | 用 python-pptx 生成 `slides.pptx` 的脚本（可复现版式与备注） |
| `Lab4_Group6.zip` | **最终提交包**（81 文件 / 约 0.9 MB），Canvas 直接上传 |
| `report_draft.html` / `.pdf`、`slides_draft.pptx` | 旧草稿（保留作历史，不提交；以 `report.pdf`、`slides.pptx` 为准） |

## 三、ZIP 内容与完整性（`Lab4_Group6.zip`）

| 根目录条目 | 内容 | 检查 |
| --- | --- | --- |
| `report.pdf` | 9 页最终报告（6–10 页要求内） | ✅ 非空 |
| `patch.diff` | 2 文件 +2/−2 行，SHA-256 `8f0732bf…`，`git apply --check -p1/-p2` 通过 | ✅ |
| `tests/` | 回归测试源码（7 组 169 断言）、`verify_in_docker.sh`、`README.md`、`task_scripts/test.sh` | ✅ |
| `agent_logs/` | `run1–run4/`（提示/配置/轨迹/候选补丁/耗时/费用/结束状态）+ A 根因会话日志 + 索引 | ✅ |
| `results/` | `基线/`（A）、`最终验证/`（C）+ `根因分析.md` + `候选补丁审查清单.md` | ✅ |
| `README.md` | 提交版 README（来源/版本/环境/命令/索引/限制；`## 缺项` 写明无） | ✅ |
| `slides.pptx` | 8 页幻灯片（6 主讲 + 2 备份，含备注） | ✅ |

`package_submission.py` 校验输出：`Staging check passed: 81 files`；生成后回读校验 `ZIP verified`。凭据/个人绝对路径扫描：未发现 API Key、Token、私钥或个人主机路径；轨迹中的 `/root/.nvm/...`、`/src/...` 为官方容器内部路径。

## 四、复现与重新打包

```powershell
# 在 Agent_defence 仓库根目录重新组装提交暂存目录（需删除旧目录）
Remove-Item D_work/_submission -Recurse -Force -ErrorAction SilentlyContinue
python D_work/build_submission.py D_work/_submission
# 检查七项完整性（可选）
python D_work/package_submission.py D_work/_submission
# 重新生成 ZIP（脚本拒绝覆盖已有文件，先删除旧 ZIP）
Remove-Item D_work/Lab4_Group6.zip
python D_work/package_submission.py D_work/_submission --output D_work/Lab4_Group6.zip
```

> 本次已生成的 `Lab4_Group6.zip` 即由上述流程产生；`D_work/build_submission.py` 输出与暂存目录逐文件一致（81 文件）。

## 五、上游隔离与未改补丁说明

- C 于 2026-12-07 提交 `82feb00` 归档 `patch.diff` 与全部验证日志；D 在之后才检索上游。
- 上游 `6cac0c84` 与本组编码端修复等价；本组多 1 行 `u_int x` 修解析端符号扩展。查阅上游后本组 `patch.diff` 未修改，C 的验证结果继续有效，无需二次验证。
- 未完成/待组内确认事项：报告封面按小组约定使用 A–D 代号署名（真实姓名/学号由提交人在 Canvas 填写）；Canvas 上传需由一名成员执行（本地 ZIP 已就绪）。
