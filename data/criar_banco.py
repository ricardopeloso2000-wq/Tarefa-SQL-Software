from core.banco import BancoSQLite
from core.definitions import ARQUIVO_BANCO


def criar_tabelas():
    banco = BancoSQLite()
    conexao = banco.conexao
    try:
        conexao.execute("""
CREATE TABLE IF NOT EXISTS Usuarios (
    email TEXT PRIMARY KEY,
    nome TEXT NOT NULL,
    pode_receber BOOLEAN NOT NULL,
    senha_hash TEXT NOT NULL,   
    perfil TEXT NOT NULL DEFAULT 'operador'
)
""")
        conexao.execute("""
CREATE TABLE IF NOT EXISTS Dispositivos (
    id_dispositivo INTEGER PRIMARY KEY,
    nome_dispositivo TEXT NOT NULL
)
""")
        conexao.execute("""
CREATE TABLE IF NOT EXISTS status_dispositivos (
    id_status INTEGER PRIMARY KEY AUTOINCREMENT,
    temperatura REAL,
    umidade REAL,
    status_porta BOOLEAN,
    status_energia BOOLEAN,
    tempo TIMESTAMP NOT NULL,
    id_dispositivo INTEGER NOT NULL,
    FOREIGN KEY (id_dispositivo) REFERENCES Dispositivos(id_dispositivo)
)
""")
        conexao.execute("""
CREATE TABLE IF NOT EXISTS alarmes (
    tipo TEXT PRIMARY KEY,
    severidade TEXT NOT NULL
)
""")
        conexao.execute("""
CREATE TABLE IF NOT EXISTS Ocorrencia_alarme (
    id_ocorrencia INTEGER PRIMARY KEY AUTOINCREMENT,
    tipo TEXT NOT NULL,
    id_dispositivo INTEGER NOT NULL,
    comeco TIMESTAMP NOT NULL,
    fim TIMESTAMP NOT NULL,
    duracao TIME NOT NULL,
    FOREIGN KEY (tipo) REFERENCES alarmes(tipo),
    FOREIGN KEY (id_dispositivo) REFERENCES Dispositivos(id_dispositivo)
)
""")
        conexao.execute("""
CREATE TABLE IF NOT EXISTS Notificacao_alarme (
    id_ocorrencia INTEGER NOT NULL,
    email TEXT NOT NULL,
    enviou BOOLEAN NOT NULL,
    PRIMARY KEY (id_ocorrencia, email),
    FOREIGN KEY (id_ocorrencia) REFERENCES Ocorrencia_alarme(id_ocorrencia),
    FOREIGN KEY (email) REFERENCES Usuarios(email)
)
""")
        conexao.commit()
    finally:
        banco.fechar()
    print(f"Tabelas criadas em: {ARQUIVO_BANCO}")


if __name__ == "__main__":
    criar_tabelas()