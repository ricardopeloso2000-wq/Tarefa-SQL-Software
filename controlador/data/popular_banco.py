import random
from datetime import datetime, timedelta
from faker import Faker

from core.banco import BancoSQLite

SEED = 42
N_LEITURAS = 100
DISPOSITIVOS_IDS = [1, 2, 3, 4, 5]


def gerar_leituras_simuladas():
    fake = Faker("pt_BR")
    fake.seed_instance(SEED)
    rng = random.Random(SEED)

    inicio_base = datetime(2026, 11, 20, 8, 0, 0)
    status_lista = []

    for idx in range(N_LEITURAS):
        instante = inicio_base + timedelta(minutes=5 * idx)
        status_lista.append(
            {
                "temperatura": round(
                    fake.pyfloat(min_value=1.5, max_value=9.5, right_digits=2), 2
                ),
                "umidade": round(
                    fake.pyfloat(min_value=45.0, max_value=80.0, right_digits=1), 1
                ),
                "status_porta": fake.boolean(chance_of_getting_true=12),
                "status_energia": fake.boolean(chance_of_getting_true=95),
                "tempo": instante.strftime("%Y-%m-%d %H:%M:%S"),
                "id_dispositivo": rng.choice(DISPOSITIVOS_IDS),
            }
        )

    return status_lista


def popular_banco_sqlite():
    banco = BancoSQLite()
    conn = banco.conexao
    try:
        total = conn.execute("SELECT COUNT(*) FROM status_dispositivos").fetchone()[0]
        if total > 0:
            return

        status_lista = gerar_leituras_simuladas()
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

        conn.commit()
        print(
            f"[CONTROLADOR] Banco SQLite populado com {len(status_lista)} leituras simuladas.",
            flush=True,
        )
    finally:
        banco.fechar()


if __name__ == "__main__":
    popular_banco_sqlite()