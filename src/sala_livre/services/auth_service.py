from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from sala_livre.core.database import constraint_violada
from sala_livre.core.exceptions import ConflitoError, NaoAutenticadoError
from sala_livre.core.security import criar_token, gerar_hash_senha, verificar_senha
from sala_livre.models.usuario import Papel, Usuario
from sala_livre.repositories import usuario_repository
from sala_livre.schemas.usuario import LoginRequest, RegistroRequest


def registrar(session: Session, dados: RegistroRequest, papel: Papel = Papel.USER) -> Usuario:
    usuario = Usuario(
        nome=dados.nome,
        email=dados.email.lower(),
        senha_hash=gerar_hash_senha(dados.senha),
        papel=papel,
    )
    session.add(usuario)
    try:
        session.commit()
    except IntegrityError as erro:
        session.rollback()
        if constraint_violada(erro) == "uq_usuarios_email":
            raise ConflitoError("Já existe um usuário com este email") from erro
        raise
    session.refresh(usuario)
    return usuario


def autenticar(session: Session, dados: LoginRequest) -> str:
    usuario = usuario_repository.buscar_por_email(session, dados.email.lower())
    if usuario is None or not verificar_senha(dados.senha, usuario.senha_hash):
        raise NaoAutenticadoError("Email ou senha inválidos")
    return criar_token(usuario.id)
