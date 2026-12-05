from core.banco import BancoSQLite
from model.modelos import (
    Alarme,
    Dispositivo,
    NotificacaoAlarme,
    OcorrenciaAlarme,
    StatusDispositivo,
    Usuario,
)


# classe Usuario
class UsuarioDAO:
    def __init__(self):
        self.conexao = BancoSQLite().conexao

    @staticmethod
    def _da_linha(linha):
        return Usuario(
            email=linha["email"],
            nome=linha["nome"],
            pode_receber=bool(linha["pode_receber"]),
            senha_hash = linha["senha_hash"],
            perfil = linha["perfil"],
        )

    def inserir(self, usuario: Usuario):
        sql = """
        INSERT INTO Usuarios (email, nome, pode_receber, senha_hash, perfil)
        VALUES (?, ?, ?, ?, ?)
        """
        valores = (usuario.email, usuario.nome, usuario.pode_receber, usuario.senha_hash, usuario.perfil)
        self.conexao.execute(sql, valores)
        self.conexao.commit()

    def buscar(self, email: str):
        sql = "SELECT * FROM Usuarios WHERE email = ?"
        linha = self.conexao.execute(sql, (email,)).fetchone()
        return None if linha is None else self._da_linha(linha)

    def atualizar(self, usuario: Usuario):
        sql = """
        UPDATE Usuarios
        SET nome = ?, pode_receber = ?, senha_hash = ?, perfil = ?
        WHERE email = ?
        """
        valores = (usuario.nome, usuario.pode_receber, usuario.email, usuario.senha_hash, usuario.perfil)
        cursor = self.conexao.execute(sql, valores)
        self.conexao.commit()
        return cursor.rowcount

    def excluir(self, email: str):
        sql = "DELETE FROM Usuarios WHERE email = ?"
        cursor = self.conexao.execute(sql, (email,))
        self.conexao.commit()
        return cursor.rowcount

    def listar(self, pode_receber=None):
        if pode_receber is not None:
            sql = "SELECT * FROM Usuarios WHERE pode_receber = ? ORDER BY nome"
            linhas = self.conexao.execute(sql, (pode_receber,)).fetchall()
        else:
            linhas = self.conexao.execute("SELECT * FROM Usuarios ORDER BY nome").fetchall()
        return [self._da_linha(linha) for linha in linhas]

    def listar_nao_notificados(self):
        sql = """
            SELECT DISTINCT
                Usuarios.email,
                Usuarios.nome,
                Notificacao_alarme.id_ocorrencia,
                Ocorrencia_alarme.tipo
            FROM Usuarios
            INNER JOIN Notificacao_alarme
                ON Usuarios.email = Notificacao_alarme.email
            INNER JOIN Ocorrencia_alarme
                ON Notificacao_alarme.id_ocorrencia = Ocorrencia_alarme.id_ocorrencia
            WHERE Usuarios.pode_receber = 1 AND Notificacao_alarme.enviou = 0
            ORDER BY Usuarios.nome, Notificacao_alarme.id_ocorrencia
        """
        linhas = self.conexao.execute(sql).fetchall()
        return [dict(linha) for linha in linhas]


# classe Dispositivos
class DispositivoDAO:
    def __init__(self):
        self.conexao = BancoSQLite().conexao

    @staticmethod
    def _da_linha(linha):
        return Dispositivo(
            id_dispositivo=linha["id_dispositivo"],
            nome_dispositivo=linha["nome_dispositivo"],
        )

    def inserir(self, dispositivo: Dispositivo):
        sql = """
        INSERT INTO Dispositivos (id_dispositivo, nome_dispositivo)
        VALUES (?, ?)
        """
        valores = (dispositivo.id_dispositivo, dispositivo.nome_dispositivo)
        self.conexao.execute(sql, valores)
        self.conexao.commit()

    def buscar(self, id_dispositivo: int):
        sql = "SELECT * FROM Dispositivos WHERE id_dispositivo = ?"
        linha = self.conexao.execute(sql, (id_dispositivo,)).fetchone()
        return None if linha is None else self._da_linha(linha)

    def atualizar(self, dispositivo: Dispositivo):
        sql = """
        UPDATE Dispositivos
        SET nome_dispositivo = ?
        WHERE id_dispositivo = ?
        """
        valores = (dispositivo.nome_dispositivo, dispositivo.id_dispositivo)
        cursor = self.conexao.execute(sql, valores)
        self.conexao.commit()
        return cursor.rowcount

    def excluir(self, id_dispositivo: int):
        sql = "DELETE FROM Dispositivos WHERE id_dispositivo = ?"
        cursor = self.conexao.execute(sql, (id_dispositivo,))
        self.conexao.commit()
        return cursor.rowcount

    def listar(self):
        linhas = self.conexao.execute(
            "SELECT * FROM Dispositivos ORDER BY id_dispositivo"
        ).fetchall()
        return [self._da_linha(linha) for linha in linhas]

    def listar_por_severidade_alarme(self, severidade: str):
        sql = """
            SELECT DISTINCT
                Dispositivos.id_dispositivo,
                alarmes.tipo,
                alarmes.severidade
            FROM Dispositivos
            INNER JOIN Ocorrencia_alarme
                ON Dispositivos.id_dispositivo = Ocorrencia_alarme.id_dispositivo
            INNER JOIN alarmes
                ON Ocorrencia_alarme.tipo = alarmes.tipo
            WHERE LOWER(alarmes.severidade) = LOWER(?)
            ORDER BY Dispositivos.id_dispositivo, alarmes.tipo
        """
        linhas = self.conexao.execute(sql, (severidade,)).fetchall()
        return [dict(linha) for linha in linhas]


# classe Alarme
class AlarmeDAO:
    def __init__(self):
        self.conexao = BancoSQLite().conexao

    @staticmethod
    def _da_linha(linha):
        return Alarme(
            tipo=linha["tipo"],
            severidade=linha["severidade"],
        )

    def inserir(self, alarme: Alarme):
        sql = """
        INSERT INTO alarmes (tipo, severidade)
        VALUES (?, ?)
        """
        valores = (alarme.tipo, alarme.severidade)
        self.conexao.execute(sql, valores)
        self.conexao.commit()

    def buscar(self, tipo: str):
        sql = "SELECT * FROM alarmes WHERE tipo = ?"
        linha = self.conexao.execute(sql, (tipo,)).fetchone()
        return None if linha is None else self._da_linha(linha)

    def listar(self):
        linhas = self.conexao.execute("SELECT * FROM alarmes ORDER BY tipo").fetchall()
        return [self._da_linha(linha) for linha in linhas]

    def atualizar(self, alarme: Alarme):
        sql = """
        UPDATE alarmes
        SET severidade = ?
        WHERE tipo = ?
        """
        valores = (alarme.severidade, alarme.tipo)
        cursor = self.conexao.execute(sql, valores)
        self.conexao.commit()
        return cursor.rowcount

    def excluir(self, tipo: str):
        sql = "DELETE FROM alarmes WHERE tipo = ?"
        cursor = self.conexao.execute(sql, (tipo,))
        self.conexao.commit()
        return cursor.rowcount


# classe Status_Dispositivos
class StatusDispositivoDAO:
    def __init__(self):
        self.conexao = BancoSQLite().conexao

    @staticmethod
    def _da_linha(linha):
        return StatusDispositivo(
            linha["temperatura"],
            linha["umidade"],
            bool(linha["status_porta"]),
            bool(linha["status_energia"]),
            linha["tempo"],
            linha["id_dispositivo"],
            linha["id_status"],
        )

    def inserir(self, status_dispositivo: StatusDispositivo):
        sql = """
        INSERT INTO status_dispositivos (umidade, temperatura, status_porta, status_energia, tempo, id_dispositivo)
        VALUES (?, ?, ?, ?, ?, ?)
        """
        valores = (
            status_dispositivo.umidade,
            status_dispositivo.temperatura,
            status_dispositivo.status_porta,
            status_dispositivo.status_energia,
            status_dispositivo.tempo,
            status_dispositivo.id_dispositivo,
        )
        self.conexao.execute(sql, valores)
        self.conexao.commit()

    def buscar(self, id_status: int):
        sql = "SELECT * FROM status_dispositivos WHERE id_status = ?"
        linha = self.conexao.execute(sql, (id_status,)).fetchone()
        return None if linha is None else self._da_linha(linha)

    def listar_por_periodo(self, id_dispositivo: int, data_inicio: str = None, data_fim: str = None):
        sql = "SELECT * FROM status_dispositivos WHERE id_dispositivo = ?"
        parametros = [id_dispositivo]

        if data_inicio is not None:
            sql += " AND tempo >= ?"
            parametros.append(data_inicio)

        if data_fim is not None:
            sql += " AND tempo <= ?"
            parametros.append(data_fim)

        sql += " ORDER BY tempo"
        linhas = self.conexao.execute(sql, parametros).fetchall()
        return [self._da_linha(linha) for linha in linhas]

    def listar_dispositivos_fora_temperatura(
        self,
        temperatura_min: float = None,
        temperatura_max: float = None,
        data_inicio: str = None,
        data_fim: str = None,
    ):
        condicoes_temp = []
        parametros = []

        if temperatura_min is not None:
            condicoes_temp.append("status_dispositivos.temperatura < ?")
            parametros.append(temperatura_min)

        if temperatura_max is not None:
            condicoes_temp.append("status_dispositivos.temperatura > ?")
            parametros.append(temperatura_max)

        if not condicoes_temp:
            return []

        sql = f"""
            SELECT DISTINCT Dispositivos.id_dispositivo, Dispositivos.nome_dispositivo
            FROM Dispositivos
            INNER JOIN status_dispositivos
                ON Dispositivos.id_dispositivo = status_dispositivos.id_dispositivo
            WHERE ({' OR '.join(condicoes_temp)})
        """

        if data_inicio is not None:
            sql += " AND status_dispositivos.tempo >= ?"
            parametros.append(data_inicio)

        if data_fim is not None:
            sql += " AND status_dispositivos.tempo <= ?"
            parametros.append(data_fim)

        sql += " ORDER BY Dispositivos.id_dispositivo"
        linhas = self.conexao.execute(sql, parametros).fetchall()
        return [DispositivoDAO._da_linha(linha) for linha in linhas]

    def listar_dispositivos_fora_umidade(
        self,
        umidade_min: float = None,
        umidade_max: float = None,
        data_inicio: str = None,
        data_fim: str = None,
    ):
        condicoes_umid = []
        parametros = []

        if umidade_min is not None:
            condicoes_umid.append("status_dispositivos.umidade < ?")
            parametros.append(umidade_min)

        if umidade_max is not None:
            condicoes_umid.append("status_dispositivos.umidade > ?")
            parametros.append(umidade_max)

        if not condicoes_umid:
            return []

        sql = f"""
            SELECT DISTINCT Dispositivos.id_dispositivo, Dispositivos.nome_dispositivo
            FROM Dispositivos
            INNER JOIN status_dispositivos
                ON Dispositivos.id_dispositivo = status_dispositivos.id_dispositivo
            WHERE ({' OR '.join(condicoes_umid)})
        """

        if data_inicio is not None:
            sql += " AND status_dispositivos.tempo >= ?"
            parametros.append(data_inicio)

        if data_fim is not None:
            sql += " AND status_dispositivos.tempo <= ?"
            parametros.append(data_fim)

        sql += " ORDER BY Dispositivos.id_dispositivo"
        linhas = self.conexao.execute(sql, parametros).fetchall()
        return [DispositivoDAO._da_linha(linha) for linha in linhas]

    def contar_por_porta(
        self,
        status_porta: bool = None,
        data_inicio: str = None,
        data_fim: str = None,
    ) -> int:
        sql = "SELECT COUNT(*) FROM status_dispositivos WHERE 1 = 1"
        parametros = []

        if status_porta is not None:
            sql += " AND status_porta = ?"
            parametros.append(status_porta)

        if data_inicio is not None:
            sql += " AND tempo >= ?"
            parametros.append(data_inicio)

        if data_fim is not None:
            sql += " AND tempo <= ?"
            parametros.append(data_fim)

        return self.conexao.execute(sql, parametros).fetchone()[0]

    def atualizar(self, status_dispositivo: StatusDispositivo):
        sql = """
        UPDATE status_dispositivos
        SET umidade = ?, temperatura = ?, status_porta = ?, status_energia = ?, tempo = ?, id_dispositivo = ?
        WHERE id_status = ?
        """
        valores = (
            status_dispositivo.umidade,
            status_dispositivo.temperatura,
            status_dispositivo.status_porta,
            status_dispositivo.status_energia,
            status_dispositivo.tempo,
            status_dispositivo.id_dispositivo,
            status_dispositivo.id_status,
        )
        cursor = self.conexao.execute(sql, valores)
        self.conexao.commit()
        return cursor.rowcount

    def excluir(self, id_status: int):
        sql = "DELETE FROM status_dispositivos WHERE id_status = ?"
        cursor = self.conexao.execute(sql, (id_status,))
        self.conexao.commit()
        return cursor.rowcount


# classe Ocorrencia_Alarme
class OcorrenciaAlarmeDAO:
    def __init__(self):
        self.conexao = BancoSQLite().conexao

    @staticmethod
    def _da_linha(linha):
        return OcorrenciaAlarme(
            tipo=linha["tipo"],
            id_dispositivo=linha["id_dispositivo"],
            comeco=linha["comeco"],
            fim=linha["fim"],
            duracao=linha["duracao"],
            id_ocorrencia=linha["id_ocorrencia"],
        )

    def listar_por_periodo(
        self,
        data_inicio: str = None,
        data_fim: str = None,
        severidade: str = None,
        id_dispositivo: int = None,
    ):
        sql = """
            SELECT Ocorrencia_alarme.*
            FROM Ocorrencia_alarme
            INNER JOIN alarmes ON Ocorrencia_alarme.tipo = alarmes.tipo
            WHERE 1 = 1
        """
        parametros = []

        if id_dispositivo is not None:
            sql += " AND Ocorrencia_alarme.id_dispositivo = ?"
            parametros.append(id_dispositivo)

        if data_inicio is not None:
            sql += " AND Ocorrencia_alarme.comeco >= ?"
            parametros.append(data_inicio)

        if data_fim is not None:
            sql += " AND Ocorrencia_alarme.fim <= ?"
            parametros.append(data_fim)

        if severidade is not None:
            sql += " AND LOWER(alarmes.severidade) = LOWER(?)"
            parametros.append(severidade)

        sql += " ORDER BY Ocorrencia_alarme.comeco"
        linhas = self.conexao.execute(sql, parametros).fetchall()
        return [self._da_linha(linha) for linha in linhas]

    def buscar(self, id_ocorrencia: int):
        sql = "SELECT * FROM Ocorrencia_alarme WHERE id_ocorrencia = ?"
        linha = self.conexao.execute(sql, (id_ocorrencia,)).fetchone()
        return None if linha is None else self._da_linha(linha)

    def buscar_existente(self, tipo: str, id_dispositivo: int, comeco: str):
        sql = """
            SELECT * FROM Ocorrencia_alarme
            WHERE tipo = ? AND id_dispositivo = ? AND comeco = ?
        """
        linha = self.conexao.execute(sql, (tipo, id_dispositivo, comeco)).fetchone()
        return None if linha is None else self._da_linha(linha)

    def inserir(self, ocorrencia: OcorrenciaAlarme) -> int:
        sql = """
            INSERT INTO Ocorrencia_alarme (tipo, id_dispositivo, comeco, fim, duracao)
            VALUES (?, ?, ?, ?, ?)
        """
        valores = (
            ocorrencia.tipo,
            ocorrencia.id_dispositivo,
            ocorrencia.comeco,
            ocorrencia.fim,
            ocorrencia.duracao,
        )
        cursor = self.conexao.execute(sql, valores)
        self.conexao.commit()
        return cursor.lastrowid

    def atualizar(self, ocorrencia: OcorrenciaAlarme):
        sql = """
            UPDATE Ocorrencia_alarme
            SET tipo = ?, id_dispositivo = ?, comeco = ?, fim = ?, duracao = ?
            WHERE id_ocorrencia = ?
        """
        valores = (
            ocorrencia.tipo,
            ocorrencia.id_dispositivo,
            ocorrencia.comeco,
            ocorrencia.fim,
            ocorrencia.duracao,
            ocorrencia.id_ocorrencia,
        )
        cursor = self.conexao.execute(sql, valores)
        self.conexao.commit()
        return cursor.rowcount

    def excluir(self, id_ocorrencia: int):
        sql = "DELETE FROM Ocorrencia_alarme WHERE id_ocorrencia = ?"
        cursor = self.conexao.execute(sql, (id_ocorrencia,))
        self.conexao.commit()
        return cursor.rowcount


# classe Notificacao_Alarme
class NotificacaoAlarmeDAO:
    def __init__(self):
        self.banco = BancoSQLite()

    @property
    def conexao(self):
        return self.banco.conexao

    @staticmethod
    def _da_linha(linha):
        return NotificacaoAlarme(
            id_ocorrencia=linha["id_ocorrencia"],
            email=linha["email"],
            enviou=bool(linha["enviou"]),
        )

    def listar(self, id_ocorrencia: int = None, email: str = None):
        sql = "SELECT * FROM Notificacao_alarme WHERE 1 = 1"
        parametros = []

        if id_ocorrencia is not None:
            sql += " AND id_ocorrencia = ?"
            parametros.append(id_ocorrencia)

        if email is not None:
            sql += " AND email = ?"
            parametros.append(email)

        sql += " ORDER BY id_ocorrencia, email"
        linhas = self.conexao.execute(sql, parametros).fetchall()
        return [self._da_linha(linha) for linha in linhas]

    def buscar(self, id_ocorrencia: int, email: str):
        sql = "SELECT * FROM Notificacao_alarme WHERE id_ocorrencia = ? AND email = ?"
        linha = self.conexao.execute(sql, (id_ocorrencia, email)).fetchone()
        return None if linha is None else self._da_linha(linha)

    def inserir(self, notificacao: NotificacaoAlarme):
        sql = """
            INSERT INTO Notificacao_alarme (id_ocorrencia, email, enviou)
            VALUES (?, ?, ?)
        """
        valores = (
            notificacao.id_ocorrencia,
            notificacao.email,
            notificacao.enviou,
        )
        self.conexao.execute(sql, valores)
        self.conexao.commit()

    def atualizar(self, notificacao: NotificacaoAlarme):
        sql = """
            UPDATE Notificacao_alarme
            SET enviou = ?
            WHERE id_ocorrencia = ? AND email = ?
        """
        valores = (
            notificacao.enviou,
            notificacao.id_ocorrencia,
            notificacao.email,
        )
        cursor = self.conexao.execute(sql, valores)
        self.conexao.commit()
        return cursor.rowcount

    def excluir(self, id_ocorrencia: int, email: str):
        sql = "DELETE FROM Notificacao_alarme WHERE id_ocorrencia = ? AND email = ?"
        cursor = self.conexao.execute(sql, (id_ocorrencia, email))
        self.conexao.commit()
        return cursor.rowcount