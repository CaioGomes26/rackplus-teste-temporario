import os
import sys
import platform
import uuid
import winreg
import subprocess
import psutil

def get_reg_value(hive, path, name):
    try:
        with winreg.OpenKey(hive, path) as key:
            value, _ = winreg.QueryValueEx(key, name)
            return str(value).strip()
    except Exception:
        return None

def get_cpu_name():
    # Tenta ler do registro (mais rápido e limpo)
    cpu = get_reg_value(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0", "ProcessorNameString")
    if cpu:
        return cpu
    
    # Fallback platform
    return platform.processor() or "Processador Desconhecido"

def get_os_name():
    # Tenta ler do registro
    product_name = get_reg_value(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion", "ProductName")
    release_id = get_reg_value(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion", "DisplayVersion") or \
                 get_reg_value(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion", "ReleaseId")
    
    if product_name:
        if release_id:
            return f"{product_name} (Build {release_id})"
        return product_name
        
    return f"{platform.system()} {platform.release()} ({platform.version()})"

def run_cmd(args):
    try:
        # Executa comando sem abrir janela de console
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        output = subprocess.check_output(args, startupinfo=startupinfo, stderr=subprocess.DEVNULL)
        return output.decode().strip()
    except Exception:
        return None

def get_hw_serial():
    # 1. Tenta ler do Registro
    serial = get_reg_value(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\BIOS", "SystemSerialNumber")
    if serial:
        # Limpa o serial
        cleaned = serial.strip().lower()
        invalid_patterns = ['to be filled', 'default', 'none', '00000000', '12345678', 'not specified', 'fill']
        if not any(pat in cleaned for pat in invalid_patterns) and len(cleaned) > 3:
            return serial

    # 2. Tenta via WMIC (executando de forma invisível)
    wmic_out = run_cmd("wmic bios get serialnumber")
    if wmic_out:
        lines = [line.strip() for line in wmic_out.split('\n') if line.strip()]
        if len(lines) > 1:
            serial = lines[1]
            cleaned = serial.lower()
            invalid_patterns = ['to be filled', 'default', 'none', '00000000', '12345678', 'not specified', 'fill']
            if not any(pat in cleaned for pat in invalid_patterns) and len(cleaned) > 3:
                return serial

    # 3. Tenta ler MachineGuid (único por instalação do Windows)
    machine_guid = get_reg_value(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Cryptography", "MachineGuid")
    if machine_guid:
        return f"WIN-{machine_guid[:15]}".upper()

    return None

class Collector:
    def __init__(self, config_manager):
        self.config = config_manager

    def get_serial_id(self):
        # Obtém o serial de hardware
        serial = get_hw_serial()
        if serial:
            return serial

        # Se falhar, verifica se já existe um UUID persistido no config.json
        fallback = self.config.fallback_uuid
        if not fallback:
            # Gera um novo UUID de fallback e salva nas configurações
            fallback = f"UUID-{uuid.uuid4().hex[:15]}".upper()
            self.config.fallback_uuid = fallback
            
        return fallback

    def collect_static_info(self):
        """Coleta informações que mudam raramente (inventário)"""
        # RAM Total em GB
        ram_bytes = psutil.virtual_memory().total
        ram_gb = max(1, round(ram_bytes / (1024 ** 3)))

        # Armazenamento total em GB (da unidade principal C:)
        try:
            disk_total_bytes = psutil.disk_usage('C:\\').total
            disk_total_gb = max(1, round(disk_total_bytes / (1024 ** 3)))
        except Exception:
            disk_total_gb = 100 # Valor de fallback seguro

        return {
            "serial_id": self.get_serial_id(),
            "sistema_operacional": get_os_name(),
            "processador": get_cpu_name(),
            "ram": ram_gb,
            "armazenamento_total_gb": disk_total_gb
        }

    def collect_dynamic_info(self):
        """Coleta informações dinâmicas (telemetria periódica)"""
        # Armazenamento usado em GB da unidade C:
        try:
            disk_used_bytes = psutil.disk_usage('C:\\').used
            disk_used_gb = round(disk_used_bytes / (1024 ** 3))
        except Exception:
            disk_used_gb = 0

        # Informações de Bateria
        bateria_pct = 100
        status_conexao = "conectado"  # Padrão desktop / conectado à tomada
        
        battery = psutil.sensors_battery()
        if battery is not None:
            bateria_pct = round(battery.percent)
            if battery.power_plugged:
                status_conexao = "conectado_carregando"
            else:
                status_conexao = "conectado"  # Rodando na bateria, mas online

        return {
            "bateria_pct": bateria_pct,
            "status_conexao": status_conexao,
            "armazenamento_usado_gb": disk_used_gb
        }
