import requests
import urllib3

# Desabilita avisos de SSL se necessário
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class RackPlusClient:
    def __init__(self, config_manager):
        self.config = config_manager
        self.base_url = self.config.server_url
        self.username = self.config.api_username
        self.password = self.config.api_password
        
        self.access_token = None
        self.refresh_token = None
        self.device_id = None

    def authenticate(self):
        """Autentica na API e obtém os tokens JWT"""
        url = f"{self.base_url}/api/token/"
        payload = {
            "username": self.username,
            "password": self.password
        }
        try:
            response = requests.post(url, json=payload, verify=False, timeout=10)
            if response.status_code == 200:
                tokens = response.json()
                self.access_token = tokens.get("access")
                self.refresh_token = tokens.get("refresh")
                return True
            else:
                print(f"Erro na autenticação: status {response.status_code} - {response.text}")
                return False
        except Exception as e:
            print(f"Erro de conexão ao autenticar: {e}")
            raise ConnectionError("Servidor indisponível")

    def refresh_access_token(self):
        """Renova o token de acesso utilizando o token de atualização"""
        if not self.refresh_token:
            return self.authenticate()

        url = f"{self.base_url}/api/token/refresh/"
        payload = {"refresh": self.refresh_token}
        try:
            response = requests.post(url, json=payload, verify=False, timeout=10)
            if response.status_code == 200:
                self.access_token = response.json().get("access")
                # Se rotacionou o refresh token
                new_refresh = response.json().get("refresh")
                if new_refresh:
                    self.refresh_token = new_refresh
                return True
            else:
                # Se o refresh falhar, tenta autenticar do zero
                return self.authenticate()
        except Exception:
            return False

    def _request_with_retry(self, method, endpoint, json_payload=None):
        """Faz a requisição HTTP com renovação de token se retornar 401"""
        if not self.access_token:
            self.authenticate()

        url = f"{self.base_url}{endpoint}"
        headers = {"Authorization": f"Bearer {self.access_token}"}

        try:
            if method == "POST":
                response = requests.post(url, json=json_payload, headers=headers, verify=False, timeout=10)
            else:
                response = requests.get(url, headers=headers, verify=False, timeout=10)

            # Se der não autorizado, tenta renovar o token
            if response.status_code == 401:
                if self.refresh_access_token():
                    headers["Authorization"] = f"Bearer {self.access_token}"
                    if method == "POST":
                        response = requests.post(url, json=json_payload, headers=headers, verify=False, timeout=10)
                    else:
                        response = requests.get(url, headers=headers, verify=False, timeout=10)

            return response
        except requests.exceptions.RequestException as e:
            print(f"Erro na requisição para {endpoint}: {e}")
            raise ConnectionError("Servidor fora do ar")

    def register_device(self, static_info):
        """Registra o dispositivo na API e retorna seu ID numérico do banco de dados"""
        # static_info contém serial_id, sistema_operacional, processador, ram, armazenamento_total_gb
        try:
            response = self._request_with_retry("POST", "/api/devices/", static_info)
            if response.status_code in [200, 201]:
                res_data = response.json()
                # O serializer do django retorna a estrutura {"success": True, "data": {...}}
                device_data = res_data.get("data", {})
                self.device_id = device_data.get("id")
                return self.device_id
            else:
                print(f"Erro ao registrar device: {response.status_code} - {response.text}")
                return None
        except ConnectionError:
            raise
        except Exception as e:
            print(f"Erro inesperado no registro do dispositivo: {e}")
            return None

    def send_telemetry_log(self, telemetry_data):
        """Envia o log de telemetria para a API"""
        if not self.device_id:
            raise ValueError("ID do dispositivo não definido. Registre o dispositivo primeiro.")

        # API espera: device (ID numérico), bateria_pct, status_conexao, armazenamento_usado_gb
        payload = {
            "device": self.device_id,
            "bateria_pct": telemetry_data["bateria_pct"],
            "status_conexao": telemetry_data["status_conexao"],
            "armazenamento_usado_gb": telemetry_data["armazenamento_usado_gb"]
        }

        try:
            response = self._request_with_retry("POST", "/api/logs/", payload)
            if response.status_code == 201:
                return True
            else:
                print(f"Erro ao enviar log: {response.status_code} - {response.text}")
                return False
        except ConnectionError:
            raise
        except Exception as e:
            print(f"Erro ao enviar log de telemetria: {e}")
            return False
