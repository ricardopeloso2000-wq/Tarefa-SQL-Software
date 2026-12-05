from flask_httpauth import HTTPBasicAuth
from werkzeug.security import check_password_hash, generate_password_hash

from model.dao import UsuarioDAO

auth = HTTPBasicAuth()
HASH_FICTICIO = generate_password_hash("senha-ficticia-nao-utilizada")


@auth.verify_password
def verificar_senha(login, senha):
    if not login or not senha:
        return None
    usuario = UsuarioDAO().buscar(login)
    senha_hash = usuario.senha_hash if usuario else HASH_FICTICIO
    if not check_password_hash(senha_hash, senha) or usuario is None:
        return None
    return usuario


@auth.get_user_roles
def obter_perfil(usuario):
    return usuario.perfil


@auth.error_handler
def erro_autenticacao(status):
    mensagem = "Autenticação necessária" if status == 401 else "Acesso proibido"
    return {"erro": mensagem}, status