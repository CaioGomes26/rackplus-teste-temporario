import sqlite3
import os

class LocalCache:
    def __init__(self, db_path):
        self.db_path = db_path
        self.init_db()

    def init_db(self):
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS telemetry_cache (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        bateria_pct INTEGER,
                        status_conexao TEXT,
                        armazenamento_usado_gb INTEGER,
                        timestamp TEXT
                    )
                """)
                conn.commit()
        except Exception as e:
            print(f"Erro ao inicializar cache local: {e}")

    def add_log(self, bateria_pct, status_conexao, armazenamento_usado_gb):
        """Salva um log na fila local. Mantém no máximo 1000 registros para evitar consumo de disco."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Verifica limite de 1000 itens no cache
                cursor.execute("SELECT COUNT(*) FROM telemetry_cache")
                count = cursor.fetchone()[0]
                if count >= 1000:
                    # Remove o registro mais antigo
                    cursor.execute("DELETE FROM telemetry_cache WHERE id = (SELECT MIN(id) FROM telemetry_cache)")
                
                cursor.execute("""
                    INSERT INTO telemetry_cache (bateria_pct, status_conexao, armazenamento_usado_gb, timestamp)
                    VALUES (?, ?, ?, datetime('now', 'localtime'))
                """, (bateria_pct, status_conexao, armazenamento_usado_gb))
                conn.commit()
        except Exception as e:
            print(f"Erro ao adicionar log ao cache: {e}")

    def get_all_logs(self):
        """Retorna todos os logs ordenados pelo id (FIFO - primeiro a entrar, primeiro a sair)."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT id, bateria_pct, status_conexao, armazenamento_usado_gb FROM telemetry_cache ORDER BY id ASC")
                rows = cursor.fetchall()
                return [
                    {
                        "id": row[0],
                        "bateria_pct": row[1],
                        "status_conexao": row[2],
                        "armazenamento_usado_gb": row[3]
                    } for row in rows
                ]
        except Exception as e:
            print(f"Erro ao recuperar logs do cache: {e}")
            return []

    def remove_log(self, log_id):
        """Apaga o log do cache local após confirmação de recebimento pelo servidor."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM telemetry_cache WHERE id = ?", (log_id,))
                conn.commit()
        except Exception as e:
            print(f"Erro ao remover log do cache: {e}")

    def clear(self):
        """Limpa todo o cache."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM telemetry_cache")
                conn.commit()
        except Exception as e:
            print(f"Erro ao limpar cache: {e}")
