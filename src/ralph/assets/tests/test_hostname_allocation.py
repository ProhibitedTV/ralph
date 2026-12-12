from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.db import connections
from django.test import TransactionTestCase, skipUnlessDBFeature

from ralph.assets.models import AssetLastHostname


class HostnameAllocationTest(TransactionTestCase):
    def test_sequential_allocations_keep_format_and_independent_counters(self):
        first = AssetLastHostname.increment_hostname("srv-", "-a")
        second = AssetLastHostname.increment_hostname("srv-", "-a")
        other = AssetLastHostname.increment_hostname("srv-", "-b")
        self.assertEqual(first.formatted_hostname(fill=3), "srv-001-a")
        self.assertEqual(second.formatted_hostname(fill=3), "srv-002-a")
        self.assertEqual(other.formatted_hostname(fill=3), "srv-001-b")
        self.assertEqual(
            AssetLastHostname.objects.get(prefix="srv-", postfix="-a").counter, 2
        )

    def _assert_concurrent_allocations(self, initial):
        workers = 4
        allocations_per_worker = 5
        prefix, postfix = "concurrent-", "-a"
        if initial:
            AssetLastHostname.objects.create(
                prefix=prefix, postfix=postfix, counter=initial
            )
        barrier = Barrier(workers)

        def allocate():
            try:
                barrier.wait(timeout=15)
                return [
                    AssetLastHostname.increment_hostname(prefix, postfix).counter
                    for _ in range(allocations_per_worker)
                ]
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=workers) as executor:
            futures = [executor.submit(allocate) for _ in range(workers)]
            counters = [
                counter for future in futures for counter in future.result(timeout=60)
            ]

        count = workers * allocations_per_worker
        self.assertEqual(
            sorted(counters), list(range(initial + 1, initial + count + 1))
        )
        self.assertEqual(
            AssetLastHostname.objects.get(prefix=prefix, postfix=postfix).counter,
            initial + count,
        )

    @skipUnlessDBFeature("has_select_for_update")
    def test_concurrent_allocations_existing_prefix(self):
        self._assert_concurrent_allocations(initial=10)

    @skipUnlessDBFeature("has_select_for_update")
    def test_concurrent_allocations_new_prefix(self):
        self._assert_concurrent_allocations(initial=0)
