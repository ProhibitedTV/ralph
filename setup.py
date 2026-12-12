# -*- encoding: utf-8 -*-

import os
import subprocess
import sys

from setuptools import find_packages, setup

assert sys.version_info >= (3, 10), "Python 3.10+ required."


def get_version():
    # RALPH_VERSION is set in environments without git metadata (docker builds)
    version = os.environ.get("RALPH_VERSION")
    if version:
        return version
    script = os.path.join(os.path.abspath(os.path.dirname(__file__)), "get_version.sh")
    ver = subprocess.check_output([script], shell=True)
    return ver.decode().strip()


setup(
    name="ralph",
    version=get_version(),
    platforms=["any"],
    packages=find_packages("src"),
    include_package_data=True,
    package_dir={"": "src"},
    zip_safe=False,  # because templates are loaded from file path
)
