from django.urls import path

from .views import PasswordResetRequestView

urlpatterns = [
    path(
        "password-reset/",
        PasswordResetRequestView.as_view(),
        name="password-reset",
    ),
]
