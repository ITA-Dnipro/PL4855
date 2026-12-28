import logging
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.models import update_last_login
from django.contrib.auth.password_validation import validate_password
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .metrics import increment_metric
from .models import PasswordResetAudit, PasswordResetToken, User
from .password_reset import (
    create_reset_token,
    get_user_by_uid,
    hash_reset_token,
    is_reset_token_valid,
)
from .serializers import (
    LoginSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
)
from .throttles import PasswordResetEmailThrottle

logger = logging.getLogger(__name__)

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


class PasswordResetRequestView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle, PasswordResetEmailThrottle]
    throttle_scope = "password_reset"

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]

        increment_metric("requests")

        user = User.objects.filter(email__iexact=email).first()

        if user:
            # An error must not change the response, otherwise it would show
            # that the account exists.
            try:
                self.send_reset_email(user)
            except Exception:
                logger.exception("Password reset failed for user %s", user.pk)

        return Response(
            {"detail": "If the email exists, you will receive reset instructions."}
        )

    def send_reset_email(self, user):
        with transaction.atomic():
            token = create_reset_token(user)
            PasswordResetAudit.objects.create(user=user)

            uid = urlsafe_base64_encode(force_bytes(user.pk))
            link = f"{settings.FRONTEND_URL}/reset-password?uid={uid}&token={token}"

            send_mail(
                subject="Password reset",
                message=f"To reset your password, open this link: {link}",
                from_email=None,
                recipient_list=[user.email],
            )


class PasswordResetConfirmView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        increment_metric("confirms")

        data = serializer.validated_data

        uidb64 = data["uid"]
        user = get_user_by_uid(uidb64)

        if user is None:
            return Response(
                {"detail": "Invalid or expired password reset link."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        raw_token = data["token"]
        token_hash = hash_reset_token(raw_token)

        with transaction.atomic():
            locked_user = User.objects.select_for_update().get(pk=user.pk)

            try:
                token = PasswordResetToken.objects.select_for_update().get(
                    token_hash=token_hash,
                )
            except PasswordResetToken.DoesNotExist:
                token = None

            if token is None or token.user_id != locked_user.pk:
                return Response(
                    {"detail": "Invalid or expired password reset link."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if token.expires_at <= timezone.now():
                increment_metric("expired")
                return Response(
                    {"detail": "Invalid or expired password reset link."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if not is_reset_token_valid(token):
                return Response(
                    {"detail": "Invalid or expired password reset link."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            new_password = data["new_password"]

            try:
                validate_password(new_password, user=locked_user)
            except ValidationError as error:
                raise serializers.ValidationError(
                    {"new_password": list(error.messages)}
                )

            token.used_at = timezone.now()
            token.save(update_fields=["used_at"])

            locked_user.set_password(new_password)
            locked_user.save(update_fields=["password"])

        return Response(
            {"detail": "Password has been reset successfully."},
            status=status.HTTP_200_OK,
        )
