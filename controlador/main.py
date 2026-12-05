import json
import subprocess
import time

from core.banco import BancoSQLite
from core.definitions import API_GESTAO_URL, API_KEY
from data.criar_banco import criar_tabelas_sqlite
from data.popular_banco import popular_banco_sqlite


def executar_comando_httpie(rota: str, campos_httpie: list[str]) -> dict:
    url = f"{API_GESTAO_URL.rstrip('/')}{rota}"
    comando = [
        "http",
        "--check-status",
        "--ignore-stdin",
        "--print=b",
        "POST",
        url,
        f"X-API-Key:{API_KEY}",
        *campos_httpie,
    ]
    resultado = subprocess.run(comando, capture_output=True, text=True, check=True)
    return json.loads(resultado.stdout) if resultado.stdout.strip() else {}


def aguardar_api():
    url = f"{API_GESTAO_URL.rstrip('/')}/"
    for _ in range(30):
        res = subprocess.run(
            ["http", "--check-status", "--ignore-stdin", "GET", url, f"X-API-Key:{API_KEY}"],
            capture_output=True,
            text=True,
        )
        if res.returncode == 0:
            return
        time.sleep(1)
    raise RuntimeError(f"API nao respondeu em {url}")


def enviar_comandos_httpie():
    aguardar_api()
    banco = BancoSQLite()
    conn = banco.conexao
    try:
        leituras = conn.execute("SELECT * FROM status_dispositivos ORDER BY id_status").fetchall()
        for row in leituras:
            executar_comando_httpie(
                "/status",
                [
                    f"temperatura:={row['temperatura']}",
                    f"umidade:={row['umidade']}",
                    f"status_porta:={'true' if row['status_porta'] else 'false'}",
                    f"status_energia:={'true' if row['status_energia'] else 'false'}",
                    f"tempo={row['tempo']}",
                    f"id_dispositivo:={row['id_dispositivo']}",
                ],
            )
        print(f"[CONTROLADOR] {len(leituras)} leituras enviadas via HTTPie.", flush=True)

        mapa_ocorrencias = {}
        ocorrencias = conn.execute("SELECT * FROM Ocorrencia_alarme ORDER BY id_ocorrencia").fetchall()
        for row in ocorrencias:
            resp = executar_comando_httpie(
                "/ocorrencias",
                [
                    f"tipo={row['tipo']}",
                    f"id_dispositivo:={row['id_dispositivo']}",
                    f"comeco={row['comeco']}",
                    f"fim={row['fim']}",
                    f"duracao={row['duracao']}",
                ],
            )
            mapa_ocorrencias[row["id_ocorrencia"]] = resp["id_ocorrencia"]
        print(f"[CONTROLADOR] {len(ocorrencias)} ocorrencias enviadas via HTTPie.", flush=True)

        notificacoes = conn.execute(
            "SELECT * FROM Notificacao_alarme ORDER BY id_ocorrencia, email"
        ).fetchall()
        enviadas_notif = 0
        for row in notificacoes:
            id_oc_postgres = mapa_ocorrencias.get(row["id_ocorrencia"])
            if id_oc_postgres is None:
                continue
            executar_comando_httpie(
                "/notificacoes",
                [
                    f"id_ocorrencia:={id_oc_postgres}",
                    f"email={row['email']}",
                    f"enviou:={'true' if row['enviou'] else 'false'}",
                ],
            )
            enviadas_notif += 1
        print(f"[CONTROLADOR] {enviadas_notif} notificacoes enviadas via HTTPie.", flush=True)
    finally:
        banco.fechar()


if __name__ == "__main__":
    criar_tabelas_sqlite()
    popular_banco_sqlite()
    enviar_comandos_httpie()