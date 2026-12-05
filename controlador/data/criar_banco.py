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

CREATE TABLE IF NOT EXISTS Ocorrencia_alarme (
    id_ocorrencia INTEGER PRIMARY KEY AUTOINCREMENT,
    tipo TEXT NOT NULL,
    id_dispositivo INTEGER NOT NULL,
    comeco TEXT NOT NULL,
    fim TEXT NOT NULL,
    duracao TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS Notificacao_alarme (
    id_ocorrencia INTEGER NOT NULL,
    email TEXT NOT NULL,
    enviou BOOLEAN NOT NULL,
    PRIMARY KEY (id_ocorrencia, email)
);
""")
        conn.commit()
        print(f"[CONTROLADOR] Tabelas SQLite criadas em: {ARQUIVO_SQLITE}", flush=True)
    finally:
        banco.fechar()


if __name__ == "__main__":
    criar_tabelas_sqlite()