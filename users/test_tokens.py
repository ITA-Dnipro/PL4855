from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.utils import datetime_from_epoch

User = get_user_model()


class TokenEndpointTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="token-user@example.com",
            password="ExamplePass123!",
            role=User.Role.STARTUP,
        )

        self.refresh_url = reverse("token-refresh")
        self.logout_url = reverse("account-logout")

        self.refresh_token = str(RefreshToken.for_user(self.user))

    def test_refresh_success(self):
        response = self.client.post(
            self.refresh_url,
            {"refresh": self.refresh_token},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)

    def test_logout_success(self):
        response = self.client.post(
            self.logout_url,
            {"refresh": self.refresh_token},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

    def test_logout_blacklists_refresh_token(self):
        logout_response = self.client.post(
            self.logout_url,
            {"refresh": self.refresh_token},
            format="json",
        )

        self.assertEqual(
            logout_response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        refresh_response = self.client.post(
            self.refresh_url,
            {"refresh": self.refresh_token},
            format="json",
        )

        self.assertEqual(
            refresh_response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_refresh_invalid_token(self):
        response = self.client.post(
            self.refresh_url,
            {"refresh": "invalid-token"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_remember_me_logout_survives_cleanup(self):
        login_response = self.client.post(
            reverse("auth-login"),
            {
                "email": self.user.email,
                "password": "ExamplePass123!",
                "remember": True,
            },
            format="json",
        )

        self.assertEqual(login_response.status_code, status.HTTP_200_OK)

        refresh_token = login_response.data["refresh"]
        token = RefreshToken(refresh_token)

        future_time = datetime_from_epoch(token["iat"]) + timedelta(days=2)

        logout_response = self.client.post(
            self.logout_url,
            {"refresh": refresh_token},
            format="json",
        )

        self.assertEqual(logout_response.status_code, status.HTTP_204_NO_CONTENT)

        with patch(
            "rest_framework_simplejwt.token_blacklist.management."
            "commands.flushexpiredtokens.aware_utcnow",
            return_value=future_time,
        ):
            call_command("flushexpiredtokens")

        refresh_response = self.client.post(
            self.refresh_url,
            {"refresh": refresh_token},
            format="json",
        )

        self.assertEqual(refresh_response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logout_missing_token(self):
        response = self.client.post(
            self.logout_url,
            {},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_logout_invalid_token(self):
        response = self.client.post(
            self.logout_url,
            {"refresh": "invalid-token"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_logout_invalid_payload(self):
        response = self.client.post(
            self.logout_url,
            [],
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
