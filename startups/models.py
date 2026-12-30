from django.conf import settings
from django.db import models
from django.utils.text import slugify


class Tag(models.Model):
    name = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return self.name


class StartupProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    company_name = models.CharField(max_length=50)
    slug = models.SlugField(max_length=60, unique=True, null=True, blank=True)
    short_description = models.CharField(max_length=255, blank=True)
    description = models.TextField()
    location = models.CharField(max_length=50)
    thumbnail = models.ImageField(
        upload_to="startup_thumbnails/", blank=True, null=True
    )
    logo = models.ImageField(upload_to="startup_logos/", blank=True, null=True)
    hero_image = models.ImageField(upload_to="startup_heroes/", blank=True, null=True)
    contact_email = models.EmailField(blank=True)
    contact_phone = models.CharField(max_length=32, blank=True)
    website = models.URLField(max_length=2048, blank=True)
    tags = models.ManyToManyField(Tag, related_name="startups", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.company_name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = self._build_unique_slug()
        super().save(*args, **kwargs)

    def _build_unique_slug(self):
        base = slugify(self.company_name)[:50] or "startup"
        others = StartupProfile.objects.exclude(pk=self.pk)
        slug = base
        number = 2
        while others.filter(slug=slug).exists():
            slug = f"{base}-{number}"
            number += 1
        return slug
