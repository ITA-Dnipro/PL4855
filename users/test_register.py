from django.core import mail
from django.core.cache import cache
from rest_framework.test import APITestCase

from core.models import Location
from investors.models import InvestorProfile
from startups.models import StartupProfile
from users.models import User


class RegisterTests(APITestCase):
    url = "/api/auth/register/"

    def setUp(self):
        cache.clear()
        self.location = Location.objects.create(city="Dnipro", region="Dnipropetrovsk")
        self.startup_payload = {
            "email": "startup@example.com",
            "password": "Str0ng-Pass-9271",
            "role": "startup",
            "company_name": "Handmade Co",
            "description": "Woodwork and ceramics",
            "location": "Dnipro",
        }
        self.investor_payload = {
            "email": "investor@example.com",
            "password": "Str0ng-Pass-9271",
            "role": "investor",
            "location_id": self.location.id,
        }

    def test_startup_registration(self):
        response = self.client.post(self.url, self.startup_payload, format="json")

        self.assertEqual(response.status_code, 201)
        user = User.objects.get(email="startup@example.com")
        self.assertFalse(user.is_active)
        self.assertTrue(StartupProfile.objects.filter(user=user).exists())
        self.assertEqual(len(mail.outbox), 1)

    def test_investor_registration(self):
        response = self.client.post(self.url, self.investor_payload, format="json")

        self.assertEqual(response.status_code, 201)
        user = User.objects.get(email="investor@example.com")
        self.assertFalse(user.is_active)
        self.assertTrue(InvestorProfile.objects.filter(user=user).exists())
        self.assertEqual(len(mail.outbox), 1)

    def test_weak_password_returns_400(self):
        self.startup_payload["password"] = "12345678"
        response = self.client.post(self.url, self.startup_payload, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertIn("password", response.data)
        self.assertFalse(User.objects.filter(email="startup@example.com").exists())

    def test_startup_missing_fields_returns_400(self):
        del self.startup_payload["company_name"]
        response = self.client.post(self.url, self.startup_payload, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertIn("company_name", response.data)

    def test_investor_requires_location(self):
        del self.investor_payload["location_id"]
        response = self.client.post(self.url, self.investor_payload, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertIn("location_id", response.data)

    def test_duplicate_email_returns_same_response(self):
        first = self.client.post(self.url, self.startup_payload, format="json")
        self.startup_payload["email"] = "STARTUP@example.com"
        second = self.client.post(self.url, self.startup_payload, format="json")

        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 201)
        self.assertEqual(first.data, second.data)
        self.assertEqual(User.objects.count(), 1)
        self.assertEqual(len(mail.outbox), 1)
