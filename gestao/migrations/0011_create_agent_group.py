from django.db import migrations

def create_agent_group(apps, schema_editor):
    Group = apps.get_model('auth', 'Group')
    Permission = apps.get_model('auth', 'Permission')
    ContentType = apps.get_model('contenttypes', 'ContentType')
    
    # Fetch ContentTypes for Device and TelemetryLog safely by querying the database
    try:
        device_ct = ContentType.objects.get(app_label='gestao', model='device')
        log_ct = ContentType.objects.get(app_label='gestao', model='telemetrylog')
    except ContentType.DoesNotExist:
        # Fallback if contenttypes aren't fully populated in this schema phase
        Device = apps.get_model('gestao', 'Device')
        TelemetryLog = apps.get_model('gestao', 'TelemetryLog')
        device_ct = ContentType.objects.get_for_model(Device)
        log_ct = ContentType.objects.get_for_model(TelemetryLog)
    
    # Get or create the group
    group, _ = Group.objects.get_or_create(name='Agentes de Telemetria')
    
    # Permissions we want to assign (view, add, change, delete)
    codenames = [
        'view_device', 'add_device', 'change_device', 'delete_device',
        'view_telemetrylog', 'add_telemetrylog', 'change_telemetrylog', 'delete_telemetrylog'
    ]
                 
    # Find all permissions matching codenames and content types
    perms = Permission.objects.filter(
        codename__in=codenames,
        content_type__in=[device_ct, log_ct]
    )
    
    # Assign permissions to group
    group.permissions.set(perms)
    
    # Add agent user to the group if it exists
    User = apps.get_model('auth', 'User')
    try:
        user = User.objects.get(username='agente')
        user.groups.add(group)
    except User.DoesNotExist:
        pass

def remove_agent_group(apps, schema_editor):
    Group = apps.get_model('auth', 'Group')
    Group.objects.filter(name='Agentes de Telemetria').delete()

class Migration(migrations.Migration):
    dependencies = [
        ('gestao', '0010_alter_devicetelemetry_ultimo_log'),
    ]

    operations = [
        migrations.RunPython(create_agent_group, remove_agent_group),
    ]
