from core.banco import BancoSQLite
from core.definitions import ARQUIVO_SQLITE


def criar_tabelas_sqlite():
    banco = BancoSQLite()
    conn = banco.conexao
    try:
        conn.executescript("""
CREATE TABLE IF NOT EXISTS status_dispositivos (
    id_status INTEGER PRIMARY KEY AUTOINCREMENT,
    temperatura REAL NOT NULL,
    umidade REAL NOT NULL,
    status_porta BOOLEAN NOT NULL,
    status_energia BOOLEAN NOT NULL,
    tempo TEXT NOT NULL,
    id_dispositivo INTEGER NOT NULL
);
""")
        conn.commit()
        print(f"[CONTROLADOR] Tabela SQLite criada em: {ARQUIVO_SQLITE}", flush=True)
    finally:
        banco.fechar()


if __name__ == "__main__":
    criar_tabelas_sqlite()