from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import FooterLink, ForWhomCard, HeroImage, HeroSection, WhyWorthItem


class LandingContentApiTests(APITestCase):
    url = reverse("landing-content")

    def setUp(self):
        HeroSection.objects.all().delete()
        ForWhomCard.objects.all().delete()
        WhyWorthItem.objects.all().delete()
        FooterLink.objects.all().delete()

    def test_url_path(self):
        self.assertEqual(self.url, "/api/content/landing/")

    def test_empty_database_returns_empty_structure(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.json(),
            {
                "hero": {
                    "title": "",
                    "subtitle": "",
                    "cta_text": "",
                    "hero_images": [],
                },
                "for_whom": [],
                "why_worth": [],
                "footer_links": {"left": [], "right": []},
            },
        )

    def test_returns_full_structure(self):
        hero = HeroSection.objects.create(title="Hero", subtitle="Sub", cta_text="Join")
        HeroImage.objects.create(hero=hero, image_url="/b.jpg", order=2)
        HeroImage.objects.create(hero=hero, image_url="/a.jpg", order=1)
        ForWhomCard.objects.create(icon="designer", title="Designers", desc="D")
        WhyWorthItem.objects.create(title="Why", desc="Because")
        FooterLink.objects.create(column="left", label="About", url="/about/")
        FooterLink.objects.create(column="right", label="Terms", url="/terms/")

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.json(),
            {
                "hero": {
                    "title": "Hero",
                    "subtitle": "Sub",
                    "cta_text": "Join",
                    "hero_images": ["/a.jpg", "/b.jpg"],
                },
                "for_whom": [{"icon": "designer", "title": "Designers", "desc": "D"}],
                "why_worth": [{"title": "Why", "desc": "Because"}],
                "footer_links": {
                    "left": [{"label": "About", "url": "/about/"}],
                    "right": [{"label": "Terms", "url": "/terms/"}],
                },
            },
        )

    def test_cards_are_sorted_by_order(self):
        ForWhomCard.objects.create(icon="b", title="Second", desc="", order=2)
        ForWhomCard.objects.create(icon="a", title="First", desc="", order=1)

        response = self.client.get(self.url)

        titles = [card["title"] for card in response.json()["for_whom"]]
        self.assertEqual(titles, ["First", "Second"])


class LandingInitialDataTests(APITestCase):
    def test_migration_fills_all_sections(self):
        response = self.client.get(reverse("landing-content"))
        data = response.json()

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(data["hero"]["title"], "Where startups meet investors")
        self.assertTrue(data["hero"]["hero_images"])
        self.assertTrue(data["for_whom"])
        self.assertTrue(data["why_worth"])
        self.assertTrue(data["footer_links"]["left"])
        self.assertTrue(data["footer_links"]["right"])
