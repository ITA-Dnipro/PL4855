import logging
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import update_last_login
from django.contrib.auth.password_validation import validate_password
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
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

from investors.models import InvestorProfile
from startups.models import StartupProfile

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
    RegisterSerializer,
)
from .services import send_verification_email
from .throttles import PasswordResetEmailThrottle


class RegisterView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "register"

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        exists = User.objects.filter(email__iexact=data["email"]).exists()

        if not exists:
            try:
                with transaction.atomic():
                    user = User.objects.create_user(
                        email=data["email"],
                        password=data["password"],
                        role=data["role"],
                        is_active=False,
                    )

                if user.role == User.Role.STARTUP:
                    StartupProfile.objects.create(
                        user=user,
                        company_name=data["company_name"],
                        description=data["description"],
                        location=data["location"],
                    )
                elif user.role == User.Role.INVESTOR:
                    InvestorProfile.objects.create(
                        user=user,
                        company_name=data.get("company_name", ""),
                        description=data.get("description", ""),
                        company_website=data.get("company_website", ""),
                        location=data["location_id"],
                    )
                send_verification_email(user)

            except IntegrityError:
                if not User.objects.filter(email__iexact=data["email"]).exists():
                    raise

        else:
            make_password(data["password"])

        return Response(
            {"detail": "Confirmation message has been sent to your email address."},
            status=status.HTTP_201_CREATED,
        )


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
            PasswordResetAudit.objects.create(
                user=user,
                event=PasswordResetAudit.Event.REQUESTED,
            )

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
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "password_reset_confirm"

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        increment_metric("confirms")

        data = serializer.validated_data
        user = get_user_by_uid(data["uid"])

        if user is None:
            return Response(
                {"detail": "Invalid or expired password reset link."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        token_hash = hash_reset_token(data["token"])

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

            PasswordResetAudit.objects.create(
                user=locked_user,
                event=PasswordResetAudit.Event.CONFIRMED,
            )

        return Response(
            {"detail": "Password has been reset successfully."},
            status=status.HTTP_200_OK,
        )
