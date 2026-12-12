from io import StringIO
from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.core.management import call_command
from django.test import SimpleTestCase, override_settings

from ralph.lib.hooks.checks import check_configuration
from ralph.lib.hooks.main import get_hook


@override_settings(HOOKS_CONFIGURATION={"ralph.test_hook": "default"})
class HookDiscoveryTest(SimpleTestCase):
    def setUp(self):
        get_hook.cache_clear()
        self.addCleanup(get_hook.cache_clear)
        self.default = Mock()
        self.default.name = "default"
        self.default.dist = SimpleNamespace(name="test-package")
        self.alternate = Mock()
        self.alternate.name = "alternate"
        self.alternate.dist = SimpleNamespace(name="test-package")

    def test_default_and_explicit_variants(self):
        with patch(
            "ralph.lib.hooks.main.entry_points",
            return_value=[self.default, self.alternate],
        ) as discover:
            self.assertIs(get_hook("ralph.test_hook"), self.default.load.return_value)
            self.assertIs(
                get_hook("ralph.test_hook", "alternate"), self.alternate.load.return_value
            )
            self.assertIs(get_hook("ralph.test_hook"), self.default.load.return_value)

        self.default.load.assert_called_once_with()
        self.alternate.load.assert_called_once_with()
        self.assertEqual(discover.call_count, 2)
        discover.assert_called_with(group="ralph.test_hook")

    def test_missing_variant_raises_value_error(self):
        with patch(
            "ralph.lib.hooks.main.entry_points", return_value=[self.default]
        ):
            with self.assertRaises(ValueError):
                get_hook("ralph.test_hook", "missing")

    def test_configuration_uses_entry_point_group(self):
        with patch(
            "ralph.lib.hooks.checks.entry_points", return_value=[self.default]
        ) as discover:
            self.assertEqual(check_configuration(), [])
        discover.assert_called_once_with(group="ralph.test_hook")
        self.default.load.assert_called_once_with()

    def test_missing_entry_point_group_reports_error(self):
        with patch("ralph.lib.hooks.checks.entry_points", return_value=[]):
            errors = check_configuration()
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0].id, "hooks.E002")

    def test_show_configuration_reports_distribution_and_active_variant(self):
        output = StringIO()
        with patch(
            "ralph.lib.hooks.management.commands.show_hooks_configuration.entry_points",
            return_value=[self.default, self.alternate],
        ) as discover:
            call_command("show_hooks_configuration", stdout=output, no_color=True)
        discover.assert_called_once_with(group="ralph.test_hook")
        self.assertIn("default [test-package] (active)", output.getvalue())
        self.assertIn("alternate [test-package]", output.getvalue())
