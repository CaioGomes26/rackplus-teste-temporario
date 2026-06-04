from rest_framework import viewsets, status
from rest_framework.response import Response
from .models import Sala, Rack, Device, TelemetryLog
from .serializers import SalaSerializer, RackSerializer, DeviceSerializer, TelemetryLogSerializer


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
        super().destroy(request, *args, **kwargs)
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


class DeviceViewSet(PadraoRackPlusViewSet):
    queryset = Device.objects.all()
    serializer_class = DeviceSerializer

    def create(self, request, *args, **kwargs):
        serial_id = request.data.get('serial_id')
        if not serial_id:
            return Response({
                'success': False,
                'message': 'O campo serial_id é obrigatório.'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Implementa o UPSERT baseado no serial_id
        device = Device.objects.filter(serial_id=serial_id).first()
        if device:
            # Atualiza os dados estáticos do dispositivo
            device.processador = request.data.get('processador', device.processador)
            device.ram_total_gb = request.data.get('ram_total_gb', device.ram_total_gb)
            device.armazenamento_total_gb = request.data.get('armazenamento_total_gb', device.armazenamento_total_gb)
            device.sistema_operacional = request.data.get('sistema_operacional', device.sistema_operacional)
            device.arquivado = False # Garante que desarquiva se a máquina voltar a reportar
            device.save()
            
            serializer = self.get_serializer(device)
            return Response({
                'success': True,
                'message': 'Dispositivo (Device) atualizado com sucesso.',
                'data': serializer.data
            }, status=status.HTTP_200_OK)
        
        # Caso não exista, cria normalmente
        return super().create(request, *args, **kwargs)


class TelemetryLogViewSet(PadraoRackPlusViewSet):
    queryset = TelemetryLog.objects.select_related('device').order_by('-registrado_em')
    serializer_class = TelemetryLogSerializer