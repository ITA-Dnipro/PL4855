from datetime import timedelta

from django.contrib.auth import authenticate, get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import PasswordResetToken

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


class PasswordResetTokenAdminTests(TestCase):
    def test_admin_can_revoke_active_token(self):
        user = User.objects.create_user(
            email="user@example.com",
            password="ExamplePass123!",
        )
        admin = User.objects.create_superuser(
            email="admin@example.com",
            password="ExamplePass123!",
        )

        now = timezone.now()

        active_token = PasswordResetToken.objects.create(
            user=user,
            token_hash="a" * 64,
            expires_at=now + timedelta(hours=1),
        )

        used_token = PasswordResetToken.objects.create(
            user=user,
            token_hash="b" * 64,
            expires_at=now + timedelta(hours=1),
            used_at=now,
        )

        self.client.force_login(admin)

        response = self.client.post(
            reverse("admin:users_passwordresettoken_changelist"),
            {
                "action": "revoke_selected_tokens",
                "_selected_action": [active_token.pk, used_token.pk],
                "index": 0,
            },
        )

        self.assertEqual(response.status_code, 302)

        active_token.refresh_from_db()
        used_token.refresh_from_db()

        self.assertIsNotNone(active_token.revoked_at)
        self.assertIsNotNone(used_token.used_at)
        self.assertIsNone(used_token.revoked_at)

    def test_admin_can_view_reset_tokens(self):
        admin = User.objects.create_superuser(
            email="admin@example.com",
            password="ExamplePass123!",
        )

        user = User.objects.create_user(
            email="user@example.com",
            password="ExamplePass123!",
        )

        PasswordResetToken.objects.create(
            user=user,
            token_hash="c" * 64,
            expires_at=timezone.now() + timedelta(hours=1),
        )

        self.client.force_login(admin)

        response = self.client.get(reverse("admin:users_passwordresettoken_changelist"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "user@example.com")

    def test_admin_cannot_add_password_reset_token(self):
        admin = User.objects.create_superuser(
            email="admin@example.com",
            password="ExamplePass123!",
        )
        self.client.force_login(admin)

        response = self.client.get(reverse("admin:users_passwordresettoken_add"))

        self.assertEqual(response.status_code, 403)
