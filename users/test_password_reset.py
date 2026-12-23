import base64
from unittest import mock
from urllib.parse import parse_qs, urlparse

from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse
from django.utils.http import urlsafe_base64_decode

from .models import PasswordResetAudit

User = get_user_model()


class PasswordResetRequestTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.url = reverse("password-reset")
        self.user = User.objects.create_user(
            email="olya@example.com", password="ExamplePass123!"
        )

    def test_known_email_sends_reset_email(self):
        response = self.client.post(self.url, {"email": "olya@example.com"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["olya@example.com"])

    def test_email_case_does_not_matter(self):
        response = self.client.post(self.url, {"email": "OLYA@Example.com"})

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
        for data in ({"email": "abc"}, {}):
            with self.subTest(data=data):
                response = self.client.post(self.url, data)

                self.assertEqual(response.status_code, 400)
                self.assertIn("email", response.json())
        self.assertEqual(len(mail.outbox), 0)

    def test_email_link_contains_valid_uid_and_token(self):
        self.client.post(self.url, {"email": "olya@example.com"})

        link = mail.outbox[0].body.split()[-1]
        params = parse_qs(urlparse(link).query)
        user_id = urlsafe_base64_decode(params["uid"][0]).decode()

        self.assertEqual(urlparse(link).path, "/reset-password")
        self.assertEqual(user_id, str(self.user.pk))
        self.assertTrue(
            default_token_generator.check_token(self.user, params["token"][0])
        )

    def test_audit_record_is_created_only_for_known_email(self):
        self.client.post(self.url, {"email": "nobody@example.com"})
        self.assertEqual(PasswordResetAudit.objects.count(), 0)

        self.client.post(self.url, {"email": "olya@example.com"})

        audit = PasswordResetAudit.objects.get()
        self.assertEqual(audit.user, self.user)
        self.assertIsNotNone(audit.created_at)

    def test_sixth_request_from_same_ip_is_throttled(self):
        for number in range(5):
            response = self.client.post(self.url, {"email": f"u{number}@example.com"})
            self.assertEqual(response.status_code, 200)

        response = self.client.post(self.url, {"email": "olya@example.com"})

        self.assertEqual(response.status_code, 429)
        self.assertEqual(len(mail.outbox), 0)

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

        with mock.patch("users.views.send_mail", side_effect=OSError):
            with self.assertLogs("users.views", level="ERROR"):
                known = self.client.post(self.url, {"email": "olya@example.com"})

        self.assertEqual(known.status_code, 200)
        self.assertEqual(known.json(), unknown.json())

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
                    self.url, {"email": email.upper()}, REMOTE_ADDR="10.0.0.99"
                )

                self.assertEqual(response.status_code, 429)
        self.assertEqual(len(mail.outbox), 5)

    def test_list_instead_of_object_returns_400(self):
        response = self.client.post(self.url, [], content_type="application/json")

        self.assertEqual(response.status_code, 400)
