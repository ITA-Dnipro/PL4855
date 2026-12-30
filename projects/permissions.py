from collections.abc import Mapping

from django.db.models import Q
from rest_framework.permissions import SAFE_METHODS, BasePermission

from .models import Project


def _manages(user):
    return Q(startup__user=user) | Q(startup__project_admins__user=user)


def visible_projects(queryset, user):
    public = Q(visibility=Project.Visibility.PUBLIC)
    if not user.is_authenticated or not user.is_active:
        return queryset.filter(public)
    return queryset.filter(public | _manages(user) | Q(viewers=user)).distinct()


class ProjectPermission(BasePermission):
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        user = request.user
        if not user.is_authenticated or not user.is_active:
            return False

        if request.method == "DELETE":
            return view.action == "destroy"
        if not isinstance(request.data, Mapping):
            return False
        if "viewers" in request.data or "startup_id" in request.data:
            return False
        if request.method == "POST":
            startup = getattr(user, "startupprofile", None)
            if startup is None or view.action != "create":
                return False
            return str(request.data.get("startup", startup.pk)) == str(startup.pk)

        return (
            view.action in ("update", "partial_update")
            and "startup" not in request.data
        )

    def has_object_permission(self, request, view, obj):
        project = Project.objects.filter(pk=obj.pk)
        if request.method in SAFE_METHODS:
            return visible_projects(project, request.user).exists()
        return project.filter(_manages(request.user)).exists()


class ProjectAccessMixin:
    """Apply to a DRF Project viewset before ModelViewSet in the base classes."""

    permission_classes = [ProjectPermission]

    def get_queryset(self):
        queryset = super().get_queryset()
        # DRF skips object permissions on lists. Detail writes must still give 403.
        if self.action == "list":
            return visible_projects(queryset, self.request.user)
        return queryset

    def perform_create(self, serializer):
        serializer.save(startup=self.request.user.startupprofile)
