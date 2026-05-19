import django.core.validators
import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models


def populate_receipt_numbers(apps, schema_editor):
    Contribution = apps.get_model("welfare", "Contribution")
    for index, contribution in enumerate(Contribution.objects.order_by("contribution_date", "id"), start=1):
        if contribution.receipt_number:
            continue
        date_part = contribution.contribution_date.strftime("%Y%m%d")
        contribution.receipt_number = f"WF-{date_part}-{index:04d}"
        contribution.save(update_fields=["receipt_number"])


class Migration(migrations.Migration):
    dependencies = [
        ("welfare", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="member",
            name="emergency_contact_name",
            field=models.CharField(blank=True, max_length=120),
        ),
        migrations.AddField(
            model_name="member",
            name="emergency_contact_phone",
            field=models.CharField(blank=True, max_length=40),
        ),
        migrations.AddField(
            model_name="member",
            name="household_size",
            field=models.PositiveIntegerField(default=1),
        ),
        migrations.AddField(
            model_name="member",
            name="is_confidential",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="contribution",
            name="receipt_number",
            field=models.CharField(blank=True, max_length=40),
        ),
        migrations.AddField(
            model_name="contribution",
            name="verified_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="contribution",
            name="verified_by",
            field=models.CharField(blank=True, max_length=120),
        ),
        migrations.AddField(
            model_name="assistancerequest",
            name="approved_by",
            field=models.CharField(blank=True, max_length=120),
        ),
        migrations.AddField(
            model_name="assistancerequest",
            name="confidential_notes",
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name="assistancerequest",
            name="disbursed_by",
            field=models.CharField(blank=True, max_length=120),
        ),
        migrations.AddField(
            model_name="assistancerequest",
            name="follow_up_date",
            field=models.DateField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="assistancerequest",
            name="follow_up_notes",
            field=models.TextField(blank=True),
        ),
        migrations.CreateModel(
            name="AuditLog",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("actor", models.CharField(blank=True, max_length=120)),
                ("action", models.CharField(max_length=80)),
                ("model_name", models.CharField(max_length=80)),
                ("object_id", models.CharField(max_length=80)),
                ("summary", models.TextField(blank=True)),
            ],
            options={
                "ordering": ["-created_at"],
                "indexes": [
                    models.Index(fields=["model_name", "object_id"], name="welfare_aud_model_n_7be2c7_idx"),
                    models.Index(fields=["action"], name="welfare_aud_action_1e0693_idx"),
                ],
            },
        ),
        migrations.RunPython(populate_receipt_numbers, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="contribution",
            name="receipt_number",
            field=models.CharField(blank=True, max_length=40, unique=True),
        ),
    ]
