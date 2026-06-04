from .models import Device

def devices_descobertos_count(request):
    if request.user.is_authenticated:
        count = Device.objects.filter(rack=None, arquivado=False).count()
        return {'descobertos_count': count}
    return {'descobertos_count': 0}
