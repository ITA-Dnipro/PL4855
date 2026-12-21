from django.test import SimpleTestCase

from startups.models import StartupProfile

from .models import InvestorProfile, SavedStartup


class SavedStartupStringTests(SimpleTestCase):
    def test_saved_startup_string_representation(self):
        investor = InvestorProfile(company_name="Test Investor")
        startup = StartupProfile(company_name="Test Startup")

        saved_startup = SavedStartup(
            investor=investor,
            startup=startup,
        )

        self.assertEqual(
            str(saved_startup),
            f"{investor} \u2192 {startup}",
        )
