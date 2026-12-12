from typing import Annotated

from fastapi import APIRouter, Query, status

from sala_livre.api.deps import SessionDep, UsuarioAtual
from sala_livre.schemas.erro import respostas_erro
from sala_livre.schemas.paginacao import Pagina, PaginacaoParams
from sala_livre.schemas.reserva import ReservaCreate, ReservaFiltros, ReservaResponse
from sala_livre.services import reserva_service

router = APIRouter(prefix="/reservas", tags=["reservas"], responses=respostas_erro(401, 422))


@router.post("", status_code=status.HTTP_201_CREATED, responses=respostas_erro(404, 409))
def criar_reserva(
    dados: ReservaCreate, usuario: UsuarioAtual, session: SessionDep
) -> ReservaResponse:
    return ReservaResponse.model_validate(reserva_service.criar(session, dados, usuario))


@router.get("")
def listar_reservas(
    usuario: UsuarioAtual,
    session: SessionDep,
    filtros: Annotated[ReservaFiltros, Query()],
    paginacao: Annotated[PaginacaoParams, Query()],
) -> Pagina[ReservaResponse]:
    reservas, total = reserva_service.listar(session, filtros, paginacao, usuario)
    return Pagina(
        itens=[ReservaResponse.model_validate(reserva) for reserva in reservas],
        total=total,
        pagina=paginacao.pagina,
        tamanho=paginacao.tamanho,
    )


@router.get("/{reserva_id}", responses=respostas_erro(404))
def obter_reserva(reserva_id: int, usuario: UsuarioAtual, session: SessionDep) -> ReservaResponse:
    reserva = reserva_service.obter(session, reserva_id, usuario)
    return ReservaResponse.model_validate(reserva)


@router.post("/{reserva_id}/cancelar", responses=respostas_erro(404, 409))
def cancelar_reserva(
    reserva_id: int, usuario: UsuarioAtual, session: SessionDep
) -> ReservaResponse:
    return ReservaResponse.model_validate(reserva_service.cancelar(session, reserva_id, usuario))
