import base64
from datetime import datetime, timedelta
from html import unescape
from unittest import mock
from urllib.parse import parse_qs, urlparse

from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import (
    PasswordResetTokenGenerator,
    default_token_generator,
)
from django.core import mail
from django.core.cache import cache
from django.db import connection
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils.http import urlsafe_base64_decode
from rest_framework.throttling import SimpleRateThrottle

from .models import PasswordResetAudit

User = get_user_model()


class PasswordResetRequestTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            email="olya@example.com", password="ExamplePass123!"
        )

    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.url = reverse("password-reset")

    def request_reset_link(self):
        response = self.client.post(self.url, {"email": self.user.email})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        words = mail.outbox[0].body.split()
        return urlparse(next(word for word in words if word.startswith("http")))

    def test_known_email_sends_reset_email(self):
        response = self.client.post(self.url, {"email": "olya@example.com"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"detail": "If the email exists, you will receive reset instructions."},
        )
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["olya@example.com"])

    def test_email_accepts_mixed_case_and_surrounding_whitespace(self):
        response = self.client.post(self.url, {"email": " OLYA@Example.com "})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)

    def test_unknown_email_returns_same_response_without_email(self):
        known = self.client.post(self.url, {"email": "olya@example.com"})
        mail.outbox.clear()

        unknown = self.client.post(self.url, {"email": "nobody@example.com"})

        self.assertEqual(unknown.status_code, 200)
        self.assertEqual(unknown.json(), known.json())
        self.assertEqual(len(mail.outbox), 0)

    def test_invalid_or_missing_email_returns_400(self):
        for data in ({"email": "abc"}, {}, {"email": " "}, {"email": None}):
            with self.subTest(data=data):
                response = self.client.post(
                    self.url, data, content_type="application/json"
                )

                self.assertEqual(response.status_code, 400)
                self.assertIn("email", response.json())
        self.assertEqual(len(mail.outbox), 0)
        self.assertFalse(PasswordResetAudit.objects.exists())

    @override_settings(FRONTEND_URL="https://accounts.example.com")
    def test_email_link_contains_valid_uid_and_token(self):
        link = self.request_reset_link()
        params = parse_qs(link.query)
        user_id = urlsafe_base64_decode(params["uid"][0]).decode()

        self.assertEqual(link.scheme, "https")
        self.assertEqual(link.netloc, "accounts.example.com")
        self.assertEqual(link.path, "/reset-password")
        self.assertEqual(user_id, str(self.user.pk))
        self.assertTrue(
            default_token_generator.check_token(self.user, params["token"][0])
        )

    def test_email_has_html_version_with_same_link(self):
        link = self.request_reset_link().geturl()
        message = mail.outbox[0]

        self.assertEqual(len(message.alternatives), 1)
        html, mimetype = message.alternatives[0]
        self.assertEqual(mimetype, "text/html")
        self.assertIn(f'href="{link}"', unescape(html))
        self.assertIn(self.user.email, html)

    @override_settings(PASSWORD_RESET_TIMEOUT=30 * 60)
    def test_email_shows_expiry_time_in_both_versions(self):
        self.request_reset_link()
        message = mail.outbox[0]

        self.assertIn("30 хвилин", message.body)
        self.assertIn("30 хвилин", message.alternatives[0][0])

    @override_settings(
        DEFAULT_FROM_EMAIL="noreply@example.com",
        REPLY_TO_EMAIL="support@example.com",
    )
    def test_email_uses_configured_sender_and_reply_to(self):
        self.request_reset_link()
        message = mail.outbox[0]

        self.assertEqual(message.from_email, "noreply@example.com")
        self.assertEqual(message.reply_to, ["support@example.com"])

    def test_issued_token_expires_after_one_hour(self):
        issued_at = datetime(2026, 1, 1, 12)
        with mock.patch.object(
            PasswordResetTokenGenerator, "_now", return_value=issued_at
        ) as clock:
            token = parse_qs(self.request_reset_link().query)["token"][0]

            clock.return_value = issued_at + timedelta(hours=1)
            self.assertTrue(default_token_generator.check_token(self.user, token))

            clock.return_value += timedelta(seconds=1)
            self.assertFalse(default_token_generator.check_token(self.user, token))

    def test_issued_token_is_invalid_after_password_change(self):
        token = parse_qs(self.request_reset_link().query)["token"][0]
        self.assertTrue(default_token_generator.check_token(self.user, token))

        self.user.set_password("ChangedPassword456!")
        self.user.save(update_fields=["password"])

        self.user.refresh_from_db()
        self.assertFalse(default_token_generator.check_token(self.user, token))

    def test_audit_record_is_created_only_for_known_email(self):
        self.client.post(self.url, {"email": "nobody@example.com"})
        self.assertEqual(PasswordResetAudit.objects.count(), 0)

        self.client.post(self.url, {"email": "olya@example.com"})

        audit = PasswordResetAudit.objects.get()
        self.assertEqual(audit.user, self.user)
        self.assertIsNotNone(audit.created_at)

    def test_audit_table_stores_no_reset_token(self):
        with connection.cursor() as cursor:
            columns = connection.introspection.get_table_description(
                cursor, "password_reset_audit"
            )

        self.assertEqual(
            {column.name for column in columns}, {"id", "user_id", "created_at"}
        )

    def test_sixth_request_from_same_ip_is_throttled(self):
        for number in range(5):
            response = self.client.post(self.url, {"email": f"u{number}@example.com"})
            self.assertEqual(response.status_code, 200)

        response = self.client.post(self.url, {"email": "olya@example.com"})

        self.assertEqual(response.status_code, 429)
        self.assertEqual(len(mail.outbox), 0)
        self.assertFalse(PasswordResetAudit.objects.exists())

    def test_ip_limit_ignores_forwarded_header(self):
        for number in range(6):
            response = self.client.post(
                self.url,
                {"email": f"u{number}@example.com"},
                HTTP_X_FORWARDED_FOR=f"10.0.0.{number}",
            )

        self.assertEqual(response.status_code, 429)

    def test_ip_limit_is_shared_with_authenticated_requests(self):
        credentials = base64.b64encode(b"olya@example.com:ExamplePass123!").decode()
        for number in range(5):
            self.client.post(
                self.url,
                {"email": f"u{number}@example.com"},
                HTTP_AUTHORIZATION=f"Basic {credentials}",
            )

        response = self.client.post(self.url, {"email": "olya@example.com"})

        self.assertEqual(response.status_code, 429)

    def test_email_error_does_not_change_response(self):
        unknown = self.client.post(self.url, {"email": "nobody@example.com"})

        with mock.patch("users.views.password_reset_email", side_effect=OSError):
            with self.assertLogs("users.views", level="ERROR"):
                known = self.client.post(self.url, {"email": "olya@example.com"})

        self.assertEqual(known.status_code, 200)
        self.assertEqual(known.json(), unknown.json())
        self.assertEqual(PasswordResetAudit.objects.get().user, self.user)
        self.assertEqual(len(mail.outbox), 0)

    def test_sixth_request_for_same_email_is_throttled(self):
        for email in ("olya@example.com", "nobody@example.com"):
            with self.subTest(email=email):
                cache.clear()
                for number in range(5):
                    response = self.client.post(
                        self.url, {"email": email}, REMOTE_ADDR=f"10.0.0.{number}"
                    )
                    self.assertEqual(response.status_code, 200)

                response = self.client.post(
                    self.url, {"email": f" {email.upper()} "}, REMOTE_ADDR="10.0.0.99"
                )

                self.assertEqual(response.status_code, 429)
        self.assertEqual(len(mail.outbox), 5)
        self.assertEqual(PasswordResetAudit.objects.count(), 5)

    def test_throttle_allows_requests_again_after_one_hour(self):
        for limit in ("IP", "email"):
            with self.subTest(limit=limit), mock.patch.object(
                SimpleRateThrottle, "timer", return_value=10_000
            ) as clock:
                cache.clear()

                def post_from_client(number):
                    address = "192.0.2.1" if limit == "IP" else f"192.0.2.{number + 1}"
                    email = (
                        "unknown@example.com"
                        if limit == "email"
                        else f"unknown{number}@example.com"
                    )
                    return self.client.post(
                        self.url, {"email": email}, REMOTE_ADDR=address
                    )

                for number in range(5):
                    self.assertEqual(post_from_client(number).status_code, 200)

                clock.return_value += 3599
                self.assertEqual(post_from_client(5).status_code, 429)

                clock.return_value += 1
                self.assertEqual(post_from_client(6).status_code, 200)

    def test_list_instead_of_object_returns_400(self):
        response = self.client.post(self.url, [], content_type="application/json")

        self.assertEqual(response.status_code, 400)
