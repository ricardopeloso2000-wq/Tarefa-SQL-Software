from datetime import timedelta
import random

from faker import Faker
from werkzeug.security import generate_password_hash

from core.banco import BancoSQLite
from model.dao import (
    AlarmeDAO,
    DispositivoDAO,
    NotificacaoAlarmeDAO,
    OcorrenciaAlarmeDAO,
    StatusDispositivoDAO,
    UsuarioDAO,
)
from model.modelos import (
    Alarme,
    Dispositivo,
    NotificacaoAlarme,
    OcorrenciaAlarme,
    StatusDispositivo,
    Usuario,
)

SEED = 42
N_USUARIOS = 10
N_LEITURAS = 20
N_OCORRENCIAS = 10

NOME_DISPOSITIVOS = [
    "Camara Fria 01",
    "Camara Fria 02",
    "Refrigerador Principal",
    "Refrigerador 01",
    "Refrigerador 02",
]

ALARMES = [
    ("Alarme de temperatura", "Critical"),
    ("Alarme de umidade", "Critical"),
    ("Alarme de energia", "Critical"),
    ("Alarme de porta", "Warning"),
]


def gerar_dados(n_usuarios=N_USUARIOS, n_leituras=N_LEITURAS, n_ocorrencias=N_OCORRENCIAS):
    fake = Faker("pt_BR")
    fake.seed_instance(SEED)
    rng = random.Random(SEED)

    usuarios = []
    for _ in range(n_usuarios):
        nome = fake.name()
        partes = nome.lower().split()
        email = f"{partes[0]}.{partes[-1]}@HU.com.br"
        pode_receber_sorteio = rng.choices([True, False], weights=[0.7, 0.3])[0]
        usuarios.append(Usuario(
            nome=nome,
            email=email,
            pode_receber=pode_receber_sorteio,
            senha_hash=generate_password_hash(email),
            perfil="operador",
        ))

    dispositivos = [
        Dispositivo(id_dispositivo=i, nome_dispositivo=nome_disp)
        for i, nome_disp in enumerate(NOME_DISPOSITIVOS, start=1)
    ]

    status_dispositivos = []
    for disp in dispositivos:
        tempo_atual = fake.date_time_this_month()
        for _ in range(n_leituras):
            tempo_atual += timedelta(seconds=10)
            status_dispositivos.append(StatusDispositivo(
                temperatura=round(rng.uniform(2.0, 8.0), 2),
                umidade=round(rng.uniform(45.0, 85.0), 2),
                status_porta=rng.choices([True, False], weights=[0.90, 0.10])[0],
                status_energia=rng.choices([True, False], weights=[0.98, 0.02])[0],
                tempo=tempo_atual.strftime("%Y-%m-%d %H:%M:%S"),
                id_dispositivo=disp.id_dispositivo
            ))

    alarmes = [
        Alarme(tipo=tipo, severidade=severidade)
        for tipo, severidade in ALARMES
    ]

    usuarios_elegiveis = [u for u in usuarios if u.pode_receber]
    ocorrencias_com_envios = []

    for _ in range(n_ocorrencias):
        alarme_sorteado = rng.choice(alarmes)
        disp_sorteado = rng.choice(dispositivos)

        comeco = fake.date_time_this_month()
        duracao_minutos = rng.randint(1, 60)
        fim = comeco + timedelta(minutes=duracao_minutos)
        duracao_str = f"{duracao_minutos // 60:02d}:{duracao_minutos % 60:02d}:00"

        ocorrencia = OcorrenciaAlarme(
            tipo=alarme_sorteado.tipo,
            id_dispositivo=disp_sorteado.id_dispositivo,
            comeco=comeco.strftime("%Y-%m-%d %H:%M:%S"),
            fim=fim.strftime("%Y-%m-%d %H:%M:%S"),
            duracao=duracao_str,
        )

        envios = []
        if alarme_sorteado.severidade == "Critical":
            for usuario in usuarios_elegiveis:
                enviou_sucesso = rng.choices([True, False], weights=[0.95, 0.05])[0]
                envios.append((usuario.email, enviou_sucesso))

        ocorrencias_com_envios.append((ocorrencia, envios))

    return usuarios, dispositivos, status_dispositivos, alarmes, ocorrencias_com_envios


def popular_banco():
    banco = BancoSQLite()
    try:
        usuario_dao = UsuarioDAO()
        dispositivo_dao = DispositivoDAO()
        alarme_dao = AlarmeDAO()
        status_dispositivo_dao = StatusDispositivoDAO()
        ocorrencia_dao = OcorrenciaAlarmeDAO()
        notificacao_dao = NotificacaoAlarmeDAO()

        usuarios, dispositivos, status_dispositivos, alarmes, ocorrencias_com_envios = gerar_dados(
            N_USUARIOS, N_LEITURAS, N_OCORRENCIAS
        )
        inseridos = {
            "usuarios": 0,
            "dispositivos": 0,
            "status_dispositivos": 0,
            "alarmes": 0,
            "ocorrencias_alarme": 0,
            "notificacoes_alarme": 0,
        }

        admin_email = "admin@HU.com.br"
        if usuario_dao.buscar(admin_email) is None:
            usuario_dao.inserir(
                Usuario(
                    nome="Administrador HU",
                    email=admin_email,
                    pode_receber=True,
                    senha_hash=generate_password_hash("1234"),
                    perfil="admin",
                )
            )
            inseridos["usuarios"] += 1

        for usuario in usuarios:
            if usuario_dao.buscar(usuario.email) is None:
                usuario_dao.inserir(usuario)
                inseridos["usuarios"] += 1

        for dispositivo in dispositivos:
            if dispositivo_dao.buscar(dispositivo.id_dispositivo) is None:
                dispositivo_dao.inserir(dispositivo)
                inseridos["dispositivos"] += 1

        total_status_atual = banco.conexao.execute(
            "SELECT COUNT(*) FROM status_dispositivos"
        ).fetchone()[0]
        if total_status_atual == 0:
            for status_dispositivo in status_dispositivos:
                status_dispositivo_dao.inserir(status_dispositivo)
                inseridos["status_dispositivos"] += 1

        for alarme in alarmes:
            if alarme_dao.buscar(alarme.tipo) is None:
                alarme_dao.inserir(alarme)
                inseridos["alarmes"] += 1

        for ocorrencia, envios in ocorrencias_com_envios:
            existente = ocorrencia_dao.buscar_existente(
                ocorrencia.tipo,
                ocorrencia.id_dispositivo,
                ocorrencia.comeco,
            )
            if existente is None:
                id_ocorrencia = ocorrencia_dao.inserir(ocorrencia)
                inseridos["ocorrencias_alarme"] += 1

                for email, enviou in envios:
                    if notificacao_dao.buscar(id_ocorrencia, email) is None:
                        notificacao_dao.inserir(
                            NotificacaoAlarme(
                                id_ocorrencia=id_ocorrencia,
                                email=email,
                                enviou=enviou,
                            )
                        )
                        inseridos["notificacoes_alarme"] += 1

        print("Registros adicionados:", inseridos)
        print(
            "Total no banco:",
            {
                tabela: banco.conexao.execute(
                    f"SELECT COUNT(*) FROM {tabela}"
                ).fetchone()[0]
                for tabela in (
                    "Usuarios",
                    "Dispositivos",
                    "alarmes",
                    "status_dispositivos",
                    "Ocorrencia_alarme",
                    "Notificacao_alarme",
                )
            },
        )
    finally:
        banco.fechar()


if __name__ == "__main__":
    popular_banco()