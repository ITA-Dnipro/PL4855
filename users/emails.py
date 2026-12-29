from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string


def password_reset_email(user, link):
    context = {
        "user_name": user.email,
        "reset_link": link,
        "expiry_minutes": settings.PASSWORD_RESET_TIMEOUT // 60,
    }
    text_content = render_to_string("users/emails/password_reset.txt", context)
    html_content = render_to_string("users/emails/password_reset.html", context)

    msg = EmailMultiAlternatives(
        subject="Відновлення пароля",
        body=text_content,
        from_email=None,
        to=[user.email],
        reply_to=[settings.REPLY_TO_EMAIL] if settings.REPLY_TO_EMAIL else None,
    )
    msg.attach_alternative(html_content, "text/html")
    msg.send()
