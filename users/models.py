from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models.functions import Lower

from .managers import UserManager


class User(AbstractUser):
    class Role(models.TextChoices):
        STARTUP = "startup", "Startup"
        INVESTOR = "investor", "Investor"

    username = None
    email = models.EmailField(max_length=254, unique=True)
    role = models.CharField(
        max_length=10,
        choices=Role.choices,
        default=Role.STARTUP,
        help_text="Current role; an account can own both types of profile.",
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []
    objects = UserManager()

    class Meta:
        db_table = "users"
        constraints = [
            models.UniqueConstraint(Lower("email"), name="unique_user_email_ci"),
            models.CheckConstraint(
                condition=models.Q(role__in=("startup", "investor")),
                name="valid_user_role",
            ),
        ]

    def clean(self):
        super().clean()
        self.email = UserManager.normalize_email(self.email)

    def save(self, *args, **kwargs):
        self.email = UserManager.normalize_email(self.email)
        return super().save(*args, **kwargs)

    def __str__(self):
        return self.email


class PasswordResetAudit(models.Model):
    class Event(models.TextChoices):
        REQUESTED = "requested", "Requested"
        CONFIRMED = "confirmed", "Confirmed"

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="password_reset_audits",
    )
    event = models.CharField(
        max_length=10,
        choices=Event.choices,
        default=Event.REQUESTED,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "password_reset_audit"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user} - {self.event} - {self.created_at}"
