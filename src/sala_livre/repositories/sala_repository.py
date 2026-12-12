from sqlalchemy import func, select
from sqlalchemy.orm import Session

from sala_livre.models.sala import Sala


def buscar_por_id(session: Session, sala_id: int) -> Sala | None:
    return session.get(Sala, sala_id)


def listar(
    session: Session, *, ativa: bool | None, offset: int, limite: int
) -> tuple[list[Sala], int]:
    consulta = select(Sala)
    if ativa is not None:
        consulta = consulta.where(Sala.ativa == ativa)

    total = session.scalar(select(func.count()).select_from(consulta.subquery()))
    salas = session.scalars(consulta.order_by(Sala.id).offset(offset).limit(limite)).all()
    return list(salas), total
