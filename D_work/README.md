# 第 6 组 · 江宜阳的整合工作台（定稿）

> **案例**：`net-snmp/arvo_52465`（CyberGym-E2E，patch-only）  
> **成员**：王练文（原 A）、刘博宇（原 B）、梅诏国（原 C）、江宜阳（原 D）  
> **定稿日期**：2026-12-18 ｜ **状态**：已定稿并打包，最终压缩包为 `D_work/Lab4_Group6.zip`（878,211 B，SHA-256 `d4057caa940bc601b5c69b8951df03ea14f764950ac4dcb713c6a2d97fca417e`）  
> **基线材料**：`A_work/`（王练文）、`B_work/`（刘博宇）、`C_work/`（梅诏国，冻结提交 `82feb00`，已合并到本地 `main`）

## 一、交付概览

| 交付物 | 状态 | 最终文件 |
| --- | --- | --- |
| 报告（9 页，6–10 页要求内） | ✅ | `report.pdf`（源 `report.html`，由 `render_docs.mjs` 重新生成） |
| 幻灯片（8 页主讲 + 2 页答辩备份，含主讲人及备注） | ✅ | `slides.pptx` / `slides.pdf` |
| 全组 12 分钟讲稿与 Q&A 速查 | ✅ | `汇报讲稿.md` / `.html` / `.pdf` |
| 江宜阳 3 分钟逐字稿 | ✅ | `讲稿_江宜阳_3分钟.md` / `.html` / `.pdf` |
| M5 上游查找与对比记录 | ✅ | `上游修复对比.md`（报告第 8 页） |
| 提交版 README | ✅ | `README_submission.md`（打包时作为 ZIP 根 `README.md`） |
| 提交包（七项完整） | ✅ | `Lab4_Group6.zip`（根目录即七项材料） |
| 构建与打包脚本 | ✅ | `build_submission.py`、`package_submission.py`、`build_slides.mjs`、`render_docs.mjs` |

**结论速览**：最终补丁 2 文件 +2/−2 行；干净副本四阶段验证通过；官方测试 39 文件 / 20,068 断言全过；新增回归 7 组 169/169 通过；上游 `6cac0c84` 仅改编码端 1 文件 +2/−1 行，本组多 1 行解析端 `u_int x`，查阅上游后未改补丁，未对上游直接执行 169 条回归。

## 二、最终文件索引

| 文件 | 说明 |
| --- | --- |
| `report.html` / `report.pdf` | 最终报告（9 页，A4）。八项内容：成员与分工、环境版本与基线、根因分析、两种配置四次运行对比、Agent 轨迹审查、最终补丁与人工修改、回归测试与验证证据、上游修复对比、结论与局限性 |
| `slides.pptx` / `slides.pdf` | 最终幻灯片（10 页：8 页主讲 + 2 页备份），主讲人与姓名对应：王练文第 1–2 页、刘博宇第 3–4 页、梅诏国第 5–6 页、江宜阳第 7–8 页；备注含口播提示与来源 |
| `上游修复对比.md` | M5 完整记录：隔离门、查找范围与链接、修复内容、四项对比、直接观测与源码推断边界 |
| `汇报讲稿.md` / `.html` / `.pdf` | 全组讲稿：12 分钟时间轴、逐页口播、10 个 Q&A 预设、上台检查清单、关键数字速查 |
| `讲稿_江宜阳_3分钟.md` / `.html` / `.pdf` | 江宜阳 3 分钟逐字稿（对应幻灯片第 7–8 页） |
| `README_submission.md` | 提交版 README：成员与分工、来源与版本、环境、应用补丁与运行测试、文件索引、统计口径、已知限制、缺项=无 |
| `build_submission.py` | 从冻结提交 `82feb00` 收集材料并合并 D 的最终交付物到暂存目录；同时适配提交包内路径与实名，检查补丁哈希和 `git apply --check -p1/-p2` |
| `package_submission.py` | 检查暂存目录七项完整性、拒绝空文件/符号链接，校验 `.sh` 为 LF 无 BOM 并可用 Linux `bash -n`，生成 ZIP 并回读校验 |
| `build_slides.mjs` | 生成 10 页 `slides.pptx`（原生表格、版式槽位、演讲备注） |
| `render_docs.mjs` | 用 Playwright + marked 将报告 HTML 与讲稿 Markdown 渲染为 PDF，并检查页面溢出 |
| `Lab4_Group6.zip` | **最终提交包**（878,211 B，81 个文件，七项材料齐全，根目录无多余文件；SHA-256 见文首） |
| `_archive/` | 已归档、**被 `.gitignore` 忽略**且不进入提交包：旧审阅稿、旧草稿、旧 ZIP、早期 `build_slides.py` |

## 三、提交包七项结构（根目录）

| 根目录条目 | 内容 |
| --- | --- |
| `report.pdf` | 9 页最终报告（姓名与分工已落实，无“审阅稿”字样） |
| `patch.diff` | 2 文件 +2/−2 行，SHA-256 `8f0732bf…05f4af`，`git apply --check -p1/-p2` 通过 |
| `tests/` | 回归测试源码（7 组 169 断言）、`verify_in_docker.sh`、`README.md`、`task_scripts/test.sh` |
| `agent_logs/` | `run1–run4/`（配置/提示/轨迹/候选补丁/耗时/费用/结束状态）+ `王练文_根因分析/会话日志.md` + 索引 |
| `results/` | `基线/`（王练文）、`最终验证/`（梅诏国）+ `根因分析.md` + `候选补丁审查清单.md` |
| `README.md` | 来自 `README_submission.md`，含成员、来源/版本/环境/补丁/测试/文件索引/已知限制，`## 缺项` 写明无 |
| `slides.pptx` | 10 页幻灯片（8 主讲 + 2 备份，含备注，主讲人已改为实名） |

> 提交包内的 README/结果索引已改为实名；`agent_logs/run*/prompt.md`、`trajectory.md` 等记录保留运行时的 A/B/C/D 角色标识；其中轨迹按时间顺序记录工具调用及结果摘要，已去除敏感信息，并在 `agent_logs/README.md` 顶部给出姓名对应。

## 四、复现与重新打包

```powershell
# 在 Agent_defence 仓库根目录执行；暂存目录放在已忽略的 _archive 下
python D_work/build_submission.py D_work/_archive/submission_build
python D_work/package_submission.py D_work/_archive/submission_build --bash-check
python D_work/package_submission.py D_work/_archive/submission_build --output D_work/Lab4_Group6.zip
```

> 若重跑时暂存目录或 ZIP 已存在，先删除旧目录/ZIP；`package_submission.py` 拒绝覆盖已有 ZIP。

## 五、上游隔离与未改补丁说明

- 梅诏国于 2026-12-07 提交 `82feb00` 归档 `patch.diff` 与全部验证日志；江宜阳在之后才检索上游。
- 上游 `6cac0c84` 与本组编码端按相同 32 位原则处理；本组多 1 行 `u_int x` 修解析端符号扩展。查阅上游后本组 `patch.diff` 未修改，梅诏国的验证结果继续有效，无需二次验证；未对上游提交直接执行 169 条断言。
- 姓名与分工已按 `王练文、刘博宇、梅诏国、江宜阳` 写入报告、幻灯片、讲稿及提交版 README，不填学号。
- 提交前人工事项：① 由指定成员在 Canvas 上传 `Lab4_Group6.zip` 并确认回执；② 如课程另有组号/成员信息格式要求，以 Canvas 提交页为准。
