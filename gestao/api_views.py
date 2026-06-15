from rest_framework import viewsets, status
from rest_framework.response import Response
from .models import Sala, Rack, Device, TelemetryLog
from .realtime import broadcast_global_update
from .serializers import (
    SalaSerializer,
    RackSerializer,
    RackDetalheSerializer,
    DeviceSerializer,
    TelemetryLogSerializer,
)


class PadraoRackPlusViewSet(viewsets.ModelViewSet):
    """
    Classe base para todas as ViewSets do projeto.
    Padroniza respostas com mensagens de feedback e campo success.
    O nome do recurso é lido automaticamente via verbose_name do model.
    """

    @property
    def model_name_br(self):
        return self.queryset.model._meta.verbose_name

    def create(self, request, *args, **kwargs):
        response = super().create(request, *args, **kwargs)
        return Response({
            'success': True,
            'message': f'{self.model_name_br} cadastrado(a) com sucesso.',
            'data': response.data,
        }, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        response = super().update(request, *args, **kwargs)
        tipo = 'atualizado(a)' if request.method == 'PUT' else 'modificado(a)'
        return Response({
            'success': True,
            'message': f'{self.model_name_br} {tipo} com sucesso.',
            'data': response.data,
        }, status=status.HTTP_200_OK)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance_id = instance.id
        model_name = instance._meta.model_name
        model_label = str(instance)
        super().destroy(request, *args, **kwargs)
        broadcast_global_update({
            'event': 'app.updated',
            'scope': 'global',
            'resource': model_name,
            'action': 'deleted',
            'object_id': instance_id,
            'label': model_label,
        })
        return Response({
            'success': True,
            'message': f'{self.model_name_br} removido(a) com sucesso.',
            'data': {'id': instance_id},
        }, status=status.HTTP_200_OK)


class SalaViewSet(PadraoRackPlusViewSet):
    queryset = Sala.objects.all()
    serializer_class = SalaSerializer


class RackViewSet(PadraoRackPlusViewSet):
    queryset = Rack.objects.all()
    serializer_class = RackSerializer

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return RackDetalheSerializer
        return RackSerializer

class DeviceViewSet(PadraoRackPlusViewSet): 
    queryset = Device.objects.all()
    serializer_class = DeviceSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        dados_validados = serializer.validated_data

        serial_id = dados_validados.pop('serial_id')

        # Remove rack dos defaults — o vínculo só é gerenciado pela interface web
        dados_validados.pop('rack', None)

        device, created = Device.objects.update_or_create(
            serial_id=serial_id,
            defaults=dados_validados
        )

        serializer_resposta = self.get_serializer(device)
        acao = 'cadastrado' if created else 'atualizado'

        return Response({
            'success': True,
            'message': f'Device {acao} automaticamente com sucesso.',
            'data': serializer_resposta.data,
        }, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


class TelemetryLogViewSet(PadraoRackPlusViewSet):
    queryset = TelemetryLog.objects.select_related('device').all()
    serializer_class = TelemetryLogSerializer
