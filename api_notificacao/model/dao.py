from core.banco import BancoDados
from model.modelos import NotificacaoAlarme, Usuario


class UsuarioDAO:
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

    def listar(self, pode_receber=None):
        conn = BancoDados().conexao
        with conn.cursor() as cur:
            if pode_receber is None:
                cur.execute(
                    """
                    SELECT email, nome, pode_receber, senha_hash, perfil
                    FROM Usuario
                    ORDER BY email
                    """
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

    def listar_detalhes(self, enviou=None):
        """Notificacoes com dados do destinatario e da ocorrencia (auditoria do admin)."""
        where_sql = ""
        params = ()
        if enviou is not None:
            where_sql = "WHERE n.enviou = %s"
            params = (enviou,)
        conn = BancoDados().conexao
        with conn.cursor() as cur:
            cur.execute(
                f"""
                SELECT n.id_ocorrencia, n.email, u.nome, n.enviou,
                       o.tipo, o.id_dispositivo, o.comeco
                FROM Notificacao_alarme AS n
                INNER JOIN Usuario AS u ON u.email = n.email
                INNER JOIN Ocorrencia_alarme AS o ON o.id_ocorrencia = n.id_ocorrencia
                {where_sql}
                ORDER BY n.id_ocorrencia, n.email
                """,
                params,
            )
            return list(cur.fetchall())

    def buscar(self, id_ocorrencia: int, email: str):
        conn = BancoDados().conexao
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id_ocorrencia, email, enviou
                FROM Notificacao_alarme
                WHERE id_ocorrencia = %s AND email = %s
                """,
                (id_ocorrencia, email),
            )
            row = cur.fetchone()
            return NotificacaoAlarme(**row) if row else None

    def inserir(self, notificacao: NotificacaoAlarme):
        conn = BancoDados().conexao
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO Notificacao_alarme (id_ocorrencia, email, enviou)
                VALUES (%s, %s, %s)
                """,
                (
                    notificacao.id_ocorrencia,
                    notificacao.email,
                    notificacao.enviou,
                ),
            )
        conn.commit()