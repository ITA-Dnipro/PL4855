from django.conf import settings
from django.core.mail import send_mail

from users.tokens import create_verification_token


def send_verification_email(user):
    token = create_verification_token(user)
    link = f"{settings.FRONTEND_URL}/verify-email/confirm?token={token}"
    send_mail(
        subject="Підтвердіть вашу пошту",
        message=f"Щоб підтвердити акаунт, перейдіть за посиланням: {link}",
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
    )
