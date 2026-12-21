from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.test import TestCase

from core.models import Location
from startups.models import StartupProfile

from .models import InvestorProfile, SavedStartup

User = get_user_model()


class InvestorModelTests(TestCase):
    fixtures = ["task4_initial_data"]

    def test_investor_profile_has_expected_fields_and_relations(self):
        profile = InvestorProfile.objects.get()
        self.assertEqual(profile.user.role, User.Role.INVESTOR)
        self.assertEqual(profile.user.investor_profile, profile)
        self.assertEqual(profile.location.city, "Lviv")
        self.assertEqual(
            InvestorProfile._meta.get_field("company_website").max_length, 2048
        )
        self.assertEqual(InvestorProfile._meta.get_field("logo_path").max_length, 255)

    def test_same_account_can_have_both_profile_types(self):
        startup = StartupProfile.objects.get()
        investor = InvestorProfile.objects.create(
            user=startup.user, location=Location.objects.get()
        )
        self.assertEqual(startup.user.investor_profile, investor)

    def test_one_investor_profile_per_user(self):
        profile = InvestorProfile.objects.get()
        with self.assertRaises(IntegrityError), transaction.atomic():
            InvestorProfile.objects.create(user=profile.user, location=profile.location)

    def test_location_is_protected_when_in_use(self):
        with self.assertRaises(ProtectedError):
            InvestorProfile.objects.get().location.delete()

    def test_saved_startup_is_unique_per_investor_and_cascades(self):
        investor = InvestorProfile.objects.get()
        startup = StartupProfile.objects.get()
        saved = SavedStartup.objects.create(
            investor=investor, startup=startup, notes="Review later"
        )
        self.assertEqual(investor.saved_startups.get(), saved)
        self.assertEqual(startup.saved_by_investors.get(), saved)
        with self.assertRaises(IntegrityError), transaction.atomic():
            SavedStartup.objects.create(investor=investor, startup=startup)
        startup.delete()
        self.assertFalse(SavedStartup.objects.filter(pk=saved.pk).exists())
