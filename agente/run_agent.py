"""
Ponto de entrada simples para execução direta do agente (modo standalone / teste).
Use este arquivo para testar o agente fora do contexto de Serviço do Windows.
Para rodar como serviço, use service_wrapper.py.
"""
import sys
import os

# Garante que a pasta do agente esteja no sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agent import TelemetryAgent

if __name__ == "__main__":
    agent = TelemetryAgent()
    try:
        print("[RACK+] Iniciando agente em modo standalone (Ctrl+C para parar)...")
        agent.start()
    except KeyboardInterrupt:
        agent.stop()
        print("[RACK+] Agente encerrado.")
