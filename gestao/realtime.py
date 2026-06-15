from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer


GLOBAL_UPDATE_GROUP = 'global_app_updates'


def broadcast_global_update(payload):
    channel_layer = get_channel_layer()
    if not channel_layer:
        return

    async_to_sync(channel_layer.group_send)(
        GLOBAL_UPDATE_GROUP,
        {
            'type': 'global.update',
            'payload': payload,
        },
    )
