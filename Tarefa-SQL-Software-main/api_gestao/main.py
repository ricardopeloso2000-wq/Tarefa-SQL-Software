import os
from secrets import compare_digest

from flask import Flask, request

from core.banco import BancoDados
from core.definitions import API_KEY, DEBUG, INTERNAL_API_KEY
from rotas import api


def criar_app():
    app = Flask(__name__)

    if not API_KEY:
        raise RuntimeError("Defina API_KEY no arquivo .env.")
    if not INTERNAL_API_KEY:
        raise RuntimeError("Defina INTERNAL_API_KEY no arquivo .env.")

    @app.before_request
    def verificar_api_key():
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