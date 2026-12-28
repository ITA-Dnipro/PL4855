from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from .models import User


@receiver(pre_save, sender=User)
def store_old_password(sender, instance, **kwargs):
    if not instance.pk:
        instance._old_password = None
        return

    instance._old_password = (
        User.objects.filter(pk=instance.pk).values_list("password", flat=True).first()
    )


@receiver(post_save, sender=User)
def revoke_tokens_after_password_change(sender, instance, **kwargs):
    old_password = getattr(instance, "_old_password", None)

    if old_password is None or old_password == instance.password:
        return

    from .password_reset import revoke_user_reset_tokens

    revoke_user_reset_tokens(instance)
