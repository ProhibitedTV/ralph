"""Compare legacy requirement exports with the authoritative uv lock."""

import argparse
import re
import subprocess
from pathlib import Path

GROUPS = {
    "dev": ("dev", "docs", "test", "prod"),
    "docs": ("docs",),
    "test": ("dev", "test"),
    "prod": ("prod",),
}


def pins(text):
    result = {}
    for line in text.splitlines():
        match = re.match(r"^([A-Za-z0-9_.-]+)(?:\[[^\]]+\])?==([^;\s]+)", line)
        if match:
            name, version = match.groups()
            normalized = re.sub(r"[-_.]+", "-", name).lower()
            result.setdefault(normalized, set()).add(version)
    return result


def audit(output):
    output.mkdir(parents=True, exist_ok=True)
    total = 0
    for name, groups in GROUPS.items():
        command = ["uv", "export", "--locked", "--no-default-groups",
                   "--no-emit-project", "--no-hashes", "--format", "requirements-txt"]
        for group in groups:
            command.extend(["--group", group])
        generated = subprocess.check_output(command, text=True)
        (output / f"{name}.txt").write_text(generated)
        old = pins(Path(f"requirements/{name}.txt").read_text())
        new = pins(generated)
        if not new:
            raise RuntimeError(f"No generated pins for {name}")
        differences = sorted(key for key in old.keys() | new.keys()
                             if old.get(key) != new.get(key))
        print(f"\n{name}: {len(old)} checked-in pins, {len(new)} locked pins, "
              f"{len(differences)} differences")
        for key in differences:
            before = ", ".join(sorted(old.get(key, ()))) or "(absent)"
            after = ", ".join(sorted(new.get(key, ()))) or "(absent)"
            print(f"  {key}: {before} -> {after}")
        total += len(differences)
        for key, version in {"prettytable": "3.18.0", "simplejson": "4.1.1",
                             "wrapt": "2.3.0", "msgpack": "1.2.1",
                             "debtcollector": "3.1.0", "setuptools": "81.0.0"}.items():
            assert new.get(key) == {version}, (name, key, new.get(key))
        assert "msgpack-python" not in new, name
    print(f"\nTotal group/package pin differences: {total}")
    print("Diagnostic only: markers and hashes are not compared.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, required=True)
    audit(parser.parse_args().out_dir)
