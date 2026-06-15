from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Device, DeviceTelemetry, TelemetryLog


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
