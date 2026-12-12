from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from sala_livre.core import relogio
from sala_livre.core.database import constraint_violada
from sala_livre.core.exceptions import ConflitoError, NaoEncontradoError
from sala_livre.models.reserva import Reserva, StatusReserva
from sala_livre.models.usuario import Papel, Usuario
from sala_livre.repositories import reserva_repository, usuario_repository
from sala_livre.schemas.paginacao import PaginacaoParams
from sala_livre.schemas.reserva import ReservaCreate, ReservaFiltros
from sala_livre.services import regras_reserva as regras
from sala_livre.services import sala_service


def criar(session: Session, dados: ReservaCreate, usuario: Usuario) -> Reserva:
    agora = relogio.agora()
    regras.validar_inicio_no_futuro(dados.inicio, agora)
    regras.validar_duracao(dados.inicio, dados.fim)
    regras.validar_horario_de_funcionamento(dados.inicio, dados.fim)

    sala = sala_service.obter(session, dados.sala_id)
    regras.validar_sala_ativa(sala)

    usuario_repository.bloquear(session, usuario.id)
    reservas_futuras = reserva_repository.contar_futuras_ativas(session, usuario.id, agora)
    regras.validar_limite_de_reservas_futuras(reservas_futuras)

    reserva = Reserva(sala_id=sala.id, usuario_id=usuario.id, inicio=dados.inicio, fim=dados.fim)
    session.add(reserva)
    try:
        session.commit()
    except IntegrityError as erro:
        session.rollback()
        if constraint_violada(erro) == "ex_reservas_sem_sobreposicao":
            raise ConflitoError("A sala já possui uma reserva neste horário") from erro
        raise
    session.refresh(reserva)
    return reserva


def listar(
    session: Session, filtros: ReservaFiltros, paginacao: PaginacaoParams, usuario: Usuario
) -> tuple[list[Reserva], int]:
    usuario_id = filtros.usuario_id if usuario.papel == Papel.ADMIN else usuario.id
    return reserva_repository.listar(
        session,
        sala_id=filtros.sala_id,
        usuario_id=usuario_id,
        de=filtros.de,
        ate=filtros.ate,
        offset=paginacao.offset,
        limite=paginacao.tamanho,
    )


def obter(session: Session, reserva_id: int, usuario: Usuario) -> Reserva:
    reserva = reserva_repository.buscar_por_id(session, reserva_id)
    if reserva is None or (usuario.papel != Papel.ADMIN and reserva.usuario_id != usuario.id):
        raise NaoEncontradoError(f"Reserva {reserva_id} não encontrada")
    return reserva


def cancelar(session: Session, reserva_id: int, usuario: Usuario) -> Reserva:
    reserva = obter(session, reserva_id, usuario)
    agora = relogio.agora()
    regras.validar_cancelamento(reserva, agora)

    reserva.status = StatusReserva.CANCELADA
    reserva.cancelada_em = agora
    session.commit()
    return reserva
