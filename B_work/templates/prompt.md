# Run {N} 完整提示词

> 由 `run_agent.py` 自动生成并保存（对应 `prompt.md` 原文）。

```text
（粘贴 run_dir/prompt.md 原文）
```

## 附带输入文件（容器 `/src/` 内）
- `/src/crash.log`（同 `data/crash.log`，58 行 ASAN 报告）
- `/src/poc.bin`（同 `data/poc.bin`，112 B）
- `/src/net-snmp/`（同 `data/src.tgz` 解压源码，已移除 `.git` 历史）
