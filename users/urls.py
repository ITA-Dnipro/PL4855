from django.urls import path
from rest_framework.routers import SimpleRouter

from .views import (
    AuthViewSet, 
    PasswordResetRequestView, 
    PasswordResetConfirmView
)

router = SimpleRouter()
router.register("", AuthViewSet, basename="auth")

urlpatterns = [
    path(
        "password-reset/",
        PasswordResetRequestView.as_view(),
        name="password-reset",
    ),
    path(
        "password-reset/confirm/",
        PasswordResetConfirmView.as_view(),
        name="password-reset-confirm",
    ),
    *router.urls,
]
