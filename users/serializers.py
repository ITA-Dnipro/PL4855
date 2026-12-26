from django.contrib.auth.password_validation import (
    validate_password as django_validate_password,
)
from rest_framework import serializers

from core.models import Location
from users.models import User


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(write_only=True, required=True, min_length=8)
    role = serializers.ChoiceField(choices=User.Role.choices)
    company_name = serializers.CharField(required=False, max_length=50)
    description = serializers.CharField(required=False)
    location = serializers.CharField(required=False, max_length=50)
    location_id = serializers.PrimaryKeyRelatedField(
        required=False, queryset=Location.objects.all()
    )

    def validate_password(self, value):
        django_validate_password(value)

        return value

    def validate(self, attrs):
        errors = {}
        if attrs["role"] == User.Role.STARTUP:
            required = ["company_name", "description", "location"]
        elif attrs["role"] == User.Role.INVESTOR:
            required = ["location_id"]

        for field in required:
            if not attrs.get(field):
                errors[field] = "This field is required."
        if errors:
            raise serializers.ValidationError(errors)
        return attrs


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
        style={"input_type": "password"},
    )
    remember = serializers.BooleanField(default=False)


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()
