from datetime import datetime

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from sala_livre.models.reserva import StatusReserva


class ReservaCreate(BaseModel):
    sala_id: int = Field(gt=0)
    inicio: AwareDatetime
    fim: AwareDatetime


class ReservaFiltros(BaseModel):
    sala_id: int | None = None
    usuario_id: int | None = None
    de: AwareDatetime | None = None
    ate: AwareDatetime | None = None


class ReservaResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sala_id: int
    usuario_id: int
    inicio: datetime
    fim: datetime
    status: StatusReserva
    criada_em: datetime
    cancelada_em: datetime | None
