"""Export the four supported requirements files from uv.lock, without resolving."""

import argparse
import subprocess
from pathlib import Path

GROUPS = {
    "dev": ("dev", "docs", "test", "prod"),
    "docs": ("docs",),
    "test": ("dev", "test"),
    "prod": ("prod",),
}

HEADER = "# Generated from uv.lock by scripts/export_locked_requirements.py. Do not edit.\n"


def export_all(output):
    output.mkdir(parents=True, exist_ok=True)
    for name, groups in GROUPS.items():
        command = [
            "uv", "export", "--locked", "--no-default-groups", "--no-emit-project",
            "--no-hashes", "--no-header", "--format", "requirements-txt",
        ]
        for group in groups:
            command.extend(["--group", group])
        generated = subprocess.check_output(command, text=True)
        if not generated.strip():
            raise RuntimeError(f"Empty locked export for {name}")
        (output / f"{name}.txt").write_text(HEADER + generated, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=Path("requirements"))
    export_all(parser.parse_args().out_dir)
