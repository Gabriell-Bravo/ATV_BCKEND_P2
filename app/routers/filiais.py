from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_db
from app.models.entities import StatusLocacao, StatusVeiculo
from app.schemas.schemas import (
    ClienteCreate,
    ClienteResponse,
    FilialCreate,
    FilialResponse,
    LocacaoCreate,
    LocacaoResponse,
    LocacaoTransicaoRequest,
    ManutencaoCreate,
    ManutencaoResponse,
    PaginatedResponse,
    VeiculoCreate,
    VeiculoResponse,
)
from app.services.services import (
    ClienteService,
    FilialService,
    LocacaoService,
    ManutencaoService,
    VeiculoService,
)

router = APIRouter(prefix="/filiais", tags=["Filiais"])


@router.post("", response_model=FilialResponse, status_code=status.HTTP_201_CREATED)
def criar_filial(data: FilialCreate, db: Session = Depends(get_db)) -> FilialResponse:
    return FilialService(db).criar(data)


@router.get("/{filial_id}", response_model=FilialResponse)
def obter_filial(filial_id: int, db: Session = Depends(get_db)) -> FilialResponse:
    return FilialService(db).obter(filial_id)
