from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from sala_livre.core.exceptions import ErroAplicacao
from sala_livre.schemas.erro import DetalheErro, ErroResponse

CODIGOS_HTTP = {
    status.HTTP_404_NOT_FOUND: ("nao_encontrado", "Recurso não encontrado"),
    status.HTTP_405_METHOD_NOT_ALLOWED: ("metodo_nao_permitido", "Método HTTP não permitido"),
}


def _resposta(
    status_code: int,
    codigo: str,
    mensagem: str,
    detalhes: list[DetalheErro] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    corpo = ErroResponse(codigo=codigo, mensagem=mensagem, detalhes=detalhes or [])
    return JSONResponse(status_code=status_code, content=corpo.model_dump(), headers=headers)


def _mensagem(item: dict[str, Any]) -> str:
    # Erros dos nossos validators (ValueError) chegam como "Value error, <mensagem>"
    erro_original = item.get("ctx", {}).get("error")
    if item["type"] == "value_error" and isinstance(erro_original, ValueError):
        return str(erro_original)
    return item["msg"]


def tratar_erro_aplicacao(request: Request, erro: ErroAplicacao) -> JSONResponse:
    headers = {"WWW-Authenticate": "Bearer"} if erro.status_code == 401 else None
    return _resposta(erro.status_code, erro.codigo, erro.mensagem, headers=headers)


def tratar_erro_validacao(request: Request, erro: RequestValidationError) -> JSONResponse:
    erros = erro.errors()
    if any(item["type"] == "json_invalid" for item in erros):
        return _resposta(
            status.HTTP_400_BAD_REQUEST,
            "json_invalido",
            "O corpo da requisição não é um JSON válido",
        )

    detalhes = [
        DetalheErro(campo=".".join(str(parte) for parte in item["loc"]), mensagem=_mensagem(item))
        for item in erros
    ]
    return _resposta(
        status.HTTP_422_UNPROCESSABLE_CONTENT, "validacao", "Dados de entrada inválidos", detalhes
    )


def tratar_erro_http(request: Request, erro: StarletteHTTPException) -> JSONResponse:
    codigo, mensagem = CODIGOS_HTTP.get(erro.status_code, ("erro_http", str(erro.detail)))
    return _resposta(erro.status_code, codigo, mensagem, headers=erro.headers)


def tratar_erro_inesperado(request: Request, erro: Exception) -> JSONResponse:
    return _resposta(
        status.HTTP_500_INTERNAL_SERVER_ERROR, "erro_interno", "Erro interno do servidor"
    )


def registrar_tratadores(app: FastAPI) -> None:
    app.add_exception_handler(ErroAplicacao, tratar_erro_aplicacao)
    app.add_exception_handler(RequestValidationError, tratar_erro_validacao)
    app.add_exception_handler(StarletteHTTPException, tratar_erro_http)
    app.add_exception_handler(Exception, tratar_erro_inesperado)
