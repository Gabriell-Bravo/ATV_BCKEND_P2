from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_db
from app.models.entities import StatusLocacao
from app.schemas.schemas import (
    LocacaoCreate,
    LocacaoResponse,
    LocacaoTransicaoRequest,
    PaginatedResponse,
)
from app.services.services import LocacaoService

router = APIRouter(prefix="/locacoes", tags=["Locações"])


@router.post("", response_model=LocacaoResponse, status_code=status.HTTP_201_CREATED)
def criar_locacao(data: LocacaoCreate, db: Session = Depends(get_db)) -> LocacaoResponse:
    return LocacaoService(db).criar(data)


@router.get("", response_model=PaginatedResponse)
def listar_locacoes(
    limit: int = Query(default=10, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    status: StatusLocacao | None = Query(default=None),
    cliente_id: int | None = Query(default=None),
    veiculo_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
) -> PaginatedResponse:
    items, total = LocacaoService(db).listar(
        limit=limit,
        offset=offset,
        status=status,
        cliente_id=cliente_id,
        veiculo_id=veiculo_id,
    )
    return PaginatedResponse(
        items=items,
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{locacao_id}", response_model=LocacaoResponse)
def obter_locacao(locacao_id: int, db: Session = Depends(get_db)) -> LocacaoResponse:
    return LocacaoService(db).obter(locacao_id)


@router.post("/{locacao_id}/confirmar", response_model=LocacaoResponse)
def confirmar_locacao(
    locacao_id: int,
    body: LocacaoTransicaoRequest | None = None,
    db: Session = Depends(get_db),
) -> LocacaoResponse:
    observacao = body.observacao if body else None
    return LocacaoService(db).transicionar(
        locacao_id, StatusLocacao.CONFIRMADA, observacao=observacao
    )


@router.post("/{locacao_id}/iniciar", response_model=LocacaoResponse)
def iniciar_locacao(
    locacao_id: int,
    body: LocacaoTransicaoRequest | None = None,
    db: Session = Depends(get_db),
) -> LocacaoResponse:
    observacao = body.observacao if body else None
    return LocacaoService(db).transicionar(
        locacao_id, StatusLocacao.EM_ANDAMENTO, observacao=observacao
    )


@router.post("/{locacao_id}/concluir", response_model=LocacaoResponse)
def concluir_locacao(
    locacao_id: int,
    filial_devolucao_id: int = Query(...),
    body: LocacaoTransicaoRequest | None = None,
    db: Session = Depends(get_db),
) -> LocacaoResponse:
    observacao = body.observacao if body else None
    return LocacaoService(db).transicionar(
        locacao_id,
        StatusLocacao.CONCLUIDA,
        observacao=observacao,
        filial_devolucao_id=filial_devolucao_id,
    )


@router.post("/{locacao_id}/cancelar", response_model=LocacaoResponse)
def cancelar_locacao(
    locacao_id: int,
    body: LocacaoTransicaoRequest | None = None,
    db: Session = Depends(get_db),
) -> LocacaoResponse:
    observacao = body.observacao if body else None
    return LocacaoService(db).transicionar(
        locacao_id, StatusLocacao.CANCELADA, observacao=observacao
    )
