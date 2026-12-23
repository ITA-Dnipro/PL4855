from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import serializers, viewsets
from rest_framework.test import APIRequestFactory, force_authenticate

from startups.models import StartupProfile

from .models import Project, StartupProjectAdmin
from .permissions import ProjectAccessMixin

User = get_user_model()


# Exercise DRF's list, create and object checks without publishing CRUD routes.
class ProjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Project
        fields = ("id", "title", "description", "industry", "target_amount")


class ProjectViewSet(ProjectAccessMixin, viewsets.ModelViewSet):
    queryset = Project.objects.all()
    serializer_class = ProjectSerializer


class ProjectAccessTests(TestCase):
    fixtures = ["task4_initial_data"]

    @classmethod
    def setUpTestData(cls):
        cls.project = Project.objects.get()
        cls.startup = cls.project.startup
        cls.owner = cls.startup.user
        cls.investor = User.objects.get(role="investor")
        cls.other = User.objects.create_user(email="other@example.com")
        cls.other_startup = StartupProfile.objects.create(
            user=cls.other, company_name="Other"
        )
        cls.admin = User.objects.create_user(email="admin@example.com")
        StartupProjectAdmin.objects.create(startup=cls.startup, user=cls.admin)
        cls.payload = {
            "title": "New project",
            "description": "Test",
            "industry": cls.project.industry_id,
            "target_amount": "100.00",
        }

    def call(self, user, method="get", data=None, detail=True):
        actions = (
            {
                "get": "retrieve",
                "put": "update",
                "patch": "partial_update",
                "delete": "destroy",
            }
            if detail
            else {"get": "list", "post": "create"}
        )
        request = getattr(APIRequestFactory(), method)("/", data, format="json")
        if user is not None:
            force_authenticate(request, user=user)
        kwargs = {"pk": self.project.pk} if detail else {}
        return ProjectViewSet.as_view(actions)(request, **kwargs)

    def test_create_uses_own_profile(self):
        response = self.call(self.owner, "post", self.payload, detail=False)
        self.assertEqual(response.status_code, 201)
        created = Project.objects.get(pk=response.data["id"])
        self.assertEqual(created.startup, self.startup)

    def test_cannot_create_for_another_startup_or_without_profile(self):
        for user in (None, self.other, self.admin, self.investor):
            data = dict(self.payload, startup=self.startup.pk)
            response = self.call(user, "post", data, detail=False)
            self.assertIn(response.status_code, (401, 403))
        self.assertEqual(Project.objects.count(), 1)

    def test_public_read(self):
        for user in (None, self.investor, self.other):
            self.assertEqual(self.call(user).status_code, 200)
            self.assertEqual(len(self.call(user, detail=False).data), 1)

    def test_nonpublic_detail_and_list_require_access(self):
        self.project.viewers.add(self.investor)
        for visibility in ("private", "unlisted"):
            self.project.visibility = visibility
            self.project.save()
            for user in (None, self.other):
                self.assertIn(self.call(user).status_code, (401, 403))
                self.assertEqual(self.call(user, detail=False).data, [])
            for user in (self.owner, self.admin, self.investor):
                self.assertEqual(self.call(user).status_code, 200)
                self.assertEqual(len(self.call(user, detail=False).data), 1)
        self.project.viewers.remove(self.investor)
        self.assertEqual(self.call(self.investor).status_code, 403)

    def test_other_startup_admin_and_viewer_cannot_edit_or_delete(self):
        StartupProjectAdmin.objects.create(startup=self.other_startup, user=self.other)
        self.project.viewers.add(self.investor)
        for user in (self.other, self.investor):
            for method in ("put", "patch", "delete"):
                response = self.call(user, method, self.payload)
                self.assertEqual(response.status_code, 403)
        self.project.refresh_from_db()
        self.assertEqual(self.project.title, "Demo Project")

    def test_staff_flag_is_not_an_org_grant(self):
        self.other.is_staff = True
        self.project.visibility = "private"
        self.project.save()
        self.assertEqual(self.call(self.other).status_code, 403)
        self.assertEqual(self.call(self.other, "patch", self.payload).status_code, 403)

    def test_viewer_grant_is_project_specific(self):
        self.project.visibility = "private"
        self.project.save()
        self.project.viewers.add(self.investor)
        Project.objects.create(
            startup=self.startup,
            visibility="unlisted",
            industry=self.project.industry,
            title="Hidden",
            target_amount=100,
        )
        result = self.call(self.investor, detail=False)
        self.assertEqual([row["id"] for row in result.data], [str(self.project.pk)])

    def test_owner_and_scoped_admin_can_manage(self):
        self.assertEqual(self.call(self.owner, "put", self.payload).status_code, 200)
        response = self.call(self.admin, "patch", {"title": "Edited"})
        self.assertEqual(response.status_code, 200)
        self.project.refresh_from_db()
        self.assertEqual(self.project.title, "Edited")
        self.assertEqual(self.call(self.admin, "delete").status_code, 204)

    def test_cannot_transfer_project_or_grant_access_in_payload(self):
        for data in (
            {"startup": self.other_startup.pk},
            {"startup_id": self.other_startup.pk},
            {"viewers": [self.other.pk]},
            [],
        ):
            self.assertEqual(self.call(self.admin, "patch", data).status_code, 403)
        self.project.refresh_from_db()
        self.assertEqual(self.project.startup, self.startup)
        self.assertFalse(self.project.viewers.exists())
