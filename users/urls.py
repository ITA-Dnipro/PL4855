from django.urls import path
from rest_framework.routers import SimpleRouter
from rest_framework_simplejwt.views import TokenRefreshView

from .views import AuthViewSet, LogoutView, PasswordResetRequestView, RegisterView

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
        "refresh/",
        TokenRefreshView.as_view(),
        name="token-refresh",
    ),
    path(
        "logout/",
        LogoutView.as_view(),
        name="account-logout",
    ),
    *router.urls,
]
