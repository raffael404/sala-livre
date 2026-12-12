import argparse
import getpass
import sys

from pydantic import ValidationError

from sala_livre.core.database import SessionLocal
from sala_livre.core.exceptions import ConflitoError
from sala_livre.models.usuario import Papel
from sala_livre.schemas.sala import SalaCreate
from sala_livre.schemas.usuario import RegistroRequest
from sala_livre.services import auth_service, sala_service


def criar_admin(nome: str, email: str) -> None:
    senha = getpass.getpass("Senha do administrador: ")
    try:
        dados = RegistroRequest(nome=nome, email=email, senha=senha)
    except ValidationError as erro:
        sys.exit(f"Dados inválidos:\n{erro}")

    with SessionLocal() as session:
        try:
            admin = auth_service.registrar(session, dados, papel=Papel.ADMIN)
        except ConflitoError as erro:
            sys.exit(erro.mensagem)
    print(f"Administrador criado: {admin.email} (id {admin.id})")


USUARIOS_EXEMPLO = [
    ("Administrador", "admin@exemplo.com", "admin12345", Papel.ADMIN),
    ("Usuária Exemplo", "usuario@exemplo.com", "usuario123", Papel.USER),
]
SALAS_EXEMPLO = [
    ("Sala Ipê", 6, "1º andar"),
    ("Sala Jatobá", 12, "2º andar"),
    ("Auditório", 40, "Térreo"),
]


def popular_dados_de_exemplo() -> None:
    """Cria usuários e salas de exemplo. Pode ser executado mais de uma vez sem duplicar dados."""
    with SessionLocal() as session:
        for nome, email, senha, papel in USUARIOS_EXEMPLO:
            dados = RegistroRequest(nome=nome, email=email, senha=senha)
            try:
                auth_service.registrar(session, dados, papel=papel)
                print(f"Usuário criado: {email} / senha {senha} ({papel})")
            except ConflitoError:
                print(f"Usuário já existe: {email}")

        for nome, capacidade, localizacao in SALAS_EXEMPLO:
            try:
                sala_service.criar(
                    session, SalaCreate(nome=nome, capacidade=capacidade, localizacao=localizacao)
                )
                print(f"Sala criada: {nome}")
            except ConflitoError:
                print(f"Sala já existe: {nome}")


def main() -> None:
    parser = argparse.ArgumentParser(prog="sala-livre", description="Comandos administrativos")
    subcomandos = parser.add_subparsers(dest="comando", required=True)

    parser_admin = subcomandos.add_parser("criar-admin", help="Cria um usuário administrador")
    parser_admin.add_argument("--nome", required=True)
    parser_admin.add_argument("--email", required=True)

    subcomandos.add_parser("seed", help="Cria usuários e salas de exemplo")

    args = parser.parse_args()
    if args.comando == "criar-admin":
        criar_admin(args.nome, args.email)
    elif args.comando == "seed":
        popular_dados_de_exemplo()


if __name__ == "__main__":
    main()
