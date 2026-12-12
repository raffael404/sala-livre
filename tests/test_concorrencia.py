"""R1 sob concorrência: garantida pelo banco (exclusion constraint), não uma checagem em memória."""

import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from sala_livre.core.database import SessionLocal, constraint_violada
from sala_livre.core.exceptions import ConflitoError
from sala_livre.models.reserva import Reserva, StatusReserva
from sala_livre.models.usuario import Usuario
from sala_livre.schemas.reserva import ReservaCreate
from sala_livre.services import reserva_service
from tests.apoio import criar_sala, criar_usuario, em

USUARIOS_SIMULTANEOS = 8


@pytest.mark.usefixtures("relogio_fixo")
def test_reservas_simultaneas_no_mesmo_horario_resultam_em_apenas_uma(session: Session) -> None:
    sala = criar_sala(session)
    for numero in range(USUARIOS_SIMULTANEOS):
        criar_usuario(session, f"usuario{numero}@exemplo.com")
    usuario_ids = list(range(1, USUARIOS_SIMULTANEOS + 1))
    dados = ReservaCreate(sala_id=sala.id, inicio=em(11, 10), fim=em(11, 11))
    largada = threading.Barrier(USUARIOS_SIMULTANEOS)

    def tentar_reservar(usuario_id: int) -> str:
        # Cada thread tem a sua sessão (e conexão), como requisições HTTP diferentes.
        with SessionLocal() as sessao:
            usuario = sessao.get(Usuario, usuario_id)
            largada.wait()  # todas as threads chegam aqui antes de qualquer uma continuar
            try:
                reserva_service.criar(sessao, dados, usuario)
            except ConflitoError:
                return "conflito"
            return "criada"

    with ThreadPoolExecutor(max_workers=USUARIOS_SIMULTANEOS) as executor:
        resultados = Counter(executor.map(tentar_reservar, usuario_ids))

    assert resultados == {"criada": 1, "conflito": USUARIOS_SIMULTANEOS - 1}


def test_banco_rejeita_sobreposicao_mesmo_sem_passar_pelo_service(session: Session) -> None:
    sala = criar_sala(session)
    criar_usuario(session, "ana@exemplo.com")
    session.add_all(
        [
            Reserva(sala_id=sala.id, usuario_id=1, inicio=em(11, 10), fim=em(11, 11)),
            Reserva(sala_id=sala.id, usuario_id=1, inicio=em(11, 10, 30), fim=em(11, 11, 30)),
        ]
    )

    with pytest.raises(IntegrityError) as erro:
        session.commit()

    assert constraint_violada(erro.value) == "ex_reservas_sem_sobreposicao"


def test_banco_ignora_reservas_canceladas_na_sobreposicao(session: Session) -> None:
    sala = criar_sala(session)
    criar_usuario(session, "ana@exemplo.com")
    session.add_all(
        [
            Reserva(
                sala_id=sala.id,
                usuario_id=1,
                inicio=em(11, 10),
                fim=em(11, 11),
                status=StatusReserva.CANCELADA,
            ),
            Reserva(sala_id=sala.id, usuario_id=1, inicio=em(11, 10), fim=em(11, 11)),
        ]
    )

    session.commit()
