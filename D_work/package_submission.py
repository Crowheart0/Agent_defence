"""Check the submission staging directory and optionally write a new ZIP."""

import argparse
import re
import sys
import os
import shutil
import subprocess
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


FILES = ("README.md", "report.pdf", "patch.diff")
DIRECTORIES = ("tests", "agent_logs", "results")
SLIDES = ("slides.pptx", "slides.pdf")


def submission_files(staging):
    files = []
    missing = []

    def include(name):
        source = staging / name
        if source.is_symlink():
            raise ValueError(f"Symbolic link in staging: {name}")
        if source.is_file() and source.stat().st_size:
            files.append(source)
            return True
        return False

    for name in FILES:
        if not include(name):
            missing.append(name)

    slide_files = [name for name in SLIDES if include(name)]
    if len(slide_files) > 1:
        raise ValueError("Keep one slide format: slides.pptx or slides.pdf")
    if not slide_files:
        missing.append("slides.pptx or slides.pdf")

    for name in DIRECTORIES:
        folder = staging / name
        if folder.is_symlink():
            raise ValueError(f"Symbolic link in staging: {name}/")
        before = len(files)
        for source in sorted(folder.rglob("*")):
            relative = source.relative_to(staging).as_posix()
            if source.is_symlink():
                raise ValueError(f"Symbolic link in staging: {relative}")
            if source.is_file():
                if not include(relative):
                    raise ValueError(f"Empty file in staging: {relative}")
        if len(files) == before:
            missing.append(f"{name}/")
        elif name == "agent_logs":
            for run in range(1, 5):
                run_dir = folder / f"run{run}"
                if not any(run_dir in file.parents for file in files):
                    missing.append(f"agent_logs/run{run}/")
                    continue
                for leaf in ("config.md", "prompt.md", "trajectory.md", "candidate.patch",
                             "timing.md", "cost.md", "end_state.md"):
                    if run_dir / leaf not in files:
                        missing.append(f"agent_logs/run{run}/{leaf}")
        elif name == "tests":
            for leaf in ("README.md", "verify_in_docker.sh", "test_arvo52465_regression.c", "task_scripts/test.sh"):
                if folder / leaf not in files:
                    missing.append(f"tests/{leaf}")

    return files, missing


def verify_bash_syntax(data, label):
    """Verify LF-only encoding without BOM and parse with Linux bash -n."""
    if b"\r" in data or data.startswith(b"\xef\xbb\xbf"):
        raise ValueError(f"{label}: use LF without a UTF-8 BOM")
    cmd = ["wsl.exe", "--exec", "/bin/bash"] if os.name == "nt" else ["bash"]
    if not shutil.which(cmd[0]):
        raise ValueError(f"Missing syntax checker: {cmd[0]}")
    env = os.environ.copy()
    for key in ("BASH_ENV", "ENV", "SHELLOPTS", "BASHOPTS"):
        env.pop(key, None)
    r = subprocess.run(cmd + ["--noprofile", "--norc", "-n"], input=data,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, timeout=30)
    if r.returncode:
        raise ValueError(f"{label}: bash -n failed: {r.stderr.decode('utf-8', 'replace')[-500:]}")
    print(f"bash -n passed: {label}")


def check_scripts(staging, files, bash_check=False):
    """Check the exact bytes to be submitted. Bash parses stdin without execution."""
    for script in files:
        if script.suffix.lower() != ".sh":
            continue
        data = script.read_bytes()
        name = script.relative_to(staging)
        if b"\r" in data or data.startswith(b"\xef\xbb\xbf"):
            raise ValueError(f"{name}: use LF without a UTF-8 BOM")
        if not bash_check:
            continue
        verify_bash_syntax(data, name)


def check_missing(staging, missing, allow_incomplete):
    if not missing:
        return
    readme = staging / "README.md"
    if "README.md" in missing or not allow_incomplete:
        raise ValueError("Missing submission items: " + ", ".join(missing))
    content = readme.read_text(encoding="utf-8-sig")
    section = re.search(r"(?m)^## 缺项[ \t]*\n([\s\S]*?)(?=^##[ \t]+|\Z)", content)
    notes = section.group(1) if section else ""
    undocumented = [name for name in missing if f"`{name}`" not in notes]
    if undocumented:
        raise ValueError("List these paths in README.md under ## 缺项: " + ", ".join(undocumented))


def write_archive(staging, files, output):
    expected = [source.relative_to(staging).as_posix() for source in files]
    with output.open("x+b") as stream:
        try:
            with ZipFile(stream, "w", compression=ZIP_DEFLATED) as archive:
                for source, name in zip(files, expected):
                    archive.write(source, name)
            stream.seek(0)
            with ZipFile(stream) as archive:
                if archive.namelist() != expected or archive.testzip() is not None:
                    raise OSError("ZIP content check failed")
                for name in expected:
                    if name.lower().endswith(".sh"):
                        verify_bash_syntax(archive.read(name), f"{output.name}:{name}")
        except BaseException:
            stream.close()
            output.unlink()
            raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("staging", type=Path, help="directory containing the reviewed submissions")
    parser.add_argument("--bash-check", action="store_true", help="parse staged shell files with Linux bash -n (Windows uses WSL)")
    parser.add_argument("--output", type=Path, help="new ZIP path; omit to check only")
    parser.add_argument("--allow-incomplete", action="store_true", help="allow missing items documented in README.md")
    args = parser.parse_args()

    try:
        staging = args.staging.resolve(strict=True)
        if not staging.is_dir():
            raise ValueError("Staging path must be a directory")
        files, missing = submission_files(staging)
        check_missing(staging, missing, args.allow_incomplete)
        check_scripts(staging, files, args.bash_check or bool(args.output))
        if missing:
            print("Documented as missing: " + ", ".join(missing))
        if args.output:
            output = args.output.resolve()
            if output.suffix.lower() != ".zip" or staging in output.parents:
                raise ValueError("Choose a .zip path outside the staging directory")
            write_archive(staging, files, output)
            print(f"ZIP verified: {output}")
        else:
            print(f"Staging check passed: {len(files)} files")
        return 0
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        print(error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
