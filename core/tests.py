from django.db import IntegrityError, transaction
from django.test import TestCase

from .models import Industry, Location


class ReferenceModelTests(TestCase):
    def test_industry_name_is_unique(self):
        Industry.objects.create(name="Technology")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Industry.objects.create(name="Technology")

    def test_locations_are_unique_by_city_and_region(self):
        Location.objects.create(city="Example", region="Region A")
        Location.objects.create(city="Example", region="Region B")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Location.objects.create(city="Example", region="Region A")
        self.assertEqual(Location.objects.count(), 2)
