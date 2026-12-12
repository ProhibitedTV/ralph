from importlib.metadata import EntryPoint
from unittest.mock import Mock, patch

from django.test import SimpleTestCase
from django.urls import reverse

from ralph.api.tests._base import RalphAPITestCase
from ralph.virtual import cloudsync
from ralph.virtual.tests.factories import CloudProviderFactory


class TestCloudSyncRouter(RalphAPITestCase):
    def setUp(self):
        super().setUp()

        cloudsync.load_processors()

    def test_event_routed_correctly(self):
        processor_name = "proucessah"
        cloud_provider = CloudProviderFactory(
            cloud_sync_enabled=True, cloud_sync_driver=processor_name
        )

        cloudsync.CLOUD_SYNC_DRIVERS[processor_name] = Mock()
        test_data = {"test": True}

        url = reverse("cloud-sync-router", args=(cloud_provider.id,))
        self.client.post(url, test_data, format="json")

        cloudsync.CLOUD_SYNC_DRIVERS[processor_name].assert_called_once_with(
            cloud_provider, test_data
        )

    def test_404_bad_provider_id(self):
        bad_provider_id = 42

        url = reverse("cloud-sync-router", args=(bad_provider_id,))
        resp = self.client.post(url, {}, format="json")

        self.assertEqual(404, resp.status_code)

    def test_404_sync_disabled(self):
        cloud_provider = CloudProviderFactory(cloud_sync_enabled=False)

        url = reverse("cloud-sync-router", args=(cloud_provider.id,))
        resp = self.client.post(url, {}, format="json")

        self.assertEqual(404, resp.status_code)

    def test_404_processor_not_set(self):
        cloud_provider = CloudProviderFactory(cloud_sync_enabled=True, cloud_sync_driver=None)

        url = reverse("cloud-sync-router", args=(cloud_provider.id,))
        resp = self.client.post(url, {}, format="json")

        self.assertEqual(404, resp.status_code)

    def test_400_bad_json(self):
        processor_name = "proucessah"
        cloud_provider = CloudProviderFactory(
            cloud_sync_enabled=True, cloud_sync_driver=processor_name
        )

        cloudsync.CLOUD_SYNC_DRIVERS[processor_name] = Mock()
        test_data = None

        url = reverse("cloud-sync-router", args=(cloud_provider.id,))
        resp = self.client.post(url, test_data)

        self.assertEqual(400, resp.status_code)
        self.assertEqual(0, cloudsync.CLOUD_SYNC_DRIVERS[processor_name].call_count)

    def test_501_processor_not_available(self):
        cloud_provider = CloudProviderFactory(
            cloud_sync_enabled=True, cloud_sync_driver="CloudSyncProcessorFactory"
        )

        url = reverse("cloud-sync-router", args=(cloud_provider.id,))
        resp = self.client.post(url, {}, format="json")

        self.assertEqual(501, resp.status_code)
        self.assertEqual(b"Specified processor is not available", resp.content)


class TestCloudProcessorDiscovery(SimpleTestCase):
    def test_loads_installed_entry_point_and_caches_registry(self):
        entry_point = EntryPoint(
            name="test",
            value="ralph.virtual.cloudsync:cloud_sync_router",
            group=cloudsync.ENTRY_POINTS_GROUP,
        )
        with (
            patch.object(cloudsync, "CLOUD_SYNC_DRIVERS", None),
            patch.object(cloudsync, "entry_points", return_value=[entry_point]) as discover,
        ):
            cloudsync.load_processors()
            self.assertIs(
                cloudsync.CLOUD_SYNC_DRIVERS["test"], cloudsync.cloud_sync_router
            )
            cloudsync.load_processors()
            discover.assert_called_once_with(group=cloudsync.ENTRY_POINTS_GROUP)

    def test_import_failure_does_not_prevent_loading_other_processors(self):
        broken = Mock()
        broken.name = "broken"
        broken.module = "missing_processor"
        broken.load.side_effect = ImportError("missing module")
        valid = Mock()
        valid.name = "valid"

        with (
            patch.object(cloudsync, "CLOUD_SYNC_DRIVERS", None),
            patch.object(cloudsync, "entry_points", return_value=[broken, valid]),
            self.assertLogs(cloudsync.logger, level="ERROR") as logs,
        ):
            cloudsync.load_processors()
            self.assertEqual(
                cloudsync.CLOUD_SYNC_DRIVERS, {"valid": valid.load.return_value}
            )

        self.assertIn("missing_processor", logs.output[0])
        valid.load.assert_called_once_with()

    def test_empty_registry_is_cached(self):
        with (
            patch.object(cloudsync, "CLOUD_SYNC_DRIVERS", None),
            patch.object(cloudsync, "entry_points", return_value=[]) as discover,
        ):
            cloudsync.load_processors()
            self.assertEqual(cloudsync.CLOUD_SYNC_DRIVERS, {})
            cloudsync.load_processors()
            discover.assert_called_once_with(group=cloudsync.ENTRY_POINTS_GROUP)
