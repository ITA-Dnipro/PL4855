from django.db import models


class HeroSection(models.Model):
    title = models.CharField(max_length=255)
    subtitle = models.TextField(blank=True)
    cta_text = models.CharField(max_length=100)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)


class HeroImage(models.Model):
    hero = models.ForeignKey(
        HeroSection, on_delete=models.CASCADE, related_name="images"
    )
    image_url = models.CharField(max_length=500)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return self.image_url


class ForWhomCard(models.Model):
    icon = models.CharField(max_length=50)
    title = models.CharField(max_length=255)
    desc = models.TextField()
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return self.title


class WhyWorthItem(models.Model):
    title = models.CharField(max_length=255)
    desc = models.TextField()
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return self.title


class FooterLink(models.Model):
    class Column(models.TextChoices):
        LEFT = "left", "Left"
        RIGHT = "right", "Right"

    column = models.CharField(max_length=5, choices=Column.choices)
    label = models.CharField(max_length=100)
    url = models.CharField(max_length=500)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["column", "order", "id"]

    def __str__(self):
        return f"{self.column}: {self.label}"
