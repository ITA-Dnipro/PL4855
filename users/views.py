from django.conf import settings
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.core.mail import send_mail
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .models import PasswordResetAudit, User
from .serializers import PasswordResetRequestSerializer
from .throttles import PasswordResetEmailThrottle


class PasswordResetRequestView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle, PasswordResetEmailThrottle]
    throttle_scope = "password_reset"

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]

        user = User.objects.filter(email__iexact=email).first()

        if user:
            token = PasswordResetTokenGenerator().make_token(user)
            PasswordResetAudit.objects.create(user=user)
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            link = f"{settings.FRONTEND_URL}/reset-password?uid={uid}&token={token}"
            send_mail(
                subject="Password reset",
                message=f"To reset your password, open this link: {link}",
                from_email=None,
                recipient_list=[user.email],
            )

        return Response(
            {"detail": "If the email exists, you will receive reset instructions."}
        )
