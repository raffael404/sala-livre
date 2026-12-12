"""Testes de integração das reservas: HTTP → service → PostgreSQL real, regra por regra."""

from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from sala_livre.models.reserva import Reserva
from sala_livre.models.usuario import Papel
from tests.apoio import AGORA, criar_sala, criar_usuario, em, reservar


class TestR1SemSobreposicao:
    def test_reserva_sobreposta_na_mesma_sala_e_rejeitada(
        self, client: TestClient, session: Session
    ) -> None:
        sala = criar_sala(session)
        ana = criar_usuario(session, "ana@exemplo.com")
        bruno = criar_usuario(session, "bruno@exemplo.com")
        assert reservar(client, ana, sala.id, em(11, 10), em(11, 11)).status_code == 201

        response = reservar(client, bruno, sala.id, em(11, 10, 30), em(11, 11, 30))

        assert response.status_code == 409
        assert response.json()["mensagem"] == "A sala já possui uma reserva neste horário"

    def test_reservas_encostadas_sao_permitidas(self, client: TestClient, session: Session) -> None:
        sala = criar_sala(session)
        ana = criar_usuario(session, "ana@exemplo.com")

        assert reservar(client, ana, sala.id, em(11, 10), em(11, 11)).status_code == 201
        assert reservar(client, ana, sala.id, em(11, 11), em(11, 12)).status_code == 201

    def test_mesmo_horario_em_outra_sala_e_permitido(
        self, client: TestClient, session: Session
    ) -> None:
        sala_a = criar_sala(session, "Sala A")
        sala_b = criar_sala(session, "Sala B")
        ana = criar_usuario(session, "ana@exemplo.com")

        assert reservar(client, ana, sala_a.id, em(11, 10), em(11, 11)).status_code == 201
        assert reservar(client, ana, sala_b.id, em(11, 10), em(11, 11)).status_code == 201

    def test_reserva_cancelada_libera_o_horario(self, client: TestClient, session: Session) -> None:
        sala = criar_sala(session)
        ana = criar_usuario(session, "ana@exemplo.com")
        bruno = criar_usuario(session, "bruno@exemplo.com")
        reserva = reservar(client, ana, sala.id, em(11, 10), em(11, 11)).json()
        client.post(f"/reservas/{reserva['id']}/cancelar", headers=ana)

        response = reservar(client, bruno, sala.id, em(11, 10), em(11, 11))

        assert response.status_code == 201


class TestR2HorarioNoPassado:
    def test_reserva_no_passado_e_rejeitada(self, client: TestClient, session: Session) -> None:
        sala = criar_sala(session)
        ana = criar_usuario(session, "ana@exemplo.com")

        response = reservar(client, ana, sala.id, AGORA - timedelta(hours=1), AGORA)

        assert response.status_code == 422
        assert response.json()["codigo"] == "regra_de_negocio"

    def test_reserva_mais_tarde_no_mesmo_dia_e_aceita(
        self, client: TestClient, session: Session
    ) -> None:
        sala = criar_sala(session)
        ana = criar_usuario(session, "ana@exemplo.com")

        response = reservar(
            client, ana, sala.id, AGORA + timedelta(hours=1), AGORA + timedelta(hours=2)
        )

        assert response.status_code == 201


class TestR3Duracao:
    def test_reserva_curta_demais_e_rejeitada(self, client: TestClient, session: Session) -> None:
        sala = criar_sala(session)
        ana = criar_usuario(session, "ana@exemplo.com")

        response = reservar(client, ana, sala.id, em(11, 10), em(11, 10, 29))

        assert response.status_code == 422

    def test_reserva_longa_demais_e_rejeitada(self, client: TestClient, session: Session) -> None:
        sala = criar_sala(session)
        ana = criar_usuario(session, "ana@exemplo.com")

        response = reservar(client, ana, sala.id, em(11, 10), em(11, 14, 1))

        assert response.status_code == 422

    def test_reserva_de_exatamente_4_horas_e_aceita(
        self, client: TestClient, session: Session
    ) -> None:
        sala = criar_sala(session)
        ana = criar_usuario(session, "ana@exemplo.com")

        assert reservar(client, ana, sala.id, em(11, 10), em(11, 14)).status_code == 201


class TestR4HorarioDeFuncionamento:
    def test_reserva_antes_das_07h_e_rejeitada(self, client: TestClient, session: Session) -> None:
        sala = criar_sala(session)
        ana = criar_usuario(session, "ana@exemplo.com")

        response = reservar(client, ana, sala.id, em(11, 6, 30), em(11, 7, 30))

        assert response.status_code == 422

    def test_reserva_depois_das_20h_e_rejeitada(self, client: TestClient, session: Session) -> None:
        sala = criar_sala(session)
        ana = criar_usuario(session, "ana@exemplo.com")

        response = reservar(client, ana, sala.id, em(11, 19, 30), em(11, 20, 30))

        assert response.status_code == 422

    def test_reserva_ocupando_a_janela_ate_as_20h_e_aceita(
        self, client: TestClient, session: Session
    ) -> None:
        sala = criar_sala(session)
        ana = criar_usuario(session, "ana@exemplo.com")

        assert reservar(client, ana, sala.id, em(11, 19), em(11, 20)).status_code == 201

    def test_horario_sem_fuso_e_rejeitado_na_validacao(
        self, client: TestClient, session: Session
    ) -> None:
        sala = criar_sala(session)
        ana = criar_usuario(session, "ana@exemplo.com")
        corpo = {"sala_id": sala.id, "inicio": "2027-03-11T10:00:00", "fim": "2027-03-11T11:00:00"}

        response = client.post("/reservas", json=corpo, headers=ana)

        assert response.status_code == 422
        assert response.json()["codigo"] == "validacao"


class TestR5LimiteDeReservasFuturas:
    def test_quarta_reserva_futura_e_rejeitada(self, client: TestClient, session: Session) -> None:
        sala = criar_sala(session)
        ana = criar_usuario(session, "ana@exemplo.com")
        for hora in (8, 10, 12):
            assert reservar(client, ana, sala.id, em(11, hora), em(11, hora + 1)).status_code == 201

        response = reservar(client, ana, sala.id, em(11, 14), em(11, 15))

        assert response.status_code == 409

    def test_cancelar_uma_reserva_libera_uma_vaga(
        self, client: TestClient, session: Session
    ) -> None:
        sala = criar_sala(session)
        ana = criar_usuario(session, "ana@exemplo.com")
        ids = [
            reservar(client, ana, sala.id, em(11, hora), em(11, hora + 1)).json()["id"]
            for hora in (8, 10, 12)
        ]
        client.post(f"/reservas/{ids[0]}/cancelar", headers=ana)

        response = reservar(client, ana, sala.id, em(11, 14), em(11, 15))

        assert response.status_code == 201

    def test_reservas_passadas_nao_contam_no_limite(
        self, client: TestClient, session: Session
    ) -> None:
        sala = criar_sala(session)
        ana = criar_usuario(session, "ana@exemplo.com")
        ana_id = client.get("/auth/me", headers=ana).json()["id"]
        for dia in (1, 2, 3):  # reservas já realizadas, inseridas direto no banco
            session.add(
                Reserva(sala_id=sala.id, usuario_id=ana_id, inicio=em(dia, 10), fim=em(dia, 11))
            )
        session.commit()

        for hora in (8, 10, 12):
            assert reservar(client, ana, sala.id, em(11, hora), em(11, hora + 1)).status_code == 201

    def test_limite_e_por_usuario(self, client: TestClient, session: Session) -> None:
        sala = criar_sala(session)
        ana = criar_usuario(session, "ana@exemplo.com")
        bruno = criar_usuario(session, "bruno@exemplo.com")
        for hora in (8, 10, 12):
            reservar(client, ana, sala.id, em(11, hora), em(11, hora + 1))

        assert reservar(client, bruno, sala.id, em(11, 14), em(11, 15)).status_code == 201


class TestR6Cancelamento:
    def test_cancelamento_com_antecedencia_muda_o_status_sem_apagar(
        self, client: TestClient, session: Session
    ) -> None:
        sala = criar_sala(session)
        ana = criar_usuario(session, "ana@exemplo.com")
        reserva = reservar(client, ana, sala.id, em(11, 10), em(11, 11)).json()

        response = client.post(f"/reservas/{reserva['id']}/cancelar", headers=ana)

        assert response.status_code == 200
        assert response.json()["status"] == "cancelada"
        assert response.json()["cancelada_em"] is not None
        assert client.get(f"/reservas/{reserva['id']}", headers=ana).json()["status"] == "cancelada"

    def test_cancelamento_com_menos_de_1_hora_e_rejeitado(
        self, client: TestClient, session: Session
    ) -> None:
        sala = criar_sala(session)
        ana = criar_usuario(session, "ana@exemplo.com")
        inicio = AGORA + timedelta(minutes=59)
        reserva = reservar(client, ana, sala.id, inicio, inicio + timedelta(hours=1)).json()

        response = client.post(f"/reservas/{reserva['id']}/cancelar", headers=ana)

        assert response.status_code == 409

    def test_admin_tambem_respeita_a_antecedencia(
        self, client: TestClient, session: Session
    ) -> None:
        sala = criar_sala(session)
        ana = criar_usuario(session, "ana@exemplo.com")
        admin = criar_usuario(session, "admin@exemplo.com", Papel.ADMIN)
        inicio = AGORA + timedelta(minutes=30)
        reserva = reservar(client, ana, sala.id, inicio, inicio + timedelta(hours=1)).json()

        response = client.post(f"/reservas/{reserva['id']}/cancelar", headers=admin)

        assert response.status_code == 409

    def test_usuario_nao_cancela_reserva_de_outro(
        self, client: TestClient, session: Session
    ) -> None:
        sala = criar_sala(session)
        ana = criar_usuario(session, "ana@exemplo.com")
        bruno = criar_usuario(session, "bruno@exemplo.com")
        reserva = reservar(client, ana, sala.id, em(11, 10), em(11, 11)).json()

        response = client.post(f"/reservas/{reserva['id']}/cancelar", headers=bruno)

        assert response.status_code == 404

    def test_admin_cancela_reserva_de_qualquer_usuario(
        self, client: TestClient, session: Session
    ) -> None:
        sala = criar_sala(session)
        ana = criar_usuario(session, "ana@exemplo.com")
        admin = criar_usuario(session, "admin@exemplo.com", Papel.ADMIN)
        reserva = reservar(client, ana, sala.id, em(11, 10), em(11, 11)).json()

        response = client.post(f"/reservas/{reserva['id']}/cancelar", headers=admin)

        assert response.status_code == 200


class TestR7SalaInativa:
    def test_sala_inativa_nao_aceita_reservas(self, client: TestClient, session: Session) -> None:
        sala = criar_sala(session, ativa=False)
        ana = criar_usuario(session, "ana@exemplo.com")

        response = reservar(client, ana, sala.id, em(11, 10), em(11, 11))

        assert response.status_code == 409

    def test_desativar_sala_mantem_as_reservas_existentes(
        self, client: TestClient, session: Session
    ) -> None:
        sala = criar_sala(session)
        ana = criar_usuario(session, "ana@exemplo.com")
        admin = criar_usuario(session, "admin@exemplo.com", Papel.ADMIN)
        reserva = reservar(client, ana, sala.id, em(11, 10), em(11, 11)).json()

        client.patch(f"/salas/{sala.id}", json={"ativa": False}, headers=admin)

        response = client.get(f"/reservas/{reserva['id']}", headers=ana)
        assert response.json()["status"] == "ativa"


class TestListagemEVisibilidade:
    def test_usuario_ve_apenas_as_proprias_reservas(
        self, client: TestClient, session: Session
    ) -> None:
        sala = criar_sala(session)
        ana = criar_usuario(session, "ana@exemplo.com")
        bruno = criar_usuario(session, "bruno@exemplo.com")
        reservar(client, ana, sala.id, em(11, 10), em(11, 11))
        reserva_bruno = reservar(client, bruno, sala.id, em(11, 12), em(11, 13)).json()

        listagem = client.get("/reservas", params={"usuario_id": 2}, headers=ana).json()

        assert [reserva["usuario_id"] for reserva in listagem["itens"]] == [1]
        assert client.get(f"/reservas/{reserva_bruno['id']}", headers=ana).status_code == 404

    def test_admin_filtra_por_sala_usuario_e_periodo(
        self, client: TestClient, session: Session
    ) -> None:
        sala_a = criar_sala(session, "Sala A")
        sala_b = criar_sala(session, "Sala B")
        ana = criar_usuario(session, "ana@exemplo.com")
        bruno = criar_usuario(session, "bruno@exemplo.com")
        admin = criar_usuario(session, "admin@exemplo.com", Papel.ADMIN)
        reservar(client, ana, sala_a.id, em(11, 10), em(11, 11))
        reservar(client, ana, sala_b.id, em(12, 10), em(12, 11))
        reservar(client, bruno, sala_a.id, em(12, 14), em(12, 15))

        def ids_filtrados(**filtros: object) -> list[int]:
            corpo = client.get("/reservas", params=filtros, headers=admin).json()
            return [reserva["id"] for reserva in corpo["itens"]]

        assert ids_filtrados() == [1, 2, 3]
        assert ids_filtrados(sala_id=sala_a.id) == [1, 3]
        assert ids_filtrados(usuario_id=2) == [3]
        assert ids_filtrados(de=em(12, 0).isoformat(), ate=em(13, 0).isoformat()) == [2, 3]

    def test_listagem_e_paginada(self, client: TestClient, session: Session) -> None:
        sala = criar_sala(session)
        ana = criar_usuario(session, "ana@exemplo.com")
        for hora in (8, 10, 12):
            reservar(client, ana, sala.id, em(11, hora), em(11, hora + 1))

        corpo = client.get("/reservas", params={"pagina": 2, "tamanho": 2}, headers=ana).json()

        assert len(corpo["itens"]) == 1
        assert corpo["total"] == 3
        assert corpo["total_paginas"] == 2


class TestDisponibilidade:
    def test_devolve_os_intervalos_livres_do_dia(
        self, client: TestClient, session: Session
    ) -> None:
        sala = criar_sala(session)
        ana = criar_usuario(session, "ana@exemplo.com")
        reservar(client, ana, sala.id, em(11, 9), em(11, 10, 30))
        reservar(client, ana, sala.id, em(11, 14), em(11, 15))

        response = client.get(
            f"/salas/{sala.id}/disponibilidade", params={"data": "2027-03-11"}, headers=ana
        )

        assert response.status_code == 200
        assert [(i["inicio"], i["fim"]) for i in response.json()["intervalos_livres"]] == [
            (em(11, 7).isoformat(), em(11, 9).isoformat()),
            (em(11, 10, 30).isoformat(), em(11, 14).isoformat()),
            (em(11, 15).isoformat(), em(11, 20).isoformat()),
        ]

    def test_no_dia_de_hoje_comeca_a_partir_de_agora(
        self, client: TestClient, session: Session
    ) -> None:
        sala = criar_sala(session)
        ana = criar_usuario(session, "ana@exemplo.com")

        response = client.get(
            f"/salas/{sala.id}/disponibilidade", params={"data": "2027-03-10"}, headers=ana
        )

        assert response.json()["intervalos_livres"][0]["inicio"] == AGORA.isoformat()
