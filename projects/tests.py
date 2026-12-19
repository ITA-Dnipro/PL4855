from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import IntegrityError, models, transaction
from django.db.models.deletion import ProtectedError
from django.test import TestCase

from .models import Project


class ProjectModelTests(TestCase):
    fixtures = ["task4_initial_data"]

    def test_fixture_project_relations_and_field_types(self):
        project = Project.objects.get()
        self.assertEqual(project.startup.company_name, "Demo Startup")
        self.assertEqual(project.startup.projects.get(), project)
        self.assertEqual(project.industry.name, "Demo technology")
        self.assertEqual(project.funding_goal, Decimal("50000.00"))
        self.assertEqual(project.funding_received, Decimal("10000.00"))
        self.assertIsInstance(
            Project._meta.get_field("team_size"), models.PositiveSmallIntegerField
        )
        self.assertEqual(Project._meta.get_field("project_website").max_length, 2048)

    def test_nonnegative_funding_valid_team_size_and_choices(self):
        project = Project.objects.get()
        invalid = [
            {"funding_goal": Decimal("-1.00")},
            {"funding_received": Decimal("-1.00")},
            {"team_size": 0},
            {"team_size": 32768},
            {"stage": "invalid"},
            {"status": "invalid"},
        ]
        for fields in invalid:
            with self.subTest(fields=fields):
                with self.assertRaises(IntegrityError), transaction.atomic():
                    Project.objects.filter(pk=project.pk).update(**fields)

    def test_project_website_is_validated_as_url(self):
        project = Project.objects.get()
        project.project_website = "not-a-url"
        with self.assertRaises(ValidationError):
            project.full_clean()

    def test_industry_is_protected_when_in_use(self):
        with self.assertRaises(ProtectedError):
            Project.objects.get().industry.delete()
