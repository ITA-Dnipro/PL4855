from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.utils import timezone

from .forms import ForumUserChangeForm, ForumUserCreationForm
from .models import PasswordResetToken, User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    form = ForumUserChangeForm
    add_form = ForumUserCreationForm
    ordering = ("email",)
    list_display = ("email", "first_name", "last_name", "role", "is_staff")
    list_filter = ("role", "is_staff", "is_superuser", "is_active", "groups")
    search_fields = ("email", "first_name", "last_name")
    fieldsets = (
        (None, {"fields": ("email", "password", "role")}),
        ("Personal info", {"fields": ("first_name", "last_name")}),
        (
            "Permissions",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                )
            },
        ),
        ("Important dates", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "email",
                    "role",
                    "usable_password",
                    "password1",
                    "password2",
                ),
            },
        ),
    )


@admin.register(PasswordResetToken)
class PasswordResetTokenAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "created_at",
        "expires_at",
        "used_at",
        "revoked_at",
    )
    list_filter = ("created_at", "expires_at", "used_at", "revoked_at")
    search_fields = ("user__email",)
    ordering = ("-created_at",)
    readonly_fields = (
        "user",
        "token_hash",
        "created_at",
        "expires_at",
        "used_at",
        "revoked_at",
    )

    def has_add_permission(self, request):
        return False

    @admin.action(description="Revoke selected active tokens")
    def revoke_selected_tokens(self, request, queryset):
        now = timezone.now()

        revoked_count = queryset.filter(
            used_at__isnull=True,
            revoked_at__isnull=True,
            expires_at__gt=now,
        ).update(revoked_at=now)

        self.message_user(
            request,
            f"{revoked_count} token(s) successfully revoked.",
        )

    actions = ("revoke_selected_tokens",)
