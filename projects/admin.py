from django.contrib import admin

from .models import Project


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("title", "startup", "industry", "stage", "status", "funding_goal")
    list_filter = ("stage", "status", "industry")
    search_fields = ("title", "startup__company_name")
    list_select_related = ("startup", "industry")
