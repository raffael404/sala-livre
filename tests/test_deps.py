import pytest

from sala_livre.api.deps import exigir_admin
from sala_livre.core.exceptions import ProibidoError
from sala_livre.models.usuario import Papel, Usuario


def test_exigir_admin_aceita_admin() -> None:
    admin = Usuario(papel=Papel.ADMIN)

    assert exigir_admin(admin) is admin


def test_exigir_admin_rejeita_usuario_comum() -> None:
    usuario = Usuario(papel=Papel.USER)

    with pytest.raises(ProibidoError):
        exigir_admin(usuario)
