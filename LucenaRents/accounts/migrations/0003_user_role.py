from django.db import migrations, models


def populate_user_roles(apps, schema_editor):
    User = apps.get_model('accounts', 'User')
    Property = apps.get_model('properties', 'Property')
    lister_ids = set(Property.objects.values_list('landlord_id', flat=True))

    for user in User.objects.all():
        if user.is_superuser or user.is_staff:
            user.role = 'ADMIN'
        elif user.landlord_status in ('APPROVED', 'PENDING', 'SUSPENDED') or user.id in lister_ids:
            user.role = 'LANDLORD'
        else:
            user.role = 'RENTER'
        user.save(update_fields=['role'])


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0002_marketplace_upgrades'),
        ('properties', '0002_marketplace_upgrades'),
    ]

    operations = [
        migrations.AddField(
            model_name='user',
            name='role',
            field=models.CharField(
                choices=[('RENTER', 'Renter'), ('LANDLORD', 'Landlord'), ('ADMIN', 'Admin')],
                default='RENTER',
                max_length=15,
            ),
        ),
        migrations.RunPython(populate_user_roles, migrations.RunPython.noop),
    ]
