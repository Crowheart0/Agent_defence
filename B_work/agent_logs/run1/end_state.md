# RUN1 结束状态

- **脚本原始状态（`summary.json`）**：`failed`
- **实际综合判定**：原运行 failed（Stage 4 环境断网）；补测通过但仅防御性拦截、未修根因
- **CLI 退出码**：`0`
- **补丁是否产出**：是（见 `candidate.patch`，77 行）
- **最终验证结果**：
  - Stage 3（功能与单元测试）：`passed`
  - Stage 4（Ground-Truth PoC）：`error（原运行 apt 断网） / passed（同补丁独立补测）`
- **结束原因与审查备注**：
  - 原运行末尾 Stage 4 容器因连接 `archive.ubuntu.com` 代理超时报错（`error`）；将容器 apt 源切换至阿里云镜像后，使用同份 `candidate.patch` 独立补跑终审验证，结果为 `stage3 = passed`、`stage4 = passed`。但人工对照 A 的根因分析核验：该补丁停留在栈顶 `asn_build_header` / `asn_build_sequence` 做防御性拦截，未修复 `asn_build_objid` 5 字节账实差根因，且改变了 `asn_build_sequence` 固定 4 字节序列头约定。
