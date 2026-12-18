from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase
from .models import StartupProfile, Tag


User = get_user_model()

class StartupListAPITests(APITestCase):

    def setUp(self):
        self.craft = Tag.objects.create(name="craft")
        self.food = Tag.objects.create(name="food")

        for i in range(10):
            user = User.objects.create_user(
                **{User.USERNAME_FIELD: f"user{i}@example.com"},
                password="pass12345",
            )

            profile = StartupProfile.objects.create(
                user=user,
                company_name=f"Startup {i}",
                description=f"Description {i}",
                location="Lviv",
            )
            profile.tags.add(self.craft if i % 2 == 0 else self.food)

        self.url = reverse("startup-list")

    def test_list_returns_200(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertLessEqual(len(response.data["results"]), 8)

    def test_response_format(self):
        response = self.client.get(self.url)
        item = response.data["results"][0]
        for key in (
            "id", "company_name", "short_description",
            "thumbnail_url", "location", "tags",
        ):
            self.assertIn(key, item)

    def test_default_page_size_is_8(self):
        response = self.client.get(self.url)
        self.assertEqual(response.data["count"], 10)
        self.assertEqual(len(response.data["results"]), 8)
        self.assertIsNotNone(response.data["next"])

    def test_custom_page_size(self):
        response = self.client.get(self.url, {"page_size": 3})
        self.assertEqual(len(response.data["results"]), 3)

    def test_second_page(self):
        response = self.client.get(self.url, {"page": 2})
        self.assertEqual(len(response.data["results"]), 2)
        self.assertIsNone(response.data["next"])

    def test_filter_by_tag(self):
        response = self.client.get(self.url, {"tag": "craft"})
        self.assertEqual(response.data["count"], 5)
        for item in response.data["results"]:
            self.assertIn("craft", item["tags"])

    def test_search_by_company_name(self):
        response = self.client.get(self.url, {"search": "Startup 3"})
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(
            response.data["results"][0]["company_name"], "Startup 3"
        )
