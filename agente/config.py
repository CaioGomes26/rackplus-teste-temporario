import os
import sys
import configparser

class Config:
    def __init__(self):
        # Localiza o config.ini no mesmo diretorio do arquivo atual ou do executavel
        if getattr(sys, 'frozen', False):
            self.dir_path = os.path.dirname(sys.executable)
        else:
            self.dir_path = os.path.dirname(os.path.abspath(__file__))
        self.config_path = os.path.join(self.dir_path, 'config.ini')
        self.parser = configparser.ConfigParser()
        self.load()

    def load(self):
        if os.path.exists(self.config_path):
            try:
                self.parser.read(self.config_path, encoding='utf-8')
            except Exception as e:
                print(f"Erro ao ler config.ini: {e}")
        
        # Garante que as seções básicas existem
        if not self.parser.has_section('Server'):
            self.parser.add_section('Server')
        if not self.parser.has_section('Agent'):
            self.parser.add_section('Agent')

        # Define padrões de forma inline
        if not self.parser.has_option('Server', 'url'):
            self.parser.set('Server', 'url', 'http://127.0.0.1:8000')
        if not self.parser.has_option('Agent', 'interval'):
            self.parser.set('Agent', 'interval', '60')
        if not self.parser.has_option('Agent', 'local_cache_db'):
            self.parser.set('Agent', 'local_cache_db', 'agente_cache.db')
        if not self.parser.has_option('Agent', 'fallback_uuid'):
            self.parser.set('Agent', 'fallback_uuid', '')

    def save(self):
        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                self.parser.write(f)
        except Exception as e:
            print(f"Erro ao salvar config.ini: {e}")

    @property
    def server_url(self):
        return self.parser.get('Server', 'url', fallback='http://127.0.0.1:8000').rstrip('/')

    @property
    def api_username(self):
        # Credenciais embutidas com segurança para evitar exposição no arquivo .ini externo
        return 'agente'

    @property
    def api_password(self):
        # Credenciais embutidas com segurança para evitar exposição no arquivo .ini externo
        return 'agente'

    @property
    def interval_seconds(self):
        try:
            return int(self.parser.get('Agent', 'interval', fallback='60'))
        except ValueError:
            return 60

    @property
    def local_cache_db_path(self):
        db_name = self.parser.get('Agent', 'local_cache_db', fallback='agente_cache.db')
        if os.path.isabs(db_name):
            return db_name
        return os.path.join(self.dir_path, db_name)

    @property
    def fallback_uuid(self):
        val = self.parser.get('Agent', 'fallback_uuid', fallback='')
        return val if val.strip() else None

    @fallback_uuid.setter
    def fallback_uuid(self, value):
        self.parser.set('Agent', 'fallback_uuid', str(value) if value else '')
        self.save()
