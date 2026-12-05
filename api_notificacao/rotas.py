from flask import Blueprint, request

from model.dao import NotificacaoAlarmeDAO, UsuarioDAO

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


@notificacao_bp.get("/")
def inicio():
    return {
        "servico": "API de Auditoria e Verificacao de Notificacoes - HU",
        "autenticacao": "Header X-API-Key",
        "rotas": [
            "GET /notificacoes",
            "GET /notificacoes/verificacao",
        ],
    }, 200


@notificacao_bp.get("/notificacoes")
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
def verificar_entregas_email():
    todas = NotificacaoAlarmeDAO().listar()
    entregues = [n for n in todas if n.enviou]
    falhas = UsuarioDAO().listar_nao_notificados()

    return {
        "total_notificacoes": len(todas),
        "emails_entregues": len(entregues),
        "emails_nao_entregues": len(falhas),
        "detalhes_falhas": falhas,
    }, 200