import binascii
import hashlib
import secrets
from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.http import urlsafe_base64_decode

from .models import PasswordResetAudit, PasswordResetToken, User


def generate_reset_token():
    return secrets.token_urlsafe(32)


def hash_reset_token(token):
    return hashlib.sha256(token.encode()).hexdigest()


def create_reset_token(user):
    raw_token = generate_reset_token()
    token_hash = hash_reset_token(raw_token)
    now = timezone.now()

    expires_at = now + timedelta(seconds=settings.PASSWORD_RESET_TIMEOUT)

    with transaction.atomic():
        User.objects.select_for_update().get(pk=user.pk)

        revoked_count = PasswordResetToken.objects.filter(
            user=user,
            used_at__isnull=True,
            revoked_at__isnull=True,
            expires_at__gt=now,
        ).update(revoked_at=now)

        if revoked_count:
            PasswordResetAudit.objects.create(
                user=user,
                event=PasswordResetAudit.Event.REVOKED,
            )

        PasswordResetToken.objects.create(
            user=user,
            token_hash=token_hash,
            expires_at=expires_at,
        )

    return raw_token


def get_reset_token(raw_token):
    token_hash = hash_reset_token(raw_token)

    try:
        token = PasswordResetToken.objects.get(
            token_hash=token_hash,
        )
    except PasswordResetToken.DoesNotExist:
        token = None

    return token


def is_reset_token_valid(token):
    return (
        token.used_at is None
        and token.revoked_at is None
        and token.expires_at > timezone.now()
    )


def validate_reset_token(raw_token):
    token = get_reset_token(raw_token)

    if token:
        return is_reset_token_valid(token)

    return False


def get_user_by_uid(uidb64):
    try:
        uid = urlsafe_base64_decode(uidb64).decode()
        user = User.objects.get(pk=uid)
    except (User.DoesNotExist, ValueError, ValidationError, binascii.Error):
        return None

    return user


def revoke_user_reset_tokens(user):
    now = timezone.now()

    revoked_count = PasswordResetToken.objects.filter(
        user=user,
        used_at__isnull=True,
        revoked_at__isnull=True,
    ).update(revoked_at=now)

    if revoked_count:
        PasswordResetAudit.objects.create(
            user=user,
            event=PasswordResetAudit.Event.REVOKED,
        )

    return revoked_count
