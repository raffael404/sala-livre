from fastapi import FastAPI

from sala_livre.api import health

app = FastAPI(title="Sala Livre", version="0.1.0")
app.include_router(health.router)
