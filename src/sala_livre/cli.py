import argparse
import getpass
import sys

from pydantic import ValidationError

from sala_livre.core.database import SessionLocal
from sala_livre.core.exceptions import ConflitoError
from sala_livre.models.usuario import Papel
from sala_livre.schemas.usuario import RegistroRequest
from sala_livre.services import auth_service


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


def main() -> None:
    parser = argparse.ArgumentParser(prog="sala-livre", description="Comandos administrativos")
    subcomandos = parser.add_subparsers(dest="comando", required=True)

    parser_admin = subcomandos.add_parser("criar-admin", help="Cria um usuário administrador")
    parser_admin.add_argument("--nome", required=True)
    parser_admin.add_argument("--email", required=True)

    args = parser.parse_args()
    if args.comando == "criar-admin":
        criar_admin(args.nome, args.email)


if __name__ == "__main__":
    main()
