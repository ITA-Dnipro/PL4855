from rest_framework.pagination import PageNumberPagination
from rest_framework.generics import ListAPIView
from rest_framework.filters import SearchFilter
from .serializers import StartupListSerializer
from .models import StartupProfile


class CustomPageNumberPagination(PageNumberPagination):
    page_size = 8
    page_size_query_param = "page_size"
    max_page_size = 50


class StartupListView(ListAPIView):
    serializer_class = StartupListSerializer
    pagination_class = CustomPageNumberPagination
    filter_backends = [SearchFilter]
    search_fields = ['company_name']

    def get_queryset(self):
        queryset = StartupProfile.objects.prefetch_related('tags').order_by('-id')
        tag = self.request.query_params.get('tag', None)

        if tag:
            queryset = queryset.filter(tags__name=tag)

        return queryset
