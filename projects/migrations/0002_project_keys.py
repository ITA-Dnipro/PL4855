import uuid

from django.db import migrations, models
from django.utils.text import slugify


def migrate_keys(apps, schema_editor):
    projects = apps.get_model("projects", "Project").objects.using(
        schema_editor.connection.alias
    )
    for row in (
        projects.order_by()
        .values("id", "title", "stage", "publication_status")
        .iterator()
    ):
        key = uuid.uuid4().hex
        stem = slugify(row["title"], allow_unicode=True)[:220].rstrip("-") or "project"
        status = "idea" if row["stage"] == "idea" else "mvp"
        if row["publication_status"] in ("archived", "completed"):
            status = "closed"
        projects.filter(pk=row["id"]).update(
            id=key, legacy_id=int(row["id"]), slug=f"{stem}-{key}", status=status
        )


class Migration(migrations.Migration):
    dependencies = [("projects", "0001_initial")]
    operations = [
        migrations.RemoveIndex("project", "project_status_date"),
        migrations.RemoveConstraint("project", "project_valid_status"),
        migrations.RemoveConstraint("project", "project_goal_nonnegative"),
        migrations.RemoveConstraint("project", "project_received_nonnegative"),
        migrations.RenameField("project", "funding_goal", "target_amount"),
        migrations.RenameField("project", "funding_received", "raised_amount"),
        migrations.RenameField("project", "status", "publication_status"),
        migrations.AddField(
            "project", "status", models.CharField(max_length=20, default="idea")
        ),
        migrations.AddField(
            "project",
            "slug",
            models.SlugField(max_length=255, null=True, db_index=False),
        ),
        migrations.AddField(
            "project",
            "legacy_id",
            models.BigIntegerField(null=True, unique=True, editable=False),
        ),
        # Drop the identity before converting integer keys to UUID hex strings.
        migrations.AlterField(
            "project", "id", models.BigIntegerField(primary_key=True)
        ),
        migrations.AlterField(
            "project", "id", models.CharField(max_length=32, primary_key=True)
        ),
        migrations.RunPython(migrate_keys),
    ]
