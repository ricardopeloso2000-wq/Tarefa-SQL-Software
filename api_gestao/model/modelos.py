from dataclasses import dataclass
from typing import Optional


@dataclass
class Usuario:
    email: str
    nome: str
    pode_receber: bool
    senha_hash: str
    perfil: str = "operador"

    def to_dict(self):
        return {
            "email": self.email,
            "nome": self.nome,
            "pode_receber": self.pode_receber,
            "perfil": self.perfil,
        }


@dataclass
class Dispositivo:
    id_dispositivo: int
    nome_dispositivo: str

    def to_dict(self):
        return {
            "id_dispositivo": self.id_dispositivo,
            "nome_dispositivo": self.nome_dispositivo,
        }


@dataclass
class StatusDispositivo:
    temperatura: float
    umidade: float
    status_porta: bool
    status_energia: bool
    tempo: str
    id_dispositivo: int
    id_status: Optional[int] = None

    def to_dict(self):
        dados = {
            "temperatura": self.temperatura,
            "umidade": self.umidade,
            "status_porta": self.status_porta,
            "status_energia": self.status_energia,
            "tempo": self.tempo,
            "id_dispositivo": self.id_dispositivo,
        }
        if self.id_status is not None:
            dados["id_status"] = self.id_status
        return dados


@dataclass
class Alarme:
    tipo: str
    severidade: str

    def to_dict(self):
        return {
            "tipo": self.tipo,
            "severidade": self.severidade,
        }


@dataclass
class OcorrenciaAlarme:
    tipo: str
    id_dispositivo: int
    comeco: str
    fim: str
    duracao: str
    id_ocorrencia: Optional[int] = None

    def to_dict(self):
        dados = {
            "tipo": self.tipo,
            "id_dispositivo": self.id_dispositivo,
            "comeco": self.comeco,
            "fim": self.fim,
            "duracao": self.duracao,
        }
        if self.id_ocorrencia is not None:
            dados["id_ocorrencia"] = self.id_ocorrencia
        return dados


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