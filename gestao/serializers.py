from rest_framework import serializers
from .models import Sala, Rack, Device, DeviceTelemetry, TelemetryLog


class DeviceSimplificadoSerializer(serializers.ModelSerializer):
    """Exibição resumida de Devices dentro do Rack."""
    class Meta:
        model = Device
        fields = ['id', 'serial_id']


class RackSimplificadoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Rack
        fields = ['id', 'nome']


class SalaSerializer(serializers.ModelSerializer):
    racks = RackSimplificadoSerializer(many=True, read_only=True)

    class Meta:
        model = Sala
        fields = ['id', 'nome', 'localizacao', 'racks', 'criado_em']

    def validate(self, attrs):
        nome = attrs.get('nome', getattr(self.instance, 'nome', None))
        localizacao = attrs.get('localizacao', getattr(self.instance, 'localizacao', None))

        queryset = Sala.objects.filter(nome=nome, localizacao=localizacao)

        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)

        if queryset.exists():
            raise serializers.ValidationError(
                'Já existe uma sala com este nome nesta localização.'
            )

        return attrs


class DeviceTelemetrySerializer(serializers.ModelSerializer):
    class Meta:
        model = DeviceTelemetry
        fields = '__all__'


class TelemetryLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = TelemetryLog
        fields = '__all__'

    def validate(self, data):
        """
        Garante que o armazenamento usado não excede a capacidade total do dispositivo.
        """
        device = data.get('device')
        armazenamento_usado = data.get('armazenamento_usado_gb')

        if device and armazenamento_usado > device.armazenamento_total_gb:
            raise serializers.ValidationError({
                "armazenamento_usado_gb": f"O valor informado ({armazenamento_usado}GB) excede a capacidade total do dispositivo ({device.armazenamento_total_gb}GB)."
            })
        
        return data

    def create(self, validated_data):
        log = super().create(validated_data)
        # Atualiza ou cria o instantâneo da telemetria atual para o dispositivo
        DeviceTelemetry.objects.update_or_create(
            device=log.device,
            defaults={
                'bateria_pct': log.bateria_pct,
                'status_conexao': log.status_conexao,
                'armazenamento_usado_gb': log.armazenamento_usado_gb,
                'ultimo_log': log.registrado_em,
            },
        )
        return log


class DeviceSerializer(serializers.ModelSerializer):
    telemetria_atual = DeviceTelemetrySerializer(read_only=True)

    class Meta:
        model = Device
        fields = [
            'id', 'serial_id', 'rack', 'processador', 
            'ram_total_gb', 'armazenamento_total_gb', 'sistema_operacional', 
            'arquivado', 'criado_em', 'tem_telemetria', 'telemetria_atual'
        ]


class RackSerializer(serializers.ModelSerializer):
    localizacao_sala = serializers.CharField(source='sala.localizacao', read_only=True)
    devices = DeviceSimplificadoSerializer(many=True, read_only=True)

    class Meta:
        model = Rack
        fields = ['id', 'nome', 'sala', 'localizacao_sala', 'devices', 'criado_em']