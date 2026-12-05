import os
from flask import Flask

from core.banco import BancoSQLite
from core.definitions import DEBUG
from rotas import api

from dotenv import load_dotenv

load_dotenv(".env", override=True)


def criar_app():
    app = Flask(__name__)
    app.register_blueprint(api)

    @app.teardown_appcontext
    def fechar_banco(erro=None):
        BancoSQLite().fechar()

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