from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from sala_livre.models.reserva import Reserva, StatusReserva


def buscar_por_id(session: Session, reserva_id: int) -> Reserva | None:
    return session.get(Reserva, reserva_id)


def contar_futuras_ativas(session: Session, usuario_id: int, agora: datetime) -> int:
    consulta = select(func.count()).where(
        Reserva.usuario_id == usuario_id,
        Reserva.status == StatusReserva.ATIVA,
        Reserva.inicio > agora,
    )
    return session.scalar(consulta)


def listar(
    session: Session,
    *,
    sala_id: int | None,
    usuario_id: int | None,
    de: datetime | None,
    ate: datetime | None,
    offset: int,
    limite: int,
) -> tuple[list[Reserva], int]:
    consulta = select(Reserva)
    if sala_id is not None:
        consulta = consulta.where(Reserva.sala_id == sala_id)
    if usuario_id is not None:
        consulta = consulta.where(Reserva.usuario_id == usuario_id)
    if de is not None:
        consulta = consulta.where(Reserva.fim > de)
    if ate is not None:
        consulta = consulta.where(Reserva.inicio < ate)

    total = session.scalar(select(func.count()).select_from(consulta.subquery()))
    reservas = session.scalars(
        consulta.order_by(Reserva.inicio, Reserva.id).offset(offset).limit(limite)
    ).all()
    return list(reservas), total


def listar_ativas_no_periodo(
    session: Session, sala_id: int, inicio: datetime, fim: datetime
) -> list[Reserva]:
    consulta = select(Reserva).where(
        Reserva.sala_id == sala_id,
        Reserva.status == StatusReserva.ATIVA,
        Reserva.inicio < fim,
        Reserva.fim > inicio,
    )
    return list(session.scalars(consulta.order_by(Reserva.inicio)).all())
