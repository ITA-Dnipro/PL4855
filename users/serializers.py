from rest_framework import serializers
from users.models import User
from django.contrib.auth.password_validation import validate_password as django_validate_password

class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(write_only=True, required=True, min_length=8)
    role = serializers.ChoiceField(choices=User.Role.choices)
    company_name = serializers.CharField(required=False)
    short_pitch = serializers.CharField(required=False)
    website = serializers.URLField(required=False)
    contact_phone = serializers.CharField(required=False)


    def validate_password(self, value):
        django_validate_password(value)
        
        return value

    def validate(self, attrs):
        if attrs["role"] == User.Role.STARTUP:
            required = ["company_name", "short_pitch", "website", "contact_phone"]
            errors = {}

            for field in required:
                if not attrs.get(field):
                    errors[field] = "This field is required."
            if errors:
                raise serializers.ValidationError(errors)
        return attrs