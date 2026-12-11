from pydantic import BaseModel, ConfigDict, Field, model_validator


class SalaCreate(BaseModel):
    nome: str = Field(min_length=1, max_length=100)
    capacidade: int = Field(gt=0)
    localizacao: str = Field(min_length=1, max_length=100)


class SalaUpdate(BaseModel):
    nome: str | None = Field(default=None, min_length=1, max_length=100)
    capacidade: int | None = Field(default=None, gt=0)
    localizacao: str | None = Field(default=None, min_length=1, max_length=100)
    ativa: bool | None = None

    @model_validator(mode="after")
    def campos_enviados_nao_podem_ser_nulos(self) -> "SalaUpdate":
        for campo in self.model_fields_set:
            if getattr(self, campo) is None:
                raise ValueError(f"O campo '{campo}' não pode ser nulo")
        return self


class SalaResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str
    capacidade: int
    localizacao: str
    ativa: bool
