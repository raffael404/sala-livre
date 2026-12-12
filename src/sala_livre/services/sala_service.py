from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from sala_livre.core.database import constraint_violada
from sala_livre.core.exceptions import ConflitoError, NaoEncontradoError
from sala_livre.models.sala import Sala
from sala_livre.repositories import sala_repository
from sala_livre.schemas.paginacao import PaginacaoParams
from sala_livre.schemas.sala import SalaCreate, SalaUpdate


def obter(session: Session, sala_id: int) -> Sala:
    sala = sala_repository.buscar_por_id(session, sala_id)
    if sala is None:
        raise NaoEncontradoError(f"Sala {sala_id} não encontrada")
    return sala


def listar(
    session: Session, paginacao: PaginacaoParams, ativa: bool | None
) -> tuple[list[Sala], int]:
    return sala_repository.listar(
        session, ativa=ativa, offset=paginacao.offset, limite=paginacao.tamanho
    )


def criar(session: Session, dados: SalaCreate) -> Sala:
    sala = Sala(**dados.model_dump())
    session.add(sala)
    _salvar(session)
    session.refresh(sala)
    return sala


def atualizar(session: Session, sala_id: int, dados: SalaUpdate) -> Sala:
    sala = obter(session, sala_id)
    for campo, valor in dados.model_dump(exclude_unset=True).items():
        setattr(sala, campo, valor)
    _salvar(session)
    return sala


def _salvar(session: Session) -> None:
    try:
        session.commit()
    except IntegrityError as erro:
        session.rollback()
        if constraint_violada(erro) == "uq_salas_nome":
            raise ConflitoError("Já existe uma sala com este nome") from erro
        raise
