from datetime import UTC, datetime, timedelta

import bcrypt
import jwt

from sala_livre.core.config import settings

BCRYPT_LIMITE_BYTES = 72


def gerar_hash_senha(senha: str) -> str:
    return bcrypt.hashpw(senha.encode(), bcrypt.gensalt()).decode()


def verificar_senha(senha: str, senha_hash: str) -> bool:
    senha_bytes = senha.encode()
    if len(senha_bytes) > BCRYPT_LIMITE_BYTES:
        return False
    return bcrypt.checkpw(senha_bytes, senha_hash.encode())


def criar_token(usuario_id: int) -> str:
    agora = datetime.now(UTC)
    payload = {
        "sub": str(usuario_id),
        "iat": agora,
        "exp": agora + timedelta(minutes=settings.jwt_expiracao_minutos),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algoritmo)


def ler_usuario_id_do_token(token: str) -> int | None:
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algoritmo])
    except jwt.InvalidTokenError:
        return None
    return int(payload["sub"])
