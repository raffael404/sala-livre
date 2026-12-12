from fastapi import FastAPI

from sala_livre.api import auth, health, reservas, salas
from sala_livre.api.erros import registrar_tratadores

app = FastAPI(title="Sala Livre", version="0.1.0")
app.include_router(health.router)
app.include_router(auth.router)
app.include_router(salas.router)
app.include_router(reservas.router)
registrar_tratadores(app)
