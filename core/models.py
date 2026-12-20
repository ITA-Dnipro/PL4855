from django.db import models


class Industry(models.Model):
    name = models.CharField(max_length=150, unique=True)

    class Meta:
        db_table = "industries"
        ordering = ("name",)
        verbose_name_plural = "industries"

    def __str__(self):
        return self.name


class Location(models.Model):
    city = models.CharField(max_length=100)
    region = models.CharField(max_length=100)

    class Meta:
        db_table = "locations"
        ordering = ("city", "region")
        constraints = [
            models.UniqueConstraint(
                fields=("city", "region"), name="unique_city_region"
            ),
        ]

    def __str__(self):
        return f"{self.city}, {self.region}"
