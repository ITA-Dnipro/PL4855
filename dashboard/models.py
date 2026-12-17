from django.conf import settings
from django.db import models


class Notification(models.Model):
    class Kind(models.TextChoices):
        MESSAGE = "message", "Message"
        INTEREST = "interest", "Investor interest"
        PROJECT_UPDATE = "project_update", "Project update"

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="triggered_notifications",
    )
    kind = models.CharField(max_length=20, choices=Kind.choices)
    title = models.CharField(max_length=255)
    body = models.TextField(blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "notifications"
        ordering = ("-created_at", "-pk")
        constraints = [
            models.CheckConstraint(
                condition=models.Q(kind__in=("message", "interest", "project_update")),
                name="notification_valid_kind",
            ),
        ]
        indexes = [
            models.Index(
                fields=("recipient", "is_read", "-created_at"),
                name="notification_inbox_idx",
            ),
        ]

    def __str__(self):
        return self.title
