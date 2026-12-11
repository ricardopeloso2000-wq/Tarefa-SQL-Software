import http.client
import json
import urllib.request

import psycopg
from flask import Blueprint, request, url_for
from psycopg import IntegrityError
from werkzeug.security import generate_password_hash

from autenticacao import auth
from core.definitions import API_NOTIFICACAO_URL, INTERNAL_API_KEY
from model.dao import (
    AlarmeDAO,
    DispositivoDAO,
    NotificacaoAlarmeDAO,
    OcorrenciaAlarmeDAO,
    StatusDispositivoDAO,
    UsuarioDAO,
)
from model.modelos import (
    Dispositivo,
    OcorrenciaAlarme,
    StatusDispositivo,
    Usuario,
)

api = Blueprint("api", __name__)


def _validar_dispositivo(dados, id_dispositivo_url=None):
    if not isinstance(dados, dict):
        return None, "Corpo deve ser um objeto JSON"

    if id_dispositivo_url is None:
        if "id_dispositivo" not in dados or "nome_dispositivo" not in dados:
            return None, "Faltam id_dispositivo ou nome_dispositivo"
        if type(dados.get("id_dispositivo")) is not int or dados["id_dispositivo"] <= 0:
            return None, "id_dispositivo deve ser inteiro positivo"
        id_dispositivo = dados["id_dispositivo"]
    else:
        if "nome_dispositivo" not in dados:
            return None, "Falta nome_dispositivo"
        if "id_dispositivo" in dados:
            if type(dados["id_dispositivo"]) is not int or dados["id_dispositivo"] != id_dispositivo_url:
                return None, "id_dispositivo no JSON difere da URL"
        id_dispositivo = id_dispositivo_url

    if not isinstance(dados["nome_dispositivo"], str) or not dados["nome_dispositivo"].strip():
        return None, "nome_dispositivo deve ser texto não vazio"

    return (
        Dispositivo(
            id_dispositivo=id_dispositivo,
            nome_dispositivo=dados["nome_dispositivo"].strip(),
        ),
        None,
    )


def _validar_usuario(dados, email_url=None, senha_hash_atual=None):
    if not isinstance(dados, dict):
        return None, "Corpo deve ser um objeto JSON"

    if email_url is None:
        campos = ("email", "nome", "pode_receber", "perfil")
        if any(c not in dados for c in campos):
            return None, "Faltam campos obrigatórios (email, nome, pode_receber, perfil)"
        if not isinstance(dados["email"], str) or not dados["email"].strip():
            return None, "email deve ser texto não vazio"
        email = dados["email"].strip()
    else:
        campos = ("nome", "pode_receber", "perfil")
        if any(c not in dados for c in campos):
            return None, "Faltam campos obrigatórios (nome, pode_receber, perfil)"
        if "email" in dados:
            if not isinstance(dados["email"], str) or dados["email"].strip() != email_url:
                return None, "email no JSON difere da URL"
        email = email_url

    if not isinstance(dados.get("pode_receber"), bool):
        return None, "pode_receber deve ser booleano (true/false)"

    if any(
        not isinstance(dados[c], str) or not dados[c].strip()
        for c in ("nome", "perfil")
    ):
        return None, "nome e perfil devem ser textos não vazios"

    perfil = dados["perfil"].strip()
    if perfil not in ("admin", "operador"):
        return None, "perfil deve ser 'admin' ou 'operador'"

    if "senha" in dados:
        if not isinstance(dados["senha"], str) or not dados["senha"].strip():
            return None, "senha deve ser texto não vazio"
        senha_hash = generate_password_hash(dados["senha"])
    elif "senha_hash" in dados:
        if not isinstance(dados["senha_hash"], str) or not dados["senha_hash"].strip():
            return None, "senha_hash deve ser texto não vazio"
        senha_hash = dados["senha_hash"]
    elif senha_hash_atual is not None:
        senha_hash = senha_hash_atual
    else:
        return None, "Informe 'senha' ou 'senha_hash' não vazio"

    return (
        Usuario(
            email=email,
            nome=dados["nome"].strip(),
            pode_receber=dados["pode_receber"],
            senha_hash=senha_hash,
            perfil=perfil,
        ),
        None,
    )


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


def _avaliar_regras_alarme(status_obj: StatusDispositivo) -> list[tuple[str, str]]:
    alarmes = []
    if status_obj.temperatura < 2.0 or status_obj.temperatura > 8.0:
        alarmes.append(("Alarme de temperatura", "Critical"))
    if status_obj.umidade < 50.0 or status_obj.umidade > 75.0:
        alarmes.append(("Alarme de umidade", "Critical"))
    if status_obj.status_energia is False:
        alarmes.append(("Alarme de energia", "Critical"))
    if status_obj.status_porta is True:
        alarmes.append(("Alarme de porta", "Warning"))
    return alarmes


def _disparar_notificacao(ocorrencia: OcorrenciaAlarme, severidade: str) -> bool:
    """Aciona a API de notificacao. Retorna True se ela respondeu com sucesso.
    Em qualquer falha de comunicacao, registra enviou=FALSE para os
    destinatarios autorizados, para que o admin veja que o e-mail nao saiu."""
    url = f"{API_NOTIFICACAO_URL.rstrip('/')}/notificar"
    payload = json.dumps(
        {
            "id_ocorrencia": ocorrencia.id_ocorrencia,
            "tipo": ocorrencia.tipo,
            "severidade": severidade,
            "id_dispositivo": ocorrencia.id_dispositivo,
            "comeco": ocorrencia.comeco,
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=payload,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "X-Internal-API-Key": INTERNAL_API_KEY,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            resp.read()
        return True
    except (OSError, http.client.HTTPException, ValueError) as exc:
        # OSError cobre URLError, HTTPError, TimeoutError e ConnectionError.
        print(
            f"[API_GESTAO] Falha ao notificar ocorrencia {ocorrencia.id_ocorrencia}: {exc!r}",
            flush=True,
        )

    try:
        registrados = NotificacaoAlarmeDAO().registrar_falhas(ocorrencia.id_ocorrencia)
        print(
            f"[API_GESTAO] Ocorrencia {ocorrencia.id_ocorrencia}: "
            f"{registrados} notificacao(oes) registrada(s) como NAO enviada(s)",
            flush=True,
        )
    except psycopg.Error as exc:
        print(
            f"[API_GESTAO] Nao foi possivel registrar falhas da ocorrencia "
            f"{ocorrencia.id_ocorrencia}: {exc!r}",
            flush=True,
        )
    return False


@api.get("/")
def inicio():
    return {
        "mensagem": "API de monitoramento - HU",
        "recursos": [
            "/usuarios",
            "/dispositivos",
            "/status",
            "/alarmes",
            "/ocorrencias",
            "/notificacoes",
        ],
    }, 200


@api.get("/dispositivos/<int:id_dispositivo>/status")
@auth.login_required
def listar_status_dispositivo(id_dispositivo):
    if DispositivoDAO().buscar(id_dispositivo) is None:
        return {"erro": "Dispositivo não encontrado"}, 404

    data_inicio = request.args.get("data_inicio")
    data_fim = request.args.get("data_fim")

    if not data_inicio or not data_fim:
        return {"erro": "Informe data_inicio e data_fim na URL"}, 400

    status = StatusDispositivoDAO().listar_por_periodo(
        id_dispositivo, data_inicio, data_fim
    )
    return [s.to_dict() for s in status], 200


@api.get("/dispositivos/<int:id_dispositivo>")
@auth.login_required
def buscar_dispositivo(id_dispositivo: int):
    dispositivo = DispositivoDAO().buscar(id_dispositivo)
    if dispositivo is None:
        return {"erro": "Dispositivo não encontrado"}, 404

    return dispositivo.to_dict(), 200


@api.get("/dispositivos")
@auth.login_required
def listar_dispositivos():
    data_inicio = request.args.get("data_inicio")
    data_fim = request.args.get("data_fim")

    temp_min = request.args.get("temperatura_min", type=float)
    temp_max = request.args.get("temperatura_max", type=float)
    if temp_min is not None or temp_max is not None:
        dispositivos = StatusDispositivoDAO().listar_dispositivos_fora_temperatura(
            temp_min, temp_max, data_inicio, data_fim
        )
        return [d.to_dict() for d in dispositivos], 200

    umid_min = request.args.get("umidade_min", type=float)
    umid_max = request.args.get("umidade_max", type=float)
    if umid_min is not None or umid_max is not None:
        dispositivos = StatusDispositivoDAO().listar_dispositivos_fora_umidade(
            umid_min, umid_max, data_inicio, data_fim
        )
        return [d.to_dict() for d in dispositivos], 200

    severidade = request.args.get("severidade_alarme")
    if severidade is not None:
        resultados = DispositivoDAO().listar_por_severidade_alarme(severidade)
        return resultados, 200

    return [d.to_dict() for d in DispositivoDAO().listar()], 200


@api.get("/alarmes")
@auth.login_required
def listar_alarmes():
    alarmes = AlarmeDAO().listar()
    return [a.to_dict() for a in alarmes], 200


@api.get("/ocorrencias")
@auth.login_required
def listar_ocorrencias():
    data_inicio = request.args.get("data_inicio")
    data_fim = request.args.get("data_fim")
    severidade = request.args.get("severidade")
    id_dispositivo = request.args.get("id_dispositivo", type=int)

    ocorrencias = OcorrenciaAlarmeDAO().listar_por_periodo(
        data_inicio=data_inicio,
        data_fim=data_fim,
        severidade=severidade,
        id_dispositivo=id_dispositivo,
    )
    return [o.to_dict() for o in ocorrencias], 200


@api.get("/ocorrencias/<int:id_ocorrencia>")
@auth.login_required
def buscar_ocorrencia(id_ocorrencia: int):
    ocorrencia = OcorrenciaAlarmeDAO().buscar(id_ocorrencia)
    if ocorrencia is None:
        return {"erro": "Ocorrência não encontrada"}, 404
    return ocorrencia.to_dict(), 200


@api.get("/dispositivos/<int:id_dispositivo>/alarmes")
@auth.login_required
def buscar_alarmes_dispositivo(id_dispositivo: int):
    if DispositivoDAO().buscar(id_dispositivo) is None:
        return {"erro": "Dispositivo não encontrado"}, 404

    ocorrencias = OcorrenciaAlarmeDAO().listar_por_periodo(id_dispositivo=id_dispositivo)
    return [o.to_dict() for o in ocorrencias], 200


@api.get("/usuarios")
@auth.login_required(role="admin")
def listar_usuarios():
    pode_receber = _parse_bool(request.args.get("pode_receber"))
    recebeu_alarme = _parse_bool(request.args.get("recebeu_alarme"))

    if pode_receber is True and recebeu_alarme is False:
        return UsuarioDAO().listar_nao_notificados(), 200

    usuarios = UsuarioDAO().listar(pode_receber=pode_receber)
    return [u.to_dict() for u in usuarios], 200


@api.get("/status")
@auth.login_required
def contar_status():
    status_porta = _parse_bool(request.args.get("status_porta"))
    data_inicio = request.args.get("data_inicio")
    data_fim = request.args.get("data_fim")

    quantidade = StatusDispositivoDAO().contar_por_porta(
        status_porta=status_porta, data_inicio=data_inicio, data_fim=data_fim
    )
    return {"total": quantidade}, 200


@api.get("/notificacoes")
@auth.login_required
def listar_notificacoes():
    usuario = auth.current_user()
    id_ocorrencia = request.args.get("id_ocorrencia", type=int)
    email = request.args.get("email") if usuario.perfil == "admin" else usuario.email

    notificacoes = NotificacaoAlarmeDAO().listar(
        id_ocorrencia=id_ocorrencia, email=email
    )
    return [n.to_dict() for n in notificacoes], 200


# --- Rota de Ingestão do Controlador (X-API-Key validada no before_request) ---

@api.post("/status")
def receber_status():
    dados = request.get_json(silent=True)
    if not isinstance(dados, dict):
        return {"erro": "Corpo deve ser um objeto JSON"}, 400

    obrigatorios = (
        "temperatura",
        "umidade",
        "status_porta",
        "status_energia",
        "tempo",
        "id_dispositivo",
    )
    if any(c not in dados for c in obrigatorios):
        return {"erro": "Campos obrigatórios ausentes em status"}, 400

    if isinstance(dados["temperatura"], bool) or isinstance(dados["umidade"], bool):
        return {"erro": "temperatura e umidade devem ser numéricos"}, 400

    try:
        temperatura = float(dados["temperatura"])
        umidade = float(dados["umidade"])
    except (TypeError, ValueError):
        return {"erro": "temperatura e umidade devem ser numéricos"}, 400

    id_dispositivo, erro = _parse_int_positivo(dados["id_dispositivo"], "id_dispositivo")
    if erro:
        return {"erro": erro}, 400

    if not isinstance(dados["status_porta"], bool) or not isinstance(dados["status_energia"], bool):
        return {"erro": "status_porta e status_energia devem ser booleanos"}, 400

    if not isinstance(dados["tempo"], str) or not dados["tempo"].strip():
        return {"erro": "tempo deve ser texto não vazio"}, 400

    tempo = dados["tempo"].strip()
    status_dao = StatusDispositivoDAO()
    existente = status_dao.buscar_existente(id_dispositivo, tempo)
    if existente is not None:
        return existente.to_dict(), 200

    status_obj = StatusDispositivo(
        temperatura=temperatura,
        umidade=umidade,
        status_porta=dados["status_porta"],
        status_energia=dados["status_energia"],
        tempo=tempo,
        id_dispositivo=id_dispositivo,
    )
    try:
        status_dao.inserir(status_obj)
    except IntegrityError:
        return {"erro": "Dispositivo inválido ou conflito ao inserir status"}, 409

    ocorrencia_dao = OcorrenciaAlarmeDAO()
    alarme_dao = AlarmeDAO()
    alarmes_gerados = []

    for tipo_alarme, severidade_regra in _avaliar_regras_alarme(status_obj):
        alarme_db = alarme_dao.buscar(tipo_alarme)
        severidade = alarme_db.severidade if alarme_db else severidade_regra

        ocorrencia = OcorrenciaAlarme(
            tipo=tipo_alarme,
            id_dispositivo=status_obj.id_dispositivo,
            comeco=status_obj.tempo,
            fim=status_obj.tempo,
            duracao="00:00:00",
        )
        ocorrencia_dao.inserir(ocorrencia)
        alarme_info = {**ocorrencia.to_dict(), "severidade": severidade}
        if severidade == "Critical":
            alarme_info["notificacao_disparada"] = _disparar_notificacao(
                ocorrencia, severidade
            )
        alarmes_gerados.append(alarme_info)

    resposta = status_obj.to_dict()
    resposta["alarmes_gerados"] = alarmes_gerados
    return resposta, 201


# --- Rotas Administrativas e de Atualização (HTTPBasicAuth) ---

@api.post("/usuarios")
@auth.login_required(role="admin")
def criar_usuario():
    usuario, erro = _validar_usuario(request.get_json(silent=True))
    if erro:
        return {"erro": erro}, 400

    try:
        UsuarioDAO().inserir(usuario)
    except IntegrityError:
        return {"erro": "Usuário já cadastrado"}, 409

    return usuario.to_dict(), 201


@api.put("/usuarios/<string:email>")
@auth.login_required
def atualizar_usuario(email):
    usuario_logado = auth.current_user()
    dados = request.get_json(silent=True)

    if usuario_logado.perfil != "admin":
        if email != usuario_logado.email:
            return {"erro": "Operador só pode atualizar o próprio cadastro"}, 403
        if not isinstance(dados, dict):
            return {"erro": "Corpo deve ser um objeto JSON"}, 400
        if "pode_receber" in dados or "perfil" in dados:
            return {"erro": "Operador não pode alterar pode_receber ou perfil"}, 403

    dao = UsuarioDAO()
    existente = dao.buscar(email)
    if existente is None:
        return {"erro": "Usuário não encontrado"}, 404

    if usuario_logado.perfil != "admin":
        dados_validacao = {
            **dados,
            "pode_receber": existente.pode_receber,
            "perfil": existente.perfil,
        }
    else:
        dados_validacao = dados

    usuario_atualizado, erro = _validar_usuario(
        dados_validacao,
        email_url=email,
        senha_hash_atual=existente.senha_hash,
    )
    if erro:
        return {"erro": erro}, 400

    dao.atualizar(usuario_atualizado)
    return usuario_atualizado.to_dict(), 200


@api.post("/dispositivos")
@auth.login_required(role="admin")
def criar_dispositivo():
    dispositivo, erro = _validar_dispositivo(request.get_json(silent=True))
    if erro:
        return {"erro": erro}, 400

    try:
        DispositivoDAO().inserir(dispositivo)
    except IntegrityError:
        return {"erro": "Dispositivo já cadastrado"}, 409

    return (
        dispositivo.to_dict(),
        201,
        {"Location": url_for("api.buscar_dispositivo", id_dispositivo=dispositivo.id_dispositivo)},
    )


@api.put("/dispositivos/<int:id_dispositivo>")
@auth.login_required(role="admin")
def atualizar_dispositivo(id_dispositivo):
    dispositivo, erro = _validar_dispositivo(
        request.get_json(silent=True), id_dispositivo_url=id_dispositivo
    )
    if erro:
        return {"erro": erro}, 400

    atualizados = DispositivoDAO().atualizar(dispositivo)
    if atualizados == 0:
        return {"erro": "Dispositivo não encontrado"}, 404

    return dispositivo.to_dict(), 200


@api.delete("/usuarios/<string:email>")
@auth.login_required(role="admin")
def excluir_usuario(email):
    try:
        removidos = UsuarioDAO().excluir(email)
    except IntegrityError:
        return {"erro": "Usuário possui notificações vinculadas e não pode ser removido"}, 409

    if removidos == 0:
        return {"erro": "Usuário não encontrado"}, 404

    return "", 204


@api.delete("/dispositivos/<int:id_dispositivo>")
@auth.login_required(role="admin")
def excluir_dispositivo(id_dispositivo):
    try:
        removidos = DispositivoDAO().excluir(id_dispositivo)
    except IntegrityError:
        return {"erro": "Dispositivo possui histórico ou alarmes vinculados"}, 409

    if removidos == 0:
        return {"erro": "Dispositivo não encontrado"}, 404

    return "", 204