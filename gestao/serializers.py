import logging

from django.db import transaction
from rest_framework import serializers
from .models import Sala, Rack, Device, DeviceTelemetry, TelemetryLog
from .realtime import broadcast_global_update


logger = logging.getLogger(__name__)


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


class RackSerializer(serializers.ModelSerializer):
    localizacao_sala = serializers.CharField(source='sala.localizacao', read_only=True)

    class Meta:
        model = Rack
        fields = ['id', 'nome', 'sala', 'localizacao_sala', 'criado_em']

    def validate(self, attrs):
        nome = attrs.get('nome', getattr(self.instance, 'nome', None))
        sala = attrs.get('sala', getattr(self.instance, 'sala', None))

        queryset = Rack.objects.filter(nome=nome, sala=sala)

        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)

        if queryset.exists():
            raise serializers.ValidationError(
                'Já existe um rack com este nome nesta sala.'
            )

        return attrs
    

class DeviceSimplificadoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Device
        fields = ['id', 'serial_id']


class RackDetalheSerializer(serializers.ModelSerializer):
    localizacao_sala = serializers.CharField(
        source='sala.localizacao',
        read_only=True
    )

    devices = DeviceSimplificadoSerializer(
        many=True,
        read_only=True
    )

    class Meta:
        model = Rack
        fields = ['id', 'nome', 'sala', 'localizacao_sala', 'devices', 'criado_em']

class DeviceSerializer(serializers.ModelSerializer):
    rack = serializers.PrimaryKeyRelatedField(
        queryset=Rack.objects.all(),
        required=False,
        allow_null=True
    )

    class Meta:
        model = Device
        fields = ['id', 'serial_id', 'apelido', 'sistema_operacional', 'processador', 'ram', 'armazenamento_total_gb', 'rack', 'criado_em']
        extra_kwargs = {
            'serial_id': {'validators': []},
            'apelido': {'required': False, 'allow_null': True, 'allow_blank': True},
        }


class TelemetryLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = TelemetryLog
        fields = [
            'id',
            'device',
            'bateria_pct',
            'status_conexao',
            'armazenamento_usado_gb',
            'registrado_em',
        ]
        read_only_fields = ['id', 'registrado_em']

    def validate(self, attrs):
        device = attrs.get('device', getattr(self.instance, 'device', None))
        armazenamento_usado = attrs.get(
            'armazenamento_usado_gb',
            getattr(self.instance, 'armazenamento_usado_gb', None)
        )

        if (
            device
            and armazenamento_usado is not None
            and armazenamento_usado > device.armazenamento_total_gb
        ):
            raise serializers.ValidationError({
                'armazenamento_usado_gb': (
                    f'O armazenamento usado ({armazenamento_usado} GB) nao pode '
                    f'ser maior que o armazenamento total do device '
                    f'{device.serial_id} ({device.armazenamento_total_gb} GB).'
                )
            })

        return attrs

    def create(self, validated_data):
        with transaction.atomic():
            log = TelemetryLog.objects.create(**validated_data)
            telemetry, _ = DeviceTelemetry.objects.update_or_create(
                device=log.device,
                defaults={
                    'bateria_pct': log.bateria_pct,
                    'status_conexao': log.status_conexao,
                    'armazenamento_usado_gb': log.armazenamento_usado_gb,
                    'ultimo_log': log.registrado_em,
                },
            )

            transaction.on_commit(
                lambda: self._notificar_websocket(log, telemetry)
            )

        return log

    def _notificar_websocket(self, log, telemetry):
        payload = {
            'event': 'telemetry.updated',
            'scope': 'global',
            'device_id': log.device_id,
            'device_serial_id': log.device.serial_id,
            'rack_id': log.device.rack_id,
            'sala_id': log.device.rack.sala_id if log.device.rack_id and log.device.rack else None,
            'telemetria_atual': {
                'bateria_pct': telemetry.bateria_pct,
                'status_conexao': telemetry.status_conexao,
                'armazenamento_usado_gb': telemetry.armazenamento_usado_gb,
                'ultimo_log': telemetry.ultimo_log.isoformat() if telemetry.ultimo_log else None,
                'atualizado_em': telemetry.atualizado_em.isoformat() if telemetry.atualizado_em else None,
            },
            'log': {
                'id': log.id,
                'bateria_pct': log.bateria_pct,
                'status_conexao': log.status_conexao,
                'armazenamento_usado_gb': log.armazenamento_usado_gb,
                'registrado_em': log.registrado_em.isoformat() if log.registrado_em else None,
            },
        }

        try:
            broadcast_global_update(payload)
        except Exception:
            logger.exception('Falha ao notificar websocket do device %s', log.device_id)
    
