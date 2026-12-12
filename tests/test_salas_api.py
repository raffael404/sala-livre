from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from sala_livre.models.usuario import Papel
from tests.apoio import criar_sala, criar_usuario

NOVA_SALA = {"nome": "Sala Azul", "capacidade": 8, "localizacao": "2º andar"}


def test_listar_salas_exige_autenticacao(client: TestClient) -> None:
    assert client.get("/salas").status_code == 401


def test_usuario_comum_lista_mas_nao_cria_salas(client: TestClient, session: Session) -> None:
    ana = criar_usuario(session, "ana@exemplo.com")

    assert client.get("/salas", headers=ana).status_code == 200
    assert client.post("/salas", json=NOVA_SALA, headers=ana).status_code == 403


def test_admin_cria_sala(client: TestClient, session: Session) -> None:
    admin = criar_usuario(session, "admin@exemplo.com", Papel.ADMIN)

    response = client.post("/salas", json=NOVA_SALA, headers=admin)

    assert response.status_code == 201
    assert response.json() == {"id": 1, **NOVA_SALA, "ativa": True}


def test_nome_de_sala_duplicado_e_rejeitado(client: TestClient, session: Session) -> None:
    admin = criar_usuario(session, "admin@exemplo.com", Papel.ADMIN)
    client.post("/salas", json=NOVA_SALA, headers=admin)

    response = client.post("/salas", json=NOVA_SALA, headers=admin)

    assert response.status_code == 409


def test_capacidade_invalida_e_rejeitada(client: TestClient, session: Session) -> None:
    admin = criar_usuario(session, "admin@exemplo.com", Papel.ADMIN)

    response = client.post("/salas", json={**NOVA_SALA, "capacidade": 0}, headers=admin)

    assert response.status_code == 422
    assert response.json()["detalhes"][0]["campo"] == "body.capacidade"


def test_admin_edita_e_desativa_sala(client: TestClient, session: Session) -> None:
    admin = criar_usuario(session, "admin@exemplo.com", Papel.ADMIN)
    sala = criar_sala(session)

    response = client.patch(
        f"/salas/{sala.id}", json={"capacidade": 10, "ativa": False}, headers=admin
    )

    assert response.status_code == 200
    assert response.json()["capacidade"] == 10
    assert response.json()["ativa"] is False


def test_filtro_por_salas_ativas_e_inativas(client: TestClient, session: Session) -> None:
    ana = criar_usuario(session, "ana@exemplo.com")
    criar_sala(session, "Ativa")
    criar_sala(session, "Inativa", ativa=False)

    def nomes(ativa: bool) -> list[str]:
        corpo = client.get("/salas", params={"ativa": ativa}, headers=ana).json()
        return [sala["nome"] for sala in corpo["itens"]]

    assert nomes(True) == ["Ativa"]
    assert nomes(False) == ["Inativa"]


def test_sala_inexistente_retorna_404(client: TestClient, session: Session) -> None:
    ana = criar_usuario(session, "ana@exemplo.com")

    assert client.get("/salas/999", headers=ana).status_code == 404
