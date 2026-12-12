from sqlalchemy import select
from sqlalchemy.orm import Session

from sala_livre.models.usuario import Usuario


def buscar_por_email(session: Session, email: str) -> Usuario | None:
    return session.scalars(select(Usuario).where(Usuario.email == email)).one_or_none()


def buscar_por_id(session: Session, usuario_id: int) -> Usuario | None:
    return session.get(Usuario, usuario_id)


def bloquear(session: Session, usuario_id: int) -> None:
    session.execute(select(Usuario.id).where(Usuario.id == usuario_id).with_for_update())
