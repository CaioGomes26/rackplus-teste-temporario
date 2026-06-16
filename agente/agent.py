import time
import sys
import os
import traceback

from config import Config
from collector import Collector
from cache import LocalCache
from client import RackPlusClient

class TelemetryAgent:
    def __init__(self):
        self.config = Config()
        self.collector = Collector(self.config)
        self.cache = LocalCache(self.config.local_cache_db_path)
        self.client = RackPlusClient(self.config)
        self.running = True

    def run_cycle(self):
        print("\n--- Iniciando ciclo de coleta de telemetria ---")
        try:
            # 1. Coleta dados dinâmicos da máquina atual
            dynamic_info = self.collector.collect_dynamic_info()
            print(f"Métricas locais: Bateria={dynamic_info['bateria_pct']}%, Conexão={dynamic_info['status_conexao']}, Uso Disco={dynamic_info['armazenamento_usado_gb']} GB")

            # 2. Tenta conectar e processar filas/registro
            try:
                # Garante autenticação
                if not self.client.access_token:
                    self.client.authenticate()

                # Garante registro do dispositivo
                if not self.client.device_id:
                    print("Registrando dispositivo no servidor...")
                    static_info = self.collector.collect_static_info()
                    print(f"Dados estáticos enviados: {static_info}")
                    dev_id = self.client.register_device(static_info)
                    if dev_id:
                        print(f"Dispositivo registrado com sucesso! ID do Banco: {dev_id}")
                    else:
                        print("Não foi possível registrar o dispositivo no servidor.")
                        # Salva no cache local para tentar depois
                        self.cache.add_log(
                            dynamic_info["bateria_pct"],
                            dynamic_info["status_conexao"],
                            dynamic_info["armazenamento_usado_gb"]
                        )
                        return

                # Se o dispositivo está registrado, tenta esvaziar a fila de cache local
                cached_logs = self.cache.get_all_logs()
                if cached_logs:
                    print(f"Encontrados {len(cached_logs)} logs offline no cache. Enviando...")
                    for log in cached_logs:
                        try:
                            # Tenta enviar o log antigo
                            if self.client.send_telemetry_log(log):
                                # Se enviado com sucesso, apaga do cache local
                                self.cache.remove_log(log["id"])
                            else:
                                # Se der erro de validação ou outro, interrompe a transmissão da fila
                                break
                        except ConnectionError:
                            print("Queda de conexão durante o envio do cache.")
                            raise

                # 3. Envia o log atual coletado neste ciclo
                print("Enviando telemetria atual para o servidor...")
                if not self.client.send_telemetry_log(dynamic_info):
                    print("Servidor rejeitou a telemetria atual. Salvando no cache...")
                    self.cache.add_log(
                        dynamic_info["bateria_pct"],
                        dynamic_info["status_conexao"],
                        dynamic_info["armazenamento_usado_gb"]
                    )
                else:
                    print("Telemetria enviada com sucesso!")

            except ConnectionError:
                # Se falhar a conexão, salva no cache local
                print("Servidor inacessível. Salvando telemetria no cache local...")
                self.cache.add_log(
                    dynamic_info["bateria_pct"],
                    dynamic_info["status_conexao"],
                    dynamic_info["armazenamento_usado_gb"]
                )

        except Exception as e:
            print(f"Erro inesperado no ciclo de telemetria: {e}")
            traceback.print_exc()

    def start(self):
        print(f"Agente RACK+ Iniciado.")
        print(f"Servidor: {self.config.server_url}")
        print(f"Intervalo: {self.config.interval_seconds} segundos")
        print(f"Cache local: {self.config.local_cache_db_path}")
        
        while self.running:
            self.run_cycle()
            # Aguarda o próximo ciclo em intervalos de 1s para responder a encerramentos mais rápido
            for _ in range(self.config.interval_seconds):
                if not self.running:
                    break
                time.sleep(1)

    def stop(self):
        print("Finalizando agente de telemetria...")
        self.running = False

if __name__ == "__main__":
    agent = TelemetryAgent()
    try:
        agent.start()
    except KeyboardInterrupt:
        agent.stop()
