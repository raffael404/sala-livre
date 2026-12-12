import os

# Precisa vir antes de qualquer import de sala_livre: as Settings são lidas na importação.
# Os testes usam um banco separado (sala_livre_test) para nunca apagar dados de desenvolvimento.
os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://sala_livre:sala_livre@localhost:5432/sala_livre_test",
)
os.environ.setdefault("JWT_SECRET", "segredo-usado-apenas-nos-testes-automatizados")

from collections.abc import Iterator  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, make_url, text  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from sala_livre.core import relogio  # noqa: E402
from sala_livre.core.config import settings  # noqa: E402
from sala_livre.core.database import SessionLocal, engine  # noqa: E402
from sala_livre.main import app  # noqa: E402
from tests.apoio import AGORA  # noqa: E402

RAIZ_DO_PROJETO = Path(__file__).parent.parent


def _criar_banco_de_teste_se_nao_existir() -> None:
    url = make_url(settings.database_url)
    servidor = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with servidor.connect() as conexao:
        existe = conexao.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = :nome"), {"nome": url.database}
        )
        if not existe:
            conexao.execute(text(f'CREATE DATABASE "{url.database}"'))
    servidor.dispose()


@pytest.fixture(scope="session")
def banco() -> None:
    """Cria o banco de teste e aplica as migrations (as mesmas de produção) uma vez por execução."""
    _criar_banco_de_teste_se_nao_existir()
    command.upgrade(Config(RAIZ_DO_PROJETO / "alembic.ini"), "head")


@pytest.fixture
def session(banco: None) -> Iterator[Session]:
    """Sessão com o banco limpo: cada teste começa sem dados."""
    with engine.begin() as conexao:
        conexao.execute(text("TRUNCATE reservas, salas, usuarios RESTART IDENTITY CASCADE"))
    with SessionLocal() as sessao:
        yield sessao


@pytest.fixture
def relogio_fixo(monkeypatch: pytest.MonkeyPatch) -> None:
    """Congela o "agora" da aplicação em AGORA, para que os testes não dependam da data real."""
    monkeypatch.setattr(relogio, "agora", lambda: AGORA)


@pytest.fixture
def client(session: Session, relogio_fixo: None) -> TestClient:
    return TestClient(app)
