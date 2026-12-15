from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import FooterLink, ForWhomCard, HeroSection, WhyWorthItem
from .serializers import (
    FooterLinkSerializer,
    ForWhomCardSerializer,
    HeroSectionSerializer,
    WhyWorthItemSerializer,
)


class LandingContentView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        hero = HeroSection.objects.prefetch_related("images").first()
        footer_links = FooterLink.objects.all()

        data = {
            "hero": (
                HeroSectionSerializer(hero).data
                if hero
                else {"title": "", "subtitle": "", "cta_text": "", "hero_images": []}
            ),
            "for_whom": ForWhomCardSerializer(
                ForWhomCard.objects.all(), many=True
            ).data,
            "why_worth": WhyWorthItemSerializer(
                WhyWorthItem.objects.all(), many=True
            ).data,
            "footer_links": {
                column: FooterLinkSerializer(
                    footer_links.filter(column=column), many=True
                ).data
                for column in FooterLink.Column.values
            },
        }
        return Response(data)
