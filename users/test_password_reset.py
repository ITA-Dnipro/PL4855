import base64
from datetime import timedelta
from unittest import mock
from urllib.parse import parse_qs, urlparse

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.db import connection
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from django.utils.http import urlsafe_base64_decode
from rest_framework.throttling import SimpleRateThrottle
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed
from rest_framework_simplejwt.tokens import RefreshToken

from .metrics import get_metric
from .models import PasswordResetAudit, PasswordResetToken
from .password_reset import (
    get_reset_token,
    get_user_by_uid,
    hash_reset_token,
    is_reset_token_valid,
    validate_reset_token,
)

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
        token = PasswordResetToken.objects.get(
            user=self.user,
            token_hash=hash_reset_token(params["token"][0]),
        )

        self.assertIsNotNone(token)
        self.assertIsNone(token.used_at)
        self.assertIsNone(token.revoked_at)
        self.assertGreater(token.expires_at, token.created_at)
        self.assertEqual(get_metric("requests"), 1)

    def test_issued_token_expires_after_one_hour(self):
        self.request_reset_link()

        token = PasswordResetToken.objects.get(user=self.user)

        self.assertAlmostEqual(
            (token.expires_at - token.created_at).total_seconds(),
            3600,
            delta=1,
        )
        self.assertTrue(is_reset_token_valid(token))

    def test_issued_token_is_revoked_after_password_reset(self):
        link = self.request_reset_link()
        params = parse_qs(link.query)

        token_hash = hash_reset_token(params["token"][0])
        reset_token = PasswordResetToken.objects.get(
            user=self.user,
            token_hash=token_hash,
        )

        response = self.client.post(
            reverse("password-reset-confirm"),
            {
                "uid": params["uid"][0],
                "token": params["token"][0],
                "new_password": "ChangedPassword456!",
            },
        )

        self.assertEqual(response.status_code, 200)

        reset_token.refresh_from_db()
        self.assertIsNotNone(reset_token.used_at)
        self.assertIsNone(reset_token.revoked_at)
        self.assertTrue(
            PasswordResetAudit.objects.filter(
                user=self.user,
                event=PasswordResetAudit.Event.CONFIRMED,
            ).exists()
        )
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("ChangedPassword456!"))

    def test_old_login_tokens_stop_working_after_password_change(self):
        login = self.client.post(
            reverse("auth-login"),
            {
                "email": self.user.email,
                "password": "ExamplePass123!",
            },
        ).json()

        authentication = JWTAuthentication()
        old_access = authentication.get_validated_token(login["access"])

        self.assertEqual(authentication.get_user(old_access), self.user)

        link = self.request_reset_link()
        params = parse_qs(link.query)

        response = self.client.post(
            reverse("password-reset-confirm"),
            {
                "uid": params["uid"][0],
                "token": params["token"][0],
                "new_password": "ChangedPassword456!",
            },
        )

        self.assertEqual(response.status_code, 200)

        refreshed_access = RefreshToken(login["refresh"]).access_token

        for access in (old_access, refreshed_access):
            with self.subTest(token=access):
                with self.assertRaises(AuthenticationFailed):
                    authentication.get_user(access)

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
        first_response = self.client.post(self.url, {"email": self.user.email})
        self.assertEqual(first_response.status_code, 200)

        first_token = PasswordResetToken.objects.get(user=self.user)
        self.assertTrue(is_reset_token_valid(first_token))

        mail.outbox.clear()

        with mock.patch("users.views.send_mail", side_effect=OSError):
            with self.assertLogs("users.views", level="ERROR"):
                failed_response = self.client.post(self.url, {"email": self.user.email})

        self.assertEqual(failed_response.status_code, 200)
        self.assertEqual(
            failed_response.json(),
            {"detail": "If the email exists, you will receive reset instructions."},
        )

        first_token.refresh_from_db()

        self.assertTrue(is_reset_token_valid(first_token))
        self.assertEqual(PasswordResetToken.objects.count(), 1)
        self.assertEqual(PasswordResetAudit.objects.count(), 1)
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
        self.assertEqual(
            PasswordResetAudit.objects.filter(
                event=PasswordResetAudit.Event.REQUESTED,
            ).count(),
            5,
        )
        self.assertEqual(
            PasswordResetAudit.objects.filter(
                event=PasswordResetAudit.Event.REVOKED,
            ).count(),
            4,
        )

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

    def test_new_reset_request_revokes_previous_token(self):
        self.request_reset_link()

        first_token = PasswordResetToken.objects.get(user=self.user)

        response = self.client.post(
            self.url,
            {"email": self.user.email},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 2)

        first_token.refresh_from_db()
        second_token = PasswordResetToken.objects.exclude(pk=first_token.pk).get(
            user=self.user
        )

        self.assertIsNotNone(first_token.revoked_at)
        self.assertIsNone(second_token.revoked_at)
        self.assertIsNone(second_token.used_at)
        self.assertTrue(is_reset_token_valid(second_token))
        self.assertTrue(
            PasswordResetAudit.objects.filter(
                user=self.user,
                event=PasswordResetAudit.Event.REVOKED,
            ).exists()
        )

    def test_revoked_token_cannot_reset_password(self):
        first_link = self.request_reset_link()
        first_params = parse_qs(first_link.query)

        response = self.client.post(
            self.url,
            {"email": self.user.email},
        )

        self.assertEqual(response.status_code, 200)

        first_uid = first_params["uid"][0]
        first_token = first_params["token"][0]

        confirm_url = reverse("password-reset-confirm")
        confirm_response = self.client.post(
            confirm_url,
            {
                "uid": first_uid,
                "token": first_token,
                "new_password": "NewPassword123!",
            },
            format="json",
        )

        self.assertEqual(confirm_response.status_code, 400)

        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("ExamplePass123!"))

    def test_used_token_cannot_reset_password_twice(self):
        link = self.request_reset_link()
        params = parse_qs(link.query)

        confirm_url = reverse("password-reset-confirm")

        first_response = self.client.post(
            confirm_url,
            {
                "uid": params["uid"][0],
                "token": params["token"][0],
                "new_password": "NewPassword123!",
            },
            format="json",
        )

        self.assertEqual(first_response.status_code, 200)

        second_response = self.client.post(
            confirm_url,
            {
                "uid": params["uid"][0],
                "token": params["token"][0],
                "new_password": "AnotherPassword456!",
            },
            format="json",
        )

        self.assertEqual(second_response.status_code, 400)

        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("NewPassword123!"))
        self.assertFalse(self.user.check_password("AnotherPassword456!"))
        self.assertEqual(get_metric("confirms"), 2)

    def test_weak_password_does_not_consume_reset_token(self):
        link = self.request_reset_link()
        params = parse_qs(link.query)

        token = PasswordResetToken.objects.get(
            token_hash=hash_reset_token(params["token"][0])
        )

        response = self.client.post(
            reverse("password-reset-confirm"),
            {
                "uid": params["uid"][0],
                "token": params["token"][0],
                "new_password": "123",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

        self.user.refresh_from_db()
        token.refresh_from_db()

        self.assertTrue(self.user.check_password("ExamplePass123!"))
        self.assertIsNone(token.used_at)
        self.assertIsNone(token.revoked_at)
        self.assertFalse(
            PasswordResetAudit.objects.filter(
                user=self.user,
                event=PasswordResetAudit.Event.CONFIRMED,
            ).exists()
        )

    def test_expired_token_cannot_reset_password(self):
        link = self.request_reset_link()
        params = parse_qs(link.query)

        token = PasswordResetToken.objects.get(
            token_hash=hash_reset_token(params["token"][0])
        )

        token.expires_at = timezone.now() - timedelta(seconds=1)
        token.save(update_fields=["expires_at"])

        response = self.client.post(
            reverse("password-reset-confirm"),
            {
                "uid": params["uid"][0],
                "token": params["token"][0],
                "new_password": "NewPassword123!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("ExamplePass123!"))

        self.assertEqual(get_metric("expired"), 1)

    def test_get_reset_token_returns_none_for_unknown_token(self):
        token = get_reset_token("unknown-token")

        self.assertIsNone(token)

    def test_validate_reset_token_returns_false_for_unknown_token(self):
        result = validate_reset_token("unknown-token")

        self.assertFalse(result)

    def test_get_user_by_uid_returns_none_for_invalid_uid(self):
        user = get_user_by_uid("invalid-base64!!!")

        self.assertIsNone(user)

    def test_password_change_outside_reset_revokes_active_tokens(self):
        link = self.request_reset_link()
        params = parse_qs(link.query)

        token = PasswordResetToken.objects.get(
            token_hash=hash_reset_token(params["token"][0])
        )

        self.user.set_password("ChangedOutsideReset456!")
        self.user.save(update_fields=["password"])

        token.refresh_from_db()

        self.assertIsNotNone(token.revoked_at)
        self.assertFalse(is_reset_token_valid(token))
        self.assertTrue(
            PasswordResetAudit.objects.filter(
                user=self.user,
                event=PasswordResetAudit.Event.REVOKED,
            ).exists()
        )

    def test_profile_update_does_not_revoke_active_tokens(self):
        link = self.request_reset_link()
        params = parse_qs(link.query)

        token = PasswordResetToken.objects.get(
            token_hash=hash_reset_token(params["token"][0])
        )

        self.user.first_name = "Olya"
        self.user.save(update_fields=["first_name"])

        token.refresh_from_db()

        self.assertIsNone(token.revoked_at)
        self.assertTrue(is_reset_token_valid(token))

    def test_response_is_same_for_known_and_unknown_email(self):
        known = self.client.post(
            self.url,
            {"email": self.user.email},
        )
        unknown = self.client.post(
            self.url,
            {"email": "nobody@example.com"},
        )

        self.assertEqual(known.status_code, 200)
        self.assertEqual(unknown.status_code, 200)
        self.assertEqual(known.json(), unknown.json())

    def test_email_change_revokes_active_reset_tokens(self):
        link = self.request_reset_link()
        params = parse_qs(link.query)

        token = PasswordResetToken.objects.get(
            token_hash=hash_reset_token(params["token"][0])
        )

        self.user.email = "new-email@example.com"
        self.user.save(update_fields=["email"])

        token.refresh_from_db()

        self.assertIsNotNone(token.revoked_at)
        self.assertFalse(is_reset_token_valid(token))
        self.assertTrue(
            PasswordResetAudit.objects.filter(
                user=self.user,
                event=PasswordResetAudit.Event.REVOKED,
            ).exists()
        )

    def test_reset_link_requested_after_email_change_is_valid(self):
        self.user.email = "new-email@example.com"
        self.user.save(update_fields=["email"])

        link = self.request_reset_link()
        params = parse_qs(link.query)

        token = PasswordResetToken.objects.get(
            token_hash=hash_reset_token(params["token"][0])
        )

        self.assertTrue(is_reset_token_valid(token))

    def test_last_login_update_does_not_revoke_active_tokens(self):
        link = self.request_reset_link()
        params = parse_qs(link.query)

        token = PasswordResetToken.objects.get(
            token_hash=hash_reset_token(params["token"][0])
        )

        self.user.last_login = timezone.now()
        self.user.save(update_fields=["last_login"])

        token.refresh_from_db()

        self.assertIsNone(token.revoked_at)
        self.assertTrue(is_reset_token_valid(token))

    def test_missing_fields_return_400(self):
        test_cases = [
            {"token": "some-token", "new_password": "ChangedPassword456!"},
            {"uid": "some-uid", "new_password": "ChangedPassword456!"},
            {"uid": "some-uid", "token": "some-token"},
        ]

        for data in test_cases:
            with self.subTest(data=data):
                response = self.client.post(
                    reverse("password-reset-confirm"),
                    data,
                    format="json",
                )

                self.assertEqual(response.status_code, 400)

    def test_invalid_uid_returns_400(self):
        response = self.client.post(
            reverse("password-reset-confirm"),
            {
                "uid": "invalid-uid",
                "token": "some-token",
                "new_password": "ChangedPassword456!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.data["detail"],
            "Invalid or expired password reset link.",
        )

        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("ExamplePass123!"))

    def test_password_reset_does_not_overwrite_other_user_fields(self):
        self.user.first_name = "Olya"
        self.user.save(update_fields=["first_name"])

        link = self.request_reset_link()
        params = parse_qs(link.query)

        response = self.client.post(
            reverse("password-reset-confirm"),
            {
                "uid": params["uid"][0],
                "token": params["token"][0],
                "new_password": "ChangedPassword456!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.user.refresh_from_db()

        self.assertEqual(self.user.first_name, "Olya")
        self.assertTrue(self.user.check_password("ChangedPassword456!"))
