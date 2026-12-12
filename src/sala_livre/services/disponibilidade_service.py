from dataclasses import dataclass
from datetime import date, datetime

from sqlalchemy.orm import Session

from sala_livre.core import relogio
from sala_livre.repositories import reserva_repository
from sala_livre.services import regras_reserva as regras
from sala_livre.services import sala_service


@dataclass(frozen=True)
class Intervalo:
    inicio: datetime
    fim: datetime


def calcular_intervalos_livres(
    inicio: datetime, fim: datetime, ocupados: list[Intervalo]
) -> list[Intervalo]:
    ocupados_ordenados = sorted(ocupados, key=lambda o: o.inicio)
    livres: list[Intervalo] = []
    inicio_livre = inicio
    for ocupado in ocupados_ordenados:
        if inicio_livre < ocupado.inicio:
            livres.append(Intervalo(inicio_livre, ocupado.inicio))
        inicio_livre = max(inicio_livre, ocupado.fim)
    if inicio_livre < fim:
        livres.append(Intervalo(inicio_livre, fim))
    return livres


def consultar(session: Session, sala_id: int, dia: date) -> list[Intervalo]:
    sala = sala_service.obter(session, sala_id)
    if not sala.ativa:
        return []

    abertura = datetime.combine(dia, regras.HORA_ABERTURA, tzinfo=regras.FUSO_HORARIO)
    fechamento = datetime.combine(dia, regras.HORA_FECHAMENTO, tzinfo=regras.FUSO_HORARIO)
    inicio = max(abertura, relogio.agora().astimezone(regras.FUSO_HORARIO))
    if inicio >= fechamento:
        return []

    reservas = reserva_repository.listar_ativas_no_periodo(session, sala_id, inicio, fechamento)
    ocupados = [
        Intervalo(
            reserva.inicio.astimezone(regras.FUSO_HORARIO),
            reserva.fim.astimezone(regras.FUSO_HORARIO),
        )
        for reserva in reservas
    ]
    return calcular_intervalos_livres(inicio, fechamento, ocupados)
