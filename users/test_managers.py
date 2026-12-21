from django.contrib.auth import get_user_model
from django.test import TestCase

User = get_user_model()


class UserManagerTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            email="test@example.com",
            password="TestPassword123!",
        )

    async def test_async_get_by_natural_key(self):
        user = await User.objects.aget_by_natural_key("  TEST@EXAMPLE.COM  ")
        self.assertEqual(user.pk, self.user.pk)

    def test_create_user_without_email(self):
        for email in ("", "   ", None):
            with self.subTest(email=email), self.assertRaisesMessage(
                ValueError, "An email address is required."
            ):
                User.objects.create_user(
                    email=email,
                    password="TestPassword123!",
                )
