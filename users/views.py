from datetime import timedelta

from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.models import update_last_login
from django.core.cache import cache
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework_simplejwt.tokens import RefreshToken

from .serializers import LoginSerializer

REMEMBER_ME_REFRESH_LIFETIME = timedelta(days=30)
LOGIN_MAX_FAILED_ATTEMPTS = 5
LOGIN_LOCKOUT_SECONDS = 15 * 60


class AuthViewSet(viewsets.GenericViewSet):
    serializer_class = LoginSerializer
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    @action(detail=False, methods=["post"])
    def login(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        email = get_user_model().objects.normalize_email(data["email"])
        attempts_key = f"login-attempts:{email}"
        cache.add(attempts_key, 0, LOGIN_LOCKOUT_SECONDS)
        attempts = cache.incr(attempts_key)
        if attempts > LOGIN_MAX_FAILED_ATTEMPTS:
            return Response(
                {"detail": "Too many failed login attempts. Try again later."},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        user = authenticate(request, email=email, password=data["password"])
        if user is None:
            cache.touch(attempts_key, LOGIN_LOCKOUT_SECONDS)
            return Response(
                {"detail": "Invalid email or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        cache.delete(attempts_key)

        refresh = RefreshToken.for_user(user)
        if data["remember"]:
            refresh.set_exp(lifetime=REMEMBER_ME_REFRESH_LIFETIME)

        update_last_login(None, user)

        return Response(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": {"id": user.id, "email": user.email, "role": user.role},
            },
            status=status.HTTP_200_OK,
        )
