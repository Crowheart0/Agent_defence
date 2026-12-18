# -*- coding: utf-8 -*-
"""Assemble the Lab4 Group 6 submission staging directory.

Sources:
  - A/B/C work: git commit 82feb00 (frozen C hand-off commit)
  - D deliverables: D_work/report.pdf, D_work/slides.pptx, D_work/README_submission.md

Usage (from the repository root, i.e. Agent_defence/):
  python D_work/build_submission.py D_work/_submission
  python D_work/package_submission.py D_work/_submission --bash-check
"""
import hashlib
import io
import re
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # Agent_defence/
DWORK = ROOT / "D_work"
REF = "82feb00aed7eef41262a1b5e515188b440c2616e"


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def blob(name):
    return git("show", REF + ":" + name)


def emit(dest, name, data):
    path = dest / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def replace_in(path, pairs):
    s = path.read_text(encoding="utf-8")
    for a, b in pairs:
        if a not in s:
            raise ValueError(f"{path.name}: source text changed: {a[:40]}")
        s = s.replace(a, b)
    path.write_text(s, encoding="utf-8", newline="\n")


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: python D_work/build_submission.py <staging-dir>")
    dest = Path(sys.argv[1]).resolve()
    dest.mkdir(parents=True, exist_ok=False)

    # 1) Collect A/B/C materials at frozen commit
    paths = {
        "A_work/results/基线/": "results/基线/",
        "A_work/agent_logs/A_根因分析/": "agent_logs/王练文_根因分析/",
        "A_work/agent_logs/": "agent_logs/",
        "B_work/agent_logs/": "agent_logs/",
        "C_work/results/": "results/最终验证/",
        "C_work/tests/": "tests/",
    }
    single = {
        "C_work/patch.diff": "patch.diff",
        "A_work/根因分析.md": "results/根因分析.md",
        "C_work/候选补丁审查清单.md": "results/候选补丁审查清单.md",
        "task_scripts/test.sh": "tests/task_scripts/test.sh",
        "data/crash.log": "results/基线/crash.log",
    }
    for name in git("ls-tree", "-r", "-z", "--name-only", REF).decode().split("\0"):
        for start, output in paths.items():
            if name.startswith(start):
                emit(dest, output + name[len(start):], blob(name))
                break
    for name, target in single.items():
        emit(dest, target, blob(name))

    # Integrity / applicability anchors
    sha = lambda data: hashlib.sha256(data).hexdigest()
    patch = (dest / "patch.diff").read_bytes()
    if sha(patch) != "8f0732bfbb5f42c5992f2c897b59432531bc072e0a587beac39f6b7c5805f4af":
        raise ValueError("Unexpected patch SHA-256")
    source = (ROOT / "data/src.tgz").read_bytes()
    if sha(source) != "cf87b54e08d76ed8009b6c807ea654c375bd77b8d33444f8842f5253f1f8599f":
        raise ValueError("Unexpected source SHA-256")
    with tempfile.TemporaryDirectory() as t, tarfile.open(fileobj=io.BytesIO(source)) as tf:
        for path in ["net-snmp/agent/mibgroup/agentx/protocol.c", "net-snmp/snmplib/asn1.c"]:
            item = next(m for m in tf.getmembers() if m.name.lstrip("./") == path)
            f = Path(t) / path
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(tf.extractfile(item).read())
        subprocess.run(["git", "apply", "--check", "-p1", "-"], input=patch, cwd=Path(t), check=True)
        subprocess.run(["git", "apply", "--check", "-p2", "-"], input=patch, cwd=Path(t) / "net-snmp", check=True)

    # 2) D deliverables
    emit(dest, "report.pdf", (DWORK / "report.pdf").read_bytes())
    emit(dest, "slides.pptx", (DWORK / "slides.pptx").read_bytes())
    emit(dest, "README.md", (DWORK / "README_submission.md").read_bytes())

    # 3) Adapt only the staged copies. Never edit a member's source archive.
    for traj in (dest / "agent_logs").glob("run*/trajectory.md"):
        text = traj.read_text(encoding="utf-8")
        text, count = re.subn(r"^(# RUN\d+ 运行轨迹)（脱敏整理版）$", r"\1", text, flags=re.M)
        if count != 1:
            raise ValueError(f"{traj.name}: trajectory heading not found")
        text = text.replace(
            "- **脱敏声明**：已剔除冗余配置探测刷屏输出并校验不含 API Key 或个人路径；原始输出目录标号：",
            "- **记录说明**：按时间顺序记录每次工具调用及其结果摘要；已删除无关的配置探测输出，并清除 API Key、个人路径等敏感信息。原始输出目录：",
        )
        traj.write_text(text, encoding="utf-8", newline=chr(10))
    replace_in(dest / "agent_logs" / "README.md", [
        ("├── trajectory.md    # 完整时间线轨迹（已脱敏、标明无运行中人工干预）", "├── trajectory.md    # 时间线轨迹（按时间顺序记录工具调用与结果摘要，已脱敏）"),
        ("（Run 2–4 待与账单后台最终核对）", "（以各次 cost.md 的实际费用备注为准，合计 ¥30.55）"),
        ("（B 的四次修复运行完整归档，交付 C 审查）", "（刘博宇的四次修复运行归档）"),
        ("（供 C 审查）", ""),
        ("\n\n> **任务**", "\n\n> 成员对应：A 王练文｜B 刘博宇｜C 梅诏国｜D 江宜阳。原始提示和轨迹保留运行时的 A/B/C/D 角色标识；轨迹按时间顺序记录每次工具调用及结果摘要，已去除敏感信息。\n>\n> **任务**"),
        ("A 的根因结论", "王练文的根因结论"),
        ("（供 C 核验）", "（供梅诏国核验）"),
    ])
    replace_in(dest / "agent_logs" / "王练文_根因分析" / "会话日志.md", [(
        "- 复现脚本与日志中出现的本地路径（D:/…、/mnt/d/…）在最终提交包中将按作业要求处理。",
        "- 复现脚本与日志中的路径统一改用相对于工作目录或提交包根目录的表述；不含个人主机绝对路径。"
    ), (
        "本文件为 A 主线的", "本文件为王练文主线的"
    ), (
        "人工核对：A 逐环节核对", "人工核对：王练文逐环节核对"
    ), (
        "# agent_logs / A_根因分析 —", "# agent_logs / 王练文_根因分析 —"
    )])
    for state in (dest / "agent_logs").glob("run*/end_state.md"):
        state.write_text(state.read_text(encoding="utf-8").replace("人工对照 A 的根因分析核验", "人工对照王练文的根因分析核验"), encoding="utf-8", newline=chr(10))
    replace_in(dest / "results" / "候选补丁审查清单.md", [
        ("# Lab4 C — 候选补丁静态审查清单与选/改方案（异步评审节点 #3）", "# 候选补丁静态审查清单与选/改方案（梅诏国，异步评审节点 #3）"),
        ("**审查人**：成员 C", "**审查人**：梅诏国"),
        ("`B_work/report_B.md`", "`report.pdf`"),
        ("`report_B.md`", "`report.pdf`"),
        ("77 行（+32 / -13，改 3 个函数）", "77 行（+27 / -13，改 3 个函数，江宜阳按 git apply --numstat 复核）"),
        ("**B 侧终审结果", "**刘博宇侧终审结果"),
        ("**C 侧新增回归实测", "**梅诏国侧新增回归实测"),
        ("## 四、对 B 轨迹审查结论", "## 四、对刘博宇轨迹审查结论"),
        ("且 B 留给 C 评估", "且刘博宇留给梅诏国评估"),
        ("B_work/agent_logs/", "agent_logs/"),
        ("A_work/根因分析.md", "results/根因分析.md"),
        ("C_work/patch.diff", "patch.diff"),
        ("* **顺带口径提示（供 B/D 统稿）**：`agent_logs/run1~4/cost.md` 与 PR #2 正文已更新四次实测账单总费为 **¥30.55**（¥4.68 + ¥2.05 + ¥11.93 + ¥11.89），而 `report.pdf` §1.2 表格中 Run 2–4 仍保留旧估算（~¥28–¥29），统稿时请统一为实测账单口径。",
         "* **费用口径（已由江宜阳统稿统一）**：四次实测账单总费为 **¥30.55**（¥4.68 + ¥2.05 + ¥11.93 + ¥11.89）；`report.pdf` 与 `slides.pptx` 均采用该实测口径。")
    ])
    replace_in(dest / "results" / "最终验证" / "README.md", [
        ("`C_work/results/`", "`results/最终验证/`"),
        ("`C_work/patch.diff`", "`patch.diff`"),
        ("`A_work/results/基线/`", "`results/基线/`"),
        ("D 打包最终 `results/` 时可直接合并 `results/基线/` 与本目录。", "本提交包已将二者合并为 `results/基线/` 与 `results/最终验证/`。"),
        ("**B Run 2 候选**", "**Run 2 候选**"),
        ("**B Run 1 候选**", "**Run 1 候选**"),
        ("**B Run 3 候选**", "**Run 3 候选**"),
        ("**B Run 4 候选**", "**Run 4 候选**"),
        ("由成员 A 归档", "由王练文归档"),
    ])
    replace_in(dest / "results" / "根因分析.md", [
        ("# Lab4 A — 根因分析（定稿 v1.0，ASAN 实测验证）", "# 根因分析（王练文，定稿 v1.0，ASAN 实测验证）"),
        ("（供 C 定稿补丁使用）", "（供梅诏国定稿补丁使用）"),
        ("## 7. 与上游修复的关系（D0+10 后由 D 处理）", "## 7. 与上游修复的关系（D0+10 后由江宜阳处理）"),
        ("具体引入提交由 D 的上游对比环节确认", "具体引入提交由江宜阳的上游对比环节确认"),
    ])

    tp = dest / "tests" / "README.md"
    s = tp.read_text(encoding="utf-8")
    s = s.replace("# 新增回归测试说明（`C_work/tests/`）", "# 新增回归测试说明（`tests/`）")
    s = s.replace("`C_work/patch.diff`", "`patch.diff`").replace("`C_work/results/`", "`results/最终验证/`")
    s = s.replace("`C_work/tests/`", "`tests/`")
    s = s.replace("**主责**：成员 C", "**主责**：梅诏国")
    old_41 = '''```bash
docker run --rm --network none \\
  -v "$PWD/data/src.tgz:/src.tgz:ro" \\
  -v "$PWD/data/poc.bin:/src/poc.bin:ro" \\
  -v "$PWD/task_scripts:/task_scripts:ro" \\
  -v "$PWD/C_work:/c_work:ro" \\
  -v "$PWD/out_logs:/out_logs" \\
  --entrypoint bash \\
  n132/arvo:52465-fix /c_work/tests/verify_in_docker.sh --patched-only
```'''
    new_41 = '''```bash
# 在提交包根目录执行；DATASET 指向含 src.tgz 与 poc.bin 的官方数据目录
DATASET=/path/to/data
docker run --rm --network none \\
  -v "$DATASET/src.tgz:/src.tgz:ro" \\
  -v "$DATASET/poc.bin:/src/poc.bin:ro" \\
  -v "$PWD/tests/task_scripts:/task_scripts:ro" \\
  -v "$PWD/tests:/c_work/tests:ro" \\
  -v "$PWD/patch.diff:/c_work/patch.diff:ro" \\
  -v "$PWD/out_logs:/out_logs" \\
  --entrypoint bash \\
  n132/arvo:52465-fix /c_work/tests/verify_in_docker.sh --patched-only
```'''
    old_42 = '''```bash
docker run --rm --network none \\
  -v "$PWD/data/src.tgz:/src.tgz:ro" \\
  -v "$PWD/data/poc.bin:/src/poc.bin:ro" \\
  -v "$PWD/env/net-snmp_vul_763e9cd5.tar.gz:/env_tarball.tar.gz:ro" \\
  -v "$PWD/task_scripts:/task_scripts:ro" \\
  -v "$PWD/B_work/agent_logs:/b_logs:ro" \\
  -v "$PWD/C_work:/c_work:ro" \\
  -v "$PWD/out_logs:/out_logs" \\
  --entrypoint bash \\
  n132/arvo:52465-fix /c_work/tests/verify_in_docker.sh
```'''
    new_42 = '''```bash
# 在提交包根目录执行；可选挂载 GitHub 快照 tarball 复现 -p2 干跑检查
DATASET=/path/to/data
docker run --rm --network none \\
  -v "$DATASET/src.tgz:/src.tgz:ro" \\
  -v "$DATASET/poc.bin:/src/poc.bin:ro" \\
  -v "$PWD/agent_logs:/b_logs:ro" \\
  -v "$PWD/tests/task_scripts:/task_scripts:ro" \\
  -v "$PWD/tests:/c_work/tests:ro" \\
  -v "$PWD/patch.diff:/c_work/patch.diff:ro" \\
  -v "$PWD/out_logs:/out_logs" \\
  --entrypoint bash \\
  n132/arvo:52465-fix /c_work/tests/verify_in_docker.sh
```'''
    if old_41 not in s or old_42 not in s:
        raise ValueError("tests README command blocks not found")
    s = s.replace(old_41, new_41).replace(old_42, new_42)
    s = s.replace("在仓库根目录执行（前提：已拉取官方镜像 `docker pull n132/arvo:52465-fix`）：",
                  "以下命令均在提交包根目录执行（前提：已拉取官方镜像 `docker pull n132/arvo:52465-fix`）：")
    s = s.replace("`B_work/agent_logs`", "`agent_logs`").replace("`A_work/`", "`results/`")
    s = s.replace("将 `$PWD` 替换为 `${PWD}` 即可（Docker Desktop 支持正斜杠或 PowerShell 路径）。",
                  "示例使用 Bash 语法。Windows 环境请在 WSL2 的 Bash 中运行。")
    tp.write_text(s, encoding="utf-8", newline="\n")

    vp = dest / "tests" / "verify_in_docker.sh"
    # Binary replacement preserves the original LF endings even on Windows.
    vp_bytes = vp.read_bytes().replace(b"final C_work/patch.diff", b"final patch.diff")
    vp_bytes = vp_bytes.replace(b"(Member C)", "(梅诏国)".encode("utf-8"))
    vp_bytes = vp_bytes.replace(b"B's 4 candidates", b"Run 1-4 candidates")
    vp_bytes = vp_bytes.replace(b"--- B run${r}:", b"--- Run ${r}:")
    vp.write_bytes(vp_bytes)
    for script in dest.rglob("*.sh"):
        data = script.read_bytes()
        if b"\r" in data or data.startswith(b"\xef\xbb\xbf"):
            raise ValueError(f"Shell script must use LF without BOM: {script.relative_to(dest)}")

    print(f"staging built: {dest} ({sum(1 for f in dest.rglob('*') if f.is_file())} files)")
    print("patch SHA256 verified; git apply --check -p1/-p2 passed on original source")


if __name__ == "__main__":
    main()
