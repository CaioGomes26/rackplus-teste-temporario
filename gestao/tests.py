from django.contrib.auth.models import User
from unittest.mock import patch

from rest_framework import status
from rest_framework.test import APITestCase

from .models import Device, DeviceTelemetry, Rack, Sala, TelemetryLog


class TelemetryLogIngestaoTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='api-user',
            password='senha-teste'
        )
        self.client.force_authenticate(user=self.user)
        self.device = Device.objects.create(
            serial_id='NT-001',
            sistema_operacional='Windows 11 Pro',
            processador='Intel Core i7',
            ram=16,
            armazenamento_total_gb=512,
        )

    def test_rejeita_armazenamento_usado_maior_que_total_do_device(self):
        payload = {
            'device': self.device.id,
            'bateria_pct': 80,
            'status_conexao': 'conectado',
            'armazenamento_usado_gb': 700,
        }

        response = self.client.post('/api/logs/', payload, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('armazenamento_usado_gb', response.data)
        self.assertEqual(TelemetryLog.objects.count(), 0)
        self.assertEqual(DeviceTelemetry.objects.count(), 0)

    def test_cria_log_e_atualiza_telemetria_atual_com_payload_valido(self):
        payload = {
            'device': self.device.id,
            'bateria_pct': 80,
            'status_conexao': 'conectado',
            'armazenamento_usado_gb': 256,
        }

        response = self.client.post('/api/logs/', payload, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(TelemetryLog.objects.count(), 1)
        telemetria = DeviceTelemetry.objects.get(device=self.device)
        self.assertEqual(telemetria.armazenamento_usado_gb, 256)
        self.assertEqual(telemetria.bateria_pct, 80)
        self.assertEqual(telemetria.status_conexao, 'conectado')

    def test_publica_evento_no_websocket_apos_ingestao_com_sucesso(self):
        class FakeChannelLayer:
            def __init__(self):
                self.events = []

            async def group_send(self, group_name, message):
                self.events.append((group_name, message))

        fake_channel_layer = FakeChannelLayer()

        payload = {
            'device': self.device.id,
            'bateria_pct': 75,
            'status_conexao': 'conectado',
            'armazenamento_usado_gb': 128,
        }

        with (
            patch('gestao.realtime.get_channel_layer', return_value=fake_channel_layer),
            patch('gestao.serializers.transaction.on_commit', side_effect=lambda callback: callback()),
        ):
            response = self.client.post('/api/logs/', payload, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(fake_channel_layer.events), 1)

        group_name, message = fake_channel_layer.events[0]
        self.assertEqual(group_name, 'global_app_updates')
        self.assertEqual(message['type'], 'global.update')
        self.assertEqual(message['payload']['scope'], 'global')
        self.assertEqual(message['payload']['event'], 'telemetry.updated')
        self.assertEqual(message['payload']['device_id'], self.device.id)
        self.assertEqual(message['payload']['log']['bateria_pct'], 75)


class GlobalRealtimeSignalsTests(APITestCase):
    def setUp(self):
        self.sala = Sala.objects.create(
            nome='Sala 101',
            localizacao='Bloco A',
        )
        self.rack = Rack.objects.create(
            nome='Rack 01',
            sala=self.sala,
        )
        self.device = Device.objects.create(
            serial_id='DEV-001',
            sistema_operacional='Windows 11 Pro',
            processador='Intel Core i5',
            ram=8,
            armazenamento_total_gb=256,
        )

    def test_sala_gera_broadcast_global_ao_salvar(self):
        eventos = []

        with (
            patch('gestao.signals.broadcast_global_update', side_effect=lambda payload: eventos.append(payload)),
            patch('gestao.signals.transaction.on_commit', side_effect=lambda callback: callback()),
        ):
            self.sala.nome = 'Sala 102'
            self.sala.save(update_fields=['nome'])

        self.assertEqual(len(eventos), 1)
        self.assertEqual(eventos[0]['resource'], 'sala')
        self.assertEqual(eventos[0]['action'], 'updated')
        self.assertEqual(eventos[0]['label'], 'Sala 102')

    def test_device_gera_broadcast_global_ao_salvar(self):
        eventos = []

        with (
            patch('gestao.signals.broadcast_global_update', side_effect=lambda payload: eventos.append(payload)),
            patch('gestao.signals.transaction.on_commit', side_effect=lambda callback: callback()),
        ):
            self.device.rack = self.rack
            self.device.save(update_fields=['rack'])

        self.assertEqual(len(eventos), 1)
        self.assertEqual(eventos[0]['resource'], 'device')
        self.assertEqual(eventos[0]['action'], 'updated')
        self.assertEqual(eventos[0]['rack_id'], self.rack.id)
        self.assertEqual(eventos[0]['sala_id'], self.sala.id)
