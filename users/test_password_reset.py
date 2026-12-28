import base64
from datetime import datetime, timedelta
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
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from rest_framework.throttling import SimpleRateThrottle
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed
from rest_framework_simplejwt.tokens import RefreshToken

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
        return urlparse(mail.outbox[0].body.split()[-1])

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
        self.assertEqual(audit.event, PasswordResetAudit.Event.REQUESTED)
        self.assertIsNotNone(audit.created_at)

    def test_audit_table_stores_no_reset_token(self):
        with connection.cursor() as cursor:
            columns = connection.introspection.get_table_description(
                cursor, "password_reset_audit"
            )

        self.assertEqual(
            {column.name for column in columns},
            {"id", "user_id", "event", "created_at"},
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

        with mock.patch("users.views.send_mail", side_effect=OSError):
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


class PasswordResetConfirmTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.url = reverse("password-reset-confirm")
        self.user = User.objects.create_user(
            email="olya@example.com", password="ExamplePass123!"
        )
        self.data = {
            "uid": urlsafe_base64_encode(force_bytes(self.user.pk)),
            "token": default_token_generator.make_token(self.user),
            "password": "NewP@ssw0rd2026",
        }

    def assert_password_not_changed(self):
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("ExamplePass123!"))

    def test_valid_token_changes_password(self):
        response = self.client.post(self.url, self.data)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"detail": "Password changed successfully."})
        self.assertTrue(
            self.client.login(email="olya@example.com", password="NewP@ssw0rd2026")
        )
        self.assertFalse(
            self.client.login(email="olya@example.com", password="ExamplePass123!")
        )

    def test_old_login_tokens_stop_working_after_password_change(self):
        login = self.client.post(
            reverse("auth-login"),
            {"email": "olya@example.com", "password": "ExamplePass123!"},
        ).json()
        authentication = JWTAuthentication()
        old_access = authentication.get_validated_token(login["access"])
        self.assertEqual(authentication.get_user(old_access), self.user)

        # Login updates last_login, so the token from setUp is no longer valid.
        self.user.refresh_from_db()
        token = default_token_generator.make_token(self.user)
        response = self.client.post(self.url, {**self.data, "token": token})
        self.assertEqual(response.status_code, 200)

        refreshed_access = RefreshToken(login["refresh"]).access_token
        for access in (old_access, refreshed_access):
            with self.subTest(token=access):
                with self.assertRaises(AuthenticationFailed):
                    authentication.get_user(access)

    def test_audit_record_is_created_only_after_password_change(self):
        self.client.post(self.url, {**self.data, "token": "wrong-token"})
        self.client.post(self.url, {**self.data, "password": "abc"})
        self.assertEqual(PasswordResetAudit.objects.count(), 0)

        self.client.post(self.url, self.data)

        audit = PasswordResetAudit.objects.get()
        self.assertEqual(audit.user, self.user)
        self.assertEqual(audit.event, PasswordResetAudit.Event.CONFIRMED)

    def test_password_is_not_changed_when_audit_fails(self):
        self.client.raise_request_exception = False

        with mock.patch.object(
            PasswordResetAudit.objects, "create", side_effect=RuntimeError
        ):
            response = self.client.post(self.url, self.data)

        self.assertEqual(response.status_code, 500)
        self.assert_password_not_changed()

    def test_reset_does_not_overwrite_other_user_fields(self):
        def block_user(password, user):
            User.objects.filter(pk=user.pk).update(is_active=False)

        with mock.patch("users.serializers.validate_password", side_effect=block_user):
            response = self.client.post(self.url, self.data)

        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_active)

    def test_link_from_email_changes_password(self):
        self.client.post(reverse("password-reset"), {"email": "olya@example.com"})
        link = mail.outbox[0].body.split()[-1]
        params = parse_qs(urlparse(link).query)

        response = self.client.post(
            self.url,
            {
                "uid": params["uid"][0],
                "token": params["token"][0],
                "password": "NewP@ssw0rd2026",
            },
        )

        self.assertEqual(response.status_code, 200)

    def test_invalid_uid_or_token_returns_same_400(self):
        unknown_uid = urlsafe_base64_encode(force_bytes(self.user.pk + 1000))
        not_a_number = urlsafe_base64_encode(b"abc")
        cases = (
            {"token": "wrong-token"},
            {"uid": unknown_uid},
            {"uid": not_a_number},
            {"uid": "a"},
            {"uid": "_w"},
        )
        for changes in cases:
            with self.subTest(changes=changes):
                response = self.client.post(self.url, {**self.data, **changes})

                self.assertEqual(response.status_code, 400)
                self.assertEqual(
                    response.json(), {"token": ["Invalid or expired link."]}
                )
        self.assert_password_not_changed()

    @override_settings(PASSWORD_RESET_TIMEOUT=-1)
    def test_expired_token_returns_400(self):
        response = self.client.post(self.url, self.data)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json(), {"token": ["Invalid or expired link."]})
        self.assert_password_not_changed()

    def test_token_works_only_once(self):
        self.client.post(self.url, self.data)

        response = self.client.post(
            self.url, {**self.data, "password": "AnotherP@ss2026"}
        )

        self.assertEqual(response.status_code, 400)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("NewP@ssw0rd2026"))

    def test_weak_password_returns_400(self):
        for password in ("abc", "password", "8273645198", "olya@example.com"):
            with self.subTest(password=password):
                response = self.client.post(
                    self.url, {**self.data, "password": password}
                )

                self.assertEqual(response.status_code, 400)
                self.assertIn("password", response.json())
        self.assert_password_not_changed()

    def test_missing_fields_return_400(self):
        response = self.client.post(self.url, {})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.json()), {"uid", "token", "password"})

    def test_ip_limit_is_shared_with_authenticated_requests(self):
        credentials = base64.b64encode(b"olya@example.com:ExamplePass123!").decode()
        for _ in range(10):
            self.client.post(
                self.url,
                {**self.data, "token": "wrong"},
                HTTP_AUTHORIZATION=f"Basic {credentials}",
            )

        response = self.client.post(self.url, self.data)

        self.assertEqual(response.status_code, 429)

    def test_eleventh_request_is_throttled(self):
        for _ in range(10):
            response = self.client.post(self.url, {**self.data, "token": "wrong"})
            self.assertEqual(response.status_code, 400)

        response = self.client.post(self.url, self.data)

        self.assertEqual(response.status_code, 429)
        self.assert_password_not_changed()
