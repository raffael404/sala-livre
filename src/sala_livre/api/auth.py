from fastapi import APIRouter, status

from sala_livre.api.deps import SessionDep, UsuarioAtual
from sala_livre.schemas.erro import respostas_erro
from sala_livre.schemas.usuario import (
    LoginRequest,
    RegistroRequest,
    TokenResponse,
    UsuarioResponse,
)
from sala_livre.services import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/registro", status_code=status.HTTP_201_CREATED, responses=respostas_erro(409, 422))
def registrar(dados: RegistroRequest, session: SessionDep) -> UsuarioResponse:
    usuario = auth_service.registrar(session, dados)
    return UsuarioResponse.model_validate(usuario)


@router.post("/login", responses=respostas_erro(401, 422))
def login(dados: LoginRequest, session: SessionDep) -> TokenResponse:
    token = auth_service.autenticar(session, dados)
    return TokenResponse(access_token=token)


@router.get("/me", responses=respostas_erro(401))
def me(usuario: UsuarioAtual) -> UsuarioResponse:
    return UsuarioResponse.model_validate(usuario)
