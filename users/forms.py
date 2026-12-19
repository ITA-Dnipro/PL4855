from django.contrib.auth.forms import AdminUserCreationForm, UserChangeForm

from .models import User


class ForumUserCreationForm(AdminUserCreationForm):
    class Meta(AdminUserCreationForm.Meta):
        model = User
        fields = ("email", "role")


class ForumUserChangeForm(UserChangeForm):
    class Meta(UserChangeForm.Meta):
        model = User
        fields = "__all__"
