from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from .views import LOGIN_MAX_FAILED_ATTEMPTS, REMEMBER_ME_REFRESH_LIFETIME

User = get_user_model()

EMAIL = "user@example.com"
PASSWORD = "ExamplePass123!"
WRONG_PASSWORD = "WrongPass123!"


class LoginTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.url = reverse("auth-login")
        self.user = User.objects.create_user(
            email=EMAIL, password=PASSWORD, role=User.Role.STARTUP
        )

    def login(self, email=EMAIL, password=PASSWORD, **extra):
        return self.client.post(
            self.url, {"email": email, "password": password, **extra}, format="json"
        )

    def test_login_success(self):
        response = self.login()

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(set(response.data), {"access", "refresh", "user"})
        self.assertEqual(
            response.data["user"],
            {"id": self.user.id, "email": EMAIL, "role": User.Role.STARTUP},
        )
        access = AccessToken(response.data["access"])
        self.assertEqual(str(access["user_id"]), str(self.user.id))
        self.user.refresh_from_db()
        self.assertIsNotNone(self.user.last_login)

    def test_remember_me(self):
        lifetimes = {
            False: settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"],
            True: REMEMBER_ME_REFRESH_LIFETIME,
        }
        for remember, lifetime in lifetimes.items():
            with self.subTest(remember=remember):
                response = self.login(remember=remember)
                refresh = RefreshToken(response.data["refresh"])
                self.assertEqual(
                    refresh["exp"] - refresh["iat"], lifetime.total_seconds()
                )

    def test_login_with_uppercase_email(self):
        response = self.login(email="USER@Example.com")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_wrong_password(self):
        response = self.login(password=WRONG_PASSWORD)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertNotIn("access", response.data)

    def test_unknown_email(self):
        wrong_password = self.login(password=WRONG_PASSWORD)
        unknown_email = self.login(email="nobody@example.com")

        self.assertEqual(unknown_email.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(unknown_email.data, wrong_password.data)

    def test_inactive_user(self):
        User.objects.create_user(
            email="inactive@example.com", password=PASSWORD, is_active=False
        )

        response = self.login(email="inactive@example.com")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_invalid_data(self):
        payloads = {
            "malformed email": {"email": "not-an-email", "password": PASSWORD},
            "missing password": {"email": EMAIL},
            "empty body": {},
        }
        for name, payload in payloads.items():
            with self.subTest(name):
                response = self.client.post(self.url, payload, format="json")
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_lock_after_too_many_attempts(self):
        for _ in range(LOGIN_MAX_FAILED_ATTEMPTS):
            response = self.login(password=WRONG_PASSWORD)
            self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        response = self.login()

        self.assertEqual(response.status_code, status.HTTP_429_TOO_MANY_REQUESTS)

    def test_success_resets_attempts(self):
        for _ in range(LOGIN_MAX_FAILED_ATTEMPTS - 1):
            self.login(password=WRONG_PASSWORD)
        self.assertEqual(self.login().status_code, status.HTTP_200_OK)

        for _ in range(LOGIN_MAX_FAILED_ATTEMPTS - 1):
            response = self.login(password=WRONG_PASSWORD)
            self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_lock_unknown_email(self):
        for _ in range(LOGIN_MAX_FAILED_ATTEMPTS):
            self.login(email="nobody@example.com")

        response = self.login(email="nobody@example.com")

        self.assertEqual(response.status_code, status.HTTP_429_TOO_MANY_REQUESTS)

    def test_too_many_requests(self):
        rate = settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["login"]
        limit = int(rate.split("/")[0])
        for i in range(limit):
            response = self.login(email=f"user{i}@example.com")
            self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        response = self.login()

        self.assertEqual(response.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertIn("Retry-After", response.headers)

    def test_fake_forwarded_ip_does_not_bypass_limit(self):
        rate = settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["login"]
        limit = int(rate.split("/")[0])
        for i in range(limit):
            self.client.post(
                self.url,
                {"email": f"user{i}@example.com", "password": WRONG_PASSWORD},
                format="json",
                HTTP_X_FORWARDED_FOR=f"10.0.0.{i}",
            )

        response = self.client.post(
            self.url,
            {"email": EMAIL, "password": PASSWORD},
            format="json",
            HTTP_X_FORWARDED_FOR="10.0.0.99",
        )

        self.assertEqual(response.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
