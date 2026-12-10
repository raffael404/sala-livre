from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, String, func, true
from sqlalchemy.orm import Mapped, mapped_column

from sala_livre.core.database import Base


class Sala(Base):
    __tablename__ = "salas"
    __table_args__ = (CheckConstraint("capacidade > 0", name="capacidade_positiva"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(100), unique=True)
    capacidade: Mapped[int]
    localizacao: Mapped[str] = mapped_column(String(100))
    ativa: Mapped[bool] = mapped_column(server_default=true())
    criada_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )