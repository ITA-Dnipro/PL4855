from django.contrib import admin

from .models import Industry, Location


@admin.register(Industry)
class IndustryAdmin(admin.ModelAdmin):
    search_fields = ("name",)


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ("city", "region")
    search_fields = ("city", "region")
