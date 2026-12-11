import re
import unicodedata
from faker import Faker
from werkzeug.security import generate_password_hash

from core.banco import BancoDados
from model.dao import AlarmeDAO, DispositivoDAO, UsuarioDAO
from model.modelos import Alarme, Dispositivo, Usuario

SEED = 42
N_OPERADORES = 10

PREFIXOS_IGNORADOS = {"sr", "sra", "srta", "dr", "dra", "prof", "profa"}
CONECTORES_IGNORADOS = {"da", "de", "do", "das", "dos", "e"}

DISPOSITIVOS_BASE = [
    (1, "Camara Fria 01"),
    (2, "Camara Fria 02"),
    (3, "Refrigerador Principal"),
    (4, "Refrigerador 01"),
    (5, "Refrigerador 02"),
]

ALARMES_BASE = [
    ("Alarme de temperatura", "Critical"),
    ("Alarme de umidade", "Critical"),
    ("Alarme de energia", "Critical"),
    ("Alarme de porta", "Warning"),
]


def _normalizar_texto(texto: str) -> str:
    sem_acentos = "".join(
        c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c)
    )
    return re.sub(r"[^a-z\s]", "", sem_acentos.lower())


def _gerar_email_por_nome(nome: str, emails_usados: set[str]) -> str:
    partes = [
        p for p in _normalizar_texto(nome).split() if p not in PREFIXOS_IGNORADOS
    ]
    partes_uteis = [p for p in partes if p not in CONECTORES_IGNORADOS] or partes

    if len(partes_uteis) >= 2:
        base = f"{partes_uteis[0]}.{partes_uteis[-1]}"
    elif len(partes_uteis) == 1:
        base = partes_uteis[0]
    else:
        base = "operador"

    candidato = f"{base}@HU.com.br"
    contador = 2
    while candidato.lower() in emails_usados:
        candidato = f"{base}{contador}@HU.com.br"
        contador += 1

    emails_usados.add(candidato.lower())
    return candidato


def gerar_dados():
    fake = Faker("pt_BR")
    fake.seed_instance(SEED)

    usuarios = [
        Usuario(
            email="admin@HU.com.br",
            nome="Administrador HU",
            pode_receber=False,
            senha_hash=generate_password_hash("1234"),
            perfil="admin",
        )
    ]

    emails_usados = {"admin@hu.com.br"}
    for _ in range(N_OPERADORES):
        nome = fake.name()
        email = _gerar_email_por_nome(nome, emails_usados)
        usuarios.append(
            Usuario(
                email=email,
                nome=nome,
                pode_receber=True,
                senha_hash=generate_password_hash(email),
                perfil="operador",
            )
        )

    dispositivos = [
        Dispositivo(id_dispositivo=id_d, nome_dispositivo=nome_d)
        for id_d, nome_d in DISPOSITIVOS_BASE
    ]

    alarmes = [Alarme(tipo=t, severidade=s) for t, s in ALARMES_BASE]

    return usuarios, dispositivos, alarmes


def popular_banco():
    usuario_dao = UsuarioDAO()
    dispositivo_dao = DispositivoDAO()
    alarme_dao = AlarmeDAO()

    usuarios, dispositivos, alarmes = gerar_dados()
    inseridos = {"usuarios": 0, "dispositivos": 0, "alarmes": 0}

    try:
        for u in usuarios:
            if usuario_dao.buscar(u.email) is None:
                usuario_dao.inserir(u)
                inseridos["usuarios"] += 1

        for d in dispositivos:
            if dispositivo_dao.buscar(d.id_dispositivo) is None:
                dispositivo_dao.inserir(d)
                inseridos["dispositivos"] += 1

        for a in alarmes:
            if alarme_dao.buscar(a.tipo) is None:
                alarme_dao.inserir(a)
                inseridos["alarmes"] += 1

        print(f"Cadastros base no PostgreSQL: {inseridos}", flush=True)
    finally:
        BancoDados().fechar()


if __name__ == "__main__":
    popular_banco()