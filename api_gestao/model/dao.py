from core.banco import BancoDados
from model.modelos import (
    Alarme,
    Dispositivo,
    NotificacaoAlarme,
    OcorrenciaAlarme,
    StatusDispositivo,
    Usuario,
)


class UsuarioDAO:
    def listar(self, pode_receber=None):
        conn = BancoDados().conexao
        with conn.cursor() as cur:
            if pode_receber is None:
                cur.execute(
                    "SELECT email, nome, pode_receber, senha_hash, perfil FROM Usuario ORDER BY email"
                )
            else:
                cur.execute(
                    """
                    SELECT email, nome, pode_receber, senha_hash, perfil
                    FROM Usuario
                    WHERE pode_receber = %s
                    ORDER BY email
                    """,
                    (pode_receber,),
                )
            return [Usuario(**row) for row in cur.fetchall()]

    def buscar(self, email: str):
        conn = BancoDados().conexao
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT email, nome, pode_receber, senha_hash, perfil
                FROM Usuario
                WHERE email = %s
                """,
                (email,),
            )
            row = cur.fetchone()
            return Usuario(**row) if row else None

    def inserir(self, usuario: Usuario):
        conn = BancoDados().conexao
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO Usuario (email, nome, pode_receber, senha_hash, perfil)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    usuario.email,
                    usuario.nome,
                    usuario.pode_receber,
                    usuario.senha_hash,
                    usuario.perfil,
                ),
            )
        conn.commit()

    def atualizar(self, usuario: Usuario) -> int:
        conn = BancoDados().conexao
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE Usuario
                SET nome = %s, pode_receber = %s, senha_hash = %s, perfil = %s
                WHERE email = %s
                """,
                (
                    usuario.nome,
                    usuario.pode_receber,
                    usuario.senha_hash,
                    usuario.perfil,
                    usuario.email,
                ),
            )
            atualizados = cur.rowcount
        conn.commit()
        return atualizados

    def excluir(self, email: str) -> int:
        conn = BancoDados().conexao
        with conn.cursor() as cur:
            cur.execute("DELETE FROM Usuario WHERE email = %s", (email,))
            removidos = cur.rowcount
        conn.commit()
        return removidos

    def listar_nao_notificados(self):
        conn = BancoDados().conexao
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT n.id_ocorrencia, u.email, u.nome, o.tipo, o.id_dispositivo, o.comeco
                FROM Notificacao_alarme AS n
                INNER JOIN Usuario AS u ON u.email = n.email
                INNER JOIN Ocorrencia_alarme AS o ON o.id_ocorrencia = n.id_ocorrencia
                WHERE n.enviou = FALSE AND u.pode_receber = TRUE
                ORDER BY n.id_ocorrencia, u.email
                """
            )
            return list(cur.fetchall())


class DispositivoDAO:
    def listar(self):
        conn = BancoDados().conexao
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id_dispositivo, nome_dispositivo FROM Dispositivo ORDER BY id_dispositivo"
            )
            return [Dispositivo(**row) for row in cur.fetchall()]

    def buscar(self, id_dispositivo: int):
        conn = BancoDados().conexao
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id_dispositivo, nome_dispositivo
                FROM Dispositivo
                WHERE id_dispositivo = %s
                """,
                (id_dispositivo,),
            )
            row = cur.fetchone()
            return Dispositivo(**row) if row else None

    def inserir(self, dispositivo: Dispositivo):
        conn = BancoDados().conexao
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO Dispositivo (id_dispositivo, nome_dispositivo)
                VALUES (%s, %s)
                """,
                (dispositivo.id_dispositivo, dispositivo.nome_dispositivo),
            )
        conn.commit()

    def atualizar(self, dispositivo: Dispositivo) -> int:
        conn = BancoDados().conexao
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE Dispositivo
                SET nome_dispositivo = %s
                WHERE id_dispositivo = %s
                """,
                (dispositivo.nome_dispositivo, dispositivo.id_dispositivo),
            )
            atualizados = cur.rowcount
        conn.commit()
        return atualizados

    def excluir(self, id_dispositivo: int) -> int:
        conn = BancoDados().conexao
        with conn.cursor() as cur:
            cur.execute(
                "DELETE FROM Dispositivo WHERE id_dispositivo = %s", (id_dispositivo,)
            )
            removidos = cur.rowcount
        conn.commit()
        return removidos

    def listar_por_severidade_alarme(self, severidade: str):
        conn = BancoDados().conexao
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT DISTINCT d.id_dispositivo, d.nome_dispositivo, a.severidade
                FROM Dispositivo AS d
                INNER JOIN Ocorrencia_alarme AS o ON o.id_dispositivo = d.id_dispositivo
                INNER JOIN Alarme AS a ON a.tipo = o.tipo
                WHERE a.severidade = %s
                ORDER BY d.id_dispositivo
                """,
                (severidade,),
            )
            return list(cur.fetchall())


class StatusDispositivoDAO:
    def inserir(self, status: StatusDispositivo) -> int:
        conn = BancoDados().conexao
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO status_dispositivos
                (temperatura, umidade, status_porta, status_energia, tempo, id_dispositivo)
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING id_status
                """,
                (
                    status.temperatura,
                    status.umidade,
                    status.status_porta,
                    status.status_energia,
                    status.tempo,
                    status.id_dispositivo,
                ),
            )
            row = cur.fetchone()
            status.id_status = row["id_status"]
        conn.commit()
        return status.id_status

    def listar_por_periodo(self, id_dispositivo: int, data_inicio: str, data_fim: str):
        conn = BancoDados().conexao
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id_status, temperatura, umidade, status_porta, status_energia, tempo, id_dispositivo
                FROM status_dispositivos
                WHERE id_dispositivo = %s AND tempo BETWEEN %s AND %s
                ORDER BY tempo ASC
                """,
                (id_dispositivo, data_inicio, data_fim),
            )
            return [StatusDispositivo(**row) for row in cur.fetchall()]

    def listar_dispositivos_fora_temperatura(
        self, temp_min=None, temp_max=None, data_inicio=None, data_fim=None
    ):
        condicoes = []
        params = []
        if temp_min is not None:
            condicoes.append("s.temperatura < %s")
            params.append(temp_min)
        if temp_max is not None:
            condicoes.append("s.temperatura > %s")
            params.append(temp_max)
        if data_inicio and data_fim:
            condicoes.append("s.tempo BETWEEN %s AND %s")
            params.extend([data_inicio, data_fim])

        where_sql = f"WHERE {' AND '.join(condicoes)}" if condicoes else ""
        sql = f"""
            SELECT DISTINCT d.id_dispositivo, d.nome_dispositivo
            FROM Dispositivo AS d
            INNER JOIN status_dispositivos AS s ON s.id_dispositivo = d.id_dispositivo
            {where_sql}
            ORDER BY d.id_dispositivo
        """
        conn = BancoDados().conexao
        with conn.cursor() as cur:
            cur.execute(sql, tuple(params))
            return [Dispositivo(**row) for row in cur.fetchall()]

    def listar_dispositivos_fora_umidade(
        self, umid_min=None, umid_max=None, data_inicio=None, data_fim=None
    ):
        condicoes = []
        params = []
        if umid_min is not None:
            condicoes.append("s.umidade < %s")
            params.append(umid_min)
        if umid_max is not None:
            condicoes.append("s.umidade > %s")
            params.append(umid_max)
        if data_inicio and data_fim:
            condicoes.append("s.tempo BETWEEN %s AND %s")
            params.extend([data_inicio, data_fim])

        where_sql = f"WHERE {' AND '.join(condicoes)}" if condicoes else ""
        sql = f"""
            SELECT DISTINCT d.id_dispositivo, d.nome_dispositivo
            FROM Dispositivo AS d
            INNER JOIN status_dispositivos AS s ON s.id_dispositivo = d.id_dispositivo
            {where_sql}
            ORDER BY d.id_dispositivo
        """
        conn = BancoDados().conexao
        with conn.cursor() as cur:
            cur.execute(sql, tuple(params))
            return [Dispositivo(**row) for row in cur.fetchall()]

    def contar_por_porta(self, status_porta=None, data_inicio=None, data_fim=None) -> int:
        condicoes = []
        params = []
        if status_porta is not None:
            condicoes.append("status_porta = %s")
            params.append(status_porta)
        if data_inicio and data_fim:
            condicoes.append("tempo BETWEEN %s AND %s")
            params.extend([data_inicio, data_fim])

        where_sql = f"WHERE {' AND '.join(condicoes)}" if condicoes else ""
        conn = BancoDados().conexao
        with conn.cursor() as cur:
            cur.execute(
                f"SELECT COUNT(*) AS total FROM status_dispositivos {where_sql}",
                tuple(params),
            )
            return cur.fetchone()["total"]

    def buscar_existente(self, id_dispositivo: int, tempo: str):
        conn = BancoDados().conexao
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id_status, temperatura, umidade, status_porta, status_energia, tempo, id_dispositivo
                FROM status_dispositivos
                WHERE id_dispositivo = %s AND tempo = %s
                """,
                (id_dispositivo, tempo),
            )
            row = cur.fetchone()
            return StatusDispositivo(**row) if row else None


class AlarmeDAO:
    def listar(self):
        conn = BancoDados().conexao
        with conn.cursor() as cur:
            cur.execute("SELECT tipo, severidade FROM Alarme ORDER BY tipo")
            return [Alarme(**row) for row in cur.fetchall()]

    def buscar(self, tipo: str):
        conn = BancoDados().conexao
        with conn.cursor() as cur:
            cur.execute(
                "SELECT tipo, severidade FROM Alarme WHERE tipo = %s",
                (tipo,),
            )
            row = cur.fetchone()
            return Alarme(**row) if row else None

    def inserir(self, alarme: Alarme):
        conn = BancoDados().conexao
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO Alarme (tipo, severidade) VALUES (%s, %s)",
                (alarme.tipo, alarme.severidade),
            )
        conn.commit()


class OcorrenciaAlarmeDAO:
    def listar_por_periodo(
        self, data_inicio=None, data_fim=None, severidade=None, id_dispositivo=None
    ):
        condicoes = []
        params = []
        if data_inicio and data_fim:
            condicoes.append("o.comeco BETWEEN %s AND %s")
            params.extend([data_inicio, data_fim])
        if severidade is not None:
            condicoes.append("a.severidade = %s")
            params.append(severidade)
        if id_dispositivo is not None:
            condicoes.append("o.id_dispositivo = %s")
            params.append(id_dispositivo)

        where_sql = f"WHERE {' AND '.join(condicoes)}" if condicoes else ""
        sql = f"""
            SELECT o.id_ocorrencia, o.tipo, o.id_dispositivo, o.comeco, o.fim, o.duracao
            FROM Ocorrencia_alarme AS o
            INNER JOIN Alarme AS a ON a.tipo = o.tipo
            {where_sql}
            ORDER BY o.id_ocorrencia ASC
        """
        conn = BancoDados().conexao
        with conn.cursor() as cur:
            cur.execute(sql, tuple(params))
            return [OcorrenciaAlarme(**row) for row in cur.fetchall()]

    def buscar(self, id_ocorrencia: int):
        conn = BancoDados().conexao
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id_ocorrencia, tipo, id_dispositivo, comeco, fim, duracao
                FROM Ocorrencia_alarme
                WHERE id_ocorrencia = %s
                """,
                (id_ocorrencia,),
            )
            row = cur.fetchone()
            return OcorrenciaAlarme(**row) if row else None

    def inserir(self, ocorrencia: OcorrenciaAlarme) -> int:
        conn = BancoDados().conexao
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO Ocorrencia_alarme (tipo, id_dispositivo, comeco, fim, duracao)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id_ocorrencia
                """,
                (
                    ocorrencia.tipo,
                    ocorrencia.id_dispositivo,
                    ocorrencia.comeco,
                    ocorrencia.fim,
                    ocorrencia.duracao,
                ),
            )
            row = cur.fetchone()
            ocorrencia.id_ocorrencia = row["id_ocorrencia"]
        conn.commit()
        return ocorrencia.id_ocorrencia


class NotificacaoAlarmeDAO:
    def listar(self, id_ocorrencia=None, email=None, enviou=None):
        condicoes = []
        params = []
        if id_ocorrencia is not None:
            condicoes.append("id_ocorrencia = %s")
            params.append(id_ocorrencia)
        if email is not None:
            condicoes.append("email = %s")
            params.append(email)
        if enviou is not None:
            condicoes.append("enviou = %s")
            params.append(enviou)

        where_sql = f"WHERE {' AND '.join(condicoes)}" if condicoes else ""
        sql = f"""
            SELECT id_ocorrencia, email, enviou
            FROM Notificacao_alarme
            {where_sql}
            ORDER BY id_ocorrencia ASC, email ASC
        """
        conn = BancoDados().conexao
        with conn.cursor() as cur:
            cur.execute(sql, tuple(params))
            return [NotificacaoAlarme(**row) for row in cur.fetchall()]

    def registrar_falhas(self, id_ocorrencia: int) -> int:
        """Registra enviou=FALSE para todos os destinatarios autorizados
        (operadores com pode_receber) quando a API de notificacao nao pode
        ser acionada. Linhas ja existentes sao preservadas."""
        conn = BancoDados().conexao
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO Notificacao_alarme (id_ocorrencia, email, enviou)
                    SELECT %s, email, FALSE
                    FROM Usuario
                    WHERE pode_receber = TRUE AND perfil <> 'admin'
                    ON CONFLICT (id_ocorrencia, email) DO NOTHING
                    """,
                    (id_ocorrencia,),
                )
                inseridos = cur.rowcount
            conn.commit()
            return inseridos
        except Exception:
            conn.rollback()
            raise