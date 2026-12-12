from unittest.mock import MagicMock, patch

from django.db import OperationalError
from django.test import RequestFactory, SimpleTestCase

from ralph.health_check import status_health, status_ping


class HealthCheckTest(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.connection = MagicMock()
        self.cursor = self.connection.cursor.return_value.__enter__.return_value

    def test_healthy_database_executes_query_and_releases_cursor(self):
        with (
            patch("ralph.health_check.connections", {"default": self.connection}),
            patch("ralph.health_check.strict_redis.ping", return_value=True) as ping,
        ):
            response = status_health(self.factory.get("/status/health"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"Healthy")
        self.cursor.execute.assert_called_once_with("SELECT 1")
        self.connection.cursor.return_value.__exit__.assert_called_once()
        ping.assert_called_once_with()

    def test_query_failure_marks_service_unhealthy_and_releases_cursor(self):
        self.cursor.execute.side_effect = OperationalError("database unavailable")
        with (
            patch("ralph.health_check.connections", {"default": self.connection}),
            patch("ralph.health_check.strict_redis.ping", return_value=True) as ping,
            self.assertLogs("ralph.health_check", level="CRITICAL"),
        ):
            response = status_health(self.factory.get("/status/health"))

        self.assertEqual(response.status_code, 503)
        self.assertIn(b"_test_db_conn", response.content)
        self.connection.cursor.return_value.__exit__.assert_called_once()
        ping.assert_called_once_with()

    def test_ping_does_not_access_dependencies(self):
        with (
            patch("ralph.health_check.connections", {"default": self.connection}),
            patch("ralph.health_check.strict_redis.ping") as ping,
        ):
            response = status_ping(self.factory.get("/status/ping"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"pong")
        self.connection.cursor.assert_not_called()
        ping.assert_not_called()
