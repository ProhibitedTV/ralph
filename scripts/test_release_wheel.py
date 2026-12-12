import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from build_release_wheel import build, release_version, versioned_project


class ReleaseWheelTests(unittest.TestCase):
    def test_numeric_release_versions(self):
        for version in ("20260101.1", "3.0.0"):
            self.assertEqual(release_version(version), version)

    def test_legacy_snapshot_tag_is_normalized(self):
        self.assertEqual(
            release_version("20260101.2-Feature--branch-SNAPSHOT"),
            "20260101.2.dev0+feature.branch",
        )

    def test_invalid_versions_are_rejected(self):
        for version in ("", "latest", "1.01", "3; rm", "20260101.1---SNAPSHOT"):
            with self.subTest(version=version), self.assertRaises(ValueError):
                release_version(version)

    def test_only_project_version_changes(self):
        source = '[project]\nname = "Ralph"\nversion = "3"\n\n[tool.example]\nversion = "3"\n'
        result = versioned_project(source, "20260101.1")
        self.assertIn('version = "20260101.1"', result.split("[tool.example]")[0])
        self.assertIn('version = "3"', result.split("[tool.example]")[1])

    def test_unexpected_project_version_is_rejected(self):
        with self.assertRaises(ValueError):
            versioned_project('[project]\nversion = "4"\n', "20260101.1")

    def test_build_uses_invoking_interpreter_and_preserves_source(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ("src", "requirements", "scripts"):
                (root / name).mkdir()
            project = root / "pyproject.toml"
            source = '[project]\nname = "Ralph"\nversion = "3"\n'
            project.write_text(source)
            output = root / "wheel"

            def inspect_build(command, *, cwd, env, check):
                self.assertEqual(command, [
                    "uv", "build", "--wheel", "--python", sys.executable,
                    "--out-dir", str(output.resolve()),
                ])
                self.assertEqual(env["RALPH_VERSION"], "3.0.0")
                self.assertTrue(check)
                self.assertIn('version = "3.0.0"', (cwd / "pyproject.toml").read_text())

            with patch("build_release_wheel.ROOT", root), patch(
                "build_release_wheel.subprocess.run", side_effect=inspect_build
            ) as runner:
                build("3.0.0", output)
                runner.assert_called_once()
            self.assertEqual(project.read_text(), source)
