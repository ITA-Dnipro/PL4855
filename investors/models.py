from django.conf import settings
from django.db import models


class InvestorProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="investor_profile",
    )
    company_name = models.CharField(max_length=255, blank=True)
    description = models.TextField(blank=True)
    location = models.ForeignKey(
        "core.Location", on_delete=models.PROTECT, related_name="investors"
    )
    company_website = models.URLField(max_length=2048, blank=True)
    logo_path = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "investor_profiles"

    def __str__(self):
        return self.company_name or str(self.user)


class SavedStartup(models.Model):
    investor = models.ForeignKey(
        InvestorProfile, on_delete=models.CASCADE, related_name="saved_startups"
    )
    startup = models.ForeignKey(
        "startups.StartupProfile",
        on_delete=models.CASCADE,
        related_name="saved_by_investors",
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "saved_startups"
        ordering = ("-created_at", "-pk")
        constraints = [
            models.UniqueConstraint(
                fields=("investor", "startup"), name="unique_saved_startup"
            ),
        ]
        indexes = [
            models.Index(
                fields=("investor", "-created_at"), name="saved_investor_date"
            ),
        ]

    def __str__(self):
        return f"{self.investor} → {self.startup}"
