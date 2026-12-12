"""Build a versioned release wheel without changing the locked source checkout."""

import argparse
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def release_version(value: str) -> str:
    """Accept numeric release versions and Ralph's existing snapshot tag format."""
    if re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*))+", value):
        return value
    snapshot = re.fullmatch(r"([0-9]{8}\.[1-9][0-9]*)-([A-Za-z0-9-]+)-SNAPSHOT", value)
    if snapshot:
        number, branch = snapshot.groups()
        local = re.sub(r"-+", ".", branch.strip("-")).lower()
        if local:
            return f"{number}.dev0+{local}"
    raise ValueError(f"Unsupported Ralph release version: {value!r}")


def versioned_project(source: str, version: str) -> str:
    # Update only the static version in [project], never a tool section.
    start = re.search(r"^\[project\]\s*$", source, flags=re.MULTILINE)
    if start is None:
        raise ValueError("Missing [project] metadata")
    rest = source[start.end():]
    end = re.search(r"^\[", rest, flags=re.MULTILINE)
    boundary = end.start() if end else len(rest)
    project, count = re.subn(
        r'^version[ \t]*=[ \t]*"3"[ \t]*, f'version = "{version}"',
        rest[:boundary], flags=re.MULTILINE,
    )
    if count != 1:
        raise ValueError("Expected exactly one locked project version of 3")
    return source[:start.end()] + project + rest[boundary:]


def build(version: str, output: Path) -> None:
    version = release_version(version)
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="ralph-release-") as directory:
        stage = Path(directory) / "source"
        # Copy packaging inputs, including any generated assets under src.
        stage.mkdir()
        for name in ("src", "requirements"):
            shutil.copytree(
                ROOT / name, stage / name,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
            )
        for name in (
            "setup.py", "setup.cfg", "MANIFEST.in", "README.md", "README.rst",
            "LICENSE", "AUTHORS", "get_version.sh", "pyproject.toml",
        ):
            if (ROOT / name).is_file():
                shutil.copy2(ROOT / name, stage / name)
        project = stage / "pyproject.toml"
        project.write_text(versioned_project(project.read_text(), version))
        subprocess.run(
            ["uv", "build", "--wheel", "--python", "3.10", "--out-dir", str(output)],
            cwd=stage,
            env={**os.environ, "RALPH_VERSION": version},
            check=True,
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()
    build(args.version, args.out_dir)
, f'version = "{version}"',
        rest[:boundary], flags=re.MULTILINE,
    )
    if count != 1:
        raise ValueError("Expected exactly one locked project version of 3")
    return source[:start.end()] + project + rest[boundary:]


def build(version: str, output: Path) -> None:
    version = release_version(version)
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="ralph-release-") as directory:
        stage = Path(directory) / "source"
        # Copy packaging inputs, including any generated assets under src.
        stage.mkdir()
        for name in ("src", "requirements"):
            shutil.copytree(
                ROOT / name, stage / name,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
            )
        for name in (
            "setup.py", "setup.cfg", "MANIFEST.in", "README.md", "README.rst",
            "LICENSE", "AUTHORS", "get_version.sh", "pyproject.toml",
        ):
            if (ROOT / name).is_file():
                shutil.copy2(ROOT / name, stage / name)
        project = stage / "pyproject.toml"
        project.write_text(versioned_project(project.read_text(), version))
        subprocess.run(
            ["uv", "build", "--wheel", "--python", "3.10", "--out-dir", str(output)],
            cwd=stage,
            env={**os.environ, "RALPH_VERSION": version},
            check=True,
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()
    build(args.version, args.out_dir)
