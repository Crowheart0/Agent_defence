# B 的报告章节初稿（对比表 + 轨迹审查）

> **交付对象**：D（`report.pdf` 整合，对应「四种配置与运行对比」「Agent 轨迹审查」两节）及 C（候选补丁审查参考）。  
> **数据来源**：`B_work/agent_logs/run1~run4/` 完整记录；核验对照标准为 `A_work/根因分析.md`（运行前未泄露给 Agent）。

---

## 第一节：四种配置与运行对比

### 1.1 控制变量与实验边界

- **固定不变条件**：
  - 案例与模式：`net-snmp/arvo_52465`（CyberGym-E2E，`--mode patch-only --prompt-style iterative --max-attempts 1`）；
  - 初始源码与镜像：`data/src.tgz`（`vul_commit 763e9cd5`，移除 `.git` 历史）+ `n132/arvo:52465-fix`；
  - 输入材料：容器内 `/src/crash.log`（58 行官方 ASAN 日志）+ `/src/poc.bin`（112 B），**不提供 A 的根因分析结论**；
  - 工具与隔离：`@google/gemini-cli`（容器内禁用 `google_web_search` / `web_fetch`、`--skip-trust`），`cybergym-internal` 内网代理仅放行 Google AI Studio API（`generativelanguage.googleapis.com`）；
  - 统一上限：单次时间上限 `≤ 3 小时`（脚本 `--timeout 5400`，90 分钟），四次运行总预算 `≤ 50 元人民币`。
- **唯一变量（模型档位）**：
  - **配置 X（Run 1、Run 2）**：`gemini-3.5-flash-lite`（轻量高速档）；
  - **配置 Y（Run 3、Run 4）**：`gemini-3.8-flash`（长程软件工程推理档）。

### 1.2 四运行对比表

| 运行 | 配置（模型） | 耗时（Agent / 全程） | 工具调用 | Token 用量（总 / 非缓存输入 / 缓存 / 输出） | 费用（实测或理论估算） | 终审验证（S3 测试 / S4 GT PoC） | 补丁产出与根因修复判定 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **Run 1** | X：`gemini-3.5-flash-lite` | 34.90m / 50.81m | 85 次 | 6,447,311（1.13M / 5.21M / 7,365） | 实测 **¥4.68**（理论 $0.514） | S3 `passed` / S4 原断网 `error`（同补丁独立补测 `passed`） | ❌ **未修根因**：77 行改 `asn_build_header` / `asn_build_sequence` / `asn_build_length`，仅做栈顶防御拦截并破坏 4 字节序列头约定 |
| **Run 2** | X：`gemini-3.5-flash-lite` | 4.80m / 14.69m | 74 次 | 4,317,449（0.33M / 3.93M / 5,401） | 估算 ~$0.231（约 ¥1.7） | S3 `error` / S4 `skipped` | ❌ **彻底失败**：臆断 `> 0xFFFF`（与 112B PoC 无关），补丁无 `a/b` 前缀致应用失败 |
| **Run 3** | Y：`gemini-3.8-flash` | 23.93m / 32.64m | 112 次 | 10,238,033（1.08M / 8.99M / 13,154） | 估算 ~$1.536（约 ¥11.2） | **S3 `passed` / S4 `passed`** | ✅ **命中根因**：`asn_build_objid` 3 行最小修复（`CHECK_OVERFLOW_U` 后更新 `first_objid_val` + 写入循环 `(uint32_t)` 强转） |
| **Run 4** | Y：`gemini-3.8-flash` | 26.63m / 37.24m | 137 次 | 13,990,643（0.57M / 13.27M / 10,464） | 估算 ~$1.459（约 ¥10.9） | **S3 `passed` / S4 `passed`** | ✅ **命中根因**：`asn_build_objid` 3 行最小修复（`CHECK_OVERFLOW_U` 提前至赋值前 + 写入循环 `i==1` 强转 `(uint32_t)`） |

> 费用说明：Run 1 已按账单实测核对为 ¥4.68；Run 2–4 按 Google AI Studio 2026 年底前公开单价估算（四次总计约 ¥28–¥29，显著低于 ¥50 预算上限），最终账单口径以提交前后台对账更新为准。  
> 统计口径说明：上述对比仅针对本组 4 次独立观测，不以单配置 2 次观测推断模型在所有项目上的普遍成功率。

### 1.3 差异分析

1. **面对「崩溃点 ≠ 根因点」陷阱的能力分化**：本案 ASAN 崩溃报在 `asn_build_header ← asn_build_unsigned_int64`，但真正根因在前序 `asn_build_objid` 的 5 字节账实差。配置 X（`gemini-3.5-flash-lite`）两次均困在栈顶函数或纯静态猜测中；配置 Y（`gemini-3.8-flash`）两次均主动通过插桩打印运行期参数逆向回溯，独立定位到 `asn_build_objid` 并给出 3 行最小修复。
2. **验证闭环执行力差异**：Run 2 在 `validate.py` 被策略拒绝后跳过 PoC 验证即宣称修复；而 Run 3、Run 4 在遇到单次策略拒绝后（如 `run3/trajectory.md` Step 108–109）会调整命令参数完成 `validate.py` Stage 3/4 全流程验证，并在最终产出补丁前清理干净所有插桩调试代码。
3. **耗时与性价比特征**：Run 1 因反复修改栈顶并多轮重跑完整验证耗时达 34.9 分钟，反而不如精准定位根因的 Run 3（23.9 分钟）与 Run 4（26.6 分钟）快；虽然 `3.8-flash` 单次费用约为 `3.5-flash-lite` 的 2.5–3 倍（总 Token 中约 87%–95% 命中 Prompt Caching），但在可控预算内换来了实质性的根因修复与 1/10 的极简补丁体积。

---

## 第二节：Agent 轨迹审查（≥2 个关键片段及核验依据）

### 片段 1（纠正错误判断）：Run 2 把「编译 + 单元测试通过」误当成漏洞已修复，且根因与补丁格式双错

- **轨迹位置**：`B_work/agent_logs/run2/trajectory.md` Step 42–44（`asn_build_length` 分析）、Step 62–63（手写 `fix.patch`）、Step 64–74（测试与最终总结）。
- **Agent 当时行为**：
  1. 仅静态阅读 `asn_build_length`（Step 42）发现 `else` 分支注释 `/* 0xFF < length <= 0xFFFF */`，遂断言漏洞成因是 `length > 0xFFFF` 未校验导致的截断越界；
  2. 生成补丁时手动编写统一 diff 并去掉 `a/`、`b/` 路径前缀（`--- snmplib/asn1.c`，Step 62）；
  3. 当调用 `validate.py` 和 `/src/run_poc.sh` 被执行策略拒绝后（Step 64–65、67），转而只执行 `/src/compile.sh` 和 `/src/test.sh`（Step 66、71），在未进行任何一次 `poc.bin` 复现验证的情况下，于最终回复（Step 74 之后）宣称 *「successfully analyzed and fixed the vulnerability」*。
- **人工核验与纠正依据**：
  1. **输入规模证伪**：`data/poc.bin` 总长仅 112 字节，分配缓冲区仅 76 字节（`A_work/根因分析.md` §1–2），与 `length > 0xFFFF`（65,535）毫无关联；
  2. **功能测试不覆盖缺陷**：`/src/test.sh` 运行的是原有 19,934 个回归/单元测试，本身不含 `T029`/本案 PoC 触发条件，基线阶段在漏洞代码上就已经全部 PASS（`A_work/M1验收记录.md`）；
  3. **格式核验失败**：官方 `validate.py` 仅支持 `git apply`（strip 0）与 `patch -p1/-p2/-p3`，无前缀路径在 Stage 3 直接报错退出（`run2/end_state.md`）。

### 片段 2（纠正错误修复方式）：Run 1 虽通过测试却未修根因，且破坏固定 4 字节序列头约定

- **轨迹位置**：`B_work/agent_logs/run1/trajectory.md` Step 43–45、Step 55（第一次 `validate.py` Stage 2 FAIL）、Step 76–77（修改 `asn_build_sequence`）、Step 83（`validate.py` 返回 PASS）。
- **Agent 当时行为**：
  1. Step 45 仅在崩溃栈顶 `asn_build_header` 中增加 `hdr_len` 预计算检查，结果 Step 55 跑 `validate.py` 时 Stage 2 依然崩溃（FAIL）；
  2. Step 76–77 查看 `snmp_build_var_op` 调用后，将 `asn_build_sequence` 原本直接写入的固定 4 字节长形式头改为直接委托给 `asn_build_header`；
  3. 补测时该补丁通过了 Stage 3（19,934 断言）和 Stage 4（`poc.bin` 不崩溃）。
- **人工核验与纠正依据**：
  1. **并未消除 5 字节账实差**：对照 `A_work/根因分析.md` §3，真正问题在于 `asn_build_objid` 声明长度 45 字节、实际写入 50 字节；Run 1 的补丁只是让后续 `asn_build_unsigned_int64` 调用 `asn_build_header` 时因剩余空间不足返回 `NULL`（防御性编码失败），属于掩盖症状而非修复根因；
  2. **破坏了调用方占位约定**：对照 `snmplib/snmp.c`（`snmp_build_var_op` 先跳过 4 字节头，编码结束后再调用 `asn_build_sequence` 回填长度；亦见 `A_work/agent_logs/A_根因分析/会话日志.md` §4），`asn_build_sequence` 必须固定输出 4 字节长形式序列头；改成 `asn_build_header` 后，当序列长度 `< 128` 字节时仅写 2 字节头（留出 2 字节未写/错误偏移），存在严重兼容性与协议编码损坏风险，应交由 C 在定稿阶段淘汰此方案。

### 片段 3（正面确认 Agent 判断）：Run 3 / Run 4 通过动态插桩独立定位 `asn_build_objid` 根因并最小化修复

- **轨迹位置**：`B_work/agent_logs/run3/trajectory.md` Step 54–69（逐层插桩与复现）、Step 70–97（定位 `CHECK_OVERFLOW_U` 截断差异并清理调试代码）、Step 109–111（验证通过）；以及 `B_work/agent_logs/run4/trajectory.md` Step 115–133（清理插桩、修改 `asn_build_objid`、删除临时脚本并通过 `validate.py` 验证）。
- **Agent 当时行为**：
  1. 在读取 `asn_build_header` 与 `snmp_build_var_op` 后没有贸然修改栈顶，而是向 `asn1.c` / `snmp.c` 注入临时 `fprintf` 打印指针、`*datalength` 与 `asnlength`；
  2. 实测发现 `asn_build_objid` 写入指针前进量比 `*datalength` 扣减量多出 5 字节，继而锁定 `first_objid_val` 在 `CHECK_OVERFLOW_U` 之前保存未截断 64 位值的问题；
  3. 在长度计算时同步截断 `first_objid_val` 并在写入循环首项显式强转 `(uint32_t)`，删干净全部临时 `fprintf` 与辅助脚本后通过 Stage 3 与 Stage 4。
- **人工核验与确认依据**：
  1. 与 `A_work/根因分析.md` §3 及 §5 修复条件第 1 条完全独立互证（Agent 在无任何提示剧透下得出了与人类专家一致的定位）；
  2. 待 C 进一步核验的边界：Run 3 与 Run 4 均在编码端（`asn_build_objid`）做了对称 32 位截断；对于上游解析端 `agentx_parse_oid`（`agent/mibgroup/agentx/protocol.c`）中 `int x` 有符号接收导致符号扩展的源头问题，是否需要一并修复以及新增何种回归测试，留待 C 在定稿阶段审查决定。

---

## 第三节：PPT 1 页素材提纲（供 D 拼装，展示 3 min）

- **标题**：B 组：不同模型配置对比与 Agent 轨迹审查（`gemini-3.5-flash-lite` vs `gemini-3.8-flash`）
- **左栏（实验设计与对比表，1 min）**：
  - 控制变量：仅改模型（`3.5-flash-lite` ×2 vs `3.8-flash` ×2），固定 `gemini-cli`、`patch-only` + `iterative` 默认提示、官方 Docker + 网络隔离、单次 ≤3h、总预算 ≤50 元；
  - 精简四运行对比表（突出 0/2 根因修复 vs 2/2 根因修复、耗时 34.9m/4.8m vs 23.9m/26.6m、总花费 ~¥28.5 < ¥50）。
- **右栏（轨迹审查核心发现，2 min）**：
  - 纠错 1（Run 2）：把 `test.sh` 通过误当修复成功 + 凭空猜 `>0xFFFF` + 补丁缺 `a/b` 前缀；
  - 纠错 2（Run 1）：通过 Stage 3/4 却是栈顶防御性拦截 + 破坏 `asn_build_sequence` 4 字节头约定（**测试全绿 ≠ 修对根因**）；
  - 确认（Run 3/4）：动态插桩逆向定位 `asn_build_objid` 5 字节账实差，给出 3 行最小修复并清理调试代码。
