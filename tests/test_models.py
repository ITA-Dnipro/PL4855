"""Baseline model tests.

User tests use the project's configured user model, so they pass with the
default ``auth.User`` and with the custom email-based model from issue #4.
StartupProfile tests are skipped until the model from issue #11 is merged.
"""

import pytest
from django.apps import apps
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction

pytestmark = [pytest.mark.django_db, pytest.mark.models]

User = get_user_model()
PASSWORD = "ExamplePass123!"


def make_user(identifier="demo@example.com", **extra):
    credentials = {User.USERNAME_FIELD: identifier}
    return User.objects.create_user(password=PASSWORD, **credentials, **extra)


def get_startup_profile_model():
    try:
        return apps.get_model("startups", "StartupProfile")
    except LookupError:
        pytest.skip("startups.StartupProfile is not available yet (issue #11)")


@pytest.fixture
def user():
    return make_user()


@pytest.fixture
def startup_profile(user):
    StartupProfile = get_startup_profile_model()
    return StartupProfile.objects.create(
        user=user,
        company_name="Demo Startup",
        description="An example startup.",
        location="Lviv",
    )


class TestUser:
    def test_create_user_hashes_password(self, user):
        assert user.pk is not None
        assert user.password != PASSWORD
        assert user.check_password(PASSWORD)

    def test_new_user_is_active_and_not_staff(self, user):
        assert user.is_active
        assert not user.is_staff
        assert not user.is_superuser

    def test_identifier_is_unique(self, user):
        with pytest.raises(IntegrityError), transaction.atomic():
            make_user(user.get_username())

    def test_create_superuser_sets_flags(self):
        admin = User.objects.create_superuser(
            password=PASSWORD, **{User.USERNAME_FIELD: "admin@example.com"}
        )
        assert admin.is_staff
        assert admin.is_superuser

    def test_str_returns_identifier(self, user):
        assert str(user) == user.get_username()


class TestStartupProfile:
    def test_profile_is_linked_to_user(self, startup_profile, user):
        assert startup_profile.user == user
        assert str(startup_profile) == "Demo Startup"

    def test_one_profile_per_user(self, startup_profile, user):
        StartupProfile = type(startup_profile)
        with pytest.raises(IntegrityError), transaction.atomic():
            StartupProfile.objects.create(
                user=user, company_name="Second", description="", location=""
            )

    def test_tags_are_optional_and_many_to_many(self, startup_profile):
        assert startup_profile.tags.count() == 0
        Tag = apps.get_model("startups", "Tag")
        fintech = Tag.objects.create(name="fintech")
        startup_profile.tags.add(fintech)
        assert list(fintech.startups.all()) == [startup_profile]

    def test_profile_is_deleted_with_user(self, startup_profile, user):
        StartupProfile = type(startup_profile)
        user.delete()
        assert not StartupProfile.objects.filter(pk=startup_profile.pk).exists()

    def test_public_fields_are_optional(self, startup_profile):
        startup_profile.refresh_from_db()
        assert startup_profile.short_description == ""
        assert startup_profile.contact_email == ""
        assert startup_profile.contact_phone == ""
        assert startup_profile.website == ""
        assert not startup_profile.logo
        assert not startup_profile.hero_image
        assert startup_profile.created_at is not None
        assert startup_profile.updated_at is not None

    def test_slug_is_generated_from_company_name(self, startup_profile):
        assert startup_profile.slug == "demo-startup"

    def test_slug_is_unique_for_same_company_name(self, startup_profile):
        StartupProfile = type(startup_profile)
        second = StartupProfile.objects.create(
            user=make_user("second@example.com"),
            company_name="Demo Startup",
            description="",
            location="",
        )
        assert second.slug == "demo-startup-2"

    def test_given_slug_is_kept(self, user):
        StartupProfile = get_startup_profile_model()
        profile = StartupProfile.objects.create(
            user=user,
            company_name="Demo Startup",
            slug="custom-slug",
            description="",
            location="",
        )
        assert profile.slug == "custom-slug"
