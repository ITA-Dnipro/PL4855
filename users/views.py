from django.shortcuts import render
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView
from rest_framework import status
from rest_framework.response import Response
from users.serializers import RegisterSerializer
from users.models import User
from startups.models import StartupProfile
from investors.models import InvestorProfile
from users.services import send_verification_email

class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        exists = User.objects.filter(email__iexact=data["email"]).exists()

        if not exists:
            user = User.objects.create_user(email=data["email"], password=data["password"], role=data["role"], is_active=False)


            if user.role == User.Role.STARTUP:
                StartupProfile.objects.create(user=user, company_name=data["company_name"], description=data["description"], location=data["location"])
            elif user.role == User.Role.INVESTOR:
                InvestorProfile.objects.create(user=user, location=data["location_id"])
                        
            send_verification_email(user)
                

        
        
        return Response({"detail": "Confirmation message has been sent to your email address."}, status=status.HTTP_201_CREATED)