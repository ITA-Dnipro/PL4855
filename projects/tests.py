from decimal import Decimal
from uuid import UUID

from django.core.exceptions import ValidationError
from django.db import DataError, IntegrityError, models, transaction
from django.db.models.deletion import ProtectedError
from django.test import TestCase

from startups.models import Tag

from .models import Project, ProjectAttachment, ProjectAudit


class ProjectModelTests(TestCase):
    fixtures = ["task4_initial_data"]

    def test_fixture_project_relations_and_field_types(self):
        project = Project.objects.get()
        self.assertEqual(project.startup.company_name, "Demo Startup")
        self.assertEqual(project.startup.projects.get(), project)
        self.assertEqual(project.industry.name, "Demo technology")
        self.assertEqual(project.target_amount, Decimal("50000.00"))
        self.assertEqual(project.raised_amount, Decimal("10000.00"))
        self.assertIsInstance(
            Project._meta.get_field("team_size"), models.PositiveSmallIntegerField
        )
        self.assertEqual(Project._meta.get_field("project_website").max_length, 2048)

    def test_nonnegative_funding_valid_team_size_and_choices(self):
        project = Project.objects.get()
        invalid = [
            {"target_amount": Decimal("-1.00")},
            {"raised_amount": Decimal("-1.00")},
            {"team_size": 0},
            {"stage": "invalid"},
            {"status": "invalid"},
        ]
        for fields in invalid:
            with self.subTest(fields=fields):
                with self.assertRaises(IntegrityError), transaction.atomic():
                    Project.objects.filter(pk=project.pk).update(**fields)

    def test_team_size_overflow(self):
        # PostgreSQL rejects smallint overflow before evaluating the check.
        with self.assertRaises((DataError, IntegrityError)), transaction.atomic():
            Project.objects.update(team_size=32768)

    def test_project_website_is_validated_as_url(self):
        project = Project.objects.get()
        project.project_website = "not-a-url"
        with self.assertRaises(ValidationError):
            project.full_clean()

    def test_industry_is_protected_when_in_use(self):
        with self.assertRaises(ProtectedError):
            Project.objects.get().industry.delete()

    def create_project(self, title="Проєкт"):
        project = Project.objects.get(slug="demo-project")
        return Project.objects.create(
            startup=project.startup,
            industry=project.industry,
            title=title,
            description="A test project",
            target_amount=Decimal("1000"),
        )

    def test_create_project_and_tags(self):
        project = self.create_project()
        self.assertIsInstance(project.pk, UUID)
        self.assertEqual(project.status, "idea")
        self.assertEqual(project.visibility, "public")
        self.assertEqual(project.currency, "UAH")
        self.assertEqual(project.raised_amount, 0)
        self.assertTrue(project.slug.startswith("проєкт-"))
        project.full_clean()
        tag = Tag.objects.create(name="Robotics")
        project.tags.add(tag)
        self.assertEqual(tag.projects.get(), project)
        self.assertIn(project, project.startup.projects.all())

    def test_slug_is_unique_and_stable(self):
        project = self.create_project()
        other = self.create_project()
        self.assertNotEqual(project.slug, other.slug)
        original = project.slug
        project.title = "New name"
        project.save()
        project.refresh_from_db()
        self.assertEqual(project.slug, original)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Project.objects.filter(pk=other.pk).update(slug=original)

    def test_visibility_and_description_validation(self):
        project = self.create_project("!!!")
        self.assertTrue(project.slug.startswith("project-"))
        project.short_description = "x" * 501
        with self.assertRaises(ValidationError):
            project.full_clean()
        with self.assertRaises(IntegrityError), transaction.atomic():
            Project.objects.filter(pk=project.pk).update(visibility="unknown")

    def test_attachment_and_audit_relations(self):
        project = self.create_project()
        attachment = ProjectAttachment.objects.create(
            project=project, upload="projects/deck.pdf", type="pdf"
        )
        self.assertEqual(project.attachments.get(), attachment)
        with self.assertRaises(IntegrityError), transaction.atomic():
            ProjectAttachment.objects.filter(pk=attachment.pk).update(type="other")
        entry = ProjectAudit.objects.create(
            project=project,
            user=project.startup.user,
            changes={"status": ["idea", "mvp"]},
        )
        self.assertEqual(project.audit_entries.get().changes, entry.changes)
        self.assertEqual(entry.user.project_audits.get(), entry)
        project.delete()
        self.assertFalse(ProjectAttachment.objects.filter(pk=attachment.pk).exists())
