from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from .models import User


@receiver(pre_save, sender=User)
def store_old_user_credentials(sender, instance, **kwargs):
    if not instance.pk:
        instance._old_password = None
        instance._old_email = None
        return

    update_fields = kwargs.get("update_fields")

    if update_fields is not None:
        if not {"password", "email"}.intersection(update_fields):
            instance._old_password = None
            instance._old_email = None
            return

    old_values = (
        User.objects.filter(pk=instance.pk)
        .values(
            "password",
            "email",
        )
        .first()
    )

    instance._old_password = (
        old_values["password"]
        if old_values and (update_fields is None or "password" in update_fields)
        else None
    )

    instance._old_email = (
        old_values["email"]
        if old_values and (update_fields is None or "email" in update_fields)
        else None
    )


@receiver(post_save, sender=User)
def revoke_tokens_after_user_credentials_change(sender, instance, **kwargs):
    old_password = getattr(instance, "_old_password", None)
    old_email = getattr(instance, "_old_email", None)

    password_changed = old_password is not None and old_password != instance.password
    email_changed = old_email is not None and old_email != instance.email

    if not password_changed and not email_changed:
        return

    from .password_reset import revoke_user_reset_tokens

    revoke_user_reset_tokens(instance)
