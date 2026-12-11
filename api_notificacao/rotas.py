import random

from flask import Blueprint, request
from psycopg import IntegrityError

from autenticacao import auth
from model.dao import NotificacaoAlarmeDAO, UsuarioDAO
from model.modelos import NotificacaoAlarme

notificacao_bp = Blueprint("notificacao", __name__)


def _parse_bool(valor):
    if valor is None:
        return None
    texto = valor.strip().lower()
    if texto in ("true", "1"):
        return True
    if texto in ("false", "0"):
        return False
    return None


def _parse_int_positivo(valor, nome_campo):
    if isinstance(valor, (bool, float)):
        return None, f"{nome_campo} deve ser inteiro positivo"
    try:
        numero = int(valor)
    except (TypeError, ValueError):
        return None, f"{nome_campo} deve ser inteiro positivo"
    if numero <= 0:
        return None, f"{nome_campo} deve ser inteiro positivo"
    return numero, None


@notificacao_bp.get("/")
def inicio():
    return {
        "servico": "API de Disparo e Auditoria de Notificacoes - HU",
        "autenticacao": "Header X-API-Key (rotas de auditoria exigem HTTP Basic admin; /notificar exige X-Internal-API-Key)",
        "rotas": [
            "GET /notificacoes",
            "GET /notificacoes/verificacao",
            "POST /notificar",
        ],
    }, 200


@notificacao_bp.post("/notificar")
def disparar_notificacoes():
    dados = request.get_json(silent=True)
    if not isinstance(dados, dict):
        return {"erro": "Corpo deve ser um objeto JSON"}, 400

    obrigatorios = ("id_ocorrencia", "tipo", "severidade", "id_dispositivo", "comeco")
    if any(c not in dados for c in obrigatorios):
        return {"erro": "Campos obrigatórios ausentes para notificação"}, 400

    id_ocorrencia, erro = _parse_int_positivo(dados["id_ocorrencia"], "id_ocorrencia")
    if erro:
        return {"erro": erro}, 400

    id_dispositivo, erro = _parse_int_positivo(dados["id_dispositivo"], "id_dispositivo")
    if erro:
        return {"erro": erro}, 400

    if any(
        not isinstance(dados[c], str) or not dados[c].strip()
        for c in ("tipo", "severidade", "comeco")
    ):
        return {"erro": "tipo, severidade e comeco devem ser textos não vazios"}, 400

    tipo = dados["tipo"].strip()
    severidade = dados["severidade"].strip()
    comeco = dados["comeco"].strip()

    if severidade != "Critical":
        return {"erro": "Apenas ocorrências de severidade Critical geram notificação"}, 400

    destinatarios = [
        u
        for u in UsuarioDAO().listar(pode_receber=True)
        if u.perfil != "admin"
    ]

    notif_dao = NotificacaoAlarmeDAO()
    resultados = []
    enviados = 0
    falhas = 0

    for usuario in destinatarios:
        existente = notif_dao.buscar(id_ocorrencia, usuario.email)
        if existente is not None:
            resultados.append(existente.to_dict())
            if existente.enviou:
                enviados += 1
            else:
                falhas += 1
            continue

        # Simulação de envio de e-mail pessoal (~80% de sucesso, ~20% de falha para auditoria)
        enviou = random.random() > 0.20
        notificacao = NotificacaoAlarme(
            id_ocorrencia=id_ocorrencia,
            email=usuario.email,
            enviou=enviou,
        )

        try:
            notif_dao.inserir(notificacao)
        except IntegrityError:
            return {"erro": "Ocorrência ou usuário inexistente para notificação"}, 409

        status_log = "ENVIADO" if enviou else "FALHA"
        print(
            f"[API_NOTIFICACAO] [{status_log}] Para: {usuario.nome} <{usuario.email}> | "
            f"Ocorrencia #{id_ocorrencia} | {tipo} ({severidade}) | "
            f"Dispositivo {id_dispositivo} em {comeco}",
            flush=True,
        )

        resultados.append(notificacao.to_dict())
        if enviou:
            enviados += 1
        else:
            falhas += 1

    return {
        "id_ocorrencia": id_ocorrencia,
        "tipo": tipo,
        "severidade": severidade,
        "id_dispositivo": id_dispositivo,
        "total_destinatarios": len(destinatarios),
        "enviados": enviados,
        "falhas": falhas,
        "notificacoes": resultados,
    }, 201


@notificacao_bp.get("/notificacoes")
@auth.login_required(role="admin")
def consultar_notificacoes():
    id_ocorrencia = request.args.get("id_ocorrencia", type=int)
    email = request.args.get("email")
    enviou = _parse_bool(request.args.get("enviou"))

    notificacoes = NotificacaoAlarmeDAO().listar(
        id_ocorrencia=id_ocorrencia,
        email=email,
        enviou=enviou,
    )
    return [n.to_dict() for n in notificacoes], 200


@notificacao_bp.get("/notificacoes/verificacao")
@auth.login_required(role="admin")
def verificar_entregas_email():
    todas = NotificacaoAlarmeDAO().listar_detalhes()
    entregues = [n for n in todas if n["enviou"]]
    falhas = [n for n in todas if not n["enviou"]]

    return {
        "total_notificacoes": len(todas),
        "emails_entregues": len(entregues),
        "emails_nao_entregues": len(falhas),
        "detalhes_entregues": entregues,
        "detalhes_falhas": falhas,
    }, 200