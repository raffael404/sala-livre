from typing import Any

from pydantic import BaseModel


class DetalheErro(BaseModel):
    campo: str
    mensagem: str


class ErroResponse(BaseModel):
    codigo: str
    mensagem: str
    detalhes: list[DetalheErro] = []


def respostas_erro(*status_codes: int) -> dict[int | str, dict[str, Any]]:
    return {status_code: {"model": ErroResponse} for status_code in status_codes}
