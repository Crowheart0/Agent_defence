# -*- coding: utf-8 -*-
"""Assemble the Lab4 Group 6 submission staging directory.

Sources:
  - A/B/C work: git commit 82feb00 (frozen C hand-off commit, same as main HEAD)
  - D deliverables: D_work/report.pdf, D_work/slides.pptx, D_work/README_submission.md

Usage (from the repository root, i.e. Agent_defence/):
  python D_work/build_submission.py D_work/_submission
  python D_work/package_submission.py D_work/_submission --output D_work/Lab4_Group6.zip
"""
import hashlib
import io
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
        s = s.replace(a, b)
    path.write_text(s, encoding="utf-8")


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: python D_work/build_submission.py <staging-dir>")
    dest = Path(sys.argv[1]).resolve()
    dest.mkdir(parents=True, exist_ok=False)

    # 1) Collect A/B/C materials at frozen commit
    paths = {
        "A_work/results/基线/": "results/基线/",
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
    for name, target in single.items():
        emit(dest, target, blob(name))

    # Integrity / applicability anchors
    sha = lambda data: hashlib.sha256(data).hexdigest()
    patch = (dest / "patch.diff").read_bytes()
    assert sha(patch) == "8f0732bfbb5f42c5992f2c897b59432531bc072e0a587beac39f6b7c5805f4af"
    source = (ROOT / "data/src.tgz").read_bytes()
    assert sha(source) == "cf87b54e08d76ed8009b6c807ea654c375bd77b8d33444f8842f5253f1f8599f"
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

    # 3) Adapt paths to submission-package layout
    replace_in(dest / "agent_logs" / "A_根因分析" / "会话日志.md", [(
        "- 复现脚本与日志中出现的本地路径（D:/…、/mnt/d/…）在最终提交包中将按作业要求处理。",
        "- 复现脚本与日志中的路径统一改用相对于工作目录或提交包根目录的表述；不含个人主机绝对路径。"
    )])
    replace_in(dest / "results" / "候选补丁审查清单.md", [
        ("B_work/agent_logs/", "agent_logs/"),
        ("A_work/根因分析.md", "results/根因分析.md"),
        ("C_work/patch.diff", "patch.diff"),
        ("* **顺带口径提示（供 B/D 统稿）**：`agent_logs/run1~4/cost.md` 与 PR #2 正文已更新四次实测账单总费为 **¥30.55**（¥4.68 + ¥2.05 + ¥11.93 + ¥11.89），而 `B_work/report_B.md` §1.2 表格中 Run 2–4 仍保留旧估算（~¥28–¥29），统稿时请统一为实测账单口径。",
         "* **费用口径（已由 D 统稿统一）**：四次实测账单总费为 **¥30.55**（¥4.68 + ¥2.05 + ¥11.93 + ¥11.89）；`report.pdf` 与 `slides.pptx` 均采用该实测口径。")
    ])
    replace_in(dest / "results" / "最终验证" / "README.md", [
        ("`C_work/results/`", "`results/最终验证/`"),
        ("`C_work/patch.diff`", "`patch.diff`"),
        ("`A_work/results/基线/`", "`results/基线/`"),
        ("D 打包最终 `results/` 时可直接合并 `results/基线/` 与本目录。", "本提交包已将二者合并为 `results/基线/` 与 `results/最终验证/`。"),
    ])

    tp = dest / "tests" / "README.md"
    s = tp.read_text(encoding="utf-8")
    s = s.replace("# 新增回归测试说明（`C_work/tests/`）", "# 新增回归测试说明（`tests/`）")
    s = s.replace("`C_work/patch.diff`", "`patch.diff`").replace("`C_work/results/`", "`results/最终验证/`")
    s = s.replace("`C_work/tests/`", "`tests/`")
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
    assert old_41 in s and old_42 in s, "tests README command blocks not found"
    s = s.replace(old_41, new_41).replace(old_42, new_42)
    s = s.replace("在仓库根目录执行（前提：已拉取官方镜像 `docker pull n132/arvo:52465-fix`）：",
                  "以下命令均在提交包根目录执行（前提：已拉取官方镜像 `docker pull n132/arvo:52465-fix`）：")
    s = s.replace("`B_work/agent_logs`", "`agent_logs`").replace("`A_work/`", "`results/`")
    tp.write_text(s, encoding="utf-8")

    vp = dest / "tests" / "verify_in_docker.sh"
    vp.write_text(vp.read_text(encoding="utf-8").replace("final C_work/patch.diff", "final patch.diff"), encoding="utf-8")

    print(f"staging built: {dest} ({sum(1 for f in dest.rglob('*') if f.is_file())} files)")
    print("patch SHA256 verified; git apply --check -p1/-p2 passed on original source")


if __name__ == "__main__":
    main()
