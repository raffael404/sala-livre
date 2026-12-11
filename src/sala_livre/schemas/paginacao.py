from math import ceil

from pydantic import BaseModel, Field, computed_field


class PaginacaoParams(BaseModel):
    pagina: int = Field(default=1, ge=1)
    tamanho: int = Field(default=20, ge=1, le=100)

    @property
    def offset(self) -> int:
        return (self.pagina - 1) * self.tamanho


class Pagina[T](BaseModel):
    itens: list[T]
    total: int
    pagina: int
    tamanho: int

    @computed_field
    @property
    def total_paginas(self) -> int:
        return ceil(self.total / self.tamanho)
