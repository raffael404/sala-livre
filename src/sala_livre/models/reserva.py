from datetime import datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey, func, text
from sqlalchemy.dialects.postgresql import ExcludeConstraint
from sqlalchemy.orm import Mapped, mapped_column

from sala_livre.core.database import Base


class StatusReserva(StrEnum):
    ATIVA = "ativa"
    CANCELADA = "cancelada"


class Reserva(Base):
    __tablename__ = "reservas"
    __table_args__ = (
        CheckConstraint("fim > inicio", name="fim_depois_do_inicio"),
        ExcludeConstraint(
            ("sala_id", "="),
            (func.tstzrange(text("inicio"), text("fim"), "[)"), "&&"),
            using="gist",
            where=text("status = 'ativa'"),
            name="ex_reservas_sem_sobreposicao",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    sala_id: Mapped[int] = mapped_column(ForeignKey("salas.id"), index=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), index=True)
    inicio: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    fim: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[StatusReserva] = mapped_column(
        Enum(
            StatusReserva,
            name="status_reserva",
            values_callable=lambda enum: [membro.value for membro in enum],
        ),
        server_default=StatusReserva.ATIVA.value,
    )
    criada_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    cancelada_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
