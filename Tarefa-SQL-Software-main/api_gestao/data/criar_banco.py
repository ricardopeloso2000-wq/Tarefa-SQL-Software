from core.banco import BancoDados
from core.definitions import DB_HOST, DB_NAME, DB_PORT


def criar_tabelas():
    banco = BancoDados()
    conn = banco.conexao
    try:
        with conn.cursor() as cur:
            cur.execute("""
CREATE TABLE IF NOT EXISTS Usuario (
    email TEXT PRIMARY KEY,
    nome TEXT NOT NULL,
    pode_receber BOOLEAN NOT NULL,
    senha_hash TEXT NOT NULL,
    perfil TEXT NOT NULL DEFAULT 'operador'
);

CREATE TABLE IF NOT EXISTS Dispositivo (
    id_dispositivo INTEGER PRIMARY KEY,
    nome_dispositivo TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS status_dispositivos (
    id_status SERIAL PRIMARY KEY,
    temperatura REAL NOT NULL,
    umidade REAL NOT NULL,
    status_porta BOOLEAN NOT NULL,
    status_energia BOOLEAN NOT NULL,
    tempo TEXT NOT NULL,
    id_dispositivo INTEGER NOT NULL REFERENCES Dispositivo(id_dispositivo)
);

CREATE TABLE IF NOT EXISTS Alarme (
    tipo TEXT PRIMARY KEY,
    severidade TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS Ocorrencia_alarme (
    id_ocorrencia SERIAL PRIMARY KEY,
    tipo TEXT NOT NULL REFERENCES Alarme(tipo),
    id_dispositivo INTEGER NOT NULL REFERENCES Dispositivo(id_dispositivo),
    comeco TEXT NOT NULL,
    fim TEXT NOT NULL,
    duracao TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS Notificacao_alarme (
    id_ocorrencia INTEGER NOT NULL REFERENCES Ocorrencia_alarme(id_ocorrencia),
    email TEXT NOT NULL REFERENCES Usuario(email),
    enviou BOOLEAN NOT NULL,
    PRIMARY KEY (id_ocorrencia, email)
);
""")
        conn.commit()
        print(f"Tabelas criadas no PostgreSQL ({DB_HOST}:{DB_PORT}/{DB_NAME})", flush=True)
    finally:
        banco.fechar()


if __name__ == "__main__":
    criar_tabelas()