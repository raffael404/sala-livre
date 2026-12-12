"""Funções de apoio compartilhadas pelos testes de integração."""

from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from sala_livre.core.security import criar_token
from sala_livre.models.sala import Sala
from sala_livre.models.usuario import Papel
from sala_livre.schemas.usuario import RegistroRequest
from sala_livre.services import auth_service

FUSO = ZoneInfo("America/Sao_Paulo")

# Quarta-feira, 10/03/2027, 09:00 no horário de Brasília. É o "agora" de todos os testes.
AGORA = datetime(2027, 3, 10, 9, 0, tzinfo=FUSO)

SENHA = "senha-de-teste"


def em(dia: int, hora: int, minuto: int = 0) -> datetime:
    """Um instante em março de 2027, no fuso da empresa."""
    return datetime(2027, 3, dia, hora, minuto, tzinfo=FUSO)


def criar_usuario(session: Session, email: str, papel: Papel = Papel.USER) -> dict[str, str]:
    """Cria um usuário direto pelo service e devolve o cabeçalho de autenticação dele."""
    dados = RegistroRequest(nome=email.split("@")[0], email=email, senha=SENHA)
    usuario = auth_service.registrar(session, dados, papel=papel)
    return {"Authorization": f"Bearer {criar_token(usuario.id)}"}


def criar_sala(session: Session, nome: str = "Sala 1", ativa: bool = True) -> Sala:
    sala = Sala(nome=nome, capacidade=6, localizacao="1º andar", ativa=ativa)
    session.add(sala)
    session.commit()
    return sala


def reservar(
    client: TestClient, headers: dict[str, str], sala_id: int, inicio: datetime, fim: datetime
):
    corpo = {"sala_id": sala_id, "inicio": inicio.isoformat(), "fim": fim.isoformat()}
    return client.post("/reservas", json=corpo, headers=headers)
