from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from sala_livre.api import auth, health, reservas, salas
from sala_livre.core.exceptions import ErroAplicacao

app = FastAPI(title="Sala Livre", version="0.1.0")
app.include_router(health.router)
app.include_router(auth.router)
app.include_router(salas.router)
app.include_router(reservas.router)


@app.exception_handler(ErroAplicacao)
def tratar_erro_aplicacao(request: Request, erro: ErroAplicacao) -> JSONResponse:
    headers = {"WWW-Authenticate": "Bearer"} if erro.status_code == 401 else None
    return JSONResponse(
        status_code=erro.status_code, content={"detail": erro.mensagem}, headers=headers
    )
