from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string

text_content = render_to_string(
    "templates/emails/password_reset.txt",
    context={"my_variable": 42},
)