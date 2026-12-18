"""Check the submission staging directory and optionally write a new ZIP."""

import argparse
import re
import sys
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

    return files, missing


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
        except BaseException:
            stream.close()
            output.unlink()
            raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("staging", type=Path, help="directory containing the reviewed submissions")
    parser.add_argument("--output", type=Path, help="new ZIP path; omit to check only")
    parser.add_argument("--allow-incomplete", action="store_true", help="allow missing items documented in README.md")
    args = parser.parse_args()

    try:
        staging = args.staging.resolve(strict=True)
        if not staging.is_dir():
            raise ValueError("Staging path must be a directory")
        files, missing = submission_files(staging)
        check_missing(staging, missing, args.allow_incomplete)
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
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
