from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Device, Rack, Sala
from .realtime import broadcast_global_update


def _broadcast_after_commit(payload):
    transaction.on_commit(lambda payload=payload: broadcast_global_update(payload))


@receiver(post_save, sender=Sala)
def notificar_sala_salva(sender, instance, created, **kwargs):
    _broadcast_after_commit(
        {
            'event': 'app.updated',
            'scope': 'global',
            'resource': 'sala',
            'action': 'created' if created else 'updated',
            'object_id': instance.pk,
            'label': instance.nome,
            'localizacao': instance.localizacao,
        }
    )


@receiver(post_save, sender=Rack)
def notificar_rack_salvo(sender, instance, created, **kwargs):
    _broadcast_after_commit(
        {
            'event': 'app.updated',
            'scope': 'global',
            'resource': 'rack',
            'action': 'created' if created else 'updated',
            'object_id': instance.pk,
            'label': instance.nome,
            'sala_id': instance.sala_id,
            'sala_nome': instance.sala.nome if instance.sala_id else None,
        }
    )


@receiver(post_save, sender=Device)
def notificar_device_salvo(sender, instance, created, **kwargs):
    _broadcast_after_commit(
        {
            'event': 'app.updated',
            'scope': 'global',
            'resource': 'device',
            'action': 'created' if created else 'updated',
            'object_id': instance.pk,
            'label': instance.serial_id,
            'rack_id': instance.rack_id,
            'rack_nome': instance.rack.nome if instance.rack_id else None,
            'sala_id': instance.rack.sala_id if instance.rack_id and instance.rack else None,
        }
    )
