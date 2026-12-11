import psycopg
from flask import g, has_app_context
from psycopg.rows import dict_row

from core.definitions import DB_HOST, DB_NAME, DB_PASSWORD, DB_PORT, DB_USER

_conexao_cli = None


class BancoDados:
    def _conectar(self):
        return psycopg.connect(
            host=DB_HOST,
            port=DB_PORT,
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD,
            row_factory=dict_row,
        )

    @property
    def conexao(self):
        global _conexao_cli
        if has_app_context():
            conn = getattr(g, "_pg_conn", None)
            if conn is None or conn.closed:
                conn = self._conectar()
                g._pg_conn = conn
            return conn

        if _conexao_cli is None or _conexao_cli.closed:
            _conexao_cli = self._conectar()
        return _conexao_cli

    def fechar(self):
        global _conexao_cli
        if has_app_context():
            conn = getattr(g, "_pg_conn", None)
            if conn is not None and not conn.closed:
                conn.close()
            g._pg_conn = None
            return

        if _conexao_cli is not None and not _conexao_cli.closed:
            _conexao_cli.close()
        _conexao_cli = None