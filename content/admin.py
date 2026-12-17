from django.contrib import admin

from .models import FooterLink, ForWhomCard, HeroImage, HeroSection, WhyWorthItem


class HeroImageInline(admin.TabularInline):
    model = HeroImage
    extra = 1


@admin.register(HeroSection)
class HeroSectionAdmin(admin.ModelAdmin):
    list_display = ("title", "cta_text")
    inlines = [HeroImageInline]

    def has_add_permission(self, request):
        return (
            super().has_add_permission(request)
            and not HeroSection.objects.exists()
        )

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ForWhomCard)
class ForWhomCardAdmin(admin.ModelAdmin):
    list_display = ("title", "icon", "order")
    list_editable = ("order",)


@admin.register(WhyWorthItem)
class WhyWorthItemAdmin(admin.ModelAdmin):
    list_display = ("title", "order")
    list_editable = ("order",)


@admin.register(FooterLink)
class FooterLinkAdmin(admin.ModelAdmin):
    list_display = ("label", "column", "url", "order")
    list_editable = ("order",)
    list_filter = ("column",)
