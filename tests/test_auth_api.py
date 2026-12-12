from fastapi.testclient import TestClient

from tests.apoio import SENHA


def registrar(client: TestClient, email: str, **extras: str):
    corpo = {"nome": "Ana", "email": email, "senha": SENHA, **extras}
    return client.post("/auth/registro", json=corpo)


def test_registro_cria_usuario_comum_sem_expor_a_senha(client: TestClient) -> None:
    response = registrar(client, "ana@exemplo.com")

    assert response.status_code == 201
    assert response.json() == {"id": 1, "nome": "Ana", "email": "ana@exemplo.com", "papel": "user"}


def test_registro_ignora_tentativa_de_se_tornar_admin(client: TestClient) -> None:
    response = registrar(client, "ana@exemplo.com", papel="admin")

    assert response.json()["papel"] == "user"


def test_email_duplicado_ignorando_maiusculas_e_rejeitado(client: TestClient) -> None:
    registrar(client, "ana@exemplo.com")

    response = registrar(client, "ANA@exemplo.com")

    assert response.status_code == 409


def test_login_devolve_token_que_autentica_o_usuario(client: TestClient) -> None:
    registrar(client, "ana@exemplo.com")

    login = client.post("/auth/login", json={"email": "ana@exemplo.com", "senha": SENHA})
    token = login.json()["access_token"]
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert login.status_code == 200
    assert me.json()["email"] == "ana@exemplo.com"


def test_login_com_senha_errada_retorna_401(client: TestClient) -> None:
    registrar(client, "ana@exemplo.com")

    response = client.post("/auth/login", json={"email": "ana@exemplo.com", "senha": "errada!!"})

    assert response.status_code == 401
    assert response.json()["mensagem"] == "Email ou senha inválidos"


def test_login_com_email_inexistente_retorna_a_mesma_mensagem(client: TestClient) -> None:
    response = client.post("/auth/login", json={"email": "nao@exemplo.com", "senha": SENHA})

    assert response.status_code == 401
    assert response.json()["mensagem"] == "Email ou senha inválidos"


def test_token_invalido_retorna_401(client: TestClient) -> None:
    response = client.get("/auth/me", headers={"Authorization": "Bearer token-falso"})

    assert response.status_code == 401
