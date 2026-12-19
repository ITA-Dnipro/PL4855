from django.db import models
from django.conf import settings


class Tag(models.Model):
    name = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return self.name


class StartupProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    company_name = models.CharField(max_length=50)
    description = models.TextField()
    location = models.CharField(max_length=50)
    thumbnail = models.ImageField(
        upload_to='startup_thumbnails/', blank=True, null=True)
    tags = models.ManyToManyField(Tag, related_name='startups', blank=True)

    def __str__(self):
        return self.company_name
