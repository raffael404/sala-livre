from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from sala_livre.core.config import settings
from sala_livre.core.exceptions import ConflitoError, RegraNegocioError
from sala_livre.models.reserva import Reserva, StatusReserva
from sala_livre.models.sala import Sala

DURACAO_MINIMA = timedelta(minutes=30)
DURACAO_MAXIMA = timedelta(hours=4)
HORA_ABERTURA = time(7, 0)
HORA_FECHAMENTO = time(20, 0)
LIMITE_RESERVAS_FUTURAS = 3
ANTECEDENCIA_MINIMA_CANCELAMENTO = timedelta(hours=1)

FUSO_HORARIO = ZoneInfo(settings.fuso_horario)


def validar_inicio_no_futuro(inicio: datetime, agora: datetime) -> None:
    """R2: não é possível reservar horário no passado."""
    if inicio <= agora:
        raise RegraNegocioError("Não é possível reservar um horário no passado")


def validar_duracao(inicio: datetime, fim: datetime) -> None:
    """R3: a reserva dura no mínimo 30 minutos e no máximo 4 horas."""
    if not DURACAO_MINIMA <= fim - inicio <= DURACAO_MAXIMA:
        raise RegraNegocioError("A reserva deve durar entre 30 minutos e 4 horas")


def validar_horario_de_funcionamento(inicio: datetime, fim: datetime) -> None:
    """R4: começa e termina entre 07:00 e 20:00, no mesmo dia (no fuso da empresa)."""
    inicio_local = inicio.astimezone(FUSO_HORARIO)
    fim_local = fim.astimezone(FUSO_HORARIO)
    if (
        inicio_local.date() != fim_local.date()
        or inicio_local.time() < HORA_ABERTURA
        or fim_local.time() > HORA_FECHAMENTO
    ):
        raise RegraNegocioError(
            "Reservas só são permitidas entre 07:00 e 20:00, começando e terminando no mesmo dia"
        )


def validar_limite_de_reservas_futuras(reservas_futuras_ativas: int) -> None:
    """R5: no máximo 3 reservas ativas no futuro por usuário."""
    if reservas_futuras_ativas >= LIMITE_RESERVAS_FUTURAS:
        raise ConflitoError(
            f"Você já possui {LIMITE_RESERVAS_FUTURAS} reservas futuras ativas, o máximo permitido"
        )


def validar_sala_ativa(sala: Sala) -> None:
    """R7: não se pode reservar uma sala inativa."""
    if not sala.ativa:
        raise ConflitoError("A sala está inativa e não aceita novas reservas")


def validar_cancelamento(reserva: Reserva, agora: datetime) -> None:
    """R6: cancelamento com pelo menos 1 hora de antecedência do início."""
    if reserva.status == StatusReserva.CANCELADA:
        raise ConflitoError("A reserva já está cancelada")
    if reserva.inicio - agora < ANTECEDENCIA_MINIMA_CANCELAMENTO:
        raise ConflitoError(
            "A reserva só pode ser cancelada com pelo menos 1 hora de antecedência do início"
        )
