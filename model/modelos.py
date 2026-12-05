from typing import Final


# classe Usuario
class Usuario():
    def __init__(self, email: str, nome: str, pode_receber: bool, senha_hash: str,perfil:str):
        self._email: Final[str] = email
        self.nome = nome
        self.pode_receber = bool(pode_receber)
        self.senha_hash = senha_hash
        self.perfil = perfil

    @property
    def email(self) -> str:
        return self._email

    def to_dict(self) -> dict:
        return {
            "email": self.email,
            "nome": self.nome,
            "pode_receber": bool(self.pode_receber),
            "perfil": self.perfil,
        }

    def __repr__(self):
        return f"{type(self).__name__}(email={self.email!r}, nome={self.nome!r}, pode_receber={self.pode_receber!r})"


# classe Dispositivos
class Dispositivo():
    def __init__(self, id_dispositivo: int, nome_dispositivo: str):
        self._id_dispositivo: Final[int] = id_dispositivo
        self.nome_dispositivo = nome_dispositivo

    @property
    def id_dispositivo(self) -> int:
        return self._id_dispositivo

    def to_dict(self) -> dict:
        return {
            "id_dispositivo": self.id_dispositivo,
            "nome_dispositivo": self.nome_dispositivo,
        }

    def __repr__(self):
        return f"{type(self).__name__}(id={self.id_dispositivo!r},nome={self.nome_dispositivo!r})"


# classe Alarme
class Alarme():
    def __init__(self, tipo: str, severidade: str):
        self._tipo: Final[str] = tipo
        self.severidade = severidade

    @property
    def tipo(self) -> str:
        return self._tipo

    def to_dict(self) -> dict:
        return {
            "tipo": self.tipo,
            "severidade": self.severidade,
        }

    def __repr__(self):
        return f"{type(self).__name__}(tipo={self.tipo!r}, severidade={self.severidade!r})"


# classe Ocorrencia_Alarme
class OcorrenciaAlarme():
    def __init__(
        self,
        tipo: str,
        id_dispositivo: int,
        comeco: str,
        fim: str,
        duracao: str,
        id_ocorrencia: int = None,
    ):
        self._id_ocorrencia: Final[int] = id_ocorrencia
        self.tipo = tipo
        self.id_dispositivo = id_dispositivo
        self.comeco = comeco
        self.fim = fim
        self.duracao = duracao

    @property
    def id_ocorrencia(self) -> int:
        return self._id_ocorrencia

    def to_dict(self) -> dict:
        return {
            "id_ocorrencia": self.id_ocorrencia,
            "tipo": self.tipo,
            "id_dispositivo": self.id_dispositivo,
            "comeco_alarme": self.comeco,
            "fim_alarme": self.fim,
            "duracao_alarme": self.duracao,
        }

    def __repr__(self):
        return (
            f"{type(self).__name__}(id_ocorrencia={self.id_ocorrencia!r}, tipo={self.tipo!r}, "
            f"id_dispositivo={self.id_dispositivo!r}, comeco={self.comeco!r}, "
            f"fim={self.fim!r}, duracao={self.duracao!r})"
        )

# classe Notificacao_Alarme
class NotificacaoAlarme():
    def __init__(self, id_ocorrencia: int, email: str, enviou: bool):
        self._id_ocorrencia: Final[int] = id_ocorrencia
        self._email: Final[str] = email
        self.enviou = bool(enviou)

    @property
    def id_ocorrencia(self) -> int:
        return self._id_ocorrencia

    @property
    def email(self) -> str:
        return self._email

    def to_dict(self) -> dict:
        return {
            "id_ocorrencia": self.id_ocorrencia,
            "email_alarme": self.email,
            "enviou_alarme": bool(self.enviou),
        }

    def __repr__(self):
        return (
            f"{type(self).__name__}(id_ocorrencia={self.id_ocorrencia!r}, "
            f"email={self.email!r}, enviou={self.enviou!r})"
        )


# classe Status_Dispositivo
class StatusDispositivo():
    def __init__(self, temperatura: float, umidade: float, status_porta: bool, status_energia: bool, tempo: str, id_dispositivo: int, id_status: int = None):
        self._id_status: Final[int] = id_status
        self.temperatura = temperatura
        self.umidade = umidade
        self.status_porta = bool(status_porta)
        self.status_energia = bool(status_energia)
        self.tempo = tempo
        self.id_dispositivo = id_dispositivo

    @property
    def id_status(self) -> int:
        return self._id_status

    def to_dict(self) -> dict:
        return {
            "id_status": self.id_status,
            "temperatura": self.temperatura,
            "umidade": self.umidade,
            "status_porta": bool(self.status_porta),
            "status_energia": bool(self.status_energia),
            "tempo": self.tempo,
            "id_dispositivo": self.id_dispositivo
        }

    def __repr__(self):
        return f"{type(self).__name__}(id_status={self.id_status!r}, temperatura={self.temperatura!r}, umidade={self.umidade!r}, status_porta={self.status_porta!r}, status_energia={self.status_energia!r}, tempo={self.tempo!r}, id_dispositivo={self.id_dispositivo!r})"