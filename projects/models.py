import uuid
from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxLengthValidator, MinValueValidator
from django.db import models
from django.utils.text import slugify


class Project(models.Model):
    class Stage(models.TextChoices):
        IDEA = "idea", "Idea"
        MVP = "mvp", "MVP"
        EARLY = "early_stage", "Early stage"
        GROWTH = "growth", "Growth"

    class PublicationStatus(models.TextChoices):
        DRAFT = "draft", "Draft"
        ACTIVE = "active", "Active"
        COMPLETED = "completed", "Completed"
        ARCHIVED = "archived", "Archived"

    class Status(models.TextChoices):
        IDEA = "idea", "Idea"
        MVP = "mvp", "MVP"
        FUNDRAISING = "fundraising", "Fundraising"
        FUNDED = "funded", "Funded"
        CLOSED = "closed", "Closed"

    class Visibility(models.TextChoices):
        PUBLIC = "public", "Public"
        PRIVATE = "private", "Private"
        UNLISTED = "unlisted", "Unlisted"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    legacy_id = models.BigIntegerField(null=True, unique=True, editable=False)
    slug = models.SlugField(max_length=255, unique=True, blank=True, allow_unicode=True)
    short_description = models.TextField(
        max_length=500, blank=True, validators=[MaxLengthValidator(500)]
    )
    currency = models.CharField(max_length=3, default="UAH")
    tags = models.ManyToManyField("startups.Tag", related_name="projects", blank=True)
    viewers = models.ManyToManyField(
        settings.AUTH_USER_MODEL, related_name="shared_projects", editable=False
    )
    visibility = models.CharField(
        max_length=10, choices=Visibility.choices, default=Visibility.PUBLIC
    )
    publication_status = models.CharField(
        max_length=20,
        choices=PublicationStatus.choices,
        default=PublicationStatus.DRAFT,
    )
    startup = models.ForeignKey(
        "startups.StartupProfile", on_delete=models.CASCADE, related_name="projects"
    )
    title = models.CharField(max_length=255)
    description = models.TextField()
    industry = models.ForeignKey(
        "core.Industry", on_delete=models.PROTECT, related_name="projects"
    )
    stage = models.CharField(max_length=20, choices=Stage.choices, default=Stage.IDEA)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.IDEA
    )
    team_size = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MinValueValidator(1)]
    )
    target_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    raised_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    project_website = models.URLField(max_length=2048, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "projects"
        ordering = ("-created_at", "-pk")
        constraints = [
            models.CheckConstraint(
                condition=models.Q(target_amount__gte=0),
                name="project_goal_nonnegative",
            ),
            models.CheckConstraint(
                condition=models.Q(raised_amount__gte=0),
                name="project_received_nonnegative",
            ),
            models.CheckConstraint(
                condition=models.Q(team_size__isnull=True)
                | models.Q(team_size__gte=1, team_size__lte=32767),
                name="project_valid_team_size",
            ),
            models.CheckConstraint(
                condition=models.Q(stage__in=("idea", "mvp", "early_stage", "growth")),
                name="project_valid_stage",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    publication_status__in=("draft", "active", "completed", "archived")
                ),
                name="project_valid_publication",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    status__in=("idea", "mvp", "fundraising", "funded", "closed")
                ),
                name="project_valid_status",
            ),
            models.CheckConstraint(
                condition=models.Q(visibility__in=("public", "private", "unlisted")),
                name="project_valid_visibility",
            ),
        ]
        indexes = [
            models.Index(fields=("status", "-created_at"), name="project_status_date"),
            models.Index(fields=("industry", "stage"), name="project_industry_stage"),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            stem = (
                slugify(self.title, allow_unicode=True)[:220].rstrip("-") or "project"
            )
            key = str(self.pk).replace("-", "")
            self.slug = f"{stem}-{key}"
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class ProjectAttachment(models.Model):
    class Type(models.TextChoices):
        IMAGE = "image", "Image"
        PDF = "pdf", "PDF"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(
        Project, on_delete=models.CASCADE, related_name="attachments"
    )
    upload = models.FileField(upload_to="projects/%Y/%m/", max_length=255)
    type = models.CharField(max_length=8, choices=Type.choices)
    order = models.PositiveIntegerField(default=0)
    caption = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ("order", "pk")
        constraints = [
            models.CheckConstraint(
                condition=models.Q(type__in=("image", "pdf")),
                name="project_attachment_type",
            ),
        ]


class ProjectAudit(models.Model):
    project = models.ForeignKey(
        Project, on_delete=models.CASCADE, related_name="audit_entries"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="project_audits",
    )
    timestamp = models.DateTimeField(auto_now_add=True)
    changes = models.JSONField(default=dict)

    class Meta:
        ordering = ("-timestamp", "-pk")
        indexes = [
            models.Index(fields=("project", "-timestamp"), name="project_audit_time")
        ]


class StartupProjectAdmin(models.Model):
    startup = models.ForeignKey(
        "startups.StartupProfile",
        on_delete=models.CASCADE,
        related_name="project_admins",
    )
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("startup", "user"), name="unique_startup_project_admin"
            ),
        ]
