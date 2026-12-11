from dataclasses import dataclass


@dataclass
class Usuario:
    email: str
    nome: str
    pode_receber: bool
    senha_hash: str
    perfil: str = "operador"


@dataclass
class NotificacaoAlarme:
    id_ocorrencia: int
    email: str
    enviou: bool

    def to_dict(self):
        return {
            "id_ocorrencia": self.id_ocorrencia,
            "email": self.email,
            "enviou": self.enviou,
        }