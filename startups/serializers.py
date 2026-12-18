from rest_framework import serializers
from .models import StartupProfile


class StartupListSerializer(serializers.ModelSerializer):
    short_description = serializers.CharField(source='description', read_only=True)
    tags = serializers.StringRelatedField(many=True, read_only=True)
    thumbnail_url = serializers.SerializerMethodField()

    class Meta:
        model = StartupProfile
        fields = [
            "id",
            "company_name",
            "short_description",
            "thumbnail_url",
            "location",
            "tags",
        ]

    def get_thumbnail_url(self, obj):
        request = self.context.get('request')
        if obj.thumbnail:
            if request:
                return request.build_absolute_uri(obj.thumbnail.url)
            else:
                return obj.thumbnail.url
        return None
