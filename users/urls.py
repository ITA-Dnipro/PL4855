from django.urls import path
from rest_framework.routers import SimpleRouter

from .views import (
    AuthViewSet,
    PasswordResetConfirmView,
    PasswordResetRequestView,
    RegisterView,
)

router = SimpleRouter()
router.register("", AuthViewSet, basename="auth")

urlpatterns = [
    path("register/", RegisterView.as_view()),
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
