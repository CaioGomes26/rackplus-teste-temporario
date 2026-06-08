import os
import sys
import time
import socket
import platform
import logging
import requests
import psutil
from dotenv import load_dotenv

def obter_caminho_recurso(caminho_relativo):
    """ Retorna o caminho absoluto para o recurso, funcionando no script e no .exe """
    try:
        # O PyInstaller cria uma pasta temporária em sys._MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, caminho_relativo)

# Configuração do Logger
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.StreamHandler(),
        # Salva o log na mesma pasta onde o executável principal está rodando
        logging.FileHandler("agent.log", encoding="utf-8")
    ]
)

# Carrega variáveis do arquivo .env embutido ou local
caminho_env = obter_caminho_recurso('.env')
load_dotenv(dotenv_path=caminho_env)

BASE_URL = os.getenv("BASE_URL", "http://127.0.0.1:8000").rstrip('/')
USERNAME = os.getenv("AGENT_USERNAME")
PASSWORD = os.getenv("AGENT_PASSWORD")
INTERVAL = int(os.getenv("INTERVAL", "60"))

class RackPlusAgent:
    def __init__(self):
        self.access_token = None
        self.refresh_token = None
        self.device_db_id = None
        self.hostname = socket.gethostname()

    def obter_especificacoes_estaticas(self):
        """Coleta dados de hardware estáticos da máquina."""
        # SO
        so_name = f"{platform.system()} {platform.release()} ({platform.architecture()[0]})"
        
        # Processador
        processador = platform.processor() or "Processador Desconhecido"
        if platform.system() == "Windows":
            # Tenta pegar um nome mais limpo no Windows se disponível
            try:
                import winreg
                key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0")
                processador = winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
            except Exception:
                pass

        # Memória RAM Total (GB)
        ram_total = round(psutil.virtual_memory().total / (1024 ** 3))

        # Armazenamento Total (GB)
        # Usando a raiz '/' no Linux/Mac ou 'C:\\' no Windows
        caminho_disco = 'C:\\' if platform.system() == "Windows" else '/'
        try:
            total_disco = round(psutil.disk_usage(caminho_disco).total / (1024 ** 3))
        except Exception:
            total_disco = 0

        return {
            "serial_id": self.hostname,
            "processador": processador[:100],
            "ram_total_gb": ram_total,
            "armazenamento_total_gb": total_disco,
            "sistema_operacional": so_name[:100]
        }

    def obter_metricas_dinamicas(self):
        """Coleta telemetria em tempo real."""
        # Bateria
        bateria = psutil.sensors_battery()
        bateria_pct = 100
        status_conexao = 'conectado'

        if bateria:
            bateria_pct = int(bateria.percent)
            if bateria.power_plugged:
                status_conexao = 'carregando'
            else:
                status_conexao = 'bateria'
        else:
            # Caso não tenha bateria (Desktop/Servidor), considera conectado à energia constante
            status_conexao = 'conectado'

        # Armazenamento Usado (GB)
        caminho_disco = 'C:\\' if platform.system() == "Windows" else '/'
        try:
            uso_disco = round(psutil.disk_usage(caminho_disco).used / (1024 ** 3))
        except Exception:
            uso_disco = 0

        return {
            "bateria_pct": bateria_pct,
            "status_conexao": status_conexao,
            "armazenamento_usado_gb": uso_disco
        }

    def autenticar(self):
        """Autentica na API do RACK+ usando JWT."""
        logging.info("Tentando autenticação na API...")
        url = f"{BASE_URL}/api/token/"
        try:
            response = requests.post(url, json={
                "username": USERNAME,
                "password": PASSWORD
            }, timeout=10)
            if response.status_code == 200:
                data = response.json()
                self.access_token = data.get("access")
                self.refresh_token = data.get("refresh")
                logging.info("Autenticação realizada com sucesso!")
                return True
            else:
                logging.error(f"Falha na autenticação: Código {response.status_code}. Verifique as credenciais.")
                return False
        except Exception as e:
            logging.error(f"Erro de conexão ao tentar autenticar: {e}")
            return False

    def renovar_token(self):
        """Atualiza o token de acesso expirado utilizando o refresh token."""
        if not self.refresh_token:
            return self.autenticar()

        logging.info("Renovando token de acesso...")
        url = f"{BASE_URL}/api/token/refresh/"
        try:
            response = requests.post(url, json={
                "refresh": self.refresh_token
            }, timeout=10)
            if response.status_code == 200:
                data = response.json()
                self.access_token = data.get("access")
                logging.info("Token de acesso renovado com sucesso!")
                return True
            else:
                logging.warning("Refresh token inválido ou expirado. Re-autenticando...")
                return self.autenticar()
        except Exception as e:
            logging.error(f"Erro ao tentar renovar token: {e}")
            return False

    def request_com_retry(self, metodo, url, payload=None):
        """Executa uma requisição HTTP, tratando automaticamente expiração do token JWT."""
        for tentativa in range(2):
            headers = {}
            if self.access_token:
                headers["Authorization"] = f"Bearer {self.access_token}"

            try:
                if metodo.upper() == "POST":
                    response = requests.post(url, json=payload, headers=headers, timeout=10)
                elif metodo.upper() == "GET":
                    response = requests.get(url, headers=headers, timeout=10)
                else:
                    raise ValueError(f"Método HTTP {metodo} não suportado.")

                if response.status_code == 401:
                    # Token expirado, tenta renovar e repete a requisição
                    if self.renovar_token():
                        continue
                    else:
                        return None
                
                return response
            except Exception as e:
                logging.error(f"Erro de conexão na requisição ({metodo} {url}): {e}")
                return None
        return None

    def registrar_dispositivo(self):
        """Registra (UPSERT) a máquina atual na API."""
        especs = self.obter_especificacoes_estaticas()
        logging.info(f"Registrando hardware do dispositivo: {especs}")
        url = f"{BASE_URL}/api/devices/"
        
        response = self.request_com_retry("POST", url, especs)
        if response and response.status_code in [200, 201]:
            data = response.json().get("data", {})
            self.device_db_id = data.get("id")
            logging.info(f"Dispositivo registrado com ID interno: {self.device_db_id}")
            return True
        else:
            status_code = response.status_code if response else "SEM CONEXÃO"
            logging.error(f"Erro ao registrar dispositivo. Status: {status_code}")
            return False

    def enviar_telemetria(self):
        """Coleta e envia dados operacionais dinâmicos."""
        if not self.device_db_id:
            logging.warning("Dispositivo não registrado localmente. Tentando registrar primeiro...")
            if not self.registrar_dispositivo():
                return

        telemetria = self.obter_metricas_dinamicas()
        telemetria["device"] = self.device_db_id
        
        logging.info(f"Enviando telemetria: {telemetria}")
        url = f"{BASE_URL}/api/logs/"
        
        response = self.request_com_retry("POST", url, telemetria)
        if response and response.status_code in [200, 201]:
            logging.info("Telemetria gravada com sucesso!")
        else:
            status_code = response.status_code if response else "SEM CONEXÃO"
            logging.warning(f"Falha ao enviar telemetria. Status: {status_code}")

    def iniciar(self):
        """Fluxo de execução principal do agente."""
        logging.info("Iniciando Agente RACK+...")
        
        # Garante autenticação inicial
        while not self.access_token:
            if not self.autenticar():
                logging.info("Aguardando 10 segundos antes de tentar autenticar novamente...")
                time.sleep(10)
            else:
                break

        # Garante o registro inicial do hardware
        while not self.device_db_id:
            if not self.registrar_dispositivo():
                logging.info("Aguardando 10 segundos antes de tentar registrar novamente...")
                time.sleep(10)
            else:
                break

        logging.info(f"Iniciando loop de telemetria a cada {INTERVAL} segundos...")
        while True:
            try:
                self.enviar_telemetria()
            except Exception as ex:
                logging.error(f"Erro inesperado no loop de telemetria: {ex}")
            
            time.sleep(INTERVAL)

if __name__ == "__main__":
    agent = RackPlusAgent()
    agent.iniciar()
