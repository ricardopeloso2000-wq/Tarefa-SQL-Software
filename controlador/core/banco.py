import sqlite3
from core.definitions import ARQUIVO_SQLITE


class BancoSQLite:
    def __init__(self, caminho=ARQUIVO_SQLITE):
        self.caminho = caminho
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        self._conn = None

    @property
    def conexao(self):
        if self._conn is None:
            self._conn = sqlite3.connect(str(self.caminho), timeout=30)
            self._conn.row_factory = sqlite3.Row
            self._conn.execute("PRAGMA foreign_keys = ON;")
        return self._conn

    def fechar(self):
        if self._conn is not None:
            self._conn.close()
            self._conn = None