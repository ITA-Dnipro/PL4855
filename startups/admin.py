from django.contrib import admin

from .models import StartupProfile, Tag


@admin.register(StartupProfile)
class StartupProfileAdmin(admin.ModelAdmin):
    list_display = ("company_name", "slug", "location", "created_at")
    search_fields = ("company_name", "slug")
    readonly_fields = ("created_at", "updated_at")


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    search_fields = ("name",)
