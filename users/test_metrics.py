from django.core.cache import cache
from django.test import TestCase

from .metrics import get_metric, increment_metric


class PasswordResetMetricsTests(TestCase):
    def setUp(self):
        cache.clear()

    def tearDown(self):
        cache.clear()

    def test_increment_metric_creates_counter(self):
        increment_metric("requests")

        self.assertEqual(get_metric("requests"), 1)

    def test_increment_metric_increases_existing_counter(self):
        increment_metric("requests")
        increment_metric("requests")

        self.assertEqual(get_metric("requests"), 2)

    def test_get_metric_returns_zero_for_missing_counter(self):
        self.assertEqual(get_metric("missing"), 0)
