from urllib.parse import parse_qs, urlparse

from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils.http import urlsafe_base64_decode

User = get_user_model()


class UserModelTests(TestCase):
    def test_email_is_login_and_password_is_hashed(self):
        user = User.objects.create_user(
            email="  Alice@Example.COM ",
            password="ExamplePass123!",
            role=User.Role.INVESTOR,
        )
        self.assertEqual(user.email, "alice@example.com")
        self.assertEqual(User.USERNAME_FIELD, "email")
        self.assertFalse(user.is_staff)
        self.assertTrue(user.check_password("ExamplePass123!"))
        self.assertNotEqual(user.password, "ExamplePass123!")
        self.assertEqual(
            authenticate(email="ALICE@EXAMPLE.COM", password="ExamplePass123!"),
            user,
        )

    def test_email_is_case_insensitively_unique_in_database(self):
        User.objects.create_user(email="alice@example.com")
        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.bulk_create([User(email="ALICE@example.com")])

    def test_invalid_role_is_rejected(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.create_user(email="invalid@example.com", role="invalid")

    def test_create_superuser_and_admin_add_page(self):
        user = User.objects.create_superuser(
            email="admin@example.com", password="ExamplePass123!"
        )
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)
        self.client.force_login(user)
        self.assertEqual(
            self.client.get(reverse("admin:users_user_add")).status_code, 200
        )

    def test_superuser_flags_cannot_be_false(self):
        with self.assertRaises(ValueError):
            User.objects.create_superuser(
                email="admin@example.com", password="ExamplePass123!", is_staff=False
            )

    def test_admin_add_user_hashes_password(self):
        admin = User.objects.create_superuser(
            email="admin@example.com", password="ExamplePass123!"
        )
        self.client.force_login(admin)
        response = self.client.post(
            reverse("admin:users_user_add"),
            {
                "email": "new@example.com",
                "role": User.Role.INVESTOR,
                "usable_password": "true",
                "password1": "StrongExamplePass987!",
                "password2": "StrongExamplePass987!",
                "_save": "Save",
            },
        )
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(email="new@example.com")
        self.assertTrue(user.check_password("StrongExamplePass987!"))


class DemoAdminTests(TestCase):
    fixtures = ["task4_initial_data"]

    def test_fixture_counts_and_administration_get(self):
        from investors.models import InvestorProfile
        from projects.models import Project
        from startups.models import StartupProfile

        self.assertEqual(User.objects.count(), 2)
        self.assertEqual(StartupProfile.objects.count(), 1)
        self.assertEqual(InvestorProfile.objects.count(), 1)
        self.assertEqual(Project.objects.count(), 1)
        self.assertFalse(
            User.objects.get(email="startup-demo@example.com").has_usable_password()
        )
        pages = {
            "admin:users_user_changelist": "startup-demo@example.com",
            "admin:investors_investorprofile_changelist": "Demo Investor",
            "admin:projects_project_changelist": "Demo Project",
        }
        for name in pages:
            with self.subTest(name=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 302)

        admin = User.objects.create_superuser(
            email="admin@example.com", password="ExamplePass123!"
        )
        self.client.force_login(admin)
        for name, expected in pages.items():
            with self.subTest(name=name):
                self.assertContains(self.client.get(reverse(name)), expected)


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

    def test_sixth_request_is_throttled(self):
        for _ in range(5):
            response = self.client.post(self.url, {"email": "olya@example.com"})
            self.assertEqual(response.status_code, 200)

        response = self.client.post(self.url, {"email": "olya@example.com"})

        self.assertEqual(response.status_code, 429)
        self.assertEqual(len(mail.outbox), 5)
