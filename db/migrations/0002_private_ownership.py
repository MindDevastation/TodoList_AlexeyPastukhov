from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def require_empty_legacy_data(apps, schema_editor):
    alias = schema_editor.connection.alias
    if any(apps.get_model("db", name).objects.using(alias).exists() for name in ("Task", "Tag")):
        raise RuntimeError("Existing task/tag ownership is unknown. Back up and migrate with an explicitly approved owner mapping; no records were changed.")


class Migration(migrations.Migration):
    dependencies = [("db", "0001_initial"), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.RunPython(require_empty_legacy_data, migrations.RunPython.noop),
        migrations.AddField(
            model_name="tag", name="owner",
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="todo_tags", to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddField(
            model_name="task", name="owner",
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="todo_tasks", to=settings.AUTH_USER_MODEL),
        ),
        migrations.AlterField(model_name="tag", name="name", field=models.CharField(max_length=50)),
        migrations.AlterModelOptions(name="tag", options={"ordering": ["name", "pk"]}),
        migrations.AddConstraint(model_name="tag", constraint=models.UniqueConstraint(fields=("owner", "name"), name="unique_tag_per_owner")),
        migrations.RunPython(migrations.RunPython.noop, require_empty_legacy_data),
    ]
