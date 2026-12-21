from django.contrib import admin

from .models import InvestorProfile, SavedStartup


@admin.register(InvestorProfile)
class InvestorProfileAdmin(admin.ModelAdmin):
    list_display = ("company_name", "user", "location")
    search_fields = ("company_name", "user__email")
    list_select_related = ("user", "location")


@admin.register(SavedStartup)
class SavedStartupAdmin(admin.ModelAdmin):
    list_display = ("investor", "startup", "created_at")
    list_select_related = ("investor", "startup")
    search_fields = ("investor__company_name", "startup__company_name")
