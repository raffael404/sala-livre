from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from sala_livre.api.deps import SessionDep, exigir_admin, get_usuario_atual
from sala_livre.schemas.disponibilidade import DisponibilidadeResponse, IntervaloResponse
from sala_livre.schemas.erro import respostas_erro
from sala_livre.schemas.paginacao import Pagina, PaginacaoParams
from sala_livre.schemas.sala import SalaCreate, SalaResponse, SalaUpdate
from sala_livre.services import disponibilidade_service, sala_service

router = APIRouter(
    prefix="/salas",
    tags=["salas"],
    dependencies=[Depends(get_usuario_atual)],
    responses=respostas_erro(401, 422),
)


@router.get("")
def listar_salas(
    session: SessionDep, paginacao: Annotated[PaginacaoParams, Query()], ativa: bool | None = None
) -> Pagina[SalaResponse]:
    salas, total = sala_service.listar(session, paginacao, ativa)
    return Pagina(
        itens=[SalaResponse.model_validate(sala) for sala in salas],
        total=total,
        pagina=paginacao.pagina,
        tamanho=paginacao.tamanho,
    )


@router.get("/{sala_id}", responses=respostas_erro(404))
def obter_sala(sala_id: int, session: SessionDep) -> SalaResponse:
    return SalaResponse.model_validate(sala_service.obter(session, sala_id))


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(exigir_admin)],
    responses=respostas_erro(403, 409),
)
def criar_sala(dados: SalaCreate, session: SessionDep) -> SalaResponse:
    return SalaResponse.model_validate(sala_service.criar(session, dados))


@router.patch(
    "/{sala_id}", dependencies=[Depends(exigir_admin)], responses=respostas_erro(403, 404, 409)
)
def atualizar_sala(sala_id: int, dados: SalaUpdate, session: SessionDep) -> SalaResponse:
    return SalaResponse.model_validate(sala_service.atualizar(session, sala_id, dados))


@router.get("/{sala_id}/disponibilidade", responses=respostas_erro(404))
def consultar_disponibilidade(
    sala_id: int, data: date, session: SessionDep
) -> DisponibilidadeResponse:
    intervalos = disponibilidade_service.consultar(session, sala_id, data)
    return DisponibilidadeResponse(
        sala_id=sala_id,
        data=data,
        intervalos_livres=[IntervaloResponse.model_validate(intervalo) for intervalo in intervalos],
    )
