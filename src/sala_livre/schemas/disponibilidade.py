from datetime import date, datetime

from pydantic import BaseModel, ConfigDict


class IntervaloResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    inicio: datetime
    fim: datetime


class DisponibilidadeResponse(BaseModel):
    sala_id: int
    data: date
    intervalos_livres: list[IntervaloResponse]
