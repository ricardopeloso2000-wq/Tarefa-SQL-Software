import os
from secrets import compare_digest

from flask import Flask, request

from core.banco import BancoDados
from core.definitions import API_KEY, CONTROLADOR_API_KEY, DEBUG, INTERNAL_API_KEY
from rotas import api


def criar_app():
    app = Flask(__name__)

    if not API_KEY:
        raise RuntimeError("Defina API_KEY no arquivo .env.")
    if not INTERNAL_API_KEY:
        raise RuntimeError("Defina INTERNAL_API_KEY no arquivo .env.")
    if not CONTROLADOR_API_KEY:
        raise RuntimeError("Defina CONTROLADOR_API_KEY no arquivo .env.")

    @app.before_request
    def verificar_api_key():
        if request.path == "/status" and request.method == "POST":
            chave_ctrl = request.headers.get("X-Controlador-API-Key", "")
            if not compare_digest(
                chave_ctrl.encode("utf-8"), CONTROLADOR_API_KEY.encode("utf-8")
            ):
                return (
                    {"erro": "Controlador API Key ausente ou inválida"},
                    401,
                    {"WWW-Authenticate": 'ApiKey realm="hu-controlador"'},
                )
            return

        if request.path == "/" and request.method == "GET":
            chave_api = request.headers.get("X-API-Key", "")
            chave_ctrl = request.headers.get("X-Controlador-API-Key", "")
            valida_api = compare_digest(chave_api.encode("utf-8"), API_KEY.encode("utf-8"))
            valida_ctrl = compare_digest(
                chave_ctrl.encode("utf-8"), CONTROLADOR_API_KEY.encode("utf-8")
            )
            if not (valida_api or valida_ctrl):
                return (
                    {"erro": "API Key ausente ou inválida"},
                    401,
                    {"WWW-Authenticate": 'ApiKey realm="hu"'},
                )
            return

        chave = request.headers.get("X-API-Key", "")
        if not compare_digest(chave.encode("utf-8"), API_KEY.encode("utf-8")):
            return (
                {"erro": "API Key ausente ou inválida"},
                401,
                {"WWW-Authenticate": 'ApiKey realm="hu"'},
            )

    app.register_blueprint(api)

    @app.teardown_appcontext
    def fechar_banco(erro=None):
        BancoDados().fechar()

    return app


app = criar_app()

if __name__ == "__main__":
    app.run(
        host=os.getenv("HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", "5000")),
        debug=DEBUG,
        threaded=True,
        use_reloader=False,
    )