# -*- encoding: utf-8 -*-

import os
import subprocess
import sys

from setuptools import find_packages, setup

assert sys.version_info >= (3, 10), "Python 3.10+ required."


def read(fname):
    return open(os.path.join(os.path.dirname(__file__), fname)).read()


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
    author="Allegro.pl Sp. z o.o. and Contributors",
    author_email="opensource@allegro.pl",
    description="Advanced Asset Management and DCIM system for data center and back office.",
    long_description=read("README.md"),
    url="http://ralph.allegrogroup.com/",
    keywords="",
    platforms=["any"],
    license="Apache Software License v2.0",
    packages=find_packages("src"),
    include_package_data=True,
    package_dir={"": "src"},
    zip_safe=False,  # because templates are loaded from file path
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Framework :: Django",
        "Intended Audience :: System Administrators",
        "Intended Audience :: Information Technology",
        "License :: OSI Approved :: Apache Software License",
        "Natural Language :: English",
        "Operating System :: POSIX",
        "Operating System :: MacOS :: MacOS X",
        "Operating System :: Microsoft :: Windows :: Windows NT/2000",
        "Programming Language :: Python",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Topic :: Internet :: WWW/HTTP",
    ],
)
