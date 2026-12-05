from flask import Blueprint, request,url_for
from autenticacao import auth
from model.dao import (
    AlarmeDAO,
    DispositivoDAO,
    NotificacaoAlarmeDAO,
    OcorrenciaAlarmeDAO,
    StatusDispositivoDAO,
    UsuarioDAO,
)
from model.modelos import Dispositivo, Usuario
from peewee import IntegrityError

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

    if any(not isinstance(dados[c], str) or not dados[c].strip() for c in ["nome_dispositivo"]):
        return None, "nome_dispositivo deve ser texto não vazio"

    if type(dados["id_dispositivo"]) is not int:
        return None, "id_dispositivo deve ser inteiro"

    return (
        Dispositivo(
            id_dispositivo=dados["id_dispositivo"],
            nome_dispositivo=dados["nome_dispositivo"],
        ),
        None,
    )

def _validar_usuario(dados):
    if not isinstance(dados, dict):
        return None, "Corpo deve ser um objeto JSON"

    campos = ("email", "nome",  "pode_receber", "senha_hash", "perfil")

    if any(c not in dados for c in campos):
        return None, "Faltam campos obrigatórios"

    
    if any(
        not isinstance(dados[c], str) or not dados[c].strip()
        for c in ("nome", "email", "senha_hash", "perfil")
    ):
        return None, "nome, email, senha_hash e perfil não devem ser textos não vazios"

    return (
        Usuario(
            email=dados["email"],
            nome=dados["nome"],
            pode_receber=dados["pode_receber"],
            senha_hash=dados["senha_hash"],
            perfil=dados["perfil"],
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
        "mensagem": "API de monitoramento",
        "recursos": [
            "/usuarios",
            "/dispositivos",
            "/status",
            "/alarmes",
            "/ocorrencias",
            "/notificacoes",
        ],
    }, 200


# 1. Consulta de um período de tempo de um dispositivo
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


# 2. Consulta dos dados de um dispositivo
@api.get("/dispositivos/<int:id_dispositivo>")
@auth.login_required
def buscar_dispositivo(id_dispositivo: int):
    dispositivo = DispositivoDAO().buscar(id_dispositivo)
    if dispositivo is None:
        return {"erro": "Dispositivo não encontrado"}, 404

    return dispositivo.to_dict(), 200


# 3, 4 e 11. Consultas aglomeradas dos dispositivos
@api.get("/dispositivos")
@auth.login_required
def listar_dispositivos():
    data_inicio = request.args.get("data_inicio")
    data_fim = request.args.get("data_fim")

    # 3. Fora do limiar de temperatura em um período
    temp_min = request.args.get("temperatura_min", type=float)
    temp_max = request.args.get("temperatura_max", type=float)
    if temp_min is not None or temp_max is not None:
        dispositivos = StatusDispositivoDAO().listar_dispositivos_fora_temperatura(
            temp_min, temp_max, data_inicio, data_fim
        )
        return [d.to_dict() for d in dispositivos], 200

    # 4. Fora do limiar de umidade em um período
    umid_min = request.args.get("umidade_min", type=float)
    umid_max = request.args.get("umidade_max", type=float)
    if umid_min is not None or umid_max is not None:
        dispositivos = StatusDispositivoDAO().listar_dispositivos_fora_umidade(
            umid_min, umid_max, data_inicio, data_fim
        )
        return [d.to_dict() for d in dispositivos], 200

    # 11. Dispositivos que detectaram alarmes por severidade e seus tipos
    severidade = request.args.get("severidade_alarme")
    if severidade is not None:
        resultados = DispositivoDAO().listar_por_severidade_alarme(severidade)
        return resultados, 200

    return [d.to_dict() for d in DispositivoDAO().listar()], 200


# Catálogo dos 4 tipos de alarme cadastrados no sistema
@api.get("/alarmes")
@auth.login_required
def listar_alarmes():
    alarmes = AlarmeDAO().listar()
    return [a.to_dict() for a in alarmes], 200


# 5 e 9. Consulta de ocorrências de alarmes ativos por período e, opcionalmente, por severidade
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


# Consulta de uma ocorrência específica pelo ID
@api.get("/ocorrencias/<int:id_ocorrencia>")
@auth.login_required
def buscar_ocorrencia(id_ocorrencia: int):
    ocorrencia = OcorrenciaAlarmeDAO().buscar(id_ocorrencia)
    if ocorrencia is None:
        return {"erro": "Ocorrência não encontrada"}, 404
    return ocorrencia.to_dict(), 200


# 6. Consulta de ocorrências de alarmes de um dispositivo
@api.get("/dispositivos/<int:id_dispositivo>/alarmes")
@auth.login_required
def buscar_alarmes_dispositivo(id_dispositivo: int):
    if DispositivoDAO().buscar(id_dispositivo) is None:
        return {"erro": "Dispositivo não encontrado"}, 404

    ocorrencias = OcorrenciaAlarmeDAO().listar_por_periodo(id_dispositivo=id_dispositivo)
    return [o.to_dict() for o in ocorrencias], 200


# 7 e 8. Consulta dos usuários que podem receber alarmes (e os que não receberam), apenas adm capaz de enxergar
@api.get("/usuarios")
@auth.login_required(role="admin")
def listar_usuarios():
    pode_receber = _parse_bool(request.args.get("pode_receber"))
    recebeu_alarme = _parse_bool(request.args.get("recebeu_alarme"))

    if pode_receber is True and recebeu_alarme is False:
        return UsuarioDAO().listar_nao_notificados(), 200

    usuarios = UsuarioDAO().listar(pode_receber=pode_receber)
    return [u.to_dict() for u in usuarios], 200


# 10. Consulta de quantas vezes a porta foi aberta (ou fechada) em um período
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


# Consulta de notificações por e-mail enviadas (apenas ocorrências Critical), adm enxerga todas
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

    return (
        usuario.to_dict(),
        201,
    )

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
    removidos = UsuarioDAO().excluir(email)

    if removidos == 0:
        return {"erro": "Usuário não encontrado"}, 404

    return "", 204

@api.delete("/dispositivos/<int:id_dispositivo>")
@auth.login_required(role="admin")
def excluir_dispositivo(id_dispositivo):
    removidos = DispositivoDAO().excluir(id_dispositivo)

    if removidos == 0:
        return {"erro": "Dispositivo não encontrado"}, 404

    return "", 204