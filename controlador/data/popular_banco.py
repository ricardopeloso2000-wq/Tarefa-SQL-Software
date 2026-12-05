import random
from datetime import datetime, timedelta
from faker import Faker

from core.banco import BancoSQLite

SEED = 42
N_OPERADORES = 10
N_LEITURAS = 100
N_OCORRENCIAS = 10

DISPOSITIVOS_BASE = [
    (1, "Camara Fria 01"),
    (2, "Camara Fria 02"),
    (3, "Refrigerador Principal"),
    (4, "Refrigerador 01"),
    (5, "Refrigerador 02"),
]

ALARMES_BASE = [
    ("TEMP_ALTA", "Critical"),
    ("TEMP_BAIXA", "High"),
    ("PORTA_ABERTA", "Medium"),
    ("FALHA_ENERGIA", "Critical"),
]


def gerar_dados_simulados():
    fake = Faker("pt_BR")
    fake.seed_instance(SEED)
    rng = random.Random(SEED)

    # Mantém a mesma semente do servidor para gerar os mesmos e-mails de operadores
    destinatarios = []
    for i in range(1, N_OPERADORES + 1):
        _ = fake.name()
        destinatarios.append(f"operador{i:02d}@HU.com.br")

    inicio_base = datetime(2026, 11, 20, 8, 0, 0)
    status_lista = []
    for idx in range(N_LEITURAS):
        instante = inicio_base + timedelta(minutes=5 * idx)
        id_disp, _ = rng.choice(DISPOSITIVOS_BASE)
        status_lista.append(
            {
                "temperatura": round(rng.uniform(1.5, 9.5), 2),
                "umidade": round(rng.uniform(45.0, 80.0), 1),
                "status_porta": rng.random() < 0.12,
                "status_energia": rng.random() > 0.05,
                "tempo": instante.strftime("%Y-%m-%d %H:%M:%S"),
                "id_dispositivo": id_disp,
            }
        )

    ocorrencias_com_envios = []
    for idx in range(N_OCORRENCIAS):
        comeco_dt = inicio_base + timedelta(minutes=30 * idx)
        duracao_min = rng.randint(3, 25)
        fim_dt = comeco_dt + timedelta(minutes=duracao_min)
        tipo_alarme, _ = rng.choice(ALARMES_BASE)
        id_disp, _ = rng.choice(DISPOSITIVOS_BASE)

        ocorrencia = {
            "tipo": tipo_alarme,
            "id_dispositivo": id_disp,
            "comeco": comeco_dt.strftime("%Y-%m-%d %H:%M:%S"),
            "fim": fim_dt.strftime("%Y-%m-%d %H:%M:%S"),
            "duracao": f"00:{duracao_min:02d}:00",
        }

        selecionados = rng.sample(destinatarios, k=rng.randint(2, 4))
        envios = [(email, rng.random() > 0.25) for email in selecionados]
        ocorrencias_com_envios.append((ocorrencia, envios))

    return status_lista, ocorrencias_com_envios


def popular_banco_sqlite():
    banco = BancoSQLite()
    conn = banco.conexao
    try:
        total = conn.execute("SELECT COUNT(*) FROM status_dispositivos").fetchone()[0]
        if total > 0:
            return

        status_lista, ocorrencias_com_envios = gerar_dados_simulados()

        for st in status_lista:
            conn.execute(
                """
                INSERT INTO status_dispositivos
                (temperatura, umidade, status_porta, status_energia, tempo, id_dispositivo)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    st["temperatura"],
                    st["umidade"],
                    int(st["status_porta"]),
                    int(st["status_energia"]),
                    st["tempo"],
                    st["id_dispositivo"],
                ),
            )

        for oc, envios in ocorrencias_com_envios:
            cur = conn.execute(
                """
                INSERT INTO Ocorrencia_alarme (tipo, id_dispositivo, comeco, fim, duracao)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    oc["tipo"],
                    oc["id_dispositivo"],
                    oc["comeco"],
                    oc["fim"],
                    oc["duracao"],
                ),
            )
            id_oc_sqlite = cur.lastrowid
            for email, enviou in envios:
                conn.execute(
                    """
                    INSERT INTO Notificacao_alarme (id_ocorrencia, email, enviou)
                    VALUES (?, ?, ?)
                    """,
                    (id_oc_sqlite, email, int(enviou)),
                )

        conn.commit()
        print("[CONTROLADOR] Banco SQLite populado com dados simulados.", flush=True)
    finally:
        banco.fechar()


if __name__ == "__main__":
    popular_banco_sqlite()