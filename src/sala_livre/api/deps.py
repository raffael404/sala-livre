from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from sala_livre.core.database import get_session
from sala_livre.core.exceptions import NaoAutenticadoError, ProibidoError
from sala_livre.core.security import ler_usuario_id_do_token
from sala_livre.models.usuario import Usuario, Papel
from sala_livre.repositories import usuario_repository

SessionDep = Annotated[Session, Depends(get_session)]

bearer = HTTPBearer(auto_error=False)


def get_usuario_atual(
    session: SessionDep,
    credenciais: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> Usuario:
    if credenciais is None:
        raise NaoAutenticadoError("Token de acesso ausente")

    usuario_id = ler_usuario_id_do_token(credenciais.credentials)
    if usuario_id is None:
        raise NaoAutenticadoError("Token inválido ou expirado")

    usuario = usuario_repository.buscar_por_id(session, usuario_id)
    if usuario is None:
        raise NaoAutenticadoError("Token inválido ou expirado")
    return usuario


UsuarioAtual = Annotated[Usuario, Depends(get_usuario_atual)]

def exigir_admin(
    usuario: UsuarioAtual
) -> Usuario:
    if usuario.papel != Papel.ADMIN:
        raise ProibidoError("Acesso restrito a administradores")
    return usuario

AdminAtual = Annotated[Usuario, Depends(exigir_admin)]