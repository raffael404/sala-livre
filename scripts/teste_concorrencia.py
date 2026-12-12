"""Demonstra a R1 sob concorrência: N usuários diferentes tentam reservar,
ao mesmo tempo, a mesma sala no mesmo horário. Apenas uma reserva deve ser criada.

Uso (com a API rodando):
    uv run python scripts/teste_concorrencia.py SALA_ID [--n 10] [--url http://127.0.0.1:8000]
"""

import argparse
import json
import threading
import urllib.error
import urllib.request
import uuid
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

FUSO = ZoneInfo("America/Sao_Paulo")


def post(url: str, corpo: dict, token: str | None = None) -> tuple[int, dict]:
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    requisicao = urllib.request.Request(url, json.dumps(corpo).encode(), headers, method="POST")
    try:
        with urllib.request.urlopen(requisicao) as resposta:
            return resposta.status, json.load(resposta)
    except urllib.error.HTTPError as erro:
        return erro.code, json.load(erro)


def criar_usuario_temporario(url: str) -> str:
    email = f"concorrencia-{uuid.uuid4().hex[:8]}@exemplo.com"
    credenciais = {"email": email, "senha": "senha-de-teste"}
    status, resposta = post(
        f"{url}/auth/registro", {"nome": "Teste de concorrência", **credenciais}
    )
    if status != 201:
        raise SystemExit(f"Falha ao criar usuário de teste: {status} {resposta}")
    _, login = post(f"{url}/auth/login", credenciais)
    return login["access_token"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("sala_id", type=int)
    parser.add_argument("--n", type=int, default=10)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    args = parser.parse_args()

    tokens = [criar_usuario_temporario(args.url) for _ in range(args.n)]

    amanha = datetime.now(FUSO).date() + timedelta(days=1)
    inicio = datetime(amanha.year, amanha.month, amanha.day, 10, tzinfo=FUSO)
    corpo = {
        "sala_id": args.sala_id,
        "inicio": inicio.isoformat(),
        "fim": (inicio + timedelta(hours=1)).isoformat(),
    }

    largada = threading.Barrier(args.n)

    def reservar(token: str) -> tuple[int, str]:
        largada.wait()
        status, resposta = post(f"{args.url}/reservas", corpo, token)
        return status, resposta.get("mensagem", "reserva criada")

    with ThreadPoolExecutor(max_workers=args.n) as executor:
        resultados = Counter(executor.map(reservar, tokens))

    print(f"{args.n} usuários reservando a sala {args.sala_id} em {corpo['inicio']}:")
    for (status, mensagem), quantidade in sorted(resultados.items()):
        print(f"  {quantidade}x HTTP {status}: {mensagem}")


if __name__ == "__main__":
    main()
