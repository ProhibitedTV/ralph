"""Resolve a bounded setuptools upgrade in a disposable checkout."""

import subprocess
from pathlib import Path

project = Path("pyproject.toml")
source = project.read_text()
old = '"setuptools<66.0"'
new = '"setuptools>=80.9,<82"'
if source.count(old) != 1:
    raise RuntimeError("Unexpected setuptools constraint")
project.write_text(source.replace(old, new))
subprocess.run(["uv", "lock", "--python", "3.10", "--upgrade-package", "setuptools"], check=True)
subprocess.run(["uv", "lock", "--check"], check=True)
subprocess.run(["uv", "sync", "--locked", "--python", "3.10"], check=True)
subprocess.run(["uv", "pip", "check"], check=True)
subprocess.run([
    "uv", "run", "--locked", "--no-sync", "python", "-c",
    "from importlib.metadata import version; "
    "import pkg_resources, markdown, pbr, glanceclient, novaclient, django; "
    "from packaging.version import Version; "
    "assert Version('80.9') <= Version(version('setuptools')) < Version('82'); "
    "assert markdown.markdown('**Ralph**') == '<p><strong>Ralph</strong></p>'; "
    "assert pkg_resources.get_distribution('ralph').version == version('ralph'); "
    "print('Setuptools:', version('setuptools'))",
], check=True)
subprocess.run(["uv", "run", "--no-project", "--python", "3.10", "python",
                "scripts/export_locked_requirements.py"], check=True)
