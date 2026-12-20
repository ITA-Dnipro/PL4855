from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models


class Project(models.Model):
    class Stage(models.TextChoices):
        IDEA = "idea", "Idea"
        MVP = "mvp", "MVP"
        EARLY = "early_stage", "Early stage"
        GROWTH = "growth", "Growth"

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        ACTIVE = "active", "Active"
        COMPLETED = "completed", "Completed"
        ARCHIVED = "archived", "Archived"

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
        max_length=20, choices=Status.choices, default=Status.DRAFT
    )
    team_size = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MinValueValidator(1)]
    )
    funding_goal = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    funding_received = models.DecimalField(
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
                condition=models.Q(funding_goal__gte=0), name="project_goal_nonnegative"
            ),
            models.CheckConstraint(
                condition=models.Q(funding_received__gte=0),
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
                    status__in=("draft", "active", "completed", "archived")
                ),
                name="project_valid_status",
            ),
        ]
        indexes = [
            models.Index(fields=("status", "-created_at"), name="project_status_date"),
            models.Index(fields=("industry", "stage"), name="project_industry_stage"),
        ]

    def __str__(self):
        return self.title
