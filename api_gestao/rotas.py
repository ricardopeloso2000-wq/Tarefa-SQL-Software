from flask import Blueprint, request, url_for
from psycopg import IntegrityError
from werkzeug.security import generate_password_hash

from autenticacao import auth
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
    NotificacaoAlarme,
    OcorrenciaAlarme,
    StatusDispositivo,
    Usuario,
)

api = Blueprint("api", __name__)


def _validar_dispositivo(dados, id_dispositivo_url=None):
    if not isinstance(dados, dict):
        return None, "Corpo deve ser um objeto JSON"

    campos = ["id_dispositivo", "nome_dispositivo"]
    if any(c not in dados for c in campos):
        return None, "Faltam id_dispositivo ou nome_dispositivo"

    if id_dispositivo_url is None:
        if type(dados.get("id_dispositivo")) is not int or dados["id_dispositivo"] <= 0:
            return None, "id_dispositivo deve ser inteiro positivo"
        id_dispositivo = dados["id_dispositivo"]
    else:
        if "id_dispositivo" in dados and dados["id_dispositivo"] != id_dispositivo_url:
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


def _validar_usuario(dados):
    if not isinstance(dados, dict):
        return None, "Corpo deve ser um objeto JSON"

    campos = ("email", "nome", "pode_receber", "perfil")
    if any(c not in dados for c in campos):
        return None, "Faltam campos obrigatórios (email, nome, pode_receber, perfil)"

    if not isinstance(dados.get("pode_receber"), bool):
        return None, "pode_receber deve ser booleano (true/false)"

    if any(
        not isinstance(dados[c], str) or not dados[c].strip()
        for c in ("nome", "email", "perfil")
    ):
        return None, "nome, email e perfil devem ser textos não vazios"

    if dados["perfil"] not in ("admin", "operador"):
        return None, "perfil deve ser 'admin' ou 'operador'"

    if isinstance(dados.get("senha"), str) and dados["senha"].strip():
        senha_hash = generate_password_hash(dados["senha"])
    elif isinstance(dados.get("senha_hash"), str) and dados["senha_hash"].strip():
        senha_hash = dados["senha_hash"]
    else:
        return None, "Informe 'senha' ou 'senha_hash' não vazio"

    return (
        Usuario(
            email=dados["email"].strip(),
            nome=dados["nome"].strip(),
            pode_receber=dados["pode_receber"],
            senha_hash=senha_hash,
            perfil=dados["perfil"].strip(),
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


# --- Rotas de Ingestão do Controlador (X-API-Key validada no before_request) ---

@api.post("/status")
def receber_status():
    dados = request.get_json(silent=True)
    if not isinstance(dados, dict):
        return {"erro": "Corpo deve ser um objeto JSON"}, 400

    obrigatorios = ("temperatura", "umidade", "status_porta", "status_energia", "tempo", "id_dispositivo")
    if any(c not in dados for c in obrigatorios):
        return {"erro": "Campos obrigatórios ausentes em status"}, 400

    try:
        temperatura = float(dados["temperatura"])
        umidade = float(dados["umidade"])
        id_dispositivo = int(dados["id_dispositivo"])
    except (TypeError, ValueError):
        return {"erro": "temperatura, umidade e id_dispositivo devem ser numéricos"}, 400

    if not isinstance(dados["status_porta"], bool) or not isinstance(dados["status_energia"], bool):
        return {"erro": "status_porta e status_energia devem ser booleanos"}, 400

    if not isinstance(dados["tempo"], str) or not dados["tempo"].strip():
        return {"erro": "tempo deve ser texto não vazio"}, 400

    dao = StatusDispositivoDAO()
    existente = dao.buscar_existente(id_dispositivo, dados["tempo"])
    if existente is not None:
        return existente.to_dict(), 200

    status_obj = StatusDispositivo(
        temperatura=temperatura,
        umidade=umidade,
        status_porta=dados["status_porta"],
        status_energia=dados["status_energia"],
        tempo=dados["tempo"],
        id_dispositivo=id_dispositivo,
    )
    try:
        dao.inserir(status_obj)
    except IntegrityError:
        return {"erro": "Dispositivo inválido ou conflito ao inserir status"}, 409

    return status_obj.to_dict(), 201


@api.post("/ocorrencias")
def receber_ocorrencia():
    dados = request.get_json(silent=True)
    if not isinstance(dados, dict):
        return {"erro": "Corpo deve ser um objeto JSON"}, 400

    obrigatorios = ("tipo", "id_dispositivo", "comeco", "fim", "duracao")
    if any(c not in dados for c in obrigatorios):
        return {"erro": "Campos obrigatórios ausentes em ocorrência"}, 400

    dao = OcorrenciaAlarmeDAO()
    existente = dao.buscar_existente(dados["tipo"], int(dados["id_dispositivo"]), dados["comeco"])
    if existente is not None:
        return existente.to_dict(), 200

    ocorrencia = OcorrenciaAlarme(
        tipo=dados["tipo"],
        id_dispositivo=int(dados["id_dispositivo"]),
        comeco=dados["comeco"],
        fim=dados["fim"],
        duracao=dados["duracao"],
    )
    try:
        id_gerado = dao.inserir(ocorrencia)
    except IntegrityError:
        return {"erro": "Tipo de alarme ou dispositivo inválido"}, 409

    criada = dao.buscar(id_gerado)
    return criada.to_dict(), 201


@api.post("/notificacoes")
def receber_notificacao():
    dados = request.get_json(silent=True)
    if not isinstance(dados, dict):
        return {"erro": "Corpo deve ser um objeto JSON"}, 400

    obrigatorios = ("id_ocorrencia", "email", "enviou")
    if any(c not in dados for c in obrigatorios):
        return {"erro": "Campos obrigatórios ausentes em notificação"}, 400

    dao = NotificacaoAlarmeDAO()
    existente = dao.buscar(int(dados["id_ocorrencia"]), dados["email"])
    if existente is not None:
        return existente.to_dict(), 200

    notificacao = NotificacaoAlarme(
        id_ocorrencia=int(dados["id_ocorrencia"]),
        email=dados["email"],
        enviou=bool(dados["enviou"]),
    )
    try:
        dao.inserir(notificacao)
    except IntegrityError:
        return {"erro": "Ocorrência ou usuário inexistente para notificação"}, 409

    return notificacao.to_dict(), 201


# --- Rotas Administrativas (HTTPBasicAuth role=admin) ---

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