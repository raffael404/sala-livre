from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from sala_livre.core.security import BCRYPT_LIMITE_BYTES
from sala_livre.models.usuario import Papel


class RegistroRequest(BaseModel):
    nome: str = Field(min_length=1, max_length=100)
    email: EmailStr = Field(max_length=255)
    senha: str = Field(min_length=8)

    @field_validator("senha")
    @classmethod
    def senha_cabe_no_bcrypt(cls, senha: str) -> str:
        if len(senha.encode()) > BCRYPT_LIMITE_BYTES:
            raise ValueError(f"A senha deve ter no máximo {BCRYPT_LIMITE_BYTES} bytes")
        return senha


class LoginRequest(BaseModel):
    email: EmailStr
    senha: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UsuarioResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str
    email: str
    papel: Papel
