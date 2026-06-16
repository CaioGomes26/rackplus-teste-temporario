import win32serviceutil
import win32service
import win32event
import servicemanager
import socket
import sys
import os
import threading

# Garante que a pasta do script esteja no sys.path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from agent import TelemetryAgent

class RackPlusTelemetryService(win32serviceutil.ServiceFramework):
    _svc_name_ = "RackPlusTelemetryAgent"
    _svc_display_name_ = "Rack+ Telemetry Agent"
    _svc_description_ = "Coleta e envia dados de telemetria desta máquina periodicamente para a API do Rack+."

    def __init__(self, args):
        win32serviceutil.ServiceFramework.__init__(self, args)
        self.hWaitStop = win32event.CreateEvent(None, 0, 0, None)
        socket.setdefaulttimeout(60)
        self.agent = TelemetryAgent()

    def SvcStop(self):
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
        win32event.SetEvent(self.hWaitStop)
        self.agent.stop()

    def SvcDoRun(self):
        servicemanager.LogMsg(
            servicemanager.EVENTLOG_INFORMATION_TYPE,
            servicemanager.PYS_SERVICE_STARTED,
            (self._svc_name_, '')
        )
        self.main()

    def main(self):
        # Inicia o loop do agente em uma thread secundária
        thread = threading.Thread(target=self.agent.start, daemon=True)
        thread.start()

        # Aguarda pelo sinal de encerramento do serviço do Windows
        win32event.WaitForSingleObject(self.hWaitStop, win32event.INFINITE)
        self.agent.stop()
        thread.join(timeout=5)

if __name__ == '__main__':
    if len(sys.argv) == 1:
        # Inicialização pelo Windows Service Control Manager
        servicemanager.Initialize()
        servicemanager.PrepareToHostSingle(RackPlusTelemetryService)
        servicemanager.StartServiceCtrlDispatcher()
    else:
        # Permite instalar, desinstalar, iniciar ou parar o serviço via linha de comando
        win32serviceutil.HandleCommandLine(RackPlusTelemetryService)
