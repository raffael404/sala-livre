from fastapi import FastAPI
from fastapi.testclient import TestClient

from sala_livre.api.erros import registrar_tratadores
from sala_livre.main import app

client = TestClient(app)


def test_rota_inexistente_retorna_404_padronizado() -> None:
    response = client.get("/nao-existe")

    assert response.status_code == 404
    assert response.json() == {
        "codigo": "nao_encontrado",
        "mensagem": "Recurso não encontrado",
        "detalhes": [],
    }


def test_metodo_nao_permitido_retorna_405_padronizado() -> None:
    response = client.delete("/health")

    assert response.status_code == 405
    assert response.json()["codigo"] == "metodo_nao_permitido"
    assert response.headers["allow"] == "GET"


def test_json_malformado_retorna_400() -> None:
    response = client.post(
        "/auth/registro", content=b'{"nome": ', headers={"Content-Type": "application/json"}
    )

    assert response.status_code == 400
    assert response.json()["codigo"] == "json_invalido"


def test_erro_de_validacao_lista_os_campos_invalidos() -> None:
    response = client.post("/auth/registro", json={"nome": "Ana", "email": "invalido"})

    assert response.status_code == 422
    corpo = response.json()
    assert corpo["codigo"] == "validacao"
    campos = [detalhe["campo"] for detalhe in corpo["detalhes"]]
    assert campos == ["body.email", "body.senha"]


def test_erro_de_validator_proprio_vem_sem_prefixo_do_pydantic() -> None:
    senha_longa = "á" * 40  # 80 bytes em UTF-8

    response = client.post(
        "/auth/registro", json={"nome": "Ana", "email": "ana@exemplo.com", "senha": senha_longa}
    )

    assert response.status_code == 422
    assert response.json()["detalhes"] == [
        {"campo": "body.senha", "mensagem": "A senha deve ter no máximo 72 bytes"}
    ]


def test_erro_de_aplicacao_usa_o_codigo_da_excecao() -> None:
    response = client.get("/auth/me")

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert response.json() == {
        "codigo": "nao_autenticado",
        "mensagem": "Token de acesso ausente",
        "detalhes": [],
    }


def test_erro_inesperado_retorna_500_sem_vazar_detalhes() -> None:
    app_teste = FastAPI()
    registrar_tratadores(app_teste)

    @app_teste.get("/quebra")
    def quebra() -> None:
        raise RuntimeError("senha do banco: 123")

    response = TestClient(app_teste, raise_server_exceptions=False).get("/quebra")

    assert response.status_code == 500
    assert response.json() == {
        "codigo": "erro_interno",
        "mensagem": "Erro interno do servidor",
        "detalhes": [],
    }
