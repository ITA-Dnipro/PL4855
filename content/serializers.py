from rest_framework import serializers

from .models import FooterLink, ForWhomCard, HeroSection, WhyWorthItem


class HeroSectionSerializer(serializers.ModelSerializer):
    hero_images = serializers.SlugRelatedField(
        source="images", slug_field="image_url", many=True, read_only=True
    )

    class Meta:
        model = HeroSection
        fields = ["title", "subtitle", "cta_text", "hero_images"]


class ForWhomCardSerializer(serializers.ModelSerializer):
    class Meta:
        model = ForWhomCard
        fields = ["icon", "title", "desc"]


class WhyWorthItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = WhyWorthItem
        fields = ["title", "desc"]


class FooterLinkSerializer(serializers.ModelSerializer):
    class Meta:
        model = FooterLink
        fields = ["label", "url"]
