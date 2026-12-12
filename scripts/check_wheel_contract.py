"""Check the installed-file and entry-point contract of a Ralph wheel."""

import configparser
import os
import sys
from email.parser import BytesParser
from pathlib import Path
from zipfile import ZipFile

REQUIRED_FILES = (
    "ralph/__main__.py",
    "ralph/admin/templates/admin/login.html",
    "ralph/admin/templates/admin/index.html",
    "ralph/admin/static/auto-complete-helpers.js",
    "ralph/admin/static/js/popup_response.js",
    "ralph/assets/migrations/0001_initial.py",
    "ralph/static/favicons/favicon-32x32.png",
    "ralph/virtual/processors/noop.py",
)

ENTRY_POINTS = {
    "console_scripts": {
        "ralph": "ralph.__main__:prod",
        "dev_ralph": "ralph.__main__:dev",
        "test_ralph": "ralph.__main__:test",
        "validate_ralph": "ralph.cross_validator.__main__:main",
    },
    "account.views.get_asset_list_class": {
        "default": "ralph.accounts.views:get_asset_list_class",
    },
    "back_office.transition_action.email_context": {
        "default": "ralph.back_office.helpers:get_email_context_for_transition",
    },
    "ralph.cloud_sync_processors": {
        "noop": "ralph.virtual.processors.noop:endpoint",
    },
}


def check_wheel(path: Path) -> None:
    with ZipFile(path) as wheel:
        names = set(wheel.namelist())
        for name in REQUIRED_FILES:
            assert name in names, f"Missing packaged file: {name}"
            assert wheel.getinfo(name).file_size > 0, f"Empty packaged file: {name}"

        metadata_paths = [name for name in names if name.endswith(".dist-info/METADATA")]
        assert len(metadata_paths) == 1, metadata_paths
        metadata_path = metadata_paths[0]
        metadata = BytesParser().parsebytes(wheel.read(metadata_path))
        assert metadata["Name"].lower() == "ralph", metadata["Name"]
        assert metadata["Version"], "Missing distribution version"
        assert metadata["Requires-Python"], "Missing supported Python metadata"
        assert metadata["Summary"] == (
            "Advanced Asset Management and DCIM system for data center and back office."
        )
        assert "opensource@allegro.pl" in metadata["Author-email"]
        assert "Allegro.pl Sp. z o.o. and Contributors" in metadata["Author-email"]
        assert metadata["License-Expression"] == "Apache-2.0"
        assert "LICENSE" in metadata.get_all("License-File")
        assert any(name.endswith(".dist-info/licenses/LICENSE") for name in names)
        assert "ralph/settings/local.py" not in names
        assert "ralph/cross_validator/settings_local.py" not in names
        assert "ralph/urls/local.py" not in names
        assert "Programming Language :: Python :: 3.10" in metadata.get_all("Classifier")
        assert "Framework :: Django" in metadata.get_all("Classifier")
        assert "Homepage, http://ralph.allegrogroup.com/" in metadata.get_all("Project-URL")
        assert metadata["Description-Content-Type"] == "text/markdown"
        prefix = metadata_path.removesuffix("METADATA")
        assert prefix.removesuffix("/").removesuffix(".dist-info") == "-".join(
            path.name.split("-")[:2]
        ), "Wheel filename and distribution metadata directory disagree"
        assert metadata["Version"] == path.name.split("-")[1], "Wheel version mismatch"

        config = configparser.ConfigParser(interpolation=None)
        config.optionxform = str
        config.read_string(wheel.read(prefix + "entry_points.txt").decode("utf-8"))
        for group, expected in ENTRY_POINTS.items():
            assert group in config, f"Missing entry-point group: {group}"
            for name, target in expected.items():
                assert config[group].get(name) == target, f"Incorrect entry point: {group}/{name}"

        assert not any(
            name.endswith(".pyc") or "/__pycache__/" in name for name in names
        ), "Wheel contains Python bytecode caches"

        print(f"Wheel: {path.name}")
        print(f"Requires-Python: {metadata['Requires-Python']}")
        print(f"Requested RALPH_VERSION: {os.environ.get('RALPH_VERSION', '(unset)')}")
        print(f"Actual metadata version: {metadata['Version']}")
        print("Verified packaged templates, static files, migrations and seven entry points")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: check_wheel_contract.py path/to/ralph.whl")
    check_wheel(Path(sys.argv[1]))
